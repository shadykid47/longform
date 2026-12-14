# Trial: petergpt/cpp-3d-styles (C++ to video) for history Shorts

Date: 14 Dec 2026. Trial only: nothing was installed into the pipeline, no bible or pipeline code touched, nothing uploaded.

## What it is
- Repo https://github.com/petergpt/cpp-3d-styles, MIT, cloned shallow to `/root/ext/cpp-3d-styles` (131 MB, no offline library, no release assets).
- 630 numbered styles. Each has a recipe (`skills/code-to-video-cpp/library/recipes/<n>.json`), the C++ behind it and a 6 s film. `python3 styles.py find|show|code|extract|sample` is the lookup tool (Python 3 only).
- The renderer is not a game engine or GPU code. It is a header-only CPU mesh rasteriser (`stage.hpp`: triangles, shadow map, per-pixel shader lambda) plus helpers for a froxel haze volume (`air.hpp` Mist), depth of field, flare and grade. A shot is one `main(w,h,start,count)` that writes raw RGB frames to stdout; ffmpeg encodes them.
- No cmake needed. The study's `build.sh` is one `clang++` line; `g++ -std=c++20 -O3` compiles the same code (3 s).

## Toolchain on this server
- Present: g++ 13.3, ffmpeg. Missing: clang++ and cmake. Nothing installed (g++ was enough; the repo's `render.py` hard-codes `clang++`, so use my own compile line).
- Skill's review step needs "GPT-6.3-Astra with the Video Tool plugin". Not available here, so the independent picture/sound review was NOT done. I reviewed frames myself only. The shot is silent.

## Styles considered
Fallen Crowns (history):
1. **#362 Rotor curtain** (Atmosphere, Tense): dust bank swallows the machine while near flags stay clear. Picked and adapted: dust and haze over a backlit column of riders with banners.
2. **#142 Diamond dust sundog** (Atmosphere, Awe): dawn light arcs. Good for sunrise or omen beats, not for action.
3. **#337 Gothic** (Architecture, Awe): fluted stone, rose window lobes, bronze pendulum. Good for Jerusalem, cathedral and coronation beats; static.
Mark2Market (finance): **#563 Force-directed network** (Graphics, Kinetic): grey clusters on ivory, a bridge recoils when it breaks, the pulse turns a community orange. Fits contagion and supply-chain stories; not reviewed in motion.

Recommendation: #362 technique (volumetric dust and light on a 3D stage) for Fallen Crowns. It is the one that looked best against our current flat 2D.

## The test shot
- File: `/tmp/claude-0/s/020658664955/scratchpad/cpp3d/montgisard-cpp3d.mp4` (8.0 s, 1080x1920, 30 fps, 240 frames, 12.5 MB, silent, h264 bt709).
- Contact sheet (frames 5, 50, 100, 150, 185, 235): `/tmp/claude-0/s/020658664955/scratchpad/cpp3d/contact.png`. Source: `/tmp/claude-0/s/020658664955/scratchpad/cpp3d/montgisard/montgisard.cpp` (about 190 lines, built on #362's headers).
- Beat: Montgisard, 25 Nov 1177, "The knights charge. The army breaks." Dawn, low sun behind a host of about 1300 dark riders on the horizon. 64 knights in a wedge (white surcoats, red crosses, couched lances, pennons, a gold-cross banner) gallop into it. Camera starts low behind the wedge, swings alongside and pushes in. At 5.3 s the line breaks: enemy riders turn and scatter in a wave from the impact point, a dust bank blooms, flare and haze take over. No faces.
- Honest read of the result: light, haze, long shadows, dust and the backlit horizon are far richer than anything in our 2D looks, and it reads at phone size (sun and silhouette at 360 px wide are clear). The figures are weak. Horses and riders are stacked ellipsoids with stick legs; fallen enemies are flat discs; the knight blobs look toy-like up close. The impact frames are close to blown out. A day of modelling and grading would improve it; this was about 1 hour of work for one shot. It is not final-quality as is.

## Next to our current look
Current Short `channels/fallen-crowns/videos/_radar/shorts/montgisard-boy-king.mp4` (1080x1920, 24 fps, 40 s) is a flat stained-glass 2D look: tiled windows, a crowned figure, a row of red-white riders, a paper caption scroll. Frames sampled at 3 s, 15 s, 30 s are in `/tmp/claude-0/s/020658664955/scratchpad/cpp3d/ref_sheet.png`.
- Ours: graphic, consistent with the channel brand, and legible. Little depth and little motion; every frame is a diorama.
- C++ shot: cinematic depth, real camera move, parallax, atmosphere, a sense of scale (small band against a huge host), which is exactly the story of this beat. Less on-brand: it is a realistic dawn, not stained glass.
- Best use is as a contrast cut inside a stained-glass Short (the "insert styles" idea) rather than a replacement look.

## Render cost (measured)
Measured here: 1080x1920, supersample 2, 240 frames, under `systemd-run -p MemoryMax=3G nice -n 10`.
- 0.82 s per frame wall (3 min 16 s for 8 s of video, including libx264 encode). User time 203 s, 120% CPU: the renderer is single-threaded, ffmpeg the rest. Peak RAM 570 MB (limit 3 GB not close). At 540x960 it was about 0.25 s per frame.
- Frames are independent (`main w h start count`), so any number of processes can split a shot, about 0.6 GB each.

| Job | Frames | One core | This server (4 vCPU, shared with production, plan on 2 procs) | GCP `c2d-highcpu-16` Spot (16 procs) |
|---|---|---|---|---|
| 8 s shot at 30 fps | 240 | 3.3 min | about 2 min | about 20 s |
| 45 s Short, all C++ (24 fps, 1080 frames) | 1080 | 15 min | about 8 min | about 1.5 min |
| 25 min film, all C++ (24 fps 1920x1080 same pixel count) | 36000 | 8.2 h | about 4 h with 2 procs, about 2 h with 4 (production would stall) | about 35 min |
| 25 min film with 16 shots of 8 s as inserts | 3840 | 53 min | about 27 min | about 4 min |
GCP numbers are extrapolated from per-core speed with ideal scaling, not measured; c2d cores are probably the same or faster. Spot cost about $0.15/h per `docs/ops/gcp-burst-workers.md`, so a full 45 s Short is about a cent of compute and a 25 min film about $0.10, plus a Spot interruption risk. This scene is mid-weight (95k triangles, 52-slice haze volume); crowds, close-ups or finer haze would cost more. Do not run the film-length case on this server.

## How it would plug in
Our Short looks (`pipeline/short_variants.py`) are HTML pages at 1080x1920 rendered by the Lemo-Opuscar contract (`variants/<look>/page/index.html`, `slot.json`, `window.DUR`). A C++ look has no page. Options, cheapest first:
1. **Insert shots (recommended first step).** `pipeline/inserts.py` already cuts a rendered clip into a film or Short (`render`, `fit`, `render_range`). Add a look kind "clip" whose `render()` runs a compiled shot binary (`mg W H start count | ffmpeg`) instead of the page runner, at 24 fps. Needs one renderq job per shot (`render:*` kind, runs on the GCP worker) and a per-shot `.cpp` per beat.
2. **Whole Short as a variant look.** `short_variants.build` would need a branch that accepts a prebuilt `picture.mp4` instead of a page. The recipe contract (`pipeline/recipe.py`) is the right place, not a slug branch in shared code. Every beat of 40 s still needs its own scene code.
3. **Template shots.** The real saving is a small library of parameterised shots (charge, march, siege, sea, city skyline at dawn) that take positions, counts, colours and time of day from JSON, so Claude writes JSON rather than C++ per Short. The test shot is already about 80% parameterisable.
Constraints from CLAUDE.md that apply: render through the render queue, not inline; `ensure_local` for archived media; no bible edit (a new look would need it in `bible/rules.yaml` `inserts: styles:` and the owner's approval); music and Chatterbox narration are added by the existing mixer (the shot is silent).

## Risks
- Authoring cost: each new subject needs C++ written by Claude. The skill's own guidance asks for a hard-beat test, review passes and sound; a good shot is hours, not minutes, until a template library exists.
- Figure quality: people and horses are the weak point. Skill rules forbid flat 2D puppets and ask for real 3D performance; at the polish of this test the riders look like toys. Safe subjects are silhouettes, crowds, landscape, weather, ships, architecture and maps; dangerous ones are faces and close-ups.
- Single-threaded CPU renderer: acceptable for inserts, slow for whole films on the 4-vCPU server; fine on GCP.
- Brand drift: realistic dusk cinematography beside stained-glass 2D needs a deliberate rule (inserts only, or a graded look).
- Review gate: skill says GPT-6.3-Astra + Video Tool must review finished films; not available here. Our own gates (draft, final, direction) still apply and nobody here has approved this.
- Sound and fps: shot is silent and rendered at 30 fps; pipeline Shorts are 24 fps. Re-time at the render (the shot is frame-index driven).
- Toolchain and licence: needs clang++ for the repo's own `render.py` (g++ works for custom shots); MIT, so reuse is allowed, attribution file should be kept if any of the study code ships. The repo mentions optional narration via OpenAI; do not use it (Chatterbox only).
- Upstream: 131 MB repo, small project; code in `/root/ext` is untrusted third-party C++ and should not run on the production box outside the memory-capped, niced scope used here.

## Verdict
Worth pursuing narrowly. Not good enough as a whole-Short look today; promising as 5-10 s atmosphere inserts and cold-open establishing shots (dawn, dust, hosts, fleets, skylines), where it adds the depth our 2D looks lack at a render cost of cents on GCP. Next step if the owner agrees: build 3 parameterised shot templates and cut one into a real Short as an insert, then judge on a phone.
