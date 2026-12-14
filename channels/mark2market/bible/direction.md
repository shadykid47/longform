# Direction

Direction is deciding what the viewer looks at, second by second, and why. It is decided before any long render, at the direction gate. This page is the director's rulebook and the format of the direction pack.

## The rule above the others

**Every frame has a subject.** At any moment a viewer who pauses the film can say what the frame is about. An empty background with a caption is not a frame.

## Shot types

| Shot | What it is | Use it for | Hold |
|---|---|---|---|
| Establishing | Wide view of the whole stage | Where we are, how big it is | 6 to 12 s, then move |
| Move | Camera travels to a new place or scale | A change of place or scale. The move is the picture. | 3 to 6 s |
| Process | Something drawing on, flowing or building | Money, routes, steps, growth | As long as it draws, then 2 s |
| Portrait | A full image of one person or place | The human scale, a turning point | 6 to 10 s |
| Data | A chart or number built for the story | One comparison, one change | 4 to 8 s |
| Quote card | A real, sourced quote | A contemporary voice | Reading time plus 1.5 s |
| Timeline | Years laid out | Long spans, successions | 6 to 10 s |
| Chapter card | Title of the chapter | The break. A breath, and a place for an ad. | 4 s |

The Mark2Market rows below are in the Isometric Dossier look (`docs/mark2market-production-standard.md`). Use these names in the brief and in `scenes.json` directions.

| Shot | What it is | Use it for | Hold |
|---|---|---|---|
| Iso board | One isometric board (30 degrees, never rotated) holding a system: the stack, a data centre, a money route, a list | Where we are in the system and how it fits together | 6 to 12 s, builds on spoken words, then glide on |
| Iso glide | The camera travels between boards: log zoom, pan, pull-out, cutaway, focus and context | Moving from one company or layer to the next. The move is the picture. | 3 to 6 s |
| Scale reveal | A hand-designed iso build that shows a figure as size (a stack of bills, a row of racks) | The one key number of a chapter, so the viewer feels it | 5 to 8 s |
| Money route | Coins or lines flowing along a path between named chips | Where a dollar goes, who keeps what | As long as it draws, then 2 s |
| Flat exhibit | A paper sheet that lifts to fill the frame: drawn chart, numeral, bill stack, calendar, quote, one-line claim, stamp | One comparison, one number, one change. Every plot has a source pill. | 4 to 8 s |
| Stamp beat | A red rubber stamp slams (REPORTED, ESTIMATE, ILLUSTRATIVE, NOT TO SCALE) | Telling the viewer how far to trust the number | 1.5 to 2 s, inside an exhibit |
| Photo card | A licensed photo as navy halftone on a card, credit on screen | A real place, filing or product the script names. The human scale when a person has a licensed photo. | 5 to 8 s |
| Illustration | An Antigravity image labelled "ILLUSTRATION . AI-GENERATED . NOT A PHOTO" | A generic scene that depicts the sentence literally, never a real person | 4 to 6 s, with a slow push |
| Faceless figure | A generic figure on a board | A person we have no licensed picture of: a founder, a customer | 4 to 6 s |
| Case-file card | Navy night ground with the chapter chip, "CASE FILE" HUD | Chapter card and title card: the break, a breath and a place for an ad | 4 s |

No logos: company names appear as plain text. No prop repeats more than twice per chapter, and no tableau repeats back to back.

## Rhythm

- **Cold open:** something new on screen at least every 4 seconds. A camera move, a label, an arrow, an image. At least two full images in the first 30 seconds.
- **Body:** something new at least every 8 to 12 seconds, never more than 20 seconds without a change.
- **Never two full images in a row** without the home view between them.
- **A person or place at least every 90 seconds.** People hold attention; diagrams explain. On this channel a person is a faceless figure, a licensed photo card or a named chip. Never an AI likeness of a real person.
- **The camera is always going somewhere.** A slow push is fine. A dead stop for more than 6 seconds is not.
- **Match the cut to the word.** A thing appears when it is named, not before and not two seconds after. Scene cues are tied to narration words for this reason. Target from the sync QA: at least 90% of spoken key terms on screen within 3 s, and every spoken number on screen (production standard, item 10).
- **Two to four builds per scene.** Lines lead and solids follow, landing on spoken words.
- **Scale tells the story.** Zoom in for people and decisions, out for consequences. The widest shot of the film is the peak; return to that exact framing at the end.

## Text on screen

- Labels: at most three new ones at a time. More is a diagram.
- Reading time: 15 characters a second plus 1.5 seconds. The reading check fails text that leaves sooner.
- Dates and key numbers are on screen, so the voice does not carry them. Every plotted number carries a source pill naming its source.
- A sources card closes every film, before the end screen: one flat exhibit naming the 4 to 6 main sources from the claims ledger. Named sources on screen are how a viewer can tell this channel checks its facts (income plan section 6).
- Captions are burned in at the bottom. Nothing important sits under them.

## Key scenes

A key scene is a frame that must be right for the film to work. Each film names 12 to 20 of them in the brief, and the direction gate shows a still of each:

1. The first frame.
2. The frame under the hook line.
3. The title card.
4. The widest view (the peak).
5. Every full image of a main person.
6. The turning point of each chapter.
7. The collapse or the outcome.
8. The last frame.

## The direction pack

Built after the script gate, in minutes, with no long render. It lives in the video folder under `direction/`.

| File | Who makes it | What it is |
|---|---|---|
| `brief.json` | The director (Claude job) | The creative decisions, below |
| `stills/`, `sheet.jpg` | `tools/direction.py pack` | The cold open every 3 s, then each key scene |
| `hook.mp4` | `tools/direction.py pack` | The cold open as video, with narration |
| `thumbs.jpg` | `tools/direction.py pack` | The title and thumbnail options at phone size |
| `lint.json` | `tools/direction.py pack` | The checks against rules.yaml |
| `pack.json` | `tools/direction.py pack` | Written last, only when the checks pass. The gate opens when it exists. |
| `decision.json` | The dashboard | What Shubham picked |

Before the gate, only the cold open and the key scenes are directed in `scenes.json`, and only their images are made. The rest of the film is directed after approval, so a rejected direction costs minutes.

### brief.json

```json
{
  "question": "Why did the largest firm in its market fail within one year?",
  "claim": "the one sentence the film argues: carried by the title, spoken by 20 s",
  "promise": "By the end you can explain the failure in three sentences: ...",
  "viewer": "Knows the name. Does not know what went wrong, or when.",
  "hooks": [
    {"name": "The unanswered question", "line": "first sentence", "open": "the whole cold open as it would be narrated",
     "first_frame": "what frame 1 shows", "why": "one sentence", "recommended": true}
  ],
  "titles": [
    {"title": "under 60 characters", "thumb_text": "2 to 4 words", "thumb_concept": "what the thumbnail shows",
     "thumb_image": "direction/thumb-1.jpg", "why": "one sentence"}
  ],
  "spine": [{"at": "0:00", "beat": "what happens", "device": "open loop | reveal | re-hook | payoff | cliffhanger"}],
  "delivery": "two or three sentences for the narrator, and the lines that must land",
  "motifs": ["a picture idea that returns, e.g. the widest framing at the peak and again at the end"],
  "key_scenes": [{"at": "a narration cue, as in scenes.json", "label": "short name", "why": "what must be right"}],
  "experiment": {"variable": "the one thing this film tests", "hypothesis": "...", "measure": "which number, after how long"},
  "shorts": [{"title": "...", "hook": "first line", "kind": "native | cut", "script": "full text for native Shorts", "loop": "last line"}],
  "self_score": {"hook": {"score": 4, "note": "why not 5"}},
  "risks": ["anything the owner should check: a disputed fact, an image that may not render well"]
}
```

Three hooks, three titles. The scorecard keys are in rules.yaml (`scorecard`). Score honestly: a 5 on every line means the scoring was not done.

### What the gate decides

Shubham picks one hook and one title, scores the pack, and approves or asks for changes. Approval starts the full narration and the draft render. Changes go back to the director with Shubham's notes (`review-notes.md`) and the pack is rebuilt.

## The director's own check, before the gate

Look at `sheet.jpg` as a stranger would, with no sound:

- Is the first frame worth stopping for?
- Can you follow the cold open from the pictures alone?
- Are any two neighbouring frames the same picture?
- Is any frame empty?
- Does every key scene have a subject?

Fix what fails, rebuild, then send it.
