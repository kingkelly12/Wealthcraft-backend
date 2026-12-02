-- =============================================================================
-- Android pushes straight through Firebase (see my_flask_app/app/services/fcm.py).
-- The app now also registers the phone's Firebase token. Pushes sent that way are shown by
-- Android itself, so phones that put apps to sleep (Vivo, Oppo, Xiaomi) still show them.
-- Run this BEFORE deploying the server. Safe to re-run.
-- =============================================================================
alter table public.profiles add column if not exists fcm_token text;
create index if not exists profiles_fcm_token_idx on public.profiles (fcm_token) where fcm_token is not null;
