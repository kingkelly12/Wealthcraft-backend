# Life events with consequences: plan

The goal: events that feel like real life. A choice changes your home, job, car, credit or relationships,
not just cash and sanity, and what you chose weeks ago can come back. Adulting becomes a second life the
player is invested in.

Status: the engine is built (app/game/story.py, story_text.py, builder scripts/events/build_story_events.py).
Events are written in scripts/events/story/ (new) and scripts/events/upgrades/ (existing ones).

**Decisions (2026-12-01):**
- The first romance card asks two questions, two options each: "I'm a guy / I'm a girl" and "Into girls / guys".
  Romance is part of every life (no opt-out). The player's gender is needed because pregnancy is in.
- The full family arc is in: dates → committed or not → engaged → married, temptation and cheating,
  pregnancy (before or after marriage; the player decides to keep the baby or end the pregnancy),
  raising kids and every cost of it (daycare, school fees...), separation, divorce, alimony, child support.
  Couples of the same sex have children through adoption.
- 600 events with consequences: ~135 upgraded + ~465 new (romance ~110, job ~90, home ~70, credit ~60,
  family and kids ~50, car ~40, friends ~45).
- A life runs 18 to 30, so children reach early school years at most; school fees start at 4.

**Built (2026-12-01):** 464 new events (scripts/events/story/01-12) + 136 upgrades (scripts/events/upgrades/01).
To ship: run migration 20261227000000_life_story.sql, then 20261228500000_event_grammar_fixes.sql (renames: it
must run before the story parts once they've been run once), then 20261228000000_story_events_1..4.sql in order,
deploy the server, then an `eas update` for the app (choice icons, consequence chips, "Your life" card).
To change an event: edit its text file, run
`python3 scripts/events/build_story_events.py --split 4 supabase/migrations/<date>_story_events`, and run the parts again
(they update events in place). tests/test_story_events.py plays every choice of every event.

---

## 1. Rules that make it feel real (and fair)

1. **Consequences build up. They don't arrive out of nowhere.** Losing your flat or your job takes two strikes, or one clearly risky choice marked ⚠️. One innocent tap never ends something big.
2. **Some consequences arrive later.** A choice can schedule a follow-up card 1–6 weeks on ("Your landlord left a letter under the door…"). Players come back to see what happens, and it gives the daily push a real story.
3. **Real life is uncertain.** A risky choice works sometimes, and how often depends on your standing. A boss who likes you forgives a late report; one who doesn't writes you up. Good habits improve your chances; they don't guarantee anything.
4. **There's always a way back.**
   - **Evicted:** you move back home, where rent is zero but sanity takes a hit, and you get a "find a new place" card.
   - **Fired:** job-hunt cards start arriving.
   - **Breakup:** your friends and Mom rally round.
5. **No more than one big consequence a week,** so a bad week can't end your whole life at once.
6. **What's at stake is shown.** The card shows which areas a choice touches. The outcome shows chips like `🏠 Landlord −15 · ⚠️ Warning 1 of 2`. A **Your life** screen shows where you stand in each area.
7. **The money lesson must stay right.** Spending less must never on its own end a relationship. What breaks it is *how* you handle money together: hiding debt, deciding alone or refusing to talk. Talking honestly within your means is the choice that should win over time (see the wedding example in §4).

---

## 2. What the game tracks per player

Some of this exists today; the rest is new.

| Area | Tracked | Today |
|---|---|---|
| **Home** | Where you live: with your parents, renting, or a home you own. Landlord standing (0–100). Warnings. Roommate. | Rentals and moving out exist. Your roommate Sam has a relationship score. |
| **Job** | Employed or not. Boss standing (0–100). Warnings. Fired-from history, which affects your next applications. | Jobs and quitting exist. |
| **Car** | Condition (0–100), insured or not, licence points. | Vehicles exist as owned items. |
| **Credit** | Credit score, credit bureau listing, debts with monthly repayments. | Credit score exists (650 at the start, and it sets mortgage rates). Debts exist. |
| **Family** | Mom (stands for family). | Exists (relationship score). |
| **Friends** | Jordan (best friend) plus a "friend circle" score. | Jordan exists. The circle score is new. |
| **Romance** | Partner: name, pronouns, stage, score. Plus your ex, Riley. | Riley exists. The partner system is new. |

**Romance stages:** single → talking → dating → exclusive → living together → engaged → married. Breaking up can happen at any stage.

**The player's own gender isn't needed.** Events speak to the player as "you", so the player is never "he" or "she" in any text, and the avatar has no gender either. Dating needs one answer: **who you're interested in** (men, women or anyone). The first romance card asks it as part of the story, e.g. Jordan: "So who are we setting you up with?". The answer is changeable later in Settings. Each partner the game creates then gets a name, a face and pronouns that match. Every romance event is written with `{partner}` and `{they}/{them}/{their}`, filled in from that partner, so one event works for every player. A player who never wants romance can choose "Not looking", and romance events stop arriving.

---

## 3. What a choice can do

The list of effects is short and fixed, so 600 events stay consistent.

- **Standing:** `landlord`, `boss`, `partner`, `mom`, `bestie`, `friends`, `roommate`, `car` (condition), `credit` (score), each ±N.
- **Warnings and flags, with a duration:** `warn landlord`, `warn boss`, `uninsured 12w`, `crb_listed 26w`, `photos_taken` (for the deposit chain), `lodger` and so on.
- **Big changes:**
  - Home: `evict` (four weeks to find a place, deposit lost), `move <rent change>`, `move_home` (back to your parents).
  - Job: `fired`, `promoted <+income>`, `laid_off` (with a payout), `new_job`.
  - Car: `car_breakdown`, `car_written_off`, `car_impounded <fee>`.
  - Credit: `debt <amount> <rate> <months>` (a real debt with monthly repayments).
  - Romance: `partner_stage +1`, `breakup`, `move_in` (rent split), `move_out`.
- **Chance:** `40%: … else: …`, with the odds shifted by standing (e.g. +1% per point of boss standing above 50).
- **Follow-up:** `then "The Deposit Return" in 3w` schedules a specific card for this player.

Events also gain **conditions:** stage (`dating+`), flags (`warn landlord`), standing (`boss<40`), `no_job`, `has_partner`, `owns_car`. The existing `requires` (job, rental, vehicle, student_loan, payday) keeps working.

---

## 4. How an event is written

The text format gains one optional effects line under each choice (`>`) and a conditions field.

```
# The Dream Wedding | challenge | Gem | engaged |
{partner} has a folder of dream-wedding photos: 300 guests, a garden venue and a honeymoon on the coast. The estimate is $18,000.
- Plan it together, within what you have | 4000 | 0 | 3 | 0 | You sit down with the numbers. It's smaller than the folder, but {they} chose every part of it with you. {They} cry at the menu tasting.
  > partner +10
- Say it's too expensive, and leave it there | 0 | 0 | -3 | 0 | "Too expensive" ends the conversation. It doesn't end the folder. {They} go quiet for days.
  > partner -25; then "The Wedding Argument" in 2w
- Borrow for the whole thing | 0 | 0 | 6 | 0 | A perfect day, and a loan you'll be paying for three years.
  > debt 15000 18% 36m; partner +15; credit -10
```

…and the follow-up:

```
# The Wedding Argument | emergency | MessageCircle | engaged, flag:dream_wedding_refused |
{partner} brings up the wedding again: "You never even asked what matters most to me."
- Ask, and listen | 0 | 0 | 2 | 0 | It was never the 300 guests. It was {their} grandmother being there. You can afford that.
  > partner +15
- Stand your ground | 0 | 0 | -6 | 0 | The ring goes back in its box.
  > partner<45: breakup; else: partner -15
```

The lesson: refusing to talk about it is what ends the engagement, not the budget. The cheaper wedding *planned together* is the best choice.

The first-date example works the same way:

```
# The First Date Bill | neutral | Receipt | talking |
The bill arrives. $64. {partner} reaches for {their} wallet at the same time as you.
- Offer to split it | 32 | 0 | 2 | 0 | Easy and fair. On the way home {they} text: "same time next week?"
  > partner +10; partner_stage +1
- Check your phone all through dinner, then split it | 32 | 0 | -2 | 0 | You split the bill. {They} split before the second date.
  > breakup
```

---

## 5. Audit: the current events worth upgrading

486 live events were read. **About 135** become consequence events. The rest (~350) are comedy and everyday life: they keep the game light and stay as they are.

### Home (20)
| Event | Upgrade |
|---|---|
| The Noise Complaint | Becomes your loud-music idea: strike 1 is a warning, a second complaint while warned means eviction |
| Landlord Inspection | "Hide everything in the wardrobe": 40% it's found, which is a landlord warning |
| Rent Increase | Negotiate: landlord ≥60 brings it down; <40 means "I won't renew your lease", move within 4 weeks |
| The Bank Holiday Payday | Calling your landlord works only if standing ≥50; otherwise a late fee and a warning |
| The Inventory Check | Photos set `photos_taken` … |
| The Deposit Return | … and disputing wins only if you took them (a chain across months) |
| The Spare Room Lodger | Yes: +$200 a month, a lodger; follow-up "The Lodger Won't Leave" tests the friendship |
| Your Flatmate's Partner Moved In | Say nothing: roommate −; follow-up the partner asks to sign the lease |
| The Rental Bidding War | Offer over: you actually move, rent +$50 |
| The Bedsitter Near Campus | You actually move |
| Two Months' Deposit | You move; the loan app choice adds a real debt |
| The Caretaker's Side Deal | Pay: lose $30 and no house. Landlord route: you move |
| Mould Season | Spray it: 50% it returns, with a health follow-up. Report it: landlord + |
| The Broken Boiler | Pay the plumber: ask for it off the rent (depends on standing) |
| Energy Bill Shock | Roommate standing |
| Locked Out | Wait for your flatmate: roommate − |
| 3am Party Next Door | Join them: a neighbour friend. Call the caretaker: neighbour − |
| The Ceiling Stain | Landlord standing |
| Bills Included? | Argue: landlord −, but the money is back |
| The Landlord's Group Chat | Voice of reason: landlord + |

### Job (29)
| Event | Upgrade |
|---|---|
| The Mouse Jiggler | Buy one: 30% caught, which is a warning (or fired if already warned) |
| Overemployed | A second job: +income, 25% a month caught and fired from both |
| Paid Twice | Say nothing: follow-up clawback plus boss − |
| Wrong Group Chat | "That one's for you boss": boss ± (chance), possible warning |
| Teams Status Watcher | Leave a video playing: chance caught, warning |
| Headhunted | Fake a dentist appointment: chance caught; or a new job offer follow-up |
| Burnout Warning | Push through: follow-up burnout, two weeks off, unpaid |
| AI Is Coming for Your Job | Ignoring it raises your layoff odds in … |
| The All-Hands Pizza | … the restructuring follow-up: laid off unless boss standing is high or you learned the tool |
| Promotion, No Raise | Accept: title now, raise follow-up if boss ≥60. Ask for money: chance of a raise |
| The Salary Negotiation | Ask for 10%: income + (chance by boss standing) |
| Mid-Year Review | Prepare: boss +, raise chance at the next review |
| Pay Transparency | Ask for a raise: income + (chance) |
| Quiet Quitting Accusation | Boss standing |
| The 9 PM "Urgent" Email | Quiet quit: boss −. Do it: boss +, sanity − |
| Expense Report Hell | Leave it: money lost plus a finance warning |
| Return to Office Mandate | Fight for remote: boss −, chance it's granted |
| The Secret Salary Spreadsheet | Add yours: chance HR warning, chance raise |
| End-of-Year Party | Duet with the boss: boss + or embarrassment (chance) |
| The Work Trip | Network: a job-offer follow-up (chance) |
| "Quick call?" | "Sorry, driving!": boss − |
| Train Strike | Ask to work from home: depends on boss standing |
| The Holiday Rota | Colleague and boss standing |
| Promotion by Email | Ask about pay: income + |
| The Interview Outfit, Ghosted by an Employer, The Unpaid Trial Task, The Recruiter's Message, AI Wrote Your Cover Letter | Become **job-hunt** cards for players without a job: good choices raise your chance of an offer |

### Car (7)
| Event | Upgrade |
|---|---|
| The Check Engine Light | Turn up the radio: car −30, breakdown follow-up |
| The Car Service | Skip it: car −20, breakdown chance |
| The Speed Camera | Licence points; 12 points means a suspension (you can't drive for 8 weeks) |
| Insurance Renewal | New third choice, "let it lapse": `uninsured` — an accident card while uninsured writes the car off |
| The Parking Ticket | Appeal: chance refunded |
| A Friend Needs a Lift | Drive them: Jordan + |
| Toll Road Shortcut | The long way: late, boss − |

### Credit (19)
The "Buy Now Pay Later" Trap (real debt plus a missed-payment chance), The Credit Score Glow-Up (credit + over time), Credit Limit Raised ("just for emergencies" brings a credit card debt follow-up), Overdraft Fee, Payday Loan Advert, The Student Loan Email and The HELB Repayment Letter (ignoring them: credit −, bureau listing follow-up), The HELB Clearance Certificate (clearing it gets you the job), The Guarantor Request (signing: 50% you inherit their debt), The Instant Loan App (debt plus a contacts flag, which brings the Debt Collector follow-up), Borrowing to Repay, The Debt Collector Called Your Mum (Mom −), The CRB Listing (clears the flag), The Overdraft on Your Line, The Tokens Ran Out, The SACCO Loan (a real debt), The Cousin Who Owes You, The Treasurer Went Quiet, Two Months' Deposit.

### Family: Mom (21)
"You're the One With a Job", Mum's Birthday, Mother's Day, Father's Day Gift, Sunday Dinner at Mum's, Flights Home, The Family Reunion, The Family Group Chat Typo, The Deepfake Voice Note, Relatives Are Coming (hosting brings a follow-up: they're still there), Black Tax, The Ruracio Committee, Upcountry for Christmas, The Little Sibling's First Day, Your Sibling's HELB Form, The Family TV, Mum's Password, Grandma's Envelope, Dad's Forwarded Messages, The Plus-One Problem, Gift List Spiral.

### Romance (17, once the partner system exists)
"Somewhere Chill", Awkward Date, The Haunted House Date and Hinge Prompt Crisis (a second date, or not), Dating App Fatigue and Run Club Dating Scene (a chance to meet someone), Situationship Status (asking for a label: exclusive or over), Meet the Parents, The Birthday Present Budget ("believe them": partner −), Valentine's Set Menu, The Valentine's Gift Panic, Your Ex's Wedding (going in the revenge outfit: partner −), The Ex Sighting, Your Ex Got a Glow-Up (investigating: partner −), The Ex's Mum Says Hi, Anti-Valentine Party, Everyone is Engaged.

### Friends (22)
Forgot the Birthday, "Let's Just Split It", Your Friend's Gig, Friend Group Breakup, The Long-Distance Friend, The Friend Who Is Always Late, Too Many Birthday Dinners, Stag & Hen Season, Engagement Season, The Wedding Speech (improvising: chance it bombs, friend −), Godparent Duties, Only Calls When Moving, Moving Day, Group Trip Treasurer (fronting the deposit: chance someone never pays you back), Friend Asks for a Reference, Screenshot Leak, The Third Wheel, Work Bestie Is Leaving, The Group Holiday Spreadsheet, The Chama Contribution, The Hospital Harambee, A Friend's Hot Tip.

### Worth retiring
About 15 of the earliest events have one-word choices and no real decision, e.g. The Grocery Tetris, Spider Disappearance ("Burn house"), Mystery Ailment, The Plant Parent, Same Outfit, Sunday Scaries. Better to switch them off than upgrade them.

---

## 6. The 600

**~135 upgraded + ~465 new.** New events are written as storylines (arcs), not one-offs.

| Area | New | Arcs |
|---|---|---|
| **Romance** | ~110 | First dates and second dates; talking stage (left on read, their ex is still around); exclusive (the money talk, phone passwords, holidays together, a job offer in another city); living together (splitting rent by income, the joint account, chores); engaged (the ring budget, the dream wedding, the honeymoon, a wedding loan, guest list wars, dowry and ruracio talks); married (in-laws, a hidden debt revealed, the baby conversation); anytime (the ex texts, temptation on a work trip, the breakup and moving out, starting over) |
| **Job** | ~90 | Performance and warnings, fired and job hunting, promotions and raises, office politics, layoffs and payouts, side hustles that clash with the day job, a toxic boss, changing careers, going freelance |
| **Home** | ~70 | Two-strike noise and eviction, the roommate who stops paying, house hunting and scams, moving back home, the first mortgage, bad neighbours, a landlord selling the building, flooding and break-ins, renters' insurance |
| **Credit** | ~60 | Credit cards and minimum payments, BNPL, loan apps and the spiral, guaranteeing a loan, credit bureau listing and repair, identity theft, mortgage readiness, consolidating debt, a debt payoff plan |
| **Family** | ~50 | Black tax and boundaries, a parent's hospital bill, siblings' school fees, a family business ask, inheritance and land disputes, caring for grandparents, family weddings and funerals |
| **Car** | ~40 | Maintenance chain to breakdown, insurance lapse to write-off, lending your car, traffic police, licence points and suspension, buying used (the hidden faults), car loans, ride-hailing with your car |
| **Friends** | ~45 | Lending money to friends, the group trip, a friend's MLM or forex scheme, friends drifting apart, being there in a crisis, friend-to-partner, a friendship ending |

A mix of everyday and Kenyan settings, in the same voice as the existing events. The game is 18–30 and stays PG-13: dating, breakups and temptation, but nothing explicit.

---

## 7. Build order

1. **Engine (server):** life-state table (standing, flags, partner, stage); effects and conditions on events and choices; chance with standing-based odds; scheduled follow-ups; the one-big-thing-a-week cap; and the actions that carry out the big changes (move, evict, fire, add debt, breakup, move in) using the existing rental, job and debt code. Tests for every effect.
2. **App:** what's at stake on cards, consequence chips on outcomes, the **Your life** screen, the partner setup card, and the follow-up push ("Your landlord left a letter…").
3. **Upgrade the ~135** existing events (effects lines added to the same text files).
4. **Write the ~465 new events** in batches by area, romance first since it's the biggest new system, about 75 per batch, each batch reviewed before the next.
