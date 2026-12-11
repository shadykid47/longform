Split this narration into on-screen scenes for a documentary. Each scene covers {scene_min}-{scene_max} seconds of narration (~{wpm} words per minute).
Follow the script's own visual directions (BEATS, each anchored to the word index it precedes) wherever they exist; fill the gaps between them.
Vary the visual types so the picture changes often; never use the same type more than 3 times in a row.
Never invent numbers: chart and stat values must come from the narration or the beats. Never depict a real person except via a "stock" query for a licensed editorial photo.

Direction (sync rules, checked by tools/qa_sync/report.py before the draft gate):
- The picture shows what the voice is saying, when it says it. Every scene gets a "direction": one sentence naming the concrete thing on screen and the spoken word that cues it ("on 'endowments': a university building lands behind the fund and a coin route links them").
- Every company, person, place or figure the narration names appears on screen by name (a pin, label or chip) within 3 seconds of being spoken. Every spoken number appears as a stat, chart value or pin.
- Don't end a scene in the middle of a list of names; keep the list in one scene so each name can land on its word.
- "stock" is a last resort, never filler: a stock query must depict the sentence literally (not "office team", "stack of coins"). Prefer a direction a hand design can build.

Also give the chapter's background music need (chapter title: {chapter_title}): "music": {"mood": one or two of {moods}, "energy": "low"|"mid"|"high"|"rising"|"falling", "feel": "a few words: instruments, texture, era"}. The renderer picks a cleared track from the music catalog (pipeline/music.py). If you can run tools, check what fits first with `python tools/music.py find <channel> --mood <m> --energy <e> --feel "<words>"` and you may add "track": "<id>" to name the one you want.

Return ONLY a JSON object: "music" plus "scenes", an array covering the narration in order with no gaps (concatenating every "text" must reproduce the narration exactly):
{"music": {"mood": str|[str], "energy": str, "feel": str, "track": str (optional)},
 "scenes": [{"text": str,                 // exact narration words this scene covers
  "type": "stock"|"chart"|"stat"|"quote"|"title"|"text_card"|"map",
  "prompt": str,               // stock: 2-4 word search query; text_card/title: <= 8 words; map: "A -> B -> C"
  "image_prompt": str,         // stock only: one-sentence description of the exact still to generate (Antigravity), literal to the sentence, no text in the image
  "chart": {"kind": "line"|"bar"|"hbar"|"step"|"donut", "title": str, "x": [str], "y": [number],
            "unit": str, "highlight": int, "annotations": [[int, str]]},   // only for chart
  "stat": {"value": str, "label": str},                                     // only for stat
  "quote": {"text": str, "who": str},                                       // only for quote
  "source": str,               // short source credit for any number shown
  "direction": str,            // what the viewer sees and the spoken word that cues each build
  "motion": "zoom_in"|"zoom_out"|"pan_left"|"pan_right"}]}

BEATS:
{beats}

NARRATION:
{text}
