"""RQ3/RQ4: does the first cross-language state divergence point at the faulty function?

Only development (visible) tests are used, as a developer would have. For each
bug with a known faulty function, each technique produces a ranked list of
Python functions; we report top-1 / top-3 accuracy and the mean rank.

Techniques
  state       our localizer (method-level Java vs Python state), votes over failing tests
  state_io    same, but comparing only arguments/returns (no receiver fields)
  stack       exception origin when the Python run crashed, otherwise the test entry method
  entry       the public method each failing test called (what a test report names)
  ochiai      spectrum-based fault localization over function coverage of passing/failing tests
  random      expected accuracy of picking uniformly among functions run by failing tests
"""
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from . import align, runner
from .subjects import SUBJECTS, row_passes

HERE = Path(__file__).resolve().parent
BUGS = HERE / "results/bugs"


def qnorm(q):
    return q.replace(".<locals>", "") if q else q


def walk(nodes, depth=0, parent=None):
    for n in nodes:
        yield n, depth, parent
        yield from walk(n["k"], depth + 1, n)


def functions_run(calls):
    return {qnorm(n["q"]) for n, _, _ in walk(calls)}


def crash_origin(calls):
    """Deepest function on the exception path (where the exception was raised)."""
    best = None
    for n, d, _ in walk(calls):
        if n.get("x") and not any(k.get("x") for k in n["k"]):
            if best is None or d > best[1]:
                best = (n, d)
    return qnorm(best[0]["q"]) if best else None


def visible_crash_origin(calls):
    """Origin of an exception that escaped to the test (what a traceback would show):
    follow the chain of calls that ended by exception from a top-level call down to the deepest one."""
    for top in calls:
        if not top.get("x"):
            continue
        node = top
        while True:
            raised = [k for k in node["k"] if k.get("x")]
            if not raised:
                return qnorm(node["q"])
            node = raised[-1]
    return None


def step_exception_mismatch(jrow, prow):
    """CLI rows hold one observation per API step; a step that raised in Python but not in Java."""
    je, pe = jrow.get("trace"), prow.get("trace")
    if not isinstance(je, list) or not isinstance(pe, list):
        return False
    for a, b in zip(je, pe):
        if b.get("status") == "exception" and (a.get("status") != "exception" or a.get("type") != b.get("type")):
            return True
    return False


def entry_function(calls):
    """First candidate function the test invoked whose name the API exposes (skips the adapter 'run')."""
    for n in calls:
        if n["m"] != "run":
            return qnorm(n["q"])
        for k in n["k"]:
            return qnorm(k["q"])
    return qnorm(calls[0]["q"]) if calls else None


def rank_votes(votes):
    """Order by vote count, ties by first appearance."""
    order = {}
    for i, v in enumerate(votes):
        order.setdefault(v, i)
    counts = Counter(votes)
    return sorted(counts, key=lambda v: (-counts[v], order[v]))


def ochiai_rank(pt_visible, passed):
    total_fail = sum(1 for ok in passed if not ok)
    ef, ep = Counter(), Counter()
    for trace, ok in zip(pt_visible, passed):
        for f in functions_run(trace["calls"]):
            (ep if ok else ef)[f] += 1
    scores = {f: ef[f] / math.sqrt(total_fail * (ef[f] + ep[f])) for f in set(ef) | set(ep) if ef[f]}
    return scores


def _shuffled_orders(scores, n=400, seed=7):
    import random
    rng = random.Random(seed)
    items = list(scores)
    for _ in range(n):
        rng.shuffle(items)
        yield sorted(items, key=lambda f: -scores[f])  # stable sort keeps the random tie order


def expected_rank(scores, targets):
    """Expected 1-based rank of the best-ranked target, ties broken uniformly at random."""
    if not set(targets) & set(scores):
        return None
    ranks = [min(i + 1 for i, f in enumerate(order) if f in targets) for order in _shuffled_orders(scores)]
    return sum(ranks) / len(ranks)


def topk_prob(scores, targets, k):
    """Probability that a target is within the top k, ties broken uniformly at random."""
    if not set(targets) & set(scores):
        return 0.0
    hits = [any(f in targets for f in order[:k]) for order in _shuffled_orders(scores)]
    return sum(hits) / len(hits)


def ranked_to_scores(ranked):
    return {f: len(ranked) - i for i, f in enumerate(ranked)}


def analyse_bug(subject, bug_dir, cfg_full=align.FULL, cfg_io=align.Config(receiver=False)):
    meta = json.loads((bug_dir / "meta.json").read_text())
    source = (bug_dir / "candidate.py").read_text()
    split = subject.split()
    vis = split["visible"]
    cases = vis + split["holdout"]
    jt = runner.java_trace(cases)[:len(vis)]
    pt = runner.py_trace(source, cases)[:len(vis)]
    passed = [row_passes(j["row"], p["row"]) for j, p in zip(jt, pt)]
    failing = [i for i, ok in enumerate(passed) if not ok]
    target = meta.get("fault_function")
    targets = {target} if target else set(meta.get("fault_functions") or [])
    rows = {}
    votes = defaultdict(list)
    helper_votes = defaultdict(list)
    kinds = Counter()
    first_detail = None
    distances = []
    crashed = 0
    for i in failing:
        j, p = jt[i], pt[i]
        raised = p["row"].get("status") in ("exception", "load_error", "timeout")
        unexpected = (raised and (j["row"].get("status") != "exception" or j["row"].get("type") != p["row"].get("type"))) \
            or step_exception_mismatch(j["row"], p["row"])
        if unexpected:
            crashed += 1  # the failing test's own result is an exception Java does not produce
        for name, cfg in (("state", cfg_full), ("state_io", cfg_io)):
            a = align.Alignment(j["calls"], p["calls"], cfg)
            loc = a.localize()
            blamed, helpers = align.blamed_function(loc)
            kinds[(name, loc[0] if loc else "none")] += 1
            if blamed:
                votes[name].append(qnorm(blamed))
                # one-sided helpers under the blamed call rank after it (weight 1/2 per failing test)
                for h in dict.fromkeys(helpers):
                    helper_votes[name].append(qnorm(h))
            if name == "state" and first_detail is None and loc:
                first_detail = {"case": vis[i]["id"], "kind": loc[0], "blamed": blamed, "helpers": helpers}
        origin = (visible_crash_origin(p["calls"]) or crash_origin(p["calls"])) if unexpected else None
        entry = entry_function(p["calls"])
        if origin:
            votes["stack"].append(origin)
        elif entry:
            votes["stack"].append(entry)
        if entry:
            votes["entry"].append(entry)
        if targets:
            ds = [d for n, d, _ in walk(p["calls"]) if qnorm(n["q"]) in targets]
            if ds:
                distances.append(min(ds))
    result = {"bug": bug_dir.name, "subject": subject.name, "kind": meta["kind"], "op": meta.get("op"),
              "target": sorted(targets) if targets else None, "failing_visible": len(failing), "crashing_failures": crashed,
              "fault_depth": min(distances) if distances else None, "first_state_detail": first_detail,
              "localizer_outcomes": {f"{k[0]}:{k[1]}": v for k, v in kinds.items()}, "techniques": {}}
    run_by_failing = set()
    for i in failing:
        run_by_failing |= functions_run(pt[i]["calls"])
    tech_scores = {}
    for name, v in votes.items():
        counts = Counter(v)
        for h, c in Counter(helper_votes.get(name, [])).items():
            counts[h] = counts.get(h, 0) + 0.5 * c if h not in Counter(v) else counts[h]
        order = {f: i for i, f in reversed(list(enumerate(v + helper_votes.get(name, []))))}
        ranked = sorted(counts, key=lambda f: (-counts[f], order[f]))
        tech_scores[name] = ranked_to_scores(ranked)
    for name in ("state", "state_io", "stack", "entry"):
        tech_scores.setdefault(name, {})
    tech_scores["ochiai"] = ochiai_rank(pt, passed)
    tech_scores["random"] = {f: 1 for f in run_by_failing}
    if targets:
        for name, scores in tech_scores.items():
            result["techniques"][name] = {
                "top1": topk_prob(scores, targets, 1), "top3": topk_prob(scores, targets, 3),
                "rank": expected_rank(scores, targets), "candidates": len(scores),
                "top": sorted(scores, key=lambda f: -scores[f])[:3]}
    else:
        for name, scores in tech_scores.items():
            result["techniques"][name] = {"top": sorted(scores, key=lambda f: -scores[f])[:3], "candidates": len(scores)}
    return result


def main(subjects=("validator", "codec", "cli")):
    out = []
    for name in subjects:
        d = BUGS / name
        if not d.exists():
            continue
        for bug in sorted(p for p in d.iterdir() if p.is_dir()):
            r = analyse_bug(SUBJECTS[name], bug)
            out.append(r)
            t = r["techniques"]
            if r["target"]:
                print(f"{name:9} {bug.name[:40]:40} state={t['state']['top1']:.2f} stack={t['stack']['top1']:.2f} "
                      f"ochiai={t['ochiai']['top1']:.2f} depth={r['fault_depth']} crash={r['crashing_failures']}/{r['failing_visible']}")
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/rq3_localization.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    import sys
    main(tuple(sys.argv[1:]) or ("validator", "codec", "cli"))
