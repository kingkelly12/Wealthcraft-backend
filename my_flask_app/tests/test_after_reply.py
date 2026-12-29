"""Work done after a reply (app/utils/after_reply.py)."""
import importlib
import json
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from app.utils import after_reply as A, background_task, perf
from tests.conftest import TEST_CRON_SECRET, make_token

CRON = {'Authorization': f'Bearer {TEST_CRON_SECRET}'}
NOTES = 'after_reply'


@pytest.fixture
def did(monkeypatch, fake_supabase):
    """What the work was called with, in place of doing it. Threads started: did.threads."""
    class Did(list):
        threads = []
    out = Did()
    out.threads = []
    monkeypatch.setattr('app.game.startup._net_worth', lambda *a: out.append(a))
    monkeypatch.setattr(background_task, 'run_in_background', lambda fn, *a, **k: out.threads.append(fn))
    return out


@pytest.fixture
def cloud(monkeypatch):
    monkeypatch.setenv('K_SERVICE', 'x')


def test_every_name_leads_to_a_function():
    for where in A.TASKS.values():
        module, fn = where.split(':')
        assert callable(getattr(importlib.import_module(module), fn)), where


def test_every_name_used_is_known_and_nothing_else_starts_a_thread():
    used, threads = set(), []
    for f in Path('app').rglob('*.py'):
        text = f.read_text()
        used |= set(re.findall(r"\b_?later\('(\w+)'", text))
        threads += [f.name for _ in re.findall(r'run_in_background\(|threading\.Thread\(', text)]
    assert used - {'name'} == set(A.TASKS)      # ('name' is the example in its own notes)
    # The helper itself, the way out when a note can't be saved, and perf.py refreshing a list (harmless if it stalls).
    assert sorted(threads) == ['after_reply.py', 'background_task.py', 'background_task.py', 'perf.py']


def test_a_note_is_saved_and_done_when_the_database_calls(app, client, did, cloud, fake_supabase):
    with app.test_request_context():
        A.later('net_worth', 'u1')
    assert not did and not did.threads and len(fake_supabase.rows(NOTES)) == 1
    res = client.post('/api/cron/after-reply/', headers=CRON)
    assert res.get_json()['data'] == {'done': 1} and did == [('u1',)] and not fake_supabase.rows(NOTES)
    client.post('/api/cron/after-reply/', headers=CRON)
    assert len(did) == 1
    assert client.post('/api/cron/after-reply/').status_code == 401


def test_a_note_that_cannot_be_saved_is_done_by_a_thread(app, did, cloud, fake_supabase, monkeypatch):
    monkeypatch.setattr(A.supabase, 'table', lambda name: 1 / 0)
    with app.test_request_context():
        A.later('net_worth', 'u1')
    assert not did and len(did.threads) == 1
    did.threads[0]()
    assert did == [('u1',)]


def test_a_job_does_it_on_the_spot(app, did, cloud, fake_supabase):
    A.later('net_worth', 'no request')
    with app.test_request_context():
        A.nobody_waits()
        A.later('net_worth', 'a job')
        perf.parallel(lambda: A.later('net_worth', 'side by side'), lambda: None)
    assert did == [('no request',), ('a job',), ('side by side',)] and not did.threads and not fake_supabase.rows(NOTES)


def test_what_is_passed_survives_being_saved(app, did):
    u = uuid.UUID(int=1)
    A.later('net_worth', Decimal('1.5'), {'b', 'a'}, datetime(2026, 1, 2, tzinfo=timezone.utc), u, None, {'k': [1]})
    assert did == [(1.5, ['a', 'b'], '2026-01-02T00:00:00+00:00', str(u), None, {'k': [1]})]
    with pytest.raises(KeyError):
        A.later('typo')


def _note(fake, name='net_worth', args=('x',), ago=0, claimed=None):
    row = {'id': str(uuid.uuid4()), 'name': name, 'args': list(args), 'claimed_at': claimed and A._iso(claimed), 'created_at': A._iso(ago)}
    fake.rows(NOTES).append(row)
    return row


def test_one_that_fails_never_stops_the_others_and_is_not_repeated(app, did, fake_supabase, monkeypatch):
    monkeypatch.setattr('app.game.backers.company_ended', lambda row: 1 / 0)
    _note(fake_supabase, 'company_ended', [{}])
    for i in range(20):
        _note(fake_supabase, args=[i])
    assert A.run_waiting() == 21 and sorted(did) == [(i,) for i in range(20)] and not fake_supabase.rows(NOTES)


def test_a_claimed_or_unknown_note_is_left_alone(app, did, fake_supabase):
    _note(fake_supabase, claimed=5)
    _note(fake_supabase, name='from_a_newer_version')
    assert A.run_waiting() == 0 and not did and len(fake_supabase.rows(NOTES)) == 2


def test_the_quarter_hour_job_does_lost_ones_and_clears_dead_ones(client, app, did, fake_supabase, monkeypatch):
    from app.routes import cron_routes
    monkeypatch.setattr(cron_routes, 'run_cast_pushes', lambda: {})
    _note(fake_supabase, args=['lost'], ago=300)
    fresh = _note(fake_supabase, args=['its own call is on the way'], ago=10)
    _note(fake_supabase, args=['dead'], ago=90000, claimed=90000)
    assert client.post('/api/cron/cast-pushes/', headers=CRON).status_code == 200
    assert did == [('lost',)] and fake_supabase.rows(NOTES) == [fresh]


def test_a_chat_message_end_to_end(client, fake_supabase, cloud, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    me, them, pushed = str(uuid.uuid4()), str(uuid.uuid4()), []
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, **k: pushed.append(k)))
    fake_supabase.rows('profiles').extend({'id': str(uuid.uuid4()), 'user_id': u, 'username': n} for u, n in ((me, 'ann'), (them, 'sam')))
    words = 'x' * 120
    res = client.post('/api/chat/send/', headers={'Authorization': f'Bearer {make_token(me)}'}, json={'recipient_id': them, 'content': words})
    assert res.status_code == 200 and not pushed
    note = fake_supabase.rows(NOTES)[0]
    json.dumps(note['args'])
    client.post('/api/cron/after-reply/', headers=CRON)
    saved = fake_supabase.rows('notifications')[-1]
    assert saved['message'] == 'x' * 80 + '...' and saved['user_id'] == them and saved['related_user_id'] == me
    assert pushed[0]['title'] == '💬 Message from ann' and pushed[0]['body'] == 'x' * 50 + '...'
    assert pushed[0]['data'] == {'sender_id': me, 'sender_name': 'ann', 'message_id': str(res.get_json()['message_id']), 'screen': f'/chat/{me}'}


def test_followers_hear_from_a_note(app, fake_supabase, cloud, client, monkeypatch):
    from app.services.push_notification_service import ExpoPushService as P
    pushed = []
    monkeypatch.setattr(P, 'send_notifications_to_users', classmethod(lambda cls, **k: pushed.append(k)))
    fake_supabase.rows('profiles').append({'user_id': 'a', 'username': 'ann'})
    fake_supabase.rows('user_follows').append({'id': '1', 'follower_id': 'fan', 'following_id': 'a'})
    with app.test_request_context():
        P.notify_followers_of_financial_move(fake_supabase, 'a', 'buy_asset', 'Gold', amount=Decimal('50'))
    assert not pushed
    client.post('/api/cron/after-reply/', headers=CRON)
    assert pushed[0]['user_notifications'][0]['body'] == 'ann just invested in Gold. Are you keeping up?'


def test_a_stalled_refresh_never_holds_everyone_up(monkeypatch):
    monkeypatch.setenv('CATALOG_CACHE_SECONDS', '300')
    monkeypatch.setattr(perf, 'WAIT_FOR_LOAD', .05)
    perf.clear_cache()
    lock = perf._loading.setdefault('stalled', perf.threading.Lock())
    lock.acquire()
    try:
        assert perf.cached('stalled', lambda: 'loaded') == 'loaded' and lock.locked()
    finally:
        lock.release()
        perf.clear_cache()
