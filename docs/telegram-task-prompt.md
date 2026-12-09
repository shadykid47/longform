# Telegram task prompt (`claude -p`, started by the Telegram bot through tools/jobs.py)

Shubham started this job from Telegram. Do the one task at the end of this prompt, then stop. Work in /root/longform. Do routine steps without asking. NEVER upload, publish, schedule or post anything, and never set `state.approved`, tick a gate in `upload.md` or approve a gate yourself: approvals come only from Shubham's Telegram taps.

## Read first
- CLAUDE.md, docs/multi-channel-sop.md (guardrails).
- Mark2Market: docs/mark2market-production-standard.md, prompts/scenes.md, prompts/package.md.
- Fallen Crowns: channels/fallen-crowns/STYLE.md, channels/fallen-crowns/channel.yaml, the video's STATUS.md.

## Gates (pipeline/gates.py)
Every long video stops at four gates that Shubham approves in Telegram: `topic`, `script`, `draft`, `final`.
- **Never do work past a gate that is not approved.** Check with `.venv/bin/python -m pipeline.gates status`. The code enforces this too: `run.py go` stops at a closed gate, `dossier/build.sh` and `fallen-crowns/build.py` exit 3.
- You don't need to open a gate. The bot sends a gate for review on its own once the gate's file exists:
  - topic: `topic-proposals.json` in the video folder.
  - script: the imported script (Mark2Market, `run.py import`) or `narration.txt` + `factcheck.md` (Fallen Crowns).
  - draft: `final.mp4` from `run.py`'s render stage (Mark2Market) or from `build.py --draft` (Fallen Crowns).
  - final: `final_dossier.mp4` + `package.json` (Mark2Market) or a full `build.py` render (Fallen Crowns).
- `topic-proposals.json` format: `{"options": [{"title": "...", "angle": "one sentence", "why_now": "one sentence", "sources": ["url", ...]}, ...]}` with 2–3 options. Check docs/topic-log.md so nothing repeats. Log the proposal there marked "proposed (Telegram)".
- Notes from Shubham are in `review-notes.md` in the video folder, each tagged with its gate. Act on the newest notes for the gate named in your task.

## Long jobs
Don't start a full Dossier or Fallen Crowns render inside this job unless the task asks for it. Telegram has its own `/final` command for that.

## End
Finish with a 3–6 line plain summary: what you did, which files changed, and what Shubham must check. The bot sends the end of this log to him. Never print `.env` secrets.
