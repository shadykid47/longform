#!/usr/bin/env python3
"""Action API for the ops dashboard (https://dash.216-48-183-238.sslip.io). Caddy does auth (basic auth over HTTPS)
and forwards /api/* here; this listens only on the postiz docker network gateway (172.18.0.1), so nothing else can reach it.

  GET  /api/data                 fresh dashboard data (tools/dashboard/build.py collect())
  GET  /api/file?path=<p>        a text file under channels/ (.md .txt .json .srt), for previews
  GET  /api/font?slug=&name=     a renderer font file (Channels page design previews)
  GET  /api/voice?slug=&voice=   a voice sample mp3 (tools/voice_samples.py; voice=chatterbox: the Mac's Chatterbox read), for the Design tab's Play buttons
  GET  /api/joblog?id=<job>      the last 400 lines of a render-queue job's log (secrets from .env masked)
  GET  /api/music?id=<track>     a music track's audio (only files listed in assets/music/catalog.json; Range supported), for the Music page
  GET  /api/tasks                every scheduled task (channel.yaml ops.tasks, ops.yaml network): time, what it runs, on/off, note, last run
  POST /api/action               {"act": {...}, "action": "approve"|"changes"|"pick", "note": "...", "option": n}
       act = {"type":"gate","code","video","gate"} | {"type":"short","code","video","index"} | {"type":"post","slug","post_id"}
           | {"type":"video","code","video"} with action pause | resume | go | note (Channels page)
           | {"type":"job","id"} with action cancel | front | hold | release | retry (render queue)
           | {"type":"style","slug"} with action reject (Styles page samples)
           | {"type":"music"} with action music_status ({"id","status":"approved"|"rejected"}) | music_tag ({"id","moods","tags",
             "description","credit"}) | music_index (queue `tools/music.py index`)
             | music_generate ({"channel"}: ACE-Step takes for the channel's gaps, pipeline/musicgen.py)  (Music page, pipeline/music.py)
       Reject (gate, video, Short, post, style): the item is removed and its files deleted for good, with a one-line
       record in channels/<slug>/rejected.jsonl (pipeline/rejects.py). Refused for anything already published.
           | {"type":"design","slug"} with action save ({"design": {...}}, pipeline/design.py) | undo
           | {"type":"task","owner","name"} with action task_on | task_off (Queue page, Scheduled tasks: adds/removes `enabled: false`
             on that task's line in channel.yaml / ops.yaml, pipeline/taskswitch.py)
           | {"type":"mac"} with action save ({"mac": {"mode": "always"|"window"|"off", "start", "end"}}, pipeline/macnarr.py)
  POST /api/upload?slug=<s>&kind=brand|font&name=<file>   raw file body: replace or add a brand image / renderer font

Every action is Shubham's own decision made on the page, recorded exactly as the Telegram buttons record it
(pipeline/gates.py approve / request_changes / pick_topic, the Shorts manifest, the social queue), tagged
`via: dashboard`, appended to logs/dashboard/actions.log, and echoed to Telegram as a short text. POSTs need the
`X-Dash: 1` header and a same-origin Origin, so another site can't submit them.

  python tools/dashboard/server.py [--host 172.18.0.1] [--port 8095]      (systemd: tools/server/dashboard-api.service)
"""
from __future__ import annotations

import argparse
import fcntl
import json
import re
import threading
import sys
import traceback
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

CHANNELS = ROOT / "channels"
TEXT_EXT = {".md", ".txt", ".json", ".srt", ".yaml"}
ORIGIN = "https://dash.216-48-183-238.sslip.io"
LOG = ROOT / "logs" / "dashboard" / "actions.log"
MAX_BODY = 64 * 1024


class Refused(Exception):
    pass


def now() -> str:
    return f"{datetime.now():%Y-%m-%d %H:%M}"


VID_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")   # a video folder name: never ".", "..", a path or a hidden folder


def record(body: dict, msg: str):
    """Every accepted dashboard action goes into the shared history (logs/events.jsonl)."""
    try:
        from pipeline import events, gates
        act = body.get("act") or {}
        if act.get("type") == "task":      # tasks_action() already wrote its own event
            return
        slug = act.get("channel") or gates.SLUGS.get(act.get("code"), "")
        events.emit("action", str(body.get("action") or act.get("type") or "action"), channel=slug or "",
                    video=str(act.get("video") or ""), ref=str(act.get("id") or ""), title=str(msg)[:300], level="info")
    except Exception:
        traceback.print_exc()


def audit(msg: str):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def tell(msg: str):
    try:
        import ops
        ops.notify(f"🖥 Dashboard: {msg}")
    except Exception:
        traceback.print_exc()


def rebuild():
    try:
        import build
        build.main([])
    except Exception:
        traceback.print_exc()


def add_note(vdir: Path, what: str, text: str):
    with open(vdir / "review-notes.md", "a") as f:
        f.write(f"\n## {now()}: {what} (from the dashboard)\n\n{text.strip()}\n")


# --- actions -----------------------------------------------------------------------------
def save_decision(ch: str, vid: str, dec) -> str:
    """Direction gate: the owner's picks (which hook, which title + thumbnail) and scores, kept in
    direction/decision.json for the draft job and the retro. Returns a short text for the message."""
    from pipeline import gates
    o = gates.vdir(ch, vid) / "direction"
    brief = {}
    try:
        brief = json.loads((o / "brief.json").read_text())
    except (OSError, ValueError):
        pass
    if not isinstance(dec, dict):
        dec = {}
    out, said = {"at": now(), "via": "dashboard"}, []
    for key, name in (("hook", "hooks"), ("title", "titles")):
        opts = brief.get(name) or []
        if not opts:
            continue
        try:
            i = int(dec.get(key))
        except (TypeError, ValueError):
            raise Refused(f"pick a {key} first")
        if not 0 <= i < len(opts):
            raise Refused(f"pick a {key} first")
        out[key] = i
        out[key + "_text"] = str(opts[i].get("title") or opts[i].get("line") or opts[i].get("name") or "")[:300]
        said.append(f"{key} {i + 1}")
    sc = dec.get("scores")
    if isinstance(sc, dict):
        out["scores"] = {str(k)[:40]: int(v) for k, v in list(sc.items())[:20] if str(v).isdigit() and 1 <= int(v) <= 5}
    tmp = o / "decision.json.tmp"
    tmp.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    tmp.replace(o / "decision.json")
    return ", ".join(said)


def gate_action(act: dict, action: str, note: str, option, decision=None) -> str:
    from pipeline import gates
    ch, vid, gate = act.get("code"), act.get("video"), act.get("gate")
    if ch not in gates.CHANNELS or gate not in gates.GATES or not vid or not VID_RE.fullmatch(vid) or not gates.vdir(ch, vid).is_dir():
        raise Refused("unknown video or gate")
    cur = gates.status(ch, vid, gate)
    if action == "approve":
        if gate == "topic":
            raise Refused("pick one of the topic options instead")
        if cur == "approved":
            return f"{vid}: {gate} was already approved"
        if cur not in ("pending", "changes"):
            raise Refused(f"the {gate} gate isn't open for review (next: {gates.next_gate(ch, vid)})")
        picked = save_decision(ch, vid, decision) if gate == "direction" else ""
        if gate == "direction" and note:
            add_note(gates.vdir(ch, vid), "direction gate (approved with notes)", note)
        gates.approve(ch, vid, gate, via="dashboard")
        msg = f"{vid}: {gate} approved" + (" for upload" if gate == "final" else "") + (f" ({picked})" if picked else "")
        if act.get("start_next") and gate != "final" and not gates.paused(ch, vid):
            import actions
            msg += "; " + actions.job_next(ch, vid, gate)
        return msg
    if action == "pick":
        if gate != "topic" or cur == "approved":
            raise Refused("no topic to pick")
        n = int(option)
        choice = gates.pick_topic(ch, vid, n, via="dashboard")
        return f"{vid}: topic set to “{choice.get('title')}”"
    if action == "reject":
        return reject_video(ch, vid, note, at=gate)
    if action == "changes":
        import actions
        add_note(gates.vdir(ch, vid), f"{gate} gate", note)
        actions.log_changes(ch, vid, f"{gate} gate", note)
        if gate != "topic" or cur != "approved":
            gates.request_changes(ch, vid, gate, via="dashboard")
        msg = f"{vid}: changes requested on the {gate} ({len(note)} chars saved to review-notes.md)"
        if gate == "topic" and cur != "approved":
            msg += "; " + actions.more_topics(ch, vid)
        elif act.get("fix_now"):
            msg += "; " + actions.fix_job(ch, vid, gate)
        return msg
    raise Refused("unknown action")


def short_action(act: dict, action: str, note: str, body: dict | None = None) -> str:
    from pipeline import gates, shorts
    ch, vid = act.get("code"), act.get("video")
    if ch not in gates.CHANNELS or not vid or not VID_RE.fullmatch(vid):
        raise Refused("unknown channel or video")
    vdir = gates.vdir(ch, vid)
    data = shorts.load(vdir)
    i = int(act.get("index", -1))
    if not vdir.is_dir() or not 0 <= i < len(data["shorts"]):
        raise Refused("unknown Short")
    s = data["shorts"][i]
    name = f"Short “{s.get('title') or s['id']}” ({vid})"
    if action == "reject":
        if s.get("youtube_id"):
            raise Refused(f"{name} is already on YouTube; remove it there first")
        from pipeline import rejects
        for key in ("file", "reel_file"):
            if s.get(key):
                rejects.remove(vdir / "shorts" / s[key])
        del data["shorts"][i]
        shorts.save(vdir, data)
        rejects.record(_slug(ch), "short", f"{vid}/{s.get('id')}", note, {"title": s.get("title"), "hook": s.get("hook")})
        return f"{name} rejected and deleted"
    if s.get("status") == "withdrawn":
        raise Refused("this Short was withdrawn")
    if action == "approve":
        if s.get("approved"):
            return f"{name} was already approved"
        s["approved"], s["approved_via"] = True, f"dashboard {now()}"
        shorts.save(vdir, data)
        return f"{name} approved"
    if action in ("schedule", "unschedule"):
        from pipeline import channels, short_schedule
        chan = channels.get(_slug(ch)).dir
        try:
            if action == "unschedule":
                return f"{name}: " + short_schedule.unschedule(chan, vdir, i, f"dashboard {now()}")
            return f"{name}: " + short_schedule.apply(chan, vdir, i, (body or {}).get("schedule") or {}, f"dashboard {now()}")
        except short_schedule.Invalid as e:
            raise Refused(str(e))
    if action == "pick_look":
        import actions
        try:
            return actions.short_pick_look(ch, vid, s["id"], str((body or {}).get("look") or ""))
        except ValueError as e:
            raise Refused(str(e))
    if action == "changes":
        import actions
        look = str((body or {}).get("look") or "").strip()
        if look and not any(v.get("look") == look for v in s.get("variants") or []):
            raise Refused("unknown look")
        if look:
            note = f"[look: {look}] {note}"
        add_note(vdir, f"Short {i + 1} ({s['id']})", note)
        actions.log_changes(ch, vid, f"Short {i + 1} ({s['id']})", note)
        s["changes_requested"] = {"at": now(), "note": note.strip()}   # the dashboard derives the mark from review-notes.md; this is a convenience copy
        shorts.save(vdir, data)
        return f"{name}: changes requested"
    raise Refused("unknown action")


def post_action(act: dict, action: str, note: str) -> str:
    from pipeline import channels
    try:
        c = channels.get(act.get("slug", ""))
    except KeyError:
        raise Refused("unknown channel")
    qp, pid = c.dir / "social" / "queue.json", act.get("post_id")
    with open(c.dir / "social" / ".publish.lock", "w") as lk:  # same lock as tools/social/publish.py
        fcntl.flock(lk, fcntl.LOCK_EX)
        q = json.loads(qp.read_text())
        p = next((x for x in q.get("posts", []) if x.get("id") == pid), None)
        if not p:
            raise Refused("unknown post")
        if action == "approve":
            if p.get("approved"):
                return f"{pid} was already approved"
            p["approved"], p["approved_via"] = True, f"dashboard {now()}"
            msg = f"{pid} approved; it posts at {p.get('publish_at')}"
        elif action == "changes":
            p.setdefault("notes", []).append({"at": now(), "via": "dashboard", "text": note.strip()})
            import actions
            actions.log_changes(c.slug, "", f"post {pid}", note)
            msg = f"{pid}: changes requested"
        elif action == "reject":
            res = p.get("result") or {}
            if any(res.get(t) for t in (p.get("targets") or []) or res.keys()):
                raise Refused(f"{pid} is already posted; delete it on Instagram/Facebook first")
            from pipeline import rejects
            q["posts"] = [x for x in q["posts"] if x.get("id") != pid]
            gone = 0
            for f in p.get("files") or []:  # only media the social queue owns; Shorts files belong to their video
                fp = (c.dir / f).resolve()
                if (c.dir / "social").resolve() in fp.parents and not any(f in (x.get("files") or []) for x in q["posts"]):
                    gone += rejects.remove(fp)
            rejects.record(c.slug, "post", pid, note, {"kind": p.get("kind"), "caption": (p.get("caption") or "")[:300]})
            msg = f"{pid} rejected and deleted ({gone} media file{'s' if gone != 1 else ''} removed)"
        else:
            raise Refused("unknown action")
        tmp = qp.with_suffix(".tmp")
        tmp.write_text(json.dumps(q, indent=2, ensure_ascii=False))
        tmp.replace(qp)
    return msg


def _mask(text: str) -> str:
    """Hide any .env value (8+ chars) that a job printed, before the log leaves the server."""
    try:
        for line in (ROOT / ".env").read_text().splitlines():
            k, _, v = line.partition("=")
            v = v.strip().strip("'\"")
            if k.strip() and not k.lstrip().startswith("#") and len(v) >= 8:
                text = text.replace(v, f"[{k.strip()} hidden]")
    except OSError:
        pass
    return text


def job_action(act: dict, action: str) -> str:
    from pipeline import renderq
    jid = str(act.get("id", ""))
    j = renderq.get(jid)
    if not j:
        raise Refused("unknown job")
    try:
        if action == "cancel":
            renderq.cancel(jid, via="dashboard")
            return f"{j['title']}: " + ("cancelled" if j["status"] == "queued" else "stopping (finished parts are kept)")
        if action == "front":
            renderq.to_front(jid)
            return f"{j['title']}: moved to the front of the queue"
        if action == "hold":
            renderq.hold(jid, via="dashboard")
            return f"{j['title']}: held (it will not start until released)"
        if action == "release":
            renderq.release(jid, via="dashboard")
            return f"{j['title']}: released back into the queue"
        if action == "retry":
            nid = renderq.retry(jid, via="dashboard")
            return f"{j['title']}: queued again ({nid})"
    except ValueError as e:
        raise Refused(str(e))
    raise Refused("unknown action")


def _state_youtube_id(d: Path) -> str:
    try:
        return json.loads((d / "state.json").read_text()).get("youtube_id") or ""
    except (OSError, ValueError):
        return ""


def _slug(code: str) -> str:
    from pipeline import channels
    return next(c.slug for c in channels.load_all() if c.code == code)


def reject_video(ch: str, vid: str, note: str, at: str = "") -> str:
    """Reject = the whole video folder is deleted (script, renders, audio, Shorts). Refused once it is on YouTube or
    while a queue job works on it."""
    from pipeline import gates, renderq, rejects
    d = gates.vdir(ch, vid)
    data = gates.load(ch, vid)
    if data.get("youtube_id") or _state_youtube_id(d):
        raise Refused(f"{vid} is on YouTube; it can't be rejected from here")
    if any(j["video"] == vid and j["status"] in renderq.ACTIVE for j in renderq.load()["jobs"]):
        raise Refused(f"{vid} has a queued or running job; cancel it on the Queue page first")
    title = data.get("topic") or data.get("topic_hint") or vid
    rejects.remove(d)
    rejects.record(_slug(ch), "video", vid, note, {"title": title if isinstance(title, str) else str(title), "gate": at})
    return f"{vid} rejected and deleted" + (f" (at the {at} gate)" if at else "")


def video_action(act: dict, action: str, note: str) -> str:
    """Channels page: pause / resume a video, move it forward (same Claude job as Telegram /go), or leave a note."""
    from pipeline import gates
    ch, vid = act.get("code"), act.get("video")
    if ch not in gates.CHANNELS or not vid or not VID_RE.fullmatch(vid) or vid not in gates.videos(ch):
        raise Refused("unknown video")
    if action == "pause":
        gates.set_paused(ch, vid, True)
        return f"{vid} paused: nightly runs and /go skip it until it is resumed"
    if action == "resume":
        gates.set_paused(ch, vid, False)
        return f"{vid} resumed"
    if action == "reject":
        return reject_video(ch, vid, note)
    if action == "note":
        add_note(gates.vdir(ch, vid), "note", note)
        return f"{vid}: note saved to review-notes.md ({len(note)} chars); the next run acts on it"
    if action in ("fix", "rerender", "final"):
        import actions
        if gates.paused(ch, vid):
            raise Refused(f"{vid} is paused; resume it first")
        try:
            if action == "fix":
                return f"{vid}: " + actions.fix_job(ch, vid)
            if action == "final":
                return f"{vid}: " + actions.final_render(ch, vid)
            return f"{vid}: " + actions.rerender(ch, vid, note.replace(",", " ").split())
        except ValueError as e:
            raise Refused(str(e))
    if action == "go":
        import jobs
        if gates.paused(ch, vid):
            raise Refused(f"{vid} is paused; resume it first")
        nxt = gates.next_gate(ch, vid)
        if nxt and gates.status(ch, vid, nxt) == "pending":
            raise Refused(f"{vid} is waiting for your review at the {nxt} gate")
        if note:
            add_note(gates.vdir(ch, vid), "note with move forward", note)
        rel = gates.vdir(ch, vid).relative_to(ROOT)
        jid = jobs.claude(f"go-{vid}", (
            f"{gates.NAMES[ch]} video `{rel}`: move it forward now to its next gate ({nxt or 'all gates approved'}). "
            "Do only the work that gate needs, as the nightly run would, and act on unanswered review-notes.md entries first."),
            f"move {vid} forward")
        return f"{vid}: moving forward to the {nxt or 'release'} step ({jobs.queued_or_running_text(jid)}, {jid})"
    raise Refused("unknown action")


def channel_action(act: dict, action: str, note: str, body: dict | None = None) -> str:
    """Channels page: start a new long video (topic idea optional; Claude proposes 3 topics for the topic gate)."""
    from pipeline import gates
    import actions
    from pipeline import channels
    allc = channels.load_all()
    c = (next((x for x in allc if act.get("slug") and x.slug == act.get("slug")), None)
         or next((x for x in allc if act.get("code") and x.code == act.get("code")), None))
    if c is None:
        raise Refused("unknown channel")
    ch = c.code
    # The playbook is data: every channel in the registry has one, producing or not.
    if action in ("bible_new", "bible_save", "rules_set", "approve_bible", "bible_note", "insert_style"):
        import direction
        body = body or {}
        try:
            if action == "bible_new":
                made = direction.new_bible(c.slug, via="dashboard")
                return f"{c.name}: playbook started ({len(made)} pages)" if made else f"{c.name}: every page already exists"
            if action == "bible_save":
                name = direction.save_page(c.slug, str(body.get("file") or ""), str(body.get("text") or ""), via="dashboard")
                return f"{c.name}: {name} saved"
            if action == "rules_set":
                vals = body.get("values")
                if not isinstance(vals, dict) or not vals or len(vals) > 60:
                    raise Refused("nothing to change")
                changed = direction.set_rules(c.slug, vals, via="dashboard")
                return f"{c.name}: {len(changed)} setting(s) changed" if changed else f"{c.name}: nothing changed"
            if action == "insert_style":     # the palette of looks a scene or a Short may be drawn in (pipeline/inserts.py)
                style = str(body.get("style") or "")
                use = None if body.get("remove") else str(body.get("use") or "").strip()
                if use is not None and len(use) < 3:
                    raise Refused("say what story and feeling the look is for")
                return f"{c.name}: {direction.set_insert_style(c.slug, style, use, via='dashboard')}"
            if action == "approve_bible":
                rec = direction.approve_bible(c.slug, via="dashboard")
                return f"{c.name}: playbook approved (version {rec['version']})"
            direction.bible_dir(c.slug).mkdir(parents=True, exist_ok=True)   # bible_note: for the next writing session
            with open(direction.bible_dir(c.slug) / "change-requests.md", "a") as f:
                f.write(f"\n## {now()} (from the dashboard)\n\n{note.strip()}\n")
            return f"{c.name}: playbook change request saved"
        except ValueError as e:
            raise Refused(str(e))
    if ch not in gates.CHANNELS:
        raise Refused("this channel is not producing yet")
    if action == "new":
        return actions.new_video(ch, note)
    raise Refused("unknown action")


def design_action(act: dict, action: str, body: dict) -> str:
    from pipeline import channels, design
    try:
        c = channels.get(act.get("slug", ""))
    except KeyError:
        raise Refused("unknown channel")
    if not design.spec(c.slug):
        raise Refused("this channel has no design settings")
    if action == "save":
        d = body.get("design")
        if not isinstance(d, dict):
            raise Refused("no design sent")
        try:
            clean = design.save(c.slug, d, via=f"dashboard {now()}")
        except ValueError as e:
            raise Refused(str(e))
        n = sum(len(clean.get(k) or {}) for k in ("palette", "fonts", "voice"))
        return f"{c.name} design saved ({n} change{'s' if n != 1 else ''} from the default); new renders use it"
    if action == "undo":
        p = design.path(c.slug)
        prev = p.with_suffix(".prev.json")
        if not prev.exists():
            raise Refused("no earlier version to go back to")
        cur = p.read_text() if p.exists() else None
        p.write_text(prev.read_text())
        if cur is not None:
            prev.write_text(cur)
        else:
            prev.unlink()
        design.write_gen(c.slug)
        return f"{c.name} design: back to the previous version"
    raise Refused("unknown action")


def mac_action(action: str, body: dict) -> str:
    """Mac narration setting (Queue page): when Chatterbox narration may run on the Mac (pipeline/macnarr.py)."""
    from pipeline import macnarr
    if action != "save":
        raise Refused("unknown action")
    m = body.get("mac")
    if not isinstance(m, dict):
        raise Refused("no setting sent")
    try:
        s = macnarr.save(m, via=f"dashboard {now()}")
    except ValueError as e:
        raise Refused(str(e))
    return "Mac narration: " + macnarr.describe(s)


def tasks_action(act: dict, action: str, body: dict) -> str:
    """Scheduled tasks (Queue page): switch one task on or off by editing only its line (pipeline/taskswitch.py)."""
    from pipeline import events, taskswitch
    if action not in ("task_on", "task_off"):
        raise Refused("unknown action")
    owner, name, on = str(act.get("owner") or ""), str(act.get("name") or ""), action == "task_on"
    try:
        msg = taskswitch.set_enabled(ROOT, owner, name, on, who="the dashboard")
    except taskswitch.TaskError as e:
        raise Refused(str(e))
    events.emit("dashboard", action, channel=owner, ref=f"{owner}/{name}", title=msg, level="warn" if not on else "info")
    return msg


def runpod_action(action: str, body: dict) -> str:
    """RunPod settings (Queue page, Compute card): on/off, spend caps, whether pods take plain CPU renders
    (tools/runpod_api.py). Never starts or stops a pod itself: the worker and the reaper act on the new settings."""
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import runpod_api as rp
    if action != "save":
        raise Refused("unknown action")
    m = body.get("runpod")
    if not isinstance(m, dict):
        raise Refused("no setting sent")
    allowed = {k: m[k] for k in ("mode", "daily_cap_usd", "monthly_cap_usd", "cpu_jobs") if k in m}
    try:
        for k in ("daily_cap_usd", "monthly_cap_usd"):
            if k in allowed:
                allowed[k] = float(allowed[k])
        s = rp.save(allowed, via=f"dashboard {now()}")
    except (ValueError, TypeError) as e:
        raise Refused(str(e))
    return (f"RunPod {s['mode']}: caps ${float(s['daily_cap_usd']):.2f}/day, ${float(s['monthly_cap_usd']):.2f}/month, "
            f"CPU renders {s['cpu_jobs']}")


UPLOAD_MAX = 25 * 1024 * 1024
UPLOAD_EXT = {"brand": (".png", ".jpg", ".jpeg"), "font": (".ttf", ".otf", ".woff", ".woff2")}
MAGIC = {".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8",), ".jpeg": (b"\xff\xd8",),
         ".ttf": (b"\x00\x01\x00\x00", b"true"), ".otf": (b"OTTO",), ".woff": (b"wOFF",), ".woff2": (b"wOF2",)}


def upload(q: dict, raw: bytes) -> str:
    """Replace or add a brand image (channels/<slug>/<brand dir>) or a renderer font (<renderer>/fonts). The old file
    is kept as .<name>.<time>.bak next to it."""
    import re
    from pipeline import channels, design
    slug, kind, name = (q.get(k, [""])[0] for k in ("slug", "kind", "name"))
    try:
        c = channels.get(slug)
    except KeyError:
        raise Refused("unknown channel")
    sp = design.spec(c.slug)
    if not sp or kind not in UPLOAD_EXT:
        raise Refused("unknown upload kind")
    ext = Path(name).suffix.lower()
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$", name) or ext not in UPLOAD_EXT[kind]:
        raise Refused(f"file name must be letters, digits, . _ - and end in {', '.join(UPLOAD_EXT[kind])}")
    if not raw or not raw.startswith(MAGIC[ext]):
        raise Refused(f"that file is not a {ext[1:].upper()}")
    d = ROOT / (sp["brand"] if kind == "brand" else sp["renderer"] + "/fonts")
    d.mkdir(parents=True, exist_ok=True)
    dest = d / name
    replaced = dest.exists()
    if replaced:
        dest.rename(d / f".{name}.{datetime.now():%Y%m%d-%H%M%S}.bak")
    tmp = d / f".{name}.upload"
    tmp.write_bytes(raw)
    tmp.replace(dest)
    what = "brand image" if kind == "brand" else "font"
    return f"{c.name}: {what} {name} {'replaced (old copy kept as a .bak file)' if replaced else 'added'}"


def style_action(act: dict, action: str, note: str) -> str:
    sys.path.insert(0, str(ROOT / "tools"))
    import style_samples as ss
    from pipeline import renderq
    slug = act.get("slug", "")
    if slug not in ss.SLUGS:
        raise Refused("unknown style")
    name = dict((s[0], s[1]) for s in ss.STYLES)[slug]

    def close_jobs(via):
        for j in renderq.load()["jobs"]:
            if j["kind"] == "style-sample" and j["video"] == f"style-{slug}" and j["status"] in renderq.ACTIVE:
                renderq.cancel(j["id"], via=via)
    if action == "reject":
        from pipeline import rejects
        close_jobs("dashboard: style rejected")
        rejects.remove(ss.OUT / slug)
        ss.reject(slug)
        rejects.record("_samples", "style", slug, note)
        return f"{name}: rejected and deleted"
    raise Refused("unknown action")


def music_action(act: dict, action: str, body: dict) -> str:
    """Music page: approve/reject a track, edit its words, re-index the library. Writes assets/music/catalog.json."""
    import actions
    tid = str(act.get("id") or body.get("id") or "")
    try:
        if action == "music_index":
            return actions.music_index()
        if action == "music_generate":
            return actions.music_generate(str(act.get("channel") or body.get("channel") or ""))
        if action == "music_status":
            return actions.music_status(tid, str(body.get("status") or ""), str(body.get("note") or ""))
        if action == "music_tag":
            def words(v):
                if v is None:
                    return None
                if isinstance(v, str):
                    v = v.split(",")
                if not isinstance(v, list) or len(v) > 40:
                    raise ValueError("moods and tags must be short lists")
                return [str(x).strip()[:60] for x in v if str(x).strip()]
            return actions.music_tag(tid, words(body.get("moods")), words(body.get("tags")),
                                     None if body.get("description") is None else str(body["description"]),
                                     None if body.get("credit") is None else str(body["credit"]))
    except ValueError as e:
        raise Refused(str(e))
    raise Refused("unknown action")


def do_action(body: dict) -> str:
    act, action = body.get("act") or {}, body.get("action")
    note = (body.get("note") or "").strip()
    if action in ("changes", "note", "bible_note") and len(note) < 3 and (body.get("act") or {}).get("type") != "job":
        raise Refused("write what to change")
    if len(note) > 8000:
        raise Refused("note too long")
    t = act.get("type")
    if t == "gate":
        return gate_action(act, action, note, body.get("option"), body.get("decision"))
    if t == "short":
        return short_action(act, action, note, body)
    if t == "post":
        return post_action(act, action, note)
    if t == "job":
        return job_action(act, action)
    if t == "style":
        return style_action(act, action, note)
    if t == "video":
        return video_action(act, action, note)
    if t == "design":
        return design_action(act, action, body)
    if t == "task":
        return tasks_action(act, action, body)
    if t == "mac":
        return mac_action(action, body)
    if t == "runpod":
        return runpod_action(action, body)
    if t == "channel":
        return channel_action(act, action, note, body)
    if t == "music":
        return music_action(act, action, body)
    raise Refused("unknown item type")


# --- HTTP --------------------------------------------------------------------------------
class H(BaseHTTPRequestHandler):
    server_version = "dash-api"

    def log_message(self, fmt, *a):
        print(f"{datetime.now():%H:%M:%S} {self.address_string()} {fmt % a}", flush=True)

    def send(self, code: int, obj=None, text: str | None = None):
        body = (text if text is not None else json.dumps(obj, ensure_ascii=False)).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8" if text is not None else "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/data":
            import build
            return self.send(200, build.collect())
        if u.path == "/api/tasks":
            from pipeline import taskswitch
            return self.send(200, {"tasks": taskswitch.listing(ROOT)})
        if u.path == "/api/render":
            import build
            from pipeline import channels
            return self.send(200, build.render_block([c for c in channels.load_all() if c.active]))
        if u.path == "/api/font":  # renderer fonts, for the design previews on the Channels page
            from pipeline import design
            q = parse_qs(u.query)
            slug, name = (q.get("slug") or [""])[0], (q.get("name") or [""])[0]
            sp = design.spec(slug)
            if not sp or name not in design.font_files(slug):
                return self.send(404, {"ok": False, "error": "not found"})
            body = (ROOT / sp["renderer"] / "fonts" / name).read_bytes()
            ctype = {".ttf": "font/ttf", ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2"}[Path(name).suffix.lower()]
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "max-age=3600")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/api/voice":
            import re
            q = parse_qs(u.query)
            slug, voice = (q.get("slug") or [""])[0], (q.get("voice") or [""])[0]
            if not re.fullmatch(r"[a-z0-9-]{1,40}", slug) or not re.fullmatch(r"(?:cb_)?[a-z]{2}_[a-z]{2,20}|chatterbox", voice):
                return self.send(404, {"ok": False, "error": "not found"})
            f = CHANNELS / "_samples" / "voices" / slug / f"{voice}.mp3"
            if not f.is_file():
                return self.send(404, {"ok": False, "error": "no sample yet"})
            body = f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "max-age=86400")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if u.path == "/api/music":
            import re
            from pipeline import music
            tid = (parse_qs(u.query).get("id") or [""])[0]
            t = music.by_id().get(tid) if re.fullmatch(r"[A-Za-z0-9_.-]{1,120}", tid) else None
            f = music.path(t) if t else None
            ctype = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".flac": "audio/flac", ".ogg": "audio/ogg",
                     ".m4a": "audio/mp4", ".aac": "audio/aac"}.get(f.suffix.lower()) if f else None
            if not f or not ctype or not f.is_file() or music.MDIR.resolve() not in f.resolve().parents:
                return self.send(404, {"ok": False, "error": "not found"})
            size = f.stat().st_size
            a, b, code = 0, size - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    a = int(m.group(1))
                    b = min(int(m.group(2)), size - 1) if m.group(2) else size - 1
                else:   # suffix range: the last N bytes
                    a = max(0, size - int(m.group(2)))
                if a > b or a >= size:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                code = 206
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "max-age=3600")
            if code == 206:
                self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            self.send_header("Content-Length", str(b - a + 1))
            self.end_headers()
            with open(f, "rb") as fh:
                fh.seek(a)
                left = b - a + 1
                while left > 0:
                    chunk = fh.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            return
        if u.path == "/api/joblog":
            from pipeline import renderq
            j = renderq.get((parse_qs(u.query).get("id") or [""])[0])
            p = (ROOT / j["log"]).resolve() if j and j.get("log") else None
            if not p or renderq.QDIR.resolve() not in p.parents or not p.is_file():
                return self.send(404, {"ok": False, "error": "no log yet"})
            lines = p.read_text(errors="replace").splitlines()[-400:]
            return self.send(200, text=_mask("\n".join(lines)))
        if u.path == "/api/file":
            rel = (parse_qs(u.query).get("path") or [""])[0]
            p = (CHANNELS / rel).resolve()
            if CHANNELS.resolve() not in p.parents or p.suffix.lower() not in TEXT_EXT or not p.is_file() \
                    or p.name.startswith(".") or any(x.startswith(".") for x in p.relative_to(CHANNELS.resolve()).parts):
                return self.send(404, {"ok": False, "error": "not found"})
            return self.send(200, text=p.read_text(errors="replace")[:2_000_000])
        self.send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path not in ("/api/action", "/api/upload"):
            return self.send(404, {"ok": False, "error": "not found"})
        if self.headers.get("X-Dash") != "1" or self.headers.get("Origin") != ORIGIN:
            return self.send(403, {"ok": False, "error": "refused"})
        if u.path == "/api/upload":
            return self.do_upload(parse_qs(u.query))
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= MAX_BODY:
            return self.send(400, {"ok": False, "error": "bad body"})
        try:
            body = json.loads(self.rfile.read(n))
            msg = do_action(body)
        except Refused as e:
            audit(f"REFUSED {json.dumps(body, ensure_ascii=False)[:500]} -> {e}")
            return self.send(409, {"ok": False, "error": str(e)})
        except Exception as e:
            traceback.print_exc()
            return self.send(500, {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]})
        audit(f"OK {body.get('action')} {json.dumps(body.get('act'), ensure_ascii=False)} -> {msg}")
        record(body, msg)
        threading.Thread(target=tell, args=(msg,), daemon=True).start()   # Telegram must not hold up the reply
        rebuild()
        self.send(200, {"ok": True, "message": msg})


def _upload_handler(self, q):
    n = int(self.headers.get("Content-Length") or 0)
    if not 0 < n <= UPLOAD_MAX:
        return self.send(400, {"ok": False, "error": f"file must be under {UPLOAD_MAX // 1024 // 1024} MB"})
    raw = self.rfile.read(n)
    meta = {k: v[0] for k, v in q.items()}
    try:
        msg = upload(q, raw)
    except Refused as e:
        audit(f"REFUSED upload {json.dumps(meta, ensure_ascii=False)[:300]} -> {e}")
        return self.send(409, {"ok": False, "error": str(e)})
    except Exception as e:
        traceback.print_exc()
        return self.send(500, {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]})
    audit(f"OK upload {json.dumps(meta, ensure_ascii=False)} ({n} bytes) -> {msg}")
    threading.Thread(target=tell, args=(msg,), daemon=True).start()
    rebuild()
    self.send(200, {"ok": True, "message": msg})


H.do_upload = _upload_handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="172.18.0.1")
    ap.add_argument("--port", type=int, default=8095)
    a = ap.parse_args()
    print(f"dashboard API on {a.host}:{a.port}", flush=True)
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()


if __name__ == "__main__":
    main()
