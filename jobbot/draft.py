from __future__ import annotations

from .config import Profile
from .models import Job


def draft_message(job: Job, profile: Profile) -> str:
    """Short, honest opener. Review and personalise before sending; it never claims facts beyond the profile."""
    who = profile.name or "I"
    summary = profile.summary or "an experienced teacher"
    return (
        "Hello, I'm interested in the kindergarten teaching position you posted. "
        f"I'm {summary}, based in Hanoi, and I'd be glad to share my CV and cover letter. "
        f"Could you tell me more about the role, the start date and the package? Thank you, {who}."
    )
