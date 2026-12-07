#!/usr/bin/env python3
"""Long-form YouTube pipeline runner.

  python run.py new "Topic text"          create a video folder for a topic
  python run.py go <id>                   run all remaining stages (stops before upload until approved)
  python run.py go <id> --from scenes     re-run from a stage onward
  python run.py stage <id> <stage>        run a single stage
  python run.py approve <id>              mark reviewed; next `go` uploads
  python run.py next                      take next topic from topics.txt and run it (for launchd)
  python run.py status                    list videos and their progress
"""
import argparse, re, sys, traceback
from datetime import date
from pipeline.core import ROOT, STAGES, Video
from pipeline.stages import writing, audio, visuals, render, publish

FUNCS = {"research": writing.research, "outline": writing.outline, "script": writing.script,
         "tts": audio.tts, "scenes": visuals.scenes, "assets": visuals.assets,
         "render": render.render, "package": publish.package, "upload": publish.upload}


def new(topic: str) -> Video:
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:40]
    v = Video(f"{date.today():%Y%m%d}-{slug}")
    v.state["topic"] = topic
    v.log(f"created for topic: {topic}")
    return v


def go(v: Video, start: str | None = None):
    if start:
        v.state["done"] = v.state["done"][:0] if start == STAGES[0] else [s for s in v.state["done"] if STAGES.index(s) < STAGES.index(start)]
    for st in STAGES:
        if st in v.state["done"]:
            continue
        if st == "upload" and not v.state.get("approved"):
            v.log("waiting for approval before upload"); return
        v.log(f"stage {st} starting")
        try:
            FUNCS[st](v)
        except Exception as e:
            v.log(f"stage {st} FAILED: {e}")
            publish.notify(f"{v.id}: stage {st} failed: {e}")
            traceback.print_exc(); sys.exit(1)
        v.mark_done(st)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "go", "stage", "approve", "next", "status"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--from", dest="start", choices=STAGES)
    a = ap.parse_args()
    if a.cmd == "new":
        print(new(" ".join(a.args)).id)
    elif a.cmd == "go":
        go(Video(a.args[0]), a.start)
    elif a.cmd == "stage":
        v = Video(a.args[0]); FUNCS[a.args[1]](v); v.mark_done(a.args[1])
    elif a.cmd == "approve":
        v = Video(a.args[0]); v.state["approved"] = True; v.log("approved for upload")
    elif a.cmd == "next":
        tf = ROOT / "topics.txt"
        lines = tf.read_text().splitlines()
        todo = [i for i, l in enumerate(lines) if l.strip() and not l.startswith("#") and not l.startswith("DONE ")]
        if not todo:
            print("no topics queued"); return
        i = todo[0]; topic = lines[i].strip()
        lines[i] = "DONE " + topic; tf.write_text("\n".join(lines) + "\n")
        go(new(topic))
    elif a.cmd == "status":
        for d in sorted((ROOT / "videos").iterdir()):
            if (d / "state.json").exists():
                v = Video(d.name); done = v.state["done"]
                nxt = next((s for s in STAGES if s not in done), "complete")
                print(f"{d.name:55s} next={nxt:9s} approved={bool(v.state.get('approved'))!s:5s} cost=${v.state['cost_usd']:.2f}")


if __name__ == "__main__":
    main()
