import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from jarvis_files import open_workspace_path

GRAPH_PATH = ("graphify-out", "graph.json")
MAX_GRAPH_BYTES = 20 * 1024 * 1024
GRAPHIFY_TOOL = {"type": "function", "function": {
    "name": "graphify_query",
    "description": "Query the existing Graphify graph in the approved workspace without changing it",
    "parameters": {"type": "object", "properties": {"question": {"type": "string"}},
                   "required": ["question"], "additionalProperties": False},
}}


def graph_available(workspace: Path) -> bool:
    try:
        fd = open_workspace_path(workspace, list(GRAPH_PATH), directory=False)
    except (OSError, ValueError):
        return False
    try:
        info = os.fstat(fd)
        return stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_GRAPH_BYTES
    finally:
        os.close(fd)


def execute_graphify_query(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "graphify_query":
        raise ValueError("Unknown Graphify tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Graphify arguments") from exc
    if not isinstance(args, dict) or set(args) != {"question"} or not isinstance(args["question"], str) or not 0 < len(args["question"]) <= 500:
        raise ValueError("Graphify requires one short question")
    executable = shutil.which("graphify")
    if executable is None:
        raise RuntimeError("Graphify CLI is not installed")
    fd = open_workspace_path(workspace, list(GRAPH_PATH), directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_GRAPH_BYTES:
            raise ValueError("Graphify graph is missing or exceeds 20 MiB")
        with tempfile.TemporaryDirectory(prefix="jarvis-graphify-") as temporary:
            graph_copy = Path(temporary) / "graph.json"
            with os.fdopen(os.dup(fd), "rb") as source, graph_copy.open("wb") as target:
                shutil.copyfileobj(source, target)
            if graph_copy.stat().st_size > MAX_GRAPH_BYTES:
                raise ValueError("Graphify graph exceeds 20 MiB")
            try:
                result = subprocess.run(
                    [executable, "query", args["question"], "--graph", str(graph_copy), "--budget", "1000"],
                    cwd=temporary,
                    env={"HOME": temporary, "TMPDIR": temporary, "PATH": os.environ.get("PATH", ""),
                         "GRAPHIFY_QUERY_LOG_DISABLE": "1", "PYTHONDONTWRITEBYTECODE": "1"},
                    capture_output=True, text=True, timeout=60, check=False,
                )
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("Graphify query timed out") from exc
            if result.returncode not in (0, 3, 4):
                raise RuntimeError(f"Graphify query failed (exit {result.returncode}): {result.stderr[:500]}")
            if len(result.stdout.encode("utf-8")) > 12 * 1024:
                raise ValueError("Graphify query result is too large")
            return json.dumps({"graph": "graphify-out/graph.json", "status": result.returncode,
                               "result": result.stdout.strip(), "freshness": "unverified"}, ensure_ascii=False)
    finally:
        os.close(fd)
