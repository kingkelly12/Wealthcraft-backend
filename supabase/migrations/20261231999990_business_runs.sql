-- Running a business week by week (app/game/business.py): each business's plan, reputation and the
-- effects of your owner-text replies still to come, and a row per settled week with its causes.
-- Business profit is now paid weekly; payday no longer rolls it.

create table if not exists public.business_runs (
  user_asset_id  uuid primary key references public.user_assets(id) on delete cascade,
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  plan           jsonb not null default '{}',
  reputation     numeric(5,2) not null default 50,
  next_fx        jsonb not null default '{}',
  texts_used     jsonb not null default '[]',
  since_week     integer not null,
  updated_at     timestamptz not null default now()
);
create index if not exists business_runs_user on public.business_runs (user_id);

create table if not exists public.business_weeks (
  user_asset_id  uuid not null references public.user_assets(id) on delete cascade,
  user_id        uuid not null references public.profiles(user_id) on delete cascade,
  week           integer not null,
  name           text not null,
  revenue        numeric(12,2) not null default 0,
  goods          numeric(12,2) not null default 0,
  waste          numeric(12,2) not null default 0,
  wages          numeric(12,2) not null default 0,
  overheads      numeric(12,2) not null default 0,
  marketing      numeric(12,2) not null default 0,
  events         numeric(12,2) not null default 0,
  profit         numeric(12,2) not null default 0,
  customers      integer not null default 0,
  lost           integer not null default 0,
  causes         jsonb not null default '[]',
  plan           jsonb not null default '{}',
  reputation     numeric(5,2) not null default 50,
  sanity         integer not null default 0,
  outlook        text,
  created_at     timestamptz not null default now(),
  primary key (user_asset_id, week)
);
create index if not exists business_weeks_user_week on public.business_weeks (user_id, week);

alter table public.business_runs enable row level security;
alter table public.business_weeks enable row level security;
