"""RQ1/RQ4: does cross-language state feedback improve one-round repair?

Every bug is repaired once under each feedback arm (same model, same starting
code, same instructions, same Java source). Success = the repaired module passes
every development and held-out case. Held-out cases never enter a prompt.

  python -m state_study.rq1_repair --dry-run          # build prompts, no model calls
  python -m state_study.rq1_repair --subjects validator codec cli
"""
import argparse
import concurrent.futures as cf
import json
from pathlib import Path

from . import feedback, runner
from .evaluate import score
from .subjects import SUBJECTS, row_passes

HERE = Path(__file__).resolve().parent
BUGS = HERE / "results/bugs"
OUT = HERE / "results/rq1"

REPAIR_RULE = ("REPAIR TASK: the Python module below is a translation of the Java code above, but it fails "
               "some development tests. Return the complete corrected Python module. Fix the general behavior "
               "so it matches Java; do not special-case test inputs. Keep the same structure and names.")


def repair_prompt(subject, source, fb):
    return "\n\n".join([subject.translate_prompt(), REPAIR_RULE, "CURRENT PYTHON MODULE:\n" + source,
                        "DEVELOPMENT TEST FEEDBACK:\n" + fb])


def bug_list(subjects, limit):
    """Bugs alternate across subjects so a run cut short by quota stays balanced."""
    per = []
    for name in subjects:
        d = BUGS / name
        if d.exists():
            per.append([(name, b) for b in sorted(p for p in d.iterdir() if p.is_dir())][:limit])
    out = []
    for i in range(max((len(x) for x in per), default=0)):
        out += [x[i] for x in per if i < len(x)]
    return out


def prepare(name, bug):
    subject = SUBJECTS[name]
    source = (bug / "candidate.py").read_text()
    split = subject.split()
    vis = split["visible"]
    cases = vis + split["holdout"]
    jt = runner.java_trace(cases)[:len(vis)]
    pt = runner.py_trace(source, cases)[:len(vis)]
    passed = [row_passes(j["row"], p["row"]) for j, p in zip(jt, pt)]
    return subject, source, {arm: repair_prompt(subject, source, feedback.build(arm, vis, jt, pt, passed))
                             for arm in feedback.ARMS}


def run_one(name, bug, arm, prompt):
    from . import llm
    target = OUT / name / bug.name / arm
    if (target / "result.json").exists():
        return json.loads((target / "result.json").read_text())
    # all arms of one bug must use the same model (paired comparison)
    for other in (OUT / name / bug.name).glob("*/result.json"):
        used = json.loads(other.read_text())["call"].get("model")
        if used != llm.MODEL:
            return {"subject": name, "bug": bug.name, "arm": arm, "outcome": f"skipped (bug started on {used})", "call": {}}
    code, record = llm.generate(prompt, f"rq1/{name}/{bug.name}/{arm}")  # may raise QuotaExhausted
    result = {"subject": name, "bug": bug.name, "arm": arm, "call": record}
    if code is None:
        result.update(outcome="no_candidate")
    else:
        s = score(SUBJECTS[name], code)[0]
        result.update(outcome="full_pass" if s["full_pass"] else ("visible_pass_only" if s["visible_all"] else "fails_visible"),
                      score={k: s[k] for k in ("visible_pass", "visible_total", "holdout_pass", "holdout_total", "statuses")})
    target.mkdir(parents=True, exist_ok=True)
    (target / "result.json").write_text(json.dumps(result, indent=1))
    if code is not None:
        (target / "candidate.py").write_text(code)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subjects", nargs="+", default=["validator", "codec", "cli"])
    ap.add_argument("--limit", type=int, default=25, help="bugs per subject")
    ap.add_argument("--arms", nargs="+", default=list(feedback.ARMS))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    jobs = []
    sizes = {}
    for n, (name, bug) in enumerate(bug_list(a.subjects, a.limit)):
        subject, source, prompts = prepare(name, bug)
        d = OUT / name / bug.name
        d.mkdir(parents=True, exist_ok=True)
        rot = n % len(a.arms)  # rotate arm order per bug
        for arm in a.arms[rot:] + a.arms[:rot]:
            (d / f"prompt-{arm}.txt").write_text(prompts[arm])
            sizes.setdefault((name, arm), []).append(len(prompts[arm]))
            jobs.append((name, bug, arm, prompts[arm]))
    for (name, arm), v in sorted(sizes.items()):
        print(f"{name:9} {arm:10} prompts={len(v):3} mean_chars={sum(v)/len(v):9.0f}")
    if a.dry_run:
        return
    from .llm import QuotaExhausted
    done = 0
    try:
        for job in jobs:  # sequential: free-tier per-minute limits
            r = run_one(*job)
            done += 1
            print(r["subject"], r["bug"], r["arm"], r["outcome"], r.get("call", {}).get("status"), flush=True)
    except QuotaExhausted as exc:
        print(f"STOPPED after {done} of {len(jobs)} jobs: {exc}", flush=True)


if __name__ == "__main__":
    main()
