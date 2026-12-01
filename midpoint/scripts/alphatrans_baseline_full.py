"""AlphaTrans baseline, extended: automatic load fix, CLI adapter, upstream CSV/CLI inputs, CLI 1.5 filter, CPython 3.11.

No model calls. AlphaTrans code is never edited by hand. The only source transformations are mechanical and logged:
removing non-definition statements from class bodies, disambiguating module-level names that collide when modules
share one namespace, and replacing dynamic __import__ calls with a stub that raises.
"""
import ast, hashlib, io, json, keyword, re, shutil, sys, tokenize
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from migration_lab.storage import ROOT, new_run, save_json, sha256
from migration_lab.environment import EnvironmentAgent
from migration_lab.evaluation import TestsuiteAgent, equivalent
from migration_lab.isolation import ContainerExecutor
from migration_lab.process import execute
from migration_lab.experiments import archive_run
from migration_lab.dependencies import inspect_dependencies
from migration_lab.scenarios import first_difference
from scripts.alphatrans_baseline import (CACHE, PROJECTS, WRAPPERS, CLI_STUDY, CODEC_STUDY, CSV_STUDY, VALIDATOR_STUDY,
                                         bundle, modules, upstream_codec, upstream_validator, validator17_reference, keep)

UPSTREAM = CACHE / "upstream"
CLI15_JAR = UPSTREAM / "commons-cli-1.5.0.jar"
CLI15_SHA1 = "dc98be5d5390230684a092589d70ea76a147925c"
PY311_BASE = "python:3.11-slim-bookworm"
PY311_LOCK = ROOT / ".cache/container-images-py311.json"
CLI_CLASSES = ["Option", "Options", "DefaultParser", "CommandLine", "OptionGroup"]
STAR = "from {package}.{module} import *"

CLI_ADAPTER = '''
_AT_WRAPPED = {}


def _register(value, adapter):
    _AT_WRAPPED[id(value)] = (value, adapter)
    return adapter


def _wrap(value, adapter_cls):
    if value is None:
        return None
    found = _AT_WRAPPED.get(id(value))
    if found is not None and found[0] is value:
        return found[1]
    adapter = adapter_cls.__new__(adapter_cls)
    adapter._at = value
    return _register(value, adapter)


def _strings(value):
    if value is None or isinstance(value, (str, list)):
        return value
    return list(value)


class Option:
    def __init__(self, opt, longOpt, hasArg, description):
        self._at = AT_Option(0, opt, longOpt, description, hasArg, None)
        _register(self._at, self)

    def getOpt(self):
        return self._at.getOpt()

    def getLongOpt(self):
        return self._at.getLongOpt()

    def hasArg(self):
        return self._at.hasArg()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def getValue(self):
        return self._at.getValue0()

    def getValues(self):
        return _strings(self._at.getValues())

    def getDescription(self):
        return self._at.getDescription()

    def setDescription(self, description):
        self._at.setDescription(description)

    def getArgName(self):
        return self._at.getArgName()

    def setArgName(self, argName):
        self._at.setArgName(argName)

    def hasLongOpt(self):
        return self._at.hasLongOpt()

    def hasOptionalArg(self):
        return self._at.hasOptionalArg()

    def setOptionalArg(self, optionalArg):
        self._at.setOptionalArg(optionalArg)

    def getArgs(self):
        return self._at.getArgs()

    def setArgs(self, num):
        self._at.setArgs(num)


class Options:
    def __init__(self):
        self._at = AT_Options()
        _register(self._at, self)

    def addOption(self, opt):
        return _wrap(self._at.addOption0(opt._at), Options)

    def hasOption(self, opt):
        return self._at.hasOption(opt)

    def getRequiredOptions(self):
        value = self._at.getRequiredOptions()
        if value is None:
            return None
        return [v if isinstance(v, str) else _wrap(v, OptionGroup) for v in value]

    def getMatchingOptions(self, opt):
        return _strings(self._at.getMatchingOptions(opt))

    def addOptionGroup(self, group):
        return _wrap(self._at.addOptionGroup(group._at), Options)


class DefaultParser:
    def __init__(self, allowPartialMatching):
        self._at = AT_DefaultParser(0, allowPartialMatching, None)
        _register(self._at, self)

    def parse(self, options, arguments, stopAtNonOption):
        return _wrap(self._at.parse1(options._at, list(arguments), stopAtNonOption), CommandLine)


class CommandLine:
    def hasOption(self, opt):
        return self._at.hasOption2(opt)

    def getOptionValue(self, opt):
        return self._at.getOptionValue4(opt)

    def getOptionValues(self, opt):
        return _strings(self._at.getOptionValues2(opt))

    def getArgs(self):
        return _strings(self._at.getArgs())


class OptionGroup:
    def __init__(self):
        self._at = AT_OptionGroup()
        _register(self._at, self)

    def addOption(self, option):
        return _wrap(self._at.addOption(option._at), OptionGroup)

    def getNames(self):
        return _strings(self._at.getNames())

    def getSelected(self):
        return self._at.getSelected()

    def isRequired(self):
        return self._at.isRequired()

    def setRequired(self, required):
        self._at.setRequired(required)

    def setSelected(self, option):
        self._at.setSelected(None if option is None else option._at)
'''

IMPORT_STUB = '''
def _alphatrans_import_stub(*args, **kwargs):
    raise RuntimeError("dynamic import is disabled by the harness dependency policy")
'''


def load_fix(source, module):
    """Remove statements that sit directly in a class body but are not definitions or field assignments."""
    tree = ast.parse(source)
    allowed = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.Pass)
    drop, edits = set(), []
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        for stmt in cls.body:
            if isinstance(stmt, allowed) or (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant)):
                continue
            lines = range(stmt.lineno, stmt.end_lineno + 1)
            drop.update(lines)
            edits.append({"module": module, "class": cls.name, "lines": [stmt.lineno, stmt.end_lineno],
                          "kind": type(stmt).__name__, "removed": ast.unparse(stmt)})
    kept = [line for number, line in enumerate(source.splitlines(keepends=True), 1) if number not in drop]
    return "".join(kept), edits


def rename_names(source, renames):
    """Rename bare NAME tokens (not attributes, keywords, strings or class headers) per the mapping."""
    if not renames:
        return source, 0
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    lines = source.splitlines(keepends=True)
    edits = []
    for i, tok in enumerate(tokens):
        if tok.type != tokenize.NAME or tok.string not in renames or keyword.iskeyword(tok.string):
            continue
        previous = next((t for t in reversed(tokens[:i]) if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT)), None)
        following = next((t for t in tokens[i + 1:] if t.type not in (tokenize.NL, tokenize.COMMENT)), None)
        if previous is not None and previous.string in (".", "class", "def"):
            continue
        if following is not None and following.string == "=" and previous is not None and previous.string in ("(", ","):
            continue
        edits.append((tok.start, tok.end, renames[tok.string]))
    for (row, col), (_, end), new in sorted(edits, reverse=True):
        line = lines[row - 1]
        lines[row - 1] = line[:col] + new + line[end:]
    return "".join(lines), len(edits)


def namespace_plan(spec, sources, aliased):
    """For each module, which defining module a colliding or aliased name resolves to under native star imports."""
    defined = {m: {n.name for n in ast.parse(s).body if isinstance(n, ast.ClassDef)} for m, s in sources.items()}
    pattern = r"^from " + re.escape(spec["package"]) + r"\.([\w.]+) import \*"
    imports = {m: [d for d in re.findall(pattern, s, re.M) if d in sources] for m, s in sources.items()}
    origin = {m: {n: m for n in defined[m]} for m in sources}
    for _ in range(len(sources) + 1):
        for m in sources:
            for d in imports[m]:
                for name, where in origin[d].items():
                    if name not in defined[m]:
                        origin[m][name] = where
    counts = {}
    for m in sources:
        for n in defined[m]:
            counts[n] = counts.get(n, 0) + 1
    colliding = {n for n, c in counts.items() if c > 1}
    plan = {}
    for m in sources:
        plan[m] = {}
        for n, where in origin[m].items():
            if n in colliding:
                plan[m][n] = f"{n}__{where}"
            elif n in aliased:
                plan[m][n] = "AT_" + n
    return plan, colliding


def expected_tree(original, removals, renames):
    """The original module's syntax tree with only the logged removals and renames applied."""
    tree = ast.parse(original)
    removed = {tuple(e["lines"]) for e in removals}
    tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom) and n.module and
                 (n.module == "__future__" or n.module.startswith("src.main.")))]
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        cls.body = [s for s in cls.body if (s.lineno, s.end_lineno) not in removed]

    class Rename(ast.NodeTransformer):
        def visit_Name(self, node):
            node.id = renames.get(node.id, node.id)
            return node
    return Rename().visit(tree)


def check_equivalence(original, fixed, removals, renames):
    tree = ast.parse(fixed)
    tree.body = [n for n in tree.body if not (isinstance(n, ast.ImportFrom) and n.module == "__future__")]
    return ast.dump(expected_tree(original, removals, renames)) == ast.dump(tree)


def bundle_fixed(name, spec, directory):
    order = modules(spec)
    sources = {m: p.read_text(encoding="utf-8") for m, p in order}
    originals = dict(sources)
    log = {"class_body_removals": [], "renamed_tokens": {}, "aliases": [], "import_stubs": 0, "equivalence": {}}
    aliased = set(CLI_CLASSES) if name == "cli" else set()
    for m in sources:
        sources[m], edits = load_fix(sources[m], m)
        log["class_body_removals"] += edits
    plan, colliding = namespace_plan(spec, sources, aliased)
    log["colliding_names"] = sorted(colliding)
    parts = ["from __future__ import annotations", IMPORT_STUB]
    for m, _ in order:
        text = sources[m]
        text = "".join(l for l in text.splitlines(keepends=True)
                       if not l.startswith("from __future__ import annotations") and not l.startswith("from src.main."))
        text, count = rename_names(text, plan[m])
        log["renamed_tokens"][m] = count
        stubbed, stubs = rename_names(text, {"__import__": "_alphatrans_import_stub"})
        log["import_stubs"] += stubs
        text = stubbed
        removals = [e for e in log["class_body_removals"] if e["module"] == m]
        if not check_equivalence(originals[m], text, removals, {**plan[m], "__import__": "_alphatrans_import_stub"}):
            raise RuntimeError(f"Load fix changed {name}.{m} beyond the logged removals and renames")
        log["equivalence"][m] = "original AST with only logged removals and renames"
        lines = text.splitlines(keepends=True)
        own = [n for n in ast.parse(text).body if isinstance(n, ast.ClassDef) and n.name in plan[m]]
        for cls in sorted(own, key=lambda n: n.end_lineno, reverse=True):
            lines.insert(cls.end_lineno, f"{plan[m][cls.name]} = {cls.name}\n")
            log["aliases"].append(f"{plan[m][cls.name]} = {cls.name} (module {m})")
        text = "".join(lines)
        parts.append(f"# ---- AlphaTrans module {m} ----\n{text}")
    parts.append("# ---- harness interface wrapper ----\n" + (CLI_ADAPTER if name == "cli" else WRAPPERS[name]))
    candidate = directory / name / "candidate.py"
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text("\n".join(parts), encoding="utf-8")
    try:
        compile(candidate.read_text(encoding="utf-8"), "candidate.py", "exec")
        log["compile"] = "compiles"
    except SyntaxError as exc:
        log["compile"] = f"SyntaxError: {exc.msg} (line {exc.lineno})"
    log["dependency_policy"] = inspect_dependencies(candidate.read_text(encoding="utf-8"))["status"]
    return candidate, log


def cli_options(specs):
    ops = []
    for handle, opt, long_opt, has_arg, extra in specs:
        ops.append({"op": "new", "class": "Option", "save": handle, "args": [opt, long_opt, has_arg, ""]})
        for method, value in extra:
            ops.append({"op": "call", "on": handle, "method": method, "args": [value]})
    ops.append({"op": "new", "class": "Options", "save": "options", "args": []})
    for handle, *_ in specs:
        ops.append({"op": "call", "on": "options", "method": "addOption", "args": [{"ref": handle}]})
    return ops


def upstream_cli():
    """Scenarios from Commons CLI 1.9.0 AbstractParserTestCase that the typed contract can express."""
    standard = [("oa", "a", "enable-a", False, []), ("ob", "b", "bfile", True, []), ("oc", "c", "copt", False, [])]
    foo_arg = [("of", "f", "foo", True, [])]
    foo_flag = [("of", "f", "foo", False, [])]
    optional = [("of", "f", "foo", True, [("setOptionalArg", True)]), ("ob", "b", "bar", True, [("setOptionalArg", True)])]
    required = [("oa", "a", "enable-a", False, []), ("ob", "b", "bfile", True, [("setRequired", True)])]
    tests = [
        ("AmbiguousArgParsing", standard, ["-=-"], False), ("ArgumentStartingWithHyphen", standard, ["-b", "-foo"], False),
        ("Bursting", standard, ["-acbtoast", "foo", "bar"], False), ("DoubleDash1", standard, ["--copt", "--", "-b", "toast"], False),
        ("LongOptionQuoteHandling", standard, ["--bfile", '"quoted string"'], False),
        ("LongOptionWithEqualsQuoteHandling", standard, ['--bfile="quoted string"'], False),
        ("MissingArg", standard, ["-b"], False), ("MissingArgWithBursting", standard, ["-acb"], False),
        ("Multiple", standard, ["-c", "foobar", "-b", "toast"], True),
        ("MultipleWithLong", standard, ["--copt", "foobar", "--bfile", "toast"], True),
        ("NegativeArgument", standard, ["-b", "-1"], False),
        ("ShortOptionConcatenatedQuoteHandling", standard, ['-b"quoted string"'], False),
        ("ShortOptionQuoteHandling", standard, ["-b", '"quoted string"'], False),
        ("SimpleLong", standard, ["--enable-a", "--bfile", "toast", "foo", "bar"], False),
        ("SimpleShort", standard, ["-a", "-b", "toast", "foo", "bar"], False),
        ("SingleDash", standard, ["--copt", "-b", "-", "-a", "-"], False),
        ("StopAtExpectedArg", standard, ["-b", "foo"], True),
        ("StopAtNonOptionLong", standard, ["--zop==1", "-abtoast", "--b=bar"], True),
        ("StopAtNonOptionShort", standard, ["-z", "-a", "-btoast"], True),
        ("StopAtUnexpectedArg", standard, ["-c", "foober", "-b", "toast"], True),
        ("StopBursting", standard, ["-azc"], True), ("StopBursting2", standard, ["-c", "foobar", "-btoast"], True),
        ("UnrecognizedOption", standard, ["-a", "-d", "-b", "toast", "foo", "bar"], False),
        ("UnrecognizedOptionWithBursting", standard, ["-adbtoast", "foo", "bar"], False),
        ("LongWithEqualDoubleDash", foo_arg, ["--foo=bar"], False), ("LongWithEqualSingleDash", foo_arg, ["-foo=bar"], False),
        ("LongWithoutEqualDoubleDash", foo_arg, ["--foobar"], True), ("LongWithoutEqualSingleDash", foo_arg, ["-foobar"], False),
        ("ShortWithEqual", foo_arg, ["-f=bar"], False), ("ShortWithoutEqual", foo_arg, ["-fbar"], False),
        ("ShortWithUnexpectedArgument", foo_flag, ["-f=bar"], False),
        ("LongWithUnexpectedArgument1", foo_flag, ["--foo=bar"], False),
        ("LongWithUnexpectedArgument2", foo_flag, ["-foobar"], False),
        ("AmbiguousLongWithoutEqualSingleDash", optional, ["-b", "-foobar"], False),
        ("OptionAndRequiredOption", required, ["-a", "-b", "file"], False),
        ("WithRequiredOption", required, ["-b", "file"], False),
        ("MissingRequiredOption", required, ["-a"], False),
    ]
    cases = []
    for name, specs, argv, stop in tests:
        ops = cli_options(specs)
        ops.append({"op": "new", "class": "DefaultParser", "save": "parser", "args": [True]})
        ops.append({"op": "call", "on": "parser", "method": "parse", "args": [{"ref": "options"}, argv, stop], "save": "cmd"})
        for _, opt, long_opt, has_arg, _ in specs:
            ops.append({"op": "call", "on": "cmd", "method": "hasOption", "args": [opt]})
            ops.append({"op": "call", "on": "cmd", "method": "hasOption", "args": [long_opt]})
            if has_arg:
                ops.append({"op": "call", "on": "cmd", "method": "getOptionValue", "args": [opt]})
                ops.append({"op": "call", "on": "cmd", "method": "getOptionValues", "args": [opt]})
        ops.append({"op": "call", "on": "cmd", "method": "getArgs", "args": []})
        cases.append({"id": f"upstream-cli-{len(cases):03}-{name}", "task": "commons_cli", "operations": ops})
    for name, argv in (("OptionGroup", ["-b"]), ("OptionGroupBoth", ["-a", "-b"])):
        ops = [{"op": "new", "class": "Option", "save": "oa", "args": ["a", "alpha", False, ""]},
               {"op": "new", "class": "Option", "save": "ob", "args": ["b", "beta", False, ""]},
               {"op": "new", "class": "OptionGroup", "save": "group", "args": []},
               {"op": "call", "on": "group", "method": "addOption", "args": [{"ref": "oa"}]},
               {"op": "call", "on": "group", "method": "addOption", "args": [{"ref": "ob"}]},
               {"op": "new", "class": "Options", "save": "options", "args": []},
               {"op": "call", "on": "options", "method": "addOptionGroup", "args": [{"ref": "group"}]},
               {"op": "new", "class": "DefaultParser", "save": "parser", "args": [True]},
               {"op": "call", "on": "parser", "method": "parse", "args": [{"ref": "options"}, argv, False], "save": "cmd"},
               {"op": "call", "on": "cmd", "method": "hasOption", "args": ["a"]},
               {"op": "call", "on": "cmd", "method": "hasOption", "args": ["b"]},
               {"op": "call", "on": "group", "method": "getSelected", "args": []},
               {"op": "call", "on": "group", "method": "getNames", "args": []},
               {"op": "call", "on": "cmd", "method": "getArgs", "args": []}]
        cases.append({"id": f"upstream-cli-{len(cases):03}-{name}-adapted", "task": "commons_cli", "operations": ops})
    return cases


def upstream_csv():
    """Inputs from Commons CSV 1.10.0 CSVParserTest and CSVPrinterTest expressible with the scoped settings."""
    rows = []
    def parse(text, config=None):
        rows.append({"id": f"upstream-csv-{len(rows):03}", "task": "commons_csv", "operation": "parse", "text": text, "config": config or {}})
    def print_(records, config=None):
        rows.append({"id": f"upstream-csv-{len(rows):03}", "task": "commons_csv", "operation": "print", "records": records, "config": config or {}})
    excel = {"ignore_empty_lines": False}
    new_format = {"quote": None, "ignore_empty_lines": False, "record_separator": "\r\n"}
    parse("one,two,three\n'',''\n/',/'\n'/'','/''\n'''',''''\n/,,/,\n//,//\n'//','//'\n   8   ,   \"quoted \"\" /\" // string\"   \n9,   /\n   \n",
          {**new_format, "quote": "'", "escape": "/", "ignore_empty_lines": True})
    parse(" , , \n \t ,  , \n // , /, , /,\n", {**new_format, "escape": "/", "ignore_empty_lines": True})
    for code in ("foo\rbaar,\rhello,world\r,kanu", "foo\r\nbaar,\r\nhello,world\r\n,kanu", "foo\nbaar,\nhello,world\n,kanu"):
        parse(code)
    parse("a,b#\n\"\n\",\" \",#\n#,\"\"\n# Final comment\n")
    for code in ("hello,\r\n\r\n\r\n", "hello,\n\n\n", "hello,\"\"\r\n\r\n\r\n", "hello,\"\"\n\n\n"):
        parse(code)
        parse(code, excel)
    for code in ("hello,\r\n\r\nworld,\r\n", "hello,\r\n\r\nworld,", "hello,\r\n\r\nworld,\"\"\r\n", "hello,\r\n\r\nworld,\"\"",
                 "hello,\r\n\r\nworld,\n", "hello,\r\n\r\nworld,\"\"\n"):
        parse(code)
        parse(code, excel)
    parse("value1,value2,value3,value4\r\na,b,c,d\r\n  x,,,\r\n\r\n\"\"\"hello\"\"\",\"  \"\"world\"\"\",\"abc\ndef\",\r\n", excel)
    parse("foo,baar\r\n\r\nhello,\r\n\r\nworld,\r\n", excel)
    parse("\nfoo,baar\n\r\n,\n\n,world\r\n\n")
    parse("a,b,c,d\n a , b , 1 2 \n\"foo baar\", b,\n   \"foo\n,,\n\"\",,\n\"\"\",d,e\n", {"ignore_surrounding_spaces": True})
    parse("a,b,c,d")
    parse("a!,b!,c,xyz", {"escape": "!"})
    parse("'a,b,c',xyz", {"quote": "'"})
    parse("'a?,b?,c?d',xyz", {"quote": "'", "escape": "?"})
    parse("'a,b,c'abc,xyz", {"quote": "'"})
    parse("a,a,a\n\" 1 \",\" 2 \",\" 3 \"\nx,y,z", {"trim": True})
    parse("\"a\r\n1\",\"a\r\n2\"\r\n\"b\r\n1\",\"b\r\n2\"\r\n\"c\r\n1\",\"c\r\n2\"")
    parse("a,b,c\r\n1,2,3\r\nx,y,z\r\n")
    print_([["a,b,c", "xyz"]], {"quote": "'"})
    print_([["a,b,c", "xyz"]], {"escape": "!", "quote_mode": "NONE"})
    print_([["a,b,c", "xyz"]], {"escape": "!", "quote": None})
    print_([["a,b,c", "xyz"]], {"quote": None})
    print_([["a\rb\nc", "x\fy\bz"]], {"quote": None, "escape": "!"})
    print_([["a\rb\nc", "x\fy\bz"]], {"quote": None})
    print_([["a\rb\nc", "x\by\fz"]], {"quote": "'"})
    for value in ("\\", "\\\r", "X\\\r", "\\\\"):
        print_([[value]], {"quote": "'"})
        print_([[value]], {"escape": None})
    print_([["A", "B"], ["C", "D"]])
    print_([["a", "b"]])
    print_([["a,b", "b"]])
    print_([["a \"c\" b", "d"]])
    print_([["a\tb", "c"]])
    print_([["a", "b"]], {"delimiter": "\t"})
    print_([["a,b", "c"]], {"delimiter": "\t"})
    print_([["a\tb", "c"]], {"delimiter": "\t"})
    print_([["a", "b", "c"], ["x", "y", "z"]], {"quote": None})
    print_([["a", None, "b"]], {"null_string": "NULL"})
    print_([["abc", "xyz"]], {"quote": None, "escape": "!"})
    print_([["abc"]], {"quote": "'"})
    print_([["r1c1", "r1c2"], ["r2c1", "r2c2"]], {"record_separator": "\n"})
    return rows


def cli15_reference(cases, directory):
    """Expected traces from the real Commons CLI 1.5.0 jar under our pinned Java scenario harness."""
    if sha1(CLI15_JAR) != CLI15_SHA1:
        raise RuntimeError("Commons CLI 1.5.0 jar checksum mismatch")
    classes = directory / "classes"
    shutil.copytree(ROOT / "java/target/classes", classes, ignore=lambda d, names: ["cli"] if Path(d).name == "commons" else [])
    cp = str(classes) + ":" + str(CLI15_JAR) + ":" + (ROOT / "java/target/classpath.txt").read_text().strip()
    command = ["java", "--enable-native-access=ALL-UNNAMED", "-Xmx768m", "-cp", cp, "lab.Harness", "reference"]
    proc = execute(command, data=json.dumps(cases, ensure_ascii=True), timeout=120)
    save_json(directory / "execution.json", proc)
    if proc["exit_code"] != 0:
        raise RuntimeError("CLI 1.5.0 oracle failed: " + proc["stderr"][-2000:])
    return json.loads(proc["stdout"])


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def build_py311(directory):
    """Same runner files as the pinned CPython 3.12 image, on the official Python 3.11 base image."""
    main_lock = json.loads((ROOT / ".cache/container-images.json").read_text())
    pulled = execute(["docker", "pull", PY311_BASE], env_extra={"HOME": str(Path.home())}, timeout=600)
    if pulled["exit_code"] != 0:
        raise RuntimeError("Could not pull " + PY311_BASE + ": " + pulled["stderr"][-1000:])
    digest = json.loads(execute(["docker", "image", "inspect", PY311_BASE], env_extra={"HOME": str(Path.home())}, timeout=30)["stdout"])[0]["RepoDigests"][0]
    dockerfile = (ROOT / "containers/Dockerfile.cpython").read_text().splitlines()
    dockerfile[0] = f"FROM {digest}"
    context = directory / "py311-image"
    context.mkdir(parents=True)
    (context / "Dockerfile").write_text("\n".join(dockerfile) + "\n")
    for name in ("scenarios.py", "guest_driver.py", "worker.py"):
        shutil.copy2(ROOT / "migration_lab" / name, context / name)
    shutil.copy2(ROOT / "benchmarks/commons_cli.json", context / "commons_cli.json")
    tag = "migration-lab-cpython311:v1"
    built = execute(["docker", "build", "--network=none", "--tag", tag, str(context)], env_extra={"HOME": str(Path.home())}, timeout=600)
    if built["exit_code"] != 0:
        raise RuntimeError("Python 3.11 image build failed: " + built["stderr"][-2000:])
    inspect = json.loads(execute(["docker", "image", "inspect", tag], env_extra={"HOME": str(Path.home())}, timeout=30)["stdout"])[0]
    lock = {"schema": 1, "inputs": main_lock["inputs"], "images": {
        "cpython": {"id": inspect["Id"], "tag": tag, "architecture": inspect["Architecture"], "os": inspect["Os"], "base": digest},
        "graal": main_lock["images"]["graal"]}}
    save_json(PY311_LOCK, lock)
    save_json(directory / "py311-image/lock.json", lock)
    return lock


def observation_equal(expected, actual, task):
    if task in ("commons_csv", "commons_cli"):
        return equivalent(expected, actual, task)
    return expected == {k: v for k, v in actual.items() if k != "diagnostic"}


def score(runtimes, candidate, cases, reference, directory):
    result = {}
    for label, (environment, mode) in runtimes.items():
        observed = environment.run(mode, cases, directory / label, candidate)
        failures = []
        if observed["status"] == "completed":
            for case, expected, actual in zip(cases, reference, observed["rows"], strict=True):
                if not observation_equal(expected, actual, case["task"]):
                    failures.append({"case_id": case["id"], "expected": expected, "actual": actual})
        detail = observed.get("detail", "") or observed.get("process", {}).get("stderr", "")[-1500:]
        result[label] = {"status": observed["status"], "total": len(cases),
                         "passed": len(cases) - len(failures) if observed["status"] == "completed" else 0,
                         "failures": failures[:40], "detail": "" if observed["status"] == "completed" else detail}
    save_json(directory / "score.json", result)
    return result


def score_all(runtimes, systems, sets, directory):
    scores = {}
    for system, candidates in systems.items():
        scores[system] = []
        for i, candidate in enumerate(candidates):
            run = {"candidate": str(candidate.relative_to(ROOT))}
            for split, (cases, ref) in sets.items():
                run[split] = score(runtimes, candidate, cases, ref, directory / system / str(i) / split)
            run["full_pass"] = {label: all(run[s][label]["passed"] == run[s][label]["total"] for s in sets) for label in runtimes}
            scores[system].append(run)
    return scores


def runtime_versions(runtimes, directory):
    probe = directory / "version-probe.py"
    probe.write_text("import sys, platform\n\ndef run(operation, data, lower=True):\n"
                     "    return sys.version.split()[0] + ' ' + platform.python_implementation()\n")
    case = [{"id": "version", "task": "commons_codec_hex", "operation": "encode", "data": [], "lower": True}]
    result = {}
    for label, (environment, mode) in runtimes.items():
        observed = environment.run(mode, case, directory / "version-probe" / label, probe)
        result[label] = observed["rows"][0].get("value") if observed["status"] == "completed" else observed["status"]
    return result


def archived(study, task, arm_names):
    summary = json.loads((study / "summary.json").read_text())
    systems = {}
    for run in summary["runs"]:
        if run["task"] == task and run["arm"] in arm_names:
            systems.setdefault(arm_names[run["arm"]], []).append(study / run["path"] / "final.py")
    return systems


def frozen_sets(path, task=None):
    data = json.loads(path.read_text())
    if task:
        data = data["tasks"][task]
        return {"ours_visible": (data["visible"]["cases"], data["visible"]["reference"]),
                "ours_holdout": (data["holdout"]["cases"], data["holdout"]["reference"])}
    return {"ours_visible": (data["cases"]["visible"], data["reference"]["visible"]),
            "ours_holdout": (data["cases"]["holdout"], data["reference"]["holdout"])}


def upstream_reference(trusted, cases, directory):
    first = trusted.reference(cases, directory / "first")
    if first != trusted.reference(cases, directory / "repeat"):
        raise RuntimeError("Nondeterministic Java oracle: " + str(directory))
    return first


def main():
    directory = new_run("alphatrans-baseline-full")
    result = {"provenance": "AlphaTrans GPT-4o automatic output plus logged mechanical load fixes; archived Gemini candidates; no model calls",
              "libraries": {}}
    build = build_py311(directory)
    result["py311_image"] = build["images"]["cpython"]
    main_env = EnvironmentAgent(60, ContainerExecutor())
    py311_env = EnvironmentAgent(60, ContainerExecutor(lock_path=PY311_LOCK))
    runtimes = {"cpython312": (main_env, "cpython"), "graalpy": (main_env, "graal"), "cpython311": (py311_env, "cpython")}
    result["runtime_versions"] = runtime_versions(runtimes, directory)
    trusted = TestsuiteAgent(EnvironmentAgent())
    save_json(directory / "summary.json", result)

    asis = directory / "alphatrans-asis"
    fixed = directory / "alphatrans-loadfix"
    for name, spec in PROJECTS.items():
        bundle(name, spec, asis)
        _, log = bundle_fixed(name, spec, fixed)
        result["libraries"][name] = {"load_fix": log}
    save_json(directory / "summary.json", result)

    def at_systems(name):
        return {"alphatrans_asis": [asis / name / "candidate.py"], "alphatrans_loadfix": [fixed / name / "candidate.py"]}

    # Validator: same suites and 1.7 filter as the first baseline run.
    sets = frozen_sets(VALIDATOR_STUDY / "frozen-suite.json")
    up = upstream_validator()
    sets["upstream"] = (up, upstream_reference(trusted, up, directory / "oracle/validator-upstream"))
    dropped = {}
    for split, (cases, ref) in list(sets.items()):
        old = validator17_reference(cases, directory / "oracle/validator-1.7" / split)
        ids = {c["id"] for c, a, b in zip(cases, ref, old) if a != b}
        dropped[split] = sorted(ids)
        sets[split] = keep(cases, ref, ids)
    summary = json.loads((VALIDATOR_STUDY / "summary.json").read_text())
    systems = at_systems("validator")
    for t in summary["trials"]:
        trial = VALIDATOR_STUDY / f"trial-{t['trial']}"
        systems.setdefault("ours_one_shot", []).append(trial / "initial/candidate.py")
        systems.setdefault("ours_repair_code_only", []).append(trial / t["arms"]["code_only"]["selected"])
        systems.setdefault("ours_repair_diagnosis", []).append(trial / t["arms"]["diagnosis"]["selected"])
    result["libraries"]["validator"].update(version_filter={"against": "AlphaTrans Java 1.7 source", "dropped": dropped},
                                            scores=score_all(runtimes, systems, sets, directory / "scores/validator"))
    save_json(directory / "summary.json", result)

    # Codec.
    sets = frozen_sets(CODEC_STUDY / "frozen-suite.json")
    up = upstream_codec()
    sets["upstream"] = (up, upstream_reference(trusted, up, directory / "oracle/codec-upstream"))
    systems = {**at_systems("codec"), "ours_one_shot": [CODEC_STUDY / "candidate-0.py"], "ours_repair": [CODEC_STUDY / "candidate-1.py"]}
    result["libraries"]["codec"].update(version_filter={"against": "source inspection of AlphaTrans Hex.java 1.16", "dropped": {}},
                                        scores=score_all(runtimes, systems, sets, directory / "scores/codec"))
    save_json(directory / "summary.json", result)

    # CSV: both sides use 1.10.0.
    sets = frozen_sets(CSV_STUDY / "evaluation-suite.json", "commons_csv")
    up = upstream_csv()
    sets["upstream"] = (up, upstream_reference(trusted, up, directory / "oracle/csv-upstream"))
    systems = {**at_systems("csv"), **archived(CSV_STUDY, "commons_csv",
               {"one_shot": "ours_one_shot", "code_repair": "ours_repair_code", "environment_repair": "ours_repair_environment"})}
    result["libraries"]["csv"].update(version_filter={"against": "same release (1.10.0)", "dropped": {}},
                                      upstream_cases=len(up), scores=score_all(runtimes, systems, sets, directory / "scores/csv"))
    save_json(directory / "summary.json", result)

    # CLI: filter against the real 1.5.0 jar.
    sets = frozen_sets(CLI_STUDY / "evaluation-suite.json", "commons_cli")
    up = upstream_cli()
    sets["upstream"] = (up, upstream_reference(trusted, up, directory / "oracle/cli-upstream"))
    dropped, examples = {}, []
    for split, (cases, ref) in list(sets.items()):
        old = cli15_reference(cases, directory / "oracle/cli-1.5.0" / split)
        ids = set()
        for c, a, b in zip(cases, ref, old, strict=True):
            if not equivalent(a, b, "commons_cli"):
                ids.add(c["id"])
                if len(examples) < 10:
                    examples.append({"case": c["id"], "first_difference": first_difference(a, b)})
        dropped[split] = sorted(ids)
        sets[split] = keep(cases, ref, ids)
    systems = {**at_systems("cli"), **archived(CLI_STUDY, "commons_cli",
               {"one_shot": "ours_one_shot", "memory_off": "ours_repair_memory_off", "memory_on": "ours_repair_memory_on"})}
    result["libraries"]["cli"].update(version_filter={"against": "Apache commons-cli 1.5.0 jar (Maven Central, sha1 " + CLI15_SHA1 + ")",
                                                      "dropped": dropped, "examples": examples},
                                      upstream_cases=len(up), scores=score_all(runtimes, systems, sets, directory / "scores/cli"))
    result["status"] = "completed"
    save_json(directory / "summary.json", result)
    print("Archive:", archive_run(directory))
    print("Runtimes:", result["runtime_versions"])
    for name, lib in result["libraries"].items():
        print("==", name, "removals:", len(lib["load_fix"]["class_body_removals"]), "stubs:", lib["load_fix"]["import_stubs"],
              "compile:", lib["load_fix"]["compile"], "policy:", lib["load_fix"]["dependency_policy"],
              "dropped:", {k: len(v) for k, v in lib["version_filter"]["dropped"].items()})
        for system, runs in lib["scores"].items():
            for run in runs:
                print(f"  {system:28}", {s: {l: f"{run[s][l]['passed']}/{run[s][l]['total']}" for l in runtimes}
                                          for s in run if s not in ("candidate", "full_pass")}, "FULL" if all(run["full_pass"].values()) else "")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
