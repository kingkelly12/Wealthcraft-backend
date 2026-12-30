"""Everything the app needs when it opens, in one call (app/routes/open_routes.py)."""
import gzip
import json
import threading
import time
import uuid
import zlib

import httpx
import pytest
from flask import jsonify

from app.routes import open_routes as O
from tests.conftest import make_token


def lines(res):
    return [json.loads(x) for x in res.get_data().splitlines()]


def opened(client, headers, *parts):
    res = client.post('/api/open/', json={'parts': list(parts)}, headers=headers)
    assert res.status_code == 200, res.get_data()
    return {x['part']: x for x in lines(res)}


@pytest.fixture
def stub(app, monkeypatch):
    """Put a function in place of a part's route."""
    def put(name, fn):
        with app.test_request_context(O.ROUTES[name]) as ctx:
            monkeypatch.setitem(app.view_functions, ctx.request.endpoint, fn)
    return put


@pytest.fixture
def database(monkeypatch):
    """The database the app reads directly: what it was asked, and what it answers."""
    class Db:
        asked, answer = [], (200, b'[]')
    db = Db()
    db.asked = []

    def handle(req):
        db.asked.append(req)
        return httpx.Response(db.answer[0], content=db.answer[1])
    monkeypatch.setattr(O, '_http', httpx.Client(transport=httpx.MockTransport(handle)))
    return db


def test_every_part_has_a_route_that_only_reads(app):
    for path in O.ROUTES.values():
        with app.test_request_context(path) as ctx:
            assert ctx.request.routing_exception is None and ctx.request.endpoint in app.view_functions, path


def test_it_needs_a_sign_in(client):
    assert client.post('/api/open/', json={'parts': ['week']}).status_code == 401
    old = {'Authorization': f'Bearer {make_token(expires_in=-10)}'}
    assert client.post('/api/open/', json={'parts': ['week']}, headers=old).status_code == 401


def test_each_part_says_what_its_own_route_says(app, client, auth_headers, fake_supabase):
    got = opened(client, auth_headers, *O.ROUTES)
    assert set(got) == set(O.ROUTES)
    for name, path in O.ROUTES.items():
        own = client.get(path, headers=auth_headers)
        assert got[name]['status'] == own.status_code, name
        assert got[name]['body'].keys() == own.get_json().keys(), name
    for name in ('missions', 'unread', 'mentors', 'interactions', 'mall', 'businesses', 'username'):
        assert got[name]['status'] == 200 and got[name]['body'] == client.get(O.ROUTES[name], headers=auth_headers).get_json(), name


def test_each_part_is_the_signed_in_players_own(client, stub):
    from app.utils.jwt_helper import require_auth
    for name in ('week', 'life', 'squad'):
        stub(name, require_auth(lambda uid, n=name: jsonify({'who': uid, 'n': n})))
    a, b = str(uuid.uuid4()), str(uuid.uuid4())
    for uid in (a, b, a):
        got = opened(client, {'Authorization': f'Bearer {make_token(uid)}'}, 'week', 'life', 'squad')
        assert {x['body']['who'] for x in got.values()} == {uid}


def test_one_failing_changes_nothing_for_the_others(client, auth_headers, stub):
    stub('week', lambda: 1 / 0)
    stub('life', lambda: (jsonify({'success': False, 'error': 'NOPE'}), 409))
    stub('squad', lambda: jsonify({'success': True, 'data': None}))
    got = opened(client, auth_headers, 'week', 'life', 'squad')
    assert got['week']['status'] == 500 and got['week']['body']['success'] is False
    assert got['life'] == {'part': 'life', 'status': 409, 'body': {'success': False, 'error': 'NOPE'}}
    assert got['squad'] == {'part': 'squad', 'status': 200, 'body': {'success': True, 'data': None}}


@pytest.mark.parametrize('parts', [None, 'week', {'week': 1}, [], [1, None, ['week']], ['nope', '/api/week/', 'open']])
def test_only_parts_it_knows(client, auth_headers, parts):
    res = client.post('/api/open/', json={'parts': parts}, headers=auth_headers)
    assert res.status_code == 200 and lines(res) == []


def test_a_part_asked_for_twice_is_answered_once(client, auth_headers, stub):
    stub('week', lambda: jsonify({'success': True}))
    res = client.post('/api/open/', json={'parts': ['week', 'week']}, headers=auth_headers)
    assert len(lines(res)) == 1


@pytest.mark.parametrize('zipped', [False, True])
def test_a_quick_part_arrives_before_a_slow_one_is_ready(client, auth_headers, stub, zipped):
    let_go = threading.Event()
    stub('squad', lambda: (let_go.wait(10), jsonify({'success': True, 'data': 'é' * 3}))[1])
    stub('week', lambda: jsonify({'success': True, 'data': 'now'}))
    headers = {**auth_headers, **({'Accept-Encoding': 'gzip'} if zipped else {})}
    res = client.post('/api/open/', json={'parts': ['squad', 'week']}, headers=headers, buffered=False)
    pieces, unpack = iter(res.iter_encoded()), zlib.decompressobj(31)
    read = unpack.decompress if zipped else bytes
    first = json.loads(read(next(pieces)))
    assert first['part'] == 'week' and not let_go.is_set()
    let_go.set()
    rest = b''.join(read(p) for p in pieces)
    assert json.loads(rest) == {'part': 'squad', 'status': 200, 'body': {'success': True, 'data': 'ééé'}}


def test_zipped_it_is_one_ordinary_gzip_file(client, auth_headers, stub):
    stub('week', lambda: jsonify({'success': True, 'data': 'x' * 5000}))
    res = client.post('/api/open/', json={'parts': ['week']}, headers={**auth_headers, 'Accept-Encoding': 'gzip'})
    assert res.headers['Content-Encoding'] == 'gzip' and len(res.get_data()) < 1000
    assert json.loads(gzip.decompress(res.get_data()))['body']['data'] == 'x' * 5000


def test_a_phone_that_goes_away_leaves_nothing_running(app, client, auth_headers, stub):
    started = []

    def slow(name):
        def run():
            started.append(name)
            time.sleep(0.05)
            return jsonify({'success': True})
        return run
    names = list(O.ROUTES)
    for n in names:
        stub(n, slow(n))
    res = client.post('/api/open/', json={'parts': names}, headers=auth_headers, buffered=False)
    next(iter(res.iter_encoded()))
    res.close()
    ran = len(started)
    assert ran < len(names)
    time.sleep(0.2)
    assert len(started) == ran


def test_the_apps_own_reads_are_asked_as_the_player(client, user_id, auth_headers, database):
    database.answer = (200, b'[{"other_user_id": "x"}]')
    got = opened(client, auth_headers, 'chats', 'following')
    for name in ('chats', 'following'):
        assert got[name] == {'part': name, 'status': 200, 'body': {'success': True, 'data': [{'other_user_id': 'x'}]}}
    for req in database.asked:      # never the server's own key: the database's rules must apply
        assert req.headers['Authorization'] == auth_headers['Authorization']
    by_path = {r.url.path: r for r in database.asked}
    assert by_path['/rest/v1/rpc/chat_threads'].method == 'POST'
    assert by_path['/rest/v1/user_follows'].url.params['follower_id'] == f'eq.{user_id}'


def test_delivered_only_touches_messages_to_you_that_were_just_sent(client, user_id, auth_headers, database):
    database.answer = (204, b'')
    assert opened(client, auth_headers, 'delivered')['delivered'] == {'part': 'delivered', 'status': 200, 'body': {'success': True, 'data': None}}
    req, = database.asked
    assert req.method == 'PATCH' and req.url.path == '/rest/v1/chat_messages' and json.loads(req.content) == {'status': 'delivered'}
    assert dict(req.url.params) == {'recipient_id': f'eq.{user_id}', 'status': 'eq.sent'}


def test_the_database_saying_no_is_a_failure(client, auth_headers, database):
    database.answer = (403, b'{"message": "secret detail"}')
    got = opened(client, auth_headers, 'chats')['chats']
    assert got['status'] == 500 and 'secret' not in json.dumps(got)


def test_delivered_still_goes_when_the_app_is_closed_at_once(client, auth_headers, stub, database):
    """The app lists it first (lib/opening.ts), and parts are started in the order they're listed."""
    for name in O.ROUTES:
        stub(name, lambda: (time.sleep(0.05), jsonify({'success': True}))[1])
    res = client.post('/api/open/', json={'parts': ['delivered', *O.ROUTES]}, headers=auth_headers, buffered=False)
    next(iter(res.iter_encoded()))
    res.close()
    assert [r.method for r in database.asked] == ['PATCH']
