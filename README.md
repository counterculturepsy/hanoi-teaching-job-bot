# Hanoi Teaching Job Bot

Watches for full-time kindergarten / early-years teaching jobs in Hanoi, scores each one against a
search profile, and sends a phone or email alert with a draft reply.

## What it does (and does not do)

- **Reads public RSS/Atom feeds** you list in the profile (job boards, school career pages).
- **Reads Facebook's own notification emails** (group post alerts and keyword alerts) from a mailbox you control.
- **Does not log into Facebook or scrape groups.** That breaks Facebook's rules and risks the account.
  Turn on notifications for each group in Facebook; the emails are the input.
- **Never sends anything for you.** Drafts are for you to review and send yourself.
- No feeds are enabled by default; add real feed URLs to your profile.

## Setup

1. `cp config/profile.example.toml profile.toml` and edit. `profile.toml` is git-ignored.
   (This repo is public: keep contact details and documents out of it.)
2. Copy `.env.example` to `.env` and fill in values for local runs.
3. Try it: `python -m jobbot run --dry-run`, or `python -m jobbot score < post.txt` to score a pasted post.
4. Cloud: add GitHub Actions secrets (`PROFILE_TOML`, `IMAP_*`, `NTFY_TOPIC`, optional `SMTP_*`/`ALERT_TO`).
   `.github/workflows/monitor.yml` runs every 3 hours.

Phone alerts use [ntfy](https://ntfy.sh): install the iPhone app and subscribe to your topic.
Use a long random topic name, because anyone who knows it can read it.

## Develop

```
pip install -e ".[dev]" && pytest
```
