"""Score a candidate against the Java oracle using the traced run (CPython container)."""
from . import runner
from .subjects import row_passes


def score(subject, source):
    split = subject.split()
    cases = split["visible"] + split["holdout"]
    jt = runner.java_trace(cases)
    pt = runner.py_trace(source, cases)
    nv = len(split["visible"])
    passed = [row_passes(j["row"], p["row"]) for j, p in zip(jt, pt)]
    statuses = {}
    for p in pt:
        statuses[p["row"].get("status")] = statuses.get(p["row"].get("status"), 0) + 1
    return {"visible_pass": sum(passed[:nv]), "visible_total": nv,
            "holdout_pass": sum(passed[nv:]), "holdout_total": len(cases) - nv,
            "full_pass": all(passed), "visible_all": all(passed[:nv]),
            "failing_visible_ids": [c["id"] for c, ok in zip(cases[:nv], passed[:nv]) if not ok],
            "statuses": statuses}, jt, pt, passed
