"""Idea 2: a state-divergence acceptance gate.

A candidate passes the gate if, on the development tests, it shows no matched call
whose values diverge from Java where the reference translation it replaces did not.

Part A (hits): mutants that pass every development AND held-out test. Tests cannot
see them. How many does the gate flag, and is the flagged difference real?
Part B (false rejects): swap one correct translation for another correct one. Any
"new divergence" here would wrongly reject a correct candidate.
"""
import itertools
import json
from pathlib import Path

from . import align, mutate, runner
from .evaluate import score
from .subjects import ROOT, SUBJECTS, row_passes

HERE = Path(__file__).resolve().parent
OUT = HERE / "results/gate_study.json"
SCREENS = [  # (subject, base translation, screened, seed) exactly as used to build the bug sets
    ("validator", "translations/commons_validator_luhn.py", 70, 6158),
    ("codec", "translations/commons_codec_hex.py", 45, 6158),
    ("cli", "state_study/results/correct/cli/nat-8c3c097458.py", 45, 11),
    ("cli", "state_study/results/correct/cli/nat-2e8e2d70df.py", 45, 12),
    ("cli", "state_study/results/correct/cli/nat-c92643d270.py", 45, 2026),
]


def signatures(jt, pt, n):
    """Per development case: the set of divergent matched calls (java method, python function, side)."""
    out = []
    for j, p in zip(jt[:n], pt[:n]):
        sig = set()
        for d in align.Alignment(j["calls"], p["calls"]).divergences():
            side = "in" if d["in"] == align.MISMATCH else "out"
            sig.add((f"{d['j']['c']}.{d['j']['m']}", d["p"]["q"].replace(".<locals>", ""), side))
        out.append(sig)
    return out


def new_divergences(base_sig, cand_sig):
    return [(i, sorted(c - b)) for i, (b, c) in enumerate(zip(base_sig, cand_sig)) if c - b]


def part_a():
    rows = []
    for subject_name, base_rel, screen, seed in SCREENS:
        subject = SUBJECTS[subject_name]
        split = subject.split()
        nv = len(split["visible"])
        cases = split["visible"] + split["holdout"]
        jt = runner.java_trace(cases)
        base = mutate.baseline_source((ROOT / base_rel).read_text())
        base_sig = signatures(jt, runner.py_trace(base, cases), nv)
        chosen = mutate.sample(list(mutate.mutants((ROOT / base_rel).read_text())), screen, seed)
        for i, m in enumerate(chosen):
            s, _, pt, passed = score(subject, m["source"])
            if not all(passed):
                continue  # tests already catch it
            new = new_divergences(base_sig, signatures(jt, pt, nv))
            rows.append({"subject": subject_name, "base": base_rel, "index": i, "op": m["op"],
                         "function": m["function"], "line": m["line"], "flagged": bool(new),
                         "cases_flagged": len(new), "first": [(split["visible"][c]["id"], d) for c, d in new[:3]],
                         "source": m["source"]})
            print(subject_name, i, m["op"], m["function"], "FLAGGED" if new else "-", flush=True)
    return rows


def part_b():
    rows = []
    for subject_name in ("cli", "validator"):
        from .rq2_alignment import correct_translations
        subject = SUBJECTS[subject_name]
        split = subject.split()
        nv = len(split["visible"])
        cases = split["visible"] + split["holdout"]
        jt = runner.java_trace(cases)
        sigs = {rel: signatures(jt, runner.py_trace(text, cases), nv)
                for rel, text in correct_translations(subject_name).items()}
        for a, b in itertools.permutations(sorted(sigs), 2):
            new = new_divergences(sigs[a], sigs[b])
            rows.append({"subject": subject_name, "current": a, "replacement": b, "rejected": bool(new),
                         "cases": len(new), "first": new[:2]})
    return rows


def main():
    a = part_a()
    b = part_b()
    OUT.write_text(json.dumps({"part_a_test_passing_mutants": a, "part_b_correct_swaps": b}, indent=1, default=list))
    print("A: flagged", sum(r["flagged"] for r in a), "of", len(a))
    print("B: rejected", sum(r["rejected"] for r in b), "of", len(b))


if __name__ == "__main__":
    main()
