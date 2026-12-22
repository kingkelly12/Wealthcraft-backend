"""Ending a week with fewer, overlapping trips to the database, and the same money as before."""
import threading
import time
import uuid
from decimal import Decimal

import httpx
import pytest

from app.game import market
from app.services.balance_service import BalanceService
from app.utils.perf import count_trips, parallel
from jobs import monthly_loan_deductions as job
from jobs.monthly_loan_deductions import process_month_for_user
from tests.test_economy import _lines, _player, _rent, wallets  # noqa: F401 (wallets is a fixture)
from tests.test_market import VTI, TECH, BTC


# --- charge first, no balance check before it -----------------------------------------------

def test_try_subtract_charges_or_says_no(wallets):
    wallets['p'] = Decimal('50')
    assert BalanceService.try_subtract('p', 80, 'Rent', 'rent') is False and wallets['p'] == Decimal('50')
    assert BalanceService.try_subtract('p', 30, 'Rent', 'rent') is True and wallets['p'] == Decimal('20')
    assert len(wallets['log']) == 1


def test_try_subtract_raises_anything_but_a_short_balance(monkeypatch):
    def broken(*a, **k):
        raise RuntimeError('connection reset')
    monkeypatch.setattr(BalanceService, 'subtract_balance', staticmethod(broken))
    with pytest.raises(RuntimeError):
        BalanceService.try_subtract('p', 10, 'Rent', 'rent')


def test_rent_you_can_pay_is_paid_and_rent_you_cant_is_missed(fake_supabase, wallets):
    rich, _ = _player(fake_supabase, income=0)
    poor, _ = _player(fake_supabase, income=0)
    wallets[rich], wallets[poor] = Decimal('5000'), Decimal('100')
    _rent(fake_supabase, rich)
    _rent(fake_supabase, poor)
    assert _lines(process_month_for_user(rich))['Rent: Studio']['amount'] == -950.0
    poor_month = process_month_for_user(poor)
    assert 'Missed rent: Studio' in _lines(poor_month) and 'Rent: Studio' not in _lines(poor_month)
    assert not any(who == poor and why.startswith('Monthly Rent') for who, _, why in wallets['log'])


def test_payday_still_runs_if_the_early_reads_fail(fake_supabase, wallets, monkeypatch):
    uid, _ = _player(fake_supabase, income=0)
    wallets[uid] = Decimal('5000')
    _rent(fake_supabase, uid)

    def down(scope):
        raise RuntimeError('timeout')
    monkeypatch.setattr(job, '_prefetch', down)
    assert _lines(process_month_for_user(uid))['Rent: Studio']['amount'] == -950.0


# --- credit score: saved once a payday, not once a loan ---------------------------------------

def test_four_loans_one_credit_score_write(fake_supabase, wallets):
    uid, _ = _player(fake_supabase, income=0, credit=700)
    wallets[uid] = Decimal('10000')
    for i in range(4):
        fake_supabase.rows('liabilities').append({
            'id': f'l{i}', 'user_id': uid, 'name': f'Loan {i}', 'liability_type': 'bank_loan',
            'monthly_payment': 100, 'remaining_balance': 1000, 'remaining_term': 10, 'missed_streak': 0})
    fake_supabase.calls.clear()
    process_month_for_user(uid)
    writes = [p for op, t, p in fake_supabase.calls if op == 'update' and t == 'profiles' and 'credit_score' in (p or {})]
    assert writes == [{'credit_score': 700 + 4 * job.CREDIT_ON_TIME_PAYMENT}]
    profile = next(p for p in fake_supabase.rows('profiles') if p['user_id'] == uid)
    assert profile['credit_score'] == 708


# --- parallel(): safe to nest ----------------------------------------------------------------

def test_nested_parallel_never_waits_on_its_own_pool():
    # 40 tasks at once, each starting its own parallel reads: more than the 16 workers. With one shared
    # pool every worker could end up waiting on reads queued behind them, and the week would hang.
    def outer(i):
        return lambda: sum(parallel(lambda: time.sleep(0.01) or i, lambda: parallel(lambda: 1, lambda: 1)[0]))
    out = {}
    t = threading.Thread(target=lambda: out.setdefault('r', parallel(*(outer(i) for i in range(40)))))
    t.start()
    t.join(timeout=20)
    assert not t.is_alive(), 'nested parallel() deadlocked'
    assert out['r'] == [i + 1 for i in range(40)]


def test_trips_are_counted_including_parallel_ones():
    client = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(200, json=[])))
    get = lambda: client.get('https://db.example/rest/v1/x')   # noqa: E731
    with count_trips() as trips:
        get()
        parallel(get, get, get)
        assert trips() == 4
    get()                                                       # outside the block: not counted
    assert trips() == 4


# --- the market saves each holding's value, and only that -------------------------------------

@pytest.fixture
def exchange(fake_supabase):
    fake_supabase.rows('assets').extend([dict(VTI), dict(TECH), dict(BTC)])
    return fake_supabase


def test_market_saves_only_the_value_of_each_holding(exchange):
    uid = str(uuid.uuid4())
    exchange.rows('profiles').append({'user_id': uid, 'username': 'me', 'net_worth': 0})
    for i, (a, q) in enumerate(((VTI, 10), (TECH, 2), (BTC, Decimal('0.5')))):
        exchange.rows('user_assets').append({'id': f'h{i}', 'user_id': uid, 'asset_id': a['id'], 'name': a['name'],
                                             'asset_type': a['category'], 'quantity': q, 'value': 1, 'purchase_price': 1})
    exchange.calls.clear()
    week = market.advance(uid, 1)
    saves = [p for op, t, p in exchange.calls if op == 'update' and t == 'user_assets']
    assert len(saves) == 3 and all(set(p) == {'value'} for p in saves)
    prices = {r['asset_id']: Decimal(str(r['price'])) for r in exchange.rows('player_market_prices')}
    for h, (a, q) in zip(exchange.rows('user_assets'), ((VTI, 10), (TECH, 2), (BTC, Decimal('0.5')))):
        assert h['value'] == float((prices[a['id']] * Decimal(str(q))).quantize(Decimal('0.01')))
        assert h['quantity'] == q                                # untouched
    assert len(week['moves']) == 3
