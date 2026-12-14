# Meta "AI info" label for our Reels (research + proposal)

Written 12 Dec 2026. Status: PROPOSAL, nothing applied. `tools/social/publish.py` is unchanged.

## Why

Since 2 Dec 2026 Instagram keeps unlabeled realistic AI content out of recommendations to non-followers, and repeat cases can hide a whole profile ([TechCrunch, 2 Dec 2026](https://techcrunch.com/2026/12/02/instagram-cracks-down-on-undisclosed-realistic-ai-generated-content/)). Our Reels carry Chatterbox narration and AI images. A caption sentence ("Narration and some visuals are AI-generated.") is not the label: Meta's label is a post flag, not caption text.

## Findings

1. **Instagram: the API can set the label.**
   - Field `is_ai_generated` (boolean), parameter on `POST /{ig-user-id}/media` (container create). `true` applies the AI info label. For carousels set it on the carousel container only. Read back with `GET /{ig-media-id}?fields=is_ai_generated`. Works under both Facebook Login and Instagram Login APIs, all versions.
   - Since 22 Jun 2026 (section "AI Info Label"): [Instagram Platform changelog](https://developers.facebook.com/documentation/instagram-platform/changelog.md), [IG Media reference](https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media.md).
   - Gap: the changelog does not name media types. Reels are the same `/media` endpoint, so it should work, but this must be proven on one post (see Verify). Not confirmed for `media_type=STORIES`.
2. **Facebook: Reels.** The Reels publishing guide lists `is_ai_generated` (boolean, default false: "Set to true to disclose that the reel was created or edited using AI") in the **finish** phase of `POST /{page-id}/video_reels`, not in start. Source: [Reels publishing](https://developers.facebook.com/docs/video-api/guides/reels-publishing). I read this through a page summarizer, so re-read the table once by hand before enabling. No date found.
3. **Facebook: other kinds.** A third-party guide says Graph API v27 (4 Nov 2026) added `is_ai_generated` to Page post endpoints, documented for editing existing posts, not creation ([Kompozy](https://kompozy.io/guides/instagram-facebook-ai-content-labeling-requirements)). UNCONFIRMED in Meta docs; I could not open the v27 changelog (404). Do not rely on it for `long` videos (`/videos` chunked upload) or photos. FB long films are not Reels; label them by hand until a Meta doc confirms a field.
4. **Does Meta read embedded metadata and label automatically?**
   - Yes in principle: Meta reads "industry standard indicators" (IPTC `DigitalSourceType`, C2PA) and may add the label or warn the creator before publish ([Meta labeling](https://transparency.meta.com/governance/tracking-impact/labeling-ai-content), [Meta help](https://www.meta.com/en-gb/help/artificial-intelligence/1783222608822690/), [Meta 2024 announcement](https://about.fb.com/news/2024/02/labeling-ai-generated-images-on-facebook-instagram-and-threads/)).
   - The documented record is images. Meta's own 2024 text says audio/video signals were not yet common and it relied on self-disclosure for video. IPTC's analysis found Instagram reads IPTC `DigitalSourceType` but not C2PA ([IPTC](https://iptc.org/news/ai-disclosure-on-social-media-a-work-in-progress/)). IPTC added Digital Source Type to its Video Metadata Hub, but I found no Meta statement that Reels uploads are scanned for it. I found no 2026 source confirming video detection.
   - Detection is also unreliable both ways and metadata is easily stripped (re-encode). Conclusion: metadata is a weak backup, never the primary control.
5. **What the policy needs.** Photorealistic AI video or realistic AI audio (a Reel with a realistic AI voice-over qualifies) must be labeled; clearly stylized content need not be ([Instagram help](https://help.instagram.com/761121959519495), via search summary). Our narration is Chatterbox, so label every Reel. Cheap and correct beats arguing "stylized".

## What publish.py sends today (read 12 Dec 2026)

- IG Reel (`ig_upload_reel`): `POST {IG_ID}/media` with `media_type=REELS, upload_type=resumable, caption, share_to_feed=true`; bytes to `rupload`; then wait and publish. Stories: `media_type=STORIES` only. Carousel: `media_type=CAROUSEL, children, caption`. Single photo: `image_url, caption`.
- FB Reel (`publish_facebook`, kind `reel`): `video_reels` `upload_phase=start`; upload; `upload_phase=finish, video_id, video_state=PUBLISHED, description`.
- FB long: chunked `/videos` start/transfer/finish with `title, description`. FB photo/feed: `/photos`, `/feed`.
- No label, no `is_ai_generated`, no metadata step anywhere. Graph version is `v27.0` (fine; the field is version-independent).
- Insertion points: IG, `extra` dict in `ig_upload_reel`; FB, the `finish` call. No separate "step" needed.

## Tools on this server (checked, nothing installed)

- `ffmpeg` 6.1.1: present. `-metadata key=value` writes only MP4 `ilst`/`udta` text tags; it cannot write the XMP packet that carries `DigitalSourceType`. Not useful here.
- `exiftool`: NOT installed. `c2patool`: NOT installed. Python `c2pa`: not in `.venv`. Pillow 13 present (images only).
- So embedding IPTC/XMP or a C2PA manifest in an MP4 needs an install: owner action (`apt install libimage-exiftool-perl`; c2patool is a Rust binary from the C2PA releases page). Given findings 4, I do not recommend doing it now.

## Recommendation

1. Primary: self-disclose through the API with `is_ai_generated=true` on every Reel (IG container, FB reel finish). Behind a flag, default off, so merging the patch changes nothing until switched on.
2. Do not build a metadata step yet. Revisit if Meta documents video scanning; if so the cheapest route is exiftool writing XMP `Iptc4xmpExt:DigitalSourceType=http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia` as a final mux step on the render worker (the recipe's final render step, not the publisher, so it also covers Drive archive copies).
3. Keep the caption sentence (policy goodwill, costs nothing).
4. Leave FB `long` videos and photos unlabeled by API; hand-label in the Page UI if Facebook shows a warning.

## Proposed patch (apply by hand; `patch -p1 --dry-run` is clean against the current file)

Behaviour: label sent when queue entry has `"ai_label": true`, or, if the key is absent, when `META_AI_LABEL=1` is in `.env`. `"ai_label": false` forces off. Only REELS containers and FB reels. The env is read at call time because `load_env()` runs in `main()`, after import.

```diff
--- a/tools/social/publish.py
+++ b/tools/social/publish.py
@@ -38,6 +38,11 @@
 TAG = "social"
 MAX_LATE_H = 12          # an approved post more than this late is held and reported, not published
 IG_CAPTION_MAX = 2200
+# Meta "AI info" self-disclosure (IG changelog 22 Jun 2026: is_ai_generated on POST /{ig-user-id}/media; FB Reels finish phase).
+# Off by default; turn on with META_AI_LABEL=1 in .env, or per post with "ai_label": true/false in the queue entry.
+
+def ai_label(p) -> bool:
+    return bool(p.get("ai_label", os.environ.get("META_AI_LABEL", "") == "1"))  # env read late: load_env() runs in main()
 
 
 def load_env():
@@ -201,6 +206,8 @@
     """Create a REELS (or video STORIES) container and upload the bytes. Returns the container id once FINISHED."""
     f = files_of(p)[0]
     extra = {"caption": caption_for(p, "instagram"), "share_to_feed": "true"} if media_type == "REELS" else {}
+    if media_type == "REELS" and ai_label(p):
+        extra["is_ai_generated"] = "true"
     c = call("POST", f"{IG_ID}/media", token, media_type=media_type, upload_type="resumable", **extra)
     size, data = f.stat().st_size, f.read_bytes()
     headers = {"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
@@ -334,8 +341,9 @@
                                    "file_size": str(f.stat().st_size)})
         if r.status_code != 200:
             raise GraphError(f"FB upload HTTP {r.status_code}: {r.text[:200]}")
+        fin = {"is_ai_generated": "true"} if ai_label(p) else {}
         call("POST", f"{PAGE_ID}/video_reels", page_token, upload_phase="finish", video_id=vid,
-             video_state="PUBLISHED", description=caption_for(p, "facebook"))
+             video_state="PUBLISHED", description=caption_for(p, "facebook"), **fin)
         link = None
         for _ in range(30):
             d = call("GET", vid, page_token, fields="status,permalink_url")
```

Restart: none needed for the cron-driven `run` (each 15-minute run is a fresh process); nothing long-lived imports publish.py as far as I read, but check `grep -rn "social.publish\|social/publish" tools pipeline` before applying.

## Verify on one approved post

1. Pick one Reel Shubham has already approved. Add `"ai_label": true` to that queue entry only (leave `META_AI_LABEL` unset).
2. `python3 tools/social/publish.py dry-run <id> --upload` creates an IG container with the field and never publishes. Query it: `GET /{container-id}?fields=status_code,is_ai_generated` (a rejected unknown field shows as a Graph error at container creation; that means item 1 of the findings is wrong for Reels, stop).
3. Let the normal `run` publish it. Then read back `GET /{ig-media-id}?fields=is_ai_generated,permalink` and look at the Reel in the app: it should show "AI info".
4. Facebook: after publish, open the Reel on the Page and check for the AI label; `GET /{video-id}?fields=...` has no documented read-back field, so the UI is the proof.
5. Only then set `META_AI_LABEL=1` in `.env`. Log the result in `docs/ops/README.md`.

## Risk if the API cannot label

- If IG rejects the parameter on Reels, or the label does not show: our Reels risk reduced reach to non-followers (the main growth path), plus profile-level hiding for repeat cases. Captions alone do not prevent this.
- Fallbacks, in order: (a) Shubham sets the label by hand in the app for each Reel (the app also has a "Add AI label" toggle in advanced settings), then posts are published through the app, not the API; (b) keep API posting but queue the Reel as a draft-style hold until labeled (no such mode in publish.py today); (c) accept captions only and monitor Reels reach on the analytics page. (a) is the safe default: the extra cost is one toggle per Reel.
- Over-labeling risk is small: Meta says the label is informational, and our content is AI-narrated anyway.
- Residual: Meta may still label or demote by its own detection, regardless of our flag.
