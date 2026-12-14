# Long videos: the story

A long film is ten or more short stories, each ending on a reason to watch the next.

15 to 25 minutes, set by the mechanism and never padded. Reference medians from the pre-launch research (docs/channel-opportunities.md, not yet a bible/benchmarks.md study): Exploded Works 12.5 min, Jared Owen 15.3, The Engineering Mindset 17.4, Branch Education 19.4, Real Engineering 23, Animagraffs 32. A small part (a lock, a toilet) is 12 to 15 minutes; a system (the grid, a battery) is 20 to 25. `target_minutes` in rules.yaml is [15, 25].

## The shape

| Part | Length | Job |
|---|---|---|
| Cold open | 45 to 75 s | Stakes, the paradox, the promise. Ends on the title card. (long-hooks.md) |
| Chapter 1: the world before | 3 to 5 min | The situation before the story moves. Make the viewer care about one person. End: the first move. |
| The build (2 to 4 chapters) | 2 to 5 min each | How it worked: the machine, the idea, the advantage. Each ends on a bigger stake. |
| The peak | 3 to 5 min | The biggest moment. Plant the flaw here, in plain sight. |
| The turn (3 to 5 chapters) | 2 to 5 min each | One cause per chapter. Each cause makes the next one worse. |
| The outcome | 3 to 5 min | Fast. Short sentences. |
| Epilogue | 60 to 100 s | The answer in three sentences, what remains, the door to the next film. |

Replace the middle rows for a mechanism: **the problem** (what job it must do and what makes that hard), **the parts** (a teardown, one part per beat, each named on screen), **the cycle** (the parts working together, at true ratios), **the limit** (what breaks, drifts or wears, and the design choice against it), **the numbers** (one calculation or measurement on screen), **the reason it looks like this** (history and trade-offs). Cold open and epilogue stay.

Chapters run 2 to 6 minutes. A new chapter card is a re-hook. A chapter longer than 6 minutes is two chapters.

## Rules of the spine

1. **Write the answer first.** Before the script: three sentences that answer the title's question. Every chapter must be needed for those sentences.
2. **One cause per chapter.** Name it in the chapter title ("The Machine", "The Sons"), not a date range.
3. **Every chapter ends open.** The last line of a chapter is a question, a threat or a turn. Never a summary. Test: read the last line alone. Does it make you want the next chapter?
4. **Every chapter starts in a scene.** A place, a person, a moment. Then widen to the cause. Never start a chapter with background.
5. **Open loops.** The cold open raises two or three questions. Pay one off before minute 10, one near the middle, the biggest at the end. Say out loud when a loop closes ("That is why the deal fell through").
6. **Re-hook every 3 to 4 minutes.** A reveal, a reversal, a number that changes the scale, a line of doubt. If four minutes pass with only events in order, the viewer is leaving.
7. **Dates serve the story.** At most one exact date per paragraph. Put the date on screen so the voice does not have to carry it.
8. **Numbers the viewer can feel.** "A million people" means more as "one in three". Give one comparison per big number.
9. **Doubt is content.** "We do not know" keeps trust and curiosity.
10. **The peak holds the flaw.** By the time the turn starts, the viewer has already seen its cause and should feel they could have predicted it.

## Chapter breaks and ads

A chapter card is a clean place for a mid-roll. Write the line before the card as a cliffhanger and the line after it as a fresh scene, so a viewer who sits through an ad comes back to a new start, not half a thought. Mid-rolls go at chapter cards only, by hand, in YouTube Studio: about one per 8 minutes, none in the first 8 minutes, none inside the last chapter.

## The ending

1. The answer, in three sentences. No new facts.
2. What remains: one concrete trace in the present.
3. The door: one specific next film, named, with the reason to watch it. When that film exists, the end screen points to it and nothing else.

No "thanks for watching", no "like and subscribe". The subscribe prompt is a pinned comment and an end-screen element, not a spoken line.

## Before the script goes to the gate

- The three-sentence answer is at the top of `visual-plan.md`.
- Each chapter has: its cause, its person, its opening scene, its last line.
- `factcheck.md` has a source for every claim, and marks what is disputed.
- `python tools/direction.py lint built-inside <video>` shows no errors.
