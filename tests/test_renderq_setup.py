"""Remote worker setup: cancel and stalled transfers (12 Dec 2026, q-1212-024633-9c6f sat 5.5 h in a code-push rsync).
No network: rsync is a fake script on PATH, the backend is a stub, the queue lives in tmp_path.
Run:  systemd-run --scope -q -p MemoryMax=3G .venv/bin/python -m pytest -q tests/test_renderq_setup.py"""
from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import renderq as rq  # noqa: E402
import renderq_remote as base  # noqa: E402


class FakeBE:
    name, kind, caps, force_env, idle_min = "fake", "fake", {"cpu"}, {}, 15
    env: dict = {}

    def __init__(self):
        self.done, self.idled = [], 0

    def ssh_base(self):
        return ["ssh", "-p", "1", "root@10.0.0.1"]

    def ensure_up(self):
        base.check_setup("fake ensure_up")

    def alive(self):
        return False

    def uses_image(self):
        return True

    def job_done(self, job):
        self.done.append(job)

    def idle(self):
        self.idled += 1


@pytest.fixture
def env(tmp_path, monkeypatch):
    q = tmp_path / "queue"
    monkeypatch.setattr(rq, "QDIR", q)
    monkeypatch.setattr(rq, "QFILE", q / "queue.json")
    monkeypatch.setattr(rq, "LOCK", q / ".lock")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fake = bindir / "rsync"
    fake.write_text("#!/bin/sh\nsleep 60\n")           # a stalled transfer
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}:/usr/bin:/bin")
    monkeypatch.delenv("RENDERQ_SETUP_MAX_MIN", raising=False)
    be = FakeBE()
    monkeypatch.setattr(base, "BE", be)
    monkeypatch.setattr(base, "POLL_S", 0.1)
    monkeypatch.setattr(base, "DOWN_UNTIL", 0.0)
    monkeypatch.setattr(base, "ROOT", tmp_path)
    monkeypatch.setattr(base, "disk_guard", lambda j: None)
    monkeypatch.setattr(base, "mark_down", lambda why, minutes=None: downs.append(why))
    monkeypatch.setattr(base, "after", lambda job: afters.append(job))
    downs.clear()
    afters.clear()
    yield be
    base.setup_end()


downs: list = []
afters: list = []


def submit(**kw):
    return rq.submit(channel="c", kind="render:x", title="t", argv=["true"], level=1, dedupe=False, **kw)


def claim(jid):
    j = rq.claim_remote("fake", {"cpu"})
    assert j and j["id"] == jid
    return j


def cancel_later(jid, delay=0.4):
    threading.Timer(delay, lambda: rq.cancel(jid)).start()


# --- queue ---------------------------------------------------------------------------------------------------------
def test_requeue_of_cancel_requested_job_ends_cancelled(env):
    jid = submit()
    claim(jid)
    rq.cancel(jid)
    assert rq.get(jid)["cancel_requested"]
    r = rq.requeue(jid, "worker restarted", count=False)
    assert r["status"] == "cancelled" and r["ended"]
    assert rq.claim_remote("fake", {"cpu"}) is None


def test_claim_never_takes_queued_job_with_cancel_requested(env):
    jid = submit()
    # state a crash could leave: queued again but still flagged
    rq.update(jid, cancel_requested=rq.ts())
    assert rq.claim_remote("fake", {"cpu"}) is None
    assert rq.get(jid)["status"] == "cancelled"
    jid2 = submit()
    rq.update(jid2, cancel_requested=rq.ts())
    assert rq.claim() is None and rq.get(jid2)["status"] == "cancelled"


def test_claim_job_with_accepts_skips_cancelled(env):
    env.accepts = lambda j: True
    jid = submit()
    rq.update(jid, cancel_requested=rq.ts())
    assert base.claim_job() is None
    assert rq.get(jid)["status"] == "cancelled"


def test_recover_cancels_instead_of_requeue(env, monkeypatch):
    jid = submit()
    claim(jid)
    rq.cancel(jid)
    base.recover()
    j = rq.get(jid)
    assert j["status"] == "cancelled"
    assert rq.claim_remote("fake", {"cpu"}) is None


def test_recover_still_requeues_normal_job(env):
    jid = submit()
    claim(jid)
    base.recover()
    assert rq.get(jid)["status"] == "queued"


def test_requeue_or_fail_cancelled(env):
    jid = submit()
    j = claim(jid)
    rq.cancel(jid)
    base.requeue_or_fail(j, "machine lost")
    assert rq.get(jid)["status"] == "cancelled"
    assert env.done and afters


# --- transfers -----------------------------------------------------------------------------------------------------
def test_rsync_killed_when_cancelled(env):
    jid = submit()
    claim(jid)
    base.setup_begin({"id": jid})
    cancel_later(jid)
    t0 = time.time()
    with pytest.raises(base.SetupCancelled):
        base.rsync("/a/", "root@h:/b/")
    assert time.time() - t0 < 10


def test_rsync_stops_at_setup_cap(env, monkeypatch):
    jid = submit()
    claim(jid)
    monkeypatch.setenv("RENDERQ_SETUP_MAX_MIN", "0.02")      # 1.2 s
    base.setup_begin({"id": jid})
    t0 = time.time()
    with pytest.raises(base.SetupTimeout):
        base.rsync("/a/", "root@h:/b/")
    assert time.time() - t0 < 10


def test_rsync_outside_setup_has_no_cancel_check(env):
    jid = submit()
    claim(jid)
    rq.cancel(jid)
    with pytest.raises(subprocess.TimeoutExpired):
        base.run_polled(["sleep", "5"], 0.3)


def test_rsync_has_io_timeout(env, monkeypatch):
    seen = []
    monkeypatch.setattr(base, "run_polled", lambda cmd, timeout, what="": seen.append(cmd) or subprocess.CompletedProcess(cmd, 0, "", ""))
    assert base.rsync("/a/", "root@h:/b/") == 0
    assert any(a.startswith("--timeout=") for a in seen[0])


# --- the job loop --------------------------------------------------------------------------------------------------
def test_run_cancel_during_push_ends_cancelled(env):
    jid = submit()
    j = claim(jid)
    cancel_later(jid)
    t0 = time.time()
    base._run(j)
    assert time.time() - t0 < 15
    got = rq.get(jid)
    assert got["status"] == "cancelled"
    assert env.done and afters
    assert not downs                         # not a machine fault


def test_run_cancel_before_setup(env):
    jid = submit()
    j = claim(jid)
    rq.cancel(jid)
    base._run(j)
    assert rq.get(jid)["status"] == "cancelled"


def test_run_setup_cap_requeues_with_note(env, monkeypatch):
    monkeypatch.setenv("RENDERQ_SETUP_MAX_MIN", "0.02")
    jid = submit()
    j = claim(jid)
    base._run(j)
    got = rq.get(jid)
    assert got["status"] == "queued"
    assert "setup took longer" in got["note"]
    assert got["meta"]["setup_timeouts"] == 1
    assert downs


def test_run_setup_cap_fails_after_three(env, monkeypatch):
    monkeypatch.setenv("RENDERQ_SETUP_MAX_MIN", "0.02")
    jid = submit(meta={"setup_timeouts": base.SETUP_TIMEOUT_MAX - 1})
    j = claim(jid)
    base._run(j)
    got = rq.get(jid)
    assert got["status"] == "failed"
    assert "stalled" in (got.get("note") or "")
    assert env.done and afters


def test_main_idles_machine_while_marked_down(env, monkeypatch):
    class Stop(Exception):
        pass

    def stop(_s):
        raise Stop
    env.idle_min = -1
    env.can_claim = lambda: True
    monkeypatch.setattr(base, "DOWN_UNTIL", time.time() + 600)
    monkeypatch.setattr(base.time, "sleep", stop)
    monkeypatch.setattr(base, "log", lambda m: None)
    monkeypatch.setattr(base, "_beat", lambda **kw: None)
    with pytest.raises(Stop):
        base.main(env)
    assert env.idled == 1
