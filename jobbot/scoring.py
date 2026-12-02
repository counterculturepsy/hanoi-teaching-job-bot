from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .config import Profile
from .models import Job


def normalize(text: str) -> str:
    """Lowercase and strip accents so Vietnamese posts match plain-ASCII keywords."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text.lower())


def _has(haystack: str, term: str) -> bool:
    term = normalize(term)
    # Whole-word match so "ib" does not fire inside "ribbon".
    return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack) is not None


@dataclass
class Result:
    score: int
    reasons: list[str]

    @property
    def rejected(self) -> bool:
        return self.score == 0


def score_job(job: Job, profile: Profile) -> Result:
    text = normalize(f"{job.title}\n{job.text}")

    for term in profile.exclude:
        if _has(text, term):
            return Result(0, [f"excluded: {term}"])
    if profile.role_any and not any(_has(text, t) for t in profile.role_any):
        return Result(0, ["no kindergarten/early-years keyword"])
    if profile.location_any and not any(_has(text, t) for t in profile.location_any):
        return Result(0, ["no Hanoi location keyword"])

    score, reasons = 40, ["kindergarten role in Hanoi area"]
    for term, weight in profile.boost.items():
        if _has(text, term):
            score += weight
            reasons.append(f"{term} (+{weight})")
    return Result(min(score, 100), reasons)
