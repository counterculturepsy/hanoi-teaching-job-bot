from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Profile:
    name: str = ""
    summary: str = ""
    role_any: list[str] = field(default_factory=list)
    location_any: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    boost: dict[str, int] = field(default_factory=dict)
    min_score: int = 55
    feeds: list[dict] = field(default_factory=list)
    sender_domains: list[str] = field(default_factory=lambda: ["facebookmail.com"])


def load_profile(path: str | None = None) -> Profile:
    """Load the profile from PROFILE_TOML (env), an explicit path, profile.toml, or the example."""
    raw = os.environ.get("PROFILE_TOML")
    if raw:
        data = tomllib.loads(raw)
    else:
        candidates = [Path(path)] if path else [Path("profile.toml"), Path("config/profile.example.toml")]
        file = next((p for p in candidates if p.is_file()), None)
        if file is None:
            raise FileNotFoundError("No profile found. Copy config/profile.example.toml to profile.toml.")
        data = tomllib.loads(file.read_text(encoding="utf-8"))

    match = data.get("match", {})
    return Profile(
        name=data.get("applicant", {}).get("name", ""),
        summary=data.get("applicant", {}).get("summary", ""),
        role_any=match.get("role_any", []),
        location_any=match.get("location_any", []),
        exclude=match.get("exclude", []),
        boost=match.get("boost", {}),
        min_score=data.get("alerts", {}).get("min_score", 55),
        feeds=[f for f in data.get("feeds", []) if f.get("enabled", True)],
        sender_domains=data.get("email", {}).get("sender_domains", ["facebookmail.com"]),
    )
