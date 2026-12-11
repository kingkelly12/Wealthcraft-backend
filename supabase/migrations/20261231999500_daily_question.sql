-- The Daily Money Question (app/game/daily_question.py): one question a day, the same for everyone.
-- The questions live in the server code (app/game/daily_bank); this stores the answers.

create table if not exists public.daily_question_answers (
  user_id      uuid not null references auth.users (id) on delete cascade,
  day          date not null,                    -- the player's local date (sets the question)
  number       int  not null,                    -- the question number, #1 on 2026-12-11
  question_id  text not null,
  choice       int  not null check (choice between 0 and 3),
  correct      boolean not null,
  created_at   timestamptz not null default now(),
  primary key (user_id, day)                     -- one answer per player per day
);
create index if not exists daily_question_answers_day_idx on public.daily_question_answers (day);
alter table public.daily_question_answers enable row level security;   -- server only (service role)

-- How everyone answered on a day: {"answered": n, "correct": n, "picks": {"0": n, "1": n, ...}}.
create or replace function public.daily_question_stats(p_day date)
returns jsonb
language sql
stable
security definer
set search_path = public
as $$
  select jsonb_build_object(
    'answered', count(*),
    'correct',  count(*) filter (where correct),
    'picks',    coalesce((select jsonb_object_agg(choice::text, n)
                          from (select choice, count(*) as n from public.daily_question_answers
                                where day = p_day group by choice) c), '{}'::jsonb))
  from public.daily_question_answers
  where day = p_day;
$$;
revoke all on function public.daily_question_stats(date) from public, anon, authenticated;
grant execute on function public.daily_question_stats(date) to service_role;

-- For you: how each day's question went. A question almost nobody gets right may be badly worded;
-- one everybody gets right may be too easy.
create or replace view public.daily_question_results as
select day, number, question_id,
       count(*) as answered,
       round(100.0 * avg(case when correct then 1 else 0 end)) as pct_correct
from public.daily_question_answers
group by day, number, question_id
order by day desc;
revoke all on public.daily_question_results from anon, authenticated;
