import json
from email.message import EmailMessage
from unittest import mock

import pytest

from jobbot.cli import run
from jobbot.config import load_profile
from jobbot.models import Job
from jobbot.notify import format_alert
from jobbot.scoring import normalize, score_job
from jobbot.sources.email_alerts import message_to_job
from jobbot.sources.rss import parse_feed
from jobbot.store import SeenStore


@pytest.fixture
def profile():
    return load_profile("config/profile.example.toml")


def job(text, title="Teacher"):
    return Job(title=title, text=text, url="https://example.com/" + str(abs(hash(text))), source="t")


def test_good_match_scores_high(profile):
    r = score_job(job("Full-time IB PYP kindergarten homeroom teacher, Vinhomes Smart City, Hanoi"), profile)
    assert r.score >= profile.min_score


def test_part_time_is_excluded(profile):
    assert score_job(job("Part-time kindergarten teacher in Hanoi"), profile).rejected


def test_non_kindergarten_and_non_hanoi_rejected(profile):
    assert score_job(job("High school maths teacher in Hanoi"), profile).rejected
    assert score_job(job("Kindergarten teacher in Saigon"), profile).rejected


def test_vietnamese_accents_and_whole_words(profile):
    assert normalize("Hà Nội đẹp") == "ha noi dep"
    # "ib" must not match inside another word
    r = score_job(job("Kindergarten teacher Hanoi, ribbon cutting"), profile)
    assert not any(x.startswith("ib ") for x in r.reasons)


def test_parse_rss_and_atom():
    rss = b"<rss><channel><item><title>KG teacher</title><link>https://x.test/1</link><description>&lt;p&gt;Hanoi&lt;/p&gt;</description></item></channel></rss>"
    atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>A</title><link href="https://x.test/2"/><summary>S</summary></entry></feed>'
    assert parse_feed(rss, "s")[0].text == "Hanoi"
    assert parse_feed(atom, "s")[0].url == "https://x.test/2"


def test_feed_with_entities_is_refused():
    evil = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa">]><rss><channel><item><title>&a;</title></item></channel></rss>'
    with pytest.raises(ValueError):
        parse_feed(evil, "s")


def test_facebook_email_to_job():
    m = EmailMessage()
    m["From"], m["Subject"] = "Facebook <notification@facebookmail.com>", "New post in English Teachers Hanoi"
    m.set_content("Kindergarten teacher wanted https://www.facebook.com/groups/1/posts/2/ full-time")
    j = message_to_job(m)
    assert j.url.startswith("https://www.facebook.com/groups/1/posts/2/")
    assert "kindergarten" in j.text.lower()


def test_store_dedupes_across_runs(tmp_path, profile):
    jobs = [job("Full-time IB PYP kindergarten teacher Hanoi Vinhomes")]
    path = tmp_path / "seen.json"
    with mock.patch("jobbot.cli.collect", return_value=jobs), mock.patch("jobbot.cli.notify") as n:
        assert run(profile, SeenStore(path), dry_run=False) == 1
        assert run(profile, SeenStore(path), dry_run=False) == 0
    assert n.call_count == 1
    assert json.loads(path.read_text())


def test_dry_run_does_not_notify_or_save(tmp_path, profile):
    path = tmp_path / "seen.json"
    with mock.patch("jobbot.cli.collect", return_value=[job("Full-time IB PYP kindergarten Hanoi")]), mock.patch("jobbot.cli.notify") as n:
        run(profile, SeenStore(path), dry_run=True)
    n.assert_not_called()
    assert not path.exists()


def test_alert_contains_link_and_draft(profile):
    j = Job("KG", "Hanoi kindergarten", "https://x.test/1", "s")
    title, body = format_alert(j, score_job(j, profile), "hello")
    assert "https://x.test/1" in body and "hello" in body
