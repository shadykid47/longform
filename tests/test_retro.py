"""Feedback loop tests: retention dips mapped to the script, retro.md, learnings rows, after-three-films proposals,
metrics with no token. Synthetic video in a temp dir; never touches real channels or the YouTube API.
Run on the render server:  .venv/bin/python -m pytest -q tests/test_retro.py"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "research"))

import metrics  # noqa: E402
import retro  # noqa: E402
from pipeline import events  # noqa: E402

DUR = 200.0
SENTENCES = [f"Sentence number {n} is spoken here." for n in range(20)]    # one every 10 s
SCENES = [("plate", 0), ("battle", 62), ("quote", 122), ("timeline", 160)]


def load_fc():
    spec = importlib.util.spec_from_file_location("fc_recipe_test", ROOT / "channels/fallen-crowns/recipe.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def fc(tmp_path, monkeypatch):
    m = load_fc()
    monkeypatch.setattr(m, "STYLE", tmp_path / "style")
    monkeypatch.setattr(events, "FILE", tmp_path / "events.jsonl")
    return object.__new__(m.Recipe)       # no channel registry needed: the two methods only read files


def make_video(root: Path, name="film-a", ret30_loss=False) -> Path:
    d = root / "videos" / name
    (d / "direction").mkdir(parents=True)
    words = []
    for i, s in enumerate(SENTENCES):
        ws = s.split()
        for j, w in enumerate(ws):
            words.append({"w": w, "s": round(i * 10 + j * 1.2, 2), "e": round(i * 10 + j * 1.2 + 1.0, 2)})
    (d / "words.json").write_text(json.dumps(words))
    sd = root / "style" / "scenes"
    sd.mkdir(parents=True, exist_ok=True)
    (sd / f"{name}.json").write_text(json.dumps({"dur": DUR, "scenes": [{"type": "terrain", "at": 0}, {"type": "camera", "at": 1}] +
                                                  [{"type": t, "at": a} for t, a in SCENES]}))
    (d / "direction" / "brief.json").write_text(json.dumps({
        "hooks": [{"name": "Unanswered question", "line": "Why did they leave?", "recommended": True}],
        "titles": [{"title": "Why They Left", "thumb_text": "THEY LEFT", "thumb_concept": "rider"}],
        "experiment": {"variable": "Hook formula", "hypothesis": "More watch at 30 s", "measure": "retention at 0:30"}}))
    (d / "direction" / "decision.json").write_text(json.dumps({"hook": 0, "hook_text": "Why did they leave?", "title": 0, "title_text": "Why They Left"}))
    return d


def vm_for(name="film-a", loss30=False) -> dict:
    n = 101
    w = []
    for i in range(n):
        v = 1.0 - 0.003 * i
        if loss30 and i >= 3:
            v -= 0.35                           # a big loss before 30 s (ratio 0.15)
        if i >= 30:
            v -= 0.15 * min(1, (i - 29) / 4)    # dip A: 60 to 68 s
        if i >= 60:
            v -= 0.10 * min(1, (i - 59) / 4)    # dip B: 120 to 128 s
        w.append([round(i / 100, 2), round(v, 4), 0.5])
    return {"slug": "t", "video": name, "short": None, "kind": "long", "youtube_id": "abc123", "duration_s": DUR, "manual": {},
            "snapshots": {"7d": {"age": "7d", "totals": {"views": 1000, "estimatedMinutesWatched": 800, "averageViewDuration": 62,
                                                         "averageViewPercentage": 31, "subscribersGained": 12, "likes": 40, "comments": 3, "shares": 5},
                                 "retention": w, "traffic": [{"source": "YT_SEARCH", "views": 600, "minutes": 1}, {"source": "SUGGESTED", "views": 400, "minutes": 1}]}}}


def test_dips_map_to_sentences_and_scenes(tmp_path, fc):
    d = make_video(tmp_path)
    r = retro.analyze(d, vm_for(), fc, "t")
    dips = {m["at"]: m for m in r["dips"]}
    a = next(m for m in r["dips"] if m["t0"] < 68 <= m["t1"] + 8 and m["t0"] > 40)
    b = next(m for m in r["dips"] if m["t0"] > 100)
    assert SENTENCES[6] in a["spoken"] and SENTENCES[12] not in a["spoken"]
    assert SENTENCES[12] in b["spoken"] or SENTENCES[13] in b["spoken"]
    assert "battle" in a["on_screen"] and "quote" not in a["on_screen"]
    assert "quote" in b["on_screen"] and "camera" not in b["on_screen"] and "terrain" not in b["on_screen"]
    assert all(m["t0"] >= 20 for m in r["dips"])
    assert len(r["dips"]) <= 5 and len(r["holds"]) <= 3
    assert dips


def test_retro_md_and_findings(tmp_path, fc):
    d = make_video(tmp_path)
    vm = vm_for()
    r = retro.write_retro(d, vm, fc, "t")
    md = (d / "retro.md").read_text()
    assert "Retention dips mapped to the script" in md and "Unanswered question" in md and "YT_SEARCH" in md
    assert (d / "retro.json").exists()
    assert 3 <= len(r["findings"]) <= 6
    assert r["hook"]["ret30"] is not None and r["packaging"]["source"] == "not entered"
    vm["manual"] = {"impressions": 5000, "ctr": 3.1}
    r2 = retro.analyze(d, vm, fc, "t")
    assert any(x["type"] == "packaging" and x["flag"] for x in r2["findings"])


def test_learn_appends_once_and_fills_experiment(tmp_path, fc):
    d = make_video(tmp_path)
    r = retro.analyze(d, vm_for(), fc, "t")
    lf = tmp_path / "learnings.md"
    lf.write_text((ROOT / "channels/fallen-crowns/bible/learnings.md").read_text())
    before = lf.read_text()
    first = retro.learn(r, lf, date(2027, 1, 5))
    text = lf.read_text()
    rows = [l for l in text.splitlines() if l.startswith("| 5 Jan 2027 |")]
    assert first["rows_added"] == len(r["findings"]) == len(rows)
    sep = text.splitlines().index(next(l for l in text.splitlines() if l.startswith("|---")))
    assert text.splitlines()[sep + 1].startswith("| 5 Jan 2027 |")            # newest first
    assert "benchmark study" in text and before.split("## Experiments")[0].count("\n") < text.split("## Experiments")[0].count("\n")
    assert "retention" in text.split("## Experiments")[1] and "film-a | Hook formula" in text
    second = retro.learn(r, lf, date(2027, 1, 6))
    assert second["rows_added"] == 0 and lf.read_text() == text


def test_review_writes_proposal_after_three(tmp_path, fc):
    vdir = tmp_path / "ops" / "video-metrics"
    vdir.mkdir(parents=True)
    for i in range(3):
        name = f"film-{i}"
        make_video(tmp_path, name)
        vm = vm_for(name, loss30=True)
        vm["youtube_id"] = f"id{i}"
        metrics.vm_save(vdir / f"id{i}.json", vm)
    out = retro.review("t", vdir, tmp_path / "videos", fc, tmp_path / "bible", date(2027, 2, 1))
    names = {p.name for p in out}
    assert "2027-02-01-hook.md" in names
    t = (tmp_path / "bible" / "proposals" / "2027-02-01-hook.md").read_text()
    assert "long-hooks.md" in t and "film-0" in t and "film-2" in t and "Suggested change" in t
    assert not (tmp_path / "bible" / "long-hooks.md").exists()
    assert retro.review("t", vdir, tmp_path / "videos", fc, tmp_path / "bible", date(2027, 2, 1)) == []   # no rewrite


def test_metrics_video_without_token_exits_cleanly(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(metrics, "token_path", lambda slug: tmp_path / f"token-analytics-{slug}.json")
    for argv in (["video", "fallen-crowns", "mongol-empire"], ["videos", "fallen-crowns"]):
        with pytest.raises(SystemExit) as e:
            metrics.main(argv)
        assert e.value.code == 0
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 2 and all("sign-in missing" in l and "metrics.py auth fallen-crowns" in l for l in out)


class FakeYA:
    def reports(self):
        return self

    def query(self, **kw):
        self.kw = kw
        dim = kw.get("dimensions")
        rows = {"elapsedVideoTimeRatio": [[0.01, 1.0, 0.5]], "insightTrafficSourceType": [["YT_SEARCH", 5, 7]]}.get(dim, [[10, 20, 30, 40, 1, 2, 3, 4]])
        if kw["metrics"] == "engagedViews":
            rows = [[99]]
        return type("R", (), {"execute": lambda s: {"rows": rows}})()


def test_snapshot_keyed_by_age_never_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(events, "FILE", tmp_path / "events.jsonl")
    it = {"video": "v", "short": "s1", "kind": "short", "youtube_id": "yy", "published": datetime(2027, 1, 1)}
    metrics.take_snapshot(FakeYA(), "t", it, "48h", out_dir=tmp_path)
    first = json.loads((tmp_path / "yy.json").read_text())
    assert first["snapshots"]["48h"]["engaged_views"] == 99 and first["snapshots"]["48h"]["retention"]
    msg = metrics.take_snapshot(FakeYA(), "t", it, "48h", out_dir=tmp_path)
    metrics.take_snapshot(FakeYA(), "t", it, "7d", out_dir=tmp_path)
    data = json.loads((tmp_path / "yy.json").read_text())
    assert "kept" in msg and data["snapshots"]["48h"] == first["snapshots"]["48h"] and set(data["snapshots"]) == {"48h", "7d"}
    assert metrics.due_age(datetime(2027, 1, 1), {"48h": 1}, datetime(2027, 1, 9)) == "7d"
    assert metrics.due_age(datetime(2027, 1, 1), {}, datetime(2027, 1, 1, 5)) is None
