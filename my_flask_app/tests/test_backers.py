"""Backer rounds: players putting money into each other's startups (app/game/backers.py)."""
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.utils import after_reply
from app.game import backers as B, startup as S, startup_engine as E
from app.game.startup import StartupError
from app.services.balance_service import BalanceService


def ago(**kw):
    return (datetime.now(timezone.utc) - timedelta(**kw)).isoformat()


@pytest.fixture
def g(fake_supabase, monkeypatch):
    """A founder with a company worth a look, and friends with real accounts. Each player has their own wallet."""
    wallets = {}

    def sub(uid, amount, reason, category=''):
        if wallets.get(str(uid), 0) < Decimal(str(amount)):
            raise ValueError('Insufficient funds')
        wallets[str(uid)] -= Decimal(str(amount))
        return {'new_balance': wallets[str(uid)]}

    def add(uid, amount, reason, category=''):
        wallets[str(uid)] = wallets.get(str(uid), Decimal('0')) + Decimal(str(amount))
        return {'new_balance': wallets[str(uid)]}
    monkeypatch.setattr(BalanceService, 'get_current_balance', staticmethod(lambda u: wallets.get(str(u), Decimal('0'))))
    monkeypatch.setattr(BalanceService, 'add_balance', staticmethod(add))
    monkeypatch.setattr(BalanceService, 'subtract_balance', staticmethod(sub))
    monkeypatch.setattr(S, '_net_worth', lambda uid: None)
    monkeypatch.setattr(B, '_later', lambda name, *a: after_reply._run(name, a))

    class G:
        fake = fake_supabase
        money = wallets

        def player(self, name, cash=50_000, worth=100_000, days=100, week=200):
            uid = str(uuid.uuid4())
            fake_supabase.rows('profiles').append({'user_id': uid, 'username': name, 'net_worth': worth, 'created_at': ago(days=days), 'sanity': 60,
                                                   'monthly_income': 0, 'credit_score': 700})
            fake_supabase.rows('player_game_clock').append({'user_id': uid, 'week': week})
            wallets[uid] = Decimal(cash)
            return uid

        def follow(self, a, b):
            fake_supabase.rows('user_follows').append({'id': str(uuid.uuid4()), 'follower_id': a, 'following_id': b})

        def company(self, uid, age=10, **state):
            S.found(uid, 'software', 0, 'Ledgerly', 5000)
            row = S.current(uid)
            row['state'].update({'week': 200 + age, 'age_weeks': age, 'quality': 12.0, **state})
            return row

        def round(self):
            return fake_supabase.rows('startup_raises')[-1]

        def notes(self, uid):
            return [n for n in fake_supabase.rows('notifications') if n['user_id'] == uid]

        def refuse(self, code, fn, *a, **k):
            with pytest.raises(StartupError) as e:
                fn(*a, **k)
            assert e.value.code == code, (e.value.code, e.value.message)
            return e.value.message
    x = G()
    x.f = x.player('fay')
    x.a, x.b, x.c, x.d = (x.player(n) for n in ('amy', 'ben', 'cat', 'dan'))
    return x


def opened(g, goal=5000, **state):
    g.company(g.f, **state)
    B.open_round(g.f, goal, 'problem')
    return g.round()


def funded(g, goal=5000, **state):
    r = opened(g, goal, **state)
    for u in (g.a, g.b, g.c, g.d):
        B.pledge(u, r['id'], goal / 4)
    return r


# --- a round from start to finish -------------------------------------------------------------------------

def test_a_full_round_lands_at_once_and_its_backers_own_a_share(g):
    r = funded(g)
    row = S.current(g.f)
    h = E.backer_holders(row['holders'])[0]
    assert r['status'] == 'funded' and {p['status'] for p in g.fake.rows('startup_pledges')} == {'invested'}
    assert row['state']['cash'] == 10_000 and 'backer_round' not in row['state']
    assert h['share'] == pytest.approx(5000 / (r['price'] + 5000)) and h['backers'] == 4 and h['cap'] == 500_000
    assert sum(x['share'] for x in row['holders']) == pytest.approx(1)
    assert g.money[g.a] == 48_750
    assert 'You' in S.view(g.f)['startup']['cap_table'][0]['name'] and S.view(g.f)['startup']['backers']['open'] is None


def test_the_founder_is_not_richer_and_the_game_says_the_price_not_the_backers(g):
    row = g.company(g.f)
    worth, price = E.paper_value(row['state'], row['holders']), B.offer_terms(row)['price']
    B.open_round(g.f, 5000, 'problem')
    for u in (g.a, g.b, g.c, g.d):
        B.pledge(u, g.round()['id'], 1250)
    row = S.current(g.f)
    assert E.paper_value(row['state'], row['holders']) <= worth
    assert B.offer_terms(row)['price'] == price and not row['state'].get('post') and not row['rounds']
    assert not S.view(g.f)['startup']['investor_confidence']      # players don't judge, bridge or ask for updates


def test_at_half_the_goal_it_lands_when_time_is_up_and_below_it_everyone_is_refunded(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    assert B.tick()['finished'] == 0
    r['closes_at'] = ago(minutes=1)
    assert B.tick()['finished'] == 1 and r['status'] == 'funded' and S.current(g.f)['state']['cash'] == 7500


def test_a_round_that_falls_short_gives_everyone_their_money_back_once(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1000)
    r['closes_at'] = ago(minutes=1)
    B.tick()
    B.tick()
    assert r['status'] == 'failed' and g.money[g.a] == 50_000 and S.current(g.f)['state']['cash'] == 5000
    assert 'backer_round' not in S.current(g.f)['state']
    assert 'back in your account' in g.notes(g.a)[-1]['message']


def test_a_refund_interrupted_halfway_is_finished_later_without_paying_twice(g, monkeypatch):
    r = opened(g)
    B.pledge(g.a, r['id'], 1000)
    B.pledge(g.b, r['id'], 1000)
    r['closes_at'] = ago(minutes=1)
    real, calls = B._rpc, []

    def flaky(name, params):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError('network')
        return real(name, params)
    monkeypatch.setattr(B, '_rpc', flaky)
    B.tick()
    assert r['status'] == 'closing' and g.money[g.a] == 50_000 and g.money[g.b] == 49_000
    B.tick()
    assert g.money[g.b] == 49_000                       # still held by the first try
    r['claimed_at'] = ago(minutes=5)
    B.tick()
    assert r['status'] == 'failed' and g.money[g.a] == g.money[g.b] == 50_000


def test_a_landing_interrupted_after_the_company_was_saved_never_adds_the_money_twice(g):
    r = funded(g)
    r.update(status='closing', claimed_at=ago(minutes=5))
    B.tick()
    row = S.current(g.f)
    assert r['status'] == 'funded' and row['state']['cash'] == 10_000 and len(E.backer_holders(row['holders'])) == 1
    assert len(g.notes(g.a)) == 1                               # and nobody is told twice


def test_a_round_waits_while_the_founders_week_is_being_worked_out(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    r['closes_at'] = ago(minutes=1)
    S.current(g.f)['state']['settling'] = ago(seconds=1)
    B.tick()
    assert r['status'] == 'open' and S.current(g.f)['state']['cash'] == 5000
    S.current(g.f)['state'].pop('settling')
    B.tick()
    assert r['status'] == 'funded'


# --- the end ------------------------------------------------------------------------------------------------

def test_a_sale_pays_backers_first_their_share_and_at_most_100_times(g):
    r = funded(g)
    row = S.current(g.f)
    pay = E.waterfall(1e9, row['holders'])
    key = E.BACKERS + r['id']
    assert pay[key] == 500_000 and pay['founder'] == pytest.approx(1e9 - 500_000)       # the rest is the founder's
    assert E.waterfall(3000, row['holders'])[key] == 3000                                # and first in line when it's little
    S._exit(g.f, row, 'team', 1e6, 'your team', 60)
    assert r['status'] == 'ended' and r['settled_at'] and g.money[g.a] == 50_000        # worth less than put in: money back
    assert {p['status'] for p in g.fake.rows('startup_pledges')} == {'paid'}


def test_an_earn_out_is_the_founders_bet_backers_get_the_cash_price(g, monkeypatch):
    r = funded(g)
    monkeypatch.setattr(S, '_start_earnout', lambda *a: None)
    share = E.backer_holders(S.current(g.f)['holders'])[0]['share']
    S._exit(g.f, S.current(g.f), 'acquisition', 20e6, 'Acme', 60, earnout={'now': 1e4, 'later': 1e4, 'weeks': 104})
    assert float(r['payout']) == pytest.approx(20e6 * share, rel=.01) and r['payout'] > 25_000
    assert float(g.money[g.a]) == pytest.approx(48_750 + r['payout'] / 4, abs=.02)


def test_closing_right_after_raising_pays_backers_before_the_founder(g):
    funded(g)
    founder = g.money[g.f]
    S.close(g.f)
    assert g.money[g.a] == 50_000 and g.money[g.f] == founder + 5000      # the founder's own money, nothing of theirs


def test_a_founders_new_life_still_pays_backers_what_is_left(g):
    r = funded(g)
    S.current(g.f)['state']['cash'] = 2000.0
    founder = g.money[g.f]
    S.reset_for_new_life(g.f)
    assert r['settled_at'] and g.money[g.a] == 48_750 + 500 and g.money[g.f] == founder


def test_selling_or_closing_with_a_round_open_refunds_it(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1000)
    S.close(g.f)
    assert r['status'] == 'failed' and g.money[g.a] == 50_000


def test_backers_that_could_not_be_paid_are_paid_by_the_next_pass(g, monkeypatch):
    r = funded(g)
    monkeypatch.setattr(B, 'settle', lambda *a: (_ for _ in ()).throw(RuntimeError('down')))
    S.close(g.f)
    assert g.money[g.a] == 48_750 and S.current(g.f) is None
    monkeypatch.undo()
    monkeypatch.setattr(S, '_net_worth', lambda uid: None)


def test_tick_pays_an_ended_company_exactly_once(g):
    r = funded(g)
    S.close(g.f)
    r.update(settled_at=None)
    before = dict(g.money)
    B.tick()
    B.tick()
    assert g.money == before and r['settled_at']


def test_a_company_nobody_runs_is_wound_up_after_a_warning(g):
    r = funded(g)
    row = S.current(g.f)
    row['updated_at'] = ago(days=54)
    B.tick()
    B.tick()
    assert r['status'] == 'funded' and len([n for n in g.notes(g.f) if 'needs you' in n['title']]) == 1
    row['updated_at'] = ago(days=61)
    B.tick()
    assert S.current(g.f) is None and g.money[g.a] == 50_000


def test_a_backers_new_life_gives_up_stakes_and_nobody_else_gets_them(g):
    r = funded(g)
    B.new_life(g.a)
    S.close(g.f)
    assert g.money[g.a] == 48_750 and g.money[g.b] == 50_000 and r['settled_at']


def test_a_backers_new_life_takes_money_out_of_an_open_round(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1000)
    B.new_life(g.a)
    assert r['raised'] == 0 and g.money[g.a] == 49_000          # (given up: the new life wipes the wallet anyway)


def test_a_new_life_while_the_round_closes_never_makes_money(g, monkeypatch):
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    r['closes_at'] = ago(minutes=1)
    real = B._life_over
    monkeypatch.setattr(B, '_life_over', lambda row: (B.new_life(g.a), real(row))[1])
    B.tick()
    assert r['status'] == 'funded' and S.current(g.f)['state']['cash'] == 7500 and g.money[g.a] == 48_750


@pytest.mark.parametrize('over', ['between lives', 'burnout', 'too old'])
def test_a_life_that_is_over_cannot_hand_its_money_to_a_friend(g, over):
    r = opened(g)
    p = next(x for x in g.fake.rows('profiles') if x['user_id'] == g.a)
    if over == 'burnout':
        p['sanity'] = 0
    else:
        g.fake.rows('player_lives').append({'user_id': g.a, 'life_number': 0, 'start_age': 49, 'is_current': over == 'too old', 'summary': {}})
    assert 'life is over' in g.refuse('CANT_BACK', B.pledge, g.a, r['id'], 500)
    assert 'life is over' in B.market(g.a)['why_not']


def stopped_halfway(r):
    """The server stopped right after the company was saved: the next pass picks the round up."""
    r.update(status='closing', claimed_at=ago(minutes=5))


def test_a_company_that_closed_before_the_retry_never_refunds_money_it_already_got(g):
    r = funded(g)
    stopped_halfway(r)
    for p in g.fake.rows('startup_pledges'):
        p['status'] = 'held'
    S.current(g.f)['state']['cash'] = 1000.0
    S.close(g.f)
    B.tick()
    B.tick()
    assert r['status'] == 'ended' and r['settled_at'] and sum(g.money[u] - 48_750 for u in (g.a, g.b, g.c, g.d)) == 1000


def test_a_retry_never_shares_out_what_someone_gave_up(g):
    r = funded(g)
    B.new_life(g.a)
    stopped_halfway(r)
    B.tick()
    S.close(g.f)
    assert r['raised'] == 5000 and g.money[g.b] == 50_000 and g.money[g.a] == 48_750


def test_a_retry_tells_only_those_who_have_not_heard(g):
    r = funded(g)
    notes = g.fake.rows('notifications')
    notes[:] = [n for n in notes if not (n['user_id'] == g.a and 'a backer of' in n['title'])]
    stopped_halfway(r)
    B.tick()
    for u in (g.a, g.b, g.c, g.d):
        assert len([n for n in g.notes(u) if 'a backer of' in n['title']]) == 1


def test_a_round_landing_as_the_founder_starts_over_still_pays_its_backers(g, monkeypatch):
    import copy
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    r['closes_at'] = ago(minutes=1)
    claim, current = S._claim, S.current

    def lands_first(*a, **k):
        monkeypatch.setattr(S, '_claim', claim)
        B.finish(r)
        return claim(*a, **k)
    monkeypatch.setattr(S, '_claim', lands_first)
    monkeypatch.setattr(S, 'current', lambda u: copy.deepcopy(current(u)))      # (as read from a real database)
    S.reset_for_new_life(g.f)
    assert r['settled_at'] and g.money[g.a] == g.money[g.b] == 50_000


def test_a_retry_tells_the_founder_once(g, monkeypatch):
    r = funded(g)
    texts = lambda: [m for m in g.fake.rows('cast_messages') if 'Your round closed' in m['body']]
    assert len(texts()) == 1
    stopped_halfway(r)
    B.tick()
    assert len(texts()) == 1
    g.fake.rows('cast_messages').clear()
    stopped_halfway(r)
    B.tick()
    assert len(texts()) == 1 and r['status'] == 'funded'


# --- keeping it fair --------------------------------------------------------------------------------------------

def test_new_accounts_and_new_players_cannot_back_anyone(g):
    r = opened(g)
    assert '13 more days' in g.refuse('CANT_BACK', B.pledge, g.player('new', days=1), r['id'], 500)
    fresh = g.player('fresh', week=10)
    assert '43 more weeks' in g.refuse('CANT_BACK', B.pledge, fresh, r['id'], 500)
    g.fake.rows('player_lives').append({'user_id': fresh, 'is_current': False, 'summary': {'weeks_lived': 60}})
    g.fake.rows('player_lives').append({'user_id': fresh, 'is_current': True, 'start_age': 18, 'summary': None})
    B.pledge(fresh, r['id'], 500)                                         # an earlier life counts


def test_one_person_cannot_fund_a_round_alone(g):
    r = opened(g, 15000)
    rich = g.player('rich', cash=10**7, worth=10**8)
    assert '$3,750' in g.refuse('OVER_LIMIT', B.pledge, rich, r['id'], 5000)
    B.pledge(rich, r['id'], 3750)
    g.refuse('CANT_BACK', B.pledge, rich, r['id'], 100)
    r['closes_at'] = ago(minutes=1)
    B.tick()
    assert r['status'] == 'failed'


def test_a_backer_risks_at_most_a_tenth_of_their_net_worth_in_one_company(g):
    r = opened(g, 40000)
    p = g.player('small', cash=9000, worth=20_000)
    assert '$2,000' in g.refuse('OVER_LIMIT', B.pledge, p, r['id'], 2500)
    B.pledge(p, r['id'], 2000)
    assert '10%' in g.refuse('CANT_BACK', B.pledge, p, r['id'], 100)
    assert '10%' in g.refuse('CANT_BACK', B.pledge, g.player('broke', worth=500), r['id'], 100)


def test_no_backing_yourself_a_borrower_a_lender_or_someone_who_just_backed_you(g):
    r = opened(g)
    g.refuse('CANT_BACK', B.pledge, g.f, r['id'], 500)
    loans = g.fake.rows('p2p_loans')
    for lender, borrower in ((g.f, g.a), (g.a, g.f)):
        loans[:] = [{'id': 'l', 'lender_id': lender, 'borrower_id': borrower, 'status': 'active'}]
        assert 'loan' in g.refuse('CANT_BACK', B.pledge, g.a, r['id'], 500)
    loans[:] = [{'id': 'l', 'lender_id': g.f, 'borrower_id': None, 'offered_to': g.a, 'status': 'pending'}]
    g.refuse('CANT_BACK', B.pledge, g.a, r['id'], 500)
    loans[:] = [{'id': 'l', 'lender_id': g.f, 'borrower_id': g.b, 'status': 'active'}]      # someone else's loan
    B.pledge(g.a, r['id'], 1250)
    g.company(g.a)
    B.open_round(g.a, 5000, 'problem')
    assert 'back me' in g.refuse('CANT_BACK', B.pledge, g.f, g.round()['id'], 500)


def test_no_loans_between_a_backer_and_the_founder(client, g):
    from tests.conftest import make_token
    r = funded(g)
    g.follow(g.a, g.f)
    head = lambda u: {'Authorization': f'Bearer {make_token(u)}'}
    body = {'amount': 1000, 'interest_rate': 5, 'term_months': 12}
    for me, other in ((g.a, g.f), (g.f, g.a)):
        assert client.post('/api/loans/p2p/request/', json={**body, 'lender_id': other}, headers=head(me)).get_json()['error'] == 'BACKER'
        assert client.post('/api/loans/p2p/offer/', json={**body, 'offered_to': other}, headers=head(me)).get_json()['error'] == 'BACKER'
    g.fake.rows('p2p_loans').append({'id': 'o', 'lender_id': g.f, 'status': 'pending', 'amount': 1000, 'interest_rate': 5, 'term_months': 12})
    assert client.post('/api/loans/p2p/accept/', json={'loan_id': 'o'}, headers=head(g.a)).get_json()['error'] == 'BACKER'
    S.close(g.f)
    assert B.tied(g.a, g.f) is None and r


def test_a_backed_founder_keeps_a_normal_salary(g):
    funded(g, founder_salary=20_000)
    assert S.current(g.f)['state']['founder_salary'] == S.SALARY_NORMAL['build']
    g.refuse('TOO_MUCH', S.set_salary, g.f, 5000)
    S.set_salary(g.f, 500)


@pytest.mark.parametrize('state,offers,word', [
    ({'closing': {'id': 'x'}}, [], 'buy'), ({}, [{'kind': 'acquisition', 'id': 'o', 'price': 1e6}], 'buy'),
    ({'raising': {'round': 'pre-seed', 'weeks_left': 3}}, [], 'investors'), ({}, [{'kind': 'term_sheet', 'id': 't'}], 'investors'),
    ({'crunch': {'short': 5}}, [], 'pay its team'), ({'age_weeks': 2}, [], '4 weeks'), ({'quality': 6.2}, [], "needs to be 10, and it's 6"), ({'last_backers_week': 205}, [], '21 game weeks')])
def test_when_a_round_cannot_be_opened(g, state, offers, word):
    row = g.company(g.f)
    row['state'].update(state)
    row['offers'] = offers
    assert word in B._why_not_open(row)
    g.refuse('CANT_RAISE', B.open_round, g.f, 5000, 'problem')
    assert not g.fake.rows('startup_raises')


def test_while_a_round_is_open_nothing_that_would_tip_off_a_friend_can_happen(g, monkeypatch):
    opened(g)
    s = S.current(g.f)['state']
    monkeypatch.setattr(E, 'offer_chance', lambda *a: 1.0)
    offers = []
    S._offers_week(g.f, S.current(g.f), s, [], {}, __import__('random').Random(1), offers, 211)
    assert offers == []
    g.refuse('ROUND_OPEN', S.start_raise, g.f)
    g.refuse('ROUND_OPEN', S.pivot, g.f, 1)
    g.refuse('CANT_RAISE', B.open_round, g.f, 5000, 'problem')


def test_a_company_that_ran_out_of_money_refunds_its_round(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    B.pledge(g.b, r['id'], 1250)
    S.current(g.f)['state']['crunch'] = {'short': 10}
    g.refuse('ROUND_CLOSED', B.pledge, g.c, r['id'], 1000)
    r['closes_at'] = ago(minutes=1)
    B.tick()
    assert r['status'] == 'failed' and g.money[g.a] == 50_000


def test_money_can_be_taken_back_until_the_last_day(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1000)
    B.take_back(g.a, r['id'])
    assert g.money[g.a] == 50_000 and r['raised'] == 0
    B.pledge(g.a, r['id'], 500)
    assert r['raised'] == 500 and B.market(g.a)['rounds'][0]['mine'] == 500
    r['closes_at'] = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
    g.refuse('TOO_LATE', B.take_back, g.a, r['id'])


def test_calling_off_a_round_cannot_be_used_to_ping_everyone_again(g):
    r = opened(g)
    B.cancel_round(g.f)
    assert 'tomorrow' in S.view(g.f)['startup']['backers']['why_not']
    g.refuse('TOO_SOON', B.open_round, g.f, 5000, 'problem')
    r['opened_at'] = ago(hours=25)
    B.open_round(g.f, 5000, 'problem')


def test_a_screen_refreshing_as_the_round_opens_does_not_lose_it(g, monkeypatch):
    g.company(g.f)
    real = S._save

    def save(row, *a, **k):
        out = real(row, *a, **k)
        if row['state'].get('backer_round') and not g.fake.rows('startup_raises'):
            assert 'opening' in B.founder_view(g.f, S.current(g.f))['why_not']
        return out
    monkeypatch.setattr(S, '_save', save)
    B.open_round(g.f, 5000, 'problem')
    assert B.founder_view(g.f, S.current(g.f))['open'] and S.round_open(S.current(g.f)['state'])


def test_a_mark_with_no_round_behind_it_is_forgotten_after_a_while(g):
    row = g.company(g.f)
    until = datetime.now(timezone.utc) + timedelta(days=B.ROUND_DAYS)
    row['state']['backer_round'] = {'id': 'none', 'until': until.isoformat()}
    assert not B.founder_view(g.f, S.current(g.f))['open'] and 'backer_round' in S.current(g.f)['state']
    S.current(g.f)['state']['backer_round']['until'] = (until - timedelta(minutes=11)).isoformat()
    B.founder_view(g.f, S.current(g.f))
    assert 'backer_round' not in S.current(g.f)['state']


@pytest.mark.parametrize('over', ['between lives', 'burnout', 'too old'])
def test_a_founder_whose_life_is_over_cannot_raise(g, over):
    row = g.company(g.f)
    if over == 'burnout':
        next(x for x in g.fake.rows('profiles') if x['user_id'] == g.f)['sanity'] = 0
    else:
        g.fake.rows('player_lives').append({'user_id': g.f, 'life_number': row['life_number'], 'start_age': 49, 'is_current': over == 'too old', 'summary': {}})
    g.refuse('LIFE_OVER', B.open_round, g.f, 5000, 'problem')


@pytest.mark.parametrize('prefs', [[], [(.15, 1.5e6)], [(.15, 2e6), (.2, 8e6)], [(.1, 3e7)]])
def test_the_estimate_is_what_a_sale_would_really_pay(g, prefs):
    row = g.company(g.f, stage='fit', customers=300)
    for i, (share, pref) in enumerate(prefs):
        for h in row['holders']:
            h['share'] *= 1 - share
        row['holders'].append({'key': f'inv:{i}', 'name': 'Fund', 'kind': 'preferred', 'share': share, 'pref': pref, 'invested': pref})
    B.open_round(g.f, 5000, 'problem')
    r = g.round()
    x = B.market(g.a)['rounds'][0]['example']
    for u in (g.a, g.b, g.c, g.d):
        B.pledge(u, r['id'], 1250)
    pay = E.waterfall(x['sale'], S.current(g.f)['holders'])[E.BACKERS + r['id']]
    assert x['per_dollar'] == pytest.approx(pay / 5000, abs=.001)
    if prefs in ([], [(.1, 3e7)]):          # (in between, it depends on the idea's price)
        assert (x['per_dollar'] == 0) == bool(prefs)


def test_a_round_you_just_filled_says_it_is_closing(g, monkeypatch):
    r = opened(g)
    assert B.pledge(g.a, r['id'], 1250)['stakes'][0]['closing'] is False
    B.pledge(g.b, r['id'], 1250)
    B.pledge(g.c, r['id'], 1250)
    monkeypatch.setattr(B, '_later', lambda *a: None)
    assert B.pledge(g.d, r['id'], 1250)['stakes'][0]['closing'] is True


def test_the_list_only_looks_up_names_it_shows_and_a_few_at_a_time(g, monkeypatch):
    r = opened(g, 40000)
    for i in range(8):
        B.pledge(g.player(f'p{i}'), r['id'], 100)
    real, seen = B._people, []
    monkeypatch.setattr(B, '_people', lambda ids: (seen.append(set(ids)), real(ids))[1])
    m = B.market(g.a)['rounds'][0]
    assert len(seen[0]) == 4 and m['backer_count'] == 8 and m['backers'] == ['p0', 'p1', 'p2']
    ids = [g.player(f'q{i}') for i in range(230)]
    assert len(real(ids)) == 230


def test_one_broken_company_never_hides_the_others(g):
    opened(g)
    for u in (g.b, g.c):
        g.company(u)
    B.open_round(g.b, 5000, 'build')
    S.current(g.f)['holders'].append({'key': 'x', 'kind': 'preferred', 'share': .1})
    S.current(g.c)['state'].pop('customers')
    m = B.market(g.a)
    assert [x['company']['founder']['username'] for x in m['rounds']] == ['ben'] and m['companies'] == []


# --- who sees it, who hears ----------------------------------------------------------------------------------------

def test_a_private_round_is_only_for_the_friends_asked_and_asks_are_limited(g):
    row = g.company(g.f)
    g.refuse('NOT_FRIENDS', B.open_round, g.f, 5000, 'problem', False, [g.a])
    for u in (g.a, g.b, g.c, g.d):
        g.follow(u, g.f)
    g.refuse('NOBODY', B.open_round, g.f, 5000, 'problem', False, [])
    g.refuse('TOO_MANY', B.open_round, g.f, 5000, 'problem', False, [g.a, g.b, g.c, g.d])
    B.open_round(g.f, 5000, 'problem', False, [g.a, g.b])
    r = g.round()
    assert B.market(g.a)['rounds'][0]['asked'] and not B.market(g.c)['rounds']
    g.refuse('NOT_FOUND', B.pledge, g.c, r['id'], 500)
    assert 'asked you' in g.notes(g.a)[-1]['title'] and not g.notes(g.c)
    g.refuse('ASKED', B.ask_friends, g.f, [g.a])
    B.decline(g.a, r['id'])
    B.cancel_round(g.f)
    assert 'already said no' in g.refuse('SAID_NO', B.open_round, g.f, 5000, 'problem', False, [g.a])
    assert row['state'] is not None


def test_saying_no_takes_a_private_request_off_the_list(g):
    g.company(g.f)
    g.follow(g.a, g.f)
    B.open_round(g.f, 5000, 'problem', False, [g.a])
    assert len(B.market(g.a)['rounds']) == 1 and B.decline(g.a, g.round()['id'])['rounds'] == []
    assert B.market(g.a)['said_no'] == [g.round()['id']] and B.market(g.b)['said_no'] == []
    assert B.market(g.f)['rounds'][0]['own']


def test_leaving_and_coming_back_is_news_only_once(g):
    r = opened(g)
    fan = g.player('fan')
    g.follow(fan, g.a)
    for _ in range(4):
        B.pledge(g.a, r['id'], 100)
        B.take_back(g.a, r['id'])
    B.pledge(g.a, r['id'], 100)
    B.pledge(g.a, r['id'], 100)
    assert len(g.notes(fan)) == 1 and len([n for n in g.notes(g.f) if 'put $' in n['title']]) == 1


def test_the_sheet_knows_what_is_paid_before_you(g):
    opened(g)
    assert B.market(g.a)['rounds'][0]['ahead'] == 0
    row = S.current(g.f)
    row['holders'].append({'key': 'inv:seed', 'name': 'Fund', 'kind': 'preferred', 'share': .2, 'pref': 500_000, 'invested': 500_000})
    row['state']['debt'] = 1000
    assert B.market(g.a)['rounds'][0]['ahead'] == 501_000


def test_backers_are_paid_after_the_founder_has_their_answer(g, monkeypatch):
    r = funded(g)
    waiting = []
    monkeypatch.setattr(B, '_later', lambda *a: waiting.append(a))
    S.close(g.f)
    assert g.money[g.a] == 48_750 and r['status'] == 'funded'
    for name, *args in waiting:
        after_reply._run(name, args)
    B.tick()
    assert r['status'] == 'ended' and g.money[g.a] == 50_000


def test_people_who_asked_to_be_told_are_pushed_and_followers_see_it_in_the_app(g, monkeypatch):
    pushed = []
    from app.services.push_notification_service import ExpoPushService
    monkeypatch.setattr(ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, supabase_client, user_notifications, notification_type='x': pushed.extend(n['user_id'] for n in user_notifications)))
    row = g.company(g.f)
    B.watch(g.a, row['id'])
    B.watch(g.a, row['id'])
    g.follow(g.a, g.f)
    g.follow(g.b, g.f)
    B.open_round(g.f, 5000, 'problem')
    r = g.round()
    assert pushed == [g.a] and len(g.notes(g.a)) == len(g.notes(g.b)) == 1 and not g.notes(g.c)
    g.follow(g.d, g.c)
    B.pledge(g.c, r['id'], 500)
    B.pledge(g.b, r['id'], 500)
    assert pushed == [g.a, g.f]                                             # the founder's phone buzzes once for both
    assert len([n for n in g.notes(g.f) if 'put $500' in n['title']]) == 2 and 'cat backed' in g.notes(g.d)[-1]['title']
    r['closes_at'] = (datetime.now(timezone.utc) + timedelta(hours=20)).isoformat()
    B.tick()
    B.tick()
    assert pushed == [g.a, g.f, g.a]                                        # one reminder, to who hasn't decided


def test_the_market_never_shows_hidden_numbers_and_puts_friends_first(g):
    opened(g)
    g.company(g.b)
    B.open_round(g.b, 5000, 'build')
    g.round()['closes_at'] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
    g.company(g.d)
    g.follow(g.a, g.f)
    m = B.market(g.a)
    assert [r['company']['founder']['username'] for r in m['rounds']] == ['fay', 'ben']
    assert [c['founder']['username'] for c in m['companies']] == ['dan']
    text = str(m)
    for hidden in ('pmf', 'market', 'learning', 'crowd'):
        assert f"'{hidden}'" not in text
    assert m['rounds'][0]['most'] == 1250 and m['rounds'][0]['odds']['lost'] == 7
    assert B.market(g.f)['rounds'][-1]['own'] or B.market(g.f)['rounds'][0]['own']


def test_stakes_count_in_net_worth_but_never_more_than_was_put_in(g):
    r = opened(g)
    B.pledge(g.a, r['id'], 1250)
    assert B.stakes_value(g.a) == 1250
    for u in (g.b, g.c, g.d):
        B.pledge(u, r['id'], 1250)
    row = S.current(g.f)
    B.mark(row)
    assert B.stakes_value(g.a) == 1250
    row['state'].update(cash=1000.0)
    B.mark(row)
    assert B.stakes_value(g.a) == 250
    row['state'].update(post=9e9, last_round_week=210)
    B.mark(row)
    assert B.stakes_value(g.a) == 1250 and S.paper_value_of(g.a) == 1250


def test_a_backed_companys_week_still_settles_and_revalues_stakes(g):
    r = funded(g)
    row = S.current(g.f)
    row['founded_week'] = 200
    line = S.settle_week(g.f, 211)
    assert line and 0 < r['mark'] <= 1 and S.current(g.f)['state']['week'] == 211


def test_the_routes(client, g):
    from tests.conftest import make_token
    head = lambda u: {'Authorization': f'Bearer {make_token(u)}'}
    g.company(g.f)
    d = client.post('/api/startup/backers/', json={'goal': 5000, 'pitch': 'problem'}, headers=head(g.f)).get_json()
    assert d['success'] and d['data']['startup']['backers']['open']['goal'] == 5000
    rid = g.round()['id']
    assert client.post(f'/api/startup/market/{rid}/', json={'amount': 500}, headers=head(g.a)).get_json()['data']['stakes'][0]['status'] == 'held'
    assert client.get('/api/startup/market/', headers=head(g.b)).get_json()['data']['rounds'][0]['raised'] == 500
    assert client.delete(f'/api/startup/market/{rid}/', headers=head(g.a)).get_json()['success']
    assert client.post('/api/startup/market/nope/', json={'amount': 500}, headers=head(g.a)).status_code == 404
    assert client.delete('/api/startup/backers/', headers=head(g.f)).get_json()['data']['startup']['backers']['open'] is None
    from tests.conftest import TEST_CRON_SECRET
    assert client.post('/api/cron/cast-pushes/', headers={'X-Cron-Secret': TEST_CRON_SECRET, 'Authorization': f'Bearer {TEST_CRON_SECRET}'}).status_code == 200


# --- a company's own page ------------------------------------------------------------------------------------

def test_the_company_page_tells_its_story_and_nothing_hidden(g):
    r = funded(g)
    row = S.current(g.f)
    row['rounds'] = [{'round': 'pre-seed', 'label': 'Pre-seed', 'investor': 'Kite Capital', 'amount': 250000, 'post': 3e6, 'week': 206}]
    for week, stage, events in ((203, 'build', ['prototype']), (208, 'fit', ['launch', 'paying']), (209, 'scale', ['scale'])):
        g.fake.rows('startup_weeks').append({'startup_id': row['id'], 'week': week, 'stage': stage, 'customers': week, 'revenue': 10, 'events': events})
    p = B.company_page(g.b, row['id'])
    story = {x['text']: x['week'] for x in p['story']}
    assert story['The first prototype worked'] == 4 and story['Launched'] == 9 and story['Passed $1M a year in revenue'] == 10
    assert story['Raised $250k from Kite Capital (Pre-seed)'] == 7 and story['Raised $5,000 from 4 players'] and p['story'][-1]['text'].startswith('Founded')
    assert [c['customers'] for c in p['chart']] == [203, 208, 209] and p['backer_count'] == 4 and len(p['backers']) == 4 and '1250' not in str(p['backers'])
    assert p['stakes'][0]['status'] == 'invested' and p['round'] is None and not p['own']
    for hidden in ("'pmf'", "'market'", "'learning'", "'crowd'", "'you_got'", "'founder_salary'", "'offers'"):
        assert hidden not in str(p)
    assert r['status'] == 'funded'


def test_the_company_page_shows_its_round_only_to_those_who_may_see_it(g):
    g.company(g.f)
    g.follow(g.a, g.f)
    B.open_round(g.f, 5000, 'problem', False, [g.a])
    sid = S.current(g.f)['id']
    assert B.company_page(g.a, sid)['round']['asked'] and B.company_page(g.f, sid)['round']['own']
    assert B.company_page(g.b, sid)['round'] is None and 'raising' not in str(B.company_page(g.b, sid)).lower()
    B.decline(g.a, g.round()['id'])
    assert B.company_page(g.a, sid)['round'] is None


def test_a_friends_only_rounds_backers_are_named_only_to_those_in_it(g):
    g.company(g.f)
    for u in (g.a, g.b, g.c, g.d):
        g.follow(u, g.f)
    B.open_round(g.f, 5000, 'problem', False, [g.a, g.b, g.c])
    for u in (g.a, g.b, g.c):
        B.pledge(u, g.round()['id'], 1250)
    g.round()['closes_at'] = ago(minutes=1)
    B.finish(g.round())
    sid = S.current(g.f)['id']
    assert g.round()['status'] == 'funded'
    assert len(B.company_page(g.a, sid)['backers']) == len(B.company_page(g.f, sid)['backers']) == 3
    p = B.company_page(g.d, sid)
    assert p['backers'] == [] and p['backer_count'] == 3


def test_the_company_page_agrees_with_the_list(g):
    opened(g)
    B.pledge(g.b, g.round()['id'], 500)
    listed = B.market(g.a)['rounds'][0]
    assert B.company_page(g.a, S.current(g.f)['id'])['round'] == listed


def test_the_page_of_a_company_that_ended(g):
    r = funded(g)
    sid = S.current(g.f)['id']
    S._exit(g.f, S.current(g.f), 'team', 1e6, 'your team', 211)
    p = B.company_page(g.a, sid)
    assert p['backer_count'] == 4 and len(p['backers']) == 4        # they were in it to the end
    assert p['status'] == 'sold' and p['story'][0]['text'] == 'Sold for $1.0M' and p['stakes'][0]['status'] == 'paid' and r['settled_at']
    assert 'You got' not in str(p)


def test_a_company_left_behind_by_a_new_life_is_only_there_for_its_backers(g):
    funded(g)
    sid = S.current(g.f)['id']
    S.reset_for_new_life(g.f)
    assert B.company_page(g.a, sid)['status'] == 'closed'
    g.refuse('NOT_FOUND', B.company_page, g.player('zed'), sid)
    g.refuse('NOT_FOUND', B.company_page, g.a, str(uuid.uuid4()))


def test_the_company_page_route(client, g):
    from tests.conftest import make_token
    head = {'Authorization': f'Bearer {make_token(g.a)}'}
    sid = g.company(g.f)['id']
    assert client.get(f'/api/startup/companies/{sid}/', headers=head).get_json()['data']['company']['name'] == 'Ledgerly'
    assert client.get('/api/startup/companies/nope/', headers=head).status_code == 404
    assert client.get(f'/api/startup/companies/{sid}/').status_code == 401


def test_the_page_and_the_list_say_no_before_you_pick_an_amount(g):
    r = opened(g)
    seen = lambda: [x['round'] if 'round' in x else x['rounds'][0] for x in (B.company_page(g.a, r['startup_id']), B.market(g.a))]
    assert all(x['why_not'] is None and x['most'] == 1250 for x in seen())
    S.current(g.f)['state']['crunch'] = {'short': 5}
    why = g.refuse('ROUND_CLOSED', B.pledge, g.a, r['id'], 500)
    assert all(x['why_not'] == why and x['most'] == 0 for x in seen())
    S.current(g.f)['state']['crunch'] = None
    for loan in ({'lender_id': g.a, 'borrower_id': g.f}, {'lender_id': g.f, 'borrower_id': g.a}, {'lender_id': g.f, 'borrower_id': None, 'offered_to': g.a}):
        g.fake.rows('p2p_loans')[:] = [{'id': 'l', 'status': 'active', 'offered_to': None, **loan}]
        why = g.refuse('CANT_BACK', B.pledge, g.a, r['id'], 500)
        assert 'loan' in why and all(x['why_not'] == why for x in seen())
    g.fake.rows('p2p_loans')[:] = [{'id': 'l', 'status': 'active', 'lender_id': g.b, 'borrower_id': g.f, 'offered_to': None}]
    assert all(x['why_not'] is None for x in seen())        # somebody else's loan is none of yours
    g.fake.rows('startup_pledges').append({'id': 'q', 'raise_id': 'z', 'startup_id': 'z', 'founder_id': g.a, 'user_id': g.f, 'amount': 100,
                                           'status': 'held', 'created_at': ago(days=1)})
    why = g.refuse('CANT_BACK', B.pledge, g.a, r['id'], 500)
    assert 'I back you' in why and all(x['why_not'] == why for x in seen())


def test_a_sale_paid_partly_later_says_so(g):
    g.company(g.f)
    row = S.current(g.f)
    S._exit(g.f, row, 'team', 3e6, 'a buyer', 211, earnout={'now': 2e6, 'later': 1e6})
    assert B.company_page(g.a, row['id'])['story'][0]['text'] == 'Sold for $2.0M now, up to $1.0M later'


# --- up to 100 times ----------------------------------------------------------------------------------------

def test_a_new_round_pays_up_to_100_times_and_says_so(g):
    r = opened(g)
    card = B.market(g.a)['rounds'][0]
    assert card['most_back'] == 100 and card['odds'] == E.BACKER_ODDS['build'] and B.market(g.a)['most_back'] == 100
    assert B.founder_view(g.f, S.current(g.f))['most_back'] == 100
    for u in (g.a, g.b, g.c, g.d):
        B.pledge(u, r['id'], 1250)
    holders, key = S.current(g.f)['holders'], E.BACKERS + r['id']
    share = E.backer_holders(holders)[0]['share']
    assert E.waterfall(100e6, holders)[key] == pytest.approx(100e6 * share)                          # its whole share...
    assert 100e6 * share > 5 * 5000                                                                  # ...past 5 times
    huge = E.waterfall(1e9, holders)
    assert huge[key] == 500_000 and sum(huge.values()) == pytest.approx(1e9)                         # and never past 100


def test_a_round_opened_at_5_times_stays_at_5_times(g):
    """Open when the cap changed: its founder agreed to 5, whenever it lands. Its backers see 5, and its old odds."""
    r = opened(g)
    del r['company']['cap']
    market = B.market(g.a)
    card = market['rounds'][0]
    assert card['most_back'] == 5 == market['most_back'] and card['odds'] == E.FIRST_BACKER_ODDS['build']
    assert B.company_page(g.a, r['startup_id'])['round']['most_back'] == 5
    for u in (g.a, g.b, g.c, g.d):
        B.pledge(u, r['id'], 1250)
    holders = S.current(g.f)['holders']
    assert E.backer_holders(holders)[0]['cap'] == 25_000
    assert E.waterfall(100e6, holders)[E.BACKERS + r['id']] == 25_000


def test_a_big_sale_pays_each_backer_their_part_of_it(g):
    r = funded(g)
    row = S.current(g.f)
    key = E.BACKERS + r['id']
    pot = E.waterfall(50e6, row['holders'])[key]
    B.settle(r, {**row, 'status': 'sold', 'outcome': {'kind': 'sold', 'price': 50e6, 'backers': {key: pot}}})
    assert pot > 5 * 5000 and float(g.money[g.a]) == pytest.approx(48_750 + pot / 4, abs=.02)


def test_the_price_rises_with_revenue():
    s = {'sector': 'software', 'stage': 'grow', 'quality': 60, 'customers': 100.0, 'pmf': .5}
    prices = []
    for n in (50, 100, 200, 400):
        s['customers'] = float(n)
        prices.append(E.backer_price(s, E.team_power([])))
    assert prices[0] >= 5e6 and prices == sorted(prices)


def test_what_backers_are_told_matches_what_happens():
    """The odds and the average returns, from simulated founders (tests/backer_returns.py). Wide bands: it's luck."""
    from tests import backer_returns as R
    got = R.summary(R.stakes(25))
    for st in ('build', 'fit', 'grow'):
        assert abs(got[st]['lost'] * 10 - E.BACKER_ODDS[st]['lost']) <= 1.5, st
        assert abs(got[st]['ten'] * 10 - E.BACKER_ODDS[st]['ten']) <= 1, st
        assert got[st]['full'] < .05 and 1.2 <= got[st]['mean'] <= 8, st
    assert got['scale']['lost'] < got['build']['lost'] and 2.5 <= got['scale']['good'] <= 9


def test_moving_up_a_stage_never_makes_a_company_cheaper(monkeypatch):
    """Whoever backs it the week before never pays more than whoever waits: every stage change of real runs."""
    import random
    from tests import startup_policies as P
    gates, moves = E.gates, []

    def watch(s, team, power, rng):
        was, before = s['stage'], E.backer_price(s, power)
        out = gates(s, team, power, rng)
        if s['stage'] != was:
            moves.append((f"{was}>{s['stage']}", before, E.backer_price(s, power)))
        return out
    monkeypatch.setattr(E, 'gates', watch)
    for sector in E.SECTORS:
        for i in range(40):
            P.Founder(sector, 'good', random.Random(f'moves:{sector}:{i}')).run()
    assert {m[0] for m in moves} == {'build>fit', 'fit>grow', 'grow>scale', 'scale>lead'}
    assert [m for m in moves if m[2] < m[1]] == []


def _big(g):
    """A backed company worth a lot, with little in the bank."""
    r = funded(g)
    s = S.current(g.f)['state']
    s.update({'stage': 'scale', 'customers': 20_000.0, 'cash': 1000.0, 'quality': 80.0})
    assert E.quick_sale_value(s) > 1e6
    return r


@pytest.mark.parametrize('end', ['shutdown', 'idle', 'new_life'])
def test_a_valuable_company_that_ends_without_a_sale_pays_its_backers_a_quick_sale(g, end):
    r = _big(g)
    row = S.current(g.f)
    value, share, founder = E.quick_sale_value(row['state']), E.backer_holders(row['holders'])[0]['share'], g.money[g.f]
    S.close(g.f, end, row=row, week=300)
    assert float(r['payout']) == pytest.approx(max(5000, (value + 1000) * share), rel=.01) and r['settled_at']
    assert g.money[g.f] - founder <= 1000                       # the founder: what was in the bank at most
    assert 'sold off' in g.notes(g.a)[-1]['message']
    paid = g.money[g.a]
    B.tick()
    assert g.money[g.a] == paid                                 # once


def test_a_company_nobody_stays_with_is_worth_only_its_cash(g):
    r = funded(g)
    S.current(g.f)['state'].update({'stage': 'fit', 'customers': 500.0, 'cash': 2000.0})
    S.reset_for_new_life(g.f)
    assert float(r['payout']) == 2000 and 'sold off' not in g.notes(g.a)[-1]['message']


def test_debts_are_paid_before_a_quick_sale_reaches_backers(g):
    r = _big(g)
    S.current(g.f)['state']['debt'] = 1e12
    S.reset_for_new_life(g.f)
    assert float(r['payout']) == 0


def test_every_stake_and_round_says_its_own_limit(g):
    r = funded(g)
    assert B.market(g.a)['stakes'][0]['most_back'] == 100
    del r['company']['cap']
    m = B.market(g.a)
    assert m['stakes'][0]['most_back'] == 5 and m['new_most_back'] == 100


def test_big_companies_show_a_good_result_not_100_times(g):
    r = opened(g)
    assert B.market(g.a)['rounds'][0]['good'] is None           # early on, 100 is possible
    r['stage'] = 'lead'
    assert B.market(g.a)['rounds'][0]['good'] == 2
    del r['company']['cap']
    assert B.market(g.a)['rounds'][0]['good'] is None           # an old round: 5 at most, said as it was
