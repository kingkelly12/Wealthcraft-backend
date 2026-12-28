-- Two things other players see on a profile that were wrong:
--   1. A new player had $5,000 in cash but a net worth of $0 until something made the server work it out.
--   2. Everyone was called "Beginner" for good: nothing ever changed the label.
-- Run this after 20270107000000_username_after_signup.sql. It doesn't matter whether the backend is deployed first.
-- Safe to run twice in a row. To change the levels later, see part 1.

begin;

-- 1. The label for a net worth.
--    To change the levels later: edit them here, then run ONLY part 1 and part 5. Don't run the whole file again:
--    part 3 is the sign-up code as it was on this date, and would undo any newer version of it.
create or replace function public.wealth_level_for(p_net_worth numeric)
 returns text
 language sql
 immutable
 set search_path to ''
as $function$
  select case
    when p_net_worth >= 10000000 then 'Multi-Millionaire'
    when p_net_worth >= 1000000  then 'Millionaire'
    when p_net_worth >= 250000   then 'Wealthy'
    when p_net_worth >= 50000    then 'Comfortable'
    when p_net_worth >= 10000    then 'Getting There'
    else 'Beginner'
  end;
$function$;
revoke execute on function public.wealth_level_for(numeric) from public, anon, authenticated;

-- 2. The label follows the net worth, whoever saves it.
create or replace function public.set_wealth_level()
 returns trigger
 language plpgsql
 security definer
 set search_path to ''
as $function$
begin
  new.wealth_level := public.wealth_level_for(new.net_worth);
  return new;
end $function$;
revoke execute on function public.set_wealth_level() from public, anon, authenticated;

drop trigger if exists profiles_wealth_level on public.profiles;
create trigger profiles_wealth_level
  before insert or update of net_worth, wealth_level on public.profiles
  for each row execute function public.set_wealth_level();

-- 3. Sign-up. Same as before apart from the net worth.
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

  -- Their cash is all they have, so it's their net worth too.
  insert into public.profiles (user_id, username, profile_picture_url, net_worth)
  values (new.id, v_username, v_avatar, c_starting_balance);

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

-- 4. Players still at $0 because it was never worked out: cash is all they have, so that's their net worth.
--    Anyone who owns or owes something else is left alone (the game works theirs out as they play).
update public.profiles p
   set net_worth = b.current_balance
  from public.user_balances b
 where b.user_id = p.user_id
   and coalesce(p.net_worth, 0) = 0
   and b.current_balance > 0
   and not exists (select 1 from public.user_assets x where x.user_id = p.user_id)
   and not exists (select 1 from public.liabilities x where x.user_id = p.user_id and x.remaining_balance > 0)
   and not exists (select 1 from public.player_liabilities x where x.player_id = p.user_id and x.is_active)
   and not exists (select 1 from public.player_homes x where x.player_id = p.user_id and x.is_active)
   and not exists (select 1 from public.player_land x where x.player_id = p.user_id and x.is_active)
   and not exists (select 1 from public.startups x where x.founder_id = p.user_id and x.status = 'running')
   and not exists (select 1 from public.startup_pledges x where x.user_id = p.user_id and x.status in ('held', 'invested'));

-- 5. Everyone's label, from the net worth they have now. (Run this with part 1 after changing the levels.)
update public.profiles
   set wealth_level = public.wealth_level_for(net_worth)
 where wealth_level is distinct from public.wealth_level_for(net_worth);

commit;
