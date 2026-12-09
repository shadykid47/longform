# One-off job: NVIDIA doc market-close update (runs Thu 10 Dec 2026, 03:00 IST, on the render server)

Work in /root/longform. Follow every rule in docs/daily-run-prompt.md and CLAUDE.md: never upload, post or publish anything, never approve a gate, never print .env secrets.

Goal: make `nvidia-doc` (script channels/mark2market/scripts/jensen-huang-nvidia.md) current as of the Wed 9 Dec 2026 US close, so Shubham can review the final on Thursday morning and it can go up that day.

1. Read the "UPDATE BEFORE UPLOAD" note at the top of the script, docs/week-plan.md (Thu 10 rows) and channels/mark2market/videos/nvidia-doc/upload_kit.md and review-notes.md if present.
2. Look up, from primary or reputable sources (SEC EDGAR, NVIDIA investor relations, Reuters/Bloomberg/CNBC), and note each source URL:
   - NVDA closing price on Wed 9 Dec 2026.
   - Whether NVIDIA filed the 10-Q and whether the auditor signed off, as of that close.
   If a fact can't be confirmed, keep the existing wording and flag it; do not guess.
3. Edit the script: replace $129.10 (Dec 7) and every number derived from it (market cap = 24.1B shares × price, drawdown from the $165.05 peak, chart points, on-screen text), and add one or two attributed sentences after the "Across December 4th and 7th" paragraph about the 10-Q/auditor status. No bracketed notes inside narration. Keep the old values in a short changelog at the top of the script.
4. Re-import the script, then re-run TTS, align and scenes only for the chapters that changed (expected ch01 and ch07–ch09; check which actually changed). The video now renders in the **Isometric Dossier** look (changed 9 Dec on Shubham's request), not the old Dossier: the renderer is `channels/mark2market/iso/`, with hand designs in `iso/designs/nvidia-*.js` that read numbers from the scene data. Delete `channels/mark2market/videos/nvidia-doc/iso/<chNN>.mp4` for each changed chapter, then run `sh channels/mark2market/iso/build.sh nvidia-doc` with no chapter list: it skips the unchanged chapter renders, re-renders the deleted ones and remixes/muxes the full `final_iso.mp4`. Before the build, take stills of the changed scenes (`cd ~/lemo-opuscar && node core/render/still.mjs /root/longform/channels/mark2market/iso <t...> --q "ch=chNN" --out <dir>` after `python3 channels/mark2market/iso/prep.py nvidia-doc`) and check that no "design failed" line appears and the new numbers show. Do not edit `iso/` while the build runs. Then package so the Telegram bot re-sends the final gate on its own. Update package.json or the description only where a changed number appears.
5. Check the new `final_iso.mp4`: duration sane, audio present, loudness about −14 LUFS, and the changed chapters show the new numbers (spot-check frames with ffmpeg).
6. Write reports/2026-12-10-nvidia-update.md: old vs new numbers, sources, chapters re-rendered, anything flagged, and what Shubham must check. Send a short Telegram summary with publish.notify, ending with: "Final is in Telegram for your approval; nothing has been uploaded."

If anything blocks (render fails, sources disagree, gate state unexpected), stop, write the report, and notify on Telegram instead of improvising.
