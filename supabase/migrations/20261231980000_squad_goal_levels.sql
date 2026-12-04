-- Squad goals: the owner picks what the squad chases (net worth or monthly income) and how hard
-- (Chill, Steady, Grind). Hitting it pays every member a cash bonus. A pick starts next Monday:
-- goal_type/goal_level apply from goal_level_from on, goal_type_prev/goal_level_prev before it.
-- Safe to run again.
alter table public.squads
  add column if not exists goal_type       text not null default 'net_worth',
  add column if not exists goal_type_prev  text not null default 'net_worth',
  add column if not exists goal_level      text not null default 'steady',
  add column if not exists goal_level_prev text not null default 'steady',
  add column if not exists goal_level_from date not null default '2000-01-03';

alter table public.squads drop constraint if exists squads_goal_level_check;
alter table public.squads add constraint squads_goal_level_check
  check (goal_level in ('chill', 'steady', 'grind') and goal_level_prev in ('chill', 'steady', 'grind')
         and goal_type in ('net_worth', 'income') and goal_type_prev in ('net_worth', 'income'));

-- Where each member's monthly income stood when the calendar week began (the income goal).
alter table public.squad_member_weeks
  add column if not exists start_income numeric(14,2);
