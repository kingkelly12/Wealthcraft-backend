"""Push notifications: batching, ticket/receipt handling, token ownership."""
from datetime import datetime, timedelta, timezone

import pytest

from app.services.push_notification_service import ExpoPushService
from tests.conftest import make_token


class _Resp:
    def __init__(self, payload, status=200):
        self._payload, self.status_code, self.content = payload, status, b'x'

    def json(self):
        return self._payload


@pytest.fixture
def expo(monkeypatch):
    """Capture Expo HTTP calls. `expo.tickets` decides the ticket for each token."""
    class Expo:
        sends, receipt_requests = [], []
        tickets = {}      # token -> ticket dict (default: ok)
        receipts = {}     # ticket_id -> receipt dict
        fail_http = False

    def post(url, json=None, headers=None, timeout=None):
        if Expo.fail_http:
            raise ConnectionError('network down')
        if url == ExpoPushService.EXPO_RECEIPTS_URL:
            Expo.receipt_requests.append(json['ids'])
            return _Resp({'data': {i: Expo.receipts[i] for i in json['ids'] if i in Expo.receipts}})
        Expo.sends.append(json)
        return _Resp({'data': [Expo.tickets.get(m['to'], {'status': 'ok', 'id': 'tk-' + m['to']}) for m in json]})

    monkeypatch.setattr('app.services.push_notification_service.requests.post', post)
    Expo.sends, Expo.receipt_requests, Expo.tickets, Expo.receipts = [], [], {}, {}
    return Expo


def _player(fake, uid, token=None):
    fake.rows('profiles').append({'user_id': uid, 'username': f'p{uid}', 'expo_push_token': token})


def _token(fake, uid):
    return next(p for p in fake.rows('profiles') if p['user_id'] == uid)['expo_push_token']


def test_validate_accepts_both_expo_formats():
    assert ExpoPushService.validate_push_token('ExponentPushToken[abc]')
    assert ExpoPushService.validate_push_token('ExpoPushToken[abc]')
    for bad in (None, '', 'abc', 'ExponentPushToken[abc', 'fcm:xyz', 'ExpoPushToken[' + 'x' * 300 + ']'):
        assert not ExpoPushService.validate_push_token(bad)


def test_batches_of_100_one_token_query(fake_supabase, expo):
    for i in range(250):
        _player(fake_supabase, f'u{i}', f'ExponentPushToken[{i}]')
    _player(fake_supabase, 'no-token')
    result = ExpoPushService.send_notifications_to_users(
        fake_supabase, [{'user_id': f'u{i}', 'title': 't', 'body': 'b'} for i in range(250)]
        + [{'user_id': 'no-token', 'title': 't', 'body': 'b'}], notification_type='week_ready')
    assert result == {'success': 250, 'failed': 0, 'skipped': 1}
    assert [len(batch) for batch in expo.sends] == [100, 100, 50]
    assert len([c for c in fake_supabase.calls if c[:2] == ('select', 'profiles')]) == 2  # 200 ids per query
    assert len(fake_supabase.rows('push_tickets')) == 250


def test_no_http_call_when_nobody_has_a_token(fake_supabase, expo):
    _player(fake_supabase, 'u1')
    assert ExpoPushService.send_notification_to_user(fake_supabase, 'u1', 't', 'b') is False
    assert expo.sends == []


def test_caller_type_wins_over_generic_type(fake_supabase, expo):
    _player(fake_supabase, 'u1', 'ExponentPushToken[1]')
    ExpoPushService.send_notification_to_user(fake_supabase, 'u1', 't', 'b', notification_type='mentor_message',
                                              data={'type': 'mentor', 'mentorId': 'm1'})
    ExpoPushService.send_notification_to_user(fake_supabase, 'u1', 't', 'b', notification_type='follow')
    assert expo.sends[0][0]['data']['type'] == 'mentor'
    assert expo.sends[1][0]['data']['type'] == 'follow'


def test_only_device_not_registered_clears_the_token(fake_supabase, expo):
    _player(fake_supabase, 'gone', 'ExponentPushToken[gone]')
    _player(fake_supabase, 'cfg', 'ExponentPushToken[cfg]')
    expo.tickets = {
        'ExponentPushToken[gone]': {'status': 'error', 'message': 'not registered', 'details': {'error': 'DeviceNotRegistered'}},
        'ExponentPushToken[cfg]': {'status': 'error', 'message': 'bad FCM key', 'details': {'error': 'InvalidCredentials'}},
    }
    result = ExpoPushService.send_notifications_to_users(
        fake_supabase, [{'user_id': 'gone', 'title': 't', 'body': 'b'}, {'user_id': 'cfg', 'title': 't', 'body': 'b'}])
    assert result['failed'] == 2
    assert _token(fake_supabase, 'gone') is None
    assert _token(fake_supabase, 'cfg') == 'ExponentPushToken[cfg]'  # project problem, not the device's


def test_network_failure_fails_softly(fake_supabase, expo):
    _player(fake_supabase, 'u1', 'ExponentPushToken[1]')
    expo.fail_http = True
    assert ExpoPushService.send_notification_to_user(fake_supabase, 'u1', 't', 'b') is False
    assert _token(fake_supabase, 'u1') == 'ExponentPushToken[1]'


def test_receipts_clear_dead_tokens_but_not_re_registered_ones(fake_supabase, expo):
    old = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
    new = datetime.now(timezone.utc).isoformat()
    _player(fake_supabase, 'gone', 'ExponentPushToken[gone]')
    _player(fake_supabase, 'moved', 'ExponentPushToken[new-phone]')  # re-registered since the push
    fake_supabase.rows('push_tickets').extend([
        {'ticket_id': 't1', 'user_id': 'gone', 'token': 'ExponentPushToken[gone]', 'created_at': old},
        {'ticket_id': 't2', 'user_id': 'moved', 'token': 'ExponentPushToken[old-phone]', 'created_at': old},
        {'ticket_id': 't3', 'user_id': 'gone', 'token': 'ExponentPushToken[gone]', 'created_at': old},  # not ready yet
        {'ticket_id': 't4', 'user_id': 'gone', 'token': 'ExponentPushToken[gone]', 'created_at': new},  # too fresh
    ])
    dead = {'status': 'error', 'message': 'gone', 'details': {'error': 'DeviceNotRegistered'}}
    expo.receipts = {'t1': dead, 't2': dead}

    result = ExpoPushService.check_receipts(fake_supabase)

    assert result == {'checked': 2, 'errors': 2, 'dead_tokens_cleared': 2}
    assert _token(fake_supabase, 'gone') is None
    assert _token(fake_supabase, 'moved') == 'ExponentPushToken[new-phone]'
    assert sorted(t['ticket_id'] for t in fake_supabase.rows('push_tickets')) == ['t3', 't4']
    assert expo.receipt_requests == [['t1', 't2', 't3']]


def test_register_token_takes_it_off_the_previous_owner(client, fake_supabase, user_id):
    _player(fake_supabase, user_id)
    _player(fake_supabase, 'previous-owner', 'ExponentPushToken[shared-phone]')
    r = client.post('/api/notifications/register-token/', json={'push_token': 'ExponentPushToken[shared-phone]'},
                    headers={'Authorization': f'Bearer {make_token(user_id)}'})
    assert r.status_code == 200
    assert _token(fake_supabase, user_id) == 'ExponentPushToken[shared-phone]'
    assert _token(fake_supabase, 'previous-owner') is None


def test_register_token_accepts_expo_push_token_form(client, fake_supabase, user_id):
    _player(fake_supabase, user_id)
    r = client.post('/api/notifications/register-token/', json={'push_token': 'ExpoPushToken[xyz]'},
                    headers={'Authorization': f'Bearer {make_token(user_id)}'})
    assert r.status_code == 200


def test_unregister_from_old_phone_keeps_current_phone(client, fake_supabase, user_id):
    _player(fake_supabase, user_id, 'ExponentPushToken[current-phone]')
    h = {'Authorization': f'Bearer {make_token(user_id)}'}
    r = client.delete('/api/notifications/unregister-token/?push_token=ExponentPushToken[old-phone]', headers=h)
    assert r.status_code == 200 and _token(fake_supabase, user_id) == 'ExponentPushToken[current-phone]'
    r = client.delete('/api/notifications/unregister-token/?push_token=ExponentPushToken[current-phone]', headers=h)
    assert r.status_code == 200 and _token(fake_supabase, user_id) is None


def test_followers_get_feed_rows_and_one_batched_push(fake_supabase, expo, monkeypatch):
    monkeypatch.setattr('app.utils.background_task.run_in_background', lambda fn, *a, **k: fn(*a, **k))
    _player(fake_supabase, 'student')
    for i in range(3):
        _player(fake_supabase, f'f{i}', f'ExponentPushToken[f{i}]')
        fake_supabase.rows('user_follows').append({'follower_id': f'f{i}', 'following_id': 'student'})
    _player(fake_supabase, 'f-no-token')
    fake_supabase.rows('user_follows').append({'follower_id': 'f-no-token', 'following_id': 'student'})

    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'move_out', 'Studio')  # no amount

    assert len([n for n in fake_supabase.rows('notifications') if n['type'] == 'student_move']) == 4
    assert len(expo.sends) == 1 and len(expo.sends[0]) == 3
    assert expo.sends[0][0]['data']['screen'] == '/profile?id=student'


def test_test_push_waits_so_the_player_can_leave_the_app(client, auth_headers, monkeypatch):
    import app.routes.notification_routes as routes
    waited, sent = [], []
    monkeypatch.setattr(routes.time, 'sleep', waited.append)
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, **kw: sent.append(kw) or True))
    r = client.post('/api/notifications/test-push/', json={'title': 'hi', 'body': 'there', 'delay': 10}, headers=auth_headers)
    assert r.status_code == 200 and waited == [10] and sent[0]['title'] == 'hi'
    # No delay: sent at once; too long: refused.
    assert client.post('/api/notifications/test-push/', json={}, headers=auth_headers).status_code == 200 and waited == [10]
    assert client.post('/api/notifications/test-push/', json={'delay': 60}, headers=auth_headers).status_code == 400


# --- Android pushes straight through Firebase -------------------------------------------------------

FCM_TOKEN = 'fcm-' + 'a' * 140


@pytest.fixture
def firebase(monkeypatch):
    """Fake app.services.fcm.send. `firebase.outcome` decides what Firebase answers."""
    class Firebase:
        sent = []
        outcome = ('ok', '')

    def send(token, title, body, data):
        Firebase.sent.append({'token': token, 'title': title, 'body': body, 'data': data})
        return Firebase.outcome

    monkeypatch.setattr('app.services.fcm.send', send)
    Firebase.sent, Firebase.outcome = [], ('ok', '')
    return Firebase


def _android(fake, uid, expo_token, fcm_token=FCM_TOKEN):
    _player(fake, uid, expo_token)
    fake.rows('profiles')[-1]['fcm_token'] = fcm_token


def test_android_pushes_go_through_firebase_not_expo(fake_supabase, expo, firebase):
    _android(fake_supabase, 'droid', 'ExponentPushToken[d]')
    _player(fake_supabase, 'iphone', 'ExponentPushToken[i]')
    result = ExpoPushService.send_notifications_to_users(fake_supabase, [
        {'user_id': 'droid', 'title': 'Payday', 'body': 'Rent is due', 'data': {'screen': '/week'}},
        {'user_id': 'iphone', 'title': 'Payday', 'body': 'Rent is due'},
    ], notification_type='payday')
    assert result == {'success': 2, 'failed': 0, 'skipped': 0}
    assert [m['to'] for batch in expo.sends for m in batch] == ['ExponentPushToken[i]']   # only the iPhone
    assert len(firebase.sent) == 1
    sent = firebase.sent[0]
    assert sent['token'] == FCM_TOKEN and sent['title'] == 'Payday'
    assert sent['data']['screen'] == '/week' and sent['data']['type'] == 'payday'   # tap routing intact


@pytest.mark.parametrize('outcome', [('failed', 'HTTP 403'), ('failed', 'FCM not configured')])
def test_firebase_failure_falls_back_to_expo(fake_supabase, expo, firebase, outcome):
    firebase.outcome = outcome
    _android(fake_supabase, 'droid', 'ExponentPushToken[d]')
    result = ExpoPushService.send_notifications_to_users(fake_supabase, [{'user_id': 'droid', 'title': 't', 'body': 'b'}])
    assert result['success'] == 1
    assert [m['to'] for batch in expo.sends for m in batch] == ['ExponentPushToken[d]']
    assert fake_supabase.rows('profiles')[-1]['fcm_token'] == FCM_TOKEN   # a config problem never wipes tokens


def test_dead_firebase_token_is_forgotten_and_expo_used(fake_supabase, expo, firebase):
    firebase.outcome = ('dead', 'UNREGISTERED')
    _android(fake_supabase, 'droid', 'ExponentPushToken[d]')
    result = ExpoPushService.send_notifications_to_users(fake_supabase, [{'user_id': 'droid', 'title': 't', 'body': 'b'}])
    assert result['success'] == 1 and len(expo.sends) == 1
    assert fake_supabase.rows('profiles')[-1]['fcm_token'] is None


def test_firebase_message_is_shown_by_android_with_the_apps_tap_data():
    import json
    from app.services import fcm
    m = fcm.build_message(FCM_TOKEN, 'Mum', 'Call me back', {'type': 'cast', 'screen': '/texts/mom', 'n': 3})['message']
    assert m['notification'] == {'title': 'Mum', 'body': 'Call me back'}          # Android displays it itself
    assert m['android']['priority'] == 'HIGH' and m['android']['notification']['channel_id'] == 'default'
    assert all(isinstance(v, str) for v in m['data'].values())                    # FCM requires strings
    assert json.loads(m['data']['body']) == {'type': 'cast', 'screen': '/texts/mom', 'n': 3}   # where expo-notifications reads data


def test_register_saves_the_firebase_token_and_moves_it_between_players(client, fake_supabase, user_id):
    _android(fake_supabase, 'someone-else', 'ExponentPushToken[old]')
    _player(fake_supabase, user_id)
    headers = {'Authorization': f'Bearer {make_token(user_id)}'}
    r = client.post('/api/notifications/register-token/', json={'push_token': 'ExponentPushToken[me]', 'fcm_token': FCM_TOKEN}, headers=headers)
    assert r.status_code == 200, r.get_json()
    me = next(p for p in fake_supabase.rows('profiles') if p['user_id'] == user_id)
    other = next(p for p in fake_supabase.rows('profiles') if p['user_id'] == 'someone-else')
    assert me['fcm_token'] == FCM_TOKEN and other['fcm_token'] is None
    # Same player, now on an iPhone (no Firebase token): the old Android token must stop getting pushes.
    r = client.post('/api/notifications/register-token/', json={'push_token': 'ExponentPushToken[me2]'}, headers=headers)
    assert r.status_code == 200 and me['fcm_token'] is None
    # A malformed Firebase token is ignored; the Expo token still registers.
    r = client.post('/api/notifications/register-token/', json={'push_token': 'ExponentPushToken[me3]', 'fcm_token': 'bad token'}, headers=headers)
    assert r.status_code == 200 and me['expo_push_token'] == 'ExponentPushToken[me3]' and me['fcm_token'] is None



def _fan(fake_supabase, monkeypatch):
    monkeypatch.setattr('app.utils.background_task.run_in_background', lambda fn, *a, **k: fn(*a, **k))
    _player(fake_supabase, 'student')
    fake_supabase.rows('profiles')[-1]['username'] = 'ada'
    _player(fake_supabase, 'fan', 'ExponentPushToken[fan]')
    fake_supabase.rows('user_follows').append({'follower_id': 'fan', 'following_id': 'student'})
    return lambda: [n for n in fake_supabase.rows('notifications') if n['user_id'] == 'fan']


def _stamp(fake_supabase, table, ago):
    """The fake database doesn't stamp rows: give the newest row of a table its time."""
    fake_supabase.rows(table)[-1]['created_at'] = (datetime.now(timezone.utc) - ago).isoformat()


def test_repeat_moves_reach_followers_once_per_window(fake_supabase, expo, monkeypatch):
    """Ten quick buys of one stock are one piece of news; the timeline still keeps every buy."""
    told = _fan(fake_supabase, monkeypatch)
    for _ in range(3):
        ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent', amount=50.0)
        if len(told()) == 1 and 'created_at' not in told()[-1]:
            _stamp(fake_supabase, 'notifications', timedelta(minutes=1))
    assert len(told()) == 1 and len(expo.sends) == 1
    assert len(fake_supabase.rows('player_activity')) == 3        # every buy on their own timeline
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Gold')
    assert len(told()) == 2                                        # a different item is new news


def test_the_window_counts_from_when_followers_were_told(fake_supabase, expo, monkeypatch):
    """A stock bought every 4 hours is news every 6 hours, not once forever: told 8h ago, bought again 4h ago
    (skipped then), bought now: told again, though the last buy was inside the window."""
    told = _fan(fake_supabase, monkeypatch)
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    _stamp(fake_supabase, 'notifications', timedelta(hours=8))
    _stamp(fake_supabase, 'player_activity', timedelta(hours=8))
    fake_supabase.rows('player_activity').append({'user_id': 'student', 'kind': 'buy_asset', 'item_name': 'Tencent',
                                                  'created_at': (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat()})
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    assert len(told()) == 2
    _stamp(fake_supabase, 'notifications', timedelta(0))
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    assert len(told()) == 2                                        # but not twice in one window


def test_a_burst_is_one_notification_even_before_the_first_is_saved(fake_supabase, expo, monkeypatch):
    told = _fan(fake_supabase, monkeypatch)
    now = datetime.now(timezone.utc)
    fake_supabase.rows('player_activity').append({'user_id': 'student', 'kind': 'take_loan', 'item_name': 'Car',
                                                  'created_at': (now - timedelta(seconds=20)).isoformat()})
    monkeypatch.setattr(ExpoPushService, 'record_activity', classmethod(lambda cls, *a, **k: now))
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'take_loan', 'Car', amount=900.0)
    assert told() == []                                            # the move 20s earlier is being announced
    monkeypatch.setattr(ExpoPushService, 'record_activity', classmethod(lambda cls, *a, **k: now + timedelta(minutes=5)))
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'take_loan', 'Car', amount=900.0)
    assert len(told()) == 1


def test_without_the_databases_time_followers_are_still_told(fake_supabase, expo, monkeypatch):
    """No stamp back from the database: never compare our clock with its clock (that could silence the move)."""
    told = _fan(fake_supabase, monkeypatch)
    fake_supabase.rows('player_activity').append({'user_id': 'student', 'kind': 'buy_asset', 'item_name': 'Tencent',
                                                  'created_at': datetime.now(timezone.utc).isoformat()})
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    assert len(told()) == 1 and len(expo.sends) == 1


def test_followers_are_still_told_when_the_repeat_check_fails(fake_supabase, expo, monkeypatch):
    told = _fan(fake_supabase, monkeypatch)
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    real, calls = fake_supabase.table, []

    def table(name):
        if name == 'notifications' and not calls:   # the first notifications call is the repeat check
            calls.append(name)
            raise RuntimeError('down')
        return real(name)
    monkeypatch.setattr(fake_supabase, 'table', table)
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'student', 'buy_asset', 'Tencent')
    assert calls and len(told()) == 2                              # a repeat, but never silence
