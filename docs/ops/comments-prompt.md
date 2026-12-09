# Comment pass (scheduled per channel by tools/ops.py; works for any channel)

Work in /root/longform for the channel named in the header line above: {{name}} (`{{dir}}`). Follow CLAUDE.md. Never print .env secrets.

**Draft only. Post nothing.** Replying, liking, pinning, hiding and deleting all count as posting: none of them happen without Shubham's explicit approval.

1. Read `{{dir}}/channel.yaml` (voice, niche) and docs/multi-channel-sop.md "Policy guardrails".
2. Collect new comments since the last pass (`{{dir}}/ops/comments-last.json` holds the last comment ids/time; create it if missing):
   - YouTube: Data API `commentThreads.list` for the channel's published videos (youtube_id in videos/*/state.json), with the OAuth token from docs/server.md. If the token is missing, expired or lacks scope, say so in the report and skip YouTube.
   - Instagram + Facebook: Graph API comments on posts in `{{dir}}/social/queue.json` that have a result id (token env var named in channel.yaml ops.social.token_env).
3. Sort them: questions, corrections (possible factual errors: check them against the script and sources), praise, criticism, spam/abuse.
4. Write `{{dir}}/ops/comments-YYYY-MM-DD.md`: per comment the platform, link, text, category and a suggested reply in the channel's voice (short, specific, no emoji spam, no promises, no AI persona on finance or health). Corrections that hold up go at the top and also into the video's review-notes.md, tagged `final`.
5. Update comments-last.json. Send a short Telegram summary (counts plus the top 3 that need Shubham) with `python -c "import sys;sys.path.insert(0,'tools');import ops;ops.notify(open(sys.argv[1]).read())" <summary-file>`. If there are no new comments, send nothing.
