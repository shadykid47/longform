# Project: long-form YouTube pipeline

Python pipeline that produces 35–40 minute documentary videos. Entry point `run.py`; stages in `pipeline/stages/`; shared helpers in `pipeline/core.py`; all LLM prompts in `prompts/*.md` (placeholders `{name}` filled from config.yaml + stage vars).

Layout: one folder per channel under `channels/<slug>/` (channel.yaml, brand/, scripts/, videos/, renderer). Shared code and assets stay at the root (pipeline/, prompts/, assets/, config.yaml, docs/, tools/, reports/).
- `channels/mark2market/`: LIVE. `videos/<id>/` (the run.py pipeline writes here, `core.CHANNEL_DIR`), `scripts/`, `dossier/` (Halftone Dossier renderer), `brand/`, `topics.txt`.
- `channels/fallen-crowns/`: gated. Own renderer in `style/`, `build.py`, `videos/<id>/`.
- `channels/_upcoming/<slug>/`: channels behind the launch gate (brand art only so far).

Conventions:
- Each stage is a function `stage(v: Video)` that reads earlier files in `channels/mark2market/videos/<id>/` and writes its own. Stages must stay idempotent and resumable: skip work whose output file exists.
- Register new stages in `pipeline/core.STAGES` and `run.FUNCS`.
- No Anthropic API key by design (decided 8 Dec 2026): Claude Code writes the LLM outputs (scripts, `scenes/chNN.json`, `package.json`); `core.llm()` raises a clear error when the key is missing.
- Rendering uses ffmpeg with `h264_videotoolbox` on the Mac and `libx264` on the Linux render server (`VENC`, auto-switched in core.py). Per-scene clips share encoder settings so chapters concat with `-c copy`.
- Production runs on the render server (`ssh e2e_vid_gen`, repo at /root/longform): see docs/server.md.
- Never upload without `state.approved == True`.
- Long videos (both channels) pass 4 Telegram gates: topic, script, draft, final (`pipeline/gates.py`, enforced in run.py, dossier/build.sh, fallen-crowns/build.py). Never approve a gate yourself.
- Secrets live in `.env`; never print or commit them.
- Test changes on a short run first: set `video.target_minutes: 3` and `video.chapters: 2` in config.yaml.

Operations (owner: Shubham Dhabu):
- Read docs/multi-channel-sop.md first: channel roster, launch gate, cadence, policy guardrails. Week plan: docs/week-plan.md. Topic log: docs/topic-log.md. Daily routine: docs/daily-run-prompt.md.
- Scripts live in channels/<slug>/scripts/; daily reports go to reports/YYYY-MM-DD.md.
- Never upload or post anything Shubham hasn't approved.
