-- =============================================================================
-- Texts arrive one question at a time (app/game/cast.py). While a question from someone is
-- waiting for your answer, their next one is held (not shown, not counted, not pushed) and arrives
-- when you answer. This also tidies texts already waiting: per person, only the oldest unanswered
-- question stays; the rest are held and come one at a time. Safe to re-run.
-- =============================================================================
begin;

alter table public.cast_messages add column if not exists held boolean not null default false;
create index if not exists cast_messages_held_idx on public.cast_messages (user_id, character, created_at) where held;

with waiting as (
  select id, row_number() over (partition by user_id, character order by created_at, id) as n
  from public.cast_messages
  where not from_player and replies is not null and replied_with is null and not held
)
update public.cast_messages m set held = true, push_due_at = null
from waiting w where m.id = w.id and w.n > 1;

commit;
