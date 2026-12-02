"""Repair feedback for each experimental arm, built only from development (visible) tests.

  pass_fail   which development tests fail and their inputs (L0)
  output      input, Java's expected result, Python's actual result, traceback if any (L1)
  state       output + the localized cross-language state divergence (ours, L3)
  py_trace    output + the Python call trace of the failing tests, no Java values (LDB-style control)
  raw_pair    output + Java and Python call traces side by side, not aligned or marked (unaligned control)

The two trace controls get a context budget at least as large as the state section, so a
gain for "state" cannot come from simply giving the model more text.
"""
import json

from . import align

MAX_TESTS = 6
STATE_TESTS = 3
TRACE_BUDGET = 6000


def fmt(v, n=60):
    if v is None:
        return "?"
    t = v.get("t")
    if t == "null":
        return "null"
    if t in ("bool", "int", "float"):
        return json.dumps(v["v"])
    if t in ("str", "char"):
        s = repr(v["v"])
        return (s[:n] + "...'") if len(s) > n or "cut" in v else s
    if t in ("arr", "list", "set", "bytes"):
        items = v["v"] if t != "bytes" else [{"t": "int", "v": x} for x in v["v"]]
        body = ", ".join(fmt(x, 20) for x in items[:8])
        more = v.get("n", len(items)) - min(8, len(items))
        return ("{" if t == "set" else "[") + body + (f", ...+{more}" if more > 0 else "") + ("}" if t == "set" else "]")
    if t == "map":
        return "{" + ", ".join(f"{fmt(k, 20)}: {fmt(x, 20)}" for k, x in v["v"][:6]) + ("..." if len(v["v"]) > 6 else "") + "}"
    if t == "obj":
        fields = ", ".join(f"{k}={fmt(x, 20)}" for k, x in list(v["f"].items())[:8])
        return f"{v['cls']}{{{fields}}}"
    if t == "exc":
        return f"<{v['cls']}>"
    return f"<{v.get('cls', t)}>"


def call_text(n, lang):
    args = ", ".join(fmt(a) for a in n.get("a", []))
    name = n["q"] if lang == "py" else f"{n['c']}.{n['m']}"
    out = f"raises {n['x']}" if n.get("x") else f"-> {fmt(n.get('r'))}"
    return f"{name}({args}) {out}"


def trace_text(calls, lang, budget):
    lines, used = [], 0

    def rec(nodes, depth):
        nonlocal used
        for n in nodes:
            line = "  " * depth + call_text(n, lang)
            if used + len(line) > budget:
                return False
            lines.append(line)
            used += len(line) + 1
            if not rec(n["k"], depth + 1):
                return False
        return True
    complete = rec(calls, 0)
    return "\n".join(lines) + ("" if complete else "\n  ... (trace truncated)")


def field_diffs(j, p):
    if not (j and p and j.get("t") == "obj" and p.get("t") == "obj"):
        return []
    pf = {align.field_norm(k): (k, v) for k, v in p["f"].items()}
    out = []
    for k, v in j["f"].items():
        hit = pf.get(align.field_norm(k))
        if hit and align.compare(v, hit[1]) == align.MISMATCH:
            out.append(f"field {hit[0]}: Java {fmt(v)} vs Python {fmt(hit[1])}")
    return out


def state_text(jcalls, pcalls):
    a = align.Alignment(jcalls, pcalls)
    loc = a.localize()
    if loc is None:
        return "No matched method call has different values in Java and Python (the difference is outside the matched calls)."
    kind, pr, path = loc
    jn, pn = pr["j"], pr["p"]
    lines = []
    if path:
        lines.append("call path (Python): " + " > ".join(x["p"]["q"] for x in path))
    if kind == "caller_passes_wrong_input":
        caller = pr["caller"]["q"] if pr["caller"] else "the test adapter"
        lines.append(f"divergent call: {pn['q']} called from {caller}   [Java method: {jn['c']}.{jn['m']}]")
        lines.append("  Java called it with:   (" + ", ".join(fmt(x) for x in jn.get("a", [])) + ")")
        lines.append("  Python called it with: (" + ", ".join(fmt(x) for x in pn.get("a", [])) + ")")
        lines += ["  " + d for d in field_diffs(jn.get("ti"), pn.get("ti"))]
        lines.append(f"verdict: {caller} computed different inputs for this call than the Java code did, "
                     f"so the difference arises in {caller} before this call.")
    else:
        lines.append(f"divergent call: {pn['q']}   [Java method: {jn['c']}.{jn['m']}]")
        same = pr["in"] != align.MISMATCH
        lines.append("  arguments: (" + ", ".join(fmt(x) for x in pn.get("a", [])) + ")" +
                     (" - same values in Java and Python" if same else ""))
        lines.append("  Java result:   " + (f"raises {jn['x']}" if jn.get("x") else fmt(jn.get("r"))))
        lines.append("  Python result: " + (f"raises {pn['x']}" if pn.get("x") else fmt(pn.get("r"))))
        lines += ["  after the call, " + d for d in field_diffs(jn.get("to"), pn.get("to"))]
        agree = [x["p"]["q"] for x in pr["kids"]]
        if agree:
            lines.append("  calls it makes that agree with Java: " + ", ".join(dict.fromkeys(agree)))
        lines.append(f"verdict: inputs agree, and every call it makes agrees with Java, so the difference "
                     f"arises inside {pn['q']}.")
    return "\n".join(lines)


def build(arm, cases, jt, pt, passed):
    failing = [i for i, ok in enumerate(passed) if not ok][:MAX_TESTS]
    if arm == "pass_fail":
        lines = [f"{sum(1 for ok in passed if not ok)} of {len(passed)} development tests fail. Failing tests:"]
        for i in failing:
            lines.append(f"- test {cases[i]['id']}: input {json.dumps(_input(cases[i]), ensure_ascii=True)[:1500]}")
        return "\n".join(lines)
    lines = [f"{sum(1 for ok in passed if not ok)} of {len(passed)} development tests fail."]
    for i in failing:
        row = {k: v for k, v in pt[i]["row"].items() if k != "id"}
        lines.append(f"- test {cases[i]['id']}: input {json.dumps(_input(cases[i]), ensure_ascii=True)[:1500]}\n"
                     f"  expected (Java): {json.dumps(_obs(jt[i]['row']), ensure_ascii=True)[:1500]}\n"
                     f"  actual (Python): {json.dumps(_obs(row), ensure_ascii=True)[:2500]}")
    text = "\n".join(lines)
    if arm == "output":
        return text
    chosen = failing[:STATE_TESTS]
    extra = []
    if arm == "state":
        extra.append("CROSS-LANGUAGE STATE COMPARISON. We recorded, for every method call, its arguments, "
                     "object fields and result while running the Java original and your Python on the same "
                     "failing test, matched the calls by method name, and found the first call whose values differ:")
        for i in chosen:
            extra.append(f"[test {cases[i]['id']}]\n" + state_text(jt[i]["calls"], pt[i]["calls"]))
    elif arm == "py_trace":
        extra.append("PYTHON CALL TRACE of your code on the failing tests (function, arguments, result):")
        for i in chosen:
            extra.append(f"[test {cases[i]['id']}]\n" + trace_text(pt[i]["calls"], "py", TRACE_BUDGET // len(chosen)))
    elif arm == "raw_pair":
        extra.append("CALL TRACES of the Java original and of your Python on the failing tests "
                     "(method, arguments, result):")
        for i in chosen:
            half = TRACE_BUDGET // (2 * len(chosen))
            extra.append(f"[test {cases[i]['id']}] Java:\n" + trace_text(jt[i]["calls"], "java", half) +
                         f"\n[test {cases[i]['id']}] Python:\n" + trace_text(pt[i]["calls"], "py", half))
    else:
        raise ValueError(arm)
    return text + "\n\n" + "\n".join(extra)


def _input(case):
    return {k: v for k, v in case.items() if k not in ("id", "task")}


def _obs(row):
    out = {k: v for k, v in row.items() if k not in ("id",)}
    if "diagnostic" in out:
        out["diagnostic"] = {"message": out["diagnostic"].get("message", "")[:300],
                             "traceback": out["diagnostic"].get("traceback", "")[-1200:]}
    return out


ARMS = ("pass_fail", "output", "state", "py_trace", "raw_pair")
