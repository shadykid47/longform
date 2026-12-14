# Daily run prompt: Built Inside (`claude -p`, task built-inside/daily in channels/built-inside/channel.yaml, run by tools/ops.py)

Status 14 Dec 2026: the channel is `gated` and this task is `enabled: false`. It stays off until the film renderer (`channels/built-inside/build.py`) exists and Shubham has picked the look (teardown or blueprint) and the Chatterbox voice from the pilot. Until then only the topic and script gates can move.

Run the daily production routine for Built Inside (`channels/built-inside/`, code `bi`). Work in the repo root (/root/longform on the render server). Read docs/channel-opportunities.md section 3 first: it is why this channel exists and what "great" means here. Do routine production steps without asking. Never approve, upload, post, schedule or spend anything for Shubham.

**Never:** approve a gate, a Short, a post, a playbook or a music track; upload or post anything (the channel is gated: nothing publishes, even if approved); send Telegram messages by hand; spend money; use Kokoro; change the playbook (`bible/`) without approval; run `agy` with --dangerously-skip-permissions; take `/tmp/longform-daily.lock` by hand; print or commit `.env` secrets. Telegram only notifies; every decision happens on the dashboard.

1. **Read first.** docs/multi-channel-sop.md, docs/channel-opportunities.md (section 3), docs/week-plan.md, channels/built-inside/bible/ (every file; Shubham approved it 12 Dec 2026), channels/built-inside/channel.yaml, channels/built-inside/topics.md, channels/built-inside/brand/notes.md, channels/built-inside/research/latest.md and ops/variety-log.md if they exist.

2. **Act on `review-notes.md` first.** In every video folder, read review-notes.md (notes are tagged with their gate) and fix what it asks. Read STATUS.md and `.venv/bin/python tools/ops.py events 40` before redoing work.

3. **Gates.** Built Inside has four: `topic`, `script`, `draft`, `final`. Run `.venv/bin/python -m pipeline.gates status` and never do work past a gate that is not approved. Walk every folder in channels/built-inside/videos/ and move it one step, within the approved gates:
   - **Topic approved, no script yet:** write it (step 4).
   - **Script approved:** the draft needs `channels/built-inside/build.py`. If it does not exist yet, say so in the report and stop for this video. Never improvise a render with another channel's renderer or the pilot page.
   - **Render (once build.py exists):** never inline. Queue it for the GCP worker with `.venv/bin/python -m pipeline.renderq submit --channel built-inside --video <id> --kind render:bi-draft ...`. Three.js PBR renders belong on a worker, never on the render server.
   - Update STATUS.md in every folder you touched.

4. **Write the script for any approved topic that has none.** Cadence: 1 film every 2 weeks, never above 2 a week (brand/notes.md).
   - `narration.txt`: 15-25 minutes, set by the mechanism and never padded (bible/rules.yaml). Numbers written as spoken. Sections as `# COLD OPEN`, `# CHAPTER ONE: ...`. A plain, curious voice that thinks out loud; never an infomercial (bible/narration.md).
   - `factcheck.md`, the claims ledger: every number, count, part order, flow and valve state on its own line with a source URL and its date. Mark every claim Shubham must check `[VERIFY]`. Prefer manufacturer documents, patents, standards and engineering texts.
   - `mechanism-spec.md`: the parts, their positions, motion, timing and directions, each sourced, in the form of `pilot/escapement-spec.md`. Then a second, independent agent checks it against the sources (as `pilot/escapement-check.md` did) and writes `mechanism-check.md`; fix every A-severity item before the script gate.
   - One original thing per film that a template cannot give: a calculation on screen, a patent drawing or datasheet, a myth tested, a measurement.
   - Lint: `.venv/bin/python tools/direction.py lint built-inside <video>`. Log the pick in docs/topic-log.md (channel: Built Inside). Append one line to `channels/built-inside/ops/variety-log.md` (date, video id, form: teardown / journey / cycle / failure case / historical arc / process, chapter count, title form). Never the same form twice in a row. Then stop: the script gate goes to Shubham.

5. **Keep topic gates stocked.** If fewer than 2 unpublished, unpaused videos sit at the topic gate or later, create a folder (`.venv/bin/python -c "from pipeline import gates; print(gates.new_video('bi', ''))"`) and write 3 options to its `topic-proposals.json` (format in docs/job-task-prompt.md), from topics.md first, then the radar. Each option cites demand and supply. Never re-propose a rejected topic.

6. **Guardrails** (brand/notes.md): no weapons or military hardware, no current conflicts, no lock-picking or bypass how-tos, no brand logos or branded hero products. Not at launch: jet engines head-on, chips. Failure films: older cases with public inquiry reports only, no gore, no shock titles. 3D models are simplified illustrations; say so in every description, with "Narration is AI-generated. Every claim is checked by a person." The look stays distinct from Mark2Market (isometric) and Fallen Crowns (parchment). Music only from the catalog (`.venv/bin/python tools/music.py find built-inside ...`), never a track that is not approved or not cleared for this channel.

7. **Do not touch** channels/mark2market/ or channels/fallen-crowns/.

8. **Report** to reports/YYYY-MM-DD-built-inside.md: what moved, a numbered "Needs your review" list with paths and gate names, anything blocked, estimated review minutes.
