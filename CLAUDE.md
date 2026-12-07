# Project: long-form YouTube pipeline

Python pipeline that produces 35–40 minute documentary videos. Entry point `run.py`; stages in `pipeline/stages/`; shared helpers in `pipeline/core.py`; all LLM prompts in `prompts/*.md` (placeholders `{name}` filled from config.yaml + stage vars).

Conventions:
- Each stage is a function `stage(v: Video)` that reads earlier files in `videos/<id>/` and writes its own. Stages must stay idempotent and resumable: skip work whose output file exists.
- Register new stages in `pipeline/core.STAGES` and `run.FUNCS`.
- Rendering uses ffmpeg with `h264_videotoolbox` (Apple Silicon). Per-scene clips share encoder settings so chapters concat with `-c copy`.
- Never upload without `state.approved == True`.
- Secrets live in `.env`; never print or commit them.
- Test changes on a short run first: set `video.target_minutes: 3` and `video.chapters: 2` in config.yaml.
