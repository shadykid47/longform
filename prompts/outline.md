Using the research notes below, outline a {target_minutes}-minute documentary on "{topic}" in exactly {chapters} chapters.

Return ONLY JSON:
{"title_working": str,
 "hook": str,                       // the first 30 seconds: the single most gripping question or moment
 "chapters": [{"n": int, "title": str, "goal": str,
               "beats": [str, ...],  // 4-7 story beats, each tied to research facts
               "words": int}]}       // word budget; all chapters sum to ~{total_words}
Chapter 1 opens with the hook. Each chapter ends with an open loop that pulls into the next. The final chapter pays off the hook.

RESEARCH NOTES:
{research}
