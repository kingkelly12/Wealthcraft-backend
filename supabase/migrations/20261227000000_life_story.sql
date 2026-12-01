-- =============================================================================
-- Life story: choices with consequences (app/game/story.py).
--
-- * player_story: one row per player for the current life: who they are and who
--   they're into, standing (landlord, boss, partner...), warnings, partner, exes,
--   children, pregnancy, scheduled follow-up events, alimony and child support.
--   Deleted when a new life starts. Server only (no policies).
-- * life_events.conditions: who an event fits (e.g. ["stage:dating", "partner<45"]).
--   life_events.major: the event can change a big thing (home, job, relationship);
--   at most one is dealt a week.
-- * life_event_choices.effects: what a choice does beyond cash and sanity.
-- * liabilities: a 'personal_loan' type for debts that come from events.
-- Safe to re-run.
-- =============================================================================

begin;

create table if not exists public.player_story (
  user_id     uuid primary key references public.profiles(user_id) on delete cascade,
  version     integer not null default 0,
  data        jsonb not null default '{}'::jsonb,
  updated_at  timestamptz not null default now()
);
alter table public.player_story enable row level security;
revoke all on public.player_story from anon, authenticated;

alter table public.life_events add column if not exists conditions jsonb;
alter table public.life_events add column if not exists major boolean not null default false;
alter table public.life_event_choices add column if not exists effects jsonb;

-- Event conditions replace the short "requires" list; requires stays for the events that use it.
alter table public.life_events drop constraint if exists life_events_requires_check;
alter table public.life_events add constraint life_events_requires_check
  check (requires is null or requires in ('job', 'no_job', 'rental', 'vehicle', 'student_loan', 'payday'));

alter table public.liabilities drop constraint if exists liabilities_liability_type_check;
alter table public.liabilities add constraint liabilities_liability_type_check
  check (liability_type in ('bank_loan', 'p2p_loan', 'luxury', 'personal_loan'));

commit;
