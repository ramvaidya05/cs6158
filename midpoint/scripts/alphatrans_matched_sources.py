"""Fetch pinned AlphaTrans Java inputs and verify each Git blob against the artifact tree."""
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache/alphatrans"
COMMIT = "c1cabf93d41a153de207d6b098e1da7bbd79abab"

def prepare():
    tree = json.loads((CACHE / "tree.json").read_text())
    assert tree["sha"] == COMMIT
    files = {}
    for lib in ("validator", "codec", "csv", "cli"):
        prefix = f"java_projects/cleaned_final_projects_decomposed_tests/commons-{lib}/src/main/java/"
        files[lib] = {}
        for entry in tree["tree"]:
            path = entry["path"]
            if not path.startswith(prefix) or not path.endswith(".java"):
                continue
            name = Path(path).name
            target = CACHE / "java" / lib / name
            if lib == "validator" and name not in {"LuhnCheckDigit.java","ModulusCheckDigit.java","CheckDigitException.java","CheckDigit.java"}:
                continue
            if lib == "codec" and name not in {"Hex.java","DecoderException.java","EncoderException.java","BinaryEncoder.java","BinaryDecoder.java","Encoder.java","Decoder.java","CharEncoding.java"}:
                continue
            if not target.exists():
                target.parent.mkdir(exist_ok=True)
                data = urllib.request.urlopen(f"https://raw.githubusercontent.com/Intelligent-CAT-Lab/AlphaTrans/{COMMIT}/{path}", timeout=45).read()
            else:
                data = target.read_bytes()
            digest = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            if digest != entry["sha"]:
                raise ValueError(path)
            if not target.exists():
                target.write_bytes(data)
            files[lib][name] = {"path":path,"git_blob":digest}
    return files

if __name__ == "__main__":
    print(json.dumps(prepare(), indent=2))
