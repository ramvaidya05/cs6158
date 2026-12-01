"""Generate one matched trial per library with an optional visible-feedback repair."""
import argparse
import json
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from migration_lab.backends import GeminiBackend
from migration_lab.budget import SpendBudget
from migration_lab.credentials import validate_key
from migration_lab.csv_context import compact_java, SEMANTIC_GUIDANCE
from migration_lab.storage import ROOT, save_json
from migration_lab import cli_task, csv_task
from scripts import validator_luhn_pilot, codec_hex_pilot
from scripts.alphatrans_matched_sources import prepare, CACHE

def question(lib, files):
    if lib=="validator":
        header=validator_luhn_pilot.prompt().split("Pinned Java source:")[0].replace("1.9.0","1.7")
    elif lib=="codec":
        header=codec_hex_pilot.prompt().split("Pinned Java excerpt")[0].replace("1.22.1","1.16")
    else:
        task=cli_task if lib=="cli" else csv_task
        spec={k:v for k,v in task.contract().items() if k not in ("source_artifact","source_files","dependency_analysis")}
        header=task.prompt().split("CONTRACT:")[0].replace("1.9.0","1.5.0")+"CONTRACT:\n"+json.dumps(spec)
        if lib=="csv": header+="\n"+SEMANTIC_GUIDANCE
    return header+"\nImplement the public contract using these prepared Java sources with numbered overloads:\n"+"\n".join(
        name+"\n"+compact_java((CACHE/"java"/lib/name).read_text()) for name in sorted(files) if name!="package-info.java")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--repair",action="store_true")
    args=parser.parse_args()
    files=prepare()
    if not os.getenv("GEMINI_API_KEY"):
        for line in (ROOT/".env").read_text().splitlines():
            k,_,v=line.partition("=")
            if k.strip()=="GEMINI_API_KEY":
                os.environ[k.strip()]=validate_key(v.strip().strip("\"'"),"gemini")
    for lib,sources in files.items():
        folder=args.directory/lib/("repair" if args.repair else "initial")
        if (folder/"candidate.py").exists():continue
        prompt=question(lib,sources)
        if args.repair:
            visible=json.loads((folder.parent/"initial-visible.json").read_text())
            if all(r["passed"]==r["total"] for r in visible.values()):continue
            feedback={k:{"failures":v["failures"][:5],"detail":v["detail"]} for k,v in visible.items()}
            prompt+="\nPrevious candidate:\n"+(folder.parent/"initial/candidate.py").read_text()+"\nVisible execution feedback:\n"+json.dumps(feedback)
        save_json(folder/"prompt.json",{"prompt":prompt})
        backend=GeminiBackend("gemini-3.5-flash","low",SpendBudget(.65,1.5,9,folder/"spend.json"))
        try:
            result=backend.generate(lib,int(args.repair),prompt,max_output_tokens=12288,timeout=180)
        except Exception as exc:
            save_json(folder/"error.json",{"message":str(exc)})
            print(lib,str(exc),flush=True)
            continue
        save_json(folder/"response.json",result)
        (folder/"candidate.py").write_text(result["code"])
        print(lib,"generated",flush=True)
