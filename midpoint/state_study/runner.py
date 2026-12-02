"""Run the Java and Python state tracers and cache their output."""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CACHE = HERE / "cache"


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]


def java_trace(cases):
    """Trace the pinned Java library on these cases (trusted code, runs on the host)."""
    CACHE.mkdir(exist_ok=True)
    out = CACHE / f"java-{_digest(cases)}.json"
    if not out.exists():
        build = HERE / "build"
        if not (build / "StateTracer.class").exists():
            build.mkdir(exist_ok=True)
            subprocess.run(["javac", "-g", "-d", str(build), str(HERE / "java/StateTracer.java")], check=True)
        cp = str(ROOT / "java/target/classes") + os.pathsep + (ROOT / "java/target/classpath.txt").read_text().strip()
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(cases, f)
        try:
            subprocess.run(["java", "-cp", str(build), "StateTracer", cp, f.name, str(out)],
                           check=True, timeout=1800, capture_output=True)
        finally:
            os.unlink(f.name)
    data = json.loads(out.read_text())
    rows = json.loads(data["oracle_stdout"])
    if len(rows) != len(cases) or len(data["cases"]) != len(cases):
        raise RuntimeError("Java trace does not cover every case")
    return [{"row": r, "calls": t["calls"], "truncated": t["truncated"]} for r, t in zip(rows, data["cases"])]


def _image():
    lock = json.loads((ROOT / ".cache/container-images.json").read_text())
    return lock["images"]["cpython"]["id"]


def py_trace(source, cases, timeout=900):
    """Trace a candidate inside the pinned, network-less CPython container."""
    CACHE.mkdir(exist_ok=True)
    key = _digest({"src": hashlib.sha256(source.encode()).hexdigest(), "cases": cases,
                   "tracer": hashlib.sha256((HERE / "pytracer.py").read_bytes()).hexdigest()})
    out = CACHE / f"py-{key}.json"
    if out.exists():
        return json.loads(out.read_text())
    name = "state-trace-" + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="state-trace-") as tmp:
        cand, tracer = Path(tmp) / "candidate.py", Path(tmp) / "tracer.py"
        cand.write_text(source, encoding="utf-8")
        shutil.copyfile(HERE / "pytracer.py", tracer)
        for p in (cand, tracer):
            p.chmod(0o444)
        command = ["docker", "run", "--name", name, "--pull=never", "--interactive", "--rm",
                   "--network=none", "--read-only", "--user=65532:65532", "--cap-drop=ALL",
                   "--security-opt=no-new-privileges", "--cpus=1", "--memory=768m", "--memory-swap=768m",
                   "--pids-limit=128", "--ulimit=nofile=256:256", "--ipc=none", "--log-driver=none",
                   "--workdir=/tmp", "--tmpfs=/tmp:rw,nosuid,nodev,noexec,size=64m,mode=1777",
                   "--env=HOME=/tmp", "--env=LANG=C.UTF-8", "--env=LC_ALL=C.UTF-8", "--env=TZ=UTC",
                   "--env=PYTHONDONTWRITEBYTECODE=1",
                   "--mount", f"type=bind,src={cand},dst=/candidate.py,readonly",
                   "--mount", f"type=bind,src={tracer},dst=/tracer.py,readonly",
                   "--entrypoint", "python3", _image(), "-I", "/tracer.py"]
        try:
            proc = subprocess.run(command, input=json.dumps(cases, ensure_ascii=True), capture_output=True,
                                  text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "--force", name], capture_output=True)
            result = [{"row": {"id": c["id"], "status": "timeout"}, "calls": [], "truncated": False} for c in cases]
            return result
    if proc.returncode != 0:
        status = "syntax_error" if "SyntaxError" in proc.stderr else "execution_error"
        result = [{"row": {"id": c["id"], "status": status, "detail": proc.stderr[-1500:]}, "calls": [],
                   "truncated": False} for c in cases]
    else:
        result = json.loads(proc.stdout)
    out.write_text(json.dumps(result))
    return result
