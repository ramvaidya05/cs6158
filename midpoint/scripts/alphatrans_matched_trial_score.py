"""Select on visible cases, then score fresh translations on the frozen Java rows."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from migration_lab.environment import EnvironmentAgent
from migration_lab.isolation import ContainerExecutor
from migration_lab.storage import save_json, sha256
from scripts.alphatrans_baseline_full import score

def evaluate(directory, stage):
    references = directory.parent / "matched-native-trial-001"
    env = EnvironmentAgent(90, ContainerExecutor())
    runtimes = {"cpython": (env, "cpython"), "graal": (env, "graal")}
    summary = {}
    for library in ("validator", "codec", "csv", "cli"):
        folder = directory / library
        def run(candidate, split):
            frozen = json.loads((references / library / (split + ".json")).read_text())
            return score(runtimes, candidate, frozen["cases"], frozen["reference"],
                         candidate.parent / split)
        initial = folder / "initial/candidate.py"
        if not initial.exists():
            continue
        visible = folder / "initial-visible.json"
        if not visible.exists():
            save_json(visible, run(initial, "ours_visible"))
        if stage == "visible":
            continue
        baseline = json.loads(visible.read_text())
        repair = folder / "repair/candidate.py"
        selected = initial
        if repair.exists():
            proposed = run(repair, "ours_visible")
            if all(proposed[k]["passed"] >= baseline[k]["passed"] for k in runtimes) and any(
                    proposed[k]["passed"] > baseline[k]["passed"] for k in runtimes):
                selected = repair
        save_json(folder/"selection.json", {"selected":selected.parent.name,"sha256":sha256(selected)})
        results = {}
        for path in dict.fromkeys([initial, selected]):
            parts = [baseline if path==initial else proposed,
                     run(path, "ours_holdout"), run(path, "upstream")]
            results[path.parent.name] = {k: {"passed":sum(s[k]["passed"] for s in parts),
                                              "total":sum(s[k]["total"] for s in parts),
                                              "statuses":[s[k]["status"] for s in parts]} for k in runtimes}
        summary[library]={"selected":selected.parent.name,"scores":results}
        save_json(directory/"summary.json", summary)
        print(library,summary[library],flush=True)

if __name__=="__main__":
    evaluate(Path(sys.argv[1]).resolve(), sys.argv[2])
