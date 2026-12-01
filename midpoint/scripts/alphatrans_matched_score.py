"""Score native AlphaTrans and archived project outputs on identical exact-snapshot Java rows."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from migration_lab.isolation import docker
from migration_lab.storage import ROOT, save_json, sha256
from scripts.alphatrans_baseline import PROJECTS, WRAPPERS, RECOMPOSED
from scripts.alphatrans_baseline_full import CLI_ADAPTER, observation_equal
from scripts.alphatrans_matched_oracle import ARCHIVE

def adapter(lib):
    pkg=PROJECTS[lib]["package"]
    imports=[]
    for module in PROJECTS[lib]["roots"]:
        cls=module.split(".")[-1]
        imports.append(f"from {pkg}.{module} import {cls}"+(f" as AT_{cls}" if lib=="cli" else ""))
    if lib=="validator":
        imports.append(f"from {pkg}.routines.checkdigit.CheckDigitException import CheckDigitException")
    if lib=="codec":imports.append(f"from {pkg}.DecoderException import DecoderException")
    if lib=="csv":imports.extend(["import io",f"from {pkg}.CSVFormat import Builder"])
    body=CLI_ADAPTER if lib=="cli" else WRAPPERS[lib]
    if lib=="csv":body=body.replace("printRecord1(","printRecord0(").replace("setDelimiter1(","setDelimiter0(")
    return "import sys\nsys.path.insert(0,'/package')\n"+"\n".join(imports)+"\n"+body

def main(out):
    image=json.loads((ROOT/".cache/container-images.json").read_text())["images"]["cpython"]["id"]
    old=json.loads((ARCHIVE/"summary.json").read_text())
    summary={"image":image,"libraries":{}}
    for lib,spec in PROJECTS.items():
        directory=out/lib
        splits={s:json.loads((directory/(s+".json")).read_text()) for s in ("ours_visible","ours_holdout","upstream")}
        native=directory/"native-adapter.py"
        native.write_text(adapter(lib))
        candidates={"alphatrans_native":[native]}
        for arm,runs in old["libraries"][lib]["scores"].items():
            if arm.startswith("ours_") or arm=="alphatrans_loadfix":
                candidates[arm]=[ROOT/r["candidate"] for r in runs]
        results={}
        cache={}
        for arm,paths in candidates.items():
            results[arm]=[]
            for trial,path in enumerate(paths):
                digest=sha256(path)
                if digest in cache:
                    results[arm].append(dict(cache[digest],candidate=str(path.relative_to(ROOT))))
                    continue
                result={"candidate":str(path.relative_to(ROOT)),"sha256":digest,"splits":{}}
                for split,suite in splits.items():
                    cases=suite["cases"]
                    cmd=["run","--rm","-i","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--pids-limit=64","--memory=512m","--cpus=1","-v",f"{path}:/candidate.py:ro"]
                    if arm=="alphatrans_native":
                        cmd+=["-v",f"{RECOMPOSED/spec['project']}:/package:ro"]
                    proc=docker(cmd+[image,"/candidate.py"],data=json.dumps(cases),timeout=60)
                    rows=[]; detail=""
                    if proc["exit_code"]:
                        detail=proc["stderr"].strip()
                        if (arm!="alphatrans_native" or "/package/src/" not in detail) and (arm!="alphatrans_loadfix" or "NotImplementedError: CommandLine is protected" not in detail):
                            raise RuntimeError(detail)
                    else:
                        rows=json.loads(proc["stdout"])
                        assert [r["id"] for r in rows]==[c["id"] for c in cases]
                    failed=[c["id"] for c,e,a in zip(cases,suite["reference"],rows) if not observation_equal(e,a,c["task"])]
                    metrics={"eligible":len(cases),"executed":len(rows),"passed":len(rows)-len(failed),"blocked":len(cases)-len(rows),"failed":len(failed)}
                    save_json(directory/"scores"/arm/str(trial)/(split+".json"),dict(metrics,rows=rows,failed_ids=failed,detail=detail))
                    result["splits"][split]=metrics
                result["total"]={k:sum(m[k] for m in result["splits"].values()) for k in metrics}
                cache[digest]=result
                results[arm].append(result)
                print(lib,arm,trial,result["total"],flush=True)
        summary["libraries"][lib]=results
        save_json(out/"scores.json",summary)

if __name__=="__main__":main(Path(sys.argv[1]).resolve())
