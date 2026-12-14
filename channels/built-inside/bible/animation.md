# Animation and sound

The channel has one look of its own, described in full in the channel's renderer reference. This page is what a director needs to know to use it.

## The look in one paragraph

A real mechanism built in code as a physically lit 3D teardown (three.js PBR, ambient occlusion, depth of field), with blueprint line-drawing scenes for principles and history. Blueprint blue #0E3B66 is the ground, grid white #DCE8F5 the line work, callout orange #FF7A1A marks the one thing being explained, steel grey #8A99A8 is every part not being explained. The camera never stops travelling: orbit outside, macro inside. Numbers and part IDs live on the object, with leader lines and dimension lines; one mono face for numbers and IDs, one condensed sans for labels. Machines run at true ratios; slow motion is stated on screen. Never used: AI images of the mechanism, brand logos, stock footage, fluid simulation, Mark2Market's isometric infographic, Fallen Crowns' parchment. Look B+ (docs/channel-opportunities.md 3.3); the base styles are /root/lemo-opuscar/styles/{teardown,precise-mechanism,blueprint,white-model}/STYLE.md.

This look is the channel's signature and part of its protection under YouTube's inauthentic-content rule: it must be unlike other channels in the group and unlike the genre's usual stock footage.

## What can change per film, and what cannot

| Fixed | Decided per film |
|---|---|
| Palette and surface: blueprint, grid white, callout orange, steel grey | Which mechanism the film covers, the exploded axis and the order of parts |
| Typefaces and their roles: one mono for numbers and IDs, one condensed sans for labels | The calculation shown, the myth tested |
| A part ID on every named component; leader and dimension lines; orange is the one thing being explained | Which look carries which beat (teardown or blueprint) |
| Chapter card: a title block drawn on the sheet; a sources line on screen when a number appears | Music mood per chapter |
| Caption style | Number of Shorts and which parts they follow |

A change to the fixed column is a change to the channel and goes to the owner as a playbook change, with a style sample.

## Insert styles: a different look for one scene, one film or one Short

The channel's own look is the channel. It carries every film. But some moments land harder in another look, and which moments depends on the story and on the feeling it should leave: dread, awe, grief, wonder. So each film and each Short chooses its own, at the direction step, from the channel's palette.

- **The palette** is the list of looks the owner allows, each with the kind of story and feeling it is for. It lives in `rules.yaml` (`inserts.styles`) and is edited on the dashboard: Playbook, Settings, Insert styles. Any look on the Styles page can be added.
- **In a long film** an insert is a set piece of 20 to 60 seconds, cut in at a chapter turn or a key scene. Narration and music run on underneath. At most 5 per film; most films need two or three, and a film may use none. Two films on the same channel should not use the same looks in the same places: the choice follows the story.
- **A Short** may be drawn whole in one palette look, when that look fits its one fact better than the channel's own look does.
- **Choosing.** Name the feeling the scene must leave, then pick the look whose line in the palette says that feeling. If none does, use the channel's own look. A look chosen because it is new, not because the scene needs it, is cut at the gate.
- **What stays the same in every look:** the narrator, the captions' wording, the music, the facts, and the rules of this page on people, violence and anachronism.
- The brief names the film's feeling and every insert with its reason (`look` in `brief.json`, see direction.md). The owner sees two stills of every insert in the direction pack, and can ask for any key scene in another look from the review screen.
- How to make one: `pipeline/inserts.py` (files and page contract) and `tools/direction.py inserts <channel> <video>` (checks and stills, in seconds).

## Images

- One subject per image, placed to one side so captions fit in the empty side.
- People with no surviving or licensed picture are artistic interpretations; the description says so.
- No likeness of a living person unless licensed. No graphic violence.
- Made with Antigravity (`tools/agy_image.py`). Check every image at full size before it goes in: hands, faces, text, anachronisms. A wrong detail gets comments for the wrong reason.

Almost none. Mechanisms are rendered in code, never drawn by an image model. Antigravity stills (`tools/agy_image.py`) only for settings (a factory floor, a street, a hand-held object in context): 0 to 4 per film, never of the mechanism itself.

## Motion

- Things grow, flow or draw from where they start. They never pop.
- Lines and flows move at the pace of the sentence that describes them.
- Labels fade up when named. They leave when the story leaves.
- Dates and counters change when the story's date changes, never silently.
- Easing is slow in, slow out. Nothing bounces. Nothing spins.

## Sound

| Layer | Rule |
|---|---|
| Narration | Always on top. Target -14 LUFS for the whole mix. |
| Music | Slow beds under the voice, ducked. One mood per chapter, changed at the chapter card. Build chapters: ambient to confident. Turn chapters: tense. The outcome: somber or resolved. Two seconds of silence before the biggest reveal is allowed and strong. |
| Effects | A few, tied to the look: a soft sound at chapter cards, a low hit on the big moment. Nothing else. |

Music source: the shared catalog (`tools/music.py find built-inside --mood curious`); nothing is cleared for this channel yet, so the pilot has no music until the owner clears a source. Sound belonging to this look: the true sound of the mechanism (a tick, a click, a hum) at its real rate, soft paper-and-pencil marks at drawn lines.

## Preview before render

Stills cost about a second each and need no render machine. `python tools/direction.py pack built-inside <video>` renders the cold open and the key scenes. Never queue a long render to find out what a scene looks like.
