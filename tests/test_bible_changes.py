"""bible_changes: what changed in a playbook since the owner approved it (snapshot written by approve_bible)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import direction as d  # noqa: E402


@pytest.fixture
def bible(tmp_path, monkeypatch):
    b = tmp_path / "bible"
    b.mkdir()
    for f in d.BIBLE_FILES:
        (b / f).write_text(f"# {f}\nline one\nline two\n")
    monkeypatch.setattr(d, "bible_dir", lambda slug: b)
    return b


def test_never_approved_everything_new(bible):
    r = d.bible_changes("x")
    assert r["mode"] == "first" and "every page is new" in r["note"]
    assert {c["name"] for c in r["changes"]} == set(d.BIBLE_FILES)


def test_approve_writes_snapshot_and_hash_unchanged(bible):
    h0 = d.bible_hash("x")
    rec = d.approve_bible("x")
    snap = json.loads((bible / d.SNAPSHOT).read_text())
    assert snap["version"] == rec["version"] == 1 and snap["at"] == rec["at"]
    assert set(snap["files"]) == set(d.BIBLE_FILES) and snap["files"]["channel.md"] == (bible / "channel.md").read_text()
    assert d.bible_hash("x") == h0 and d.bible_status("x")["approved"]
    assert not list(bible.glob("*.tmp"))
    r = d.bible_changes("x")
    assert r["mode"] == "diff" and r["changes"] == []


def test_changed_added_removed(bible):
    d.approve_bible("x")
    (bible / "channel.md").write_text("# channel.md\nline one\nline TWO\nline three\n")
    (bible / "shorts.md").unlink()
    snap = json.loads((bible / d.SNAPSHOT).read_text())
    del snap["files"]["packaging.md"]                      # as if the page was added after approval
    (bible / d.SNAPSHOT).write_text(json.dumps(snap))
    by = {c["name"]: c for c in d.bible_changes("x")["changes"]}
    assert set(by) == {"channel.md", "shorts.md", "packaging.md"}
    ch = by["channel.md"]
    assert ch["status"] == "changed" and ch["added_lines"] == 2 and ch["removed_lines"] == 1
    kinds = {k for h in ch["hunks"] for k, _ in h["lines"]}
    assert kinds == {"+", "-", " "}
    assert by["shorts.md"]["status"] == "removed" and by["shorts.md"]["removed_lines"] == 3
    assert by["packaging.md"]["status"] == "added" and by["packaging.md"]["added_lines"] == 3


def test_approved_before_snapshots_uses_mtime(bible):
    import os
    (bible / "approved.json").write_text(json.dumps({"hash": "old", "version": 2, "at": "2026-12-14 10:00", "via": "x"}))
    old = 1_700_000_000
    for f in d.BIBLE_FILES:
        os.utime(bible / f, (old, old))
    (bible / "narration.md").write_text("edited\n")        # mtime is now, later than the approval
    r = d.bible_changes("x")
    assert r["mode"] == "mtime" and "next approval" in r["note"]
    assert [c["name"] for c in r["changes"]] == ["narration.md"]
    assert r["changes"][0]["hunks"] == [] and r["changes"][0]["added_lines"] is None
