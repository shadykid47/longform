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

## Commands

    python tools/direction.py lint  <slug> <video>     # check a script against the rules
    python tools/direction.py pack  <slug> <video>     # stills, hook, sheet, checks; writes pack.json when the checks pass
    python tools/direction.py bible <slug>             # is the playbook complete and approved

## Adding the system to another channel

1. Benchmark study for the niche into `bible/benchmarks.md` (8 long videos, 12 Shorts; what is measured, not guessed).
2. Write the bible pages from the Fallen Crowns ones. Keep the page names; `rules.yaml` keys are read by the lint.
3. In `channels/<slug>/recipe.py`: add `"direction"` to `gates`, implement `script_text`, `script_sections`, `direction_pack` (stills and hook with the channel's renderer), `direction_job`, and the `direction` artifact.
4. `python -m pipeline.gates migrate-direction` so videos already past the draft keep their place.
5. The owner approves the playbook.
