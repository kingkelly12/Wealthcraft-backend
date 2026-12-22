"""Reacting to a message in a player chat (long-press a bubble, like WhatsApp)."""
import uuid

import pytest

from tests.conftest import make_token


@pytest.fixture
def chat(fake_supabase, monkeypatch):
    me, them, stranger = (str(uuid.uuid4()) for _ in range(3))
    pushes = []

    def push(*a, **k):
        pushes.append(k)
        return True
    monkeypatch.setattr('app.routes.chat_routes.ExpoPushService',
                        type('P', (), {'send_notification_to_user': staticmethod(push)}))
    fake_supabase.tables['profiles'] = [{'id': str(uuid.uuid4()), 'user_id': u, 'username': n}
                                        for u, n in ((me, 'me'), (them, 'sam'), (stranger, 'jo'))]
    theirs = {'id': str(uuid.uuid4()), 'sender_id': them, 'recipient_id': me, 'content': 'bought 0.01 BTC 🚀', 'reactions': {}}
    mine = {'id': str(uuid.uuid4()), 'sender_id': me, 'recipient_id': them, 'content': 'nice', 'reactions': {}}
    elsewhere = {'id': str(uuid.uuid4()), 'sender_id': stranger, 'recipient_id': them, 'content': 'hi', 'reactions': {}}
    fake_supabase.tables['chat_messages'] = [theirs, mine, elsewhere]
    return {'me': me, 'them': them, 'theirs': theirs, 'mine': mine, 'elsewhere': elsewhere, 'pushes': pushes,
            'headers': {'Authorization': f'Bearer {make_token(me)}'}}


def _react(client, chat, msg, emoji):
    return client.post('/api/chat/react/', headers=chat['headers'], json={'message_id': msg['id'], 'emoji': emoji})


def test_reacting_saves_it_and_tells_the_author(client, chat):
    res = _react(client, chat, chat['theirs'], '❤️')
    assert res.status_code == 200, res.get_json()
    assert res.get_json()['data']['reactions'] == {chat['me']: '❤️'}
    assert chat['theirs']['reactions'] == {chat['me']: '❤️'}
    (push,) = chat['pushes']
    assert push['user_id'] == chat['them'] and push['title'] == 'me reacted ❤️ to your message'
    assert 'bought 0.01 BTC' in push['body'] and push['data']['screen'] == f"/chat/{chat['me']}"


def test_one_reaction_each_the_same_again_removes_it(client, chat):
    _react(client, chat, chat['theirs'], '👍')
    _react(client, chat, chat['theirs'], '😂')                    # replaces, no second push
    assert chat['theirs']['reactions'] == {chat['me']: '😂'}
    res = _react(client, chat, chat['theirs'], '😂')              # the same again: taken back
    assert res.get_json()['data']['reactions'] == {} and res.get_json()['data']['emoji'] is None
    assert len(chat['pushes']) == 1


def test_both_people_can_react_to_the_same_message(client, chat):
    chat['mine']['reactions'] = {chat['them']: '🔥'}
    _react(client, chat, chat['mine'], '🙏')
    assert chat['mine']['reactions'] == {chat['them']: '🔥', chat['me']: '🙏'}
    assert chat['pushes'] == []                                   # your own message: nobody to tell


def test_heart_without_the_variation_selector_still_counts(client, chat):
    res = _react(client, chat, chat['theirs'], '\u2764')
    assert res.status_code == 200 and chat['theirs']['reactions'] == {chat['me']: '❤️'}


def test_only_the_reaction_bar_emojis(client, chat):
    for bad in ('lol', '🤡', '<script>'):
        res = _react(client, chat, chat['theirs'], bad)
        assert res.status_code == 400 and res.get_json()['error'] == 'INVALID_REACTION', bad
    assert chat['theirs']['reactions'] == {}


def test_you_cant_react_in_someone_elses_chat(client, chat):
    for msg in (chat['elsewhere'], {'id': str(uuid.uuid4())}):
        res = _react(client, chat, msg, '👍')
        assert res.status_code == 404
    assert chat['elsewhere']['reactions'] == {}


def test_removing_with_no_emoji(client, chat):
    _react(client, chat, chat['theirs'], '😮')
    res = client.post('/api/chat/react/', headers=chat['headers'], json={'message_id': chat['theirs']['id']})
    assert res.status_code == 200 and chat['theirs']['reactions'] == {}
