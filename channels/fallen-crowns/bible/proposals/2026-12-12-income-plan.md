# Fallen Crowns playbook: income plan changes

Proposal, 12 Dec 2026. Written by a Claude job for `docs/income-plan.md` (Unlock 4: re-approve this playbook by Sun 13 Dec). **Nothing in the playbook has been changed.** You apply the edits below, or ask Claude to, and then approve.

Four changes:
1. **Length.** Some pages still say 40 to 60 minutes. Rules.yaml has said 20 to 30 since you changed it on 11 Dec.
2. **Pace.** The rule is 135 to 150 words a minute. The playbook says the voice reads 120, but that was the old Kokoro voice. Chatterbox reads faster.
3. **Shorts length test** for 3 weeks (income plan D5).
4. **Variety rule and variety log** (income plan section 6).

## Read this first: the playbook already needs approval

- The Playbook tab says "Edited after approval: needs approval again". This was already true before this job.
- The cause is the music catalog work on the evening of 11 Dec, after your approval at 18:40. It changed two pages:
  - "The numbers" (rules.yaml) got the `music:` block: libraries, moods, words to avoid and prefer, levels.
  - "Animation and sound" (animation.md) got new "Music licence" text (Fallen Crowns is on the Epidemic safelist) and a "Music per scene" paragraph.
- Nothing else changed. Take those two music changes out and the pages match the version you approved exactly (checked 12 Dec).
- Until you approve again, long renders for Fallen Crowns are blocked. Film 1 needs this before its full narration (Wed 16 Dec).
- When you press Approve playbook, you also approve the music changes. Read those two bits first.

## How to apply (about 10 minutes)

There is no one-click "apply proposal" button on the dashboard. Proposals are not listed on the Playbook tab. You can apply them in either of two ways:

**A. By hand.**
1. Go to Channels, then Fallen Crowns, then Playbook.
2. For each edit below, click the page name in the list, then click **Edit**.
3. Find the text under "Find" and replace it with the text under "Replace with". Then click **Save**.
4. Some numbers can be set on **Settings** instead. The edit says when.
5. When every edit is saved, click **Approve playbook**. Then click **Approve playbook** again in the sheet that opens. The status line should then say "Approved".

**B. Ask Claude** in a session: "Apply channels/fallen-crowns/bible/proposals/2026-12-12-income-plan.md, variant A". You can say variant B instead. A job's edit leaves the playbook waiting for you, so you then read the pages and press Approve playbook once.

Saving a page will not approve the playbook, because it is already waiting for approval. Only the Approve playbook button does that.

## Pace: what really sets it

- **Chatterbox has no speed control.** The Speed on the Design tab (0.88) moves only the Kokoro fallback. `pipeline/narrate.py` ignores speed for Chatterbox.
- **Three things set the pace:**
  - the cloned voice;
  - the pauses (the Design tab's "Pause between sentences"; paragraphs get 0.4 s more);
  - the model's cfg weight (0.5 now). Chatterbox's notes say a lower cfg weight reads slower.
- **Measured.** The `bm_daniel` clone reads 171 to 203 words a minute while speaking, median about 188 (7 Chatterbox Shorts, 11 Dec). In the Design-tab samples, `bm_daniel` reads about 180 to 188 and `bm_george` about 161.
- **Estimated over a whole film** (sentences of about 15 words):

| Voice and settings | Words a minute |
|---|---|
| `bm_daniel`, 0.28 s pause (today) | about 173 |
| `bm_daniel`, 0.40 s | about 169 |
| `bm_daniel`, 0.40 s, cfg weight 0.3 | about 150 (the cfg effect is a guess) |
| `bm_george` clone, 0.40 s | about 147 |

- **About 140 would need pauses long enough to sound broken.** The settings below reach about 145 to 150, the top of the rule. The cold open at the direction gate measures the real pace in about a minute. That is the first true number.
- **Why `wpm_now` matters now.** Until a film is narrated, the length check divides the words by `wpm_now`:
  - At 120 it passes scripts of 2,160 to 3,960 words. At Chatterbox's real pace those run about 13 to 25 minutes.
  - At 160 it passes 2,880 to 5,280 words.

**Choose one. Neither choice is part of the playbook approval.**
- **Variant A (recommended): keep `bm_daniel`.**
  - Design tab: set "Pause between sentences (s)" from 0.28 to 0.40, then click Save design. This changes long films only. Shorts keep 0.15 s.
  - Say yes to cfg weight 0.3 for long films. This is a small code change in `channels/fallen-crowns/build.py` and `recipe.py`, including the cache key for the hook preview. A developer session makes it. It is not a playbook setting.
  - If the cold open still reads faster than 155, move to variant B.
- **Variant B: switch to the `bm_george` clone.**
  - Design tab: select the `bm_george` clone under "Chatterbox voice (Mac)" and set the Pause to 0.40. Then click Save design.
  - No code change.
  - This changes the Shorts' voice too, because the Design tab holds one Chatterbox voice per channel. Every Short made so far uses `bm_daniel`.
- **Not recommended:** keep `bm_daniel` at about 170 and change the rule to 150 to 175. If you want this, tell Claude.

## The edits

Each "Find" text appears exactly once on its page (checked 12 Dec, applying the edits in this order). Rules.yaml with all the edits passes the playbook's own check.

### 1. Length

**1a · Long videos: story** (`long-story.md`). The page still says 40 to 60 minutes and an open decision. Rules.yaml has said 20 to 30 since you changed it on 11 Dec.

Find:

```
**Open decision for Shubham: length.** The channel format is 40 to 60 minutes. In the benchmark study the three films with the highest views against their channel's norm all run 25 to 34 minutes, and the two longest (52 and 82 min) are among the weakest. The sample is small. Recommended: make the next film 30 to 35 minutes and compare watch time per viewer, before fixing the format. Until decided, the rules file keeps 40 to 60.
```

Replace with:

```
**Length: 20 to 30 minutes** (rules.yaml `long.target_minutes`, set by Shubham on 11 Dec 2026). In the benchmark study the three films with the highest views against their channel's norm all run 25 to 34 minutes, and the two longest (52 and 82 min) are among the weakest. At the pace in rules.yaml `wpm_now` (160 until film 1 is measured), 20 to 30 minutes is 3,200 to 4,800 words; aim for 3,600 to 4,300. The shape below fits with 8 to 12 chapters of 2 to 3 minutes. Nothing is padded to reach a length.
```

**1b · Shorts** (`shorts.md`). Five table rows at the top of the page. The Hook row does not change; it is there so the block is easy to select.

Find:

```
| Viewer | Chose to click, has 40 minutes | Did not choose, has one second |
| Hook | 5 seconds to stakes, 75 to the title | 2 seconds, 9 words or fewer |
| Structure | 8 chapters, open loops | Hook, build, turn, payoff that loops |
| Length | 40 to 60 min | 28 to 58 s, 75 to 140 words |
| Voice | Unhurried, 135 to 150 wpm | Close and quick, 150 to 170 wpm, speed 1.0 |
```

Replace with:

```
| Viewer | Chose to click, has half an hour | Did not choose, has one second |
| Hook | 5 seconds to stakes, 75 to the title | 2 seconds, 9 words or fewer |
| Structure | 8 to 12 chapters, open loops | Hook, build, turn, payoff that loops |
| Length | 20 to 30 min | 28 to 58 s, 75 to 140 words; in the length test also 100 to 170 s, 300 to 400 words |
| Voice | Unhurried, 135 to 150 wpm | Close and quick, about 150 to 180 wpm |
```

**1c · The channel** (`channel.md`).

Find:

```
One person, on a sofa or in bed, with 40 minutes and a phone or a TV.
```

Replace with:

```
One person, on a sofa or in bed, with half an hour and a phone or a TV.
```

**1d · Long videos: the hook** (`long-hooks.md`).

Find:

```
The first 30 seconds decide whether the other 40 minutes get watched.
```

Replace with:

```
The first 30 seconds decide whether the rest of the film gets watched.
```

### 2. Pace

**2a · The numbers** (`rules.yaml`). Quick way: Settings, `long.wpm_now`, type 160, Save settings. That keeps the old comment, which is harmless.

Find:

```
  wpm_now: 120                    # what the current voice setting really reads at (mongol-empire: 4,925 words in 41:17)
```

Replace with:

```
  wpm_now: 160                    # pace the length check uses before a film is narrated. Chatterbox estimate (narration.md); replace with film 1's measured pace
```

**2b · Narration** (`narration.md`). The table under "The voice".

Find:

```
| Voice | The channel voice set on the dashboard (Channels, Design). One voice for every film. | The same voice |
| Speed setting | 0.88 today | 1.0 |
| Real pace | 120 words a minute today. Target 135 to 150. | 150 to 170 |
| Pause between sentences | 0.28 s | 0.15 s |
| Pause between paragraphs | about 0.7 s | 0.3 s |
```

Replace with:

```
| Voice | The Chatterbox voice set on the dashboard (Channels, Design). One voice for every film. | The same voice |
| Speed | Chatterbox has no speed control. The Speed on the Design tab moves only the Kokoro fallback. | The same |
| Real pace | Target 135 to 150 words a minute. The measured value is rules.yaml `wpm_now`. | About 150 to 180 |
| Pause between sentences | 0.40 s (the Pause on the Design tab) | 0.15 s |
| Pause between paragraphs | 0.80 s (the Pause plus 0.4 s) | 0.40 s |
```

**2c · Narration** (`narration.md`). The paragraph that starts "**Open decision for Shubham.**" under the table. The text below is variant A (recommended: keep `bm_daniel`, cfg weight 0.3).

Find:

```
**Open decision for Shubham.** The Mongol draft reads at 120 words a minute (4,925 words in 41:17). The channel's own target is 135. In the benchmark study the three films with the highest views against their channel's norm run at 135 to 155 words a minute, flat across the whole film (one channel, Epic History, runs at about 100 with a human narrator and heavy music). A slow, even pace is the most common reason viewers leave a narrated film. Recommended: raise the long-film speed until the real pace is 135 to 140, judged on a 60 second sample at the direction gate. This is the experiment for the next film (learnings.md).
```

Replace with:

```
**Pace (income plan D4).** The target is about 140 words a minute over the whole film; the rule is 135 to 150. In the benchmark study the three strongest films run at 135 to 155, flat across the film. Chatterbox has no speed control: the pace comes from the voice, the pauses and the model's cfg weight. The `bm_daniel` clone reads about 188 words a minute while speaking (7 Shorts, 11 Dec 2026), so with the old 0.28 s pause a film would run at about 170. Film 1 uses a 0.40 s pause and cfg weight 0.3, which should bring it to about 150 (an estimate). The cold open at the direction gate is the first measurement, and its pace goes into rules.yaml `wpm_now`. If it reads faster than 155, the next try is the `bm_george` clone (about 147). The Mongol draft's 120 words a minute was the old Kokoro voice at speed 0.88.
```

If you choose variant B (the `bm_george` clone), paste this instead of the text above:

```
**Pace (income plan D4).** The target is about 140 words a minute over the whole film; the rule is 135 to 150. In the benchmark study the three strongest films run at 135 to 155, flat across the film. Chatterbox has no speed control: the pace comes from the voice and the pauses. The `bm_daniel` clone reads about 188 words a minute while speaking, so a film would run at about 170. The channel uses the `bm_george` clone, which reads about 161 while speaking, with a 0.40 s pause: about 147 over a film (an estimate). The cold open at the direction gate is the first measurement, and its pace goes into rules.yaml `wpm_now`. The Mongol draft's 120 words a minute was the old Kokoro voice at speed 0.88.
```

**2d · Narration** (`narration.md`).

Find:

```
The speed setting is fixed, so pace is written into the script:
```

Replace with:

```
The voice has no speed control, so pace is written into the script:
```

**2e · The numbers** (`rules.yaml`). Optional: a comment only.

Find:

```
  speed: 1.0                      # voice speed (the long film uses the design setting, 0.88)
```

Replace with:

```
  speed: 1.0                      # Kokoro fallback only: Chatterbox has no speed control (narration.md)
```

### 3. Shorts length test

**3a · The numbers** (`rules.yaml`). Quick way: Settings, `shorts.seconds` 28 and 170, `shorts.words` 75 and 400, Save settings. The checker holds one range, so it cannot catch a 70 s Short; the page rule does. After the test, set one range again.

Find:

```
  seconds: [28, 58]
  words: [75, 140]
```

Replace with:

```
  seconds: [28, 170]             # length test to Sun 3 Jan 2027: Shorts 28 to 58 s, mini-stories 100 to 170 s, nothing between (shorts.md)
  words: [75, 400]                # Shorts 75 to 140, mini-stories 300 to 400
```

**3b · The numbers** (`rules.yaml`). Settings cannot change a list of words, so this one is a page edit. Without it no ACE-Step track can be used on this channel. Each generated track still waits for your approval on the Music page.

Find:

```
  sources: [epidemic, pixabay, youtube-audio-library, incompetech]
```

Replace with:

```
  sources: [epidemic, pixabay, youtube-audio-library, incompetech, generated]   # generated: our own ACE-Step tracks, each approved on the Music page
```

**3c · Shorts** (`shorts.md`). A new section, placed just above "How a Short feeds the long film". Find that heading and replace it with the block, which ends with the same heading.

Find:

```
## How a Short feeds the long film
```

Replace with:

```
## Length test: 3 weeks (income plan D5)

Planned for 14 Dec 2026 to 3 Jan 2027. It runs only once this page is approved. Each day has one Short and one mini-story.

- **Short:** 28 to 58 s, 75 to 140 words, everything above.
- **Mini-story:** 100 to 170 s, 300 to 400 words. The same hook, picture and loop rules, plus a re-hook every 30 to 40 s. Nothing between 59 and 99 s.
- **Music on a mini-story:** a Short over one minute with a claimed track is blocked in every country ([YouTube Help 15424877](https://support.google.com/youtube/answer/15424877)). A mini-story uses only a safelisted Epidemic track or one of our own generated tracks, named by its track id in `scenes.json` (`music`), never a mood. Check the copyright check in YouTube Studio before it goes public.
- **Winner:** on Sun 3 Jan 2027, compare subscribers per 1,000 views. The winning length becomes the only one, and rules.yaml goes back to one range.

## How a Short feeds the long film
```

**3d · Shorts** (`shorts.md`). Under "How to make a native Short".

Find:

```
holds `narration.txt` (75 to 140 words, one fact, hook first, loop last)
```

Replace with:

```
holds `narration.txt` (75 to 140 words, or 300 to 400 for a mini-story; one fact, hook first, loop last)
```

### 4. Variety rule and variety log

**4a · The channel** (`channel.md`). A new section, placed just above "Who decides what". Find that heading and replace it with the block, which ends with the same heading.

Find:

```
## Who decides what
```

Replace with:

```
## Variety

YouTube's "inauthentic content" rule targets videos that look mass-produced from a template ([YouTube Help 1311392](https://support.google.com/youtube/answer/1311392)). Our evidence against it is variety, written down.

- No two films in a row share a cold-open formula (long-hooks.md), a chapter count or an insert style (animation.md).
- No two films in a row share a title formula (packaging.md).
- No two Shorts in a row share a hook shape, and no two Shorts share a hook line, a title or an opening picture (shorts.md).
- The writer reads `channels/fallen-crowns/ops/variety-log.md` before writing and adds one line after. A film: `date | video | cold-open formula | chapters | insert styles | title form`. A Short: `date | short | hook shape | opening picture | music track`. The log is append-only and is not part of this playbook, so adding to it needs no approval.

## Who decides what
```

**4b · Long videos: the hook** (`long-hooks.md`).

Find:

```
Pick one per film and write it down in the brief.
```

Replace with:

```
Pick one per film and write it down in the brief. Never the formula the previous film used: check `ops/variety-log.md` (channel.md, Variety).
```

**4c · Shorts** (`shorts.md`). Under "Two kinds".

Find:

```
The two cold opens that lost at the direction gate are the first candidates.
```

Replace with:

```
The two cold opens that lost at the direction gate are the first candidates. No two Shorts in a row share a hook shape, and no two share a hook line, a title or an opening picture. After each Short, one line goes into `ops/variety-log.md` (channel.md, Variety).
```

## Optional: two pages outside the approval

"What we learned" and "Owner checklist" are not part of the approval. Editing them never sets the approval back.

**What we learned** (`learnings.md`), Experiments. Find:

```
| next film | Narration pace: 135 to 140 wpm instead of 120 | Higher average view duration with no loss of clarity | open |
| film after | Length: 30 to 35 min instead of 40 to 60 | More watch time per viewer and a higher share finishing | open |
```

Replace with:

```
| film 1 | Narration pace: about 150 wpm (variant A or B) instead of about 170 | Average view duration holds and names stay clear | open: measure the cold open, set `wpm_now` |
| 14 Dec to 3 Jan | Shorts: 100 to 170 s mini-stories against 28 to 58 s Shorts | More subscribers per 1,000 views | open: read on Sun 3 Jan |
```

**Owner checklist** (`owner-checklist.md`): when you approve, mark items 2 (voice and pace) and 2b (length) done.

## Outside the playbook (for whoever owns these files)

- `docs/daily-run-prompt-fallen-crowns.md` says "135-150 wpm, so about 2,700-4,500 words". At the real pace that is 16 to 30 minutes. It should follow rules.yaml `wpm_now`: 3,200 to 4,800 words at 160.
- `channels/fallen-crowns/short_build.py`: the help text says "75-140 words". During the test, mini-stories are 300 to 400.
- The checker holds one range for Shorts, so it cannot catch a 59 to 99 s Short during the test. A second range in the checker would.
- `pipeline/music.py` cannot limit libraries by a Short's length. The rule for Shorts over 60 s depends on the writer naming a track id.
