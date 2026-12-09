"""Shared helpers: config, per-video state, LLM calls."""
from __future__ import annotations
import json, os, re, subprocess, time
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
# The pipeline (run.py) produces Mark2Market; each channel keeps its own folder under channels/.
CHANNEL_DIR = ROOT / "channels" / "mark2market"


# Full renders of a M2M video, newest look first: Isometric (iso/build.sh, from ai-startups on), then Halftone Dossier.
FINAL_CUTS = ("final_iso.mp4", "final_dossier.mp4")


def finished_cut(d: Path) -> Path | None:
    """The full render in video folder d (iso first, then Dossier), or None if neither exists."""
    return next((d / n for n in FINAL_CUTS if (d / n).exists()), None)
# VENC overrides the video encoder (the Linux render server sets VENC=libx264); videotoolbox exists only on macOS.
if os.environ.get("VENC"):
    CONFIG["render"]["encoder"] = os.environ["VENC"]
elif CONFIG["render"]["encoder"].endswith("_videotoolbox") and os.uname().sysname != "Darwin":
    CONFIG["render"]["encoder"] = "libx264"

STAGES = ["research", "outline", "script", "tts", "align", "scenes", "assets", "render", "package", "upload"]


class Video:
    """One folder per video under channels/mark2market/videos/<id>/, with state.json tracking finished stages."""

    def __init__(self, vid: str, base: Path | None = None):
        self.id = vid
        self.dir = (base or CHANNEL_DIR / "videos") / vid
        self.dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.dir / "state.json"
        self.state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {
            "id": vid, "done": [], "cost_usd": 0.0, "log": []}

    def path(self, *parts) -> Path:
        p = self.dir.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def save(self, own: tuple = ()):
        # Gates and pause are written by the Telegram bot (pipeline/gates.py) while a long `go` holds this state in
        # memory: take them from disk so a stage's log line never overwrites an approval. Approval is never downgraded.
        # `own` names keys this caller is writing on purpose (gates.py passes its gate keys), so disk doesn't win those.
        if self.state_path.exists():
            try:
                disk = json.loads(self.state_path.read_text())
            except Exception:
                disk = {}
            for k in ("gates", "paused"):
                if k in disk and k not in own:
                    self.state[k] = disk[k]
            if disk.get("approved"):
                for k in ("approved", "review_status", "approved_via"):
                    if k in disk and k not in own:
                        self.state[k] = disk[k]
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=2))
        tmp.replace(self.state_path)

    def mark_done(self, stage: str):
        if stage not in self.state["done"]:
            self.state["done"].append(stage)
        self.log(f"stage {stage} done")

    def log(self, msg: str):
        line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
        print(f"[{self.id}] {line}")
        self.state["log"].append(line)
        self.save()

    def add_cost(self, usd: float):
        self.state["cost_usd"] = round(self.state["cost_usd"] + usd, 4)
        self.save()

    def read_json(self, name):
        return json.loads(self.path(name).read_text())

    def write_json(self, name, data):
        self.path(name).write_text(json.dumps(data, indent=2, ensure_ascii=False))


# --- LLM ---------------------------------------------------------------
_client = None

def llm(prompt: str, system: str = "", web_search: bool = False, max_tokens: int | None = None,
        video: Video | None = None) -> str:
    """Call Claude and return the text. web_search=True enables the server-side web search tool."""
    global _client
    if not os.environ.get("ANTHROPIC_API_KEY"):  # no API by design: Claude Code (daily run) writes these files
        raise RuntimeError("no ANTHROPIC_API_KEY: this step's output is written by Claude Code, not the API. "
                           "Write the stage's output file in chat / the daily run, then re-run `python run.py go <id>`")
    import anthropic
    _client = _client or anthropic.Anthropic()
    kwargs = dict(model=CONFIG["llm"]["model"], max_tokens=max_tokens or CONFIG["llm"]["max_tokens"],
                  messages=[{"role": "user", "content": prompt}])
    if system:
        kwargs["system"] = system
    if web_search:
        kwargs["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 8}]
    for attempt in range(4):
        try:
            resp = _client.messages.create(**kwargs)
            break
        except anthropic.APIStatusError as e:
            if e.status_code in (429, 500, 529) and attempt < 3:
                time.sleep(10 * (attempt + 1)); continue
            raise
    if video:
        u = resp.usage  # rough cost log; update rates to current pricing
        video.add_cost(u.input_tokens * 3e-6 + u.output_tokens * 15e-6)
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()


def extract_json(text: str):
    """Pull the first JSON object/array out of an LLM reply."""
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0])
    return json.loads(text[start:text.rfind("}" if text[start] == "{" else "]") + 1])


def prompt_file(name: str, **vars) -> str:
    """Load prompts/<name>.md and fill {placeholders} from channel config + vars."""
    text = (ROOT / "prompts" / f"{name}.md").read_text()
    ctx = {**CONFIG["channel"], **CONFIG["video"], **vars}
    for k, v in ctx.items():
        text = text.replace("{" + k + "}", str(v))
    return text


# --- media helpers ------------------------------------------------------
def sh(cmd: list[str]):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())
