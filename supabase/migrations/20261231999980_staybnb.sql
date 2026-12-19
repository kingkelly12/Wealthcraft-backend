-- Staybnb: host guests in your spare room (app/game/staybnb.py, docs/STAYBNB_SPEC.md).
-- A listing per player (draft while a renter waits on the landlord), its stays, and a row per settled week.

create table if not exists public.staybnb_listings (
  id                     uuid primary key default gen_random_uuid(),
  user_id                uuid not null references public.profiles(user_id) on delete cascade,
  player_rental_id       uuid references public.player_rentals(id) on delete set null,
  player_home_id         uuid references public.player_homes(id) on delete set null,
  room_kind              text not null check (room_kind in ('bedroom', 'sofa')),
  tier                   text not null default 'cosy' check (tier in ('basic', 'cosy', 'boutique')),
  furnish_cost           numeric(10,2) not null default 0,
  price                  numeric(8,2) not null check (price > 0),
  cleaning               text not null default 'cleaner' check (cleaning in ('diy', 'cleaner', 'cohost')),
  parties                boolean not null default false,
  min_nights             integer not null default 1 check (min_nights between 1 and 3),
  status                 text not null default 'draft' check (status in ('draft', 'listed', 'paused', 'frozen', 'closed')),
  permission             text not null check (permission in ('owner', 'none', 'pending', 'approved', 'refused')),
  permission_asked_week  integer,
  permission_rent_uplift numeric(8,2) not null default 0,
  ask_halved             boolean not null default false,
  strikes                integer not null default 0,
  quiet_doubling         boolean not null default false,
  eviction_week          integer,
  references_until_week  integer,
  listed_week            integer not null,
  boost_until_week       integer,
  texts_used             jsonb not null default '[]',
  created_at             timestamptz not null default now(),
  closed_at              timestamptz
);
-- One listing that isn't closed per player.
create unique index if not exists staybnb_one_open on public.staybnb_listings (user_id) where status <> 'closed';

create table if not exists public.staybnb_stays (
  id            uuid primary key default gen_random_uuid(),
  listing_id    uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id       uuid not null references public.profiles(user_id) on delete cascade,
  guest         jsonb not null,
  start_week    integer not null,
  start_day     integer not null check (start_day between 0 and 6),
  nights        integer not null check (nights between 1 and 14),
  price         numeric(8,2) not null,
  booked_week   integer not null,
  status        text not null default 'upcoming'
                check (status in ('upcoming', 'staying', 'completed', 'cancelled_guest', 'cancelled_host')),
  text_effects  jsonb not null default '{}',
  cancel_fee    numeric(8,2) not null default 0,
  review_stars  numeric(2,1),
  review_text   text,
  created_at    timestamptz not null default now()
);
create index if not exists staybnb_stays_listing_week on public.staybnb_stays (listing_id, start_week);

create table if not exists public.staybnb_weeks (
  listing_id  uuid not null references public.staybnb_listings(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  week        integer not null,
  nights      integer not null default 0,
  revenue     numeric(10,2) not null default 0,
  fee         numeric(10,2) not null default 0,
  cohost      numeric(10,2) not null default 0,
  cleaning    numeric(10,2) not null default 0,
  supplies    numeric(10,2) not null default 0,
  damage      numeric(10,2) not null default 0,
  net         numeric(10,2) not null default 0,
  sanity      integer not null default 0,
  reviews     jsonb not null default '[]',
  created_at  timestamptz not null default now(),
  primary key (listing_id, week)
);

alter table public.staybnb_listings enable row level security;
alter table public.staybnb_stays enable row level security;
alter table public.staybnb_weeks enable row level security;
