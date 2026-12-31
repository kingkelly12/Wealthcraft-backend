"""Build with us (volunteers): joining, and where players heard about Adulting."""
from datetime import datetime, timedelta, timezone

import pytest

from app.game import builder_program as bp
from app.game import money_quiz


@pytest.fixture
def env(fake_supabase, user_id):
    fake_supabase.tables['player_game_clock'] = [{'user_id': user_id, 'week': 3}]
    return fake_supabase


def at(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


def test_builder_challenges_are_gone_and_nothing_is_paid(env, user_id):
    for gone in ('CHALLENGES', 'challenge_open', 'ROLES', 'MAX_ROLES', 'CONTRACT_NOTE', 'DEADLINE'):
        assert not hasattr(bp, gone)
    s = bp.state(user_id)
    assert s['profile'] is None and not s['role_ended']
    # older app versions: both the challenge card and the hiring card hidden, nothing missing
    assert s['challenges'] == [] and s['current'] is None
    assert s['contributions']['challenges_done'] == []      # the first version's Build with us page counts it
    assert s['open'] is False and s['roles'] == [] and s['max_roles'] == 0 and s['deadline']


def test_heard_from_then_about_you(client, env, auth_headers, user_id):
    res = client.post('/api/testers/program/', headers=auth_headers, json={'heard_from': 'tiktok'})
    assert res.status_code == 200
    assert res.get_json()['data']['profile']['heard_from'] == 'tiktok'
    res = client.post('/api/testers/program/', headers=auth_headers, json={'status': 'student', 'course': ' BCom Finance '})
    p = res.get_json()['data']['profile']
    assert p['status'] == 'student' and p['course'] == 'BCom Finance' and p['heard_from'] == 'tiktok'
    assert len(env.rows('tester_profiles')) == 1


@pytest.mark.parametrize('body', [
    {'heard_from': 'carrier pigeon'}, {'status': 'retired'}, {'course': 'x' * 121}, {},
])
def test_bad_answers_are_refused(client, env, auth_headers, body):
    assert client.post('/api/testers/program/', headers=auth_headers, json=body).status_code == 400


def test_paid_roles_are_refused_with_a_clear_message(client, env, auth_headers):
    res = client.post('/api/testers/program/', headers=auth_headers, json={'role': 'eng_intern', 'status': 'student'})
    assert res.status_code == 410 and 'volunteer' in res.get_json()['message']


def test_someone_who_picked_a_paid_role_sees_the_notice_once(client, env, auth_headers, user_id):
    # as the migration leaves them: old role kept only for the notice
    env.tables['tester_profiles'] = [{'user_id': user_id, 'role': 'eng_intern', 'status': 'student'}]
    d = client.get('/api/testers/program/', headers=auth_headers).get_json()['data']
    assert d['role_ended']
    d = client.post('/api/testers/program/', headers=auth_headers, json={'ack_role_change': True}).get_json()['data']
    assert not d['role_ended'] and d['profile']['status'] == 'student'


def test_an_older_app_is_told_challenges_have_ended(client, env, auth_headers, user_id):
    send = lambda **body: client.post('/api/testers/feedback/', headers=auth_headers, json=body)
    res = send(kind='challenge', challenge='bug_hunt', message='The loan screen crashes when…')
    assert res.status_code == 400 and 'ended' in res.get_json()['message']
    assert send(kind='idea', challenge=None, message='More cars please').status_code == 201
    assert len(env.rows('tester_feedback')) == 1


def test_second_quiz_opens_30_days_after_the_first():
    pre = lambda d: {'created_at': d.isoformat()}
    # the same rule for everyone, whatever the date: no early opening for a hiring deadline
    for taken in (at(2026, 12, 10), at(2027, 1, 5), at(2027, 1, 22)):
        assert money_quiz.post_due_at(pre(taken)) == taken + timedelta(days=30)
    assert not hasattr(money_quiz, 'POST_OPEN_FOR_ALL')
