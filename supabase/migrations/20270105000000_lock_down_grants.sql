-- Lock down what the app's own keys can change, and keep new tables locked down.
--
-- Supabase gives the anon and authenticated roles INSERT, UPDATE, DELETE and TRUNCATE on every
-- public table. Row-level security was the only thing stopping writes: today no policy allows
-- them (bar the two below), but one careless policy would have opened a table to every player.
-- All game writes go through the server (service_role), which this doesn't touch.
--
-- What the app still writes itself, and keeps:
--   profiles.expo_push_token, push_token_updated_at   (column grant + "own push token" policy)
--   chat_messages.status                              (column grant + "chat recipient marks read")
-- Reading is unchanged: SELECT grants stay, and RLS still decides which rows.
--
-- Also: a new account's profile photo comes from the sign-up's avatar_url, which anyone can set
-- by calling Supabase's sign-up directly. Only Google's photo service is accepted there now,
-- matching what the server allows (app/utils/photos.py); a player can still upload their own
-- photo from the app later.
--
-- Safe to run more than once.

begin;

-- 1. Writes: none from anon, only the two column grants for authenticated.
revoke insert, update, delete, truncate, references, trigger
  on all tables in schema public from anon;
revoke insert, update, delete, truncate, references, trigger
  on all tables in schema public from authenticated;

grant update (expo_push_token, push_token_updated_at) on public.profiles to authenticated;
grant update (status) on public.chat_messages to authenticated;

-- 2. Tables made later (by you in the SQL Editor, as postgres) start the same way.
alter default privileges for role postgres in schema public
  revoke insert, update, delete, truncate, references, trigger on tables from anon, authenticated;

-- 3. Sign-up: keep only a Google photo URL.
create or replace function public.handle_new_user()
 returns trigger
 language plpgsql
 security definer
 set search_path to ''
as $function$
declare
  v_base     text;
  v_username text;
  v_avatar   text;
  v_try      integer := 0;
  -- Starting cash for a new player. Tune to taste.
  c_starting_balance constant numeric := 5000;
begin
  v_base := coalesce(
    nullif(new.raw_user_meta_data ->> 'username', ''),
    nullif(split_part(coalesce(new.email, ''), '@', 1), ''),
    'player'
  );
  v_base := left(regexp_replace(v_base, '[^A-Za-z0-9_.]', '', 'g'), 40);
  if char_length(v_base) < 3 then
    v_base := v_base || 'player';
  end if;
  v_username := v_base;

  while exists (select 1 from public.profiles where username = v_username) loop
    v_try := v_try + 1;
    v_username := v_base || (floor(random() * 9000) + 1000)::int::text;
    if v_try > 20 then
      v_username := v_base || replace(gen_random_uuid()::text, '-', '');
      exit;
    end if;
  end loop;

  -- Google sign-in sends the account's photo; any other address is dropped.
  v_avatar := new.raw_user_meta_data ->> 'avatar_url';
  if v_avatar is not null
     and v_avatar !~ '^https://([a-z0-9-]+\.)*googleusercontent\.com/[^@\s]*$' then
    v_avatar := null;
  end if;

  insert into public.profiles (user_id, username, profile_picture_url)
  values (new.id, v_username, v_avatar);

  insert into public.user_balances (user_id, current_balance)
  values (new.id, c_starting_balance);

  insert into public.transactions (user_id, type, category, amount, description)
  values (new.id, 'income', 'starting_balance', c_starting_balance, 'Starting cash');

  -- Every player is on game time from the start (week 1, a day's weeks ready to play).
  insert into public.player_game_clock (user_id) values (new.id) on conflict do nothing;

  return new;
end $function$;

commit;
