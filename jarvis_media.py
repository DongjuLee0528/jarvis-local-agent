import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

from jarvis_files import open_workspace_path, parts_for

MAX_MEDIA_BYTES = 2 * 1024 * 1024 * 1024
MEDIA_SUFFIXES = {".mp4", ".m4v", ".mov", ".mkv", ".webm"}
PROBE_MEDIA_TOOL = {"type": "function", "function": {
    "name": "probe_media", "description": "Read bounded video and audio stream metadata from a workspace media file",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                   "required": ["path"], "additionalProperties": False},
}}
TRANSFORM_MEDIA_TOOL = {"type": "function", "function": {
    "name": "transform_media", "description": "Create a new trimmed, compressed, or center-cropped vertical MP4 or extract a JPEG frame after approval",
    "parameters": {"type": "object", "properties": {
        "source": {"type": "string"}, "output": {"type": "string"},
        "operation": {"type": "string", "enum": ["trim", "compress", "frame", "vertical"]},
        "start_seconds": {"type": "number"}, "duration_seconds": {"type": "number"}},
        "required": ["source", "output", "operation"], "additionalProperties": False},
}}


def source_fd(workspace: Path, path: str) -> int:
    parts = parts_for(path)
    if not parts or Path(parts[-1]).suffix.lower() not in MEDIA_SUFFIXES:
        raise ValueError("Use a supported video file in the approved workspace")
    fd = open_workspace_path(workspace, parts, directory=False)
    try:
        info = os.fstat(fd)
        if stat.S_ISREG(info.st_mode) and 0 < info.st_size <= MAX_MEDIA_BYTES:
            return fd
    except BaseException:
        os.close(fd)
        raise
    os.close(fd)
    raise ValueError("Video must be a regular file of at most 2 GiB")


def probe_fd(fd: int) -> dict:
    executable = shutil.which("ffprobe")
    if executable is None:
        raise RuntimeError("ffprobe is not installed")
    os.lseek(fd, 0, os.SEEK_SET)
    try:
        result = subprocess.run(
            [executable, "-v", "error", "-protocol_whitelist", "fd", "-fd", str(fd),
             "-show_entries", "format=duration,size,format_name:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels,pix_fmt",
             "-of", "json", "fd:"], pass_fds=(fd,), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=15, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Media probe timed out") from exc
    if result.returncode or len(result.stdout.encode("utf-8")) > 16 * 1024:
        raise RuntimeError(f"Media probe failed: {result.stderr[:400]}")
    data = json.loads(result.stdout)
    if not isinstance(data.get("streams"), list) or len(data["streams"]) > 16:
        raise ValueError("Media has no readable streams or too many streams")
    return data


def probe_media(workspace: Path, path: str) -> dict:
    fd = source_fd(workspace, path)
    try:
        return {"path": path, **probe_fd(fd)}
    finally:
        os.close(fd)


def transform_media(workspace: Path, args: dict, approve) -> dict:
    operation = args.get("operation")
    required = {"source", "output", "operation"}
    optional = {"start_seconds", "duration_seconds"}
    if operation not in ("trim", "compress", "frame", "vertical") or not required <= set(args) or set(args) - required - optional:
        raise ValueError("Choose trim, compress, frame, or vertical with source and output")
    if (operation == "trim" and set(args) != required | optional
            or operation == "frame" and set(args) != required | {"start_seconds"}
            or operation in ("compress", "vertical") and set(args) != required):
        raise ValueError("Media operation has missing or extra timing arguments")
    start = args.get("start_seconds", 0)
    duration = args.get("duration_seconds", 0)
    if (isinstance(start, bool) or not isinstance(start, (int, float)) or not 0 <= start <= 3600
            or isinstance(duration, bool) or not isinstance(duration, (int, float))
            or (operation == "trim" and not 0 < duration <= 600)):
        raise ValueError("Media timing is outside the supported range")
    output = args["output"]
    parts = parts_for(output)
    suffix = ".jpg" if operation == "frame" else ".mp4"
    if len(parts) != 1 or Path(output).suffix.lower() != suffix:
        raise ValueError(f"Choose a new {suffix} filename in the workspace root")
    fd = source_fd(workspace, args["source"])
    try:
        original = os.fstat(fd)
        metadata = probe_fd(fd)
        if not any(stream.get("codec_type") == "video" for stream in metadata["streams"]):
            raise ValueError("Source has no video stream")
        preview = f"Create workspace/{output} from workspace/{args['source']} using {operation}"
        if operation == "trim":
            preview += f" from {start} s for {duration} s"
        elif operation == "frame":
            preview += f" at {start} s"
        if not approve(preview + "?\n"):
            return {"status": "declined", "path": output}
        executable = shutil.which("ffmpeg")
        if executable is None:
            raise RuntimeError("ffmpeg is not installed")
        workspace_fd = open_workspace_path(workspace, [], directory=True)
        try:
            with tempfile.TemporaryDirectory(prefix=".jarvis-media-", dir=workspace) as temporary:
                target = Path(temporary) / ("output" + suffix)
                command = [executable, "-nostdin", "-hide_banner", "-loglevel", "error"]
                if operation in ("trim", "frame"):
                    command += ["-ss", str(start)]
                command += ["-protocol_whitelist", "fd", "-fd", str(fd), "-i", "fd:"]
                if operation == "trim":
                    command += ["-t", str(duration)]
                if operation == "frame":
                    command += ["-frames:v", "1", "-an"]
                else:
                    if operation == "vertical":
                        command += ["-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280"]
                    command += ["-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264",
                                "-preset", "fast", "-crf", "23", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-movflags", "+faststart"]
                command += ["-n", str(target)]
                os.lseek(fd, 0, os.SEEK_SET)
                try:
                    result = subprocess.run(command, pass_fds=(fd,), stdin=subprocess.DEVNULL,
                                            capture_output=True, text=True, timeout=120, check=False)
                except subprocess.TimeoutExpired as exc:
                    raise RuntimeError("Media transformation timed out") from exc
                if result.returncode or not target.is_file() or not 0 < target.stat().st_size <= MAX_MEDIA_BYTES:
                    raise RuntimeError(f"Media transformation failed: {result.stderr[:400]}")
                current = os.fstat(fd)
                if (current.st_size, current.st_mtime_ns, current.st_ctime_ns) != (original.st_size, original.st_mtime_ns, original.st_ctime_ns):
                    raise RuntimeError("Source video changed during transformation")
                output_fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW)
                try:
                    verified = probe_fd(output_fd)
                finally:
                    os.close(output_fd)
                if not any(stream.get("codec_type") == "video" for stream in verified["streams"]):
                    raise RuntimeError("Output video could not be verified")
                if operation == "vertical" and not any(stream.get("codec_type") == "video" and
                    stream.get("width") == 720 and stream.get("height") == 1280 for stream in verified["streams"]):
                    raise RuntimeError("Vertical output dimensions could not be verified")
                os.link(target, parts[0], dst_dir_fd=workspace_fd, follow_symlinks=False)
                return {"status": "applied", "path": output, "verified": True,
                        "operation": operation, "format": verified.get("format", {})}
        finally:
            os.close(workspace_fd)
    finally:
        os.close(fd)


def execute_media_tool(workspace: Path, call: dict, approve) -> str:
    function = call.get("function")
    if call.get("type") != "function" or not isinstance(function, dict):
        raise ValueError("Unknown media tool")
    try:
        args = json.loads(function["arguments"])
    except (KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid media arguments") from exc
    if not isinstance(args, dict):
        raise ValueError("Media arguments must be an object")
    if function.get("name") == "probe_media" and set(args) == {"path"}:
        return json.dumps(probe_media(workspace, args["path"]), ensure_ascii=False)
    if function.get("name") == "transform_media":
        return json.dumps(transform_media(workspace, args, approve), ensure_ascii=False)
    raise ValueError("Unknown media tool or invalid arguments")
