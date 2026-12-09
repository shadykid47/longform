# Daily Shorts batch (scheduled per live channel by tools/ops.py; works for any channel)

Work in /root/longform for the channel named in the header line above: {{name}} (`{{dir}}`). Follow CLAUDE.md and docs/growth-playbook.md. Never print .env secrets. **Never approve, upload, schedule publicly or post anything**: Shubham approves each Short on the dashboard; the Telegram notifier pings him about new ones on its own.

Design: if `{{dir}}/brand/design.json` exists, its `notes` are Shubham's video-style direction from the dashboard; follow them.

Goal: tomorrow has 3 Shorts ready for review on this channel (sprint until 31 Jan 2027; see docs/growth-playbook.md for the targets). The manifest format is in pipeline/shorts.py.

**Shorts are written for Shorts, not trimmed from a documentary** (Shubham, 10 Dec 2026). The 9 Dec Königgrätz radar Short read as a slow mini-documentary on a static map and was sent back. Every Short follows these rules:
- **Hook in the first 2 seconds.** Open on the stakes or the payoff, never on background: "One rifle. One afternoon. And four hundred years of Habsburg power, gone." No "In 1866…", no "Let's talk about…".
- **Open a question, pay it off late.** The viewer should want to know *how* or *why* by second 3 and get the answer only near the end.
- **Re-hook at the midpoint** with a turn ("But Prussia had an edge.", "Here's the part nobody mentions."), so the 20–30 s drop-off point has a new reason to stay.
- **Short spoken sentences**, often fragments. One idea per sentence. Concrete nouns and one or two hard numbers, never a list of dates.
- **End on a line that loops back to the hook** (a callback or the answer to the opening question), so a rewatch feels natural. No "like and subscribe".
- **Pace:** 120–140 words read at Shorts speed (Fallen Crowns `--speed 1.0`, not the documentary 0.88), landing at 50–58 s.
- **Picture changes every 3–5 s:** a camera move, a new label, a ring, a route, or an overlay card. Never hold one frame longer than about 5 s.
- **Truth still wins.** A hook may compress, never overclaim: no "secret", "all because" or single-cause claims the sources don't support. Hedge with "much of it", "about". Every claim stays in the fact-check, and channel guardrails (no distress bait, no investment advice) still apply.
- **Cuts from long videos:** pick moments that already open on a strong line and end on a payoff. Write the `hook` on-screen text as a stakes line, not a topic label. A voiced intro line for cut Shorts isn't supported by the Shorts tools yet; flag the best candidates for one in the report.

1. **Count what's queued.** Across `{{dir}}/videos/*/shorts/shorts.json` and `{{dir}}/videos/_radar/shorts/shorts.json`, count Shorts with `schedule_ist` tomorrow or later that are approved or still waiting (not `withdrawn`). If 3+ are already slotted for tomorrow, stop.
2. **Cuts from long videos (2 a day).** Use the newest long video whose final render exists (draft-gate approval is enough to plan cuts; schedule them only after its release date). Skip any video Shubham has held back: Shorts marked `withdrawn` with a do-not-publish note, review-notes.md saying so, or a paused gate. If unsure, skip it and say why in the report. No eligible video means no cuts today; the radar Short still goes ahead. If its manifest has fewer than 8 candidates, add more until there are 8–12, each with:
   - a self-contained 25–55 s moment (one idea, a number or a turn), `cut` times from the alignment, `hook` (first line on screen, different from every other Short's hook), `title`, `card_title`, `description` (ends with the full video link once it has a youtube_id, then 3–4 hashtags incl. #Shorts), `ig_caption` (ends with "Narration and some visuals are AI-generated."), `platforms`.
   - Render with the channel's own Shorts tool (Mark2Market: `channels/mark2market/dossier/shorts.py` on the video's final render + captions; Fallen Crowns: `channels/fallen-crowns/shorts.py <video folder>`). Check: under 60 s, loudness about -14 LUFS, hook readable in the first second, no picture cut off.
   - Give the 2 strongest unscheduled candidates `schedule_ist` slots tomorrow (Mark2Market default 08:30 and 20:30 IST, i.e. US evening and India evening).
3. **Radar Short (1 a day).** Read `{{dir}}/research/latest-quick.md` (today's news pegs) and `latest.md` (weekly). Pick the one timely item that fits the channel and has a solid source. If nothing fits, make an evergreen Short from the top competitor outlier's *topic* in the channel's own angle (never copy a title or script).
   - Script: 120–140 words written to the Shorts rules above (hook in the first 2 s, midpoint re-hook, looping last line), one or two numbers with their sources; the closing line may point to the channel's related long video if one exists, after the loop line. Fact-check every claim against two sources and list them in the manifest entry (`sources`).
   - Render as a mini video `radar-YYMMDD-<slug>` with the normal pipeline (it skips the long-video gates, pipeline/gates.py `is_radar`): write the script to `{{dir}}/scripts/radar/`, `python run.py import <id> <script>`, write its scene file, `python run.py go <id>`; then cut the vertical with the Shorts tool into `{{dir}}/videos/_radar/shorts/<id>.mp4` and add the entry to `videos/_radar/shorts/shorts.json` with `lane: "radar"`, slot tomorrow 14:30 IST.
   - Mark2Market is a finance channel: narration only, no AI presenter, no buy/sell advice, no distress bait.
4. **IG/FB.** For the best 1–2 of tomorrow's Shorts, add Reel entries to `{{dir}}/social/queue.json` (kind `reel`, same file or `reel_file`, `approved: false`, `publish_at` an hour after the YouTube slot). tools/social/publish.py posts them only after Shubham approves.
5. Write 3 lines to today's report (`reports/YYYY-MM-DD.md`, section "Shorts batch"): what was rendered, what's slotted, any radar item skipped and why.
