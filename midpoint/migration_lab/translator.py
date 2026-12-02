"""M-Agent: bounded context assembly; no filesystem/tool access is given to the model."""
import json
from .benchmark import SOURCES, SOURCE_DIR
from .storage import ROOT


STRUCTURE_RULE = (
    "STRUCTURE RULE: translate method by method. Give every Java method that runs for this API a "
    "Python method or function with the same name (camelCase or snake_case), in a class with the "
    "same name as its Java class where practical. Keep helper methods as separate functions rather "
    "than inlining them, so the translation can be compared call by call with the Java original.")


def _script_prompt(module):
    """Validator/Codec prompts live with their pilot scripts; reuse them unchanged."""
    import importlib
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    return importlib.import_module("scripts." + module).prompt()


class MigrationAgent:
    def __init__(self, backend, *, compact_cli=False, semantic_guidance=False):
        self.backend = backend
        self.compact_cli = compact_cli
        # RQ2 integration: structure-preserving rule plus the Java/Python gaps found by state comparison.
        self.semantic_guidance = semantic_guidance

    def prompt(self, task, previous=None, feedback=None):
        if task == "commons_csv":
            from .csv_task import prompt
            blocks = [prompt()]
        elif task == "commons_cli":
            from .cli_task import prompt
            blocks = [prompt(compact=self.compact_cli)]
        elif task == "commons_validator_luhn":
            blocks = [_script_prompt("validator_luhn_pilot")]
        elif task == "commons_codec_hex":
            blocks = [_script_prompt("codec_v2_pilot")]
        else:
            blocks = [f"Translate task: {task}. Output only the requested JSON schema."]
            for name in ("translation_contract.md", "java_python_semantics.md"):
                blocks.append(f"VERIFIED CONTEXT: {name}\n" + (ROOT / "knowledge" / name).read_text())
            for name in SOURCES[task]:
                blocks.append(f"JAVA SOURCE: {name}\n" + (SOURCE_DIR / name).read_text())
            for path in sorted((SOURCE_DIR / "interfaces").glob("*.java")):
                blocks.append(f"JAVA INTERFACE: {path.name}\n" + path.read_text())
        if self.semantic_guidance:
            blocks.append(STRUCTURE_RULE)
            blocks.append("VERIFIED CONTEXT: java_python_state_gaps.md\n" +
                          (ROOT / "knowledge/java_python_state_gaps.md").read_text())
        if previous is not None:
            state_text = None
            if isinstance(feedback, dict) and "state_divergence" in feedback:
                feedback = dict(feedback)
                state_text = feedback.pop("state_divergence")
                feedback = feedback.pop("test_results")
            blocks.append("PREVIOUS CANDIDATE:\n" + previous)
            blocks.append("VISIBLE EXECUTION FEEDBACK (repair the general behavior, not specific examples):\n" +
                          json.dumps(feedback, ensure_ascii=True))
            if state_text:
                blocks.append(state_text)
        return "\n\n".join(blocks)

    @staticmethod
    def feedback(summary, mode="full"):
        if mode not in ("full", "basic", "operation", "pruned", "final", "trace"):
            raise ValueError("Unknown feedback mode")
        if mode == "pruned":
            from .retry_memory import diagnostics
            return diagnostics(summary)
        if mode == "basic":
            return {runtime: {k:r[k] for k in ("passed", "total", "status")} for runtime,r in summary["runtimes"].items()}
        if mode in ("final", "trace"):
            result = {}
            for runtime, observation in summary["runtimes"].items():
                failures = []
                for failure in observation["failures"][:6]:
                    if "case" not in failure:
                        failures.append(failure)
                        continue
                    expected, actual = failure["expected"]["trace"], failure["actual"]["trace"]
                    entry = {"case": failure["case"], "expected_final": expected[-1] if expected else None,
                             "actual_final": actual[-1] if actual else None}
                    if mode == "trace":
                        entry["first_difference"] = failure["first_difference"]
                    failures.append(entry)
                result[runtime] = {**{key: observation[key] for key in ("passed", "total", "status")},
                                   "failures": failures}
            return result
        if mode == "operation":
            result = {}
            for runtime,r in summary["runtimes"].items():
                failures = []
                for f in r["failures"][:6]:
                    diff = f.get("first_difference")
                    if diff is not None:
                        failures.append({"case_id": f["case"]["id"], "operations": f["case"]["operations"][:diff["step"]+1], "first_difference": diff})
                    else:
                        failures.append(f)
                result[runtime] = {**{k:r[k] for k in ("passed", "total", "status")}, "failures":failures}
            return result
        return {mode: {"passed": r["passed"], "total": r["total"], "status": r["status"],
                       "failures": r["failures"][:6]}
                for mode, r in summary["runtimes"].items()}
