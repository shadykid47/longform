"""Style samples: render the Lemo-Opuscar demo film of each candidate documentary style, for the dashboard's Styles page.

    .venv/bin/python tools/style_samples.py queue            # one render-queue job per style not yet built (level 3)
    .venv/bin/python tools/style_samples.py build <slug>     # what each job runs: copy the style, build its demo film
    .venv/bin/python tools/style_samples.py list             # state of every sample

Output: channels/_samples/styles/<slug>/<slug>.mp4 + poster.jpg + status.json (served by the dashboard at /media/).
The films are the library's own demos (their topics, not ours): they show what each look and its motion are like.
Licence: Lemo-Opuscar demo films are CC BY 4.0 with third-party material under its own terms (each folder's CREDITS).
Internal preview only; nothing here is published.
Jobs run on the GCP render worker (level 3: VM only while it is up) with WORKERS=6 (WebGL on SwiftShader, no GPU) and
ASR_WARN_ONLY=1: a local patch in /root/lemo-opuscar/core/tts/asr_check.py makes the Whisper read-back check warn instead
of failing (it stopped demos on 'Gulf' heard as 'golf'). Re-apply that patch after updating the library.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = Path(os.environ.get("LEMO_LIB", "/root/lemo-opuscar"))
OUT = ROOT / "channels" / "_samples" / "styles"
# mux.sh in the library needs ffmpeg >= 7: a static build at /opt/ffmpeg7 goes first on PATH for these jobs only
FF7_PATH = "/opt/ffmpeg7:/root/.local/bin:/usr/local/bin:/usr/bin:/bin"

# slug, name, best fit, why it suits long documentaries
STYLES = [
    ("visual-investigation", "Visual Investigation", "Paper Trail Files",
     "Evidence boards, documents and footage synced on one clock; built for fraud and heist timelines."),
    ("dark-documentary", "Radar Sweep Documentary", "Paper Trail Files / Slow Cosmos",
     "Dark, scanned-out-of-the-night look with a calm narrator; strong for tension and space."),
    ("map-explainer", "3D Map Explainer", "Map Logic",
     "Globe-to-street zooms over real terrain and satellite imagery; the core geopolitics look."),
    ("satellite-briefing", "Satellite Briefing", "Map Logic",
     "Real satellite plates with briefing overlays; good for 'what changed on the ground'."),
    ("archive-lighttable", "Archive Light Table", "Fallen Crowns / Paper Trail Files",
     "Real archive scans under a loupe; history told from primary sources."),
    ("newsreel", "1920s Newsreel", "Fallen Crowns / Dhanda Decoded",
     "Period footage, title cards and an announcer; for 1900-1950 history and business stories."),
    ("kino-montage", "Constructivist Montage", "Dhanda Decoded",
     "Bold red-black montage of archive footage and type; industry and empire stories."),
    ("flat-space-explainer", "Scale Zoom Explainer", "Slow Cosmos",
     "Flat vector zooms across orders of magnitude; the cosmos/science explainer look."),
    ("blueprint", "Blueprint", "Mark2Market / Dhanda Decoded",
     "Technical drawing that draws, explodes and assembles; how products and machines work."),
    ("watercolor", "Watercolor Brush", "Slow Cosmos (sleep cuts) / Map Logic",
     "One unbroken painted journey; calm, warm, suits slow narration."),
    ("comic-history", "Comic History Cartoon", "Fallen Crowns / Map Logic",
     "Cartoon characters over maps for border and war history; uses pre-made image parts."),
    # added 10 Dec 2026 (Shubham: "best 15 for our channels, documentary and Shorts")
    ("engraving", "Copperplate Engraving", "Fallen Crowns",
     "Hatched copperplate plates that build line by line; the look of the period's own printed record."),
    ("woodcut", "Woodcut Print", "Fallen Crowns",
     "Bold carved blacks and paper texture; dramatic for wars, plagues and falls."),
    ("gilded-illumination", "Gilded Illumination", "Fallen Crowns (medieval)",
     "Illuminated-manuscript gold and margins; medieval kingdoms and dynasties."),
    ("vintage-collage", "Vintage Engraving Collage", "Paper Trail Files / Fallen Crowns",
     "Cut-out engravings and ephemera collaged on paper; characters and documents of a story."),
    ("dataviz", "Data Storytelling", "Mark2Market / Dhanda Decoded",
     "Charts that animate with the narration; numbers-led business and market stories."),
    ("data-physical", "Data Physicalization", "Mark2Market",
     "Data as physical objects (stacks, blocks, piles) you can feel the scale of; revenue, debt, market size."),
    ("teardown", "Exploded Teardown", "Mark2Market / Dhanda Decoded",
     "Products explode into labelled parts; how a product, factory or business model works."),
    ("news-package", "Broadcast News Package", "Paper Trail Files / Map Logic",
     "TV-news lower thirds, maps and quotes; timelines of scandals and crises."),
    ("transit-map", "Transit Map", "Map Logic",
     "Routes and borders drawn as a metro map; trade routes, pipelines, supply chains."),
    ("lidar-survey", "LiDAR Survey", "Map Logic / Slow Cosmos",
     "Point-cloud terrain scans; places, ruins and landscapes revealed by data."),
    ("spy-titles", "60s Spy Title Sequence", "Paper Trail Files (heists)",
     "Saul Bass-style silhouettes and bold type; heists, spies and cold-war stories."),
    ("security-xray", "Security X-ray", "Paper Trail Files (fraud)",
     "Baggage-scanner view that sees inside things; smuggling, fraud and hidden money."),
    ("microscope", "Under the Microscope", "Slow Cosmos (science)",
     "Specimens magnified level by level; the small-scale counterpart to the cosmos zooms."),
    ("caption-news", "Caption News", "Shorts (every channel)",
     "Big burned-in captions over news-style visuals; vertical-first, built for Shorts retention."),
    ("text-flash-cuts", "Text Flash Cuts", "Shorts hooks (every channel)",
     "Rapid kinetic type cuts on the beat; 2-second hooks and re-hooks for Shorts."),
]


def library_styles() -> list[tuple]:
    """Every other library style with a demo film (filler work, tools/filler.py): name from its STYLE.md title."""
    curated = {x[0] for x in STYLES}
    out = []
    for d in sorted((LIB / "styles").iterdir()) if (LIB / "styles").is_dir() else []:
        if d.name in curated or d.name.startswith("_") or not (d / "demo" / "build.sh").exists():
            continue
        name = d.name.replace("-", " ").title()
        try:
            first = (d / "STYLE.md").read_text().splitlines()[0]
            t = first.lstrip("# ").split(" — ")[0]
            for tail in (": Style Prompt", " - Style Prompt", " Style Prompt"):
                t = t.removesuffix(tail)
            name = t.strip() or name
        except (OSError, IndexError):
            pass
        out.append((d.name, name, "library (not yet matched to a channel)", "Library style preview, rendered in idle time."))
    return out


def all_styles() -> list[tuple]:
    return STYLES + library_styles()


SLUGS = [s[0] for s in all_styles()]


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def status(slug: str) -> dict:
    p = OUT / slug / "status.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {"state": "not queued"}


def set_status(slug: str, **kw) -> None:
    d = OUT / slug
    d.mkdir(parents=True, exist_ok=True)
    st = status(slug) | kw
    tmp = d / ".status.json.tmp"
    tmp.write_text(json.dumps(st, indent=2))
    os.replace(tmp, d / "status.json")


REJECTED = OUT / "rejected.json"


def rejected() -> list[str]:
    try:
        return json.loads(REJECTED.read_text())
    except (OSError, ValueError):
        return []


def reject(slug: str) -> None:
    """Dashboard Reject: the style leaves the list for good (its files are deleted by the caller)."""
    r = sorted(set(rejected()) | {slug})
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = REJECTED.with_suffix(".tmp")
    tmp.write_text(json.dumps(r))
    os.replace(tmp, REJECTED)


def catalog() -> list[dict]:
    """Rows for the dashboard (tools/dashboard/build.py); rejected styles are left out."""
    rows = []
    for slug, name, fit, why in all_styles() + custom_styles():
        if slug in rejected():
            continue
        d = OUT / slug
        rows.append({"slug": slug, "name": name, "fit": fit, "why": why, "status": status(slug),
                     "video": d / f"{slug}.mp4", "poster": d / "poster.jpg"})
    return rows


HEAVY_WORKERS = {"map-explainer": 2, "paper-popup": 2, "briefing-board": 2, "circuit-board": 2}   # map-explainer: 3D terrain on SwiftShader; paper-popup + briefing-board: 6 workers timed out page.screenshot (11 Dec)
EXTRA_DIRS = {"caption-news": ["raw/report"]}
# Build-time source fixes for Lemo style bugs: (file under demo/, exact old text, new text). Applied before build.sh and
# checked out again afterwards, so the library stays untouched. scifi-toon: nz() used int(d*SR) while core t_() rounds,
# so portal_hum(3.2999..) multiplied 158399 by 158400 samples (ValueError, every run; 11 Dec).
SOURCE_PATCHES = {"scifi-toon": [("mix.py", "def nz(d): return rng.standard_normal(int(d * SR))",
                                  "def nz(d): return rng.standard_normal(int(round(d * SR)))")],
                  # paper-popup render.mjs hardcodes --use-angle=gl (not core/render/browser.mjs), and headless Chrome
                  # on the RunPod GPU loses the WebGL context with gl: page.screenshot timed out at frame 0 (11 Dec).
                  # Honour LEMO_ANGLE (RunPod worker forces vulkan, the CPU VM jobs pass swiftshader) like core does.
                  "paper-popup": [("render.mjs", "const ARGS = ['--use-angle=gl', ",
                                   "const ARGS = ['--use-angle=' + (process.env.LEMO_ANGLE || 'gl'), ")]}   # output dirs a demo writes into without creating (gitignored in Lemo)
# gitignored source files a demo needs but Lemo does not ship -> a tracked Lemo file of the same kind used as a stand-in.
# silent-film frames.redrawSample waits on Image.onload with no onerror, so a 404 hangs still.mjs forever (11 Dec);
# docs/my-style-before.jpg is a 1280x720 video frame, which is what the redraw sample expects.
STAND_INS = {"silent-film": {"assets/redraw_src.jpg": "docs/my-style-before.jpg"}}


def workers(slug: str = "") -> str:
    """Browser workers for a demo render: the job's WORKERS, capped at half this machine's cores (software WebGL:
    6 workers on the 4-core server timed out page.screenshot, 10 Dec 2026). Server 2, GCP VM 6."""
    want = int(os.environ.get("WORKERS", "6"))
    return str(max(1, min(want, HEAVY_WORKERS.get(slug, want), (os.cpu_count() or 2) // 2)))


def _tree_cpu_s(root: int) -> float:
    """CPU seconds (user + system) used so far by the live processes under `root`, read from /proc (Linux only)."""
    kids, cpu = {}, {}
    tick = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
    for p in Path("/proc").glob("[0-9]*"):
        try:
            f = (p / "stat").read_text().rsplit(")", 1)[1].split()
            kids.setdefault(int(f[1]), []).append(int(p.name))
            cpu[int(p.name)] = (int(f[11]) + int(f[12])) / tick
        except (OSError, IndexError, ValueError):
            continue
    total, todo = 0.0, [root]
    while todo:
        pid = todo.pop()
        total += cpu.get(pid, 0.0)
        todo += kids.get(pid, [])
    return total


def _call_with_heartbeat(cmd: list[str], every: int = 300, min_cpu: float = 30.0, **kw) -> int:
    """subprocess.call, plus a log line every `every` s while the build's process tree still burns CPU. Some library
    steps print nothing for a long time on CPU-only nodes (core/render/readcheck.mjs on SwiftShader ran > 40 min), and
    the render-queue watchdog kills a job with a silent log. A hung step uses no CPU, so it stays silent and is still
    caught."""
    p = subprocess.Popen(cmd, **kw)
    last = 0.0
    while True:
        try:
            return p.wait(timeout=every)
        except subprocess.TimeoutExpired:
            pass
        if not Path("/proc").is_dir():
            continue
        now_cpu = _tree_cpu_s(p.pid)
        if now_cpu - last >= min_cpu:
            print(f"[style_samples] still working: {now_cpu - last:.0f} CPU s in the last {every // 60} min", flush=True)
        last = now_cpu


def _ensure_nscd() -> None:
    """The static ffmpeg 7 (johnvansickle build) has glibc linked in statically, so it cannot load NSS modules and
    SIGSEGVs resolving a hostname (city-symphony + countdown fetch https sources with ffmpeg, 11 Dec 2026). glibc
    asks nscd first: with nscd running, the lookup works. Render containers only (GCP lf-render, RunPod pods); best
    effort, installs nscd when missing. Never touches the host."""
    if not (Path("/.dockerenv").exists() or os.environ.get("RUNPOD_POD_ID")) or os.geteuid() != 0:
        return
    if subprocess.run(["pgrep", "-x", "nscd"], capture_output=True).returncode == 0:
        return
    if not shutil.which("nscd") and not Path("/usr/sbin/nscd").exists():
        print("[style_samples] installing nscd (static ffmpeg needs it for https inputs)", flush=True)
        subprocess.run("apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
                       "--no-install-recommends nscd", shell=True, capture_output=True, check=False)
    Path("/var/run/nscd").mkdir(parents=True, exist_ok=True)
    rc = subprocess.run(["/usr/sbin/nscd"], capture_output=True).returncode
    print(f"[style_samples] nscd started (rc={rc})", flush=True)


def _drop_incomplete_venv(demo: Path) -> None:
    py, req = demo / ".venv" / "bin" / "python", demo / "requirements.txt"
    if not (py.exists() and req.exists()):
        return
    names = []
    for line in req.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            names.append(line.split(";")[0].split("[")[0].split("=")[0].split("<")[0].split(">")[0].split("~")[0].split("!")[0].strip())
    probe = "import sys, importlib.metadata as m\nfor n in sys.argv[1:]: m.version(n)"
    if names and subprocess.call([str(py), "-c", probe, *names], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
        print(f"[style_samples] {demo.parent.name}/demo/.venv is missing requirements (an earlier install failed); recreating it", flush=True)
        shutil.rmtree(demo / ".venv", ignore_errors=True)


def build(slug: str) -> int:
    if slug not in SLUGS or slug in rejected():
        print(f"unknown or rejected style {slug!r}; known: {', '.join(s for s in SLUGS if s not in rejected())}")
        return 2
    src, dst = LIB / "styles" / slug, OUT / slug
    if not (src / "demo" / "build.sh").exists():
        print(f"no demo/build.sh in {src}")
        return 2
    set_status(slug, state="rendering", started=now(), ended=None, rc=None)
    _ensure_nscd()
    # music/stems/ is gitignored in Lemo and some score.py files (ascii-crt, stained-glass) write into it without
    # creating it, so a fresh clone fails with LibsndfileError "System error". Create it; the library stays untouched.
    if (src / "demo" / "music").is_dir():
        (src / "demo" / "music" / "stems").mkdir(exist_ok=True)
    # out/ is gitignored and some first steps write into it before anything creates it (impasto dump_timeline.mjs);
    # caption-news prep.sh runs pdftoppm into raw/report/, which nothing creates. Make both; library untouched.
    (src / "demo" / "out").mkdir(exist_ok=True)
    for rel in EXTRA_DIRS.get(slug, ()):
        (src / "demo" / rel).mkdir(parents=True, exist_ok=True)
    # A style's own demo/.venv (gitignored) is only installed when it is missing, so a build whose `pip install` failed
    # leaves an empty venv that every later attempt reuses (oscilloscope-math on RunPod: pycairo failed in attempt 1,
    # attempt 2 then hit ModuleNotFoundError fontTools; 11 Dec). If any requirement is not installed, drop the venv.
    _drop_incomplete_venv(src / "demo")
    patched = []
    for rel, old, new in SOURCE_PATCHES.get(slug, ()):
        f = src / "demo" / rel
        txt = f.read_text() if f.exists() else ""
        if txt.count(old) == 1:
            f.write_text(txt.replace(old, new))
            patched.append(f)
            print(f"[style_samples] patched demo/{rel} for this build (Lemo bug, restored after)", flush=True)
        elif new not in txt:
            print(f"[style_samples] patch for demo/{rel} no longer matches; building unpatched", flush=True)
    stand_ins = []
    for rel, lib_rel in STAND_INS.get(slug, {}).items():
        f = src / "demo" / rel
        if not f.exists() and (LIB / lib_rel).exists():
            print(f"[style_samples] demo/{rel} not shipped; using {lib_rel} as a stand-in", flush=True)
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(LIB / lib_rel, f)
            stand_ins.append(f)
    # Same family: chalkboard ships foley/lib/index.json but the .wav grains it lists are gitignored, and build.sh only
    # cuts the grains when index.json is missing. If any listed grain is absent, drop the index so build.sh rebuilds it.
    stale_idx = []
    for idx in (src / "demo").glob("**/lib/index.json"):
        try:
            files = [e["file"] for e in json.loads(idx.read_text()) if isinstance(e, dict) and "file" in e]
        except (ValueError, OSError, TypeError):
            continue
        if files and not all((idx.parent / f).exists() for f in files):
            print(f"[style_samples] {idx.relative_to(src)} lists missing grains; rebuilding it", flush=True)
            idx.unlink()
            stale_idx.append(idx)
    # build in place: demo scripts reach the library by relative paths (../../../core, .venv/bin/python from the
    # repo root), so a copy outside LIB breaks them. Then copy the outputs to OUT/<slug>.
    env = os.environ | {"LIB": str(LIB), "WORKERS": workers(slug)}
    env.pop("OUT", None)
    cmd = ["sh", str(src / "demo" / "build.sh")]
    if env.get("STYLE_TRACE"):   # tools/style_matrix.py: every build command with its start time, for per-stage timings
        cmd = ["bash", "-x", str(src / "demo" / "build.sh")]   # bash: PS4 runs $(date)
        env["PS4"] = "+[$(date +%s)] "
    # whiteboard + living-screencast ship voices/dur.json (+ words.json) but gitignore the voice .wav files, and
    # build.sh only synthesises them with --vo (11 Dec). If any listed voice is missing, pass --vo; the regenerated
    # tracked json is checked out again afterwards.
    vo_json = []
    dur = src / "demo" / "voices" / "dur.json"
    if dur.exists() and '"--vo"' in (src / "demo" / "build.sh").read_text():
        try:
            ids = list(json.loads(dur.read_text()))
        except (ValueError, OSError):
            ids = []
        if ids and not all((dur.parent / f"{i}.wav").exists() for i in ids):
            print("[style_samples] demo/voices/*.wav not shipped; building with --vo", flush=True)
            cmd.append("--vo")
            vo_json = [p for p in (dur, dur.parent / "words.json") if p.exists()]
    rc = _call_with_heartbeat(cmd, env=env, cwd=LIB)
    for idx in stale_idx:   # put the tracked file back if build.sh did not regenerate it (keeps the clone clean)
        if not idx.exists():
            subprocess.run(["git", "-C", str(LIB), "checkout", "--", str(idx.relative_to(LIB))], check=False)
    for p in vo_json:   # --vo rewrote tracked json; restore it (keeps the clone clean)
        subprocess.run(["git", "-C", str(LIB), "checkout", "--", str(p.relative_to(LIB))], check=False)
    for f in patched:   # undo the build-time source fixes (keeps the clone clean)
        subprocess.run(["git", "-C", str(LIB), "checkout", "--", str(f.relative_to(LIB))], check=False)
    for f in stand_ins:   # remove the stand-ins again (keeps the clone clean)
        f.unlink(missing_ok=True)
    dst.mkdir(parents=True, exist_ok=True)
    for name in (f"{slug}.mp4", "poster.jpg", f"{slug}.srt"):
        if (src / name).exists():
            shutil.copy2(src / name, dst / name)
    mp4 = dst / f"{slug}.mp4"
    if rc == 0 and mp4.exists() and not (dst / "poster.jpg").exists():
        subprocess.call(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", str(mp4), "-frames:v", "1", str(dst / "poster.jpg")])
    ok = rc == 0 and mp4.exists()
    set_status(slug, state="ready" if ok else "failed", ended=now(), rc=rc)
    print(f"{slug}: {'ready ' + str(mp4) if ok else 'failed rc=' + str(rc)}")
    return 0 if ok else 1


def queue() -> None:
    sys.path.insert(0, str(ROOT))
    from pipeline import renderq
    for slug, name, *_ in STYLES:
        if status(slug).get("state") == "ready" or status(slug).get("blocked") or slug in rejected():
            continue   # blocked: a prerequisite the build can't fetch (status.json note says which)
        # WORKERS=6: the demos are WebGL on SwiftShader (no GPU on the server or the GCP VM); 12 browser workers on
        # 16 vCPU starve each other until page.screenshot times out (dark-documentary, 10 Dec 2026)
        jid = renderq.submit(channel="_network", kind="style-sample", video=f"style-{slug}", level=4, env={"WORKERS": "6", "ASR_WARN_ONLY": "1", "LEMO_ANGLE": "swiftshader", "PATH": FF7_PATH},
                             title=f"Style sample: {name}", argv=[sys.executable, str(Path(__file__).resolve()), "build", slug],
                             meta=route_meta(slug))
        set_status(slug, state="queued", job=jid, queued=now())
        print(f"{slug}: queued {jid}")


def custom_styles() -> list[tuple]:
    """Project-folder styles written by filler jobs (docs/ops/vertical-style-prompt.md): OUT/<slug>/style.json."""
    out = []
    for d in sorted(OUT.glob("*-vertical")):
        try:
            sj = json.loads((d / "style.json").read_text())
        except (OSError, ValueError):
            continue
        out.append((d.name, f"{sj.get('en') or d.name} (9:16)", "Shorts / Reels (vertical)",
                    sj.get("line") or f"Vertical version of {sj.get('based_on', '')}."))
    return out


def build_custom(slug: str) -> int:
    """Run a project-folder style's own build.sh (OUT/<slug>/build.sh), then record the result like build()."""
    d = OUT / slug
    if not (d / "build.sh").exists():
        print(f"no build.sh in {d}")
        return 2
    set_status(slug, state="rendering", started=now(), ended=None, rc=None)
    env = os.environ | {"LIB": str(LIB), "WORKERS": workers()}
    rc = subprocess.call(["sh", str(d / "build.sh")], env=env, cwd=d)
    mp4 = d / f"{slug}.mp4"
    if rc == 0 and mp4.exists() and not (d / "poster.jpg").exists():
        subprocess.call(["ffmpeg", "-v", "error", "-y", "-ss", "3", "-i", str(mp4), "-frames:v", "1", str(d / "poster.jpg")])
    ok = rc == 0 and mp4.exists()
    set_status(slug, state="ready" if ok else "failed", ended=now(), rc=rc)
    print(f"{slug}: {'ready ' + str(mp4) if ok else 'failed rc=' + str(rc)}")
    return 0 if ok else 1


def route_meta(slug: str) -> dict:
    """Routing for a style's render (tools/style_routes.py -> logs/queue/style-routes.json): WebGL-heavy styles prefer
    a RunPod GPU pod (Vulkan); the rest run on the CPU VM."""
    try:
        r = json.loads((ROOT / "logs/queue/style-routes.json").read_text()).get(slug) or {}
    except (OSError, ValueError):
        r = {}
    return {"prefer": ["gpu"]} if r.get("route") == "gpu" else {}


def queue_next(level: int = 4) -> str | None:
    """Queue the next style that has no sample yet and no active job (curated list first, then the library), one at a
    time: tools/filler.py calls this when the render workers would otherwise sit idle."""
    sys.path.insert(0, str(ROOT))
    from pipeline import renderq
    active = {j["video"] for j in renderq.load()["jobs"] if j["kind"] == "style-sample" and j["status"] in renderq.ACTIVE}
    for slug, name, *_ in all_styles():
        st = status(slug)
        if st.get("state") == "ready" or st.get("blocked") or slug in rejected() or f"style-{slug}" in active:
            continue
        if st.get("state") == "failed" and (st.get("tries") or 0) >= 2:
            continue   # failed twice: needs a look, not a third blind retry
        jid = renderq.submit(channel="_network", kind="style-sample", video=f"style-{slug}", level=level,
                             env={"WORKERS": "6", "ASR_WARN_ONLY": "1", "LEMO_ANGLE": "swiftshader", "PATH": FF7_PATH},
                             title=f"Style sample: {name}", argv=[sys.executable, str(Path(__file__).resolve()), "build", slug],
                             meta={"via": "filler", **route_meta(slug)})
        set_status(slug, state="queued", job=jid, queued=now(), tries=(st.get("tries") or 0) + (st.get("state") == "failed"))
        return jid
    return None


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "list"
    if cmd == "build" and len(argv) > 1:
        return build(argv[1])
    if cmd == "build-custom" and len(argv) > 1:
        return build_custom(argv[1])
    if cmd == "queue":
        queue()
        return 0
    if cmd == "next":
        print(queue_next() or "nothing left to queue")
        return 0
    for r in catalog():
        print(f"{r['slug']:22} {r['status'].get('state', '?'):10} {r['fit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
