from __future__ import annotations

import re
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

from ..models import Job

MAX_BYTES = 2_000_000


def _strip_html(text: str) -> str:
    return unescape(re.sub(r"<[^>]+>", " ", text or "")).strip()


def parse_feed(xml_bytes: bytes, source: str) -> list[Job]:
    # Refuse DTDs/entities from untrusted feeds (entity-expansion attacks).
    head = xml_bytes[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in xml_bytes.lower():
        raise ValueError("feed contains a DTD/entity declaration; refusing to parse")
    root = ET.fromstring(xml_bytes)
    jobs: list[Job] = []
    for item in root.iter():
        tag = item.tag.rsplit("}", 1)[-1]
        if tag not in ("item", "entry"):
            continue

        def child(name: str) -> ET.Element | None:
            for c in item:
                if c.tag.rsplit("}", 1)[-1] == name:
                    return c
            return None

        title = _strip_html(getattr(child("title"), "text", "") or "")
        link_el = child("link")
        link = ""
        if link_el is not None:
            link = (link_el.get("href") or link_el.text or "").strip()
        body_el = next((e for e in map(child, ("description", "summary", "content")) if e is not None), None)
        body = _strip_html(getattr(body_el, "text", "") or "")
        if title or body:
            jobs.append(Job(title=title, text=body, url=link, source=source))
    return jobs


def fetch_feed(name: str, url: str, timeout: int = 20) -> list[Job]:
    if not url.startswith("https://"):
        raise ValueError(f"feed {name!r}: only https URLs are allowed")
    req = urllib.request.Request(url, headers={"User-Agent": "hanoi-teaching-job-bot/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https enforced above)
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"feed {name!r} is too large")
    return parse_feed(data, source=name)
