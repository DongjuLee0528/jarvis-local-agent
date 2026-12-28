import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_TEXT_BYTES = 8 * 1024
INSPECT_PDF_TOOL = {"type": "function", "function": {
    "name": "inspect_pdf", "description": "Read at most the first five pages of a workspace PDF as bounded text",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}


def inspect_pdf(workspace: Path, path: str) -> dict:
    parts = parts_for(path)
    if not parts or Path(parts[-1]).suffix.lower() != ".pdf":
        raise ValueError("Choose a PDF in the approved workspace")
    executable = shutil.which("pdftotext")
    if executable is None:
        raise RuntimeError("pdftotext is not installed")
    fd = open_workspace_path(workspace, parts, directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_PDF_BYTES:
            raise ValueError("PDF must be a regular file of at most 20 MiB")
        with os.fdopen(os.dup(fd), "rb") as source:
            data = source.read(MAX_PDF_BYTES + 1)
        if len(data) > MAX_PDF_BYTES or not data.startswith(b"%PDF-"):
            raise ValueError("PDF is invalid or exceeds 20 MiB")
        with tempfile.TemporaryFile() as output:
            try:
                result = subprocess.run([executable, "-f", "1", "-l", "5", "-layout", "-", "-"],
                                        input=data, stdout=output, stderr=subprocess.PIPE,
                                        timeout=20, check=False)
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("PDF inspection timed out") from exc
            if result.returncode:
                raise RuntimeError(f"PDF inspection failed: {result.stderr[:400].decode('utf-8', errors='replace')}")
            if output.tell() > MAX_TEXT_BYTES:
                raise ValueError("The first five PDF pages exceed the 8 KiB text limit")
            output.seek(0)
            text = output.read().decode("utf-8")
        return {"path": path, "text": text, "scope": "first five pages", "text_extracted": bool(text.strip())}
    finally:
        os.close(fd)


def execute_pdf_tool(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "inspect_pdf":
        raise ValueError("Unknown PDF tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid PDF arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path"}:
        raise ValueError("PDF tool requires only a path")
    return json.dumps(inspect_pdf(workspace, args["path"]), ensure_ascii=False)
