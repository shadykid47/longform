"""Telegram bot: steer and approve long videos (both channels) and Shorts from Telegram.

Runs on the render server as a systemd service (tools/server/m2m-telegram-bot.service).

Gates (pipeline/gates.py): every long video on Mark2Market and Fallen Crowns stops at four checkpoints and the bot
sends each one here as soon as its file exists:
  topic   2-3 proposals, one button per option         script  the script / narration + fact-check as files
  draft   the cheap render as a video                   final   final video, thumbnail, description (M2M) / upload.md (FC)
Buttons: Approve (with a confirm tap), Request changes (your next message goes to videos/<id>/review-notes.md, then
"Fix now" starts a Claude job), and after an approval "Next step now", which starts the next stage at once instead of
waiting for the nightly run. Approving `final` on Mark2Market sets state.approved = True; on Fallen Crowns it only
records your review (upload.md gates stay yours).
Shorts in videos/<id>/shorts/shorts.json (Mark2Market) are sent one by one with their own buttons, as before.

Commands start work right away (tools/jobs.py; jobs queue behind the nightly runs on the shared lock):
  /new m2m|fc [topic]   /go <id>   /draft <id>   /final <id>   /rerender <id> ch05 [ch07]   /fix <id>
  /pause <id>   /resume <id>   /jobs   /log <job>   /stop <job>   /status   /schedule [window]   /resend <id>   /help
Nothing here uploads or posts. Only messages from TELEGRAM_CHAT_ID are obeyed.

Big files: the cloud Bot API caps bot uploads at 50 MB. With TELEGRAM_API_BASE pointing at the local
telegram-bot-api server (tools/server/tg-bot-api.sh) the cap is 2 GB and files are read straight from disk.
.env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, optional TELEGRAM_API_BASE (e.g. http://127.0.0.1:8081).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")
import jobs  # noqa: E402
import schedule  # noqa: E402
from pipeline import gates  # noqa: E402
from pipeline.core import CHANNEL_DIR, Video  # noqa: E402

VIDEOS = CHANNEL_DIR / "videos"
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT = str(os.environ.get("TELEGRAM_CHAT_ID", ""))
BASE = os.environ.get("TELEGRAM_API_BASE", "").rstrip("/")
LOCAL = bool(BASE)  # local server: no 50 MB cap, files passed by path
API = f"{BASE or 'https://api.telegram.org'}/bot{TOKEN}"
CLOUD_CAP = 49 * 1024 * 1024
LOCAL_CAP = 1950 * 1024 * 1024
STATE_FILE = ROOT / "logs" / "telegram_bot_state.json"
PY = str(ROOT / ".venv" / "bin" / "python")
FC_BUILD = "channels/fallen-crowns/build.py"
# short codes keep callback_data under Telegram's 64-byte limit
CH = {"m": "m2m", "f": "fc"}
CHC = {v: k for k, v in CH.items()}
GT = {"t": "topic", "s": "script", "d": "draft", "f": "final"}
GTC = {v: k for k, v in GT.items()}


# --- Telegram API ---------------------------------------------------------------
def tg(method: str, files: dict | None = None, http_timeout: int = 60, **params):
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items() if v is not None}
    r = requests.post(f"{API}/{method}", data=data, files=files, timeout=http_timeout)
    out = r.json()
    if not out.get("ok"):
        raise RuntimeError(f"{method}: {out.get('description')}")
    return out["result"]


def send_text(text: str, **kw):
    chunks = [text[i:i + 4000] for i in range(0, max(len(text), 1), 4000)]  # Telegram message cap is 4096
    for j, c in enumerate(chunks):
        tg("sendMessage", chat_id=CHAT, text=c, disable_web_page_preview=True,
           **(kw if j == len(chunks) - 1 else {k: v for k, v in kw.items() if k != "reply_markup"}))


def send_file(method: str, field: str, path: Path, caption: str = "", upload: bool = False, **kw):
    """Send a photo/video/document. Local server: pass the path (no upload). Cloud: upload, if under 50 MB."""
    cap = LOCAL_CAP if LOCAL else CLOUD_CAP
    if path.stat().st_size > cap:
        send_text(f"⚠️ {path.name} is {path.stat().st_size / 1e6:.0f} MB, over the "
                  f"{'2 GB' if LOCAL else '50 MB cloud'} limit. "
                  + ("" if LOCAL else "Set up the local Bot API server (TELEGRAM_API_BASE) to receive long videos."))
        return None
    caption = caption[:1024]
    if LOCAL and not upload:
        try:
            return tg(method, chat_id=CHAT, caption=caption, http_timeout=1800, **{field: server_uri(path)}, **kw)
        except ValueError:
            pass  # outside channels/ (not mounted in the Bot API container): upload it instead
    with open(path, "rb") as f:
        return tg(method, files={field: (path.name, f)}, chat_id=CHAT, caption=caption, http_timeout=1800, **kw)


def send_doc(path: Path, caption: str = "", **kw):
    # small text files: upload them (the Bot API container can't read files with mode 600, e.g. some scripts)
    return send_file("sendDocument", "document", path, caption, upload=True, **kw)


def server_uri(path: Path) -> str:
    """Path as the Bot API container sees it: channels/ is mounted read-only at /srv/channels (tg-bot-api.sh)."""
    rel = path.resolve().relative_to((ROOT / "channels").resolve())
    return (Path("/srv/channels") / rel).as_uri()


def buttons(*rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in rows if row]}


def cb(ch: str, gate: str, act: str, vid: str, n: int | None = None) -> str:
    return f"g:{CHC[ch]}:{GTC[gate]}:{act}:{vid}" + (f":{n}" if n is not None else "")


# --- bot state (what was sent, pending notes) --------------------------------------
def load_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:
        return {"offset": 0, "sent": {}, "awaiting_note": None}


def save_state(st):
    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=2))


# --- media helpers ----------------------------------------------------------------
def duration(p: Path) -> float:
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                              "-of", "csv=p=0", str(p)], text=True).strip())
    except Exception:
        return 0.0


def review_copy(src: Path, vdir: Path) -> Path:
    """Phone-friendly copy: remux with faststart (seconds); re-encode to 720p only if too big."""
    out = vdir / "review" / f"review_{src.stem}.mp4"
    out.parent.mkdir(exist_ok=True)
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    cap = LOCAL_CAP if LOCAL else CLOUD_CAP
    if src.stat().st_size > cap and not LOCAL:
        return src  # too big for the cloud API even squeezed; send_file explains how to fix
    if src.stat().st_size <= cap:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-c", "copy", "-movflags", "+faststart", str(out)]
    else:
        secs = max(duration(src), 1)
        vbit = int(min(2500, (cap * 8 / secs) / 1000 - 160))  # kbit/s that fits the cap, minus audio
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=-2:720", "-c:v", "libx264",
               "-preset", "veryfast", "-b:v", f"{vbit}k", "-maxrate", f"{vbit}k", "-bufsize", f"{2 * vbit}k",
               "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)
    return out


def send_video(src: Path, vdir: Path, caption: str, **kw):
    mins = duration(src) / 60
    send_text(f"⏳ Sending the video ({src.stat().st_size / 1e6:.0f} MB, {mins:.1f} min)…")
    rc = review_copy(src, vdir)
    send_file("sendVideo", "video", rc, caption=caption, supports_streaming=True, duration=int(mins * 60) or None, **kw)


def verify_lines(files: list[Path]) -> list[str]:
    out = []
    for f in files:
        for line in f.read_text(errors="ignore").splitlines():
            if "[VERIFY" in line.upper() and "lines marked [verify]" not in line.lower():
                out.append(f"{f.stem}: {line.strip()[:300]}")
    return out


def which_channel(vid: str) -> str | None:
    hits = [ch for ch in gates.CHANNELS if gates.vdir(ch, vid).is_dir()]
    return hits[0] if len(hits) == 1 else None


# --- gate messages ------------------------------------------------------------------
def decision_buttons(ch, gate, vid, approve_label="✅ Approve"):
    return buttons([(approve_label, cb(ch, gate, "ok", vid)), ("✏️ Request changes", cb(ch, gate, "ch", vid))])


def send_gate(ch: str, vid: str, gate: str):
    d = gates.vdir(ch, vid)
    head = f"{'🎬' if ch == 'm2m' else '👑'} {gates.NAMES[ch]} · {vid}\nGate: {gate.upper()} ({gates.GATES.index(gate) + 1}/4)"
    files = gates.artifact(ch, vid, gate) or []
    if gate == "topic":
        tp = json.loads(files[0].read_text())
        opts = tp.get("options", [])
        lines = [f"{i + 1}. {o.get('title', '?')}\n   Angle: {o.get('angle', '')}\n   Why now: {o.get('why_now', '')}"
                 for i, o in enumerate(opts)]
        send_text(head + "\n\nPick the topic:\n\n" + "\n\n".join(lines),
                  reply_markup=buttons(*[[(f"{i + 1}: {o.get('title', '?')[:40]}", cb(ch, gate, "pk", vid, i))] for i, o in enumerate(opts)],
                                       [("🔄 More ideas", cb(ch, gate, "more", vid)), ("✏️ Notes", cb(ch, gate, "ch", vid))]))
        return
    if gate == "script":
        words = sum(len(f.read_text(errors="ignore").split()) for f in files if f.suffix in (".md", ".txt") and f.name != "factcheck.md")
        send_text(f"{head}\n\nScript: {words:,} words (~{words / 140:.0f} min spoken). Files below.")
        for f in files[:12]:
            send_doc(f, caption=f.name)
        vl = verify_lines(files)
        if vl:
            send_text(f"🔎 {len(vl)} [VERIFY] lines to check:\n\n" + "\n\n".join(vl))
        send_text(f"{vid}: approve the script? Nothing is voiced before you do.", reply_markup=decision_buttons(ch, gate, vid))
        return
    if gate == "draft":
        note = ("Cheap draft render (not the Dossier look yet). Approving lets the full Dossier build run."
                if ch == "m2m" else "Draft render (missing plates left out). Approving lets the full render run.")
        send_text(f"{head}\n\n{note}")
        send_video(files[0], d, caption=f"{vid}: draft")
        send_text(f"{vid}: approve the draft?", reply_markup=decision_buttons(ch, gate, vid))
        return
    if gate == "final":
        if ch == "m2m":
            send_m2m_final(vid, head)
        else:
            thumb = d / "thumbnail.jpg"
            if thumb.exists():
                send_file("sendPhoto", "photo", thumb, caption=head)
            else:
                send_text(head)
            if (d / "upload.md").exists():
                send_doc(d / "upload.md", caption="upload.md: metadata and upload gates (these stay yours)")
            send_video(files[0], d, caption=f"{vid}: final")
            send_text(f"{vid}: mark the final as reviewed? This does NOT open any upload gate; Fallen Crowns stays gated.",
                      reply_markup=decision_buttons(ch, gate, vid, "✅ Reviewed"))


def send_m2m_final(vid: str, head: str):
    vdir = VIDEOS / vid
    pk = json.loads((vdir / "package.json").read_text())
    src = vdir / "final_dossier.mp4"
    titles = pk.get("titles") or [pk.get("title", vid)]
    text = (f"{head}\n\nTitle: {titles[0]}\n"
            + ("Alternatives:\n" + "\n".join(f"• {t}" for t in titles[1:4]) + "\n" if len(titles) > 1 else "")
            + f"Thumbnail text: {pk.get('thumbnail_text', '—')}\nLength: {duration(src) / 60:.1f} min")
    thumb = vdir / "thumbnail.jpg"
    if thumb.exists():
        send_file("sendPhoto", "photo", thumb, caption=text)
    else:
        send_text(text)
    send_text("📝 Description (as it will be uploaded):\n\n" + pk.get("description_full", pk.get("description", "")))
    if pk.get("tags"):
        send_text("🏷 Tags: " + ", ".join(pk["tags"]))
    src_script = gates.script_source(vid)
    vl = verify_lines([src_script] if src_script else sorted((vdir / "script").glob("ch??.md")))
    if vl:
        send_text(f"🔎 {len(vl)} [VERIFY] lines still in the script:\n\n" + "\n\n".join(vl))
    send_video(src, vdir, caption=f"{vid}: {titles[0]}")
    send_text(f"{vid}: approve for upload? It goes up per the week plan.", reply_markup=decision_buttons("m2m", "final", vid))


def send_shorts(vid: str, st):
    vdir = VIDEOS / vid
    sj = vdir / "shorts" / "shorts.json"
    if not sj.exists():
        return
    data = json.loads(sj.read_text())
    for i, s in enumerate(data.get("shorts", [])):
        f = vdir / "shorts" / s.get("file", "")
        if not f.exists() or s.get("approved"):
            continue
        key = f"short:{vid}:{s['file']}"
        mk = f"{int(f.stat().st_mtime)}|{hashlib.md5(json.dumps(s, sort_keys=True).encode()).hexdigest()[:10]}"
        if st["sent"].get(key) == mk:
            continue
        cap = (f"📱 Short {i + 1} ({vid})\n{s.get('title', '')}\n\nSchedule: {s.get('schedule_ist', 'not set')} IST\n\n"
               f"{s.get('description', '')}")
        send_file("sendVideo", "video", f, caption=cap, supports_streaming=True,
                  reply_markup=buttons([("✅ Approve Short", f"sa:{vid}:{i}"), ("✏️ Request changes", f"sr:{vid}:{i}")]))
        st["sent"][key] = mk
        save_state(st)


def scan(st):
    for ch in gates.CHANNELS:
        for vid in gates.videos(ch):
            try:
                if not gates.paused(ch, vid):
                    gates.refresh(ch, vid)
                    for gate in gates.GATES:
                        g = gates.gate(ch, vid, gate)
                        if g.get("status") != "pending":
                            continue
                        key = gates.artifact_key(ch, vid, gate)
                        if not key:
                            continue
                        if key != g.get("key"):  # re-rendered / rewritten while waiting: send the new one
                            gates.set_pending(ch, vid, gate, key)
                        sk = f"g:{ch}:{vid}:{gate}"
                        if st["sent"].get(sk) != key:
                            st["sent"][sk] = key  # first, so a failing send isn't retried every minute (/resend retries)
                            save_state(st)
                            send_gate(ch, vid, gate)
                if ch == "m2m":
                    send_shorts(vid, st)
            except Exception as e:
                traceback.print_exc()
                try:
                    send_text(f"⚠️ Couldn't send {vid} for review: {e}\n/resend {vid} to try again.")
                except Exception:
                    pass
    for jid, j in jobs.finished():
        icon = "✅" if j["status"] == "ok" else "❌"
        try:
            send_text(f"{icon} Job {j['title']} ended ({j['status']}, exit {j.get('rc')}). Last lines:\n\n{jobs.tail(jid, 15)}")
        except Exception:
            traceback.print_exc()


# --- actions: what "next step" / commands start -------------------------------------------
def m2m_has_llm_files(vid: str) -> bool:
    d = VIDEOS / vid
    try:
        n = len(json.loads((d / "outline.json").read_text())["chapters"])
    except Exception:
        return False
    return all((d / "scenes" / f"ch{i:02d}.json").exists() for i in range(1, n + 1)) and (d / "package.json").exists()


def job_next(ch: str, vid: str, after: str) -> str:
    """Start the work that follows an approved gate. Returns a line for the chat."""
    d = gates.vdir(ch, vid)
    rel = d.relative_to(ROOT)
    if after == "topic":
        if ch == "m2m":
            task = (f"Mark2Market video `{vid}`: the topic gate is approved (state.json `topic`, and `topic-proposals.json` "
                    f"`chosen`). Research it and write the full script to channels/mark2market/scripts/{vid}.md following "
                    "docs/mark2market-production-standard.md and the existing scripts in that folder (35–40 min, acts, "
                    "[VERIFY] on every fact Shubham must check). Log the pick in docs/topic-log.md. Then run "
                    f"`.venv/bin/python run.py import {vid} channels/mark2market/scripts/{vid}.md`. Stop there: the script "
                    "gate goes to Shubham.")
        else:
            task = (f"Fallen Crowns video folder `{rel}`: the topic gate is approved (gates.json `topic`, "
                    "`topic-proposals.json` `chosen`). Draft `narration.txt` (about 135 wpm, 40–60 min, numbers written as "
                    "spoken), `factcheck.md` and `visual-plan.md`, and a STATUS.md, as daily-run-prompt-fallen-crowns.md "
                    "step 4 describes. Mark every fact that needs Shubham's check. Log it in docs/topic-log.md. Stop there.")
        return f"🛠 Script job started: {jobs.claude(f'script-{vid}', task, f'script for {vid}')}"
    if after == "script":
        if ch == "m2m":
            if m2m_has_llm_files(vid):
                jid = jobs.start(f"draft-{vid}", [PY, "run.py", "go", vid], f"draft render of {vid}")
            else:
                jid = jobs.claude(f"draft-{vid}", (
                    f"Mark2Market video `{vid}`: the script gate is approved. Run `.venv/bin/python run.py go {vid}`. "
                    "When it stops for a missing LLM file, write it (scenes/chNN.json per prompts/scenes.md for every "
                    "chapter; package.json per prompts/package.md) and run `go` again, until the render and package "
                    "stages are done. Don't run the Dossier build.sh: the draft gate goes to Shubham first."),
                    f"draft render of {vid}")
        else:
            jid = jobs.claude(f"draft-{vid}", (
                f"Fallen Crowns video folder `{rel}`: the script gate is approved. Make the draft: run `sh plates/gen.sh` "
                "in the folder (skip on Antigravity quota) and `style/plates/ink_alpha.py` on new plates, write "
                f"scenes.json if it is missing (see STYLE.md and style/film.js), check with `{PY} {FC_BUILD} {rel} --check`, "
                f"then render `{PY} {FC_BUILD} {rel} --draft`. Update STATUS.md. Don't run a full (non-draft) render."),
                f"draft render of {vid}")
        return f"🛠 Draft job started: {jid}"
    if after == "draft":
        return final_render(ch, vid)
    return "Nothing more to build: uploads go per the week plan." if ch == "m2m" else \
        "Recorded. Fallen Crowns stays gated: the upload.md gates are yours."


def final_render(ch: str, vid: str) -> str:
    d = gates.vdir(ch, vid)
    if ch == "m2m":
        jid = jobs.start(f"final-{vid}", ["sh", "channels/mark2market/dossier/build.sh", vid], f"Dossier build of {vid}")
    else:
        rel = str(d.relative_to(ROOT))
        jid = jobs.start(f"final-{vid}", ["bash", "-c", f'"{PY}" {FC_BUILD} "{rel}" && "{PY}" channels/fallen-crowns/shorts.py "{rel}"'],
                         f"full render of {vid}")
    return f"🎞 Full render started: {jid} (about 1 h+ on this server; you'll get the final gate when it's done)"


def fix_job(ch: str, vid: str, gate: str | None = None) -> str:
    rel = gates.vdir(ch, vid).relative_to(ROOT)
    task = (f"{gates.NAMES[ch]} video `{rel}`: Shubham sent change notes from Telegram"
            + (f" on the {gate} gate" if gate else "") + f". Read `{rel}/review-notes.md` (newest entries first) and make "
            "the changes. Re-render only what changed, staying within approved gates: a draft-stage fix re-runs the draft "
            "render; a final-stage fix re-renders only the changed chapters (M2M: delete dossier/chNN.mp4 and run "
            "`sh channels/mark2market/dossier/build.sh <id> chNN`; FC: build.py re-renders changed chunks). Then add a "
            "line under the note saying what you did.")
    return f"🛠 Fix job started: {jobs.claude(f'fix-{vid}', task, f'fix {vid}')}"


def add_note(ch: str, vid: str, text: str, what: str):
    p = gates.vdir(ch, vid) / "review-notes.md"
    with open(p, "a") as f:
        f.write(f"\n## {datetime.now():%Y-%m-%d %H:%M}: {what} (from Telegram)\n\n{text.strip()}\n")


# --- callbacks --------------------------------------------------------------------------
def on_gate_callback(parts: list[str], st):
    _, c, gc, act, vid, *rest = parts
    ch, gate = CH[c], GT[gc]
    if not gates.vdir(ch, vid).is_dir():
        send_text(f"Unknown video {vid}.")
        return
    if act == "ok":
        what = {"final": "for upload (it goes up per the week plan)" if ch == "m2m" else "as reviewed (no upload gate opens)"}.get(gate, "")
        send_text(f"Approve the {gate} of {vid} {what}?",
                  reply_markup=buttons([("Yes, approve", cb(ch, gate, "oky", vid)), ("Cancel", cb(ch, gate, "no", vid))]))
    elif act == "oky":
        cur = gates.status(ch, vid, gate)
        if cur == "approved":
            send_text(f"{vid}: {gate} was already approved.")
            return
        if cur not in ("pending", "changes"):  # e.g. an old button for a gate that isn't open yet
            send_text(f"{vid}: the {gate} gate isn't open for review yet (next: {gates.next_gate(ch, vid)}).")
            return
        gates.approve(ch, vid, gate)
        nxt = {"topic": "✍️ Write the script now", "script": "🎬 Build the draft now", "draft": "🎞 Start the full render now"}.get(gate)
        send_text(f"✅ {vid}: {gate} approved." + (" Start the next step now, or the nightly run picks it up." if nxt else ""),
                  reply_markup=buttons([(nxt, cb(ch, gate, "nx", vid))]) if nxt else None)
    elif act == "no":
        send_text("Cancelled.")
    elif act == "ch":
        st["awaiting_note"] = {"ch": ch, "vid": vid, "gate": gate}
        save_state(st)
        send_text(f"✏️ Send what to change in {vid} ({gate}) as your next message.")
    elif act == "pk":
        if gates.status(ch, vid, "topic") == "approved":
            send_text(f"{vid}: the topic is already chosen.")
            return
        choice = gates.pick_topic(ch, vid, int(rest[0]))
        send_text(f"✅ {vid}: topic set to “{choice.get('title')}”.",
                  reply_markup=buttons([("✍️ Write the script now", cb(ch, gate, "nx", vid))]))
    elif act == "more":
        rel = gates.vdir(ch, vid).relative_to(ROOT)
        jid = jobs.claude(f"topics-{vid}", (
            f"{gates.NAMES[ch]} video `{rel}`: Shubham wants different topic ideas. Read `{rel}/topic-proposals.json` and "
            f"`{rel}/review-notes.md` if present, then rewrite topic-proposals.json with 3 new options (none of the old ones)."),
            f"new topic ideas for {vid}")
        send_text(f"🔄 Looking for new ideas: {jid}")
    elif act == "nx":
        if gates.status(ch, vid, gate) != "approved":
            send_text(f"{vid}: the {gate} gate isn't approved.")
            return
        send_text(job_next(ch, vid, gate))
    elif act == "fix":
        send_text(fix_job(ch, vid, gate))
    elif act == "fy":
        if gates.status(ch, vid, "draft") != "approved":
            send_text(f"{vid}: approve the draft first.")
            return
        send_text(final_render(ch, vid))


def on_callback(q, st):
    if str(q.get("message", {}).get("chat", {}).get("id")) != CHAT or str(q["from"]["id"]) != CHAT:
        return
    tg("answerCallbackQuery", callback_query_id=q["id"])
    parts = q["data"].split(":")
    if parts[0] == "g":
        on_gate_callback(parts, st)
        return
    # buttons on messages sent before the gates (8 Dec 2026): long-video final review and Shorts
    kind, vid = parts[0], parts[1]
    if not (VIDEOS / vid / "state.json").exists():
        send_text(f"Unknown video {vid}.")
        return
    if kind in ("ap", "apy", "apn", "rj"):
        on_gate_callback(["g", "m", "f", {"ap": "ok", "apy": "oky", "apn": "no", "rj": "ch"}[kind], vid], st)
    elif kind == "sr":
        st["awaiting_note"] = {"ch": "m2m", "vid": vid, "short": int(parts[2])}
        save_state(st)
        send_text(f"✏️ Send what to change in {vid} (Short {int(parts[2]) + 1}) as your next message. The daily run picks it up.")
    elif kind == "sa":
        sj = VIDEOS / vid / "shorts" / "shorts.json"
        data = json.loads(sj.read_text())
        i = int(parts[2])
        data["shorts"][i]["approved"] = True
        data["shorts"][i]["approved_via"] = f"telegram {datetime.now():%Y-%m-%d %H:%M}"
        sj.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        Video(vid).log(f"Short {i + 1} ({data['shorts'][i].get('file')}) approved (Telegram)")
        send_text(f"✅ Short {i + 1} of {vid} approved.")


# --- commands ---------------------------------------------------------------------------
HELP = """Long videos (Mark2Market = m2m, Fallen Crowns = fc)
/new m2m|fc [topic]: new video; Claude proposes topics (around yours if given)
/go <id>: move it forward to its next gate now
/draft <id>: build the draft (needs the script approved)
/final <id>: full render (needs the draft approved; asks first)
/rerender <id> ch05 [ch07]: re-render only those chapters (fc: changed chunks)
/fix <id>: act on review-notes.md now
/pause <id>, /resume <id>: hold a video (nightly runs skip it)
/jobs, /log <job>, /stop <job>: running work
/status: videos, gates, jobs
/schedule [today|tomorrow|week|next-week|month|3d|12h|2w|YYYY-MM-DD [YYYY-MM-DD]]: what's coming up (default 7 days)
/resend <id>: send its open gate and Shorts again
Gates: ✅ approved · ⏳ waiting for you · ✏️ changes asked · · not reached. Nothing here uploads."""


def status_text() -> str:
    lines = []
    for ch in gates.CHANNELS:
        vids = gates.videos(ch)
        lines.append(f"{gates.NAMES[ch]}:" + ("" if vids else " none"))
        for vid in vids:
            extra = ""
            if ch == "m2m":
                done = gates.load(ch, vid).get("done", [])
                extra = f" · stage {done[-1] if done else '—'}"
            lines.append(f"• {vid}: {gates.summary(ch, vid)}{extra}")
    run = jobs.running()
    lines.append("\nJobs: " + (", ".join(f"{j['title']} ({jobs.queued_or_running_text(k).split(' ')[0]})" for k, j in run) if run else "none running"))
    return "\n".join(lines)


def on_message(msg, st):
    if str(msg.get("chat", {}).get("id")) != CHAT:
        return
    text = (msg.get("text") or "").strip()
    if not text:
        return
    if not text.startswith("/"):
        n = st.get("awaiting_note")
        if not n:
            send_text("Use the buttons, or /help for commands.")
            return
        ch = n.get("ch", "m2m")
        if "short" in n:
            add_note(ch, n["vid"], text, f"Short {n['short'] + 1}")
            Video(n["vid"]).log(f"review note from Telegram (Short {n['short'] + 1}) saved to review-notes.md")
            send_text(f"📝 Saved to {n['vid']}/review-notes.md. The next daily run will act on it.")
        else:
            gate = n.get("gate", "final")
            add_note(ch, n["vid"], text, f"{gate} gate")
            if gate != "topic" or gates.status(ch, n["vid"], "topic") != "approved":
                gates.request_changes(ch, n["vid"], gate)
            send_text(f"📝 Saved to {n['vid']}/review-notes.md. Fix it now, or the nightly run will.",
                      reply_markup=buttons([("🛠 Fix now", cb(ch, gate, "fix" if gate != "topic" else "more", n["vid"]))]))
        st["awaiting_note"] = None
        save_state(st)
        return
    cmd, *args = text.split()
    cmd = cmd.split("@")[0].lower()
    if cmd in ("/help", "/start"):
        send_text(HELP)
        return
    if cmd == "/status":
        send_text(status_text())
        return
    if cmd == "/schedule":
        try:
            send_text(schedule.render(args))
        except ValueError as e:
            send_text(f"{e}\nDefault: next 7 days.")
        return
    if cmd == "/jobs":
        rec = jobs.recent()
        send_text("Recent jobs:\n" + "\n".join(f"• {k}: {j['title']}, {j['status'] if j['status'] != 'running' else jobs.queued_or_running_text(k)}"
                                              for k, j in rec) if rec else "No jobs yet.")
        return
    if cmd in ("/log", "/stop"):
        jid = jobs.find(args[0]) if args else (jobs.running()[-1][0] if jobs.running() else None)
        if not jid:
            send_text(f"Usage: {cmd} <job id or part of it>. /jobs lists them.")
        elif cmd == "/log":
            send_text(f"{jid}:\n\n{jobs.tail(jid, 30)}")
        else:
            send_text(f"⏹ Stopped {jid}." if jobs.stop(jid) else f"{jid} isn't running.")
        return
    if cmd == "/new":
        if not args or args[0] not in ("m2m", "fc"):
            send_text("Usage: /new m2m|fc [topic idea]")
            return
        ch, topic = args[0], " ".join(args[1:])
        vid = gates.new_video(ch, topic)
        rel = gates.vdir(ch, vid).relative_to(ROOT)
        guide = ("docs/mark2market-production-standard.md and what has worked on the channel" if ch == "m2m"
                 else "channels/fallen-crowns/STYLE.md and channel.yaml (empires and collapses)")
        jid = jobs.claude(f"topics-{vid}", (
            f"New {gates.NAMES[ch]} long video, folder `{rel}`. Write `{rel}/topic-proposals.json` with 3 options"
            + (f" built around Shubham's idea: “{topic}” (different angles on it)" if topic else
               ", researched from current trends") + f". Fit the channel ({guide}); check docs/topic-log.md for repeats. "
            "Write only the proposals: the topic gate goes to Shubham."), f"topic ideas for {vid}")
        send_text(f"🆕 {vid} created. Topic ideas coming ({jid}).")
        return
    if not args:
        send_text(f"Usage: {cmd} <video id>. /status lists them.")
        return
    vid = args[0]
    ch = which_channel(vid)
    if not ch:
        send_text(f"Unknown video {vid}. /status lists them.")
        return
    if cmd == "/resend":
        for k in [k for k in st["sent"] if k.startswith((f"g:{ch}:{vid}:", f"short:{vid}:")) or k == vid]:
            st["sent"].pop(k)
        save_state(st)
        send_text(f"Re-sending {vid}…")
    elif cmd == "/pause":
        gates.set_paused(ch, vid, True)
        send_text(f"⏸ {vid} paused. Nightly runs and /go skip it until /resume {vid}.")
    elif cmd == "/resume":
        gates.set_paused(ch, vid, False)
        send_text(f"▶️ {vid} resumed.")
    elif gates.paused(ch, vid):
        send_text(f"{vid} is paused. /resume {vid} first.")
    elif cmd == "/go":
        nxt = gates.next_gate(ch, vid)
        if nxt and gates.status(ch, vid, nxt) == "pending":
            send_text(f"{vid} is waiting for you at the {nxt} gate. /resend {vid} to see it again.")
            return
        rel = gates.vdir(ch, vid).relative_to(ROOT)
        jid = jobs.claude(f"go-{vid}", (
            f"{gates.NAMES[ch]} video `{rel}`: move it forward now to its next gate ({nxt or 'all gates approved'}). "
            "Do only the work that gate needs, as the nightly run would, and act on unanswered review-notes.md entries first."),
            f"move {vid} forward")
        send_text(f"🛠 Started: {jid}")
    elif cmd == "/draft":
        if gates.status(ch, vid, "script") != "approved":
            send_text(f"{vid}: approve the script first.")
        else:
            send_text(job_next(ch, vid, "script"))
    elif cmd == "/final":
        if gates.status(ch, vid, "draft") != "approved":
            send_text(f"{vid}: approve the draft first.")
        else:
            send_text(f"Start the full render of {vid}? It takes about 1 h+ and holds the render lock.",
                      reply_markup=buttons([("Yes, render", cb(ch, "draft", "fy", vid)), ("Cancel", cb(ch, "draft", "no", vid))]))
    elif cmd == "/rerender":
        if gates.status(ch, vid, "draft") != "approved":
            send_text(f"{vid}: approve the draft first.")
            return
        chs = [a.lower() for a in args[1:] if a.lower().startswith("ch") and a[2:].isdigit()]
        if ch == "m2m":
            if not chs:
                send_text("Usage: /rerender <id> ch05 [ch07 …]")
                return
            for c in chs:
                (VIDEOS / vid / "dossier" / f"{c}.mp4").unlink(missing_ok=True)
            jid = jobs.start(f"rerender-{vid}", ["sh", "channels/mark2market/dossier/build.sh", vid, *chs], f"re-render {vid} {' '.join(chs)}")
        else:
            rel = str(gates.vdir(ch, vid).relative_to(ROOT))
            jid = jobs.start(f"rerender-{vid}", [PY, FC_BUILD, rel], f"re-render changed chunks of {vid}")
        send_text(f"🎞 Started: {jid}")
    elif cmd == "/fix":
        send_text(fix_job(ch, vid))
    else:
        send_text("Unknown command. /help")


def main():
    if not TOKEN or not CHAT:
        sys.exit("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env")
    st = load_state()
    print(f"telegram bot up ({'local server ' + BASE if LOCAL else 'cloud API, 50 MB cap'})", flush=True)
    last_scan = 0.0
    while True:
        try:
            ups = tg("getUpdates", offset=st["offset"], timeout=25, allowed_updates=["message", "callback_query"],
                     http_timeout=40)
            for u in ups:
                st["offset"] = u["update_id"] + 1
                save_state(st)
                try:
                    if "callback_query" in u:
                        on_callback(u["callback_query"], st)
                    elif "message" in u:
                        on_message(u["message"], st)
                except Exception as e:
                    traceback.print_exc()
                    send_text(f"⚠️ {e}")
            if time.time() - last_scan > 60 or ups:
                scan(st)
                last_scan = time.time()
        except requests.RequestException as e:
            print("network:", e, flush=True)
            time.sleep(10)
        except Exception:
            traceback.print_exc()
            time.sleep(10)


if __name__ == "__main__":
    main()
