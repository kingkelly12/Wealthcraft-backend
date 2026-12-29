# Startups: from an idea to an exit

Status: phase 1 backend built (app/game/startup.py, startup_engine.py, startup_lines.py; migration 20270102000000).
The Startup app and The Rich List are next. Numbers tuned by a balance simulation (section 20). Owner: Kelly.
Last updated: 2026-12-21.

## 1. What it is, and why

The startup path is the game's high-risk, high-reward route to real wealth. A player founds a
company, builds a product, looks for customers who really want it, hires a team, raises money from
investors and, if it works, sells the company or takes it public. The payout can be millions, and
on rare occasions enough for the jets, helicopters and megayachts in the Mall.

It runs on the game's weekly turn. Each week the founder makes one or two decisions on a "Run your
startup" card, and the company's numbers move. The founder reads texts from the team and investors,
takes funding offers and decides when to sell.

Most startups fail. The founder's decisions decide the odds, and luck decides the rest. No single
decision guarantees anything.

**Goals**
1. **A real path to the top.** It is the only path where a net worth of $100M or more is
   possible, and the one players talk about.
2. **Retention.** It has a long arc (months of real time) with a checkpoint every few days: a
   launch, the first customers, a funding round, a hire, an offer.
3. **Learning.** Players learn how startups really work: runway and burn, product-market fit,
   unit economics, dilution and the cap table, liquidation preferences, the value of control, why
   most startups fail, and why failing once isn't the end.
4. **Fair risk.** Players can see that it's risky, and see how their decisions shift the odds.
   Failure hurts but is survivable.

**Non-goals (for now)**
- More than one startup per player at a time.
- Real-time events between weekly plays.
- Recreating real companies. Ideas, investors and acquirers are fictional. Teaching text may say
  "companies like…", but the screens never use a real company's name, logo or look.

## 2. Words used in this spec

| Word | Meaning |
|---|---|
| **Founder** | The player running the startup |
| **Company cash** | The startup's own bank balance, separate from the founder's personal cash |
| **Burn** | How much more the company spends than it earns, per game month (4 weeks) |
| **Runway** | Company cash ÷ monthly burn: how many months until the money runs out |
| **PMF** | Product-market fit: how much customers really want the product. Hidden (0–1) |
| **Retention** | Of last month's customers, the share still paying. The visible sign of PMF |
| **ARR** | Annual recurring revenue: this week's revenue × 52 |
| **Round** | One sale of new shares to investors (pre-seed, seed, Series A, B, C) |
| **Pre-money / post-money** | What the company is worth before / after the new money comes in |
| **Dilution** | The founder's share shrinking because new shares were issued |
| **Cap table** | Who owns what share of the company |
| **Option pool** | Shares set aside for employees |
| **Vesting** | Shares that are earned over time (4 years, with nothing until year 1, the "cliff") |
| **Liquidation preference** | At a sale, investors get their money back before everyone else |
| **Exit** | The company is sold (acquisition) or lists on a stock market (IPO) |
| **Acqui-hire** | A bigger company buys a struggling startup mainly to hire its team |
| **Funding climate** | How easy it is to raise right now: hot, normal or winter |

## 3. Who can found a startup

- Anyone aged 18+ in the game, with at least **$1,500** of personal cash to register the company
  and build a first version. Founding costs $500, and the founder chooses how much more to put in.
- One startup at a time. A founder can start another after an exit or a shutdown.
- **Side project or full-time** (chosen at founding, can change later):

| | Side project | Full-time |
|---|---|---|
| Salary from your job | Kept | Stops (you quit) |
| Startup progress | 40% speed | Full speed |
| Settings on the weekly card | 1 (focus only) | All (section 6) |
| Sanity | −1 a week | −2 a week; −4 in a "blitz" week |
| Investors | Pre-seed only | All rounds |

Going full-time is the first big risk the founder takes. The card says so plainly:
"You'd have no salary. You have $4,200 saved, which is about 3 months of your bills."

## 4. Founding (once)

1. **Pick a sector** (section 5). Each one has a different growth pattern, cost profile and risk.
2. **Pick one of three ideas** dealt for that sector. Each idea has a one-line pitch, a
   target customer and a starting price, for example "Bookkeeping for market traders, $9 a
   month", and a rough **market-size hint**: "Small market", "Medium market" or "Large
   market". The hint is honest but noisy: it is the real market size × a random factor (about
   ±60%, see section 7.7). Each idea also has a hidden PMF: some ideas are better than they
   look, and some worse. Picking by the hint is the first skill the path rewards: without it,
   luck decided almost everything in the simulation.
3. **Name the company.** The name is checked like player names are.
4. **Put money in.** The founder moves personal cash into company cash: at least $1,000, and
   more if they like. That money now belongs to the company. It comes back only through salary or an exit (sections 9 and 14).
5. **Co-founder (optional).** Three NPC candidates, each with a skill (tech, sales or ops), a
   trait and an equity ask (20–40%), vesting over 4 years with a 1-year cliff. A co-founder
   speeds progress in their area but owns part of the company. Phase 3: another player as
   co-founder.

The founder starts with 100% of the company (less a co-founder's share). The company starts at
the **Build** stage.

## 5. Sectors

| Sector | Example idea | Revenue per customer | Gross margin | Growth pattern | Capital needed | Special |
|---|---|---|---|---|---|---|
| **Business software** | Shift scheduling for clinics | $40–400 / month | 80% | Slow, steady, predictable | Low | Low churn once it fits; sales staff matter most |
| **Consumer app** | A savings-challenge app | $2–8 / month (most users free) | 70% | Viral spikes, high churn | Medium | Word of mouth can explode or vanish |
| **Fintech** | Small loans for boda riders | A cut of each payment | 50% | Slow start, big later | High | Needs a licence (stage gate); regulation events |
| **Logistics / agritech** | Cold storage for farmers | Per order | 25% | Steady, cash-hungry | High | Thin margins; operations staff matter |
| **Hardware** | Solar cookers | One-off sale | 35% | Long build, then lumpy sales | Very high | A big build cost before any revenue |

The sector sets each formula's parameters in section 7. Picking a sector is the "class pick" of
this path, and the main source of replay value.

## 6. The weekly card: "Run your startup"

When a player has a startup, one of the week's four cards is **Run your startup**. A player with
both businesses and a startup gets both cards, so at most two of the four slots are taken.

The card shows:
- **Runway**, big: "⏳ 7 months of runway". It turns amber under 6 months and red under 3.
- **Last week:** new customers, revenue and burn, with the biggest cause ("Your blog post took
  off +40 sign-ups · 6 customers left").
- **The signal:** retention with an honest note on how sure it is. With 8 customers: "88%
  (8 customers: too few to be sure)". With 400 customers: "71% (solid)". Small samples are noisy
  (section 7.3), which teaches players not to trust early numbers.
- **The stage gate:** a progress bar to the next stage (section 8).

**Settings** (the same pattern as the business Run card: "Same as last week" until changed):

| Setting | Options | Effect |
|---|---|---|
| **Focus** | Build / Sell / Fix / Talk to customers | Where the team's time goes (section 7) |
| **Pace** | Lean / Normal / Blitz | Marketing and tools spend: ×0.5 / ×1 / ×2.5. Blitz costs the founder sanity |
| **Price** | −20% / as is / +20% | Revenue per customer against how many sign up |

**Switching focus costs momentum.** If the focus differs from last week (except a switch to
Talk to customers), the week's progress is 25% lower. The card says so when the player changes
it: "Switching focus slows the team down this week." Sticking with a plan for a few weeks beats
changing it every week.

Hiring, raising and selling happen through texts and the Startup app (sections 10, 13 and 15).
They don't go on the weekly card, so it stays one quick decision.

**The Talk to customers nudge.** It's a learning game, so the game says when a founder hasn't talked to
customers for a while. In Build and Find fit, after 4 weeks without Talk to customers:
- the card shows "💡 5 weeks since you talked to customers";
- a "💡 Founder tip" text arrives, at most every 8 weeks: "It's been 5 weeks since you talked to a customer.
  Founders who do it early pick better ideas and pivot better."
In the simulation, average founders who follow the tip a third of the time shut down 53% of the time instead of
70%, and reach $100M+ exits twice as often as random players (before the nudge, they did no better).

**Fundraising weeks:** while a round is open (section 13), the card shows "Raising: 3 investor
meetings this week". The team's progress drops to 70%, because founders lose time to fundraising.

## 7. The engine (each week)

All money is in dollars. A "month" is 4 game weeks. Every random draw is seeded per startup and
week, so replaying a request can't re-roll it.

### 7.1 State

| Field | Meaning |
|---|---|
| `pmf` | Hidden, 0–1. Rolled from Beta(1.6, 4) at founding (most ideas are weak: mean 0.29), re-rolled on a pivot |
| `market` | Hidden. How many customers the idea could ever have (section 7.7) |
| `quality` | 0–100. How good the product is. Grows with Build |
| `customers` | Paying customers (consumer apps also track free users) |
| `arpu` | Revenue per customer per week |
| `cash` | Company cash |
| `team` | Hires (section 10) |
| `brand` | 0–100, like a business's reputation. Grows with happy customers and press |
| `learning` | 0–100. Grows with "Talk to customers". Improves pivots and the signal |

### 7.2 One week

```
speed        = (full-time ? 1 : 0.4; side project before launch 0.7) × (raising ? 0.7 : 1) × (focus changed ? 0.75 : 1)
engineers    = 0.6 (the founder) + hires × engineering share
sellers      = 0.4 (the founder) + hires × sales share
build_power  = engineers × 3 × (focus == Build ? 1.6 : 0.6) × speed
quality     += build_power × (1 − quality/100)                       # diminishing returns
               (before launch: × 1.4 × (1 + 0.8 × learning/100), and a Talk week builds at 0.9 instead of 0.6)

cac_rise     = 1 + 3 × customers / market                             # the easy customers go first
reach        = marketing_spend / (sector.cost_per_prospect × cac_rise)
             + sellers × sector.sales_power × (focus == Sell ? 1.5 : 0.8) × speed
             + customers × sector.word_of_mouth × pmf² × 100           # only real fit spreads
conversion   = 0.12 × (quality/100)^0.7 × pmf × price_factor × brand_factor
saturation   = max(0, 1 − customers / market)
new          = reach × conversion × saturation × climate.demand × noise(±25%)

fit          = min(0.98, pmf + learning/600)                          # knowing customers helps a little
churn_rate   = sector.base_churn × (1 − fit)^1.5 × (1 − quality/200) × (focus == Fix ? 0.7 : 1)
churned      = customers × churn_rate

customers    = customers + new − churned
revenue      = customers × arpu
gross_profit = revenue × sector.margin
costs        = payroll + marketing_spend + tools_and_office + founder_salary
cash        += gross_profit − costs
```

Payroll is the team × the cost per person per week for the stage: Build $500, Find fit $600,
Grow $800, Scale $1,100, Lead $1,400. Tools and office are $100 + $40 per person a week.

Talk-to-customers weeks add `learning` (+8 a week, falling off as it gets high) and
narrow the noise on the signal. They don't add customers.

### 7.3 The signal

Retention is shown as `true_retention + noise`. The noise shrinks with customer count, roughly
±30 points with 5 customers, ±10 with 50 and ±3 with 500. `learning` narrows it further. The card
always says how sure the number is (section 6).

### 7.4 Pivot

From the Startup app, at any stage before Grow:
- Keeps the team, the cash and 50% of `quality`. Resets customers to 10% of current.
- Re-rolls `pmf` (Beta(1.6, 4)) shifted up by `learning/200`, since customer research leads to
  better pivots. The founder picks the new idea from three, with market hints, as at founding.
- Costs 4 weeks of slower progress (Build counts half).
- Allowed twice. A third pivot needs the board's approval after a seed round.

### 7.5 Running out of cash

If `cash` would go below zero at the end of a week, payroll can't be met. The week's receipt
stops on a **Crunch** card with up to five choices:

| Choice | What happens |
|---|---|
| **Bridge from investors** | Only if you have investors and their confidence ≥ 40. A small note that converts at a 25% discount in the next round. 3 months of runway |
| **Cut the team** | Choose who leaves. Burn drops; sanity −6; brand −5; the team's morale drops |
| **Put in your own money** | Personal cash → company cash (any amount) |
| **Sell now** | Only if an offer exists, or an acqui-hire is possible: a launched product with `quality` ≥ 60 and a team of 3+ (section 14.2) |
| **Shut down** | Section 14.4 |

If none can be taken, the company shuts down.

### 7.6 Two years without fit

After 104 weeks in Find fit (each pivot counts as 26), a card asks the founder to decide:
"It's been two years and customers still aren't sticking. Most founders would close here." The
choices are Close (section 14.4) or One more year. In the simulation, founders who closed at
2 years did better on their next startup than those who held on for 3.

### 7.7 Tuned sector parameters

From the balance simulation (section 20). The market is lognormal: a median and a spread
(sigma), so most markets are modest and a few are huge.

| Sector | Revenue per customer / week | Gross margin | Base churn / week | Cost per prospect | Prospects per seller / week | Word of mouth | Fit target (monthly retention) | Fit customers | Market median (sigma) | Build cost |
|---|---|---|---|---|---|---|---|---|---|---|
| Business software | $35 | 80% | 0.24 | $40 | 8 | 0.004 | 85% | 50 | 3,000 customers (1.2) | — |
| Consumer app | $0.60 | 70% | 0.72 | $3 | — | 0.03 | 40% | 1,000 users | 400,000 users (1.3) | — |
| Fintech | $6 | 50% | 0.40 | $12 | 20 | 0.01 | 70% | 50 | 60,000 (1.2) | — |
| Logistics / agritech | $40 | 25% | 0.40 | $45 | 7 | 0.006 | 70% | 50 | 1,600 (1.1) | — |
| Hardware | $12 | 35% | 0.40 | $16 | 10 | 0.008 | 70% | 50 | 10,000 (1.2) | $60,000 |

A median business software market is worth about $5.5M a year in revenue. The tail (one idea in
twenty) is worth $40M+ a year, and that tail is where $100M+ exits come from.
## 8. Stages

Each stage has a gate. Passing it is a celebration moment (section 15.3) and opens the next funding
round.

| Stage | Gate to move on | Typical game time | Round it opens |
|---|---|---|---|
| **Build** | Launch: `quality` ≥ 30 (hardware: ≥ 50, plus the build cost paid) | 6–16 weeks | Pre-seed |
| **Find fit** | Retention ≥ sector target (business software 85%, consumer 40%, others 70%) for 8 weeks in a row, with ≥ 50 customers (consumer: 1,000 users) | 3–12 months | Seed |
| **Grow** | ARR ≥ $1M | 1–2 years | Series A |
| **Scale** | ARR ≥ $10M | 1–3 years | Series B |
| **Lead** | ARR ≥ $50M | 2–3 years | Series C, IPO from $100M ARR |

Fintech also needs a **licence** before Grow: a 13-week application (an event chain), a $40k
cost, and a 70% chance that rises with `quality` and a compliance hire.

A whole run from founding to a large exit is typically **5–9 game years**. At 4 game weeks a
real day, that's **about 2–4 months of real play**. Failure usually comes in the first 1–2 game
years (2–5 real weeks).

## 9. Money flows: company and founder

- **Company cash and personal cash are separate.** The company pays its own bills. If it dies,
  the founder's personal cash is safe (limited liability), except where section 9.1 applies.
- **Founder salary** comes from company cash: $0 by default, and the founder can set it.
  Investors watch it: a salary above the stage's normal level (pre-seed $0–800/month, seed up to
  $2,500, Series A up to $6,000) lowers investor confidence each month.
- **Weekly top-up:** the founder can set an amount a month that moves from their account to the company every
  week. It's how a side project survives on a salary: in the simulation, side projects without it mostly ran out
  of money before launch.
- **Personal money in:** the founder can move personal cash into the company at any time. It
  buys no extra shares (phase 1). The Startup app shows "You've put in $X" next to every outcome,
  so the lesson is clear.

### 9.1 Personal guarantees

Bank loans for the startup (from the existing Bank) need a **personal guarantee** before the
company has revenue. If the company dies with that loan unpaid, it becomes the founder's personal
debt: the existing loan rules apply, including credit score. The loan screen says so in one line:
"If the company can't pay, you will."

## 10. The team

### 10.1 Hiring

Candidates come from "Find someone" in the Startup app: three people for the chosen role, new each week
(phase 1). Texts in the **Your startup** thread can bring someone too.

| Role | What it adds | Salary range / month |
|---|---|---|
| Engineer | Build power | $1,800–9,000 by level |
| Designer | Quality multiplier (+15%) | $1,500–6,000 |
| Sales | Reach (business software, fintech) | $1,200–7,000 + commission |
| Marketing | Marketing efficiency (+25%) | $1,400–6,500 |
| Operations | Lowers costs (logistics, hardware); needed for the fintech licence | $1,300–6,000 |
| Support | Lowers churn (−10%) | $900–3,000 |

Each candidate has a **level** (junior / mid / senior), a **trait** (one of about 12: "brilliant
but difficult", "loyal", "will leave for more money", and so on) and an **equity ask** from the
option pool (0.1–2%). Salaries rise with each stage.

Hiring before **Find fit** is passed is allowed, but the card warns: "Hiring before customers
love it is the #1 way startups run out of money."

### 10.2 Team events

Through texts: a poaching offer (match it or let them go), a bad hire (the trait shows itself),
burnout (if the pace has been Blitz for 4+ weeks), a star hire asking for a raise. Morale (0–100)
moves with pace, layoffs and wins. Below 40, progress slows 20%.

### 10.3 Layoffs

Allowed any time. They cost the founder sanity (−3 per person, at most −8 a week) and brand. The
remaining team's morale drops by 10.

## 11. Texts: the "Your startup" thread

A new thread in Messages with no relationship bar, using the same system as owner texts: one
question at a time, waiting up to `TEXT_OPEN_WEEKS` for an answer, and a "💡 Founder tip" on some.

- **Team (1–2 a week):** "Our biggest client wants a custom feature, free. It's 3 weeks of work."
  Replies change progress, customers, morale or cash.
- **Investors (monthly, after the first round):** "Can you send the monthly update?" The founder
  sends an honest update or a spin. Spin keeps confidence up now. If the numbers don't back it up
  later, confidence falls further. This is the investor confidence meter (0–100, section 13.4).
- **Market (occasional):** a competitor launches; press wants an interview; a big customer asks
  for a pilot; a regulator writes (fintech).

Texts are written in the same voice as the owner and guest texts: short, specific, human.
Target: **120 texts** across sectors and stages for phase 1.

## 12. The founder's life

- **Sanity:** −1 a week (side project), −2 (full-time), −4 (Blitz week). A crunch costs −6.
  Below 30, decisions have worse outcomes. The text outcomes use the "tired" variants.
- **Partner and friends:** the existing cast text about the founder's absence after 6+ Blitz
  weeks, or a missed event. Their relationships drop if ignored.
- **Lifestyle:** the founder's existing bills continue. Going full-time without savings is
  allowed, and the receipt shows the gap every week.
- **No side gigs:** the startup is the side gig. A player with gigs can't found a company
  (`HAS_GIGS`); a founder can't take a gig (`FOUNDER_NO_GIGS`). A full-time founder also
  can't take a main job (`FULL_TIME_FOUNDER`), and story job offers skip them.

## 13. Funding

### 13.1 Rounds

| Round | Unlocked by | Typical size | Typical post-money | Typical dilution |
|---|---|---|---|---|
| **Pre-seed** | Build stage, any time | $25k–250k | $0.5M–3M | 8–15% |
| **Seed** | Find fit passed | $0.5M–2.5M | $5M–15M | 15–20% |
| **Series A** | ARR ≥ $1M | $5M–15M | $30M–80M | 18–25% |
| **Series B** | ARR ≥ $10M | $20M–60M | $150M–400M | 12–20% |
| **Series C** | ARR ≥ $50M | $60M–200M | $600M–2B | 10–15% |

Each round also tops up the **option pool** to 12%, which dilutes the founder too.

**How a round is priced (tuned):**
- **Pre-seed and seed** are priced on the story: a base of $1.5M (pre-seed) or $9M (seed), ×
  a random factor (lognormal, sigma 0.35) × the climate's valuation factor × √traction.
- **Series A, B and C** are priced on revenue: ARR × 30 (A), × 20 (B) or × 14 (C), × a random
  0.7–1.4, × the climate's valuation factor, × √(1 + yearly growth) ÷ 1.3. The floors are $15M,
  $80M and $250M. Before this rule, a company earning $12M a year was valued at $1.2B in the
  simulation.
- **Series C** needs ARR ≥ $50M, as well as the Lead stage.
- **Rounds are at least 39 weeks (9 months) apart.** Pre-seed is excepted.
- **A round closes once the company is two stages past it.** A company that grew without money raises from where it is: at $1M a year it goes straight to Series A, and a pre-seed still works in Find fit. Within one stage the earlier round comes first (B before C).

### 13.2 Raising

1. In the Startup app, **Start raising**: pick a target amount.
2. The round runs **up to 12 weeks**. Each week, NPC investors meet with you. The chance of a
   **term sheet** that week is
   `10% × traction × climate × (investor confidence ÷ 60) × (side project ? 0.7 : 1)`.
   For pre-seed, traction = 0.5 + quality/60 + learning/200. For later rounds, traction =
   (retention ÷ fit target)³ × min(2, (1 + 13-week growth) ÷ 1.3), between 0.15 and 2.2.
3. Term sheets arrive as cards (section 13.3). Each one expires in 2 weeks.
4. If no term sheet comes by week 12, the round fails. Investor confidence −10, and the climate
   text says why (a pre-seed: a better product and knowing your customers; later rounds: customers who stay, and growth) and that you can try again any time.

### 13.3 A term sheet

```
🧾 Term sheet · Ridgeline Ventures
$1.5M for 18% · values you at $8.3M after the money
1× liquidation preference · one board seat
Option pool topped up to 12% before the money
Perk: their portfolio network (+10% reach for a year)
[Sign] [Ask for more] [Walk away]
```

- **Ask for more:** a 50/50 chance of a better price, and a 20% chance they walk.
- Two term sheets at once: the founder picks. A higher valuation, or the investor with the better
  perk? That's real decision content.
- Liquidation preferences are 1× non-participating in phase 1. In a funding winter, some term
  sheets ask for 2× (section 13.5).

### 13.4 Investor confidence

0–100, starting at 60 after the first round. It moves with monthly updates (section 11), hitting
or missing board targets (section 13.7), founder salary and the honesty of past spin. It shapes
bridge loans, the chance of the next round and, below 25, whether the board acts against you
(section 13.7).

### 13.5 The funding climate

A hidden game-wide state, **hot / normal / winter**, that drifts every 13 weeks. It is tied to the
market engine's booms and crashes (app/game/market.py).

| Climate | Round chance | Valuations | Terms |
|---|---|---|---|
| Hot | ×1.4 | ×1.3 | Clean |
| Normal | ×1 | ×1 | Clean |
| Winter | ×0.5 | ×0.6 | Some 2× preferences; more down rounds |

**Sector heat:** each game year, one sector is "hot" (×1.3 valuations, ×1.2 round chance). It
shows in the news line on the Startup app.

A **down round** is a round at a lower valuation than the last one. It is allowed, and it hurts:
dilution goes up, morale −15, brand −5.

### 13.6 Backer rounds: raising from other players

Built (`app/game/backers.py`; the money moves in `supabase/migrations/20270109000000_backer_rounds.sql`).

- **A round** has a goal, a ready-made pitch, and goes to everyone or only the friends asked (3 a day; a no is final
  for that company). It lasts 3 real days. At half the goal or more it lands; otherwise everyone is refunded. A full
  round lands at once. Up to 3 rounds a company, 26 game weeks apart, from its 4th week and a
  product score of 10 before launch; one opened a day at most.
- **The price** comes from the company's own progress (`E.backer_price`), never from what players pay. Backers' money
  is left out of the founder's net worth.
- **A stake** is a 1x preference with a cap: money back first, or its share if that's more, up to 100x (`E.BACKER_CAP`; rounds
  opened while it was 5x keep 5x). The rest goes to
  the founder. Investors with more in are paid first, and the sheet says so. It can't be sold, and is paid on the cash price even if the founder takes an earn-out.
- **Who can back:** accounts 14 days old with 52 weeks played. At most a quarter of the goal each, and 10% of net
  worth in one company. Not once their life is over. Not with a loan or request open between the two, and no backing each other within a game year.
  No loans between a founder and a backer until the company ends.
- **The founder:** a normal salary at most once backed. No term sheets, buyout offers or pivots while a round is open,
  and none can be opened while one of those is under way.
- **What stakes pay** (`python -m tests.backer_returns 100`, good, average and random founders together): bought while
  building, 7 in 10 get next to nothing, 1 in 10 get 10x or more, and the average is 4 to 5x. Finding fit: 7 in 10, 1 in 10, 4x.
  Growing: 4 to 5 in 10, 1 in 10, 3 to 4x. Scaling: 2 in 10, few, 2x (1 in 10 get 5x). Leading: 2 in 10, none, 1x (1 in 10 get
  2x). 50x or more is 2 to 3 in 100 of the early ones: a sale past $100M, or going public (14.6). At a sale the cap makes no
  money: what a backer doesn't get is the founder's. The price never drops when a company moves up a stage.
- **Ending without a sale** (closed, idle, or the founder's new life): backers get their part of the cash and, once customers
  stay, of a quick sale at a year's revenue (`E.quick_sale_value`). The founder gets what they always did, so closing never pays
  like selling.
- **The end:** backers are paid before the founder at a sale, a shutdown or a new life. A company with backers that
  nobody runs for 60 days is wound up (a warning comes at 53).
- **Its own page** (`company_page`): any player can open a company: its story, growth, investors, backers and open round.
  It shows what the founder sees and has already happened, never the hidden numbers or what the founder made.
- `backers.tick()` runs with the cast-pushes job every 15 minutes: it closes rounds and finishes anything interrupted.

### 13.7 The board (phase 2)

- After the seed round, the lead investor takes a board seat. After Series A, the board is
  2 founders + 2 investors + 1 independent.
- **Board meetings** every 13 weeks (a set-piece card): the board sets next quarter's targets
  (ARR and burn). The founder can push back once.
- **Being replaced as CEO:** possible only if the founder owns **less than 50% of the votes**,
  investor confidence < 25 and two quarters' targets were missed. It arrives as a warning first,
  then a vote. If it happens, the founder keeps their vested shares, the company runs on as an
  NPC-led company with its own drift, and the founder still gets paid at any exit.

## 14. Endings

### 14.1 Acquisition offers

Each week from **Find fit** onward, an offer can arrive (as a text and a card). The chance is
based on ARR, growth, brand, sector heat and climate (about 1–3% a week once growing).

```
🤝 An offer · Halverson Group
$24M for the whole company · 80% cash, 20% their shares
You'd stay for 2 years to earn $3M more (an earn-out)
You own 46%. After investors are paid back, you'd get about $9.1M
Expires in 3 weeks
[Accept] [Counter] [Decline]
```

- **How often:** each week, a chance of 0.4% + 2% × min(1, ARR ÷ $5M) × the climate's valuation
  factor.
- **The price:** ARR × 3–10 × √(1 + yearly growth, capped at 200%) × the climate factor. During
  Find fit, before real revenue, offers come only with the fit customer count reached. They are
  priced on the team and product: (team + 1) × $150k–400k. Acqui-hires are priced on team size
  ($60k–200k a person).
- Growth is measured over 13 weeks and only from a base of 10+ customers, so a jump from 3 to 50
  customers can't produce a huge multiple.
- The card always shows **what the founder would personally get** after the waterfall
  (section 14.3). This is the most important number on the card.
- **Counter:** a 40% chance of +15–30%, and a 25% chance they withdraw.
- After Series A, accepting needs the board's approval (automatic in phase 1).

Phase 1 offers are all cash. The earn-out and payment in the buyer's shares come in phase 2.

### 14.2 Acqui-hire (the soft landing)

When runway is under 3 months and the team has at least 3 people, the Crunch card can offer an
acqui-hire: a small price (often below the money raised), and the founder gets a job offer at
the buyer (a senior salary for 2 game years). Investors usually get less than they put in.

### 14.3 The waterfall (who gets paid at a sale)

1. Debts and bridge notes are paid.
2. Each investor with a liquidation preference takes **either** their preference (1× their money,
   or 2×) **or** their ownership share of the price, whichever is more.
3. Whatever is left is split among shareholders by ownership. Unvested shares don't count.

The receipt shows this step by step, with the founder's line highlighted. Example: a $40M sale
after raising $35M on 1× preferences leaves about $5M for everyone else. A founder who owns 30%
of the company (60% of the ordinary shares) gets about $3M, not the $12M that 30% of the price
suggests. This is the lesson the path is built to teach.

### 14.4 Shutdown

The founder chooses it, or it happens when a crunch can't be met.
- The company's assets are sold (equipment at 20%). Remaining debts are paid from that money,
  then from personal guarantees (section 9.1).
- Investors lose their money. They receive a text: "We're closing the company. Here's what we
  learned."
- The founder gets **founder experience +1** (max 3). On the next startup, each level gives
  +10% to round chances, +5% to `learning`, and one more idea to pick from.
- A **post-mortem card** says what killed it, in plain words ("You hired 6 people before you
  had 20 customers. Your burn was $28k a month."). The same "lesson" voice as the Owner tips.
- The founder can go back to a job. Their CV shows "Founder, 2 years", which counts as relevant
  experience for management roles.

### 14.8 Small companies that never sell

In the first simulation, 16% of good founders were still running a small company after 10 game years, with no
ending in sight. Two endings fix that, and both teach that a profitable small company is worth something:

- **A steady buyer.** From year 3, a company that made money over the last 13 weeks may get an offer from "a
  family office", "a rival twice your size" or "a private buyer": a 2.5% chance a week. The price is 3–6× a
  year's profit or 0.8–1.5× a year's revenue, whichever is more, × the climate. It arrives like any offer.
- **Sell to your team.** From year 5, while profitable, the Startup app shows **Sell to your team** at any time: 2.5×
  a year's profit, or a year's revenue if that's more. It's the founder's own way out.

With both, companies still running at year 10 fell to 12%, and small exits rose to 6.6%, inside the target.

### 14.5 Selling some shares early (phase 2)

At Series B or later, the founder may sell up to 10% of their own shares to the round's investor
(a "secondary"). It turns paper wealth into cash for a home, without selling the company.

### 14.6 Going public

`app/game/listing.py`, `supabase/migrations/20270120000000_startup_listings.sql`. The approved plan, with the reasons:
`docs/STARTUP_IPO_PLAN.md`.

- **Needs** $10M a year in revenue (Lead), 4 game years, growth of 25% a year, no funding winter, a full-time founder who can
  pay the team, no sale, raise or backer round open, and 26 weeks since players last backed it.
- **The run-up** is 26 game weeks: a bank (from the start), the books (week 8: the checks of 27.1, 5% off for each failed one), the
  story (16) and the price (24). A step nobody answers takes the middle way. Offers still come; agreeing to one
  counts as calling it off.
- **On the day** it waits for up to 26 more weeks if it's a winter, the team can't be paid, or growth is under 10% (then the
  founder can list anyway, 15% lower). After that it's called off: −5 morale, and not again for 26 weeks.
- **Price** = yearly revenue × 8 × √(1 + growth) × climate × preparation (0.85 to 1.15), less any bridge loan. New shares are 12% of the company. First
  day: −30% to +80%, +18% on average. Each choice changes the risk more than the average.
- **Shares:** 10 million for every company, so prices look like share prices. Preferences end; everyone holds ordinary shares.
- **After it,** the founder no longer runs it (status `listed`) and can found another. One price a real day, the same for everyone,
  at most 15% a day. Nobody sells for 7 real days; then backers any part, the founder a quarter of their first-day shares each
  week. After 60 days the rest is paid at that day's price.
- **Limits:** a backer gets at most their stake's cap in all. A stake that reaches it keeps that day's price and is paid once
  selling opens. The locks are saved before the day's price, so a day that fails halfway is simply tried again. On the first day anything over the cap is the founder's, as at a sale; later it goes to nobody.
- **Net worth:** until selling opens, half the price for the founder and never more than was put in for a backer; then the day's price.
- **Money** moves in `startup_go_public` and `startup_share_sell`, each all or nothing. The app sends the price and the shares it
  shows, so a second tap or a new price sells nothing.

**Balance** (`python -m tests.listing_returns 60`, 900 good and 900 average founders who all hold out for it): 7% of good founders
and 4% of average ones list. It beats a typical offer from the week they filed 59% and 74% of the time. Middle results for backers of a listed company: building
54 to 59 times, finding fit 34 to 50, growing 17, scaling 4 to 6. Over every stake, listing adds 1.0, 0.7, 0.6 and 0.2 times to the average.

### 14.7 Tax

Payouts show "Set aside for tax ~$X" (15% capital gains, an estimate). As with Staybnb, nothing
is taken automatically in phase 1. Founders selling shares of a listed company see it too.

## 15. The Startup app (screens)

A new app on the Phone: **Startup** (🚀 on indigo).

### 15.1 Before founding
A short pitch for the path, three honest stats ("Most startups close within 2 years. Founders who
talk to customers early do better. A big exit can change your life."), and **Start a company**.

### 15.2 The company screen
- A header with the company name, sector, stage and a stage-progress bar.
- **Runway**, big, with a burn breakdown.
- Charts: customers and revenue, 26 weeks.
- **Signal:** retention with its confidence note.
- **Cap table:** a donut chart, with "You own X%" in the centre and each holder listed.
- **Team:** cards with role, level, trait and salary. Buttons: **Find someone**, **Let go**.
- **Funding:** the history of past rounds, **Start raising**, and any open term sheets.
- **Danger zone:** **Pivot**, **Shut down**.

### 15.3 Celebrations
The same pattern as Staybnb: a full-screen moment for launch, the first paying customer, passing
Find fit, each round closing, $1M ARR, an exit. Each has a Showroom post option and a badge
(**🦄 Unicorn** for a valuation of $1B or more).

**As built:** `components/startup/StartupMoment.tsx` plays them full screen, one at a time (light rays, a pulsing
ring, confetti), from the Startup app, after This Week's receipt, and straight after an exit. Then
`POST /api/startup/seen/` clears them. The Showroom is a shop with no posts, so "Share it" opens the phone's share sheet.
Badges are kept for good in `player_founder.badges`: 📈 $1M ARR, 🏆 $10M ARR (it hides the $1M badge), 🦄 Unicorn, and
🎉 Sold a startup (×N, once per company; an acqui-hire doesn't count). The profile shows them beside the Rich List chips.

## 16. Notifications

- A term sheet or an offer arrived (expires in N weeks).
- Runway under 3 months.
- A round closed, or failed.
- A stage passed.
- (Phase 2) A startup you invested in raised, exited or closed.

## 17. Backend design

- **app/game/startup.py** holds the engine (section 7), stages, rounds, offers, the waterfall
  and shutdown. It follows the pattern of app/game/business.py: pure functions where possible,
  seeded randomness and receipt lines with causes.
- **app/game/startup_lines.py** holds the texts, ideas, candidates and investor names.
- **week_service.complete_week** calls `startup.settle_week` after the business settlement and
  before payday. It returns a receipt line `{label, detail, amount, causes, runway}`, like the
  business lines. Company cash never appears in the founder's personal totals. Only founder
  salary, personal money moved in and payouts touch personal cash.
- **week_service.build_deck** adds the Run your startup card. Together with the business card, at
  most two of the four slots are taken.
- **Texts** use `cast.send` with the character `startup` (in `NO_RELATIONSHIP`), with the same
  queue and `TEXT_OPEN_WEEKS` rules as the owner texts.
- **Climate** reads the market engine's state (app/game/market.py). Sector heat rotates at
  week 1 of each game year.
- **Net worth** counts the founder's shares at the **last round's post-money price × 0.5**,
  marked "paper value". Only an exit makes it cash. This keeps the leaderboard from being
  inflated by valuations alone.

## 18. Data model

| Table | Holds |
|---|---|
| `startups` | id, founder_id, name, sector, idea_key, stage, mode (side/full), pmf (hidden), quality, customers, free_users, arpu, cash, brand, learning, morale, investor_confidence, pivots, founded_week, closed_week, outcome |
| `startup_weeks` | startup_id, week, new, churned, revenue, costs, cash_after, causes (jsonb), signal (jsonb) |
| `startup_holders` | startup_id, holder (founder / cofounder / pool / investor id), kind (common / preferred), shares, preference_multiple, invested, vesting (jsonb) |
| `startup_rounds` | startup_id, round, status (open / closed / failed), target, raised, pre_money, post_money, lead_investor, opened_week, closed_week |
| `startup_offers` | startup_id, kind (term_sheet / acquisition / acquihire), terms (jsonb), expires_week, status |
| `startup_team` | startup_id, role, level, trait, salary, equity, hired_week, left_week |
| `player_founder` | user_id, experience (0–3), startups_founded, best_exit |

**As built (phase 1):** `startups` keeps the engine's numbers in one `state` jsonb (the hidden `pmf` and
`market` included), and the cap table, team, rounds and open offers as jsonb columns, so a week is one read and
one write. `startup_weeks` and `player_founder` are as above. There's no `startup_holders`, `startup_rounds`,
`startup_offers` or `startup_team` table yet; phase 2's player investors will need `startup_holders`.

Row-level security matches the business tables: founders read their own rows. In phase 2,
investors read their holder rows and the updates.

## 19. API

| Method | Path | Does |
|---|---|---|
| GET | `/api/startup` | The current company (or the founding screen's data) |
| POST | `/api/startup` | Found a company (sector, idea, name, money in, co-founder) |
| POST | `/api/startup/plan` | Save the weekly settings (also accepted from the Run card) |
| POST | `/api/startup/mode` | Side project ↔ full-time |
| POST | `/api/startup/money-in` | Move personal cash into the company |
| POST | `/api/startup/salary` | Set founder salary |
| POST | `/api/startup/hire` · `/fire` | The team |
| POST | `/api/startup/raise` | Start or cancel a round |
| POST | `/api/startup/offers/{id}` | Sign, counter or decline a term sheet or offer. `accept` starts diligence (27.1); `accept_earnout` takes the earn-out version (27.2) |
| POST | `/api/startup/pivot` · `/shutdown` | The danger zone |

## 20. Balancing: simulation results and targets

A standalone simulator of sections 7–14 played 150,000 startups (10,000 per sector per policy)
over 10 game years each. The rules above are the tuned result. The first version of this spec
was far too generous: random play made a unicorn 14% of the time, and good play reached a $10M
exit in 2 years.

**The three policies**
- **Good:** talks to customers for 6 weeks first, picks ideas by market hint, keeps a focus for
  4-week blocks, starts as a side project until pre-seed, hires only after fit, keeps 18 months
  of runway, pivots when the signal is clearly below target after 20 weeks, closes after 2 years
  without fit, and sells when growth slows.
- **Average:** reasonable but impatient. Talks to customers for 2 weeks, builds then mostly
  sells, reacts to the signal half the time, hires 3 before fit, blitzes 30% of weeks, keeps
  12 months of runway, and sells at the first offer worth $2M to them.
- **Random:** random focus, pace, team size and roles, random raises, and accepts 30% of offers.

**Results (all sectors).** 2,000 startups per sector per policy, with the small-company endings (14.8) and the
Talk to customers nudge (section 6; the average founder follows it a third of the time).

| Outcome | Good | Average | Random | Target (good play) |
|---|---|---|---|---|
| Shut down | 57.5% | 53.0% | 76.8% | 55–65% ✅ |
| Acqui-hire or exit < $10M | 6.6% | 11.8% | 14.8% | 5–10% ✅ |
| Exit $10M–100M | 12.8% | 17.1% | 5.5% | 10–15% ✅ |
| Exit $100M–1B | 10.6% | 4.9% | 2.6% | 6–10% ✅ |
| Exit $1B+ | 0.7% | 0.1% | 0.2% | ≈ 1% ✅ |
| Still running at year 10 (a small company) | 11.8% | 13.2% | 0.1% | ≤ 12% ✅ |
| Ever valued at $1B+ (🦄) | 2.2% | 0.5% | 0.6% | 1–2% ⚠️ a little high |

Good founders shut down more often than average ones because they close at 2 years without fit (section 7.6),
and they get 2.3× the $100M+ exits.

**By sector (good play)**

| Sector | Shut down | $10M–100M | $100M+ | 🦄 valuation | Character |
|---|---|---|---|---|---|
| Business software | 62% | 21% | 12% | 1.1% | Steady mid-size exits |
| Consumer app | 48% | 10% | 18% | 4.7% | Boom or bust; many still running |
| Fintech | 53% | 9% | 16% | 4.0% | Slow start, biggest exits |
| Logistics / agritech | 70% | 12% | 2% | 0.05% | The hard sector, by design |
| Hardware | 54% | 12% | 8% | 1.0% | Survives, rarely huge |

Logistics stays the hard sector on purpose: thin margins and a hunger for cash are its lesson, and operations
hires (+3 points of margin each, up to 3) are its lever.

**Timing and payouts**
- The median time to shutdown is 2.7 game years for good play (about 5 real weeks), 3.7 for average play and 1.7
  for random play.
- The median time to a $10M+ exit with good play is 4.8 game years (about 2.5 real months).
- A solo founder's median take from a ~$100M exit is about $41M (they keep about 40%). With a co-founder it's
  about half. Target: $30–45M for a solo founder.

**Keep customers (fix) after launch.** It also puts 0.8 of a normal week into the product (sell and talk: 0.6, build: 1.6),
so it counts toward the next stage. 150 founders per sector per policy on the same seeds, 0.6 → 0.8: good play shuts
down 56.5% → 53.7% (just under the target band) and exits at $100M+ 13.3% → 14.8%; average play shuts down 46.5% → 46.9%;
random 77.5% → 77.6%.

**The card (what the player sees).** One goal, one question, one button. Before launch it offers only Build the product
and Learn from customers: sell and fix do nothing without customers, and pace and price only touch marketing and
sign-ups, so an old plan with any of them builds at a normal pace. After launch: Build, Find customers (sell), Keep
customers (fix), Learn (talk). It opens with what last week's choice did, and shows the most urgent warning only.

**The automated test** (tests/test_startup_balance.py) runs simulated founders (tests/startup_policies.py) on
the real engine, so the tuned numbers are the numbers that play. It asserts the good-play targets, plus:
- good play gets at least 1.8× the $100M+ exits of average play, and average beats random;
- logistics has the fewest $100M+ exits;
- "hire 5 before fit" fails ≥ 85% of the time;
- changing focus every week makes less progress in a year than keeping it for 4-week blocks. (Over a whole run,
  fit and luck decide more than momentum: flipping and 4-week blocks shut down at about the same rate. What wins
  is reacting to the signal: fix, talk and pivot.)

## 21. Phases

**Phase 1: the core loop.** Founding (sectors, ideas, money in, NPC co-founder), side project or
full-time, the weekly card, the engine, the signal, pivots, the crunch, stages, NPC rounds with
dilution and term sheets, investor confidence, the team (hire, fire, events), 120 texts,
acquisition offers and acqui-hires, the waterfall, shutdown with post-mortem and founder
experience, tax estimate, the Startup app, celebrations, the balancing test.

**Phase 2: other players and control.** Player investors (section 13.6), the board and being
replaced as CEO, funding climate and sector heat shown in the news, early share sales, venture
debt, investor feeds.

**Phase 3: the top.** IPO and trading the company as a stock, another player as co-founder,
successful founders running their own fund to back other players' startups.

## 22. Learning content (phase 2)

Five short lessons on the Education screen, each unlocked at the matching moment:
1. Runway and burn (at founding).
2. Product-market fit: why talking to customers beats building (first week of Find fit).
3. Your first round: valuation, dilution and the cap table (first term sheet).
4. Liquidation preferences: who gets paid first (first acquisition offer).
5. Why startups fail, and why founders try again (first shutdown).

The texts' "💡 Founder tip" lines carry the same lessons in one sentence each.

## 23. Measuring success

- Share of players aged 20+ in the game who found a startup within 30 days.
- 7-day and 30-day retention of founders against non-founders.
- Share of founders who found a second startup after a shutdown (target ≥ 40%).
- Lesson completion and a quiz-style check on dilution and preferences.
- Leaderboard health: share of the top 100 by net worth held by startup founders (keep it below
  60% so other paths stay worth playing).

## 24. The Rich List

The Rich List is published once a game year and ranks the game's wealthiest players. It isn't
only for founders: anyone can get on it, through any path. It lives inside the Leaderboard
screen, with no new tab (section 24.4).

### 24.1 The lists

| List | Who's on it | Size | Ranked by |
|---|---|---|---|
| **The Rich List** | Net worth ≥ $10M | Top 100 | Net worth |
| **30 under 30** | Game age under 30 and net worth ≥ $1M | Top 30 | Net worth |
| **Founders to watch** | Founders of startups still running | Top 20 | The startup's last valuation |
| **The Billionaires** | Net worth ≥ $1B | Everyone who qualifies | Net worth |

30 under 30 is the list most players can realistically reach, so it matters most for the 18–30
audience. The Billionaires list shows "No one yet. Be the first." until someone qualifies.

### 24.2 Publishing

- **Every 13 real days, for everyone at once** (decided: players each have their own game clock, so a game-year
  schedule would differ per player). Issues are numbered: "The Rich List · No. 4", with the date.
- Net worth is **fixed on publication day**. The issue doesn't change until the next one; the
  live leaderboard keeps moving.
- Unsold startup shares count at 50% of the last valuation and are marked "paper" (section 17).
- Only players who played at least 4 weeks since the last issue are listed.
- **Privacy:** a player can choose "List me as Anonymous". They keep their place, and their entry
  shows a silhouette and "Anonymous".

### 24.3 An entry

```
 #7  ▲ 12   [photo]  Wanjiru K.                        $48.2M
            Founder of Ridgeline · sold in 2034
            🌱 Started with nothing · 29 · New entrant
```

- Rank and the change since the last issue (▲ 12, ▼ 3, or **New**).
- Photo, name and net worth.
- **Where the money came from:** the biggest source of their net worth: "Founder of X, sold in
  Y", "Founder of X" (still running), "Property", "Investing", "Businesses" or "Career". It is
  worked out from what they own and their exits.
- **Their start:** the background from setup ("Started with nothing", "Started with family
  help"). Self-made stories are what people read.
- Tags: **New entrant**, **Youngest on the list**, **Biggest riser**.
- **How long it took:** "got here in 6 years" (years into this life); an exit says "sold after 4 years";
  Founders to watch shows the company's age instead of repeating its valuation.
- Founder rows show **🚀 Start yours →** to players who don't run a startup.
- The full list: a **You** bar at the bottom (your rank and worth; tap to jump to your row, highlighted), and the
  **Anonymous** switch in the header. Founders to watch opens with a **Start a company** card for non-founders.
- 30 under 30 shows age. Founders to watch shows the company, sector, stage and "valued at $X"
  instead of net worth.

### 24.4 Where it lives: the Leaderboard screen, Worth tab

No new tab. The Rich List is wealth, so it lives at the top of the existing **💰 Worth** tab,
above the live ranking.

**The Sanity and Trading tabs are removed.** Ranking sanity rewards playing it safe, the opposite
of what the Rich List celebrates. Trading is one narrow activity whose winners already climb
Worth. That leaves two tabs, **💰 Worth** and **💸 Income**, shown as a two-option switch (a
segmented control) so both labels always show in full. Income keeps its live ranking unchanged.
The server keeps accepting the old sort options, so older app versions don't break.

```
┌──────────────────────────────────────────┐
│ Leaderboard                  You're #212 │
│ [      💰 Worth      |     💸 Income     ] │
│                                          │
│ ┌──────────────────────────────────────┐ │
│ │ THE RICH LIST · No. 4          ✨ gold   │ │  1. The cover
│ │   [#2]    [ #1 ]    [#3]              │ │
│ │  photo    photo     photo             │ │
│ │  $210M    $1.2B     $96M              │ │
│ │ 100 names · next issue in 6 days      │ │
│ │ [ Read the list → ]                   │ │
│ └──────────────────────────────────────┘ │
│                                          │
│ ┌──────────────────────────────────────┐ │
│ │ You're $8.2M away from the list       │ │  2. Your place
│ │ ▓▓▓▓▓▓▓░░░░░░  $1.8M of $10M          │ │
│ └──────────────────────────────────────┘ │
│                                          │
│  [ 30 under 30 ] [ Founders… ] [ 💎 Bil… ]│  3. Side lists (swipe →)
│                                          │
│ Live ranking · updates every week        │  4. The existing list
│  1  photo  Amani O.      $1.31B  📰      │
│  2  photo  Kip M.        $214M   📰      │
│  …                                       │
└──────────────────────────────────────────┘
```

1. **The cover.** A full-width card styled like a magazine cover: dark, with a gold-foil masthead between two
   gold rules and a slow sheen crossing it, and the top 3 on gold podium steps numbered 1–3 (#1 in the middle,
   bigger, on the tallest step). Below them: "100 names · next issue in
   6 days" and **Read the list**. That opens the issue as its own screen, pushed onto the stack:
   a big header, then all 100 entries (section 24.3).
2. **Your place.** One line that changes with the player's position:
   - **On the list:** "You're #34 on The Rich List No. 4" with ▲/▼.
   - **Close (≥ $1M):** "You're $8.2M away from the list", with a progress bar.
   - **Far:** a goal within reach on the live ranking, with the bar: "You're #212 on the live ranking. $18k
     more passes 4 players." (the furthest of the next 10 players that's at most double your worth, or $25k
     more). Under it, the long goal for their age: "30 under 30 starts at $1M. You're at $42k." under 30,
     "The Rich List starts at $10M…" from 30.
   - **Anonymous:** "You're listed as Anonymous (#34)".
   - Listed players see their rank big ("#34", with ▲/▼) and **📣 Tell your followers and squad** (24.5).
   - **Founders to watch hook.** Anyone not on Founders to watch gets a second card: it has no money bar, so it's
     the list a player reaches by starting a company. "Founders to watch has 6 open places. Start a company and
     raise a round to get on it." with **Start a company** (or, for a founder, where their startup stands and
     **Open {company}**).
3. **Side lists.** A row of three cards you can swipe, each a mini cover (title, the #1's photo,
   the entry rule, e.g. "Under 30 · $1M+"). Tapping opens that list's own screen, the same
   layout as the issue. The Billionaires card is shown locked ("No one yet") until someone
   qualifies, then gets a 💎 shimmer.
4. **The live ranking** continues below as it is today, under a "Live ranking · updates every
   week" heading so it's clear what's live and what's published. Players on the current issue
   get a small 📰 marker on their live row.

**Why this works without a tab**
- Wealth stays in one place: the Worth tab now answers both "who's richest right now" and "who
  made the list".
- The cover is the first thing on the default tab, so every visit to the Leaderboard shows it
  without the player looking for it.
- The live list is still one scroll away, unchanged. Existing players lose nothing.
- The side lists sit in one swipeable row, not three more tabs, so the screen stays at two tabs.

### 24.5 Publication day

- A push notification: "📰 The Rich List No. 4 is out. See who made it." Listed players get their
  own: "You made The Rich List No. 4 at #34."
- The first Leaderboard visit after publication plays a short **reveal** over the cover: the
  cover drops in, #3, #2 and then #1 flip over, and the player's own line counts up. It plays
  once per issue.
- **Tell your followers and squad** (once an issue, `POST /api/rich-list/share/`): a line on the player's
  profile timeline ("📰 Made The Rich List No. 4 at #34"), a push and notification to their followers, and a post
  in their squad's feed. (The Showroom is a shop, not a feed, so this replaces the Showroom post.)
- A 📰 beside listed players' names in chats and the Messages list, as on the live ranking.
- Players who drop off are told: "You dropped off The Rich List this year. You were #91."

### 24.6 Rewards for being listed

- A badge on the profile and in chats: 📰 (The Rich List), 🌟 (30 under 30), 🚀 (Founders to
  watch) or 💎 (Billionaires), for as long as they're on the current issue.
- A gold frame on the profile photo.
- (Phase 2) Early places in other players' funding rounds (section 13.6), and a members-only
  chat for each list.

### 24.7 Backend

- **`rich_list_issues`:** id, game_year, published_at.
- **`rich_list_entries`:** issue_id, list (rich / under30 / founders / billionaires), rank,
  user_id, net_worth, source (jsonb), start_background, age, tags, prev_rank, anonymous.
- A daily cron job checks whether 13 days have passed since the last issue, and if so builds the next one from
  `profiles` net worth (with paper value at 50%), exits (`player_founder`), owned assets and setup backgrounds.
  Tables are in migration 20270102000000 (`rich_list_issues`, `rich_list_entries`, `rich_list_prefs`).
- `GET /api/rich-list` returns the current issue: the cover top 3, the side lists' #1, the
  player's own line and the next issue date. `GET /api/rich-list/{list}` returns a full list.

## 25. Open questions

1. **Should personal money in buy shares?** It's realistic, but it makes the cap table harder to
   explain in phase 1.
2. **Paper value in net worth:** is 50% of the last round's price right, or should it be 0 until
   an exit?
3. **Luxury running costs:** the ultra-long-range jet ($68M) costs $281k a month and the megayacht
   ($18.5M) $131k. Are those high enough to keep a $200M founder making choices, or do we need a
   crew, berth or maintenance event chain?
4. ~~A separate founders' leaderboard~~ Answered: Founders to watch on the Rich List (section 24.1).
5. **What does a founder replaced as CEO do each week** (phase 2): an advisory card, or nothing?
6. **Where does the Startup app sit next to the existing businesses?** Can a founder's businesses be
   sold to fund the startup in one step?
7. ~~Small companies that never sell~~ Answered: a steady buyer and Sell to your team (section 14.8).
8. ~~Logistics / agritech~~ Answered: it stays the hard sector (section 20).
9. ~~The Rich List calendar~~ Answered: every 13 real days, for everyone (section 24.2).
10. ~~Average against random~~ Answered: yes, it's a learning game. The Talk to customers nudge (section 6).
11. **Unicorns are a little common** with good play (2.2% against 1–2%). Watch it in real play before changing
    anything: real players won't play as consistently as the simulated good founder.

## 26. Proven ideas

**Why:** to teach that even a famous, proven idea fails when the execution is wrong.

**The ideas.** Five per sector join the eight ordinary ones (13 in all; you're dealt 3, plus one per level of
experience). Each is a model that built famous companies elsewhere, described generically and never by a company's name:

| Sector | Proven ideas |
|---|---|
| Software | Team chat · Online accounting · Video meetings · Signing contracts online · Online shop builder |
| Consumer | Photo sharing with filters · Swipe dating · Music streaming · Resale app · Language lessons with streaks |
| Fintech | Money by text message · Buy now, pay later · Card payments for websites · Phone-only bank · Commission-free trading |
| Logistics | Motorbike ride-hailing · Restaurant delivery · 15-minute groceries · Trucks matched to loads · One-click courier |
| Hardware | Pay-as-you-go solar · Fitness band · Battery-swap motorbikes · Low-cost smartphone · Doorbell camera |

The idea card shows **📚 Proven idea · rivals already here**, its history ("Fifteen-minute groceries raised billions.
Most of those companies closed within three years.") and "Customers want it. Winning depends on how well you run it."

**How they play** (`startup_engine.PROVEN`):
- Customers want it more: the hidden fit is Beta(2.4, 3.8) (mean 0.39) instead of Beta(1.6, 4) (mean 0.29). The market is 1.6× bigger.
- Rivals are already there (`state.crowd` = 0.45). Until quality reaches 80, `rivals()` = crowd × (1 − quality/80)
  takes that share of sign-ups and adds it to churn. Ads cost 45% more. The receipt says "rivals took some of your customers".
- A pivot to an ordinary idea clears the crowd.

**Texts.** 34 in `IDEA_TEXTS`, one or two per idea. Each is the mistake that sank real companies with the same idea:
discount wars, every order losing money, fake profiles, loans not paid back, stations before riders. While you run that
idea, 40% of the weeks with a text pick one of its own.

**The post-mortem** for a proven idea opens with "The idea was proven: others built big companies on it. The execution
is what sank yours." It says when rivals were the problem (quality under 80), and ends with
"💡 Where most companies with this idea failed: …".

**Balance** (1,000 founders per sector and policy, every idea proven):

| | Shut down | Small | $10M–100M | $100M–1B | $1B+ | Running | Unicorn |
|---|---|---|---|---|---|---|---|
| Good | 47.1% | 7.9% | 17.2% | 15.3% | 1.0% | 11.6% | 2.6% |
| Average | 44.3% | 12.5% | 21.7% | 5.6% | 0.3% | 15.7% | 0.5% |
| Random | 77.6% | 13.7% | 5.4% | 3.0% | 0.3% | 0.0% | 0.5% |

Against ordinary ideas (good founders 56.8% shut down, 2.2% unicorn; random 78.1%), a proven idea rewards good
execution and barely helps careless play. `tests/test_startup_balance.py` keeps it that way. Rerun with
`python -m tests.startup_policies 1000 proven`.

## 27. Four exit and survival lessons

Four things founders learn the hard way. Each is a small hook in `startup.py` / `startup_engine.py`, plus texts.

### 27.1 A deal isn't done until it closes (due diligence)

Accepting an **acquisition** or a **steady buyer** doesn't sell the company. It starts **closing**: 4 weeks for an
acquisition, 3 for a steady buyer (`CLOSING_WEEKS`). Selling to your team and an acqui-hire still close at once.

- While closing, the company keeps running. Other offers and any raise are dropped (a no-shop clause). You can't start
  a raise or pivot.
- The Startup app shows **What they're checking**, live:
  1. Investor updates match the numbers (no positive spin still outstanding). Companies with no investors pass.
  2. No texts left unanswered in the last 13 weeks.
  3. Customers holding steady: at least 92% of the count on the day you agreed.
  4. No single customer is 25% or more of revenue (27.4).
  5. No payroll crunch.
- **Risk** = 6% + 10% for each failed check (12% for the investor updates), at most 60%.
- At the end, one roll: under risk × 0.35 the buyer **walks away**. Under risk, the buyer **cuts the price** by
  10% + 5% per failed check (at most 30%): a new offer (`kind: 'retrade'`) you accept or walk from within 2 weeks.
  Otherwise the sale **closes** at the agreed price. A sale that closes in a week plays its moment the next time
  the Startup app opens.
- The texts name what they found, and end with a 💡 Founder tip.

### 27.2 The headline price isn't what you take home (earn-outs)

Half the acquisition offers to a **full-time** founder also come with an earn-out version: 75% of the cash price now,
plus 65% more paid over two years (half at each anniversary), if targets are hit. The headline is 1.4× the cash price.

- Investors are paid first: the waterfall runs on the money paid now. The later money pays out what the founder would
  have gained from the larger price.
- You must stay: the founder joins the buyer (General Manager, $85,000 a year). Leaving that job, or starting a new
  life, forfeits what's left.
- Each anniversary pays its half with chance 50% + 20% × the growth at the sale (up to 100% a year) − 15% if one
  customer was 25%+ of revenue, kept between 25% and 80%. A missed target names why (the buyer reorganised, moved the
  team, changed the targets).
- The offer card shows both: "$4M cash" and "$3M now + up to $2.6M over 2 years if targets are hit".
- One earn-out at a time. If investors' preferences would take all the later money, no earn-out starts. The job is
  tracked by its id, so a promotion at the buyer keeps it. Each part is saved before it's paid, so it never pays twice.

### 27.3 Default alive or default dead

From Find fit, the Runway section and the run card show one line: at the last 13 weeks' growth, with costs as they
are, does the company make a profit before the money runs out?
- 🟢 "Default alive: at this growth you'd make a profit in ~14 months, before the money runs out."
- 🔴 "Default dead: at this growth the money runs out ~8 months before you'd make a profit."
- 🔴 "Default dead: at this growth you never make a profit. Grow faster, spend less, or raise."

`startup_engine.default_alive` projects up to 5 years. When the company goes from alive to dead, a 💡 Founder tip
text explains it (at most every 13 weeks).

### 27.4 One customer too big (customer concentration)

In Grow or Scale, about once a year (4% a week, at most one ask a year), a large company offers a contract worth
60% of current revenue (so 37.5% of the new total), if the team does custom work first (−20% speed for 6 weeks).
- **Sign it** or **Pass** (a 💡 tip about concentration).
- The contract is a fixed weekly amount added to revenue (`state.big`), so it counts in ARR, runway and offers.
- Each week it may leave: 1% + 1.5% if quality is under 60 + 1% if morale is under 40.
- At each anniversary they ask for 20% off to renew. **Give it** (renewed for a year) or **Hold the price** (50% they
  leave). No answer in 4 weeks: they leave.
- When they leave: that revenue is gone that week, morale −10, and a text says how big a share it was.
- The Startup app shows "🏢 {name}: 38% of your revenue" while it's 25% or more. It's also a diligence check (27.1).

## 28. The road to launch, and customer interviews

**Why.** A solo side project took 31 to 83 weeks to launch (8 to 21 real days) with little happening on the way. It now
takes 11 to 17 weeks (3 to 4 real days), or 8 to 12 full-time (2 to 3 real days), with something to do every week.
Hardware is the exception: it still needs the money for its production run first.

**The road.** Idea → 🧪 prototype (a third of the product needed to launch) → 👀 first tester (two thirds) → 🚀 launch →
💵 first paying customer (the week after, or later if a
pivot leaves nobody to pay). A pivot before launch halves the product and takes back the steps it no longer reaches. Each step sends a text, shows on the receipt and gives +3 morale. The first
paying customer also gets a full-screen moment. The card and the app say how many weeks launch is away at this focus.

**Interviews.** In Build and Find fit, one customer a week will talk (two in a Talk to customers week,
once that week's card has been played). The founder picks
one of three questions:
- **Good** (what they really did: "Tell me about the last time this went wrong"): +5 learning. The answer shows how badly
  they want it, against what the sector needs for fit. One in five answers is a step off, because people differ.
- **OK** (opinions: "What features would you want?"): +2, and nothing about the need.
- **Bad** (fishing for a yes: "Would you use something that does this?"): +0.5, and a polite yes whatever the truth is.

Then the game says why. The app keeps a tally of the useful answers, which is how a founder decides to go on or pivot.
Answers suit the customer (someone with a business and staff, someone who works alone, or anyone else), and none comes back until the others have been
heard. Learning from interviews stops at 25: chatting starts it, and going deeper takes a Talk week.

**Balance.** Shutdowns with the cap at 25, 750 founders per row (good play's target is 50 to 68%):

| | No interviews | A mix of questions | Always a good question |
|---|---|---|---|
| Good play | 56% | 57% | 54% |
| Average play | 45% | 44% | 37% |

Without the cap, the average founder's shutdowns fell from 47% to 22%.

**While the week is worked out.** The settlement first marks the company as held (`state.settling`), so anything else that
would change it is refused with "try again in a moment", before any money moves. Without that, a term sheet signed at that
moment could be signed again. The hold ends when the week is saved or fails, or after 60 seconds if the server died.
