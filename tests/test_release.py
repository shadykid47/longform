"""tools/release.py: plan / apply / check on a temporary channel (its own channel.yaml, Shorts manifest, social queue,
calendar, package.json, task logs and events). Nothing here reads or writes the real channels.
Run on the render server:  systemd-run --scope -q -p MemoryMax=3G .venv/bin/python -m pytest -q tests/test_release.py"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import channels, events, short_schedule as ss, shorts as manifest  # noqa: E402

_spec = importlib.util.spec_from_file_location("release_tool", ROOT / "tools" / "release.py")
release = importlib.util.module_from_spec(_spec)
sys.modules["release_tool"] = release            # dataclasses look their module up while the file runs
_spec.loader.exec_module(release)

IST = release.IST
NOW = datetime(2026, 12, 12, 9, 0, tzinfo=IST)          # Sat 12 Dec 2026 09:00 IST

YAML = """channel: {name: "Test Channel"}
ops:
  code: tc
  cb: t
  status: live
  shorts_per_day: 2
  social: {ig: "1", page: "2", token_env: TEST_TOKEN}
  release:
    slots: ["20:00", "+01:30"]
    reels_per_day: 1
    variety: [hook_shape, look]
    film: {days: [fri], time: "20:30"}
    pegs:
      - {what: "Big news", date: 2026-12-11, kind: news, match: [newsy]}
      - {what: "Movie opens", date: 2026-12-17, kind: scheduled, match: [movie]}
"""


def short(sid, hook, approved=True, at="2026-12-12 01:00", **kv):
    return {"id": sid, "title": f"Title {sid}", "hook": hook, "file": f"{sid}.mp4", "reel_file": f"{sid}_reel.mp4",
            "approved": approved, "platforms": ["youtube", "instagram", "facebook"],
            **({"approved_via": f"dashboard {at}"} if approved else {}), **kv}


SHORTS = [
    short("a", "A king wrote a letter as the city burned.", at="2026-12-12 01:00"),      # document (guess)
    short("b", "Nobody came. They survived anyway.", at="2026-12-12 01:05"),             # reversal (variety log)
    short("c", "Ten thousand men vanished.", at="2026-12-12 01:10", tags=["newsy"]),     # number, news peg
    short("m", "The real story behind it.", at="2026-12-12 01:20", tags=["movie"]),      # scheduled peg 17 Dec
    short("u", "Not approved yet.", approved=False),
    short("s", "Why did it fall?", at="2026-12-11 10:00", schedule_ist="2026-12-13 20:00",
          upload_ist="2026-12-12 20:00", social_ist="2026-12-13 20:30", scheduled_via="dashboard 2026-12-11 10:00"),
    short("p", "Posted already.", at="2026-12-10 10:00", schedule_ist="2026-12-11 20:00", youtube_id="yt-p"),
    short("w", "Withdrawn.", status="withdrawn"),
    short("x", "Changed after approval.", at="2026-12-12 01:00",
          changes_requested={"at": "2026-12-12 03:00", "note": "fix the map"}),
]


class FakeFilms:
    """Stands in for the gates (pipeline/gates.py) of the test channel's long films."""

    def __init__(self):
        self.gate, self.files, self.paused = {}, {}, set()

    def install(self, mp):
        mp.setattr(release, "film_ids", lambda c: sorted(self.gate))
        mp.setattr(release, "film_gate", lambda c, vid, name="final": self.gate.get(vid, "none"))
        mp.setattr(release, "film_next_gate", lambda c, vid: None if self.gate.get(vid) == "approved" else "final")
        mp.setattr(release, "film_paused", lambda c, vid: vid in self.paused)
        mp.setattr(release, "film_final_files", lambda c, vid: self.files.get(vid))


@pytest.fixture
def env(tmp_path, monkeypatch):
    d = tmp_path / "channels" / "testchan"
    radar = d / "videos" / "_radar"
    (radar / "shorts").mkdir(parents=True)
    (d / "channel.yaml").write_text(YAML)
    for s in SHORTS:
        for f in (s["file"], s["reel_file"]):
            (radar / "shorts" / f).write_bytes(b"x")
    manifest.save(radar, {"related_video": "", "settings": {}, "shorts": json.loads(json.dumps(SHORTS))})
    (d / "social").mkdir()
    (d / "social" / "queue.json").write_text(json.dumps({"posts": []}))
    (d / "ops").mkdir()
    (d / "ops" / "variety-log.md").write_text("| date | short | hook shape | opening picture | music |\n|---|---|---|---|---|\n"
                                              "| 2026-12-11 | b | the reversal | a gate | none |\n")
    monkeypatch.setattr(release, "OPS_LOGS", tmp_path / "logs" / "ops")
    monkeypatch.setattr(release, "PLAN_FILE", tmp_path / "logs" / "release-plan.json")
    films = FakeFilms()
    films.install(monkeypatch)
    c = channels._read(d / "channel.yaml")
    return c, radar, films


def entry(radar, sid):
    return next(s for s in manifest.load(radar)["shorts"] if s["id"] == sid)


def posts(c):
    return json.loads((c.dir / "social" / "queue.json").read_text())["posts"]


def snapshot(root: Path) -> dict:
    return {str(p): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def write_plan(tmp_path, p) -> Path:
    f = tmp_path / "plan.json"
    f.write_text(json.dumps(p, default=str))
    return f


def ev(src="operator"):
    try:
        lines = events.FILE.read_text().splitlines()
    except OSError:
        return []
    return [e for e in map(json.loads, lines) if e.get("src") == src]


# --- settings and slots ------------------------------------------------------------------------------------
def test_slot_times_settings_and_yaml_base60():
    assert release._hhmm(1200) == (False, 20, 0)            # an unquoted 20:00 in YAML 1.1
    assert release._hhmm("+01:30") == (True, 1, 30)
    cfg = {**release.DEFAULTS, "slots": {"weekday": ["19:00"], "weekend": ["+01:30"]},
           "ab": {"until": "2026-12-13", "slots": {"odd": ["19:00"], "even": ["+01:30"]}}}
    sat, mon, wed = date(2026, 12, 12), date(2026, 12, 14), date(2026, 12, 16)
    assert release.day_slots(cfg, sat) == [datetime(2026, 12, 13, 1, 30, tzinfo=IST)]   # ab, even day
    assert release.day_slots(cfg, mon) == [datetime(2026, 12, 14, 19, 0, tzinfo=IST)]   # after ab: weekday
    assert release.day_slots({**cfg, "ab": None}, date(2026, 12, 19)) == [datetime(2026, 12, 20, 1, 30, tzinfo=IST)]
    assert release.day_slots(cfg, wed)[0].hour == 19
    # the audience's day: 01:30 IST Sunday is Saturday afternoon in New York
    assert release.day_of(datetime(2026, 12, 13, 1, 30, tzinfo=IST), release.DEFAULTS) == sat


def test_channel_settings_merge(env):
    c, _, _ = env
    cfg = release.settings(c)
    assert cfg["slots"] == ["20:00", "+01:30"] and cfg["reels_per_day"] == 1 and cfg["shorts_per_day"] == 2
    assert cfg["film"] == {"days": ["fri"], "time": "20:30", "lead_hours": 3}      # merged with the default
    assert cfg["min_gap_hours"] == 4 and cfg["_unknown"] == []


def test_shapes_and_era():
    assert release.canon_shape("a one-scene reversal") == "reversal"
    assert release.canon_shape("a story built on one document") == "document"
    assert release.canon_shape("odds in the title") == "odds"
    assert release.canon_shape("statement") == "statement"                        # "stat" is not "statement"
    assert release.guess_shape({"hook": "Three empires died. Their borders did not."}, False) == "reversal"
    assert release.guess_shape({"hook": "A king wrote for help."}, False) == "document"
    assert release.guess_shape({"hook": "It is worth two hundred billion dollars."}, False) == "number"
    assert release.guess_era({"title": "x", "description": "In 326 BC the army refused."}) == "ancient"
    assert release.guess_era({"title": "Vienna 1683", "description": ""}) == "early modern"
    assert release.guess_era({"title": "A $250 billion valuation", "description": ""}) == ""


# --- plan ----------------------------------------------------------------------------------------------------
def test_plan_lists_only_approved_open_shorts_and_changes_nothing(env, tmp_path):
    c, radar, _ = env
    before = snapshot(c.dir)
    p = release.plan([c], 7, NOW)
    assert snapshot(c.dir) == before                                              # plan writes nothing
    assert sorted(x["id"] for x in p["items"]) == ["a", "b", "c", "m"]
    rep = p["channels"]["testchan"]
    held = {h["id"]: h["why"] for h in rep["held"]}
    assert "changes requested" in held["x"] and "after the approval" in held["x"]
    assert [w["id"] for w in rep["waiting"]] == ["u"]
    assert any("_radar/s " in u for u in rep["upcoming"])                         # the dashboard-scheduled one


def test_plan_order_peg_variety_and_reels(env):
    c, _, _ = env
    p = release.plan([c], 7, NOW)
    at = {x["id"]: x["slot"] for x in p["items"]}
    assert at["c"] == "2026-12-12 20:00"                 # news peg: next free slot
    assert at["a"] == "2026-12-13 01:30"                 # oldest approval next
    assert at["b"] == "2026-12-14 01:30"                 # 13 Dec 20:00 is the dashboard's Short (s)
    assert at["m"] == "2026-12-17 20:00"                 # event on 17 Dec: the first slot of that day, not earlier
    x = {x["id"]: x for x in p["items"]}
    assert x["c"]["platforms"] == ["youtube", "instagram", "facebook"] and x["c"]["social_at"] == "2026-12-12 20:30"
    assert x["a"]["platforms"] == ["youtube"]            # one Reel a day: c has it
    assert x["b"]["platforms"] == ["youtube"]            # s already posts a Reel that day
    assert x["b"]["hook_shape"] == "reversal" and x["a"]["hook_shape"] == "document?"
    assert x["c"]["upload"] == "now" and x["m"]["upload"] == "2026-12-16 20:00"   # 24 h ahead, or now
    assert "news peg" in x["c"]["why"][0] and "event" in x["m"]["why"][0]


def test_known_hook_shapes_never_repeat(env):
    c, radar, _ = env
    data = manifest.load(radar)
    data["shorts"] = [short("r1", "r", at="2026-12-12 01:00", hook_shape="reversal"),
                      short("r2", "r", at="2026-12-12 01:01", hook_shape="the reversal"),
                      short("n1", "n", at="2026-12-12 01:02", hook_shape="the number")]
    for s in data["shorts"]:
        for f in (s["file"], s["reel_file"]):
            (radar / "shorts" / f).write_bytes(b"x")
    manifest.save(radar, data)
    p = release.plan([c], 7, NOW)
    assert [x["id"] for x in p["items"]] == ["r1", "n1", "r2"]       # by age it would be r1, r2, n1


def test_film_cut_short_waits_for_its_film(env):
    c, radar, films = env
    fdir = c.videos_dir / "film1"
    (fdir / "shorts").mkdir(parents=True)
    (fdir / "shorts" / "f1.mp4").write_bytes(b"x")
    (fdir / "shorts" / "f1_reel.mp4").write_bytes(b"x")
    manifest.save(fdir, {"shorts": [short("f1", "One scene from the film.")]})
    (c.dir / "calendar.json").write_text(json.dumps({"releases": [
        {"date": "2026-12-18", "time": "20:30", "kind": "long", "video": "film1"}]}))
    films.gate["film1"] = "script"
    p = release.plan([c], 7, NOW)
    assert "f1" not in [x["id"] for x in p["items"]]
    assert "not final-approved" in {h["id"]: h["why"] for h in p["channels"]["testchan"]["held"]}["f1"]
    films.gate["film1"] = "approved"
    films.files["film1"] = [fdir / "final.mp4"]
    (fdir / "package.json").write_text(json.dumps({"title": "Film one"}))
    p = release.plan([c], 7, NOW)
    x = {x["id"]: x for x in p["items"]}
    assert x["film1"]["kind"] == "film" and x["film1"]["slot"] == "2026-12-18 20:30"      # the calendar's slot
    assert x["f1"]["slot"] == "2026-12-19 01:30"          # after the film (+1 h), not before


def test_no_short_next_to_a_film_release(env, tmp_path, capsys):
    c, radar, films = env
    f = write_plan(tmp_path, release.plan([c], 7, NOW))                       # c planned for Sat 12 Dec 20:00
    (c.dir / "calendar.json").write_text(json.dumps({"releases": [
        {"date": "2026-12-12", "time": "21:00", "kind": "long", "video": "film9"}]}))
    films.gate["film9"] = "script"                     # planned, not approved: its evening still stays clear
    assert release.apply(f, only=["c"], now=NOW, chans=[c]) == 1
    assert "the film film9 is out at Sat 12 Dec 21:00 IST, under 4 h" in capsys.readouterr().out
    assert not entry(radar, "c").get("schedule_ist")
    at = {x["id"]: x["slot"] for x in release.plan([c], 7, NOW)["items"]}
    assert at["c"] == "2026-12-13 01:30"                # the next slot 4 h or more from the film


# --- apply: Shorts -------------------------------------------------------------------------------------------
def test_apply_schedules_planned_shorts_like_the_dashboard(env, tmp_path):
    c, radar, _ = env
    f = write_plan(tmp_path, release.plan([c], 7, NOW))
    assert release.apply(f, now=NOW, chans=[c]) == 0
    sc = entry(radar, "c")
    assert sc["schedule_ist"] == "2026-12-12 20:00" and sc["upload_ist"] == "2026-12-12 09:00" and not sc["public_now"]
    assert sc["social_ist"] == "2026-12-12 20:30" and sc["platforms"] == ["youtube", "instagram", "facebook"]
    assert sc["scheduled_via"].startswith("operator (owner delegated 12 Dec)")
    sa = entry(radar, "a")
    assert sa["schedule_ist"] == "2026-12-13 01:30" and sa["platforms"] == ["youtube"] and "social_ist" not in sa
    assert entry(radar, "m")["upload_ist"] == "2026-12-16 20:00"
    q = {p["id"]: p for p in posts(c)}
    assert set(q) == {"_radar-reel-c", "_radar-reel-m"}
    assert q["_radar-reel-c"]["approved"] and q["_radar-reel-c"]["approved_via"].startswith("operator (owner delegated")
    assert q["_radar-reel-c"]["publish_at"].startswith("2026-12-12T20:30")
    assert ss.due_youtube(sc, NOW) == (True, False)           # the uploader takes it now, private until 20:00
    e = ev()
    assert len(e) == 4 and all(x["event"] == "schedule" and x["channel"] == "testchan" for x in e)
    assert entry(radar, "u").get("schedule_ist") is None      # nothing else touched
    assert release.apply(f, now=NOW, chans=[c]) == 1          # a second run refuses: all already scheduled


def test_apply_only_and_dry_run(env, tmp_path, capsys):
    c, radar, _ = env
    f = write_plan(tmp_path, release.plan([c], 7, NOW))
    before = snapshot(c.dir)
    assert release.apply(f, only=["c"], dry=True, now=NOW, chans=[c]) == 0
    assert snapshot(c.dir) == before and ev() == []
    assert release.apply(f, only=["_radar/c,nope"], now=NOW, chans=[c]) == 1     # unknown id: reported, rc 1
    out = capsys.readouterr().out
    assert "REFUSED nope: not in the plan" in out
    assert entry(radar, "c").get("schedule_ist") and not entry(radar, "a").get("schedule_ist")


def test_apply_refuses_unapproved(env, tmp_path, capsys):
    c, radar, _ = env
    p = release.plan([c], 7, NOW)
    forged = dict(p["items"][0], id="u", key="testchan/_radar/u", slot="2026-12-15 20:00")
    p["items"].append(forged)                                  # a hand-edited plan cannot sneak one in
    f = write_plan(tmp_path, p)
    data = manifest.load(radar)
    next(s for s in data["shorts"] if s["id"] == "a")["approved"] = False      # approval taken back after planning
    manifest.save(radar, data)
    assert release.apply(f, only=["a", "u"], now=NOW, chans=[c]) == 1
    out = capsys.readouterr().out
    assert "REFUSED testchan/_radar/a: not approved" in out and "REFUSED testchan/_radar/u: not approved" in out
    assert not entry(radar, "a").get("schedule_ist") and not entry(radar, "u").get("schedule_ist")
    assert posts(c) == [] and [e["event"] for e in ev()] == ["refused", "refused"]


def test_apply_refuses_scheduled_posted_and_clashes(env, tmp_path, capsys):
    c, radar, _ = env
    f = write_plan(tmp_path, release.plan([c], 7, NOW))
    data = manifest.load(radar)
    i = next(k for k, s in enumerate(data["shorts"]) if s["id"] == "c")
    ss.apply(c.dir, radar, i, {"platforms": ["youtube"], "youtube_public": "2026-12-14T20:00", "youtube_upload": "now"},
             "dashboard test", NOW)                            # the owner scheduled c himself meanwhile
    data = manifest.load(radar)
    next(s for s in data["shorts"] if s["id"] == "a")["youtube_id"] = "yt-a"   # a went up by hand in Studio
    manifest.save(radar, data)
    qp = c.dir / "social" / "queue.json"
    q = json.loads(qp.read_text())
    q["posts"].append({"id": "_radar-reel-b", "video": "_radar", "kind": "reel", "targets": ["instagram"],
                       "approved": False, "publish_at": "2026-12-11T20:00:00+05:30",
                       "result": {"instagram": {"media_id": "1"}}})          # b's Reel is already on Instagram
    qp.write_text(json.dumps(q))
    ix = next(k for k, s in enumerate(manifest.load(radar)["shorts"]) if s["id"] == "x")
    ss.apply(c.dir, radar, ix, {"platforms": ["youtube"], "youtube_public": "2026-12-17T18:00", "youtube_upload": "now"},
             "dashboard test", NOW)                            # another Short now sits 2 h before m's slot
    rc = release.apply(f, now=NOW, chans=[c])
    out = capsys.readouterr().out
    assert rc == 1
    assert "REFUSED testchan/_radar/c: already scheduled" in out
    assert "REFUSED testchan/_radar/a: already posted (YouTube yt-a)" in out
    assert "REFUSED testchan/_radar/b: already posted (instagram)" in out
    assert "REFUSED testchan/_radar/m: _radar/x is now at" in out and "under 4 h" in out
    assert entry(radar, "c")["schedule_ist"] == "2026-12-14 20:00"             # the owner's time stands


def test_apply_refuses_a_passed_slot(env, tmp_path, capsys):
    c, radar, _ = env
    f = write_plan(tmp_path, release.plan([c], 7, NOW))
    assert release.apply(f, only=["c"], now=NOW + timedelta(hours=11, minutes=30), chans=[c]) == 1
    assert "has passed" in capsys.readouterr().out and not entry(radar, "c").get("schedule_ist")


# --- apply: films --------------------------------------------------------------------------------------------
@pytest.fixture
def film(env):
    c, radar, films = env
    fdir = c.videos_dir / "film1"
    fdir.mkdir(parents=True)
    (fdir / "final.mp4").write_bytes(b"x")
    (fdir / "package.json").write_text(json.dumps({"title": "Film one", "description": "d"}, indent=2))
    films.gate["film1"] = "approved"
    films.files["film1"] = [fdir / "final.mp4", fdir / "package.json"]
    return c, fdir, films


def test_apply_film_sets_publish_at_and_calendar(film, tmp_path, capsys):
    c, fdir, _ = film
    p = release.plan([c], 7, NOW)
    x = next(x for x in p["items"] if x["kind"] == "film")
    assert x["slot"] == "2026-12-18 20:30" and "not in calendar.json" in x["why"][0]
    assert release.apply(write_plan(tmp_path, p), only=["film1"], now=NOW, chans=[c]) == 0
    pk = json.loads((fdir / "package.json").read_text())
    assert pk["publish_at"] == "2026-12-18 20:30" and pk["publish_at_via"].startswith("operator (owner delegated 12 Dec)")
    assert pk["title"] == "Film one"                                   # the rest of the package is kept
    cal = json.loads((c.dir / "calendar.json").read_text())["releases"]
    assert cal == [{"date": "2026-12-18", "time": "20:30", "kind": "long", "title": "Film one", "video": "film1",
                    "set_by": pk["publish_at_via"]}]
    assert [e["event"] for e in ev()] == ["release"]
    assert "tools/distribution.py testchan film1 --write" in capsys.readouterr().out
    assert release.apply(write_plan(tmp_path, p), only=["film1"], now=NOW, chans=[c]) == 1   # now already scheduled


def test_apply_film_keeps_the_calendar_slot(film, tmp_path):
    c, fdir, _ = film
    (c.dir / "calendar.json").write_text(json.dumps({"note": "n", "releases": [
        {"date": "2026-12-25", "time": "20:30", "kind": "long", "title": "Film one", "video": "film1"}]}))
    p = release.plan([c], 7, NOW)
    assert next(x for x in p["items"] if x["kind"] == "film")["slot"] == "2026-12-25 20:30"
    assert release.apply(write_plan(tmp_path, p), now=NOW, chans=[c]) == 0
    cal = json.loads((c.dir / "calendar.json").read_text())
    assert cal["note"] == "n" and "set_by" not in cal["releases"][0]          # unchanged
    assert json.loads((fdir / "package.json").read_text())["publish_at"] == "2026-12-25 20:30"


@pytest.mark.parametrize("change, why", [
    ("gate", "final gate is not approved"),
    ("files", "no final render"),
    ("paused", "paused"),
    ("youtube", "already on YouTube"),
    ("publish_at", "already scheduled"),
])
def test_apply_film_refusals(film, tmp_path, capsys, change, why):
    c, fdir, films = film
    p = release.plan([c], 7, NOW)
    assert any(x["kind"] == "film" for x in p["items"])
    if change == "gate":
        films.gate["film1"] = "changes"
    elif change == "files":
        films.files["film1"] = None
    elif change == "paused":
        films.paused.add("film1")
    elif change == "youtube":
        (fdir / "state.json").write_text(json.dumps({"youtube_id": "yt-f"}))
    else:
        (fdir / "package.json").write_text(json.dumps({"title": "Film one", "publish_at": "2026-12-20 20:30"}))
    before = (fdir / "package.json").read_text()
    assert release.apply(write_plan(tmp_path, p), only=["film1"], now=NOW, chans=[c]) == 1
    assert why in capsys.readouterr().out
    assert (fdir / "package.json").read_text() == before and not (c.dir / "calendar.json").exists()


def test_plan_holds_an_approved_film_without_its_final_render(film):
    c, _, films = film
    films.files["film1"] = None
    p = release.plan([c], 7, NOW)
    assert not any(x["kind"] == "film" for x in p["items"])
    assert "no final render" in {h["id"]: h["why"] for h in p["channels"]["testchan"]["held"]}["film1"]


# --- check ---------------------------------------------------------------------------------------------------
def test_check_lists_what_did_not_go_out(env):
    c, radar, films = env
    data = manifest.load(radar)
    for s in data["shorts"]:
        if s["id"] == "a":
            s.update(schedule_ist="2026-12-11 20:00", upload_ist="2026-12-11 08:00")          # due, never uploaded
        if s["id"] == "b":
            s.update(schedule_ist="2026-12-12 01:30", upload_ist="2026-12-11 01:30", youtube_id="yt-b")
        if s["id"] == "c":
            s.update(schedule_ist="2026-12-12 20:00", upload_ist="2026-12-12 06:00")          # upload overdue
    manifest.save(radar, data)
    (c.dir / "social" / "queue.json").write_text(json.dumps({"posts": [
        {"id": "_radar-reel-a", "kind": "reel", "targets": ["instagram", "facebook"], "approved": True,
         "publish_at": "2026-12-11T20:30:00+05:30", "held_late": True,
         "result": {"facebook": {"video_id": "9", "permalink": "https://fb/9"}}},
        {"id": "_radar-reel-q", "kind": "reel", "targets": ["instagram"], "approved": False,
         "publish_at": "2026-12-11T20:30:00+05:30"}]}))
    logs = release.OPS_LOGS / "testchan"
    logs.mkdir(parents=True)
    (logs / "shorts-upload-2026-12-11.log").write_text("a: missing /x/a.mp4\nnothing due\n")
    (logs / "social-2026-12-11.log").write_text("2026-12-11 20:45:00 _radar-reel-a -> instagram: FAILED token expired\n")
    (c.dir / "ops" / "metrics.jsonl").write_text(json.dumps({"at": "2026-12-12T07:10", "youtube": {
        "public_videos": [{"id": "yt-p", "tab": "shorts"}]}}) + "\n")
    fdir = c.videos_dir / "film1"
    fdir.mkdir()
    (fdir / "package.json").write_text(json.dumps({"title": "F", "publish_at": "2026-12-11 20:30"}))
    films.gate["film1"] = "approved"
    events.emit("task", "failed", channel="testchan", ref="testchan/social", why="exit code 1")
    rc, rows = release.check([c], 3, NOW)
    got = {(r[0], r[2]): r[4] for r in rows}
    assert rc == 1
    assert "not on YouTube" in got[("FAILED", "_radar/a")] and "missing /x/a.mp4" in got[("FAILED", "_radar/a")]
    assert "not public on the channel page" in got[("WARN", "_radar/b")]     # metrics list only yt-p
    assert "upload was due" in got[("WARN", "_radar/c")]
    assert "not posted to instagram" in got[("FAILED", "_radar-reel-a")]
    assert "held" in got[("FAILED", "_radar-reel-a")] and "token expired" in got[("FAILED", "_radar-reel-a")]
    assert ("ok", "_radar-reel-a") in got and ("ok", "_radar/p") in got
    assert not any(r[2] == "_radar-reel-q" for r in rows)                    # unapproved posts are not due
    assert "not on YouTube" in got[("FAILED", "film1")]
    assert "task failed" in got[("WARN", "testchan/social")]
    text = release.show_check(rows, NOW, 3)
    assert "failed" in text.splitlines()[-1]


def test_check_all_good_exits_zero(env):
    c, radar, _ = env
    rc, rows = release.check([c], 3, NOW)
    assert rc == 0 and [r[0] for r in rows] == ["ok"]                        # p went out on 11 Dec


def test_cli_plan_writes_the_plan_file(env, monkeypatch, capsys):
    c, _, _ = env
    monkeypatch.setattr(release, "live_channels", lambda slug=None: [c])
    monkeypatch.setattr(release, "_now", lambda: NOW)
    assert release.main(["plan", "--days", "3"]) == 0
    p = json.loads(release.PLAN_FILE.read_text())
    assert p["tool"] == "tools/release.py" and p["days"] == 3 and p["items"]
    assert "Nothing was changed" in capsys.readouterr().out


# --- the real manifests, copied ------------------------------------------------------------------------------
def copy_channel(c, root: Path):
    """A copy of a live channel's release files (channel.yaml, every Shorts manifest, look.json files, social queue,
    calendar, variety log) with empty stand-ins for the media that exist. The real folder is only read."""
    d = root / "channels" / c.slug
    for rel in ("channel.yaml", "social/queue.json", "calendar.json", "ops/variety-log.md", "ops/metrics.jsonl"):
        if (c.dir / rel).is_file():
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_bytes((c.dir / rel).read_bytes())
    for sj in sorted(c.videos_dir.glob("*/shorts/shorts.json")):
        vdir = sj.parents[1]
        dst = d / "videos" / vdir.name / "shorts"
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "shorts.json").write_bytes(sj.read_bytes())
        if (vdir / "ARCHIVED.json").is_file():
            (dst.parent / "ARCHIVED.json").write_bytes(b"{}")
        for s in json.loads(sj.read_text()).get("shorts", []):
            for f in {s.get("file"), s.get("reel_file")} - {None, ""}:
                if (vdir / "shorts" / f).exists():
                    (dst / f).write_bytes(b"")
            lj = vdir / "shorts" / str(s.get("id")) / "look.json"
            if lj.is_file():
                (dst / str(s.get("id"))).mkdir(exist_ok=True)
                (dst / str(s.get("id")) / "look.json").write_bytes(lj.read_bytes())
    return channels._read(d / "channel.yaml")


def real_state(chans) -> dict:
    return {str(p): p.read_bytes() for c in chans for pat in ("videos/*/shorts/shorts.json", "social/queue.json",
                                                              "calendar.json", "videos/*/package.json")
            for p in sorted(c.dir.glob(pat))}


def test_plan_and_apply_on_copies_of_the_real_manifests(tmp_path, monkeypatch, capsys):
    real = release.live_channels()
    if not real:
        pytest.skip("no live channel")
    before = real_state(real)
    FakeFilms().install(monkeypatch)                    # no film: the real gates are never read or written
    monkeypatch.setattr(release, "OPS_LOGS", tmp_path / "logs" / "ops")
    copies = [copy_channel(c, tmp_path) for c in real]
    now = release._now()
    snap = snapshot(tmp_path / "channels")
    p = release.plan(copies, 7, now)
    assert snapshot(tmp_path / "channels") == snap     # plan changes nothing
    shorts = [x for x in p["items"] if x["kind"] == "short"]
    by = {c.slug: c for c in copies}

    def open_unapproved():
        out = []
        for c in copies:
            its, _ = release.items_of(c)
            out += [(c, it) for it in its if not it.s.get("approved") and release.state(it) == "open"]
        return out

    waiting = open_unapproved()
    forged = [dict(shorts[0] if shorts else {"kind": "short", "platforms": ["youtube"], "slot": "2099-01-01 20:00"},
                   channel=c.slug, video=it.video, id=it.id, key=it.key) for c, it in waiting]
    f = write_plan(tmp_path, {**p, "items": p["items"] + forged})
    rc = release.apply(f, now=now, chans=copies)
    out = capsys.readouterr().out
    assert rc == (1 if forged else 0), out              # only the forged, unapproved entries are refused
    for c, it in waiting:
        assert f"REFUSED {it.key}: not approved" in out
    for x in shorts:                                    # every planned Short is scheduled as planned, by the operator
        vdir = by[x["channel"]].videos_dir / x["video"]
        s = next(s for s in manifest.load(vdir)["shorts"] if s["id"] == x["id"])
        assert s["scheduled_via"].startswith(release.VIA)
        if "youtube" in x["platforms"]:
            assert s["schedule_ist"] == x["slot"]
    assert [it.id for _, it in open_unapproved()] == [it.id for _, it in waiting]   # nothing unapproved was touched
    assert release.apply(f, only=[x["key"] for x in shorts] or ["-"], now=now, chans=copies) == 1
    out = capsys.readouterr().out
    assert out.count("already scheduled") == len(shorts)          # a second run refuses every one
    assert real_state(real) == before                   # the real manifests and queues were only read
