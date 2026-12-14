"""Run one narration job (narrate:mac kind, items from pipeline/macnarr.request) in a single process on a render node:
Chatterbox loads once for all chapters. Used by the RunPod worker (tools/renderq_runpod.py), which syncs the video folder
up, runs this over SSH and syncs the wavs, .sentences.json and the QA report back, then closes the job with
macnarr.done() so the waiting build is queued. The Mac keeps its own per-chapter loop (tools/mac_worker.py); both call
pipeline/narrate.py the same way, so the read is identical wherever it runs.

  .venv/bin/python -m pipeline.narrate_job <spec.json>
spec: {"job": <id>, "items": [{"script", "out", "report", "voice", "speed", "slug", "opts", "cb_voice"}, ...]}
(paths relative to the repo root). An item whose wav already exists is skipped, so a requeued job resumes.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "mac"))

from pipeline import renderq as rq  # noqa: E402
from pipeline.narrate import Narrator  # noqa: E402


def cb_ref(voice: str | None) -> str | None:
    """Reference clip of a cloned Chatterbox voice (made once by Kokoro, cached in voices/refs/ on the node)."""
    if not voice or voice == "stock":
        return None
    import cb_voice_samples
    return str(cb_voice_samples.ref_clip(voice, False))


def main(spec_path: str) -> int:
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    items = spec["items"]
    vdir = ROOT / Path(items[0]["out"]).parent
    model, n_items = None, len(items)
    t_all = time.time()
    for k, it in enumerate(items):
        out = ROOT / it["out"]
        if out.exists() and out.stat().st_size > 0:
            print(f"narrate_job: {out.name} exists, skipped", flush=True)
            continue
        opts = dict(it.get("opts") or {})
        ref = cb_ref(it.get("cb_voice"))
        if ref:
            opts["cb_ref"] = ref
        stage = f"Chatterbox on GPU: {out.stem}"

        def prog(done, total, k=k, stage=stage):
            rq.progress(vdir, stage, k, n_items, "chapters")
            rq.progress_sub(vdir, done / max(1, total), f"{done} of {total} sentences")

        n = Narrator(it.get("voice") or "am_adam", float(it.get("speed") or 0.95), it.get("slug"),
                     engine="chatterbox", progress=prog, **opts)
        if model is not None:
            n._pipe = model
        print(f"narrate_job: {out.name} ({k + 1} of {n_items}), voice {it.get('cb_voice') or 'stock'}", flush=True)
        t0 = time.time()
        report = ROOT / it["report"] if it.get("report") else None
        s = n.chapter((ROOT / it["script"]).read_text(encoding="utf-8"), out, report, log=lambda m: print(m, flush=True))
        model = n._pipe
        print(f"narrate_job: {out.name} done in {(time.time() - t0) / 60:.1f} min {json.dumps(s)}", flush=True)
    rq.progress(vdir, "narration done", n_items, n_items, "chapters")
    print(f"narrate_job: all {n_items} item(s) in {(time.time() - t_all) / 60:.1f} min", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
