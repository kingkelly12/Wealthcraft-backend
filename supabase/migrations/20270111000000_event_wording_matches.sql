-- Life events whose words said money or credit moved when nothing did.
-- 1. The ones that matter now really happen (an unpaid bill, bank fees, a late fee, a sale...).
-- 2. The rest are reworded so they only say what the game does.
-- 3. The $200 gadget on "pay later" charged $200 up front AND $150 of debt: now $50 up front, like the phone.
-- Safe to re-run: every line only matches the old version. Cards already dealt this week keep their old version.
begin;

-- 1. Now real
update public.life_event_choices c
set outcome_description = coalesce(v.new_text, c.outcome_description), effects = v.new_fx::jsonb
from public.life_events e, (values
  ('Checking Your Credit Report', 'Check it',
   '[{"d": 20, "m": "credit"}]',
   null,
   '[{"cash": -40}, {"d": 20, "m": "credit"}]'),
  ('Checking Your Credit Report', 'Who cares',
   '[]',
   'Somewhere in there is an unpaid $40 bill, and it keeps hurting your score.',
   '[{"m": "credit", "d": -10}]'),
  ('The Bank Account Fees', 'Stay',
   '[]',
   'A year of fees: $96, for the privilege of the bank holding your money.',
   '[{"cash": -96}]'),
  ('The Phantom Subscription', 'Keep it "just in case"',
   '[]',
   'A year later you have edited one photo. It cost you $120.',
   '[{"cash": -120}]'),
  ('The Credit Score Glow-Up', 'Do it later',
   '[{"d": -10, "m": "credit"}]',
   'Later becomes never. Never becomes a $25 late fee. Classic.',
   '[{"cash": -25}, {"d": -10, "m": "credit"}]'),
  ('The Commission-Only Gig', 'Sign up, you''re a natural',
   '[{"d": 5, "m": "mom"}, {"do": [{"cash": -120}, {"say": "With no basic pay, a slow month still costs you bus fares and lunches."}], "else": [], "chance": 0.6}]',
   null,
   '[{"cash": 85}, {"d": 5, "m": "mom"}, {"do": [{"cash": -120}, {"say": "With no basic pay, a slow month still costs you bus fares and lunches."}], "else": [], "chance": 0.6}]'),
  ('The 3am Money Spiral', 'Write it all down tomorrow, make a plan',
   '[{"d": 5, "m": "friends"}]',
   null,
   '[{"cash": -20}, {"d": 5, "m": "friends"}]'),
  ('The Loan App Spiral', 'Borrow from family and repay the app',
   '[{"d": -5, "m": "mom"}, {"unflag": "loan_app"}]',
   null,
   '[{"act": "pay_debt", "n": 130}, {"d": -5, "m": "mom"}, {"unflag": "loan_app"}]'),
  ('Your Curtains Are in Flat 6', 'Let them keep the curtains',
   '[]',
   null,
   '[{"cash": 20}]'),
  ('Delulu Is the Solulu', 'Manifest harder',
   '[]',
   null,
   '[{"cash": 2}]'),
  ('The Friend''s Car Crash', 'Lend it',
   '[{"do": [{"cash": 200}, {"d": 10, "m": "friends"}], "else": [{"d": -5, "m": "friends"}, {"say": "They pay back $50 and then go quiet."}], "chance": 0.65}]',
   null,
   '[{"do": [{"cash": 200}, {"d": 10, "m": "friends"}], "else": [{"cash": 50}, {"d": -5, "m": "friends"}, {"say": "They pay back $50 and then go quiet."}], "chance": 0.65}]'),
  ('The "Buy Now Pay Later" Trap', 'Split it up!',
   '[{"n": 150, "act": "debt", "name": "Pay later: gadget", "rate": 0, "months": 3}, {"do": [{"d": -20, "m": "credit"}, {"say": "You miss a payment. A late fee and a mark on your credit file."}], "else": [], "chance": 0.3}]',
   null,
   '[{"n": 150, "act": "debt", "name": "Pay later: gadget", "rate": 0, "months": 3}, {"do": [{"cash": -15}, {"d": -20, "m": "credit"}, {"say": "You miss a payment. A $15 late fee and a mark on your credit file."}], "else": [], "chance": 0.3}]'),
  ('Buy Now, Pay Later', 'Split it in four',
   '[{"n": 300, "act": "debt", "name": "Pay later: phone", "rate": 0, "months": 3}, {"do": [{"d": -20, "m": "credit"}, {"say": "You miss the second payment. A late fee and a note on your credit file."}], "else": [], "chance": 0.3}]',
   null,
   '[{"n": 300, "act": "debt", "name": "Pay later: phone", "rate": 0, "months": 3}, {"do": [{"cash": -15}, {"d": -20, "m": "credit"}, {"say": "You miss the second payment. A $15 late fee and a note on your credit file."}], "else": [], "chance": 0.3}]')
) as v(title, label, old_fx, new_text, new_fx)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.label
  and coalesce(nullif(c.effects, 'null'::jsonb), '[]'::jsonb) = v.old_fx::jsonb;

-- 2. Reworded
update public.life_event_choices c set outcome_description = v.new
from public.life_events e, (values
  ('The Car Insurance Comparison', 'Stay with your insurer',
   'Loyalty, at $300 a year.',
   'Nothing changes, except the $25 a month you could have kept.'),
  ('The Matatu Instead', 'Keep driving',
   'Comfort costs $100 a month.',
   'Your car, your music, your own seat. The $100 a month you could have saved stays in the traffic.'),
  ('Delulu Is the Solulu', 'Make a budget instead',
   'Less mystical, more maths. Abundance arrives at $40 a week.',
   'Less mystical, more maths. Abundance turns out to be a spreadsheet.'),
  ('Halfway Down the Pasta Pot', 'Tomorrow''s lunch, sorted',
   'You save $40 a week. Heartbreak is surprisingly good for the budget.',
   'Monday''s dinner is Tuesday''s lunch. Heartbreak is surprisingly good for the budget.'),
  ('The Pension Tracker', 'Combine it with your current pension',
   'Your pension pot grows by $340 and one admin email. You feel like a real grown-up.',
   'One admin email, and the $340 is no longer lost. It waits with the rest of your pension until you retire. You feel like a real grown-up.'),
  ('The Relationship Goals Post', 'Laugh and plan a realistic trip',
   'You plan a weekend away for $200. {He} loves that you took the hint, sensibly.',
   'You start planning a cheap weekend away. {He} loves that you took the hint, sensibly.'),
  ('It Was Worth It, Though', 'Set a plan and stop feeling guilty',
   'Guilt never paid anyone back. $20 a week does. You set up the payment and go outside.',
   'Guilt never paid anyone back. A plan does. You write down how much and when, and go outside.'),
  ('The Lending Circle', 'Join',
   'Forced savings, and a $600 lump sum when your turn comes.',
   'You put in $50 a month and get it all back in one go when your turn comes. Forced savings, with friends.'),
  ('The Fund Statement', 'Set up a monthly top-up',
   '$30 a month, automatically.',
   'You put a reminder on payday: add a little to the fund. Small and regular beats big and someday.'),
  ('The Loan App Spiral', 'Borrow from the second app',
   'You pay the first with the second.',
   'You now owe two apps, and the new $150 is already spoken for.')
) as v(title, label, old, new)
where c.life_event_id = e.id and e.title = v.title and c.choice_label = v.label and c.outcome_description = v.old;

update public.life_event_choices c set choice_label = 'Plan a small monthly top-up'
from public.life_events e
where c.life_event_id = e.id and e.title = 'The Fund Statement' and c.choice_label = 'Set up a monthly top-up';

-- 3. The gadget's first payment, not its whole price
update public.life_event_choices c set cost = 50
from public.life_events e
where c.life_event_id = e.id and e.title = 'The "Buy Now Pay Later" Trap' and c.choice_label = 'Split it up!' and c.cost = 200;

commit;
