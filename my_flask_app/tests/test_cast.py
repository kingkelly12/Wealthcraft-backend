"""The cast (texts, relationships, gated cards), roommate co-op, avatars and the daily nudge."""
import uuid
from decimal import Decimal

from datetime import datetime, timedelta, timezone

import pytest

from app.game.cast_lines import LINES
from jobs import cast_pushes
from app.game import cast, roommates, week_service
from app.game.weekly_cards import CARDS
from tests.conftest import TEST_CRON_SECRET, make_token


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'monthly_income': 0, 'base_monthly_income': 0})
    balance['amount'] = Decimal('1000')
    return fake_supabase.rows('profiles')[0]


def _friend(fake, name='alex'):
    uid = str(uuid.uuid4())
    fake.rows('profiles').append({'user_id': uid, 'username': name, 'sanity': 70, 'monthly_income': 0, 'base_monthly_income': 0})
    return uid


def _rent(fake, uid, rent=1000, name='Studio', bedrooms=2):
    rid = f'r-{uid[:6]}'
    fake.rows('player_rentals').append({'id': rid, 'player_id': uid, 'monthly_rent': rent, 'is_active': True, 'rental_properties': {'name': name, 'bedrooms': bedrooms}})
    return rid


# --- avatars ---------------------------------------------------------------------------

def test_search_and_lookup_include_other_players_avatars(client, auth_headers, player, fake_supabase):
    friend = _friend(fake_supabase, 'alexis')
    fake_supabase.rows('player_lives').append({'user_id': friend, 'life_number': 1, 'background': 'scholarship', 'start_age': 18, 'avatar': {'skin': 4}, 'is_current': True})
    fake_supabase.rows('player_game_clock').append({'user_id': friend, 'week': 60, 'banked_weeks': 0, 'bank_updated_on': '2026-11-21'})
    found = client.get('/api/social/search/?query=alex', headers=auth_headers).get_json()['data']
    row = next(r for r in found if r['user_id'] == friend)
    assert row['avatar'] == {'skin': 4} and row['age'] == 19
    _friend(fake_supabase, 'alex_no_life')
    found = client.get('/api/social/search/?query=alex', headers=auth_headers).get_json()['data']
    assert next(r for r in found if r['username'] == 'alex_no_life')['avatar'] is None   # app shows the photo

    looked_up = client.get(f'/api/life/avatars/?ids={friend}', headers=auth_headers).get_json()['data']
    assert looked_up[friend]['background_emoji'] == '🎓'


# --- texts -----------------------------------------------------------------------------

def test_first_visit_gets_intro_texts(client, auth_headers, player):
    data = client.get('/api/texts/', headers=auth_headers).get_json()['data']
    keys = [t['character'] for t in data['threads']]
    assert set(keys) == {'mom', 'bestie', 'ex'}           # no roommate without a rental
    assert data['unread'] == 2


def test_replying_applies_effects_once(client, auth_headers, player, fake_supabase, user_id, balance):
    client.get('/api/texts/', headers=auth_headers)
    msg = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'mom')
    res = client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers)
    assert res.status_code == 200
    assert res.get_json()['data']['relationship']['score'] == 50
    thread = client.get('/api/texts/mom/', headers=auth_headers).get_json()['data']
    bodies = [(m['from_player'], m['body']) for m in thread['messages']]
    assert (True, 'Yes mum ❤️') in bodies and (False, 'good. was there a vegetable. crisps are not a vegetable') in bodies
    again = client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'b'}, headers=auth_headers)
    assert again.status_code == 409
    assert cast.relationships(user_id)['mom'] == 50


def test_week_texts_react_to_what_happened(player, fake_supabase, user_id):
    receipt = {'week': 52, 'birthday': 19, 'is_payday_week': True, 'totals': {'cash': -300, 'sanity': -10},
               'month_summary': {'lines': [{'label': 'Missed rent: Studio', 'missed': True}]}, 'cards': []}
    assert cast.react_to_week(user_id, receipt) == cast.MAX_TEXTS_PER_WEEK
    sent = fake_supabase.rows('cast_messages')
    assert {m['character'] for m in sent} == {'mom', 'bestie'}
    # Whichever birthday line was picked, Mum's comes first.
    assert sent[0]['character'] == 'mom'
    assert sent[0]['body'] in [body.replace('{age}', '19') for body, _ in LINES[('mom', 'birthday')]]


def test_birthday_gift_pays_out_on_reply(client, auth_headers, player, user_id, fake_supabase, balance):
    cast.react_to_week(user_id, {'week': 52, 'birthday': 19, 'totals': {}, 'cards': []})
    msg = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'mom')
    client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers)
    assert balance['amount'] == Decimal('1050')
    assert player['sanity'] == 55


# --- the cast in the deck --------------------------------------------------------------------

def test_relationship_gates_cards(player, fake_supabase, user_id):
    keys = lambda: {c.get('key') for w in range(1, 30) for c in week_service.build_deck(user_id, w)}
    assert 'mom_care_package' not in keys()
    fake_supabase.rows('player_relationships').append({'user_id': user_id, 'character': 'mom', 'score': 80})
    assert 'mom_care_package' in keys()
    assert 'mom_worried' not in keys()


def test_cast_cards_change_relationships(client, auth_headers, player, fake_supabase, user_id, monkeypatch):
    monkeypatch.setattr(week_service, 'build_deck', lambda uid, week: [
        {**week_service._everyday_card(next(c for c in CARDS if c['key'] == 'birthday_dinner')), 'id': 'c1', 'chosen': None, 'result': None}])
    deck = client.get('/api/week/', headers=auth_headers).get_json()['data']['deck']['cards']
    assert deck[0]['character']['name'] == 'Jordan'
    res = client.post('/api/week/cards/c1/choose/', json={'choice_id': 'right'}, headers=auth_headers)
    assert res.get_json()['data']['result']['rel'] == 5
    assert cast.relationships(user_id)['bestie'] == 55


def test_roommate_cards_use_your_real_roommates_name(player, fake_supabase, user_id):
    friend = _friend(fake_supabase, 'alex')
    _rent(fake_supabase, user_id)
    fake_supabase.rows('roommates').append({'id': 'rm1', 'leaseholder_id': user_id, 'roommate_id': friend, 'status': 'active', 'rent_share': 0.5})
    ctx = week_service._player_context(user_id)
    card = week_service._everyday_card(next(c for c in CARDS if c['key'] == 'roommate_party'), ctx)
    assert card['body'].startswith('alex wants to throw a party')
    assert 'roommate' not in cast.present_cast(user_id)       # no fake Sam texting you


# --- roommates -------------------------------------------------------------------------------

def _follow(fake, a, b):
    fake.rows('user_follows').append({'id': str(uuid.uuid4()), 'follower_id': a, 'following_id': b})


def test_invite_rules(client, auth_headers, player, fake_supabase, user_id, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, *a, **k: True))
    friend = _friend(fake_supabase)
    post = lambda: client.post('/api/roommates/invite/', json={'user_id': friend}, headers=auth_headers)
    assert post().get_json()['error'] == 'NO_RENTAL'
    _rent(fake_supabase, user_id)
    assert post().get_json()['error'] == 'NOT_FOLLOWING'
    _follow(fake_supabase, user_id, friend)
    res = post()
    assert res.status_code == 200 and res.get_json()['data']['invites_sent'][0]['to']['username'] == 'alex'
    assert post().get_json()['error'] == 'ALREADY_INVITED'
    assert fake_supabase.rows('notifications')[-1]['user_id'] == friend


def test_accept_split_rent_and_leave(client, player, fake_supabase, user_id, balance, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, *a, **k: True))
    friend = _friend(fake_supabase)
    _rent(fake_supabase, user_id, rent=1000)
    _follow(fake_supabase, user_id, friend)
    roommates.invite(user_id, friend)
    arr = fake_supabase.rows('roommates')[0]

    friend_headers = {'Authorization': f'Bearer {make_token(friend)}'}
    rid = _rent(fake_supabase, friend, rent=700, name='Own flat')
    res = client.post(f"/api/roommates/{arr['id']}/accept/", headers=friend_headers)
    assert res.get_json()['error'] == 'MOVE_OUT_FIRST'
    next(r for r in fake_supabase.rows('player_rentals') if r['id'] == rid)['is_active'] = False

    res = client.post(f"/api/roommates/{arr['id']}/accept/", headers=friend_headers)
    assert res.status_code == 200
    active = res.get_json()['data']['active']
    assert active['role'] == 'roommate' and active['share_amount'] == 500 and active['with']['username'] == 'me'

    # The roommate's month: they pay $500 to the leaseholder (shared test wallet, so check the log).
    from jobs.monthly_loan_deductions import process_month_for_user
    month = process_month_for_user(friend)
    assert {'label': 'Rent share: Studio', 'amount': -500.0, 'missed': False} in month['lines']
    reasons = [r for _, _, r in balance['log']]
    assert 'Rent share: Studio' in reasons and "Roommate's rent share" in reasons

    assert client.post('/api/roommates/leave/', headers=friend_headers).status_code == 200
    assert roommates.active_for(user_id) is None


def test_new_life_ends_the_arrangement_and_relationships(client, auth_headers, player, fake_supabase, user_id):
    friend = _friend(fake_supabase)
    fake_supabase.rows('roommates').append({'id': 'rm1', 'leaseholder_id': friend, 'roommate_id': user_id, 'status': 'active', 'rent_share': 0.5})
    fake_supabase.rows('player_relationships').append({'user_id': user_id, 'character': 'mom', 'score': 90})
    assert client.post('/api/life/begin/', json={'background': 'scholarship', 'avatar': {}}, headers=auth_headers).status_code == 200
    assert fake_supabase.rows('roommates')[0]['status'] == 'ended'
    assert cast.relationships(user_id)['mom'] == 50


# --- daily nudge -----------------------------------------------------------------------------

def test_week_ready_nudge_is_capped_and_relevant(player, fake_supabase, user_id, monkeypatch):
    from jobs import week_ready_nudge as job
    sent = []
    monkeypatch.setattr(job.ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, supabase_client, user_notifications, notification_type: sent.extend(user_notifications) or {'success': len(user_notifications)}))
    monkeypatch.setattr('jobs.run_guard.claim_daily_run', lambda name: '2026-11-21')
    monkeypatch.setattr(job, 'variant', lambda uid: 'control')   # the original push
    player['expo_push_token'] = 'ExponentPushToken[x]'
    idle = _friend(fake_supabase, 'idle')
    fake_supabase.rows('profiles')[-1]['expo_push_token'] = 'ExponentPushToken[y]'
    today = week_service._today().isoformat()
    fake_supabase.rows('player_game_clock').extend([
        {'user_id': user_id, 'week': 4, 'banked_weeks': 1, 'bank_updated_on': today},
        {'user_id': idle, 'week': 2, 'banked_weeks': 0, 'bank_updated_on': today},   # nothing waiting
    ])
    assert job.run_week_ready_nudge()['queued'] == 1
    assert sent[0]['user_id'] == user_id and 'payday' in sent[0]['body']
    assert sent[0]['data'] == {'screen': '/week'}
    assert fake_supabase.rows('push_test_sends')[0]['variant'] == 'control'
    sent.clear()
    assert job.run_week_ready_nudge()['queued'] == 0          # already nudged today


def _tease_setup(job, player, fake_supabase, user_id, monkeypatch, week=5, cards=None):
    sent = []
    monkeypatch.setattr(job.ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, supabase_client, user_notifications, notification_type:
                                    sent.extend({**n, 'kind': notification_type} for n in user_notifications) or {'success': len(user_notifications)}))
    monkeypatch.setattr('jobs.run_guard.claim_daily_run', lambda name: '2026-11-21')
    monkeypatch.setattr(job, 'variant', lambda uid: 'tease')
    player['expo_push_token'] = 'ExponentPushToken[x]'
    fake_supabase.rows('player_game_clock').append(
        {'user_id': user_id, 'week': week, 'banked_weeks': 2, 'bank_updated_on': week_service._today().isoformat()})
    dealt = []
    deck = {'week': week, 'cards': cards if cards is not None else [
        {'id': f'w{week}c1', 'kind': 'everyday', 'title': 'Group dinner', 'chosen': None},
        {'id': f'w{week}c2', 'kind': 'life_event', 'title': 'The Mouse Jiggler', 'event_type': 'emergency',
         'life_event_id': 'ev-1', 'chosen': None, 'choices': [{'id': 'left', 'cash': -800}]},
    ]}
    monkeypatch.setattr(job, 'get_week', lambda uid, w: dealt.append((uid, w)) or deck)
    return sent, dealt


def test_event_tease_names_a_real_event_in_the_next_week_and_opens_it_in_the_showroom(player, fake_supabase, user_id, monkeypatch):
    from jobs import week_ready_nudge as job
    sent, dealt = _tease_setup(job, player, fake_supabase, user_id, monkeypatch)
    res = job.run_week_ready_nudge()
    assert res['teases'] == 1 and res['queued'] == 1
    assert dealt == [(user_id, 5)]                          # the week they'll play, dealt now
    push = sent[0]
    assert push['kind'] == 'event_tease'
    assert '"The Mouse Jiggler"' in push['body']
    assert '800' not in push['body'] and '$' not in push['body']   # no costs or choices given away
    assert push['data']['screen'] in ('/(tabs)?card=w5c2&from=bestie', '/(tabs)?card=w5c2&from=mom')
    log = fake_supabase.rows('push_test_sends')
    assert log == [{**log[0], 'user_id': user_id, 'test': job.TEASE_TEST, 'variant': 'tease', 'week': 5,
                    'card_id': 'w5c2', 'event_id': 'ev-1'}]


def test_event_tease_on_payday_comes_from_mom(player, fake_supabase, user_id, monkeypatch):
    from jobs import week_ready_nudge as job
    sent, _ = _tease_setup(job, player, fake_supabase, user_id, monkeypatch, week=8)
    job.run_week_ready_nudge()
    assert sent[0]['title'].endswith('Mum') and 'payday' in sent[0]['body']
    assert sent[0]['data']['screen'] == '/(tabs)?card=w8c2&from=mom'


def test_no_event_to_tease_falls_back_to_the_original_push(player, fake_supabase, user_id, monkeypatch):
    from jobs import week_ready_nudge as job
    sent, _ = _tease_setup(job, player, fake_supabase, user_id, monkeypatch, cards=[
        {'id': 'w5c1', 'kind': 'everyday', 'title': 'Group dinner', 'chosen': None},
        {'id': 'w5c2', 'kind': 'life_event', 'title': 'Answered already', 'chosen': 'left'},
    ])
    res = job.run_week_ready_nudge()
    assert res['teases'] == 0 and res['queued'] == 1
    assert sent[0]['kind'] == 'week_ready' and sent[0]['data'] == {'screen': '/week'}
    assert fake_supabase.rows('push_test_sends')[0]['variant'] == 'tease_no_event'


def test_tease_groups_are_fixed_per_player_and_about_one_in_ten_is_control():
    from jobs import week_ready_nudge as job
    ids = [str(uuid.UUID(int=i)) for i in range(5000)]
    assert all(job.variant(i) == job.variant(i) for i in ids[:50])
    share = sum(job.variant(i) == 'control' for i in ids) / len(ids)
    assert 0.08 < share < 0.12


# --- housing and texts: loose ends ------------------------------------------------------------

def _roommates_active(fake, holder, mate):
    fake.rows('roommates').append({'id': 'rm9', 'leaseholder_id': holder, 'roommate_id': mate, 'status': 'active', 'rent_share': 0.5})


def test_the_leaseholder_moving_out_ends_the_roommate_arrangement(client, auth_headers, player, fake_supabase, user_id):
    friend = _friend(fake_supabase)
    rid = _rent(fake_supabase, user_id)
    _roommates_active(fake_supabase, user_id, friend)
    fake_supabase.rows('roommates').append({'id': 'rm10', 'leaseholder_id': user_id, 'roommate_id': 'someone', 'status': 'pending', 'rent_share': 0.5})
    res = client.post('/api/rentals/moveout/', json={}, headers=auth_headers)
    assert res.status_code == 200
    assert roommates.active_for(friend) is None and roommates.active_for(user_id) is None
    assert {r['status'] for r in fake_supabase.rows('roommates')} <= {'ended', 'declined'}


def test_a_roommate_who_rents_their_own_place_stops_sharing(client, auth_headers, player, fake_supabase, user_id, balance):
    friend = _friend(fake_supabase)
    _rent(fake_supabase, friend)
    _roommates_active(fake_supabase, friend, user_id)
    fake_supabase.rows('rental_properties').append({'id': '5b1f0d3e-0000-4000-8000-000000000001', 'name': 'Own flat', 'monthly_rent': 400, 'property_type': 'studio'})
    res = client.post('/api/rentals/rent/', json={'property_id': '5b1f0d3e-0000-4000-8000-000000000001'}, headers=auth_headers)
    assert res.status_code == 200, res.get_json()
    assert roommates.active_for(user_id) is None


def test_moving_out_survives_a_rental_whose_property_is_gone(client, auth_headers, player, fake_supabase, user_id):
    fake_supabase.rows('player_rentals').append({'id': 'r-gone', 'player_id': user_id, 'monthly_rent': 500, 'is_active': True, 'rental_properties': None})
    assert client.post('/api/rentals/moveout/', json={}, headers=auth_headers).status_code == 200


def test_unread_badge_ignores_texts_from_people_no_longer_in_your_life(player, fake_supabase, user_id):
    cast.send(user_id, 'roommate', 'band practice friday?')           # Sam, but you don't rent
    cast.send(user_id, 'mom', 'call me')
    assert cast.unread_count(user_id) == 1                            # only Mum's thread can be opened


def test_a_failed_payment_leaves_the_reply_open(client, auth_headers, player, fake_supabase, user_id, balance, monkeypatch):
    msg = cast.send(user_id, 'bestie', 'drinks?', replies=[cast._opt('a', 'Sure', 'yay', rel=3, cash=-15)])
    from app.services.balance_service import BalanceService

    def boom(*a, **k):
        raise RuntimeError('db down')
    monkeypatch.setattr(BalanceService, 'subtract_balance', staticmethod(boom))
    assert client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers).status_code == 500
    assert next(m for m in fake_supabase.rows('cast_messages') if m['id'] == msg['id'])['replied_with'] is None
    assert cast.relationships(user_id)['bestie'] == 50


def test_no_line_repeats_within_a_month(player, fake_supabase, user_id):
    """Two game weeks a day for 30 days, with every kind of week: nobody says the same thing twice."""
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': user_id, 'is_active': True})
    for week in range(1, 61):
        receipt = {'week': week, 'is_payday_week': week % 4 == 0, 'cards': [],
                   'totals': {'cash': -200 if week % 5 == 0 else 20, 'sanity': -10 if week % 7 == 0 else 1},
                   'month_summary': {'lines': [{'label': 'Missed: Bank loan', 'missed': True}]} if week % 12 == 0 else None}
        cast.react_to_week(user_id, receipt)
        # The player answers what's waiting (questions now come one at a time, after an answer).
        for m in list(fake_supabase.rows('cast_messages')):
            if not m['from_player'] and m.get('replies') and not m.get('replied_with') and not m.get('held'):
                try:
                    cast.reply(user_id, m['id'], 'b')
                except cast.CastError:
                    pass
    bodies = [m['body'] for m in fake_supabase.rows('cast_messages') if not m['from_player'] and m.get('week') and m.get('replies')]
    assert len(bodies) > 40 and len(bodies) == len(set(bodies))
    assert {m['character'] for m in fake_supabase.rows('cast_messages')} >= {'mom', 'bestie', 'roommate', 'ex'}


def test_every_line_is_well_formed():
    bodies = [body for lines in LINES.values() for body, _ in lines]
    assert {(o[2], o[3], o[4]) for _, options in LINES[('mom', 'birthday')] for o in options[:1]} == {(6, 5, 50)}
    assert len(bodies) == len(set(bodies))
    for (character, _), lines in LINES.items():
        assert character in cast.CAST
        for body, options in lines:
            assert len(options) == 2 and all(len(o) == 5 and o[0] for o in options), body
    assert len(LINES[('roommate', 'casual')]) >= 30
    assert len(bodies) >= 500


# --- pushes, an hour later -----------------------------------------------------------------

@pytest.fixture
def pushes(monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    sent = []
    monkeypatch.setattr(ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, **kw: sent.extend(kw['user_notifications'])))
    return sent


def _birthday_texts(uid):
    """Mum and Jordan text; returns a moment after their pushes fall due."""
    from app.game import story
    story.set_identity(uid, 'guy', 'girls')   # already answered Jordan: no matchmaking text in the way
    assert cast.react_to_week(uid, {'week': 52, 'birthday': 19, 'totals': {}, 'cards': []}) == 2
    return datetime.now(timezone.utc) + cast.PUSH_DELAY + timedelta(minutes=5)


def test_texts_push_hours_later_not_at_once(player, fake_supabase, user_id, pushes):
    later = _birthday_texts(user_id)
    assert cast_pushes.run_cast_pushes()['queued'] == 0 and pushes == []          # not due yet
    assert cast_pushes.run_cast_pushes(now=later)['queued'] == 2
    assert sorted(n['data']['screen'] for n in pushes) == ['/texts/bestie', '/texts/mom']
    assert any(n['title'].endswith('Mum') for n in pushes) and all(n['user_id'] == user_id for n in pushes)
    assert cast_pushes.run_cast_pushes(now=later)['queued'] == 0 and len(pushes) == 2   # once only


def test_no_push_for_a_text_already_read(player, fake_supabase, user_id, pushes):
    later = _birthday_texts(user_id)
    cast.mark_read(user_id, 'mom')
    cast_pushes.run_cast_pushes(now=later)
    assert [n['data']['character'] for n in pushes] == ['bestie']


def test_waits_while_the_player_is_in_the_app(player, fake_supabase, user_id, pushes):
    later = _birthday_texts(user_id)
    player['last_active_at'] = (later - timedelta(minutes=5)).isoformat()
    assert cast_pushes.run_cast_pushes(now=later) == {'due': 2, 'queued': 0, 'waiting': 2}
    assert cast_pushes.run_cast_pushes(now=later + timedelta(minutes=45))['queued'] == 2   # they've left


def test_old_news_is_dropped_and_a_backlog_is_not_a_flood(player, fake_supabase, user_id, pushes):
    later = _birthday_texts(user_id)
    assert cast_pushes.run_cast_pushes(now=later + timedelta(days=2))['queued'] == 0
    for week in (53, 54, 55, 56):   # a binge of four weeks
        cast.react_to_week(user_id, {'week': week, 'birthday': week, 'totals': {}, 'cards': []})
    # Unanswered birthday texts: the binge's new questions wait behind them, unpushed. No flood.
    assert cast_pushes.run_cast_pushes(now=datetime.now(timezone.utc) + timedelta(hours=4))['queued'] <= 2
    assert all(m.get('pushed_at') for m in fake_supabase.rows('cast_messages') if not m.get('held'))
    assert not any(m.get('pushed_at') for m in fake_supabase.rows('cast_messages') if m.get('held'))


def test_cron_endpoint_runs_the_cast_pushes(client, fake_supabase, pushes):
    assert client.post('/api/cron/cast-pushes/').status_code == 401
    res = client.post('/api/cron/cast-pushes/', headers={'Authorization': f'Bearer {TEST_CRON_SECRET}'})
    assert res.status_code == 200 and res.get_json()['data']['due'] == 0



# --- your partner texts too ------------------------------------------------------------------

def _date(uid, gender='guy', into='girls'):
    from app.game import story
    story.set_identity(uid, gender, into)
    ctx = week_service._player_context(uid, 10)
    import random as _random
    from app.game.story_text import compile_effects
    return lambda line, week=10: story.apply_choice(uid, compile_effects(line), week, ctx, rng=_random.Random(1))


def test_meeting_someone_puts_them_in_your_phone(client, auth_headers, player, fake_supabase, user_id):
    from app.game import story
    act = _date(user_id)
    act('> meet')
    name = story.load(user_id)[0]['partner']['name']
    threads = client.get('/api/texts/', headers=auth_headers).get_json()['data']['threads']
    partner = next(t for t in threads if t['character'] == 'partner')
    assert partner['name'] == name and partner['avatar'] and partner['unread'] == 1   # their first text, right away
    # Replying moves the score that the life story uses.
    msg = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'partner')
    before = story.load(user_id)[0]['partner']['score']
    r = client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers)
    assert r.status_code == 200, r.get_json()
    assert story.load(user_id)[0]['partner']['score'] == before + msg['replies'][0]['rel']


def test_milestones_and_a_breakup(player, fake_supabase, user_id):
    from app.game import story
    act = _date(user_id, 'girl', 'guys')
    act('> meet')
    act('> stage committed; engage')
    bodies = [m['body'] for m in fake_supabase.rows('cast_messages') if m['character'] == 'partner']
    assert len(bodies) == 2 and any(b in {l[0] for l in cast.LINES[('partner', 'engaged')]} or 'FIANC' in b.upper() for b in bodies)
    name = story.load(user_id)[0]['partner']['name']
    act('> breakup')
    assert not [m for m in fake_supabase.rows('cast_messages') if m['character'] == 'partner']
    ex = cast.threads(user_id)
    assert 'partner' not in {t['character'] for t in ex}
    assert next(t for t in ex if t['character'] == 'ex')['name'] == name


def test_week_texts_from_a_partner(player, fake_supabase, user_id):
    act = _date(user_id)
    act('> meet')
    sent = cast.react_to_week(user_id, {'week': 52, 'birthday': 25, 'totals': {}, 'cards': []})
    assert sent == 2
    texts = [m for m in fake_supabase.rows('cast_messages') if m['week'] == 52]
    assert texts[0]['character'] == 'partner' and '25' in texts[0]['body']


def test_the_ex_thread_uses_your_latest_ex(player, fake_supabase, user_id):
    lines = [b for b, _ in cast.LINES[('ex', 'casual')]]
    assert all('Riley' not in b for b in lines)
    names = cast._names({'exes': [{'name': 'Amani'}], 'identity': {'gender': 'girl'}})
    assert names['ex'] == 'Amani' and names['spouse'] == 'wife' and names['fiance'] == 'fiancée'


# --- Jordan asks who you're into -----------------------------------------------------------------

def test_jordan_asks_after_the_first_week_and_the_answers_start_romance(client, auth_headers, player, fake_supabase, user_id):
    from app.game import story
    cast.react_to_week(user_id, {'week': 1, 'totals': {}, 'cards': []})
    ask = next(m for m in fake_supabase.rows('cast_messages') if m['body'] == cast.WHO_ASK)
    assert client.post(f"/api/texts/messages/{ask['id']}/reply/", json={'reply_id': 'b'}, headers=auth_headers).status_code == 200
    assert story.load(user_id)[0]['identity'] == {'gender': 'girl'}
    into = next(m for m in fake_supabase.rows('cast_messages') if m['body'] == cast.INTO_ASK)
    assert not into['read_at']                                   # waiting for you, with a badge
    client.post(f"/api/texts/messages/{into['id']}/reply/", json={'reply_id': 'b'}, headers=auth_headers)
    assert story.load(user_id)[0]['identity'] == {'gender': 'girl', 'into': 'guys'}
    # Asked once a life: not again next week, and not at all if answered on the Life tab.
    cast.react_to_week(user_id, {'week': 2, 'totals': {}, 'cards': []})
    assert sum(1 for m in fake_supabase.rows('cast_messages') if m['body'] == cast.WHO_ASK) == 1


def test_the_path_shows_what_a_life_can_hold(player, user_id):
    from app.game import story
    from app.game.story_text import compile_effects
    import random as _r
    story.set_identity(user_id, 'guy', 'girls')
    ctx = week_service._player_context(user_id, 10)
    story.apply_choice(user_id, compile_effects('> meet; stage committed'), 10, ctx, rng=_r.Random(1))
    path = {m['key']: m['done'] for m in story.public(user_id, 10, {'job': True})['milestones']}
    assert path == {'job': True, 'place': False, 'date': True, 'official': True, 'engaged': False,
                    'married': False, 'child': False, 'home': False, 'fifty': False}


# --- one question at a time ----------------------------------------------------------------------

def _q(uid, who, body):
    return cast.send(uid, who, body, replies=[cast._opt('a', 'Yes', 'cool', rel=1), cast._opt('b', 'No', 'ok')])


def test_a_second_question_waits_until_the_first_is_answered(client, auth_headers, player, fake_supabase, user_id):
    first = _q(user_id, 'bestie', 'first question?')
    second = _q(user_id, 'bestie', 'second question?')
    third = _q(user_id, 'bestie', 'third question?')
    assert second['held'] and third['held'] and not first.get('held')
    # Only the first is shown, counted and answerable.
    thread = client.get('/api/texts/bestie/', headers=auth_headers).get_json()['data']
    assert [m['body'] for m in thread['messages']] == ['first question?']
    assert client.get('/api/texts/', headers=auth_headers).get_json()['data']['unread'] == 0   # opened above
    # A fourth casual question is skipped: two are already waiting.
    assert _q(user_id, 'bestie', 'fourth question?') is None
    # Answering brings the next one, below your answer, unread.
    client.post(f"/api/texts/messages/{first['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers)
    bodies = [m['body'] for m in client.get('/api/texts/bestie/', headers=auth_headers).get_json()['data']['messages']]
    assert bodies == ['first question?', 'Yes', 'cool', 'second question?']
    # Someone else isn't held up by Jordan's question.
    assert not _q(user_id, 'mom', 'mum here?').get('held')


def test_held_texts_are_not_pushed(player, fake_supabase, user_id, pushes):
    from datetime import timedelta as _td
    _q(user_id, 'mom', 'one?')
    held = cast.send(user_id, 'mom', 'two?', replies=[cast._opt('a', 'Yes', None)], push_due_at=datetime.now(timezone.utc))
    assert held['held'] and not held.get('push_due_at')
    cast_pushes.run_cast_pushes(datetime.now(timezone.utc) + cast.PUSH_DELAY + _td(minutes=5))
    assert all(p['body'] != 'two?' for p in pushes)


def test_jordans_matchmaking_question_is_never_skipped(player, fake_supabase, user_id):
    for i in range(3):
        _q(user_id, 'bestie', f'q{i}?')
    cast.react_to_week(user_id, {'week': 1, 'totals': {}, 'cards': []})
    assert any(m['body'] == cast.WHO_ASK for m in fake_supabase.rows('cast_messages'))


def test_one_roommate_per_spare_bedroom(player, fake_supabase, user_id, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, *a, **k: True))
    # Studios and one-beds still take one roommate; bigger places take one per spare bedroom (max 7).
    assert roommates.spare_rooms({'rental_properties': {'bedrooms': None}}) == 1
    assert roommates.spare_rooms({'rental_properties': {'bedrooms': 1}}) == 1
    assert roommates.spare_rooms({'rental_properties': {'bedrooms': 3}}) == 2
    assert roommates.spare_rooms({'rental_properties': {'bedrooms': 16}}) == roommates.MAX_ROOMMATES

    _rent(fake_supabase, user_id, rent=1200, name='Three-Bed House', bedrooms=3)
    a, b, c = (_friend(fake_supabase, n) for n in ('ana', 'ben', 'cal'))
    for f in (a, b, c):
        _follow(fake_supabase, user_id, f)
    roommates.invite(user_id, a)
    roommates.invite(user_id, b)
    with pytest.raises(roommates.RoommateError) as e:
        roommates.invite(user_id, c)                       # both spare rooms are promised
    assert e.value.code == 'HOUSE_FULL'
    assert roommates.state(user_id)['rooms_free'] == 0

    inv = {r['roommate_id']: r['id'] for r in fake_supabase.rows('roommates')}
    roommates.accept(a, inv[a])
    assert [r['rent_share'] for r in roommates.housemates(user_id)] == [0.5]
    roommates.accept(b, inv[b])
    st = roommates.state(user_id)
    assert [r['rent_share'] for r in st['roommates']] == [0.333, 0.333]     # three ways now
    assert [r['share_amount'] for r in st['roommates']] == [399.6, 399.6]
    assert st['spare_rooms'] == 2 and not st['can_invite']

    # The leaseholder asks one roommate to move out (by id); the other goes back to half.
    roommates.leave(user_id, inv[a])
    st = roommates.state(user_id)
    assert [r['with']['username'] for r in st['roommates']] == ['ben']
    assert st['roommates'][0]['rent_share'] == 0.5 and st['can_invite']


# --- roommates: nobody is left guessing -------------------------------------------------------

@pytest.fixture
def pushed_to(monkeypatch):
    """Who got a push. Sent straight away here, not on a background thread."""
    from app.services.push_notification_service import ExpoPushService
    from app.utils import background_task
    out = []
    monkeypatch.setattr(ExpoPushService, 'send_notification_to_user', classmethod(lambda cls, sb, uid, *a, **k: out.append(uid) or True))
    monkeypatch.setattr(background_task, 'run_in_background', lambda fn, *a, **k: fn(*a, **k))
    return out


def _invited(fake, holder, name='alex', **rent):
    """A friend with an unanswered invite from `holder`. Returns (friend, invite id)."""
    if not any(r['player_id'] == holder for r in fake.rows('player_rentals')):
        _rent(fake, holder, **rent)
    friend = _friend(fake, name)
    _follow(fake, holder, friend)
    return friend, roommates.invite(holder, friend)['id']


def _status(fake, arr_id):
    return next(r['status'] for r in fake.rows('roommates') if r['id'] == arr_id)


def test_moving_out_to_accept_an_invite_keeps_the_invite(client, player, fake_supabase, user_id, pushed_to):
    friend, arr = _invited(fake_supabase, user_id)
    _rent(fake_supabase, friend, name='Own flat')
    headers = {'Authorization': f'Bearer {make_token(friend)}'}
    accept = lambda: client.post(f'/api/roommates/{arr}/accept/', headers=headers)
    assert accept().get_json()['error'] == 'MOVE_OUT_FIRST'
    assert client.post('/api/rentals/moveout/', json={}, headers=headers).status_code == 200
    assert accept().status_code == 200
    assert roommates.active_for(friend)['leaseholder_id'] == user_id


def test_a_new_life_clears_received_invites_too(player, fake_supabase, user_id, pushed_to):
    friend, arr = _invited(fake_supabase, user_id)
    roommates.end_all_for(friend, new_life=True)
    assert _status(fake_supabase, arr) == 'ended'
    assert fake_supabase.rows('notifications')[-1]['user_id'] == user_id


@pytest.mark.parametrize('what, told, pushed', [
    ('accept', 'holder', True), ('decline', 'holder', True), ('cancel', 'friend', False), ('leave', 'holder', True),
    ('asked', 'friend', True), ('gave up the place', 'friend', True), ('took back by moving', 'friend', False)])
def test_the_other_person_always_hears(player, fake_supabase, user_id, pushed_to, what, told, pushed):
    friend, arr = _invited(fake_supabase, user_id)
    if what in ('leave', 'asked', 'gave up the place'):
        roommates.accept(friend, arr)
    fake_supabase.rows('notifications').clear()
    pushed_to.clear()
    {'accept': lambda: roommates.accept(friend, arr), 'decline': lambda: roommates.decline(friend, arr),
     'cancel': lambda: roommates.decline(user_id, arr), 'leave': lambda: roommates.leave(friend, arr),
     'asked': lambda: roommates.leave(user_id, arr), 'gave up the place': lambda: roommates.end_all_for(user_id),
     'took back by moving': lambda: roommates.end_all_for(user_id)}[what]()
    who = {'holder': user_id, 'friend': friend}[told]
    assert [n['user_id'] for n in fake_supabase.rows('notifications')] == [who]
    assert pushed_to == ([who] if pushed else [])


def test_a_failed_notification_does_not_fail_the_invite(client, auth_headers, player, fake_supabase, user_id, pushed_to, monkeypatch):
    friend = _friend(fake_supabase)
    _rent(fake_supabase, user_id)
    _follow(fake_supabase, user_id, friend)
    real = fake_supabase.table

    def table(name):
        if name == 'notifications':
            raise RuntimeError('db blip')
        return real(name)
    monkeypatch.setattr(roommates.supabase, 'table', table, raising=False)
    res = client.post('/api/roommates/invite/', json={'user_id': friend}, headers=auth_headers)
    assert res.status_code == 200 and len(res.get_json()['data']['invites_sent']) == 1
    assert pushed_to == [friend]


def test_a_homeowner_lets_their_home_out_before_moving_in(player, fake_supabase, user_id, pushed_to):
    friend, arr = _invited(fake_supabase, user_id)
    home = {'id': 'h1', 'player_id': friend, 'home_id': 'x', 'is_active': True, 'lives_in': True}
    fake_supabase.rows('player_homes').append(home)
    with pytest.raises(roommates.RoommateError) as e:
        roommates.accept(friend, arr)
    assert e.value.code == 'MOVE_OUT_FIRST' and _status(fake_supabase, arr) == 'pending'
    home['lives_in'] = False
    assert roommates.accept(friend, arr)['active']['role'] == 'roommate'


def test_the_rent_re_splits_when_a_roommate_gets_their_own_place(player, fake_supabase, user_id, pushed_to):
    ana, a = _invited(fake_supabase, user_id, 'ana', bedrooms=3)
    ben, b = _invited(fake_supabase, user_id, 'ben')
    roommates.accept(ana, a)
    roommates.accept(ben, b)
    fake_supabase.rows('notifications').clear()
    roommates.end_all_for(ana)
    assert [r['rent_share'] for r in roommates.housemates(user_id)] == [0.5]
    assert {n['user_id'] for n in fake_supabase.rows('notifications')} == {user_id, ben}


def test_two_people_cannot_take_the_last_room(player, fake_supabase, user_id, pushed_to, monkeypatch):
    friend, arr = _invited(fake_supabase, user_id)
    real, calls = roommates.housemates, []

    def housemates(holder):
        # Someone else gets in right after the check that there was room.
        calls.append(1)
        rows = real(holder)
        return rows if len(calls) == 1 else rows + [{'id': 'other', 'roommate_id': 'x'}]
    monkeypatch.setattr(roommates, 'housemates', housemates)
    with pytest.raises(roommates.RoommateError) as e:
        roommates.accept(friend, arr)
    assert e.value.code == 'JUST_TAKEN' and _status(fake_supabase, arr) == 'pending'


def test_a_double_tapped_invite_says_already_invited(player, fake_supabase, user_id, pushed_to, monkeypatch):
    friend = _friend(fake_supabase)
    _rent(fake_supabase, user_id)
    _follow(fake_supabase, user_id, friend)
    real = fake_supabase.table

    def table(name):
        q = real(name)
        if name == 'roommates':
            def insert(_row):
                raise RuntimeError('duplicate key value violates unique constraint (23505)')
            q.insert = insert
        return q
    monkeypatch.setattr(roommates.supabase, 'table', table, raising=False)
    with pytest.raises(roommates.RoommateError) as e:
        roommates.invite(user_id, friend)
    assert e.value.code == 'ALREADY_INVITED'


def test_payday_tells_a_roommate_whose_place_is_gone(player, fake_supabase, user_id, pushed_to, balance):
    friend = _friend(fake_supabase)
    _roommates_active(fake_supabase, friend, user_id)          # the friend holds the lease, but it's over
    from jobs.monthly_loan_deductions import process_month_for_user
    process_month_for_user(user_id)
    assert roommates.active_for(user_id) is None
    assert any(n['user_id'] == user_id and 'new place' in n['title'] for n in fake_supabase.rows('notifications'))


def test_birthday_texts_say_21st_and_still_count_as_sent():
    from app.game import cast
    line = 'Happy {age}th!! You are {age} now'
    assert [cast._fill(line, {'age': a}) for a in (20, 21, 22, 23, 31)] == [
        f'Happy {x}!! You are {x[:2]} now' for x in ('20th', '21st', '22nd', '23rd', '31st')]
    assert cast._fill('{age}TH BIRTHDAY', {'age': 21}) == '21ST BIRTHDAY'
    assert cast._was_sent(line, [cast._fill(line, {'age': 21})]) and cast._was_sent(line, ['Happy 20th!! You are 20 now'])
    assert not cast._was_sent(line, ['Something else'])


def test_loading_a_thread_ahead_doesnt_mark_it_read(client, auth_headers, player):
    unread = lambda: client.get('/api/texts/', headers=auth_headers).get_json()['data']['unread']
    before = unread()
    assert before > 0
    ahead = client.get('/api/texts/mom/peek/', headers=auth_headers).get_json()['data']
    assert ahead['messages'] and unread() == before
    opened = client.get('/api/texts/mom/', headers=auth_headers).get_json()['data']
    assert [m['id'] for m in opened['messages']] == [m['id'] for m in ahead['messages']]
    assert opened['relationship'] == ahead['relationship'] and unread() < before
    assert client.get('/api/texts/partner/peek/', headers=auth_headers).status_code == 404   # nobody yet


def test_your_partners_thread_shows_the_score_from_your_story(client, auth_headers, player, user_id):
    from app.game import story
    story.mutate(user_id, lambda d: d.update(partner={'name': 'Amani', 'stage': 'dating', 'score': 73}))
    got = client.get('/api/texts/partner/', headers=auth_headers).get_json()['data']
    assert got['name'] == 'Amani' and got['relationship']['score'] == 73


def test_every_player_is_nudged_however_many_there_are(fake_supabase, monkeypatch):
    # The database returns 1,000 rows at most: player 1,001 never heard from the game.
    from jobs import week_ready_nudge as job
    sent, today, n = [], week_service._today().isoformat(), 1130
    monkeypatch.setattr(job.ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, supabase_client, user_notifications, notification_type: sent.extend(user_notifications) or {'success': len(user_notifications)}))
    monkeypatch.setattr('jobs.run_guard.claim_daily_run', lambda name: '2026-11-21')
    monkeypatch.setattr(job, 'variant', lambda uid: 'control')
    monkeypatch.setattr(job, '_message', lambda *a: ('t', 'b'))
    for i in range(n):
        uid = f'p{i:05}'
        fake_supabase.rows('profiles').append({'user_id': uid, 'expo_push_token': 'ExponentPushToken[x]'})
        fake_supabase.rows('player_game_clock').append({'user_id': uid, 'week': 2, 'banked_weeks': 1, 'bank_updated_on': today})
        # Two lives each. The last player is between lives.
        fake_supabase.rows('player_lives').extend({'id': f'{uid}-{k}', 'user_id': uid, 'start_age': 18, 'is_current': k == 1 and i != n - 1} for k in (0, 1))
    assert job.run_week_ready_nudge()['queued'] == n - 1
    assert {s['user_id'] for s in sent} == {f'p{i:05}' for i in range(n - 1)}


# --- a new player who never opens Phone ----------------------------------------------------------------

NEWBIE = '11111111-1111-4111-8111-111111111111'


def _quiet_week(week):
    return {'week': week, 'cards': [], 'totals': {'cash': 0, 'sanity': 0}, 'balance_after': 800, 'sanity_after': 70}


def _text(fake, body):
    return next(m for m in fake.rows('cast_messages') if m['body'] == body and not m['from_player'])


def test_the_welcome_texts_reach_the_phone_and_do_not_hold_up_jordan(fake_supabase):
    cast.ensure_intros(NEWBIE)
    assert all(m.get('push_due_at') for m in fake_supabase.rows('cast_messages'))
    # Something of his was already waiting behind his welcome.
    cast.send(NEWBIE, 'bestie', 'later question', week=1, replies=[cast._opt('a', 'ok', 'cool')])
    cast.react_to_week(NEWBIE, _quiet_week(1))
    ask = _text(fake_supabase, cast.WHO_ASK)
    assert not ask.get('held') and ask['push_due_at']
    assert _text(fake_supabase, cast.INTROS['bestie'][0])['replied_with'] == '_none'
    assert _text(fake_supabase, cast.INTROS['mom'][0])['replied_with'] is None        # hers still wants an answer
    cast.reply(NEWBIE, ask['id'], 'a')
    into = _text(fake_supabase, cast.INTO_ASK)
    assert not into.get('held') and _text(fake_supabase, 'later question')['held']    # one question at a time
    cast.reply(NEWBIE, into['id'], 'a')
    assert not _text(fake_supabase, 'later question')['held']


def test_jordan_does_not_interrupt_a_conversation(fake_supabase):
    cast.ensure_intros(NEWBIE)
    cast.reply(NEWBIE, _text(fake_supabase, cast.INTROS['bestie'][0])['id'], 'b')     # he asks something back
    cast.react_to_week(NEWBIE, _quiet_week(1))
    assert _text(fake_supabase, cast.WHO_ASK)['held']
