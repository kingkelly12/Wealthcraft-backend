-- "Mum" everywhere, not "Mom": life events, follow-ups already waiting for a player, and the parent mentor.
-- Only the words change. The names the game uses inside ("m": "mom", "mom>=0", mom_goal) stay as they are.
-- Run last, after 20261231999998_money_events.sql and 20270108000000 to 20270108000003, right after deploying the
-- backend (it looks these events up by their new titles). Safe to re-run.
-- After this, don't re-run the older event migrations: they would add the "Mom" titles again.

begin;

update public.life_events e
set title = regexp_replace(e.title, '\mMom(s?)\M', 'Mum\1', 'g')
where e.title ~ '\mMoms?\M'
  and not exists (select 1 from public.life_events x where x.title = regexp_replace(e.title, '\mMom(s?)\M', 'Mum\1', 'g'));

update public.life_events
set description = regexp_replace(regexp_replace(description, '\mMom(s?)\M', 'Mum\1', 'g'), '\mmom(s?)\M', 'mum\1', 'g')
where description ~* '\mmoms?\M';

update public.life_event_choices
set choice_label = regexp_replace(regexp_replace(choice_label, '\mMom(s?)\M', 'Mum\1', 'g'), '\mmom(s?)\M', 'mum\1', 'g'),
    outcome_description = regexp_replace(regexp_replace(outcome_description, '\mMom(s?)\M', 'Mum\1', 'g'), '\mmom(s?)\M', 'mum\1', 'g')
where choice_label ~* '\mmoms?\M' or outcome_description ~* '\mmoms?\M';

-- What happens next. A lowercase "mom" that is a whole value ("m": "mom") is the game's own name for her: left alone.
update public.life_event_choices
set effects = regexp_replace(regexp_replace(regexp_replace(effects::text,
        '\mMom(s?)\M', 'Mum\1', 'g'),
        '(?<!")\mmom(s?)\M', 'mum\1', 'g'),
        '\mmom(s?)\M(?!")', 'mum\1', 'g')::jsonb
where effects::text ~* '\mmoms?\M';

-- Follow-ups already on their way to a player are found by title.
update public.player_story
set data = jsonb_set(data, '{followups}', regexp_replace((data->'followups')::text, '\mMom(s?)\M', 'Mum\1', 'g')::jsonb)
where (data->'followups')::text ~ '\mMoms?\M';

update public.mentor_messages set message_template = regexp_replace(message_template, '\mMom(s?)\M', 'Mum\1', 'g')
where message_template ~ '\mMoms?\M';
update public.mentors
set personality = regexp_replace(personality, '\mMom(s?)\M', 'Mum\1', 'g'),
    greeting_template = regexp_replace(greeting_template, '\mMom(s?)\M', 'Mum\1', 'g')
where personality ~ '\mMoms?\M' or greeting_template ~ '\mMoms?\M';

commit;
