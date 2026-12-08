"""Build with us: roles, Builder Challenges, where players heard about Adulting, and contributions."""
from datetime import datetime, timedelta, timezone

import pytest

from app.game import builder_program as bp
from app.game import money_quiz


@pytest.fixture
def env(fake_supabase, user_id, monkeypatch):
    fake_supabase.tables['player_game_clock'] = [{'user_id': user_id, 'week': 3}]
    # A fixed day inside the program, so these tests don't start failing after 31 January 2027.
    monkeypatch.setattr(bp, '_now', lambda now=None: now or datetime(2026, 12, 15, 12, tzinfo=bp.NAIROBI))
    return fake_supabase


def at(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=bp.NAIROBI)


def test_roles_and_challenges_are_well_formed():
    assert len(bp.ROLES) == 6 and all(r['pay'] > 0 for r in bp.ROLES)
    assert len(bp.CHALLENGES) == 8 and len(bp.CHALLENGE_IDS) == 8
    # the last challenge opens before the deadline
    assert bp.opens_at(len(bp.CHALLENGES) - 1) < bp.DEADLINE
    assert all(len(c['id']) <= 40 for c in bp.CHALLENGES)


def test_one_challenge_opens_each_monday_and_all_close_at_the_deadline():
    assert not bp.challenge_open('bug_hunt', at(2026, 12, 13))
    assert bp.challenge_open('bug_hunt', at(2026, 12, 14))
    assert bp.challenge_open('first_10', at(2027, 1, 31, 23))
    assert not bp.challenge_open('first_10', at(2027, 2, 1, 0))
    assert not bp.challenge_open('nope', at(2027, 1, 10))


def test_state_shows_this_weeks_challenge(env, user_id):
    s = bp.state(user_id, now=at(2026, 12, 22))
    assert s['open'] and s['current'] == 'money_maths'
    opened = [c['id'] for c in s['challenges'] if c['open']]
    assert opened == ['first_10', 'bug_hunt', 'money_maths']
    assert s['profile'] is None and s['contract_note'] and s['max_roles'] == 100


def test_after_the_deadline_nothing_is_current(env, user_id):
    s = bp.state(user_id, now=at(2027, 2, 2))
    assert not s['open'] and s['current'] is None and not any(c['open'] for c in s['challenges'])


def test_heard_from_then_application(client, env, auth_headers, user_id):
    res = client.post('/api/testers/program/', headers=auth_headers, json={'heard_from': 'tiktok'})
    assert res.status_code == 200
    assert res.get_json()['data']['profile']['heard_from'] == 'tiktok'
    res = client.post('/api/testers/program/', headers=auth_headers,
                      json={'role': 'eng_intern', 'status': 'student', 'course': ' BSc Computer Science '})
    p = res.get_json()['data']['profile']
    assert p['role'] == 'eng_intern' and p['status'] == 'student' and p['course'] == 'BSc Computer Science'
    assert p['heard_from'] == 'tiktok'                     # kept
    assert len(env.rows('tester_profiles')) == 1


@pytest.mark.parametrize('body', [
    {'heard_from': 'carrier pigeon'}, {'role': 'ceo'}, {'status': 'retired'}, {'course': 'x' * 121}, {},
])
def test_bad_answers_are_refused(client, env, auth_headers, body):
    assert client.post('/api/testers/program/', headers=auth_headers, json=body).status_code == 400


def test_a_player_can_withdraw(client, env, auth_headers):
    client.post('/api/testers/program/', headers=auth_headers, json={'role': 'finance', 'status': 'graduate'})
    res = client.post('/api/testers/program/', headers=auth_headers, json={'role': None})
    assert res.get_json()['data']['profile']['role'] is None


def test_challenge_entries_are_tagged_and_counted(client, env, auth_headers, user_id):
    ok = client.post('/api/testers/feedback/', headers=auth_headers,
                     json={'kind': 'challenge', 'challenge': 'bug_hunt', 'message': 'The loan screen crashes when…'})
    assert ok.status_code == 201
    assert env.rows('tester_feedback')[0]['challenge'] == 'bug_hunt'
    # not open yet, unknown, or missing
    for body in ({'kind': 'challenge', 'challenge': 'your_pitch', 'message': 'too early'},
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


def test_applications_close_after_the_deadline(client, env, auth_headers, monkeypatch):
    monkeypatch.setattr(bp, 'is_open', lambda now=None: False)
    res = client.post('/api/testers/program/', headers=auth_headers, json={'role': 'eng_intern'})
    assert res.status_code == 409
    # where you heard about us is still saved
    assert client.post('/api/testers/program/', headers=auth_headers, json={'heard_from': 'friend'}).status_code == 200


def test_second_quiz_opens_for_everyone_on_24_january():
    pre = lambda d: {'created_at': d.isoformat()}
    # took the first in early January: 24 January, not a month later
    assert money_quiz.post_due_at(pre(at(2027, 1, 5))) == money_quiz.POST_OPEN_FOR_ALL
    # took it in December: a month later is sooner
    assert money_quiz.post_due_at(pre(at(2026, 12, 10))) == at(2026, 12, 10) + timedelta(days=30)
    # took it on 22 January: still a week to learn first
    assert money_quiz.post_due_at(pre(at(2027, 1, 22))) == at(2027, 1, 29)
