-- Replies in player chats: a message can quote an earlier message in the same conversation
-- (swipe a bubble to reply, like WhatsApp). If the quoted message is ever deleted, the reply stays
-- and just loses its quote. The server checks the quoted message is in the same chat before saving.
-- Safe to re-run.

alter table public.chat_messages
  add column if not exists reply_to_id uuid references public.chat_messages(id) on delete set null;

create index if not exists chat_messages_reply_to_idx on public.chat_messages (reply_to_id) where reply_to_id is not null;
