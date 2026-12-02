"""Method-level state tracer for a translated Python candidate.

Runs inside the pinned CPython 3.12 container (network off, read-only root).
It reuses the project's guest driver to execute one test case at a time and,
through sys.monitoring, records every function in candidate.py that runs:
arguments, receiver fields on entry/exit, the return value or exception, and
nested calls. Output: JSON list, one {"row", "calls", "truncated"} per case.

Usage (in container): python3 -I /tracer.py  < cases.json
"""
import json
import signal
import sys

MAX_CALLS = 6000
DEPTH = 3
MAX_ELEMS = 40
MAX_STR = 400
CASE_SECONDS = 5
mon = sys.monitoring
TOOL = 3


def snap(v, depth=DEPTH, seen=None):
    seen = seen if seen is not None else set()
    if v is None:
        return {"t": "null"}
    if isinstance(v, bool):
        return {"t": "bool", "v": v}
    if isinstance(v, int):
        return {"t": "int", "v": v if abs(v) < 2 ** 63 else str(v)}
    if isinstance(v, float):
        return {"t": "float", "v": v if v == v and abs(v) != float("inf") else repr(v)}
    if isinstance(v, str):
        out = {"t": "str", "v": v[:MAX_STR]}
        if len(v) > MAX_STR:
            out["cut"] = len(v)
        return out
    if isinstance(v, (bytes, bytearray)):
        return {"t": "bytes", "n": len(v), "v": list(v[:MAX_ELEMS])}
    if isinstance(v, BaseException):
        return {"t": "exc", "cls": type(v).__name__}
    if id(v) in seen:
        return {"t": "cycle", "cls": type(v).__name__}
    if depth <= 0:
        return {"t": "ref", "cls": type(v).__name__}
    seen.add(id(v))
    try:
        if isinstance(v, (list, tuple)):
            return {"t": "list", "n": len(v), "v": [snap(x, depth - 1, seen) for x in v[:MAX_ELEMS]]}
        if isinstance(v, (set, frozenset)):
            items = list(v)[:MAX_ELEMS]
            return {"t": "set", "n": len(v), "v": [snap(x, depth - 1, seen) for x in items]}
        if isinstance(v, dict):
            items = list(v.items())[:MAX_ELEMS]
            return {"t": "map", "v": [[snap(k, depth - 1, seen), snap(x, depth - 1, seen)] for k, x in items]}
        if callable(v) and not hasattr(v, "__dict__"):
            return {"t": "ref", "cls": type(v).__name__}
        fields = {}
        try:
            fields.update(object.__getattribute__(v, "__dict__"))
        except AttributeError:
            pass
        for cls in type(v).__mro__:
            for slot in getattr(cls, "__slots__", ()) if isinstance(getattr(cls, "__slots__", ()), (list, tuple)) else ():
                try:
                    fields[slot] = object.__getattribute__(v, slot)
                except AttributeError:
                    pass
        if not fields and type(v).__module__ != "candidate":
            return {"t": "ref", "cls": type(v).__name__}
        return {"t": "obj", "cls": type(v).__name__,
                "f": {k: snap(x, depth - 1, seen) for k, x in list(fields.items())[:MAX_ELEMS]}}
    except Exception:
        return {"t": "ref", "cls": type(v).__name__}
    finally:
        seen.discard(id(v))


class Recorder:
    def __init__(self):
        self.reset()

    def reset(self):
        self.calls, self.stack, self.count, self.truncated, self.active = [], [], 0, False, False

    def start(self, code, offset):
        if not self.active:
            return
        if (code.co_filename != "candidate.py" or code.co_name.startswith("<") or not code.co_flags & 0x02
                or code.co_flags & 0x20 or code.co_flags & 0x200):
            return mon.DISABLE  # module/class bodies, comprehensions, lambdas, generators
        frame = sys._getframe(1)
        names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
        local = frame.f_locals
        receiver = None
        params = list(names)
        if params and params[0] in ("self", "cls"):
            receiver = local.get(params[0]) if params[0] == "self" else None
            params = params[1:]
        node = {"c": code.co_qualname.rsplit(".", 1)[0] if "." in code.co_qualname else "",
                "m": code.co_name, "q": code.co_qualname, "line": code.co_firstlineno, "k": [],
                "r": None, "x": None}
        attach = self.count < MAX_CALLS and (not self.stack or self.stack[-1][1])
        if attach:
            self.count += 1
            try:
                node["a"] = [snap(local.get(p)) for p in params]
                node["ti"] = snap(receiver) if receiver is not None and code.co_name != "__init__" else {"t": "null"}
            except Exception:
                node["a"], node["ti"] = [], {"t": "null"}
            (self.stack[-1][0]["k"] if self.stack else self.calls).append(node)
        else:
            self.truncated = True
        self.stack.append((node, attach, frame, receiver))

    def finish(self, code, value, exc):
        if not self.active or not self.stack or self.stack[-1][0]["q"] != code.co_qualname:
            return
        node, attach, frame, receiver = self.stack.pop()
        if attach:
            if exc is None:
                node["r"] = snap(value)
            else:
                node["x"] = type(exc).__name__
            node["to"] = snap(receiver) if receiver is not None else {"t": "null"}


def main():
    rec = Recorder()
    mon.use_tool_id(TOOL, "state-tracer")
    mon.register_callback(TOOL, mon.events.PY_START, rec.start)
    mon.register_callback(TOOL, mon.events.PY_RETURN, lambda code, off, val: rec.finish(code, val, None))
    mon.register_callback(TOOL, mon.events.PY_UNWIND, lambda code, off, exc: rec.finish(code, None, exc))
    mon.set_events(TOOL, mon.events.PY_START | mon.events.PY_RETURN | mon.events.PY_UNWIND)

    source = open("/candidate.py", encoding="utf-8").read()
    cases = json.loads(sys.stdin.read())
    contract = open("/runner/commons_cli.json").read()
    driver = compile(open("/runner/guest_driver.py").read(), "guest_driver.py", "exec")
    scenarios = compile(open("/runner/scenarios.py").read(), "scenarios.py", "exec")

    def alarm(signum, frame):
        raise TimeoutError("case time limit")
    signal.signal(signal.SIGALRM, alarm)
    out = []
    real_stdout = sys.stdout
    for case in cases:
        rec.reset()
        scope = {"_source": source, "_cases_json": json.dumps([case]), "_contract_json": contract}
        sys.stdout = sys.stderr
        signal.alarm(CASE_SECONDS)
        try:
            exec(scenarios, scope)
            rec.active = True
            exec(driver, scope)
            rec.active = False
            row = json.loads(scope["_result_json"])[0]
        except TimeoutError:
            rec.active = False
            row = {"id": case["id"], "status": "timeout"}
        except BaseException as exc:  # candidate failed to load or the contract check failed
            rec.active = False
            row = {"id": case["id"], "status": "load_error", "type": type(exc).__name__, "message": str(exc)[:500]}
        finally:
            signal.alarm(0)
            sys.stdout = real_stdout
        rec.stack.clear()
        out.append({"row": row, "calls": rec.calls, "truncated": rec.truncated})
    sys.stdout.write(json.dumps(out, ensure_ascii=True))


if __name__ == "__main__":
    main()
