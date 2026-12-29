# Taking a startup public: the plan

**Status: approved.** The server (STARTUP_SPEC.md section 14.6 says how it works) and the app screens are built. The bug check is done and its eight findings are fixed. Next: release.

## 1. What it's for

- Gives founders a real choice at the top: sell now for certain money, or list for a bigger, riskier result.
- Gives early backers a road to 50x and more. Sales mostly pay less.
- Teaches how going public works: the preparation, the first-day price, the wait before anyone can sell.

## 2. Who can go public

All of these, shown as a checklist on the Startup screen from the Scale stage on:

| Rule | Why |
|---|---|
| In the Lead stage: $10M a year in revenue | One clear milestone the founder already works toward |
| At least 4 game years old | Buyers of shares want a track record |
| Growing 25% a year or more | A shrinking company has no story to sell |
| Not in a funding winter | Nobody lists in one |
| Founder is full-time, and can pay the team | Same as raising from investors |
| No sale closing, no investor raise, no backer round open | One deal at a time |
| 26 game weeks since the last backer round landed | Friends can't be let in just before |

## 3. The run-up: 26 game weeks

About 6 to 7 real days at 4 weeks a day. The company keeps running, and each step arrives as a card.

| Week | Decision | Options |
|---|---|---|
| 1 | Pick a bank | **Careful:** lower price, smaller swings. **Well known:** in between. **Bold:** higher price, bigger swings |
| 8 | The books are checked | No choice: the five checks a sale uses (27.1). Each failed one lowers the price 5% |
| 16 | Tell the story | **Plain:** no effect. **Ambitious:** price +10%, but a worse first day if growth slows before listing |
| 24 | Set the price | **Low:** raises less, first day usually better. **Middle.** **High:** raises more, more likely to fall |

- **Buyers can still make offers.** An offer during the run-up is the real test: take it, or keep going.
- **If winter comes,** the listing waits, for up to 26 weeks, then is called off.
- **If growth falls below 10%,** the founder chooses: list at a lower price, or call it off.
- **Calling it off** costs 5 morale. They can try again after 26 weeks.

## 4. The price

Company value = yearly revenue x 8 x √(1 + yearly growth) x funding climate x preparation (0.85 to 1.15, from section 3).

- The company sells new shares worth 12% of itself, so everyone else's share shrinks by 12%.
- Every investor's and backer's stake turns into ordinary shares. "Money back first" ends here, and the screen says so
  before the founder files. Backers are told when the run-up starts.

## 5. Listing day

- A full-screen moment: the bell, the company's emoji on the board, the price counting up or down.
- The price moves between -30% and +80% from the listing price, +18% on average. The bank, story and price choices shift it.
- A 🔔 badge for the founder, a line in the company's story, and a place in the next Rich List issue.
- Backers get a push. Followers see it in their notifications only.

## 6. After listing

**The founder steps back.** The company gets a new boss and its weekly work ends for the founder, who keeps their shares and can
take a job or found another company. This also means nobody can push the price up or down by how they play.

**One price for everyone**, set by the game once a real day:
- it follows the company's results (growth carries on from where it was and slowly settles), the funding climate and some luck;
- it moves at most 15% a day;
- players buying or selling never changes it.

**Selling**

| | Backers | Founder |
|---|---|---|
| Can't sell for | 7 real days | 7 real days |
| Then | Any part, any time | Up to a quarter of their listing-day shares each real week |
| Most they can get | Their stake's limit: 100x, or 5x for old stakes | No limit |

- A backer whose shares reach their limit is told, and they're sold at that price once the 7 days are over.
- After 60 real days a larger company buys the rest, and anything unsold is paid at that day's price. So nobody's money waits
  forever, and nobody has to watch a price for months.
- **A founder's new life** gives up their own shares, as now. Backers aren't affected.
- **A backer's new life** gives up theirs, as now.

**Net worth:** until the 7 days are over, a founder's shares count at half their price and a backer's stake at no more than was put in,
as now. After that, both count at the day's price (a backer's, up to its limit).

## 7. What it does to the game

Simulated with the real engine: good and average founders, about 1,000 companies at $10M and 1,000 at $20M. Few reach a listing,
so treat these as rough. They leave out the choices in section 3.

| Founder holds out to list | $10M a year | $20M a year |
|---|---|---|
| Good founders who qualify | 9% | 5% |
| Good founders who list | 6% | 3% |
| Middle result for backers from Finding fit | about 40x | about 75x |
| Middle result for backers from Growing | about 20x | 20x to 35x |
| Middle result for backers from Scaling | about 7x | about 10x |
| Listing beat a typical sale offer the week they filed | 2 in 3 | 2 in 3 |

- **$10M is the better rule.** At $20M half the good founders who filed had to call it off or wait.
- **For founders,** the middle result at $10M was about $116M for a good one, against about $91M from selling that week.
- Money paid for shares comes from the game, as a buyer's does at a sale. A listing pays more on average, so the totals must be
  checked against the leaderboard targets (section 23) before release.

**Targets for the balance test:** 4 to 8% of good founders list; listing beats selling 55 to 70% of the time, never always; the average
return for backers at each stage rises by less than 1x.

## 8. Keeping it fair

- No player can move the price, and everyone sees the same one at the same time.
- The founder and backers wait the same 7 days, so nobody gets out first.
- No new backers in the 26 weeks before filing.
- Each sale of shares is saved and paid in one step, so a double tap or a lost connection can't pay twice.
- A sale is paid at the price on screen. If the price has just changed, the app shows the new one and asks again.

## 9. Screens

- **Startup screen:** the checklist, then a "Going public" card with the week, the next step and the expected value.
- **Before filing:** "List" beside "Sell", with what each would pay the founder at a good, middle and bad result.
- **Company page:** the price, a chart by day, and how long until shares can be sold.
- **Startups you back:** the stake's worth today, how many times their money, and a solid red Sell button (a quarter, half, all).
- **Founder's shares:** in Investments, with the same Sell button and when the next quarter opens.
- **How startups work:** a short section on listing.

## 10. What gets built

**Database (one new migration; none already run is changed)**
- `startup_listings`: one per listed company: listing price, first-day price, today's price, growth now, when selling opens, when it ends.
- `startup_listing_prices`: one price a day, for the chart.
- `startup_shares`: who holds how many, what they put in, their limit, and what they've been paid.
- One function that sells shares and pays the wallet in a single step.
- `startups.status` gets `listed`, which frees the founder to start another company.

**Server:** filing, the four steps, listing day, the daily price (in the job that already runs every 15 minutes), selling, the 60-day end,
net worth, notifications.

**App:** the screens in section 9.

**Tests:** every rule in section 2, each way a run-up can end, listing twice, selling twice, selling as the price changes, limits, both
kinds of new life, the 60-day end, and the balance targets.

**Order**
1. Server, database and balance test.
2. App screens and the listing-day moment.
3. A bug check, then release: migration, deploy, app update.

## 11. Not in this version

- Any player buying shares in a listed startup. The single daily price above is what that would need, so it can be added later.
- The founder staying on as boss after listing.
- Dividends, borrowing against shares, and betting on a price falling.

## 12. Decided

1. **$10M a year in revenue** to qualify.
2. **The founder steps back** after listing.
3. **60 real days** to sell.
