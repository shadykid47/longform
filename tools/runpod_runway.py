#!/usr/bin/env python3
"""RunPod runway (income plan, 12 Dec 2026): all narration stops when the prepaid RunPod balance hits zero.

  python tools/runpod_runway.py record [--dry-run]   one balance line a day -> logs/runpod-balance.jsonl
  python tools/runpod_runway.py line                 "RunPod $5.84, about 4 days at the 7-day burn"
  python tools/runpod_runway.py alert [--dry-run]    ONE Telegram line a day while the balance is under $10
                                                     (state: logs/runpod-balance-alert.json); --dry-run prints
`tools/ops.py digest` (08:30) calls digest_line(): it records the day's balance, adds the line and sends the alert.
Balance comes from the RunPod API (RUNPOD_API_KEY in .env, never printed). Burn = pod spend of the last 7 days from the
pod ledger (tools/runpod_api.py) / 7.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

BAL = ROOT / "logs" / "runpod-balance.jsonl"
ALERT = ROOT / "logs" / "runpod-balance-alert.json"
LOW = 10.0


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def read_log() -> list[dict]:
    out = []
    if BAL.exists():
        for ln in BAL.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


def balance() -> float:
    import runpod_api as rp
    return round(float(rp.balance()["balance"]), 2)


def burn7() -> float:
    """$/day over the last 7 days (pod ledger)."""
    import runpod_api as rp
    return rp.spend(rp.rq.now() - timedelta(days=7)) / 7


def record(dry: bool = False) -> dict:
    """Today's balance once a day (a second call the same day returns the stored line)."""
    for r in read_log():
        if r.get("day") == _today():
            return r
    rec = {"day": _today(), "at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "balance": balance(),
           "burn_7d_per_day": round(burn7(), 3)}
    if dry:
        print("dry-run, would append:", json.dumps(rec))
    else:
        BAL.parent.mkdir(exist_ok=True)
        with BAL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    return rec


def line(rec: dict | None = None) -> str:
    rec = rec or record()
    b, burn = rec["balance"], rec["burn_7d_per_day"]
    days = f"about {b / burn:.0f} days at the 7-day burn" if burn > 0.01 else "no burn in the last 7 days"
    return f"RunPod ${b:.2f}, {days}"


def alert(rec: dict | None = None, dry: bool = False) -> str:
    """At most one Telegram line per day while the balance is under $10. Returns the text sent (or '')."""
    rec = rec or record(dry)
    if rec["balance"] >= LOW:
        return ""
    try:
        sent = json.loads(ALERT.read_text(encoding="utf-8")).get("day")
    except (OSError, ValueError):
        sent = None
    if sent == _today():
        return ""
    msg = f"RunPod credit low: {line(rec)}. Narration stops at $0; top up on the RunPod billing page."
    if dry:
        print("dry-run, would send Telegram:", msg)
        return msg
    import ops
    ops.notify(msg)
    ALERT.write_text(json.dumps({"day": _today(), "balance": rec["balance"]}), encoding="utf-8")
    return msg


def digest_line(dry: bool = False) -> str:
    """For tools/ops.py digest: record, alert if low, return the digest line. Never raises."""
    try:
        rec = record(dry)
        try:
            alert(rec, dry)
        except Exception as e:
            print(f"runpod alert failed: {e}", file=sys.stderr)
        return "💳 " + line(rec)
    except Exception as e:
        return f"💳 RunPod balance unavailable: {str(e)[:80]}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["record", "line", "alert"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "record":
        print(json.dumps(record(a.dry_run)))
    elif a.cmd == "line":
        print(line(record(True) if a.dry_run else None))
    else:
        print(alert(dry=a.dry_run) or "no alert (balance fine or already sent today)")
