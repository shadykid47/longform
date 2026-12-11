# Scorecard

Used twice on every film: by the director before the direction gate (written into the brief as `self_score`), and by Shubham at the gate. Nine lines, 1 to 5. The dashboard shows both scores side by side.

A film goes to render when no line is below 3 and the hook and the title are 4 or more. This is a guide for the person approving, not a lock.

| Line | 1 | 3 | 5 |
|---|---|---|---|
| **Hook** | Opens on background, or a date with nothing at stake. Stakes after 40 s. | Stakes by 15 s, but the first frame or sentence is ordinary. | First frame and first sentence make a stranger stop. Stakes inside 15 s, promise before the title. |
| **Title and thumbnail** | A label. Unreadable small. | Clear and true, but any channel could have made it. | Readable in one second on a phone. Two halves of one idea. I would click. |
| **One question** | The film is "the history of X". | There is a question, but the answer is a list. | One question the viewer already has. The answer is a cause, sayable in three sentences. |
| **Story spine** | Events in order. | Chapters have causes, but some end closed. | Every chapter ends open. No chapter could go without hurting the ending. |
| **Picture** | Empty or repeated frames. Text too fast. | Clear, but long holds or weak key frames. | Every key frame works with the sound off. No frame is empty. |
| **Voice** | Textbook sentences. Wrong names. | Clean, but one pace throughout. | One person telling one person. Pace changes with the story. Every name right. |
| **Truth** | Claims without sources. | Sourced, but doubt is hidden or the hook stretches a fact. | Every claim sourced. Doubt said out loud. Nothing overclaimed. |
| **Shorts plan** | Trimmed chapters. | Stand alone, weak hooks or no loop. | Each stands alone, hooks in 2 s, loops. |

The ninth line, **Data**, is added for this channel (key `data` in rules.yaml). Hook, Voice and Truth are read with the finance guardrails in mind: a script that gives a buy or sell call, predicts a price or baits fear scores 1 on Truth.

| Line | 1 | 3 | 5 |
|---|---|---|---|
| **Data** | A number on screen with no source, or not in `factcheck.md`. A chart that needs more than 4 s to read. | Sourced, but a stamp is missing (ESTIMATE, ILLUSTRATIVE, NOT TO SCALE) or an analyst framing reads as a fact. | Every number on screen matches `factcheck.md`, carries a source pill and the right stamp. Every chart reads in 2 s. Plots only use points from the script. No advice anywhere. |

## How to score fast

1. Watch `hook.mp4` once with sound, once without. Score Hook and Voice.
2. Look at the title and thumbnail sheet at arm's length. Score it.
3. Read the question and the promise. Score One question.
4. Scan the contact sheet. Score Picture.
5. Read the spine and the last line of each chapter. Score Story.
6. Read the risks and the checks. Score Truth. Open three charts and check each number against `factcheck.md`. Score Data.
7. Read the first and last line of each planned Short. Score Shorts. Check each hook is a statement of 12 words or fewer.

Ten minutes. If it takes longer, the pack is unclear, and that is itself a reason to send it back.
