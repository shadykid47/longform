"""Background jobs started from the dashboard (tools/actions.py, tools/dashboard/server.py), run by the render queue.

Every job goes into pipeline/renderq.py and the render worker (tools/renderq_worker.py, systemd render-worker) runs it,
one at a time across all channels, behind /tmp/longform-daily.lock. Shubham sees, cancels and reorders them on the
dashboard. Output: logs/queue/<id>.log. The old registry (logs/jobs.json, tools/server/job.sh) is history only.

Two kinds:
- commands: run.py go, the iso/Dossier build.sh, Fallen Crowns build.py / shorts.py
- claude:   `claude -p` with docs/job-task-prompt.md plus one task (topic proposals, script, scene files, fixes)
No job uploads or posts anything: upload needs state.approved and the prompt forbids it.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import renderq as rq  # noqa: E402

PY = str(ROOT / ".venv" / "bin" / "python")
CLAUDE = ["claude", "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"]


def _where(name: str) -> tuple[str, str, int]:
    """(channel slug, video, level) from a job name '<action>-<video>'."""
    action, _, vid = name.partition("-")
    for d in sorted((ROOT / "channels").glob(f"*/videos/{vid}")) if vid else []:
        if d.is_dir():
            level = 1
            if action in ("final", "rerender"):  # release-blocking when the upload is less than 72 h away
                try:
                    at = json.loads((d / "package.json").read_text()).get("publish_at")
                    level = 0 if at and datetime.fromisoformat(at).replace(tzinfo=None) < datetime.now() + timedelta(hours=72) else 1
                except Exception:
                    pass
            return d.parents[1].name, vid, level
    return "_jobs", vid, 1


def start(name: str, argv: list[str], title: str = "", remote_ok: bool = False) -> str:
    """remote_ok: argv is a pure builder (build.sh/build.py/shorts.py: reads gates, never opens them or uploads), so the
    GCP render worker may run it (pipeline/renderq.remote_safe, docs/ops/gcp-burst-workers.md)."""
    ch, vid, level = _where(name)
    meta = {"via": "dashboard", "quiet": True, **({"remote_ok": True} if remote_ok else {})}
    return rq.submit(channel=ch, video=vid, kind=f"job:{name.partition('-')[0]}", title=title or name, argv=argv,
                     level=level, meta=meta)


def claude(name: str, task: str, title: str = "") -> str:
    prompt = (ROOT / "docs" / "job-task-prompt.md").read_text() + "\n\n## Your task now\n\n" + task.strip() + "\n"
    jid = start(name, [CLAUDE[0], "-p", prompt, *CLAUDE[1:]], title)
    rq.QDIR.mkdir(parents=True, exist_ok=True)
    (rq.QDIR / f"{jid}.task.md").write_text(task.strip() + "\n")
    return jid


def _jobs() -> list[dict]:
    return rq.load()["jobs"]


def running() -> list[tuple[str, dict]]:
    return [(j["id"], j) for j in _jobs() if j["status"] in rq.ACTIVE]


def queued_or_running_text(jid: str) -> str:
    j = rq.get(jid) or {}
    if j.get("status") == "running":
        return "running"
    if j.get("status") == "queued":
        pos = next((i + 1 for i, x in enumerate(rq.ordered()) if x["id"] == jid), "?")
        return f"queued (#{pos} in the render queue)"
    return j.get("status", "unknown")


def finished() -> list[tuple[str, dict]]:
    """Dashboard (formerly Telegram) jobs that ended since the last call: returned once (the notifier reports them)."""
    out = []
    for j in _jobs():
        m = j.get("meta") or {}
        if m.get("via") in ("dashboard", "telegram") and j["status"] not in rq.ACTIVE and not m.get("reported"):
            rq.update(j["id"], meta={**m, "reported": True})
            out.append((j["id"], j))
    return out


def stop(jid: str) -> bool:
    try:
        rq.cancel(jid, via="telegram")
        return True
    except ValueError:
        return False


def tail(jid: str, n: int = 20) -> str:
    j = rq.get(jid)
    log = Path(j["log"]) if j else None
    if not log or not log.exists():
        return "(no log yet)"
    return "\n".join(log.read_text(errors="ignore").splitlines()[-n:])


def recent(n: int = 8) -> list[tuple[str, dict]]:
    return [(j["id"], j) for j in _jobs()[-n:]]


def find(prefix: str) -> str | None:
    """A job id from its full id or a unique fragment (ids are long to type on a phone)."""
    ids = [j["id"] for j in _jobs()]
    if prefix in ids:
        return prefix
    hits = [k for k in ids if prefix in k]
    return hits[-1] if hits else None
