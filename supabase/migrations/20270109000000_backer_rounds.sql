-- Backer rounds: players putting money into each other's startups (app/game/backers.py, docs/STARTUP_SPEC.md 13.6).
-- Run this BEFORE deploying the backend that goes with it. Safe to run twice.
-- Server-only tables: row level security on, no policies (the API reads and writes them with the service key).

create table if not exists public.startup_raises (
  id           uuid primary key default gen_random_uuid(),
  startup_id   uuid not null references public.startups(id) on delete cascade,
  founder_id   uuid not null references public.profiles(user_id) on delete cascade,
  company      jsonb not null default '{}',             -- name, emoji: still there once the company is gone
  stage        text not null,
  price        numeric(18,2) not null check (price > 0),    -- what the game says the company is worth before the money
  goal         numeric(14,2) not null check (goal > 0),
  raised       numeric(14,2) not null default 0,
  pitch        text not null default '',
  public       boolean not null default true,           -- false: only the friends asked can see it
  status       text not null default 'open' check (status in ('open', 'closing', 'funded', 'ended', 'failed')),
  why          text,                                    -- why a failed one failed
  mark         numeric(6,4) not null default 1,         -- what a stake counts for in net worth, per $1 put in (0 to 1)
  payout       numeric(16,2),                           -- once the company sold or closed: what all its backers share
  opened_at    timestamptz not null default now(),
  closes_at    timestamptz not null,
  claimed_at   timestamptz,
  funded_at    timestamptz,
  reminded_at  timestamptz,
  warned_at    timestamptz,                             -- the founder was told the company is about to be wound up
  told_at      timestamptz,                             -- the last push to the founder about a new backer
  settled_at   timestamptz                              -- every backer has been paid (or refunded)
);
create unique index if not exists startup_raises_one_open on public.startup_raises (startup_id) where status in ('open', 'closing');
create index if not exists startup_raises_status on public.startup_raises (status, closes_at);
create index if not exists startup_raises_startup on public.startup_raises (startup_id);

create table if not exists public.startup_pledges (
  id          uuid primary key default gen_random_uuid(),
  raise_id    uuid not null references public.startup_raises(id) on delete cascade,
  startup_id  uuid not null references public.startups(id) on delete cascade,
  founder_id  uuid not null references public.profiles(user_id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  amount      numeric(14,2) not null check (amount >= 0),
  -- held: set aside while the round is open. withdrawn / refunded: given back. invested: in the company.
  -- paid: the company ended and this is settled (returned says how much). left: the backer started a new life.
  status      text not null default 'held' check (status in ('held', 'withdrawn', 'refunded', 'invested', 'paid', 'left')),
  returned    numeric(16,2) not null default 0,
  created_at  timestamptz not null default now(),
  unique (raise_id, user_id)
);
create index if not exists startup_pledges_user on public.startup_pledges (user_id, status);
create index if not exists startup_pledges_founder on public.startup_pledges (founder_id, user_id);

create table if not exists public.startup_asks (
  id          uuid primary key default gen_random_uuid(),
  raise_id    uuid not null references public.startup_raises(id) on delete cascade,
  startup_id  uuid not null references public.startups(id) on delete cascade,
  founder_id  uuid not null references public.profiles(user_id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  declined    boolean not null default false,
  created_at  timestamptz not null default now(),
  unique (raise_id, user_id)
);
create index if not exists startup_asks_user on public.startup_asks (user_id);
create index if not exists startup_asks_founder on public.startup_asks (founder_id, created_at);

-- "Tell me when they raise."
create table if not exists public.startup_watchers (
  startup_id  uuid not null references public.startups(id) on delete cascade,
  user_id     uuid not null references public.profiles(user_id) on delete cascade,
  created_at  timestamptz not null default now(),
  primary key (startup_id, user_id)
);
create index if not exists startup_watchers_user on public.startup_watchers (user_id);

alter table public.startup_raises enable row level security;
alter table public.startup_pledges enable row level security;
alter table public.startup_asks enable row level security;
alter table public.startup_watchers enable row level security;
revoke all on public.startup_raises, public.startup_pledges, public.startup_asks, public.startup_watchers from anon, authenticated;

-- Put money into an open round: the wallet, the pledge and the round's total change together or not at all.
-- p_max is the most this player may have in this round (the server works out their limits). Two people going for the
-- last dollars wait for each other here, so a round can't be overfilled.
create or replace function public.startup_pledge(p_raise uuid, p_user uuid, p_amount numeric, p_max numeric)
returns numeric
language plpgsql
security definer set search_path = public
as $$
declare
  r     startup_raises%rowtype;
  v_had numeric;
begin
  if p_amount is null or p_amount <= 0 or p_amount <> round(p_amount, 2) then raise exception 'BAD_AMOUNT'; end if;
  select * into r from startup_raises where id = p_raise for update;
  if not found or r.status <> 'open' or r.closes_at <= now() then raise exception 'ROUND_CLOSED'; end if;
  if r.founder_id = p_user then raise exception 'OWN_STARTUP'; end if;
  if r.raised + p_amount > r.goal then raise exception 'ROUND_FULL'; end if;
  select amount into v_had from startup_pledges where raise_id = p_raise and user_id = p_user and status = 'held';
  if coalesce(v_had, 0) + p_amount > p_max then raise exception 'OVER_LIMIT'; end if;

  perform adjust_balance(p_user, -p_amount, 'Backing ' || coalesce(r.company->>'name', 'a startup'), 'startup_backing');
  insert into startup_pledges (raise_id, startup_id, founder_id, user_id, amount)
  values (p_raise, r.startup_id, r.founder_id, p_user, p_amount)
  on conflict (raise_id, user_id) do update
     set amount = case when startup_pledges.status = 'held' then startup_pledges.amount else 0 end + excluded.amount,
         status = 'held', returned = 0;
  update startup_raises set raised = raised + p_amount where id = p_raise;
  return r.raised + p_amount;
end $$;

-- Settle one pledge, once: only the call that moves it out of p_from pays, so a retry can't pay twice.
-- Money coming out of a round that's still open also comes off its total.
create or replace function public.startup_pledge_settle(p_pledge uuid, p_from text, p_to text, p_amount numeric, p_reason text)
returns boolean
language plpgsql
security definer set search_path = public
as $$
declare
  p       startup_pledges%rowtype;
  v_raise uuid;
begin
  -- The round first, then the pledge: the same order as startup_pledge, so the two can't block each other.
  select raise_id into v_raise from startup_pledges where id = p_pledge;
  perform 1 from startup_raises where id = v_raise for update;
  select * into p from startup_pledges where id = p_pledge for update;
  if not found or p.status <> p_from then return false; end if;
  if p_to = 'withdrawn' and not exists (select 1 from startup_raises where id = p.raise_id and status = 'open'
                                          and closes_at > now() + interval '24 hours') then
    raise exception 'TOO_LATE';
  end if;
  if p_from = 'held' then
    -- A refund is always exactly what was set aside. A backer who starts a new life ('left') gets nothing back: their
    -- old wallet is wiped anyway, and a round that's closing may already have counted this money as the company's.
    p_amount := case when p_to = 'left' then 0 else p.amount end;
    update startup_raises set raised = raised - p.amount where id = p.raise_id and status = 'open';
  end if;
  update startup_pledges set status = p_to, returned = coalesce(p_amount, 0) where id = p.id;
  if coalesce(p_amount, 0) > 0 then
    perform adjust_balance(p.user_id, round(p_amount, 2), p_reason, 'startup_backing');
  end if;
  return true;
end $$;

revoke all on function public.startup_pledge(uuid, uuid, numeric, numeric) from public, anon, authenticated;
revoke all on function public.startup_pledge_settle(uuid, text, text, numeric, text) from public, anon, authenticated;
grant execute on function public.startup_pledge(uuid, uuid, numeric, numeric) to service_role;
grant execute on function public.startup_pledge_settle(uuid, text, text, numeric, text) to service_role;

notify pgrst, 'reload schema';
