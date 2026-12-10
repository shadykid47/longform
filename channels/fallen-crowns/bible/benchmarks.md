# Benchmarks: what top history-documentary videos actually do

Date: 11 Dec 2026. Source data: yt-dlp metadata, auto/manual captions (json3/vtt), thumbnails viewed by eye, 75 s low-res clips of the first minute, radar file `research/radar-2026-12-09.json` (outlier multiple = views / that channel's own median). Scratch data: `/tmp/claude-0/s/058787307096/scratchpad/bench` (not in repo).

## Method and limits (read first)

MEASURED
- Metadata (title, length, views, date, chapters) for 8 long videos and 30 candidate Shorts (top 10 "popular" Shorts each of Kings and Generals, Epic History, HistoryMarche).
- Thumbnails viewed for all 8 long videos (maxresdefault).
- Transcripts with timestamps for 5 of 8 long videos: Vienna 1683, Longest Year, Assassination of Caesar, Thirty Years War (YouTube captions), First Crusade (manual captions, en-GB). Gave first 60 s, last 60 s, words per minute (wpm).
- First-minute picture behaviour from low-res clips for 6 of 8 (Konigsgratz, Vienna, Longest Year, Caesar, First Crusade, Thirty Years War).

NOT MEASURED (YouTube returned HTTP 429 on captions after the first batch; no retry succeeded in time)
- No transcript, first sentence, wpm or ending for: Konigsgratz (HistoryMarche), Boer Wars (Armchair Historian), Sulla (HistoryMarche). Only metadata, thumbnail, chapters (Sulla) are known. Konigsgratz clip shows visuals only.
- No clips for Boer Wars and Sulla.
- Shorts: NO transcripts, word counts, wpm, first sentences, endings or first-second frames collected. Only title, views, seconds, date. Every Shorts claim below is from titles and numbers only, or marked estimate.
- Outlier ratio for Shorts not computed (no channel Shorts median); they are the top of each channel's popular-sorted Shorts list, 1.1M to 7.3M views.
- No remote JS challenge solver (blocked), so only 360p avc1 sections downloaded.
- wpm = captioned words / video minutes, so it includes pauses and music. "wpm over whole video" uses the whole duration. Auto-caption word counts are approximate (about +-5 %).
- Scene-change counts (ffmpeg scene>0.12, 60 s): cuts-per-minute is unreliable for map animation (slow camera moves register as 0) and inflated for Epic History embers/fades. Use only as a rough order of magnitude.
- "Seconds until promise" is read by hand from the transcript where available.

## Table A: 8 long videos

| # | Title | Channel | Min | Views | Outlier x | wpm first 5 min | wpm overall | Sec to promise | First sentence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | The Longest Year in Human History (46 B.C.E.) | Historia Civilis | 27.2 | 7.39M | 3.7 | 155 | 151 | ~6 (year + Caesar returns) | "In the summer of the year 46 BCE Julius Caesar returned to the city of Rome a victorious general." |
| 2 | The Assassination of Julius Caesar (Ides of March, 44 B.C.E.) | Historia Civilis | 32.7 | 4.71M | 2.4 | 142 | 142 | 0 | "The conspiracy to kill Julius Caesar began with a meeting between three men: Cassius Longinus, Marcus Brutus and Decimus Brutus." |
| 3 | How One Rifle Destroyed the Austrian Empire: Battle of Konigsgratz, 1866 | HistoryMarche | 32.6 | 2.56M | 8.3 | n/a | n/a | n/a (on-screen caption "Battle of Konigsgratz July 3rd, 1866" at 0:00) | n/a |
| 4 | The Desperate Stand That Saved Europe: Siege of Vienna 1683 | HistoryMarche | 33.9 | 1.48M | 4.6 | 138 | 136 | ~40 ("Vienna ... its secret objective") | "It is May 13th, 1683, and in the lush, sun-dappled fields by the Sava River, just outside historic Belgrade, a monumental army of the Ottoman Empire is forming up and marching in parade order." |
| 5 | The First Crusade | Epic History | 29.3 | 2.22M | 2.7 | 95 | 101 | ~40 (Manzikert, "threatened its very survival") | "In the Middle Ages, Europe and the Middle East were divided between Christian states, or Christendom, and Muslim states." |
| 6 | Europe's Cataclysm: Thirty Years' War | Epic History | 32.7 | 1.86M | 2.3 | 97 | 100 | ~2 ("1618 ... most destructive war in its history") | "1618. Europe stands on the cusp of the most destructive war in its history." |
| 7 | Boer Wars (Full Documentary) | The Armchair Historian | 52.2 | 0.81M | 2.1 | n/a | n/a | n/a | n/a |
| 8 | Sulla the Dictator: The Man Who Taught Caesar How to Rule (ALL PARTS) | HistoryMarche | 82.1 | 0.89M | 2.9 | n/a | n/a | n/a (chapter 1 "Aftermath of the battle" 0:00) | n/a |

Upload dates: 1 Apr 2019 (24 Apr), 2 Oct 2019 (19 Oct), 3 19 Sep 2026, 4 14 Mar 2026, 5 19 Nov 2026 (views accrue fast: 2.2M in 3 weeks), 6 31 Oct 2025, 7 1 Aug 2026, 8 7 Mar 2026. Bronze Age Collapse (Historia Civilis, 23.9 min, 5.5M, 2.8x) skipped: under 25 min.

## Table B: Shorts (metadata only; transcripts NOT collected)

All are 1.1M+ views. Seconds from metadata. "Ending type" unknown for all (not measured).

| # | Title | Channel | Views | Sec | Upload | Words / wpm / first sentence / ending |
|---|---|---|---|---|---|---|
| 1 | Napoleon's Greatest Crime? | Epic History | 5.49M | 60 | Nov 2023 | not measured |
| 2 | Eastern Roman or Byzantine Empire? | Epic History | 4.52M | 60 | Oct 2023 | not measured |
| 3 | What a perfect ambush looks like - Hannibal's masterclass at Trebia against the Roman army | HistoryMarche | 5.36M | 60 | May 2023 | not measured |
| 4 | How to Use the False Gap to Win Battles - Ancient Tactics | Kings and Generals | 6.36M | 54 | Dec 2021 | not measured |
| 5 | All Napoleon's battles in 60 seconds | Epic History | 3.42M | 60 | Sep 2024 | not measured |
| 6 | Was this the moment that changed the world forever? Battle of Yarmuk, 636 AD | HistoryMarche | 3.11M | 59 | Mar 2023 | not measured |
| 7 | Rome's last great commander? | Epic History | 2.73M | 60 | Dec 2023 | not measured |
| 8 | How big was the British Empire? | Epic History | 2.52M | 60 | Oct 2024 | not measured |
| 9 | Who were the Abbasids? | Epic History | 2.47M | 60 | Oct 2023 | not measured |
| 10 | Could the Muslim conquest of Spain been stopped? | HistoryMarche | 2.03M | 50 | May 2024 | not measured |
| 11 | How China lost Central Asia in one day | HistoryMarche | 1.23M | 60 | Apr 2023 | not measured |
| 12 | How to Defend Against Mongols - Medieval History | Kings and Generals | 2.91M | 55 | Feb 2022 | not measured |

Also in the pool (not in table): Kings and Generals "Iron Dome" 7.3M (modern, off niche), Chechen Anti Tank Tactics 5.2M, Oblique Order 4.2M, Tercio 3.0M.

## Notes per long video

1. Longest Year (Historia Civilis, 27 min, 155 wpm). Thumbnail: 5 words ("THE LONGEST YEAR IN HUMAN HISTORY") in large red serif on flat grey-blue, small round icon (crown behind prison bars) bottom right; no face. Cold open: no music/intro; first words give the year and Caesar's return; "turning point in Roman history ... things really go off the deep end" within ~25 s; the title claim (a year of 445 days) pays off later via the calendar reform (Julian calendar late in the film). First minute: flat-colour map with big "46 B.C.E." date stamp, zoom to Rome marker, then senate diagram; hard cuts every ~10 s. Ends mid-story on a cliffhanger ("apparently the Roman civil war wasn't over yet"), no CTA in the last 60 s. Title pattern: superlative + "in Human History" + date in brackets.
2. Assassination of Caesar (Historia Civilis, 33 min, 142 wpm). Thumbnail: 4 words "THE ASSASSINATION OF JULIUS CAESAR", white serif on maroon with faint dagger pattern, round senate-seating diagram bottom right. Opens on the conspirators and character vignettes (Cassius) rather than the event; the event is the title promise, delivered late. Ends on a quoted line ("Congratulations Cicero, you've regained your liberty"), no CTA. Title pattern: "The Event of Person (date)".
3. Konigsgratz (HistoryMarche, 33 min; transcript not measured). Thumbnail: replacement text "THE FIRST MODERN WAR" (4 words, yellow caps) differs from title; left painting-style infantry with needle rifles, right animated battle map with arrows; no faces centred. First frame: period painting with dated caption "Battle of Konigsgratz July 3rd, 1866", about 20 s, then cut to coloured Europe map with "1864 AD" stamp and flags. Title: causal "How One X Destroyed the Y: Battle, year" (8.3x median, strongest ratio in set).
4. Vienna 1683 (HistoryMarche, 34 min, 138 wpm). Thumbnail: quote in thumbnail, 4 words "THEY BREACHED THE WALLS!" white caps on top of a top-down siege map with red arrows. Opens on a dated sentence ("It is May 13th, 1683") and a dated map caption; target (Vienna) named at ~0:40. First minute: one continuous animated map, no hard cut (0 scene cuts), army icon marching along a route, flag portraits with speech bubbles. 14 chapters, avg ~2.4 min, one labelled "Sponsor break" at 3:15. Ends: summary line about Kara Mustafa's fate ("nothing but a silk rope"), then Patreon/like/subscribe ask and "see you in the next one". Title: emotional adjectives + stakes ("Desperate Stand That Saved Europe") + place and year.
5. First Crusade (Epic History, 29 min, 95 wpm). Thumbnail: 2 words "HOLY WAR", huge white caps on engraved crusader in smoke, sepia/black with ember sparks, channel logo bottom left. Opens with 8 s of music, then background setup (Christendom vs Islam, Manzikert 1071) rather than a scene hook; first minute zero hard cuts, slow moves. Slowest narrators of the set. Ends with Nebula and Patreon thanks. Title: just the event name; works because the topic is huge (many long videos over 500k on this topic).
6. Thirty Years' War (Epic History, 33 min, 97 wpm). Thumbnail: 4 words "THIRTY YEARS WAR", white caps over a single helmet, black with fire and embers. Cold open: date + escalating list of horrors ("Rape, slaughter, and rumors of cannibalism ... No one will be spared"), then a sponsor read at about 0:40 inside the first minute. 16 chapters, avg 2.1 min, first chapter "The eve of devastation" 0:00 to 1:20. Scene-cut count in the first minute is high because of fades and embers (estimate only). Ends on sponsor + Patreon + membership thanks.
7. Boer Wars (Armchair Historian, 52 min). Thumbnail: cartoon illustration, no text; a screaming British officer with a Boer rifleman behind, parchment border, warm tan/blue. Not otherwise measured. Title: topic + "(Full Documentary)".
8. Sulla (HistoryMarche, 82 min, "ALL PARTS"). Thumbnail text differs from title: "ROME'S MONSTER" + "SULLA'S CIVIL WAR (ALL PARTS)"; Roman legionaries in red shields on left, battle map on right. 24 chapters, avg ~3.4 min, first chapter starts at 0:00 with "Aftermath of the battle" (starts in medias res). Compilation of a series. Title: "[Name] the Dictator: The Man Who Taught Caesar How to Rule".

## PATTERNS (testable rules, with evidence counts)

Counts are out of the videos where the feature could be observed; the denominator is given.

### Hook types seen (named)
- H1 "Dated drop-in": first sentence gives an exact date and a place or actor, then moves. Vienna ("It is May 13th, 1683, ... Sava River"); Longest Year ("In the summer of the year 46 BCE Julius Caesar returned"); Thirty Years' War ("1618. Europe stands on the cusp..."); Konigsgratz (dated caption at 0:00). 4 of 5 measurable videos start with a year or date in the first 3 s.
- H2 "Doom list": 1618-style stakes preview in short fragments ("Rape, slaughter, and rumors of cannibalism will haunt the land.") 1 of 5 (Epic History Thirty Years' War).
- H3 "Setup first": background paragraph before any stakes ("In the Middle Ages, Europe and the Middle East were divided..."). 1 of 5 (Epic History First Crusade); it is also the lowest-ratio of the 5 except Caesar assassination.
- H4 "Character vignette": open on a person and their back story ("Cassius was an experienced soldier"). 1 of 5 (Assassination of Caesar).
- Not seen: question hooks ("Have you ever wondered"), "In this video", channel intros, or greeting in the first 60 s of any measured video (0 of 5).

### How fast the promise lands
- Subject/stake named in the first 40 s: 5 of 5 measured (0 s to ~40 s). 3 of 5 within 10 s.
- Verbal promise of a twist ("you won't believe") appears in 0 of 5; promise is carried by the title and thumbnail, and the film starts the story at once.
- Sponsor/CTA inside the first minute: 1 of 5 (Epic History Thirty Years' War, at ~0:40). Rule for us: no sponsor in first 90 s; a dated image or sentence first.

### Narration pace (words per video minute, includes pauses)
- 5 measured: 95, 97, 138, 142, 155 (first 5 min); overall 100, 101, 136, 142, 151. Range 95 to 155; two clusters: Epic History 95 to 100 (music, pauses, slow reading), HistoryMarche and Historia Civilis 136 to 155.
- Pace is nearly flat across the video (first-5-min within 6 wpm of overall in 5 of 5). Per-minute counts stay inside +-20 % of the mean for 4 of 5 films.
- Outlier-ratio vs pace: no relation visible (155 wpm = 3.7x, 138 = 4.6x, 97 = 2.3x). Sample too small to claim a cause.
- Target for the AI voice: 135 to 150 wpm incl. pauses (middle cluster) unless the voice sounds rushed; 100 wpm is acceptable only with strong music.

### Structure: chapters, length, count
- Chapter lists exist for 4 of 8 (Vienna 14, Thirty Years 16, Sulla 24; First Crusade and others none). Averages: 2.4, 2.1, 3.4 min per chapter. All three start chapter 1 at 0:00 with a scene or situation, not an intro card.
- 25 to 34 min runs hold 14 to 16 chapters, about one chapter every 2 to 2.5 min. A new map/place/date every 2 to 3 min.
- Longest-run films are compilations ("ALL PARTS", Boer Wars "Full Documentary") at 52 and 82 min: 2 of 8 are over 50 min; both 2.1 to 2.9x only. The 25 to 34 min band holds 6 of 8 and the 3 highest ratios (8.3x, 4.6x, 3.7x).

### Retention devices
- Dated map captions / date stamps on screen: 5 of 6 clips (Konigsgratz "1864 AD", Vienna "May 13th 1683", Longest Year "46 B.C.E.", Thirty Years' War year stamps). Only the First Crusade has no date stamp in the first minute.
- Map as anchor in the first 60 s: 5 of 6 clips open on or reach a map within 30 s (Konigsgratz at ~21 s, Vienna immediately, Longest Year within 8 s, Caesar diagram, Thirty Years' War map).
- Continuous camera moves instead of cuts: HistoryMarche and Epic History clips show 0 to 3 hard cuts in 60 s; Historia Civilis 3 to 4 hard cuts in 60 s (about 1 picture change per 10 to 15 s). So top map documentaries do NOT cut fast; they change the framing roughly every 5 to 15 s (estimate from contact sheets).
- Unit icons, arrows, flags with portraits and small speech bubbles used to show who moves where (Vienna, Konigsgratz): 2 of 2 HistoryMarche clips.
- Open loop used in an ending: Longest Year ends on a cliffhanger ("Rome's two Spanish provinces had fallen ... the Roman civil war wasn't over yet"); 1 of 4 endings read.
- Not verified (no transcripts): "but first", countdowns, repeated re-hooks mid-video.

### Title formulas (literal titles)
- F1 "How One X Destroyed/Saved Y: Event, year": "How One Rifle Destroyed the Austrian Empire: Battle of Konigsgratz, 1866" (8.3x); "The Desperate Stand That Saved Europe: Siege of Vienna 1683" (4.6x). 2 of 8; they hold the 2 of 3 highest ratios. Pattern = dramatic claim + colon + factual event and year.
- F2 "Superlative + 'in Human History' + date": "The Longest Year in Human History (46 B.C.E.)" (3.7x). 1 of 8.
- F3 "The Event (date)": "The Assassination of Julius Caesar (The Ides of March, 44 B.C.E.)" (2.4x). 1 of 8.
- F4 bare event: "The First Crusade" (2.7x), "Europe's Cataclysm: Thirty Years' War" (2.3x). 2 of 8; lowest-ratio group, carried by topic size.
- F5 "Man + epithet + series tag": "Sulla the Dictator: The Man Who Taught Caesar How to Rule ... (ALL PARTS)" (2.9x).
- 8 of 8 titles name a concrete event, person or year; 5 of 8 contain a year or date; 0 of 8 use a question mark.

### Thumbnail formulas
- Text words: 5, 4, 4, 4, 2, 4 and (Sulla) 3 plus a 4-word sub-line; Boer Wars has no text. So 7 of 8 carry 2 to 5 words of text, 6 of 8 carry 4 or fewer.
- Text can be different from the title: Konigsgratz "THE FIRST MODERN WAR", Sulla "ROME'S MONSTER", Vienna a quote "THEY BREACHED THE WALLS!" (3 of 8). The two highest ratios in the set both have a thumbnail line that adds a claim the title does not state.
- Subject: map or battle plan as half or all of the image in 3 of 8 (Konigsgratz, Vienna, Sulla); single object (helmet) 1; engraving of a figure 1; cartoon figures 1; flat diagram plus title 2 (Historia Civilis).
- Faces: 0 of 8 close-up faces; 1 cartoon face (Boer Wars).
- Colours: yellow or white caps on dark/black-brown (5 of 8); red serif on grey-blue and white serif on maroon (Historia Civilis, 2 of 8); no text on parchment tan (1).
- Channel logo bottom-left in 4 of 8 (Epic History x2, HistoryMarche x2).

### Endings (last 60 s, 4 of 8 read)
- Vienna: outcome summary ("Europe has entered a new age"), fate of loser, then Patreon + like/subscribe + "see you in the next one".
- Thirty Years' War, First Crusade: credits and sponsors only (Patreon, membership, Nebula).
- Longest Year: mid-story cliffhanger (series chain). Caesar assassination: closes on a quotation, no CTA.
- 2 of 4 end with an explicit "support us" block; 0 of 4 give a question to the viewer; 0 of 4 recap the central claim in a list.

### Shorts (metadata only)
- Not measured: first-second frame, first sentence, word count, wpm, endings, loops.
- Length: 12 of 12 are 50 to 60 s; 9 of 12 are exactly 59 to 60 s. So the winners use the full minute, not 20 to 30 s.
- Title forms (12): question ("Napoleon's Greatest Crime?", "Rome's last great commander?", "Who were the Abbasids?", "How big was the British Empire?", "Could the Muslim conquest of Spain been stopped?", "How China lost Central Asia in one day") 6 of 12; "How to ..." tactic ("How to Use the False Gap to Win Battles") 2 of 12; curiosity statement ("What a perfect ambush looks like", "Was this the moment that changed the world forever?") 2 of 12; "All X in 60 seconds" 1 of 12.
- 7 of 12 are Epic History or HistoryMarche shorts of 2023 on a famous subject (Napoleon x3, Rome, Byzantium, Hannibal, Alexander); 3 K&G tactics explainers. Evergreen empire topics (Byzantine, British, Abbasid) hold 3 of 12 at 2.5 to 4.5M.
- Do not claim hook mechanics; they need transcripts first (next step: re-run captions later from a different IP, or 5 Shorts by hand).

## What a 40-60 min AI-narrated map documentary can and cannot copy

CAN copy (all visible in the data)
- Start with the date and place in sentence one, with a date stamp on a map in the first 10 s.
- Name the subject within 40 s; no greeting, no channel intro, no sponsor before 90 s.
- 4-word-or-fewer thumbnail text in big caps; a map or battle plan as half of the frame; the thumbnail line adds a claim the title does not state.
- Title: dramatic claim, colon, factual event and year (F1); never a question.
- Chapters of 2 to 2.5 min, one map or place per chapter, chapter 1 starts at 0:00 in the scene.
- Camera moves and map animation instead of hard cuts: a new framing every 5 to 15 s is enough.
- Narration 135 to 150 wpm including pauses (cluster of the three top-ratio films); steady across the whole video.
- Ending: outcome, fate of the loser, one-line "what changed", a pointer to a related video; the cliffhanger link works for series.

CANNOT copy, or only with effort
- A named human narrator with a personal voice and dry humour (Historia Civilis, HistoryMarche): channels with a presenter hold 5 of the 8 videos; the AI voice must lean on script rhythm.
- Existing audiences: the ratios are against channel medians of 1 to 3M subscribers; a new channel will not see the same absolute views.
- Large animated unit-movement battle maps (HistoryMarche, Kings and Generals): our inked map style must stay simpler (routes, icons, dated labels).
- Sponsors and Patreon: skip until needed; they were in the ending of 3 of 4 films read.
- Battle focus: 6 of 8 videos are battles or wars; our "causes over battles" brief competes in the 2.3 to 3.7x Historia Civilis lane (calendar, assassination, collapse). The Bronze Age Collapse (5.5M, 2.8x, 23.9 min) supports collapse subjects in the niche.

## Gaps to close next
1. Transcripts for Konigsgratz, Boer Wars, Sulla, and all 12 Shorts (retry from another IP or later; 429 rate limit).
2. Shorts first-second frames and endings (watch 12 Shorts by hand).
3. Mid-video retention devices ("but first", countdowns) need whole transcripts; not tested.
