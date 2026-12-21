-- Startups (app/game/startup.py, docs/STARTUP_SPEC.md) and The Rich List (app/game/rich_list.py, section 24).
-- Server-only tables: row level security on, no policies (the API reads and writes them with the service key).
-- A company's hidden numbers (how much customers really want it, the market's size) live in `state`, so
-- no player can read them.

create table if not exists public.startups (
  id            uuid primary key default gen_random_uuid(),
  founder_id    uuid not null references public.profiles(user_id) on delete cascade,
  life_number   integer not null default 0,
  name          text not null,
  sector        text not null,
  idea          jsonb not null default '{}',
  stage         text not null default 'build',
  mode          text not null default 'side',          -- side / full
  status        text not null default 'running',       -- running / sold / closed
  plan          jsonb not null default '{}',
  state         jsonb not null default '{}',
  holders       jsonb not null default '[]',           -- the cap table
  team          jsonb not null default '[]',
  cofounder     jsonb,
  rounds        jsonb not null default '[]',           -- past rounds
  offers        jsonb not null default '[]',           -- open term sheets and offers
  founded_week  integer not null,
  closed_week   integer,
  outcome       jsonb,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);
create unique index if not exists startups_one_running on public.startups (founder_id) where status = 'running';
create index if not exists startups_founder on public.startups (founder_id, created_at desc);

create table if not exists public.startup_weeks (
  startup_id  uuid not null references public.startups(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  week        integer not null,
  stage       text not null,
  customers   numeric(14,2) not null default 0,
  new         numeric(14,2) not null default 0,
  churned     numeric(14,2) not null default 0,
  revenue     numeric(16,2) not null default 0,
  costs       numeric(16,2) not null default 0,
  profit      numeric(16,2) not null default 0,
  cash_after  numeric(16,2) not null default 0,
  salary      numeric(12,2) not null default 0,
  sanity      integer not null default 0,
  signal      jsonb not null default '{}',
  causes      jsonb not null default '[]',
  plan        jsonb not null default '{}',
  events      jsonb not null default '[]',
  created_at  timestamptz not null default now(),
  primary key (startup_id, week)
);
create index if not exists startup_weeks_user_week on public.startup_weeks (user_id, week);

create table if not exists public.player_founder (
  user_id     uuid primary key references public.profiles(user_id) on delete cascade,
  experience  integer not null default 0,              -- 0-3: +1 for each startup that closed
  founded     integer not null default 0,
  best_exit   numeric(18,2) not null default 0,
  history     jsonb not null default '[]',
  badges      jsonb not null default '[]',             -- [{key, emoji, title, company, week}]: 🦄 Unicorn, $1M ARR, ...
  updated_at  timestamptz not null default now()
);
alter table public.player_founder add column if not exists badges jsonb not null default '[]';
alter table public.player_founder add column if not exists earnout jsonb;            -- section 27.2

-- The Rich List: an issue every 13 days, for everyone at once.
create table if not exists public.rich_list_issues (
  id            uuid primary key default gen_random_uuid(),
  number        integer not null unique,
  title         text not null,
  published_at  timestamptz not null default now(),
  next_at       timestamptz not null
);

create table if not exists public.rich_list_entries (
  issue_id          uuid not null references public.rich_list_issues(id) on delete cascade,
  list              text not null,                     -- rich / under30 / founders / billionaires
  rank              integer not null,
  user_id           uuid not null references public.profiles(user_id) on delete cascade,
  net_worth         numeric(18,2) not null default 0,
  value             numeric(18,2) not null default 0,  -- what the list ranks by (founders: the valuation)
  source            jsonb not null default '{}',
  start_background  text,
  age               integer,
  tags              jsonb not null default '[]',
  prev_rank         integer,
  anonymous         boolean not null default false,
  primary key (issue_id, list, rank)
);
create index if not exists rich_list_entries_user on public.rich_list_entries (user_id, issue_id);

create table if not exists public.rich_list_prefs (
  user_id     uuid primary key references public.profiles(user_id) on delete cascade,
  anonymous   boolean not null default false,
  seen_issue  integer,                                 -- the reveal plays once per issue
  shared_issue integer,                                -- told followers and squad about this issue
  updated_at  timestamptz not null default now()
);

alter table public.startups enable row level security;
alter table public.startup_weeks enable row level security;
alter table public.player_founder enable row level security;
alter table public.rich_list_issues enable row level security;
alter table public.rich_list_entries enable row level security;
alter table public.rich_list_prefs enable row level security;
alter table public.rich_list_prefs add column if not exists shared_issue integer;

-- The Rich List job: once a day it publishes the next issue if 13 days have passed (app/game/rich_list.py).
do $$ begin
  perform cron.schedule('rich-list', '0 9 * * *', 'select public.call_backend_cron(''/api/cron/rich-list/'')');
exception when others then
  raise notice 'rich-list not scheduled: run supabase/cron.sql first (%)', sqlerrm;
end $$;
