"""Scheduled tasks on/off, for the dashboard (Queue page, "Scheduled tasks").

Every task is one line, a flow mapping, in channels/<slug>/channel.yaml (ops: tasks:) or ops.yaml (network:), e.g.
    daily: {at: "01:07", prompt: docs/x.md, heavy: true, enabled: false}   # note
tools/ops.py skips a task with `enabled: false`. set_enabled() adds or removes exactly that key on that one line and
appends who/when to the line's comment; nothing else in the file changes. A task spread over several lines is
refused. The result is parsed again and compared with the old data before anything is written; the write is atomic.

  listing(root)                          every task: owner, name, schedule, what it runs, on/off, note, last run
  set_enabled(root, owner, name, on, who="the dashboard", when=None)  -> message
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NET = "_network"
TASK_LINE = re.compile(r"^(?P<ind>[ ]+)(?P<name>[A-Za-z0-9_][A-Za-z0-9_.-]*):[ ]*\{")


class TaskError(Exception):
    """A change that can't be made safely; the message is shown to the owner."""


def _file(root: Path, owner: str) -> tuple[Path, str]:
    """(file, the key that holds the tasks: 'tasks' under ops, or 'network' at the top)."""
    if owner == NET:
        return root / "ops.yaml", "network"
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", owner or ""):
        raise TaskError("unknown channel")
    return root / "channels" / owner / "channel.yaml", "tasks"


def _flow_end(line: str, start: int) -> int:
    """Index of the } that closes the { at `start`, or -1 when the mapping does not close on this line."""
    depth, q = 0, ""
    for i in range(start, len(line)):
        c = line[i]
        if q:
            if c == "\\" and q == '"':
                continue
            if c == q:
                q = ""
            continue
        if c in "\"'":
            q = c
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return i if c == "}" else -1
    return -1


def _items(inner: str) -> list[tuple[int, int]]:
    """Spans (start, end) of the top-level comma-separated entries of a flow mapping body."""
    out, depth, q, a = [], 0, "", 0
    for i, c in enumerate(inner):
        if q:
            if c == q:
                q = ""
            continue
        if c in "\"'":
            q = c
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
        elif c == "," and depth == 0:
            out.append((a, i))
            a = i + 1
    out.append((a, len(inner)))
    return out


def _find(lines: list[str], key: str, name: str) -> int:
    """Index of the line `name: {...}` inside the `key:` block (tasks: under ops:, network: at the top), or raise."""
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^[ ]*%s:[ ]*(#.*)?$" % key, ln):
            ind = len(ln) - len(ln.lstrip())
            if (key == "network") == (ind == 0):
                start, block_ind = i, ind
                break
    if start is None:
        raise TaskError(f"no {key}: block in the file")
    hits = []
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if len(ln) - len(ln.lstrip()) <= block_ind:
            break
        m = TASK_LINE.match(ln)
        if m and m["name"] == name:
            hits.append(j)
        elif re.match(r"^[ ]+%s:" % re.escape(name), ln):
            raise TaskError(f"task {name} is written over several lines in the file; edit it by hand")
    if len(hits) != 1:
        raise TaskError(f"task {name} not found" if not hits else f"task {name} appears twice")
    return hits[0]


def _mapping(line: str) -> tuple[int, int, str]:
    """(open, close, comment) of the flow mapping on a task line. Refuses a mapping that runs past the line."""
    o = line.index("{")
    c = _flow_end(line, o)
    if c < 0:
        raise TaskError("this task is written over several lines in the file; edit it by hand")
    rest = line[c + 1:]
    if rest.strip() and not rest.strip().startswith("#"):
        raise TaskError("unexpected text after the task on its line; edit it by hand")
    return o, c, rest


def edit_line(line: str, on: bool, stamp: str) -> str:
    """The task line with `enabled: false` removed (on) or added (off), and `stamp` appended to its comment.
    Raises TaskError when the line is not a simple one-line flow mapping or the task is already in that state."""
    eol = "\n" if line.endswith("\n") else ""
    line = line.rstrip("\n")
    o, c, rest = _mapping(line)
    inner = line[o + 1:c]
    spans = _items(inner)
    hit = None
    for a, b in spans:
        k, _, v = inner[a:b].partition(":")
        if k.strip() == "enabled":
            hit = (a, b, v.strip().lower())
    if on:
        if hit is None or hit[2] != "false":
            raise TaskError("the task is already on")
        a0, b0 = next((x, y) for x, y in spans if inner[x:y].partition(":")[0].strip() == "enabled")
        if len(spans) == 1:
            new_inner = ""
        elif b0 >= len(inner):                      # last entry: take the comma before it
            new_inner = inner[:a0 - 1] + inner[b0:]
        else:                                       # first or middle: take its own trailing comma
            new_inner = inner[:a0] + inner[b0 + 1:]
    else:
        if hit is not None and hit[2] == "false":
            raise TaskError("the task is already off")
        if hit is not None:                         # enabled: true: flip it in place
            a0, b0 = next((x, y) for x, y in spans if inner[x:y].partition(":")[0].strip() == "enabled")
            seg = inner[a0:b0]
            new_inner = inner[:a0] + seg[:len(seg) - len(seg.lstrip())] + "enabled: false" + seg[len(seg.rstrip()):] + inner[b0:]
        else:
            body = inner.rstrip()
            new_inner = body + ", enabled: false" + inner[len(body):]
    comment = rest.strip()
    gap = rest[:len(rest) - len(rest.lstrip())] or "   "
    note = f"{stamp}"
    if comment:
        comment = comment.rstrip() + "; " + note
    else:
        comment = "# " + note
    return line[:o] + "{" + new_inner + "}" + gap + comment + eol


def _stamp(on: bool, who: str, when: datetime | None) -> str:
    t = when or datetime.now()
    return f"turned {'on' if on else 'off'} on {who} {t.day} {t:%b %Y %H:%M}"


def set_enabled(root: Path, owner: str, name: str, on: bool, who: str = "the dashboard", when: datetime | None = None) -> str:
    """Switch one task on or off by editing only its line. Returns a one-line message; raises TaskError when it can't."""
    path, key = _file(Path(root), owner)
    if not path.is_file():
        raise TaskError("unknown channel")
    lock = path.parent / f".{path.name}.taskswitch.lock"
    with open(lock, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        text = path.read_text()
        lines = text.splitlines(keepends=True)
        i = _find([ln.rstrip("\n") for ln in lines], key, name)
        new = edit_line(lines[i], on, _stamp(on, who, when))
        out = lines[:i] + [new] + lines[i + 1:]
        new_text = "".join(out)
        before, after = yaml.safe_load(text), yaml.safe_load(new_text)
        a, b = _tasks(before, owner), _tasks(after, owner)
        want = dict(a[name])
        if on:
            want.pop("enabled", None)
        else:
            want["enabled"] = False
        if b.get(name) != want or {k: v for k, v in b.items() if k != name} != {k: v for k, v in a.items() if k != name}:
            raise TaskError("the edit would change something else in the file; nothing was written")
        if _strip_tasks(before, owner) != _strip_tasks(after, owner):
            raise TaskError("the edit would change something else in the file; nothing was written")
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        try:
            with os.fdopen(fd, "w") as f:
                f.write(new_text)
            os.chmod(tmp, path.stat().st_mode & 0o7777)
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    label = "Network" if owner == NET else owner
    return f"{label}: task {name} turned {'on' if on else 'off'}"


def _tasks(data: dict, owner: str) -> dict:
    return ((data.get("network") if owner == NET else (data.get("ops") or {}).get("tasks")) or {})


def _strip_tasks(data: dict, owner: str) -> dict:
    d = json.loads(json.dumps(data, default=str))
    if owner == NET:
        d.pop("network", None)
    else:
        (d.get("ops") or {}).pop("tasks", None)
    return d


def _comment(line: str) -> str:
    try:
        _, c, rest = _mapping(line.rstrip("\n"))
    except TaskError:
        return ""
    return rest.strip().lstrip("#").strip()


def _when(spec: dict) -> str:
    if "every" in spec:
        return f"every {spec['every']}"
    days = ",".join(str(d) for d in spec["days"]) if spec.get("days") else "daily"
    return f"{spec.get('at', '?')} {days}"


def _what(spec: dict) -> str:
    if spec.get("prompt"):
        return f"prompt {spec['prompt']}" + (" (heavy: waits for the render lock)" if spec.get("heavy") else "")
    return str(spec.get("cmd") or "")


def listing(root: Path = ROOT) -> list[dict]:
    """Every task of every channel and the network, in file order. editable=False (with why) for a task that
    can't be switched from here."""
    root = Path(root)
    try:
        state = json.loads((root / "logs" / "ops" / "state.json").read_text())
    except (OSError, ValueError):
        state = {}
    owners = []
    for p in sorted((root / "channels").glob("*/channel.yaml")):
        if not p.parent.name.startswith("_"):
            owners.append(p.parent.name)
    out = []
    for owner in owners + [NET]:
        path, key = _file(root, owner)
        try:
            text = path.read_text()
            data = yaml.safe_load(text) or {}
        except (OSError, yaml.YAMLError):
            continue
        spec_all = _tasks(data, owner)
        if not spec_all:
            continue
        lines = [ln.rstrip("\n") for ln in text.splitlines()]
        chan = (data.get("ops") or {})
        status = "" if owner == NET else str(chan.get("status") or "")
        for name, spec in spec_all.items():
            spec = spec or {}
            why, note = "", ""
            try:
                note = _comment(lines[_find(lines, key, name)])
            except TaskError as e:
                why = str(e)
            st = state.get(f"{owner}/{name}", {})
            out.append({
                "owner": owner, "channel": "Network" if owner == NET else str((data.get("channel") or {}).get("name") or owner),
                "status": status, "name": name, "when": _when(spec), "what": _what(spec),
                "enabled": spec.get("enabled") is not False, "note": note, "editable": not why, "why": why,
                "last": {"at": st.get("started") or "", "rc": st.get("rc"), "ended": st.get("ended") or "",
                         "skipped": st.get("skipped") or ""} if st else None,
            })
    return out
