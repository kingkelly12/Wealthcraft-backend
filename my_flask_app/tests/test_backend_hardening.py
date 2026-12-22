"""
The backend audit fixes (2026-12-22): limits that hold, errors that don't leak, request size,
and the real caller address behind Cloud Run.
"""
import types
import uuid
from datetime import datetime, timezone

import pytest

from tests.conftest import make_token


# --- chat: a send limit, and the push after the reply ---------------------------------------------

@pytest.fixture
def chat(fake_supabase, monkeypatch):
    me, them = str(uuid.uuid4()), str(uuid.uuid4())
    pushes = []
    monkeypatch.setattr('app.routes.chat_routes.ExpoPushService',
                        type('P', (), {'send_notification_to_user': staticmethod(lambda *a, **k: pushes.append(k))}))
    later = []
    monkeypatch.setattr('app.utils.background_task.run_in_background', lambda fn, *a, **k: later.append(fn))
    fake_supabase.tables['profiles'] = [{'id': str(uuid.uuid4()), 'user_id': u, 'username': n} for u, n in ((me, 'me'), (them, 'sam'))]
    fake_supabase.tables['chat_messages'] = []
    return types.SimpleNamespace(me=me, them=them, pushes=pushes, later=later, fake=fake_supabase,
                                 headers={'Authorization': f'Bearer {make_token(me)}'})


def _send(client, chat, text='hi'):
    return client.post('/api/chat/send/', headers=chat.headers, json={'recipient_id': chat.them, 'content': text})


def test_the_push_goes_out_after_the_reply(client, chat):
    assert _send(client, chat).status_code == 200
    assert chat.pushes == [] and len(chat.later) == 1          # nothing sent while the sender waited
    chat.later[0]()
    assert chat.pushes[0]['user_id'] == chat.them and chat.pushes[0]['title'] == '💬 Message from me'
    note = chat.fake.rows('notifications')[-1]
    assert note['user_id'] == chat.them and note['related_user_id'] == chat.me


def test_sending_too_fast_is_refused(client, chat):
    from app.routes.chat_routes import SEND_LIMIT
    codes = [_send(client, chat, f'm{i}').status_code for i in range(SEND_LIMIT + 1)]
    assert codes == [200] * SEND_LIMIT + [429]
    assert len(chat.fake.rows('chat_messages')) == SEND_LIMIT
    assert len(chat.later) == SEND_LIMIT                       # the refused one makes no push


def test_old_messages_dont_count_towards_the_limit(client, chat):
    from app.routes.chat_routes import SEND_LIMIT
    chat.fake.tables['chat_messages'] = [{'id': str(uuid.uuid4()), 'sender_id': chat.me, 'recipient_id': chat.them,
                                          'content': 'old', 'timestamp': '2026-01-01T00:00:00+00:00'}
                                         for _ in range(SEND_LIMIT)]
    assert _send(client, chat).status_code == 200


def test_a_body_that_isnt_json_is_a_400_not_a_crash(client, chat):
    res = client.post('/api/chat/send/', headers={**chat.headers, 'Content-Type': 'text/plain'}, data='hello')
    assert res.status_code == 400


# --- errors: the player gets a sentence, we get the traceback ---------------------------------------

def test_a_crash_doesnt_send_the_database_error_to_the_app(client, chat, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError('relation "public.chat_messages" column secret_col does not exist')
    monkeypatch.setattr('app.routes.chat_routes.parallel', boom)
    res = _send(client, chat)
    assert res.status_code == 500
    assert 'secret_col' not in res.get_data(as_text=True)


def test_oops_logs_the_real_error(caplog):
    from app.utils.errors import SOMETHING_WENT_WRONG, oops
    try:
        raise ValueError('column x is missing')
    except ValueError as e:
        assert oops(e) == SOMETHING_WENT_WRONG
    assert 'column x is missing' in caplog.text


# --- request size ---------------------------------------------------------------------------------

def test_huge_requests_are_refused(client, auth_headers):
    res = client.post('/api/chat/send/', headers=auth_headers, json={'content': 'x' * (300 * 1024)})
    assert res.status_code == 413
    assert res.get_json()['error'] == 'TOO_LARGE'


# --- the caller's address behind Cloud Run --------------------------------------------------------

def _req(xff=None, remote='10.0.0.1'):
    return types.SimpleNamespace(headers={'X-Forwarded-For': xff} if xff else {}, remote_addr=remote)


def test_the_address_cloud_run_adds_is_used_not_one_the_caller_made_up():
    from app.utils.throttle import client_ip
    assert client_ip(_req('6.6.6.6, 102.0.9.220')) == '102.0.9.220'
    assert client_ip(_req('102.0.9.220')) == '102.0.9.220'
    assert client_ip(_req()) == '10.0.0.1'


def test_a_made_up_forwarded_address_doesnt_get_past_the_contact_form_limit(client, fake_supabase):
    good = {'kind': 'pilot', 'name': 'Ada', 'email': 'ada@example.com', 'message': 'Hello'}
    codes = [client.post('/api/public/enquiries/', json=good,
                         headers={'X-Forwarded-For': f'1.1.1.{i}, 203.0.113.9'}).status_code for i in range(6)]
    assert codes == [201] * 5 + [429]


# --- sign-up through the server (older app versions) ----------------------------------------------

def test_one_network_can_only_make_so_many_accounts_an_hour(client, monkeypatch):
    from app.routes.auth_routes import SIGNUPS_PER_HOUR
    from app.services.user_service import UserService
    user = types.SimpleNamespace(id='u', email='p@example.com', user_metadata={'username': 'p'}, created_at='2026-01-01')
    monkeypatch.setattr(UserService, 'create_user', staticmethod(lambda data: types.SimpleNamespace(user=user, session=None)))
    codes = [client.post('/api/auth/register/', headers={'X-Forwarded-For': '203.0.113.7'},
                         json={'username': f'player{i}', 'email': f'p{i}@example.com', 'password': 'secret1'}).status_code
             for i in range(SIGNUPS_PER_HOUR + 1)]
    assert codes == [201] * SIGNUPS_PER_HOUR + [429]
    other = client.post('/api/auth/register/', headers={'X-Forwarded-For': '198.51.100.1'},
                        json={'username': 'someone', 'email': 's@example.com', 'password': 'secret1'})
    assert other.status_code == 201


# --- mentor chat: the daily limit holds when messages arrive at once ------------------------------

@pytest.fixture
def mentor_chat(app, monkeypatch):
    from app import db
    from app.models.mentor import Mentor
    from app.models.profile import Profile
    from app.services.ai_service import AIService
    from app.services.mentor_service import MentorService
    uid = uuid.uuid4()
    mentor = Mentor(name='Coach Chen', role='strategic', personality='calm', greeting_template='Hi')
    db.session.add_all([mentor, Profile(user_id=uid, username='tester')])
    db.session.commit()
    monkeypatch.setattr(AIService, 'mentors_upgrading', staticmethod(lambda: False))
    monkeypatch.setattr(MentorService, 'analyze_player_finances', staticmethod(lambda _uid: {}))
    calls = []
    answer = {'message': 'Save first.', 'relationship_points': 5}
    monkeypatch.setattr(AIService, 'chat_with_mentor', staticmethod(lambda **k: calls.append(k) or state['answer']))
    state = {'answer': answer}
    return types.SimpleNamespace(uid=uid, mentor_id=str(mentor.id), calls=calls, state=state,
                                 headers={'Authorization': f'Bearer {make_token(str(uid))}'})


def _ask(client, m, text='How do I save?'):
    return client.post('/api/ai/mentor/chat/', headers=m.headers, json={'mentor_id': m.mentor_id, 'message': text})


def _player_messages(m):
    from app.models.player_mentor_interaction import PlayerMentorInteraction
    return PlayerMentorInteraction.query.filter_by(player_id=m.uid, is_player_message=True).count()


def test_a_mentor_answers_and_both_messages_are_saved(client, mentor_chat):
    res = _ask(client, mentor_chat)
    assert res.status_code == 200, res.get_json()
    assert res.get_json()['data']['mentor_response']['content'] == 'Save first.'
    assert _player_messages(mentor_chat) == 1


def test_messages_sent_at_once_cant_go_past_the_daily_limit(client, mentor_chat, monkeypatch):
    """The early check passed (another request hadn't saved yet), but the count after saving is over."""
    from app import db
    from app.models.player_mentor_interaction import PlayerMentorInteraction
    from app.services.ai_service import AIService
    for _ in range(AIService.DAILY_MESSAGE_LIMIT):
        db.session.add(PlayerMentorInteraction(player_id=mentor_chat.uid, mentor_id=uuid.UUID(mentor_chat.mentor_id),
                                               message_content='earlier', trigger_type='player_chat',
                                               is_player_message=True, sent_at=datetime.now(timezone.utc)))
    db.session.commit()
    monkeypatch.setattr(AIService, 'check_rate_limit', staticmethod(
        lambda *a: {'allowed': True, 'remaining': 1, 'resets_at': 'tomorrow', 'limit': AIService.DAILY_MESSAGE_LIMIT}))
    res = _ask(client, mentor_chat)
    assert res.status_code == 429
    assert mentor_chat.calls == []                                     # the AI was never asked
    assert _player_messages(mentor_chat) == AIService.DAILY_MESSAGE_LIMIT  # and the extra message was taken back


def test_an_unanswered_message_doesnt_count(client, mentor_chat):
    mentor_chat.state['answer'] = None
    res = _ask(client, mentor_chat)
    assert res.status_code == 503
    assert _player_messages(mentor_chat) == 0


def test_a_crash_after_the_answer_still_doesnt_count(client, mentor_chat):
    """The AI answered but saving the answer failed: the player never saw it."""
    mentor_chat.state['answer'] = {'relationship_points': 5}            # no 'message': building the reply raises
    assert _ask(client, mentor_chat).status_code == 500
    assert _player_messages(mentor_chat) == 0


def test_a_value_error_from_the_ai_doesnt_leave_the_message_behind(client, mentor_chat, monkeypatch):
    from app.services.ai_service import AIService

    def bad(**k):
        raise ValueError('odd reply')
    monkeypatch.setattr(AIService, 'chat_with_mentor', staticmethod(bad))
    assert _ask(client, mentor_chat).status_code == 400
    assert _player_messages(mentor_chat) == 0


def test_no_database_transaction_is_open_while_the_ai_thinks(client, mentor_chat, monkeypatch):
    from app import db
    from app.services.ai_service import AIService
    seen = []
    monkeypatch.setattr(AIService, 'chat_with_mentor', staticmethod(
        lambda **k: seen.append(db.session().in_transaction()) or mentor_chat.state['answer']))
    assert _ask(client, mentor_chat).status_code == 200
    assert seen == [False]


# --- found on review ------------------------------------------------------------------------------

def test_the_database_url_names_a_driver_thats_installed():
    """SQLAlchemy 2.1 takes a plain postgresql:// to mean psycopg 3: with only psycopg2 the server didn't start."""
    import os
    import subprocess
    import sys
    for url in ('postgres://u:p@localhost:6543/postgres', 'postgresql://u:p@localhost:6543/postgres'):
        out = subprocess.run([sys.executable, '-c', 'import run; print("engine", run.db and __import__("sqlalchemy").create_engine('
                              'run.app.config["SQLALCHEMY_DATABASE_URI"]).driver)'],
                             env={**os.environ, 'DATABASE_URL': url, 'FLASK_CONFIG': 'production'}, capture_output=True, text=True, timeout=60)
        assert 'engine psycopg2' in out.stdout, out.stderr[-600:]


def test_parallel_tasks_each_get_their_own_session(app):
    from app import db
    from app.utils.perf import parallel
    here = id(db.session())
    a, b = parallel(lambda: db.session(), lambda: db.session())
    assert len({here, id(a), id(b)}) == 3


def test_being_short_of_cash_isnt_called_our_fault():
    from app.utils.errors import NOT_ENOUGH_MONEY, oops
    assert oops(Exception('Insufficient funds')) == NOT_ENOUGH_MONEY
