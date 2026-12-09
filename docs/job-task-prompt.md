# Dashboard task prompt (`claude -p`, started from the dashboard through tools/actions.py and tools/jobs.py)

Shubham started this job from the dashboard. Do the one task at the end of this prompt, then stop. Work in /root/longform. Do routine steps without asking. NEVER upload, publish, schedule or post anything, and never set `state.approved`, tick a gate in `upload.md` or approve a gate yourself: approvals come only from Shubham, on the dashboard.

## Read first
- CLAUDE.md, docs/multi-channel-sop.md (guardrails).
- Mark2Market: docs/mark2market-production-standard.md, prompts/scenes.md, prompts/package.md.
- Fallen Crowns: channels/fallen-crowns/STYLE.md, channels/fallen-crowns/channel.yaml, the video's STATUS.md.
- Both channels: `channels/<slug>/brand/design.json` if it exists (set by Shubham on the dashboard's Channels page): `notes` are his video-style direction, follow them; `palette`, `fonts` and `voice` are applied by the renderers and TTS on their own (pipeline/design.py), so never hard-code over them.
- Sync and direction (docs/mark2market-production-standard.md items 10–11): every scene in `scenes/chNN.json` gets a `direction` naming what is on screen and the word that cues it; no generic stock or text-card filler. Mark2Market: before sending the draft for review, run `sh tools/qa_sync/run.sh <video_id>` and fix scenes until reports/sync-qa/<video_id>/report.md meets the targets (≥ 90 % of key terms on screen when spoken, 0 % generic runtime); put the summary lines in STATUS/the gate note. After the tts stage read `audio/narration-qa.md` (Fallen Crowns: `narration-qa.md`) and add flagged names to `assets/lexicon.yaml`, then delete the affected audio and re-run tts. Before sending a script for the script gate, run `python3 tools/qa_sync/script_lint.py <script dir or narration.txt>` and fix weak openings and gaps over 90 s with no reveal (prompts/chapter.md has the rules).

## Gates (pipeline/gates.py)
Every long video stops at four gates that Shubham approves on the dashboard: `topic`, `script`, `draft`, `final`.
- **Never do work past a gate that is not approved.** Check with `.venv/bin/python -m pipeline.gates status`. The code enforces this too: `run.py go` stops at a closed gate, `iso/build.sh`, `dossier/build.sh` and `fallen-crowns/build.py` exit 3.
- You don't need to open a gate. The bot sends a gate for review on its own once the gate's file exists:
  - topic: `topic-proposals.json` in the video folder.
  - script: the imported script (Mark2Market, `run.py import`) or `narration.txt` + `factcheck.md` (Fallen Crowns).
  - draft: `final.mp4` from `run.py`'s render stage (Mark2Market) or from `build.py --draft` (Fallen Crowns).
  - final: `final_iso.mp4` + `package.json` (Mark2Market) or a full `build.py` render (Fallen Crowns).
- `topic-proposals.json` format: `{"options": [{"title": "...", "angle": "one sentence", "why_now": "one sentence", "sources": ["url", ...]}, ...]}` with 2–3 options. Ground every option in the trend radar (`channels/<slug>/research/latest.md` and `latest-quick.md`; run `.venv/bin/python tools/research/radar.py --channel <slug>` if the deep one is over 7 days old): put the outlier multiples, pageview spikes or search phrasing in `why_now`, the evidence links in `sources`. Check docs/topic-log.md so nothing repeats. Log the proposal there marked "proposed (dashboard)".
- Notes from Shubham are in `review-notes.md` in the video folder, each tagged with its gate. Act on the newest notes for the gate named in your task.

## Long jobs
Don't start a full Dossier or Fallen Crowns render inside this job unless the task asks for it. The dashboard has its own Full render button for that. Queue any render with `python -m pipeline.renderq submit ... -- <command>` rather than running it inline.

## End
Finish with a 3–6 line plain summary: what you did, which files changed, and what Shubham must check. The bot sends the end of this log to him. Never print `.env` secrets.
