"""Filler: keep the render server and the GCP worker busy with Shorts/Reels samples whenever real work leaves them idle.

Shubham, 10 Dec 2026: "use the compute of both the server and gcp efficiently and all the time. work on samples of shorts
and reels all the time." Chosen: real candidate Shorts first, vertical style versions next, plain style previews as the
pure-render filler; the VM runs around the clock while the trial credit lasts; Claude-written work is capped.

Runs every 5 min from the ops scheduler (ops.yaml network task `filler`). Each tick:
  1. Writes logs/queue/local-window.json: until when this server may start filler work without delaying a scheduled
     heavy task (ends WINDOW_MARGIN_MIN before the next one). pipeline/renderq.claim() reads it.
  2. Sample Shorts (Claude, local, level 4): per live channel at most SHORTS_PER_DAY a day, MIN_GAP_H apart, one at a
     time, lanes alternating cut / radar (docs/ops/short-sample-prompt.md). Their renders are queued as
     render:short-sample (level 3) and run on the GCP worker.
  3. Vertical style versions (Claude, local, level 4): at most VERTICAL_PER_DAY a day, one at a time, next style that
     has a 16:9 sample but no -vertical folder (docs/ops/vertical-style-prompt.md).
  4. Style previews (pure render, level 4): keeps one style-sample job queued for the VM (style_samples.queue_next).
Nothing here approves, schedules or posts. Real work always runs first (levels 0-3 before 4).

  python tools/filler.py tick [--dry-run]     python tools/filler.py status
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import ops  # noqa: E402
import style_samples  # noqa: E402
from pipeline import channels, renderq as rq  # noqa: E402

SAMPLE_SHORTS_ON = False    # Shubham, 10 Dec 2026 03:00: "stop any rendering of actual shorts and long format; just
                            # render all the samples first". Set True to resume Claude-written sample Shorts.
SHORTS_PER_DAY = 6          # per live channel
MIN_GAP_H = 3               # between sample-Short jobs of one channel
VERTICAL_PER_DAY = 2        # network-wide
WINDOW_MARGIN_MIN = 60      # filler stops starting on the server this long before a scheduled heavy task
CLAUDE = ["claude", "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"]
PROMPT_SHORT = ROOT / "docs" / "ops" / "short-sample-prompt.md"
PROMPT_VERTICAL = ROOT / "docs" / "ops" / "vertical-style-prompt.md"


def _jobs(kind: str) -> list[dict]:
    return [j for j in rq.load()["jobs"] if j["kind"] == kind]


def _today(j: dict) -> bool:
    return (j.get("queued_at") or "")[:10] == f"{rq.now():%Y-%m-%d}"


def local_window() -> datetime:
    """Start of the margin before the next fixed-time heavy task in the next 24 h (or now + 24 h)."""
    start = ops.now()
    end = start + timedelta(hours=24)
    nxt = end
    for p in ops.planned(start, end):
        try:
            if ops.find(p["owner"], p["name"])["spec"].get("heavy"):
                nxt = min(nxt, p["at"])
        except Exception:
            continue
    return (nxt - timedelta(minutes=WINDOW_MARGIN_MIN)).replace(tzinfo=None)


def write_window(dry: bool) -> str:
    until = local_window()
    if not dry:
        rq.QDIR.mkdir(parents=True, exist_ok=True)
        (rq.QDIR / "local-window.json").write_text(json.dumps({"ok_until": rq.ts(until), "written": rq.ts()}))
    return rq.ts(until)


def _submit_claude(channel: str, video: str, kind: str, title: str, prompt: str, dry: bool) -> str:
    if dry:
        return "(dry run)"
    jid = rq.submit(channel=channel, video=video, kind=kind, title=title, level=4,
                    argv=[CLAUDE[0], "-p", prompt, *CLAUDE[1:]], meta={"via": "filler", "quiet": True})
    (rq.QDIR / f"{jid}.task.md").write_text(prompt)
    return jid


def sample_shorts(dry: bool) -> list[str]:
    out = []
    jobs = _jobs("job:short-sample")
    for c in channels.active():
        if c.status != "live":
            continue
        mine = [j for j in jobs if j["channel"] == c.slug]
        if any(j["status"] in rq.ACTIVE for j in mine):
            continue
        today = [j for j in mine if _today(j)]
        if len(today) >= SHORTS_PER_DAY:
            continue
        last = max((rq.parse(j.get("queued_at")) for j in mine), default=None)
        if last and rq.now() - last < timedelta(hours=MIN_GAP_H):
            continue
        lane = "radar" if len(today) % 2 else "cut"
        head = (f"Filler job {rq.ts()}. Channel: {c.name} (slug {c.slug}, code {c.code}, status {c.status}, "
                f"folder {c.dir.relative_to(ROOT)}).")
        body = PROMPT_SHORT.read_text()
        for k, v in {"slug": c.slug, "name": c.name, "code": c.code, "dir": str(c.dir.relative_to(ROOT)), "lane": lane}.items():
            body = body.replace("{{" + k + "}}", v)
        jid = _submit_claude(c.slug, "", "job:short-sample", f"{c.name}: sample Short ({lane})", head + "\n\n" + body, dry)
        out.append(f"sample Short {c.slug} ({lane}): {jid}")
    return out


def vertical_style(dry: bool) -> list[str]:
    jobs = _jobs("job:vertical-style")
    if any(j["status"] in rq.ACTIVE for j in jobs) or len([j for j in jobs if _today(j)]) >= VERTICAL_PER_DAY:
        return []
    tried = {j["video"] for j in jobs}
    for slug, *_ in style_samples.all_styles():
        if style_samples.status(slug).get("state") != "ready":
            continue
        v = f"style-{slug}-vertical"
        if v in tried or (style_samples.OUT / f"{slug}-vertical").exists():
            continue
        body = PROMPT_VERTICAL.read_text().replace("{{style}}", slug)
        jid = _submit_claude("_network", v, "job:vertical-style", f"Vertical style: {slug}",
                             f"Filler job {rq.ts()}.\n\n" + body, dry)
        return [f"vertical style {slug}: {jid}"]
    return []


def style_preview(dry: bool) -> list[str]:
    if any(j["status"] == "queued" and j["kind"] == "style-sample" for j in rq.load()["jobs"]):
        return []   # one waiting is enough: the queue stays readable and real work keeps its place
    if dry:
        return ["style preview: would queue the next one"]
    jid = style_samples.queue_next()
    return [f"style preview: {jid}"] if jid else []


FFMPEG7 = Path("/opt/ffmpeg7/ffmpeg")   # Lemo-Opuscar's mux.sh (97 of 99 demos) needs ffmpeg >= 7; Ubuntu 24.04 has 6.1


def ffmpeg7_ready() -> bool:
    """Style previews and vertical versions need ffmpeg 7 at /opt/ffmpeg7 on this server (the VM gets the same path:
    tools/server/gcp-worker-setup.sh). Until then those two steps stay off, so the VM isn't burnt on doomed builds."""
    return FFMPEG7.exists()


COMPUTE = rq.QDIR / "compute.json"   # {"filler": "on" | "off", "why": ...}: dashboard / tests switch filler work off


def filler_on() -> tuple[bool, str]:
    try:
        c = json.loads(COMPUTE.read_text())
    except (OSError, ValueError):
        return True, ""
    return c.get("filler", "on") == "on", c.get("why", "")


def tick(dry: bool = False) -> list[str]:
    out = [f"local window until {write_window(dry)}"]
    on, why = filler_on()
    if not on:   # the local window is still written: the server worker's idle-time rule needs it
        return out + [f"filler off ({why or 'compute.json'})"]
    steps = ([sample_shorts] if SAMPLE_SHORTS_ON else []) + ([vertical_style, style_preview] if ffmpeg7_ready() else [])
    if not ffmpeg7_ready():
        out.append("style previews + vertical styles off: no ffmpeg 7 at /opt/ffmpeg7")
    for step in steps:
        try:
            out += step(dry)
        except Exception as e:   # one broken step never stops the others
            out.append(f"{step.__name__} failed: {e}")
    return out


def status() -> str:
    jobs = rq.load()["jobs"]
    lines = [f"local window ok: {rq.local_window_ok()}  remote available: {rq.remote_available()}"]
    for kind in ("job:short-sample", "render:short-sample", "job:vertical-style", "style-sample"):
        js = [j for j in jobs if j["kind"] == kind]
        lines.append(f"{kind:22} today {len([j for j in js if _today(j)]):3}  active {len([j for j in js if j['status'] in rq.ACTIVE]):3}"
                     f"  ok {len([j for j in js if j['status'] == 'ok']):3}  failed {len([j for j in js if j['status'] == 'failed']):3}")
    return "\n".join(lines)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["tick"]:
        print("\n".join(tick(dry="--dry-run" in a)))
    elif a[:1] == ["status"]:
        print(status())
    else:
        sys.exit(__doc__)
