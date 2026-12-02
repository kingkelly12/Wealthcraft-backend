-- =============================================================================
-- New players get 4 weeks to play on their first day (week_service.FIRST_DAY_WEEKS), not 1.
--
-- The bug: the signup trigger (handle_new_user) creates the game clock straight away with the column's
-- default, banked_weeks = 1. The app only hands out the first-day 4 when it creates the clock itself,
-- which never happened, because the trigger always got there first. So every new player got 1 week.
--
-- 1. The default becomes 4, so the signup trigger gives the first-day weeks.
-- 2. Players who started in the last 7 days get the weeks they were short: what they'd have now with
--    the right start (4, plus 2 a day, at most 7), minus the weeks they've already played. Nobody
--    loses weeks. Safe to re-run: it works out the same number each time.
-- =============================================================================
begin;

alter table public.player_game_clock alter column banked_weeks set default 4;

update public.player_game_clock
set banked_weeks = least(7, 4 + 2 * ((now() at time zone 'utc')::date - (started_at at time zone 'utc')::date)) - (week - 1)
where started_at > now() - interval '7 days'
  and banked_weeks < least(7, 4 + 2 * ((now() at time zone 'utc')::date - (started_at at time zone 'utc')::date)) - (week - 1);

select count(*) || ' players who started in the last 7 days checked (topped up where short)' as result
from public.player_game_clock where started_at > now() - interval '7 days';

commit;
