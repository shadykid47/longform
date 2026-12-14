# Titles and thumbnails

Nobody watches a film they did not click. Title and thumbnail are decided at the direction gate, before the film is made, because a film without a clickable idea should be re-angled, not rendered.

## How they work together

The thumbnail is seen first, the title second. They say two halves of one idea and never repeat each other.

| Thumbnail says | Title says |
|---|---|
| The feeling, in a picture and 2 to 4 words | The question, in words |
| "WELL...WE TRIED..." over a half-length portrait (car-market film, 2.7x) | WTF Is Happening To The Car Market? |
| "yet..." under three chart lines ending in flags (China AI bubble, 3.3x) | Why China's AI Bubble Popped... And Ours Hasn't... |

In the benchmark study the thumbnail words repeat the title in 0 of 7 films that have text; they add a tone or a claim in 7 of 7.

## Titles

- **The claim goes in the title** (income plan section 6). A statement by default: 7 of 8 benchmark titles are statements. A question only when the film answers it with its claim in the first 20 seconds.
- 60 characters at most. The hook sits in the first 40: that is all a phone shows.
- Name the subject in words people search.
- A claim or a tension, never a label. "The Company: 1990 to 2010" is a label.
- No "The Rise and Fall of X" as the whole title. Every channel has that film. Say what is different about ours.
- True. The film answers exactly what the title asks.

**What the benchmark says about title form** (8 long films, `benchmarks.md`, literal titles):

| Formula | Literal titles | Ratio |
|---|---|---|
| F1 "The [CAPS ADJECTIVE] Truth About [Brand]" | The CRAZY Truth About McDonald's; The INSANE Truth About IKEA | 3.5x, 2.9x |
| F2 "Why [thing] [surprising past or present]" | Why Buffets Suddenly Disappeared; Why China's AI Bubble Popped... And Ours Hasn't... | 2.7x, 3.3x |
| F3 "Name: Superlative" | Rockefeller: The World's First Billionaire | 9.5x |
| F4 "The [Decline word] Business of [Topic]" | The Crumbling Business of Marijuana | 5.8x |
| F5 Scandal plus escalation | The NVIDIA Scandal Goes Deeper than You Think | 2.9x |
| F6 Colloquial question | WTF Is Happening To The Car Market? | 2.7x |

- 7 of 8 titles are statements. 1 of 8 has a question mark. The usual belief that question titles dominate is not supported here.
- 0 of 8 contain a number or a year. 5 of 8 name a brand, person or country; 3 of 8 name a topic only.
- 3 of 8 use a capitalised intensifier (CRAZY, INSANE, WTF). All three are presenter-voiced channels; this channel does not use them (calm brand).
- Lengths are 28 to 50 characters. The two highest ratios are a name plus a superlative and a topic plus a decline word. Ratios are biased by age and the sample is small: read them as rank.

Our one title so far fits F2: "Why AI Startups Lose Money on You (And the One That Stopped)" (60 characters, at the limit; the hook is in the first 40).

Formulas that fit any channel:

| Formula | Example |
|---|---|
| Why [thing] [surprising change] (F2) | Why Buffets Suddenly Disappeared |
| The [decline word] business of [topic] (F4) | The Crumbling Business of Marijuana |
| Name: superlative (F3) | Rockefeller: The World's First Billionaire |
| Scandal plus escalation (F5) | The NVIDIA Scandal Goes Deeper than You Think |
| The paradox | The Company That Won Every Market and Lost Everything |
| The scale | Where Your $20 AI Subscription Actually Goes |

The first four are literal benchmark titles. The last two are our own examples of the form. Figures in titles need their line in `factcheck.md` like any other claim. The benchmark has 0 of 8 titles with a number or a year, so a figure in the title needs a reason (our own "$20" title is the exception to test).

**Lead with F2 and F4** (a "Why" or a decline word, with the subject named in words people search) and keep **F3** for a person-led film. **F1 only without the caps adjective**: "The Truth About [Brand]" with no caps adjective, never "CRAZY", "INSANE" or "SHOCKING" (hype clashes with the calm brand and with the no-bait rule). **Question titles** go to Shorts and to one of the three test options: 1 of 12 benchmark Shorts titles has a question mark, and 6 of 12 start with "How" or "Why". **Shorts titles** nearly repeat sentence 1 of the Short (8 of 8 How Money Works Shorts do). "How This Man Used X to Make $Y" Shorts are the top of the Shorts pool (37x, 31x) but read as get-rich tricks; we use the form only for a documented, legal, public story and never as a how-to.

**OPEN DECISION 2e for Shubham (default written in): calm titles** (income plan D6), until you change it. Decline words are fine (Crumbling, Broke, Lost, Vanished, Collapse). Capitalised intensifiers are not: no CRAZY, INSANE, SHOCKING or WTF, no "The Truth About" with a capitals word, no word in capitals for emphasis. Acronyms and names stay as their owners write them (AI, IPO, NVIDIA). The other option is to allow the F1 form with its capitals adjective (3 of 8 benchmark titles, all from presenter-voiced channels): it pulls clicks, but it clashes with the calm brand and the finance guardrails.

**Our own pattern.** Build one repeating title form of our own over the first films, and write each film's form into `ops/variety-log.md`; no two films in a row use the same formula. Never copy another channel's signature form, such as "The (Overdue) Collapse of".

## Thumbnails

- **One subject:** one object or picture that carries the idea.
- **One sign of the story:** a crack, a drop, a fire, a gap. The thing that says what happened.
- **2 to 4 words**, in the channel's face, large enough to read at the size of a postage stamp. Words add what the picture cannot: a number, a time span, a verdict.
- **Three elements at most:** subject, sign, words.
- **Contrast.** It must not disappear in a feed of bright thumbnails. Test on white and on dark (the dashboard shows both).
- **Never:** bodies, blood, red arrows and circles, shocked faces, more than four words, small detail.
- Made with Antigravity (`tools/agy_image.py`) in the channel's image style, text set in the channel face.

**The look.** Dossier paper ground (`#f0e6cf`) with a navy halftone treatment, one subject (a licensed photo printed as navy halftone, or an iso object or exhibit), yellow for the hero figure, red only for a loss, the headline in Oswald Bold and the big figure in Manrope ExtraBold (halftone fill, offset shadow). No cobalt. Built with `dossier/thumbnail.py` (`--big` for the figure, `--line` for up to 3 words) and set `thumbnail_custom: true`. A small channel chip is allowed (3 of 8 benchmark thumbnails carry a logo).

**Faces.** Allowed only as a licensed real photo of a public figure in their public role (4 of 8 benchmark thumbnails have a face, 4 of 8 do not, and the ratios show no difference: faces 9.5, 3.5, 2.9, 2.7; no faces 5.8, 3.3, 2.9, 2.7). Never an AI likeness, never a private person linked to an allegation, never a shocked face. When no face is licensed, the subject is a chart or object: the China AI bubble thumbnail (a paper-grid chart with flags, 3.3x) is the model for an iso renderer.

**Words.** 7 of 8 benchmark thumbnails have text, all 4 words or fewer, 5 of 8 have 3 or 4. The words add a tone or a verdict the title does not state ("DARK TRUTH", "It's getting worse.", "yet...", "THE IKEA EFFECT").

## Three options, then a test

The brief carries three title and thumbnail pairs from three different formulas. Shubham picks one at the direction gate. After upload, the other two thumbnails go into YouTube's Test and Compare (Studio, on the video's page). The winner and its share are written into the video's retro and into learnings.md.

## The rest of the package

| Item | Rule |
|---|---|
| Description, first two lines | The claim and the promise, in plain words. This is what search shows. (5 of 8 benchmark descriptions open with a sponsor or self-promo link; we have none, so the claim comes first.) |
| Chapters | One per chapter card, named by cause, with time stamps. Chapter 1 at 0:00. 5 of 8 benchmark films have a list of 9 to 14. |
| Disclosure | "Narration and some visuals are AI-generated. Every claim is checked by a person." Add what applies to people shown. Synthetic-media switch on. Photo credits (CC BY, CC BY-SA) from `photo-credits.md`. |
| Sources | The main sources from the claims ledger (`factcheck.md`), named, in the description and on the sources card at the end of the film (direction.md). This is also originality evidence. |
| Pinned comment | One question to the viewer about the film's dispute or number. Never a price call or an invitation to trade. |
| Links | Never a broker, trading app, mutual fund or crypto product, and no finance sponsor (SEBI guardrail, channel.md). No affiliate links on this channel for now (income plan D3: AI-tool links are looked at again at 1,000 subscribers). |
| End screen | One video: the next film in the series. When it does not exist yet, the best-performing film. |
| Playlist | Every film belongs to a series playlist, in story order. |
| Mid-rolls | Placed by hand at chapter cards (long-story.md). |
