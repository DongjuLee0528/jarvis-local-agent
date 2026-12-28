import os
import shutil
import stat
import tempfile
import zipfile
import hashlib
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for

MAX_PACKAGE_BYTES = 20 * 1024 * 1024
MAX_UNPACKED_BYTES = 80 * 1024 * 1024


def replace_hwpx_text(workspace: Path, source: str, output: str, old: str, new: str, expected_sha256: str | None = None) -> dict:
    source_parts = parts_for(source)
    output_parts = parts_for(output)
    if not source_parts or len(output_parts) != 1 or not source.lower().endswith(".hwpx") or not output.lower().endswith(".hwpx"):
        raise ValueError("Use an HWPX input and a new HWPX filename in the workspace root")
    if not isinstance(old, str) or not isinstance(new, str) or not old or old == new or len(old) > 2048 or len(new) > 2048:
        raise ValueError("Provide one short, nonempty text change")

    workspace_fd = open_workspace_path(workspace, [], directory=True)
    try:
        source_fd = open_workspace_path(workspace, source_parts, directory=False)
        try:
            source_stat = os.fstat(source_fd)
            if not stat.S_ISREG(source_stat.st_mode) or source_stat.st_size > MAX_PACKAGE_BYTES:
                raise ValueError("Input must be a regular HWPX file of at most 20 MiB")
            with tempfile.TemporaryDirectory(prefix=".jarvis-hwpx-", dir=workspace) as temporary:
                input_copy = Path(temporary) / "input.hwpx"
                output_copy = Path(temporary) / "output.hwpx"
                with os.fdopen(os.dup(source_fd), "rb") as source_file, input_copy.open("wb") as target_file:
                    shutil.copyfileobj(source_file, target_file)
                if input_copy.stat().st_size > MAX_PACKAGE_BYTES:
                    raise ValueError("Input must be a regular HWPX file of at most 20 MiB")
                if expected_sha256 is not None and hashlib.sha256(input_copy.read_bytes()).hexdigest() != expected_sha256:
                    raise RuntimeError("Document changed after inspection")
                with zipfile.ZipFile(input_copy) as archive:
                    infos = archive.infolist()
                    if len(infos) > 1000 or sum(item.file_size for item in infos) > MAX_UNPACKED_BYTES:
                        raise ValueError("HWPX package exceeds the inspection limit")

                from jakal_hwpx import HwpxDocument

                document = HwpxDocument.open(input_copy)
                if document.is_distribution_protected:
                    raise ValueError("Distribution-protected HWPX editing is unsupported")
                before = document.get_document_text()
                if before.count(old) != 1 or document.replace_text(old, new, count=2, include_header=False) != 1:
                    raise ValueError("The requested text must occur exactly once in the document body")
                document.save(output_copy)
                reopened = HwpxDocument.open(output_copy)
                if reopened.get_document_text() != before.replace(old, new, 1):
                    raise RuntimeError("Saved HWPX content did not match the requested change")
                if output_copy.stat().st_size > MAX_PACKAGE_BYTES:
                    raise ValueError("Output HWPX exceeds the 20 MiB limit")
                os.link(output_copy, output_parts[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
                return {"source": source, "output": output, "replacements": 1}
        finally:
            os.close(source_fd)
    finally:
        os.close(workspace_fd)
