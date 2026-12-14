import json
import os
import re
import resource
import select
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from jarvis_files import execute_tool, parts_for

MAX_TEST_ENTRIES = 128
MAX_TEST_BYTES = 512 * 1024
MAX_TEST_OUTPUT = 8 * 1024
TEST_TIMEOUT = 20
TEST_TOOL = {"type": "function", "function": {
    "name": "run_python_tests",
    "description": "Run unittest in a sandbox; path is the project root containing tests/, or the tests/ directory itself",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}
TEST_SCRIPT = """import sys
import unittest
sys.path.insert(0, ".")
suite = unittest.defaultTestLoader.discover("tests")
if suite.countTestCases() == 0:
    print("No unittest cases were discovered")
    sys.exit(3)
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(not result.wasSuccessful())
"""


def copy_test_workspace(workspace: Path, path: str, target: Path) -> int:
    parts_for(path)
    pending = [(path, target, 0)]
    entries_seen = total_bytes = files = 0
    while pending:
        source, destination, depth = pending.pop()
        listing = execute_tool(workspace, {"type": "function", "function": {
            "name": "list_files", "arguments": json.dumps({"path": source})}})
        entries = json.loads(listing)
        entries_seen += len(entries)
        if entries_seen > MAX_TEST_ENTRIES:
            raise ValueError("Test workspace has too many visible entries")
        for entry in entries:
            child = entry["name"] if source == "." else source + "/" + entry["name"]
            output = destination / entry["name"]
            if entry["type"] == "directory":
                if depth >= 4:
                    raise ValueError("Test workspace exceeds four directory levels")
                output.mkdir()
                pending.append((child, output, depth + 1))
            else:
                content = execute_tool(workspace, {"type": "function", "function": {
                    "name": "read_file", "arguments": json.dumps({"path": child})}})
                data = content.encode("utf-8")
                total_bytes += len(data)
                if total_bytes > MAX_TEST_BYTES:
                    raise ValueError("Test workspace exceeds 512 KiB")
                output.write_bytes(data)
                files += 1
    return files


def sandbox_profile(directory: Path, interpreter: Path, prefix: Path) -> str:
    ancestors = {Path("/"), *directory.parents, *prefix.parents, *interpreter.parents}
    literals = " ".join(f"(literal {json.dumps(str(item))})" for item in sorted(ancestors, key=str))
    return (
        "(version 1)(deny default)"
        f"(allow process-exec (literal {json.dumps(str(interpreter))}))"
        f"(allow file-read* {literals} (subpath \"/System\") (subpath \"/usr/lib\")"
        f" (subpath {json.dumps(str(prefix))}) (subpath {json.dumps(str(directory))}))"
        f"(allow file-write* (subpath {json.dumps(str(directory))}))"
    )


def run_sandboxed_unittest(directory: Path) -> tuple[int, str, bool, bool]:
    executable = Path("/usr/bin/sandbox-exec")
    if sys.platform != "darwin" or not executable.is_file():
        raise RuntimeError("macOS sandbox-exec is required for Python tests")
    interpreter = Path(sys.executable).resolve()
    prefix = Path(sys.base_prefix).resolve()
    profile = sandbox_profile(directory, interpreter, prefix)
    command = [str(executable), "-p", profile, str(interpreter), "-I", "-c", TEST_SCRIPT]
    environment = {"TMPDIR": str(directory), "PYTHONDONTWRITEBYTECODE": "1",
                   "PYTHONNOUSERSITE": "1", "PYTHONUTF8": "1"}

    def limit_resources():
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))

    process = subprocess.Popen(command, cwd=directory, env=environment, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=limit_resources)
    output = bytearray()
    truncated = timed_out = False
    deadline = time.monotonic() + TEST_TIMEOUT
    try:
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            readable, _, _ = select.select([process.stdout], [], [], min(remaining, 0.25))
            if not readable:
                continue
            chunk = os.read(process.stdout.fileno(), 4096)
            if not chunk:
                break
            output.extend(chunk)
            if len(output) > MAX_TEST_OUTPUT:
                del output[:-MAX_TEST_OUTPUT]
                truncated = True
        if not timed_out:
            try:
                process.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                timed_out = True
        if timed_out:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
    finally:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        process.stdout.close()
    return process.returncode, output.decode("utf-8", errors="replace"), truncated, timed_out


def execute_python_tests(workspace: Path, call: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "run_python_tests":
        raise ValueError("Unknown Python test tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Python test arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path"}:
        raise ValueError("Python tests require only a workspace directory path")
    parts = parts_for(args["path"])
    project_path = args["path"]
    if parts and parts[-1] == "tests":
        project_path = "/".join(parts[:-1]) or "."
    with tempfile.TemporaryDirectory(prefix="jarvis-tests-") as temporary:
        directory = Path(temporary).resolve()
        files = copy_test_workspace(workspace, project_path, directory)
        tests = directory / "tests"
        if not tests.is_dir() or not any(tests.rglob("test*.py")):
            raise ValueError("No tests/test*.py files in the selected workspace directory")
        if not approve(f"Run Python unittest in an isolated copy of workspace/{project_path} ({files} files, 20-second limit)?\n"):
            return json.dumps({"status": "declined", "path": project_path})
        code, output, truncated, timed_out = run_sandboxed_unittest(directory)
        if code not in (0, 1) and not timed_out:
            raise RuntimeError(f"Python test sandbox failed (exit {code}): {output[:500]}")
        if not timed_out and not re.search(r"Ran [1-9][0-9]* tests? in ", output):
            raise RuntimeError(f"Python test runner did not complete: {output[:500]}")
        return json.dumps({"status": "timed_out" if timed_out else "passed" if code == 0 else "failed",
                           "path": project_path, "files": files, "output": output,
                           "truncated": truncated}, ensure_ascii=False)
