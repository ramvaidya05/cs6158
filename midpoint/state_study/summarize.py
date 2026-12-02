"""Aggregate RQ2/RQ3 (and RQ1 if run) results into results/summary.json and printable tables."""
import json
import math
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE / "results"
TECHS = ("state", "state_io", "stack", "entry", "ochiai", "random")


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value for discordant counts b (A only) and c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def rq2():
    data = json.loads((R / "rq2_alignment.json").read_text())
    agg = defaultdict(lambda: defaultdict(float))
    for row in data["rows"]:
        for group in (row["subject"], "all"):
            a = agg[(group, row["config"])]
            for k in ("cases", "false_div_cases", "jcalls", "pcalls", "matched", "decisive", "comparisons"):
                a[k] += row[k]
            a["translations"] += 1
    table = []
    for (group, cfg), a in sorted(agg.items()):
        table.append({"subject": group, "config": cfg, "translations": int(a["translations"]),
                      "cases": int(a["cases"]), "false_divergence_cases": int(a["false_div_cases"]),
                      "false_divergence_rate": a["false_div_cases"] / a["cases"],
                      "java_coverage": a["matched"] / max(1, a["jcalls"]),
                      "python_coverage": a["matched"] / max(1, a["pcalls"]),
                      "decisive_rate": a["decisive"] / max(1, a["comparisons"])})
    return {"table": table, "skipped": data.get("skipped_not_fully_correct", []),
            "per_translation_full": [r for r in data["rows"] if r["config"] == "full"]}


def rq3():
    data = json.loads((R / "rq3_localization.json").read_text())
    groups = defaultdict(list)
    for r in data:
        if not r["target"]:
            continue
        kind = "injected" if r["kind"] == "injected" else "natural"
        for g in (f"{r['subject']}/{kind}", f"all/{kind}"):
            groups[g].append(r)
    table = []
    for g, rs in sorted(groups.items()):
        row = {"group": g, "bugs": len(rs)}
        for t in TECHS:
            row[f"{t}_top1"] = mean(r["techniques"][t]["top1"] for r in rs if t in r["techniques"])
            row[f"{t}_top3"] = mean(r["techniques"][t]["top3"] for r in rs if t in r["techniques"])
        table.append(row)
    # RQ4 slices over injected bugs
    slices = defaultdict(list)
    for r in data:
        if r["kind"] != "injected" or not r["target"]:
            continue
        crash = "crashes" if r["crashing_failures"] == r["failing_visible"] else (
            "silent" if r["crashing_failures"] == 0 else "mixed")
        depth = r["fault_depth"]
        dbin = "depth<=1" if depth is not None and depth <= 1 else ("depth=2" if depth == 2 else "depth>=3")
        for key in (f"symptom:{crash}", f"fault_depth:{dbin}", f"operator:{r['op']}"):
            slices[key].append(r)
    slice_table = []
    for k, rs in sorted(slices.items()):
        row = {"slice": k, "bugs": len(rs)}
        for t in TECHS:
            row[f"{t}_top1"] = mean(r["techniques"][t]["top1"] for r in rs)
        slice_table.append(row)
    # Paired comparison state vs stack on top-1 (injected bugs, deterministic winners only)
    inj = [r for r in data if r["kind"] == "injected" and r["target"]]
    paired = {}
    for other in ("stack", "entry", "ochiai", "state_io"):
        b = sum(1 for r in inj if r["techniques"]["state"]["top1"] >= 0.999 and r["techniques"][other]["top1"] <= 0.001)
        c = sum(1 for r in inj if r["techniques"][other]["top1"] >= 0.999 and r["techniques"]["state"]["top1"] <= 0.001)
        paired[other] = {"state_only_correct": b, "other_only_correct": c, "mcnemar_p": mcnemar_exact(b, c)}
    outcomes = defaultdict(int)
    for r in inj:
        for k, v in r["localizer_outcomes"].items():
            if k.startswith("state:"):
                outcomes[k[6:]] += v
    return {"table": table, "rq4_slices": slice_table, "paired_top1_vs_state": paired,
            "state_localizer_outcomes_over_failing_tests": dict(outcomes)}


def rq1():
    base = R / "rq1"
    if not base.exists():
        return None
    rows = [json.loads(p.read_text()) for p in base.glob("*/*/*/result.json")]
    if not rows:
        return None
    by = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        by[r["subject"]][r["bug"]][r["arm"]] = r["outcome"]
    arms = sorted({r["arm"] for r in rows})
    table = []
    for subj in sorted(by) + ["all"]:
        bugs = [b for s in by for b in by[s].values()] if subj == "all" else list(by[subj].values())
        row = {"subject": subj, "bugs": len(bugs)}
        for arm in arms:
            done = [b[arm] for b in bugs if arm in b]
            row[arm] = f"{sum(o == 'full_pass' for o in done)}/{len(done)}"
        table.append(row)
    allbugs = [b for s in by for b in by[s].values()]
    paired = {}
    for other in arms:
        if other == "state":
            continue
        both = [b for b in allbugs if "state" in b and other in b]
        bb = sum(1 for x in both if x["state"] == "full_pass" and x[other] != "full_pass")
        cc = sum(1 for x in both if x[other] == "full_pass" and x["state"] != "full_pass")
        paired[other] = {"state_only": bb, "other_only": cc, "pairs": len(both), "mcnemar_p": mcnemar_exact(bb, cc)}
    return {"table": table, "paired_vs_state": paired}


def main():
    out = {}
    if (R / "rq2_alignment.json").exists():
        out["rq2"] = rq2()
    if (R / "rq3_localization.json").exists():
        out["rq3"] = rq3()
    r1 = rq1()
    if r1:
        out["rq1"] = r1
    (R / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:12000])


if __name__ == "__main__":
    main()
