Split this narration into on-screen scenes for a documentary. Each scene covers {scene_min}-{scene_max} seconds of narration (~{wpm} words per minute).
Vary the visual types so the picture changes often; never use the same type more than 3 times in a row.

Return ONLY a JSON array, covering the narration in order with no gaps:
[{"text": str,                 // exact narration words this scene covers
  "type": "image"|"stock"|"chart"|"text_card"|"map",
  "prompt": str,               // image: visual description; stock: 2-4 word search query;
                               // chart: describe data + chart kind; text_card: <= 8 words on screen; map: place
  "motion": "zoom_in"|"zoom_out"|"pan_left"|"pan_right"}]

NARRATION:
{text}
