-- Fixes to the partner events (20270114000000_partner_events.sql) and long distance.
-- 1. The 12 partner events are marked new, so they're dealt first for two weeks (they were lost among 1,000 others).
-- 2. They wait while you and your partner are separated.
-- 3. "An Extra Pair of Hands" suits any side gig, online ones too.
-- 4. Long distance: visiting no longer brings your partner home, "The Long-Distance Months" only comes while they're
--    away, and no second job in another city is offered until they're back.
-- Run just before deploying the backend. Safe to re-run (the two weeks aren't restarted).

begin;

update public.life_events e
set conditions = v.conditions, released_at = coalesce(e.released_at, now())
from (values
  ('What Does {He} Do Again?', '["partner_working","stage:dating"]'::jsonb),
  ('Saturday Is Taken', '["partner_known","stage:dating+","!flag:separated","!flag:long_distance"]'::jsonb),
  ('{partner_brother} Needs a Favour', '["partner_known","stage:committed+","!flag:separated"]'::jsonb),
  ('Lunch With {partner_sister}', '["partner_known","stage:dating+","!flag:separated"]'::jsonb),
  ('A Day for {partner}', '["partner_known","stage:dating+","!flag:separated","!flag:long_distance"]'::jsonb),
  ('The One Thing {He} Can''t Stand', '["partner_known","stage:dating+","!flag:separated"]'::jsonb),
  ('The Fourth Late Night', '["partner_working","stage:committed+","!flag:separated","!flag:long_distance"]'::jsonb),
  ('An Extra Pair of Hands', '["partner_known","stage:committed+","!flag:separated","!flag:long_distance"]'::jsonb),
  ('The Full-Time Dream', '["partner_working","stage:committed+","!flag:separated"]'::jsonb),
  ('{partner_mum} Called You First', '["partner_known","stage:engaged+","!flag:separated"]'::jsonb),
  ('{partner_dad} Needs a Hand', '["partner_known","stage:engaged+","!flag:separated"]'::jsonb),
  ('The Work Party', '["partner_working","stage:committed+","!flag:separated","!flag:long_distance"]'::jsonb)
) as v(title, conditions)
where e.title = v.title;

update public.life_event_choices c
set outcome_description = 'You take over whatever {he} can''t get to, and you''re not bad at it. Your share is $60.'
from public.life_events e
where c.life_event_id = e.id and e.title = 'An Extra Pair of Hands' and c.choice_label = 'Help out';

update public.life_events set conditions = '["stage:committed+", "!flag:long_distance"]'::jsonb
where title in ('The Long-Distance Offer', 'The Big Job Offer');
update public.life_events set conditions = '["followup", "partner", "flag:long_distance"]'::jsonb
where title = 'The Long-Distance Months';
update public.life_events set conditions = '["stage:committed+", "flag:long_distance", "!flag:visiting"]'::jsonb
where title = 'The Long-Distance Weekend';
update public.life_event_choices c set effects = '[{"d": 10, "m": "partner"}, {"w": 20, "flag": "visiting"}]'::jsonb
from public.life_events e
where c.life_event_id = e.id and e.title = 'The Long-Distance Months' and c.choice_label = 'Visit every other weekend';

commit;
