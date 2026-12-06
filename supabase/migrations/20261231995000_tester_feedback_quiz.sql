-- Founding Testers: in-app feedback and the money-knowledge quiz (before and after).
--   * tester_feedback: what the Feedback button sends (bug, confusing, idea, love), with an optional
--     screenshot in the private `feedback` bucket.
--   * money_quiz_attempts: one 'pre' and one 'post' attempt per player; scored by the server.
--   * money_quiz_invites: when Jordan asked each player to take each quiz (so it's asked once).
-- Written and read by the server only (service key). Safe to run again.

create table if not exists public.tester_feedback (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references auth.users(id) on delete cascade,
  kind           text not null check (kind in ('bug', 'confusing', 'idea', 'love')),
  message        text not null check (char_length(message) between 3 and 4000),
  screen         text check (char_length(screen) <= 200),
  app_version    text check (char_length(app_version) <= 60),
  platform       text check (char_length(platform) <= 60),
  device         text check (char_length(device) <= 120),
  screenshot     text check (char_length(screenshot) <= 300),   -- path in the private `feedback` bucket
  handled        boolean not null default false,
  created_at     timestamptz not null default now()
);
create index if not exists tester_feedback_created_idx on public.tester_feedback (created_at desc);
create index if not exists tester_feedback_user_idx on public.tester_feedback (user_id, created_at desc);
alter table public.tester_feedback enable row level security;

create table if not exists public.money_quiz_attempts (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  phase       text not null check (phase in ('pre', 'post')),
  answers     jsonb not null,               -- {question id: option index}
  score       integer not null check (score >= 0),
  out_of      integer not null check (out_of > 0),
  confidence  integer check (confidence between 1 and 5),
  game_week   integer,                      -- the player's game week when they took it
  created_at  timestamptz not null default now(),
  unique (user_id, phase)
);
alter table public.money_quiz_attempts enable row level security;

create table if not exists public.money_quiz_invites (
  user_id  uuid not null references auth.users(id) on delete cascade,
  phase    text not null check (phase in ('pre', 'post')),
  sent_at  timestamptz not null default now(),
  primary key (user_id, phase)
);
alter table public.money_quiz_invites enable row level security;

-- Screenshots: private. Players upload into their own folder; nobody but the server can read them.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('feedback', 'feedback', false, 5242880, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do nothing;

drop policy if exists "feedback owner write" on storage.objects;
create policy "feedback owner write" on storage.objects for insert to authenticated
  with check (bucket_id = 'feedback' and auth.uid()::text = (storage.foldername(name))[1]);

-- The quiz nudge: once a day, Jordan invites players whose quiz is due (jobs/tester_quiz.py).
do $$ begin
  perform cron.schedule('tester-quiz', '0 15 * * *', 'select public.call_backend_cron(''/api/cron/tester-quiz/'')');
exception when others then
  raise notice 'tester-quiz not scheduled: run supabase/cron.sql first (%)', sqlerrm;
end $$;
