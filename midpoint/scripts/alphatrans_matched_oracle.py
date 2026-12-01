"""Replay study inputs against the prepared Java classes. Adapt evaluator calls to numbered overloads."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import alphatrans_baseline_full as base
from scripts.alphatrans_matched_sources import prepare, CACHE
from migration_lab.process import execute
from migration_lab.storage import ROOT, save_json
from tempfile import TemporaryDirectory

ARCHIVE=ROOT/"evidence/20261201T005851Z-alphatrans-baseline-full-cac21a2b"
NAMES={"cli":"CliScenario","csv":"CsvScenario","codec":"CodecHexScenario","validator":"ValidatorScenario"}
ADAPTERS={
"cli":{"new Option(a.get(0).asText(), a.get(1).asText(), a.get(2).asBoolean(), a.get(3).asText())":"new Option(0, a.get(0).asText(), a.get(1).asText(), a.get(3).asText(), a.get(2).asBoolean(), null)",
"new DefaultParser(a.get(0).asBoolean())":"new DefaultParser(0, a.get(0).asBoolean(), null)",
"option.getValue(":"option.getValue0(","options.addOption(":"options.addOption0(","parser.parse(":"parser.parse1(","command.hasOption(":"command.hasOption2(","command.getOptionValue(":"command.getOptionValue4(","command.getOptionValues(":"command.getOptionValues2("},
"codec":{"Hex.decodeHex(":"Hex.decodeHex2(","Hex.encodeHexString(":"Hex.encodeHexString1("},
"csv":{"builder.setDelimiter(":"builder.setDelimiter0(","builder.setQuote(":"builder.setQuote1(","builder.setEscape(":"builder.setEscape1(","builder.setRecordSeparator(":"builder.setRecordSeparator1(","CSVParser.parse(":"CSVParser.parse4(","printer.printRecord(":"printer.printRecord0("},
"validator":{}}

def run(out):
    save_json(out/"source-manifest.json",prepare())
    cp=str(ROOT/"java/target/classes")+":"+(ROOT/"java/target/classpath.txt").read_text().strip()
    for lib,name in NAMES.items():
        directory=out/lib
        path=ROOT/"java/src/main/java/lab"/(name+".java")
        adapter=path.read_text()
        for old,new in ADAPTERS[lib].items():
            assert old in adapter
            adapter=adapter.replace(old,new)
        directory.mkdir(parents=True,exist_ok=True)
        path=directory/(name+".java")
        path.write_text(adapter)
        files=sorted((CACHE/"java"/lib).glob("*.java"))
        with TemporaryDirectory() as classes:
            result=execute(["javac","-cp",cp,"-d",classes,*files,path],timeout=90)
            if result["exit_code"]:raise RuntimeError(result["stderr"])
            for split in ("ours_visible","ours_holdout","upstream"):
                p=ARCHIVE/"scores"/lib/"ours_one_shot/0"/split/"cpython312/inputs.json"
                cases=json.loads(p.read_text())
                if lib=="cli" and split=="upstream":cases=base.upstream_cli()
                result=execute(["java","-cp",classes+":"+cp,"lab.Harness","reference"],data=json.dumps(cases))
                if result["exit_code"]:raise RuntimeError(result["stderr"])
                ref=json.loads(result["stdout"])
                assert [c["id"] for c in cases]==[r["id"] for r in ref]
                save_json(directory/(split+".json"),{"cases":cases,"reference":ref})
        print(lib,"oracle ready",flush=True)
if __name__=="__main__":run(Path(sys.argv[1]).resolve())
