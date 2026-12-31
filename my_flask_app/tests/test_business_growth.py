"""Growing a business (app/game/business_growth.py, business_stories.py): the comparison, staff, goals and the rival."""
import random
import string
import uuid
from decimal import Decimal

import pytest

from app.game import business as B, business_growth as G, business_lines as L, business_stories as W, cast, week_service
from tests.conftest import make_token

def auth_headers(uid):
    return {'Authorization': f'Bearer {make_token(uid)}'}


HID = '11111111-1111-4111-8111-111111111111'


@pytest.fixture
def shop(fake_supabase, user_id, balance, monkeypatch):
    """A minimart open since week 2, on week 40, with $50,000 in the bank."""
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    monkeypatch.setattr(G, 'refresh_figures', lambda uid: None)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'monthly_income': 0, 'base_monthly_income': 0})
    fake_supabase.rows('player_game_clock').append({'user_id': user_id, 'week': 40, 'banked_weeks': 5, 'bank_updated_on': week_service._today().isoformat()})
    fake_supabase.rows('assets').append({'name': 'Corner Minimart', 'monthly_income': 1300, 'risk_level': 'medium', 'category': 'business', 'price': 40000})
    fake_supabase.rows('user_assets').append({'id': HID, 'user_id': user_id, 'name': 'Corner Minimart', 'asset_type': 'business', 'quantity': 1,
                                              'months_held': 9, 'value': 41000, 'purchase_price': 40000})
    fake_supabase.rows('business_runs').append({'user_asset_id': HID, 'user_id': user_id, 'plan': {}, 'reputation': 66.0, 'next_fx': {}, 'texts_used': [],
                                                'since_week': 2, 'updated_at': 'then', 'growth': {}})
    balance['amount'] = Decimal('50000')
    return user_id


def _run(fake):
    return fake.rows('business_runs')[0]


def _grow(fake, **g):
    _run(fake)['growth'] = g


STAR = {'name': 'Faith', 'persona': 'saver', 'mood': 70, 'beat': 1, 'next': 999}
MANAGER = {'name': 'Leo', 'since': 5, 'star': False}
RIVAL = {'name': 'Penny & Co', 'strength': 55, 'since': 38, 'next': 999}


# --- the words ---------------------------------------------------------------------------------------

def test_every_part_of_every_story_reads_and_fits():
    fields = lambda t: {f for _, f, _, _ in string.Formatter().parse(t) if f}
    for key, p in W.PERSONAS.items():
        assert set(p) == {'about', *W.BEATS, 'stays', 'goes'}, key
        assert all(fields(p[b]) <= {'staff', 'biz'} for b in W.BEATS), key
    assert set(W.RIVALS) == set(L.KINDS) and all(len(set(n)) >= 5 for n in W.RIVALS.values())
    fill = {'staff': 'Wanjiku', 'biz': 'Corner Minimart', 'rival': 'Everything Else'}
    groups = [W.beat_replies(b) for b in W.BEATS] + [m['replies'] for m in (*W.RIVAL_ARRIVES, *W.RIVAL_MOVES)]
    for replies in groups:
        assert len(replies) == 2
        for r in replies:
            assert len(r['label'].format(**fill)) <= 30, r['label']
            assert r['response'] or r['fx'].get('chance') or r['fx']['grow'].get('stay')
        G._fill(replies, fill)
    before = str(W.RIVAL_MOVES)
    G._fill(W.RIVAL_MOVES[0]['replies'], fill)
    assert str(W.RIVAL_MOVES) == before      # filling in names never changes the originals


def test_a_text_for_one_kind_of_shop_only_reaches_that_shop():
    dog = next(t for t in L.TEXTS if t[0] == 'dog_loose')
    assert B._fits(dog, {'name': 'Dog Walking Crew', 'kind': 'service'}) and not B._fits(dog, {'name': 'Phone Repair Kiosk', 'kind': 'service'})


# --- does running it pay? ------------------------------------------------------------------------------

def test_an_untouched_business_matches_its_left_alone_twin(shop, fake_supabase):
    _run(fake_supabase)['reputation'] = 50.0
    for w in range(40, 46):
        line = B.settle_week(shop, w)[0]
        assert line['diff'] == 0 and not any('left it alone' in f for f in line['facts'])


def test_running_it_counts_plans_people_and_answers(shop, fake_supabase, balance, monkeypatch):
    monkeypatch.setattr(B, '_shock', lambda seed, band: sum(band) / 2)     # an ordinary week: in a sold-out one, extra customers add nothing
    _grow(fake_supabase, star=dict(STAR, mood=100), reply_cash=-20.0)
    line = B.settle_week(shop, 40)[0]
    row = fake_supabase.rows('business_weeks')[0]
    assert row['replies'] == -20 and line['diff'] == pytest.approx(row['profit'] - 20 - row['left_alone'], abs=0.01)
    assert line['diff'] > 0 and "more than if you'd left it alone" in line['facts'][0]
    assert _run(fake_supabase)['growth']['reply_cash'] == 0          # counted once
    assert float(balance['amount']) == pytest.approx(50000 + row['profit'], abs=0.01)


def test_the_weeks_causes_still_add_up_with_a_team(shop, fake_supabase):
    _grow(fake_supabase, star=STAR, manager=MANAGER, rival=dict(RIVAL), **{'raise': 0.07})
    B.settle_week(shop, 40)
    row = fake_supabase.rows('business_weeks')[0]
    h = G._find(shop, HID)[0]
    fixed = B.fixed_costs(h['kind'], h['season'], h['risk'])
    g = G.of({'growth': {'star': STAR, 'manager': MANAGER, 'rival': RIVAL, 'raise': 0.07}})
    base, steps = B.explain(h, row['plan'], B.drivers(shop, h, 40), 66.0, {}, fixed, G.effects(g))
    paid = sum(c for _, _, c in G.effects(g)) * h['p0']
    assert (base + sum(v for _, v in steps)) * B._r0(h) - paid == pytest.approx(row['profit'], abs=0.02)
    assert row['revenue'] - row['goods'] - row['waste'] - row['wages'] - row['overheads'] - row['marketing'] - row['events'] == pytest.approx(row['profit'], abs=0.05)


def _weeks(diffs, alone=300.0):
    return [{'week': i, 'profit': alone + d, 'left_alone': alone, 'replies': 0, 'sanity': 0} for i, d in enumerate(diffs, 1)]


def test_the_verdict_is_honest_both_ways(shop):
    h = G._find(shop, HID)[0]
    assert G.compare(h, _weeks([50] * 3))['state'] == 'early'
    better = G.compare(h, _weeks([30] * 8))
    assert better['state'] == 'better' and better['diff'] == 240 and '$240 more' in better['verdict']
    worse = G.compare(h, _weeks([-30] * 8))
    assert worse['state'] == 'worse' and 'Leaving it alone would have made $240 more' in worse['verdict']
    assert G.compare(h, _weeks([1, -1] * 4))['state'] == 'same'
    assert G.compare(h, _weeks([5] * 30))['weeks'] == G.TRACK_WEEKS
    old = [{k: v for k, v in r.items() if k != 'left_alone'} for r in _weeks([9] * 8)]     # from before it was measured
    assert G.compare(h, old)['weeks'] == 0


@pytest.mark.parametrize('kind', list(L.KINDS))
def test_running_it_well_is_worth_doing_and_a_manager_pays_for_themselves(kind):
    good = G.usual_gain(kind, kind, 'medium')
    assert 1.01 <= good <= 1.3
    assert good < G.usual_gain(kind, kind, 'medium', True) <= good + 0.2


def test_payday_says_what_leaving_it_alone_would_have_made(shop, fake_supabase):
    _grow(fake_supabase, star=dict(STAR, mood=100))
    for w in range(40, 44):
        B.settle_week(shop, w)
    assert 'left alone it would have made ~$' in B.for_month(shop, 43)[0][1]


def test_a_week_is_still_paid_before_the_database_change(shop, fake_supabase, monkeypatch):
    real = fake_supabase.table

    def table(name):
        t = real(name)
        if name == 'business_weeks':
            insert = t.insert
            def checked(rows):
                if any('left_alone' in r for r in rows):
                    raise RuntimeError("Could not find the 'left_alone' column of 'business_weeks'")
                return insert(rows)
            t.insert = checked
        return t
    monkeypatch.setattr(fake_supabase, 'table', table)
    assert B.settle_week(shop, 40)[0]['amount'] != 0 and len(fake_supabase.rows('business_weeks')) == 1


# --- goals ----------------------------------------------------------------------------------------------

def test_the_ladder_from_manager_to_sale(client, shop, fake_supabase, balance):
    h = auth_headers(shop)
    call = lambda path='': client.post(f'/api/business/{HID}/{path}', headers=h)
    assert call('branch/').get_json()['error'] == 'NOT_READY'

    r = call('manager/')
    assert r.status_code == 200, r.get_json()
    b = r.get_json()['data']['businesses'][0]
    assert b['manager'] and balance['amount'] == Decimal('50000') - Decimal(str(b['goals'][0]['cost']))
    assert call('manager/').status_code == 409                       # hired once, paid once

    assert call('branch/').get_json()['error'] == 'NOT_READY'        # too soon after the manager
    _run(fake_supabase)['growth']['manager']['since'] = 20
    before = balance['amount']
    b = call('branch/').get_json()['data']['businesses'][0]
    assert before - balance['amount'] == 20000 and b['branches'] == 2 and b['building'] == G.BRANCH_BUILD
    ua = fake_supabase.rows('user_assets')[0]
    assert ua['value'] == 61000 and ua['purchase_price'] == 60000    # it's part of what it's worth

    assert G.of_player(shop)[HID] == (1, 1.0)                        # not open yet, nothing proved
    fake_supabase.rows('player_game_clock')[0]['week'] = 40 + G.SELL_AFTER
    size, factor = G.of_player(shop)[HID]
    assert size == 1.6 and 1.1 < factor <= G.SELL_MAX
    held = client.get('/api/assets/user/', headers=h).get_json()['data'][0]
    assert held['income']['income_monthly'] == 2080 and held['sells_for'] == pytest.approx(61000 * factor)


def test_a_grown_business_sells_for_more_than_its_value(client, shop, fake_supabase, balance, monkeypatch):
    from app.routes import asset_routes
    monkeypatch.setattr(asset_routes, 'enforce_mission_constraints', lambda *a, **k: None)
    _grow(fake_supabase, manager=MANAGER, branches=[20])
    factor = G.of_player(shop)[HID][1]
    r = client.post(f'/api/assets/sell/{HID}/', json={}, headers=auth_headers(shop)).get_json()
    assert r['success'] and r['sale_value'] == pytest.approx(41000 * factor, abs=0.01) and factor > 1.1


def test_no_money_no_manager_and_never_another_players(client, shop, fake_supabase, balance):
    balance['amount'] = Decimal('5')
    assert client.post(f'/api/business/{HID}/manager/', headers=auth_headers(shop)).get_json()['error'] == 'INSUFFICIENT_FUNDS'
    assert not _run(fake_supabase)['growth'].get('manager')
    assert client.post(f'/api/business/{HID}/manager/', headers=auth_headers(str(uuid.uuid4()))).status_code == 404


def test_money_comes_back_when_the_change_loses_a_race(shop, fake_supabase, balance, monkeypatch):
    monkeypatch.setattr(G, 'change', lambda *a, **k: None)
    with pytest.raises(B.BusinessError):
        G.hire_manager(shop, HID)
    assert balance['amount'] == 50000


def test_the_manager_sets_the_plan_unless_you_do(shop, fake_supabase):
    _grow(fake_supabase, manager=MANAGER)
    card = B.run_card(shop, 40)['businesses'][0]
    h = G._find(shop, HID)[0]
    best = G.best_plan('shop', B._look(shop, h, 40) * (1 + G.MANAGER_DEMAND), 66.0, B.fixed_costs('shop', 'shop', 'medium'))
    assert {lv['key']: lv['value'] for lv in card['levers']} == best and card['manager'] == 'Leo'
    other = 'low' if best['price'] != 'low' else 'high'
    B.apply_plan(shop, {HID: {'price': other}}, 40)
    B.settle_week(shop, 40)
    assert fake_supabase.rows('business_weeks')[0]['plan'] == {**best, 'price': other}
    B.settle_week(shop, 41)                                          # the manager is back
    look = B._look(shop, h, 41) * (1 + G.MANAGER_DEMAND)
    rep = fake_supabase.rows('business_weeks')[0]['reputation']
    assert fake_supabase.rows('business_weeks')[1]['plan'] == G.best_plan('shop', look, rep, B.fixed_costs('shop', 'shop', 'medium'))


# --- your people -----------------------------------------------------------------------------------------

def _last_text(fake):
    return [m for m in fake.rows('cast_messages') if m.get('replies')][-1]


def _tell(shop, fake, beat, week=40):
    _grow(fake, star=dict(STAR, beat=W.BEATS.index(beat), next=week))
    assert B.after_week(shop, week) == 1
    return _last_text(fake)


def test_a_raise_costs_every_week_and_lifts_their_mood(shop, fake_supabase):
    msg = _tell(shop, fake_supabase, 'raise')
    assert 'Faith, your shop assistant' in msg['body']
    cast.reply(shop, msg['id'], 'a')
    g = _run(fake_supabase)['growth']
    assert g['star']['mood'] == 90 and g['raise'] == 0.03 and g['active'] == 40


def test_not_matching_an_offer_depends_on_how_happy_they_were(shop, fake_supabase, monkeypatch):
    monkeypatch.setattr(G.random.Random, 'random', lambda self: 0.5)
    msg = _tell(shop, fake_supabase, 'offer')
    cast.reply(shop, msg['id'], 'b')
    assert _run(fake_supabase)['growth']['star']['name'] == 'Faith'
    msg = _tell(shop, fake_supabase, 'offer')
    _run(fake_supabase)['growth']['star']['mood'] = 20
    _run(fake_supabase)['growth']['raise'] = 0.07
    cast.reply(shop, msg['id'], 'b')
    g = _run(fake_supabase)['growth']
    assert g['star'] is None and g['raise'] == 0 and 'Faith' in g['gone']
    assert any('Faith: ' in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_a_manager_you_let_go_takes_their_raise_with_them(client, shop, fake_supabase):
    _grow(fake_supabase, star=dict(STAR), manager={'name': 'Faith', 'since': 20, 'star': True}, **{'raise': 0.07})
    assert client.post(f'/api/business/{HID}/manager/leave/', headers=auth_headers(shop)).status_code == 200
    g = _run(fake_supabase)['growth']
    assert g['star'] is None and not g.get('manager') and g['raise'] == 0 and g['gone'] == ['Faith'] and G.effects(g) == []
    # A manager from outside: your best worker is still there, on the pay you agreed.
    _grow(fake_supabase, star=dict(STAR), manager=dict(MANAGER), **{'raise': 0.07})
    client.post(f'/api/business/{HID}/manager/leave/', headers=auth_headers(shop))
    g = _run(fake_supabase)['growth']
    assert g['star']['name'] == 'Faith' and g['raise'] == 0.07 and g['gone'] == ['Leo']


def _dealt(fake, uid, chosen=None):
    card = {**B.run_card(uid, 40), 'id': 'w40c1', 'chosen': chosen, 'result': None}
    fake.rows('player_weeks').append({'id': 'pw', 'user_id': uid, 'week': 40, 'cards': [card], 'version': 0, 'status': 'open'})
    return lambda: fake.rows('player_weeks')[0]['cards'][0]


def test_this_weeks_card_follows_a_manager_who_comes_or_goes(client, shop, fake_supabase, balance):
    card = _dealt(fake_supabase, shop)
    assert card()['choices'][0]['label'] == 'Same as last week' and not card()['businesses'][0]['manager']
    assert client.post(f'/api/business/{HID}/manager/', headers=auth_headers(shop)).status_code == 200
    name = _run(fake_supabase)['growth']['manager']['name']
    assert card()['businesses'][0]['manager'] == name and card()['choices'][0]['label'] == f'Leave it to {name}'
    assert name in card()['body'] and card()['id'] == 'w40c1' and card()['chosen'] is None
    client.post(f'/api/business/{HID}/manager/leave/', headers=auth_headers(shop))
    assert card()['choices'][0]['label'] == 'Same as last week' and not card()['businesses'][0]['manager']


def test_a_card_already_played_stays_as_it_was(client, shop, fake_supabase, balance):
    card = _dealt(fake_supabase, shop, chosen='left')
    client.post(f'/api/business/{HID}/manager/', headers=auth_headers(shop))
    assert card()['choices'][0]['label'] == 'Same as last week' and card()['chosen'] == 'left'


def test_promoting_by_text_refreshes_the_card_too(shop, fake_supabase, balance):
    card = _dealt(fake_supabase, shop)
    msg = _tell(shop, fake_supabase, 'lead')
    cast.reply(shop, msg['id'], 'a')
    assert card()['businesses'][0]['manager'] == 'Faith' and card()['choices'][0]['label'] == 'Leave it to Faith'


def test_promoting_your_best_worker_makes_them_manager_and_they_stay(shop, fake_supabase, balance):
    msg = _tell(shop, fake_supabase, 'lead')
    cast.reply(shop, msg['id'], 'a')
    g = _run(fake_supabase)['growth']
    assert g['manager'] == {'name': 'Faith', 'since': 40, 'star': True} and balance['amount'] == 50000 - 300
    assert g['reply_cash'] == 0                                      # growing isn't part of the comparison
    for w in range(41, 90):
        G.advance(shop, G._find(shop, HID)[0], w)
    assert _run(fake_supabase)['growth']['star']['name'] == 'Faith'


def test_a_text_about_a_business_you_sold_costs_nothing(client, shop, fake_supabase, balance):
    msg = _tell(shop, fake_supabase, 'lead')
    other = '22222222-2222-4222-8222-222222222222'
    fake_supabase.rows('user_assets').append(dict(fake_supabase.rows('user_assets')[0], id=other))
    ask = lambda id_, hid, held: fake_supabase.rows('cast_messages').append(dict(
        msg, id=id_, held=held, body=id_, replied_with=None, replies=[dict(o, fx=dict(o['fx'], holding=hid)) for o in msg['replies']]))
    ask('held-sold', HID, True)
    ask('held-other', other, True)
    sold = client.post(f'/api/assets/sell/{HID}/', json={}, headers=auth_headers(shop))
    assert sold.status_code == 200, sold.get_json()
    left = {m['id']: m for m in fake_supabase.rows('cast_messages')}
    assert left[msg['id']]['replied_with'] == '_none' and 'held-sold' not in left
    assert left['held-other']['replied_with'] is None and not left['held-other']['held']      # its turn now
    # However it went (not only by a sale): answering is refused before any money moves.
    before = balance['amount']
    fake_supabase.rows('user_assets').clear()
    with pytest.raises(cast.CastError):
        cast.reply(shop, 'held-other', 'a')
    assert balance['amount'] == before and left['held-other']['replied_with'] == '_none'


def test_a_new_manager_does_not_open_another_business_early(client, shop, fake_supabase, balance):
    _dealt(fake_supabase, shop)
    fake_supabase.rows('user_assets').append(dict(fake_supabase.rows('user_assets')[0], id='22222222-2222-4222-8222-222222222222', months_held=0))
    client.post(f'/api/business/{HID}/manager/', headers=auth_headers(shop))
    assert {r['user_asset_id'][:1]: r['since_week'] for r in fake_supabase.rows('business_runs')} == {'1': 2, '2': 41}


def test_there_is_always_an_answer_about_staying(shop, fake_supabase):
    msg = _tell(shop, fake_supabase, 'offer')
    _run(fake_supabase)['growth']['manager'] = {'name': 'Faith', 'since': 40, 'star': True}
    cast.reply(shop, msg['id'], 'b')
    assert any(m['body'] == 'Faith: ' + W.PERSONAS['saver']['stays'] for m in fake_supabase.rows('cast_messages'))
    assert _run(fake_supabase)['growth']['star']['name'] == 'Faith'
    msg = _tell(shop, fake_supabase, 'offer')
    _run(fake_supabase)['growth']['star'] = None
    cast.reply(shop, msg['id'], 'b')
    assert any(m['body'] == 'Faith: ' + G.GONE_ALREADY for m in fake_supabase.rows('cast_messages'))


def test_your_income_is_worked_out_again_when_a_branch_opens(shop, fake_supabase, monkeypatch):
    done = []
    monkeypatch.setattr(G, 'refresh_figures', done.append)
    _grow(fake_supabase, manager=dict(MANAGER), branches=[38])
    B.after_week(shop, 39)
    assert not done
    B.after_week(shop, 40)              # week 41 starts, and it opens
    assert done == [shop]


def test_a_late_promotion_is_refunded(shop, fake_supabase, balance):
    msg = _tell(shop, fake_supabase, 'lead')
    _run(fake_supabase)['growth']['manager'] = dict(MANAGER)
    cast.reply(shop, msg['id'], 'a')
    assert balance['amount'] == 50000 and _run(fake_supabase)['growth']['manager']['name'] == 'Leo'


def test_goodbye_ends_their_story_and_somebody_new_turns_up(shop, fake_supabase):
    _tell(shop, fake_supabase, 'bye')
    assert _run(fake_supabase)['growth']['star'] is None
    h = G._find(shop, HID)[0]
    for w in range(41, 50):
        G.advance(shop, h, w)
    star = _run(fake_supabase)['growth']['star']
    assert star and star['name'] != 'Faith'


def test_a_story_waits_while_the_inbox_is_full(shop, fake_supabase, monkeypatch):
    monkeypatch.setattr(cast, '_queue_full', lambda *a: True)
    _grow(fake_supabase, star=dict(STAR, beat=1, next=40))
    B.after_week(shop, 40)
    assert _run(fake_supabase)['growth']['star']['beat'] == 1


# --- the rival --------------------------------------------------------------------------------------------

def test_a_rival_only_bothers_someone_who_runs_the_place(shop, fake_supabase):
    h = G._find(shop, HID)[0]
    for w in range(40, 120):
        G.advance(shop, h, w)
    assert not _run(fake_supabase)['growth'].get('rival')
    for w in range(120, 200):
        _run(fake_supabase)['growth']['active'] = w
        G.advance(shop, h, w)
    assert _run(fake_supabase)['growth'].get('rival') or _run(fake_supabase)['growth'].get('rival_next')


def test_a_rival_costs_customers_until_it_is_beaten(shop, fake_supabase, monkeypatch):
    monkeypatch.setattr(B, 'drivers', lambda *a: {'season': 1.0, 'month': 1.0, 'week': 1.0})   # an ordinary week: only the biggest reasons are shown
    _grow(fake_supabase, rival=dict(RIVAL, strength=2.0))
    B.settle_week(shop, 40)
    assert any(c['key'] == 'rival' and c['amount'] < 0 for c in fake_supabase.rows('business_weeks')[0]['causes'])
    _grow(fake_supabase, rival=dict(RIVAL, strength=0.0))
    assert B.after_week(shop, 40) == 1
    run = _run(fake_supabase)
    assert run['growth']['rival'] is None and run['growth']['beaten'] == 1 and len(run['next_fx']['demand']) == 10


def test_buying_a_rival_out(client, shop, fake_supabase, balance):
    _grow(fake_supabase, rival=dict(RIVAL))
    buy = lambda: client.post(f'/api/business/{HID}/rival/', headers=auth_headers(shop))
    assert buy().get_json()['error'] == 'NOT_READY'
    _run(fake_supabase)['growth']['rival']['strength'] = 40
    b = buy().get_json()['data']['businesses'][0]
    assert balance['amount'] == 50000 - 4800 and b['rival'] is None and b['usual_profit'] == pytest.approx(330)
    assert buy().get_json()['error'] == 'NO_RIVAL' and balance['amount'] == 50000 - 4800


def test_two_years_of_play_tell_a_varied_story(shop, fake_supabase, balance):
    """Every text answered at random for two years: nothing breaks, no text comes back soon, and the stories move on."""
    balance['amount'] = Decimal('1000000')
    rng, heads = random.Random(4), []
    for w in range(40, 144):
        fake_supabase.rows('player_game_clock')[0]['week'] = w
        B.run_card(shop, w)
        B.settle_week(shop, w)
        B.after_week(shop, w)
        for m in [m for m in fake_supabase.rows('cast_messages') if m.get('replies') and not m.get('replied_with')]:
            heads.append(m['body'])
            cast.reply(shop, m['id'], rng.choice('ab'))
    assert len(heads) >= 50
    everyday = [b.split('\n')[1] for b in heads]
    for i, b in enumerate(everyday):
        assert b not in everyday[max(0, i - 20):i], b
    g = _run(fake_supabase)['growth']
    assert g.get('gone') or g.get('manager')
    assert G.state(shop)['businesses'][0]['compare']['weeks'] == G.TRACK_WEEKS


# --- handing it over -------------------------------------------------------------------------------------

def _hand(client, uid, on, hid=HID):
    return client.post(f'/api/business/{hid}/manager/runs/', json={'on': on}, headers=auth_headers(uid))


def test_a_business_handed_over_leaves_the_weekly_card(client, shop, fake_supabase):
    assert _hand(client, shop, True).status_code == 409          # nobody to hand it to
    _grow(fake_supabase, manager=dict(MANAGER))
    for bad in (None, 'yes', 1):
        assert _hand(client, shop, bad).status_code == 400
    assert B.run_card(shop, 40)
    out = _hand(client, shop, True).get_json()['data']['businesses'][0]['manager']
    assert out['runs'] and out['pay'] == out['pay_if']['runs'] > out['pay_if']['helps']
    assert B.run_card(shop, 41) is None
    # Another one you still run: the card is about that one only.
    other = '22222222-2222-4222-8222-222222222222'
    fake_supabase.rows('user_assets').append(dict(fake_supabase.rows('user_assets')[0], id=other))
    assert [r['id'] for r in B.run_card(shop, 41)['businesses']] == [other]
    out = _hand(client, shop, False).get_json()['data']['businesses'][0]['manager']
    assert not out['runs'] and out['pay'] == out['pay_if']['helps']
    assert len(B.run_card(shop, 41)['businesses']) == 2


def test_the_deck_gets_an_ordinary_card_instead(client, shop, fake_supabase):
    _grow(fake_supabase, manager={**MANAGER, 'runs': True})
    cards = week_service.build_deck(shop, 41)
    assert not [c for c in cards if c['kind'] == 'business'] and len(cards) == week_service.CARDS_PER_WEEK


def test_a_card_already_dealt_stays_as_the_last_one(client, shop, fake_supabase):
    _grow(fake_supabase, manager=dict(MANAGER))
    card = _dealt(fake_supabase, shop)
    _hand(client, shop, True)
    assert 'last card' in card()['body'] and card()['choices'][0]['label'] == 'Leave it to Leo' and card()['businesses']


def test_the_week_still_runs_and_shows_on_the_receipt(shop, fake_supabase):
    _grow(fake_supabase, manager=dict(MANAGER))
    h = B.holdings(shop)[0]
    helps, _ = B._work_out(shop, dict(h), _run(fake_supabase), 40)
    _grow(fake_supabase, manager={**MANAGER, 'runs': True})
    alone, _ = B._work_out(shop, dict(h), _run(fake_supabase), 40)
    assert alone['plan'] == helps['plan']
    assert round(helps['profit'] - alone['profit'], 1) == round((G.RUNS_WAGE - G.MANAGER_WAGE) * h['p0'], 1)
    line = B.settle_week(shop, 40)[0]
    assert line['amount'] == alone['profit'] and line['causes']


def test_only_the_big_moments_reach_you(client, shop, fake_supabase):
    texts = lambda: [m for m in fake_supabase.rows('cast_messages') if not m['from_player']]
    _grow(fake_supabase, manager={**MANAGER, 'runs': True}, star={**STAR, 'beat': 4}, rival_next=999)
    for week in range(40, 60):
        B.after_week(shop, week)
    assert not texts()
    # A rival's moves and small talk are the manager's; the story still moves on.
    _grow(fake_supabase, manager={**MANAGER, 'runs': True}, star={**STAR, 'beat': 0, 'next': 40}, rival_next=999)
    B.after_week(shop, 40)
    assert not texts() and _run(fake_supabase)['growth']['star']['beat'] == 1
    _grow(fake_supabase, manager={**MANAGER, 'runs': True}, rival={**RIVAL, 'next': 40}, star=dict(STAR))
    B.after_week(shop, 40)
    assert not texts() and _run(fake_supabase)['growth']['rival']['next'] > 40
    # Your best worker has another offer: that one is yours.
    _grow(fake_supabase, manager={**MANAGER, 'runs': True}, star={**STAR, 'beat': 2, 'next': 40}, rival_next=999)
    B.after_week(shop, 40)
    assert len(texts()) == 1 and texts()[0]['replies']


def test_handing_over_closes_the_everyday_questions_only(client, shop, fake_supabase):
    offer = _tell(shop, fake_supabase, 'offer')
    everyday = dict(offer, id='everyday', replies=[{**o, 'fx': {k: v for k, v in o['fx'].items() if k not in ('grow', 'big')}} for o in offer['replies']])
    raise_ = dict(everyday, id='raise', held=True, replies=[{**o, 'fx': {k: v for k, v in o['fx'].items() if k != 'big'}} for o in offer['replies']])
    fake_supabase.rows('cast_messages').extend([everyday, raise_])
    _run(fake_supabase)['growth']['manager'] = dict(MANAGER)
    assert _hand(client, shop, True).status_code == 200
    left = {m['id']: m for m in fake_supabase.rows('cast_messages')}
    assert left['everyday']['replied_with'] == '_none' and left[offer['id']]['replied_with'] is None
    assert 'raise' not in left          # a pay rise waiting its turn never arrives


def test_only_a_rival_opening_and_an_offer_are_big(shop, fake_supabase):
    h, run = B.holdings(shop)[0], {'since_week': 2}
    big = {}
    for i, beat in enumerate(W.BEATS):
        g = {'star': {**STAR, 'beat': i, 'next': 40}, 'rival_next': 999}
        big[beat] = {bool(r['fx'].get('big')) for r in G.next_text(g, h, run, 40)[2] or []}
    assert big['offer'] == {True} and all(big[b] <= {False} for b in W.BEATS if b != 'offer')
    assert not any(r['fx'].get('big') for r in G.next_text({'rival': {**RIVAL, 'next': 40}}, h, run, 40)[2])
    opened = next(t for t in (G.next_text({'manager': dict(MANAGER)}, h, run, w) for w in range(40, 400)) if t)
    assert all(r['fx']['big'] for r in opened[2])


def test_each_is_judged_on_their_own_weeks(client, shop, fake_supabase):
    _grow(fake_supabase, manager=dict(MANAGER))
    add = lambda weeks, profit: fake_supabase.rows('business_weeks').extend(
        {'user_asset_id': HID, 'user_id': shop, 'week': w, 'profit': profit, 'replies': 0, 'left_alone': 300.0, 'sanity': 0} for w in weeks)
    seen = lambda out: out.get_json()['data']['businesses'][0]
    add(range(30, 40), 200.0)
    b = seen(_hand(client, shop, True))
    assert b['compare']['state'] == 'early' and 'Leo makes about' in b['compare']['verdict'] and b['history'] == []
    # Straight back in the same week: nothing changed hands.
    b = seen(_hand(client, shop, False))
    assert b['compare']['state'] == 'worse' and b['compare']['weeks'] == len(b['history']) == 10
    _hand(client, shop, True)
    assert seen(_hand(client, shop, True))['compare']['weeks'] == 0        # said twice, changed once
    add(range(40, 45), 350.0)
    fake_supabase.rows('player_game_clock')[0]['week'] = 45
    b = G.state(shop)['businesses'][0]
    assert b['compare']['verdict'].startswith('Leaving it to Leo pays: $250') and len(b['history']) == 5
    b = seen(client.post(f'/api/business/{HID}/manager/leave/', headers=auth_headers(shop)))
    assert b['compare']['state'] == 'early' and 'Leo' not in b['compare']['verdict']


def test_the_ones_you_run_keep_their_texts(shop, fake_supabase):
    base = fake_supabase.rows('user_assets')[0]
    for _ in range(5):
        x = str(uuid.uuid4())
        fake_supabase.rows('user_assets').append(dict(base, id=x))
        fake_supabase.rows('business_runs').append(dict(_run(fake_supabase), user_asset_id=x,
                                                        growth={'manager': {**MANAGER, 'runs': True}, 'star': dict(STAR), 'rival_next': 999}))
    _grow(fake_supabase, star=dict(STAR), rival_next=999)
    for week in range(40, 60):
        fake_supabase.rows('cast_messages').clear()
        assert B.after_week(shop, week) == 1


def test_letting_them_go_brings_the_card_back(client, shop, fake_supabase, balance):
    _grow(fake_supabase, manager={**MANAGER, 'runs': True})
    client.post(f'/api/business/{HID}/manager/leave/', headers=auth_headers(shop))
    assert B.run_card(shop, 41)
    _grow(fake_supabase)
    client.post(f'/api/business/{HID}/manager/', headers=auth_headers(shop))
    assert not G.runs_alone(_run(fake_supabase)['growth'])          # a new manager starts by helping


@pytest.mark.parametrize('kind', list(L.KINDS))
def test_handing_over_beats_neglect_but_not_a_good_owner(kind):
    helped = G.usual_gain(kind, kind, 'medium', True)
    assert 1.02 < helped - (G.RUNS_WAGE - G.MANAGER_WAGE) < helped


# --- cleared texts and this week's card ----------------------------------------------------------------

@pytest.mark.parametrize('how', ['hand over', 'sell'])
def test_a_cleared_text_is_not_unread_and_never_pushed(client, shop, fake_supabase, how):
    from datetime import datetime, timedelta, timezone
    from jobs import cast_pushes
    _grow(fake_supabase, star=dict(STAR), rival_next=999)
    assert B.after_week(shop, 40) == 1
    msg = fake_supabase.rows('cast_messages')[0]
    assert msg['push_due_at'] and cast.unread_count(shop) == 1
    _run(fake_supabase)['growth']['manager'] = dict(MANAGER)
    out = _hand(client, shop, True) if how == 'hand over' else client.post(f'/api/assets/sell/{HID}/', json={}, headers=auth_headers(shop))
    assert out.status_code == 200
    assert msg['replied_with'] == '_none' and cast.unread_count(shop) == 0
    assert cast_pushes.run_cast_pushes(datetime.now(timezone.utc) + timedelta(hours=2))['queued'] == 0


def test_this_weeks_card_follows_a_sale(client, shop, fake_supabase, balance):
    other = '22222222-2222-4222-8222-222222222222'
    fake_supabase.rows('user_assets').append(dict(fake_supabase.rows('user_assets')[0], id=other))
    card = _dealt(fake_supabase, shop)
    sell = lambda hid: client.post(f'/api/assets/sell/{hid}/', json={}, headers=auth_headers(shop))
    assert len(card()['businesses']) == 2 and sell(HID).status_code == 200
    assert [r['id'] for r in card()['businesses']] == [other] and card()['title'] == 'Run your Corner Minimart'
    assert sell(other).status_code == 200
    assert card()['businesses'] == [] and card()['kind'] == 'business' and card()['id'] == 'w40c1' and card()['title'] == 'Nothing to run this week'
    assert week_service.choose(shop, 'w40c1', 'left')['card']['chosen'] == 'left'       # and it can still be played
    assert B.run_card(shop, 41) is None


def test_this_weeks_card_follows_a_branch_and_a_bought_out_rival(client, shop, fake_supabase, balance):
    _grow(fake_supabase, manager=dict(MANAGER), rival={**RIVAL, 'strength': 10})
    card = _dealt(fake_supabase, shop)
    assert card()['businesses'][0]['next_goal']['title'] == 'Open a second branch' and card()['businesses'][0]['rival']
    assert client.post(f'/api/business/{HID}/branch/', headers=auth_headers(shop)).status_code == 200
    assert card()['businesses'][0]['next_goal']['title'] == 'Open a third branch'
    assert client.post(f'/api/business/{HID}/rival/', headers=auth_headers(shop)).status_code == 200
    assert not card()['businesses'][0]['rival']
