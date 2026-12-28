import difflib
import json
import os
import secrets
import stat
from pathlib import Path

MAX_FILE_BYTES = 16 * 1024
MAX_RANGE_FILE_BYTES = 256 * 1024
MAX_RANGE_RESULT_BYTES = 8 * 1024
MAX_ENTRIES = 100
MAX_SEARCH_ENTRIES = 200
MAX_SEARCH_MATCHES = 20
MAX_SEARCH_DEPTH = 4
TOOLS = [
    {"type": "function", "function": {"name": name, "description": description,
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                       "required": ["path"], "additionalProperties": False}}}
    for name, description in (
        ("list_files", "List visible files and directories in the approved workspace"),
        ("read_file", "Read a small UTF-8 file in the approved workspace"),
    )
]
SEARCH_TOOL = {"type": "function", "function": {
    "name": "search_files",
    "description": "Search visible UTF-8 workspace files for a literal, case-sensitive string; returns paths, line numbers, and bounded snippets",
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string"}, "query": {"type": "string"}},
        "required": ["path", "query"], "additionalProperties": False},
}}
READ_RANGE_TOOL = {"type": "function", "function": {
    "name": "read_file_range", "description": "Read a numbered line range from a visible UTF-8 workspace file up to 256 KiB",
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string"}, "start_line": {"type": "integer"}, "max_lines": {"type": "integer"}},
        "required": ["path", "start_line", "max_lines"], "additionalProperties": False},
}}
EDIT_TOOL = {"type": "function", "function": {
    "name": "replace_in_file",
    "description": "Propose one exact text replacement in an existing UTF-8 workspace file; the host shows a diff and asks the user before saving",
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}},
        "required": ["path", "old", "new"], "additionalProperties": False},
}}
CREATE_TOOL = {"type": "function", "function": {
    "name": "create_file",
    "description": "Propose a new UTF-8 workspace file; the host shows all contents and asks the user before creating it",
    "parameters": {"type": "object", "properties": {
        "path": {"type": "string"}, "content": {"type": "string"}},
        "required": ["path", "content"], "additionalProperties": False},
}}
DIRECTORY_TOOL = {"type": "function", "function": {
    "name": "create_directory",
    "description": "Propose a new workspace directory; the host asks the user before creating it",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}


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


def validate_python_syntax(path: str, content: str) -> bool:
    if not path.endswith(".py"):
        return False
    try:
        compile(content, path, "exec")
    except SyntaxError as exc:
        raise ValueError(f"Invalid Python syntax in {path} at line {exc.lineno}: {exc.msg}") from exc
    return True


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


def execute_read_range_tool(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "read_file_range":
        raise ValueError("Unknown range tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid range arguments") from exc
    if (not isinstance(args, dict) or set(args) != {"path", "start_line", "max_lines"}
            or type(args["start_line"]) is not int or type(args["max_lines"]) is not int
            or args["start_line"] < 1 or not 1 <= args["max_lines"] <= 100):
        raise ValueError("Range requires path, a positive start line, and 1-100 lines")
    parts = parts_for(args["path"])
    if not parts:
        raise ValueError("A file path is required")
    fd = open_workspace_path(workspace, parts, directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_RANGE_FILE_BYTES:
            raise ValueError("File must be a regular UTF-8 file of at most 256 KiB")
        data = os.read(fd, MAX_RANGE_FILE_BYTES + 1)
        if len(data) > MAX_RANGE_FILE_BYTES:
            raise ValueError("File is too large")
        lines = data.decode("utf-8").splitlines(keepends=True)
        start = args["start_line"]
        if start > len(lines):
            raise ValueError("Start line is beyond the end of the file")
        selected = []
        for line in lines[start - 1:start - 1 + args["max_lines"]]:
            if len(("".join(selected) + line).encode("utf-8")) > MAX_RANGE_RESULT_BYTES:
                if not selected:
                    raise ValueError("A single line exceeds the range result limit")
                break
            selected.append(line)
        end = start + len(selected) - 1
        return json.dumps({"path": args["path"], "start_line": start, "end_line": end,
                           "total_lines": len(lines), "text": "".join(selected),
                           "truncated": end < len(lines)}, ensure_ascii=False)
    finally:
        os.close(fd)


def execute_search_tool(workspace: Path, call: dict) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "search_files":
        raise ValueError("Unknown search tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid search arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path", "query"}:
        raise ValueError("Search requires path and query")
    parts = parts_for(args["path"])
    query = args["query"]
    if not isinstance(query, str) or not query or any(char in query for char in "\r\n") or len(query.encode("utf-8")) > 128:
        raise ValueError("Search query must be a single line of at most 128 UTF-8 bytes")

    pending = [(parts, 0)]
    matches = []
    scanned_files = skipped_files = visited = 0
    result_bytes = 100
    truncated = False
    while pending and not truncated:
        directory_parts, depth = pending.pop(0)
        directory_fd = open_workspace_path(workspace, directory_parts, directory=True)
        try:
            names = sorted(name for name in os.listdir(directory_fd) if visible(name))
            if len(names) > MAX_ENTRIES:
                raise ValueError("Directory has too many entries")
            for name in names:
                mode = os.stat(name, dir_fd=directory_fd, follow_symlinks=False).st_mode
                if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                    continue
                if visited >= MAX_SEARCH_ENTRIES:
                    truncated = True
                    break
                visited += 1
                file_parts = directory_parts + [name]
                if stat.S_ISDIR(mode):
                    if depth < MAX_SEARCH_DEPTH:
                        pending.append((file_parts, depth + 1))
                    else:
                        truncated = True
                    continue
                file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
                try:
                    info = os.fstat(file_fd)
                    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE_BYTES:
                        skipped_files += 1
                        continue
                    data = os.read(file_fd, MAX_FILE_BYTES + 1)
                finally:
                    os.close(file_fd)
                if len(data) > MAX_FILE_BYTES:
                    skipped_files += 1
                    continue
                try:
                    content = data.decode("utf-8")
                except UnicodeDecodeError:
                    skipped_files += 1
                    continue
                scanned_files += 1
                for number, line in enumerate(content.splitlines(), 1):
                    position = line.find(query)
                    if position < 0:
                        continue
                    start = max(0, position - 80)
                    snippet = line[start:start + 240]
                    match = {"path": "/".join(file_parts), "line": number,
                             "text": ("..." if start else "") + snippet + ("..." if start + 240 < len(line) else "")}
                    match_bytes = len(json.dumps(match, ensure_ascii=False).encode("utf-8"))
                    if result_bytes + match_bytes > 8 * 1024:
                        truncated = True
                        break
                    matches.append(match)
                    result_bytes += match_bytes
                    if len(matches) >= MAX_SEARCH_MATCHES:
                        truncated = True
                        break
                if truncated:
                    break
        finally:
            os.close(directory_fd)
    return json.dumps({"matches": matches, "scanned_files": scanned_files,
                       "skipped_files": skipped_files, "truncated": truncated}, ensure_ascii=False)


def execute_edit_tool(workspace: Path, call: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "replace_in_file":
        raise ValueError("Unknown edit tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid edit arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path", "old", "new"}:
        raise ValueError("Edit requires path, old, and new")
    parts = parts_for(args["path"])
    old, new = args["old"], args["new"]
    if not parts or not isinstance(old, str) or not isinstance(new, str) or not old or old == new:
        raise ValueError("Edit requires a file and a nonempty change")
    if len(old.encode("utf-8")) > MAX_FILE_BYTES or len(new.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValueError("Edit text is too large")

    parent_fd = open_workspace_path(workspace, parts[:-1], directory=True)
    try:
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        try:
            original_stat = os.fstat(fd)
            if not stat.S_ISREG(original_stat.st_mode) or original_stat.st_size > MAX_FILE_BYTES:
                raise ValueError("File is not a small regular file")
            original_bytes = os.read(fd, MAX_FILE_BYTES + 1)
            if len(original_bytes) > MAX_FILE_BYTES:
                raise ValueError("File is too large")
            original = original_bytes.decode("utf-8")
        finally:
            os.close(fd)
        if original.count(old) != 1:
            raise ValueError("Old text must occur exactly once")
        updated = original.replace(old, new, 1)
        updated_bytes = updated.encode("utf-8")
        if len(updated_bytes) > MAX_FILE_BYTES:
            raise ValueError("Edited file is too large")
        syntax_checked = validate_python_syntax(args["path"], updated)
        diff = "".join(difflib.unified_diff(original.splitlines(keepends=True), updated.splitlines(keepends=True),
                                            fromfile=args["path"], tofile=args["path"] + " (proposed)"))
        if not approve(diff):
            return json.dumps({"status": "declined", "path": args["path"]})
        current_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        try:
            current_stat = os.fstat(current_fd)
            if (current_stat.st_dev, current_stat.st_ino) != (original_stat.st_dev, original_stat.st_ino) or os.read(current_fd, MAX_FILE_BYTES + 1) != original_bytes:
                raise RuntimeError("File changed after preview; edit cancelled")
        finally:
            os.close(current_fd)
        temporary = ".jarvis-edit-" + secrets.token_hex(16)
        temp_fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
        try:
            with os.fdopen(temp_fd, "wb") as output:
                output.write(updated_bytes)
                output.flush()
                os.fchmod(output.fileno(), stat.S_IMODE(original_stat.st_mode))
            current_stat = os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
            if (current_stat.st_dev, current_stat.st_ino) != (original_stat.st_dev, original_stat.st_ino):
                raise RuntimeError("File changed before save; edit cancelled")
            os.replace(temporary, parts[-1], src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        finally:
            try:
                os.unlink(temporary, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        verified_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        try:
            if not stat.S_ISREG(os.fstat(verified_fd).st_mode) or os.read(verified_fd, MAX_FILE_BYTES + 1) != updated_bytes:
                raise RuntimeError(f"Saved file {args['path']} did not match the approved edit")
        finally:
            os.close(verified_fd)
        return json.dumps({"status": "applied", "path": args["path"], "verified": True, "python_syntax_checked": syntax_checked})
    finally:
        os.close(parent_fd)


def execute_create_tool(workspace: Path, call: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "create_file":
        raise ValueError("Unknown create tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid create arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path", "content"}:
        raise ValueError("Create requires path and content")
    parts = parts_for(args["path"])
    content = args["content"]
    if not parts or not isinstance(content, str):
        raise ValueError("Create requires a file path and UTF-8 content")
    content_bytes = content.encode("utf-8")
    if len(content_bytes) > MAX_FILE_BYTES:
        raise ValueError("New file is too large")
    syntax_checked = validate_python_syntax(args["path"], content)

    parent_fd = open_workspace_path(workspace, parts[:-1], directory=True)
    try:
        try:
            os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError("Workspace file already exists")
        diff = "".join(difflib.unified_diff([], content.splitlines(keepends=True),
                                            fromfile="/dev/null", tofile=args["path"] + " (proposed)"))
        if not diff:
            diff = f"--- /dev/null\n+++ {args['path']} (proposed empty file)\n"
        if not approve(diff):
            return json.dumps({"status": "declined", "path": args["path"]})
        temporary = ".jarvis-create-" + secrets.token_hex(16)
        temp_fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent_fd)
        try:
            with os.fdopen(temp_fd, "wb") as output:
                output.write(content_bytes)
                output.flush()
            os.link(temporary, parts[-1], src_dir_fd=parent_fd, dst_dir_fd=parent_fd, follow_symlinks=False)
        finally:
            os.unlink(temporary, dir_fd=parent_fd)
        verified_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent_fd)
        try:
            if not stat.S_ISREG(os.fstat(verified_fd).st_mode) or os.read(verified_fd, MAX_FILE_BYTES + 1) != content_bytes:
                raise RuntimeError(f"Created file {args['path']} did not match the approved content")
        finally:
            os.close(verified_fd)
        return json.dumps({"status": "applied", "path": args["path"], "verified": True, "python_syntax_checked": syntax_checked})
    finally:
        os.close(parent_fd)


def execute_directory_tool(workspace: Path, call: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict) or function.get("name") != "create_directory":
        raise ValueError("Unknown directory tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid directory arguments") from exc
    if not isinstance(args, dict) or set(args) != {"path"}:
        raise ValueError("Directory requires only a path")
    parts = parts_for(args["path"])
    if not parts:
        raise ValueError("A directory path is required")
    parent_fd = open_workspace_path(workspace, parts[:-1], directory=True)
    try:
        try:
            os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError("Workspace path already exists")
        if not approve(f"Create directory: {args['path']}/\n"):
            return json.dumps({"status": "declined", "path": args["path"]})
        os.mkdir(parts[-1], 0o700, dir_fd=parent_fd)
        if not stat.S_ISDIR(os.stat(parts[-1], dir_fd=parent_fd, follow_symlinks=False).st_mode):
            raise RuntimeError(f"Created path {args['path']} is not a directory")
        return json.dumps({"status": "applied", "path": args["path"], "verified": True})
    finally:
        os.close(parent_fd)
