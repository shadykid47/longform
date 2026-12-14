# Handover: how a video gets made well

For a new operator. Production mechanics (queue, workers, schedules) are in docs/ops/README.md. This page is about making videos people watch.

## Day one

1. Open the dashboard, Channels, Fallen Crowns, **Playbook**. Read the pages in order. This is the channel's bible: the viewer, the story template, the hook rules, narration, direction, Shorts, titles and thumbnails, the scorecard. The files are `channels/fallen-crowns/bible/`.
2. Open the Mongol Empire video on the Pipeline tab and press **Direction pack**. That is what a creative review looks like: the checks, three hooks, three titles, the cold open as stills and video, the key scenes, a scorecard.
3. Read `bible/owner-checklist.md`: what only the owner can do, and what is blocked until he does.

## The five gates

| Gate | What is reviewed | What it costs to get there | What approval starts |
|---|---|---|---|
| Topic | Three topic options | Minutes | The script |
| Script | narration.txt and factcheck.md | A writing job | The direction pack |
| **Direction** | Brief (question, 3 hooks, 3 titles and thumbnails, spine, Shorts plan), the hook as video, stills of the key scenes, automatic checks | About a minute of server time. No render machine. | Full narration and the draft render |
| Draft | The whole film, draft quality | Hours on a render machine | The full render |
| Final | The finished film and its package | Hours | Upload, once the upload checklist is done |

Everything creative is decided at the direction gate, where a change costs minutes. The draft gate should only catch what stills cannot show.

Channels without a bible yet (Mark2Market today) still run the four-gate flow.

## The loop

1. **Rules** live in the bible. `bible/rules.yaml` holds the numbers; `tools/direction.py lint` enforces them.
2. **Each film** declares one experiment in its brief.
3. **After publishing**, retention and click-through are read (needs the analytics sign-in), the result goes into the film's retro and one line into `bible/learnings.md`.
4. **After three films** agree, a change to the bible is proposed with the evidence. The owner approves it on the Playbook tab.

## Feedback loop (retro)

Reads what viewers did and writes it back into the playbook. Needs the owner's one-time read-only analytics sign-in (`python tools/research/metrics.py auth <slug>`, port 8765 forwarded from the Mac); without it every command prints a one-line "sign-in missing" and exits 0.

    python tools/research/metrics.py video <slug> <video> [--age auto|48h|7d|28d]   # snapshot -> channels/<slug>/ops/video-metrics/<youtube_id>.json (Short: <video>:<short id>)
    python tools/research/metrics.py videos <slug>                                   # every published long video and Short that is due (scheduled)
    python tools/retro.py set <slug> <video> --impressions N --ctr 4.2               # owner copies these two from Studio: the API has no thumbnail impressions or CTR
    python tools/retro.py <slug> <video>                                             # videos/<id>/retro.md + retro.json: hook result, experiment, dips mapped to sentence and scenes, packaging, sources, findings
    python tools/retro.py learn <slug> <video>                                       # one dated row per finding into bible/learnings.md, fills the Experiments result (no duplicates)
    python tools/retro.py review <slug>                                              # 3+ films with the same finding: bible/proposals/<date>-<type>.md (never edits the bible)

Snapshots are kept per age (48h, 7d, 28d) and never overwritten. Channel specifics (sentence and scenes at a time) come from the recipe methods `spoken_at` and `on_screen_at`. `learnings.md` is not in `tools/direction.py` BIBLE_FILES, so appending does not un-approve the playbook; proposals are for the owner to apply.

## Commands

    python tools/direction.py lint  <slug> <video>     # check a script against the rules
    python tools/direction.py pack  <slug> <video>     # stills, hook, sheet, checks; writes pack.json when the checks pass
    python tools/direction.py bible <slug>             # is the playbook complete and approved

## Setting up any channel (nothing is particular to one channel)

Every channel in the registry, producing or not, has a Playbook tab on the dashboard. All of this is done there:

1. **Start the playbook from the template** (button). It copies the shared pages from `assets/bible-template/` and fills in the channel's name, niche, audience and tone from its channel.yaml. The craft every channel shares is already written; blocks marked FILL IN are the channel's own.
2. **Edit pages** in the browser (Edit, Preview, Save). Earlier versions are kept in `bible/.history/`.
3. **Settings**: the numbers the checks enforce (lengths, pace, hook limits, Shorts limits) as a form, built from the channel's `bible/rules.yaml`. The switch "Direction review before any long render" turns the direction gate on for that channel.
4. **Approve playbook.** Edits you make on the dashboard keep it approved; edits made by a job put it back to waiting.

Ground the pages in a benchmark study of the niche (`bible/benchmarks.md`: 8 long videos and 12 Shorts, measured, not guessed). Where the study contradicts a template rule, the study wins.

What stays in code, per channel, is only what its renderer does: `channels/<slug>/recipe.py` implements `timeline`, `render_stills` and `render_clip` (when things happen, draw a frame, draw a clip) and sets `can_direct = True`. Stills, the hook video, the contact sheet, the checks, the gate, the job prompt and the review screen are shared (`tools/direction.py`, `pipeline/recipe.py`, `pipeline/gates.py`). Today Fallen Crowns and Mark2Market can draw packs.

After switching the gate on for a channel with videos in progress, run `python -m pipeline.gates migrate-direction` once so videos already past the draft keep their place.

Native Shorts: `recipe.short_job` builds one vertical Short from its own narration and scenes (Fallen Crowns: `short_build.py`); `python tools/direction.py lint-short <slug> <narration.txt>` checks it against the channel's Shorts numbers.

## Insert styles: another look for one scene, one film or one Short (11 Dec 2026)

Shubham, 11 Dec 2026: the look may differ per scene, per long video and per Short, chosen by the story and the feeling it should leave.

- **Palette, per channel, on the dashboard.** Channels, Playbook, Settings, Insert styles: switch, limits (how many per film, how long, how far apart) and the looks with the story and feeling each is for. "Add a look" offers every style of the Styles page. Stored in `bible/rules.yaml` (`inserts:`); explained in `bible/animation.md` (Insert styles). Nothing is particular to one channel: the template has the block switched off.
- **Per film.** The brief names the film's feeling and each planned insert with its reason (`look` in `brief.json`). An insert is `inserts.json` (`id`, `style`, `at`, `until`, `label`) plus its page `inserts/<id>/index.html` in the video folder, written to the library style's `STYLE.md`. Code: `pipeline/inserts.py`.
- **Review before any render.** `tools/direction.py pack` draws two stills of every insert among the key scenes and cuts inserts into the hook clip; the checks hold them to the palette and limits. On the review screen each key still has "Redo in <look>": the picks go to the writer with Ask for changes. `tools/direction.py inserts <slug> <video>` checks and draws stills of the inserts alone.
- **Render.** A recipe with `can_insert = True` cuts them in. Fallen Crowns: `build.py render_chunks` renders the map around each insert and the insert's page in its slot, frame for frame; narration and music run on underneath. Mark2Market's renderer does not cut inserts in yet.
- **Shorts.** A native Short may be drawn whole in a palette look: `look.json` + `page/index.html` instead of `scenes.json` (Fallen Crowns `short_build.py`; `bible/shorts.md`).
- **Not done:** a whole long film in a library look (one page for 40 minutes has no chunk cache yet); sound effects inside inserts; the library's style guides are CC BY-NC 4.0 and its code MIT, so read `/root/lemo-opuscar/LICENSE` before the first monetised film that uses an insert.
