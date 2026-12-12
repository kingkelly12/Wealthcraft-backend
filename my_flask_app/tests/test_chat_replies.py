"""Replying to a message in a player chat (swipe to reply): the quoted message must be in that chat."""
import uuid

import pytest

from tests.conftest import make_token


@pytest.fixture
def chat(fake_supabase, monkeypatch):
    me, them, stranger = (str(uuid.uuid4()) for _ in range(3))
    monkeypatch.setattr('app.routes.chat_routes.ExpoPushService',
                        type('P', (), {'send_notification_to_user': staticmethod(lambda *a, **k: None)}))
    fake_supabase.tables['profiles'] = [{'id': str(uuid.uuid4()), 'user_id': u, 'username': n}
                                        for u, n in ((me, 'me'), (them, 'sam'), (stranger, 'jo'))]
    theirs = {'id': str(uuid.uuid4()), 'sender_id': them, 'recipient_id': me, 'content': 'you there?'}
    other_chat = {'id': str(uuid.uuid4()), 'sender_id': stranger, 'recipient_id': me, 'content': 'hi'}
    fake_supabase.tables['chat_messages'] = [theirs, other_chat]
    return {'me': me, 'them': them, 'theirs': theirs, 'other_chat': other_chat, 'fake': fake_supabase,
            'headers': {'Authorization': f'Bearer {make_token(me)}'}}


def _send(client, chat, **body):
    return client.post('/api/chat/send/', headers=chat['headers'], json={'recipient_id': chat['them'], 'content': 'yes!', **body})


def test_a_reply_saves_which_message_it_answers(client, chat):
    res = _send(client, chat, reply_to_id=chat['theirs']['id'])
    assert res.status_code in (200, 201), res.get_json()
    saved = chat['fake'].tables['chat_messages'][-1]
    assert saved['content'] == 'yes!' and saved['reply_to_id'] == chat['theirs']['id']


def test_a_plain_message_has_no_reply(client, chat):
    assert _send(client, chat).status_code in (200, 201)
    assert 'reply_to_id' not in chat['fake'].tables['chat_messages'][-1]


def test_you_cant_quote_a_message_from_another_chat(client, chat):
    res = _send(client, chat, reply_to_id=chat['other_chat']['id'])
    assert res.status_code == 400 and res.get_json()['error'] == 'INVALID_REPLY'
    assert len(chat['fake'].tables['chat_messages']) == 2


def test_you_cant_quote_a_message_that_doesnt_exist(client, chat):
    res = _send(client, chat, reply_to_id=str(uuid.uuid4()))
    assert res.status_code == 400 and res.get_json()['error'] == 'INVALID_REPLY'
