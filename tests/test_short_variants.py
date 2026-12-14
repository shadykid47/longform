"""Short looks (pipeline/short_variants.py) and the owner feedback log (pipeline/feedback.py)."""
import json
import subprocess

import pytest

from pipeline import feedback, shorts
from pipeline import short_variants as SV


def _mp4(p, secs=1, color="red"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=64x112:d={secs}", "-f", "lavfi", "-i", "anullsrc",
                    "-shortest", "-pix_fmt", "yuv420p", str(p)], check=True)


@pytest.fixture
def film(tmp_path, monkeypatch):
    v = tmp_path / "film"
    (v / "shorts" / "variants").mkdir(parents=True)
    _mp4(v / "shorts" / "a.mp4")
    _mp4(v / "shorts" / "a_reel.mp4")
    shorts.save(v, {"related_video": "", "settings": {}, "shorts": [{"id": "a", "file": "a.mp4", "reel_file": "a_reel.mp4", "approved": False, "seconds": 1}]})
    monkeypatch.setattr(SV, "scoped", lambda c: c)
    return v


def _variant(v, look):
    f = SV.files(v, "a", look)
    _mp4(f["file"], color="blue"); _mp4(f["reel_file"], color="blue"); f["poster"].write_bytes(b"x")
    SV._upsert(v, "a", {"look": look, "label": look, "file": f["file"].name, "reel_file": f["reel_file"].name, "poster": f["poster"].name, "seconds": 1})


def test_pick_copies_variant_and_keeps_original(film):
    SV.ensure_original(film, "a")
    _variant(film, "pop-art")
    before = (film / "shorts" / "a.mp4").read_bytes()
    SV.pick("x", film, "a", "pop-art")
    m = shorts.load(film)["shorts"][0]
    assert m["chosen"] == "pop-art" and m["style"] == "pop-art" and m["approved"] is False
    assert (film / "shorts" / "a.mp4").read_bytes() == (film / "shorts" / "variants" / "a--pop-art.mp4").read_bytes() != before
    assert any(x.get("original") for x in m["variants"])
    SV.pick("x", film, "a", "original")                     # undo
    assert (film / "shorts" / "a.mp4").read_bytes() == before


def test_pick_refused_after_approval(film):
    _variant(film, "pop-art")
    d = shorts.load(film); d["shorts"][0]["approved"] = True; shorts.save(film, d)
    with pytest.raises(ValueError, match="approved"):
        SV.pick("x", film, "a", "pop-art")


def test_look_names_and_palette(tmp_path):
    with pytest.raises(ValueError):
        SV.check_look("original")
    (tmp_path / "bible").mkdir()
    (tmp_path / "bible" / "rules.yaml").write_text("inserts:\n  enabled: false\n  styles:\n    pop-art: loud\n")
    assert SV.palette_error(tmp_path, "pop-art") == ""
    assert "not in this channel's palette" in SV.palette_error(tmp_path, "woodcut")


def test_feedback_log(tmp_path, monkeypatch):
    monkeypatch.setattr(feedback, "path", lambda ch: tmp_path / "feedback.jsonl")
    feedback.request("c", "_radar", "Short 4 (a)", "too monotonous")
    assert len(feedback.open_requests("c")) == 1
    feedback.done("c", "_radar", "Short 4 (a)", "3 looks")
    feedback.pick("c", "_radar", "Short (a)", "pop-art")
    assert feedback.open_requests("c") == []
    t = feedback.text("c")
    assert "OWNER ASKED" in t and "DONE" in t and "PICKED" in t
