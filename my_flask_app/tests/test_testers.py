"""Founding Testers: the money quiz (before and after) and the Feedback button."""
from datetime import datetime, timedelta, timezone

import pytest

from app.game import money_quiz
from app.game.money_quiz import QUESTIONS

ALL_RIGHT = {q['id']: q['answer'] for q in QUESTIONS}
ALL_DONT_KNOW = {q['id']: len(q['options']) - 1 for q in QUESTIONS}


@pytest.fixture
def quiz_env(fake_supabase, balance, user_id):
    fake_supabase.tables['player_game_clock'] = [{'user_id': user_id, 'week': 5}]
    return fake_supabase


def _ago(days):
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


def test_questions_are_well_formed():
    assert len(QUESTIONS) == 7 and len({q['id'] for q in QUESTIONS}) == 7
    for q in QUESTIONS:
        assert 0 <= q['answer'] < len(q['options']) - 1          # never "I don't know"
        assert q['options'][-1] == money_quiz.DONT_KNOW and q['why']


def test_first_quiz_is_due_and_answers_stay_hidden(client, quiz_env, auth_headers):
    data = client.get('/api/testers/quiz/', headers=auth_headers).get_json()['data']
    assert data['due'] == 'pre' and len(data['questions']) == 7
    assert all('answer' not in q and 'why' not in q for q in data['questions'])


def test_opening_the_app_gets_one_invitation_from_jordan(client, quiz_env, auth_headers, user_id):
    client.get('/api/testers/quiz/', headers=auth_headers)
    client.get('/api/testers/quiz/', headers=auth_headers)
    texts = [m for m in quiz_env.rows('cast_messages') if m['body'] == money_quiz.INVITE['pre']]
    assert len(texts) == 1
    assert texts[0]['replies'][0]['action'] == 'open:/quiz'


def test_first_quiz_scores_rewards_and_hides_the_answers(client, quiz_env, auth_headers, balance):
    res = client.post('/api/testers/quiz/', headers=auth_headers,
                      json={'phase': 'pre', 'answers': ALL_DONT_KNOW, 'confidence': 2})
    assert res.status_code == 201
    data = res.get_json()['data']
    assert data['score'] == 0 and data['out_of'] == 7 and data['reward'] == 500
    assert 'result' not in data and data['post_opens_at']
    assert balance['amount'] == 500
    [row] = quiz_env.rows('money_quiz_attempts')
    assert row['game_week'] == 5 and row['confidence'] == 2


def test_the_quiz_counts_once(client, quiz_env, auth_headers):
    body = {'phase': 'pre', 'answers': ALL_RIGHT, 'confidence': 3}
    assert client.post('/api/testers/quiz/', headers=auth_headers, json=body).status_code == 201
    assert client.post('/api/testers/quiz/', headers=auth_headers, json=body).status_code == 409


def test_second_quiz_waits_a_month(client, quiz_env, auth_headers):
    client.post('/api/testers/quiz/', headers=auth_headers, json={'phase': 'pre', 'answers': ALL_DONT_KNOW, 'confidence': 2})
    assert client.get('/api/testers/quiz/', headers=auth_headers).get_json()['data']['due'] is None
    res = client.post('/api/testers/quiz/', headers=auth_headers, json={'phase': 'post', 'answers': ALL_RIGHT, 'confidence': 4})
    assert res.status_code == 409 and res.get_json()['error'] == 'NOT_YET'


def test_second_quiz_opens_after_70_game_weeks(client, quiz_env, auth_headers, user_id):
    client.post('/api/testers/quiz/', headers=auth_headers, json={'phase': 'pre', 'answers': ALL_DONT_KNOW, 'confidence': 2})
    quiz_env.tables['player_game_clock'][0]['week'] = 75
    assert client.get('/api/testers/quiz/', headers=auth_headers).get_json()['data']['due'] == 'post'


def test_second_quiz_shows_before_and_after_with_every_answer(client, quiz_env, auth_headers, balance):
    client.post('/api/testers/quiz/', headers=auth_headers, json={'phase': 'pre', 'answers': ALL_DONT_KNOW, 'confidence': 2})
    quiz_env.tables['money_quiz_attempts'][0]['created_at'] = _ago(31)
    res = client.post('/api/testers/quiz/', headers=auth_headers, json={'phase': 'post', 'answers': ALL_RIGHT, 'confidence': 4})
    data = res.get_json()['data']
    assert data['result']['before']['score'] == 0 and data['result']['after']['score'] == 7
    assert len(data['result']['review']) == 7 and all(r['correct'] and r['why'] for r in data['result']['review'])
    assert balance['amount'] == 1500
    assert client.get('/api/testers/quiz/', headers=auth_headers).get_json()['data']['result']['after']['confidence'] == 4


@pytest.mark.parametrize('body', [
    {'phase': 'pre', 'answers': {}, 'confidence': 3},
    {'phase': 'pre', 'answers': {**ALL_RIGHT, 'compound': 9}, 'confidence': 3},
    {'phase': 'pre', 'answers': {**ALL_RIGHT, 'compound': True}, 'confidence': 3},
    {'phase': 'pre', 'answers': ALL_RIGHT, 'confidence': 6},
    {'phase': 'mid', 'answers': ALL_RIGHT, 'confidence': 3},
])
def test_bad_quiz_answers_are_refused(client, quiz_env, auth_headers, body):
    assert client.post('/api/testers/quiz/', headers=auth_headers, json=body).status_code == 400
    assert not quiz_env.rows('money_quiz_attempts')


def test_daily_job_invites_away_players_once(quiz_env, monkeypatch):
    monkeypatch.setattr('jobs.tester_quiz.claim_daily_run', lambda name: '2027-01-01')
    from jobs.tester_quiz import run_tester_quiz
    quiz_env.tables['profiles'] = [{'user_id': 'old', 'created_at': _ago(3)}, {'user_id': 'new', 'created_at': _ago(0)},
                                   {'user_id': 'due', 'created_at': _ago(40)}]
    quiz_env.tables['money_quiz_attempts'] = [{'user_id': 'due', 'phase': 'pre', 'created_at': _ago(31), 'game_week': 3}]
    assert run_tester_quiz() == {'pre': 1, 'post': 1}
    assert run_tester_quiz() == {'pre': 0, 'post': 0}
    sent = {(m['user_id'], m['body']) for m in quiz_env.rows('cast_messages')}
    assert ('old', money_quiz.INVITE['pre']) in sent and ('due', money_quiz.INVITE['post']) in sent
    assert all(m.get('push_due_at') for m in quiz_env.rows('cast_messages'))


GOOD = {'kind': 'confusing', 'message': "I didn't get why my credit score dropped", 'screen': '/loans',
        'app_version': '1.0.0', 'platform': 'android 14', 'device': 'vivo V29'}


def test_feedback_is_saved(client, fake_supabase, auth_headers, user_id):
    res = client.post('/api/testers/feedback/', headers=auth_headers, json={**GOOD, 'screenshot': f'{user_id}/1700000000.jpg'})
    assert res.status_code == 201
    [row] = fake_supabase.rows('tester_feedback')
    assert row['user_id'] == user_id and row['screen'] == '/loans' and row['screenshot'] == f'{user_id}/1700000000.jpg'


@pytest.mark.parametrize('bad', [{'kind': 'rant'}, {'message': 'hi'}, {'screenshot': 'someone-else/1.jpg'},
                                 {'screenshot': '../../avatars/x.jpg'}])
def test_bad_feedback_is_refused(client, fake_supabase, auth_headers, bad):
    assert client.post('/api/testers/feedback/', headers=auth_headers, json={**GOOD, **bad}).status_code == 400
    assert not fake_supabase.rows('tester_feedback')


def test_feedback_needs_sign_in(client, fake_supabase):
    assert client.post('/api/testers/feedback/', json=GOOD).status_code == 401


def test_the_daily_job_knows_about_every_player_already_asked(fake_supabase, monkeypatch):
    from jobs import tester_quiz as job
    asked = []
    monkeypatch.setattr(job, 'claim_daily_run', lambda name: 'today')
    monkeypatch.setattr(job.money_quiz, 'invite', lambda uid, phase, push: asked.append(uid) or 1)
    for i in range(1205):
        fake_supabase.rows('profiles').append({'user_id': f'p{i:05}', 'created_at': '2026-01-01T00:00:00+00:00'})
        if i < 1203:
            fake_supabase.rows('money_quiz_invites').append({'user_id': f'p{i:05}', 'phase': 'pre'})
    assert job.run_tester_quiz()['pre'] == 2 and asked == ['p01203', 'p01204']
