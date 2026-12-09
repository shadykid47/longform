"""Dashboard "Reject": the item is removed and its files are deleted for good (Shubham, 9 Dec 2026). No trash, no undo.

    rejects.remove(path)                          delete a file or folder under channels/ (refuses anything outside it)
    rejects.record(slug, kind, item, reason, data) one JSON line in channels/<slug>/rejected.jsonl
    python -m pipeline.rejects [slug]             list what was rejected

rejected.jsonl keeps only a short record (what, when, why: no files), so later runs can avoid proposing the same
topic or Short again.
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ROOT / "channels"


def remove(path: Path) -> bool:
    p = Path(path).resolve()
    if CHANNELS.resolve() not in p.parents or p in {c.resolve() for c in CHANNELS.iterdir()}:
        raise ValueError(f"refusing to delete outside a channel's files: {p}")
    if not p.exists():
        return False
    shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
    return True


def record(slug: str, kind: str, item: str, reason: str = "", data: dict | None = None) -> None:
    d = CHANNELS / slug
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "rejected.jsonl", "a") as f:
        f.write(json.dumps({"at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "item": item,
                            "reason": reason, **({"data": data} if data else {})}, ensure_ascii=False) + "\n")


def main(argv: list[str]) -> int:
    slugs = argv or [p.parent.name for p in CHANNELS.glob("*/rejected.jsonl")]
    for s in slugs:
        p = CHANNELS / s / "rejected.jsonl"
        for line in p.read_text().splitlines() if p.exists() else []:
            e = json.loads(line)
            print(f"{e['at']}  {s:14} {e['kind']:7} {e['item']}  {('— ' + e['reason']) if e.get('reason') else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
