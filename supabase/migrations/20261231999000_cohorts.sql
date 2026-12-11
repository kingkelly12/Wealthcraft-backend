-- Cohorts: a class or group of students at one institution, for pilots (app/game/cohorts.py).
--   * cohorts: one row per pilot group. Create one from the table editor or SQL, e.g.
--       insert into public.cohorts (code, name, institution, starts_on, ends_on)
--       values ('STRATH-BCOM-27', 'BCom Year 2', 'Strathmore University', '2027-02-01', '2027-03-15');
--     The code is the internal id: capitals, digits and hyphens, 3-24 characters.
--     Students pick the class from a list in the app (Settings -> Your class): active classes not past
--     ends_on, shown as institution + name. Set active = false to take it off the list.
--   * tester_profiles.cohort_code / cohort_joined_at: the player's class, at most one at a time.
--   * money_quiz_key: the quiz's answer key, for per-question results. Must match QUESTIONS in
--     app/game/money_quiz.py (a test checks this file against it).
--   * cohort_report and cohort_question_report: read them in the SQL editor, share the numbers.
--     Both count only students whose first quiz was a true baseline: taken no earlier than 7 days
--     before they joined the class. Share results only when completed_both is 10 or more.
-- Written and read by the server only (service key). Safe to run again.

create table if not exists public.cohorts (
  code         text primary key check (code ~ '^[A-Z0-9][A-Z0-9-]{2,23}$'),
  name         text not null check (char_length(name) <= 120),
  institution  text not null check (char_length(institution) <= 120),
  contact      text check (char_length(contact) <= 200),     -- the staff contact, for your records
  starts_on    date,
  ends_on      date,                                          -- no new joins after this day
  active       boolean not null default true,
  created_at   timestamptz not null default now()
);
alter table public.cohorts enable row level security;

alter table public.tester_profiles add column if not exists cohort_code text
  references public.cohorts(code) on update cascade on delete set null;
alter table public.tester_profiles add column if not exists cohort_joined_at timestamptz;
create index if not exists tester_profiles_cohort_idx on public.tester_profiles (cohort_code) where cohort_code is not null;

create table if not exists public.money_quiz_key (
  id         text primary key,
  position   smallint not null,
  topic      text not null,
  answer     smallint not null,      -- index of the right option
  dont_know  smallint not null       -- index of "I don't know"
);
alter table public.money_quiz_key enable row level security;
insert into public.money_quiz_key (id, position, topic, answer, dont_know) values
  ('compound',  1, 'Saving',    0, 3),
  ('inflation', 2, 'Inflation', 2, 3),
  ('diversify', 3, 'Investing', 1, 2),
  ('loan_rate', 4, 'Borrowing', 1, 3),
  ('credit',    5, 'Credit',    0, 3),
  ('emergency', 6, 'Planning',  0, 3),
  ('true_cost', 7, 'Spending',  1, 3)
on conflict (id) do update set position = excluded.position, topic = excluded.topic,
  answer = excluded.answer, dont_know = excluded.dont_know;

-- One row per cohort.
create or replace view public.cohort_report as
with m as (
  select tp.cohort_code, tp.user_id, tp.cohort_joined_at,
         pre.score as pre_score, post.score as post_score, pre.out_of,
         pre.confidence as pre_conf, post.confidence as post_conf,
         (pre.created_at >= tp.cohort_joined_at - interval '7 days') as baseline,
         w.weeks, w.days, w.last_played, f.sent as feedback_sent
  from public.tester_profiles tp
  left join public.money_quiz_attempts pre on pre.user_id = tp.user_id and pre.phase = 'pre'
  left join public.money_quiz_attempts post on post.user_id = tp.user_id and post.phase = 'post'
  left join lateral (
    select count(*) as weeks, count(distinct (completed_at at time zone 'Africa/Nairobi')::date) as days,
           max(completed_at) as last_played
    from public.player_weeks where user_id = tp.user_id and status = 'completed'
  ) w on true
  left join lateral (select count(*) as sent from public.tester_feedback where user_id = tp.user_id) f on true
  where tp.cohort_code is not null
)
select
  c.code, c.name, c.institution, c.starts_on, c.ends_on, c.active,
  count(m.user_id)                                                        as members,
  count(m.user_id) filter (where m.weeks > 0)                             as played,
  count(m.user_id) filter (where m.last_played > now() - interval '7 days') as active_last_7_days,
  round(avg(m.days), 1)                                                   as avg_days_played,
  count(m.user_id) filter (where m.pre_score is not null)                 as took_first_quiz,
  count(m.user_id) filter (where m.baseline)                              as true_baseline,
  count(m.user_id) filter (where m.baseline and m.post_score is not null) as completed_both,
  max(m.out_of)                                                           as quiz_out_of,
  round(avg(m.pre_score) filter (where m.baseline and m.post_score is not null), 2)  as avg_score_before,
  round(avg(m.post_score) filter (where m.baseline and m.post_score is not null), 2) as avg_score_after,
  round(avg(m.post_score - m.pre_score) filter (where m.baseline and m.post_score is not null), 2) as avg_gain,
  round(100.0 * count(m.user_id) filter (where m.baseline and m.post_score > m.pre_score)
        / nullif(count(m.user_id) filter (where m.baseline and m.post_score is not null), 0)) as pct_improved,
  round(avg(m.pre_conf) filter (where m.baseline and m.post_score is not null), 2)  as avg_confidence_before,
  round(avg(m.post_conf) filter (where m.baseline and m.post_score is not null), 2) as avg_confidence_after,
  coalesce(sum(m.feedback_sent), 0)                                       as feedback_sent
from public.cohorts c
left join m on m.cohort_code = c.code
group by c.code, c.name, c.institution, c.starts_on, c.ends_on, c.active
order by c.created_at desc;

-- One row per cohort and question: what students got right, and how often they said "I don't know",
-- before and after. Only students with a true baseline who took both quizzes.
create or replace view public.cohort_question_report as
select
  tp.cohort_code as code, k.position, k.id as question, k.topic,
  count(*) as students,
  round(100.0 * avg(case when (pre.answers ->> k.id)::int = k.answer then 1 else 0 end))     as pct_right_before,
  round(100.0 * avg(case when (post.answers ->> k.id)::int = k.answer then 1 else 0 end))    as pct_right_after,
  round(100.0 * avg(case when (pre.answers ->> k.id)::int = k.dont_know then 1 else 0 end))  as pct_dont_know_before,
  round(100.0 * avg(case when (post.answers ->> k.id)::int = k.dont_know then 1 else 0 end)) as pct_dont_know_after
from public.tester_profiles tp
join public.money_quiz_attempts pre on pre.user_id = tp.user_id and pre.phase = 'pre'
join public.money_quiz_attempts post on post.user_id = tp.user_id and post.phase = 'post'
cross join public.money_quiz_key k
where tp.cohort_code is not null
  and pre.created_at >= tp.cohort_joined_at - interval '7 days'
group by tp.cohort_code, k.position, k.id, k.topic
order by tp.cohort_code, k.position;

revoke all on public.cohort_report from anon, authenticated;
revoke all on public.cohort_question_report from anon, authenticated;
