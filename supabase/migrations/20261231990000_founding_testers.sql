-- Founding Testers: the first 1,000 players get a numbered badge (#0001 to #1000), for good.
-- Existing players are numbered by sign-up date; after that every new profile takes the next number
-- until the 1,000 are gone. A sequence hands the numbers out, so two sign-ups at once never share one.
--
-- Also: partner_enquiries, what the website's "Talk to us about a pilot" form sends.
-- Safe to run again.

alter table public.profiles
  add column if not exists founding_tester_no integer;

do $$ begin
  alter table public.profiles add constraint profiles_founding_tester_no_key unique (founding_tester_no);
exception when duplicate_table or duplicate_object then null; end $$;

alter table public.profiles drop constraint if exists profiles_founding_tester_no_check;
alter table public.profiles add constraint profiles_founding_tester_no_check
  check (founding_tester_no is null or founding_tester_no between 1 and 1000);

create sequence if not exists public.founding_tester_seq;

-- Number the players who are already here, oldest first (only those without a number yet).
with taken as (select coalesce(max(founding_tester_no), 0) as top from public.profiles),
     queue as (
       select p.id, (select top from taken) + row_number() over (order by p.created_at, p.id) as n
       from public.profiles p
       where p.founding_tester_no is null
     )
update public.profiles p set founding_tester_no = q.n
from queue q
where p.id = q.id and q.n <= 1000;

-- The sequence carries on from the highest number given out.
select setval('public.founding_tester_seq', greatest((select coalesce(max(founding_tester_no), 0) from public.profiles), 1),
              (select count(*) > 0 from public.profiles where founding_tester_no is not null));

create or replace function public.assign_founding_tester()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
declare
  v_no bigint;
begin
  if new.founding_tester_no is null then
    v_no := nextval('public.founding_tester_seq');
    if v_no <= 1000 then
      new.founding_tester_no := v_no;
    end if;
  end if;
  return new;
end $$;

drop trigger if exists profiles_founding_tester on public.profiles;
create trigger profiles_founding_tester
  before insert on public.profiles
  for each row execute function public.assign_founding_tester();

revoke execute on function public.assign_founding_tester() from public, anon, authenticated;

-- Website enquiries (pilots, partnerships, advisors). Written by the server only.
create table if not exists public.partner_enquiries (
  id           uuid primary key default gen_random_uuid(),
  kind         text not null default 'pilot' check (kind in ('pilot', 'partner', 'advisor', 'ios', 'other')),
  name         text not null check (char_length(name) between 2 and 120),
  email        text not null check (char_length(email) between 5 and 200),
  organisation text check (char_length(organisation) <= 200),
  role         text check (char_length(role) <= 120),
  message      text check (char_length(message) <= 4000),
  handled      boolean not null default false,
  created_at   timestamptz not null default now()
);
create index if not exists partner_enquiries_created_idx on public.partner_enquiries (created_at desc);
alter table public.partner_enquiries enable row level security;   -- no policies: only the server's service key reads or writes
