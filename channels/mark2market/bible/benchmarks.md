# Benchmarks: what top business/finance documentary videos actually do

Date: 11 Dec 2026. Source data: yt-dlp metadata (single-video JSON and flat channel lists), YouTube auto captions (json3), descriptions, chapters, thumbnails (maxresdefault, viewed by eye), radar file `research/radar-2026-12-09.md`. Scratch data: `/tmp/claude-0/s/058787307096/scratchpad/bench-m2m` (not in repo). Mirrors `channels/fallen-crowns/bible/benchmarks.md`.

## Method and limits (read first)

MEASURED
- Metadata (title, minutes, views, upload date, chapters, description) for 8 long videos from 4 channels, picked from the radar outlier list (Magnates Media x3, Modern MBA x2, How Money Works x2, ColdFusion x1), all 22 min or longer.
- Thumbnails for all 8 viewed (jpg from i.ytimg.com).
- Full-length timestamped auto-caption transcripts for 8 of 8 long videos (ColdFusion needed a retry after a 429). Gave first 60 s, last 60 s, words per minute (wpm), sponsor times, seconds-to-promise (read by hand).
- 12 Shorts picked from channel Shorts tabs: metadata for all 12, full transcripts for 12 of 12 (first sentence, words, wpm, ending).
- Outlier ratio (long) = views / median views of the channel's last 30 uploads of 10 min or longer (flat list). Medians: ColdFusion 1.00M, How Money Works 842k, Magnates Media 822k, Modern MBA 312k.
- Outlier ratio (Shorts) = views / median of that channel's sampled 30 Shorts (How Money Works 97k, Magnates Media 69k, Economics Explained 42k).

NOT MEASURED / LIMITS
- No video, no clips, no ffmpeg: nothing about picture, cuts per minute, motion graphics, music, SFX or voice quality. Only what text, chapters and thumbnails reveal. Visual claims are therefore absent on purpose.
- Auto captions: no punctuation on Magnates Media captions, so question counts and sentence counts are unreliable (not used). Word counts are about +-5 %. wpm = captioned words / video minutes, so it includes sponsor reads and pauses.
- Ratios are biased by age: a 2023 video has had 3 years to accrue views against a median that mixes old and new uploads. Rockefeller (Nov 2023) is the clearest case. Read ratios as rank, not as effect size. 8 videos from 4 channels is a small sample; counts below are "x of 8".
- The 30 Shorts per channel sampled are what the Shorts tab returned (How Money Works is 2022-2023 only), not a random sample and not sorted by views. The 12 chosen are the highest-viewed in that pool, so they are top of a pool, not top of a channel. Only 3 channels had usable Shorts pools: Modern MBA has no Shorts tab; Logically Answered Shorts were too small (median 15k); ColdFusion Shorts are 50-95k.
- Shorts first-second frame, on-screen captions, loops visible in picture: not measured.
- "Sponsor %" = sponsor start time / video length, from the transcript; "NetSuite" read in Modern MBA Buffets found by company name, not by an announcement.
- ColdFusion Nvidia and other titles with 2026 dates are as returned by YouTube on 11 Dec 2026.

## Table A: 8 long videos

| # | Title | Channel | Min | Views | Upload | Outlier x | wpm first 5 min / overall | Sec to promise | First sentence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Rockefeller: The World's First Billionaire | Magnates Media | 49.5 | 7.81M | 19 Nov 2023 | 9.5 | 200 / 196 | ~25-40 (subject at 0; "inspiring and chilling" arc ~40; story starts 56) | "There was a time when anyone would tremble upon hearing the name John D Rockefeller." |
| 2 | The Crumbling Business of Marijuana | Modern MBA | 53.9 | 1.80M | 13 Jul 2025 | 5.8 | 169 / 171 | 0-15 ("few sectors have collapsed as dramatically as cannabis" at 15 s) | "There are a few sectors that have collapsed as dramatically as cannabis." |
| 3 | The CRAZY Truth About McDonald's | Magnates Media | 45.3 | 2.91M | 13 Nov 2023 | 3.5 | 191 / 204 | ~34 ("secretly dominates an entirely different industry") | "McDonald's is the largest restaurant chain in the world with over 40,000 restaurants spread over 120 countries." |
| 4 | Why China's AI Bubble Popped... And Ours Hasn't... | How Money Works | 26.9 | 2.80M | 10 Nov 2026 | 3.3 | 200 / 203 | ~23 (question "why hasn't it popped yet?" at 23 s) | "I am going to go out on a limb here and say you've probably heard the current investment mania surrounding AI compared to the dot com bubble of the late 90s and early 2000s by basically everybody on the internet at this point, including myself to be fair." |
| 5 | The NVIDIA Scandal Goes Deeper than You Think | ColdFusion | 26.4 | 2.94M | 15 Nov 2026 | 2.9 | 168 / 175 | 0 (event and stake in sentence 1) | "Almost half a trillion dollars." |
| 6 | The INSANE Truth About IKEA | Magnates Media | 31.0 | 2.40M | 23 Apr 2024 | 2.9 | 179 / 186 | ~5 ("powerful psychological trap"); dark side ~35 | "When an innocent customer walks into Ikea what they're really walking into is a powerful psychological trap meticulously designed to make them overspend on furniture." |
| 7 | Why Buffets Suddenly Disappeared | Modern MBA | 38.5 | 0.86M | 20 Sep 2026 | 2.7 | 185 / 184 | ~255 (thesis "why the version everybody loved could never survive"); first 4 min = golden-age story | "The 1980s and 1990s were the golden age of the American buffet." |
| 8 | WTF Is Happening To The Car Market? | How Money Works | 22.9 | 2.30M | 12 Jun 2026 | 2.7 | 191 / 188 | 0 (problem stated), explicit "why" framing only at ~517 | "Over the last year, the car market has kind of been going through something." |

Views as returned by yt-dlp on 11 Dec 2026. Other radar outliers not taken (short or older): Economics Explained "AI Is Speedrunning India's Economic Demise" (3.7x, under 20 min), Logically Answered AI slop (5.4x, short), Magnates Media "The $47 Billion Cult" (125 min).

## Table B: 12 Shorts (transcripts collected)

Ratio = views / median of that channel's 30 sampled Shorts. "Ending" = by hand from the last sentence.

| # | Title | Channel | Views | Sec | x | Words / wpm | First sentence | Ending type |
|---|---|---|---|---|---|---|---|---|
| 1 | MrBeast Explains The YouTube Algorithm In 46 Seconds | Magnates Media | 4.12M | 46 | 59 | 181 / 236 | "i mean when you really boil it down to the people who are watching just think about it like what what do you think youtube..." (borrowed MrBeast clip) | statement ("that's how you just be successful") |
| 2 | How This Man Used His American Express To Make an Infinite Money Machine (Tax Free) | How Money Works | 3.58M | 51 | 37 | 166 / 195 | "This man effectively created a free money machine and used it to make over $300,000 completely legally and completely tax-free." | payoff echoing the hook ("So Constantine's profits were all tax-free.") |
| 3 | How This Man Used A Dumb Government Program to Make $3,000 In One Weekend | How Money Works | 2.99M | 58 | 31 | 184 / 190 | "A Houston resident just made $3,000 by cleverly using a 3D printer to take advantage of a gun buyback event." | payoff quote ("to demonstrate just how silly the program was") |
| 4 | Funny Pricing Tactic | Magnates Media | 2.03M | 32 | 29 | 91 / 171 | "a man walks into a shop and sees a curious offer one milk bottle for $1 or five milk bottles for $7" | punchline ("I just got you to buy five bottles of milk") |
| 5 | The Richest 9-5 Employee Ever is Kind of A Weirdo | How Money Works | 2.30M | 60 | 24 | 182 / 182 | "steve bomber currently worth over 90 billion dollars is the richest person ever to have made his fortune from a job" | anecdote kicker (funeral for the iPhone) |
| 6 | Why Walmart Truckers Are Earning More Than Goldman Sachs Analysts | How Money Works | 1.97M | 52 | 20 | 169 / 195 | "Walmart truck drivers are now making the same as entry-level investment bankers at Goldman Sachs." | warning payoff ("your six-figure career is liable to be cut") |
| 7 | These Children Become Multi-Millionaires The Day They Turn 18 | How Money Works | 1.41M | 50 | 14 | 156 / 187 | "Every member of the Seminole tribe becomes a multimillionaire the day they turn 18. I wish that." | caveat/consequence (captions stop mid-sentence at 48 s) |
| 8 | How the British Military Was Outsmarted By A Bunch Of Farmers | How Money Works | 1.34M | 38 | 14 | 128 / 202 | "This is how the British military leadership was outsmarted by a bunch of French farmers." | payoff twist (farmers paid twice for one crop) |
| 9 | JP Morgan Chase is Suing Tesla For $162 Million Because Elon Made a Bad Joke | How Money Works | 1.10M | 58 | 11 | 179 / 185 | "JP Morgan is suing Tesla for 162 million dollars and the only way that the car maker can win this is if they prove that" | punchline ("it was just a prank bro") |
| 10 | Why Bill Gates Has More Invested In Apple Than Microsoft | How Money Works | 1.09M | 59 | 11 | 168 / 171 | "Bill Gates has significantly more money invested in Apple than he does in Microsoft. WTF to that?" | number payoff ($22B Microsoft, $30B Apple) |
| 11 | How Did Trump DEAL with China? | Economics Explained | 346k | 60 | 8 | 176 / 176 | "remember all the stuff Donald Trump said about China China China China China China China China China much of..." | dry kicker ("only thing more complicated than economics is politics") |
| 12 | Crazy Richard Branson Airline Story | Magnates Media | 273k | 42 | 4 | 125 / 179 | "So, you're Richard Branson in the 1980s, and your flight has just been canceled." | origin payoff ("that's how Virgin Atlantic is officially born") |

Upload dates: Mar 2021 (1), Jan 2022 (2), Dec 2022 (3), Feb 2025 (4), Aug 2022 (5), May 2022 (6), Nov 2022 (7), Dec 2022 (8), Feb 2022 (9), Sep 2022 (10), Mar 2023 (11), Feb 2025 (12). Shorts 2 to 10 are all How Money Works 2022 uploads.

## Notes per long video

1. Rockefeller (Magnates Media, 49.5 min, 7.81M, 9.5x, 196 wpm). Thumbnail: two words "DARK TRUTH" in distressed white caps on a red sunburst, B&W portrait cutout of Rockefeller with a red outline and blood splatter on his suit, derricks behind, green banknote piles with blood. Face yes. Cold open: no greeting; first 56 s is a trailer in one breath (monopoly, bribery, "treating business as if it was war", rivalries, "inspiring and chilling", "what happens when greed and ambition go completely unchecked") then "so let me take you back to 1839". 12 chapters (avg 4.1 min, range 1 to 8), titles like "Chapter 3: The AMBITIOUS Mr Rockefeller"; Prologue 0:00 to 1:04. Two sponsor reads: School at 31:00 (62 %) labelled as its own chapter "Attention is the new oil?", ShipStation at 45:26 (92 %) labelled "FREE Shipping Deal!"; a 3rd promo for the channel owner's course in the description. Ends with a balanced moral line ("two completely different John D Rockefellers"), then "if you think Rockefeller's story was controversial wait until you see Andrew Carnegie... click the thumbnail on screen now and I'll see you there in a second, cheers".
2. Marijuana (Modern MBA, 53.9 min, 1.80M, 5.8x, 171 wpm). Thumbnail: "THE ECONOMICS OF WEED" (4 words, green 3D type) over a dispensary photo with four first-person hands holding products; no face; small channel logo top right. First sentence is the thesis ("collapsed as dramatically as cannabis"), then "but just because the big corporations are losing money doesn't mean everyone else is" (a contrast the film then tests with 4 named owners). 14 chapters (avg 3.9 min, range 0.5 to 7.5). Sponsor Aura read at ~2:30 (5 %), disguised as the chapter "Data broker risks" (109 s to 240 s); description opens with the sponsor link and a "15 charts, the takeaways" summary. Ends on a lesson line ("bootstrapped owners who have the real business acumen worth learning from"), then music; no pointer, no CTA.
3. McDonald's (Magnates Media, 45.3 min, 2.91M, 3.5x, 204 wpm). Thumbnail: no text; hyper-saturated evil-clown face in McDonald's colours with logo signs. Face yes. Cold open: facts (40,000 restaurants), the stolen-company twist ("original McDonald brothers ... all but stolen"), "secretly dominates an entirely different industry" at 34 s, "betrayal fraud and countless scandals ... face to face with the Italian mafia", "sit back and relax" at 58 s. 10 chapters (avg 4.5 min), Intro 0:00 to 1:05. One sponsor (Storyblocks) at 25:25 (56 %), the pitch is "how I make these videos". Ends on a moral-neutral summary then "you can click here to watch that story next (KFC)".
4. China AI bubble (How Money Works, 26.9 min, 2.80M, 3.3x, 203 wpm). Thumbnail: one word "yet..." underlined, three line-chart curves on graph paper ending in flags (US, China, South Korea); no face. First sentence is a long sentence in the narrator's first person ("I am going to go out on a limb"); the central question "why hasn't it popped yet?" at 23 s. No chapters. Sponsor Incogni at 14:05 (52 %), starts with a pivot sentence ("they don't need your permission to do it. That's why this video is sponsored by"). Ends: "go and watch this video next to find out how short-term thinking won. And don't forget to like and subscribe".
5. Nvidia scandal (ColdFusion, 26.4 min, 2.94M, 2.9x, 175 wpm). Thumbnail: "It's getting worse." (3 words, white italic) on a close-up of Jensen Huang, channel logo top left. Face yes. Sentence 1 is a number ("Almost half a trillion dollars"), then stakes (90 % of AI chips, your index fund), then "If you remember my episode about Nvidia" (back-link). 9 chapters (avg about 2.9 min), first "The scandal erupts" at 0:00, 2 min 37 s. No spoken sponsor found. Ends on a viewer question ("would you kick Jensen out? Let us know in the comments"), a joke, sign-off "This is new thinking".
6. IKEA (Magnates Media, 31.0 min, 2.40M, 2.9x, 186 wpm). Thumbnail: "THE IKEA EFFECT" (3 words, white caps, yellow IKEA label) on a blue grid, open cardboard box with "?" full of banknotes with blood. Hook is the first clause ("powerful psychological trap"), then uplifting vs dark pairs (Nazi ties, tax, forced labour, charity). 10 chapters (avg 3.1 min), Prologue 0:00 to 1:09. Two sponsors: Storyblocks at 17:58 (58 %) labelled "How I Make Videos For Magnates Media", ShipStation at 25:30 (82 %) labelled "Save Money On Every Delivery". Ends with 2 anecdotes then "if you want the story of another Scandinavian company ... Lego, click the thumbnail".
7. Buffets (Modern MBA, 38.5 min, 856k, 2.7x, 184 wpm). Thumbnail: "THE ECONOMICS OF BUFFETS" in retro menu lettering, three first-person hands with plates, "All You Can Eat $5.99" sign; no face; logo top left. No chapters. Slowest hook of the set: 4 min of golden-age history, then at ~255 s the thesis ("work out what actually happened to the American buffet and why the version everybody loved is the one that could never survive") from financials and bankruptcy filings. Sponsor read (NetSuite, about 19:10 to 21:00, 50 to 54 %) with description opening on the sponsor's guide. Ends elegiac, no CTA, no next-video line ("That deal is gone").
8. Car market (How Money Works, 22.9 min, 2.30M, 2.7x, 188 wpm). Thumbnail: "WELL...WE TRIED..." (3 words) over the Ford CEO and a blurred Ford logo; face yes. Cold open: a list of losses (Honda first loss in about 70 years, Porsche -99 %, Stellantis), then "I know you don't want to hear me say tariff disruption..." (audience-aware aside), a news-clip montage, then the "why". No chapters. Sponsor Monarch at 8:35 (37 %), lead-in "to find out why the car market is eating itself". Ends "it sounds bad, but it gets worse... go and watch this video next ... like and subscribe".

## PATTERNS (testable rules, with evidence counts)

Denominator is 8 long videos unless stated. All evidence is from text, metadata and thumbnails; nothing about picture.

### Hook types seen (named)
- H1 "Stat or superlative drop": first sentence is a size, number or superlative. Seen in 5 of 8: Rockefeller ("There was a time when anyone would tremble upon hearing the name John D Rockefeller", then "world's first billionaire"), McDonald's ("the largest restaurant chain in the world with over 40,000 restaurants"), Nvidia ("Almost half a trillion dollars."), Marijuana ("a few sectors that have collapsed as dramatically as cannabis"), Car market (list of record losses within 25 s).
- H2 "Trap / dark side promise": a stated hidden or darker side in the first 40 s. Magnates Media 3 of 3: IKEA ("a powerful psychological trap meticulously designed to make them overspend"), McDonald's ("secretly dominates an entirely different industry"; "betrayal fraud and countless scandals"), Rockefeller ("inspiring and chilling").
- H3 "Bubble question": a spoken question that matches the title. China AI bubble, "why hasn't it popped yet?" at 23 s. 1 of 8 (ColdFusion and How Money Works Shorts use statements, not questions).
- H4 "Nostalgia setup": long lead before the thesis. Buffets, thesis at ~255 s, ratio 2.7x (joint lowest with Car market, which also delays its explicit "why"). Both late-thesis films sit at the bottom of the table, but n=2, no proof.
- Not seen: greeting, "in this video", channel intro, "have you ever wondered" in the first 60 s: 0 of 8. Subscribe ask in the first 60 s: 0 of 8.
- Magnates Media hook template (3 of 3): scale fact, "but also a darker side", list of 3 to 4 scandals, "so sit back and relax" / "this is" at 58 to 59 s, then the story from year 1.

### How fast the promise lands
- Subject or stake in the first 40 s: 8 of 8 in sentence 1 or 2, or by 0 to 34 s (Buffets states the subject in sentence 1 but the thesis at 255 s).
- Central question or thesis stated explicitly within 40 s: 5 of 8 (Marijuana 15, China 23, McDonald's 34, IKEA 5, Nvidia 0). Within 60 s: 6 of 8 (add Rockefeller 56). Late: Buffets ~255 s, Car market ~517 s (explicit "why" in the sponsor lead-in); both 2.7x.
- Sponsor/CTA inside the first 60 s: 0 of 8; earliest sponsor read Marijuana at ~2:30 (5 % in), all others at 37 to 92 %.

### Narration pace (words per video minute, includes sponsors and pauses)
- First 5 min: 168, 169, 179, 185, 191, 191, 200, 200. Overall: 171, 175, 184, 186, 188, 196, 203, 204. Range 168 to 204, median ~190. By channel: Magnates Media 186 to 204, How Money Works 188 to 203, Modern MBA 171 to 184, ColdFusion 175. Compare history channels in `fallen-crowns/bible/benchmarks.md`: 95 to 155.
- Pace flat across the video (first-5-min within 8 wpm of overall in 7 of 8; McDonald's 191 vs 204).
- Outlier ratio vs pace: no pattern (200 wpm = 9.5x and 3.3x, 168 = 2.9x, 169 = 5.8x). Sample too small for a cause.
- Shorts: 171 to 236 wpm (median 183). Words per Short 91 to 184 (median 168); 10 of 12 are 150 to 185 words.

### Structure: chapters, length, count
- Chapter lists on 5 of 8 (Rockefeller 12, Marijuana 14, McDonald's 10, IKEA 10, Nvidia 9); none on China AI bubble, Buffets, Car market (all How Money Works / Modern MBA).
- Average chapter length where listed: 4.1, 3.9, 4.5, 3.1 and about 2.9 min; range 0.5 to 8 min. So longer chapters than the history set (2.1 to 2.4 min).
- Magnates Media (3 of 3): Prologue/Intro 0:00 to 1:04, 1:05, 1:09; then numbered "Chapter N: The [ADJECTIVE] Mr X" titles, 9 to 10 story chapters; sponsor or promo segments are listed as chapters (2 of 12 entries in Rockefeller, 2 of 10 in IKEA). 3 of 3 end on a "watch this next" pointer.
- Video length: the 5 videos at 22.9 to 38.5 min hold ratios 2.7 to 3.3x; the 3 videos over 45 min (45.3, 49.5, 53.9) hold 9.5x, 5.8x, 3.5x, the 3 highest. This contradicts a "shorter is better" rule; the age bias (two of the three are 2023) weakens it. 35 to 40 min Buffets (38.5) = 2.7x. No video in the 33 to 37 min band to compare.

### Retention devices (from transcripts)
- Sponsor read framed as a chapter break or "before we get to the next chapter" (Magnates Media 3 of 3; Rockefeller 2 times, IKEA 2 times). First sponsor read at 50 to 62 % of the video in 5 of 7 films with a read (Rockefeller 62, McDonald's 56, IKEA 58, China 52, Buffets ~50); earlier at 5 % (Marijuana) and 37 % (Car market). Nvidia: none found.
- Spoken re-hook phrases counted in transcripts: "worse" in 6 of 8 ("it sounds bad, but it gets worse", "this is just what has been happening recently"); "but before we get to" in 2 of 3 Magnates Media; "later" forward references 3 of 8. These are rare (1 to 5 per video); no countdowns found.
- Back-links to the channel's other videos in the narration: ColdFusion ("If you remember my episode about Nvidia"), How Money Works ("since I last covered the AI industry", "the last time we covered the car market"): 3 of 8 (all established personal-voice channels).
- Audience-aware asides ("I know you guys don't want to hear me say tariff disruption"): 2 of 8, both How Money Works. A presenter voice, not copyable by neutral AI narration without scripting.
- Case study device: Marijuana names 4 operators (Noel, Bobby, Nick, Jay) and returns to them; Buffets uses named chains and bankruptcy filings. 2 of 2 Modern MBA videos build the film on numbers from filings or financials ("15 charts" in description).
- Description carries sponsor link first (5 of 8 descriptions start with a sponsor/self-promo line).

### Title formulas (literal titles)
- F1 "The [CAPS ADJECTIVE] Truth About [Brand]": "The CRAZY Truth About McDonald's" (3.5x), "The INSANE Truth About IKEA" (2.9x). 2 of 8, both Magnates Media; both thumbnail-matched with strong colour.
- F2 "Why [thing] [surprising past/present]": "Why Buffets Suddenly Disappeared" (2.7x); "Why China's AI Bubble Popped... And Ours Hasn't..." (3.3x). 2 of 8.
- F3 "Name: Superlative": "Rockefeller: The World's First Billionaire" (9.5x). 1 of 8.
- F4 "The [Decline word] Business of [Topic]": "The Crumbling Business of Marijuana" (5.8x). 1 of 8.
- F5 Scandal + escalation: "The NVIDIA Scandal Goes Deeper than You Think" (2.9x). 1 of 8.
- F6 Colloquial question: "WTF Is Happening To The Car Market?" (2.7x). 1 of 8. Question mark: 1 of 8 long titles; 1 of 12 Shorts titles ("How Did Trump DEAL with China?"), while 6 of 12 Shorts titles start with "How" or "Why" (all How Money Works).
- Numbers or years in titles: 0 of 8. Named brand, person or country in the title: 5 of 8 (Rockefeller, McDonald's, China, NVIDIA, IKEA); generic topic 3 of 8 (Marijuana, Buffets, Car market). Trailing "..." : 1 of 8.
- Contradiction of the usual belief that question titles dominate: 7 of 8 are statements; the highest ratios are a name+superlative and a topic+decline word.
- Titles use an emotional intensifier in caps in 3 of 8 (CRAZY, INSANE, WTF).

### Thumbnail formulas
- Words on thumbnail: 2, 4, 0, 1, 3, 3, 4, 3 (Rockefeller, Marijuana, McDonald's, China bubble, Nvidia, IKEA, Buffets, Car market). 7 of 8 have text, all 4 words or fewer; 5 of 8 have 3 or 4.
- Thumbnail words repeat the title: 0 of 7. The thumbnail adds a tone or claim: "DARK TRUTH", "It's getting worse.", "yet...", "WELL...WE TRIED...", "THE IKEA EFFECT" (7 of 7).
- Face: Rockefeller (B&W portrait), McDonald's (clown), Nvidia (Huang close-up), Car market (Ford CEO half-body) = 4 of 8. No face: Marijuana, China bubble, IKEA, Buffets = 4 of 8. Faces are real or AI-styled public figures; none is the channel's presenter. Ratios: faces 9.5, 3.5, 2.9, 2.7; no faces 5.8, 3.3, 2.9, 2.7. No difference visible.
- Subject: product/food photograph or objects with first-person hands (Marijuana, Buffets) 2 of 8; chart on paper with flags 1; money piles 2 (Rockefeller, IKEA, both with blood splatter); portrait 4.
- Colours: saturated red/green/yellow on dark (Magnates Media 3 of 3: red sunburst, neon clown, blue grid + yellow label); green/red retro type on photos (Modern MBA 2 of 2); white caps on navy or brown portraits (ColdFusion, Car market); paper-grid graph (China bubble).
- Channel logo on thumbnail: ColdFusion, Modern MBA x2 (3 of 8).

### Endings (last 60 s, 8 of 8 read)
- Pointer to a specific next video, spoken: Rockefeller (Carnegie), McDonald's (KFC), IKEA (Lego), China bubble, Car market ("go and watch this video next"): 5 of 8.
- Like/subscribe ask: 2 of 8 (both How Money Works). Comment question to the viewer: 1 of 8 (ColdFusion). Sign-off phrase ("cheers", "This is new thinking"): 4 of 8.
- Pure closing thesis with no ask: Marijuana, Buffets (2 of 8, both Modern MBA).
- Summary of the central claim or moral in the final minute: 5 of 8 (Rockefeller "two sides", McDonald's "closely tied with the story of McDonald's", Marijuana, Buffets "four inputs got more expensive", Car market "perfect storm").
- Sponsor in the last minute: 0 of 8.

### Shorts (12, with transcripts)
- Length: 32 to 60 s; 8 of 12 are 50 to 60 s; 4 under 50 s (46, 42, 38, 32). Pool top is dominated by 50 to 60 s.
- First sentence form: claim-as-statement, complete sentence with the subject and a number or consequence: 8 of 8 How Money Works Shorts ("Walmart truck drivers are now making the same as entry-level investment bankers at Goldman Sachs."; "Bill Gates has significantly more money invested in Apple than he does in Microsoft. WTF to that?"). Title and sentence 1 nearly identical in 8 of 8.
- Other forms: parable ("a man walks into a shop..."), second-person scene ("So, you're Richard Branson in the 1980s..."), reaction ("remember all the stuff Donald Trump said about China China China..."), borrowed clip (MrBeast). 4 of 12.
- Questions as first sentence: 0 of 12. Greeting or channel name: 0 of 12. "Subscribe"/"follow" in transcript: 0 of 12.
- Words: 91 to 184, median 168; wpm 171 to 236, median 183. How Money Works 8 Shorts: 128 to 184 words, 171 to 202 wpm.
- Ending types: payoff or twist 6 of 12 (Amex tax-free, gun-buyback quote, Walmart automation, farmers paid twice, Gates $22B vs $30B, Virgin born); punchline 2 (milk bottles, "prank bro"); dry kicker 1 (Economics Explained); anecdote kicker 1 (Ballmer funeral for the iPhone); consequence caveat 1 (Seminole, captions cut mid-sentence); plain statement 1 (MrBeast clip). Loop (last line returns to first line): 1 of 12 weak (Amex: "tax-free" echoes the first sentence). CTA or question: 0 of 12.
- Ratios 4x to 59x vs channel median; the 3 highest are MrBeast clip (59x), Amex "infinite money machine" (37x), gun-buyback hack (31x). Money-trick and "man did a weird legal thing" stories: 4 of 12.
- Title forms: "How This Man Used X to Make $Y" 2 of 12; "Why [surprising pair]" 2 of 12; question 1 of 12 ("How Did Trump DEAL with China?"); 1 short-form tactic ("Funny Pricing Tactic"); "Crazy X Story" 1.

## What a 35-40 min AI-narrated infographic documentary can and cannot copy

CAN copy (all visible in the data)
- Sentence 1 is a size, number or superlative about the subject; stake named in 5 s to 40 s; thesis question within 40 s (5 of 8).
- "Darker side" promise in the cold open and a "so let me take you back to year X" turn at 55 to 60 s (Magnates Media 3 of 3).
- No greeting, no channel intro, no sponsor in the first 60 s (8 of 8).
- Chapter list of 9 to 14 entries, 3 to 4.5 min average, chapter 1 at 0:00, each with a short title; numbered chapters with an adjective for story films (Magnates Media template).
- Thumbnail of 3 to 4 words that adds a tone the title does not state, or no text; one clear object, saturated colour; neither face nor no face is clearly better (4 of 8 each).
- Title: brand or name plus a hook word (Truth, Why, Crumbling, Scandal); no question mark (7 of 8), no year or number (0 of 8).
- Ending: a one-line moral or thesis, then a spoken pointer to a specific next video (5 of 8). No sponsor in the last minute.
- Pace of 170 to 200 wpm if the voice stays clear; flat across the whole video. This is faster than the 135 to 150 wpm target set for history; the AI voice must be tested at 170+ before adopting.
- Shorts: one declarative claim sentence, title nearly the same as sentence 1, 150 to 185 words in 50 to 60 s, payoff or punchline ending, no CTA.

CANNOT copy, or only with effort
- Presenter personality: How Money Works (2 of 8 long videos plus 8 of 12 Shorts: "WTF" register, asides to the audience, back-links) and ColdFusion ("my episode about Nvidia", "my name is Da Gogo") rely on a recurring voice; AI narration must carry rhythm in the script.
- Existing audiences: ratios are against medians of 312k to 1.0M views and 860k to 5.3M subscribers; a new channel will not see these absolute views.
- Sponsor integration as a chapter (sold for cash on Magnates Media in 5 reads across 3 videos): skip until sponsor demand exists; description-first sponsor links in 5 of 8.
- Real footage, news clips, stock footage in first-person hands (thumbnails of Marijuana and Buffets, car-market news montage): the isometric renderer cannot use them; its job is the chart or diagram as thumbnail subject (China bubble used a paper-grid chart with flags; 1 of 8).
- Named operator interviews (Marijuana's four owners): not available to an AI film built from public sources.
- Blood-splattered money, clown faces and caps adjectives (Magnates Media 3 of 3) clash with a no-hype brand; copy structure, not styling.
- Long 45 to 54 min runs hold the 3 highest ratios here, but a 35 to 40 min brief cannot test them and two are 2023 uploads.

## Gaps to close next
1. Picture: first-minute visuals, cuts per minute and chart styles need a few minutes of low-res clips (not allowed this session; run on a quiet machine).
2. Mid-video retention: no audience-retention data; "worse"/"but before" counts only. Test by reading full transcripts for 3 videos.
3. Modern MBA and Economics Explained Shorts missing; Shorts pool for How Money Works is 2022 only, so recent Shorts behaviour is untested. A fresh pool sorted by views would need a different listing method (tab sort was ignored by yt-dlp).
4. Videos in the 33 to 37 min band with a 2x or higher ratio from channels without a presenter (e.g. Asianometry, Company Man) not sampled.
5. Sponsor effect on retention unknown; only time positions measured.
