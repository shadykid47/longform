"""Fallen Crowns short_build: keys decide whether the picture and the outputs are made again (12 Dec 2026).
Fake renderer, temp folders only; nothing under channels/fallen-crowns/videos/ is touched."""
import importlib.util
import json
from pathlib import Path

import pytest

SB = Path(__file__).resolve().parents[1] / "channels/fallen-crowns/short_build.py"


@pytest.fixture()
def env(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("fc_short_build_t", SB)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    d = tmp_path / "vid"; sd = d / "shorts" / "s1"; (sd / "page").mkdir(parents=True)
    (sd / "narration.wav").write_bytes(b"wav1"); (sd / "words.json").write_text("[]")
    (sd / "look.json").write_text('{"style": "x", "changes": [0]}'); (sd / "page/index.html").write_text("<p>v1</p>")
    calls = {"pic": 0, "mix": 0, "reg": 0}

    def fake_pic(sd_, seg, doc, key, raw):
        calls["pic"] += 1; raw.write_bytes(b"pic")

    def fake_mix(raw, wav, doc, out, reel):
        calls["mix"] += 1; out.write_bytes(b"mp4"); reel.write_bytes(b"reel")

    monkeypatch.setattr(m, "render_picture", fake_pic)
    monkeypatch.setattr(m, "mix_and_encode", fake_mix)
    monkeypatch.setattr(m, "register", lambda *a, **k: calls.__setitem__("reg", calls["reg"] + 1))
    doc = {"id": "vid--s-s1", "dur": 10, "audio": 9.4, "caps": [[0, 1, "hi"]], "scenes": [{"type": "look", "at": 0}], "music": None}
    seg = {"style": "x", "dir": sd / "page"}
    run = lambda dd=doc: m.ensure_short(d, "s1", sd, seg, dd, "hook", "vid--s-s1")
    return m, d, sd, calls, run, doc


def test_first_render_then_reuse(env):
    m, d, sd, c, run, doc = env
    run(); assert (c["pic"], c["mix"]) == (1, 1)
    assert (sd / "picture.key").exists() and (sd / "output.key").exists()
    run(); assert (c["pic"], c["mix"]) == (1, 1)


@pytest.mark.parametrize("change", ["page", "look", "words", "doc"])
def test_picture_input_change_rerenders(env, change):
    m, d, sd, c, run, doc = env
    run()
    if change == "page": (sd / "page/index.html").write_text("<p>v2</p>")
    if change == "look": (sd / "look.json").write_text('{"style": "y"}')
    if change == "words": (sd / "words.json").write_text('[{"w":1}]')
    if change == "doc": doc = {**doc, "scenes": [{"type": "look", "at": 3}]}
    run(doc); assert (c["pic"], c["mix"]) == (2, 2)


def test_audio_change_remixes_only(env):
    m, d, sd, c, run, doc = env
    run(); (sd / "narration.wav").write_bytes(b"wav2")
    run(); assert (c["pic"], c["mix"]) == (1, 2)


def test_music_change_remixes_only(env):
    m, d, sd, c, run, doc = env
    run(); run({**doc, "music": "calm-1"}); assert (c["pic"], c["mix"]) == (1, 2)


def test_caption_change_redraws_picture(env):
    m, d, sd, c, run, doc = env
    run(); run({**doc, "caps": [[0, 1, "other"]]}); assert (c["pic"], c["mix"]) == (2, 2)


def test_legacy_outputs_adopted_not_rerendered(env, capsys):
    m, d, sd, c, run, doc = env
    (sd / "picture.mp4").write_bytes(b"old"); (d / "shorts/s1.mp4").write_bytes(b"old"); (d / "shorts/s1_reel.mp4").write_bytes(b"old")
    run()
    assert (c["pic"], c["mix"]) == (0, 0)
    assert (sd / "picture.key").exists() and (sd / "output.key").exists()
    assert (d / "shorts/s1.mp4").read_bytes() == b"old"
    assert "NOT re-rendered" in capsys.readouterr().out
    run(); assert (c["pic"], c["mix"]) == (0, 0)
    (sd / "page/index.html").write_text("<p>v2</p>")       # after adoption a real change does rebuild
    run(); assert (c["pic"], c["mix"]) == (1, 1)


# ---- 12 Dec 2026: swap-in safety, approved guard, adoption, map branch, main() paths ----
import os
import sys
import types


def _old_files(d, sd):
    (sd / "picture.mp4").write_bytes(b"oldpic"); (d / "shorts/s1.mp4").write_bytes(b"oldmp4"); (d / "shorts/s1_reel.mp4").write_bytes(b"oldreel")


def _snap(d, sd):
    fs = [sd / "picture.mp4", sd / "picture.key", sd / "output.key", d / "shorts/s1.mp4", d / "shorts/s1_reel.mp4"]
    return [f.read_bytes() if f.exists() else None for f in fs]


def _manifest(d, **entry):
    (d / "shorts").mkdir(exist_ok=True)
    (d / "shorts/shorts.json").write_text(json.dumps({"related_video": "", "settings": {}, "shorts": [{"id": "s1", "file": "s1.mp4", **entry}]}))


def test_picture_crash_keeps_old_files_and_keys(env, monkeypatch):
    m, d, sd, c, run, doc = env
    run(); before = _snap(d, sd)
    def boom(sd_, seg, doc_, key, raw):
        raw.write_bytes(b"half"); raise RuntimeError("worker restarted")
    monkeypatch.setattr(m, "render_picture", boom)
    (sd / "page/index.html").write_text("<p>v2</p>")
    with pytest.raises(RuntimeError): run()
    assert _snap(d, sd) == before
    assert not list(sd.glob("*.next.mp4")) and not list((d / "shorts").glob("*.next.mp4"))


def test_mixer_crash_keeps_old_files_and_keys(env, monkeypatch):
    m, d, sd, c, run, doc = env
    run(); before = _snap(d, sd)
    def boom(raw, wav, doc_, out, reel):
        out.write_bytes(b"half"); raise SystemExit(3)
    monkeypatch.setattr(m, "mix_and_encode", boom)
    (sd / "narration.wav").write_bytes(b"wav2")
    with pytest.raises(SystemExit): run()
    assert _snap(d, sd) == before
    (sd / "page/index.html").write_text("<p>v2</p>")      # picture changed too: new picture must not replace the old one either
    with pytest.raises(SystemExit): run()
    assert _snap(d, sd) == before


def test_one_sided_outputs_rebuilt_both(env):
    m, d, sd, c, run, doc = env
    run(); (d / "shorts/s1_reel.mp4").unlink()
    run(); assert (c["pic"], c["mix"]) == (1, 2)
    assert (d / "shorts/s1_reel.mp4").exists()


def test_one_sided_legacy_picture_adopted_when_inputs_older(env):
    m, d, sd, c, run, doc = env
    _old_files(d, sd); (d / "shorts/s1_reel.mp4").unlink()
    os.utime(sd / "picture.mp4", (4102444800, 4102444800))          # newer than every input
    run(); assert (c["pic"], c["mix"]) == (0, 1)
    assert (sd / "picture.key").exists()


def test_one_sided_legacy_stale_picture_rerendered(env):
    m, d, sd, c, run, doc = env
    _old_files(d, sd); (d / "shorts/s1_reel.mp4").unlink()
    os.utime(sd / "picture.mp4", (1000, 1000))                      # older than the inputs
    run(); assert (c["pic"], c["mix"]) == (1, 1)


def test_picture_missing_outputs_keyed_not_rerendered(env):
    m, d, sd, c, run, doc = env
    run(); (sd / "picture.mp4").unlink()
    run(); assert (c["pic"], c["mix"]) == (1, 1) and not (sd / "picture.mp4").exists()
    (sd / "narration.wav").write_bytes(b"wav2")                    # a remix is needed: now the picture is made again
    run(); assert (c["pic"], c["mix"]) == (2, 2)


def test_picture_missing_legacy_outputs_adopted(env):
    m, d, sd, c, run, doc = env
    (d / "shorts/s1.mp4").write_bytes(b"old"); (d / "shorts/s1_reel.mp4").write_bytes(b"old")
    run(); assert (c["pic"], c["mix"]) == (0, 0)
    assert (sd / "output.key").exists() and (d / "shorts/s1.mp4").read_bytes() == b"old"


@pytest.mark.parametrize("entry", [{"approved": True}, {"schedule_ist": "2026-12-15 18:00"}, {"youtube_id": "abc"}])
def test_protected_short_not_rebuilt(env, entry, capsys):
    m, d, sd, c, run, doc = env
    run(); _manifest(d, **entry); before = _snap(d, sd); n = (c["pic"], c["mix"])
    (sd / "page/index.html").write_text("<p>v2</p>")
    with pytest.raises(SystemExit) as e: run()
    assert e.value.code == 4
    err = capsys.readouterr().err
    assert "s1" in err and "--rebuild" in err
    assert _snap(d, sd) == before and (c["pic"], c["mix"]) == n
    (sd / "page/index.html").write_text("<p>v1</p>")             # input back: nothing differs, no warning
    run(); assert (c["pic"], c["mix"]) == n


def test_protected_short_rebuilds_with_flag(env):
    m, d, sd, c, run, doc = env
    run(); _manifest(d, approved=True)
    (sd / "page/index.html").write_text("<p>v2</p>")
    m.ensure_short(d, "s1", sd, {"style": "x", "dir": sd / "page"}, doc, "hook", "vid--s-s1", rebuild=True)
    assert (c["pic"], c["mix"]) == (2, 2)


def test_protected_legacy_adopted_without_flag(env):
    m, d, sd, c, run, doc = env
    _manifest(d, approved=True, youtube_id="abc"); _old_files(d, sd)
    run(); assert (c["pic"], c["mix"]) == (0, 0) and (sd / "output.key").exists()


def test_map_branch_key_ignores_noise(env, tmp_path, monkeypatch):
    m, d, sd, c, run, doc = env
    st = tmp_path / "style"; (st / "data").mkdir(parents=True); (st / "plates").mkdir()
    (st / "film.js").write_text("a"); (st / "data/geo.js").write_text("g"); (st / "plates/p.png").write_bytes(b"p1")
    monkeypatch.setattr(m.B, "STYLE", st)
    mdoc = {**doc, "scenes": [{"type": "plate", "at": 0, "src": "plates/p.png"}]}
    k = m.picture_key(sd, mdoc, None)
    (st / ".DS_Store").write_bytes(b"x"); (st / "design.gen.css").write_text("x"); (st / "design.gen.json").write_text("{}")
    (st / "data/.hidden.json").write_text("{}"); (st / "data/__pycache__").mkdir(); (st / "data/__pycache__/x.json").write_text("{}")
    (st / "plates/other.png").write_bytes(b"unused")
    assert m.picture_key(sd, mdoc, None) == k
    (st / "film.js").write_text("b"); k2 = m.picture_key(sd, mdoc, None); assert k2 != k
    (st / "plates/p.png").write_bytes(b"p2"); assert m.picture_key(sd, mdoc, None) != k2
    (st / "data/geo.js").write_text("h"); assert m.picture_key(sd, mdoc, None) != k2
    # map Short through ensure_short: renderer-code edit rebuilds an unprotected one, a generated file does not
    run2 = lambda **kw: m.ensure_short(d, "s1", sd, None, mdoc, "hook", "vid--s-s1", **kw)
    run2(); assert (c["pic"], c["mix"]) == (1, 1)
    (st / "design.gen.css").write_text("changed"); run2(); assert (c["pic"], c["mix"]) == (1, 1)
    (st / "film.js").write_text("c"); run2(); assert (c["pic"], c["mix"]) == (2, 2)


def _main(m, monkeypatch, d, argv, doc):
    fake = types.SimpleNamespace(rules=lambda slug: {}, lint_short=lambda *a: {"errors": [], "warnings": []}, short_events=lambda doc: [])
    monkeypatch.setitem(sys.modules, "direction", fake)
    monkeypatch.setattr(m, "build_doc", lambda d_, sd, key, rules: (doc, 9.4, "hook"))
    monkeypatch.setattr(m, "look_seg", lambda *a: None)
    monkeypatch.setattr(m, "stills", lambda *a: print("stills"))
    monkeypatch.setattr(sys, "argv", ["short_build.py", str(d), "s1", *argv])
    m.main()


@pytest.mark.parametrize("flag", ["--check", "--stills"])
def test_check_and_stills_never_write_keys(env, monkeypatch, flag):
    m, d, sd, c, run, doc = env
    (sd / "narration.txt").write_text("hook\n")
    _old_files(d, sd)
    try:
        _main(m, monkeypatch, d, [flag], doc)
    except SystemExit as e:
        assert e.code in (0, None)
    assert not (sd / "picture.key").exists() and not (sd / "output.key").exists()
    assert (c["pic"], c["mix"], c["reg"]) == (0, 0, 0)
    assert _snap(d, sd)[0] == b"oldpic"


# ---- 12 Dec 2026: guard when files are gone, exit code, requeue flags, register, swap order ----
def _protected_gone(env, **entry):
    m, d, sd, c, run, doc = env
    run(); _manifest(d, **(entry or {"approved": True}))
    for f in (d / "shorts/s1.mp4", d / "shorts/s1_reel.mp4", sd / "picture.mp4"): f.unlink()
    return m, d, sd, c, run, doc


def test_protected_files_gone_guard_fires(env, capsys):
    m, d, sd, c, run, doc = _protected_gone(env); n = (c["pic"], c["mix"])
    with pytest.raises(SystemExit) as e: run()
    assert e.value.code == 4 and "--rebuild" in capsys.readouterr().err
    assert (c["pic"], c["mix"]) == n and not (d / "shorts/s1.mp4").exists()


def test_protected_files_gone_archived_fetched(env, monkeypatch):
    m, d, sd, c, run, doc = _protected_gone(env); n = (c["pic"], c["mix"])
    (d / "ARCHIVED.json").write_text("{}")
    def fetch(dd, rels):
        for r in rels: (dd / r).write_bytes(b"back")
        return True
    monkeypatch.setattr(m, "_fetch_archived", fetch)
    run(); assert (c["pic"], c["mix"]) == n and (d / "shorts/s1.mp4").read_bytes() == b"back"


def test_protected_files_gone_fetch_fails(env, monkeypatch):
    m, d, sd, c, run, doc = _protected_gone(env, youtube_id="abc")
    (d / "ARCHIVED.json").write_text("{}")
    monkeypatch.setattr(m, "_fetch_archived", lambda dd, rels: False)
    with pytest.raises(SystemExit) as e: run()
    assert e.value.code == 4


def test_protected_files_gone_rebuild_flag(env):
    m, d, sd, c, run, doc = _protected_gone(env)
    m.ensure_short(d, "s1", sd, {"style": "x", "dir": sd / "page"}, doc, "hook", "vid--s-s1", rebuild=True)
    assert (d / "shorts/s1.mp4").exists() and (d / "shorts/s1_reel.mp4").exists()


def test_fetch_archived_uses_archive_module(env, monkeypatch):
    m, d, sd, c, run, doc = env
    got = []
    monkeypatch.setitem(sys.modules, "archive", types.SimpleNamespace(ensure_local=lambda ch, v, rels: got.append((ch, v, rels))))
    assert m._fetch_archived(d, ["shorts/s1.mp4"]) is False and got == [("fallen-crowns", "vid", ["shorts/s1.mp4"])]


def test_requeue_drops_rebuild_flag(env, monkeypatch):
    m, d, sd, c, run, doc = env
    (sd / "narration.txt").write_text("hook\n"); (sd / "narration.wav").unlink()
    seen = {}
    import pipeline.macnarr as mn
    monkeypatch.setattr(mn, "use_mac", lambda: True)
    monkeypatch.setattr(mn, "rel", lambda p: str(p))
    monkeypatch.setattr(mn, "request", lambda **k: seen.update(k) or "j1")
    monkeypatch.setattr(m.B, "script_text", lambda p: "hook")
    monkeypatch.setattr(sys, "argv", ["short_build.py", str(d), "s1", "--rebuild", "--force"])
    with pytest.raises(SystemExit) as e: m.build_doc(d, sd, "vid--s-s1", {})
    assert e.value.code == 3
    assert "--rebuild" not in seen["then"] and "--force" in seen["then"]


def test_register_protected_keeps_fields(tmp_path, env, monkeypatch):
    m, d, sd, c, run, doc = env
    monkeypatch.undo()   # real register
    spec = importlib.util.spec_from_file_location("fc_short_build_r", SB)
    m2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(m2)
    _manifest(d, approved=True, platforms=["youtube"], style="old", hook="old hook", seconds=1)
    m2.register(d, "s1", doc, "new hook\n", None, None, protect=True)
    e = json.loads((d / "shorts/shorts.json").read_text())["shorts"][0]
    assert e["platforms"] == ["youtube"] and e["approved"] is True and e["hook"] == "new hook" and e["seconds"] == 9.4 and "style" not in e


def test_protected_adoption_leaves_manifest(env, monkeypatch):
    m, d, sd, c, run, doc = env
    _manifest(d, approved=True, youtube_id="abc", style="keep"); _old_files(d, sd)
    run(); assert c["reg"] == 0


def test_swap_order_reel_first_mp4_last(env, monkeypatch):
    m, d, sd, c, run, doc = env
    order = []
    real = os.replace
    monkeypatch.setattr(os, "replace", lambda a, b: (order.append(Path(b).name), real(a, b))[1])
    run()
    assert order.index("s1_reel.mp4") < order.index("s1.mp4")


def test_approved_during_render_keeps_old_files(env, monkeypatch, capsys):
    """12 Dec 2026 (operator): the owner approves or schedules the Short while it re-renders; the files he saw stay."""
    m, d, sd, c, run, doc = env
    run(); before = _snap(d, sd)
    real_mix = m.mix_and_encode
    def mix_then_approve(raw, wav, doc_, out, reel):
        real_mix(raw, wav, doc_, out, reel); _manifest(d, approved=True)
    monkeypatch.setattr(m, "mix_and_encode", mix_then_approve)
    (sd / "page/index.html").write_text("<p>v2</p>")
    with pytest.raises(SystemExit) as e: run()
    assert e.value.code == 4 and "while it rendered" in capsys.readouterr().err
    assert _snap(d, sd) == before
    assert not list(sd.glob("*.next.mp4")) and not list((d / "shorts").glob("*.next.mp4"))
