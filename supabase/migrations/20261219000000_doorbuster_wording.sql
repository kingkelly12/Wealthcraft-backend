-- "Doorbuster Deal" didn't add up: the queue "started at 4am" while it was 3:50am,
-- yet joining it made you person nineteen. Now people have been queuing since 2am
-- for doors that open at 6am, and sleeping in says what you actually missed.
update public.life_events
set description = 'A TV is 60% off for the first 20 people in the queue. The doors open at 6am, and people have been queuing since 2am. It is 3:50am and you are, for some reason, awake.'
where title = 'Doorbuster Deal';

update public.life_event_choices
set outcome_description = 'You sleep until 10. The doorbuster TVs sold out by 6:02, and the website''s "deal" is $20 off. You''re rested, which is worth more.'
where choice_label = 'Go back to sleep'
  and life_event_id in (select id from public.life_events where title = 'Doorbuster Deal');
