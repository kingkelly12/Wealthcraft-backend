"""Squads: create/join/leave, the weekly race and goal, settlement, the feed, and the week hook."""
import copy
import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.game import squads
from tests.conftest import make_token
from tests.test_week import _play_week

MONDAY = date(2026, 11, 23)


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=2))
    from app.services.push_notification_service import ExpoPushService
    pushes = []
    monkeypatch.setattr(ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, **kw: [pushes.append((n['user_id'], n['title'])) for n in kw['user_notifications']]
                                    and {'success': len(kw['user_notifications']), 'failed': 0, 'skipped': 0}))
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'net_worth': 1000,
                                           'monthly_income': 0, 'base_monthly_income': 0, 'credit_score': 650})
    balance['amount'] = Decimal('1000')
    from app.services.balance_service import BalanceService
    real_add = BalanceService.add_balance   # the in-memory wallet from the balance fixture

    def add_balance(uid, amount, reason, category='balance_adjustment'):
        fake_supabase.rows('_bonuses').append({'user_id': str(uid), 'amount': float(amount), 'category': category})
        return real_add(uid, amount, reason, category)
    monkeypatch.setattr(BalanceService, 'add_balance', staticmethod(add_balance))
    return pushes


def _bonus(fake, uid):
    """Cash bonus paid to a player by squad goals."""
    return sum(b['amount'] for b in fake.rows('_bonuses') if b['user_id'] == uid and b['category'] == 'squad_goal')


def _grow(fake, uid, amount=0, income=0):
    p = next(p for p in fake.rows('profiles') if p['user_id'] == uid)
    p['net_worth'] = float(p.get('net_worth') or 0) + amount
    p['monthly_income'] = float(p.get('monthly_income') or 0) + income


def _friend(fake, name='alex', net_worth=5000):
    uid = str(uuid.uuid4())
    fake.rows('profiles').append({'user_id': uid, 'username': name, 'sanity': 70, 'net_worth': net_worth})
    return uid, {'Authorization': f'Bearer {make_token(uid)}'}


def _profile(fake, uid):
    return next(p for p in fake.rows('profiles') if p['user_id'] == uid)


def _create(client, headers, name='The Broke Club', emoji='🍕'):
    res = client.post('/api/squads/', json={'name': name, 'emoji': emoji}, headers=headers)
    assert res.status_code == 200, res.get_json()
    return res.get_json()['data']['squad']


def test_no_squad_yet(client, auth_headers, player):
    data = client.get('/api/squads/', headers=auth_headers).get_json()['data']
    assert data['squad'] is None and data['max_members'] == 8 and '🔥' in data['reactions']


def test_create_join_and_one_squad_each(client, auth_headers, player, fake_supabase, user_id):
    squad = _create(client, auth_headers)
    assert squad['is_owner'] and len(squad['code']) == 6 and squad['emoji'] == '🍕'
    goal = squad['goal']
    assert goal['type']['key'] == 'net_worth' and goal['level']['key'] == 'steady' and goal['next'] is None
    assert goal['target'] == 1000 and goal['progress'] == 0 and goal['reward_cash'] == 500   # $1,000 per member
    assert goal['hit'] is False and goal['waiting_on'] == ['me'] and goal['members_total'] == 1
    assert client.post('/api/squads/', json={'name': 'Again'}, headers=auth_headers).get_json()['error'] == 'ALREADY_IN_SQUAD'


def test_name_rules(client, auth_headers, player):
    assert client.post('/api/squads/', json={'name': ' a '}, headers=auth_headers).get_json()['error'] == 'INVALID_NAME'
    squad = _create(client, auth_headers, name='  Night   Shift  ', emoji='not-an-emoji')
    assert squad['name'] == 'Night Shift' and squad['emoji'] == squads.EMOJIS[0]


def test_squad_full(client, auth_headers, player, fake_supabase, monkeypatch):
    monkeypatch.setattr(squads, 'MAX_MEMBERS', 2)
    squad = _create(client, auth_headers)
    _, a = _friend(fake_supabase, 'a')
    _, b = _friend(fake_supabase, 'b')
    assert client.post('/api/squads/join/', json={'code': squad['code']}, headers=a).status_code == 200
    assert client.post('/api/squads/join/', json={'code': squad['code']}, headers=b).get_json()['error'] == 'SQUAD_FULL'


def test_race_ranks_by_growth_not_net_worth(client, auth_headers, player, fake_supabase, user_id):
    squad = _create(client, auth_headers)
    rich, rh = _friend(fake_supabase, 'rich', net_worth=50000)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=rh)
    _profile(fake_supabase, user_id)['net_worth'] = 1600       # +600 this week
    _profile(fake_supabase, rich)['net_worth'] = 49800         # -200 this week
    members = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['members']
    assert [(m['username'], m['growth']) for m in members] == [('me', 600), ('rich', -200)]
    assert members[0]['is_me']


def test_goal_rewards_everyone_once_and_builds_a_streak(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    friend, fh = _friend(fake_supabase)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    receipt = {'cards': [], 'totals': {}}
    _grow(fake_supabase, user_id, 1500)
    out = squads.record_week(user_id, receipt)
    assert not out['goal_hit'] and out['target'] == 2000 and out['progress'] == 1500
    _grow(fake_supabase, friend, 600)
    out = squads.record_week(friend, receipt)
    assert out['just_hit'] and out['progress'] == 2100 and out['streak'] == 1 and out['reward_cash'] == 500
    assert _bonus(fake_supabase, user_id) == 500 and _bonus(fake_supabase, friend) == 500
    again = squads.record_week(user_id, receipt)
    assert again['goal_hit'] and not again['just_hit']
    assert _bonus(fake_supabase, user_id) == 500          # once a week
    assert any(f['kind'] == 'goal' and '$500 bonus' in f['body'] for f in fake_supabase.rows('squad_feed'))
    assert any(uid == user_id and '🎯' in title for uid, title in player)   # the other member got a push


def test_squad_hopping_cant_farm_the_reward(player, fake_supabase, user_id, client, auth_headers):
    a = _create(client, auth_headers, name='First')
    _grow(fake_supabase, user_id, 1000)
    assert squads.record_week(user_id, {'cards': []})['just_hit']
    assert _bonus(fake_supabase, user_id) == 500
    client.post('/api/squads/leave/', headers=auth_headers)
    # Postgres deletes a squad's member-weeks and feed with it (ON DELETE CASCADE); the fake doesn't.
    for table in ('squad_member_weeks', 'squad_feed'):
        fake_supabase.tables[table] = [r for r in fake_supabase.rows(table) if r['squad_id'] != a['id']]
    _create(client, auth_headers, name='Second')
    _grow(fake_supabase, user_id, 1000)
    out = squads.record_week(user_id, {'cards': []})
    assert out['just_hit'] and _bonus(fake_supabase, user_id) == 500
    assert a['id'] not in {s['id'] for s in fake_supabase.rows('squads')}   # the empty squad was deleted


def test_new_week_settles_mvp_and_streak(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    squad = _create(client, auth_headers)
    friend, fh = _friend(fake_supabase)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    _profile(fake_supabase, friend)['net_worth'] = 6900     # +1,900, the most
    _profile(fake_supabase, user_id)['net_worth'] = 1100    # +100: together the $2,000 goal
    for uid in (user_id, friend):
        squads.record_week(uid, {'cards': []})

    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=8))
    s = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']
    assert s['last_mvp']['username'] == 'alex' and s['last_mvp']['growth'] == 1900
    assert next(m for m in s['members'] if m['username'] == 'alex')['is_mvp']
    assert s['streak'] == 1 and s['goal']['played'] == 0 and s['goal']['progress'] == 0 and not s['goal']['hit']
    assert all(m['growth'] == 0 for m in s['members'])        # new baselines
    assert s['feed'][0]['kind'] == 'mvp'
    assert sum(1 for f in fake_supabase.rows('squad_feed') if f['kind'] == 'mvp') == 1
    client.get('/api/squads/', headers=fh)                    # settled once only
    assert sum(1 for f in fake_supabase.rows('squad_feed') if f['kind'] == 'mvp') == 1

    # A whole week without hitting the goal breaks the streak.
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=15))
    assert client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['streak'] == 0


def test_feed_posts_highlights_and_reactions(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    friend, fh = _friend(fake_supabase)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    squads.record_week(user_id, {
        'birthday': 21, 'month_summary': {'net': 1250},
        'cards': [{'title': 'Side hustle', 'icon': '🧾', 'choice': 'Take it', 'cash': 800}],
    })
    feed = client.get('/api/squads/', headers=fh).get_json()['data']['squad']['feed']
    mine = [f for f in feed if f['username'] == 'me' and f['kind'] in ('birthday', 'payday', 'swing')]
    assert [f['body'] for f in mine] == ['closed the month at +$1,250', 'turned 21']   # max 2: the swing didn't fit
    post = mine[0]['id']
    r = client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '🔥'}, headers=fh).get_json()['data']
    assert r == {'id': post, 'reactions': {'🔥': 1}, 'my_reaction': '🔥'}
    r = client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '💀'}, headers=fh).get_json()['data']
    assert r['reactions'] == {'💀': 1}
    r = client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '💀'}, headers=fh).get_json()['data']
    assert r['reactions'] == {} and r['my_reaction'] is None
    assert client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '🍆'}, headers=fh).status_code == 400
    outsider, oh = _friend(fake_supabase, 'stranger')
    assert client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '🔥'}, headers=oh).status_code == 404


def test_owner_leaving_hands_over_and_owner_can_remove(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    friend, fh = _friend(fake_supabase)
    other, oh = _friend(fake_supabase, 'sam')
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=oh)
    assert client.post(f'/api/squads/members/{other}/remove/', headers=fh).get_json()['error'] == 'NOT_OWNER'
    assert client.post('/api/squads/leave/', headers=auth_headers).get_json()['data']['squad'] is None
    s = client.get('/api/squads/', headers=fh).get_json()['data']['squad']
    assert s['is_owner'] and len(s['members']) == 2
    assert client.post(f'/api/squads/members/{other}/remove/', headers=fh).status_code == 200
    assert client.get('/api/squads/', headers=oh).get_json()['data']['squad'] is None
    assert fake_supabase.rows('notifications')[-1]['user_id'] == other


def test_invite_needs_a_follow_and_only_once(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    friend, _ = _friend(fake_supabase)
    post = lambda: client.post('/api/squads/invite/', json={'user_id': friend}, headers=auth_headers)
    assert post().get_json()['error'] == 'NOT_FOLLOWING'
    fake_supabase.rows('user_follows').append({'id': 'f1', 'follower_id': user_id, 'following_id': friend})
    assert post().status_code == 200
    note = fake_supabase.rows('notifications')[-1]
    assert note['user_id'] == friend and squad['code'] in note['message']
    assert player[-1] == (friend, "🍕 me invited you to The Broke Club")
    assert post().get_json()['error'] == 'ALREADY_INVITED'


def test_finishing_a_week_counts_for_the_squad(client, auth_headers, player, fake_supabase, user_id):
    _create(client, auth_headers)
    res = _play_week(client, auth_headers)
    assert res.status_code == 200, res.get_json()
    sq = res.get_json()['data']['receipt']['squad']
    assert sq['played'] == 1 and sq['target'] == 1000 and sq['goal_type'] == 'net_worth' and sq['name'] == 'The Broke Club'
    row = fake_supabase.rows('squad_member_weeks')[0]
    assert row['start_net_worth'] == 1000          # baseline taken before the first card


def test_week_without_a_squad_has_no_squad_block(client, auth_headers, player):
    res = _play_week(client, auth_headers)
    assert res.get_json()['data']['receipt']['squad'] is None


def test_new_life_resets_this_weeks_growth(player, fake_supabase, user_id, client, auth_headers):
    _create(client, auth_headers)
    squads.ensure_baseline(user_id)
    _profile(fake_supabase, user_id)['net_worth'] = 200
    squads.on_life_started(user_id, 2, 'Moved Out at 17', '🎒', reset=True)
    s = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']
    assert s['members'][0]['growth'] == 0
    assert s['feed'][0]['body'] == 'started life #2 as Moved Out at 17'


def test_only_the_owner_can_rename(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    _, fh = _friend(fake_supabase)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    assert client.put('/api/squads/', json={'name': 'Hijacked'}, headers=fh).get_json()['error'] == 'NOT_OWNER'
    assert client.put('/api/squads/', json={'name': 'x'}, headers=auth_headers).get_json()['error'] == 'INVALID_NAME'
    renamed = client.put('/api/squads/', json={'name': '  Night   Shift ', 'emoji': '🦈'}, headers=auth_headers).get_json()['data']['squad']
    assert (renamed['name'], renamed['emoji'], renamed['code']) == ('Night Shift', '🦈', squad['code'])
    assert client.get('/api/squads/', headers=fh).get_json()['data']['squad']['name'] == 'Night Shift'


# --- debugging pass ----------------------------------------------------------------------

def _two_player_squad(client, auth_headers, fake_supabase):
    squad = _create(client, auth_headers)
    friend, fh = _friend(fake_supabase)
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=fh)
    return squad, friend, fh


def test_mvp_is_judged_at_the_end_of_the_week_not_when_someone_looks(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    _, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    _profile(fake_supabase, friend)['net_worth'] = 5900     # +900 during the week
    _profile(fake_supabase, user_id)['net_worth'] = 1100    # +100 during the week
    for uid in (user_id, user_id, user_id, friend, friend, friend):
        squads.record_week(uid, {'cards': []})
    _profile(fake_supabase, user_id)['net_worth'] = 9000    # next week, before anyone opens the squad
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=8))
    s = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']
    assert s['last_mvp']['username'] == 'alex' and s['last_mvp']['growth'] == 900


def test_nobody_is_mvp_when_everyone_lost_money(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    _, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    _profile(fake_supabase, friend)['net_worth'] = 4000
    _profile(fake_supabase, user_id)['net_worth'] = 900
    squads.record_week(user_id, {'cards': []})
    squads.record_week(friend, {'cards': []})
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=8))
    assert client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['last_mvp'] is None


def test_goal_is_not_missed_when_the_last_two_weeks_finish_together(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    _, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    _grow(fake_supabase, user_id, 2500)                        # the money is there; neither has played yet
    real = squads._ensure_rows
    once = {'done': False}

    def ensure_then_friend_finishes_first(sid, uids, profiles, ws):
        rows = copy.deepcopy(real(sid, uids, profiles, ws))     # my snapshot (a real read): nobody has played
        if not once['done']:
            once['done'] = True
            assert not squads.record_week(friend, {'cards': []})['goal_hit']   # friend's week lands in between: I'm idle
        return rows
    monkeypatch.setattr(squads, '_ensure_rows', ensure_then_friend_finishes_first)

    out = squads.record_week(user_id, {'cards': []})            # my week: now both have played
    assert out['goal_hit'] and out['played'] == 2
    assert any(f['kind'] == 'goal' for f in fake_supabase.rows('squad_feed'))


def test_double_tap_reaction_does_not_500(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    _create(client, auth_headers)
    squads.record_week(user_id, {'birthday': 21, 'cards': []})
    post = fake_supabase.rows('squad_feed')[-1]['id']
    real_table = fake_supabase.table

    def table(name):
        q = real_table(name)
        if name != 'squad_reactions':
            return q
        real_insert = q.insert

        def insert(payload):
            class Raced:
                def execute(self_inner):
                    real_insert(payload).execute()                # the other tap's row landed first
                    raise Exception('duplicate key value violates unique constraint (23505)')
            return Raced()
        q.insert = insert
        return q
    monkeypatch.setattr(fake_supabase, 'table', table)
    r = client.post(f'/api/squads/feed/{post}/react/', json={'emoji': '🔥'}, headers=auth_headers)
    assert r.status_code == 200 and r.get_json()['data']['my_reaction'] == '🔥'


@pytest.mark.parametrize('path,method', [
    ('/api/squads/feed/not-a-uuid/react/', 'post'),
    ('/api/squads/members/not-a-uuid/remove/', 'post'),
])
def test_malformed_ids_are_client_errors_not_database_errors(player, fake_supabase, user_id, client, auth_headers, path, method):
    _create(client, auth_headers)
    fake_supabase.calls.clear()
    r = getattr(client, method)(path, json={'emoji': '🔥'}, headers=auth_headers)
    assert r.status_code in (400, 404)
    assert fake_supabase.calls == []     # rejected before any query (Postgres would 500 on a non-uuid)


def test_invite_to_a_malformed_or_unknown_player_is_a_client_error(player, fake_supabase, user_id, client, auth_headers):
    _create(client, auth_headers)
    r = client.post('/api/squads/invite/', json={'user_id': 'not-a-uuid'}, headers=auth_headers)
    assert r.status_code == 400
    ghost = str(uuid.uuid4())                                  # followed, but the account is gone
    fake_supabase.rows('user_follows').append({'id': 'f9', 'follower_id': user_id, 'following_id': ghost})
    r = client.post('/api/squads/invite/', json={'user_id': ghost}, headers=auth_headers)
    assert r.status_code == 404 and not [n for n in fake_supabase.rows('notifications') if n['user_id'] == ghost]


def test_invalid_badge_is_rejected_on_update_not_silently_replaced(player, fake_supabase, user_id, client, auth_headers):
    _create(client, auth_headers, emoji='🐺')
    for bad in ('🍆', ''):
        r = client.put('/api/squads/', json={'emoji': bad}, headers=auth_headers)
        assert r.status_code == 400 and r.get_json()['error'] == 'INVALID_EMOJI'
    assert client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['emoji'] == '🐺'


def test_old_feed_posts_are_pruned_when_the_week_settles(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    squad = _create(client, auth_headers)
    fake_supabase.rows('squad_feed').append({'id': 'old', 'squad_id': squad['id'], 'user_id': user_id, 'kind': 'payday',
                                             'emoji': '💸', 'body': 'ancient', 'created_at': '2026-01-05T00:00:00+00:00'})
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=8))
    client.get('/api/squads/', headers=auth_headers)
    assert 'old' not in {f['id'] for f in fake_supabase.rows('squad_feed')}
    assert fake_supabase.rows('squad_feed')                      # recent posts stay


# --- every member has to play ----------------------------------------------------------------

def test_one_player_cannot_carry_the_goal(player, fake_supabase, user_id, client, auth_headers):
    _, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    _grow(fake_supabase, user_id, 3000)
    out = squads.record_week(user_id, {'cards': []})
    assert out['progress'] >= out['target']                    # the money is there...
    assert not out['goal_hit'] and out['waiting_on'] == ['alex']   # ...but alex hasn't played
    assert _bonus(fake_supabase, user_id) == 0
    goal = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['goal']
    assert goal['hit'] is False and goal['waiting_on'] == ['alex'] and goal['members_played'] == 1 and goal['members_total'] == 2

    out = squads.record_week(friend, {'cards': []})            # alex's first week completes it
    assert out['just_hit'] and out['waiting_on'] == []
    assert _bonus(fake_supabase, user_id) == 500 and _bonus(fake_supabase, friend) == 500


def test_a_solo_squad_still_works(player, fake_supabase, user_id, client, auth_headers):
    _create(client, auth_headers)
    _grow(fake_supabase, user_id, 600)
    assert not squads.record_week(user_id, {'cards': []})['goal_hit']
    _grow(fake_supabase, user_id, 400)
    assert squads.record_week(user_id, {'cards': []})['just_hit']


def test_removing_the_idle_member_unblocks_the_goal(player, fake_supabase, user_id, client, auth_headers):
    _, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    _grow(fake_supabase, user_id, 1200)
    assert not squads.record_week(user_id, {'cards': []})['goal_hit']   # $1,200 of $2,000
    client.post(f'/api/squads/members/{friend}/remove/', headers=auth_headers)
    # Squad of one: target $1,000, already met. The remove itself pays it out (the squad screen checks).
    assert _bonus(fake_supabase, user_id) == 500
    out = squads.record_week(user_id, {'cards': []})
    assert out['goal_hit'] and out['target'] == 1000


def test_a_new_member_who_has_not_played_holds_up_a_goal_that_was_otherwise_met(player, fake_supabase, user_id, client, auth_headers):
    squad = _create(client, auth_headers)
    _grow(fake_supabase, user_id, 800)
    squads.record_week(user_id, {'cards': []})                 # $800 of $1,000
    newcomer, nh = _friend(fake_supabase, 'newbie')
    client.post('/api/squads/join/', json={'code': squad['code']}, headers=nh)
    _grow(fake_supabase, user_id, 1300)
    out = squads.record_week(user_id, {'cards': []})           # $2,100 of the new $2,000, but newbie is idle
    assert not out['goal_hit'] and out['target'] == 2000 and out['waiting_on'] == ['newbie']


def test_owner_picks_the_goal_and_it_starts_next_monday(player, fake_supabase, user_id, client, auth_headers, monkeypatch):
    squad, friend, fh = _two_player_squad(client, auth_headers, fake_supabase)
    goal = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']['goal']
    assert (goal['type']['key'], goal['level']['key'], goal['target'], goal['next']) == ('net_worth', 'steady', 2000, None)

    assert client.put('/api/squads/', json={'goal_type': 'income'}, headers=fh).get_json()['error'] == 'NOT_OWNER'
    assert client.put('/api/squads/', json={'goal_level': 'easy'}, headers=auth_headers).get_json()['error'] == 'INVALID_GOAL_LEVEL'
    assert client.put('/api/squads/', json={'goal_type': 'sanity'}, headers=auth_headers).get_json()['error'] == 'INVALID_GOAL_TYPE'

    # Lowering it doesn't help this week: the pick only starts next Monday.
    goal = client.put('/api/squads/', json={'goal_type': 'income', 'goal_level': 'chill'}, headers=auth_headers) \
        .get_json()['data']['squad']['goal']
    assert goal['type']['key'] == 'net_worth' and goal['target'] == 2000
    assert goal['next']['type']['key'] == 'income' and goal['next']['level']['key'] == 'chill'
    posts = [f for f in fake_supabase.rows('squad_feed') if f['kind'] == 'goal_level']
    assert len(posts) == 1 and 'Income' in posts[0]['body'] and '$250 bonus' in posts[0]['body']
    client.put('/api/squads/', json={'goal_level': 'chill'}, headers=auth_headers)    # same pick: no second post
    assert sum(1 for f in fake_supabase.rows('squad_feed') if f['kind'] == 'goal_level') == 1

    # Next week: raise the squad's income by $50/month each ($100 together), for a $250 bonus each.
    monkeypatch.setattr(squads, '_today', lambda: MONDAY + timedelta(days=8))
    goal = client.get('/api/squads/', headers=fh).get_json()['data']['squad']['goal']
    assert (goal['type']['key'], goal['level']['key'], goal['target'], goal['reward_cash']) == ('income', 'chill', 100, 250)
    for uid in (user_id, friend):
        assert not squads.record_week(uid, {'cards': []})['goal_hit']
    _grow(fake_supabase, user_id, income=60)
    _grow(fake_supabase, friend, 5000, income=50)              # net worth doesn't count this week
    # Income moves outside a game week (a rental, a new job): the squad screen pays it out.
    s = client.get('/api/squads/', headers=auth_headers).get_json()['data']['squad']
    assert s['goal']['hit'] and s['goal']['progress'] == 110
    assert _bonus(fake_supabase, user_id) == 250 and _bonus(fake_supabase, friend) == 250
    me = next(m for m in s['members'] if m['is_me'])
    assert me['goal_part'] == 60