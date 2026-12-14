# Operator answers for the Built Inside pilot agents (12 Dec 2026, 08:45 IST)

The operator cannot message workflow agents directly, so answers to your questions are written here.

1. Narration without Telegram: pipeline/macnarr.py done() now skips the Telegram notice when the job's meta has quiet=True. Submit the pilot narration with meta quiet=True. A single automatic "narration done" notice would also have been acceptable.
2. Where to narrate: the Mac (meta only="mac") is fine. Submit at level 3, the lowest priority, so production narration (Shorts and films) goes first. RunPod narration is allowed too (about $0.05) if the Mac is down.
3. Remote renders for channel "_network" or "_upcoming/built-inside" now get through setup (tools/renderq_remote.py: KeyError from archive.ensure_local is skipped; channels/_upcoming/*/videos/ is excluded from the code push). Keep pinning pilot renders to GCP (meta only="lf-render").
4. RunPod GPU renders stay off for the pilot (allow_kinds = narrate:, music: only).
