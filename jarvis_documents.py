import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for
from jarvis_hwpx import MAX_PACKAGE_BYTES, MAX_UNPACKED_BYTES, replace_hwpx_text

MAX_DOCUMENT_TEXT_BYTES = 8 * 1024
MAX_OUTLINE_CHARS = 1500
READ_HWPX_OUTLINE_TOOL = {"type": "function", "function": {
    "name": "read_hwpx_outline", "description": "Read bounded paragraph IDs and text from an inspected workspace HWPX document",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "after": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}
READ_HWPX_BLOCK_TOOL = {"type": "function", "function": {
    "name": "read_hwpx_block", "description": "Read the complete text of one paragraph ID shown in an inspected HWPX outline",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "id": {"type": "string"}},
                   "required": ["path", "id"], "additionalProperties": False},
}}
EDIT_HWPX_BLOCKS_TOOL = {"type": "function", "function": {
    "name": "edit_hwpx_blocks", "description": "Replace inspected HWPX paragraph or table-cell text by ID in a new copy after approval",
    "parameters": {"type": "object", "properties": {
        "source": {"type": "string"}, "output": {"type": "string"},
        "changes": {"type": "object", "additionalProperties": {"type": "string"}}},
        "required": ["source", "output", "changes"], "additionalProperties": False},
}}
CREATE_HWPX_MARKDOWN_TOOL = {"type": "function", "function": {
    "name": "create_hwpx_from_markdown", "description": "Create a new HWPX from short Markdown after approval",
    "parameters": {"type": "object", "properties": {
        "output": {"type": "string"}, "markdown": {"type": "string"}},
        "required": ["output", "markdown"], "additionalProperties": False},
}}
INSPECT_DOCUMENT_TOOL = {"type": "function", "function": {
    "name": "inspect_document", "description": "Read bounded text from a workspace HWP or HWPX document",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}
REPLACE_DOCUMENT_TOOL = {"type": "function", "function": {
    "name": "replace_document_text", "description": "After inspection, propose one exact text replacement in an HWP or HWPX file and save a new same-format copy with user approval",
    "parameters": {"type": "object", "properties": {
        "source": {"type": "string"}, "output": {"type": "string"},
        "old": {"type": "string"}, "new": {"type": "string"}},
        "required": ["source", "output", "old", "new"], "additionalProperties": False},
}}


def document_suffix(path: str) -> str:
    parts = parts_for(path)
    if not parts or Path(parts[-1]).suffix.lower() not in (".hwp", ".hwpx"):
        raise ValueError("Use an HWP or HWPX file in the approved workspace")
    return Path(parts[-1]).suffix.lower()


def inspect_document(workspace: Path, path: str) -> dict:
    suffix = document_suffix(path)
    fd = open_workspace_path(workspace, parts_for(path), directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PACKAGE_BYTES:
            raise ValueError("Document must be a regular file of at most 20 MiB")
        with tempfile.TemporaryDirectory(prefix=".jarvis-document-", dir=workspace) as temporary:
            copy = Path(temporary) / ("input" + suffix)
            with os.fdopen(os.dup(fd), "rb") as source, copy.open("wb") as target:
                shutil.copyfileobj(source, target)
            if copy.stat().st_size > MAX_PACKAGE_BYTES:
                raise ValueError("Document exceeds the 20 MiB limit")
            digest = hashlib.sha256(copy.read_bytes()).hexdigest()
            if suffix == ".hwp":
                from jakal_hwpx import HwpDocument

                document = HwpDocument.open(copy)
                header = document.binary_document().file_header()
                if header.password_protected or header.distributable:
                    raise ValueError("Protected HWP documents are unsupported")
            else:
                with zipfile.ZipFile(copy) as archive:
                    infos = archive.infolist()
                    if len(infos) > 1000 or sum(item.file_size for item in infos) > MAX_UNPACKED_BYTES:
                        raise ValueError("HWPX package exceeds the inspection limit")
                from jakal_hwpx import HwpxDocument

                document = HwpxDocument.open(copy)
                if document.is_distribution_protected:
                    raise ValueError("Distribution-protected HWPX documents are unsupported")
            text = document.get_document_text()
            encoded = text.encode("utf-8")
            if len(encoded) > MAX_DOCUMENT_TEXT_BYTES:
                raise ValueError("Document text exceeds the 8 KiB inspection limit")
            return {"path": path, "text": text, "sha256": digest, "format": suffix[1:]}
    finally:
        os.close(fd)


def replace_hwp_text(workspace: Path, source: str, output: str, old: str, new: str, expected_sha256: str) -> dict:
    if document_suffix(source) != ".hwp" or document_suffix(output) != ".hwp" or len(parts_for(output)) != 1:
        raise ValueError("Use an HWP input and a new HWP filename in the workspace root")
    if not old or old == new or len(old) > 2048 or len(new) > 2048 or len(old.encode("utf-16-le")) != len(new.encode("utf-16-le")):
        raise ValueError("HWP replacement must be nonempty and keep the same UTF-16 length")
    workspace_fd = open_workspace_path(workspace, [], directory=True)
    try:
        source_fd = open_workspace_path(workspace, parts_for(source), directory=False)
        try:
            info = os.fstat(source_fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PACKAGE_BYTES:
                raise ValueError("Input must be a regular HWP file of at most 20 MiB")
            with tempfile.TemporaryDirectory(prefix=".jarvis-hwp-", dir=workspace) as temporary:
                input_copy = Path(temporary) / "input.hwp"
                output_copy = Path(temporary) / "output.hwp"
                with os.fdopen(os.dup(source_fd), "rb") as source_file, input_copy.open("wb") as target_file:
                    shutil.copyfileobj(source_file, target_file)
                if input_copy.stat().st_size > MAX_PACKAGE_BYTES:
                    raise ValueError("Input must be a regular HWP file of at most 20 MiB")
                if hashlib.sha256(input_copy.read_bytes()).hexdigest() != expected_sha256:
                    raise RuntimeError("Document changed after inspection")
                from jakal_hwpx import HwpDocument

                document = HwpDocument.open(input_copy)
                header = document.binary_document().file_header()
                if header.password_protected or header.distributable:
                    raise ValueError("Protected HWP documents are unsupported")
                before = document.get_document_text()
                if before.count(old) != 1 or document.replace_text_same_length(old, new, count=2) != 1:
                    raise ValueError("The requested text must occur exactly once in the document body")
                document.save(output_copy)
                if HwpDocument.open(output_copy).get_document_text() != before.replace(old, new, 1):
                    raise RuntimeError("Saved HWP content did not match the requested change")
                if output_copy.stat().st_size > MAX_PACKAGE_BYTES:
                    raise ValueError("Output HWP exceeds the 20 MiB limit")
                os.link(output_copy, parts_for(output)[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
                return {"source": source, "output": output, "replacements": 1}
        finally:
            os.close(source_fd)
    finally:
        os.close(workspace_fd)


def read_hwpx_outline(workspace: Path, path: str, inspected: dict[str, dict], after: str | None = None) -> dict:
    if document_suffix(path) != ".hwpx" or path not in inspected:
        raise ValueError("Inspect the HWPX source before reading its outline")
    if after is not None and (not isinstance(after, str) or after != inspected[path].get("next_after")):
        raise ValueError("Use the nextAfter cursor from the previous outline")
    fd = open_workspace_path(workspace, parts_for(path), directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PACKAGE_BYTES:
            raise ValueError("Input must be a regular HWPX file of at most 20 MiB")
        with tempfile.TemporaryDirectory(prefix=".jarvis-outline-", dir=workspace) as temporary:
            copy = Path(temporary) / "input.hwpx"
            with os.fdopen(os.dup(fd), "rb") as source_file, copy.open("wb") as target_file:
                shutil.copyfileobj(source_file, target_file)
            if hashlib.sha256(copy.read_bytes()).hexdigest() != inspected[path]["sha256"]:
                raise RuntimeError("Document changed after inspection")
            from hwpx import HwpxDocument

            with HwpxDocument.open(copy) as document:
                page = document.text.outline(max_chars=MAX_OUTLINE_CHARS, after=after)
            outline = page.to_text()
            inspected[path].setdefault("outline_ids", set()).update(re.findall(r"^\[([^\]]+)\]", outline, re.MULTILINE))
            inspected[path]["next_after"] = page.next_after
            return {"path": path, "outline": outline, "complete": page.complete,
                    "nextAfter": page.next_after}
    finally:
        os.close(fd)


def read_hwpx_block(workspace: Path, path: str, identifier: str, inspected: dict[str, dict]) -> dict:
    if (document_suffix(path) != ".hwpx" or path not in inspected or not isinstance(identifier, str)
            or identifier not in inspected[path].get("outline_ids", set())):
        raise ValueError("Choose a paragraph ID shown in the inspected HWPX outline")
    fd = open_workspace_path(workspace, parts_for(path), directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PACKAGE_BYTES:
            raise ValueError("Input must be a regular HWPX file of at most 20 MiB")
        with tempfile.TemporaryDirectory(prefix=".jarvis-block-", dir=workspace) as temporary:
            copy = Path(temporary) / "input.hwpx"
            with os.fdopen(os.dup(fd), "rb") as source_file, copy.open("wb") as target_file:
                shutil.copyfileobj(source_file, target_file)
            if hashlib.sha256(copy.read_bytes()).hexdigest() != inspected[path]["sha256"]:
                raise RuntimeError("Document changed after inspection")
            from hwpx import HwpxDocument

            with HwpxDocument.open(copy) as document:
                block = next((block for block in document.text.iter_blocks() if block.id == identifier), None)
                value = block.text if block is not None else None
            if value is None or len(value.encode("utf-8")) > 2048:
                raise ValueError("Paragraph is missing or exceeds the 2 KiB edit limit")
            inspected[path].setdefault("read_block_ids", set()).add(identifier)
            return {"path": path, "id": identifier, "text": value}
    finally:
        os.close(fd)


def edit_hwpx_blocks(workspace: Path, source: str, output: str, changes: dict, inspected: dict[str, dict], approve) -> dict:
    if (document_suffix(source) != ".hwpx" or document_suffix(output) != ".hwpx"
            or len(parts_for(output)) != 1 or source not in inspected):
        raise ValueError("Inspect the HWPX source and choose a new HWPX filename in the workspace root")
    known = inspected[source].get("read_block_ids", set())
    if (not isinstance(changes, dict) or not 1 <= len(changes) <= 5 or not set(changes) <= known
            or any(not isinstance(value, str) or not value or len(value.encode("utf-8")) > 2048 for value in changes.values())):
        raise ValueError("Choose one to five fully read paragraph IDs and nonempty replacement text")
    workspace_fd = open_workspace_path(workspace, [], directory=True)
    try:
        source_fd = open_workspace_path(workspace, parts_for(source), directory=False)
        try:
            info = os.fstat(source_fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_PACKAGE_BYTES:
                raise ValueError("Input must be a regular HWPX file of at most 20 MiB")
            with tempfile.TemporaryDirectory(prefix=".jarvis-hwpx-edit-", dir=workspace) as temporary:
                input_copy = Path(temporary) / "input.hwpx"
                output_copy = Path(temporary) / "output.hwpx"
                with os.fdopen(os.dup(source_fd), "rb") as source_file, input_copy.open("wb") as target_file:
                    shutil.copyfileobj(source_file, target_file)
                if hashlib.sha256(input_copy.read_bytes()).hexdigest() != inspected[source]["sha256"]:
                    raise RuntimeError("Document changed after inspection")
                from hwpx import HwpxDocument
                with HwpxDocument.open(input_copy) as document:
                    before = {block.id: block.text for block in document.text.iter_blocks()}
                if any(identifier not in before or before[identifier] == value for identifier, value in changes.items()):
                    raise ValueError("Every selected paragraph ID must exist and change its text")
                preview = f"Create workspace/{output} from workspace/{source}:\n" + "\n".join(
                    f"{identifier}: {before[identifier]!r} -> {value!r}" for identifier, value in changes.items()) + "\n"
                if not approve(preview):
                    return {"status": "declined", "path": output}
                with HwpxDocument.open(input_copy) as document:
                    report = document.text.apply_changes(changes)
                    if report.unknown_ids or len(report.changed) != len(changes):
                        raise RuntimeError("HWPX edit was incomplete")
                    saved = document.save(output_copy)
                if (saved.verification.open_safety != "passed" or saved.verification.reopen != "passed"
                        or output_copy.stat().st_size > MAX_PACKAGE_BYTES):
                    raise RuntimeError("Saved HWPX failed validation")
                with HwpxDocument.open(output_copy) as document:
                    after = {block.id: block.text for block in document.text.iter_blocks()}
                if any(after.get(identifier) != value for identifier, value in changes.items()):
                    raise RuntimeError("Saved HWPX text did not match the requested change")
                os.link(output_copy, parts_for(output)[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
                return {"status": "applied", "path": output, "verified": True, "changes": len(changes),
                        "reviewRequired": bool(report.rewritten or report.overflow or report.warnings),
                        "warnings": [str(warning) for warning in report.warnings],
                        "overflow": report.overflow, "rewritten": report.rewritten}
        finally:
            os.close(source_fd)
    finally:
        os.close(workspace_fd)


def create_hwpx_from_markdown(workspace: Path, output: str, markdown: str, approve) -> dict:
    if document_suffix(output) != ".hwpx" or len(parts_for(output)) != 1:
        raise ValueError("Choose a new HWPX filename in the workspace root")
    if not isinstance(markdown, str) or not markdown.strip() or len(markdown.encode("utf-8")) > MAX_DOCUMENT_TEXT_BYTES:
        raise ValueError("Markdown must be nonempty and at most 8 KiB")
    if not approve(f"Create workspace/{output} from this Markdown:\n{markdown}\n"):
        return {"status": "declined", "path": output}
    from hwpx_automation.markdown import from_markdown

    workspace_fd = open_workspace_path(workspace, [], directory=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".jarvis-hwpx-create-", dir=workspace) as temporary:
            output_copy = Path(temporary) / "output.hwpx"
            with from_markdown(markdown) as document:
                saved = document.save(output_copy)
            if (saved.verification.open_safety != "passed" or saved.verification.reopen != "passed"
                    or output_copy.stat().st_size > MAX_PACKAGE_BYTES):
                raise RuntimeError("Created HWPX failed validation")
            os.link(output_copy, parts_for(output)[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
            return {"status": "applied", "path": output, "verified": True, "chars": len(markdown)}
    finally:
        os.close(workspace_fd)


def execute_document_tool(workspace: Path, call: dict, inspected: dict[str, dict], approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict):
        raise ValueError("Unknown document tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid document arguments") from exc
    if function.get("name") == "create_hwpx_from_markdown":
        if not isinstance(args, dict) or set(args) != {"output", "markdown"}:
            raise ValueError("Creation requires output and markdown")
        return json.dumps(create_hwpx_from_markdown(workspace, args["output"], args["markdown"], approve), ensure_ascii=False)
    if function.get("name") == "inspect_document":
        if not isinstance(args, dict) or set(args) != {"path"}:
            raise ValueError("Inspection requires only a path")
        result = inspect_document(workspace, args["path"])
        inspected[result["path"]] = result
        return json.dumps({"path": result["path"], "text": result["text"], "format": result["format"]}, ensure_ascii=False)
    if function.get("name") == "read_hwpx_outline":
        if not isinstance(args, dict) or set(args) not in ({"path"}, {"path", "after"}):
            raise ValueError("Outline requires path and an optional after cursor")
        return json.dumps(read_hwpx_outline(workspace, args["path"], inspected, args.get("after")), ensure_ascii=False)
    if function.get("name") == "read_hwpx_block":
        if not isinstance(args, dict) or set(args) != {"path", "id"}:
            raise ValueError("Block read requires path and id")
        return json.dumps(read_hwpx_block(workspace, args["path"], args["id"], inspected), ensure_ascii=False)
    if function.get("name") == "edit_hwpx_blocks":
        if not isinstance(args, dict) or set(args) != {"source", "output", "changes"}:
            raise ValueError("Block edit requires source, output, and changes")
        return json.dumps(edit_hwpx_blocks(workspace, args["source"], args["output"], args["changes"], inspected, approve), ensure_ascii=False)
    if function.get("name") != "replace_document_text" or not isinstance(args, dict) or set(args) != {"source", "output", "old", "new"}:
        raise ValueError("Replacement requires source, output, old, and new")
    source, output, old, new = (args[key] for key in ("source", "output", "old", "new"))
    suffix = document_suffix(source)
    if source not in inspected or document_suffix(output) != suffix or len(parts_for(output)) != 1:
        raise ValueError("Inspect the source and choose a new same-format output filename in the workspace root")
    if (not isinstance(old, str) or not isinstance(new, str) or not old or old == new
            or len(old) > 2048 or len(new) > 2048 or inspected[source]["text"].count(old) != 1):
        raise ValueError("Replacement text must occur exactly once in the inspected document")
    if suffix == ".hwp" and len(old.encode("utf-16-le")) != len(new.encode("utf-16-le")):
        raise ValueError("HWP replacement must keep the same UTF-16 length")
    preview = f"Create workspace/{output} from workspace/{source}: replace {old!r} with {new!r} once?\n"
    if not approve(preview):
        return json.dumps({"status": "declined", "path": output})
    if suffix == ".hwp":
        result = replace_hwp_text(workspace, source, output, old, new, inspected[source]["sha256"])
    else:
        result = replace_hwpx_text(workspace, source, output, old, new, inspected[source]["sha256"])
    return json.dumps({"status": "applied", "path": output, "verified": True, **result}, ensure_ascii=False)
