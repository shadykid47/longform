#!/usr/bin/env python3
"""Style matrix: render every Lemo-Opuscar style on a given node through the real render queue, record the time of
every stage, and decide where each style should render in production.

  .venv/bin/python tools/style_matrix.py submit --node runpod|lf-render-1 [--slugs a,b] [--level 3] [--failed-only RUN]
  .venv/bin/python tools/style_matrix.py report [--run RUN ...]     reports/render-matrix-<date>.md + style-times.json
  .venv/bin/python tools/style_matrix.py routes                     logs/queue/style-routes.json from the times

Jobs are ordinary style-sample jobs pinned to the node (meta.only) with STYLE_TRACE=1, so the job log carries every build
command with its start time (bash -x, PS4 "+[epoch] "). Stages from those lines: setup (fonts, fetch, data), tts, asr,
audio (events, score, mix), render (video.mjs frames), mux, other. Totals and sync times come from
logs/queue/metrics.jsonl (tools/render_metrics.py). Runs: logs/queue/matrix/<run>.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from pipeline import renderq as rq  # noqa: E402
import style_samples as ss  # noqa: E402

MDIR = rq.QDIR / "matrix"
TIMES = rq.QDIR / "style-times.json"
ROUTES = rq.QDIR / "style-routes.json"
STAGES = [("render", r"video\.mjs"), ("tts", r"tts(_zh)?\.py|kokoro"), ("asr", r"asr_check"),
          ("mux", r"mux\.sh|ffmpeg"), ("audio", r"events\.mjs|score|mix\.py|pluck|sampler|check_mix"),
          ("setup", r"fonts|fetch|pip |venv|data|walls|trace\.py|profile\.py|build_data|export\.mjs|subs\.mjs"),
          ("still", r"still\.mjs|srt\.py|cp ")]


def rate_for(machine: str) -> float:
    if machine.startswith("runpod"):
        try:
            import runpod_api as rp
            st = rp.state()
            return float(st.get("rate") or 0.22)
        except Exception:
            return 0.22
    return 0.0   # GCP VM on trial credit; the server is a fixed cost


def submit(node: str, slugs: list[str] | None, level: int, failed_from: str | None) -> str:
    run = f"{rq.now():%m%d-%H%M}-{node}"
    MDIR.mkdir(parents=True, exist_ok=True)
    want = slugs or [s[0] for s in ss.all_styles() if s[0] not in ss.rejected()]
    if failed_from:
        prev = json.loads((MDIR / f"{failed_from}.json").read_text())
        res = {r["slug"]: r for r in analyse(prev)}
        want = [s for s in want if res.get(s, {}).get("status") != "ok"]
    gpu = node.startswith("runpod")
    jobs = {}
    for slug in want:
        name = next((s[1] for s in ss.all_styles() if s[0] == slug), slug)
        env = {"ASR_WARN_ONLY": "1", "LEMO_ANGLE": "vulkan" if gpu else "swiftshader", "PATH": ss.FF7_PATH, "STYLE_TRACE": "1"}
        if not gpu:
            env["WORKERS"] = "6"
        meta = {"only": node, "matrix": run, "via": "matrix", **({"needs": ["gpu"]} if gpu else {})}
        jid = rq.submit(channel="_network", kind="style-sample", video=f"style-{slug}", level=level, env=env, meta=meta,
                        title=f"Matrix {node}: {name}", argv=[str(ROOT / ".venv/bin/python"), str(ROOT / "tools/style_samples.py"),
                                                               "build", slug])
        j = rq.get(jid)
        if (j.get("meta") or {}).get("matrix") != run:
            print(f"{slug}: an active job already exists ({jid}), skipped")
            continue
        jobs[slug] = jid
    (MDIR / f"{run}.json").write_text(json.dumps({"run": run, "node": node, "submitted": rq.ts(), "jobs": jobs}, indent=1))
    print(f"run {run}: {len(jobs)} jobs queued for {node}")
    return run


def metrics() -> dict:
    out = {}
    try:
        for line in (rq.QDIR / "metrics.jsonl").read_text().splitlines():
            try:
                m = json.loads(line)
                out[m["id"]] = m
            except ValueError:
                pass
    except OSError:
        pass
    return out


def stages(log: Path) -> dict:
    """Seconds per stage from the bash -x trace lines in a job log."""
    try:
        lines = log.read_text(errors="replace").splitlines()
    except OSError:
        return {}
    marks = []
    for ln in lines:
        m = re.match(r"^\++\[(\d+)\] (.*)$", ln)
        if m:
            marks.append((int(m.group(1)), m.group(2)))
    out: dict = defaultdict(float)
    for (t, cmd), (t2, _) in zip(marks, marks[1:] + [(marks[-1][0] if marks else 0, "")]):
        st = next((name for name, pat in STAGES if re.search(pat, cmd)), "other")
        out[st] += max(0, t2 - t)
    fr = next((re.search(r"(\d+) frames (\d+)s", ln) for ln in reversed(lines) if re.search(r"done .* \d+ frames \d+s", ln)), None)
    if fr:
        out["frames"], out["frame_render_s"] = int(fr.group(1)), int(fr.group(2))
    chk = next((ln for ln in reversed(lines) if ln.startswith("=== render_check:")), "")
    out["check"] = "ok" if "render_check: ok" in chk else ("FAILED" if chk else "")
    err = [ln for ln in lines if re.search(r"Error|error:|✗|Traceback|failed", ln) and not ln.startswith("+")][-3:]
    out["errors"] = [e[:200] for e in err]
    return dict(out)


def analyse(run: dict) -> list[dict]:
    mets, rows = metrics(), []
    for slug, jid in run["jobs"].items():
        j, m = rq.get(jid) or {}, metrics_for(mets, jid)
        st = (m or {}).get("status") or j.get("status") or "?"
        log = rq.QDIR / f"{jid}.log"
        sg = stages(log)
        run_s = (m or {}).get("run_s")
        machine = (m or {}).get("machine") or j.get("remote") or run["node"]
        rows.append({"slug": slug, "job": jid, "node": run["node"], "machine": machine, "status": st,
                     "run_s": run_s, "sync_up_s": (m or {}).get("sync_up_s") or j.get("sync_up_s"),
                     "sync_down_s": (m or {}).get("sync_down_s") or j.get("sync_down_s"),
                     "ready_s": j.get("machine_ready_s"),
                     "cost_usd": round((run_s or 0) / 3600 * rate_for(str(machine)), 4) if run_s else None, **sg})
    return rows


def metrics_for(mets: dict, jid: str) -> dict | None:
    return mets.get(jid)


def fmt(s) -> str:
    if s is None:
        return "–"
    s = float(s)
    return f"{s / 60:.1f}m" if s >= 90 else f"{s:.0f}s"


def report(runs: list[str]) -> Path:
    files = [MDIR / f"{r}.json" for r in runs] if runs else sorted(MDIR.glob("*.json"))
    allrows = []
    for f in files:
        allrows += analyse(json.loads(f.read_text()))
    times = {}
    try:
        times = json.loads(TIMES.read_text())
    except (OSError, ValueError):
        pass
    for r in allrows:
        if r["status"] in ("ok", "failed"):
            times.setdefault(r["slug"], {})[r["node"]] = {k: r.get(k) for k in (
                "status", "run_s", "sync_up_s", "sync_down_s", "render", "tts", "asr", "audio", "mux", "setup", "still",
                "other", "frames", "frame_render_s", "cost_usd", "check", "job")} | {"at": rq.ts()}
    TIMES.write_text(json.dumps(times, indent=1))
    nodes = sorted({n for t in times.values() for n in t})
    L = [f"# Render matrix, {rq.now():%Y-%m-%d %H:%M}", "",
         "Time per style per node (latest run of each). Stages from the build trace; total = job wall time on the node "
         "(sync excluded). Cost: RunPod rate x run time; GCP trial credit and the server count as 0.", ""]
    ok = {n: sum(1 for t in times.values() if (t.get(n) or {}).get("status") == "ok") for n in nodes}
    tot = {n: sum(1 for t in times.values() if n in t) for n in nodes}
    L += ["| node | ok / run | total render time | cost |", "|---|---|---|---|"]
    for n in nodes:
        rs = [t[n] for t in times.values() if n in t and t[n].get("status") == "ok"]
        L.append(f"| {n} | {ok[n]} / {tot[n]} | {fmt(sum(r.get('run_s') or 0 for r in rs))} | "
                 f"${sum(r.get('cost_usd') or 0 for r in rs):.2f} |")
    L += ["", "| style | " + " | ".join(f"{n} total | {n} render (fps) | {n} tts+asr | {n} sync" for n in nodes)
          + " | faster | status |", "|---|" + "---|" * (4 * len(nodes) + 2)]
    for slug in sorted(times):
        t, cells, best = times[slug], [], {}
        for n in nodes:
            r = t.get(n)
            if not r:
                cells += ["", "", "", ""]
                continue
            fps = f" ({r['frames'] / r['frame_render_s']:.1f})" if r.get("frames") and r.get("frame_render_s") else ""
            mark = "" if r.get("status") == "ok" else " ✗"
            cells += [fmt(r.get("run_s")) + mark, fmt(r.get("render")) + fps,
                      fmt((r.get("tts") or 0) + (r.get("asr") or 0)), fmt((r.get("sync_up_s") or 0) + (r.get("sync_down_s") or 0))]
            if r.get("status") == "ok" and r.get("run_s"):
                best[n] = r["run_s"]
        fastest = min(best, key=best.get) if best else "–"
        stat = "ok" if all((t.get(n) or {}).get("status") == "ok" for n in t) else "FAIL: " + ", ".join(
            n for n in t if t[n].get("status") != "ok")
        L.append(f"| {slug} | " + " | ".join(cells) + f" | {fastest} | {stat} |")
    fails = [(s, n, r) for s, t in times.items() for n, r in t.items() if r.get("status") != "ok"]
    if fails:
        L += ["", "## Failures", ""]
        for s, n, r in fails:
            row = next((x for x in allrows if x["slug"] == s and x["node"] == n), {})
            L.append(f"- **{s}** on {n} (job {r.get('job')}): " + " / ".join(row.get("errors") or ["see the job log"]))
    out = ROOT / "reports" / f"render-matrix-{rq.now():%Y-%m-%d}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n")
    print(f"wrote {out} ({len(times)} styles, nodes {', '.join(nodes)})")
    return out


def routes() -> dict:
    """gpu when the GPU node renders the style at least 2x faster than the CPU node (or only the GPU node passes);
    cpu otherwise. Styles without times keep a static guess: WebGL/three.js in the demo -> gpu."""
    try:
        times = json.loads(TIMES.read_text())
    except (OSError, ValueError):
        times = {}
    out = {}
    for slug, *_ in ss.all_styles():
        t = times.get(slug, {})
        g = next((v for k, v in t.items() if k.startswith("runpod") and v.get("status") == "ok"), None)
        c = next((v for k, v in t.items() if not k.startswith("runpod") and v.get("status") == "ok"), None)
        if g and c:
            r = "gpu" if (c["run_s"] or 1e9) > 2 * (g["run_s"] or 0) else "cpu"
            why = f"cpu {fmt(c['run_s'])} vs gpu {fmt(g['run_s'])}"
        elif g:
            r, why = "gpu", "only the GPU node rendered it"
        elif c:
            r, why = "cpu", "only the CPU node rendered it so far"
        else:
            webgl = any(re.search(r"webgl|THREE\.|three\.module|getContext\(['\"]webgl", f.read_text(errors="ignore"))
                        for f in (ss.LIB / "styles" / slug / "demo").rglob("*.js") if f.stat().st_size < 3_000_000)
            r, why = ("gpu", "WebGL in the demo (no times yet)") if webgl else ("cpu", "2D canvas (no times yet)")
        out[slug] = {"route": r, "why": why}
    ROUTES.write_text(json.dumps(out, indent=1))
    print(f"wrote {ROUTES}: {sum(v['route'] == 'gpu' for v in out.values())} gpu, "
          f"{sum(v['route'] == 'cpu' for v in out.values())} cpu")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["submit", "report", "routes"])
    ap.add_argument("--node")
    ap.add_argument("--slugs")
    ap.add_argument("--level", type=int, default=3)
    ap.add_argument("--failed-only")
    ap.add_argument("--run", action="append")
    a = ap.parse_args()
    if a.cmd == "submit":
        submit(a.node, a.slugs.split(",") if a.slugs else None, a.level, a.failed_only)
    elif a.cmd == "report":
        report(a.run or [])
    else:
        routes()
