-- Build with us becomes a volunteer programme (app/game/builder_program.py). Paid roles are removed.
-- Everyone who signs up is a volunteer tester; there is no separate sign-up, so no new columns.
--   * tester_profiles.role is no longer chosen. Anyone who picked one keeps it only until they've
--     seen the in-app notice that paid roles have ended; then the server clears it.
--   * builder_shortlist (a hiring list) is replaced by volunteer_contributors: every player who has
--     played or sent feedback, ranked by contribution, for credits and thank-yous.
-- Safe to run again.

drop view if exists public.builder_shortlist;

-- Points: each feedback score point x3, each challenge done x2, each day played x1 (up to 30),
-- each question gained between the two quizzes x1.
create or replace view public.volunteer_contributors as
select
  p.user_id,
  p.username,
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
from public.profiles p
left join public.tester_profiles tp on tp.user_id = p.user_id
left join lateral (
  select count(*) as sent, count(*) filter (where score is null) as unscored,
         sum(score) as score, count(distinct challenge) as challenges
  from public.tester_feedback where user_id = p.user_id
) f on true
left join lateral (
  select count(distinct (completed_at at time zone 'Africa/Nairobi')::date) as days, count(*) as weeks
  from public.player_weeks where user_id = p.user_id and status = 'completed'
) w on true
left join public.money_quiz_attempts pre on pre.user_id = p.user_id and pre.phase = 'pre'
left join public.money_quiz_attempts post on post.user_id = p.user_id and post.phase = 'post'
where coalesce(f.sent, 0) > 0 or coalesce(w.weeks, 0) > 0
order by points desc;

revoke all on public.volunteer_contributors from anon, authenticated;
