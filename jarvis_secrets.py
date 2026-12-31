import json
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for

MAX_SCAN_BYTES = 256 * 1024
SCAN_SECRETS_TOOL = {"type": "function", "function": {
    "name": "scan_file_secrets", "description": "Use local Gitleaks to scan one visible workspace file without returning secret values",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}


def scan_file_secrets(workspace: Path, path: str) -> dict:
    parts = parts_for(path)
    if not parts:
        raise ValueError("Choose one visible workspace file")
    executable = shutil.which("gitleaks")
    if executable is None:
        raise RuntimeError("Gitleaks is not installed")
    fd = open_workspace_path(workspace, parts, directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_SCAN_BYTES:
            raise ValueError("Choose a regular file of at most 256 KiB")
        with os.fdopen(os.dup(fd), "rb") as source:
            data = source.read(MAX_SCAN_BYTES + 1)
        if len(data) > MAX_SCAN_BYTES:
            raise ValueError("File exceeds 256 KiB")
    finally:
        os.close(fd)
    try:
        result = subprocess.run([executable, "stdin", "--redact=100", "--report-format", "json",
                                 "--report-path", "-", "--no-banner"], input=data,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Gitleaks scan timed out") from exc
    if result.returncode not in (0, 1) or len(result.stdout) > 256 * 1024:
        raise RuntimeError("Gitleaks scan failed")
    try:
        findings = json.loads(result.stdout or b"[]")
    except (ValueError, UnicodeError) as exc:
        raise RuntimeError("Gitleaks returned an invalid report") from exc
    if not isinstance(findings, list) or any(not isinstance(item, dict) for item in findings):
        raise RuntimeError("Gitleaks returned an invalid report")
    if (result.returncode == 0 and findings) or (result.returncode == 1 and not findings):
        raise RuntimeError("Gitleaks result and exit code disagree")
    limited = []
    for item in findings[:20]:
        rule = item.get("RuleID")
        line = item.get("StartLine")
        limited.append({"rule": rule if isinstance(rule, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,80}", rule) else "unknown",
                        "line": line if type(line) is int and 0 < line <= 1000000 else None})
    return {"path": path, "finding_count": len(findings), "findings": limited,
            "truncated": len(findings) > len(limited), "values_redacted": True}


def execute_secrets_tool(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "scan_file_secrets":
        raise ValueError("Unknown secret scan tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid secret scan arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path"}:
        raise ValueError("Secret scan requires only a path")
    return json.dumps(scan_file_secrets(workspace, args["path"]), ensure_ascii=False)
