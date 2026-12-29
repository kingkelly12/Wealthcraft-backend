"""Taking a startup public (app/game/listing.py)."""
import random
from datetime import datetime, timedelta, timezone

import pytest

from app.game import backers as B, listing as P, rich_list, startup as S, startup_engine as E
from tests.test_backers import g  # noqa: F401  (the founder, the friends and their wallets)

REAL = E.first_day


@pytest.fixture
def p(g, monkeypatch):  # noqa: F811
    """A company with two backers that could file today."""
    monkeypatch.setattr(S, 'climate', lambda uid, week, life=None: g.climate)
    monkeypatch.setattr(E, 'first_day', lambda rng, picks, let_down=False: g.day)
    g.climate, g.day = 'normal', .20
    g.company(g.f)
    B.open_round(g.f, 5000, 'problem')
    r = g.round()
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    r['closes_at'] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    B.tick()
    assert r['status'] == 'funded'
    row = S.current(g.f)            # investors have come in since, as they do
    for h in row['holders']:
        h['share'] *= .4
    row['holders'].append({'key': 'inv:A', 'name': 'Investor', 'kind': 'preferred', 'share': .6, 'pref': 5e6, 'invested': 5e6})
    clock = next(c for c in g.fake.rows('player_game_clock') if c['user_id'] == g.f)
    clock['week'] = 500

    def big(arr=20e6, growth=.40, **more):
        s = S.current(g.f)['state']
        per = E.arr({**s, 'stage': 'lead', 'customers': 1.0})
        n = arr / per
        s.update({'stage': 'lead', 'customers': n, 'age_weeks': 300, 'week': 499, 'last_backers_week': 200, 'cash': 5e6, 'quality': 80.0,
                  'history': [n / (1 + growth) ** .25] + [n] * 13, 'licence': True, **more})
        S.current(g.f).update(mode='full')
        return S.current(g.f)
    g.big, g.clock = big, clock
    big()

    def weeks(n):
        """n weeks of the run-up go by (only the listing's part of each)."""
        out = None
        for _ in range(n):
            row = S.current(g.f)
            if not row:
                break
            out = P.week_on(g.f, row, row['state'], clock['week'])
            clock['week'] += 1
        return out
    g.weeks = weeks

    def later(**kw):
        """Real time passes for the listing."""
        for l in g.fake.rows('startup_listings'):
            for k in ('listed_at', 'next_price_at', 'opens_at', 'ends_at'):
                l[k] = (P._when(l[k]) - timedelta(**kw)).isoformat()
    g.later = later

    def listed():
        P.file(g.f)
        assert g.weeks(27)['kind'] == 'listed'
        return g.fake.rows('startup_listings')[0]
    g.listed = listed
    g.of = lambda uid: next(h for h in g.fake.rows('startup_shares') if h['user_id'] == uid)
    g.sell = lambda uid, part=1, **k: P.sell(uid, g.of(uid)['id'], part, k.get('price', g.of(uid)['locked_price'] or g.fake.rows('startup_listings')[0]['price']),
                                             k.get('held', g.of(uid)['shares']))
    return g


def still(monkeypatch, *moves):
    """The next days' prices: multiplied by these, then unchanged."""
    left = list(moves)
    monkeypatch.setattr(E, 'next_share_price', lambda rng, day, price, growth, climate: (round(price * (left.pop(0) if left else 1), 4), growth, climate, None))


# --- who can file --------------------------------------------------------------------------------------------

@pytest.mark.parametrize('key, change', [
    ('revenue', dict(arr=9e6)), ('age', dict(age_weeks=207)), ('growth', dict(growth=.2)), ('team', dict(crunch={'short': 1})),
    ('clear', dict(closing={'buyer': 'X', 'ends': 999, 'kind': 'steady', 'price': 1, 'started': 1})), ('clear', dict(raising={'round': 'C', 'weeks_left': 2})),
    ('backers', dict(last_backers_week=480)),
])
def test_each_thing_a_company_needs(p, key, change):
    row = p.big(**change)
    assert [c['key'] for c in P.checks(row, 'normal', 500) if not c['ok']] == [key]
    p.refuse('CANT_LIST', P.file, p.f)
    assert not S.current(p.f)['state'].get('ipo')


def test_not_in_a_winter_and_not_as_a_side_project(p):
    p.climate = 'winter'
    assert 'winter' in p.refuse('CANT_LIST', P.file, p.f)
    p.climate = 'normal'
    S.current(p.f).update(mode='side')
    p.refuse('CANT_LIST', P.file, p.f)


def test_the_screen_shows_the_checklist_from_scale_on_and_what_each_way_would_pay(p):
    v = S.view(p.f)['startup']['listing']
    assert v['can_file'] and all(c['ok'] for c in v['checks'])
    assert v['preview']['list'] == sorted(v['preview']['list']) and v['preview']['sell'] == sorted(v['preview']['sell'])
    p.big(stage='grow')
    assert S.view(p.f)['startup']['listing'] is None


# --- the run-up -------------------------------------------------------------------------------------------------

def test_filing_tells_the_backers_and_stops_raising_and_side_projects(p):
    P.file(p.f)
    assert 'plans to go public' in p.notes(p.a)[-1]['title']
    p.refuse('FILED', P.file, p.f)
    p.refuse('CANT_RAISE', B.open_round, p.f, 40000, 'problem')
    p.refuse('GOING_PUBLIC', S.start_raise, p.f)
    p.refuse('GOING_PUBLIC', S.set_mode, p.f, 'side')


def test_the_steps_come_one_at_a_time_and_are_answered_once(p):
    P.file(p.f)
    assert 'bank' in P.alert(S.current(p.f))[1]
    p.refuse('NOT_YET', P.choose, p.f, 'story', 'plain')
    P.choose(p.f, 'bank', 'bold')
    p.refuse('PICKED', P.choose, p.f, 'bank', 'careful')
    p.refuse('BAD_CHOICE', P.choose, p.f, 'price', 'free')
    assert P.alert(S.current(p.f)) is None
    p.weeks(17)
    ipo = S.current(p.f)['state']['ipo']
    assert ipo['told'] == ['bank', 'books', 'story'] and ipo['failed'] == []
    P.choose(p.f, 'story', 'ambitious')
    p.weeks(8)
    P.choose(p.f, 'price', 'high')
    assert P._prep(S.current(p.f), ipo) == pytest.approx(1.15)          # 1.21, at most 1.15


def test_what_the_books_turn_up_lowers_the_price(p):
    P.file(p.f)
    S.current(p.f)['state'].update(ignored=[495, 496], customers=S.current(p.f)['state']['customers'] * .9)
    p.weeks(9)
    ipo = S.current(p.f)['state']['ipo']
    assert ipo['failed'] == ['loose', 'customers'] and P._prep(S.current(p.f), ipo) == pytest.approx(.90)


def test_unanswered_steps_take_the_middle_way(p):
    l = p.listed()
    row = p.fake.rows('startups')[0]
    assert row['status'] == 'listed' and S.current(p.f) is None
    assert l['listing_price'] * E.LISTING_SHARES == pytest.approx(20e6 * 8 * 1.4 ** .5, rel=.01)
    assert l['price'] == pytest.approx(l['listing_price'] * 1.2, rel=.001)


@pytest.mark.parametrize('why', ['winter', 'crunch'])
def test_it_waits_for_a_better_moment_and_then_lists(p, why):
    P.file(p.f)
    p.weeks(20)
    if why == 'winter':
        p.climate = 'winter'
    else:
        S.current(p.f)['state']['crunch'] = {'short': 1}
    assert p.weeks(10) is None and S.current(p.f)['state']['ipo']['waiting'] == why
    p.climate = 'normal'
    S.current(p.f)['state']['crunch'] = None
    assert p.weeks(1)['kind'] == 'listed'


def test_a_moment_that_never_comes_calls_it_off(p):
    P.file(p.f)
    p.climate = 'winter'
    before = S.current(p.f)['state'].get('morale')
    p.weeks(53)
    s = S.current(p.f)['state']
    assert s['ipo'] is None and s['ipo_again'] == 552 + 26 and s['morale'] == before - 5
    p.climate = 'normal'
    assert 'right moment never came' in p.refuse('CANT_LIST', P.file, p.f)
    p.clock['week'] = 578
    P.file(p.f)


def test_with_no_growth_left_the_founder_decides(p):
    P.file(p.f)
    p.weeks(20)
    p.big(growth=.05, ipo=S.current(p.f)['state']['ipo'])
    p.weeks(10)
    assert S.current(p.f)['state']['ipo']['waiting'] == 'slow' and 'List anyway' in P.alert(S.current(p.f))[1]
    P.choose(p.f, 'slow', 'go')
    assert p.weeks(1)['price'] == pytest.approx(20e6 * 8 * 1.05 ** .5 * .85, rel=.01)


def test_calling_it_off(p):
    P.file(p.f)
    P.call_off(p.f)
    assert S.current(p.f)['state']['ipo'] is None
    p.refuse('CANT_LIST', P.file, p.f)
    p.refuse('NOT_FILED', P.call_off, p.f)


def test_agreeing_to_a_sale_ends_the_run_up(p):
    P.file(p.f)
    row = S.current(p.f)
    row['offers'] = [{'id': 'x', 'kind': 'acquisition', 'buyer': 'Acme', 'price': 1e8, 'expires_week': 999, 'week': 500}]
    S.respond(p.f, 'x', 'accept')
    s = S.current(p.f)['state']
    assert s['closing'] and s['ipo'] is None and p.weeks(30) is None


def test_a_week_that_lists_shows_on_the_receipt_without_money_that_did_not_move(p, monkeypatch):
    P.file(p.f)
    p.clock['week'] = 526
    s = S.current(p.f)['state']
    s['ipo']['told'] = list(P.STEPS)
    s['ipo']['failed'] = []
    monkeypatch.setattr(E, 'growth_year', lambda s: .4)
    s['founder_salary'] = 0
    line = S.settle_week(p.f, 526)
    assert 'listed' in line['events'] and 'sold' not in line['events'] and line['amount'] == 0
    assert S.view(p.f)['last']['celebrate'][0]['key'] == 'listed'


# --- listing day ----------------------------------------------------------------------------------------------------

def test_everyone_gets_their_part_and_the_founder_can_start_again(p):
    row = p.big()
    owned = P._owned(row)
    assert sum(owned.values()) == pytest.approx(.88)
    l = p.listed()
    key = E.backer_holders(row['holders'])[0]['key']
    assert p.of(p.f)['shares'] == pytest.approx(owned['founder'] * 1e7, abs=1)
    assert p.of(p.a)['shares'] == p.of(p.b)['shares'] == pytest.approx(owned[key] * 1e7 / 2, abs=1)
    assert p.of(p.a)['most'] == 125_000 and {x['status'] for x in p.fake.rows('startup_pledges')} == {'listed'}
    assert p.round()['status'] == 'ended' and p.round()['settled_at']
    assert [b['key'] for b in S.founder_badges(p.f)] == ['listed']
    assert 'is public' in p.notes(p.a)[-1]['title']
    v = S.view(p.f)
    assert v['startup'] is None and v['shares'][0]['role'] == 'founder' and v['last']['outcome']['kind'] == 'listed'
    B.tick()
    assert p.money[p.a] == 48_750 and l['status'] == 'open'         # nothing was paid out by the old way
    S.found(p.f, 'consumer', 0, 'Second One', 1000)
    assert S.view(p.f)['shares'] and S.current(p.f)['name'] == 'Second One'


def test_an_old_stake_is_worth_five_times_and_the_rest_is_the_founders(p):
    row = p.big()
    h = E.backer_holders(row['holders'])[0]
    h['cap'] = h['invested'] * 5
    owned = P._owned(row)
    p.listed()
    a = p.of(p.a)
    price = p.fake.rows('startup_listings')[0]['price']
    assert a['most'] == 6250 and a['locked_price'] == price and a['shares'] * price == pytest.approx(6250, abs=.01)
    assert p.of(p.f)['shares'] == pytest.approx((owned['founder'] + owned[h['key']]) * 1e7 - 2 * 6250 / price, abs=1)


def test_a_company_that_changed_a_moment_ago_lists_the_next_week(p, monkeypatch):
    P.file(p.f)
    p.weeks(26)
    row = dict(S.current(p.f))
    row['updated_at'] = 'before'
    with pytest.raises(S.StartupError):
        P.week_on(p.f, row, row['state'], p.clock['week'])
    assert not p.fake.rows('startup_listings') and S.current(p.f)
    assert p.weeks(1)['kind'] == 'listed'


# --- selling ----------------------------------------------------------------------------------------------------------

def test_nobody_sells_in_the_first_week_and_net_worth_waits_too(p, monkeypatch):
    still(monkeypatch)
    p.listed()
    p.refuse('TOO_EARLY', p.sell, p.a)
    p.refuse('TOO_EARLY', p.sell, p.f, .25)
    price = p.fake.rows('startup_listings')[0]['price']
    f, a = p.of(p.f)['shares'] * price, p.of(p.a)['shares'] * price
    assert P.values(p.f) == (pytest.approx(f / 2), 0) and P.values(p.a) == (0, 1250) and S.paper_value_of(p.a) == 1250
    p.later(days=7)
    assert P.values(p.f)[0] == pytest.approx(f) and P.values(p.a)[1] == pytest.approx(a)
    assert P.tick() == {'priced': 1, 'opened': 1, 'paid': 0, 'ended': 0} and P.tick()['opened'] == 0
    assert 'You can sell' in p.notes(p.a)[-1]['title']


def test_a_backer_sells_in_parts_and_a_second_tap_sells_nothing(p, monkeypatch):
    still(monkeypatch)
    l = p.listed()
    p.later(days=7)
    P.tick()
    a = p.of(p.a)
    had, worth = a['shares'], a['shares'] * l['price']
    out = p.sell(p.a, .5)
    assert out['paid'] == pytest.approx(worth / 2, abs=.02) and float(p.money[p.a]) == pytest.approx(48_750 + worth / 2, abs=.02)
    p.refuse('SHARES_CHANGED', p.sell, p.a, .5, held=had)
    p.sell(p.a)
    pledge = next(x for x in p.fake.rows('startup_pledges') if x['user_id'] == p.a)
    assert pledge['status'] == 'paid' and pledge['returned'] == pytest.approx(worth, abs=.02)
    p.refuse('SHARES_GONE', p.sell, p.a)
    p.refuse('SHARES_GONE', P.sell, p.b, a['id'], 1, l['price'], had)
    assert B.market(p.a)['stakes'][0]['status'] == 'paid'


def test_a_price_that_just_changed_sells_nothing_and_shows_the_new_one(p, monkeypatch):
    still(monkeypatch, *[1] * 7, 1.1)
    l = p.listed()
    p.later(days=7)
    P.tick()
    seen = l['price']
    p.later(days=1)
    P.tick()
    with pytest.raises(S.StartupError) as e:
        p.sell(p.a, price=seen)
    assert e.value.code == 'PRICE_CHANGED' and e.value.data['holding']['price'] == pytest.approx(seen * 1.1, abs=.001)
    assert p.money[p.a] == 48_750


def test_the_founder_sells_a_quarter_a_week(p, monkeypatch):
    still(monkeypatch)
    p.listed()
    p.later(days=7)
    P.tick()
    all_ = p.of(p.f)['shares']
    p.sell(p.f, .5)
    p.sell(p.f)
    assert p.of(p.f)['shares'] == pytest.approx(all_ * .75, abs=.01)
    p.refuse('QUARTER_SOLD', p.sell, p.f, .25)
    v = S.view(p.f)['shares'][0]
    assert not v['can_sell'] and v['next_sell_at']
    for _ in range(3):
        p.later(days=7)
        P.tick()
        p.sell(p.f)
    assert p.of(p.f)['status'] == 'sold' and S.view(p.f)['shares'] == []


def test_a_stake_that_reaches_its_limit_keeps_that_price_and_is_paid_when_selling_opens(p, monkeypatch):
    still(monkeypatch, 40, .1)
    p.listed()
    p.later(days=1)
    P.tick()
    assert p.of(p.a)['locked_price'] and 'hit their limit' in p.notes(p.a)[-1]['title'] and p.money[p.a] == 48_750
    p.later(days=6)
    P.tick()
    P.tick()
    assert float(p.money[p.a]) == pytest.approx(48_750 + 125_000, abs=1) and p.of(p.a)['status'] == 'sold'
    assert p.of(p.f)['status'] == 'held'


def test_the_last_day_pays_everyone_once(p, monkeypatch):
    still(monkeypatch)
    l = p.listed()
    p.later(days=60)
    did = P.tick()
    assert did['paid'] == 3 and did['ended'] == 1 and l['status'] == 'ended' and l['day'] == 60
    money = dict(p.money)
    P.tick()
    assert p.money == money and {h['status'] for h in p.fake.rows('startup_shares')} == {'sold'}
    assert float(p.money[p.a]) > 48_750 and 'A larger company bought' in p.notes(p.a)[-1]['message']


def test_a_payout_that_fails_is_tried_again_and_the_others_are_paid(p, monkeypatch):
    still(monkeypatch)
    l = p.listed()
    p.later(days=60)
    real, bad = P._rpc_sell, p.of(p.a)['id']

    def broken(h, *a, **k):
        if h['id'] == bad:
            raise RuntimeError('lost connection')
        return real(h, *a, **k)
    monkeypatch.setattr(P, '_rpc_sell', broken)
    P.tick()
    assert l['status'] == 'open' and p.of(p.b)['status'] == 'sold' and p.of(p.a)['status'] == 'held'
    monkeypatch.setattr(P, '_rpc_sell', real)
    P.tick()
    assert l['status'] == 'ended' and p.of(p.a)['status'] == 'sold'


def test_missed_days_are_caught_up_with_the_same_prices(p):
    l = p.listed()
    p.later(days=3)
    P.tick()
    days = {d['day']: d['price'] for d in p.fake.rows('startup_listing_prices')}
    assert sorted(days) == [0, 1, 2, 3] and l['price'] == days[3]
    l.update(day=2, price=days[2])             # a pass that stopped halfway: the same day gives the same price
    g0 = l['growth']
    P._next_day(l)
    assert l['price'] == days[3] and l['growth'] == g0 and len(p.fake.rows('startup_listing_prices')) == 4


# --- a new life ----------------------------------------------------------------------------------------------------------

def test_a_new_life_gives_up_its_own_shares_and_nobody_elses(p, monkeypatch):
    still(monkeypatch)
    p.listed()
    p.later(days=7)
    P.tick()
    P.new_life(p.f)
    assert p.of(p.f)['status'] == 'left' and P.values(p.f) == (0, 0)
    p.refuse('SHARES_GONE', p.sell, p.f)
    p.sell(p.a, .25)
    P.new_life(p.a)
    pledge = next(x for x in p.fake.rows('startup_pledges') if x['user_id'] == p.a)
    assert pledge['status'] == 'left' and pledge['returned'] > 0
    assert p.sell(p.b)['paid'] > 0


def test_a_backer_whose_new_life_began_before_listing_gets_no_shares(p):
    P.file(p.f)
    B.new_life(p.a)
    p.weeks(27)
    assert {h['user_id'] for h in p.fake.rows('startup_shares')} == {p.f, p.b}


# --- what others see ---------------------------------------------------------------------------------------------------------

def test_the_company_page_has_the_price_and_never_what_anyone_holds(p, monkeypatch):
    still(monkeypatch)
    l = p.listed()
    page = B.company_page(p.c, l['startup_id'])
    assert page['status'] == 'listed' and page['listing']['price'] == l['price'] and page['listing']['chart'] == [{'day': 0, 'price': l['price']}]
    assert any('Went public' in x['text'] for x in page['story']) and page['stakes'] == [] and 'worth' not in str(page['listing'])
    mine = B.company_page(p.a, l['startup_id'])['stakes'][0]
    assert page['shares'] == [] and [x['role'] for x in B.company_page(p.f, l['startup_id'])['shares']] == ['founder']
    assert [x['role'] for x in B.market(p.a)['shares']] == ['backer'] and p.notes(p.a)[-1]['asset_id'] == l['startup_id']
    assert mine['status'] == 'listed' and mine['shares']['role'] == 'backer' and mine['worth'] == mine['shares']['worth']


def test_a_broken_read_never_hides_the_rest_of_net_worth(p, monkeypatch):
    p.listed()
    monkeypatch.setattr(P, '_mine', lambda *a: 1 / 0)
    assert P.values(p.f) == (0, 0) and S.view(p.f)['shares'] == []
    assert S.paper_value_of(p.a) == 0


def test_the_rich_list_knows_it(p):
    l = p.listed()
    assert rich_list._listed()[p.f]['value'] == pytest.approx(l['price'] * 1e7)
    founder = p.fake.rows('player_founder')[0]
    assert founder['history'][-1]['outcome'] == 'listed' and founder['history'][-1]['you_got'] > 1e6


def test_a_listed_company_counts_as_an_exit_for_the_achievement(p):
    from app.game import life
    import inspect
    assert "('sold', 'listed')" in inspect.getsource(life)


def test_the_founders_list_keeps_them_only_while_they_hold_shares(p, monkeypatch):
    still(monkeypatch)
    p.listed()
    p.later(days=7)
    P.tick()
    for _ in range(4):
        assert p.f in rich_list._listed()
        p.sell(p.f)
        p.later(days=7)
    assert rich_list._listed() == {}


def test_a_new_life_leaves_the_founders_list(p):
    p.listed()
    P.new_life(p.f)
    assert rich_list._listed() == {}


# --- found in the bug check ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('breaks', ['_held', 'update'])
def test_a_limit_reached_on_a_day_that_failed_halfway_still_counts(p, monkeypatch, breaks):
    p.listed()
    still(monkeypatch, 2.0, .2)
    h = p.of(p.a)
    h['most'] = round(h['shares'] * p.fake.rows('startup_listings')[0]['price'] * 1.9, 2)
    real, left = P._held, [1]

    def once(l):
        if left:
            left.pop()
            raise RuntimeError('the database blinked')
        got = real(l)
        if breaks == 'update' and len(left) == 0 and not done:      # they sold a little just before the lock
            done.append(1)
            return [{**x, 'shares': x['shares'] + 1} for x in got]
        return got
    done = []
    monkeypatch.setattr(P, '_held', once)
    before = p.fake.rows('startup_listings')[0]['price']
    p.later(days=1)
    P.tick()
    assert p.fake.rows('startup_listings')[0]['price'] == before        # the day waits
    monkeypatch.setattr(E, 'next_share_price', lambda rng, day, price, growth, climate: (round(before * (2 if day == 1 else .4), 4), growth, climate, None))
    P.tick()
    assert p.of(p.a)['locked_price'] == pytest.approx(before * 2)
    p.later(days=6)
    P.tick()
    assert p.of(p.a)['paid'] == pytest.approx(h['most'], abs=.02)


def test_agreeing_to_a_sale_is_calling_it_off(p):
    P.file(p.f)
    s = S.current(p.f)['state']
    s['morale'] = 70
    S._start_closing(p.f, S.current(p.f), {'id': 'o', 'kind': 'steady', 'buyer': 'a bank', 'price': 9e7}, 500)
    s = S.current(p.f)['state']
    assert s['ipo'] is None and s['ipo_again'] == 526 and s['morale'] == 65
    assert "isn't going public" in p.notes(p.a)[-1]['title']
    s['closing'] = None         # the buyer walks away
    assert 'agreed to sell' in p.refuse('CANT_LIST', P.file, p.f)


def test_the_wait_shows_even_when_other_things_are_missing(p):
    assert S.view(p.f)['startup']['listing']['wait'] is None
    P.file(p.f)
    P.call_off(p.f)
    p.big(growth=.1)
    v = S.view(p.f)['startup']['listing']
    assert v['wait'] == 'You called it off recently. You can try again in 26 game weeks.' and not v['can_file']
    p.clock['week'] += 26
    assert S.view(p.f)['startup']['listing']['wait'] is None


def test_a_new_life_waits_until_the_shares_are_gone(p, monkeypatch):
    p.listed()
    tries = []
    real = P.supabase.rpc

    def rpc(name, *a, **k):
        if name == 'startup_shares_leave':
            tries.append(1)
            if len(tries) != 5:
                raise RuntimeError('down')
        return real(name, *a, **k)
    monkeypatch.setattr(P.supabase, 'rpc', rpc)
    monkeypatch.setattr(P.time, 'sleep', lambda s: None)
    with pytest.raises(RuntimeError):
        P.new_life(p.f)
    P.new_life(p.f)             # the second of its tries works
    assert len(tries) == 5 and p.of(p.f)['status'] == 'left'


def test_a_bridge_loan_is_paid_back_first(p):
    clean = P._preview(S.current(p.f), 'normal')
    S.current(p.f)['state']['debt'] = 3e6
    owing = P._preview(S.current(p.f), 'normal')
    assert clean['loan'] == 0 and owing['loan'] == 3e6 and clean['value'] - owing['value'] == pytest.approx(3e6)
    assert all(a > b for k in ('list', 'sell') for a, b in zip(clean[k], owing[k]))
    l = p.listed()
    row = p.fake.rows('startups')[0]
    assert l['listing_price'] * 1e7 == pytest.approx(owing['value'], abs=2000) and row['state']['debt'] == 0
    assert P._price_all({**row['state'], 'debt': 1e12}, 'normal') == 0


def test_a_limit_reached_on_the_first_day_is_told_as_it_is(p):
    for h in E.backer_holders(S.current(p.f)['holders']):
        h.update(cap=h['invested'] * 5, share=.05)
    p.listed()
    said = p.notes(p.a)[-1]['message']
    assert 'sold for you for $6,250' in said and 'You can sell' not in said


def test_a_stake_sold_as_shares_and_a_company_bought_at_the_end(p, monkeypatch):
    still(monkeypatch)
    l = p.listed()
    p.later(days=7)
    P.tick()
    p.sell(p.a)
    mine, page = B.market(p.a)['stakes'][0], B.company_page(p.a, l['startup_id'])
    assert mine['status'] == 'paid' and mine['sold_shares'] and mine['worth'] == 0 and 'larger' not in page['story'][0]['text']
    assert not B.market(p.b)['stakes'][0]['sold_shares']
    p.later(days=60)
    P.tick()
    assert 'A larger company bought it later' in B.company_page(p.c, l['startup_id'])['story'][0]['text']


def test_going_public_is_not_an_ending_in_life_events(p):
    from app.game import moments, story
    company = {'startup': {'id': p.fake.rows('startups')[0]['id'], 'stage': 'lead'}}
    ctx = lambda **k: {'week': 1, 'balance': 800, 'credit_score': 650, 'story': story.load(p.f)[0], **k}
    moments.notice(p.f, ctx(**company), 500)
    p.listed()
    moments.notice(p.f, ctx(), 530)
    assert 'startup_ended' not in story.load(p.f)[0]['moments']
    moments.notice(p.f, ctx(startup={'id': 'next', 'stage': 'build'}), 531)
    moments.notice(p.f, ctx(), 532)
    assert 'startup_ended' in story.load(p.f)[0]['moments']             # the next one really did


def test_a_founder_is_told_to_set_tax_aside_and_a_backer_is_not(p, monkeypatch):
    still(monkeypatch)
    p.listed()
    p.later(days=7)
    P.tick()
    assert 'Set aside for tax' in p.sell(p.f)['said'] and 'tax' not in p.sell(p.a, .5)['said']
    p.later(days=60)
    P.tick()
    assert 'Set aside for tax' in p.notes(p.f)[-1]['message'] and 'tax' not in p.notes(p.a)[-1]['message']


# --- the maths -----------------------------------------------------------------------------------------------------------------

def test_the_first_day_stays_in_its_range_and_no_choice_is_simply_better():
    def days(**picks):
        r = random.Random(1)
        return [REAL(r, picks) for _ in range(4000)]
    for picks in ({}, {'bank': 'bold', 'price': 'high'}, {'bank': 'careful', 'price': 'low'}):
        assert -.30 <= min(days(**picks)) and max(days(**picks)) <= .80
    spread = lambda xs: sum(abs(x - sum(xs) / len(xs)) for x in xs) / len(xs)
    assert spread(days(bank='careful')) < spread(days()) < spread(days(bank='bold'))
    fell = lambda xs: sum(x < 0 for x in xs)
    assert fell(days(price='low')) < fell(days()) < fell(days(price='high'))
    ends = {k: E.listing_prep({'price': k}) * (1 + sum(days(price=k)) / 4000) for k in ('low', 'middle', 'high')}
    assert max(ends.values()) - min(ends.values()) < .04 * ends['middle']        # low or high: a different risk, about the same money


def test_the_daily_price_never_jumps_and_holding_on_is_no_sure_thing():
    ends = []
    for i in range(400):
        price, g, c = 25.0, .5, 'normal'
        for d in range(1, 61):
            new, g, c, _ = E.next_share_price(random.Random(f'{i}:{d}'), d, price, g, c)
            assert abs(new / price - 1) <= .1501
            price = new
        ends.append(price / 25)
    ends.sort()
    assert .85 < ends[200] < 1.15 and ends[40] < .8 and ends[360] > 1.25


@pytest.fixture(scope='module')
def founders():
    from tests import listing_returns
    return listing_returns.play(40, seed='balance', policies=('good',))


def test_few_companies_list_and_it_is_a_real_choice(founders):
    """The plan's targets, with room for a small sample: 4-8% of good founders, and listing wins 55-70% of the time."""
    from tests import listing_returns as R
    x = R.summary(founders)
    assert .03 <= x['listed'] <= .13 and .45 <= x['beats'] <= .90
    assert x['stakes']['fit'][1] > x['stakes']['scale'][1] > 1        # the earlier, the more
