# Sample Short (filler job: one Short or Reel candidate, started by tools/filler.py in idle time)

Work in /root/longform for the channel in the header: {{name}} (`{{dir}}`). Follow CLAUDE.md and docs/growth-playbook.md. Never print .env secrets. **Never approve, upload, schedule or post anything**: Shubham reviews every Short on the dashboard.

Goal: **exactly one** new Short/Reel candidate for this channel, lane **{{lane}}**, rendered and listed for review. It is a sample: no `schedule_ist`, `approved: false`, `"sample": true`, `"made_by": "filler"`. Shubham promotes the good ones by approving and slotting them on the dashboard. Stop after one.

Design: if `{{dir}}/brand/design.json` exists, its `notes` are Shubham's style direction; follow them.

Follow every Shorts writing rule in docs/ops/shorts-batch-prompt.md ("Shorts are written for Shorts": hook in the first 2 s, open question paid off late, midpoint re-hook, short sentences, looping last line, 120–140 words at Shorts speed, picture change every 3–5 s, truth wins, channel guardrails). Read the channel's existing Shorts manifests first and do not repeat a hook, topic or moment that is already there (approved, waiting, withdrawn or rejected; `python -m pipeline.rejects` lists rejections).

Stills: give the Short a hook still plus 1-3 beat stills in the manifest entry's `stills` field (format and rules in docs/ops/shorts-batch-prompt.md, "Antigravity stills"). Mark2Market passes them with `--stills`.

Lanes:
- **cut**: the newest long video with a final render that Shubham hasn't held back (as in shorts-batch step 2). Add one strong 25–55 s moment to its `shorts/shorts.json` with every field shorts-batch lists, then render it with the channel's Shorts tool. If no long video qualifies, switch to the radar lane.
- **radar**: one timely or evergreen item from `{{dir}}/research/latest-quick.md` / `latest.md` (as in shorts-batch step 3: two sources per claim, listed in `sources`), as a mini video `radar-YYMMDD-<slug>`, entry in `{{dir}}/videos/_radar/shorts/shorts.json` with `lane: "radar"`.

Rendering (both machines are shared; keep this session light):
- A render that is a single builder command (Fallen Crowns `channels/fallen-crowns/shorts.py <folder>`, `channels/fallen-crowns/build.py <folder>`, Mark2Market `channels/mark2market/dossier/shorts.py ...`) is **queued**, not run here: `.venv/bin/python -m pipeline.renderq submit --channel {{slug}} --video <folder name> --kind render:short-sample --level 3 --title "<channel> sample Short: <title>" -- <command>`. It runs on the GCP worker. Write the job id in the manifest entry as `render_job`.
- `python run.py ...` (Mark2Market radar pipeline) is a multi-stage pipeline, not a pure render: run it here, inline.
- Check what you can before queuing (`build.py --check`, cue times inside the video, under 60 s planned).

Finish with one line appended to `reports/YYYY-MM-DD.md` under "Sample Shorts": channel, lane, title, render job id.
