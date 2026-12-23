-- Players pick their username after the account exists, not while signing up.
-- Run this before deploying the backend that goes with it.
--
-- Until now a Google player was never asked: their username was the front of their email address, which other
-- players can see. And a name that was already taken quietly got four digits on the end.
--
-- Now a new account starts with a made-up name ("LuckyMango482") and a note that its player hasn't picked one:
-- the app shows "What should players call you?" once, with that name filled in. Players already carrying the
-- front of their email, or a name with digits we added, are asked too, and may keep it.
--
-- An app that still sends a username at sign-up (not updated yet) keeps working: that name is used as before.
--
-- Safe to run more than once: nobody is asked twice.

begin;

-- 1. Who still has to be asked. No policies: only the server reads it ("this name is someone's email" is private).
create table if not exists public.username_prompts (
  user_id     uuid primary key references auth.users(id) on delete cascade,
  reason      text not null check (reason in ('new', 'email', 'taken')),   -- made up by us, from their email, or theirs with digits added
  created_at  timestamptz not null default now(),
  answered_at timestamptz
);
alter table public.username_prompts enable row level security;
revoke all on public.username_prompts from anon, authenticated;
grant select, insert, update, delete on public.username_prompts to service_role;

-- 2. Made-up names nobody has. Fewer than asked for if the dice repeat themselves.
create or replace function public.suggest_usernames(p_count integer default 6)
 returns setof text
 language sql
 volatile
 security definer
 set search_path to ''
as $function$
  with words as (
    select array['Lucky','Bold','Calm','Swift','Sunny','Clever','Brave','Mellow','Golden','Quiet','Witty','Zesty',
                 'Cosmic','Velvet','Rapid','Humble','Jolly','Nimble','Steady','Bright','Wild','Cool','Royal','Smooth'] as a,
           array['Mango','Falcon','Tiger','Comet','Panda','Otter','Maple','Pepper','Rocket','Lemon','Koala','Raven',
                 'Cobra','Biscuit','Zebra','Coconut','Puma','Waffle','Gecko','Cactus','Dolphin','Ginger','Lynx','Peach'] as b
  ), made as materialized (
    select a[1 + floor(random() * 24)::int] || b[1 + floor(random() * 24)::int] || (100 + floor(random() * 900))::int::text as name
      from words, generate_series(1, greatest(1, least(p_count, 20)) * 3)
  )
  select distinct m.name from made m
   where not exists (select 1 from public.profiles p where p.username = m.name)
   limit greatest(1, least(p_count, 20));
$function$;
revoke execute on function public.suggest_usernames(integer) from public, anon, authenticated;
grant execute on function public.suggest_usernames(integer) to service_role;

-- 3. Sign-up. Same as before apart from the name.
create or replace function public.handle_new_user()
 returns trigger
 language plpgsql
 security definer
 set search_path to ''
as $function$
declare
  v_username text;
  v_ask      boolean := false;
  v_avatar   text;
  -- Starting cash for a new player. Tune to taste.
  c_starting_balance constant numeric := 5000;
begin
  -- Only an app that hasn't updated yet sends a name.
  v_username := left(regexp_replace(coalesce(new.raw_user_meta_data ->> 'username', ''), '[^A-Za-z0-9_.]', '', 'g'), 50);
  if char_length(v_username) < 3 or exists (select 1 from public.profiles where username = v_username) then
    v_ask := true;
    v_username := coalesce(
      (select s from public.suggest_usernames(1) s limit 1),
      'player' || left(replace(gen_random_uuid()::text, '-', ''), 12)
    );
  end if;

  -- Google sign-in sends the account's photo; any other address is dropped.
  v_avatar := new.raw_user_meta_data ->> 'avatar_url';
  if v_avatar is not null
     and v_avatar !~ '^https://([a-z0-9-]+\.)*googleusercontent\.com/[^@\s]*$' then
    v_avatar := null;
  end if;

  insert into public.profiles (user_id, username, profile_picture_url)
  values (new.id, v_username, v_avatar);

  if v_ask then
    insert into public.username_prompts (user_id, reason) values (new.id, 'new') on conflict do nothing;
  end if;

  insert into public.user_balances (user_id, current_balance)
  values (new.id, c_starting_balance);

  insert into public.transactions (user_id, type, category, amount, description)
  values (new.id, 'income', 'starting_balance', c_starting_balance, 'Starting cash');

  -- Every player is on game time from the start (week 1, a day's weeks ready to play).
  insert into public.player_game_clock (user_id) values (new.id) on conflict do nothing;

  return new;
end $function$;
revoke execute on function public.handle_new_user() from public, anon, authenticated;

-- 4. Players with a name they didn't choose: the front of their email, or the name they picked plus the four digits
--    a clash added (and "player" after anything shorter than three letters). Worked out as the old sign-up did.
with chosen as (
  select u.id, p.username,
         coalesce(u.raw_user_meta_data ->> 'username', '') <> '' as picked,
         left(regexp_replace(coalesce(nullif(u.raw_user_meta_data ->> 'username', ''), split_part(coalesce(u.email, ''), '@', 1)),
                             '[^A-Za-z0-9_.]', '', 'g'), 40) as name
    from auth.users u
    join public.profiles p on p.user_id = u.id
), based as (
  select id, username, picked, case when char_length(name) < 3 then name || 'player' else name end as base
    from chosen
   where name <> ''
)
insert into public.username_prompts (user_id, reason)
select id, case when picked then 'taken' else 'email' end from based
 where (not picked and username = base)
    or (left(username, char_length(base)) = base and substr(username, char_length(base) + 1) ~ '^[0-9]{4}$')
on conflict do nothing;

commit;

notify pgrst, 'reload schema';
