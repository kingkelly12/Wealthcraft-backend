-- 1. Typing indicators on private channels.
--    They were public broadcast channels named after player ids (typing-inbox:<id>, typing:<a>:<b>),
--    so anyone with the app's public key, even logged out, could join a player's inbox and watch who was
--    messaging them, or fake "typing…" from anyone. The app now joins them as private channels, which
--    Realtime only allows when these rules say yes. (A public channel with the same name is a different
--    channel: it hears nothing sent on the private one.)
--
--    typing:<a>:<b>     the chat between a and b: only a and b may listen or send.
--    typing-inbox:<id>  "someone is typing to you" for the Messages list: only <id> may listen;
--                       any signed-in player may send (that's how you tell them you're typing).
--
-- 2. chat_threads(): the Messages list in one query, one row per chat with its unread count. The app
--    used to download every message you ever sent or received (and stopped at 1,000 rows, so older
--    chats would quietly vanish). It runs as the caller: the chat and profile rules still apply.
--
-- Safe to re-run.

drop policy if exists "typing: listen" on realtime.messages;
create policy "typing: listen" on realtime.messages for select to authenticated
using (
  realtime.messages.extension = 'broadcast' and (
    (split_part(realtime.topic(), ':', 1) = 'typing'
       and auth.uid()::text in (split_part(realtime.topic(), ':', 2), split_part(realtime.topic(), ':', 3)))
    or
    (split_part(realtime.topic(), ':', 1) = 'typing-inbox'
       and split_part(realtime.topic(), ':', 2) = auth.uid()::text)
  )
);

drop policy if exists "typing: send" on realtime.messages;
create policy "typing: send" on realtime.messages for insert to authenticated
with check (
  realtime.messages.extension = 'broadcast' and (
    (split_part(realtime.topic(), ':', 1) = 'typing'
       and auth.uid()::text in (split_part(realtime.topic(), ':', 2), split_part(realtime.topic(), ':', 3)))
    or
    (split_part(realtime.topic(), ':', 1) = 'typing-inbox'
       and split_part(realtime.topic(), ':', 2) <> '' and auth.uid() is not null)
  )
);


create or replace function public.chat_threads()
returns table (
  other_user_id     uuid,
  other_username    text,
  other_avatar      text,
  last_message      text,
  last_from_me      boolean,
  last_status       text,
  last_message_time timestamptz,
  unread_count      bigint
)
language sql
stable
security invoker
set search_path = public
as $$
  with mine as (
    select m.content, m.status, m.timestamp, m.sender_id,
           case when m.sender_id = auth.uid() then m.recipient_id else m.sender_id end as other
      from chat_messages m
     where m.sender_id = auth.uid() or m.recipient_id = auth.uid()
  ),
  latest as (
    select distinct on (mine.other) * from mine order by mine.other, mine.timestamp desc
  ),
  unread as (
    select sender_id as other, count(*) as n
      from chat_messages
     where recipient_id = auth.uid() and status <> 'read'
     group by sender_id
  )
  select l.other, p.username, p.profile_picture_url, l.content, l.sender_id = auth.uid(), l.status, l.timestamp,
         coalesce(u.n, 0)
    from latest l
    left join profiles p on p.user_id = l.other
    left join unread u on u.other = l.other
   order by l.timestamp desc
   limit 200;
$$;

revoke all on function public.chat_threads() from public, anon;
grant execute on function public.chat_threads() to authenticated;

-- The other half of "my messages": the existing pair index covers messages you sent; this covers
-- the ones sent to you, newest first.
create index if not exists chat_messages_recipient_time_idx on public.chat_messages (recipient_id, timestamp desc);
