from __future__ import annotations

import os
import smtplib
import urllib.request
from email.message import EmailMessage

from .models import Job
from .scoring import Result


def format_alert(job: Job, result: Result, draft: str) -> tuple[str, str]:
    title = f"[{result.score}] {job.title[:80] or 'Teaching job'}"
    lines = [
        f"Source: {job.source}",
        f"Why: {', '.join(result.reasons)}",
        f"Link: {job.url or 'n/a'}",
        "",
        job.text[:600],
        "",
        "Draft reply (review before sending):",
        draft,
    ]
    return title, "\n".join(lines)


def send_ntfy(title: str, body: str, url: str = "") -> None:
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    headers = {"Title": title.encode("ascii", "replace").decode(), "Tags": "mortar_board"}
    if url.startswith("https://"):
        headers["Click"] = url
    req = urllib.request.Request(f"{server}/{topic}", data=body.encode("utf-8"), headers=headers, method="POST")
    urllib.request.urlopen(req, timeout=20).close()  # noqa: S310 (server is operator-configured)


def send_email(title: str, body: str) -> None:
    host, to = os.environ.get("SMTP_HOST"), os.environ.get("ALERT_TO")
    user, password = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASSWORD")
    if not (host and to and user and password):
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, to, title
    msg.set_content(body)
    with smtplib.SMTP_SSL(host, int(os.environ.get("SMTP_PORT", "465"))) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)


def notify(job: Job, result: Result, draft: str) -> None:
    title, body = format_alert(job, result, draft)
    send_ntfy(title, body, job.url)
    send_email(title, body)
