"""Insert styles (pipeline/inserts.py): planning, splitting the film around them, the palette checks, and editing the
palette in rules.yaml."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import inserts  # noqa: E402


def video(tmp_path, items, pages=True):
    (tmp_path / "inserts.json").write_text(json.dumps(items))
    for it in items if pages else []:
        p = tmp_path / "inserts" / it["id"]
        p.mkdir(parents=True, exist_ok=True)
        (p / "index.html").write_text("<html></html>")
    return tmp_path


CUES = {"charge": 100.02, "retreat": 140.0}


def cue(v):
    return CUES[v]


S = inserts.settings({"inserts": {"enabled": True, "styles": {"woodcut": "battles"}, "seconds": [20, 60], "max_per_film": 2, "min_gap_s": 100}})


def test_no_file_means_no_inserts(tmp_path):
    assert inserts.plan(tmp_path, cue, 600) == []


def test_plan_resolves_cues_and_snaps_to_frames(tmp_path):
    d = video(tmp_path, [{"id": "b", "style": "woodcut", "at": 300, "until": 330.5}, {"id": "a", "style": "woodcut", "at": "charge", "until": "retreat"}])
    segs = inserts.plan(d, cue, 600)
    assert [s["id"] for s in segs] == ["a", "b"]
    assert segs[0]["t0"] * 24 == pytest.approx(round(segs[0]["t0"] * 24))     # on a frame
    assert abs(segs[0]["t0"] - 100.02) < 1 / 24
    assert inserts.frames(segs[1]) == 732


def test_plan_refuses_overlap_and_bad_ids(tmp_path):
    with pytest.raises(ValueError, match="overlap"):
        inserts.plan(video(tmp_path, [{"id": "a", "style": "woodcut", "at": 10, "until": 50}, {"id": "b", "style": "woodcut", "at": 40, "until": 80}]), cue, 600)
    with pytest.raises(ValueError, match="id"):
        inserts.plan(video(tmp_path, [{"id": "../x", "style": "woodcut", "at": 10, "until": 50}], pages=False), cue, 600)


def test_split_covers_the_range_once(tmp_path):
    segs = inserts.plan(video(tmp_path, [{"id": "a", "style": "woodcut", "at": 100, "until": 140}, {"id": "b", "style": "woodcut", "at": 290, "until": 320}]), cue, 600)
    first, second = inserts.split(0, 300, segs), inserts.split(300, 600, segs)
    assert [(k, a, b) for k, a, b, _ in first] == [("base", 0, 100.0), ("insert", 100.0, 140.0), ("base", 140.0, 290.0), ("insert", 290.0, 320.0)]
    assert [(k, a, b) for k, a, b, _ in second] == [("base", 320.0, 600)]      # the insert that crossed the boundary is not drawn twice
    total = sum(b - a for _, a, b, _ in first + second)
    assert total == pytest.approx(600)
    assert inserts.split(0, 300, []) == [("base", 0, 300, None)]


def test_check_holds_inserts_to_the_palette(tmp_path):
    segs = inserts.plan(video(tmp_path, [{"id": "a", "style": "woodcut", "at": 100, "until": 140}, {"id": "b", "style": "pixel-rpg", "at": 150, "until": 300},
                                         {"id": "c", "style": "woodcut", "at": 400, "until": 430}], pages=False), cue, 600)
    err, warn = inserts.check(segs, S)
    text = " | ".join(err)
    assert "pixel-rpg" in text and "not in this channel's palette" in text
    assert "150 s long" in text                       # far over the limit is an error
    assert "allows 2" in text
    assert "not written yet" in text
    assert any("apart" in w for w in warn)
    off, _ = inserts.check(segs, inserts.settings({}))
    assert "switched off" in off[0]
    assert inserts.check([], inserts.settings({})) == ([], [])


def test_slot_carries_length_and_own_captions(tmp_path):
    seg = inserts.plan(video(tmp_path, [{"id": "a", "style": "woodcut", "at": 100, "until": 140}]), cue, 600)[0]
    k0 = inserts.key(seg)
    inserts.write_slot(seg, [[90, 99, "before"], [99.5, 101, "over the start"], [120, 122, "inside"], [141, 142, "after"]])
    slot = json.loads((seg["dir"] / "slot.json").read_text())
    assert slot["len"] == 40 and [c[2] for c in slot["caps"]] == ["over the start", "inside"]
    assert slot["caps"][0][0] == 0 and slot["caps"][1][:2] == [20, 22]
    assert inserts.key(seg) != k0                     # the captions are part of the picture


def test_palette_is_edited_in_place(tmp_path, monkeypatch):
    import direction
    b = tmp_path / "bible"
    b.mkdir()
    (b / "rules.yaml").write_text("long:\n  wpm: [130, 150]   # pace\n" + inserts.BLOCK + "\nscorecard:\n  - {key: hook, name: \"Hook\"}\n")
    monkeypatch.setattr(direction, "bible_dir", lambda slug: b)
    monkeypatch.setattr(direction, "save_page", lambda slug, name, text, via="", owner=True: (b / name).write_text(text))
    lib = tmp_path / "lib"
    for s in ("woodcut", "engraving"):
        (lib / "styles" / s).mkdir(parents=True)
        (lib / "styles" / s / "STYLE.md").write_text("x")
    monkeypatch.setattr(direction, "LIB", lib)
    direction.set_insert_style("x", "woodcut", "battles: dread")
    direction.set_insert_style("x", "engraving", "sieges")
    direction.set_insert_style("x", "woodcut", "battles and plague")
    doc = direction.yaml.safe_load((b / "rules.yaml").read_text())
    assert doc["inserts"]["styles"] == {"woodcut": "battles and plague", "engraving": "sieges"}
    assert doc["long"]["wpm"] == [130, 150] and doc["scorecard"][0]["key"] == "hook"
    assert "# pace" in (b / "rules.yaml").read_text()
    with pytest.raises(ValueError):
        direction.set_insert_style("x", "no-such-look", "x")
    direction.set_insert_style("x", "woodcut", None)
    direction.set_insert_style("x", "engraving", None)
    assert direction.yaml.safe_load((b / "rules.yaml").read_text())["inserts"]["styles"] == {}
    direction.set_insert_style("x", "woodcut", "again")
    assert direction.yaml.safe_load((b / "rules.yaml").read_text())["inserts"]["styles"] == {"woodcut": "again"}
