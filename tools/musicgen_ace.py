#!/usr/bin/env python3
"""ACE-Step generator, run inside ACE-Step's own venv on the GPU pod by tools/musicgen_pod.sh (job "music:gen").
Imports only ACE-Step, the standard library and ffmpeg (the repo's pipeline package needs the repo venv), so the
catalog words come from the spec: pipeline/musicgen.py wrote everything this script needs into each item.

  <ace venv>/bin/python tools/musicgen_ace.py <spec.json> <ace dir>
Writes <spec dir>/<item name>-<k>.mp3 (320k) and a .json sidecar per take. A take whose mp3 exists is skipped, so a
requeued job resumes.
"""
import json
import subprocess
import sys
import time
from pathlib import Path


def sidecar(item, k, seed, out_caption=""):
    # same fields as pipeline/musicgen.sidecar() (kept in step by hand: this venv cannot import the repo)
    nn = item["need"]
    feel = [w.strip() for w in str(nn.get("feel", "")).replace(";", ",").split(",") if w.strip()]
    title = " ".join((nn.get("mood") or ["bed"])[:2]).title() + (f" ({feel[0]})" if feel else "") + f" #{k + 1}"
    return {"title": title, "artist": "ACE-Step 1.5 (generated)", "moods": list(nn.get("mood") or []),
            "tags": feel + ["generated"], "description": out_caption or item["caption"], "credit": "none",
            "prompt": item["caption"], "seed": seed, "generated_for": item.get("channel", "")}


def main(spec_path, ace):
    spec_path = Path(spec_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out_dir, m = spec_path.parent, spec["model"]
    todo = [(it, k) for it in spec["items"] for k in range(it["n"]) if not (out_dir / f"{it['name']}-{k + 1}.mp3").exists()]
    if not todo:
        print("all takes exist"); return 0
    import torch
    from acestep.handler import AceStepHandler
    from acestep.llm_inference import LLMHandler
    from acestep.inference import GenerationParams, GenerationConfig, generate_music
    vram = torch.cuda.get_device_properties(0).total_memory / 2 ** 30
    print(f"GPU {torch.cuda.get_device_name(0)} {vram:.0f} GB, torch {torch.__version__}")
    t0 = time.time()
    dit, lm = AceStepHandler(), LLMHandler()
    dit.initialize_service(project_root=ace, config_path=m["dit"], device="cuda")
    lm.initialize(checkpoint_dir=str(Path(ace) / "checkpoints"), lm_model_path=m["lm"], backend="pt", device="cuda")
    print(f"models ready in {time.time() - t0:.0f} s")
    failed = 0
    tmp = out_dir / ".ace-tmp"
    tmp.mkdir(exist_ok=True)
    for it in spec["items"]:
        missing = [k for k in range(it["n"]) if not (out_dir / f"{it['name']}-{k + 1}.mp3").exists()]
        if not missing:
            continue
        t1 = time.time()
        params = GenerationParams(caption=it["caption"], lyrics="[Instrumental]", instrumental=True,
                                  bpm=it.get("bpm"), duration=it["duration"])
        res = generate_music(dit, lm, params, GenerationConfig(batch_size=len(missing), audio_format="flac"),
                             save_dir=str(tmp))
        if not res.success:
            print(f"{it['name']}: failed: {res.error}"); failed += 1; continue
        for k, a in zip(missing, res.audios):
            mp3 = out_dir / f"{it['name']}-{k + 1}.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a["path"], "-c:a", "libmp3lame", "-b:a", "320k", str(mp3)],
                           check=True)
            Path(a["path"]).unlink(missing_ok=True)
            p = a.get("params") or {}
            sc = sidecar(it, k, p.get("seed"), p.get("cot_caption") or "")
            sc["model"] = f"{m['dit']} + {m['lm']} @ {m['pin'][:8]}"
            mp3.with_suffix(".json").write_text(json.dumps(sc, indent=1), encoding="utf-8")
            print(f"wrote {mp3.name} (seed {p.get('seed')})")
        print(f"{it['name']}: {len(missing)} takes in {time.time() - t1:.0f} s")
    return 1 if failed else 0   # non-zero so the queue marks the job failed instead of "ok" with no takes


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
