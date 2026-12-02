from __future__ import annotations

import argparse
import os
import sys

from .config import Profile, load_profile
from .draft import draft_message
from .models import Job
from .notify import format_alert, notify
from .scoring import score_job
from .sources.email_alerts import fetch_alert_emails
from .sources.rss import fetch_feed
from .store import SeenStore


def collect(profile: Profile) -> list[Job]:
    jobs: list[Job] = []
    for feed in profile.feeds:
        try:
            jobs += fetch_feed(feed["name"], feed["url"])
        except Exception as exc:  # one bad source must not stop the others
            print(f"warning: feed {feed.get('name')!r} failed: {exc}", file=sys.stderr)
    host, user, password = (os.environ.get(k) for k in ("IMAP_HOST", "IMAP_USER", "IMAP_PASSWORD"))
    if host and user and password:
        try:
            jobs += fetch_alert_emails(host, user, password, profile.sender_domains)
        except Exception as exc:
            print(f"warning: email alerts failed: {type(exc).__name__}", file=sys.stderr)
    return jobs


def run(profile: Profile, store: SeenStore, dry_run: bool) -> int:
    sent = 0
    for job in collect(profile):
        if job.id in store:
            continue
        result = score_job(job, profile)
        store.add(job.id)
        if result.score < profile.min_score:
            continue
        draft = draft_message(job, profile)
        if dry_run:
            title, body = format_alert(job, result, draft)
            print(f"{title}\n{body}\n{'-' * 40}")
        else:
            notify(job, result, draft)
        sent += 1
    if not dry_run:
        store.save()
    print(f"{sent} matching job(s) reported.")
    return sent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jobbot")
    parser.add_argument("--profile", help="path to profile TOML")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_run = sub.add_parser("run", help="poll sources and send alerts")
    p_run.add_argument("--dry-run", action="store_true", help="print matches, do not notify or save state")
    p_run.add_argument("--state", default="state/seen.json")
    sub.add_parser("score", help="score a pasted post read from stdin")
    args = parser.parse_args(argv)

    profile = load_profile(args.profile)
    if args.cmd == "score":
        text = sys.stdin.read()
        job = Job(title=text.strip().splitlines()[0][:100] if text.strip() else "", text=text, url="", source="manual")
        result = score_job(job, profile)
        print(f"score={result.score} reasons={result.reasons}")
        if result.score >= profile.min_score:
            print(draft_message(job, profile))
        return 0
    run(profile, SeenStore(args.state), args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
