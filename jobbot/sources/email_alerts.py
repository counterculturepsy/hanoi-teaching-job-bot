from __future__ import annotations

import email
import imaplib
import re
from email.header import decode_header, make_header
from email.message import Message

from ..models import Job

FB_URL = re.compile(r"https://(?:www\.|m\.)?facebook\.com/[^\s\"'<>]+")


def _decode(value: str | None) -> str:
    return str(make_header(decode_header(value or "")))


def _body(msg: Message) -> str:
    parts: list[str] = []
    for part in msg.walk():
        if part.get_content_type() in ("text/plain", "text/html"):
            payload = part.get_payload(decode=True)
            if payload:
                text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                if part.get_content_type() == "text/html":
                    text = re.sub(r"<(script|style).*?</\1>", " ", text, flags=re.S | re.I)
                    text = re.sub(r"<[^>]+>", " ", text)
                parts.append(text)
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def message_to_job(msg: Message) -> Job | None:
    sender = _decode(msg.get("From"))
    subject = _decode(msg.get("Subject"))
    body = _body(msg)
    raw = "\n".join(
        p.get_payload(decode=True).decode("utf-8", errors="replace")
        for p in msg.walk()
        if p.get_content_type() in ("text/plain", "text/html") and p.get_payload(decode=True)
    )
    link = FB_URL.search(raw)
    if not (subject or body):
        return None
    return Job(title=subject, text=body[:4000], url=link.group(0) if link else "", source=f"facebook-email:{sender}")


def fetch_alert_emails(host: str, user: str, password: str, sender_domains: list[str], limit: int = 50) -> list[Job]:
    """Read recent Facebook notification emails. Uses PEEK so messages are not marked as read."""
    jobs: list[Job] = []
    with imaplib.IMAP4_SSL(host) as imap:
        imap.login(user, password)
        imap.select("INBOX", readonly=True)
        for domain in sender_domains:
            _, data = imap.search(None, "FROM", f'"{domain}"')
            for num in data[0].split()[-limit:]:
                _, msg_data = imap.fetch(num, "(BODY.PEEK[])")
                if not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                job = message_to_job(email.message_from_bytes(msg_data[0][1]))
                if job:
                    jobs.append(job)
    return jobs
