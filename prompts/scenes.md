Split this narration into on-screen scenes for a documentary. Each scene covers {scene_min}-{scene_max} seconds of narration (~{wpm} words per minute).
Follow the script's own visual directions (BEATS, each anchored to the word index it precedes) wherever they exist; fill the gaps between them.
Vary the visual types so the picture changes often; never use the same type more than 3 times in a row.
Never invent numbers: chart and stat values must come from the narration or the beats. Never depict a real person except via a "stock" query for a licensed editorial photo.

Also pick the chapter's music mood, one of: {moods}. Chapter title: {chapter_title}.

Return ONLY a JSON object: "mood" plus "scenes", an array covering the narration in order with no gaps (concatenating every "text" must reproduce the narration exactly):
{"mood": str,
 "scenes": [{"text": str,                 // exact narration words this scene covers
  "type": "stock"|"chart"|"stat"|"quote"|"title"|"text_card"|"map",
  "prompt": str,               // stock: 2-4 word search query; text_card/title: <= 8 words; map: "A -> B -> C"
  "chart": {"kind": "line"|"bar"|"hbar"|"step"|"donut", "title": str, "x": [str], "y": [number],
            "unit": str, "highlight": int, "annotations": [[int, str]]},   // only for chart
  "stat": {"value": str, "label": str},                                     // only for stat
  "quote": {"text": str, "who": str},                                       // only for quote
  "source": str,               // short source credit for any number shown
  "motion": "zoom_in"|"zoom_out"|"pan_left"|"pan_right"}]}

BEATS:
{beats}

NARRATION:
{text}
