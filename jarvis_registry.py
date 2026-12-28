import hashlib
import json
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent
REGISTRY_PATH = SKILL_ROOT / "skills/registry.json"
HOST_GRANTS = {
    "ponytail": [],
    "api-contract-review": [],
    "software-debugging": [],
    "graphify": ["graphify_query"],
    "security-review": [],
    "unslop": [],
    "hardware-control-review": [],
    "hardware-debugging": [],
    "embedded-security-review": [],
    "ml-data-model-review": [],
    "frontend-design": [],
    "ponytail-review": [],
    "hwp-hwpx-documents": ["inspect_document", "read_hwpx_outline", "read_hwpx_block", "replace_document_text", "edit_hwpx_blocks", "create_hwpx_from_markdown"],
    "ponytail-help": [],
    "ponytail-debt": [],
    "agent-security-audit": [],
    "video-planning": [],
    "motion-design-craft": [],
    "ffmpeg-essentials": ["probe_media", "transform_media"],
    "pdf-documents": ["inspect_pdf"],
    "office-documents": ["inspect_office_document", "replace_office_text"],
    "owasp-secrets-scan": ["scan_file_secrets"],
    "external-skill-scan": ["scan_external_skill"],
    "owasp-mcp-server-review": [],
    "owasp-agentic-ai-risk-assess": [],
    "owasp-code-review-security": [],
    "owasp-iac-security-review": [],
    "agents-video-thumbnails": [],
    "agents-video-vertical-shorts": [],
    "owasp-web-security-review": [],
    "owasp-api-security-review": [],
    "owasp-mobile-code-review": [],
}
FIELDS = {"name", "status", "path", "source", "license", "sha256", "allowed_tools"}


def load_registry() -> dict[str, dict]:
    try:
        if REGISTRY_PATH.is_symlink():
            raise ValueError("Registry cannot be a symbolic link")
        document = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise RuntimeError(f"Skill registry unavailable: {exc}") from exc
    if not isinstance(document, dict) or document.get("version") != 1 or not isinstance(document.get("skills"), list):
        raise RuntimeError("Skill registry has an invalid format")
    entries = {}
    for entry in document["skills"]:
        if (not isinstance(entry, dict) or set(entry) != FIELDS
                or not isinstance(entry["name"], str) or not entry["name"] or entry["name"] in entries
                or entry["status"] not in ("approved", "reference", "proposed")
                or not isinstance(entry["allowed_tools"], list)):
            raise RuntimeError("Skill registry has an invalid or duplicate entry")
        entries[entry["name"]] = entry
    return entries


def project_file(relative: str) -> Path:
    if not isinstance(relative, str):
        raise ValueError("Invalid skill path")
    parts = Path(relative)
    if parts.is_absolute() or not parts.parts or any(part in (".", "..") for part in parts.parts):
        raise ValueError("Invalid skill path")
    if parts.parts[:2] == ("skills", "quarantine"):
        raise ValueError("Quarantined skills cannot be loaded")
    path = SKILL_ROOT
    for part in parts.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("Skill path contains a symbolic link")
    return path


def load_approved_skill(registry: dict[str, dict], name: str) -> str:
    entry = registry.get(name)
    if not entry or entry["status"] != "approved":
        raise RuntimeError(f"{name} skill is not approved")
    if name not in HOST_GRANTS or entry["allowed_tools"] != HOST_GRANTS[name]:
        raise RuntimeError(f"{name} skill verification failed: tool grant mismatch")
    digest = entry["sha256"]
    if not isinstance(digest, str) or len(digest) != 64 or any(character not in "0123456789abcdef" for character in digest):
        raise RuntimeError(f"{name} skill verification failed: invalid SHA-256")
    try:
        if not entry["path"].startswith(("skills/approved/", "skills/third_party/")):
            raise ValueError("Approved skill is outside approved directories")
        skill_path = project_file(entry["path"])
        license_path = project_file(entry["license"])
        source_path = project_file(entry["source"])
        data = skill_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest or not license_path.is_file() or not license_path.read_bytes() or not source_path.is_file():
            raise ValueError("Hash, license, or source verification failed")
        return data.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise RuntimeError(f"{name} skill unavailable: {exc}") from exc
    except (ValueError, AttributeError) as exc:
        raise RuntimeError(f"{name} skill verification failed: {exc}") from exc
