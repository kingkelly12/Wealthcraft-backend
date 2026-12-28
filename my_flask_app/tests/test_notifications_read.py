"""The unread badge: reading clears exactly what it counts."""


def test_read_all_clears_the_badge(client, auth_headers, user_id, fake_supabase):
    fake_supabase.rows('profiles').append({'id': 'profile-1', 'user_id': user_id, 'username': 'me'})
    fake_supabase.rows('notifications').extend([
        {'id': 'n1', 'user_id': user_id, 'read': False}, {'id': 'n2', 'user_id': 'profile-1', 'read': False},
        {'id': 'n3', 'user_id': 'someone-else', 'read': False},
    ])
    unread = lambda: client.get('/api/notifications/unread/', headers=auth_headers).get_json()['data']
    assert unread() == 2
    assert client.put('/api/notifications/read-all/', headers=auth_headers).status_code == 200
    assert unread() == 0
    assert next(n for n in fake_supabase.rows('notifications') if n['id'] == 'n3')['read'] is False


def test_the_list_says_who_each_notification_is_about(client, auth_headers, user_id, fake_supabase):
    other = '00000000-0000-0000-0000-00000000000a'
    fake_supabase.rows('profiles').extend([
        {'id': 'p1', 'user_id': user_id, 'username': 'me'},
        {'id': 'p2', 'user_id': other, 'username': 'amina', 'profile_picture_url': 'https://x/a.png'},
    ])
    fake_supabase.rows('notifications').extend([
        {'id': 'n1', 'user_id': user_id, 'type': 'follow', 'related_user_id': other, 'read': False, 'created_at': '2026-11-02'},
        {'id': 'n2', 'user_id': user_id, 'type': 'mission', 'read': False, 'created_at': '2026-11-01'},
    ])
    rows = {n['id']: n for n in client.get('/api/notifications/', headers=auth_headers).get_json()['data']}
    assert rows['n1']['actor']['username'] == 'amina' and rows['n1']['actor']['profile_picture_url'] == 'https://x/a.png'
    assert 'actor' not in rows['n2']



def test_a_founding_opens_that_company_and_your_own_news_doesnt(client, auth_headers, user_id, fake_supabase):
    from app.services.push_notification_service import ExpoPushService
    ada = '00000000-0000-0000-0000-00000000000b'
    fake_supabase.rows('startups').extend([
        {'id': 'first', 'founder_id': ada, 'created_at': '2026-11-01T10:00:00+00:00'},
        {'id': 'second', 'founder_id': ada, 'created_at': '2026-12-01T10:00:00+00:00'}])
    note = {'user_id': user_id, 'type': 'discover_startup', 'title': ExpoPushService.FOUNDED_TITLE, 'related_user_id': ada, 'read': False}
    fake_supabase.rows('notifications').extend([
        {**note, 'id': 'new', 'asset_id': 'second', 'created_at': '2026-12-01T10:00:01+00:00'},
        {**note, 'id': 'old', 'created_at': '2026-11-01T09:59:59+00:00'},              # saved without the company's id
        {**note, 'id': 'older', 'created_at': '2026-10-01T10:00:00+00:00'},            # that company is gone
        {**note, 'id': 'mine', 'title': '💸 ada put $500 into Loop', 'asset_id': 'raise-1', 'created_at': '2026-12-02T10:00:00+00:00'}])
    rows = {n['id']: n for n in client.get('/api/notifications/', headers=auth_headers).get_json()['data']}
    assert (rows['new']['startup_id'], rows['old']['startup_id'], rows['older']['startup_id']) == ('second', 'first', None)
    assert 'startup_id' not in rows['mine']
