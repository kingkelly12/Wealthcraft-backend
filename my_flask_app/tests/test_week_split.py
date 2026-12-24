"""Ending a week in two halves: the receipt at once, then the texts, squad, dreams and next week, exactly once."""
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

from app.game import business, cast, dreams, showroom, squads, startup, staybnb, week_service
from tests.test_week import _free_side, _choose, _get, player  # noqa: F401 (player is a fixture)


@pytest.fixture
def ran(monkeypatch):
    """Counts every after-week task."""
    n = {}

    def count(name, result):
        def fn(*a, **k):
            n[name] = n.get(name, 0) + 1
            return result
        return fn
    monkeypatch.setattr(cast, 'react_to_week', count('texts', 2))
    monkeypatch.setattr(squads, 'record_week', count('squad', {'name': 'Us', 'just_hit': True}))
    monkeypatch.setattr(showroom, 'after_week', count('wishlist', []))
    monkeypatch.setattr(dreams, 'track', count('dreams', [{'key': 'home', 'emoji': '🏡', 'title': 'Home', 'age': 20}]))
    monkeypatch.setattr(staybnb, 'after_week', count('staybnb', None))
    monkeypatch.setattr(business, 'after_week', count('business', 0))
    monkeypatch.setattr(startup, 'after_week', count('startup', 0))
    return n


ONCE = {k: 1 for k in ('texts', 'squad', 'wishlist', 'dreams', 'staybnb', 'business', 'startup')}


def _play(client, headers):
    for card in _get(client, headers)['deck']['cards']:
        assert _choose(client, headers, card['id'], _free_side(card)).status_code == 200


def _end(client, headers, body=None):
    res = client.post('/api/week/complete/', json=body if body is not None else {'split': True}, headers=headers)
    assert res.status_code == 200, res.get_json()
    return res.get_json()['data']


def _after(client, headers, week=1):
    return client.post('/api/week/after/', json={'week': week}, headers=headers)


def _row(db, week=1):
    return next(w for w in db.rows('player_weeks') if w['week'] == week)


def test_the_receipt_comes_first_and_is_already_saved(client, auth_headers, player, fake_supabase, ran):
    _play(client, auth_headers)
    data = _end(client, auth_headers)
    assert 'next' not in data and data['receipt']['week'] == 1 and len(data['receipt']['cards']) == 4
    assert ran == {}                                                    # nothing else has run yet
    row = _row(fake_supabase)
    assert row['status'] == 'completed' and row['receipt']['totals'] == data['receipt']['totals']
    assert len(fake_supabase.rows('player_weeks')) == 1                 # next week isn't dealt yet

    done = _after(client, auth_headers).get_json()['data']
    assert ran == ONCE
    assert done['next']['week'] == 2 and done['next']['deck']['total'] == 4
    assert done['receipt']['squad']['just_hit'] and done['receipt']['dreams_reached'][0]['key'] == 'home'
    assert done['receipt']['totals'] == data['receipt']['totals'] and 'after' not in done['receipt']
    assert _row(fake_supabase)['receipt'] == done['receipt'] == done['next']['last_receipt']


def test_asking_twice_gives_the_same_answer_and_does_the_work_once(client, auth_headers, player, ran):
    _play(client, auth_headers)
    _end(client, auth_headers)
    first, second = (_after(client, auth_headers).get_json()['data'] for _ in range(2))
    assert ran == ONCE and first['receipt'] == second['receipt']
    assert first['next']['deck'] == second['next']['deck']


def test_two_requests_at_once_do_the_work_once(client, auth_headers, player, user_id, app, ran, monkeypatch):
    _play(client, auth_headers)
    _end(client, auth_headers)
    quick = cast.react_to_week
    monkeypatch.setattr(cast, 'react_to_week', lambda *a, **k: time.sleep(0.3) or quick(*a, **k))
    out = []

    def go():
        with app.app_context():
            out.append(week_service.after_week(user_id, 1))
    threads = [threading.Thread(target=go) for _ in range(3)]
    [t.start() for t in threads]
    [t.join(timeout=20) for t in threads]
    assert len(out) == 3 and ran == ONCE
    assert all(o['receipt']['texts'] == 2 and o['next']['week'] == 2 for o in out)   # the others waited for it


def test_older_apps_still_get_everything_in_one_answer(client, auth_headers, player, ran):
    _play(client, auth_headers)
    data = _end(client, auth_headers, body={})
    assert ran == ONCE and data['next']['week'] == 2 and data['receipt']['texts'] == 2
    assert 'after' not in data['receipt']
    _after(client, auth_headers)
    assert ran == ONCE


def test_an_app_that_closed_is_caught_up_when_the_week_is_opened(client, auth_headers, player, fake_supabase, ran):
    _play(client, auth_headers)
    _end(client, auth_headers)
    assert _get(client, auth_headers)['week'] == 2 and ran == {}        # moments later: the app is still about to ask
    row = _row(fake_supabase)
    row['receipt'] = {**row['receipt'], 'completed_at': (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()}
    assert _get(client, auth_headers)['last_receipt']['texts'] == 2 and ran == ONCE
    _get(client, auth_headers)
    assert ran == ONCE


def test_ending_the_next_week_catches_up_the_last_one_first(client, auth_headers, player, fake_supabase, ran):
    _play(client, auth_headers)
    _end(client, auth_headers)
    _play(client, auth_headers)
    assert ran == {}
    _end(client, auth_headers)
    assert ran == ONCE and 'after' not in _row(fake_supabase, 1)['receipt']
    assert _row(fake_supabase, 2)['receipt']['after'] == {'state': 'waiting'}


def test_work_that_died_halfway_is_not_done_again(client, auth_headers, player, fake_supabase, ran):
    _play(client, auth_headers)
    _end(client, auth_headers)
    row = _row(fake_supabase)
    since = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    row['receipt'] = {**row['receipt'], 'after': {'state': 'running', 'since': since}}
    data = _after(client, auth_headers).get_json()['data']              # doesn't hang, and the game goes on
    assert ran == {} and data['next']['week'] == 2


def test_if_next_week_cannot_be_dealt_the_rest_is_kept_and_asking_again_works(client, auth_headers, player, fake_supabase, ran, monkeypatch):
    _play(client, auth_headers)
    _end(client, auth_headers)
    real = week_service.build_deck
    monkeypatch.setattr(week_service, 'build_deck', lambda *a: (_ for _ in ()).throw(RuntimeError('timeout')))
    assert _after(client, auth_headers).status_code == 500
    assert _row(fake_supabase)['receipt']['texts'] == 2
    monkeypatch.setattr(week_service, 'build_deck', real)
    assert _after(client, auth_headers).get_json()['data']['next']['week'] == 2 and ran == ONCE


def test_bookings_and_finished_courses_are_on_the_first_receipt(client, auth_headers, player, ran, monkeypatch):
    from app.game import courses
    monkeypatch.setattr(staybnb, 'settle_week', lambda uid, week: {'label': 'Staybnb', 'detail': '', 'amount': 0.0, 'sanity': 0})
    monkeypatch.setattr(staybnb, 'after_week', lambda uid, week: ran.update(staybnb=ran.get('staybnb', 0) + 1) or {'bookings': 2})
    monkeypatch.setattr(courses, 'after_week', lambda uid: [{'title': 'Baking'}])
    monkeypatch.setattr(week_service, '_course_finished', lambda *a: None)
    _play(client, auth_headers)
    r = _end(client, auth_headers)['receipt']
    assert r['staybnb']['bookings'] == 2 and r['courses_finished'] == [{'title': 'Baking'}]
    _after(client, auth_headers)
    assert ran == ONCE                                                  # the bookings weren't made again


def test_after_needs_a_finished_week(client, auth_headers, player, ran):
    _get(client, auth_headers)
    assert _after(client, auth_headers).status_code == 409
    for bad in (None, 'x', 0, True, 1.5):
        assert _after(client, auth_headers, bad).status_code == 400
    assert ran == {}


def test_missions_move_on_after_a_payday_receipt_and_only_then(client, auth_headers, player, fake_supabase, ran, monkeypatch):
    from jobs import monthly_loan_deductions as job
    moved = []
    monkeypatch.setattr(job, 'advance_missions_for', lambda uid: moved.append(uid) or [{'mission_id': 'm', 'name': 'M', 'completed': True}])
    for week in range(1, 5):
        _play(client, auth_headers)
        first = _end(client, auth_headers)['receipt']
        assert moved == []
        full = _after(client, auth_headers, week).get_json()['data']['receipt']
    assert first['month_summary']['missions_finished'] == [] and len(moved) == 1
    assert full['month_summary']['missions_finished'][0]['name'] == 'M'
    assert full['month_summary']['lines'] == first['month_summary']['lines']
