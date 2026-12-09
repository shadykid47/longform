Create YouTube packaging for this documentary.
Return ONLY JSON:
{"titles": [str x5],           // <= 60 chars, curiosity + clarity, no clickbait lies
 "thumbnail_text": str,        // 2-4 words
 "thumbnail_prompt": str,      // image description for the thumbnail background
 "description": str,           // 150-250 words, first 2 lines hook the viewer, then summary; no timestamps
 "tags": [str x10-15],
 "thumbnail_variants": [str x3], // 3 different thumbnail_text options for YouTube Studio Test & Compare
 "playlist": str,              // series playlist this video belongs to (reuse an existing one when it fits)
 "pinned_comment": str,        // one question that invites a real answer; pinned by hand in Studio
 "watch_next": [{"title": str, "url": str}], // 1-2 of the channel's published long videos that fit next; [] if none
 "publish_at": str}            // "YYYY-MM-DD HH:MM" IST release slot from docs/week-plan.md, or "" to stay private

OUTLINE:
{outline}
