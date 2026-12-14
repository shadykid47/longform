# Built Inside look pilot: the Swiss lever escapement

Written on 12 Dec 2026 at 10:25 IST by the look-pilot agent (task C of the Built Inside pilot workflow). The 48-hour pilot window runs until 14 Dec.

Nothing went live. Nothing was uploaded, posted, approved, scheduled or announced. The channel is still only in `channels/_upcoming/built-inside/`, with ops status `upcoming` and no tasks. No gate, playbook or music track was approved. The narration is Chatterbox only, and no Kokoro voice was used. Every render and narration went through the render queue. Nothing was rendered on the render server.

## The answer in short

The pilot asked whether one mechanism can look accurate, readable and clearly unlike Fallen Crowns (parchment maps) and Mark2Market (isometric infographics). The answer is yes, in both candidate looks.

- **Accurate.** The model is driven by the timing in the parts spec, and every correction from the independent check was applied. The automated checks pass. Parts never overlap (0.0000 mm), and the guard pin keeps 0.052 mm of clearance. The lock, drop, recoil and advance angles match the spec. The speed tag on screen is true on every frame.
- **Readable.** Both looks read well at 1080p. At phone size the blueprint look reads better: its ink outlines keep overlapping steel parts apart, while in the teardown look they merge, light grey on light grey.
- **Unlike the other two channels.** The film is a 3D mechanism moving in real time. Neither look uses a map, parchment or an isometric infographic.
- **Cost.** A 20-minute film would need about 1.5 to 2 hours of the GCP Spot worker. That comes to about $0.25 to $0.40 of trial credit, plus egress, and no cash. Narration on the Mac is free. On RunPod it would cost about $0.15 to $0.20 per film.
- **Effort.** The real cost is Claude time. This first mechanism took about 3.5 hours of agent time across four agents. The next mechanism of similar size should take about 2 to 3 hours.

## What was made

| Output | What it is | Path |
|---|---|---|
| Hero scene, look A (teardown) | 45 s, 1920x1080, 30 fps, 1350 frames. Exploded view with labels, leader lines, one dimension line and a source line, then a 1/1000 macro of one beat (unlock, impulse, drop, lock), then the free swing, then back to the assembled view. | `channels/_network/videos/bi-pilot/hero/hero-teardown.mp4` |
| Hero scene, look B (blueprint) | The same scene, timing and cameras in the blueprint look | `channels/_network/videos/bi-pilot/hero/hero-blueprint.mp4` |
| Look comparison | 8 s, 9:16. Both looks stacked: 4 s of the exploded view, then 4 s at 1/1000 | `channels/_network/videos/bi-pilot/compose/looks-compare.mp4` |
| The Short, in 3 voices | 35.3 s, 1080x1920, 30 fps, blueprint look, one file per candidate voice | `channels/_network/videos/bi-pilot/short/short-blueprint-{am_michael,bf_emma,af_heart}.mp4` |
| Voice comparison | 37.5 s, 9:16. The first 12.5 s of the Short in each voice, each under its label | `channels/_network/videos/bi-pilot/compose/voices-compare.mp4` |
| Dashboard rows | Style samples list, vertical rows: "Built Inside pilot: teardown vs blueprint", "Built Inside pilot Short: the escapement" (voice A) and "Built Inside pilot: 3 candidate voices" | `channels/_samples/styles/built-inside-{looks,short,voices}-vertical/` |
| The film page | A procedural three.js escapement on the Lemo-Opuscar page contract. Kinematics, model, looks, overlays, the hero and Short timelines, and the checks. | `channels/_upcoming/built-inside/pilot/film/` |
| Short recipe | `short_build.py`, modelled on the Fallen Crowns one (`--check`, `--stills`, render, `--queue`) | `channels/_upcoming/built-inside/short_build.py` |
| Comparison clips | `compose.sh looks` and `compose.sh voices`, run on the GCP worker | `channels/_upcoming/built-inside/pilot/compose.sh` |
| Spec notes | Section 11 of the spec lists how each correction from the check was applied | `channels/_upcoming/built-inside/pilot/escapement-spec.md` |

### The Short

The Short has 102 words in 17 sentences:

> Eight times a second, it stops. That's not a fault. It's the clock. A spring drives it. Two ruby jewels on a lever lock it. The whole gear train freezes. So what lets it go? Not a gear. A swing. This balance wheel swings most of a turn each way. Now slow it down a thousand times. Passing the middle, its ruby pin flicks the fork. A tooth slides across a jewel, and the fork kicks the balance. The wheel moves half a tooth. Then another tooth hits the other jewel. All of it in about seven thousandths of a second. Locked.

The lint passes against `bible/rules.yaml` and the pilot brief:

- The hook ends at 2.00 s.
- The re-hook, "Now slow it down a thousand times", starts at 49.7 % of the Short.
- The longest stretch without a picture change is 2.5 s.
- The last frame returns to the first frame's mechanism state, so the Short loops. The balance angle (205.36°), the lever angle (-7°) and the escape wheel's phase within a tooth (12.04°) all match.

The picture is keyed to the words:

- The train freezes truthfully at about 1/70 speed while the balance keeps swinging.
- The tooth lands on "hits".
- An on-screen bar shows 7 ms of a 125 ms tick.

Each lock gets a tick: soft at real speed, louder at 1/8 speed, and a low hit on the two slow-motion locks. The sound effects come from `assets/sfx`, made with earshot and free for any use.

The audio was checked with ffmpeg ebur128. All three versions measure -14.0 LUFS integrated, with peaks between -2.8 and -3.3 dBFS.

There is no music. `tools/music.py find built-inside --mood curious` finds no track cleared for this channel.

### How the mechanism was kept accurate

- **The balance is the master clock.** Its angle is 300° × sin(2π·4·t). Every other part follows from the spec's event times, measured in ms from the balance centre:
  - unlock starts at -3.461 and ends at -2.368
  - impulse ends at 3.178
  - drop ends at 3.678
  - lock is reached at 3.878
- **The kinematics check** (`node src/kincheck.mjs`) shows:
  - lift lasts 6.64 ms
  - recoil is 0.234° at entry and 0.278° at exit
  - the wheel advances 12.044° and 11.956° on alternate beats
  - the wheel turns 96° per second
  - the largest step per 0.1 ms is 0.57° for the wheel and 0.80° for the lever
- **The frame check** (`node src/framecheck.mjs`) shows:
  - stone/tooth overlap of 0.0000 mm
  - jewel/fork overlap of 0.0000 mm
  - guard pin minimum clearance of 0.0519 mm
  - where each key point falls on screen in every shot of the hero and the Short
- **Spec corrections.** All ten corrections in `escapement-check.md` (E1 to E10) were applied. The escape wheel tip radius went from 2.50 mm to 2.58 mm. The fork has flared horns and a guard pin.
- **Disclaimers on screen.** The hero says "MODEL · typical 11½''' 4 Hz movement · not a specific brand · simplified layout, regulator omitted". It also has a source line (ETA 2824-2 technical communication, Witschi training course, Playtner 1910, Horopedia). The Short says "MODEL · typical 4 Hz watch / not a specific brand".

## Seconds per frame, by machine

| Machine | What | Size | Frames | Wall s/frame | s/frame per worker | Job time |
|---|---|---|---|---|---|---|
| GCP Spot worker `lf-render-1` (c2d-highcpu-16, SwiftShader, 6 browser workers) | Hero, blueprint | 1920x1080 | 1350 | 0.147 | 0.879 | 198 s rendering, 5.0 min job |
| Same | Hero, teardown | 1920x1080 | 1350 | 0.199 | 1.191 | 268 s rendering, 6.1 min job |
| Same | Short, blueprint | 1080x1920 | 1058 | 0.170 | 1.018 | 180 s rendering, 5.1 to 5.3 min job (three voice muxes included) |
| Same, one browser | Hero stills (check passes) | 1920x1080 | 17 | 0.68 (page load included) | | 1.6 to 2.3 min job |
| RunPod GPU pod | Not measured | | | | | |
| Render server | Not used, by rule | | | | | |

**Why the GPU number is missing.** The operator kept RunPod GPU renders off for the pilot, so the GPU could not be measured. The 12 Dec render matrix gives an indication only, because it measured different pages. Style samples of the same names ran on the RunPod pod at 9.9 fps (teardown) and 6.4 fps (blueprint), which is 0.10 to 0.16 s per frame. That is about the same rate the GCP worker reached here (5 to 7 fps). So a GPU is not expected to speed these pages up much. The large GPU gains measured on 10 Dec (59 times faster) were for heavy WebGL point clouds.

**Narration.** The Mac worker was offline (no heartbeat since 09:33). As the operator allowed, the narration ran on RunPod instead, on an RTX A4500 at $0.19/h.

- Synthesis of all three voices took 2.2 min, including the Whisper check and retakes. That covered 99 s of narration (34.3, 31.2 and 33.6 s).
- The pod was billed for 20.2 min in total: about 8 min of start-up and payload download, the job itself, and the 10-minute idle tail before the worker deleted the pod at 10:04. The total was $0.064.
- The documented rates are about 0.6 times real time on a 3090, and about 7 times real time on the Mac.

## Projected cost

### A 20-minute film (36,000 frames at 1080p30, about 2,800 words)

| Item | Blueprint | Teardown | Paid by |
|---|---|---|---|
| Picture on the GCP worker | 88 min of rendering, plus about 17 min of overhead if rendered in 10 chunks: about 1.75 h, $0.23 to $0.32 | 119 min, plus overhead: about 2.3 h, $0.30 to $0.41 | GCP trial credit (no cash) |
| Egress back to the server, at the pilot's quality (crf 14) | About 2.6 GB, about $0.31 | About 0.9 GB, about $0.11 | GCP trial credit |
| Narration on the Mac | About 2.3 h, free | Same | Free |
| Narration on RunPod instead | About 27 min of synthesis plus about 18 min of start-up and idle tail: about $0.14 (A4500) to $0.20 (3090) | Same | RunPod balance (cash) |
| Images | None: the film is procedural 3D | Same | |
| Music | None cleared yet. Generating music with ACE-Step on RunPod was not measured here. | Same | |

Cash per film is $0 with the Mac, or about $0.15 to $0.20 with RunPod narration. Trial credit per film is about $0.35 to $0.70. The real cost is Claude time (see below).

### One Short (35 s, 1058 frames, 1080x1920)

- **Picture.** About 3 min of rendering in a 5-minute GCP job. That is about $0.015 of trial credit, plus about $0.01 of egress.
- **Narration.** Free on the Mac. On RunPod, a pod started only for the Short bills about 20 min, which is $0.06 (measured: $0.064 for all three voices). If a pod is already running for other narration, the extra cost is under $0.01.

### RunPod spend in this pilot

- **This task.** This task spent $0.064, all of it on narration. The balance was $29.15 at 09:44 and $29.08 at 10:15.
- **The whole pilot.** The pilot as a whole went over its $1 cap. The Blender smoke test (a separate step of the workflow, job `q-1212-024633-9c6f`) started pod `zjxm88u0kmkks0` at 02:46. A stuck code push then left that pod billing while idle until the reaper stopped it at 08:20, which cost about $1.50. That brings the pilot's total RunPod spend to about $1.57.
- **What the operator did.** After that, the operator removed the pilot kinds from the RunPod allow-list. They then allowed RunPod narration for the pilot when the Mac is down.

## Claude effort per mechanism

These figures come from the workflow transcripts. Times are IST.

| Step | Agent | Wall time | Turns | Output tokens |
|---|---|---|---|---|
| Parts spec (geometry, timing, sources) | Opus | 02:02 to 02:37, 35 min | 90 | 183k |
| Independent accuracy check | Sonnet | 02:37 to 02:44, 7 min | 14 | 52k |
| Build, first attempt (stopped at 03:15; the workflow resumed at 08:12) | Opus | 31 min | 104 | 193k |
| Build, this run: page, both looks, checks, renders, Short recipe, narration, fixes, report | Opus | 08:12 to about 10:30, about 2 h 15 min, of which about 45 min was waiting for queue jobs | about 300 | about 0.55M |
| **Total for the escapement** | | **about 3.5 h** | **about 510** | **about 1.0M** |

Two steps are not counted per mechanism: the channel setup (6 min) and the failed Blender smoke test (39 min).

### The next mechanism

Most of this build can be reused:

- the two looks, lights and materials
- labels, leader lines, the dimension line, the speed tag, the phase strip and the captions
- the vertical Short layout
- the render and compose scripts
- the Short recipe with its cue sheet, loudness and lint
- the shape of the frame and timing checks

What is new each time is the spec, the kinematics, the geometry and the camera timeline.

- A mechanism of similar size should take about 2 to 3 hours of agent time.
- A simpler one should take about 1.5 to 2 hours, for example the pin-tumbler lock: pins lifted to the shear line, a plug that turns.
- A coupled machine with several stages should take 3 to 4 hours, for example a differential or a carburettor.

### A whole film

A 20-minute film covers about four to six mechanisms of one machine. It also needs a script, which this pilot did not include. The estimate is:

| Work | Agent time |
|---|---|
| Script and fact check | About 1.5 h |
| Mechanisms | About 8 to 15 h |
| Scene timeline for 100 to 150 scenes | About 3 to 5 h |
| Stills passes and fixes | About 2 to 3 h |
| **Total** | **About 15 to 25 h** |

This should fall to about 8 to 12 hours once a parts library exists: gears, springs, levers, cams, cylinders and valves, with scene templates.

## What failed, and what was done about it

1. **The first look-pilot agent stopped at 03:15.** The build restarted at 08:12. At first, remote renders for the pilot's folders could not have passed the worker's setup:
   - `archive.ensure_local` raised a KeyError for the channels "_network" and "_upcoming/built-inside".
   - The code push did not exclude `channels/_upcoming/*/videos/`.
   
   The operator fixed both in `tools/renderq_remote.py` before 08:45, before any pilot render was queued.
2. **The Blender smoke test left a RunPod pod idle for 5.5 hours** (about $1.50). As a result, the pilot GPU path was closed and every pilot render ran on GCP. No GPU s/frame was measured.
3. **The Mac was offline when the narration was due.** Following the operator's answer, the job, already at level 3, was moved to RunPod: $0.064, and the balance was checked first.
4. **Teardown, first pass, looked like the blueprint look** (a navy background and a light plate). It was rebuilt on graphite, with a darker plate, a lower environment level and a solid orange accent.
5. **Framing and layout in the hero.**
   - The exploded parts were too small. The offsets were compressed and the camera retargeted.
   - The exit stone sat at 88 % of the frame height in the macro. It now sits at 80 %.
   - The source line overlapped the disclaimer. It now sits above it.
   - The labels crossed the plate edge. The label column now sits at 70 % of the width.
6. **Short, second stills pass.** Several problems showed up together:
   - the hairspring hid the stones
   - a side view was unreadable
   - captions covered the action
   - the speed tag printed "1/1.7000000000000002"
   - the freeze stopped all time, which is not what a watch does
   
   The Short timeline was rewritten around the 17 sentences: a true freeze at about 1/70, new cameras and a fixed speed label.
7. **A gap of 3.5 s without a picture change.** Caption cards were split. The longest gap is now 2.5 s.
8. **The dropping tooth landed 0.5 s after the word "hits".** The drop is now anchored to the word.
9. **Audio loudness.** ffmpeg's two-pass loudnorm fell back to its dynamic mode on these Chatterbox reads and landed 0.7 to 1.4 LU short of -14. It was replaced by a compressor, the measured gain and a peak limiter, which give -14.0 LUFS.
10. **The hook ended at 2.27 s in a dry run.** The cue sheet may now read the first sentence up to 1.2 times faster. The hook now ends at 2.00 s.
11. **The hook shot's disclaimer ran through the balance roller.** It was split into two short lines in the corner and the Short was rendered again. This was the one re-render.
12. **Queue mistakes.**
    - The second hero render was de-duplicated into the first job, so it was resubmitted with `dedupe=False`.
    - The narration was first submitted at level 1. It was moved to level 3 while still queued.
13. **Two narration lines were flagged by the Whisper check.**
    - In voice A, "its ruby pin" was heard as "its ruby pen" (WER 0.14).
    - In voice B, "the other jewel" was heard as "the other jaw" (WER 0.17).
    - Voice C had no flags.
    
    Whisper may simply have misheard these. Listen to both lines before choosing. Retaking one sentence costs minutes, not dollars.

## A film a week, or every two weeks

Start with **one film every two weeks**, plus two or three mechanism Shorts a week cut from the film's mechanisms. Rendering is not the limit: a whole film takes about 2 hours of the free GCP worker. The limits are:

- **Claude time.** A film takes about 15 to 25 hours of agent time at launch.
- **The owner's gates.** Each film passes topic, script, draft and final, and the owner checks in every one or two days.

Once a mechanism exists, each Short costs about 1 to 1.5 hours of agent time, about 5 minutes of GCP and nothing in cash with Mac narration.

Move to **one film a week** when a parts library and scene templates bring a film down to about 8 to 12 hours of agent time. That is likely after three or four films.

## Choices for Shubham

These are on the dashboard in the style samples list, in the vertical rows named "Built Inside pilot: ...".

**Look**

- **A, teardown.** PBR metal on graphite: steel, brass and ruby, with soft shadows. It looks richer and more premium in wide shots. At phone size, the overlapping steel parts blend together. Files:
  - `channels/_network/videos/bi-pilot/hero/hero-teardown.mp4`
  - the upper half of `channels/_network/videos/bi-pilot/compose/looks-compare.mp4`
- **B, blueprint.** Toon fills with white ink edges on a navy grid. It is the most legible look on a phone, and it was used for the Short. It renders about 26 % faster than teardown. Files:
  - `channels/_network/videos/bi-pilot/hero/hero-blueprint.mp4`
  - the lower half of the comparison clip

The pilot's recommendation is B as the channel look. A could be used for occasional "beauty" reveals of a whole machine, if you want variety.

**Voice.** All three are Chatterbox clones, used by neither Fallen Crowns nor Mark2Market. Listen to `channels/_network/videos/bi-pilot/compose/voices-compare.mp4`, or to the full Shorts.

- **A: US male**, a clone of am_michael. File: `short/short-blueprint-am_michael.mp4`. Mean WER 0.008, 1 line flagged.
- **B: UK female**, a clone of bf_emma. File: `short/short-blueprint-bf_emma.mp4`. Mean WER 0.010, 1 line flagged.
- **C: US female**, a clone of af_heart. File: `short/short-blueprint-af_heart.mp4`. Mean WER 0.0, no lines flagged.

**Not decided here, and still yours:**

- the playbook (`bible/`)
- any music source cleared for built-inside
- launching the channel

## How to repeat or extend the pilot

- **Check the Short:**
  ```
  .venv/bin/python channels/_upcoming/built-inside/short_build.py channels/_network/videos/bi-pilot/short --check
  ```
  This rebuilds the cues, the audio and the lint. Delete `cues.json` and `audio/` first if you want them made again.
- **Render the Short:** add `--queue` to the same command. It renders on the GCP worker. Add `--stills --queue` for a contact sheet only.
- **Run the mechanism checks:** in `channels/_upcoming/built-inside/pilot/film/`, run
  ```
  node src/kincheck.mjs
  node src/framecheck.mjs
  node src/shortcheck.mjs [cues]
  ```
- **Comparison clips:** `bash channels/_upcoming/built-inside/pilot/compose.sh looks|voices ...`. Queue it on a render worker; it never runs on the render server.
