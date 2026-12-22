-- Reactions in player chats (long-press a bubble, pick an emoji, like WhatsApp).
-- One reaction per person per message: reactions = {"<user id>": "❤️", ...}. Picking the same emoji
-- again removes it; picking another replaces it. Only the server changes it (POST /api/chat/react/):
-- the app can still only update `status` on chat_messages (see the column grant in schema.sql).
-- Safe to re-run.

alter table public.chat_messages
  add column if not exists reactions jsonb not null default '{}'::jsonb;

-- Set or clear one person's reaction in a single statement, so two people reacting at the same
-- moment can't overwrite each other. Returns the message's reactions afterwards (null: no such message).
create or replace function public.chat_react(p_message uuid, p_user uuid, p_emoji text)
returns jsonb
language sql
security definer
set search_path = public
as $$
  update public.chat_messages
     set reactions = case
           when p_emoji is null then reactions - p_user::text
           else reactions || jsonb_build_object(p_user::text, p_emoji)
         end
   where id = p_message
  returning reactions;
$$;

revoke all on function public.chat_react(uuid, uuid, text) from public, anon, authenticated;
grant execute on function public.chat_react(uuid, uuid, text) to service_role;
