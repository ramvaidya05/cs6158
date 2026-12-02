"""Cross-language state alignment and divergence localization.

Given the Java call tree and the Python call tree for one test case:

1. Match methods by normalized name (calculateModulus ~ calculate_modulus,
   <init> ~ __init__). A call whose name has no counterpart on the other side
   (a helper that exists in only one language, or an adapter function) is
   "lifted": its own children take its place in the parent's child list. This
   tolerates helpers being inlined or split during translation.
2. Align sibling calls with a longest-common-subsequence over names.
3. Compare the values recorded at each matched call (arguments, receiver fields,
   return value or exception) in a shared normalized domain. Each comparison is
   MATCH, MISMATCH, or UNKNOWN. UNKNOWN never counts as a divergence.
4. Localize: starting from the top, walk matched calls in execution order. If a
   call receives different inputs, blame the Python function that made the call.
   If inputs agree and outputs differ, descend into it. If no callee disagrees,
   blame the call itself.
"""
import math
import re
import sys

sys.setrecursionlimit(30000)  # traces are capped at 6,000 calls, so depth is bounded

MATCH, MISMATCH, UNKNOWN = "match", "mismatch", "unknown"


class Config:
    """Matcher switches, used for the RQ2 ablation. The default is the full matcher."""
    def __init__(self, names="norm", lift=True, values="norm", receiver=True):
        self.names, self.lift, self.values, self.receiver = names, lift, values, receiver

    def label(self):
        return f"names={self.names},lift={self.lift},values={self.values},receiver={self.receiver}"


FULL = Config()


def norm(name):
    if name in ("<init>", "__init__"):
        return "init"
    return re.sub(r"_", "", name).lower()


def key(node, side, cfg=FULL):
    m = node["m"]
    if cfg.names == "exact":
        return (node["c"].rsplit(".", 1)[-1] + ".init") if m in ("<init>", "__init__") else m
    if m in ("<init>", "__init__"):
        cls = node["c"].rsplit(".", 1)[-1] if node.get("c") else ""
        return "init:" + norm(cls)
    return norm(m)


def field_norm(name):
    return re.sub(r"_", "", name).lower()


# ----------------------------------------------------------------- values
def combine(results):
    results = list(results)
    if MISMATCH in results:
        return MISMATCH
    if results and all(r == MATCH for r in results):
        return MATCH
    return UNKNOWN


def _seq_items(v):
    """Element list for Python list/bytes or Java array/list."""
    t = v["t"]
    if t in ("list", "set", "arr"):
        return v["v"], v.get("n", len(v["v"]))
    if t == "bytes":
        return [{"t": "int", "v": x} for x in v["v"]], v.get("n", len(v["v"]))
    return None, None


def utf16(s):
    """Java strings are UTF-16 code units; Python strings are code points. Compare as code units."""
    return s.encode("utf-16-le", "surrogatepass")


def _chars(v):
    """UTF-16 content if v is a string or a sequence of one-char strings (None if truncated)."""
    if v["t"] == "str":
        return (None, None) if "cut" in v else (utf16(v["v"]), None)
    if v["t"] in ("list", "arr"):
        items = v["v"]
        if v.get("n", len(items)) == len(items) and all(i["t"] in ("str", "char") and len(i["v"]) == 1 for i in items):
            return utf16("".join(i["v"] for i in items)), None
    return None, None


SCALAR = {"null", "bool", "int", "float", "str", "char"}


def compare(j, p, depth=0):
    if j is None or p is None:
        return UNKNOWN
    jt, pt = j["t"], p["t"]
    if jt in ("ref", "cycle", "void") or pt in ("ref", "cycle"):
        return UNKNOWN
    if jt == "null" or pt == "null":
        return MATCH if jt == pt else MISMATCH
    if jt == "exc" and pt == "exc":
        return MATCH
    if jt == "bool":
        return (MATCH if j["v"] == p["v"] else MISMATCH) if pt == "bool" else (MISMATCH if pt in SCALAR else UNKNOWN)
    if jt in ("int", "float"):
        if pt in ("int", "float"):
            try:
                return MATCH if math.isclose(float(j["v"]), float(p["v"]), rel_tol=1e-9, abs_tol=1e-9) else MISMATCH
            except (TypeError, ValueError):
                return MATCH if str(j["v"]) == str(p["v"]) else MISMATCH
        if pt == "str" and len(p["v"]) == 1:
            return UNKNOWN
        return MISMATCH if pt in SCALAR else UNKNOWN
    if jt == "char":
        if pt == "str":
            return MATCH if utf16(p["v"]) == utf16(j["v"]) else MISMATCH
        if pt == "int":
            return MATCH if len(j["v"]) == 1 and p["v"] == ord(j["v"]) else MISMATCH
        return MISMATCH if pt in SCALAR else UNKNOWN
    if jt == "str" or (jt == "arr" and j.get("et") == "char"):
        js, jn = _chars(j)
        ps, pn = _chars(p)
        if js is not None and ps is not None:
            return MATCH if js == ps else MISMATCH
        if "cut" in j or "cut" in p:
            return UNKNOWN
        if jt == "str":
            return MISMATCH if pt in SCALAR else UNKNOWN
    if jt == "arr" and j.get("et") == "byte":
        items, n = _seq_items(p)
        if items is None:
            return MISMATCH if pt in SCALAR else UNKNOWN
        if n != j["n"]:
            return MISMATCH
        out = []
        for a, b in zip(j["v"], items):
            if b["t"] != "int":
                out.append(UNKNOWN)
            else:
                out.append(MATCH if (a["v"] & 0xFF) == (b["v"] & 0xFF) else MISMATCH)
        return combine(out) if out else MATCH
    if jt in ("arr", "list", "set"):
        items, n = _seq_items(p)
        if items is None:
            return MISMATCH if pt in SCALAR else UNKNOWN
        if j.get("n", len(j["v"])) != n:
            return MISMATCH
        if jt == "set" or pt == "set":
            return _unordered(j["v"], items, depth)
        return combine(compare(a, b, depth + 1) for a, b in zip(j["v"], items)) if items else MATCH
    if jt == "map":
        if pt != "map":
            return MISMATCH if pt in SCALAR else UNKNOWN
        if len(j["v"]) != len(p["v"]):
            return MISMATCH
        pmap = {_scalar_key(k): v for k, v in p["v"]}
        out = []
        for k, v in j["v"]:
            sk = _scalar_key(k)
            if sk is None:
                out.append(UNKNOWN)
            elif sk not in pmap:
                out.append(MISMATCH)
            else:
                out.append(compare(v, pmap[sk], depth + 1))
        return combine(out) if out else MATCH
    if jt == "obj":
        if pt != "obj":
            return MISMATCH if pt == "null" else UNKNOWN
        pf = {field_norm(k): v for k, v in p["f"].items()}
        out = [compare_field(v, pf[field_norm(k)], depth + 1) for k, v in j["f"].items() if field_norm(k) in pf]
        return combine(out) if out else UNKNOWN
    if jt == "enum":
        return UNKNOWN
    return UNKNOWN


LAZY_FIELDS = True  # rule 2 (tuned on fixtures/commons_cli_v3.py only)


def compare_field(j, p, depth):
    """Object fields: Java often leaves a field null until first use while Python initializes it
    eagerly (or the reverse). A null on exactly one side of a *field* is therefore not evidence."""
    if LAZY_FIELDS and (j["t"] == "null") != (p["t"] == "null"):
        return UNKNOWN
    return compare(j, p, depth)


def _scalar_key(v):
    if v["t"] in ("str", "char"):
        return ("s", v["v"])
    if v["t"] in ("int", "float"):
        return ("n", float(v["v"]))
    if v["t"] == "bool":
        return ("b", v["v"])
    if v["t"] == "null":
        return ("null",)
    return None


def _unordered(a, b, depth):
    remaining = list(b)
    unknown = False
    for x in a:
        for i, y in enumerate(remaining):
            r = compare(x, y, depth + 1)
            if r == MATCH:
                remaining.pop(i)
                break
            if r == UNKNOWN:
                unknown = True
        else:
            if not unknown:
                return MISMATCH
    return UNKNOWN if unknown else MATCH


# ------------------------------------------------------------ call trees
# Python built-in errors that signal a programming slip, and the Java exceptions they stand for.
PY_PROGRAMMING_ERRORS = {
    "IndexError": {"ArrayIndexOutOfBoundsException", "StringIndexOutOfBoundsException", "IndexOutOfBoundsException"},
    "KeyError": set(),
    "AttributeError": {"NullPointerException"},
    "TypeError": {"NullPointerException", "ClassCastException"},
    "NameError": set(), "UnboundLocalError": set(),
    "ZeroDivisionError": {"ArithmeticException"},
    "RecursionError": {"StackOverflowError"},
}


def exceptions_agree(jx, px):
    """Both sides must end the call the same way; a Python programming error only matches its Java analogue."""
    if not jx or not px:
        return MISMATCH
    allowed = PY_PROGRAMMING_ERRORS.get(px)
    if allowed is not None and jx not in allowed:
        return MISMATCH
    return MATCH


def raw_compare(j, p):
    """Naive baseline: the two recorded values must be identical JSON."""
    if j is None or p is None or j.get("t") in ("ref", "cycle", "void") or p.get("t") in ("ref", "cycle"):
        return UNKNOWN
    return MATCH if j == p else MISMATCH


def _cmp(cfg):
    return raw_compare if cfg.values == "raw" else compare


def _empty(v):
    return v.get("t") in ("list", "set", "arr", "bytes", "map") and not v.get("v") and v.get("n", 0) == 0


def compare_arg(j, p, cfg=FULL):
    """Rule 3: Python passes None where Java passes an empty collection (mutable-default idiom)."""
    if cfg.values == "norm" and j and p and {j.get("t"), p.get("t")} & {"null"} and (_empty(j) or _empty(p)):
        return UNKNOWN
    return _cmp(cfg)(j, p)


def compare_inputs(j, p, cfg=FULL):
    cmp = _cmp(cfg)
    ja, pa = j.get("a", []), p.get("a", [])
    out = [compare_arg(x, y, cfg) for x, y in zip(ja, pa)]
    if cfg.receiver:
        if _present(j.get("ti")) and _present(p.get("ti")):
            out.append(cmp(j["ti"], p["ti"]))
    return combine(out) if out else MATCH


def compare_outputs(j, p, cfg=FULL):
    cmp = _cmp(cfg)
    out = []
    if j.get("x") or p.get("x"):
        out.append(exceptions_agree(j.get("x"), p.get("x")))
    else:
        jr = j.get("r")
        if jr is not None and jr.get("t") != "void":
            out.append(cmp(jr, p.get("r")))
    if cfg.receiver and _present(j.get("to")) and _present(p.get("to")):
        out.append(cmp(j["to"], p["to"]))
    return combine(out) if out else UNKNOWN


def _present(v):
    return isinstance(v, dict) and v.get("t") not in (None, "null")


def keys_in(nodes, side, acc=None, cfg=FULL):
    acc = set() if acc is None else acc
    for n in nodes:
        acc.add(key(n, side, cfg))
        keys_in(n["k"], side, acc, cfg)
    return acc


def lifted(nodes, side, shared, parent, cfg=FULL):
    """Children that have a counterpart, with one-sided helpers replaced by their children.
    Each item is (node, real_parent) so blame can name the function that made the call.
    With lifting off, calls without a counterpart are dropped together with their subtrees."""
    out = []
    for n in nodes:
        if key(n, side, cfg) in shared:
            out.append((n, parent))
        elif cfg.lift:
            out.extend(lifted(n["k"], side, shared, n, cfg))
    return out


def lcs(a, b, cfg=FULL):
    ka = [key(x[0], "j", cfg) for x in a]
    kb = [key(x[0], "p", cfg) for x in b]
    n, m = len(a), len(b)
    if n * m > 1_500_000:  # long loops: greedy in-order matching by name
        pairs, i, j = [], 0, 0
        while i < n and j < m:
            if ka[i] == kb[j]:
                pairs.append((i, j)); i += 1; j += 1
            elif ka[i] not in kb[j:j + 50]:
                i += 1
            else:
                j += 1
        return pairs
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        row, nxt = dp[i], dp[i + 1]
        for j in range(m - 1, -1, -1):
            row[j] = nxt[j + 1] + 1 if ka[i] == kb[j] else max(nxt[j], row[j + 1])
    pairs, i, j = [], 0, 0
    while i < n and j < m:
        if ka[i] == kb[j] and dp[i][j] == dp[i + 1][j + 1] + 1:
            pairs.append((i, j)); i += 1; j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return pairs


class Alignment:
    def __init__(self, jcalls, pcalls, cfg=FULL):
        self.cfg = cfg
        self.shared = keys_in(jcalls, "j", cfg=cfg) & keys_in(pcalls, "p", cfg=cfg)
        self.jtotal = sum(1 for _ in _walk(jcalls))
        self.ptotal = sum(1 for _ in _walk(pcalls))
        self.matched = 0
        self.root = self._align(jcalls, pcalls, None, None)

    def _align(self, jkids, pkids, jparent, pparent):
        # Overload delegation (Java parse(a, b) -> parse(a, b, null)) adds a same-name level on one
        # side only. When exactly one side has a same-name child, treat that child as transparent.
        if jparent is not None and pparent is not None and self.cfg.lift:
            jk, pk = key(jparent, "j", self.cfg), key(pparent, "p", self.cfg)
            jsame = any(key(n, "j", self.cfg) == jk for n in jkids)
            psame = any(key(n, "p", self.cfg) == pk for n in pkids)
            if jsame and not psame:
                jkids = _expand_same(jkids, jk, "j", self.cfg)
            elif psame and not jsame:
                pkids = _expand_same(pkids, pk, "p", self.cfg)
        a = lifted(jkids, "j", self.shared, jparent, self.cfg)
        b = lifted(pkids, "p", self.shared, pparent, self.cfg)
        out = []
        for i, k in lcs(a, b, self.cfg):
            jn, _ = a[i]
            pn, preal = b[k]
            self.matched += 1
            out.append({"j": jn, "p": pn, "caller": preal,
                        "in": compare_inputs(jn, pn, self.cfg),
                        "out": compare_outputs(jn, pn, self.cfg),
                        "kids": self._align(jn["k"], pn["k"], jn, pn)})
        return out

    def divergences(self):
        """All matched calls with a definite value mismatch, in execution order."""
        found = []

        def walk(pairs):
            for pr in pairs:
                if pr["in"] == MISMATCH or pr["out"] == MISMATCH:
                    found.append(pr)
                walk(pr["kids"])
        walk(self.root)
        return found

    def localize(self):
        """Return (kind, pair, path) or None when no matched call disagrees."""
        path = []

        def has_divergence(pr):
            return pr["in"] == MISMATCH or pr["out"] == MISMATCH or any(has_divergence(k) for k in pr["kids"])

        def descend(pairs):
            for pr in pairs:
                if pr["in"] == MISMATCH:
                    return ("caller_passes_wrong_input", pr, list(path))
                if pr["out"] == MISMATCH:
                    path.append(pr)
                    found = descend(pr["kids"])
                    return found if found else ("outputs_differ_with_agreeing_callees", pr, list(path))
                if any(has_divergence(k) for k in pr["kids"]):
                    # the final result looks alike (e.g. both raise) but something inside differs
                    path.append(pr)
                    found = descend(pr["kids"])
                    if found:
                        return found
                    path.pop()
            return None
        return descend(self.root)


def _expand_same(nodes, k, side, cfg):
    out = []
    for n in nodes:
        if key(n, side, cfg) == k:
            out.extend(_expand_same(n["k"], k, side, cfg))
        else:
            out.append(n)
    return out


def _walk(nodes):
    for n in nodes:
        yield n
        yield from _walk(n["k"])


def blamed_function(result):
    """Python function (qualified name) the localizer points at, plus one-sided helpers below it."""
    if result is None:
        return None, []
    kind, pr, path = result
    if kind == "caller_passes_wrong_input":
        node = pr["caller"]
        return (node["q"] if node else "<test adapter>"), []
    node = pr["p"]
    helpers = []
    # functions that ran under the blamed call but had no Java counterpart are also suspects
    matched_kids = {id(k["p"]) for k in pr["kids"]}
    for k in node["k"]:
        if id(k) not in matched_kids:
            helpers.append(k["q"])
    return node["q"], helpers
