"""Telegram notifier: tells Shubham when something waits for him on the dashboard. Notifications only.

Since 10 Dec 2026 (Shubham: "remove telegram all together, just use it for notifications, keep things on the
dashboard") every decision and command lives on the dashboard (tools/dashboard/server.py, tools/actions.py):
approve / request changes / pick a topic, start the next step, Fix now, Full render, Re-render, New video, Shorts,
the render queue. This process only:
  - opens gates whose artifact is ready (gates.refresh / set_pending: pipeline logic, so it must keep running) and
    sends one text line with the dashboard link per newly opened gate;
  - sends one line per batch of new Shorts waiting for review;
  - reports dashboard jobs that ended (tools/jobs.finished).
No buttons, no commands, no media (videos/photos/files never go to Telegram). Any message sent to the bot gets one
reply pointing to the dashboard.
Since 12 Dec 2026 (Shubham: "communicate with me using telegrams for approval and updates") a text message from the
owner's chat is also kept for the operator (Claude) in logs/telegram-inbox.jsonl, read at its next check-in. A message
is never an approval: approvals stay on the dashboard.
Runs on the render server as systemd service m2m-telegram-bot (tools/server/m2m-telegram-bot.service).
.env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, optional TELEGRAM_API_BASE.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

import jobs  # noqa: E402
from pipeline import gates  # noqa: E402
from pipeline import shorts as manifest  # noqa: E402

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT = str(os.environ.get("TELEGRAM_CHAT_ID", ""))
BASE = os.environ.get("TELEGRAM_API_BASE", "").rstrip("/")
API = f"{BASE or 'https://api.telegram.org'}/bot{TOKEN}"
STATE_FILE = ROOT / "logs" / "telegram_bot_state.json"
DASH_URL = "https://dash.216-48-183-238.sslip.io"  # tools/dashboard/build.py, served by Caddy (docs/server.md)
EMOJI = gates.EMOJI     # live views of the channel registry: a new channel needs no restart
SLUG = gates.SLUGS
SCAN_S = 60
SAMPLE_PING_H = 6
ONLY_DASH = f"Telegram only sends notifications now. Approve, comment and start work on the dashboard: {DASH_URL}"
INBOX = ROOT / "logs" / "telegram-inbox.jsonl"   # owner messages for the operator (Claude), read at its check-ins
NOTED = f"Noted for Claude: it reads this at its next check-in. Approvals still happen on the dashboard: {DASH_URL}"


def keep_for_operator(msg: dict):
    """Append one owner message to the operator inbox (text or caption only; media is never fetched)."""
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "message_id": msg.get("message_id"),
           "text": msg.get("text") or msg.get("caption") or "", "read": False}
    INBOX.parent.mkdir(parents=True, exist_ok=True)
    with INBOX.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# --- Telegram API ---------------------------------------------------------------
def tg(method: str, http_timeout: int = 60, **params):
    data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items() if v is not None}
    r = requests.post(f"{API}/{method}", data=data, timeout=http_timeout)
    out = r.json()
    if not out.get("ok"):
        raise RuntimeError(f"{method}: {out.get('description')}")
    return out["result"]


def send_text(text: str):
    for i in range(0, max(len(text), 1), 4000):  # Telegram message cap is 4096
        tg("sendMessage", chat_id=CHAT, text=text[i:i + 4000], disable_web_page_preview=True)


def link(ch: str, tab: str = "pipeline") -> str:
    return f"{DASH_URL}/#channels/{SLUG.get(ch, '')}/{tab}"


# --- state (what was already announced) -------------------------------------------
def load_state():
    try:
        st = json.loads(STATE_FILE.read_text())
    except Exception:
        st = {}
    st.setdefault("offset", 0)
    st.setdefault("sent", {})
    st.pop("awaiting_note", None)
    return st


def save_state(st):
    STATE_FILE.parent.mkdir(exist_ok=True)
    STATE_FILE.write_text(json.dumps(st, indent=2))


# --- notifications ------------------------------------------------------------------
def verify_count(files: list[Path]) -> int:
    n = 0
    for f in files:
        if f.suffix in (".md", ".txt"):
            n += sum(1 for line in f.read_text(errors="ignore").splitlines()
                     if "[VERIFY" in line.upper() and "lines marked [verify]" not in line.lower())
    return n


def gate_line(ch: str, vid: str, gate: str) -> str:
    head = f"{EMOJI.get(ch, '📺')} {gates.NAMES[ch]} · {vid}: {gate.upper()} gate ({gates.order(ch).index(gate) + 1}/{len(gates.order(ch))}) is waiting for you"
    extra = ""
    files = gates.artifact(ch, vid, gate) or []
    if gate == "topic":
        try:
            n = len(json.loads(files[0].read_text()).get("options", []))
            extra = f"\n{n} topic options to pick from."
        except Exception:
            pass
    elif gate == "script":
        words = sum(len(f.read_text(errors="ignore").split()) for f in files
                    if f.suffix in (".md", ".txt") and f.name != "factcheck.md")
        v = verify_count(files)
        extra = f"\nScript: {words:,} words (~{words / 140:.0f} min spoken)" + (f", {v} [VERIFY] lines to check." if v else ".")
    elif gate == "direction":
        extra = "\nDirection pack ready: pick the hook and the title, check the key scenes. Nothing long is rendered before this."
    elif gate == "draft":
        extra = "\nDraft render ready to watch."
    elif gate == "final":
        extra = "\nFinal render ready: approving it allows the upload."
    return f"{head}.{extra}\n{link(ch)}"


def pending_shorts(st) -> list[tuple]:
    """Rendered, unapproved Shorts not yet announced in this version (same keys as the old bot, so nothing repeats)."""
    out = []
    for ch in gates.CHANNELS:
        for vid in gates.videos(ch) + [manifest.RADAR]:
            vdir = gates.vdir(ch, vid)
            if not vdir.is_dir() or (vid != manifest.RADAR and gates.paused(ch, vid)):
                continue
            for i, s in manifest.pending(vdir):
                f = vdir / "shorts" / s["file"]
                if not f.exists():
                    continue
                key = f"short:{ch}:{vid}:{s['file']}" if ch != "m2m" else f"short:{vid}:{s['file']}"
                mk = f"{int(f.stat().st_mtime)}|{hashlib.md5(json.dumps(s, sort_keys=True).encode()).hexdigest()[:10]}"
                if st["sent"].get(key) != mk:
                    out.append((ch, key, mk, bool(s.get("sample"))))
    return out


def scan(st):
    for ch in gates.CHANNELS:
        for vid in gates.videos(ch):
            try:
                if gates.paused(ch, vid):
                    continue
                gates.refresh(ch, vid)
                for gate in gates.GATES:
                    g = gates.gate(ch, vid, gate)
                    if g.get("status") != "pending":
                        continue
                    key = gates.artifact_key(ch, vid, gate)
                    if not key:
                        continue
                    if key != g.get("key"):  # re-rendered / rewritten while waiting
                        gates.set_pending(ch, vid, gate, key)
                    sk = f"g:{ch}:{vid}:{gate}"
                    if st["sent"].get(sk) != key:
                        st["sent"][sk] = key  # first, so a failing send isn't retried every minute
                        save_state(st)
                        send_text(gate_line(ch, vid, gate))
            except Exception as e:
                traceback.print_exc()
                try:
                    send_text(f"⚠️ Couldn't open the gate of {vid}: {e}")
                except Exception:
                    pass
    try:
        todo = pending_shorts(st)
        real = [t for t in todo if not t[3]]
        # filler samples (tools/filler.py, up to ~12 a day): one summary line at most every SAMPLE_PING_H
        due = time.time() - st.get("sample_ping", 0) > SAMPLE_PING_H * 3600
        samples = [t for t in todo if t[3]] if due else []
        for group, label in ((real, "📱 New Shorts to review"), (samples, "🧪 New sample Shorts (filler) to look at")):
            if not group:
                continue
            for ch, key, mk, _ in group:
                st["sent"][key] = mk
            if group is samples:
                st["sample_ping"] = time.time()
            save_state(st)
            by = {}
            for ch, *_ in group:
                by[ch] = by.get(ch, 0) + 1
            send_text(f"{label}: " + ", ".join(f"{gates.NAMES[c]} {n}" for c, n in by.items())
                      + "\n" + "\n".join(link(c, "shorts") for c in by))
    except Exception:
        traceback.print_exc()
    for jid, j in jobs.finished():
        icon = "✅" if j["status"] == "ok" else "❌"
        try:
            send_text(f"{icon} {j['title']}: {j['status']}" + (f" (exit {j.get('rc')})" if j["status"] != "ok" else "")
                      + f"\nLog: {DASH_URL}/#queue")
        except Exception:
            traceback.print_exc()


def answer_updates(st):
    """Anything sent to the bot (a message, an old button) gets one pointer to the dashboard."""
    ups = tg("getUpdates", offset=st["offset"], timeout=25, allowed_updates=["message", "callback_query"], http_timeout=40)
    for u in ups:
        st["offset"] = u["update_id"] + 1
        save_state(st)
        try:
            if "callback_query" in u:
                q = u["callback_query"]
                tg("answerCallbackQuery", callback_query_id=q["id"], text="Buttons are retired: use the dashboard.")
                if str(q.get("from", {}).get("id")) == CHAT:
                    send_text(ONLY_DASH)
            elif "message" in u and str(u["message"].get("chat", {}).get("id")) == CHAT:
                m = u["message"]
                if (m.get("text") or m.get("caption") or "").strip():
                    keep_for_operator(m)
                    send_text(NOTED)
                else:
                    send_text(ONLY_DASH)
        except Exception:
            traceback.print_exc()


def main():
    if not TOKEN or not CHAT:
        sys.exit("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env")
    st = load_state()
    save_state(st)
    print("telegram notifier up (notifications only)", flush=True)
    last_scan = 0.0
    while True:
        try:
            answer_updates(st)   # long-polls up to 25 s
            if time.time() - last_scan > SCAN_S:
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
