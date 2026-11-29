-- Push tests: who got which version of a daily push, and whether they came back to play.
-- First test: event_tease_v1 (jobs/week_ready_nudge.py). 90% of players get a tease of a life event
-- in their next week, opening the Showroom; 10% keep the original "your week is ready" push.
-- Safe to run more than once.

create table if not exists public.push_test_sends (
  id        uuid primary key default gen_random_uuid(),
  user_id   uuid not null references public.profiles(user_id) on delete cascade,
  test      text not null,
  variant   text not null,             -- control | tease | tease_no_event (tease group, nothing to tease)
  sent_on   date not null,
  sent_at   timestamptz not null default now(),
  week      integer not null,          -- the game week waiting when the push went out
  card_id   text,                      -- the teased card in that week's deck
  event_id  uuid,                      -- its life event
  unique (user_id, test, sent_on)
);
create index if not exists push_test_sends_test_idx on public.push_test_sends (test, variant, sent_on);

-- Only the server (service role) reads or writes it.
alter table public.push_test_sends enable row level security;

-- One row per group: how many pushes, and how often the player finished a week afterwards.
--   came_back_24h: finished at least one week within 24 hours of the push
--   weeks_48h:     average weeks finished within 48 hours
-- Compare control with tease + tease_no_event (everyone offered the tease).
create or replace view public.push_test_results
with (security_invoker = true) as
select
  s.test,
  s.variant,
  count(*)                                                       as pushes,
  count(distinct s.user_id)                                      as players,
  round(avg((w.weeks_24h > 0)::int) * 100, 1)                    as came_back_24h_pct,
  round(avg(w.weeks_48h), 2)                                     as weeks_48h_avg
from public.push_test_sends s
cross join lateral (
  select
    count(*) filter (where pw.completed_at < s.sent_at + interval '24 hours') as weeks_24h,
    count(*)                                                                  as weeks_48h
  from public.player_weeks pw
  where pw.user_id = s.user_id
    and pw.completed_at >= s.sent_at
    and pw.completed_at <  s.sent_at + interval '48 hours'
) w
group by s.test, s.variant;

-- The view reads private tables: keep it away from the app's keys.
revoke all on public.push_test_results from anon, authenticated;
revoke all on public.push_test_sends from anon, authenticated;
