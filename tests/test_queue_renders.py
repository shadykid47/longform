"""short_variants.queue_renders: renders queued after narration (renderq.submit mocked)."""
import os

import pytest

from pipeline import events, renderq, shorts
from pipeline import short_variants as SV


@pytest.fixture
def env(tmp_path, monkeypatch):
    v = tmp_path / "_radar"
    sd = v / "shorts" / "a"
    sd.mkdir(parents=True)
    (sd / "narration.wav").write_bytes(b"w")
    shorts.save(v, {"related_video": "", "settings": {}, "shorts": [{"id": "a", "looks": ["x", "y", "z"]}]})
    calls, jobs = [], []
    monkeypatch.setattr(renderq, "load", lambda: {"jobs": jobs})
    monkeypatch.setattr(renderq, "submit", lambda **kw: calls.append(kw) or f"q-{len(calls)}")
    monkeypatch.setattr(events, "emit", lambda *a, **k: calls.append(("event", a, k)))
    return v, calls, jobs


def _page(v, look):
    p = SV.folder(v, "a", look) / "page"
    p.mkdir(parents=True)
    (p / "index.html").write_text("x")


def subs(calls):
    return [c for c in calls if isinstance(c, dict)]


def test_native_then_looks(env):
    v, calls, _ = env
    _page(v, "y"); _page(v, "z")      # first look (x) is the Short's own: no page needed
    r = SV.queue_renders("c", v, "a", ["nat"], lambda l: ["var", l])
    s = subs(calls)
    assert [c["argv"] for c in s] == [["nat"], ["var", "y,z"]]
    assert all(c["dedupe"] is False and c["video"] == "_radar" and c["kind"] == "render:short" for c in s)
    assert r["native"] == "q-1" and r["looks"] == "q-2"
    assert any(isinstance(c, tuple) for c in calls)   # event emitted


def test_no_looks_one_job(env):
    v, calls, _ = env
    assert SV.queue_renders("c", v, "a", ["nat"], lambda l: ["var", l])["looks"] == ""   # pages not written
    assert len(subs(calls)) == 1


def test_idempotent_active_job(env):
    v, calls, jobs = env
    _page(v, "y")
    jobs += [{"id": "n1", "status": "queued", "channel": "c", "kind": "render:short", "title": "Native Shorts: a"},
             {"id": "l1", "status": "running", "channel": "c", "kind": "render:short", "title": "Short looks: a"}]
    r = SV.queue_renders("c", v, "a", ["nat"], lambda l: ["var", l])
    assert not subs(calls) and set(r["skipped"]) == {"native", "looks"}


def test_idempotent_fresh_output(env):
    v, calls, _ = env
    wav = v / "shorts" / "a" / "narration.wav"
    os.utime(wav, (1, 1))
    for n in ("a.mp4", "a_reel.mp4"):
        (v / "shorts" / n).write_bytes(b"o")
    r = SV.queue_renders("c", v, "a", ["nat"], None)
    assert not subs(calls) and "native" in r["skipped"]
