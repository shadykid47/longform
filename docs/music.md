# Music library

One tagged catalog serves every channel, film, scene and Short. The work states what it needs, and the resolver picks a track the channel is cleared to use.

## Pieces
- `assets/music/catalog.json`: one entry per track.
  - Origin: source, licence, credit, status (`pending`, `approved` or `rejected`).
  - Measured shape: duration, BPM, energy 0–1 with a curve per 2 s, shape (`rising`, `falling`, `arc` or `steady`), cut points.
  - Words: moods, tags, description and auto tags.
- `assets/music/sources.yaml`: each library's licence, whether it needs a credit, and `cleared_channels`.
  - Epidemic covers `[mark2market]` only, the channel on its safelist.
  - Pixabay, the YouTube Audio Library, Incompetech and Freesound cover `"*"`, every channel.
- `channels/<slug>/bible/rules.yaml` `music:`: the channel's taste.
  - Allowed sources and moods, words to avoid or prefer, and `repeat_window`.
  - Defaults for long films and Shorts.
  - The Short's `energy_min` and `level_db`.
- `pipeline/music.py`: `find`, `pick`, `sheet`, `credits` and `index`.
  - Used by `render.py` (run.py films), `iso/mix.py` (through `render._pick_tracks`), `fallen-crowns/build.py` and `fallen-crowns/short_build.py`.
- `tools/music.py`: the CLI for agents and for the owner.

## A need
`"tense"`, or `{"mood": ["tense", "somber"], "energy": "low|mid|high|rising|falling|0.7", "feel": "war drums, low strings"}`, or `{"track": "<id>"}`.

Where a need goes:
- **run.py films**: `scenes/moods.json` `{chNN: need}`. The scenes step writes the `music` field there.
- **Fallen Crowns films and Shorts**: the `"music"` field in scenes.json (or look.json). It is a need, a track id, or a cue sheet `[{"at": cue, "need"|"track": ...}]`. With no field, the bible default is used.
- **Shorts cut from a long film**: these keep that film's music.

## Rules the resolver keeps
1. A track is used only when:
   - it is approved;
   - its source (or the track itself) clears the channel;
   - the bible allows that source;
   - it matches none of the bible's `avoid` words.
2. Nothing falls back to an uncleared track. When nothing is allowed, the piece renders without music, and the log says so.
3. A track is not repeated inside a piece while another one fits. A track sits out the channel's next `repeat_window` videos. The history is read from the video folders: `state.json` `music_ids`, and `music.json` beside a film or Short.
4. A Short starts its track at a cut point that already reaches `energy_min`.
5. Credits for tracks that need one go into the description automatically (`render.music_credits`, then publish).

## Adding music
1. Download a track by hand into `assets/music/inbox/<source>/`.
   - Pixabay's terms forbid scraping, and there is no music API for Pixabay or the YouTube Audio Library.
   - Skip Pixabay tracks marked as registered with Content ID.
2. Optional: add a sidecar `<same name>.json` with `{"title", "artist", "url", "credit", "tags", "moods", "description"}`.
   - The credit is required for CC BY tracks (Incompetech, CC tracks from the YouTube Audio Library, Freesound CC BY).
3. Run `python tools/music.py index`. It moves the file to `assets/music/<source>/`, measures it (about 5 s), and adds it as **pending**.
4. Give the track words: `tools/music.py tag <id> --moods tense,dark --tags "war drums, strings" --description "..."`, or use the dashboard.
5. The owner approves or rejects it on the dashboard's Music page. Nothing pending or rejected is ever used.

`tools/music.py gaps <slug>` lists the mood × energy cells with fewer than 2 usable tracks. Source those first.

## Agents
Before writing a music need, run:

`python tools/music.py find <slug> --mood <m> --energy <e> --feel "<words>" [--seconds N]`

Then read the 5 lines it returns. Write the need, or the chosen `track` id. `show <id>` draws the energy curve, and `clip <id>` cuts a 20 s preview.

Never approve tracks, and never add a channel to `cleared_channels` without the owner.

## Generating music (ACE-Step 1.5)
ACE-Step 1.5 is MIT-licensed for both code and weights (github.com/ACE-Music/ACE-Step-1.5, pinned in `pipeline/musicgen.py`). It runs on the RunPod GPU pod through the render queue, the same way narration does.

- **From the CLI:** `python tools/music.py generate <slug> --mood tense --energy rising --feel "war drums" [--seconds 90] [--n 3]`. With `--gaps [--max 4]`, it makes one request per empty mood × energy cell. `--dry` prints the prompts and queues nothing.
- **From the dashboard:** the Music page has a **Generate for gaps** button for each channel in the Gaps panel.
- **The prompt:** `musicgen.caption()` turns a need into an ACE-Step caption. It is an instrumental bed for narration, with no vocals, coloured by the bible's `prefer` words. BPM follows the energy.
- **The job:** kind `music:gen`, which needs `gpu`, so it runs on RunPod only and waits in the queue when no GPU worker is up.
  - On the pod, `tools/musicgen_pod.sh` installs ACE-Step into its own venv, once per pod. It needs torch 2.10/cu128; the repo venv keeps torch 2.6.
  - `tools/musicgen_ace.py` then generates the takes as MP3s with sidecars.
  - The models (about 10 GB) download on a fresh pod. Bake them into a payload part once generation is in regular use.
- **When the takes come back:** `renderq_worker.after()` indexes them. They enter the catalog as **pending**, source `generated`, cleared for every channel. The owner listens and approves on the Music page. Reject takes that sound like a known piece.
- **Platform rules:** declare AI-generated audio where a platform asks.
