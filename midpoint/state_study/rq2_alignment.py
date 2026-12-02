"""RQ2: can program states be matched across Java and Python without false alarms?

Run the matcher on translations that pass every Java-oracle case. On a correct
translation any reported divergence is a false alarm. We report, per subject
and matcher configuration:
  false-divergence rate   cases with at least one MISMATCH / all cases
  Java coverage           Java calls matched to a Python call / Java calls
  Python coverage         Python calls matched / Python calls
  decisive comparisons    matched value comparisons that resolved to MATCH (not UNKNOWN)

The full matcher's rules were developed while inspecting one translation,
translations/commons_validator_luhn.py ("development"); every other translation
is "held-out" for the matcher.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

from . import align, runner
from .subjects import ROOT, SUBJECTS, row_passes

HERE = Path(__file__).resolve().parent
CONFIGS = {
    "full": align.Config(),
    "no_receiver_state": align.Config(receiver=False),
    "no_lifting": align.Config(lift=False),
    "exact_names": align.Config(names="exact"),
    "raw_values": align.Config(values="raw"),
    "naive": align.Config(names="exact", lift=False, values="raw"),
}
DEVELOPMENT = {"translations/commons_validator_luhn.py"}


def correct_translations(name):
    found = {}
    fixed = {"validator": ["translations/commons_validator_luhn.py"],
             "codec": ["translations/commons_codec_hex.py"],
             "cli": ["fixtures/commons_cli_v3.py"]}[name]
    for rel in fixed:
        found[rel] = (ROOT / rel).read_text()
    d = HERE / "results/correct" / name
    if d.exists():
        for p in sorted(d.glob("*.py")):
            found[str(p.relative_to(ROOT))] = p.read_text()
    unique, hashes = {}, set()
    for rel, text in found.items():
        h = hashlib.sha256(text.encode()).hexdigest()
        if h not in hashes:
            hashes.add(h)
            unique[rel] = text
    return unique


def pair_stats(alignment):
    decisive = total = 0
    for pr in _pairs(alignment.root):
        for side in ("in", "out"):
            total += 1
            decisive += pr[side] == align.MATCH
    return decisive, total


def _pairs(pairs):
    for pr in pairs:
        yield pr
        yield from _pairs(pr["kids"])


def run():
    report = {}
    examples = []
    for name, subject in SUBJECTS.items():
        cases = subject.all_cases()
        jt = runner.java_trace(cases)
        for rel, text in correct_translations(name).items():
            pt = runner.py_trace(text, cases)
            ok = [row_passes(j["row"], p["row"]) for j, p in zip(jt, pt)]
            if not all(ok):
                report.setdefault("skipped_not_fully_correct", []).append({"subject": name, "translation": rel,
                                                                          "passing": sum(ok), "total": len(ok)})
                continue
            for cname, cfg in CONFIGS.items():
                acc = Counter()
                causes = Counter()
                for c, j, p in zip(cases, jt, pt):
                    a = align.Alignment(j["calls"], p["calls"], cfg)
                    divs = a.divergences()
                    d, t = pair_stats(a)
                    acc.update(cases=1, false_div_cases=bool(divs), jcalls=a.jtotal, pcalls=a.ptotal,
                               matched=a.matched, decisive=d, comparisons=t)
                    if divs and cname == "full":
                        first = divs[0]
                        causes[f"{first['j']['c']}.{first['j']['m']} ~ {first['p']['q']}"] += 1
                        if len(examples) < 40:
                            examples.append({"subject": name, "translation": rel, "case": c["id"],
                                             "java": f"{first['j']['c']}.{first['j']['m']}", "python": first["p"]["q"],
                                             "in": first["in"], "out": first["out"],
                                             "java_args": first["j"].get("a"), "python_args": first["p"].get("a"),
                                             "java_ret": first["j"].get("r"), "python_ret": first["p"].get("r"),
                                             "java_exc": first["j"].get("x"), "python_exc": first["p"].get("x"),
                                             "java_recv_out": first["j"].get("to"), "python_recv_out": first["p"].get("to")})
                key = (name, rel, cname)
                report.setdefault("rows", []).append({
                    "subject": name, "translation": rel, "matcher_rules": "development" if rel in DEVELOPMENT else "held-out",
                    "config": cname, **acc,
                    "false_divergence_rate": acc["false_div_cases"] / acc["cases"],
                    "java_coverage": acc["matched"] / max(1, acc["jcalls"]),
                    "python_coverage": acc["matched"] / max(1, acc["pcalls"]),
                    "decisive_rate": acc["decisive"] / max(1, acc["comparisons"]),
                    "false_divergence_sites": dict(causes.most_common(5))})
                if cname == "full":
                    print(f"{name:9} {rel[-48:]:48} cases={acc['cases']:4} falsediv={acc['false_div_cases']:3} "
                          f"jcov={acc['matched']/max(1,acc['jcalls']):.2f} pcov={acc['matched']/max(1,acc['pcalls']):.2f}")
    report["examples"] = examples
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/rq2_alignment.json").write_text(json.dumps(report, indent=1, default=str))
    return report


if __name__ == "__main__":
    run()
