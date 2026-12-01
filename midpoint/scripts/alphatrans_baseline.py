"""Score AlphaTrans GPT-4o automatic translations on our frozen suites and upstream-derived cases.

No model calls. AlphaTrans output comes from the published Zenodo artifact (DOI 10.5281/zenodo.13826582),
recomposed with AlphaTrans's own src/postprocessing/recompose.py at commit c1cabf9.
"""
import json, random, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from migration_lab.storage import ROOT, new_run, save_json, sha256
from migration_lab.environment import EnvironmentAgent
from migration_lab.evaluation import TestsuiteAgent
from migration_lab.isolation import ContainerExecutor
from migration_lab.process import execute
from migration_lab.experiments import archive_run
from scripts.validator_luhn_pilot import score as validator_score
from scripts.codec_hex_pilot import score as codec_score

CACHE = ROOT / ".cache/alphatrans"
RECOMPOSED = CACHE / "repo/data/recomposed_projects/gpt-4o-2024-11-20/body/0.0"
SCHEMAS = CACHE / "alphatrans-artifacts/results/gpt-4o-2024-11-20/body/0.0"
EVIDENCE = ROOT / "evidence"
VALIDATOR_STUDY = EVIDENCE / "20261123T015139Z-validator-paired-diagnosis-7c6aa7be"
CODEC_STUDY = EVIDENCE / "20261121T230658Z-codec-hex-pilot"
CSV_STUDY = EVIDENCE / "20261121T232749Z-csv-v2-main-d4aa60a3"
CLI_STUDY = EVIDENCE / "20261118T003004Z-cli-v3-memory-8ca90532"
MODES = ("cpython", "graal")

PROJECTS = {
    "validator": {"project": "commons-validator", "package": "src.main.org.apache.commons.validator",
                  "roots": ["routines.checkdigit.LuhnCheckDigit"],
                  "scope": ["LuhnCheckDigit", "ModulusCheckDigit", "CheckDigit", "CheckDigitException"]},
    "codec": {"project": "commons-codec", "package": "src.main.org.apache.commons.codec",
              "roots": ["binary.Hex"], "scope": ["Hex", "DecoderException"]},
    "csv": {"project": "commons-csv", "package": "src.main.org.apache.commons.csv",
            "roots": ["CSVFormat", "CSVParser", "CSVPrinter", "QuoteMode"],
            "scope": ["CSVFormat", "CSVParser", "CSVPrinter", "CSVRecord", "Lexer", "Token",
                      "ExtendedBufferedReader", "QuoteMode", "Constants"]},
    "cli": {"project": "commons-cli", "package": "src.main.org.apache.commons.cli",
            "roots": ["Option", "Options", "DefaultParser", "CommandLine", "OptionGroup"],
            "scope": ["Option", "Options", "DefaultParser", "CommandLine", "OptionGroup"]},
}

WRAPPERS = {
    "validator": '''
def run(operation, data):
    try:
        if operation == "calculate":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.calculate(data)
        if operation == "isValid":
            return LuhnCheckDigit.LUHN_CHECK_DIGIT.isValid(data)
    except CheckDigitException as exc:
        raise ValueError(str(exc)) from exc
    raise TypeError("unknown operation")
''',
    "codec": '''
def run(operation, data, lower=True):
    try:
        if operation == "encode":
            return Hex.encodeHexString1(list(data), lower)
        return [value & 0xFF for value in Hex.decodeHex2(data)]
    except DecoderException as exc:
        raise ValueError(str(exc)) from exc
''',
    "csv": '''
class CSVParseError(Exception):
    pass


class IllegalArgumentException(Exception):
    pass


def _alphatrans_format(config):
    builder = Builder.create1(CSVFormat.DEFAULT)
    if "delimiter" in config:
        builder.setDelimiter1(config["delimiter"])
    if "quote" in config:
        builder.setQuote1(config["quote"])
    if "escape" in config:
        builder.setEscape1(config["escape"])
    if "record_separator" in config:
        builder.setRecordSeparator1(config["record_separator"])
    if "null_string" in config:
        builder.setNullString(config["null_string"])
    if "quote_mode" in config:
        builder.setQuoteMode(QuoteMode[config["quote_mode"]])
    if "ignore_empty_lines" in config:
        builder.setIgnoreEmptyLines(config["ignore_empty_lines"])
    if "ignore_surrounding_spaces" in config:
        builder.setIgnoreSurroundingSpaces(config["ignore_surrounding_spaces"])
    if "trim" in config:
        builder.setTrim(config["trim"])
    return builder.build()


def parse_csv(text, config):
    try:
        return [record.toList() for record in CSVParser.parse4(text, _alphatrans_format(config)).getRecords()]
    except OSError as exc:
        raise CSVParseError(str(exc)) from exc
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc


def print_csv(records, config):
    try:
        out = io.StringIO()
        printer = CSVPrinter(out, _alphatrans_format(config))
        for record in records:
            printer.printRecord1(record)
        return out.getvalue()
    except ValueError as exc:
        raise IllegalArgumentException(str(exc)) from exc
''',
    "cli": "",
}


def modules(spec):
    base = RECOMPOSED / spec["project"]
    order, seen = [], set()
    def visit(name):
        if name in seen:
            return
        seen.add(name)
        path = base / (spec["package"] + "." + name).replace(".", "/")
        source = path.with_suffix(".py").read_text(encoding="utf-8")
        for dep in re.findall(r"^from " + re.escape(spec["package"]) + r"\.([\w.]+) import \*", source, re.M):
            visit(dep)
        order.append((name, path.with_suffix(".py")))
    for root in spec["roots"]:
        visit(root)
    return order


def bundle(name, spec, directory):
    parts = ["from __future__ import annotations"]
    for module, path in modules(spec):
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"^from __future__ import annotations\s*$", "", text, flags=re.M)
        text = re.sub(r"^from src\.main\.[\w.]+ import \*\s*$", "", text, flags=re.M)
        parts.append(f"# ---- AlphaTrans module {module} ----\n{text}")
    parts.append("# ---- harness interface wrapper ----\n" + WRAPPERS[name])
    candidate = directory / name / "candidate.py"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text("\n".join(parts), encoding="utf-8")
    return candidate


def native_imports(spec):
    result = {}
    for root in spec["roots"]:
        code = ("import importlib,traceback,sys\ntry:\n importlib.import_module(sys.argv[-1]);print('OK')\n"
                "except BaseException as e:\n t=traceback.extract_tb(e.__traceback__)\n"
                " print(type(e).__name__+': '+str(e)+' @ '+(t[-1].filename.split('/src/')[-1] if t else '')+':'+str(t[-1].lineno if t else ''))")
        proc = subprocess.run([sys.executable, "-I", "-c", "import sys;sys.path.insert(0,'.');exec(sys.argv[1])", code,
                               spec["package"] + "." + root], cwd=RECOMPOSED / spec["project"],
                              capture_output=True, text=True, timeout=30)
        result[root] = (proc.stdout.strip().splitlines() or [proc.stderr.strip()[-300:]])[-1]
    return result


def outcome(value):
    if isinstance(value, dict):
        return str(value.get("outcome", value.get("test_outcome")))
    return str(value)


def fragment_stats(spec):
    stats = {"scope_classes": spec["scope"], "methods": 0, "translated": 0, "parseable": 0,
             "graal_validation": {}, "test_execution": {}}
    for path in sorted(SCHEMAS.glob(f"{spec['project']}/*_python_partial.json")):
        if ".src.main." not in path.name:
            continue
        data = json.loads(path.read_text())
        for cls_name, cls in data["classes"].items():
            if cls_name.split(".")[0] not in spec["scope"]:
                continue
            for method in cls["methods"].values():
                stats["methods"] += 1
                stats["translated"] += bool(method.get("translation"))
                stats["parseable"] += method.get("syntactic_validation") == "parseable"
                for key in ("graal_validation", "test_execution"):
                    label = outcome(method.get(key))
                    stats[key][label] = stats[key].get(label, 0) + 1
    return stats


def compile_check(candidate):
    try:
        compile(candidate.read_text(encoding="utf-8"), "candidate.py", "exec")
        return "compiles"
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg} (bundle line {exc.lineno}: {(exc.text or '').strip()[:120]})"


def upstream_validator():
    """Inputs from Commons Validator 1.9.0 LuhnCheckDigitTest and AbstractCheckDigitTest."""
    valid = ["4417123456789113", "4222222222222", "378282246310005", "5105105105105100",
             "6011000990139424", "30569309025904"]
    rows = []
    def add(operation, data):
        rows.append({"id": f"upstream-validator-{len(rows):03}", "task": "commons_validator_luhn",
                     "operation": operation, "data": data})
    for code in valid:
        add("isValid", code)
        add("calculate", code[:-1])
        for digit in "0123456789":
            if digit != code[-1]:
                add("isValid", code[:-1] + digit)
    add("isValid", "12345678A")
    add("calculate", "12345678")
    for value in (None, "", "9"):
        add("isValid", value)
    for value in (None, ""):
        add("calculate", value)
    add("isValid", "0000000000")
    add("calculate", "0000000000")
    return rows


def upstream_codec():
    """Inputs from Commons Codec 1.22.1 HexTest, plus seeded round-trip inputs mirroring its random test."""
    hello = list(b"Hello World")
    rows = []
    def add(operation, data, lower=True):
        rows.append({"id": f"upstream-codec-{len(rows):03}", "task": "commons_codec_hex",
                     "operation": operation, "data": data, "lower": lower})
    for data, lower in [([], True), (hello, True), (hello, False), ([10], True), ([10], False),
                        ([0] * 36, True), (list(range(16)), True), ([0, 0, 0], True), ([0, 0], True)]:
        add("encode", data, lower)
    for value in ("", "6", "A", "aabbccddeeff", "48656c6c6f20576f726c64", "48656C6C6F20576F726C64",
                  "000102030405060708090a0b0c0d0e0f", "00" * 36):
        add("decode", value)
    rng = random.Random(6158_2026)
    for n in range(10):
        data = [rng.randrange(256) for _ in range(rng.randrange(1, 64))]
        add("encode", data, n % 2 == 0)
        encoded = "".join(f"{v:02x}" for v in data)
        add("decode", encoded if n % 2 == 0 else encoded.upper())
    return rows


LUHN17_DRIVER = r'''
import org.apache.commons.validator.routines.checkdigit.*;
import java.io.*;
public class Luhn17Oracle {
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        String line;
        while ((line = in.readLine()) != null) {
            String[] p = line.split("\t", -1);
            String data = null;
            if (!p[1].equals("-")) {
                StringBuilder b = new StringBuilder();
                for (int i = 0; i < p[1].length(); i += 4) b.append((char) Integer.parseInt(p[1].substring(i, i + 4), 16));
                data = b.toString();
            }
            try {
                if (p[0].equals("isValid")) {
                    System.out.println("ok\tB" + LuhnCheckDigit.LUHN_CHECK_DIGIT.isValid(data));
                } else {
                    String r = LuhnCheckDigit.LUHN_CHECK_DIGIT.calculate(data);
                    StringBuilder h = new StringBuilder();
                    for (char c : r.toCharArray()) h.append(String.format("%04x", (int) c));
                    System.out.println("ok\tS" + h);
                }
            } catch (Exception e) {
                System.out.println("exception\t" + e.getClass().getSimpleName());
            }
        }
    }
}
'''


def utf16_hex(value):
    return "".join(f"{u:04x}" for u in [ord(c) for c in value] for u in ([u] if u < 0x10000 else
                   [0xD800 + ((u - 0x10000) >> 10), 0xDC00 + ((u - 0x10000) & 0x3FF)]))


def from_utf16_hex(text):
    units = bytes.fromhex(text)
    return units.decode("utf-16-be", "surrogatepass")


def validator17_reference(cases, directory):
    """Expected rows from AlphaTrans's Commons Validator 1.7 Java source."""
    source = CACHE / "java/validator"
    out = directory / "classes"
    out.mkdir(parents=True, exist_ok=True)
    (directory / "Luhn17Oracle.java").write_text(LUHN17_DRIVER)
    files = [str(source / f"{n}.java") for n in ("CheckDigit", "CheckDigitException", "ModulusCheckDigit", "LuhnCheckDigit")]
    compiled = execute(["javac", "-d", str(out), *files, str(directory / "Luhn17Oracle.java")], timeout=120)
    if compiled["exit_code"] != 0:
        raise RuntimeError("Validator 1.7 oracle compile failed: " + compiled["stderr"][-2000:])
    lines = "".join(f"{c['operation']}\t{'-' if c['data'] is None else utf16_hex(c['data'])}\n" for c in cases)
    proc = execute(["java", "-cp", str(out), "Luhn17Oracle"], data=lines, timeout=60)
    if proc["exit_code"] != 0:
        raise RuntimeError("Validator 1.7 oracle failed: " + proc["stderr"][-2000:])
    rows = []
    for case, line in zip(cases, proc["stdout"].splitlines(), strict=True):
        status, payload = line.split("\t", 1)
        if status == "exception":
            rows.append({"id": case["id"], "status": "exception", "type": payload})
        elif payload[0] == "B":
            rows.append({"id": case["id"], "status": "ok", "value": payload[1:] == "true"})
        else:
            rows.append({"id": case["id"], "status": "ok", "value": from_utf16_hex(payload[1:])})
    save_json(directory / "reference.json", rows)
    return rows


def keep(cases, reference, dropped_ids):
    pairs = [(c, r) for c, r in zip(cases, reference, strict=True) if c["id"] not in dropped_ids]
    return [c for c, _ in pairs], [r for _, r in pairs]


def compact(result):
    return {m: {"status": v["status"], "passed": v["passed"], "total": v["total"],
                "first_failure": (v["failures"][0] if v["failures"] else None)} for m, v in result.items()}


def tuple_score(result):
    return {m: [v["passed"], v["total"]] for m, v in result.items()}


def main():
    directory = new_run("alphatrans-baseline")
    env = EnvironmentAgent(60, ContainerExecutor())
    trusted = TestsuiteAgent(EnvironmentAgent())
    zip_path = CACHE / "alphatrans-artifacts.zip"
    result = {"provenance": "AlphaTrans GPT-4o-2024-11-20 automatic output (Zenodo 10.5281/zenodo.13826582), "
                            "recomposed by AlphaTrans recompose.py at commit c1cabf9; no human fixes; no model calls",
              "artifact_zip_sha256": sha256(zip_path) if zip_path.exists() else None,
              "recompose_script_sha256": sha256(CACHE / "repo/src/postprocessing/recompose.py"),
              "libraries": {}}
    for name, spec in PROJECTS.items():
        candidate = bundle(name, spec, directory / "alphatrans")
        result["libraries"][name] = {
            "native_package_import": native_imports(spec),
            "bundle_compile": compile_check(candidate),
            "fragment_stats_in_scope": fragment_stats(spec),
            "bundled_modules": [m for m, _ in modules(spec)],
            "candidate_sha256": sha256(candidate), "scores": {}}
    save_json(directory / "summary.json", result)

    # Validator: our frozen paired-study suite plus upstream-derived inputs, filtered for 1.7/1.9 disagreement.
    frozen = json.loads((VALIDATOR_STUDY / "frozen-suite.json").read_text())
    upstream = upstream_validator()
    upstream_ref = trusted.reference(upstream, directory / "oracle/validator-upstream")
    if upstream_ref != trusted.reference(upstream, directory / "oracle/validator-upstream-repeat"):
        raise RuntimeError("Nondeterministic Validator oracle")
    sets = {"ours_visible": (frozen["cases"]["visible"], frozen["reference"]["visible"]),
            "ours_holdout": (frozen["cases"]["holdout"], frozen["reference"]["holdout"]),
            "upstream": (upstream, upstream_ref)}
    version = {}
    for split, (cases, ref) in sets.items():
        old = validator17_reference(cases, directory / "oracle-validator-1.7" / split)
        dropped = [c["id"] for c, a, b in zip(cases, ref, old, strict=True) if a != b]
        version[split] = {"total": len(cases), "dropped": len(dropped), "dropped_ids": dropped,
                          "dropped_examples": [{"case": c, "v1_9": a, "v1_7": b} for c, a, b in
                                               zip(cases, ref, old) if c["id"] in dropped][:10]}
        sets[split] = keep(cases, ref, set(dropped))
    result["libraries"]["validator"]["version_filter"] = version
    save_json(directory / "suites/validator.json", {k: {"cases": v[0], "reference": v[1]} for k, v in sets.items()})
    systems = {"alphatrans_gpt4o": [directory / "alphatrans/validator/candidate.py"]}
    for t in range(3):
        trial = VALIDATOR_STUDY / f"trial-{t}"
        systems.setdefault("ours_one_shot", []).append(trial / "initial/candidate.py")
        systems.setdefault("ours_repair_code_only", []).append(trial / json.loads((VALIDATOR_STUDY / "summary.json").read_text())["trials"][t]["arms"]["code_only"]["selected"])
        systems.setdefault("ours_repair_diagnosis", []).append(trial / json.loads((VALIDATOR_STUDY / "summary.json").read_text())["trials"][t]["arms"]["diagnosis"]["selected"])
    result["libraries"]["validator"]["scores"] = score_systems(env, systems, sets, validator_score, directory / "scores/validator")
    save_json(directory / "summary.json", result)

    # Codec: our frozen suite plus upstream-derived inputs; 1.16 vs 1.22.1 differ only in exception messages.
    frozen = json.loads((CODEC_STUDY / "frozen-suite.json").read_text())
    upstream = upstream_codec()
    upstream_ref = trusted.reference(upstream, directory / "oracle/codec-upstream")
    if upstream_ref != trusted.reference(upstream, directory / "oracle/codec-upstream-repeat"):
        raise RuntimeError("Nondeterministic Codec oracle")
    sets = {"ours_visible": (frozen["cases"]["visible"], frozen["reference"]["visible"]),
            "ours_holdout": (frozen["cases"]["holdout"], frozen["reference"]["holdout"]),
            "upstream": (upstream, upstream_ref)}
    result["libraries"]["codec"]["version_filter"] = {
        "method": "source inspection of AlphaTrans Hex.java 1.16 against pinned 1.22.1",
        "finding": "same toDigit/decode/encode logic; only DecoderException message text differs, which the scorer does not compare",
        "dropped": 0}
    save_json(directory / "suites/codec.json", {k: {"cases": v[0], "reference": v[1]} for k, v in sets.items()})
    systems = {"alphatrans_gpt4o": [directory / "alphatrans/codec/candidate.py"],
               "ours_one_shot": [CODEC_STUDY / "candidate-0.py"], "ours_repair": [CODEC_STUDY / "candidate-1.py"]}
    result["libraries"]["codec"]["scores"] = score_systems(env, systems, sets, codec_score, directory / "scores/codec")
    save_json(directory / "summary.json", result)

    # CSV and CLI: AlphaTrans on our frozen suites; our scores are the archived study results.
    tester = TestsuiteAgent(env)
    for name, study, task in (("csv", CSV_STUDY, "commons_csv"), ("cli", CLI_STUDY, "commons_cli")):
        suite = json.loads((study / "evaluation-suite.json").read_text())["tasks"][task]
        scores = {}
        for split in ("visible", "holdout"):
            summary = tester.evaluate(directory / f"alphatrans/{name}/candidate.py", suite[split]["cases"],
                                      suite[split]["reference"], MODES, directory / f"scores/{name}/alphatrans/{split}")
            scores["ours_" + split] = {m: {"status": v["status"], "passed": v["passed"], "total": v["total"],
                                           "first_failure": v["failures"][0] if v["failures"] else None}
                                       for m, v in summary["runtimes"].items()}
        result["libraries"][name]["scores"] = {"alphatrans_gpt4o": [scores]}
        result["libraries"][name]["archived_ours"] = str(study.relative_to(ROOT))
        save_json(directory / "summary.json", result)

    result["status"] = "completed"
    save_json(directory / "summary.json", result)
    print("Archive:", archive_run(directory))
    for name, lib in result["libraries"].items():
        print(name, json.dumps({s: [{k: tuple_score(v) if isinstance(v, dict) and "cpython" in v and "passed" in v["cpython"] else v
                                    for k, v in run.items()} for run in runs] for s, runs in lib["scores"].items()}, default=str)[:900])
    return 0


def score_systems(env, systems, sets, scorer, directory):
    scores = {}
    for system, candidates in systems.items():
        scores[system] = []
        for i, candidate in enumerate(candidates):
            run = {"candidate": str(candidate.relative_to(ROOT)) if ROOT in candidate.parents else str(candidate)}
            for split, (cases, ref) in sets.items():
                run[split] = compact(scorer(env, candidate, cases, ref, split, directory / system / str(i)))
            run["full_pass"] = all(run[s][m]["passed"] == run[s][m]["total"] for s in sets for m in MODES)
            scores[system].append(run)
    return scores


if __name__ == "__main__":
    raise SystemExit(main())
