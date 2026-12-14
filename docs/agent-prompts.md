# Prompts for a production agent

How to use: open a Claude Code session in `/root/longform` and say, for example,

> Read docs/agent-prompts.md and do "Shorts" for channel `fallen-crowns`, 3 Shorts.

> Read docs/agent-prompts.md and do "Long video: start" for channel `mark2market`, idea: why Intel fell.

> Read docs/agent-prompts.md and do "Long video: next step" for channel `fallen-crowns`, video `1212-habsburgs`.

`<channel>` below is the channel's folder name under `channels/` (its slug). Everything here works for any channel in the registry; what differs per channel is in its playbook (`channels/<channel>/bible/`) and its recipe (`channels/<channel>/recipe.py`).

## Rules for every task

1. Read `CLAUDE.md`, `docs/handover.md` and every page of `channels/<channel>/bible/` before writing anything. The playbook wins over your own taste.
2. Never approve a gate, a Short or a post. Never upload, schedule or publish. The owner (Shubham) does that on the dashboard.
3. Never print or commit anything from `.env` or the token files.
4. Narration is Chatterbox through the narration queue. A build command that needs a voice exits with code 3 after queueing it and is queued again by itself when the voice is back. Do not rerun it by hand, and never use Kokoro.
5. Images: `tools/agy_image.py` only (Antigravity). No paid image or video connectors unless the owner says so.
6. Never queue a long render to see what something looks like. Render stills (`tools/direction.py pack`, or the Short builder's `--stills`).
7. Renders go through the queue: `python -m pipeline.renderq submit ... -- <command>`. Memory-hungry commands run under `systemd-run --scope -q -p MemoryMax=3G`.
8. Every factual claim needs a source you opened. Mark anything you could not verify.
9. Save cost: give long reading, research and repetitive work to a subagent on a cheaper model, and keep only its conclusion.
10. End by reporting what you made, what is waiting for the owner, and anything you could not do. Say plainly what you did not check.

## Shorts

Make native Shorts for `<channel>`: each a standalone vertical film of one surprising fact, not a trimmed chapter. The owner says how many; default 3.

1. Read `bible/shorts.md` and the `shorts:` and `inserts:` blocks of `bible/rules.yaml`. "How to make a native Short" in `shorts.md` names this channel's folders and commands; follow it. If the channel has no native Shorts builder (`recipe.short_job` raises), stop and report that.
2. Pick the facts from fresh research: `python tools/research/radar.py --channel <channel>`, then `channels/<channel>/research/latest.md`. One fact per Short. No two Shorts on the same event. Check `docs/topic-log.md` and existing video folders for repeats.
3. For each Short, in its own folder under `channels/<channel>/videos/_radar/shorts/<short-id>/`:
   - `sources.md`: each claim and the source you opened for it.
   - `narration.txt`: to the Shorts numbers in `rules.yaml` (hook in the first 2 seconds, a turn at 40 to 60 percent, a last line that loops back to the first).
   - Name the feeling the Short should leave. Then choose its look: the channel's own, or one look from the channel's insert palette whose line says that feeling (`bible/animation.md`, Insert styles). Use different looks across the batch when the stories call for it; do not pick a look because it is new.
   - Direct the picture: something new on screen at least as often as `rules.yaml` says.
4. Run the builder's check, then its stills. Open the contact sheet yourself and fix what breaks the playbook: empty frames, unreadable text, wrong period details.
5. Render. The Short lands in the Shorts manifest as unapproved and shows on the dashboard.
6. Add the topics to `docs/topic-log.md`.

Report per Short: the fact, the feeling, the look, the lint result, and what you are least sure of.

## Long video: start

Start one new long video for `<channel>`. Stop at the topic gate.

1. Create the folder: `.venv/bin/python -c "from pipeline import gates, channels; print(gates.new_video(channels.get('<channel>').code, '<idea or empty>'))"`.
2. Research current demand: `python tools/research/radar.py --channel <channel>`, the channel's benchmark channels in `channel.yaml`, and `bible/benchmarks.md`.
3. Write `topic-proposals.json` in the new folder with 3 options: `title`, `angle`, `why_now` (the evidence, with numbers), `sources`. If the owner gave an idea, the three are different angles on it. Check `docs/topic-log.md` for repeats.
4. Stop. The owner picks one on the dashboard.

## Long video: next step

Do the one step that follows the last approved gate of video `<video>` on `<channel>`, then stop at the next gate.

1. Find where it stands: `.venv/bin/python -c "from pipeline import gates, channels; c=channels.get('<channel>').code; print(gates.order(c), gates.next_gate(c, '<video>'))"` and the folder's `gates.json`, `STATUS.md` and `review-notes.md` if present. If the last gate says "changes", apply the owner's notes first.
2. The exact task text for each step is the channel's. Print it and follow it:

   ```
   .venv/bin/python - <<'E'
   from pipeline import gates, recipe
   r = recipe.get('<channel>'); d = gates.vdir(r.code, '<video>')
   # after the topic gate: script_job   after script (channels with a direction gate): direction_job
   # after the gate before draft: draft_job
   print(r.script_job('<video>', d)['claude'])
   E
   ```

3. After the draft gate the next step is a render with no writing: the owner starts it from the dashboard ("Full render"). Do not start it yourself.
4. Stop when the step's output exists and the gate is open for the owner. Never do two steps in one go: each gate is a decision.

Order of gates: topic, script, direction (channels that have it switched on), draft, final.

## Fix after review

The owner asked for changes on `<video>` of `<channel>`.

1. Read `review-notes.md` in the video folder: the newest block is what to change. "Looks asked for" lines mean: redo that scene as an insert in the named look (`pipeline/inserts.py`, `bible/animation.md`).
2. Change only what was asked. Rebuild the artifact that gate reviews (script files, direction pack, or a draft through the queue).
3. Report each note and what you did about it.
