# Weekly analytics review (scheduled per channel by tools/ops.py; works for any channel)

Work in /root/longform for the channel named in the header line above: {{name}} (`{{dir}}`). Follow CLAUDE.md. Never print .env secrets. Change no published video, title or thumbnail; post nothing. Everything here is a recommendation for Shubham.

1. Start from `{{dir}}/ops/metrics.jsonl` (daily rows from tools/research/metrics.py, read-only token token-analytics-{{slug}}.json). Pull anything missing for the last 28 days (and lifetime per video) for each published long video and Short:
   - YouTube Analytics API (`youtubeAnalytics.reports.query`): views, impressions, impression CTR, average view duration, average percentage viewed, subscribers gained, watch time hours. Use audience-retention data where the token allows. If token-analytics-{{slug}}.json is missing, say so: Shubham runs `python tools/research/metrics.py auth {{slug}}` once.
   - Instagram/Facebook Insights for posts in `{{dir}}/social/queue.json` that have result ids: plays/reach, saves, shares, follows.
2. Monetization progress: subscribers vs 1,000; public watch hours in the last 365 days vs 4,000; Shorts views in the last 90 days vs 10M.
3. Diagnose with these thresholds (new faceless documentary channel): CTR under 4% means fix packaging first; average percentage viewed under 30% means fix the cold open and pacing; a retention cliff in a chapter means name that chapter. Compare Shorts by hook.
4. Write `{{dir}}/ops/analytics-YYYY-MM-DD.md`: a table per video, the milestone progress, and at most 5 concrete changes ranked by expected effect (packaging rules, topic angles for docs/topic-log.md, Short hooks, posting times). Append one dated line per decision-worthy finding to `{{dir}}/ops/learnings.md`; the daily run reads it when it proposes topics and writes packages.
5. Send a 6-line Telegram summary (milestones plus the top 2 changes) with `python -c "import sys;sys.path.insert(0,'tools');import ops;ops.notify(open(sys.argv[1]).read())" <summary-file>`.
