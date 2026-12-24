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


class _Blips:
    """The database, but the first time each of these tables is asked for something it fails."""
    def __init__(self, real, *tables):
        self._real, self._down = real, set(tables)

    def __getattr__(self, name):
        return getattr(self._real, name)

    def table(self, name):
        if name in self._down:
            self._down.discard(name)
            raise RuntimeError('timeout')
        return self._real.table(name)


def test_payday_still_runs_if_the_early_reads_fail(fake_supabase, wallets, monkeypatch):
    uid, _ = _player(fake_supabase, income=0)
    wallets[uid] = Decimal('5000')
    _rent(fake_supabase, uid)
    monkeypatch.setattr(job, 'supabase', _Blips(fake_supabase, 'profiles', 'player_rentals', 'liabilities', 'jobs'))
    month = process_month_for_user(uid)
    assert _lines(month)['Rent: Studio']['amount'] == -950.0 and _lines(month)['Electricity, water & Wi-Fi']['amount'] == -90.0
    assert not any(l.get('error') for l in month['lines'])


def test_payday_reads_overlap_and_saves_dont_hold_up_the_next_charge(fake_supabase, wallets, monkeypatch):
    """Counted in waits, not seconds: how many database trips happen one after another."""
    from tests.fakes import _Query
    uid, _ = _player(fake_supabase, income=0)
    wallets[uid] = Decimal('9000')
    _rent(fake_supabase, uid)
    for i in range(6):
        fake_supabase.rows('liabilities').append({'id': f'l{i}', 'user_id': uid, 'name': f'Loan {i}', 'liability_type': 'bank_loan',
                                                  'monthly_payment': 10, 'remaining_balance': 100, 'remaining_term': 10})
        fake_supabase.rows('user_assets').append({'id': f'a{i}', 'user_id': uid, 'name': f'Plot {i}', 'asset_type': 'property',
                                                  'quantity': 1, 'value': 100, 'purchase_price': 100})
    real, wait = _Query.execute, 0.03
    monkeypatch.setattr(_Query, 'execute', lambda self: time.sleep(wait) or real(self))
    trips = len(fake_supabase.calls)
    t = time.perf_counter()
    process_month_for_user(uid, missions=False)
    took, trips = time.perf_counter() - t, len(fake_supabase.calls) - trips
    assert trips > 25 and took < trips * wait / 2


def test_a_save_that_fails_shows_on_the_receipt_and_the_rest_is_kept(fake_supabase, wallets, monkeypatch):
    uid, _ = _player(fake_supabase, income=0)
    wallets[uid] = Decimal('5000')
    for i in 'ab':
        fake_supabase.rows('liabilities').append({'id': i, 'user_id': uid, 'name': f'Loan {i}', 'liability_type': 'bank_loan', 'bank_loan_id': i,
                                                  'monthly_payment': 100, 'remaining_balance': 100, 'remaining_term': 1})
        fake_supabase.rows('bank_loans').append({'id': i, 'status': 'active'})
    real = job._close_loan

    def flaky(liability):
        if liability['id'] == 'a':
            raise RuntimeError('db blip')
        real(liability)
    monkeypatch.setattr(job, '_close_loan', flaky)
    month = process_month_for_user(uid)
    assert [l['label'] for l in month['lines'] if l.get('error')] == ["Couldn't process: Loan a"]
    assert [l['id'] for l in fake_supabase.rows('liabilities')] == ['a']
    assert {r['id']: r['status'] for r in fake_supabase.rows('bank_loans')} == {'a': 'active', 'b': 'completed'}


def test_a_loan_takes_what_there_is_when_you_are_short(fake_supabase, wallets):
    uid, _ = _player(fake_supabase, income=0)
    wallets[uid] = Decimal('30.50')
    for i in range(2):
        fake_supabase.rows('liabilities').append({'id': f'l{i}', 'user_id': uid, 'name': f'Loan {i}', 'liability_type': 'bank_loan',
                                                  'monthly_payment': 100, 'remaining_balance': 1000, 'remaining_term': 10})
    lines = _lines(process_month_for_user(uid))
    assert lines['Loan 0 (part)']['amount'] == -30.5 and wallets[uid] == 0
    owed = {l['id']: l['remaining_balance'] for l in fake_supabase.rows('liabilities')}
    assert owed == {'l0': 972.98, 'l1': 1005.0}         # 1000 - 30.50 + 5% of the 69.50 missed; 1000 + 5% of 100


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
