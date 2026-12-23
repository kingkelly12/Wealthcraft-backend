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


# -- picking a username after signing up ----------------------------------------------------------

def _ask(fake, user_id, reason='new'):
    fake.rows('username_prompts').append({'user_id': user_id, 'reason': reason, 'answered_at': None})
    fake.rpc_handlers['suggest_usernames'] = lambda _fake, p_count: ['BoldOtter123', 'CalmLynx456']


def test_nobody_is_asked_without_a_prompt(client, auth_headers, fake_supabase):
    _create(client, auth_headers)
    assert client.get('/api/profile/username/', headers=auth_headers).get_json()['data'] == {'reason': None}


def test_new_player_is_asked_once(client, auth_headers, user_id, fake_supabase):
    _create(client, auth_headers, username='LuckyMango482')
    _ask(fake_supabase, user_id)
    data = client.get('/api/profile/username/', headers=auth_headers).get_json()['data']
    assert data == {'reason': 'new', 'username': 'LuckyMango482', 'ideas': ['BoldOtter123', 'CalmLynx456']}
    # Keeping the suggested name counts as picking it.
    assert client.put(f'/api/profile/{user_id}/', json={'username': 'LuckyMango482'}, headers=auth_headers).status_code == 200
    assert client.get('/api/profile/username/', headers=auth_headers).get_json()['data'] == {'reason': None}


def test_a_photo_change_does_not_answer_the_prompt(client, auth_headers, user_id, fake_supabase):
    _create(client, auth_headers)
    _ask(fake_supabase, user_id, 'email')
    client.put(f'/api/profile/{user_id}/', json={'has_completed_onboarding': True}, headers=auth_headers)
    assert client.get('/api/profile/username/', headers=auth_headers).get_json()['data']['reason'] == 'email'


def test_a_taken_name_leaves_the_prompt_open(client, auth_headers, user_id, fake_supabase):
    _create(client, {'Authorization': f'Bearer {make_token()}'}, username='taken')
    _create(client, auth_headers, username='mine')
    _ask(fake_supabase, user_id)
    assert client.put(f'/api/profile/{user_id}/', json={'username': 'taken'}, headers=auth_headers).status_code == 400
    assert client.get('/api/profile/username/', headers=auth_headers).get_json()['data']['reason'] == 'new'


def test_no_ideas_still_asks(client, auth_headers, user_id, fake_supabase):
    _create(client, auth_headers)
    fake_supabase.rows('username_prompts').append({'user_id': user_id, 'reason': 'new', 'answered_at': None})
    assert client.get('/api/profile/username/', headers=auth_headers).get_json()['data']['ideas'] == []


def test_username_check(client, auth_headers, fake_supabase):
    _create(client, {'Authorization': f'Bearer {make_token()}'}, username='taken')
    _create(client, auth_headers, username='mine')
    free = lambda n: client.get('/api/profile/username/check/', query_string={'name': n}, headers=auth_headers)
    assert free('taken').get_json()['data']['free'] is False
    assert free('mine').get_json()['data']['free'] is True
    assert free('brand_new').get_json()['data']['free'] is True
    assert free('no spaces').status_code == 400
    assert client.get('/api/profile/username/check/?name=abc').status_code == 401
