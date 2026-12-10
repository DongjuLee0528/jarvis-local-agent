import json
import os
import stat
from pathlib import Path

MAX_FILE_BYTES = 16 * 1024
MAX_ENTRIES = 100
TOOLS = [
    {"type": "function", "function": {"name": name, "description": description,
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                       "required": ["path"], "additionalProperties": False}}}
    for name, description in (
        ("list_files", "List visible files and directories in the approved workspace"),
        ("read_file", "Read a small UTF-8 file in the approved workspace"),
    )
]


def visible(name: str) -> bool:
    lower = name.lower()
    return not (name.startswith(".") or lower.startswith("id_") or lower.endswith((".env", ".pem", ".key")))


def parts_for(path: str) -> list[str]:
    if not isinstance(path, str) or not path or path.startswith("/") or "\x00" in path:
        raise ValueError("Invalid workspace path")
    parts = [] if path == "." else path.split("/")
    if any(part in ("", ".", "..") or not visible(part) for part in parts):
        raise ValueError("Path leaves the visible workspace")
    return parts


def open_workspace_path(workspace: Path, parts: list[str], directory: bool) -> int:
    fd = os.open(workspace, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for index, part in enumerate(parts):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            if index < len(parts) - 1 or directory:
                flags |= os.O_DIRECTORY
            next_fd = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        return fd
    except BaseException:
        os.close(fd)
        raise


def execute_tool(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") not in ("list_files", "read_file"):
        raise ValueError("Unknown tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid tool arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path"}:
        raise ValueError("Tool requires only a path")
    parts = parts_for(args["path"])
    if function["name"] == "read_file" and not parts:
        raise ValueError("A file path is required")
    fd = open_workspace_path(workspace, parts, function["name"] == "list_files")
    try:
        if function["name"] == "list_files":
            names = sorted(name for name in os.listdir(fd) if visible(name))
            if len(names) > MAX_ENTRIES:
                raise ValueError("Directory has too many entries")
            entries = []
            for name in names:
                mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
                if stat.S_ISDIR(mode):
                    entries.append({"name": name, "type": "directory"})
                elif stat.S_ISREG(mode):
                    entries.append({"name": name, "type": "file"})
            return json.dumps(entries, ensure_ascii=False)
        size = os.fstat(fd)
        if not stat.S_ISREG(size.st_mode) or size.st_size > MAX_FILE_BYTES:
            raise ValueError("File is not a small regular file")
        content = os.read(fd, MAX_FILE_BYTES + 1)
        if len(content) > MAX_FILE_BYTES:
            raise ValueError("File is too large")
        return content.decode("utf-8")
    finally:
        os.close(fd)
