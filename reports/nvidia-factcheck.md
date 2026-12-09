# NVIDIA fact-check: channels/mark2market/scripts/jensen-huang-nvidia.md (upload Thu 10 Dec 2026)

Checked: Tue 8 Dec 2026. **Applied 8 Dec on Shubham's instruction ("do everything"); see section 0.** Section 4 is the text as proposed. The script has five small trims on top of it, listed in section 0.

## 0. Applied changes (8 Dec)

Backup of the pre-edit script: /private/tmp/claude-501/s/352472370542/scratchpad/jensen-huang-nvidia.orig.md (scratch, temporary).

`channels/mark2market/scripts/jensen-huang-nvidia.md`:
- Act 6 and Ending replaced with section 4. Trimmed to stay under 40 min: dropped the "leaks in a supply chain" line, the Lutnick Dec 17 line, the "accounting language" line in the Ending, and the "slow-growing companies" comparison.
- Huang stake line: now states only our arithmetic (811.5M shares from the Sept filing × $129.10 ≈ $105B). The unsourced $172B figure is removed from Act 6. **It is still in Act 4 (line ~238), unverified.**
- Cold open: "Nine days earlier ... had resigned" KEPT. The 8-K (nvda-20261111.htm) says the board accepted the resignation on Nov 11; the announcement was Nov 12. "More than a trillion" changed to "close to a trillion".
- Act 5 resignation: "On November 11th, NVIDIA's board accepted ... The company announced it the next morning." Title "12 Days" (Nov 11 → Nov 23) confirmed.
- Act 4 stake: "by September 2026 his stake was worth roughly $172B" changed to "in September 2026 Forbes put his fortune at close to two hundred billion dollars". Forbes real-time: $199B on Sept 7 and ~$192.5B on Sept 19. The $172B figure matches an Oct 22 valuation (Dave Manuel tracker).
- Act 5 $1.16T line: replaced with Euronews's ~$900B (prior Friday close to the intraday low on announcement day). Chart source changed to "market data; Euronews".
- Act 5 Megaspeed: dropped the "$2B used remotely" figure and the "debunked" quote (neither verified). Now uses the NYT ≥$4.8B affiliate purchases and NVIDIA's verified compliance statement (no Chinese shareholders).
- Header: 5743 words, 39.6 min at 145 wpm (was 5273 words).

Other files:
- `channels/mark2market/scripts/nvidia-cold-open.md`: same two cold-open fixes.
- `docs/week-plan.md`: thumbnail text changed to "-$900 BILLION", with the reason noted.

**Not done (needs Shubham or Wednesday):**
1. **Pipeline outputs are stale.** `channels/mark2market/videos/nvidia-doc/script/ch01, ch07, ch08, ch09` and their audio/alignment still hold the old text. Re-import and re-run TTS + align for those chapters after the Wed 9 Dec close. Doing it now would mean doing it twice.
2. **Wed 9 Dec night:** fill the `[UPDATE SLOT]` (10-Q filed? auditor?). Replace $129.10 and every derived number (cap, 11.9×, 16.8×, 25.2×, $866B, ~$500B two-day drop, $105B stake).
3. DONE: 8-K confirms Nov 11 acceptance (https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000082/nvda-20261111.htm). Nov 23 close $165.05 (+31.48%) and the ~$952B gain match multiple outlets (ABC7: "closes up more than 31%"; heygotrade; lapaasvoice "record 952 billion"). Still secondary; no exchange file pulled.
4. **Already published (checked):** the pilot teaser `channels/mark2market/videos/pilot-nvidia-cold-open/final.mp4` captions say "wipes out more than a trillion dollars" (00:01:36). That overstates the sourced ~$900B around the resignation; ~$1.8T counts only from the Oct peak. It can't be fixed in published posts. Consider a pinned comment or leave it. if the live "12 Days" Short or the teaser says "more than a trillion" or "$1.16T", it can't be fixed from here. Review it.
5. DONE: CES quote verified ("Don't get fired. And then, two: Don't get bored", Yahoo Finance; Quartz). Act 4 stake fixed. House chair "Yes" quote removed. Supermicro co-defendant status not used.

## 1. Read this first

1. **Thumbnail "-$1.16 TRILLION" has no source.** No outlet found reports a $1.16T loss. Al Jazeera, which the script's chart cites, does not contain it. Reported figures are: ~$600B intraday on resignation day (City AM, Bloomberg); >$855B from prior Friday close (TechCrunch); ~$900B from prior Friday close to Thursday's intraday low (Euronews); ~$1.8T from the 6 Oct record close (Euronews). Decide on packaging before upload (options in section 5).
2. **Wrong attribution: SEC probe.** Script (line 370) says the *Financial Times* reported the SEC probe. It was **Reuters** (20 Nov, citing two people briefed). The FT reported a separate item: NVIDIA's change to geographic revenue reporting while Singapore sales neared half of revenue.
3. **Big new fact the script lacks: NVIDIA's own Dec 4 filing (NT 10-Q).** On 3 Dec NVIDIA found material weaknesses in internal control. The filing says senior management "failed to set an appropriate tone at the top" and senior management "failed to report their relationships as required". It says prior financial statements are not misstated. The 10-Q is due within the 5-day extension (about Wed 9 Dec). **That lands the day before upload.** Act 6 needs an update slot filled Wed night.
4. **Stock gave back most of the reinstatement rally.** Closes: Dec 3 $150.57; Dec 4 $138.81 (−7.8%); Dec 7 ≈ $129.10 (−7.0%; one source only). That is within ~3% of the 20 Nov low. Act 6 maths redone at $129.10.
5. **Resignation date conflict (Nov 11 vs Nov 12).** Al Jazeera: announced Thursday 12 Nov; board met Wednesday night 11 Nov. Script says the board accepted it on 11 Nov and also says "Eleven days out" (Nov 12 → Nov 23 = 11 days; Nov 11 → 23 = 12). The title's "12 Days" depends on this. Check the resignation 8-K date on EDGAR and align the cold open (line 29), Act 5 (line 292) and line 321.

## 2. What happened Dec 3–8, 2026

**Board investigation**
- Opened 8 Nov by a committee of independent directors with outside counsel. Bloomberg Law reports the counsel is Wachtell partner Joon Kim.
- Scope, per the NT 10-Q and Bloomberg (4 Dec), now covers four things: whether Huang's relationship with a former Megaspeed executive broke US law or NVIDIA policy; Huang's relationships with NVIDIA employees; conduct by Ajay K. (Jay) Puri, former EVP Worldwide Field Operations (Fortune links this to a relationship with a Supermicro executive; Supermicro disputes parts of the characterization); and possible export-control violations. Washington Post adds that shipments in Taiwan are being probed.
- The 23 Nov reinstatement release says the investigation "will proceed to conclusion". No finding yet.

**Congress**
- **Dec 1:** Huang sat for a closed-door transcribed interview with House committees (China Select, Foreign Affairs). The 253-page transcript was released ~4 Dec. NPR counted 138 "I do not recall" answers. CNBC reports he could not recall key Megaspeed details.
- **Dec 2:** General Counsel Tim Teter was interviewed (transcript not released). Chair Moolenaar said Teter's testimony "had many of the same deficiencies" as Huang's. The HFAC takeaways say Teter had "personal feelings" about the reinstatement, citing information he believes Huang withheld from him. **I found no source for the script's "Yes, the GC contradicted Huang" quote (line 362).** Proposed text drops it.
- **Dec 3, Senate Banking (public):** Huang said: "Regretfully, I do believe that computers are being smuggled with our chips in it" (NPR). He also said "I do not believe Megaspeed diverted chips to China". NVIDIA put Megaspeed on a no-ship list after Megaspeed would not let it inspect boxed servers (Bloomberg, Fortune). He agreed to give a full accounting of chips and revenue shipped to Singapore, Thailand and Southeast Asia. Senators of both parties were openly skeptical (ABC, CBS). He denied spending $1M to attend a Mar-a-Lago dinner and defended NVIDIA's $25M ballroom donation (Yahoo).
- **Next dates:** Dec 10 deadline for senators' written questions to Huang, who then has 30 days to answer. Fortune reports a Dec 10 deadline for confirming a company-wide directive to assemble the requested data. Commerce Secretary Lutnick is due before Senate Banking on **Dec 17**, with a subpoena authorized if he skips. Chair Tim Scott said the committee will look into subpoenaing NVIDIA's board.

**SEC / DOJ**
- SEC: Reuters (20 Nov), citing sources, says enforcement staff are examining potential accounting issues; start date and focus are unknown. No new SEC news found for Dec 3–8. The NT 10-Q is a company filing, not an SEC action.
- DOJ: ABC reports Todd Blanche said the Justice Department has "absolutely" no evidence that Huang or NVIDIA committed a crime. Bloomberg Law (Nov) says the SEC and DOJ are investigating. These two reports are in tension; attribute both.

**Megaspeed**
- Reuters (internal documents): ~$13.3B of export-controlled NVIDIA hardware contracts logged; 110 approvals across 2024–25; large entries tied to Apex, Alibaba's Singapore unit.
- Washington blacklisted Megaspeed and Apex on 23 Nov (same day as the reinstatement). The script doesn't mention this.
- Megaspeed denies wrongdoing. Singapore police are investigating. One secondary report (aiweekly) says NVIDIA shipped $800M after its internal block list; **unverified, not used**.

**Supermicro case (US v. Liaw et al.)**
- Charged March 2026 (SDNY): ~$2.5B of servers with H200/B200 GPUs allegedly routed to China via a Southeast Asian pass-through. Liaw pleaded not guilty. Supermicro is not charged and says it cooperated. The indictment does not accuse NVIDIA.
- Unconfirmed (one tracker citing Fortune): trial moved to March 2027; Sun pleaded guilty in October; Chang a fugitive. **Don't use without a primary source.**

**Litigation**
- A securities class action and a derivative suit were filed in N.D. Cal. (Nov). A suit reported 7 Dec (Quartz) claims the board should not have reinstated Huang before its probe ended, and alleges at least half the directors lack independence. These are claims only.

**Stock (NVDA closes)**
| Date | Close | Note |
|---|---|---|
| 6 Oct | $239.24 | record close (Euronews) |
| 20 Nov | $125.53 | −14.01%, prior $145.98 (financialcontent); lowest close since May 2025 (Dow Jones) |
| 23 Nov | $165.05 | reinstatement; **not confirmed from a primary price history** |
| 27 Nov | $150.49 | |
| 3 Dec | $150.57 | |
| 4 Dec | $138.81 | −7.81%; NT 10-Q filed after the close |
| 7 Dec | ≈ $129.10 | −7.0%; **one source**; intraday prints $129.88–$130.86 |
| 8 Dec | — | market open at time of check |

Citi (Atif Malik) cut its target from $240 to $190.

## 3. Number check (the 15 that matter most + extras)

| # | Script claim (line) | Status | Source / note |
|---|---|---|---|
| 1 | Nov 20 close $125.53, −14%, 52-week low (14, 19) | **Verified** | financialcontent: −14.01%. Intraday low $124.50; lowest close since May 2025 |
| 2 | Peak "more than $5.8T", Oct 2026 (19, 208) | **Mostly** | Record close $239.24 (6 Oct) × 24.1B shares = $5.77T. Clears $5.8T only intraday (52-week high $243.37 ≈ $5.87T). Say "about $5.8T" |
| 3 | Q3 FY27 revenue $115.8B, +103% (23, 214) | **Verified** | NVIDIA release |
| 4 | Data Center $107.6B, 93% (216) | **Verified** | Release; 92.9% |
| 5 | Net income $65.3B → 56¢ per $1 (228) | **Verified** | GAAP $65.3B; 56.4% |
| 6 | Gross margin 74.8% (222) | **Verified** | GAAP 74.8% (non-GAAP 74.9%) |
| 7 | Q4 guide $130B, extra week, no China DC compute (218) | **Verified** | ±3%. Note: Q3 included $2.4B of Hopper shipped to China |
| 8 | Hyperscale $60.1B / others $47.5B (243–245) | **Verified / arithmetic** | $47.5B in release; $60.1B = 107.6 − 47.5 |
| 9 | Nov 23 close $165.05, +31.5% (317) | **Unconfirmed** | Consistent with $125.53 base; one secondary says "31%". Check Nasdaq history |
| 10 | +$952B in one session (29–31, 317) | **Arithmetic OK** | (165.05 − 125.53) × 24.1B = $952B. Only a social post found ("$950B") |
| 11 | −$1.16T after resignation (300; thumbnail) | **NOT FOUND** | See section 1.1. Al Jazeera has no such figure |
| 12 | Huang 3.58%, ~870M shares (337) | **Verified (secondary)** | 2026 proxy: 870,604,104 shares at 23 Mar 2026, includes foundation shares with no pecuniary interest. Sept Form 4 (reported): 811.5M direct/trusts. A 22 Nov Form 3 lists 69.75M direct plus trusts; not reconciled |
| 13 | Dec 1 close $156.67; ~$3.8T (337) | **Unverified + stale** | Replaced with Dec 7 maths |
| 14 | Megaspeed >$4.8B bought; ~$2B used remotely by China (279) | **Partly** | NYT: ≥$4.8B (via Malaysian affiliate). Most outlets frame $2B as a purchase commitment; one (Tom's Hardware) frames it as an allegation of helping China get $2B. Reuters now reports $13.3B in contracts |
| 15 | Supermicro: $2.5B, March 2026, not guilty, NVIDIA not accused (275) | **Verified** | CNN 19 Mar 2026; Yahoo |
| 16 | DeepSeek day: −17%, $589B, 27 Jan 2025 (259) | **Consistent** | Widely reported Jan 2025 figures; not re-searched |
| 17 | Huang stake $172B (Sep) → $123B (early Dec) (238, 370) | **Unverified** | $172B implies ~$212/share on 811.5M shares. At $129.10: 811.5M → $104.8B; 870.6M → $112.4B |
| 18 | House interview "around twelve hours" (362) | **Unverified** | Not found |
| 19 | Board said Trump input; Trump to CNBC "directly and indirectly" (311–315) | **Verified** | 8-K release text; Euronews/Fortune |

Other unverified lines (not in rewrite scope; check or soften): CES 2026 "not get fired, not get bored" (372); "relationship began second half 2024, ended early 2026" (366); "Some called him naive" (366). Fortune (3 Dec) reports Huang continued the relationship after the Megaspeed blacklist, which may conflict with the "ended by early 2026" line.

## 4. Proposed replacement text (NOT yet applied)

Valuation inputs: shares ≈ 24.1B (Aug share count; cross-checks with the $952B day). Price $129.10 (Dec 7 close). **Re-run after Wed 9 Dec close.** Formulas: cap = 24.1B × price; P/E = cap ÷ $261.2B.

| Scenario | Annual profit | Multiple at $129.10 ($3.11T) |
|---|---|---|
| Base: run-rate, 56% margin | $261.2B | 11.9× |
| Margin squeeze: revenue flat ($463.2B), 40% margin | $185.3B | 16.8× |
| Downturn: revenue −⅓ ($308.8B), 40% margin | $123.5B | 25.2× |

Other maths: reinstatement gain given back = (165.05 − 129.10) × 24.1B = $866B (91% of $952B). $952B ÷ $3.11T = 31%. Dec 4 + Dec 7: $150.57 → $129.10 = −14.3% ≈ −$517B.

---

## [ACT 6 — WHAT ONE MAN IS WORTH] (29:03)

NARRATION: Let's do the uncomfortable maths, because this is the part most coverage skipped.

[VISUAL: chalkboard-style analysis graphic]

NARRATION: NVIDIA has roughly twenty-four point one billion shares outstanding. On Monday, December 7th, the stock closed at about a hundred and twenty-nine dollars and ten cents. Multiply the two and NVIDIA was worth roughly three point one trillion dollars.

[ON-SCREEN TEXT: "24.1B shares × $129.10 ≈ $3.1T (Dec 7 close)"]
[UPDATE SLOT: replace price and all derived numbers with the Wed Dec 9 close]

NARRATION: Now go back to the day Huang returned. The stock jumped from a hundred and twenty-five dollars and fifty-three cents to a hundred and sixty-five dollars and five cents, and NVIDIA added roughly nine hundred and fifty billion dollars in value. Measured against today's price, that one day's gain is about thirty percent of the entire company. That is what the market was willing to put on one person's return.

[CHART: stacked bar, "NVIDIA ≈ $3.1T (Dec 7)" with highlighted slice "≈ $950B added on reinstatement day", source: our arithmetic from share count and closing prices]

NARRATION: And here's what happened next. By December 7th, the stock had given back almost all of that jump. About eight hundred and sixty-five billion dollars of the reinstatement gain was gone, and NVIDIA was trading within three percent of its November low. Bringing back the founder bought two weeks of relief. It didn't settle the question.

[CHART: line, NVDA close — Nov 20 $125.53 → Nov 23 $165.05 → Dec 4 $138.81 → Dec 7 $129.10, source: market data]

NARRATION: Now the second calculation. Take that sixty-five point three billion dollars of quarterly profit and multiply by four: about two hundred and sixty-one billion a year at the current pace. Three point one trillion divided by two hundred and sixty-one billion is about twelve.

So investors are paying roughly twelve times NVIDIA's current earnings, for a company whose revenue just doubled. For comparison, plenty of slow-growing companies trade at higher multiples than that.

[ON-SCREEN TEXT: "≈ 11.9× run-rate earnings · revenue growth +103%"]

NARRATION: Let's stress-test it, the way a risk analyst would. Suppose AI spending cools and NVIDIA's profit margin falls from fifty-six cents on the dollar to forty, which would still be excellent for a hardware company. Keep revenue flat at the current pace. Annual profit drops from about two hundred and sixty-one billion to roughly a hundred and eighty-five billion. At today's price, that's about seventeen times earnings. Not cheap, but not crazy either.

Now the darker case. Suppose revenue falls by a third as customers digest what they've bought, and the margin drops to forty cents as well. Annual profit falls to about a hundred and twenty-four billion, and today's price becomes roughly twenty-five times earnings. That's exactly the scenario the circular-financing critics worry about: if customer spending is partly funded by NVIDIA, a slowdown could hit revenue and NVIDIA's own investments at the same time.

[CHART: scenario table — Base: 56% net margin, $261B profit, ~11.9×; Margin squeeze: 40%, ~$185B, ~16.8×; Downturn: revenue −33% + 40% margin, ~$124B, ~25×; at Dec 7 close $129.10; source: our arithmetic, illustrative only]

NARRATION: These scenarios are illustrations, not forecasts. But a price of about twelve times earnings, for a company growing this fast, tells you what the market believes. Either profits like these won't last, or the risks around NVIDIA are bigger than its income statement shows. That includes China, customer financing, the investigations, and now a new one: whether the company's own controls can be trusted. To be clear, that's not a prediction. It's what the price implies.

[RE-HOOK]
NARRATION: Because the questions didn't end when Huang got his job back. In the first week of December they got louder, and one of the loudest came from NVIDIA itself.

NARRATION: On December 1st, Huang sat for a closed-door interview with two House committees. When the transcript was released, NPR counted that he had answered "I do not recall" a hundred and thirty-eight times. The next day, the committees interviewed NVIDIA's general counsel, Tim Teter. The Republican chair of the House China committee, John Moolenaar, said Teter's testimony had many of the same deficiencies as Huang's. And according to the House Foreign Affairs Committee, Teter said he had personal feelings about Huang's reinstatement, citing information he believes Huang withheld from him.

[VISUAL: Capitol exterior, December (licensed b-roll)]

NARRATION: On December 3rd, Huang testified publicly before the Senate Banking Committee. For the first time, he acknowledged that NVIDIA's chips were being smuggled into China, something he had long denied. "Regretfully," he told senators, "I do believe that computers are being smuggled with our chips in it." He described leaks in a supply chain he called complicated and vast. On Megaspeed, he held his ground: "I do not believe Megaspeed diverted chips to China." He said NVIDIA put Megaspeed on a no-ship list after it refused to let NVIDIA inspect some servers that were still in their boxes. Megaspeed denies wrongdoing. Senators from both parties openly questioned his answers, and he agreed to give the committee a full accounting of the chips and revenue NVIDIA shipped to Singapore, Thailand and Southeast Asia.

[ON-SCREEN TEXT: "Dec 3 — Huang: chips are being smuggled into China (first public acknowledgment)"]

NARRATION: The next day, December 4th, came a document from NVIDIA itself. In a filing with the SEC, the company said it could not file its quarterly report on time. It said it had found material weaknesses in its internal controls over financial reporting, and the wording was blunt: senior management "failed to set an appropriate tone at the top," and failed to report their relationships as NVIDIA's own code of conduct requires. NVIDIA said these weaknesses did not cause any misstatement in its past financial results, and that it intends to file the report within the extension period.

[VISUAL: SEC filing page graphic, recreated text: "senior management failed to set an appropriate tone at the top"]

NARRATION: The filing also spelled out how wide the board's investigation now is. According to the filing, it covers whether Huang's relationship with a former Megaspeed executive broke US law or company policy, whether Huang broke company policy in relationships with NVIDIA employees, conduct by NVIDIA's former head of worldwide field operations, Jay Puri, and whether export-control rules were violated. Across December 4th and 7th, the stock fell about fourteen percent, roughly five hundred billion dollars of value.

[UPDATE SLOT — fill Wed 9 Dec night: was the 10-Q filed? Did the auditor sign off? One or two sentences, attributed to the filing.]

NARRATION: So where does it stand? None of these inquiries has reached a finding. The board says its investigation will run to conclusion. Reuters has reported, citing people briefed on the matter, that SEC enforcement staff are examining potential accounting issues at NVIDIA. Todd Blanche of the Justice Department told ABC News the department has "absolutely" no evidence that Huang or NVIDIA committed a crime. Shareholders have sued, including one lawsuit claiming the board should not have reinstated Huang before its own investigation finished. Those are claims, not findings. And Commerce Secretary Howard Lutnick is due before the Senate Banking Committee on December 17th.

Huang's own stake, worth about a hundred and seventy-two billion dollars in September, was worth roughly a hundred and five billion at the December 7th close, by our arithmetic.

And remember what Huang said at CES at the start of 2026, when asked how he'd lasted so long as CEO with no formal succession plan? The secret, he said, was to not get fired and not get bored. For eleven days in November, the first part failed. By December, his own company's filing was using the words "tone at the top".

---

## [ENDING] (34:30, approximate; recompute after render)

NARRATION: So, back to the question we started with. How can one man be worth close to a trillion dollars to a company?

[VISUAL: return to the empty stage, now with the spotlight dimming slowly]

NARRATION: Because NVIDIA is, to an unusual degree, a record of his bets. The bet to tell Sega the truth when the company had thirty days to live. The bet to put CUDA on every chip when no one was asking for it. The bet to build the whole AI stack, from chips to systems to software, before the AI boom existed. Investors don't just see a company. They see the person who has made the right call against the crowd, again and again, for thirty years.

That is NVIDIA's greatest strength. And the last six weeks showed it is also its greatest risk. When a company is built this tightly around one person, everything that happens to that person happens to the stock: his health, his judgment, his private life, his politics. In December, NVIDIA's own filing put that risk into accounting language.

[VISUAL: three bullet cards appear]
[ON-SCREEN TEXT: "Watch: 1) investigation outcomes 2) China exposure 3) customer financing"]

NARRATION: It's worth being fair to both sides here. The bull case is simple. The products are still the best on the market, demand still exceeds supply, the company posted record results without its CEO in the building, the man who made every big call is back, and at around twelve times current earnings, the price already assumes a lot can go wrong. The bear case is simple too. Revenue is concentrated in a few customers. Some of those customers are financed by NVIDIA. China exposure is being investigated by Congress and by NVIDIA's own board. The company's own filing says its controls failed at the top. And it has shown the world it has no plan for life after its founder.

If you're watching NVIDIA from here, watch three things. First, what the board's investigation, Congress and federal authorities actually find, and whether NVIDIA's delayed quarterly report is filed and signed off. Second, how much of NVIDIA's business still depends, directly or indirectly, on China. Third, how much of its customers' spending is funded by NVIDIA itself.

The chips are still the best in the world. The demand is still real. In two months, NVIDIA went from about five point eight trillion dollars to about three point one trillion. And the twelve days showed that the biggest single risk in that story isn't a competitor or a product. It's the question of what NVIDIA is without Jensen Huang, and nobody, including its own board, seems ready to answer it.

[VISUAL: end screen, related-video slot]

NARRATION: If you want to see how a company built on one leader handles the day that leader is gone, watch this next. And as always, every source for this video is linked in the description.

---

## 5. Decisions for Shubham

1. **Thumbnail.** "-$1.16 TRILLION" is unsourced. Options:
   - "+$950 BILLION IN ONE DAY" (our arithmetic; matches the reported ~$950B)
   - "-$1.8 TRILLION" (Euronews, from 6 Oct peak; includes pre-scandal decline)
   - "-$900 BILLION" (Euronews, prior Friday close to Thursday intraday low)
   Line 300 ("about one point one six trillion") needs the same fix.
2. **Resignation date.** Check the 8-K, then fix lines 29, 292 and 321. The title's "12 Days" may need to change to "11 Days" if the resignation was 12 Nov.
3. **Wed 9 Dec night.** Fill the 10-Q update slot. Re-run the valuation with the Wed close. Check for any Dec 10 news before the Thursday upload.
4. **Act 5 fixes outside this rewrite:** line 279 Megaspeed $2B framing; optional line on the 23 Nov US blacklisting of Megaspeed/Apex.
5. **Line 370 SEC attribution (FT → Reuters).** Already fixed inside the proposed Act 6.
6. **Header runtime/word count:** recompute after approval.

## Sources
- NVIDIA NT 10-Q (4 Dec): https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000095/q3fy27nt10-q.htm
- NVIDIA 8-K reinstatement release (23 Nov): https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000090/nov23pressrelease.htm
- NVIDIA Q3 FY27 results: https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/default.aspx
- Bloomberg, board probing Huang and Puri: https://www.bloomberg.com/news/articles/2026-12-04/nvidia-board-probing-huang-ex-sales-leader-puri-for-violations
- Fortune, Puri/Supermicro and 10-Q delay: https://fortune.com/2026/12/04/nvidia-investigation-jay-puri-cenly-chen-jensen-alice-super-micro-computer/
- Washington Post, management failures: https://washingtonpost.com/technology/2026/12/04/nvidia-reveals-internal-management-failures-it-probes-ceo-chip-shipments
- NPR, Senate takeaways: https://www.npr.org/2026/12/03/nx-s1-6062183/takeaways-nvidia-jensen-huang-senate-testimony
- NPR, 138 "I do not recall": https://www.npr.org/2026/12/04/nx-s1-6066030/jensen-huang-nvidia-house-testimony
- Tech Policy Press, Senate transcript: https://www.techpolicy.press/transcript-of-nvidia-ceo-jensen-huangs-testimony-before-the-senate-banking-committee/
- HFAC, Teter takeaways: https://foreignaffairs.house.gov/news/press-releases/top-five-takeaways-from-nvidia-general-counsel-tim-teter-s-transcribed-interview-with-the-house-foreign-affairs-committee
- CNBC, Huang couldn't recall Megaspeed details: https://www.cnbc.com/2026/12/05/nvidia-ceo-huang-said-he-couldnt-recall-key-details-about-megaspeed.html
- Bloomberg, Megaspeed hid servers: https://www.bloomberg.com/news/articles/2026-12-03/megaspeed-tried-to-hide-some-servers-from-nvidia-ceo-huang-says
- Fortune, Megaspeed blacklist / Alice Huang: https://fortune.com/2026/12/03/jensen-huang-says-nvidia-blacklisted-megaspeed-because-it-wouldnt-open-some-boxes-he-continued-to-sleep-with-alice-huang-after/
- Quartz, Megaspeed $13.3B: https://qz.com/megaspeed-nvidia-ai-chip-deals-alibaba-unit-120126
- ABC, Blanche on DOJ evidence: https://abcnews.com/Politics/blanche-justice-department-absolutely-evidence-huang-nvidia-committed/story?id=138701442
- ABC, hearing takeaways: https://abcnews.com/Politics/key-takeaways-jensen-huangs-heated-congressional-hearing/story?id=138644278
- Reuters via Investing.com, SEC accounting probe: https://www.investing.com/news/economy-news/exclusiveus-secs-nvidia-probe-is-examining-potential-accounting-issues-sources-say-5042460
- Quartz, board sued over reinstatement: https://qz.com/nvidia-board-sued-jensen-huang-reinstatement-probe-120726
- Bloomberg Law, lawsuits/investigator: https://news.bloomberglaw.com/litigation/nvidia-board-oversight-draws-scrutiny-after-huang-affair-fallout
- Kalkine, Lutnick 17 Dec: https://kalkine.com/news/general-news/when-lutnick-faces-senators-on-december-17-what-is-at-stake-for-nvidia-nasdaqnvda
- CNN, Supermicro charges: https://www.cnn.com/2026/03/19/politics/super-micro-computer-founder-charged-ai-chips-china
- financialcontent, NVDA price history: https://www.financialcontent.com/quote/NQ%3ANVDA/historical
- Benzinga, Dec 7 trading: https://benzinga.com/markets/equities/26/12/63926426/stock-market-today-tesla-spacex-merger-talks-end-nvidia-10q
- JKN, Dec 7 close $129.10: https://news.jkn.co.kr/editions/english/post/1150172
- Al Jazeera, resignation: https://aljazeera.com/news/2026/11/12/ai-titan-jensen-huang-out-as-nvidia-ceo
- Euronews, value lost / record close: https://www.euronews.com/2026/11/13/nvidia-has-lost-nearly-2tn-in-value-what-could-it-be-worth-without-jensen-huang
- TechCrunch, resignation: https://techcrunch.com/2026/11/12/nvidias-jensen-huang-resigns-chipmaker-names-cfo-colette-kress-as-interim-ceo/
- Fortune, Trump on reinstatement: https://fortune.com/2026/11/23/trump-nvidia-jensen-huang-totally-involved-convinced-board/
- FourWeekMBA, proxy 3.58% / 870.6M shares: https://fourweekmba.com/ai-nvidia-ceo-holds-3-58-of-shares-with-no-super-voting-class/
- Tom's Hardware, Megaspeed $2B: https://www.tomshardware.com/tech-industry/artificial-intelligence/singapore-company-alleged-to-have-helped-china-get-usd2-billion-worth-of-nvidia-ai-processors-report-claims-nvidia-denies-that-the-accused-has-any-china-ties-but-a-u-s-investigation-is-underway

## 6. Production (8 Dec, rendered on Shubham's "dont stop till you give me the video")

- Output: `channels/mark2market/videos/nvidia-doc/final.mp4` (34.0 min, 1920×1080 h264 + aac, −14.3 LUFS integrated, −1.2 dBTP), `captions.srt`, `thumbnail.jpg` ("-$900 BILLION"), `package.json` (title, description with sources, tags). State: package done, **waiting for approval; nothing uploaded**.
- Re-generated narration (Kokoro am_adam) for ch01, ch06, ch07, ch08, ch09. ch02–ch05 audio reused unchanged.
- Scene plans written by 4 subagents (282 scenes) and validated: text matches narration exactly, no invented numbers, every number sourced, allegations carded as attributed.
- **Look: this is the Python pipeline renderer (text/stat/chart cards), NOT the approved Halftone Dossier style.** The Dossier port (handoff/HANDOFF-dossier-renderer.md) is not built yet.
- **No stock footage.** `.env` PEXELS_API_KEY and FAL_KEY hold placeholder text, not keys, so the 130 stock scenes render as kinetic captions. Some frames are sparse (a few words on a dark card).
- Bug found and fixed: a bracketed `[UPDATE SLOT …]` note after a narration paragraph was read aloud by the importer. The notes moved into the script's production-notes header.
- Fixes made after QA: clipped chart label in ch07 ("+31.5% in one day" → "+31.5%"); placeholder text visible in the thumbnail background (replaced with a plain dark gradient and red bar).
- Before upload Thu: Wed close → update Act 6 numbers + 10-Q sentence → re-import → delete ch08 audio/words/scenes text → re-run tts/align/scenes/assets/render.
