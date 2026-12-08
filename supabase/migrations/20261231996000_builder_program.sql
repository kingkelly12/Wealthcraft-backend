-- Build with us: the Founding Team recruitment, run inside the game (app/game/builder_program.py).
--   * tester_profiles: where each player heard about Adulting (asked once after sign-up) and, if they
--     want a role, which one, student or graduate, and their course. That is the whole application.
--   * tester_feedback.challenge: which weekly Builder Challenge an entry answers.
--   * tester_feedback.score: the team's rating of each entry, 0-3. Fill it in from the table editor.
--   * builder_shortlist: everyone who picked a role, best first. Read it in the SQL editor.
-- Written and read by the server only (service key). Safe to run again.

create table if not exists public.tester_profiles (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  heard_from  text check (heard_from in ('tiktok', 'instagram', 'x', 'linkedin', 'facebook', 'whatsapp',
                                         'friend', 'campus', 'job_site', 'other')),
  role        text check (role in ('qa_playtester', 'eng_intern', 'eng_junior', 'design_intern',
                                   'design_junior', 'finance')),
  status      text check (status in ('student', 'graduate')),
  course      text check (char_length(course) <= 120),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);
create index if not exists tester_profiles_role_idx on public.tester_profiles (role) where role is not null;
alter table public.tester_profiles enable row level security;

alter table public.tester_feedback add column if not exists challenge text check (char_length(challenge) <= 40);
alter table public.tester_feedback add column if not exists score smallint check (score between 0 and 3);
alter table public.tester_feedback drop constraint if exists tester_feedback_kind_check;
alter table public.tester_feedback add constraint tester_feedback_kind_check
  check (kind in ('bug', 'confusing', 'idea', 'love', 'challenge'));
create index if not exists tester_feedback_unscored_idx on public.tester_feedback (created_at) where score is null;

-- Points: each feedback score point x3, each challenge done x2, each day played x1 (up to 30),
-- each question gained between the two quizzes x1. A guide for picking, not the decision.
create or replace view public.builder_shortlist as
select
  tp.user_id,
  p.username,
  tp.role,
  tp.status,
  tp.course,
  tp.heard_from,
  coalesce(f.sent, 0)        as feedback_sent,
  coalesce(f.unscored, 0)    as feedback_unscored,
  coalesce(f.score, 0)       as feedback_score,
  coalesce(f.challenges, 0)  as challenges_done,
  coalesce(w.days, 0)        as days_played,
  coalesce(w.weeks, 0)       as weeks_played,
  pre.score                  as quiz_before,
  post.score                 as quiz_after,
  coalesce(f.score, 0) * 3 + coalesce(f.challenges, 0) * 2 + least(coalesce(w.days, 0), 30)
    + greatest(coalesce(post.score - pre.score, 0), 0) as points
from public.tester_profiles tp
join public.profiles p on p.user_id = tp.user_id
left join lateral (
  select count(*) as sent, count(*) filter (where score is null) as unscored,
         sum(score) as score, count(distinct challenge) as challenges
  from public.tester_feedback where user_id = tp.user_id
) f on true
left join lateral (
  select count(distinct (completed_at at time zone 'Africa/Nairobi')::date) as days, count(*) as weeks
  from public.player_weeks where user_id = tp.user_id and status = 'completed'
) w on true
left join public.money_quiz_attempts pre on pre.user_id = tp.user_id and pre.phase = 'pre'
left join public.money_quiz_attempts post on post.user_id = tp.user_id and post.phase = 'post'
where tp.role is not null
order by points desc;

revoke all on public.builder_shortlist from anon, authenticated;
