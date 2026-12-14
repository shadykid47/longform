"""Shared test isolation: no test writes to the real history (logs/events.jsonl).

Tests run fake jobs (a hung render, failed narrations) on purpose; their events went to the real file and showed up
on the dashboard as failures (11 Dec 2026: "_network: hang — watchdog"). Every test now gets its own events file.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(autouse=True)
def _private_events(tmp_path, monkeypatch):
    from pipeline import events
    monkeypatch.setattr(events, "FILE", tmp_path / "events.jsonl")
    monkeypatch.setenv("EVENTS_FILE", str(tmp_path / "events.jsonl"))   # subprocesses started by a test
