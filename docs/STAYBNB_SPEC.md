# Staybnb: host guests in your spare room

Status: phase 1 built (app/game/staybnb.py). Owner: Kelly. Last updated: 2026-12-19.

## 1. What it is, and why

Staybnb is an app on the player's Phone. Through it they list a spare room, or a sofa bed in a
studio, for short stays. Each week they play, they run it like a small business:
- they set the price;
- guest bookings come in unevenly;
- they answer guests' texts;
- they choose who cleans;
- they read a monthly profit-and-loss statement.

Owners and renters can both host. A renter needs the landlord's permission. Without it they risk
a warning and then eviction.

**Goals**
1. **Retention.** Players get a reason to come back every week: price decisions, a calendar that
   fills up, guests to answer and reviews to read.
2. **Learning.** Players learn how a small business really works: revenue against profit,
   occupancy, pricing, seasonality, fixed and variable costs, platform fees, reputation, risk,
   the value of their own time, and steady income against uneven income.
3. **Realism.** It pays on average, but no week is guaranteed.

**Non-goals (for now)**
- More than one listing per player (see the phases in section 17).
- Guests who are real players.
- Anything that happens in real time between weekly plays.

**Branding.** Staybnb has its own look: its own colour (not coral pink), its own icon (🛏️ on
teal) and its own wording. Teaching text may say "short-stay platforms like Airbnb". The app's
screens never use another company's name, logo or look.

## 2. Words used in this spec

| Word | Meaning |
|---|---|
| **Host** | The player running the listing |
| **Listing** | The room (or sofa bed) on Staybnb |
| **Stay** | One booking: a guest and a number of nights |
| **Turnover** | A guest checking out, after which the room has to be cleaned |
| **Market price** | The going nightly rate for a room like theirs, shown as a hint |
| **Occupancy** | Booked nights divided by nights the room was open |
| **Room value** | What the room is worth a month to a roommate (used for pricing) |
| **Week** | One played game week, which is 7 nights |

## 3. Who can host

A player can host when all of these are true:
1. They live in a place: a rental they hold the lease on (`player_rentals`, active), or a home they own and live in (`player_homes.lives_in`).
2. They are not someone else's roommate. Roommates can't list a room in someone else's place.
3. They have a free room. Free rooms = `roommates.spare_rooms(place)` − active roommates − pending roommate invites.
   - That number is always at least 1 for a studio or one-bed, which offers a **sofa bed** (see 3.2).
4. They don't already have a listing. There is one listing per player in phase 1.

### 3.1 A room is a roommate or a guest room, not both

- The spare-room count is shared. A room with a roommate in it can't be listed, and a listed room can't be offered to a roommate.
- `roommates.invite` must count the active listing when checking capacity, the same way it counts pending invites. Its error then reads: "Every spare bedroom is taken, promised or on Staybnb."
- This is deliberate. The two choices for a room are the feature's main lesson:

  | | Roommate | Staybnb guest |
  |---|---|---|
  | **Income** | Steady and guaranteed | Higher on average, but uneven |
  | **Effort** | None | Weekly work |
  | **Risk** | Low | Higher |

### 3.2 Bedroom or sofa bed

| Place | What can be listed | Effect |
|---|---|---|
| 2 bedrooms or more | A **bedroom** | Full price |
| Studio or one-bed (`bedrooms` ≤ 1 or null) | A **sofa bed** in the living room | The room's value is half the rent (vs. rent ÷ bedrooms), so its price is already lower; no extra discount. Furnishing is capped at Basic. Rating is capped at 4.6. Sanity cost × 1.5 (strangers on your sofa). |

### 3.3 Renters: the landlord's permission

The listing has a `permission` state:
- `owner`: the player owns the home. No permission is needed.
- `none`: a renter who hasn't asked.
- `pending`: a renter who has asked, waiting for the landlord's answer.
- `approved` or `refused`: the landlord's answer.

**Asking** (the button on the setup screen and the listing screen):
- The landlord answers at the end of the player's next week, in a text from the "Landlord" (a new cast character).
- The chance of approval depends on the rental's `property_type`:

  | Property type | Chance of approval |
  |---|---|
  | studio | 25% |
  | apartment, flat | 40% |
  | townhouse, house, bungalow | 60% |
  | anything else (premium) | 35% |

- **Approved:** permission becomes `approved`. Rent rises by a **hosting fee of 10%** of the monthly rent, effective next game month and stored in `permission_rent_uplift`. The fee is shown in the monthly statement and in the Homes screen's rent figure.
- **Refused:** the player may ask again after **13 weeks**.
- Moving to a new rental resets permission to `none`. Closing the listing doesn't: the same landlord remembers their answer, the 13 weeks and any strike.
- **The lesson:** the landlord takes a cut and some say no. Read the lease before you build a business on it.

**Hosting without permission** is allowed, and it is risky. The game won't stop the player. It
warns them once, plainly, before they list ("Your lease doesn't allow short stays. If your
landlord finds out, you could be evicted."). The player confirms with "List it anyway".

### 3.4 Getting found out, and eviction (renters without permission)

At each week end, while an unpermitted listing has guests, roll **found out** with this chance:

```
p_found = 0.01 + 0.008 × stays that started this week + 0.06 if a "noise" or "party" guest event happened this week
```

Each discovery adds a strike to the listing.

**Strike 1: a warning.**
- Story event: "A Letter From Your Landlord".
- Choices:
  - "Stop hosting": the listing closes. Upcoming bookings are cancelled with no rating penalty, because the platform allows "landlord issue" cancellations. The strike stays on record for this rental.
  - "Ask for permission now": a permission request goes out at half the usual chance. The listing is paused while the landlord decides.
  - "Keep going quietly": nothing changes, and `p_found` doubles from now on.

**Strike 2: an eviction notice.**
- Story event: "Eviction Notice". The listing is frozen at once (`status = frozen`).
- Every upcoming booking is cancelled as a **host cancellation**: −0.3 rating each, capped at −1.0, and Superhost status is lost.
- **Four weeks later**, follow-up event "Moving Day":
  - the lease ends through the normal move-out path (`rental_routes.move_out` logic, moved into a shared `rentals.end_lease(uid, reason)`);
  - `roommates.end_all_for` runs, and the player's roommates are told;
  - the player moves back in with their parents, which is the existing fallback.
- **Consequences:**
  - Credit score −40, recorded as "Eviction record".
  - For **26 weeks**, renting a place with rent above the cheapest 30% of listings is refused: "Landlords want references".
  - The listing closes, and the furniture is resold at 30% of what it cost.

**Moving out during the 4 weeks** counts as the eviction: same credit score drop, same references rule. A new life clears it. The app warns a host before anything that moves them out.

**A warning belongs to its listing.** It closes with the listing and can't touch the next one. Asking after the landlord has already said yes changes nothing.

Owners can't be evicted. Their risk shows up as neighbour complaints in guest events, which hurt the rating.

Event titles must not contain "into" or "table" followed by another word (they trip the Supabase SQL Editor).

## 4. Setting up (once)

The setup flow is a short sheet with four steps.

**1. Room.** Bedroom or sofa bed, decided automatically from 3.2. It shows the room value and the
market price.

**2. Furnishing tier.** This is one-off capital, paid from the wallet. A player who can't afford
it sees the "You're $X short" alert with the ask-a-friend offer, as on the Homes screen.

| Tier | Cost | Price multiplier | Base review | Cleaner cost per turnover | Supplies per night |
|---|---|---|---|---|---|
| Basic | $400 | 0.85 | 4.4 | $12 | $5 |
| Cosy | $1,200 | 1.00 | 4.6 | $15 | $6 |
| Boutique | $3,000 | 1.30 | 4.8 | $22 | $9 |

The sofa bed is Basic only.

**3. House rules.**
- **Parties allowed:** off by default. Turning it on gives demand × 1.08, but the damage chance rises from 3% to 8% per stay and the noise events come in.
- **Minimum nights:** 1, 2 or 3. A higher minimum means fewer turnovers but fewer bookings: demand × 1.0, 0.92 or 0.85.

**4. Price.** A nightly price, set with a slider, pre-filled at the market price.

**Cleaning mode** (it can be changed any time):
- **I'll clean (DIY):** costs nothing. −2 sanity per turnover (sofa bed −3), at most −6 a week.
- **Cleaner:** the tier's cleaner cost per turnover, and no sanity cost.
- **Co-host:** takes 18% of revenue. Covers cleaning and **answers guest texts for you**, always with the "good host" reply. No sanity cost, but a smaller cut.

## 5. Pricing

```
room_value = rental.monthly_rent ÷ bedrooms          (renter)
           = home.market_rent ÷ bedrooms              (owner)
           ← sofa bed: 0.5 × the place's monthly rent (studios and one-beds)

market_price = round(room_value × 0.11 × tier_multiplier × sofa_factor, to the dollar)
```

For example, a room worth $500 a month at Cosy has a market price of $55 a night. Rent rises with
game inflation, so the market price follows it automatically.

- **The slider** runs from 40% to 200% of the market price.
- **The hint under it:** "Rooms like yours: $48–62".
- **The forecast:** "Likely 35–55% booked next weeks", worked out from the formula in 6.1 at the current price.
- **Price changes apply only to new bookings.** Stays already booked keep their price. The UI says so: "Booked stays keep the price they were booked at."

## 6. The booking engine

It runs at the end of each played week, inside `week_service` (see section 13). The random
numbers come from `random.Random(f"{uid}:{week}:staybnb")`, so a week can't be replayed for a
better result. That also makes tests repeatable.

### 6.1 Chance that a night gets booked

```
p_night = clamp(BASE × season(month) × weekday(day) × quality × price_factor × boosts × rules × week_shock × month_shock, 0.02, 0.95)

BASE         = 0.85
quality      = tier_quality × rating_factor
tier_quality = Basic 0.95, Cosy 1.00, Boutique 1.08
rating_factor= (rating ÷ 4.6) ^ 4          (no rating yet: 1.0)
price_factor = 2 ÷ (1 + e^(K × (price ÷ market_price − 1))),  K = 3.4
boosts       = × 1.25 for the first 4 weeks listed ("New" badge) · × 1.15 Superhost
rules        = parties × min-nights factor (section 4)
week_shock   = this week's city demand: uniform 0.7–1.3 (a conference, a quiet week)
month_shock  = this game month's demand: uniform 0.6–1.4 (a good season, a bad one)
```

**The price curve.**
- A plain elasticity, `(market ÷ price)^e`, can't be balanced. It always rewards pricing very
  low or very high, which the simulation in section 16 confirmed.
- This S-curve equals 1.0 at the market price. It falls away faster the further the price moves
  above the market.
- Profit peaks at about **1.0–1.2× the market price**. Both a greedy price and a dumping price
  earn less.
- So the "Rooms like yours" hint is a sound starting point, and a little above it pays in good
  seasons. That is the lesson to discover.

**Weekday factors:** Mon–Thu 0.8 · Fri–Sat 1.5 · Sun 0.9.

**Season factors**, by game month (`week % 52`, months of 4.33 weeks). The year follows Kenyan
seasons:

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.80 | 0.85 | 0.95 | 0.75 | 0.75 | 0.95 | 1.10 | 1.25 | 1.00 | 0.95 | 0.85 | 1.35 |

April–May are the long rains, August is the safari peak, and December is the holidays.

### 6.2 Booking ahead

At each week end the engine fills nights for the **next three weeks**. Bookings arrive ahead of
the stay, so the calendar fills gradually. That gives the player something to anticipate.

- **Lead shares:** 3 weeks ahead 25%, 2 weeks ahead 35%, 1 week ahead 40%.
- **For each free night** in those weeks, the chance it starts a new stay is:

  ```
  q = p_night × LEAD_SHARE[lead] ÷ (1 − share already decided for that night) ÷ MEAN_STAY
  ```

  - The first division keeps a night's total chance near `p_night`.
  - `MEAN_STAY` (2.42 nights, the mean of the length table below) is there because one stay
    fills several nights. Without it, rooms end up ~70% booked instead of ~55–60%.
- **Stay length** is drawn from: 1 night 30% · 2 nights 30% · 3 nights 20% · 4 nights 10% · 5–7 nights 10%.
  - It is cut short by the next booked night or the end of the 3-week horizon.
  - It is raised to the minimum-nights rule; if that doesn't fit, there's no stay.
- **Each stay records** the guest (name, emoji and a short line, from the catalogue in `staybnb_lines.py`), the price at booking, and `booked_week`.

### 6.3 Cancellations

- **Guest cancellations:** at each week end, each upcoming stay may be cancelled by the guest: 3% within a week of the stay, 1.5% earlier (`LATE_CANCEL`, `EARLY_CANCEL`).
  - More than a week before the stay, it's free.
  - Within a week of the stay, the host keeps 50% of the first night.
  - A cancelled guest gets a line in the next receipt: "Wanjiru cancelled (you keep $27)".
  - Extra nights they had added go too.
  - A guest who added nights is already in the room: they only send texts that suit that (`STAYING_ON`).
- **Closing or moving:** nights already hosted and cancellation fees still owed are paid, and a text says how many guests were cancelled and what the furniture sold for.
- **Host cancellations** (closing the listing, freezing it, or a "cancel this stay" reply): −0.3 rating each, capped at −1.0 per week, and Superhost is lost.

### 6.4 The player doesn't play

Game time moves only when the player plays a week, so nothing happens in between: no bookings,
no costs, no penalties. Real-world gaps are never punished.

## 7. Money: weekly settlement and monthly statement

### 7.1 At each week end, for the nights just played

```
revenue  = Σ booked nights this week × that stay's price
fee      = 3% of revenue                    (platform host fee)
cohost   = 18% of revenue                   (if co-host mode)
cleaning = turnovers this week × cleaner cost (cleaner mode)
supplies = booked nights × supplies per night
damage   = guest damage this week, if any (section 9)
net      = revenue − fee − cohost − cleaning − supplies − damage
sanity   = DIY turnovers × −2 (sofa −3), at most −6 · plus guest-text effects
```

- Money moves through `BalanceService`. Credit `net`, or debit it when negative, with category `staybnb`.
- One row goes to `staybnb_weeks`, unique per (listing, week), so settling twice does nothing.
- The row is saved before the money moves. A payment that fails shows "payout delayed" and is retried with the next weeks (up to 4), after checking the transactions ledger so it's never paid twice. A week that couldn't be settled at all is settled with the next one.
- An unpaid week is still retried after its listing has closed. Until it arrives, the app and the statement say it's on its way.
- Closing looks everything up before it changes anything. What the sale owes the player is saved on the listing (`owed`) in the same step that closes it, so a payment that fails arrives with a later week.
- Every payment carries its listing's reference (`Staybnb: week 10 · ref 3F9A1C`), which is how a retry knows whether it already arrived. A retry is claimed first and waits 2 minutes, so two requests can't both pay.
- A new life drops money still owed from the old one.
- A loss takes only what the player has, and the receipt shows that amount.
- **The week receipt** gains a Staybnb line: "🛏️ Staybnb: 5 nights · +$212 (2 guests, ⭐ 4.8)". It's included in `totals.cash` and `totals.sanity`.
- **A dead week** says so honestly: "🛏️ Staybnb: no guests this week (rainy season)".

### 7.2 Monthly statement (every 4th week, with payday)

A **P&L card** in the Staybnb app, plus a line group in the month summary:

```
Revenue            $908   (16 nights · avg $56.75 · 53% booked)
Platform fee       −$27
Cleaning           −$113
Supplies           −$99
Damage              $0
Hosting fee        −$146   (renters with permission: the landlord's 10%)
Profit             $523
A roommate would have paid you: $500
```

- **Tax:** no tax line. Tax on side income differs by country, so the game doesn't estimate it.
- **Profit in the app** during the month takes off the hosting fee in weekly shares, so it ends on the statement's figure.
- **Hosting fee:** charged with the rent, as part of the rent (`monthly_rent + uplift`). It is shown separately here so the cost of permission is visible.

## 8. Reviews and rating

Every completed stay produces a review:

```
stars = tier base
      + cleaning: DIY +0.0 · cleaner +0.1 · co-host +0.1
      + condition: −0.1 per 10 points below 70 (section 9)
      + this stay's guest-text outcome (−0.8 to +0.3)
      + noise: uniform −0.4 to +0.4
      → clamp 1.0–5.0, round to 0.1; the sofa bed caps at 4.6
```

- **Review text** is chosen from bands in `staybnb_lines.py`. Example: ★4.8 "Spotless, and the host left chai sachets. Would stay again."
- **Rating** = the mean of the last 20 reviews. Below 3 reviews the listing shows "New" and the demand formula uses 1.0.
- **Superhost** (phase 2): at least 10 completed stays, a rating of 4.8 or more, and no host cancellations in the last 26 weeks. Gives × 1.15 demand. It is lost if any condition fails.
- **Sanity:**
  - a 5.0 review: +1 sanity, and Jordan may text a brag line;
  - a review of 3.5 or below: −2 sanity.

## 9. Wear, damage and cover (phase 2)

- **Condition:** starts at 100 and drops 1.5 per stay. Below 70, reviews suffer (section 8).
  - "Refresh the room" costs 35% of the tier's price and restores 100.
- **Damage:** each stay has a 3% chance of damage (8% with parties allowed), costing $50–$400.
  - **With host cover** ($8 a week): the platform pays 80%.
  - **Without cover:** a guest text "The lamp didn't survive 🫠". Reply "File a claim" (a 50% chance of $X back, paid 2 weeks later) or "Let it go" (you pay, and the review improves by 0.2).

## 10. Guest texts (the weekly "running it" part)

- **Where they go:** a new Phone thread, `character = 'staybnb'`, shown as "Staybnb · Host inbox", using the existing `cast_messages` table and its replies.
  - The landlord gets their own `character = 'landlord'` thread.
- **How many:** up to 2 guest texts a week, sent at week end about upcoming or current guests. This is separate from the cast's limit of 2 texts a week.
- **Each text** has 2 replies. Their effects come from the existing reply effects (`cash`, `sanity`) plus new ones, applied when the stay is settled:
  - `stars`: a change to that stay's review;
  - `cancel`: a host cancellation of the stay;
  - `damage`: a damage cost;
  - `extra_nights`: the guest stays longer.
- **No answer** by the end of the next week applies the "no reply" outcome: −0.3 stars on that stay.
- **Co-host mode** answers automatically with reply A, marked "Answered by your co-host".
- **Pushes** use the cast's existing push timing (`PUSH_DELAY`, only if unread).

**Starter catalogue** for phase 1, 12 texts. Every guest name is filled from a varied pool of
Kenyan and international names.

| Key | Guest says | Reply A | Reply B |
|---|---|---|---|
| early_checkin | "landing at 7am 😩 any chance I can drop my bag early?" | "Sure, come at 9" (−1 sanity, +0.2★) | "Check-in is 2pm, sorry" (−0.1★) |
| extra_guest | "my cousin's in town, can she crash one night? we'll pay" | "+$15, house rules apply" (+$15) | "Sorry, one guest only" (0) |
| cold_shower | "the shower's ice cold 🥶 is that normal" | "Fixing it now, $40 call-out" (−$40, +0.2★) | "Give it 5 minutes to heat" (−0.4★) |
| pay_offsite | "can I pay you cash and skip the app fee? saves us both 😉" | "Everything goes through Staybnb" (0, lesson toast) | "Sure, send it" (−the stay's revenue: the guest vanishes. Lesson: off-platform payment is a scam pattern) |
| long_stay | "loving it. could I book 2 more weeks at a discount?" | "15% off, deal" (+7 nights at 85%) | "Full price only" (50%: +7 nights at 100%) |
| party_noise | "hey just a few friends over tonight 🎉" (parties off) | "No parties, please keep it down" (−1 sanity, 0) | "Fine, just this once" (+renter p_found +0.06, damage chance ×2, −0.2★) |
| lost_keys | "locked out 😭 where's the spare" | "On my way" (−2 sanity, +0.3★) | "Locksmith number coming" (−$30) |
| local_tips | "best nyama choma near you?? 🍖" | "Send your 3 favourite spots" (+0.2★) | "Google is your friend" (−0.2★) |
| late_checkout | "flight's at 9pm, can I check out at 4?" | "Sure, safe travels" (+0.1★, the next turnover is rushed: DIY −1 sanity) | "Checkout is 11, sorry" (0) |
| wifi_down | "wifi's down and I have a work call in 20 😬" | "Hotspot from my phone" (−1 sanity, +0.3★) | "Router's in the hall, restart it" (−0.1★) |
| review_bribe | "I'll leave 5 stars if you refund one night" | "Not how reviews work" (0, lesson toast) | "Deal" (−one night, +0.5★ this stay; 20% chance the platform spots it: −0.5★) |
| neighbour | (Neighbour) "your guests left the gate open again" | "So sorry, I'll remind them" (0) | "Not my problem" (renter p_found +0.04; owner −0.2★) |

Phase 2 grows the catalogue to about 40 texts, adding:
- the partner or a real roommate reacting ("why is there a stranger in the kitchen");
- Mom's views ("you let STRANGERS sleep in your house??");
- a guest who leaves a gift.

The "Partner" and "Mom" lines go through the existing cast, not the Staybnb thread.

## 11. The Staybnb app (screens)

The entry is a new **Phone** tile, "Staybnb", 🛏️ on teal. It shows a badge with unanswered guest
texts and the week's bookings.

### 11.1 Before listing

- **Not eligible:** say why, with a link to the fix. "You live at Kim's place: only the leaseholder can host." / "All your spare rooms are taken."
- **Eligible:**
  - a hero card: "Earn from your spare room";
  - room value against expected earnings: "A roommate pays ~$500/mo. Most months, hosts here make $430–920, depending on the season and how they run it.";
  - then setup (section 4).
  - Renters see the permission card first: Ask your landlord / List without asking (with the warning).

### 11.2 The listing screen

1. **Header:** room name and photo (the place's photo), rating ⭐ 4.7 (12 reviews) or "New", and the Superhost badge or progress "7/10 stays".
2. **Calendar:** the next 4 weeks as 28 day cells. Each cell is booked (with the guest's initial and colour), free, or past. Tapping a booked cell shows the guest, nights and price. Cells that fill at week end animate in, one after another.
3. **Price:** the slider, the market hint and the occupancy forecast (section 5).
4. **This month so far:** revenue, profit and occupancy. "See statement" opens the P&L (section 7.2).
5. **Cleaning:** DIY / Cleaner / Co-host, each with its cost or sanity impact.
6. **Status:**
   - Listed / Paused. Pausing blocks new bookings and keeps the existing ones.
   - "Close listing": a confirm dialog listing the consequences, including host cancellations and furniture resold at 30%.
7. **Renters:** a permission chip. "✅ Landlord approved (+$146/mo)" / "⚠️ No permission (strike 1 of 2)".

### 11.3 Celebrations

They reuse the existing `celebrate` and keep their animations:
- the first booking;
- the first 5★ review;
- Superhost;
- the best month so far.

## 12. Notifications

- **Booking push:** at most one per week end, combined. "🛏️ 3 new Staybnb bookings: $420 coming up". It is sent only if something new was booked.
- **Guest texts and the landlord:** through the cast's push timing, so they arrive only if unread.
- **Eviction notice:** a push straight away, because it's serious and the player needs to know.
- **Settings:** everything respects the player's notification settings, with a new "Staybnb" category.
- **Never:** a real-time push between weekly plays asking the player to come back.

## 13. Backend design

**New modules**
- `app/game/staybnb.py`: eligibility, setup, pricing, the engine (6), settlement (7), reviews (8), permission and strikes (3.3–3.4), and `state(uid)` for the app.
- `app/game/staybnb_lines.py`: the guest pool, texts and review lines.
- `app/routes/staybnb_routes.py`: the routes in section 15.

**Hooks into existing code**
1. **`week_service` week end, before the receipt totals.**
   - Call `staybnb.settle_week(uid, week)`. It returns `{nights, revenue, net, sanity, line, events}`.
   - Add `net` and `sanity` to the totals, and the line to the receipt.
   - Then, in the parallel block, `staybnb.after_week(uid, week)`, which:
     - books the next weeks;
     - runs cancellations;
     - sends texts;
     - rolls "found out";
     - answers permission requests.
   - Both are guarded like the other week steps: a failure is logged and never blocks the week.
2. **Monthly job (`monthly_loan_deductions`):**
   - a Staybnb group in the month summary (the statement in 7.2);
   - the hosting fee added to rent for approved renters.
3. **`roommates.invite` and `roommates.state`:** count the active listing as a room in use (3.1). `rooms_free` and `can_invite` follow.
4. **Moving out, buying or moving into a home, selling a lived-in home, a new life:** close the listing.
   - Upcoming bookings are cancelled without a rating penalty, because the move forced it.
   - Furniture is resold at 30%.
   - Exception: eviction counts as a host cancellation (3.4).
5. **Cast replies:** the reply handler routes `character in ('staybnb', 'landlord')` replies to `staybnb.reply(uid, message, reply_id)`.
6. **Story follow-ups:** "A Letter From Your Landlord", "Eviction Notice" and "Moving Day" use the existing follow-up event system.
7. **Week cards:** a new `requires: 'host'` gate, for a few host-themed everyday cards in phase 2.
8. **Credit score:** an "Eviction record" −40 through the existing credit adjustment.
9. **Rentals:** a 26-week "references" block on expensive rentals after an eviction, checked in the rent route.

## 14. Data model

Migration `supabase/migrations/2027xxxx_staybnb.sql`, with `schema.sql` updated to match.

```sql
create table public.staybnb_listings (
  id                     uuid primary key default gen_random_uuid(),
  user_id                uuid not null references public.profiles(user_id) on delete cascade,
  player_rental_id       uuid references public.player_rentals(id) on delete set null,
  player_home_id         uuid references public.player_homes(id) on delete set null,
  room_kind              text not null check (room_kind in ('bedroom', 'sofa')),
  tier                   text not null check (tier in ('basic', 'cosy', 'boutique')),
  furnish_cost           numeric(10,2) not null,
  condition              integer not null default 100 check (condition between 0 and 100),
  price                  numeric(8,2) not null check (price > 0),
  cleaning               text not null default 'diy' check (cleaning in ('diy', 'cleaner', 'cohost')),
  host_cover             boolean not null default false,
  parties                boolean not null default false,
  min_nights             integer not null default 1 check (min_nights between 1 and 3),
  status                 text not null default 'listed' check (status in ('listed', 'paused', 'frozen', 'closed')),
  permission             text not null check (permission in ('owner', 'none', 'pending', 'approved', 'refused')),
  permission_asked_week  integer,
  permission_rent_uplift numeric(8,2) not null default 0,
  strikes                integer not null default 0,
  quiet_doubling         boolean not null default false,   -- "keep going quietly" after strike 1
  eviction_week          integer,                          -- moving day, set at strike 2
  listed_week            integer not null,
  superhost              boolean not null default false,
  created_at             timestamptz not null default now(),
  closed_at              timestamptz,
  check ((player_rental_id is null) <> (player_home_id is null))
);
-- One open listing per player (phase 1).
create unique index staybnb_one_open on public.staybnb_listings (user_id) where status <> 'closed';

create table public.staybnb_stays (
  id             uuid primary key default gen_random_uuid(),
  listing_id     uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  guest          jsonb not null,           -- {name, emoji, line}
  start_week     integer not null,
  start_day      integer not null check (start_day between 0 and 6),
  nights         integer not null check (nights between 1 and 7),
  price          numeric(8,2) not null,    -- per night, as booked
  booked_week    integer not null,
  status         text not null default 'upcoming'
                 check (status in ('upcoming', 'staying', 'completed', 'cancelled_guest', 'cancelled_host')),
  text_effects   jsonb not null default '{}',   -- stars / damage / extra nights from guest-text replies
  review_stars   numeric(2,1),
  review_text    text,
  created_at     timestamptz not null default now()
);
create index staybnb_stays_listing_week on public.staybnb_stays (listing_id, start_week);

create table public.staybnb_weeks (
  listing_id  uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  week        integer not null,
  nights      integer not null default 0,
  revenue     numeric(10,2) not null default 0,
  fee         numeric(10,2) not null default 0,
  cohost      numeric(10,2) not null default 0,
  cleaning    numeric(10,2) not null default 0,
  supplies    numeric(10,2) not null default 0,
  damage      numeric(10,2) not null default 0,
  net         numeric(10,2) not null default 0,
  sanity      integer not null default 0,
  primary key (listing_id, week)            -- settling a week twice does nothing
);
```

RLS follows the other game tables: players read their own rows, and the server writes with the
service key.

## 15. API

All routes need sign-in.

| Method & path | Body | Does |
|---|---|---|
| `GET /api/staybnb/` | | `state`: eligibility (with the reason), listing, 4-week calendar, market price, forecast, rating, Superhost progress, month-to-date figures, last statement, permission and strikes |
| `POST /api/staybnb/setup/` | `{tier, price, cleaning, parties, min_nights, without_permission?}` | Pays the furnishing and creates the listing. Errors: `NOT_ELIGIBLE`, `NO_FREE_ROOM`, `INSUFFICIENT_FUNDS` (with `short`), `NEEDS_CONFIRM` (an unpermitted renter who hasn't confirmed) |
| `PUT /api/staybnb/listing/` | any of `{price, cleaning, host_cover, parties, min_nights, status: listed\|paused}` | Updates the listing. A price outside 40–200% of market is refused |
| `POST /api/staybnb/permission/` | | Asks the landlord. Errors: `NOT_RENTER`, `ASKED_RECENTLY` (with weeks left) |
| `POST /api/staybnb/refresh/` | | Refreshes the furnishing (phase 2) |
| `POST /api/staybnb/close/` | | Closes the listing (cancellations as in 6.3) |

Guest-text replies use the existing texts reply route.

## 16. Balancing targets (an automated test)

`tests/test_staybnb.py` holds a Monte Carlo balance test. It runs 2,000 simulated years of
52 weeks against fixed `random.Random` seeds, for a Cosy bedroom worth $500 a month.

| Policy | Target |
|---|---|
| **Sensible host:** price = market, cleaner, good replies | Mean yearly profit ÷ yearly roommate income in **[1.30, 1.50]** · occupancy **55–65%** · months below the roommate's $500 in **[10%, 25%]** · monthly profit from the 10th to the 90th percentile about **$430–920** · the best month of a year about **2.5–3.5×** the worst · loss-making months **< 5%** |
| **Best price** | Profit peaks between **1.0× and 1.25×** market |
| **Greedy:** price 1.4× market | Mean profit **below** the 1.0–1.2× range |
| **Dumping:** price 0.6× market | Occupancy **above** sensible, profit **below** the roommate's (about 0.7×) |
| **DIY cleaning** | Profit ≈ sensible + cleaner savings · average sanity −10 to −16 a month |
| **Approved renter** (10% hosting fee) | Profit ÷ roommate income in [1.10, 1.40] |
| **Sofa bed** (studio) | Profit ÷ its roommate value in [1.05, 1.35] |
| **Unpermitted renter who keeps going after the warning** | Chance of eviction within 52 weeks **45–65%** · one who stops at the warning: **0%** |

The constants (BASE, K, the shocks, the season factors, the found-out odds) live at the top of
`staybnb.py`, so tuning means changing numbers, not logic.

**Where these numbers come from.** They were checked against a quick simulation of sections 6–7
(1,500 simulated years, a Cosy bedroom worth $500 a month, cleaner mode). For a sensible host it
gave:

| Price | Profit ÷ roommate | Months below $500 |
|---|---|---|
| 0.6× market | 0.72 | 96% |
| 0.8× market | 1.10 | 31% |
| 1.0× market | 1.39 | 16% |
| 1.2× market | 1.47 | 18% |
| 1.4× market | 1.31 | 31% |

- Typical months ran $433–924, with a median of $715.
- An unpermitted renter who keeps going after the warning was evicted within a year 55% of the time.
- The real engine has guest texts, cancellations, the "New" boost and reviews, so it needs
  re-checking with this test once built.

Also tested:
- **Eligibility:** every reason, including the room shared with roommates.
- **Booking ahead:** prices are fixed at booking time.
- **Cancellations:** the fee rules.
- **Settlement:** idempotent per week.
- **The receipt:** its Staybnb line.
- **Reviews and rating:** the "New" threshold and the sofa-bed cap.
- **Permission:** the odds, the cooldown and the rent uplift.
- **Strikes:** strike 1's three choices and strike 2's eviction (the lease ends, roommates end, credit −40, the 26-week block).
- **Closing:** moving, selling and starting a new life all close the listing.
- **Co-host:** auto-replies.
- **Notifications:** one booking push per week, at most.

## 17. Phases

**Phase 1 (MVP):**
- Owners and renters;
- the permission flow, strikes and eviction;
- bedroom and sofa bed;
- tiers, price and house rules;
- the booking engine, with booking ahead and cancellations;
- weekly settlement, the receipt line and the monthly statement;
- the three cleaning modes, with sanity;
- 12 guest texts and the Landlord thread;
- reviews and rating;
- the Phone app (calendar, price, P&L);
- the booking push;
- the balance test.

**Phase 2:**
- Superhost;
- wear and refresh;
- damage and host cover;
- about 40 texts, including partner, roommate and Mom reactions;
- host-themed everyday cards;
- Daily Bank questions (section 18);
- Jordan's hosting tips.

**Phase 3:**
- More than one listing (one per free room);
- a squad angle ("Top hosts this month"; staying at a squadmate's place);
- carrying the "run it weekly" engine (levers + owner texts + profit with causes) over to owned businesses.

## 18. Learning content (phase 2)

Daily Bank questions on the "Work & hustle" topic. Each needs three options and an explanation,
written in the style of `daily_bank/hustle.py`.
1. **Occupancy:** 16 of 30 nights booked. What's your occupancy? (53%)
2. **Revenue against profit:** $900 of bookings, $250 of costs. What's the profit?
3. **Pricing:** you drop your price 40% and get fully booked, but earn less. Why?
4. **Fixed against variable costs:** which cost grows with each guest? (cleaning, supplies)
5. **Platform safety:** a guest wants to pay cash off the app. What's the risk?
6. **Leases:** why do landlords care about short stays? (insurance, wear, neighbours, the law)
7. **Steady against uneven income:** with a mortgage due monthly, which room choice is safer?

## 19. Measuring success

- **Retention:** 7-day and 30-day retention of hosts against eligible non-hosts, matched by weeks played.
- **Play:** weeks played per active host per real week.
- **Engagement:** guest-text reply rate, and median replies per host per week.
- **Notifications:** opt-out rate for the Staybnb category (target under 5%).
- **Profitability:** hosts profitable over 3 game months (target about 70%).
- **Evictions:** the share of unpermitted renters evicted (it should happen, but rarely be a surprise).
- **Learning:** money-quiz and Daily Bank scores on the section 18 questions, hosts against non-hosts.

## 20. Open questions

1. **The hosting fee:** a 10% rent rise, or a 15% cut of Staybnb profit? A rent rise is simpler and teaches a fixed cost. A profit cut is gentler in slow months.
2. **Kids and bedrooms:** if the family system ever puts kids in bedrooms, they should take rooms before roommates and guests.
