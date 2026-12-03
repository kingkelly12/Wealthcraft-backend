"""Bonds and funds: bought like shares, pay income every payday, count towards income and net worth."""
import sys
from decimal import Decimal
from pathlib import Path

import pytest

from app.game import market
from app.routes.asset_routes import VOLATILE_TYPES, _asset_type_for
from jobs.monthly_loan_deductions import process_month_for_user
from tests.test_economy import _lines, _player, wallets  # noqa: F401 (fixture)

# The catalogue the migration is written from (scripts/catalog/funds_data.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/catalog'))
import funds_data  # noqa: E402


def _asset(name, category, price, ret, pay, swing, crash, sub=None):
    return {'id': f'a-{name}', 'name': name, 'category': category, 'subcategory': sub, 'price': float(price),
            'monthly_income': round(price * pay / 100 / 12, 4), 'annual_drift': round((ret - pay) / 100, 4),
            'annual_volatility': swing, 'roi': ret, 'crash_exposure': crash}


SEEDED = ([_asset(n, 'funds', p, r, y, v, c, s) for n, s, p, r, y, v, _, c, _ in funds_data.FUNDS]
          + [_asset(n, 'bonds', p, r, y, v, None) for n, p, r, y, v, _, _ in funds_data.BONDS]
          + [_asset(n, 'private_capital', p, r, 0.0, v, 0.5) for n, p, r, v, _ in funds_data.PRIVATE])
BY_NAME = {a['name']: a for a in SEEDED}


def test_every_kind_is_seeded_and_priced_by_the_market():
    assert {a['category'] for a in SEEDED} == set(market.FUNDS)
    assert {a['subcategory'] for a in SEEDED if a['category'] == 'funds'} == {'Index funds', 'Mutual funds', 'Specialist funds', 'Hedge funds'}
    for a in SEEDED:
        assert a['category'] in market.TRADED
        assert _asset_type_for(a['category']) in VOLATILE_TYPES


def test_five_of_each_fund_eight_bonds_five_private_firms():
    from collections import Counter
    assert set(Counter(a['subcategory'] for a in SEEDED if a['category'] == 'funds').values()) == {5}
    assert sum(a['category'] == 'bonds' for a in SEEDED) == 8
    assert sum(a['category'] == 'private_capital' for a in SEEDED) == 5


@pytest.mark.parametrize('asset', SEEDED, ids=lambda a: a['name'])
def test_income_plus_growth_matches_the_yearly_rate(asset):
    income_yield = asset['monthly_income'] * 12 / asset['price']
    assert (income_yield + asset['annual_drift']) * 100 == pytest.approx(asset['roi'], abs=0.05)


def test_the_migration_is_up_to_date_and_safe_for_the_sql_editor():
    import catalog
    sql = (Path(__file__).resolve().parents[2] / 'supabase/migrations/20261222000000_real_funds_bonds_private.sql').read_text()
    assert sql == funds_data.build()
    assert not catalog.check_editor_safe(sql)


def test_a_bond_pays_its_interest_on_payday(fake_supabase, wallets):
    uid, _ = _player(fake_supabase)
    bond = dict(BY_NAME['Kenya 10-year Treasury Bond'])
    fake_supabase.rows('assets').append(bond)
    fake_supabase.rows('user_assets').append({'id': 'u1', 'user_id': uid, 'name': bond['name'], 'asset_type': 'stocks',
                                              'quantity': 3, 'value': 1200, 'purchase_price': 400})
    lines = _lines(process_month_for_user(uid))
    assert lines[f"{bond['name']} yield"]['amount'] == pytest.approx(13.0)    # 3 x $400 x 13% / 12
    assert wallets[uid] >= Decimal('0')


def test_a_stock_crash_reaches_each_fund_its_own_way():
    crash = {'category': 'stocks', 'shock_pct': -20.0}
    assert market.shock_for(crash, BY_NAME['SPDR S&P 500 ETF (SPY)']) == pytest.approx(-0.20)
    assert market.shock_for(crash, BY_NAME['iShares Semiconductor ETF (SOXX)']) == pytest.approx(-0.30)
    assert market.shock_for(crash, BY_NAME['Citadel Wellington Fund']) == pytest.approx(-0.04)
    assert not market._applies(crash, BY_NAME['SPDR Gold Shares (GLD)'])
    assert not market._applies(crash, BY_NAME['US 10-year Treasury Note'])


def test_private_capital_returns_are_the_real_firms():
    pe = {a['name']: a['roi'] for a in SEEDED if a['category'] == 'private_capital'}
    assert min(pe.values()) >= 15 and max(pe.values()) <= 25
    assert {'Blackstone Private Equity', 'KKR Private Equity', 'Apollo Private Equity'} <= set(pe)


# --- the header's mood -----------------------------------------------------------------------

STOCKS = [{'id': f's{i}', 'category': 'stocks', 'risk_level': 'medium'} for i in range(3)]


def _prices(pct):
    return {a['id']: {'change_pct': pct} for a in STOCKS}


def test_mood_follows_this_weeks_shares():
    assert market.mood(STOCKS, _prices(2.5), [], 10)['label'] == 'Rising'
    assert market.mood(STOCKS, _prices(-2.0), [], 10)['label'] == 'Falling'
    assert market.mood(STOCKS, _prices(0.4), [], 10)['label'] == 'Steady'


def test_a_crash_sets_the_mood_for_a_few_weeks_then_it_passes():
    crash = {'kind': 'stock_crash', 'week': 10, 'emoji': '📉', 'shock_pct': -22}
    assert market.mood(STOCKS, _prices(3), [crash], 10) == {'label': 'Crashing', 'headline': 'Market is crashing', 'emoji': '📉', 'tone': 'bad'}
    assert market.mood(STOCKS, _prices(3), [crash], 13)['label'] == 'Crashing'
    assert market.mood(STOCKS, _prices(3), [crash], 14)['label'] == 'Rising'


def test_private_capital_is_locked_for_three_game_years(client, fake_supabase, wallets, monkeypatch):
    from app.routes import asset_routes
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(asset_routes, 'enforce_mission_constraints', lambda *a, **k: None)
    for name in ('recalculate_monthly_income', 'recalculate_net_worth', 'update_trading_profits'):
        monkeypatch.setattr(ProfileService, name, staticmethod(lambda *a: 0))
    monkeypatch.setattr(asset_routes.ExpoPushService, 'notify_followers_of_financial_move', staticmethod(lambda **k: None))
    monkeypatch.setattr(asset_routes.MentorService, 'check_real_time_triggers', staticmethod(lambda **k: None))
    monkeypatch.setattr(asset_routes, 'resolve_user_ids', lambda uid: [uid])

    uid, headers = _player(fake_supabase)
    wallets[uid] = Decimal('250000')
    fund = dict(BY_NAME['Blackstone Private Equity'])
    fake_supabase.rows('assets').append(dict(fund))
    fake_supabase.rows('player_game_clock').append({'user_id': uid, 'week': 10})

    assert client.post('/api/assets/purchase/', json={'asset_id': fund['id'], 'quantity': 1}, headers=headers).status_code == 200
    holding = fake_supabase.rows('user_assets')[0]
    assert holding['locked_until_week'] == 10 + 156

    fake_supabase.rows('player_game_clock')[0]['week'] = 165
    res = client.post('/api/assets/sell/', json={'asset_id': holding['id']}, headers=headers)
    assert res.status_code == 400 and res.get_json()['message'].endswith('locked for 1 more game week.')
    assert wallets[uid] == Decimal('0')

    fake_supabase.rows('player_game_clock')[0]['week'] = 166
    assert client.post('/api/assets/sell/', json={'asset_id': holding['id']}, headers=headers).status_code == 200
    assert wallets[uid] == Decimal('250000')


def test_every_mood_has_a_headline_that_reads_on_its_own():
    from app.game import market as m
    assert set(m.MOOD_EVENTS) | {'Rising', 'Falling', 'Steady'} == set(m.MOOD_HEADLINES)
    for kind, phrase in m.MOOD_HEADLINES.items():
        assert phrase[0].isupper() and not phrase.startswith('Market is Market')
        assert not phrase.startswith('Market is In ') and 'Market is Crypto' not in phrase
    assert market.mood(STOCKS, _prices(0.1), [], 10)['headline'] == 'Market is steady'
    winter = {'kind': 'crypto_winter', 'week': 9, 'emoji': '🥶', 'shock_pct': -45}
    assert market.mood(STOCKS, _prices(0.1), [winter], 10) == {'label': 'In a crypto winter', 'headline': 'Crypto winter', 'emoji': '🥶', 'tone': 'bad'}
