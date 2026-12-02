"""Cross-language state feedback for the repair loop (integration of state_study RQ1/RQ3).

When a candidate fails development tests, run the Java reference and the Python
candidate on up to three failing cases with method-level tracing, match the calls
across languages, and describe the first method whose values diverge. The text is
appended to the ordinary expected/actual feedback; it never replaces it.

The tracers are in state_study/: a JDI tracer for the trusted Java library on the
host, and a sys.monitoring tracer for the candidate inside the pinned, network-less
CPython container. Only development (visible) cases are traced.
"""
import sys

from .storage import ROOT

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MAX_CASES = 3
HEADER = ("CROSS-LANGUAGE STATE COMPARISON. For each failing development test below, the Java original "
          "and your Python were run with every method call recorded (arguments, object fields, result). "
          "Calls were matched by method name, and this is the first matched call whose values differ:")


def _failing_cases(summary):
    seen, out = set(), []
    for mode in ("cpython", "graal"):
        for failure in summary["runtimes"].get(mode, {}).get("failures", []):
            case = failure.get("case")
            if case and case["id"] not in seen:
                seen.add(case["id"])
                out.append(case)
    return out


def build(summary, candidate_path, test_feedback):
    """Return feedback with an added state section, or the plain feedback when tracing is not possible."""
    from state_study import feedback as state_text, runner
    cases = _failing_cases(summary)[:MAX_CASES]
    if not cases:
        return test_feedback  # load/syntax/runtime errors: nothing to compare
    try:
        jt = runner.java_trace(cases)
        pt = runner.py_trace(candidate_path.read_text(encoding="utf-8"), cases)
    except Exception as exc:  # tracing is advisory; never break the repair loop
        return {"test_results": test_feedback,
                "state_divergence": f"(state comparison unavailable: {type(exc).__name__})"}
    parts = [HEADER]
    for case, j, p in zip(cases, jt, pt):
        parts.append(f"[test {case['id']}]\n" + state_text.state_text(j["calls"], p["calls"]))
    return {"test_results": test_feedback, "state_divergence": "\n".join(parts)}


def warnings(candidate_path, visible_cases, limit=5):
    """Advisory only (gate study: too noisy to reject code). Divergent calls on development cases."""
    from state_study import align, runner
    try:
        jt = runner.java_trace(visible_cases)
        pt = runner.py_trace(candidate_path.read_text(encoding="utf-8"), visible_cases)
    except Exception as exc:
        return {"status": "unavailable", "error": type(exc).__name__}
    flagged, sites = 0, []
    for case, j, p in zip(visible_cases, jt, pt):
        divs = align.Alignment(j["calls"], p["calls"]).divergences()
        if divs:
            flagged += 1
            if len(sites) < limit:
                d = divs[0]
                sites.append({"case": case["id"], "java": f"{d['j']['c']}.{d['j']['m']}", "python": d["p"]["q"],
                              "inputs": d["in"], "outputs": d["out"]})
    return {"status": "computed", "cases_with_divergence": flagged, "cases": len(visible_cases),
            "first_sites": sites,
            "note": "Advisory: includes real hidden differences and known matcher artifacts; not used for selection."}
