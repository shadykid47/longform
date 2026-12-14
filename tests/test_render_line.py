"""Render line unit tests: queue routing by caps, narration priority, RunPod caps/ledger, gate merge, output check.
Run on the render server:  .venv/bin/python -m pytest -q tests/
Uses a temp queue dir (pipeline.renderq QDIR); never touches logs/queue or any machine."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import renderq as rq  # noqa: E402


@pytest.fixture(autouse=True)
def qdir(tmp_path, monkeypatch):
    monkeypatch.setattr(rq, "QDIR", tmp_path)
    monkeypatch.setattr(rq, "QFILE", tmp_path / "queue.json")
    monkeypatch.setattr(rq, "LOCK", tmp_path / ".lock")
    import runpod_api
    monkeypatch.setattr(runpod_api, "SETTINGS", tmp_path / "runpod.json")
    monkeypatch.setattr(runpod_api, "LEDGER", tmp_path / "runpod-ledger.jsonl")
    monkeypatch.setattr(runpod_api, "STATE", tmp_path / "runpod-state.json")
    from pipeline import macnarr
    monkeypatch.setattr(macnarr, "SETTINGS", tmp_path / "mac-narration.json")
    monkeypatch.setattr(macnarr, "BEAT", tmp_path / "mac-worker.json")
    return tmp_path


def hb(name, caps, kind="gcp", down=False):
    rec = {"at": rq.ts(), "remote": name, "caps": caps, "kind": kind}
    if down:
        rec["down_until"] = rq.ts(rq.now() + timedelta(minutes=20))
    (rq.QDIR / f"worker-{name}.json").write_text(json.dumps(rec))


def job(kind="render:x", level=1, video="v1", meta=None, channel="mark2market"):
    return rq.submit(channel=channel, kind=kind, title=kind, argv=["true"], level=level, video=video, meta=meta or {})


def age(jid, minutes):
    with rq._locked() as d:
        j = next(x for x in d["jobs"] if x["id"] == jid)
        j["queued_at"] = rq.ts(rq.now() - timedelta(minutes=minutes))


GCP, RP = {"cpu"}, {"cpu", "gpu", "webgl", "blender", "narrate"}


def test_gcp_takes_cpu_render():
    hb("lf-render-1", ["cpu"])
    jid = job()
    assert rq.claim_remote("lf-render-1", GCP)["id"] == jid


def test_gcp_never_takes_narration_or_gpu():
    job(kind="narrate:mac", video="a")
    job(meta={"needs": ["gpu"]}, video="b")
    job(meta={"needs": ["blender"]}, video="c")
    assert rq.claim_remote("lf-render-1", GCP) is None


def test_runpod_takes_narration_and_gpu():
    a = job(kind="narrate:mac", video="a")
    b = job(meta={"needs": ["gpu"]}, video="b")
    got = {rq.claim_remote("runpod", RP)["id"], rq.claim_remote("runpod", RP)["id"]}
    assert got == {a, b}


def test_cpu_job_left_to_gcp_until_fallback():
    hb("lf-render-1", ["cpu"])
    hb("runpod", sorted(RP), kind="runpod")
    jid = job()
    assert rq.claim_remote("runpod", RP) is None          # GCP is up: paid GPU pod leaves plain CPU work
    age(jid, rq.CPU_FALLBACK_MIN + 1)
    assert rq.claim_remote("runpod", RP)["id"] == jid     # waited long: fallback


def test_cpu_job_to_runpod_when_gcp_down():
    hb("lf-render-1", ["cpu"], down=True)
    jid = job()
    assert rq.claim_remote("runpod", RP)["id"] == jid


def test_cpu_jobs_never(qdir):
    (qdir / "runpod.json").write_text(json.dumps({"cpu_jobs": "never"}))
    job()
    assert rq.claim_remote("runpod", RP) is None


def test_prefer_gpu_waits_for_runpod_then_gcp_takes():
    hb("runpod", sorted(RP), kind="runpod")
    jid = job(kind="style-sample", level=3, video="style-x", meta={"prefer": ["gpu"]})
    assert rq.claim_remote("lf-render-1", GCP) is None
    age(jid, rq.PREFER_WAIT_MIN + 1)
    assert rq.claim_remote("lf-render-1", GCP)["id"] == jid


def test_prefer_gpu_gcp_takes_when_runpod_down():
    hb("runpod", sorted(RP), kind="runpod", down=True)
    jid = job(kind="style-sample", level=3, video="style-x", meta={"prefer": ["gpu"]})
    assert rq.claim_remote("lf-render-1", GCP)["id"] == jid


def test_local_never_takes_gpu_jobs():
    job(meta={"needs": ["gpu"]})
    assert rq.claim() is None


def test_busy_guard():
    job(video="same")
    job(kind="render:y", video="same")
    assert rq.claim_remote("lf-render-1", GCP) is not None
    assert rq.claim_remote("lf-render-1", GCP) is None


def test_mac_waits_for_runpod_then_takes(qdir):
    from pipeline import macnarr
    hb("runpod", sorted(RP), kind="runpod")
    jid = job(kind="narrate:mac")
    assert macnarr.claim("mac") == {}
    age(jid, macnarr.MAC_AFTER_MIN + 1)
    assert macnarr.claim("mac")["id"] == jid


def test_mac_takes_when_runpod_absent():
    from pipeline import macnarr
    jid = job(kind="narrate:mac")
    assert macnarr.claim("mac")["id"] == jid


def test_mac_off_runpod_on_keeps_jobs(qdir):
    from pipeline import macnarr
    (qdir / "mac-narration.json").write_text(json.dumps({"mode": "off"}))
    (qdir / "runpod.json").write_text(json.dumps({"mode": "on"}))
    jid = job(kind="narrate:mac")
    assert macnarr.use_mac()
    macnarr.claim("mac")
    assert rq.get(jid)["status"] == "queued"


def test_requeue_counts_tries():
    jid = job()
    rq.claim_remote("lf-render-1", GCP)
    rq.requeue(jid, "x")
    rq.claim_remote("lf-render-1", GCP)
    rq.requeue(jid, "y", count=False)
    assert rq.get(jid)["meta"]["remote_tries"] == 1 and rq.get(jid)["status"] == "queued"


def test_runpod_spend_and_caps(qdir):
    import runpod_api as rp
    (qdir / "runpod.json").write_text(json.dumps({"image": "x", "daily_cap_usd": 1.0}))
    t = rq.ts(rq.now() - timedelta(hours=2))
    (qdir / "runpod-ledger.jsonl").write_text(json.dumps({"event": "start", "pod": "p1", "at": t, "rate": 0.25}) + "\n")
    assert 0.49 < rp.spend_today() < 0.51 or rq.now().hour < 2
    assert rp.over_cap() == ""
    rp.record("stop", "p1")
    rp.save({"daily_cap_usd": 0.1})
    assert "daily cap" in rp.over_cap() or rq.now().hour < 2
    with pytest.raises(ValueError):
        rp.save({"mode": "maybe"})


def test_merge_gate_file(tmp_path):
    import renderq_remote as r
    from pipeline.gates import GATE_KEYS
    k = sorted(GATE_KEYS)[0]
    local, remote = tmp_path / "state.json", tmp_path / "vm.json"
    local.write_text(json.dumps({k: "server", "done": ["a"], "log": ["1"]}))
    remote.write_text(json.dumps({k: "vm", "done": ["a", "b"], "log": ["1", "2"]}))
    r.merge_gate_file(local, remote)
    out = json.loads(local.read_text())
    assert out[k] == "server" and out["done"] == ["a", "b"] and out["log"] == ["1", "2"]


def test_render_check_catches_black_and_passes_good(tmp_path):
    import render_check as rc
    good, black = tmp_path / "good.mp4", tmp_path / "black.mp4"
    ff = rc.FFMPEG
    subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24", "-f", "lavfi", "-i",
                    "sine=frequency=440", "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    str(good)], check=True)
    subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:size=320x180:rate=24", "-t", "4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(black)], check=True)
    assert rc.check_video(good)["errors"] == []
    assert any("black" in e for e in rc.check_video(black)["errors"])


def test_render_check_sibling_mismatch(tmp_path):
    import render_check as rc
    ff = rc.FFMPEG
    for name, size in (("ch01.mp4", "320x180"), ("ch02.mp4", "640x360")):
        subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=24", "-t", "1",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(tmp_path / name)], check=True)
    assert rc.siblings_match([tmp_path / "ch01.mp4"])


def test_local_watchdog_kills_hung_job_then_fails(monkeypatch):
    import renderq_worker as w
    monkeypatch.setattr(w, "STALL_MIN", {"render:": 0.05})      # 3 s without output = stalled
    monkeypatch.setattr(w, "notify", lambda m: None)
    monkeypatch.setattr(w, "after", lambda j: None)
    monkeypatch.setattr(w, "beat", lambda **k: None)
    jid = rq.submit(channel="_network", kind="render:test", title="hang", argv=["sleep", "600"], level=1, video="test-hang")
    w.run(rq.get(jid))
    j = rq.get(jid)
    assert j["status"] == "queued" and "watchdog" in j["note"]       # first stall: back in the queue
    w.run(rq.get(jid))
    j = rq.get(jid)
    assert j["status"] == "failed" and "watchdog" in j["note"]       # second stall: failed for good


def test_reaper_spares_booting_pod_but_not_idle_one(monkeypatch):
    import runpod_api as rp
    import runpod_reaper as rr
    rp.save({"image": "x/y:z"})
    pods = [{"id": "p1", "name": "lf-rp-1"}]
    monkeypatch.setattr(rp, "live_pods", lambda: pods)
    killed = []
    monkeypatch.setattr(rp, "terminate", lambda pid, why="", **k: killed.append(pid))
    monkeypatch.setattr(rr, "notify", lambda m: None, raising=False)
    old = rq.ts(rq.now() - timedelta(minutes=25))
    rp.save_state(pod="p1", since=old, last_active=old)
    (rq.QDIR / "worker-runpod.json").write_text(json.dumps({"at": rq.ts(), "remote": "runpod", "starting": "p1"}))
    rr.tick()
    assert killed == []                                   # booting 25 min (image pull): kept
    (rq.QDIR / "worker-runpod.json").write_text(json.dumps({"at": rq.ts(), "remote": "runpod"}))
    rr.tick()
    assert killed == ["p1"]                               # idle 25 min, nothing starting or running: deleted


def test_runpod_parts_and_style_filter(monkeypatch):
    import runpod_api as rp
    import renderq_runpod as w
    monkeypatch.setattr(w.RunpodBackend, "__init__", lambda self: None)
    b = w.RunpodBackend()
    rp.save({"image": "ghcr.io/u/lf-render:slim-1", "payload_ver": "1"})
    narr = {"kind": "narrate:mac", "video": "v1"}
    style = {"kind": "style-sample", "video": "style-watercolor"}
    assert b.parts_for(narr) == ["torch-venv", "tts-models", "asr-models"]
    assert "torch-venv" not in b.parts_for(style) and "lemo-runtime" in b.parts_for(style)
    f = b.lemo_filter(style)
    assert "/styles/watercolor/***" in f and f[-2:] == ["--exclude", "/styles/*"]
    assert b.argv(style, ["/root/longform/.venv/bin/python", "tools/style_samples.py", "build", "watercolor"])[0] == "python3"
    assert b.argv(narr, ["/root/longform/.venv/bin/python", "-m", "x"])[0].endswith(".venv/bin/python")
    rp.save({"payload_ver": ""})          # full image: nothing narrowed, nothing rewritten
    assert b.lemo_filter(style) == [] and b.argv(style, ["/root/longform/.venv/bin/python"])[0].endswith("python")


def test_runpod_accepts_only_production_kinds():
    """Income plan: style samples, filler and previews must never claim the paid RunPod worker (tools/renderq_runpod.py)."""
    import sys
    sys.path.insert(0, "tools")
    import renderq_runpod as rr
    be = rr.RunpodBackend.__new__(rr.RunpodBackend)
    for k in ("narrate:mac", "music:gen"):
        assert be.accepts({"kind": k})
    for k in ("style-sample", "render:smoke", "render:still", "job:vertical-style", "filler:short"):
        assert not be.accepts({"kind": k})
    assert rr.RunpodBackend.force_env["PYTHONUTF8"] == "1"
