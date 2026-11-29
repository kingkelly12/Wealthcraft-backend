-- Life event review: fixes to wording, money that contradicted the text, events shown to
-- players they don't fit, duplicates and year-round events that belong to a season.
-- Safe to re-run. Also appended to seed_life_events.sql, so a fresh database gets it too.

-- ---------------------------------------------------------------------------
-- 1. Who an event fits. The weekly deck only deals an event to players it fits
--    (week_service._event_fits): job = has a main job or gig, rental = rents or
--    lives with a roommate, vehicle = owns a car or motorbike, student_loan = owes
--    a student loan, payday = only in a payday week.
-- ---------------------------------------------------------------------------
alter table public.life_events add column if not exists requires text;
alter table public.life_events drop constraint if exists life_events_requires_check;
alter table public.life_events add constraint life_events_requires_check
  check (requires is null or requires in ('job', 'rental', 'vehicle', 'student_loan', 'payday'));

update public.life_events set requires = 'job' where title in (
  '"Quick call?"', '"You''re the One With a Job"', 'Air Fryer Evangelist', 'Autocorrect Betrayal',
  'Camera On, Unexpectedly', 'Coffee Machine Down', 'Coworker Oversharing', 'End-of-Year Party',
  'Forgot to Mute', 'Free Pizza (Terms Apply)', 'Free Sample Festival', 'Free Snacks', 'Friday 4PM Meeting',
  'Headhunted', 'Jargon Overload', 'Keyboard Prank', 'Mid-Year Review', 'Office Plant Politics',
  'Open-Plan Microwave', 'Paid Twice', 'Performance Review', 'Pizza Party', 'Printer Jam', 'Project Phoenix',
  'Promotion, No Raise', 'Snarky Reply-All', 'Reply All Apocalypse', 'Reply Guy Manager', 'Reply-All Apocalypse',
  'Return to Office Mandate', 'Same Outfit', 'Secret Santa', 'Team-Building Weekend', 'The "Quick Sync"',
  'The "Voluntold" Committee', 'The 9 PM "Urgent" Email', 'The AI Wrote It', 'The Group Gift',
  'The Haunted Printer', 'The Office Fridge', 'The Office Jackpot Pool', 'The Retirement Email',
  'The Salary Negotiation', 'The Spoon Documentary', 'Train Strike', 'Work Bestie Is Leaving',
  'Wrong Group Chat', 'Zoom Cat Filter');
update public.life_events set requires = 'rental'
  where title in ('Rent Increase', 'Landlord Inspection', 'The Ceiling Stain', 'Energy Bill Shock', 'The Flat Viewing');
update public.life_events set requires = 'vehicle'
  where title in ('The Check Engine Light', 'Flat Tyre', 'The Parking Ticket', 'Gridlock');
update public.life_events set requires = 'student_loan' where title = 'The Student Loan Email';
update public.life_events set requires = 'payday'
  where title in ('Payday Treat Logic', 'Payday Fake-Out', 'Payday Group Dinner');

-- ---------------------------------------------------------------------------
-- 2. Year-round events that only make sense at one time of year.
-- ---------------------------------------------------------------------------
update public.life_events set season_start = '11-20', season_end = '12-02', season_label = 'Black Friday', season_emoji = '🛍️', pack = 'Black Friday'
  where title = 'Black Friday';
update public.life_events set season_start = '12-01', season_end = '12-24', season_label = 'Festive season', season_emoji = '🎄', pack = 'Festive season'
  where title = 'Secret Santa';
update public.life_events set season_start = '12-26', season_end = '01-31', season_label = 'New Year', season_emoji = '🎆', pack = 'New Year'
  where title = 'New Year, New Gym';

-- ---------------------------------------------------------------------------
-- 3. Near-duplicates: the same story told twice. The better-written one stays.
--    (Retired, not deleted: players' past answers still point at them.)
-- ---------------------------------------------------------------------------
update public.life_events set is_active = false where title in (
  'Bad Haircut',              -- same as "Just a Trim"
  'Splitting the Bill',       -- same as "Let's Just Split It"
  'Split the Bill Evenly?',   -- same as "Let's Just Split It"
  'WebMD Doom',               -- same as "3am Symptom Search"
  'Dentist Shame',            -- same as "The Dentist Floss Question"
  'The Fourteenth Revision',  -- same as "Freelance Scope Creep"
  'Gym Cancellation',         -- same as "The Subscription Vampire"
  'Therapy vs. Savings'       -- same as "The Therapy Waitlist"
);
-- Two different events had almost the same title.
update public.life_events set title = 'Snarky Reply-All' where title = 'Reply All Apocalypse';

-- ---------------------------------------------------------------------------
-- 4. Wording that didn't add up.
-- ---------------------------------------------------------------------------
update public.life_events set description = 'Three great dates, then silence.' where title = 'Ghosted';
update public.life_events set description = 'You sneezed and pulled a muscle in your back. You''re in your twenties. Your back is 75.' where title = '25 Going on 75';
update public.life_events set description = 'An email says you''ve won a $1,000 gift card. You never entered anything. It is April Fools'' week.' where title = 'Too Good to Be True';
update public.life_events set description = 'New year, new you. You''ve written eleven resolutions, and you''re eating cold pizza.' where title = 'Eleven Resolutions';
update public.life_events set description = 'Your neighbour borrowed your ladder nine months ago. You have needed it twice since.' where title = 'The Ladder';
update public.life_events set description = 'A neighbour asks if you could walk their two huskies a couple of evenings a week. They pay $15 a walk.' where title = 'Dog Walking Side Gig';
update public.life_events set description = 'Your landlord wants an extra $200 this month for "building improvements". The building looks the same.' where title = 'Rent Increase';
update public.life_events set description = 'You''re minding a friend''s cat. It is slowly pushing a full glass of water towards the edge of the table, looking at you.' where title = 'Cat vs. Glass';
update public.life_events set description = 'You''re dog-sitting for your parents and the dog ate a sock. A whole sock. He looks proud.' where title = 'The Vet Bill';

update public.life_event_choices c set outcome_description = v.outcome
from public.life_events e, (values
  ('Awkward Date', 'Endure', 'Two hours about their ex, and you pay half.'),
  ('Heatwave', 'Buy an air conditioner', 'Bliss. Then the power bill comes: about $25 more a month, for good.'),
  ('Coffee Machine Down', 'Café every day', 'Two weeks of excellent coffee and two weeks of $6 receipts. Then the machine is fixed.'),
  ('The Family TV', 'Drive over and set it up', 'Two hours, a $25 round trip, and you get fed like royalty. Fair trade.'),
  ('Rent Increase', 'Negotiate', 'You ask which improvements. He has no answer. The charge is quietly dropped.'),
  ('Mystery Charge', 'Dispute it', 'It was a fake charge. The bank refunds the $49.99 and sends you a new card. You feel like a detective.'),
  ('The Tipping Screen', 'Tap 25% and die inside', 'The barista says "have a great day!" with real warmth. You paid $1.25 for warmth.'),
  ('The "Buy Now Pay Later" Trap', 'Split it up!', 'Four easy payments of $50. They all arrive before the gadget stops being exciting.'),
  ('The Subscription Vampire', 'Keep ''em', 'You keep paying, $45 a month. One day you will go. Probably. Maybe.'),
  ('The Retirement Email', 'Sign up', 'Your employer matches every contribution, so your take-home barely moves and your pension quietly grows. Future you does a little dance.')
) as v(title, label, outcome)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.label;

-- ---------------------------------------------------------------------------
-- 5. Money that contradicted the story.
-- ---------------------------------------------------------------------------
-- Disputing a charge the game never took paid you $50 out of thin air.
update public.life_event_choices c set cost = 0, benefit = 0
from public.life_events e where c.life_event_id = e.id and e.title = 'Mystery Charge' and c.choice_label = 'Dispute it';
-- A 25% tip on a bottle of water is $1.25, not $4.
update public.life_event_choices c set cost = 1.25
from public.life_events e where c.life_event_id = e.id and e.title = 'The Tipping Screen' and c.choice_label = 'Tap 25% and die inside';
-- Four payments of $50, but only the first was ever charged.
update public.life_event_choices c set cost = 200
from public.life_events e where c.life_event_id = e.id and e.title = 'The "Buy Now Pay Later" Trap' and c.choice_label = 'Split it up!';
-- "You keep paying" a monthly subscription: a monthly cost, not one payment.
update public.life_event_choices c set cost = 0, impact_income = -45
from public.life_events e where c.life_event_id = e.id and e.title = 'The Subscription Vampire' and c.choice_label = 'Keep ''em';
-- The sensible choice cost $60 a month forever, for a pension the game doesn't have.
update public.life_event_choices c set impact_income = 0
from public.life_events e where c.life_event_id = e.id and e.title = 'The Retirement Email' and c.choice_label = 'Sign up';
