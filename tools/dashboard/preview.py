#!/usr/bin/env python3
"""Render the ops dashboard template with sample data, for local preview.

    python tools/dashboard/preview.py            # sample.json  -> logs/dashboard/preview/index.html
    python tools/dashboard/preview.py --empty    # empty variant -> logs/dashboard/preview/empty.html
    python tools/dashboard/preview.py --out x.html

Uses the same injection rule as build.py: the literal placeholder in
template.html is replaced by the JSON, with "</" escaped as "<\\/".
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT_DIR = ROOT / "logs" / "dashboard" / "preview"
PLACEHOLDER = "/*__DATA__*/null"


def empty_sample() -> dict:
    """Every list empty and every number unknown, to exercise the empty states."""
    return {
        "built": "2026-12-09 18:30 IST",
        "deadline": "2027-01-31",
        "days_left": 53,
        "targets": {"subscribers": 1000, "watch_hours_365d": 4000, "shorts_views_90d": 10000000},
        "disk_free_gb": None,
        "errors": [],
        "sources": {"metrics": "logs/metrics/latest.json", "gates": None, "shorts": None,
                    "queue": None, "tasks": None, "radar": None},
        "channels": [
            {"slug": "mark2market", "name": "Mark2Market", "emoji": "📈", "status": "live",
             "published_long": None, "latest": None, "history": [],
             "sprint": {"subscribers": {"value": None, "target": 1000, "need_per_day": None, "pace_7d": None},
                        "watch_hours_365d": {"value": None, "target": 4000, "need_per_day": None, "pace_7d": None},
                        "shorts_views_90d": {"value": None, "target": 10000000, "need_per_day": None, "pace_7d": None}}},
            {"slug": "orbit-files", "name": "Orbit Files", "emoji": "🛰", "status": "upcoming",
             "published_long": 0, "latest": None, "history": [], "sprint": None},
        ],
        "waiting": [],
        "output": {"days": [], "target_per_day": 3, "shorts_last7": None, "reels_last7": None, "long_last7": None},
        "upcoming": [],
        "pipeline": [],
        "tasks": [],
        "radar": [],
        "top_videos": [],
    }


def render(data: dict) -> str:
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    n = tpl.count(PLACEHOLDER)
    if n != 1:
        raise SystemExit(f"template.html must contain the data placeholder exactly once (found {n})")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return tpl.replace(PLACEHOLDER, blob)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--empty", action="store_true", help="use the built-in empty variant instead of sample.json")
    ap.add_argument("--out", help="output path (default logs/dashboard/preview/index.html or empty.html)")
    args = ap.parse_args()

    data = empty_sample() if args.empty else json.loads((HERE / "sample.json").read_text(encoding="utf-8"))
    out = Path(args.out) if args.out else OUT_DIR / ("empty.html" if args.empty else "index.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(data), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
