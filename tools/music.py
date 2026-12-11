#!/usr/bin/env python3
"""Music library CLI (pipeline/music.py): find the right background track for a scene, film or Short.

  python tools/music.py index [--remeasure]          scan assets/music (and inbox/<source>/), measure new tracks
  python tools/music.py find <channel> [--mood tense,somber] [--energy low|mid|high|rising|falling|0.7]
                              [--feel "war drums, low strings"] [--seconds 45] [--n 5] [--kind bed|stinger] [--all]
                                                     ranked tracks this channel may use, one line each
  python tools/music.py show <track-id>              everything the catalog knows about one track, energy curve drawn
  python tools/music.py tag <track-id> [--moods a,b] [--tags "x, y"] [--description "..."] [--credit "..."]
                              [--cleared a,b|*]      write the words an agent or the owner gave a track
  python tools/music.py list [<channel>] [--status pending|approved|rejected]   the catalog, or what a channel may use
  python tools/music.py gaps <channel>               mood x energy cells with fewer than 2 usable tracks: what to source next
  python tools/music.py clip <track-id> [--start S] [--seconds 20]   short MP3 preview in /tmp for a listen
  python tools/music.py generate <channel> [--mood m] [--energy e] [--feel "..."] [--seconds 90] [--n 3]
                              [--gaps [--max 4]] [--dry]   queue ACE-Step takes on the RunPod GPU (pipeline/musicgen.py);
                                                     they come back as pending tracks for the owner to approve

Agents: before writing a `music` need into scenes/moods.json, a film's scenes.json or a Short, run `find` with the
scene's mood and feel, read the 5 lines, and either write the need or the chosen track id.
Approving pending tracks is the owner's (dashboard: Music). This tool never approves.
"""
import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import music as M  # noqa: E402


def line(t, sc=None, why=()):
    e = t.get("energy")
    head = f"{sc:6.2f}  " if sc is not None else ""
    return (f"{head}{t['id']:<52} {t.get('duration', 0):5.0f}s {t.get('bpm') or '?':>3}bpm "
            f"E{e if e is not None else '?':<4} {t.get('shape', ''):<7} {','.join(t.get('moods', [])):<18} "
            f"[{t.get('source')}/{t.get('status')}] {t.get('description') or ', '.join(t.get('tags', []) + t.get('auto_tags', []))[:70]}"
            + (f"  <- {'; '.join(why)}" if why else ""))


def spark(curve):
    bars = " ▁▂▃▄▅▆▇█"
    return "".join(bars[min(8, int(c * 8.99))] for c in curve)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("index"); p.add_argument("--remeasure", action="store_true")
    p = sub.add_parser("find"); p.add_argument("channel")
    p.add_argument("--mood"); p.add_argument("--energy"); p.add_argument("--feel"); p.add_argument("--seconds", type=float)
    p.add_argument("--n", type=int, default=5); p.add_argument("--kind", default="bed")
    p.add_argument("--all", action="store_true", help="ignore the channel's recent-use window")
    p = sub.add_parser("show"); p.add_argument("id")
    p = sub.add_parser("tag"); p.add_argument("id")
    for k in ("moods", "tags", "description", "credit", "cleared", "title", "artist", "url"):
        p.add_argument("--" + k)
    p = sub.add_parser("list"); p.add_argument("channel", nargs="?"); p.add_argument("--status")
    p = sub.add_parser("gaps"); p.add_argument("channel")
    p = sub.add_parser("generate"); p.add_argument("channel")
    p.add_argument("--mood"); p.add_argument("--energy"); p.add_argument("--feel"); p.add_argument("--seconds", type=float, default=90)
    p.add_argument("--n", type=int, default=3); p.add_argument("--gaps", action="store_true"); p.add_argument("--max", type=int, default=4)
    p.add_argument("--dry", action="store_true", help="print the prompts, queue nothing")
    p = sub.add_parser("clip"); p.add_argument("id"); p.add_argument("--start", type=float); p.add_argument("--seconds", type=float, default=20)
    o = ap.parse_args()

    if o.cmd == "index":
        cat = M.index(remeasure=o.remeasure)
        st = {}
        for t in cat["tracks"]:
            st[t["status"]] = st.get(t["status"], 0) + 1
        print(f"{len(cat['tracks'])} tracks:", st)
        return
    if o.cmd == "find":
        need = {}
        if o.mood: need["mood"] = [m.strip() for m in o.mood.split(",")]
        if o.energy: need["energy"] = float(o.energy) if o.energy.replace(".", "").isdigit() else o.energy
        if o.feel: need["feel"] = o.feel
        res = M.find(o.channel, need, o.seconds, n=o.n, kind=o.kind, fresh=not o.all)
        if not res:
            sys.exit(f"no usable track for {o.channel}: check `tools/music.py gaps {o.channel}` and sources.yaml clearance")
        for sc, t, why in res:
            print(line(t, sc, why))
        return
    if o.cmd == "generate":
        from pipeline import musicgen as G
        if o.gaps:
            needs = G.gap_needs(o.channel, o.max)
            if o.feel:
                needs = [{**n, "feel": o.feel} for n in needs]
        else:
            if not o.mood:
                sys.exit("give --mood (and --energy / --feel), or --gaps")
            need = {"mood": [m.strip() for m in o.mood.split(",")]}
            if o.energy: need["energy"] = o.energy
            if o.feel: need["feel"] = o.feel
            needs = [need]
        if not needs:
            sys.exit(f"{o.channel}: no gaps to fill")
        for n in needs:
            cap, bpm = G.caption(n, o.channel)
            print(f"{o.n} x {o.seconds:.0f}s  bpm {bpm or 'auto'}  {cap}")
        if o.dry:
            return
        jid = G.request(o.channel, needs, o.seconds, o.n)
        print(f"queued {jid}: runs on the RunPod GPU pod; the takes come back as pending tracks (dashboard: Music)")
        return
    cat = M.load(); ids = M.by_id(cat)
    if o.cmd in ("show", "tag", "clip") and o.id not in ids:
        sys.exit(f"unknown track {o.id!r}: `tools/music.py list` shows ids")
    if o.cmd == "show":
        t = ids[o.id]
        for k, v in t.items():
            if not k.startswith("_") and k != "energy_curve":
                print(f"{k:>16}: {v}")
        print(f"{'energy curve':>16}: {spark(t.get('energy_curve', []))}  ({t.get('curve_step', 2)} s per bar)")
        print(f"{'cleared for':>16}: " + ", ".join(c.slug for c in __import__('pipeline.channels', fromlist=['x']).load_all()
                                                 if M.cleared(t, c.slug)))
        return
    if o.cmd == "tag":
        t = ids[o.id]
        if o.moods is not None: t["moods"] = [m.strip() for m in o.moods.split(",") if m.strip()]
        if o.tags is not None: t["tags"] = [m.strip() for m in o.tags.split(",") if m.strip()]
        if o.cleared is not None: t["cleared_channels"] = "*" if o.cleared == "*" else [c.strip() for c in o.cleared.split(",")]
        for k in ("description", "credit", "title", "artist", "url"):
            if getattr(o, k) is not None: t[k] = getattr(o, k)
        M.save(cat); print(line(t))
        return
    if o.cmd == "list":
        pool = M.usable(o.channel) + M.usable(o.channel, "stinger") if o.channel else cat["tracks"]
        for t in pool:
            if not o.status or t.get("status") == o.status:
                print(line(t))
        return
    if o.cmd == "gaps":
        pool = M.usable(o.channel)
        moods = M.channel_rules(o.channel).get("moods") or sorted({m for t in cat["tracks"] for m in t.get("moods", [])})
        bands = {"low": (0, .35), "mid": (.35, .65), "high": (.65, 1.01)}
        print(f"{o.channel}: {len(pool)} usable beds. Cells with fewer than 2 (mood x energy):")
        for m in moods:
            row = []
            for b, (lo, hi) in bands.items():
                k = sum(1 for t in pool if m in t.get("moods", []) and lo <= (t.get("energy") or 0) < hi)
                row.append(f"{b}={k}" + ("  <- source" if k < 2 else ""))
            print(f"  {m:<12} " + " | ".join(row))
        return
    if o.cmd == "clip":
        t = ids[o.id]
        s = o.start if o.start is not None else M.best_start(t)
        out = Path("/tmp") / f"music-{o.id}-{int(s)}.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-t", str(o.seconds), "-i", str(M.path(t)),
                        "-af", f"afade=t=out:st={o.seconds - 1}:d=1", str(out)], check=True)
        print(out)


if __name__ == "__main__":
    main()
