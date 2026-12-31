import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from jarvis_registry import project_file

MANIFEST = "skills/EXTERNAL_SOURCE_MANIFEST.json"
SCAN_EXTERNAL_SKILL_TOOL = {"type": "function", "function": {
    "name": "scan_external_skill", "description": "Run local Cisco AI Skill Scanner on one registered external source skill without executing it",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}},
                   "required": ["name"], "additionalProperties": False},
}}


def scan_external_skill(name: str) -> dict:
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9-]{1,79}", name):
        raise ValueError("Choose one registered external skill name")
    executable = shutil.which("skill-scanner")
    if executable is None:
        raise RuntimeError("Cisco AI Skill Scanner is not installed")
    manifest = json.loads(project_file(MANIFEST).read_text(encoding="utf-8"))
    entries = [entry for entry in manifest["skills"] if Path(entry["path"]).parent.name == name]
    if len(entries) != 1:
        raise ValueError("External skill name is not unique and registered")
    entry = entries[0]
    if not entry["path"].startswith("skills/third_party/source_snapshots/"):
        raise ValueError("External skill source is outside the reviewed snapshot directory")
    source = project_file(entry["path"])
    license_file = project_file(entry["license_path"])
    if (not source.is_file() or not license_file.is_file()
            or hashlib.sha256(source.read_bytes()).hexdigest() != entry["sha256"]):
        raise RuntimeError("External skill source or license could not be verified")
    try:
        result = subprocess.run(
            [executable, "scan", str(source.parent), "--format", "json", "--compact",
             "--policy", "low-noise", "--cel-mode", "off"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=45, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("External skill scan timed out") from exc
    if result.returncode != 0 or len(result.stdout.encode("utf-8")) > 1024 * 1024:
        raise RuntimeError("External skill scanner failed")
    try:
        report = json.loads(result.stdout)
        findings = report["findings"]
        count = report["findings_count"]
        safe = report["is_safe"]
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError("External skill scanner returned an invalid report") from exc
    if (not isinstance(findings, list) or type(count) is not int or count != len(findings)
            or type(safe) is not bool):
        raise RuntimeError("External skill scanner returned an invalid report")
    limited = []
    for item in findings[:20]:
        if not isinstance(item, dict):
            raise RuntimeError("External skill scanner returned an invalid finding")
        rule = item.get("rule_id")
        severity = item.get("severity")
        filename = item.get("file_path")
        limited.append({
            "rule": rule if isinstance(rule, str) and re.fullmatch(r"[A-Z0-9_-]{1,80}", rule) else "unknown",
            "severity": severity if severity in ("INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL") else "unknown",
            "file": filename if isinstance(filename, str) and re.fullmatch(r"[A-Za-z0-9_./-]{1,200}", filename) and ".." not in Path(filename).parts else "unknown",
        })
    return {"name": name, "scanner_flagged": not safe, "finding_count": count,
            "findings": limited, "truncated": count > len(limited),
            "scope": "automated local source triage; no source execution or approval"}


def execute_skill_scan_tool(call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "scan_external_skill":
        raise ValueError("Unknown external skill scan tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid external skill scan arguments") from exc
    if not isinstance(args, dict) or set(args) != {"name"}:
        raise ValueError("External skill scan requires only a name")
    return json.dumps(scan_external_skill(args["name"]), ensure_ascii=False)
