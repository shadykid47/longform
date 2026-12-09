#!/usr/bin/env python3
"""Script hook check: is the narration written to keep a viewer watching? Run before the script gate.

Per chapter, at the narration speed (wpm, default 150):
  opening    does the first sentence ask, surprise or set a stake (question, number, "but", "you")? a summary opener is flagged
  reveals    gaps longer than 90 s with no reveal (a number, a turn word: but / yet / except / turns out / problem / so)
  close      does the chapter end on a question or a turn into the next one?
  sentences  share over 25 words (hard to follow by ear) and the longest run of 4+ long sentences
  names      proper names stacked in one sentence (3+ is a list the ear drops)

  python tools/qa_sync/script_lint.py <script dir or file ...> [--wpm 150]
Writes nothing; prints a markdown report (put it in the gate note).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TURN = re.compile(r"\b(but|yet|except|turns out|problem|so here's|here's why|until|instead|the catch|surpris|nobody|never|only)\b", re.I)
NUM = re.compile(r"\d|\b(hundred|thousand|million|billion|trillion|percent|half|double|triple|twice|twenty|thirty|forty|fifty|"
                 r"sixty|seventy|eighty|ninety|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)\b", re.I)
NOTNAME = {"AI", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "US", "I"}
HOOK = re.compile(r"\?|\d|\b(you|your|but|why|how|what if|imagine|nobody|never|biggest|first|last|secret)\b", re.I)


def sentences(text: str) -> list[str]:
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)) if s.strip()]


def lint(name: str, text: str, wpm: float) -> tuple[list[str], dict]:
    ss = sentences(text)
    if not ss:
        return [f"### {name}", "", "empty", ""], {}
    t, marks, words = 0.0, [], []
    for s in ss:
        n = len(s.split()); words.append(n)
        if TURN.search(s) or NUM.search(s):
            marks.append(t)
        t += n / wpm * 60
    dur = t
    gaps = [(a, b) for a, b in zip([0.0] + marks, marks + [dur]) if b - a > 90]
    long_ = [n for n in words if n > 25]
    run = best = 0
    for n in words:
        run = run + 1 if n > 25 else 0; best = max(best, run)
    def nnames(s):
        ws = re.findall(r"\b[A-Z][\w.'’-]*", s)[1:]              # skip the sentence's first word
        return len({w for w in ws if w.rstrip("'’s.") not in NOTNAME})
    names = [s for s in ss if nnames(s) >= 4]
    issues = []
    if not HOOK.search(ss[0]):
        issues.append(f"opening is a statement, not a hook: \"{ss[0][:90]}\"")
    if not ("?" in ss[-1] or TURN.search(ss[-1]) or re.search(r"\b(next|coming|why|how)\b", ss[-1], re.I)):
        issues.append(f"(check) closes on a statement; a question or turn into the next chapter holds better: \"{ss[-1][:80]}\"")
    for a, b in gaps:
        issues.append(f"{b - a:.0f} s with no reveal or turn ({a / 60:.1f}–{b / 60:.1f} min)")
    if len(long_) / len(ss) > .15:
        issues.append(f"{100 * len(long_) / len(ss):.0f}% of sentences over 25 words")
    if best >= 4:
        issues.append(f"{best} long sentences in a row")
    for s in names[:3]:
        issues.append(f"name pile-up: \"{s[:90]}\"")
    L = [f"### {name}", "", f"{dur / 60:.1f} min, {len(ss)} sentences, mean {sum(words) / len(words):.0f} words, "
         f"{len(marks)} reveals/turns (one every {dur / max(1, len(marks)):.0f} s)", ""]
    L += [f"- {x}" for x in issues] or ["- ok"]
    return L + [""], {"issues": len(issues), "dur": dur}


def main(argv: list[str]):
    wpm = 150.0
    if "--wpm" in argv:
        k = argv.index("--wpm"); wpm = float(argv[k + 1]); del argv[k:k + 2]
    files = []
    for a in argv:
        p = Path(a)
        files += sorted(p.glob("ch*.md")) if p.is_dir() else [p]
    if not files:
        sys.exit(__doc__)
    out, tot = ["# Script hook check", ""], 0
    for f in files:
        L, r = lint(f.stem if f.stem.startswith("ch") else f.name, f.read_text(), wpm)
        out += L; tot += r.get("issues", 0)
    out.insert(2, f"{tot} issues across {len(files)} file(s). Fix the openings and the long gaps first.\n")
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1:])
