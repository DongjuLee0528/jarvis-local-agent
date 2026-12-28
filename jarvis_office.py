import hashlib
import json
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for

MAX_OFFICE_BYTES = 20 * 1024 * 1024
MAX_TEXT_BYTES = 8 * 1024
SUFFIXES = {".docx", ".pptx", ".xlsx"}
INSPECT_OFFICE_TOOL = {"type": "function", "function": {
    "name": "inspect_office_document", "description": "Read bounded body text from a workspace DOCX, PPTX, or XLSX",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}
REPLACE_OFFICE_TOOL = {"type": "function", "function": {
    "name": "replace_office_text", "description": "After inspection and approval, replace one exact text fragment in a new same-format Office file",
    "parameters": {"type": "object", "properties": {
        "source": {"type": "string"}, "output": {"type": "string"},
        "old": {"type": "string"}, "new": {"type": "string"}},
        "required": ["source", "output", "old", "new"], "additionalProperties": False},
}}


def suffix_for(path: str) -> str:
    parts = parts_for(path)
    if not parts or Path(parts[-1]).suffix.lower() not in SUFFIXES:
        raise ValueError("Choose a DOCX, PPTX, or XLSX in the approved workspace")
    return Path(parts[-1]).suffix.lower()


def copy_source(workspace: Path, path: str, target: Path) -> tuple[int, os.stat_result]:
    fd = open_workspace_path(workspace, parts_for(path), directory=False)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_OFFICE_BYTES:
            raise ValueError("Office file must be a regular file of at most 20 MiB")
        with os.fdopen(os.dup(fd), "rb") as source, target.open("wb") as output:
            shutil.copyfileobj(source, output)
        if target.stat().st_size > MAX_OFFICE_BYTES:
            raise ValueError("Office file exceeds 20 MiB")
        with zipfile.ZipFile(target) as package:
            entries = package.infolist()
            if len(entries) > 1000 or sum(item.file_size for item in entries) > 100 * 1024 * 1024:
                raise ValueError("Office package exceeds inspection limits")
        return fd, info
    except BaseException:
        os.close(fd)
        raise


def open_document(path: Path, suffix: str):
    try:
        if suffix == ".docx":
            from docx import Document
            return Document(path)
        if suffix == ".pptx":
            from pptx import Presentation
            return Presentation(path)
        import defusedxml
        from openpyxl import load_workbook
        return load_workbook(path, keep_links=False, keep_vba=False)
    except ImportError as exc:
        raise RuntimeError("Install python-docx, python-pptx, openpyxl, and defusedxml in the JARVIS environment") from exc


def fragments(document, suffix: str) -> list[tuple[str, object, str]]:
    items = []
    if suffix == ".docx":
        for paragraph in document.paragraphs:
            items.extend(("text", run, run.text) for run in paragraph.runs if run.text)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        items.extend(("text", run, run.text) for run in paragraph.runs if run.text)
    elif suffix == ".pptx":
        for slide in document.slides:
            for shape in slide.shapes:
                frames = []
                if shape.has_text_frame:
                    frames.append(shape.text_frame)
                if shape.has_table:
                    frames.extend(cell.text_frame for row in shape.table.rows for cell in row.cells)
                for frame in frames:
                    for paragraph in frame.paragraphs:
                        items.extend(("text", run, run.text) for run in paragraph.runs if run.text)
    else:
        for sheet in document.worksheets:
            if len(sheet._cells) > 10000:
                raise ValueError("Sheet has too many populated cells")
            items.extend(("value", cell, cell.value) for cell in sorted(sheet._cells.values(), key=lambda item: (item.row, item.column))
                         if isinstance(cell.value, str) and cell.data_type != "f")
    if len(items) > 10000 or sum(len(value.encode("utf-8")) for _, _, value in items) > MAX_TEXT_BYTES:
        raise ValueError("Office document text exceeds the 8 KiB inspection limit")
    return items


def inspect_office_document(workspace: Path, path: str, inspected: dict) -> dict:
    suffix = suffix_for(path)
    with tempfile.TemporaryDirectory(prefix=".jarvis-office-", dir=workspace) as temporary:
        copy = Path(temporary) / ("input" + suffix)
        fd, _ = copy_source(workspace, path, copy)
        try:
            document = open_document(copy, suffix)
            values = [value for _, _, value in fragments(document, suffix)]
            digest = hashlib.sha256(copy.read_bytes()).hexdigest()
            inspected[path] = {"sha256": digest, "text": "\n".join(values)}
            return {"path": path, "format": suffix[1:], "text": inspected[path]["text"], "sha256": digest,
                    "scope": "document body text; formatting and embedded objects excluded"}
        finally:
            os.close(fd)


def replace_office_text(workspace: Path, source: str, output: str, old: str, new: str,
                        inspected: dict, approve) -> dict:
    suffix = suffix_for(source)
    if suffix_for(output) != suffix or len(parts_for(output)) != 1 or source not in inspected:
        raise ValueError("Inspect the source and choose a new same-format filename in the workspace root")
    if (not isinstance(old, str) or not isinstance(new, str) or not old or old == new
            or len(old.encode("utf-8")) > 2048 or len(new.encode("utf-8")) > 2048
            or old not in inspected[source]["text"]):
        raise ValueError("Use a distinct bounded text value shown in the inspected document")
    workspace_fd = open_workspace_path(workspace, [], directory=True)
    try:
        with tempfile.TemporaryDirectory(prefix=".jarvis-office-edit-", dir=workspace) as temporary:
            input_copy = Path(temporary) / ("input" + suffix)
            output_copy = Path(temporary) / ("output" + suffix)
            fd, original = copy_source(workspace, source, input_copy)
            try:
                if hashlib.sha256(input_copy.read_bytes()).hexdigest() != inspected[source]["sha256"]:
                    raise RuntimeError("Office document changed after inspection")
                document = open_document(input_copy, suffix)
                items = fragments(document, suffix)
                matches = [(attribute, item, value) for attribute, item, value in items if old in value]
                if len(matches) != 1 or matches[0][2].count(old) != 1:
                    raise ValueError("Text must occur exactly once in one text run or cell")
                attribute, item, value = matches[0]
                preview = f"Create workspace/{output} from workspace/{source}: {value!r} -> {value.replace(old, new, 1)!r}\n"
                if not approve(preview):
                    return {"status": "declined", "path": output}
                setattr(item, attribute, value.replace(old, new, 1))
                document.save(output_copy)
                if not 0 < output_copy.stat().st_size <= MAX_OFFICE_BYTES:
                    raise ValueError("Output Office file exceeds 20 MiB")
                with zipfile.ZipFile(output_copy) as package:
                    entries = package.infolist()
                    if len(entries) > 1000 or sum(entry.file_size for entry in entries) > 100 * 1024 * 1024:
                        raise ValueError("Output Office package exceeds limits")
                verified = [text for _, _, text in fragments(open_document(output_copy, suffix), suffix)]
                expected = [text.replace(old, new, 1) if target is item else text
                            for _, target, text in items]
                if verified != expected:
                    raise RuntimeError("Saved Office text did not match the requested change")
                current = os.fstat(fd)
                if (current.st_size, current.st_mtime_ns, current.st_ctime_ns) != (original.st_size, original.st_mtime_ns, original.st_ctime_ns):
                    raise RuntimeError("Source Office file changed during editing")
                os.link(output_copy, parts_for(output)[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
                return {"status": "applied", "path": output, "verified": True, "replacements": 1}
            finally:
                os.close(fd)
    finally:
        os.close(workspace_fd)


def execute_office_tool(workspace: Path, call: dict, inspected: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict):
        raise ValueError("Unknown Office tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid Office arguments") from exc
    if not isinstance(args, dict):
        raise ValueError("Office arguments must be an object")
    if function.get("name") == "inspect_office_document" and set(args) == {"path"}:
        return json.dumps(inspect_office_document(workspace, args["path"], inspected), ensure_ascii=False)
    if function.get("name") == "replace_office_text" and set(args) == {"source", "output", "old", "new"}:
        return json.dumps(replace_office_text(workspace, args["source"], args["output"],
                                              args["old"], args["new"], inspected, approve), ensure_ascii=False)
    raise ValueError("Unknown Office tool or invalid arguments")
