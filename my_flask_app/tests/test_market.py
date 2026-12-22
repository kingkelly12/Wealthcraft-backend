"""The market moves with game weeks: drift, realistic swings, and the odd crash or boom."""
import math
import random
import statistics
from decimal import Decimal

import pytest

from app.game import market
from tests.test_economy import _player, wallets  # noqa: F401 (fixture)

VTI = {'id': 'a-vti', 'name': 'Index Fund (VTI)', 'category': 'stocks', 'price': 250, 'risk_level': 'low',
       'annual_drift': 0.07, 'annual_volatility': 0.15, 'monthly_income': 0.75}
TECH = {'id': 'a-tech', 'name': 'Blue Chip Tech (TECHX)', 'category': 'stocks', 'price': 180, 'risk_level': 'medium',
        'annual_drift': 0.09, 'annual_volatility': 0.28}
YOLO = {'id': 'a-yolo', 'name': 'Meme Stock (YOLO)', 'category': 'stocks', 'price': 15, 'risk_level': 'very_high',
        'annual_drift': -0.05, 'annual_volatility': 0.90}
BTC = {'id': 'a-btc', 'name': 'Bitcoin', 'category': 'crypto', 'price': 60000, 'risk_level': 'high',
       'annual_drift': 0.15, 'annual_volatility': 0.65}
DUPLEX = {'id': 'a-duplex', 'name': 'Duplex', 'category': 'real_estate', 'price': 240000, 'monthly_income': 1900}


def _years(asset, years=40, seed=1):
    """Yearly returns of an asset over many simulated years (ordinary weeks only)."""
    rng = random.Random(seed)
    out = []
    for _ in range(years):
        growth = 1.0
        for _ in range(52):
            growth *= 1 + market.weekly_return(asset, rng)
        out.append(growth - 1)
    return out


def test_an_index_fund_grows_steadily_and_swings_realistically():
    yearly = _years(VTI, years=400)
    typical = math.exp(statistics.mean(math.log(1 + r) for r in yearly)) - 1
    assert 0.04 < typical < 0.09                       # ~7% a year, compounding
    assert 0.11 < statistics.pstdev(yearly) < 0.20     # swings ~15% a year (it was ~135%)


def test_riskier_assets_swing_more():
    spread = {a['name']: statistics.pstdev(_years(a, years=300)) for a in (VTI, TECH, BTC, YOLO)}
    assert spread['Index Fund (VTI)'] < spread['Blue Chip Tech (TECHX)'] < spread['Bitcoin'] < spread['Meme Stock (YOLO)']


def test_defaults_by_category_when_an_asset_sets_none():
    assert market.params({'category': 'crypto'}) == (0.10, 0.70)
    assert market.params({'category': 'forex'}) == (0.0, 0.08)


def test_crashes_and_booms_are_rare_but_happen():
    rng = random.Random(3)
    seen = {}
    weeks = 52 * 200
    for _ in range(weeks):
        for e in market.roll_events(rng):
            seen[e['key']] = seen.get(e['key'], 0) + 1
    assert 30 < seen['stock_crash'] < 90               # ~1 in 200 weeks: every ~4 game years
    assert seen['crypto_winter'] > seen['stock_crash']
    assert all(k in seen for k in ('bull_run', 'crypto_boom', 'meme_squeeze', 'meme_dump', 'currency_shock'))


def test_a_crash_hits_riskier_stocks_harder_and_spares_crypto():
    crash = {'key': 'stock_crash', 'category': 'stocks', 'shock_pct': -20.0}
    assert market.shock_for(crash, VTI) == pytest.approx(-0.20)
    assert market.shock_for(crash, TECH) < -0.25
    assert market._applies(crash, YOLO) and not market._applies(crash, BTC)
    squeeze = {'key': 'meme_squeeze', 'category': 'meme', 'shock_pct': 150.0}
    assert market._applies(squeeze, YOLO) and not market._applies(squeeze, VTI)


@pytest.fixture
def exchange(fake_supabase, monkeypatch):
    fake_supabase.rows('assets').extend([dict(VTI), dict(TECH), dict(BTC), dict(DUPLEX)])
    monkeypatch.setattr('app.routes.asset_routes.enforce_mission_constraints', lambda *a, **k: None)
    return fake_supabase


def test_each_week_moves_your_market_and_revalues_what_you_hold(exchange):
    uid, _ = _player(exchange)
    exchange.rows('user_assets').append({'id': 'h1', 'user_id': uid, 'asset_id': 'a-vti', 'name': 'Index Fund (VTI)',
                                         'asset_type': 'stocks', 'quantity': 10, 'value': 2500, 'purchase_price': 250})
    week1 = market.advance(uid, 1)
    prices = {r['asset_id']: r for r in exchange.rows('player_market_prices')}
    assert set(prices) == {'a-vti', 'a-tech', 'a-btc'}               # property doesn't trade
    vti = Decimal(str(prices['a-vti']['price']))
    assert exchange.rows('user_assets')[0]['value'] == float(vti * 10)
    assert week1['moves'][0]['name'] == 'Index Fund (VTI)'
    assert week1['portfolio_change'] == pytest.approx(float(vti * 10) - 2500)
    # Global catalogue prices are untouched: this is your market.
    assert exchange.rows('assets')[0]['price'] == 250


def test_the_same_week_always_plays_out_the_same(exchange):
    uid, _ = _player(exchange)
    market.advance(uid, 5)
    first = {r['asset_id']: r['price'] for r in exchange.rows('player_market_prices')}
    exchange.rows('player_market_prices').clear()
    market.advance(uid, 5)
    assert {r['asset_id']: r['price'] for r in exchange.rows('player_market_prices')} == first


def test_a_crash_week_is_recorded_and_shows_in_the_news(client, exchange, monkeypatch):
    uid, h = _player(exchange)
    monkeypatch.setattr(market, 'roll_events', lambda rng: [{'key': 'stock_crash', 'category': 'stocks', 'shock_pct': -25.0,
                                                             'emoji': '📉', 'title': 'Stock market crash', 'body': 'Ouch.'}])
    monkeypatch.setattr(market, 'weekly_return', lambda asset, rng: 0.0)
    monkeypatch.setattr(market, 'shock_drag', lambda asset: 0.0)
    week = market.advance(uid, 9)
    prices = {r['asset_id']: r['price'] for r in exchange.rows('player_market_prices')}
    assert prices['a-vti'] == 187.5 and prices['a-btc'] == 60000      # stocks crash, crypto doesn't
    assert week['events'][0]['title'] == 'Stock market crash' and 'Bitcoin' not in week['events'][0]['assets']
    data = client.get('/api/assets/overview/', headers=h).get_json()['data']
    assert data['news'][0]['headline'] == '📉 Stock market crash'
    listed = {a['name']: a for a in data['market']}
    assert listed['Index Fund (VTI)']['price'] == 187.5 and listed['Index Fund (VTI)']['price_change_percent'] == -25.0
    assert listed['Index Fund (VTI)']['expected_growth_pct'] == 7.0 and listed['Index Fund (VTI)']['volatility_pct'] == 15


def test_you_buy_and_sell_at_your_own_markets_price(client, exchange, wallets, monkeypatch):
    uid, h = _player(exchange)
    wallets[uid] = Decimal('10000')
    exchange.rows('player_market_prices').append({'user_id': uid, 'asset_id': 'a-vti', 'price': 200, 'prev_price': 250, 'week': 3})
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(ProfileService, 'update_trading_profits', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(ProfileService, 'recalculate_monthly_income', staticmethod(lambda *a, **k: 0))
    res = client.post('/api/assets/purchase/', json={'asset_id': 'a-vti', 'quantity': 10}, headers=h).get_json()
    assert res['success'], res
    assert wallets[uid] == Decimal('8000')                            # 10 x $200, not $250
    exchange.rows('player_market_prices')[0]['price'] = 260
    holding = exchange.rows('user_assets')[0]
    sold = client.post(f"/api/assets/sell/{holding['id']}/", json={}, headers=h).get_json()
    assert sold['success'], sold
    assert wallets[uid] == Decimal('10600')                           # sold at $260


def test_a_new_life_gets_a_fresh_market(exchange):
    uid, _ = _player(exchange)
    market.advance(uid, 1)
    market.reset_for_new_life(uid)
    assert not [r for r in exchange.rows('player_market_prices') if r['user_id'] == uid]


def test_selling_uses_the_holdings_own_asset_not_a_name_lookalike(client, exchange, wallets, monkeypatch):
    uid, h = _player(exchange)
    wallets[uid] = Decimal('0')
    exchange.rows('assets').insert(0, {**VTI, 'id': 'a-vti2', 'price': 999})      # same name, different asset
    exchange.rows('player_market_prices').append({'user_id': uid, 'asset_id': 'a-vti', 'price': 300, 'prev_price': 250, 'week': 1})
    exchange.rows('user_assets').append({'id': 'h9', 'user_id': uid, 'asset_id': 'a-vti', 'name': VTI['name'],
                                         'asset_type': 'stocks', 'quantity': 1, 'value': 300, 'purchase_price': 250})
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(ProfileService, 'update_trading_profits', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(ProfileService, 'recalculate_monthly_income', staticmethod(lambda *a, **k: 0))
    sold = client.post('/api/assets/sell/h9/', json={}, headers=h).get_json()
    assert sold['success'] and wallets[uid] == Decimal('300')


def test_a_failed_news_write_is_logged_not_swallowed(exchange, monkeypatch, caplog):
    uid, _ = _player(exchange)
    monkeypatch.setattr(market, 'roll_events', lambda rng: [{'key': 'stock_crash', 'category': 'stocks', 'shock_pct': -20.0,
                                                             'emoji': '📉', 'title': 'Crash', 'body': 'x'}])
    real = market.supabase.table

    def table(name):
        if name == 'player_market_events':
            raise RuntimeError('db down')
        return real(name)
    monkeypatch.setattr(market.supabase, 'table', table)
    with caplog.at_level('WARNING'):
        week = market.advance(uid, 2)
    assert week['events'] and 'db down' in caplog.text


def test_the_whole_market_is_saved_in_one_write(fake_supabase):
    uid, _ = _player(fake_supabase)
    fake_supabase.rows('assets').extend([dict(VTI), dict(TECH), dict(BTC)])
    for week in (1, 2):
        before = len(fake_supabase.calls)
        market.advance(uid, week)
        writes = [c for c in fake_supabase.calls[before:] if c[1] == 'player_market_prices' and c[0] != 'select']
        assert len(writes) == 1
    assert len(fake_supabase.rows('player_market_prices')) == 3


@pytest.mark.parametrize('asset', [VTI, TECH, BTC], ids=lambda a: a['name'])
def test_long_run_growth_matches_the_asset_even_with_crashes(asset):
    """Typical yearly growth, crashes and booms included, comes out at the asset's own figure."""
    rng = random.Random(11)
    weeks = 52 * 20000
    total = 0.0
    for _ in range(weeks):
        move = (1 + market.weekly_return(asset, rng)) * math.exp(-market.shock_drag(asset))
        for e in market.roll_events(rng):
            if market._applies(e, asset):
                move *= 1 + market.shock_for(e, asset)
        total += math.log(move)
    assert math.exp(total / weeks * 52) - 1 == pytest.approx(asset['annual_drift'], abs=0.015)


def test_small_dividends_still_count():
    from app.game import economy
    figures = economy.income_figures(0.004, 1, 0.97, 'stocks')
    assert figures['income_annual'] == 0.05
    assert economy.income_figures(0.004, 1000, 0.97, 'stocks')['income_monthly'] == 4.0


# --- buying by the dollar, in fractions ------------------------------------------------------------

def _trader(client, exchange, wallets, monkeypatch, cash='1000'):
    uid, h = _player(exchange)
    wallets[uid] = Decimal(cash)
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(ProfileService, 'update_trading_profits', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(ProfileService, 'recalculate_monthly_income', staticmethod(lambda *a, **k: 0))
    buy = lambda **body: client.post('/api/assets/purchase/', json=body, headers=h).get_json()
    sell = lambda hid, **body: client.post(f'/api/assets/sell/{hid}/', json=body, headers=h).get_json()
    return uid, buy, sell


def test_1000_dollars_buys_a_slice_of_bitcoin(client, exchange, wallets, monkeypatch):
    """The player's ask: $1k of BTC, not "you can't afford one coin"."""
    uid, buy, _ = _trader(client, exchange, wallets, monkeypatch)
    res = buy(asset_id='a-btc', amount=1000)
    assert res['success'], res
    held = exchange.rows('user_assets')[0]
    assert Decimal(str(held['quantity'])) == Decimal('0.01666666')        # 1000/60000, rounded down to 8 places
    assert wallets[uid] == Decimal('0')                                   # exactly $1,000.00 at the cent, never more
    assert res['message'] == 'Bought 0.01666666 Bitcoin for $1,000.00'


def test_max_spends_what_you_have_and_a_second_buy_stacks(client, exchange, wallets, monkeypatch):
    uid, buy, _ = _trader(client, exchange, wallets, monkeypatch, cash='600.55')
    assert buy(asset_id='a-btc', max=True)['success']
    assert Decimal('0') <= wallets[uid] < Decimal('0.01')                 # all of it, and not a cent over
    wallets[uid] = Decimal('300')
    assert buy(asset_id='a-btc', amount=300)['success']
    held = exchange.rows('user_assets')
    assert len(held) == 1 and Decimal(str(held[0]['quantity'])) == Decimal('0.01000916') + Decimal('0.005')


def test_no_dust_buys_and_no_fractions_of_whole_things(client, exchange, wallets, monkeypatch):
    uid, buy, _ = _trader(client, exchange, wallets, monkeypatch, cash='500000')
    tiny = buy(asset_id='a-btc', amount=0.5)
    assert not tiny['success'] and 'smallest buy is $1' in tiny['message']
    assert not buy(asset_id='a-btc', quantity=0.00000001)['success']         # $0.0006 of BTC
    exchange.rows('assets').append({'id': 'a-doge', 'name': 'DogeMoon', 'category': 'crypto', 'price': 0.2,
                                    'annual_drift': 0.1, 'annual_volatility': 1.2})
    assert buy(asset_id='a-doge', quantity=1)['success']                   # one whole $0.20 coin is fine (the Showroom buys 1)
    half_house = buy(asset_id='a-duplex', quantity=0.5)
    assert not half_house['success'] and 'bought whole' in half_house['message']
    assert not buy(asset_id='a-duplex', amount=1000)['success']
    assert buy(asset_id='a-duplex', quantity=1)['success']                 # a whole one still works
    assert buy(asset_id='a-vti', quantity=2.5)['success']                  # shares come in fractions
    broke = _trader(client, exchange, wallets, monkeypatch, cash='0.40')
    assert 'at least $1' in broke[1](asset_id='a-btc', max=True)['message']


def test_selling_a_quarter_keeps_the_rest_and_no_crumbs_are_left(client, exchange, wallets, monkeypatch):
    uid, buy, sell = _trader(client, exchange, wallets, monkeypatch)
    buy(asset_id='a-btc', amount=1000)
    held = exchange.rows('user_assets')[0]
    res = sell(held['id'], fraction=0.25)
    assert res['success'] and res['message'].startswith('Sold 0.00416666 Bitcoin for $')
    assert Decimal(str(exchange.rows('user_assets')[0]['quantity'])) == Decimal('0.0125')
    assert not sell(held['id'], fraction=1.5)['success'] and not sell(held['id'], fraction=0)['success']
    # A sale that would leave less than a cent behind takes it all.
    left = Decimal(str(exchange.rows('user_assets')[0]['quantity']))
    res = sell(held['id'], quantity=float(left - Decimal('0.00000001')))
    assert res['success'] and res['message'].startswith('Sold all your Bitcoin')
    assert not exchange.rows('user_assets')


def test_bad_numbers_are_refused_not_crashed(client, exchange, wallets, monkeypatch):
    """Infinity, NaN, words and true: a plain "invalid", never a crash, and nothing bought or sold."""
    uid, h = _player(exchange)
    wallets[uid] = Decimal('1000')
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(ProfileService, 'update_trading_profits', staticmethod(lambda *a, **k: None))
    monkeypatch.setattr(ProfileService, 'recalculate_monthly_income', staticmethod(lambda *a, **k: 0))
    for raw in ('{"asset_id": "a-btc", "amount": Infinity}', '{"asset_id": "a-btc", "quantity": NaN}'):
        res = client.post('/api/assets/purchase/', data=raw, content_type='application/json', headers=h)
        assert res.status_code == 400, raw
    assert wallets[uid] == Decimal('1000')
    assert client.post('/api/assets/purchase/', json={'asset_id': 'a-btc', 'amount': 500}, headers=h).get_json()['success']
    held = exchange.rows('user_assets')[0]
    for bad in ({'quantity': 'abc'}, {'quantity': 'NaN'}, {'fraction': 'Infinity'}, {'fraction': True}):
        res = client.post(f"/api/assets/sell/{held['id']}/", json=bad, headers=h).get_json()
        assert res['success'] is False and res['error'] == 'VALIDATION_ERROR', bad
    assert len(exchange.rows('user_assets')) == 1                         # nothing sold


def test_cheap_coins_keep_an_exact_average_cost(client, exchange, wallets, monkeypatch):
    uid, buy, _ = _trader(client, exchange, wallets, monkeypatch)
    exchange.rows('assets').append({'id': 'a-doge', 'name': 'DogeMoon', 'category': 'crypto', 'price': 0.2,
                                    'annual_drift': 0.1, 'annual_volatility': 1.2})
    buy(asset_id='a-doge', amount=100)                                    # 500 at $0.20
    exchange.rows('assets')[-1]['price'] = 0.25
    buy(asset_id='a-doge', amount=100)                                    # 400 at $0.25
    basis = exchange.rows('user_assets')[0]['purchase_price']
    assert basis == pytest.approx(200 / 900, abs=1e-8)                    # $0.22222222, not $0.22


def test_whole_things_are_sold_whole(client, exchange, wallets, monkeypatch):
    uid, buy, sell = _trader(client, exchange, wallets, monkeypatch, cash='600000')
    assert buy(asset_id='a-duplex', quantity=1)['success']
    house = exchange.rows('user_assets')[0]
    house['quantity'] = 2                                                  # two of them on one row
    for half in ({'fraction': 0.25}, {'quantity': 0.5}):
        res = sell(house['id'], **half)
        assert not res['success'] and 'sold whole' in res['message'], half
    assert sell(house['id'], fraction=0.5)['success']                      # one of the two: a whole one
    assert exchange.rows('user_assets')[0]['quantity'] == 1
