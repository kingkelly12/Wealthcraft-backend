"""The dashboard sends every part of net worth, so the app's big number matches the leaderboard's."""
import uuid

import pytest

from app.game import backers, listing, startup
from app.services.balance_service import BalanceService
from app.services.profile_service import ProfileService
from tests.test_economy import _player

URL = '/api/dashboard/consolidated/'


def _wealthy(world, monkeypatch):
    uid, headers = _player(world)
    world.table('user_balances').insert({'user_id': uid, 'current_balance': 1000}).execute()
    world.table('user_assets').insert({'user_id': uid, 'name': 'Index fund', 'value': 2000}).execute()
    world.table('player_homes').insert({'player_id': uid, 'current_value': 180000, 'is_active': True}).execute()
    world.table('player_land').insert({'player_id': uid, 'current_value': 50000, 'is_active': True}).execute()
    world.table('player_liabilities').insert({'player_id': uid, 'current_value': 700, 'is_active': True}).execute()
    world.table('liabilities').insert({'user_id': uid, 'amount': 144000, 'total_interest': 100000,
                                       'remaining_balance': 244000}).execute()
    monkeypatch.setattr(startup, '_running_value_of', lambda _uid: 8000.0)
    monkeypatch.setattr(backers, 'pledged_value', lambda _uid: 300.0)
    monkeypatch.setattr(listing, 'values', lambda _uid: (500.0, 200.0))        # shares in companies that went public
    return uid, headers


def test_the_parts_add_up_to_the_servers_net_worth(client, fake_supabase, monkeypatch):
    uid, headers = _wealthy(fake_supabase, monkeypatch)
    d = client.get(URL, headers=headers).get_json()['data']
    assert (d['homes_value'], d['land_value'], d['startup_value'], d['startup_stakes']) == (180000, 50000, 9000, 500)

    # The same sum as the app's hooks/useDashboard.ts.
    items = sum(l['current_value'] for l in d['liabilities'] if 'payoff_amount' not in l)
    debt = sum(l['payoff_amount'] for l in d['liabilities'] if 'payoff_amount' in l)
    shown = (d['account_balance'] + sum(a['value'] for a in d['portfolio']) + d['homes_value'] + d['land_value']
             + d['startup_value'] + items - debt)

    monkeypatch.setattr(BalanceService, 'get_current_balance', staticmethod(lambda _uid: 1000))
    monkeypatch.setattr(ProfileService, 'update_net_worth', staticmethod(lambda *_a: None))
    assert shown == pytest.approx(ProfileService.recalculate_net_worth(uuid.UUID(uid))) == pytest.approx(98700)


def test_one_part_failing_does_not_take_the_dashboard_down(client, fake_supabase, monkeypatch):
    _uid, headers = _wealthy(fake_supabase, monkeypatch)

    def broken(_uid):
        raise RuntimeError('down')
    monkeypatch.setattr('app.game.land.total_value', broken)
    res = client.get(URL, headers=headers)
    assert res.status_code == 200
    assert res.get_json()['data']['land_value'] == 0


def test_the_news_read_does_not_fail(client, fake_supabase, monkeypatch, caplog):
    _uid, headers = _wealthy(fake_supabase, monkeypatch)
    fake_supabase.table('market_news').insert({'headline': 'Bread is up', 'created_at': '2026-12-01'}).execute()
    res = client.get(URL, headers=headers)
    assert [n['headline'] for n in res.get_json()['data']['news']] == ['Bread is up']
    assert 'Dashboard read failed' not in caplog.text
