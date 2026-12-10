"""Build with us (volunteers): joining, Builder Challenges, where players heard about Adulting, and contributions."""
from datetime import datetime, timedelta, timezone

import pytest

from app.game import builder_program as bp
from app.game import money_quiz


@pytest.fixture
def env(fake_supabase, user_id, monkeypatch):
    fake_supabase.tables['player_game_clock'] = [{'user_id': user_id, 'week': 3}]
    # A fixed day, so which challenges are open doesn't depend on when the tests run.
    monkeypatch.setattr(bp, '_now', lambda now=None: now or datetime(2026, 12, 15, 12, tzinfo=bp.NAIROBI))
    return fake_supabase


def at(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=bp.NAIROBI)


def test_challenges_are_well_formed_and_nothing_is_paid():
    assert len(bp.CHALLENGES) == 8 and len(bp.CHALLENGE_IDS) == 8
    assert all(len(c['id']) <= 40 for c in bp.CHALLENGES)
    for gone in ('ROLES', 'MAX_ROLES', 'CONTRACT_NOTE', 'DEADLINE'):
        assert not hasattr(bp, gone)


def test_one_challenge_opens_each_monday_and_stays_open():
    assert not bp.challenge_open('bug_hunt', at(2026, 12, 13))
    assert bp.challenge_open('bug_hunt', at(2026, 12, 14))
    assert bp.challenge_open('first_10', at(2027, 6, 1))        # no closing date
    assert not bp.challenge_open('nope', at(2027, 1, 10))


def test_state_shows_this_weeks_challenge(env, user_id):
    s = bp.state(user_id, now=at(2026, 12, 22))
    assert s['current'] == 'money_maths'
    opened = [c['id'] for c in s['challenges'] if c['open']]
    assert opened == ['first_10', 'bug_hunt', 'money_maths']
    assert s['profile'] is None and not s['role_ended']
    # older app versions: hiring card hidden, nothing to offer, nothing missing
    assert s['open'] is False and s['roles'] == [] and s['max_roles'] == 0 and s['deadline']


def test_after_the_last_challenge_it_stays_current(env, user_id):
    s = bp.state(user_id, now=at(2027, 3, 1))
    assert s['current'] == 'big_idea' and all(c['open'] for c in s['challenges'])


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


def test_challenge_entries_are_tagged_and_counted(client, env, auth_headers, user_id):
    ok = client.post('/api/testers/feedback/', headers=auth_headers,
                     json={'kind': 'challenge', 'challenge': 'bug_hunt', 'message': 'The loan screen crashes when…'})
    assert ok.status_code == 201
    assert env.rows('tester_feedback')[0]['challenge'] == 'bug_hunt'
    # not open yet, unknown, or missing
    for body in ({'kind': 'challenge', 'challenge': 'big_idea', 'message': 'too early'},
                 {'kind': 'challenge', 'challenge': 'nope', 'message': 'unknown'},
                 {'kind': 'challenge', 'message': 'which one?'}):
        assert client.post('/api/testers/feedback/', headers=auth_headers, json=body).status_code == 400
    client.post('/api/testers/feedback/', headers=auth_headers, json={'kind': 'idea', 'message': 'More cars please'})
    mine = bp.contributions(user_id)
    assert mine['feedback_sent'] == 2 and mine['challenges_done'] == ['bug_hunt']


def test_days_played_count_calendar_days_in_nairobi(env, user_id):
    env.tables['player_weeks'] = [
        {'user_id': user_id, 'week': 1, 'status': 'completed', 'completed_at': '2026-12-08T09:00:00+00:00'},
        {'user_id': user_id, 'week': 2, 'status': 'completed', 'completed_at': '2026-12-08T15:00:00+00:00'},
        {'user_id': user_id, 'week': 3, 'status': 'completed', 'completed_at': '2026-12-08T22:30:00+00:00'},  # 9 Dec in Nairobi
        {'user_id': user_id, 'week': 4, 'status': 'open', 'completed_at': None},
    ]
    mine = bp.contributions(user_id)
    assert mine['weeks_played'] == 3 and mine['days_played'] == 2


def test_second_quiz_opens_for_everyone_on_24_january():
    pre = lambda d: {'created_at': d.isoformat()}
    # took the first in early January: 24 January, not a month later
    assert money_quiz.post_due_at(pre(at(2027, 1, 5))) == money_quiz.POST_OPEN_FOR_ALL
    # took it in December: a month later is sooner
    assert money_quiz.post_due_at(pre(at(2026, 12, 10))) == at(2026, 12, 10) + timedelta(days=30)
    # took it on 22 January: still a week to learn first
    assert money_quiz.post_due_at(pre(at(2027, 1, 22))) == at(2027, 1, 29)
