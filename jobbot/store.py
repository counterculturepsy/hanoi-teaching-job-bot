from __future__ import annotations

import json
from pathlib import Path


class SeenStore:
    """Remembers which jobs were already reported, so alerts are never repeated."""

    def __init__(self, path: str | Path = "state/seen.json"):
        self.path = Path(path)
        self.ids: set[str] = set()
        if self.path.is_file():
            try:
                self.ids = set(json.loads(self.path.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, OSError):
                self.ids = set()

    def __contains__(self, job_id: str) -> bool:
        return job_id in self.ids

    def add(self, job_id: str) -> None:
        self.ids.add(job_id)

    def save(self, limit: int = 5000) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(sorted(self.ids)[-limit:]), encoding="utf-8")
