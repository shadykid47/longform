# Why AI Startups Lose Money on You (And the One That Stopped)
Niche: AI/tech documentary, business-and-money angle · Formula: The Question hook + company teardown through money · Est. runtime: ~32 min of narration at 150 wpm (4,815 words); ~34–35 min with chart holds

Production notes:
- Narrator is the channel voice only. No synthesized voices of real people.
- Real people appear only in licensed editorial photos or company press-kit images, never in AI-generated likenesses.
- Every figure carries its source on screen. Lines marked [VERIFY] must be re-checked before recording. They are fast-moving or come from one outlet.
- "Adjusted" and "GAAP" figures are not interchangeable. Keep the labels exactly as written.

---

## [HOOK] (00:00)

NARRATION: You pay twenty dollars a month for AI. So why do the companies serving you lose money before paying a single salary?

[ON SCREEN: a $20 bill on a desk slides into a phone showing a generic chat interface; the bill burns down to ash at the edges as a red counter ticks: "cost to serve you →"]

NARRATION: In 2024, Google paid two point seven billion dollars to license one AI startup's technology and hire back its founders. In October 2026, that startup filed for bankruptcy. The best offer on the table was twenty million dollars.

[ON SCREEN: two numbers side by side, "$2,700,000,000 — Aug 2024" and "$20,000,000 — Oct 2026", the second one small and grey. Source: TechCrunch, e27]

NARRATION: The biggest AI company in the world, OpenAI, is expected to bring in about thirty-five billion dollars this year and burn about forty-five billion in cash. That's according to The Information.

[ON SCREEN: "OpenAI 2026: revenue ≈ $35B · cash burn ≈ $45B" — source: The Information, Dec 1 2026]

NARRATION: And yet one AI lab did something almost nobody thought it could do this fast. It started making money on what it sells. By the end of this video you'll know exactly where your twenty dollars goes, why most of it never becomes profit, and what that one company did differently.

## [THE TURN] (00:56)

NARRATION: Here's how we'll do it. We'll follow a single dollar of your subscription down through every company that touches it, from the app on your phone to the chip in the data center, and see who keeps what.

[ON SCREEN: a vertical stack of four labelled layers: "App → Model lab → Cloud → Chips"; a glowing dollar coin sits at the top]

NARRATION: Along the way we'll open up three businesses that show the three ways AI loses money: a coding tool, a chatbot companion, and the most famous AI lab on Earth. Then we'll look at the one that stopped losing money, and what it still owes.

One note first. Many of these companies are private, so some figures come from leaks and investor documents reported by the press. I'll tell you where each number comes from, and which ones are company-reported and which are estimates.

---

## [ACT 1 — WHY SOFTWARE USED TO PRINT MONEY] (01:45)

NARRATION: To see why AI is different, you first need to see why normal software was such a good business.

[ON SCREEN: a 2010s office, a spreadsheet app icon (generic), then a server rack with a single light]

NARRATION: Think about a company that sells project-management software. Building the first version is expensive. You pay engineers for years. But once it exists, the next customer costs almost nothing. One more login is a few more rows in a database. It's like printing a book where every extra copy is free.

[ON SCREEN: animation of a printing press; first book costs a stack of coins, every copy after it costs nothing]

NARRATION: That's why investors fell in love with software. The key number is called gross margin. It's what's left from each sale after paying the direct cost of delivering the product. Traditional software companies often keep seventy, eighty, even ninety cents of every dollar at that level.

[ON SCREEN: a dollar coin splitting: "80¢ gross profit / 20¢ cost to deliver" — label: "typical SaaS gross margin range: 70–90%" — source: CRV, CloudZero]

NARRATION: Salaries, offices and marketing still come out of that eighty cents. But eighty cents is a lot to work with. As the company grows, those fixed costs shrink as a share of revenue, and profit appears almost automatically. That's the magic that built Microsoft, Salesforce and Adobe.

Now picture a different business. A gym where every single rep on every machine costs you electricity, and the heaviest lifters pay the same monthly fee as everyone else.

[ON SCREEN: a gym, every machine has a small meter spinning; one bodybuilder's meter spins wildly; the monthly fee card reads the same for everyone]

NARRATION: That's AI. Every question you type runs on chips in a data center, and those chips cost real money every time they work. Engineers call it inference: the model thinking through your request. A short question costs a little. Asking an AI agent to work on your code for an hour costs a lot.

[ON SCREEN: two bars, "short question" (tiny) vs "hour-long coding task" (tall), labelled "compute cost per request (illustrative)"]

NARRATION: So the book-printing magic doesn't fully apply. Each extra customer brings extra cost. And your best customers, the ones who use the product most, can be the most expensive to serve.

How much does that change the numbers? The investment firm ICONIQ surveys AI companies every year. In its July 2026 report, AI products averaged about a forty-five percent gross margin in 2025, with a projection of around fifty-three percent for 2026.

[ON SCREEN: bar chart, "Gross margin: AI products 45% (2025) → 53% (2026 proj.) vs SaaS 70–90%" — source: ICONIQ State of AI, July 2026, via CloudZero]

NARRATION: None of this was a secret. Back in 2020, before ChatGPT existed, the venture firm Andreessen Horowitz warned that AI companies would likely have lower gross margins than normal software, because of heavy cloud costs and the humans still needed to support the product. The firm said so in writing. Then the boom arrived, and many investors behaved as if the warning didn't apply.

[ON SCREEN: a 2020-dated blog page graphic, recreated text: "AI companies … lower gross margins" — source: a16z (2020), via TechCrunch]

NARRATION: The ICONIQ number is improving, but it's still far below the classic software profile. And that's the average. Some AI companies are much worse. To see why, let's follow your dollar.

[RE-HOOK]
NARRATION: Because the company you're paying usually isn't the company doing the work. It's renting the brain from someone else.

---

## [ACT 2 — FOLLOW THE DOLLAR] (04:38)

NARRATION: When you pay an AI app, your money falls through a stack of companies, and each one takes a cut.

[ON SCREEN: the four-layer stack again; the dollar coin starts falling]

NARRATION: At the top is the app, the thing you actually use. That could be a coding assistant, a writing tool, or a chatbot with a personality. Many of these apps don't build their own AI model. They send your request to a model built by a lab like OpenAI, Anthropic or Google, and pay for every piece of text that comes back. That text is measured in tokens, roughly chunks of words.

[ON SCREEN: top layer "APP" highlighted; arrow labelled "pays per token" down to "MODEL LAB"]

NARRATION: The lab, in turn, needs enormous amounts of computing power. It either rents that from a cloud provider like Amazon, Microsoft or Google, or signs long contracts to build it.

[ON SCREEN: arrow "pays for compute" down to "CLOUD"]

NARRATION: And the cloud provider has to buy the chips. Most of the best AI chips come from one company.

[ON SCREEN: arrow "buys GPUs" down to "CHIPS"; a generic green-lit GPU, no logo]

NARRATION: If you watched our NVIDIA documentary, you know the bottom of this stack is extraordinarily profitable. In its most recent quarter, NVIDIA's gross margin was about seventy-five percent. Revenue more than doubled from a year earlier.

[ON SCREEN: "Chips: ~75% gross margin (NVIDIA, Q3 FY2027)" — source: NVIDIA results]

NARRATION: One analyst's way of putting the whole stack: chipmakers at roughly seventy-five percent gross margins, model labs around fifty, and many application companies thin or even negative. The exact numbers move every quarter, but the shape has held. The further you are from the chip, the less of the dollar you keep.

[ON SCREEN: a pyramid upside down: "Chips ~75% · Models ~50% · Apps: thin to negative" — label "one analyst's framing, illustrative" — source: Dadalogue Substack]

NARRATION: There's a reason for that shape. Each layer has some power over the one above it. The chipmaker has a near-monopoly on the best hardware. The labs own the best models, and there are only a few of them. The apps sit at the top with thousands of competitors, all renting the same few brains.

[ON SCREEN: top layer crowded with hundreds of tiny app icons (generic shapes); the layers below have only a handful of blocks]

NARRATION: The venture investor Tom Tunguz summed up the risk at the top. If you're just reselling inference at the price you paid for it, he wrote, you're not really a software company. You're a payment rail.

[ON SCREEN: a toll booth; coins pass straight through it and the booth keeps nothing]

NARRATION: Let's make that concrete with a simple, made-up example. These are round numbers to show the mechanics, not any real company's figures.

[ON SCREEN: a whiteboard header: "Illustration only — not a real company"]

NARRATION: Imagine an AI writing app that charges twenty dollars a month. It has three kinds of users. A light user asks a few questions a week and costs the app maybe a dollar a month in token bills. A regular user costs maybe eight dollars. And a power user, someone who runs it all day on long documents, costs forty.

[ON SCREEN: three user icons with cost bubbles: "$1", "$8", "$40" against a "$20 price" line]

NARRATION: If most users are light, the app makes good money. The light users pay for the power users. But two things tend to happen as AI products mature. First, the people who stick around are disproportionately the heavy users, because they're the ones getting the most value. Second, the product adds features that use more compute: longer memory, agents that run for minutes instead of seconds, better models that think longer before answering.

[ON SCREEN: the mix shifts over time: light users fade out, power users multiply; the average cost bubble climbs from "$6" toward "$20" and past it]

NARRATION: So the average cost of a user creeps up toward the price, and sometimes past it. The app has three options. Raise prices and risk losing customers to a cheaper rival. Cap usage and anger its best users. Or keep eating the loss and hope investors keep funding it. Every one of those options has been tried in the past two years.

[ON SCREEN: three signposts: "Raise price", "Cap usage", "Eat the loss"]

NARRATION: Here's the trap in one sentence. An app gets popular. Revenue soars. Investors cheer. But much of that revenue is passed straight down the stack as token bills. The more people use it, the more it pays. If it charges a flat monthly fee, its heaviest users can cost more than they pay.

[ON SCREEN: line chart, illustrative: "revenue" rising and "token bill" rising just as fast, almost touching]

NARRATION: That's not a theory. One of the fastest-growing software companies in history ran straight into it.

[RE-HOOK]
NARRATION: It went from a startup to a company worth tens of billions in about two years, and for a long stretch it reportedly spent more serving its customers than they paid it.

---

## [ACT 3 — THE CODING TOOL THAT PAID TO GROW] (08:53)

NARRATION: The company is Anysphere, maker of the AI code editor Cursor. If you write software, there's a good chance you've used it or heard someone rave about it.

[ON SCREEN: generic code editor with AI suggestions appearing (no Cursor branding); developer desk b-roll (stock)]

NARRATION: Cursor's growth was astonishing. According to TechCrunch, it was valued at two and a half billion dollars in January 2025, nine billion a few months later, and twenty-nine point three billion after a funding round in November 2025.

[ON SCREEN: step chart, "Cursor valuation: $2.5B (Jan 2025) → $9B (mid-2025) → $29.3B (Nov 2025)" — source: TechCrunch]

NARRATION: Revenue followed. The Information reported Cursor's annualized revenue grew from one billion dollars in November 2025 to two point seven billion a few months later. Bloomberg later reported it had passed three billion.

[ON SCREEN: "Annualized revenue: $1B (Nov 2025) → $2.7B (early 2026) → $3B+ (Apr 2026)" — source: The Information, Bloomberg]

NARRATION: So where's the problem? Under the hood, much of Cursor's product ran on other companies' models, especially Anthropic's Claude. Every time a developer asked Cursor to write or fix code, Cursor paid for those tokens.

[ON SCREEN: arrow from "Cursor" to "model providers" labelled "per-token bills"]

NARRATION: And AI coding got more expensive, not less, because the tools got more ambitious. Cursor's CEO, Michael Truell, put it simply. Developers used to turn to Cursor for a quick question. Now they turn to it to do hours of work for them.

[ON SCREEN: on-screen quote card, paraphrased: "From quick questions to hours of work" — Michael Truell, Cursor CEO (TechCrunch, Dec 2025)]

NARRATION: In mid-2025, Cursor changed its twenty-dollar Pro plan to pass more of those costs on to heavy users. Some customers were hit with charges they didn't expect. The CEO publicly apologized and offered refunds.

[ON SCREEN: "July 2025: pricing change → apology → refunds" timeline; source: TechCrunch]

NARRATION: How deep was the hole? According to Contrary Research, Cursor's gross margin was negative twenty-three percent as of January 2026. That's the "before paying a single salary" problem from the start of this video. For every hundred dollars customers paid, it was spending roughly a hundred and twenty-three on delivering the product. And Contrary reported that Cursor lost nearly nine hundred million dollars in its last fiscal year. [VERIFY]

[ON SCREEN: a dollar coin with a red overflow: "Gross margin: −23% (Jan 2026)" · "Last fiscal year loss: ~$900M" — source: Contrary Research]

NARRATION: Let me be fair to Cursor here. Negative gross margins are a choice many fast-growing companies make on purpose. You subsidize users now to win the market, then fix the economics later. The question is whether "later" arrives before the money runs out.

Cursor's fix had two parts. The first was pricing: moving toward usage-based plans, where heavier users pay more. The second was bigger. Build your own model, so you stop paying someone else's margin.

[ON SCREEN: two arrows: "1. Charge heavy users more" and "2. Own the model"]

NARRATION: Cursor built its own coding models, called Composer. One analysis says Composer is built on open models from the Chinese lab Moonshot, and Cursor says its latest version is mostly its own work. Each request handled by its own model is one less token bill sent to a lab.

[ON SCREEN: "Composer — Cursor's in-house coding model" (text only)]

NARRATION: And then something happened that tells you how much this market values distribution. In April 2026, SpaceX, which by then owned Elon Musk's AI company xAI, announced a deal with Cursor. SpaceX would either pay ten billion dollars for joint work, or buy the whole company for sixty billion.

[ON SCREEN: "SpaceX ↔ Cursor, Apr 2026: $10B for joint work OR $60B acquisition option" — source: TechCrunch, Reuters]

NARRATION: Think about what that means. A company with negative gross margins was worth up to sixty billion dollars to a buyer. That buyer wasn't paying for Cursor's profits. It was paying for millions of developers using the product every day, and the data from their work. That's a perfectly rational bet for a giant with its own chips and models. For an independent app paying someone else for every token, it's a much harder road.

[ON SCREEN: split screen, "What the buyer gets: users + data + distribution" vs "What Cursor lacked: its own compute"]

[RE-HOOK]
NARRATION: Cursor had paying business customers and a buyer waiting. Now look at what happens when an AI app has tens of millions of users, many of them teenagers, and almost no way to make them pay.

---

## [ACT 4 — THE CHATBOT THAT COULDN'T PAY ITS BILLS] (12:39)

NARRATION: Character.AI let people chat with AI characters: historical figures, fictional heroes, made-up friends. It was founded in late 2021 by two former Google researchers, Noam Shazeer and Daniel De Freitas.

[ON SCREEN: generic chat bubbles with cartoon avatars (original designs, no real or copyrighted characters)]

NARRATION: People loved it, especially young people. Reports described average daily use measured in hours. In March 2023, the venture firm Andreessen Horowitz led a hundred-and-fifty-million-dollar round that valued Character.AI at about a billion dollars. Futurism reported it had no revenue at the time.

[ON SCREEN: "Mar 2023: $150M raise · ~$1B valuation · revenue: none reported" — source: Futurism, AI Weekly]

NARRATION: Here's the economic problem in one picture. A chatbot companion is the gym from earlier, with the heaviest lifters in the world. Its most devoted users chat for hours every day. Every message costs compute. And many of those users are young people who don't have credit cards and won't pay for a subscription.

[ON SCREEN: a meter spinning faster and faster as a chat scrolls endlessly; a "subscribe" button nobody presses]

NARRATION: In August 2024, Google stepped in. It paid about two point seven billion dollars for a license to Character.AI's technology, and hired back both founders and part of the research team. With that money, Character.AI bought out its investors. Then it stopped building its own models.

[ON SCREEN: "Aug 2024: Google pays ~$2.7B — license + founders return to Google" — source: TechCrunch, em360tech]

NARRATION: So the company was left as an app, running on models it no longer developed itself, serving a huge and mostly non-paying audience. It also faced several lawsuits over harm to minors who used the platform, and made sweeping changes to its product in response.

[ON SCREEN: courthouse exterior (stock, no identifying people); text: "Faced multiple lawsuits; made major safety changes" — source: Futurism]

NARRATION: In October 2026, Character.AI entered a voluntary Chapter 11 bankruptcy process to sell the company. Its filing estimated liabilities between fifty and a hundred million dollars, and it reported about fifty-seven million dollars of unrestricted cash.

[ON SCREEN: "Oct 2026: Chapter 11 · liabilities $50–100M · ~$57.4M unrestricted cash" — sources: AI Weekly, Kingy.ai]

NARRATION: The line from the CEO's affidavit to the bankruptcy court is about as plain as business writing gets. In his words, the company's "impressive technology is expensive to operate."

[ON SCREEN: quote card: "expensive to operate" — Character.AI CEO affidavit, via 404 Media]

NARRATION: And the price? Disney, which had once sent Character.AI a cease-and-desist letter over bots impersonating its characters, offered twenty million dollars for licenses to some of its intellectual property and legal claims. Two years after Google paid two point seven billion.

[ON SCREEN: the hook's two numbers return: "$2.7B → $20M"]

NARRATION: Character.AI isn't alone. The AI startup Yupp raised thirty-three million dollars and shut down less than a year after launch. TechCrunch keeps a running list it calls the AI graveyard, and it keeps getting longer.

[ON SCREEN: a scrolling list of grey tombstones with generic labels; "Yupp — $33M raised — closed in <1 year" — source: TechBuzz, TechCrunch]

NARRATION: But here's a detail that cuts the other way. SimpleClosure, a firm that helps startups wind down, found AI companies were only about fourteen percent of the shutdowns it handled in the first half of 2026. Most were older software companies. The firm's point is that the AI wave is still inside its first round of funding. Most of these companies haven't had to face the bill yet.

[ON SCREEN: donut chart, "Shutdowns handled by SimpleClosure, H1 2026: AI 14.4% · B2B SaaS 27.3% · other" — source: SimpleClosure]

## [INTERLUDE — WHY INVESTORS KEEP PAYING ANYWAY] (15:30)

NARRATION: At this point you might be wondering why anyone funds this. If so many AI apps lose money on their users, why did investors pour billions into them?

[ON SCREEN: a venture capitalist's desk (stock), a stack of term sheets]

NARRATION: The answer is how venture capital works. A venture fund expects most of its bets to fail. It needs one or two to become so enormous that they pay for everything else. So investors don't mainly ask "is this profitable?" They ask "could this become the default for millions of people?" If the answer is yes, losing money for a few years is the cost of getting there.

[ON SCREEN: a grid of 20 startup tiles; 15 turn grey, 4 stay small, 1 grows to fill half the screen — label "illustrative venture portfolio"]

NARRATION: And there's history on their side. Amazon lost money for years before its profits arrived. Uber lost billions before it finally turned an annual profit. Both looked reckless at the time. Both worked because, eventually, scale brought costs down and the companies could raise prices.

[ON SCREEN: two simple silhouettes of loss-then-profit curves, labelled "Amazon" and "Uber", text only, no logos]

NARRATION: The excitement around AI made that logic even stronger. When Andreessen Horowitz led Character.AI's round in 2023, one of its partners called it the iPhone moment of AI. In a moment like that, the biggest fear isn't losing money. It's missing the next Google.

[ON SCREEN: quote card, short: "the iPhone moment of AI" — a16z partner, 2023, via TechFlow]

NARRATION: The difference with AI is the cost curve. Amazon's warehouses got cheaper per package as it grew. Uber's drivers didn't get more expensive per ride. With AI, the per-use cost has fallen fast for any given level of quality. But customers keep demanding the newest, most capable models, which cost more to run. So the cost of serving a customer doesn't automatically fall. It depends on whether efficiency gains outrun the appetite for more powerful AI. That race is the whole ballgame.

[ON SCREEN: two lines racing: "cost per token at fixed quality ↓" vs "tokens used per customer ↑"; the gap between them labelled "margin"]

[RE-HOOK]
NARRATION: So far we've looked at apps renting someone else's brain. Surely the companies that own the brains are the ones making the money? Mostly, they're losing even more.

---

## [ACT 5 — THE LAB THAT BURNS THE MOST] (17:28)

NARRATION: OpenAI is the most popular AI company in the world. ChatGPT is a verb. And by the numbers reported this month, it's also burning cash faster than almost any company in history.

[ON SCREEN: a generic chat window with a blinking cursor; a counter of dollars spinning upward]

NARRATION: According to The Information, OpenAI now expects to burn about forty-five billion dollars in cash in 2026. That's about eighty percent more than the roughly twenty-five billion it had planned for. It expects revenue of about thirty-five billion. And it projects another forty billion of burn in 2027, even as revenue roughly triples.

[ON SCREEN: bar chart, "2026: revenue ~$35B vs cash burn ~$45B (plan was ~$25B)" · "2027: burn ~$40B" — source: The Information, Dec 1 2026]

NARRATION: Bloomberg's write-up of the same report put OpenAI's loss in the third quarter alone at about thirteen and a half billion dollars, including stock-based pay. It also said OpenAI had more than a hundred billion dollars of cash at the end of that quarter. So this isn't a company about to run out of money tomorrow. It's a company that has raised enormous sums to fund the losses. [VERIFY]

[ON SCREEN: "Q3 2026 loss ≈ $13.5B (incl. equity comp) · cash > $100B" — source: Bloomberg via AI Weekly]

NARRATION: To see how fast this has grown, look back a year. In late 2025, Fortune reported that OpenAI expected to burn roughly nine billion dollars that year on about thirteen billion of sales. That's a burn of about seventy cents for every dollar of revenue. Twelve months later, revenue has nearly tripled, and the burn has grown even faster.

[ON SCREEN: two bars side by side: "2025: ~$13B revenue / ~$9B burn" → "2026: ~$35B revenue / ~$45B burn" — sources: Fortune (Nov 2025), The Information (Dec 2026)]

NARRATION: One part of that is the plain cost of answering questions. Reporting based on OpenAI's financials put its inference costs, the cost of running the models for users, at about eight point four billion dollars in 2025, and projected about fourteen billion for 2026. [VERIFY]

[ON SCREEN: "Inference cost: ~$8.4B (2025) → ~$14.1B projected (2026)" — source: WebProNews citing OpenAI financials]

NARRATION: Why does it lose so much? There are three big reasons, and they're different from Cursor's.

First, training. Every new frontier model costs more to build than the last, and that spending happens before a single customer pays for the result.

[ON SCREEN: "1. Training" — a staircase of model generations, each step taller]

NARRATION: Second, free users. Hundreds of millions of people use ChatGPT without paying. Every one of their questions costs compute. Free users are the marketing budget, the data source and the cost problem all at once.

[ON SCREEN: "2. Free users" — a huge crowd, a small paying slice highlighted]

NARRATION: Third, commitments. To make sure it has enough computing power in the future, OpenAI has signed long-term deals for data centers and chips. The Financial Times reported that OpenAI forecasts about two hundred and seventy-eight billion dollars of negative free cash flow between 2026 and 2030.

[ON SCREEN: "3. Compute commitments" — "Projected negative free cash flow 2026–2030: ~$278B" — source: Financial Times via DealStreetAsia]

NARRATION: Put those together and you get the real bet behind OpenAI. It isn't that the business is profitable today. It's that the business will be so large later that today's losses look small. Its internal plans reportedly show revenue climbing to hundreds of billions of dollars by the end of the decade.

That might happen. It's also a bet with a lot of moving parts: winning the users, holding prices up against cheaper rivals, and getting compute cheaper faster than the models get hungrier.

[ON SCREEN: a balance scale, "today's losses" on one side and "2030 revenue projections" on the other, wobbling]

NARRATION: There's another way to see how unusual this is. Fortune pointed out in late 2025 that OpenAI and its main rival were burning cash at similar rates relative to revenue. But their plans diverged sharply. The rival forecast getting its burn down to about a third of revenue in 2026. OpenAI forecast staying above half.

[ON SCREEN: two lines diverging, labelled "OpenAI" and "rival"; source: Fortune, Nov 2025]

NARRATION: That rival was Anthropic, the maker of Claude. And over the past year, its numbers did something nobody else's did.

[RE-HOOK]
NARRATION: In the space of six months, its compute bill went from bigger than its revenue to less than half of it.

---

## [ACT 6 — THE ONE THAT STOPPED] (21:12)

NARRATION: Anthropic filed to go public in October 2026, which means, unlike most AI companies, we have its numbers from an official filing.

[ON SCREEN: SEC filing page graphic, recreated text only: "Anthropic, PBC — Form S-1"]

NARRATION: Start with revenue. According to its filing, Anthropic made about four point seven billion dollars in the first quarter of 2026, about eleven point six billion in the second, and nearly seventeen billion in the third.

[ON SCREEN: bar chart, "Q1 2026 $4.73B → Q2 $11.56B → Q3 $16.96B" — source: Anthropic S-1 via Sacra, Daloopa]

NARRATION: Now the number that matters most for this video: compute. In the last quarter of 2025, Anthropic's compute and infrastructure costs were about a hundred and forty-four percent of its revenue. It was spending a dollar forty-four on compute for every dollar it brought in. By the second quarter of 2026, that had fallen to forty-eight cents.

[ON SCREEN: a dollar coin shrinking its red section: "Compute as % of revenue: 144% (Q4 2025) → 48% (Q2 2026)" — source: Anthropic S-1 via Daloopa]

NARRATION: Revenue grew about five point seven times in those six months. Compute costs grew less than two times. That gap is the book-printing magic from Act 1 coming back, at least partly. In the second quarter, Anthropic reported an operating profit of nine hundred and seventy-four million dollars.

[ON SCREEN: "Q2 2026 operating profit: $974M" — source: Anthropic S-1 via Analytics India Magazine]

NARRATION: How did it get there when OpenAI didn't? A few reasons stand out from the filings and reporting.

[ON SCREEN: three cards appear one by one]

NARRATION: First, who it sells to. The bulk of Anthropic's money comes from businesses, not consumers. As of late 2025, Sacra estimated it had more than three hundred thousand business customers making up about eighty percent of revenue. Businesses pay per use, and they pay more when they use more. That's the opposite of the gym problem.

[ON SCREEN: card 1: "Sells mostly to businesses, pay-per-use"]

NARRATION: Second, coding. Remember Cursor's huge token bills? Many of them were paid to Anthropic. Programming turned out to be one of the most valuable things AI could do, and Anthropic's models became a favorite for it. It also launched its own coding product, Claude Code. Sacra estimates that product alone passed a billion dollars in annualized revenue within about six months of launch.

[ON SCREEN: card 2: "Coding: both a supplier to apps and an app itself"]

NARRATION: Third, cheaper models doing more of the work. As smaller, faster models got better, more customers moved everyday tasks to them, which cost less to run.

[ON SCREEN: card 3: "More work on smaller, cheaper models"]

NARRATION: There's one more difference worth noting, and it's about concentration. Early on, a big chunk of Anthropic's revenue came from a handful of customers. Reuters reported that nearly a quarter of its 2025 revenue came from just two of them. That's a risk: lose one big customer and revenue drops sharply. But the filing shows that changing fast. In the first quarter of 2026, customers outside the top five made up sixty-four percent of revenue. By the third quarter, it was seventy-nine percent. For the nine months to September, no single customer passed ten percent.

[ON SCREEN: stacked bar, "Revenue from customers outside the top 5: 64% (Q1 2026) → 79% (Q3 2026)" — source: Anthropic S-1 via Daloopa]

NARRATION: If you watched our NVIDIA video, here's a connection you'll recognize. According to Al Jazeera, NVIDIA has invested a combined twenty billion dollars in Anthropic, including ten billion tied to its IPO. Anthropic, in turn, needs enormous amounts of computing power. It's another example of the money loop we looked at there: the chip suppliers investing in the customers who buy their chips.

[ON SCREEN: loop diagram from the NVIDIA video: "NVIDIA → invests → Anthropic → buys compute → back to chips" — source: Al Jazeera]

NARRATION: So, case closed? Not quite. And this is where it pays to read the fine print like a risk analyst.

[ON SCREEN: magnifying glass over a page of small text]

NARRATION: In the third quarter, Anthropic's adjusted operating margin was fifteen percent, down from nineteen percent the quarter before. But on a standard accounting basis, it recorded a five-hundred-and-sixty-seven-million-dollar operating loss. Adjusted figures leave out things like stock-based pay. Standard figures include them.

[ON SCREEN: two columns: "Adjusted operating margin Q3: +15%" vs "GAAP operating result Q3: −$567M (−3%)" — source: Anthropic S-1 via Sacra]

NARRATION: Then there's last year. Reuters reported Anthropic's 2025 net loss at about forty-two billion dollars. But about thirty-four billion of that was a non-cash accounting charge tied to financing that could later turn into shares. Its operating loss, excluding that charge, was about eight billion dollars.

[ON SCREEN: "2025 net loss ≈ $42B, of which ≈ $34B non-cash · operating loss ≈ $8.06B" — source: Reuters via TNW]

NARRATION: There's also a reporting difference to keep in mind. Sacra notes that Anthropic counts revenue from cloud resellers like Amazon and Google on a gross basis. It books the full amount the end customer pays as revenue, and the partner's cut as an expense. That makes the top line look bigger than it would under some rivals' methods.

[ON SCREEN: two identical $100 sales, one booked as "$100 revenue − $X partner cost", one as "$100 − X revenue"; label "gross vs net reporting"]

NARRATION: And the biggest item of all: commitments. According to Reuters, Anthropic has agreed to spend at least five hundred and eighteen billion dollars on computing over about a decade with six infrastructure partners. Around eighty percent of that can't be cancelled, or must be paid regardless of how much it uses.

[ON SCREEN: a long receipt unrolling: "Compute commitments ≥ $518B over ~10 years · ~80% non-cancellable" — source: Reuters via TNW]

NARRATION: That's the hidden half of the story. Anthropic stopped losing money on what it sells, at least on an adjusted basis. But it has promised to spend enormous sums for years to come. If demand keeps growing, those contracts are a bargain. If it doesn't, they're a weight around its neck.

Public investors decided to take that bet. Anthropic priced its IPO at eighty-three dollars a share on November 18th. The next day it opened at a hundred and eleven fifty and closed at ninety-seven seventeen, seventeen percent above the offer price, in what was reported as the largest IPO on record.

[ON SCREEN: "IPO $83 → open $111.50 → close $97.17 (Nov 19, 2026)" — source: Nasdaq, CNBC, Al Jazeera]

[RE-HOOK]
NARRATION: So one lab turned the corner. That still leaves the question every investor in this boom should be asking: if so few AI companies make money, who is paying for all of it?

---

## [ACT 7 — WHO PAYS FOR ALL OF THIS?] (26:46)

NARRATION: Three groups are paying. You're probably in at least one of them.

[ON SCREEN: three doors labelled "Venture capital", "Big Tech", "Everyone else"]

NARRATION: The first is venture capital. SimpleClosure estimates AI took eighty-six cents of every US venture dollar in the first half of 2026. That's the money keeping companies like Cursor and Character.AI alive while they lose money. And behind venture funds stand pension funds, university endowments and other big institutions.

[ON SCREEN: a dollar coin split: "86¢ of every US venture dollar → AI (H1 2026)" — source: SimpleClosure]

NARRATION: The second is Big Tech. Microsoft, Alphabet, Amazon and Meta together planned roughly seven hundred and twenty-five billion dollars of capital spending for 2026, up about seventy-seven percent from 2025's record. That's according to figures compiled by the Financial Times. Most of it goes into data centers and chips. These companies can afford it because they have other, very profitable businesses. If you own an index fund, you own a piece of that bet.

[ON SCREEN: bar chart, "Big Tech capex: $410B (2025) → ~$725B planned (2026)" — source: FT via Tom's Hardware]

NARRATION: The pace hasn't slowed. In the third quarter of 2026 alone, those four companies spent a combined two hundred and eight point seven billion dollars on capital expenditure. Goldman Sachs expects the same four to spend around five point three trillion dollars between 2025 and 2030.

[ON SCREEN: "Q3 2026 capex, 4 companies: $208.7B" · "Goldman Sachs est. 2025–2030: ~$5.3T" — sources: Motley Fool, Goldman Sachs via Yahoo Finance]

NARRATION: Here's why that matters for this story. All that spending turns into data-center capacity that someone has to rent. The labs rent it. The labs pass the cost to the apps. The apps pass it to you. The whole chain only pays off if, at the end of it, enough people and businesses pay enough for AI to cover everything above them. That's the single question underneath every number in this video.

[ON SCREEN: the four-layer stack returns, now with a huge "$725B" block at the bottom and a small "$20" coin at the top; an arrow pointing up asks "Does this cover that?"]

NARRATION: The third group is everyone who buys AI, including the businesses buying it for their staff. And here, the evidence on returns is mixed. In 2025, a widely cited MIT report found that about ninety-five percent of the corporate generative-AI pilots it studied weren't producing a measurable profit impact. The study has its critics, and it's from before the latest models. But it's a reminder that spending on AI and making money from AI are not the same thing.

[ON SCREEN: "MIT NANDA, 2025: ~95% of studied enterprise GenAI pilots showed no measurable P&L impact" — label "2025 study; methodology debated"]

NARRATION: Let's stress-test the whole picture the way a risk analyst would. These are illustrations, not forecasts.

[ON SCREEN: chalkboard-style scenario table]

NARRATION: Scenario one: demand keeps compounding. AI usage grows faster than costs fall, the labs fill their data centers, and the apps that survive push their gross margins up by owning more of their own models. The losses we've seen were the price of building a new industry, like the early years of cloud computing.

We've already seen a preview of how fast sentiment can flip. In January 2025, when the Chinese startup DeepSeek claimed it had trained a competitive model for a fraction of the usual cost, NVIDIA lost about five hundred and eighty-nine billion dollars of market value in a single day. Investors suddenly asked whether the whole stack was overbuilt.

[ON SCREEN: "Jan 27, 2025 — DeepSeek day: NVIDIA −$589B in one session" — source: Bloomberg]

NARRATION: Scenario two: prices get competed away. Models become a commodity. Cheaper open models keep closing the gap, customers switch to whatever is cheapest, and nobody above the chip layer earns much. The labs end up with long compute contracts and falling prices at the same time.

Scenario three: a stall. Corporate buyers decide the returns aren't there yet and slow their spending for a year or two. The apps funded by venture money run short first, and the data-center commitments start to look heavy.

[ON SCREEN: three scenario cards: "Compounding demand", "Commoditization", "Spending stall" — label "illustrative, not forecasts"]

NARRATION: You don't have to pick one. But if you own anything tied to AI, it's worth knowing which scenario your investment needs.

---

## [PAYOFF & CLOSE] (30:33)

NARRATION: So, back to your twenty dollars. Here's the answer I promised at the start: why the companies serving you can lose money before paying a single salary.

[ON SCREEN: the $20 bill from the hook returns, now split into three labelled pieces]

NARRATION: One. Unlike normal software, every question you ask costs real compute. Your heaviest use is their biggest cost.

Two. Most AI apps rent their intelligence from a few labs, and those labs rent their hardware from a stack that keeps the fattest margins at the bottom. The further a company is from the chip, the less of your dollar it keeps.

Three. To win, many companies charge less than it costs to serve you, on purpose, and hope to fix the economics before the money runs out. Cursor found a buyer. Character.AI didn't. OpenAI raised more than almost anyone in history to buy time. Anthropic got its compute bill under control, then signed up for half a trillion dollars of future compute.

[ON SCREEN: three numbered cards matching the narration]

NARRATION: If you want to watch how this plays out, track three numbers whenever an AI company reports: gross margin, compute as a share of revenue, and how much of its model it actually owns.

[ON SCREEN: "Watch: 1) gross margin 2) compute % of revenue 3) owns its model?"]

NARRATION: And if you want to see the company at the very bottom of that stack, the one that keeps about three-quarters of every dollar it sells, and what happened when it almost lost its founder, watch our NVIDIA documentary next. Every source for this video is in the description.

[ON SCREEN: end screen, related-video slot]
