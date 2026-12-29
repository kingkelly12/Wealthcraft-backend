-- =============================================================================
-- Work the server does after it has replied (app/utils/after_reply.py)
-- =============================================================================
-- The server saves a note here, and this trigger calls it back at once to do the work inside a request of its
-- own, the way the scheduled jobs are called (public.call_backend_cron, supabase/cron.sql). Safe to run again,
-- and before or after the deploy. Until it's there, the server does the work in the background as before.
-- =============================================================================
begin;

create table if not exists public.after_reply (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  args        jsonb not null default '[]'::jsonb,
  created_at  timestamptz not null default now(),
  claimed_at  timestamptz
);
create index if not exists after_reply_waiting on public.after_reply (created_at) where claimed_at is null;

-- Only the server. (A note can hold the first words of a chat message, until it's done.)
alter table public.after_reply enable row level security;
revoke all on public.after_reply from anon, authenticated;
grant select, insert, update, delete on public.after_reply to service_role;

create or replace function public.after_reply_call()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
  perform public.call_backend_cron('/api/cron/after-reply/');
  return null;
exception when others then      -- the note stays, and the job that runs every 15 minutes does it
  raise warning 'after_reply: the server was not called: %', sqlerrm;
  return null;
end $$;
revoke all on function public.after_reply_call() from public, anon, authenticated;

drop trigger if exists after_reply_call on public.after_reply;
create trigger after_reply_call after insert on public.after_reply
  for each statement execute function public.after_reply_call();

commit;

notify pgrst, 'reload schema';

-- Should say true, true.
select to_regclass('public.after_reply') is not null as table_ready,
       to_regprocedure('public.call_backend_cron(text)') is not null as can_call_the_server;
