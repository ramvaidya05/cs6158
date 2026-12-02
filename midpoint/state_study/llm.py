"""Model access for the study: one shared, persistent spend cap and full request/response logs."""
import hashlib
import json
import threading
import time
from pathlib import Path

from .subjects import ROOT
from migration_lab.backends import BackendError, GeminiBackend
from migration_lab.budget import SpendBudget
from migration_lab.credentials import load_key

HERE = Path(__file__).resolve().parent
import os
MODEL = os.environ.get("STATE_STUDY_MODEL", "gemini-3.5-flash")
# USD per million tokens; the project's declared accounting rates for each model (notional on the free tier)
INPUT_RATE, OUTPUT_RATE = {"gemini-3.8-flash": (0.75, 3.75), "gemini-3.5-flash": (1.50, 9.00)}.get(MODEL, (0.75, 3.75))
CAP_USD = 15.0
SPEND = HERE / "results/spend.json"
LOG = HERE / "results/llm_calls"
_lock = threading.Lock()


class PersistentBudget(SpendBudget):
    def __init__(self):
        super().__init__(CAP_USD, INPUT_RATE, OUTPUT_RATE, SPEND)
        if SPEND.exists():
            self.entries = json.loads(SPEND.read_text())["calls"]

    def reserve(self, body):
        with _lock:
            return super().reserve(body)

    def settle(self, reservation, usage):
        with _lock:
            return super().settle(reservation, usage)


_backend = None


def backend():
    global _backend
    if _backend is None:
        load_key(provider="gemini")
        SPEND.parent.mkdir(parents=True, exist_ok=True)
        _backend = GeminiBackend(MODEL, "low", PersistentBudget())
    return _backend


class QuotaExhausted(RuntimeError):
    """The provider's daily request quota is used up; the run must stop and resume later."""


def _message(exc):
    return ((getattr(exc, "details", None) or {}).get("provider_message") or "")


def generate(prompt, tag, max_output_tokens=16384, attempts=5):
    """Return (code or None, record). Every call is logged with its prompt hash, usage and outcome.
    Transient provider errors are retried with backoff; a daily quota error raises QuotaExhausted."""
    LOG.mkdir(parents=True, exist_ok=True)
    phash = hashlib.sha256(prompt.encode()).hexdigest()[:16]
    record = {"tag": tag, "model": MODEL, "prompt_sha256_16": phash, "prompt_chars": len(prompt), "retries": []}
    for attempt in range(attempts):
        try:
            out = backend().generate("state_study", 1, prompt, timeout=300, max_output_tokens=max_output_tokens)
            record.update(status="ok", usage=out["metadata"]["usage"], resolved_model=out["metadata"]["resolved_model"],
                          elapsed=out["metadata"]["elapsed_seconds"], explanation=out["explanation"][:2000])
            _write(tag, record, prompt, out["code"])
            return out["code"], record
        except BackendError as exc:
            msg = _message(exc)
            record["retries"].append({"kind": exc.kind, "status": (getattr(exc, "details", None) or {}).get("http_status"),
                                      "message": msg[:300]})
            if exc.kind == "quota" and ("per day" in msg.lower() or "perday" in msg.lower().replace(" ", "")):
                raise QuotaExhausted(msg[:500])
            if exc.kind in ("budget", "authentication", "access_denied"):
                raise QuotaExhausted(f"{exc.kind}: {exc}")
            if exc.kind in ("incomplete", "malformed_output", "refusal"):
                # a real model outcome (e.g. output limit hit): record it, do not retry
                record.update(status="error", error_kind=exc.kind, error=str(exc)[:500])
                _write(tag, record, prompt, None)
                return None, record
            time.sleep(min(300, 30 * 2 ** attempt) if exc.kind != "quota" else 65)
    raise QuotaExhausted("provider kept failing: " + json.dumps(record["retries"][-1:]))


def _write(tag, record, prompt, code):
    d = LOG / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / "prompt.txt").write_text(prompt)
    (d / "record.json").write_text(json.dumps(record, indent=1))
    if code is not None:
        (d / "candidate.py").write_text(code)


def spent():
    return json.loads(SPEND.read_text())["accounted_usd"] if SPEND.exists() else 0.0
