"""Profiles (SQLAlchemy-backed): create, read, update and ownership rules."""
import uuid

from tests.conftest import make_token


def _create(client, headers, username='player_one'):
    return client.post('/api/profile/', json={'username': username}, headers=headers)


def test_create_profile_with_defaults(client, auth_headers, user_id):
    res = _create(client, auth_headers)
    assert res.status_code == 201
    body = res.get_json()
    assert body['user_id'] == user_id          # always the caller, never the payload
    assert body['username'] == 'player_one'
    assert body['credit_score'] == 650
    assert body['has_completed_onboarding'] is False


def test_create_ignores_user_id_in_payload(client, auth_headers, user_id):
    res = client.post('/api/profile/', json={'username': 'sneaky', 'user_id': str(uuid.uuid4())}, headers=auth_headers)
    assert res.status_code == 201
    assert res.get_json()['user_id'] == user_id


def test_create_duplicate_profile_fails(client, auth_headers):
    assert _create(client, auth_headers).status_code == 201
    assert _create(client, auth_headers, username='player_two').status_code == 400


def test_username_must_be_unique(client, auth_headers):
    assert _create(client, auth_headers, username='taken').status_code == 201
    other = {'Authorization': f'Bearer {make_token()}'}
    assert _create(client, other, username='taken').status_code == 400


def test_create_validates_username(client, auth_headers):
    assert _create(client, auth_headers, username='ab').status_code == 400


def test_get_profile_includes_balance(client, auth_headers, user_id, balance):
    _create(client, auth_headers)
    balance['amount'] = balance['amount'] + 1234
    res = client.get(f'/api/profile/{user_id}/', headers=auth_headers)
    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['username'] == 'player_one'
    assert data['account_balance'] == 1234


def test_get_missing_profile_is_404(client, auth_headers, balance):
    assert client.get(f'/api/profile/{uuid.uuid4()}/', headers=auth_headers).status_code == 404


def test_get_invalid_user_id_is_400(client, auth_headers):
    assert client.get('/api/profile/not-a-uuid/', headers=auth_headers).status_code == 400


def test_update_own_profile(client, auth_headers, user_id):
    _create(client, auth_headers)
    res = client.put(f'/api/profile/{user_id}/', json={'username': 'renamed', 'has_completed_onboarding': True}, headers=auth_headers)
    assert res.status_code == 200
    body = res.get_json()
    assert body['username'] == 'renamed'
    assert body['has_completed_onboarding'] is True


def test_update_ignores_game_stats(client, auth_headers, user_id):
    _create(client, auth_headers)
    res = client.put(f'/api/profile/{user_id}/', json={'net_worth': 9_999_999, 'credit_score': 850}, headers=auth_headers)
    assert res.status_code == 200
    body = res.get_json()
    assert body['net_worth'] == 0
    assert body['credit_score'] == 650


def test_cannot_update_someone_elses_profile(client, auth_headers):
    res = client.put(f'/api/profile/{uuid.uuid4()}/', json={'username': 'hijack'}, headers=auth_headers)
    assert res.status_code == 403


def test_update_rejects_invalid_username(client, auth_headers, user_id):
    _create(client, auth_headers)
    res = client.put(f'/api/profile/{user_id}/', json={'username': 'bad name!'}, headers=auth_headers)
    assert res.status_code == 400


STORE = 'https://example.supabase.co/storage/v1/object/public/avatars'


def test_update_accepts_own_uploaded_photo(client, auth_headers, user_id):
    _create(client, auth_headers)
    url = f'{STORE}/{user_id}/1732900000000.jpg'
    res = client.put(f'/api/profile/{user_id}/', json={'profile_picture_url': url}, headers=auth_headers)
    assert res.status_code == 200
    assert res.get_json()['profile_picture_url'] == url


def test_update_accepts_google_picture(client, auth_headers, user_id):
    _create(client, auth_headers)
    url = 'https://lh3.googleusercontent.com/a/ACg8ocK=s96-c'
    res = client.put(f'/api/profile/{user_id}/', json={'profile_picture_url': url}, headers=auth_headers)
    assert res.status_code == 200


def test_update_rejects_other_photo_links(client, auth_headers, user_id):
    """Other players' phones load this link, so it can't point anywhere we don't control."""
    _create(client, auth_headers)
    for url in (
        'https://tracker.example.com/me.png',
        'http://example.supabase.co/storage/v1/object/public/avatars/' + user_id + '/a.jpg',
        f'https://example.supabase.co.evil.com/storage/v1/object/public/avatars/{user_id}/a.jpg',
        f'https://evil.com/storage/v1/object/public/avatars/{user_id}/a.jpg',
        f'{STORE}/{uuid.uuid4()}/someone-elses.jpg',
        f'{STORE}/{user_id}/../other/a.jpg',
        f'{STORE}/{user_id}%2F..%2F..%2Fx.jpg',
        'https://googleusercontent.com.evil.com/a.png',
        'javascript:alert(1)',
        'file:///sdcard/a.jpg',
    ):
        res = client.put(f'/api/profile/{user_id}/', json={'profile_picture_url': url}, headers=auth_headers)
        assert res.status_code == 400, url


def test_screens_work_without_the_news_table(fake_supabase, monkeypatch):
    import app.utils.news as n
    calls = []
    real = fake_supabase.table

    def gone(name):
        if name == 'market_news':
            calls.append(1)
            raise Exception("{'code': 'PGRST205', 'message': \"Could not find the table 'public.market_news'\"}")
        return real(name)
    monkeypatch.setattr(fake_supabase, 'table', gone)
    monkeypatch.setattr(n, '_gone', False)
    assert n.news('profile').data == [] and n.news('jobs').data == []
    assert len(calls) == 1          # deleted: asked once, then left alone


def test_crash_reports_are_stored_trimmed_and_once(client, auth_headers, user_id, fake_supabase):
    rep = {'kind': 'fatal', 'message': 'TypeError: x is undefined', 'stack': 'at Foo\n' * 5000, 'screen': '/(tabs)/life',
           'app_version': '1.0.0', 'platform': 'android', 'device': 'vivo V2120'}
    assert client.post('/api/client-errors/', json={'reports': [rep, rep]}, headers=auth_headers).get_json()['data']['stored'] == 1
    row = fake_supabase.rows('client_errors')[0]
    assert row['user_id'] == user_id and len(row['stack']) == 8000 and row['screen'] == '/(tabs)/life'
    # Signed out works; junk is ignored.
    assert client.post('/api/client-errors/', json={'reports': [{'kind': 'unclean_exit', 'message': 'closed on /week'},
                                                                 {'kind': 'nope', 'message': 'x'}, 'junk']}).get_json()['data']['stored'] == 1
