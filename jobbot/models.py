from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    title: str
    text: str
    url: str
    source: str

    @property
    def id(self) -> str:
        key = self.url or f"{self.title}\n{self.text}"
        return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
