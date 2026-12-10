# Long-form YouTube pipeline (35–40 min documentaries)

Topic → research → outline → chapter scripts → TTS → scene plan → visuals → render → package → (your approval) → upload.
Every stage writes files into `channels/mark2market/videos/<id>/` and is resumable; a crash picks up where it stopped.

## One-time setup (Mac)
```bash
cd ~/Documents/video_creation_pipeline/longform
brew install ffmpeg python@3.12
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add ANTHROPIC_API_KEY and OPENAI_API_KEY at minimum
git init && git add -A && git commit -m "scaffold"
```
Edit `config.yaml` → `channel:` block once the niche is decided.

## Make a video
```bash
source .venv/bin/activate
python run.py new "How the 1992 Harshad Mehta scam broke Indian markets"
python run.py go <id>           # runs to package, then pauses for review
open channels/mark2market/videos/<id>/final.mp4      # watch it, read script/, check thumbnail.jpg
python run.py approve <id>
python run.py go <id>           # uploads (private by default)
python run.py status
```
To redo a stage, delete its output files (e.g. `channels/mark2market/videos/<id>/scenes/`) and run `python run.py go <id> --from scenes`.

## Folder per video
| file | stage |
|---|---|
| research.md | research (Claude + web search, with source URLs) |
| outline.json | outline (chapters, beats, word budgets) |
| script/chNN.md | script (draft + editor pass per chapter) |
| audio/chNN.wav | tts |
| scenes/chNN.json | scene plan with timing |
| assets/*.jpg | one visual per scene |
| render/chNN.mp4, final.mp4, captions.srt | render |
| package.json, thumbnail.jpg | package |
| state.json | progress, cost log, YouTube id |

## Providers (config.yaml)
- **images.provider: agy** (default since 10 Dec 2026) – Google Antigravity via `tools/agy_image.py`: cheap generated stills for stock scenes and thumbnails, falling back to Pexels. Others: `placeholder` (free text cards for tests), `fal` (Flux, `FAL_KEY`), `stock` (Pexels only).
- **stock scenes** use Pexels when `PEXELS_API_KEY` is set.
- **tts.provider**: `openai` (default) or `elevenlabs`.

## YouTube upload
1. Google Cloud console → new project → enable **YouTube Data API v3**.
2. OAuth consent screen (External, add yourself as test user) → Credentials → OAuth client ID → **Desktop app** → download as `client_secret.json` into this folder.
3. First upload signs in once and saves `token.json` for later runs. On the headless server it prints a Google link and waits on port 8765: see docs/server.md "Sign-ins" 4.
4. Apply for the API compliance audit early — unaudited projects can only upload private videos.
5. Phone-verify the channel (needed for videos over 15 min).

## Automation
`launchd/com.shubham.ytlongform.plist` runs `python run.py next` nightly at 02:15 (takes the next line from `channels/mark2market/topics.txt`). It still stops before upload until you approve. Install steps are in the plist header.

## Known TODOs (next iterations)
- Charts: generate real matplotlib charts from LLM-specified data (currently routed to image generation).
- Maps renderer for `map` scenes.
- Exact caption/scene sync using TTS word timestamps (currently proportional by word count).
- Short stock video clips (Pexels videos) mixed in alongside stills.
