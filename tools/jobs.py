"""Background jobs started from Telegram (tools/telegram_bot.py).

Each job runs tools/server/job.sh detached in its own process group. job.sh takes /tmp/longform-daily.lock, so jobs
run one at a time and queue behind the nightly runs. Registry: logs/jobs.json; output: logs/jobs/<id>.log.

Two kinds:
- commands: run.py go, the Dossier build.sh, Fallen Crowns build.py / shorts.py
- claude:   `claude -p` with docs/telegram-task-prompt.md plus one task (topic proposals, script, scene files, fixes)
No job uploads or posts anything: upload needs state.approved and the prompt forbids it.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs" / "jobs"
REG = ROOT / "logs" / "jobs.json"
PY = str(ROOT / ".venv" / "bin" / "python")
CLAUDE = ["claude", "--permission-mode", "acceptEdits", "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch"]


def _load() -> dict:
    try:
        return json.loads(REG.read_text())
    except Exception:
        return {}


def _save(reg: dict):
    REG.parent.mkdir(exist_ok=True)
    tmp = REG.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, indent=2, ensure_ascii=False))
    tmp.replace(REG)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:  # a finished child of the bot stays a zombie until reaped
        return os.waitpid(pid, os.WNOHANG) == (0, 0)
    except ChildProcessError:
        return True


def start(name: str, argv: list[str], title: str = "") -> str:
    LOGS.mkdir(parents=True, exist_ok=True)
    jid = f"{datetime.now():%m%d-%H%M%S}-{name}"[:60]
    p = subprocess.Popen(["bash", str(ROOT / "tools/server/job.sh"), jid, *argv], cwd=ROOT, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    reg = _load()
    reg[jid] = {"title": title or name, "pid": p.pid, "started": f"{datetime.now():%Y-%m-%d %H:%M}", "status": "running",
                "cmd": argv[0] if argv[0] != "claude" else "claude -p"}
    _save(reg)
    return jid


def claude(name: str, task: str, title: str = "") -> str:
    prompt = (ROOT / "docs" / "telegram-task-prompt.md").read_text() + "\n\n## Your task now\n\n" + task.strip() + "\n"
    LOGS.mkdir(parents=True, exist_ok=True)
    jid = start(name, [*CLAUDE[:1], "-p", prompt, *CLAUDE[1:]], title)
    (LOGS / f"{jid}.task.md").write_text(task.strip() + "\n")
    return jid


def running() -> list[tuple[str, dict]]:
    return [(k, j) for k, j in _load().items() if j["status"] == "running"]


def queued_or_running_text(jid: str) -> str:
    log = LOGS / f"{jid}.log"
    t = log.read_text(errors="ignore") if log.exists() else ""
    return "running" if "started" in t else "queued (waiting for the lock: a nightly run or another job is going)"


def finished() -> list[tuple[str, dict]]:
    """Jobs that ended since the last call: marks them done in the registry and returns them once."""
    reg, out = _load(), []
    for jid, j in reg.items():
        if j["status"] != "running":
            continue
        ex = LOGS / f"{jid}.exit"
        if ex.exists() or not _alive(j["pid"]):
            try:
                rc = int(ex.read_text().strip())
            except Exception:
                rc = -1  # killed or crashed before writing the exit code
            j.update(status="ok" if rc == 0 else "failed", rc=rc, ended=f"{datetime.now():%Y-%m-%d %H:%M}")
            out.append((jid, j))
    if out:
        _save(reg)
    return out


def stop(jid: str) -> bool:
    reg = _load()
    j = reg.get(jid)
    if not j or j["status"] != "running":
        return False
    try:
        os.killpg(j["pid"], signal.SIGTERM)
    except ProcessLookupError:
        pass
    j.update(status="stopped", ended=f"{datetime.now():%Y-%m-%d %H:%M}")
    _save(reg)
    return True


def tail(jid: str, n: int = 20) -> str:
    log = LOGS / f"{jid}.log"
    if not log.exists():
        return "(no log yet)"
    return "\n".join(log.read_text(errors="ignore").splitlines()[-n:])


def recent(n: int = 8) -> list[tuple[str, dict]]:
    return list(_load().items())[-n:]


def find(prefix: str) -> str | None:
    """A job id from its full id or a unique fragment (ids are long to type on a phone)."""
    reg = _load()
    if prefix in reg:
        return prefix
    hits = [k for k in reg if prefix in k]
    return hits[-1] if hits else None
