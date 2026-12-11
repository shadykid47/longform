#!/usr/bin/env python3
"""Long-form YouTube pipeline runner.

  python run.py new "Topic text"          create a video folder for a topic
  python run.py import <id> script.md     use a finished script (skips research/outline/script)
                    [--chapters N]        only the first N chapters (pilot)
  python run.py go <id>                   run all remaining stages (stops before upload until approved)
  python run.py go <id> --from scenes     re-run from a stage onward
  python run.py stage <id> <stage>        run a single stage
  python run.py approve <id>              mark reviewed; next `go` uploads
Gates (pipeline/gates.py, approved in Telegram): research/outline/script need `topic`, tts needs `script`;
the Dossier build needs `draft`. `go` stops with a log line at a closed gate. Test ids (test-*, pilot-*) skip gates.
  python run.py next                      take next topic from topics.txt and run it (for launchd)
  python run.py status                    list videos and their progress
"""
import argparse, re, sys, traceback
from datetime import date
from pipeline.core import CHANNEL_DIR, ROOT, STAGES, Video
from pipeline import gates
from pipeline.macnarr import WaitingForMac
from pipeline.stages import writing, audio, align, visuals, render, publish, importer

FUNCS = {"research": writing.research, "outline": writing.outline, "script": writing.script,
         "tts": audio.tts, "align": align.align, "scenes": visuals.scenes, "assets": visuals.assets,
         "render": render.render, "package": publish.package, "upload": publish.upload}


def new(topic: str) -> Video:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:40]
    v = Video(f"{date.today():%Y%m%d}-{slug}")
    v.state["topic"] = topic
    v.log(f"created for topic: {topic}")
    return v


# Telegram gates (pipeline/gates.py): the stage on the left needs the gate on the right approved.
NEEDS = {"research": "topic", "outline": "topic", "script": "topic", "tts": "script"}


def go(v: Video, start: str | None = None):
    if gates.paused("m2m", v.id):
        v.log("paused from Telegram: /resume to continue"); return
    if start:
        v.state["done"] = v.state["done"][:0] if start == STAGES[0] else [s for s in v.state["done"] if STAGES.index(s) < STAGES.index(start)]
    for st in STAGES:
        if st in v.state["done"]:
            continue
        if st == "upload" and not v.state.get("approved"):
            v.log("waiting for approval before upload"); return
        if st in NEEDS:
            try:
                gates.require("m2m", v.id, NEEDS[st])
                if st == "tts":
                    gates.require_long("m2m", v.id)   # direction gate + approved playbook, when the channel uses them
            except gates.GateClosed as e:
                v.log(str(e)); publish.notify(f"⏸ {e}"); return
        v.log(f"stage {st} starting")
        from pipeline import renderq  # live progress for the dashboard
        renderq.progress(v.dir, f"stage {st}", STAGES.index(st), len(STAGES), "stages")
        try:
            FUNCS[st](v)
        except WaitingForMac as e:   # narration queued for the Mac (pipeline/macnarr.py): not a failure
            v.log(str(e)); return
        except Exception as e:
            v.log(f"stage {st} FAILED: {e}")
            publish.notify(f"{v.id}: stage {st} failed: {e}")
            traceback.print_exc(); sys.exit(1)
        v.mark_done(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "import", "go", "stage", "approve", "next", "status"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--from", dest="start", choices=STAGES)
    ap.add_argument("--chapters", type=int)
    a = ap.parse_args()
    if a.cmd == "new":
        print(new(" ".join(a.args)).id)
    elif a.cmd == "import":
        importer.import_script(Video(a.args[0]), a.args[1], a.chapters)
    elif a.cmd == "go":
        go(Video(a.args[0]), a.start)
    elif a.cmd == "stage":
        v = Video(a.args[0])
        if a.args[1] in NEEDS:
            gates.require("m2m", v.id, NEEDS[a.args[1]])  # raises GateClosed with the reason
            if a.args[1] == "tts":
                gates.require_long("m2m", v.id)
        FUNCS[a.args[1]](v); v.mark_done(a.args[1])
    elif a.cmd == "approve":
        sys.exit(f"{a.args[0]}: approval is on the dashboard (final gate). `run.py approve` no longer sets it: "
                 "it skipped the gate, and upload now checks the gate itself.")
    elif a.cmd == "next":
        tf = CHANNEL_DIR / "topics.txt"
        lines = tf.read_text().splitlines()
        todo = [i for i, l in enumerate(lines) if l.strip() and not l.startswith("#") and not l.startswith("DONE ")]
        if not todo:
            print("no topics queued"); return
        i = todo[0]; topic = lines[i].strip()
        lines[i] = "DONE " + topic; tf.write_text("\n".join(lines) + "\n")
        go(new(topic))
    elif a.cmd == "status":
        for d in sorted((CHANNEL_DIR / "videos").iterdir()):
            if (d / "state.json").exists():
                v = Video(d.name); done = v.state["done"]
                nxt = next((s for s in STAGES if s not in done), "complete")
                print(f"{d.name:55s} next={nxt:9s} approved={bool(v.state.get('approved'))!s:5s} cost=${v.state['cost_usd']:.2f}")


if __name__ == "__main__":
    main()
