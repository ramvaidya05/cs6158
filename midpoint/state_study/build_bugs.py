"""Build the bug set: injected mutants (known faulty function) and natural failing translations.

Outputs results/bugs/<subject>/<bug-id>/{candidate.py, meta.json}.
Natural bugs come from candidates archived by earlier project runs (no new model calls).
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

from . import mutate
from .evaluate import score
from .subjects import ROOT, SUBJECTS

HERE = Path(__file__).resolve().parent
OUT = HERE / "results/bugs"


def save_bug(subject, bug_id, source, meta):
    d = OUT / subject / bug_id
    d.mkdir(parents=True, exist_ok=True)
    (d / "candidate.py").write_text(source)
    (d / "meta.json").write_text(json.dumps(meta, indent=1))


def build_mutants(subject_name, base_path, screen, keep, seed):
    subject = SUBJECTS[subject_name]
    base = Path(base_path).read_text()
    normalized = mutate.baseline_source(base)
    base_score = score(subject, normalized)[0]
    if not base_score["full_pass"]:
        raise SystemExit(f"Base translation {base_path} does not pass every case: {base_score}")
    pool = list(mutate.mutants(base))
    chosen = mutate.sample(pool, screen, seed)
    kept, log = 0, []
    for i, m in enumerate(chosen):
        s = score(subject, m["source"])[0]
        status = "killed_visible" if not s["visible_all"] else ("killed_holdout_only" if not s["full_pass"] else "survived")
        log.append({"op": m["op"], "function": m["function"], "line": m["line"], "status": status,
                    "visible_pass": s["visible_pass"], "holdout_pass": s["holdout_pass"], "statuses": s["statuses"]})
        if status == "killed_visible" and kept < keep:
            bug_id = f"mut-{Path(base_path).stem}-{i:03d}-{m['op']}"
            save_bug(subject_name, bug_id, m["source"], {
                "kind": "injected", "subject": subject_name, "base": str(base_path), "op": m["op"],
                "fault_function": m["function"], "fault_line": m["line"], "score": s})
            kept += 1
    summary = {"subject": subject_name, "base": str(base_path), "pool": len(pool), "screened": len(chosen),
               "kept": kept, "log": log}
    (OUT / subject_name).mkdir(parents=True, exist_ok=True)
    (OUT / subject_name / f"screen-{Path(base_path).stem}.json").write_text(json.dumps(summary, indent=1))
    return summary


def classify(text):
    if re.search(r"class\s+DefaultParser", text):
        return "cli"
    if re.search(r"def run\(\s*operation\s*,\s*data\s*,\s*lower", text):
        return "codec"
    if re.search(r"def run\(\s*operation\s*,\s*data\s*[\),:]", text) and ("luhn" in text.lower() or "modulus" in text.lower()):
        return "validator"
    return None


def archived_candidates():
    seen = {}
    for path in sorted(ROOT.glob("evidence/**/candidate*.py")) + sorted(ROOT.glob("runs/**/candidate*.py")):
        rel = str(path.relative_to(ROOT))
        if "replay" in rel or "fixture" in rel:
            continue  # hand-authored replay fixtures are not model output
        text = path.read_text(errors="replace")
        h = hashlib.sha256(text.encode()).hexdigest()
        subj = classify(text)
        if subj and h not in seen:
            seen[h] = (subj, rel, text)
    return seen


def build_natural():
    results = []
    for h, (subj, rel, text) in archived_candidates().items():
        s = score(SUBJECTS[subj], text)[0]
        entry = {"subject": subj, "source_path": rel, "sha256": h, **{k: s[k] for k in (
            "visible_pass", "visible_total", "holdout_pass", "holdout_total", "full_pass", "visible_all", "statuses")}}
        results.append(entry)
        if not s["visible_all"]:
            save_bug(subj, "nat-" + h[:10], text, {"kind": "natural", **entry})
        else:
            d = HERE / "results/correct" / subj
            d.mkdir(parents=True, exist_ok=True)
            (d / f"nat-{h[:10]}.py").write_text(text)
            (d / f"nat-{h[:10]}.json").write_text(json.dumps(entry, indent=1))
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/natural_screen.json").write_text(json.dumps(results, indent=1))
    return results


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["mutants", "natural"])
    ap.add_argument("--subject")
    ap.add_argument("--base")
    ap.add_argument("--screen", type=int, default=60)
    ap.add_argument("--keep", type=int, default=25)
    ap.add_argument("--seed", type=int, default=6158)
    a = ap.parse_args()
    if a.mode == "mutants":
        r = build_mutants(a.subject, a.base, a.screen, a.keep, a.seed)
        print(json.dumps({k: v for k, v in r.items() if k != "log"}))
    else:
        from collections import Counter
        r = build_natural()
        print(Counter((x["subject"], x["visible_all"], x["full_pass"]) for x in r))


EXCLUDED_RUNS = ("20261129T185758Z-experiment-feb0ed13",)  # Docker fixture replay: planted candidates, no model call


def _functions(text):
    import ast
    out = {}
    def visit(node, prefix):
        for child in getattr(node, "body", []):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + child.name
                out[q] = ast.dump(child)
                visit(child, q + ".")
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + ".")
    try:
        visit(ast.parse(text), "")
    except SyntaxError:
        return None
    return out


def annotate_natural():
    """Drop unusable natural bugs and attach repair-diff ground truth where a later attempt fully passes."""
    import shutil
    screen = json.loads((HERE / "results/natural_screen.json").read_text())
    passing = {x["source_path"] for x in screen if x["full_pass"]}
    kept, dropped = [], []
    for x in screen:
        bug_dir = OUT / x["subject"] / ("nat-" + x["sha256"][:10])
        correct = HERE / "results/correct" / x["subject"] / ("nat-" + x["sha256"][:10])
        if any(r in x["source_path"] for r in EXCLUDED_RUNS):
            shutil.rmtree(bug_dir, ignore_errors=True)
            for suffix in (".py", ".json"):
                Path(str(correct) + suffix).unlink(missing_ok=True)
            dropped.append((x["source_path"], "fixture replay"))
            continue
        if x["full_pass"] or not bug_dir.exists():
            continue
        if set(x["statuses"]) <= {"load_error", "syntax_error", "execution_error", "timeout"}:
            shutil.rmtree(bug_dir)
            dropped.append((x["source_path"], "never executes (load/syntax error)"))
            continue
        # Ground truth from the project's own later repair: the functions changed by the first
        # later attempt in the same trial that passes every case.
        p = Path(x["source_path"])
        trial = p.parents[3] if p.parent.parent.name == "attempts" else p.parent
        later = sorted(q for q in passing if q.startswith(str(trial)) and q > x["source_path"])
        meta = json.loads((bug_dir / "meta.json").read_text())
        if later:
            before = _functions((ROOT / x["source_path"]).read_text())
            after = _functions((ROOT / later[0]).read_text())
            if before is not None and after is not None:
                changed = sorted(q for q in set(before) | set(after) if before.get(q) != after.get(q))
                meta.update(repair_reference=later[0], fault_functions=changed)
        (bug_dir / "meta.json").write_text(json.dumps(meta, indent=1))
        kept.append((x["source_path"], meta.get("fault_functions")))
    (HERE / "results/natural_annotation.json").write_text(json.dumps({"kept": kept, "dropped": dropped}, indent=1))
    return kept, dropped
