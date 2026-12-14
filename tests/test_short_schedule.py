"""pipeline/short_schedule.py: where and when an approved Short goes out, set from the dashboard."""
import json
from datetime import datetime, timedelta

import pytest

from pipeline import short_schedule as ss
from pipeline import shorts as manifest

NOW = datetime(2026, 12, 12, 10, 0, tzinfo=ss.IST)


@pytest.fixture
def chan(tmp_path):
    vdir = tmp_path / "videos" / "_radar"
    (vdir / "shorts").mkdir(parents=True)
    for f in ("a.mp4", "a_reel.mp4"):
        (vdir / "shorts" / f).write_bytes(b"x")
    manifest.save(vdir, {"shorts": [{"id": "a", "title": "A title", "hook": "A hook.", "file": "a.mp4",
                                     "reel_file": "a_reel.mp4", "approved": True,
                                     "platforms": ["youtube", "instagram", "facebook"]}]})
    return tmp_path, vdir


def q(chan_dir):
    return json.loads((chan_dir / "social" / "queue.json").read_text())["posts"]


def t(d):
    return (NOW + d).strftime("%Y-%m-%dT%H:%M")


def test_full_plan_sets_youtube_and_one_approved_reel(chan):
    c, v = chan
    msg = ss.apply(c, v, 0, {"platforms": ["youtube", "instagram", "facebook"], "youtube_public": t(timedelta(hours=5)),
                             "youtube_upload": "now", "social_at": t(timedelta(hours=6))}, "test", NOW)
    s = manifest.load(v)["shorts"][0]
    assert s["schedule_ist"] == "2026-12-12 15:00" and s["upload_ist"] == "2026-12-12 10:00" and not s["public_now"]
    p, = q(c)
    assert p["id"] == "_radar-reel-a" and p["approved"] and p["targets"] == ["instagram", "facebook"]
    assert p["files"] == ["videos/_radar/shorts/a_reel.mp4"] and p["publish_at"].startswith("2026-12-12T16:00")
    assert ss.FOOTER in p["caption"] and "YouTube" in msg
    assert ss.due_youtube(s, NOW) == (True, False)          # upload now, private until 15:00


def test_public_now_uploads_public(chan):
    c, v = chan
    ss.apply(c, v, 0, {"platforms": ["youtube"], "youtube_public": "now", "youtube_upload": "now"}, "test", NOW)
    s = manifest.load(v)["shorts"][0]
    assert s["public_now"] and ss.due_youtube(s, NOW) == (True, True)
    assert q(c) == []                                       # no Instagram/Facebook entry


def test_later_upload_waits(chan):
    c, v = chan
    ss.apply(c, v, 0, {"platforms": ["youtube"], "youtube_public": t(timedelta(days=2)),
                       "youtube_upload": t(timedelta(days=1))}, "test", NOW)
    s = manifest.load(v)["shorts"][0]
    assert ss.due_youtube(s, NOW) == (False, False)
    assert ss.due_youtube(s, NOW + timedelta(days=1)) == (True, False)


@pytest.mark.parametrize("plan, why", [
    ({"platforms": []}, "at least one platform"),
    ({"platforms": ["youtube"], "youtube_public": "2020-01-01T10:00", "youtube_upload": "now"}, "in the past"),
    ({"platforms": ["youtube"], "youtube_public": t(timedelta(hours=2)), "youtube_upload": t(timedelta(hours=3))}, "before the public"),
    ({"platforms": ["youtube"], "youtube_public": t(timedelta(hours=2)), "youtube_upload": t(timedelta(hours=1, minutes=50))}, "20 minutes"),
    ({"platforms": ["instagram"], "social_at": ""}, "choose when"),
])
def test_bad_plans_are_refused(chan, plan, why):
    c, v = chan
    with pytest.raises(ss.Invalid, match=why):
        ss.apply(c, v, 0, plan, "test", NOW)


def test_unapproved_short_is_refused(chan):
    c, v = chan
    d = manifest.load(v); d["shorts"][0]["approved"] = False; manifest.save(v, d)
    with pytest.raises(ss.Invalid, match="approve"):
        ss.apply(c, v, 0, {"platforms": ["youtube"], "youtube_public": "now"}, "test", NOW)


def test_dropping_social_removes_unposted_reel_and_unschedule_clears(chan):
    c, v = chan
    ss.apply(c, v, 0, {"platforms": ["youtube", "instagram"], "youtube_public": t(timedelta(hours=5)),
                       "youtube_upload": "now", "social_at": "now"}, "test", NOW)
    assert q(c)[0]["targets"] == ["instagram"]
    ss.apply(c, v, 0, {"platforms": ["youtube"], "youtube_public": t(timedelta(hours=5)), "youtube_upload": "now"}, "test", NOW)
    assert q(c) == []
    ss.unschedule(c, v, 0, "test")
    s = manifest.load(v)["shorts"][0]
    assert "schedule_ist" not in s and "upload_ist" not in s


def test_posted_parts_are_kept(chan):
    c, v = chan
    ss.apply(c, v, 0, {"platforms": ["instagram", "facebook"], "social_at": "now"}, "test", NOW)
    qp = c / "social" / "queue.json"
    data = json.loads(qp.read_text()); data["posts"][0]["result"] = {"instagram": {"post_id": "1"}}
    qp.write_text(json.dumps(data))
    with pytest.raises(ss.Invalid, match="already posted to instagram"):
        ss.apply(c, v, 0, {"platforms": ["facebook"], "social_at": "now"}, "test", NOW)
    msg = ss.unschedule(c, v, 0, "test")
    assert q(c)[0]["targets"] == ["instagram"] and "Facebook" in msg


def test_uploaded_short_cannot_drop_youtube(chan):
    c, v = chan
    d = manifest.load(v); d["shorts"][0]["youtube_id"] = "abc"; manifest.save(v, d)
    with pytest.raises(ss.Invalid, match="already on YouTube"):
        ss.apply(c, v, 0, {"platforms": ["instagram"], "social_at": "now"}, "test", NOW)
    msg = ss.apply(c, v, 0, {"platforms": ["youtube", "instagram"], "social_at": "now"}, "test", NOW)
    assert "already uploaded" in msg and q(c)[0]["targets"] == ["instagram"]
