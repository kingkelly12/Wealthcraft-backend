-- Taking a startup public (app/game/listing.py, docs/STARTUP_SPEC.md 14.6).
-- Run this BEFORE deploying the backend that goes with it. Safe to run twice.
-- Server-only: row level security on, no policies (the API reads and writes these with the service key).

begin;

-- One for each company that went public. The game sets one price a day, the same for everyone.
create table if not exists public.startup_listings (
  id             uuid primary key default gen_random_uuid(),
  startup_id     uuid not null unique references public.startups(id) on delete cascade,
  founder_id     uuid not null references public.profiles(user_id) on delete cascade,
  company        jsonb not null default '{}',              -- name, emoji, sector
  listing_price  numeric(18,4) not null check (listing_price > 0),
  first_price    numeric(18,4) not null check (first_price > 0),    -- at the end of the first day
  price          numeric(18,4) not null check (price > 0),
  day            integer not null default 0,
  growth         numeric(8,4) not null default 0,
  climate        text not null default 'normal',
  status         text not null default 'open' check (status in ('open', 'ended')),
  listed_at      timestamptz not null default now(),
  next_price_at  timestamptz not null,
  opens_at       timestamptz not null,                     -- shares can be sold from here...
  ends_at        timestamptz not null,                     -- ...until here, when what's left is paid out
  opened_at      timestamptz                               -- everyone was told they can sell
);
create index if not exists startup_listings_status on public.startup_listings (status, next_price_at);
create index if not exists startup_listings_founder on public.startup_listings (founder_id);

create table if not exists public.startup_listing_prices (
  listing_id  uuid not null references public.startup_listings(id) on delete cascade,
  day         integer not null,
  price       numeric(18,4) not null,
  news        text,
  primary key (listing_id, day)
);

-- Who holds what: the founder, and each player who backed it.
create table if not exists public.startup_shares (
  id           uuid primary key default gen_random_uuid(),
  listing_id   uuid not null references public.startup_listings(id) on delete cascade,
  startup_id   uuid not null references public.startups(id) on delete cascade,
  user_id      uuid not null references public.profiles(user_id) on delete cascade,
  pledge_id    uuid unique references public.startup_pledges(id) on delete cascade,     -- empty for the founder
  put_in       numeric(14,2) not null default 0,
  granted      numeric(20,6) not null check (granted >= 0),          -- on listing day
  shares       numeric(20,6) not null check (shares >= 0),           -- still held
  most         numeric(20,2),                                        -- the most these can pay in all (empty: no limit)
  paid         numeric(20,2) not null default 0,
  locked_price numeric(18,4),                                        -- reached its limit: sold at this price
  status       text not null default 'held' check (status in ('held', 'sold', 'left')),
  week_no      integer not null default -1,                          -- the founder's quarter: which real week...
  week_sold    numeric(20,6) not null default 0,                     -- ...and how many were sold in it
  created_at   timestamptz not null default now()
);
create unique index if not exists startup_shares_founder on public.startup_shares (listing_id) where pledge_id is null;
create index if not exists startup_shares_user on public.startup_shares (user_id, status);
create index if not exists startup_shares_listing on public.startup_shares (listing_id, status);

alter table public.startup_listings enable row level security;
alter table public.startup_listing_prices enable row level security;
alter table public.startup_shares enable row level security;
revoke all on public.startup_listings, public.startup_listing_prices, public.startup_shares from anon, authenticated;

-- A backer's money in a listed company: 'listed' while they hold shares, then 'paid' with what they got in all.
alter table public.startup_pledges drop constraint if exists startup_pledges_status_check;
alter table public.startup_pledges add constraint startup_pledges_status_check
  check (status in ('held', 'withdrawn', 'refunded', 'invested', 'listed', 'paid', 'left'));

-- Listing day, all of it or none of it: the company, its first price, everyone's shares and the backers' records.
-- p_seen is the company as the server read it: if anything has changed since, nothing happens.
create or replace function public.startup_go_public(p_startup uuid, p_seen timestamptz, p_week integer, p_state jsonb,
                                                    p_outcome jsonb, p_listing jsonb, p_shares jsonb)
returns boolean
language plpgsql
security definer set search_path = public
as $$
declare
  c   startups%rowtype;
  v_l uuid := (p_listing->>'id')::uuid;
begin
  select * into c from startups where id = p_startup for update;
  if not found or c.status <> 'running' or c.updated_at <> p_seen then return false; end if;

  insert into startup_listings (id, startup_id, founder_id, company, listing_price, first_price, price, growth, climate,
                                listed_at, next_price_at, opens_at, ends_at)
  values (v_l, c.id, c.founder_id, p_listing->'company', (p_listing->>'listing_price')::numeric, (p_listing->>'price')::numeric,
          (p_listing->>'price')::numeric, (p_listing->>'growth')::numeric, p_listing->>'climate', (p_listing->>'listed_at')::timestamptz,
          (p_listing->>'next_price_at')::timestamptz, (p_listing->>'opens_at')::timestamptz, (p_listing->>'ends_at')::timestamptz);
  insert into startup_listing_prices (listing_id, day, price) values (v_l, 0, (p_listing->>'price')::numeric);

  -- A backer who started a new life a moment ago has given theirs up: only money still in the company gets shares.
  -- (The rounds first, then the pledges: the same order as startup_pledge_settle, so the two can't block each other.)
  perform 1 from startup_raises where startup_id = c.id order by id for update;
  perform 1 from startup_pledges where startup_id = c.id and status = 'invested' order by id for update;
  insert into startup_shares (id, listing_id, startup_id, user_id, pledge_id, put_in, granted, shares, most, locked_price)
  select x.id, v_l, c.id, x.user_id, x.pledge_id, x.put_in, x.shares, x.shares, x.most, x.locked_price
    from jsonb_to_recordset(p_shares) as x(id uuid, user_id uuid, pledge_id uuid, put_in numeric, shares numeric, most numeric, locked_price numeric)
   where x.pledge_id is null
      or exists (select 1 from startup_pledges p where p.id = x.pledge_id and p.startup_id = c.id and p.status = 'invested');
  update startup_pledges p set status = 'listed'
    from startup_shares s
   where s.pledge_id = p.id and s.listing_id = v_l;
  update startup_raises set status = 'ended', settled_at = now() where startup_id = c.id and status = 'funded';

  update startups set status = 'listed', closed_week = p_week, state = p_state, outcome = p_outcome, offers = '[]', updated_at = now()
   where id = c.id;
  return true;
end $$;

-- Sell shares: the shares, the wallet and the record change together. p_price and p_held are what the player saw: a
-- second tap, or a price that has just changed, sells nothing. p_all is the game itself paying out (a holding at its
-- limit, or the last day): no waiting and no weekly quarter. Returns what was paid.
create or replace function public.startup_share_sell(p_share uuid, p_user uuid, p_shares numeric, p_price numeric, p_held numeric,
                                                     p_reason text, p_all boolean default false)
returns numeric
language plpgsql
security definer set search_path = public
as $$
declare
  l        startup_listings%rowtype;
  h        startup_shares%rowtype;
  v_price  numeric;
  v_week   integer;
  v_paid   numeric;
  v_left   numeric;
begin
  -- The listing first, so its price can't change halfway.
  select s.* into l from startup_listings s join startup_shares x on x.listing_id = s.id where x.id = p_share for share of s;
  if not found then raise exception 'SHARES_GONE'; end if;
  select * into h from startup_shares where id = p_share for update;
  if h.user_id <> p_user or h.status <> 'held' then raise exception 'SHARES_GONE'; end if;
  if l.status <> 'open' then raise exception 'SHARES_GONE'; end if;
  if now() < l.opens_at then raise exception 'TOO_EARLY'; end if;
  v_price := coalesce(h.locked_price, l.price);
  if v_price <> p_price then raise exception 'PRICE_CHANGED'; end if;
  if h.shares <> p_held then raise exception 'SHARES_CHANGED'; end if;
  if p_shares is null or p_shares <= 0 or p_shares > h.shares then raise exception 'BAD_SHARES'; end if;

  v_week := floor(extract(epoch from now() - l.opens_at) / 604800);
  if h.pledge_id is null and not p_all then
    if (case when h.week_no = v_week then h.week_sold else 0 end) + p_shares > h.granted / 4 + 0.01 then
      raise exception 'QUARTER_SOLD';
    end if;
  end if;

  v_left := h.shares - p_shares;
  v_paid := round(p_shares * v_price, 2);
  if h.most is not null and h.paid + v_paid >= h.most then
    v_paid := h.most - h.paid;          -- the limit: nothing more to come
    v_left := 0;
  end if;
  update startup_shares
     set shares = v_left, paid = paid + v_paid, status = case when v_left = 0 then 'sold' else 'held' end,
         week_sold = case when week_no = v_week then week_sold else 0 end + p_shares, week_no = v_week
   where id = h.id;
  if v_left = 0 and h.pledge_id is not null then
    update startup_pledges set status = 'paid', returned = h.paid + v_paid where id = h.pledge_id and status = 'listed';
  end if;
  if v_paid > 0 then
    perform adjust_balance(h.user_id, v_paid, p_reason, case when h.pledge_id is null then 'startup' else 'startup_backing' end);
  end if;
  return v_paid;
end $$;

-- A new life keeps nothing from the old one, and nobody else gets it.
create or replace function public.startup_shares_leave(p_user uuid)
returns integer
language plpgsql
security definer set search_path = public
as $$
declare
  n integer;
begin
  update startup_shares set status = 'left', shares = 0 where user_id = p_user and status = 'held';
  get diagnostics n = row_count;
  update startup_pledges p set status = 'left', returned = s.paid
    from startup_shares s
   where s.pledge_id = p.id and s.user_id = p_user and s.status = 'left' and p.status = 'listed';
  return n;
end $$;

revoke all on function public.startup_go_public(uuid, timestamptz, integer, jsonb, jsonb, jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.startup_share_sell(uuid, uuid, numeric, numeric, numeric, text, boolean) from public, anon, authenticated;
revoke all on function public.startup_shares_leave(uuid) from public, anon, authenticated;
grant execute on function public.startup_go_public(uuid, timestamptz, integer, jsonb, jsonb, jsonb, jsonb) to service_role;
grant execute on function public.startup_share_sell(uuid, uuid, numeric, numeric, numeric, text, boolean) to service_role;
grant execute on function public.startup_shares_leave(uuid) to service_role;

commit;

notify pgrst, 'reload schema';
