"""End-to-end check of the state-comparison integration on a small suite (100 cases, 4 projects).

Three arms per project and trial, all run through migration_lab.controller.run_task:
  baseline      current framework: standard translation prompt, expected/actual feedback
  state_repair  same initial translation as baseline (shared, no new call), state feedback in repairs
  integrated    translation prompt + structure rule + semantic-gap knowledge (RQ2), state feedback (RQ1/RQ3),
                advisory state warnings at selection (gate study)
Selection uses development cases only; held-out cases are scored after selection in CPython and GraalPy.

  python3.12 scripts/run_state_end_to_end.py freeze
  python3.12 scripts/run_state_end_to_end.py run --model gemini-3.5-flash-lite --trials 3
  python3.12 scripts/run_state_end_to_end.py report
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from migration_lab.backends import BackendError, GeminiBackend, InitialResponseBackend
from migration_lab.controller import run_task
from migration_lab.credentials import load_key
from migration_lab.environment import EnvironmentAgent
from migration_lab.evaluation import TestsuiteAgent
from migration_lab.isolation import ContainerExecutor
from migration_lab.storage import save_json

OUT = ROOT / "runs/state-e2e"
SUITE = OUT / "suite.json"
TASKS = ("commons_validator_luhn", "commons_codec_hex", "commons_cli", "commons_csv")
PER_TASK = {"visible": 13, "holdout": 12}  # 25 per project, 100 in total
ARMS = ("baseline", "state_repair", "integrated")


def source_cases(task):
    if task == "commons_validator_luhn":
        import validator_luhn_pilot as v
        return v.cases()
    if task == "commons_codec_hex":
        import codec_v2_pilot as c
        return c.cases()
    if task == "commons_cli":
        s = json.loads((ROOT / "runs/cli-trace-preparation-v1/suite.json").read_text())["tasks"]["commons_cli"]
    else:
        s = json.loads((ROOT / "evidence/20261121-csv-v2-preparation/frozen/suite.json").read_text())["tasks"]["commons_csv"]
    return {"visible": s["visible"]["cases"], "holdout": s["holdout"]["cases"]}


class SmallSuite:
    """Same interface the controller uses from FrozenSuite, with a content hash for integrity."""
    def __init__(self, path=SUITE):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text())
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()

    def identity(self):
        return {"sha256": self.digest, "kind": "state-e2e-small-suite",
                "counts": {t: {s: len(v["cases"]) for s, v in sp.items()} for t, sp in self.data["tasks"].items()}}

    def cases(self, task, split="visible", seed=None):
        return self.data["tasks"][task][split]["cases"]

    def reference(self, task, split):
        return self.data["tasks"][task][split]["reference"]


def environment():
    return EnvironmentAgent(90, executor=ContainerExecutor())


def freeze():
    tester = TestsuiteAgent(environment())
    payload = {"seed": 20261201, "per_task": PER_TASK, "tasks": {}}
    rng = random.Random(20261201)
    for task in TASKS:
        src = source_cases(task)
        payload["tasks"][task] = {}
        for split, k in PER_TASK.items():
            rows = sorted(rng.sample(src[split], min(k, len(src[split]))), key=lambda c: src[split].index(c))
            ref = tester.reference(rows, OUT / "freeze" / task / split)
            if ref != tester.reference(rows, OUT / "freeze" / task / (split + "-repeat")):
                raise RuntimeError("Unstable Java oracle")
            payload["tasks"][task][split] = {"cases": rows, "reference": ref}
    total = sum(len(v["cases"]) for t in payload["tasks"].values() for v in t.values())
    payload["total_cases"] = total
    save_json(SUITE, payload)
    print("frozen", SUITE, "cases:", total)


def arm_settings(arm):
    return {"baseline": dict(feedback_mode="full", semantic_guidance=False),
            "state_repair": dict(feedback_mode="state", semantic_guidance=False),
            "integrated": dict(feedback_mode="state", semantic_guidance=True)}[arm]


def run(model, trials, max_repairs):
    load_key(provider="gemini")
    suite = SmallSuite()
    env = environment()
    for trial in range(trials):
        for task in TASKS:
            for arm in ARMS:
                directory = OUT / "runs" / f"trial-{trial}" / task / arm
                result = directory / "result.json"
                if result.exists() and json.loads(result.read_text()).get("status") == "completed":
                    continue
                for attempt in range(4):
                    if directory.exists():
                        import shutil
                        shutil.rmtree(directory)
                    backend = GeminiBackend(model, "low", None)
                    if arm == "state_repair":
                        base = OUT / "runs" / f"trial-{trial}" / task / "baseline" / "attempts/00"
                        if not (base / "response.json").exists():
                            print("skip state_repair (no baseline initial)", trial, task, flush=True)
                            break
                        backend = InitialResponseBackend(backend, json.loads((base / "response.json").read_text()),
                                                         (base / "prompt.txt").read_text())
                    try:
                        _, state = run_task(task, backend, max_repairs=max_repairs, modes=("cpython", "graal"),
                                            timeout=90, model_timeout=300, max_seconds=2400,
                                            max_output_tokens=16384, output_token_budget=16384 * (max_repairs + 1),
                                            directory=directory, environment=env, suite=suite, **arm_settings(arm))
                        print(f"trial {trial} {task} {arm}: validated={state.get('validated')} "
                              f"stop={state.get('stop_reason')} attempts={len(state['attempts'])}", flush=True)
                        break
                    except BackendError as exc:
                        msg = (exc.details or {}).get("provider_message", "") or str(exc)
                        print(f"trial {trial} {task} {arm}: backend {exc.kind} {msg[:120]}", flush=True)
                        if exc.kind == "quota" and "per day" in msg.lower():
                            print("STOP: daily quota exhausted; rerun later to resume", flush=True)
                            return
                        time.sleep(60 * (attempt + 1))
                    except Exception as exc:  # record and continue with the next arm
                        print(f"trial {trial} {task} {arm}: error {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                        break


def summarize_run(path):
    s = json.loads((path / "result.json").read_text())
    if s.get("status") != "completed":
        return None
    def frac(summary):
        return summary["passed"], summary["total"]
    usage_in = usage_out = 0
    for a in sorted((path / "attempts").iterdir()):
        r = a / "response.json"
        if r.exists():
            u = (json.loads(r.read_text()).get("metadata") or {}).get("usage") or {}
            if not (json.loads(r.read_text()).get("metadata") or {}).get("reused_initial"):
                usage_in += u.get("input_tokens", 0) or 0
                usage_out += u.get("output_tokens", 0) or 0
    vis_i, hold_i = frac(s["baseline_visible"]), frac(s["baseline_holdout"])
    vis_s, hold_s = frac(s["selected_visible"]), frac(s["selected_holdout"])
    return {"validated": bool(s.get("validated")),
            "initial_full": s["baseline_visible"]["all_pass"] and s["baseline_holdout"]["all_pass"],
            "initial_cases": (vis_i[0] + hold_i[0], vis_i[1] + hold_i[1]),
            "selected_cases": (vis_s[0] + hold_s[0], vis_s[1] + hold_s[1]),
            "selected_holdout": hold_s, "repairs": max(0, len(s["attempts"]) - 1),
            "input_tokens": usage_in, "output_tokens": usage_out,
            "state_warnings": (s.get("state_warnings") or {}).get("cases_with_divergence")}


def report():
    rows = {}
    for trial_dir in sorted((OUT / "runs").glob("trial-*")):
        for task in TASKS:
            for arm in ARMS:
                p = trial_dir / task / arm
                if (p / "result.json").exists():
                    r = summarize_run(p)
                    if r:
                        rows.setdefault((task, arm), []).append(r)
    out = []
    for task in TASKS + ("ALL",):
        for arm in ARMS:
            rs = [r for (t, a), v in rows.items() if a == arm and (task == "ALL" or t == task) for r in v]
            if not rs:
                continue
            sel = (sum(r["selected_cases"][0] for r in rs), sum(r["selected_cases"][1] for r in rs))
            ini = (sum(r["initial_cases"][0] for r in rs), sum(r["initial_cases"][1] for r in rs))
            out.append({"task": task, "arm": arm, "trials": len(rs),
                        "full_task_success": sum(r["validated"] for r in rs),
                        "initial_full_task": sum(r["initial_full"] for r in rs),
                        "initial_case_pass": f"{ini[0]}/{ini[1]}", "final_case_pass": f"{sel[0]}/{sel[1]}",
                        "final_case_rate": sel[0] / sel[1], "repairs": sum(r["repairs"] for r in rs),
                        "input_tokens": sum(r["input_tokens"] for r in rs),
                        "output_tokens": sum(r["output_tokens"] for r in rs)})
    save_json(OUT / "report.json", out)
    for r in out:
        print(f"{r['task']:24} {r['arm']:13} trials={r['trials']} full={r['full_task_success']}/{r['trials']} "
              f"(initial {r['initial_full_task']}) cases {r['initial_case_pass']} -> {r['final_case_pass']} "
              f"repairs={r['repairs']} tokens={r['input_tokens']}/{r['output_tokens']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["freeze", "run", "report"])
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--max-repairs", type=int, default=2)
    a = ap.parse_args()
    {"freeze": freeze, "run": lambda: run(a.model, a.trials, a.max_repairs), "report": report}[a.command]()
