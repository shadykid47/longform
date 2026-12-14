#!/usr/bin/env python3
"""Multi-channel scheduler for the render server. One cron line runs `tick` every 5 minutes; every schedule lives in
channels/<slug>/channel.yaml (ops.tasks) and ops.yaml (network tasks). Adding a channel never touches cron.

  python tools/ops.py tick [--dry-run]     start every due task (cron, every 5 min)
  python tools/ops.py list                 tasks with last run, result and next run
  python tools/ops.py run <slug|_network> <task>    start one task now, detached (ignores its schedule)
  python tools/ops.py exec <slug|_network> <task>   run one task in the foreground (what tick starts)
  python tools/ops.py digest               morning Telegram digest for all channels (network task)
  python tools/ops.py cleanup              disk report; deletes nothing (network task)
  python tools/ops.py events [N] [--failed]   what happened, every channel (logs/events.jsonl, pipeline/events.py)

Task keys: at "HH:MM" or every "15m"; days [mon..sun]; prompt <md> (runs `claude -p`) or cmd "<shell>" ({slug},
{code} substituted; a leading `python` means the repo venv); heavy (take the shared render lock); lock_wait_h;
max_late_h; requires: published (skip until the channel has a long video on YouTube); statuses; enabled.
Nothing here uploads, posts or approves: the prompts forbid it and uploads stay gated by state.approved in code.
State: logs/ops/state.json. Logs: logs/ops/<slug>/<task>-YYYY-MM-DD.log.
"""
from __future__ import annotations

import fcntl
import json
import os
import shlex
import shutil
import subprocess
import sys
import time as _time
from datetime import datetime, timedelta, time
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import channels, events  # noqa: E402

CFG = yaml.safe_load((ROOT / "ops.yaml").read_text())
TZ = ZoneInfo(CFG.get("timezone", "Asia/Kolkata"))
DEF = CFG.get("defaults", {})
LOGS = ROOT / "logs" / "ops"
STATE = LOGS / "state.json"
VENV_PY = ROOT / ".venv" / "bin" / "python"
PY = str(VENV_PY if VENV_PY.exists() else sys.executable)
NET = "_network"
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
CLAUDE_TOOLS = "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"
ENV = {"PATH": "/root/.local/bin:/usr/local/bin:/usr/bin:/bin", "VENC": "libx264"}


def now() -> datetime:
    return datetime.now(TZ)


# --- tasks ------------------------------------------------------------------------------
def tasks() -> list[dict]:
    """Every configured task: {owner, name, spec, channel|None}. Channels that are upcoming/paused contribute nothing."""
    out = [{"owner": NET, "name": n, "spec": {**DEF, **s}, "channel": None} for n, s in (CFG.get("network") or {}).items()]
    shared = CFG.get("channel_tasks") or {}      # tasks every channel gets; a channel's own task of the same name wins
    for c in channels.load_all():
        own = c.tasks
        if not own:                                # a channel with no tasks of its own is not running yet
            continue
        for n, s in {**shared, **own}.items():
            out.append({"owner": c.slug, "name": n, "spec": {**DEF, **s}, "channel": c})
    return out


def find(owner: str, name: str) -> dict:
    for t in tasks():
        if t["owner"] == owner and t["name"] == name:
            return t
    sys.exit(f"no task {owner}/{name}; see `tools/ops.py list`")


def skip_reason(t: dict) -> str:
    s, c = t["spec"], t["channel"]
    if s.get("enabled") is False:
        return "disabled"
    if c is not None:
        if c.status not in s.get("statuses", ["live", "gated"]):
            return f"channel {c.status}"
        if s.get("requires") == "published" and not c.published_count():
            return "nothing published yet"
    return ""


def last_slot(spec: dict, at: datetime) -> datetime | None:
    """The most recent scheduled time <= at."""
    if "every" in spec:
        mins = int(str(spec["every"]).rstrip("m"))
        mid = at.replace(hour=0, minute=0, second=0, microsecond=0)
        return mid + timedelta(minutes=((at - mid).seconds // 60) // mins * mins)
    if "at" not in spec:
        return None
    hh, mm = map(int, str(spec["at"]).split(":"))
    days = [DAYS.index(d[:3].lower()) for d in spec.get("days", DAYS)]
    for back in range(8):
        d = (at - timedelta(days=back)).date()
        slot = datetime.combine(d, time(hh, mm), TZ)
        if slot <= at and d.weekday() in days:
            return slot
    return None


def next_slot(spec: dict, at: datetime) -> datetime | None:
    if "every" in spec:
        return last_slot(spec, at) + timedelta(minutes=int(str(spec["every"]).rstrip("m")))
    if "at" not in spec:
        return None
    for ahead in range(1, 8 * 24 * 12):  # 5-min steps: fine for a listing
        cand = at + timedelta(minutes=5 * ahead)
        s = last_slot(spec, cand)
        if s and s > at:
            return s
    return None


def planned(start: datetime, end: datetime) -> list[dict]:
    """Fixed-time task runs inside [start, end), for tools/schedule.py. Interval tasks are left out."""
    out = []
    for t in tasks():
        if skip_reason(t) or "at" not in t["spec"]:
            continue
        cur = start
        while True:
            s = next_slot(t["spec"], cur - timedelta(seconds=1))
            if not s or s >= end:
                break
            out.append({"at": s, "owner": t["owner"], "name": t["name"]})
            cur = s + timedelta(minutes=1)
    return out


# --- state ------------------------------------------------------------------------------
def load_state() -> dict:
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {}


def update_state(key: str, **kv):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / ".state.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        st = load_state()
        st.setdefault(key, {}).update(kv)
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=2))
        tmp.replace(STATE)


def log_path(owner: str, name: str) -> Path:
    p = LOGS / owner / f"{name}-{now():%Y-%m-%d}.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


# --- tick / run -------------------------------------------------------------------------
def spawn(owner: str, name: str):
    with open(log_path(owner, name), "a") as f:
        subprocess.Popen([PY, str(Path(__file__).resolve()), "exec", owner, name], cwd=ROOT, stdout=f, stderr=f,
                         stdin=subprocess.DEVNULL, start_new_session=True, env={**os.environ, **ENV})


def tick(dry: bool = False):
    t0, st = now(), load_state()
    for t in tasks():
        key = f"{t['owner']}/{t['name']}"
        slot = last_slot(t["spec"], t0)
        if slot is None:
            continue
        prev = st.get(key, {}).get("slot")
        if prev and datetime.fromisoformat(prev) >= slot:
            continue
        if not prev and "every" not in t["spec"] and t0 - slot > timedelta(minutes=10):
            # first time this task is seen (new channel/task): start from the next slot, don't fire a stale one
            dry or update_state(key, slot=slot.isoformat(), note="first seen; waits for next slot")
            continue
        why = skip_reason(t)
        if not why and "at" in t["spec"] and t0 - slot > timedelta(hours=float(t["spec"]["max_late_h"])):
            why = f"missed by more than {t['spec']['max_late_h']} h"
        if dry:
            print(f"{key:32s} {'skip: ' + why if why else 'START'}  (slot {slot:%a %H:%M})")
            continue
        # skipped=None on a run that starts: a stale "skipped" from an earlier day no longer shows on the dashboard
        update_state(key, slot=slot.isoformat(), note="", skipped=why or None, **({"skipped_at": t0.isoformat()} if why else {}))
        if why.startswith("missed"):
            c = t["channel"]
            events.emit("task", "skipped", channel=c.slug if c else "", ref=key, why=why,
                        title=f"{c.name if c else 'Network'}: {t['name']}")
        if not why:
            spawn(t["owner"], t["name"])


def render_prompt(t: dict) -> str:
    c, s = t["channel"], t["spec"]
    body = (ROOT / s["prompt"]).read_text()
    head = f"Scheduled task {t['owner']}/{t['name']}, {now():%a %d %b %Y %H:%M %Z}."
    if c:
        head += f" Channel: {c.name} (slug {c.slug}, code {c.code}, status {c.status}, folder channels/{c.dir.relative_to(ROOT / 'channels')})."
    for k, v in {"slug": c.slug if c else "", "name": c.name if c else "", "code": c.code if c else "",
                 "status": c.status if c else "", "dir": str(c.dir.relative_to(ROOT)) if c else ""}.items():
        body = body.replace("{{" + k + "}}", v)
    return head + "\n\n" + body


def command(t: dict) -> list[str]:
    s, c = t["spec"], t["channel"]
    if "prompt" in s:
        return ["claude", "-p", render_prompt(t), "--permission-mode", "acceptEdits", "--allowedTools", CLAUDE_TOOLS]
    cmd = s["cmd"].replace("{slug}", c.slug if c else "").replace("{code}", c.code if c else "")
    argv = shlex.split(cmd)
    if argv[0] in ("python", "python3"):
        argv[0] = PY
    return argv


def _lock(path: Path | str, wait_s: float):
    f = open(path, "w")
    deadline = _time.time() + wait_s
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except BlockingIOError:
            if _time.time() >= deadline:
                f.close()
                return None
            _time.sleep(min(30, max(1, deadline - _time.time())))


def execute(owner: str, name: str) -> int:
    t = find(owner, name)
    key, s = f"{owner}/{name}", t["spec"]
    quiet = "every" in s  # interval tasks log only their own output
    quiet or print(f"=== {now():%c} {key} start", flush=True)
    (LOGS / "locks").mkdir(parents=True, exist_ok=True)
    mine = _lock(LOGS / "locks" / f"{owner}.{name}.lock", 0)
    if not mine:
        print(f"=== {now():%c} {key}: previous run still going; skipped", flush=True)
        return 0
    if s.get("heavy") and not os.environ.get("RENDERQ_JOB"):
        # Heavy work goes through the render queue (pipeline/renderq.py, run by tools/renderq_worker.py): one job at a
        # time across all channels, visible and cancellable on the dashboard. The worker writes rc back to the state.
        from pipeline import renderq
        c = t["channel"]
        lvl = s.get("level", {"daily": 1, "shorts-batch": 2}.get(name, 3 if "radar" in name else 1))
        jid = renderq.submit(channel=c.slug if c else "_network", kind=f"task:{name}", level=lvl,
                             title=f"{c.name if c else 'Network'}: {name}", wait_h=float(s["lock_wait_h"]),
                             argv=[PY, str(ROOT / "tools/ops.py"), "exec", owner, name], env={"RENDERQ_JOB": "1"},
                             meta={"ops_key": key, "via": "ops", "quiet": True})
        update_state(key, queued=jid, queued_at=now().isoformat())
        print(f"=== {now():%c} {key}: queued as {jid}", flush=True)
        return 0
    held = None
    queued_job = bool(os.environ.get("RENDERQ_JOB"))      # the queue already records start/end of its own jobs
    prev_rc = load_state().get(key, {}).get("rc")
    c = t["channel"]
    ev = dict(channel=c.slug if c else "", ref=key, title=f"{c.name if c else 'Network'}: {name}")
    update_state(key, started=now().isoformat(), pid=os.getpid())
    quiet or queued_job or events.emit("task", "started", **ev)
    # a hung command would hold this task's lock for ever and every later slot would be skipped silently
    limit_s = float(s.get("timeout_h", 12 if s.get("heavy") or "prompt" in s else 2)) * 3600
    why = ""
    try:
        rc = subprocess.run(command(t), cwd=ROOT, env={**os.environ, **ENV}, timeout=limit_s).returncode
    except subprocess.TimeoutExpired:
        rc, why = -9, f"killed: ran past {limit_s / 3600:g} h"
        print(f"=== {now():%c} {key}: {why}", flush=True)
    except OSError as e:
        rc, why = 127, f"could not start: {e}"
        print(f"=== {now():%c} {key}: {why}", flush=True)
    update_state(key, rc=rc, ended=now().isoformat())
    if not queued_job:
        if rc and (not quiet or not prev_rc):     # an interval task that keeps failing is reported once, not every 5 min
            events.emit("task", "failed", why=why or f"exit code {rc}; see logs/ops/{owner}/{name}-{now():%Y-%m-%d}.log",
                        rc=rc, **ev)
            if quiet or why:
                try:
                    notify(f"❌ {ev['title']}: failed ({why or f'exit {rc}'})\nhttps://dash.216-48-183-238.sslip.io")
                except Exception:
                    pass
        elif not rc and (not quiet or prev_rc):
            events.emit("task", "ok", why="working again" if quiet else "", **ev)
    quiet or print(f"=== {now():%c} {key} end ({rc})", flush=True)
    return rc


def listing():
    t0, st = now(), load_state()
    print(f"{'task':30s} {'schedule':16s} {'last run':18s} {'rc':>3s}  next / note")
    for t in tasks():
        key, s = f"{t['owner']}/{t['name']}", t["spec"]
        sched = f"every {s['every']}" if "every" in s else f"{s.get('at', '?')} {','.join(s['days']) if 'days' in s else 'daily'}"
        e = st.get(key, {})
        last = datetime.fromisoformat(e["started"]).strftime("%a %d %H:%M") if e.get("started") else "-"
        why = skip_reason(t)
        nxt = next_slot(s, t0)
        print(f"{key:30s} {sched:16s} {last:18s} {str(e.get('rc', '-')):>3s}  "
              + (f"off: {why}" if why else (f"{nxt:%a %d %H:%M}" if nxt else "-")))
    for c in channels.load_all():
        if not c.tasks:
            print(f"{c.slug + '/*':30s} {'-':16s} {'-':18s} {'-':>3s}  off: channel {c.status}")


# --- network tasks ----------------------------------------------------------------------
def notify(msg: str):
    env = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    tok, chat = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not (tok and chat):
        print("Telegram not configured; digest only printed")
        return
    import requests
    base = env.get("TELEGRAM_API_BASE", "").rstrip("/") or "https://api.telegram.org"
    for i in range(0, len(msg), 3900):
        requests.post(f"{base}/bot{tok}/sendMessage", json={"chat_id": chat, "text": msg[i:i + 3900]}, timeout=30)


def digest(send: bool = True) -> str:
    """What happens today and tomorrow, and what waits on Shubham, per channel."""
    sys.path.insert(0, str(ROOT / "tools"))
    import schedule
    from pipeline import gates
    t0 = now()
    start = t0.replace(hour=0, minute=0, second=0, microsecond=0)
    events, _ = schedule.upcoming(start, start + timedelta(days=2), cron=False)
    lines = [f"☀️ Daily digest · {t0:%a %d %b}"]
    for c in channels.active():
        lines.append(f"\n{c.emoji} {c.name} ({c.status}, {c.published_count()} published long)")
        if c.status == "live":
            try:
                sys.path.insert(0, str(ROOT / "tools" / "research"))
                import metrics
                lines.append("  " + metrics.sprint(c.slug))
            except Exception as e:
                lines.append(f"  sprint line unavailable: {e}")
        mine = [e for e in events if e["ch"] == schedule.CHANNELS.get(c.slug)]
        for e in mine:
            when = e["at"].strftime("%a %H:%M") if e["timed"] else e["at"].strftime("%a")
            lines.append(f"  {when} {schedule.ICON.get(e['kind'], '•')} {e['text']}" + (f" · {e['status']}" if e["status"] else ""))
        if not mine:
            lines.append("  nothing scheduled today or tomorrow")
        waiting = []
        if c.code in gates.CHANNELS:
            for vid in gates.videos(c.code):
                g = gates.next_gate(c.code, vid)
                if g and not gates.paused(c.code, vid) and gates.status(c.code, vid, g) == "pending":
                    waiting.append(f"{vid}: {g} gate")
        waiting += [f"{e['text']} (not approved)" for e in mine if "not approved" in e["status"]]
        if waiting:
            lines.append("  Waiting on you:")
            lines += [f"   {i}. {w}" for i, w in enumerate(waiting, 1)]
    st = load_state()
    failed = [k for k, v in st.items() if v.get("rc") not in (None, 0) and v.get("ended", "") >= (t0 - timedelta(days=1)).isoformat()]
    free = shutil.disk_usage(ROOT).free / 1e9
    lines.append("\n📊 Dashboard: https://dash.216-48-183-238.sslip.io")
    lines.append(f"⚙️ Server: {free:.0f} GB free" + (f" · failed in last 24 h: {', '.join(failed)}" if failed else " · all runs OK"))
    lines.append(compute_line())
    try:
        import runpod_runway
        lines.append(runpod_runway.digest_line(dry=not send))
    except Exception as e:
        lines.append(f"RunPod runway unavailable: {e}")
    msg = "\n".join(lines)
    print(msg)
    if send:
        notify(msg)
    return msg


def compute_line() -> str:
    """Digest line for the remote workers: GCP VM busy hours and RunPod spend vs its caps (last 24 h)."""
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import render_metrics as rm
        import runpod_api as rp
        busy: dict = {}
        jobs = rm.load(days=1)
        for m in jobs:
            busy[m["machine"]] = busy.get(m["machine"], 0) + (m.get("run_s") or 0)
        s = rp.settings()
        bad = sum(1 for m in jobs if m.get("status") == "failed")
        parts = [f"{k} {v / 3600:.1f} h" for k, v in sorted(busy.items())]
        pods = rp.state().get("pod")
        return (f"🖥️ Compute 24 h: {', '.join(parts) or 'idle'} · {len(jobs)} jobs, {bad} failed · RunPod "
                f"${rp.spend_today():.2f} today, ${rp.spend_month():.2f} of ${float(s['monthly_cap_usd']):.0f} this month"
                + (f" · pod {pods} running" if pods else ""))
    except Exception as e:
        return f"🖥️ Compute: unavailable ({e})"


def cleanup(threshold_gb: float = 25) -> str:
    """Disk report. Lists bulky intermediates of videos already on YouTube; deletes nothing."""
    lines = [f"🧹 Disk report · {now():%a %d %b}"]
    free = shutil.disk_usage(ROOT).free / 1e9
    lines.append(f"Free: {free:.0f} GB (alert below {threshold_gb:.0f} GB)")

    def size(p: Path) -> float:
        r = subprocess.run(["du", "-sb", str(p)], capture_output=True, text=True)
        return int(r.stdout.split()[0]) / 1e9 if r.stdout else 0

    for c in channels.active():
        if not c.videos_dir.exists():
            continue
        lines.append(f"{c.emoji} {c.name}: {size(c.videos_dir):.1f} GB in videos/")
        for d in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()):
            try:
                published = json.loads((d / "state.json").read_text()).get("youtube_id")
            except (OSError, ValueError):
                published = None
            if published:
                bulky = [(sub, size(d / sub)) for sub in ("clips", "chapters", "audio", "frames") if (d / sub).exists()]
                bulky = [(n, g) for n, g in bulky if g > 0.5]
                if bulky:
                    lines.append(f"  {d.name} (on YouTube): prune candidates " + ", ".join(f"{n}/ {g:.1f} GB" for n, g in bulky))
    try:
        import archive
        stages: dict[str, int] = {}
        for f in ROOT.glob("channels/*/videos/*/ARCHIVED.json"):
            st = json.loads(f.read_text()).get("stage", "full")
            stages[st] = stages.get(st, 0) + 1
        about = archive.rclone("about", archive.REMOTE.split(":", 1)[0] + ":", check=False).stdout.split("\n")
        used = next((l.split(":", 1)[1].strip() for l in about if l.startswith("Used")), "?")
        lines.append(f"Drive: {used} used, archived videos: " + (", ".join(f"{k} {v}" for k, v in sorted(stages.items())) or "none"))
    except Exception as e:
        lines.append(f"Drive: unavailable ({e})")
    logs = ROOT / "logs"
    old = [p for p in logs.rglob("*.log") if _time.time() - p.stat().st_mtime > 30 * 86400]
    if old:
        lines.append(f"Logs older than 30 days: {len(old)} files")
    msg = "\n".join(lines)
    print(msg)
    if free < threshold_gb:
        notify(msg + "\n\nNothing was deleted. Reply with what to prune.")
    return msg


def main(a: list[str]):
    if not a or a[0] == "list":
        listing()
    elif a[0] == "tick":
        tick(dry="--dry-run" in a)
    elif a[0] == "run" and len(a) == 3:
        find(a[1], a[2])
        spawn(a[1], a[2])
        print(f"started {a[1]}/{a[2]}; log {log_path(a[1], a[2]).relative_to(ROOT)}")
    elif a[0] == "exec" and len(a) == 3:
        sys.exit(execute(a[1], a[2]))
    elif a[0] == "digest":
        digest(send="--print" not in a)
    elif a[0] == "cleanup":
        cleanup()
    elif a[0] == "events":      # what happened, all channels: python tools/ops.py events [N] [--failed]
        subprocess.run([PY, "-m", "pipeline.events", *a[1:]], cwd=ROOT)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
