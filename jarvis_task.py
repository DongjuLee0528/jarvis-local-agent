import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


class TaskJournal:
    def __init__(self, root: Path):
        self.id = uuid.uuid4().hex
        self.started = time.monotonic()
        self.applied_paths = []
        self.cancelled = False
        directory = root / "logs"
        if directory.is_symlink():
            raise RuntimeError("Task log directory cannot be a symbolic link")
        directory.mkdir(mode=0o700, exist_ok=True)
        self.path = directory / "tasks.jsonl"
        self.record("RECEIVED")

    def record(self, state: str, *, skill: str | None = None, tool: str | None = None,
               outcome: str | None = None) -> None:
        event = {
            "task_id": self.id,
            "at": datetime.now(timezone.utc).isoformat(),
            "elapsed_ms": round((time.monotonic() - self.started) * 1000),
            "state": state,
        }
        if skill is not None:
            event["skill"] = skill
        if tool is not None:
            event["tool"] = tool
        if outcome is not None:
            event["outcome"] = outcome
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(self.path, flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
