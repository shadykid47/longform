# Built Inside: first 10 topics, re-checked 12 Dec 2026

Status: draft for the owner. Nothing here is scheduled or approved. Source list: docs/channel-opportunities.md section 3.4.

Method: one yt-dlp search per topic phrase (`ytsearch12:<phrase>`, non-flat so the upload date is known), 14 calls in total, 2 s apart. "Strong recent film" means over 500k views, uploaded in the last 12 months (since 12 Dec 2025), and 12 minutes or longer. Views and ages are as of 12 Dec 2026. Autocomplete was not re-checked (yt-dlp cannot read it); the gap check stays "views and age only", as in the source doc.

Result: 1 of 10 topics fails the check (topic 6, undersea cables). Proposed swap: GPS (backup: elevator). Two topics keep their place with a warning (2, 8).

## Verdict table

| # | Phrase searched | Strong recent film? | Verdict |
|---|---|---|---|
| 1 | how a mechanical watch works | No | Keep. Film 1 and the pilot subject |
| 2 | how the power grid works | No (but a very strong rival owns the topic) | Keep, narrow the angle, move later |
| 3 | how a lithium ion battery works | No | Keep |
| 4 | how a refrigerator works | No | Keep |
| 5 | how a vending machine works | No | Keep |
| 6 | how undersea internet cables work | **Yes: Cleo Abram, 3.2M, 16 min, 30 Nov 2026** | **Swap out** |
| 7 | how a tunnel boring machine works | No | Keep |
| 8 | how a microwave oven works | No (but 4 films over 1M, all under 11 min) | Keep, go deeper |
| 9 | how a toilet flushes | No | Keep |
| 10 | how a lock works | No | Keep, with a title guard |

## 1. How a mechanical watch keeps time (form: teardown)
- Phrase: "how a mechanical watch works".
- Best existing: Animagraffs, 6.3M views, 7 min, Nov 2019 (7 years old). Longest strong one: Documentary Tube, 1.9M, 14 min, Dec 2014 (12 years). Also Red Dead Restoration 3.8M, 5 min, Jun 2022; Hamilton 1949 factory film 631k, 19 min.
- Newest in the top 12: Silly Vintage Watches, 19k views, Mar 2024. Nothing in the last 12 months above that.
- Gap: every popular film is 5-7 minutes or an archive reel. No 15-25 minute 3D film that follows the lock, impulse and drop of the escapement and puts the timing error in numbers.
- Our angle: the escapement as the answer to "how does a spring become a steady tick". Hairspring, 28,800 vibrations per hour, the lever and pallets, and one calculation on screen: how much rate error one degree of balance amplitude gives per day. Parts spec with a source for every dimension is the pilot's work.
- Why now: it is the pilot subject, so the parts library is already being built. "Automatic watch" is a known top autocomplete term in the source research.

## 2. How the power grid stays balanced, second by second (form: hidden system)
- Phrase: "how the power grid works".
- Best existing: Practical Engineering, four films: Substations 3.9M (12.6 min, Aug 2019), "The Most Confusing Part of the Power Grid" 3.3M (22 min, Jun 2024), Hawaii grid 2.4M (17 min, Mar 2024), "How Does the Power Grid Work?" 2.3M (10 min, Jun 2019). Wendover, 3.2M, 17 min, Dec 2021.
- Newest in the top 12: "Every US Power Grid Explained", 1.7k views, Jul 2026. Nothing strong in the last 12 months.
- Gap: the film that explains frequency, inertia and balancing as one story, from the generator to the household, with the numbers drawn live. The gap is narrower than the source doc says: one rival (Practical Engineering) covers grid topics with 3-4M each.
- Our angle: "what happens in the first 10 seconds after a power plant trips". Frequency drop, inertia, the governor, reserves. Use a published frequency band (50 Hz in India and the UK, 60 Hz in the US) and show the blueprint look, not a talking-head chalkboard.
- Why now: the topic is evergreen and fits India and US/UK viewers. Warning: it competes head-on with a strong rival, so do not make it film 2. Move it to film 4 or later.

## 3. Inside a lithium-ion battery, and why some catch fire (form: teardown and failure case)
- Phrase: "how a lithium ion battery works".
- Best existing: Sabin Civil Engineering, 3.4M, 10.6 min, Apr 2019; TED-Ed 2.9M, 4 min, 2015; Branch Education, 1.55M, 9.5 min, Mar 2019; The Limiting Factor, 718k, 17.5 min, Dec 2021 (5 years).
- Newest in the top 12: Chemistry by Dr. Anjali Ssaxena, 15k, 21 min, Aug 2026; everything else from the last 12 months is under 10k.
- Gap: the "how it works" films stop at ion flow. None goes on to the separator, the SEI layer and thermal runaway in a 15+ minute film with sources.
- Our angle: follow one cell from a charge to a failure: layers, ions, the separator, and what the numbers say at 4.2 V and at 60 degrees. No shock footage and no safety advice beyond the sources.
- Why now: evergreen search demand and constant news about phones, scooters and grid storage. The chemistry needs a careful claims ledger.

## 4. How a refrigerator moves heat out of a box (form: cycle)
- Phrase: "how a refrigerator works".
- Best existing: Sabin Civil Engineering, 5.3M, 8.4 min, Sep 2017; LifeAda, 2.5M, 10 min, Jan 2023; Curiosity Show, 1.3M, 6 min, 2013.
- Newest in the top 12: Process Decoder, 69k, 11 min, May 2026; BBC, 221k, 4 min, Apr 2025. Nothing over 12 minutes with real reach.
- Gap: all of them show a block diagram. None follows the refrigerant through the four stages with real pressures, temperatures and the enthalpy sums.
- Our angle: colour-code the phases (no fluid simulation), put a pressure-enthalpy trace beside the loop, and answer "why does the back of the fridge get warm".
- Why now: evergreen and universal; also a base for a later air conditioner or heat pump film (AC searches are strong: Sabin 8.3M, 7.7 min, 2018).

## 5. How a vending machine knows your coin is real (form: sensors)
- Phrase: "how a vending machine works".
- Best existing: Science Channel, 20.0M, 2 min, Mar 2016 (coin detection); Jared Owen, gumball machine, 4.2M, 5 min, Jun 2018; Huggbees (factory), 1.6M, 5 min, 2020.
- Newest in the top 12: Inside Machines, 1.4k, 9.8 min, Mar 2026; Tick Escapes (a fiction series, ignore).
- Gap: huge Shorts demand but no explainer with the electromagnet test, the optical sensor and the dispense motor in 15+ minutes.
- Our angle: the coin as three measurements (diameter, thickness, alloy by eddy current), then the full cash, change and vend cycle as a state machine drawn on screen.
- Why now: it is the best Shorts source of the ten (one sensor, one move), and it can test Short output before film 1 is ready.

## 6. How a message crosses an ocean (form: journey): SWAP OUT
- Phrase: "how undersea internet cables work".
- **Strong recent film: Cleo Abram, "So You Just Cut A Deep Sea Internet Cable", 3.2M views, 16 min, 30 Nov 2026 (12 days old).** Also CNBC, 1.3M, 22 min, 8 Nov 2025 (13 months old, just outside the window).
- Other strong ones: VISION 11.9M (6 min, Nov 2021), Fluctus 4.4M (10.6 min, Mar 2023), What's Inside? 2.5M (6 min, Dec 2016).
- Verdict: the film is now covered twice in 13 months, one of them 12 days ago and by a channel with a large reach. A new film would be compared to it and lose.
- Do not delete it. Park it for at least 3 months, then revisit with a different angle (how a repeater is powered, the cable's layers and the 10,000 V feed), which neither film follows closely.

## 7. How a tunnel boring machine steers underground (form: process)
- Phrase: "how a tunnel boring machine works".
- Best existing: LifeAda, 549k, 10 min, Oct 2024; Expert, 452k, 8.6 min, Dec 2025 (12 months old, under 500k); Hose Supplies (Herrenknecht animation), 260k, 13.7 min, May 2014; HS2 Ltd, 218k, 6 min, Aug 2021.
- Newest in the top 12: TMoH8tPwrkE (Trains Magazine), 1.7k, 3 min, Sep 2026.
- Gap: none is over 12 minutes with real reach. None explains steering: the thrust jacks, the articulation, the laser guide and the segment erector.
- Our angle: the machine as a control problem. How does a 100 m machine stay within a few centimetres of a line, through a 6 km tunnel.
- Why now: medium to hard build (large assembly). Keep it for film 5 or later, after the parts library exists.

## 8. Inside a microwave oven (form: historical arc)
- Phrase: "how a microwave oven works".
- Best existing: Sabin Civil Engineering, 8.0M, 9.4 min, Jul 2021; engineerguy, 5.4M, 5 min, Jun 2012; ElectroBOOM, 4.0M, 10 min, May 2017; TED-Ed, 2.1M, 5.8 min, Feb 2024; Blueprint (magnetron), 1.2M, 10.7 min, Mar 2018.
- Newest in the top 12: LifeAda English, 12k, 8.3 min, Aug 2025.
- Gap: the source doc found one strong film; there are now four above 1M. All are under 11 minutes and none is in the last 12 months. The depth gap remains: none runs the whole chain from the transformer through the high-voltage diode, the magnetron and the stirrer, plus the history.
- Our angle: the magnetron cutaway, standing waves drawn in code, and the 1940s accident story as a short arc. Do not teach how to defeat the door interlock.
- Why now: strong search demand. Warning: crowded at the short end, so the film must be clearly the deeper one (15+ minutes).

## 9. How a toilet flushes without a pump (form: physics and myth test, 12-15 min)
- Phrase: "how a toilet flushes".
- Best existing: no real explainer. The top results are how-to and short clips: Got2Learn, 698k, 1.5 min, 2020; Maddie's Do You Know, 585k, 1.7 min, 2019; Science Channel, 405k, 2.8 min, 2016; This Old House (siphon), 252k, 3.7 min, 2021.
- Newest in the top 12: History of Simple Things, 5.6k, 8.3 min, Aug 2026.
- Gap: nothing over 8 minutes has more than a few thousand views. Nobody explains the siphon, the trap and the vent as one pressure story.
- Our angle: "a toilet does not push water down, it pulls it". A 2D cutaway, the siphon's head height in numbers, and a myth test (does the swirl direction depend on the hemisphere).
- Why now: easy build, low risk, and the shortest film (12-15 min). Good as a variety film between two heavy ones.

## 10. How a pin-tumbler lock works, and why cheap ones fail (form: teardown)
- Phrase: "how a lock works".
- Best existing: Jared Owen, combination lock, 7.6M, 4.8 min, Sep 2019; Jared Owen, pin tumbler, 5.1M, 3.1 min, Aug 2017; The Engineering Mindset (padlocks), 202k, 11.2 min, Jul 2020.
- The top overall results are lock-picking how-tos (NightHawkInLight 22.7M, wikiHow 3.0M). Those are the content Built Inside must not make.
- Newest in the top 12: matiri3D, 142k, 3 min, Nov 2024.
- Gap: no long film. The only 11-minute one has 202k.
- Our angle: why the mechanism holds and how manufacturing tolerance affects security, with no tools, techniques or steps to defeat a lock. Title and thumbnail must avoid "pick", "bypass" and "open without a key". This is the pilot's fallback subject.
- Why now: the easiest build, and the source doc lists it as the fallback if the escapement stalls.

## Proposed swap for topic 6

| Option | Phrase searched | Best existing | Strong recent 12+ min film? | Build | Verdict |
|---|---|---|---|---|---|
| **GPS (first choice)** | "how gps works" | Zem TV 1.4M, 9.6 min, Feb 2023; sciBRIGHT 1.2M, 4.9 min, 2016; Bright Side 1.0M, 10 min, 2019 | No. Newest strong one is 2023; none is over 12 minutes with more than 1.5M | Medium: satellites and a time-of-flight sum drawn in code; no heavy parts | Source doc names it as open; ties to film 1 (atomic clock, and the relativity correction as the one calculation on screen) |
| Elevator (backup) | "how an elevator works" | Jared Owen 8.0M, 11.5 min, Apr 2023; LifeAda 1.6M, 8.8 min, Mar 2023; Sabin 401k, 11 min, Mar 2024 | No | Medium: traction sheave, counterweight, governor and safety brake | Strong, but Jared Owen's 3D film is a big benchmark; angle must be the brake and the governor (a failure-safe design), not the lift cycle |

Not recommended from the reserve list: manual transmission and clutch (Sabin 48.6M and 44.4M, Animagraffs 7.6M, 2022; the topic is owned), air conditioner (one recent Hindi film at 1.4M, 13 min, May 2026, so it now fails the check).
