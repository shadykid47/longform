#!/usr/bin/env python3
"""Owner feedback log (pipeline/feedback.py): channels/<slug>/feedback.jsonl.

  python tools/feedback.py recent <slug> [N]                    the last N entries (default 30): read these before writing
  python tools/feedback.py open <slug>                          requests nobody has answered yet
  python tools/feedback.py add <slug> <video> <item> <note...>  record a request by hand (dashboard actions do it themselves)
  python tools/feedback.py done <slug> <video> <item> <what changed...>   record what a rebuild changed in answer
  python tools/feedback.py seed <slug>                          backfill from shorts.json changes_requested, review-notes.md and
                                                                logs/telegram-inbox.jsonl (idempotent)
  python tools/feedback.py propose <slug>                       draft playbook change proposals from the log into
                                                                channels/<slug>/feedback-proposals.md (pending, for the owner; never edits the playbook)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import channels, feedback  # noqa: E402

NOTE_RE = re.compile(r"^## (\d{4}-\d\d-\d\d \d\d:\d\d): (.+?)(?: \(from the dashboard\))?\s*$")
# owner Telegram messages that ask for a change to the product (kept by hand: ids from logs/telegram-inbox.jsonl).
# channel "" = all channels
TELEGRAM_REQUESTS = {
    454: ("", "all", "Shorts", "multiple looks per Short, he picks one or gives changes; learn from his change requests"),
    456: ("", "all", "dashboard", "show the key scenes on the dashboard as pictures, a file path is useless"),
    466: ("", "all", "Shorts", "there is no background music in Shorts"),
    439: ("fallen-crowns", "_radar", "Shorts", "the look comic-history is not in the channel palette and builds fail: add it"),
    441: ("fallen-crowns", "_radar", "Shorts", "the same for midcentury-toon"),
}


def seed(slug: str) -> int:
    c = channels.get(slug)
    n = 0

    norm = lambda t: " ".join(str(t).split())[:feedback.NOTE_MAX]
    texts = {(e.get("video"), norm(e.get("note", ""))) for e in feedback.load(c.slug)}

    def add(at, video, item, note, via):
        nonlocal n
        # the owner's text vs what an agent wrote under it ("Done 2026-12-12 08:55: ...", "Done (13 Dec HH:MM): ...")
        paras = [x for x in re.split(r"\n\s*\n", note.strip()) if x.strip()]
        ask = [x for x in paras if not re.match(r"(?i)done\b", x.strip())]
        did = [x.strip() for x in paras if re.match(r"(?i)done\b", x.strip())]
        note = "\n\n".join(ask)
        if not note or (video, norm(note)) in texts:
            return
        feedback.request(c.slug, video, item, note, via=via, at=at)
        texts.add((video, norm(note)))
        n += 1
        for d in did:
            m = re.match(r"(?i)done\s*\(?(\d{4}-\d\d-\d\d \d\d:\d\d)?", d)
            feedback.done(c.slug, video, item, re.sub(r"^(?i:done)\W*(?:\d{4}-\d\d-\d\d \d\d:\d\d|\([^)]*\))?\s*:?\s*", "", d, count=1), via="seed", at=(m.group(1) if m and m.group(1) else at))

    for vd in sorted(p for p in c.videos_dir.iterdir() if p.is_dir()) if c.videos_dir.is_dir() else []:
        rn = vd / "review-notes.md"
        if rn.exists():                                  # every dashboard note (a request, or a plain note)
            parts = re.split(r"(?m)^(?=## \d{4}-\d\d-\d\d \d\d:\d\d: )", rn.read_text())
            for blk in parts:
                head, _, body = blk.partition("\n")
                m = NOTE_RE.match(head.strip())
                if m and body.strip():
                    add(m.group(1), vd.name, m.group(2), body, "dashboard")
        sj = vd / "shorts" / "shorts.json"
        if sj.exists():
            try:
                items = json.loads(sj.read_text()).get("shorts", [])
            except ValueError:
                items = []
            for s in items:
                ch = s.get("changes_requested")
                if isinstance(ch, dict) and ch.get("note"):
                    add(ch.get("at") or "", vd.name, f"Short ({s.get('id')})", ch["note"], "dashboard")
    inbox = ROOT / "logs" / "telegram-inbox.jsonl"
    if inbox.exists():
        for line in inbox.read_text().splitlines():
            try:
                m = json.loads(line)
            except ValueError:
                continue
            spec = TELEGRAM_REQUESTS.get(m.get("message_id"))
            if spec and spec[0] in ("", c.slug):
                add(str(m.get("ts", ""))[:16], spec[1], spec[2], str(m.get("text", "")), f"telegram #{m['message_id']}")
    return n


PROPOSAL_HEAD = """# Feedback proposals: {slug}

Drafted by `tools/feedback.py propose` from `channels/{slug}/feedback.jsonl`. **Pending: nothing here is in the playbook.**
The owner approves a proposal on the dashboard (Channels, Playbook) before any of it is applied; the playbook (`bible/`) is never edited from this file.

"""


def propose(slug: str) -> Path:
    c = channels.get(slug)
    es = feedback.load(c.slug)
    reqs = [e for e in es if e.get("kind") == "request"]
    answered = {(e.get("video"), e.get("item")) for e in es if e.get("kind") == "done"}
    themes = {"visuals": r"visual|look|monoton|catchy|boring|basic|picture|animation|style|design|scene",
              "sound": r"music|audio|voice|narrat|sound|loud",
              "story": r"story|script|hook|title|fact|number|claim",
              "dashboard": r"dashboard|stream|show the|button|page|schedul"}
    lines = [PROPOSAL_HEAD.format(slug=c.slug)]
    if not reqs:
        lines.append("No owner requests in the log yet.\n")
    n = 0
    for name, pat in themes.items():
        hit = [e for e in reqs if re.search(pat, e.get("note", ""), re.I)]
        if not hit:
            continue
        n += 1
        lines.append(f"## Proposal {n}: {name} (pending)\n")
        lines.append("Evidence (the owner's words, newest last):\n")
        for e in hit[-8:]:
            lines.append(f"- {e['at']} {e.get('video')}/{e.get('item')}" + (" (answered)" if (e.get("video"), e.get("item")) in answered else " (open)")
                         + f": \"{' '.join(e['note'].split())[:240]}\"")
        lines.append("")
        lines.append("Proposed rule for the playbook (draft for the owner to accept, edit or reject): " + {
            "visuals": "In `bible/shorts.md` and `bible/animation.md`: every Short is built in three looks from the palette and the owner picks one; "
                       "a picture change every 3-5 s with motion on every shot and characters or objects acting out each line; no static charts or text cards.",
            "sound": "In `bible/rules.yaml` music and `bible/narration.md`: every Short has a cleared background bed under the voice; check the mix before review.",
            "story": "In `bible/shorts.md`: keep the hook and numbers exactly as sourced; the owner's story notes win over the batch's default shape.",
            "dashboard": "Not a playbook rule: a dashboard request, to be passed to the operator.",
        }[name] + "\n")
    p = c.dir / "feedback-proposals.md"
    p.write_text("\n".join(lines))
    return p


def main(a: list[str]) -> int:
    if len(a) >= 2 and a[0] == "recent":
        print(feedback.text(a[1], int(a[2]) if len(a) > 2 else 30)); return 0
    if len(a) >= 2 and a[0] == "open":
        for e in feedback.open_requests(a[1]):
            print(f"{e['at']} {e.get('video')}/{e.get('item')}: {e.get('note')}")
        return 0
    if len(a) >= 5 and a[0] in ("add", "done"):
        fn = feedback.request if a[0] == "add" else feedback.done
        print(json.dumps(fn(a[1], a[2], a[3], " ".join(a[4:]), via="cli"), ensure_ascii=False)); return 0
    if len(a) == 2 and a[0] == "seed":
        print(f"{seed(a[1])} entries added"); return 0
    if len(a) == 2 and a[0] == "propose":
        print(propose(a[1])); return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
