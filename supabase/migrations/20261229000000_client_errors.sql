-- =============================================================================
-- Crash reports from the app (app/routes/client_error_routes.py, app: lib/crashReport.ts).
-- fatal: a JavaScript error that closed the app. caught: one the error screen caught.
-- unclean_exit: the app closed while a screen was open and nothing was reported (usually a
-- native crash, or the phone killing the app). Server only. Safe to re-run.
-- Read the latest: select created_at, kind, screen, message from client_errors order by created_at desc limit 20;
-- =============================================================================
begin;

create table if not exists public.client_errors (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid references public.profiles(user_id) on delete set null,
  kind         text not null check (kind in ('fatal', 'caught', 'unclean_exit')),
  message      text not null,
  stack        text,
  screen       text,
  app_version  text,
  update_id    text,
  platform     text,
  device       text,
  happened_at  timestamptz,
  created_at   timestamptz not null default now()
);
create index if not exists client_errors_created_idx on public.client_errors (created_at desc);
alter table public.client_errors enable row level security;
revoke all on public.client_errors from anon, authenticated;

commit;
