"""Running a business week by week (app/game/business.py, app/game/business_lines.py)."""
import itertools
import statistics
import string
from decimal import Decimal

import pytest

from app.game import business as B, business_lines as L, cast, week_service


class Summary:
    def __init__(self):
        self.lines, self.notes = [], []

    def credit(self, amount, label, detail=None, note=None):
        self.lines.append(('credit', float(amount), label))

    def note(self, label, note):
        self.notes.append((label, note))


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 700})
    fake_supabase.rows('player_game_clock').append({'user_id': user_id, 'week': 10, 'banked_weeks': 50,
                                                    'bank_updated_on': week_service._today().isoformat()})
    balance['amount'] = Decimal('5000')
    return user_id


def _own(fake, uid, name='Mama Mboga Kiosk', income=1300, risk='medium', qty=1, held=3, hid=None):
    if not any(a['name'] == name for a in fake.rows('assets')):
        fake.rows('assets').append({'name': name, 'monthly_income': income, 'risk_level': risk, 'category': 'business'})
    hid = hid or f'ua-{len(fake.rows("user_assets")) + 1}'
    fake.rows('user_assets').append({'id': hid, 'user_id': uid, 'name': name, 'asset_type': 'business', 'quantity': qty,
                                     'months_held': held, 'value': 9000, 'purchase_price': 9000})
    return hid


def _sanity(fake, uid):
    return next(p for p in fake.rows('profiles') if p['user_id'] == uid)['sanity']


# --- the lines -------------------------------------------------------------------------------------

def test_every_catalogue_kind_is_known_and_specific_words_win():
    assert L.kind_of('Co-working Space') == 'venue' and L.emoji_of('Co-working Space') == '🪑'
    assert L.kind_of('Barber Shop') == 'beauty' and L.emoji_of('Day Spa') == '🧖'
    assert set(B.ECON) == set(L.KINDS) == set(B.LEVERS_BY_KIND)
    for kind, levers in B.LEVERS_BY_KIND.items():
        assert len(levers) == 2 and levers[0] == 'price' and all(lv in B.LEVERS for lv in levers)


def test_owner_texts_have_two_short_replies_and_fill_their_names():
    assert len(L.TEXTS) >= 100 and len({t[0] for t in L.TEXTS}) == len(L.TEXTS)
    names = {'staff', 'biz'}
    for key, kinds, who, body, replies in L.TEXTS:
        assert kinds == 'any' or {k for k in kinds if k[0] != '~'} <= set(L.KINDS), key
        assert len(replies) == 2, key
        fields = {f for _, f, _, _ in string.Formatter().parse(body) if f}
        assert fields <= names, key
        body.format(staff='Kevin', biz='Kiosk')
        for r in replies:
            assert len(r['label']) <= 30 and (r['response'] or 'chance' in r['fx']), key
            assert set(r['fx']) <= {'rep', 'demand', 'cost', 'cap', 'chance', 'lesson'}, key
            if r['response']:
                r['response'].format(staff='Kevin', biz='Kiosk')
            if 'chance' in r['fx']:
                ch = r['fx']['chance']
                assert 0 < ch['p'] < 1 and ch['yes']['say'] and ch['no']['say'], key
    # Every kind has enough texts for a varied few months.
    for kind in L.KINDS:
        assert sum(1 for t in L.TEXTS if t[1] == 'any' or kind in t[1]) >= 12, kind


# --- the maths -------------------------------------------------------------------------------------

def _plans(kind):
    levers = B.LEVERS_BY_KIND[kind]
    for combo in itertools.product(*[[o for o, _, _ in B.LEVERS[k]['options']] for k in levers]):
        yield {**B.DEFAULTS, **dict(zip(levers, combo))}


def _year(kind, risk, choose, seed):
    h = {'id': f'h{seed}', 'kind': kind, 'season': kind, 'risk': risk, 'p0': 100.0}
    fixed = B.fixed_costs(kind, kind, risk)
    rep, total = B.REP_START, 0.0
    for w in range(1, 53):
        dr = B.drivers(f'u{seed}', h, w)
        plan = choose(kind, dr['season'] * dr['month'], rep, fixed)
        r = B.week_math(kind, plan, dr, rep, {}, fixed)
        total += r['profit'] / B.ECON[kind]['margin']
        rep = B.rep_after(plan, r, rep)
    return total / 52


def _autopilot(kind, look, rep, fixed):
    return dict(B.DEFAULTS)


def _thoughtful(kind, look, rep, fixed):
    """Reads the outlook and weighs reputation: what the card teaches."""
    def value(p):
        t = 0
        for w in B._quantiles(B.WEEK_MARKET, 5):
            r = B.week_math(kind, p, {'season': look, 'month': 1, 'week': w}, rep, {}, fixed)
            t += r['profit'] + (B.rep_after(p, r, rep) - B.rep_after(B.DEFAULTS, r, rep)) * 0.004 * (1 - B.ECON[kind]['var']) * 20
        return t
    return max(_plans(kind), key=value)


def _corner_cutter(kind, look, rep, fixed):
    p = dict(B.DEFAULTS, price='high')
    for lv in B.LEVERS_BY_KIND[kind][1:]:
        p[lv] = {'staff': 'lean', 'stock': 'lean', 'marketing': 'none'}[lv]
    return p


@pytest.mark.parametrize('kind', list(B.ECON))
def test_left_alone_a_business_earns_its_listed_profit_and_running_it_well_earns_more(kind):
    auto = statistics.mean(_year(kind, 'medium', _autopilot, s) for s in range(60))
    good = statistics.mean(_year(kind, 'medium', _thoughtful, s) for s in range(60))
    cheap = statistics.mean(_year(kind, 'medium', _corner_cutter, s) for s in range(60))
    assert 0.95 <= auto <= 1.03, auto
    assert 1.02 <= good <= 1.25, good
    assert cheap < good


def test_a_quiet_week_rewards_cutting_back_and_a_rush_rewards_capacity():
    fixed = B.fixed_costs('beauty', 'beauty', 'medium')
    week = lambda plan, d: B.week_math('beauty', {**B.DEFAULTS, **plan}, {'season': d, 'month': 1, 'week': 1}, 50, {}, fixed)
    assert week({'staff': 'lean'}, 0.85)['profit'] > week({}, 0.85)['profit']        # quiet: fewer shifts
    assert week({'staff': 'extra'}, 1.35)['profit'] > week({}, 1.35)['profit']       # a rush: an extra pair of hands
    assert week({}, 1.35)['lost'] > 0 and week({'staff': 'extra'}, 1.35)['lost'] == 0
    assert week({'price': 'high'}, 1.35)['profit'] > week({}, 1.35)['profit']        # full anyway: charge more
    assert week({'price': 'high'}, 1.0)['profit'] <= week({}, 1.0)['profit'] + 1e-9


def test_stock_trades_waste_against_sell_outs():
    fixed = B.fixed_costs('food', 'food', 'medium')
    week = lambda stock, d: B.week_math('food', {**B.DEFAULTS, 'stock': stock}, {'season': d, 'month': 1, 'week': 1}, 50, {}, fixed)
    assert week('full', 0.9)['waste'] > week('usual', 0.9)['waste'] > week('lean', 0.9)['waste']
    assert week('lean', 0.9)['profit'] > week('full', 0.9)['profit']
    assert week('full', 1.4)['profit'] > week('lean', 1.4)['profit'] and week('lean', 1.4)['lost'] > 0


def test_the_causes_add_up_to_the_profit():
    h = {'id': 'x', 'kind': 'food', 'season': 'food', 'risk': 'high', 'p0': 300.0}
    fixed = B.fixed_costs('food', 'food', 'high')
    plan = {'price': 'high', 'stock': 'full'}
    dr = {'season': 1.2, 'month': 0.9, 'week': 1.05}
    base, steps = B.explain(h, plan, dr, 70, {'demand': 0.1}, fixed)
    total = B.week_math('food', {**B.DEFAULTS, **plan}, dr, 70, {'demand': 0.1}, fixed)['profit']
    assert base + sum(v for _, v in steps) == pytest.approx(total)
    assert [k for k, _ in steps] == ['season', 'market', 'reputation', 'texts', 'price', 'stock']


# --- the card --------------------------------------------------------------------------------------

def test_no_business_no_card(player):
    assert B.run_card(player, 10) is None


def test_the_card_lists_your_businesses_with_their_levers_and_outlook(fake_supabase, player):
    _own(fake_supabase, player, 'Mama Mboga Kiosk', 1300)
    _own(fake_supabase, player, 'Hair Salon', 2200)
    card = B.run_card(player, 10)
    assert card['kind'] == 'business' and card['title'] == 'Run your businesses'
    assert [c['id'] for c in card['choices']] == ['left', 'right'] and all(c['cash'] == 0 for c in card['choices'])
    salon, kiosk = card['businesses']                    # biggest first
    assert salon['name'] == 'Hair Salon' and [lv['key'] for lv in salon['levers']] == ['price', 'staff']
    assert [lv['key'] for lv in kiosk['levers']] == ['price', 'stock']
    assert kiosk['outlook']['label'] in ('Quiet', 'A bit slow', 'Normal', 'Busy', 'Very busy')
    assert 0 < kiosk['break_even'] < kiosk['customers']
    assert kiosk['reputation'] == {'score': 50, 'label': 'Steady'}


def test_the_deck_starts_with_the_business_card_and_stays_four_cards(fake_supabase, player, monkeypatch):
    _own(fake_supabase, player)
    monkeypatch.setattr(week_service, '_player_context', lambda uid, week: {})
    monkeypatch.setattr(week_service, '_life_event_cards', lambda uid, rng, ctx, n: [])
    monkeypatch.setattr(week_service, '_everyday_picks', lambda uid, week, ctx, rng, n: [{'n': i} for i in range(n)])
    monkeypatch.setattr(week_service, '_everyday_card', lambda c, ctx: {'kind': 'everyday', 'title': 'x', 'choices': []})
    deck = week_service.build_deck(player, 10)
    assert len(deck) == week_service.CARDS_PER_WEEK and deck[0]['kind'] == 'business' and deck[0]['id'] == 'w10c1'


def test_a_new_plan_is_saved_and_unknown_settings_ignored(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    said = B.apply_plan(player, {hid: {'price': 'high', 'staff': 'extra', 'stock': 'full', 'colour': 'blue'},
                                 'someone-elses': {'price': 'low'}})
    assert 'premium' in said and 'extra hand' in said
    run = fake_supabase.rows('business_runs')[0]
    assert run['plan'] == {'price': 'high', 'staff': 'extra'}
    assert B.apply_plan(player, {hid: {'price': 'cheapest'}}).startswith('No changes')
    assert B.apply_plan(player, None).startswith('No changes')


def test_choosing_the_card_applies_the_plan_only_on_open_for_the_week(fake_supabase, player, monkeypatch):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    card = dict(B.run_card(player, 10), id='w10c1', chosen=None, result=None)
    fake_supabase.rows('player_weeks').append({'id': 'pw', 'user_id': player, 'week': 10, 'cards': [card], 'version': 0, 'status': 'open'})
    monkeypatch.setattr(week_service, '_check_life', lambda uid, week: None)
    out = week_service.choose(player, 'w10c1', 'right', plan={hid: {'price': 'low'}})
    assert 'cheaper' in out['result']['outcome'] and out['result']['cash'] == 0
    assert fake_supabase.rows('business_runs')[0]['plan']['price'] == 'low'


# --- the week ---------------------------------------------------------------------------------------

def test_a_week_pays_its_profit_with_causes_and_only_once(fake_supabase, player, balance):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    [line] = B.settle_week(player, 10)
    assert line['label'] == '✂️ Hair Salon' or line['label'].endswith('Hair Salon')
    row = fake_supabase.rows('business_weeks')[0]
    assert row['week'] == 10 and row['customers'] > 0 and row['revenue'] > row['profit']
    assert balance['amount'] == Decimal('5000') + Decimal(str(line['amount']))
    # The causes and the neutral week add up to the profit.
    assert line['detail'] and (line['causes'] or line['detail'].endswith('a usual week'))   # (some weeks nothing happens)
    again = B.settle_week(player, 10)
    assert again[0]['amount'] == line['amount'] and len(fake_supabase.rows('business_weeks')) == 1
    assert balance['amount'] == Decimal('5000') + Decimal(str(line['amount']))


def test_a_loss_takes_only_what_you_have(fake_supabase, player, balance, monkeypatch):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    run = fake_supabase.rows('business_runs')[0]
    run['next_fx'] = {'demand': [-0.9]}
    balance['amount'] = Decimal('20')
    [line] = B.settle_week(player, 10)
    assert line['amount'] < -20 and balance['amount'] == 0
    assert fake_supabase.rows('business_runs')[0]['next_fx'] == {}


def test_bought_this_week_opens_next_week_but_an_old_business_is_paid(fake_supabase, player):
    _own(fake_supabase, player, 'Hair Salon', 2200, held=0)
    assert B.settle_week(player, 10) == []
    assert fake_supabase.rows('business_runs')[0]['since_week'] == 11
    assert len(B.settle_week(player, 11)) == 1


def test_a_business_on_the_card_is_paid_that_week(fake_supabase, player):
    _own(fake_supabase, player, 'Hair Salon', 2200, held=0)
    B.run_card(player, 10)
    assert len(B.settle_week(player, 10)) == 1


def test_running_lean_costs_the_owner_some_sanity(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    B.apply_plan(player, {hid: {'staff': 'lean'}})
    [line] = B.settle_week(player, 10)
    assert line['sanity'] == B.LEAN_SANITY and _sanity(fake_supabase, player) == 50 + B.LEAN_SANITY


def test_turning_customers_away_hurts_reputation(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Mama Mboga Kiosk', 1300)
    B.run_card(player, 10)
    B.apply_plan(player, {hid: {'stock': 'lean'}})
    fake_supabase.rows('business_runs')[0]['next_fx'] = {'demand': [0.6]}
    [line] = B.settle_week(player, 10)
    row = fake_supabase.rows('business_weeks')[0]
    assert row['lost'] > 0 and row['reputation'] < 50
    assert any('turned away' in f for f in line['facts'])


def test_the_week_ends_with_business_lines_and_totals(fake_supabase, player, balance, monkeypatch):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    monkeypatch.setattr(week_service, '_check_life', lambda uid, week: 25)
    monkeypatch.setattr(week_service, 'state', lambda uid, last_receipt=None: {})
    fake_supabase.rows('player_weeks').append({'id': 'pw', 'user_id': player, 'week': 9, 'version': 0, 'status': 'open',
                                               'cards': [{'id': 'w9c1', 'title': 'x', 'kind': 'everyday', 'chosen': 'left',
                                                          'choices': [{'id': 'left', 'label': 'ok', 'cash': 0, 'sanity': 0}],
                                                          'result': {'cash': 0, 'sanity': 0, 'income': 0}}]})
    next(c for c in fake_supabase.rows('player_game_clock') if c['user_id'] == player)['week'] = 9
    receipt = week_service.complete_week(player)['receipt']
    [line] = receipt['businesses']
    assert receipt['totals']['cash'] == pytest.approx(line['amount'])


# --- owner texts -------------------------------------------------------------------------------------

def _texts(fake, uid):
    return [m for m in fake.rows('cast_messages') if m['character'] == 'business' and not m.get('from_player')]


def test_one_owner_text_a_week_per_business_in_your_business_voice(fake_supabase, player):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    _own(fake_supabase, player, 'Mama Mboga Kiosk', 1300)
    sent = B.after_week(player, 10)
    msgs = _texts(fake_supabase, player)
    assert sent == 2 and len(msgs) == 2
    for m in msgs:
        head = m['body'].split('\n')[0]
        assert ' · ' in head and '{' not in m['body']
        assert len(m['replies']) == 2 and all(r['fx']['holding'] for r in m['replies'])
    assert cast.CAST['business']['name'] == 'Your businesses'


def test_a_reply_changes_next_weeks_business(fake_supabase, player, balance):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    msg = cast.send(player, 'business', '✂️ Hair Salon · a customer\nhi', week=10, replies=[
        {'id': 'a', 'label': 'Sure', 'response': 'thanks!', 'rel': 0, 'sanity': 0, 'cash': -50,
         'fx': {'holding': hid, 'p0': 500, 'who': 'a customer', 'rep': 4, 'demand': [0.1, 0.05], 'lesson': 'Regulars are cheaper than ads.'}},
        {'id': 'b', 'label': 'No', 'response': 'ok', 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {'holding': hid, 'p0': 500}}])
    cast.reply(player, msg['id'], 'a')
    run = fake_supabase.rows('business_runs')[0]
    assert run['reputation'] == 54 and run['next_fx'] == {'demand': [0.1, 0.05]}
    assert balance['amount'] == Decimal('4950')
    assert any('Owner tip' in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_a_gamble_lands_one_way_and_says_so(fake_supabase, player, balance):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    fx = {'holding': hid, 'p0': 500, 'who': 'your supplier', 'cost': 0.2,
          'chance': {'p': 0.5, 'yes': {'say': 'it worked', 'demand': 0.2}, 'no': {'say': 'it flopped', 'rep': -2, 'cash': -0.5}}}
    msg = cast.send(player, 'business', 'x', week=10, replies=[
        {'id': 'a', 'label': 'Go', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': fx},
        {'id': 'b', 'label': 'No', 'response': 'ok', 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {'holding': hid}}])
    cast.reply(player, msg['id'], 'a')
    run = fake_supabase.rows('business_runs')[0]
    said = [m['body'] for m in fake_supabase.rows('cast_messages') if 'Your supplier:' in m['body']]
    assert len(said) == 1
    if 'it worked' in said[0]:
        assert run['next_fx'] == {'cost': [0.2], 'demand': [0.2]} and balance['amount'] == 5000
    else:
        assert run['reputation'] == 48 and balance['amount'] == 5000 - 250


def test_an_opened_text_left_unanswered_costs_reputation_but_an_unseen_one_lapses(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    reps = lambda: [{'id': i, 'label': 'x', 'response': 'y', 'cash': 0, 'sanity': 0, 'rel': 0, 'fx': {'holding': hid, 'who': 'a client'}}
                    for i in 'ab']
    late = 10 + B.TEXT_OPEN_WEEKS + 1
    opened = cast.send(player, 'business', 'one', week=10, replies=reps())
    next(m for m in fake_supabase.rows('cast_messages') if m['id'] == opened['id'])['read_at'] = '2026-12-01T00:00:00Z'
    B._expire_texts(player, late)
    assert fake_supabase.rows('business_runs')[0]['reputation'] == 50 + B.NO_REPLY_REP
    unseen = cast.send(player, 'business', 'two', week=late, replies=reps())
    B._expire_texts(player, late + B.TEXT_OPEN_WEEKS + 1)
    assert fake_supabase.rows('business_runs')[0]['reputation'] == 50 + B.NO_REPLY_REP
    assert next(m for m in fake_supabase.rows('cast_messages') if m['id'] == unseen['id'])['replied_with'] == '_none'


def test_owner_texts_come_one_at_a_time_and_wait_for_your_answer(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    reps = lambda: [{'id': i, 'label': 'x', 'response': None, 'cash': 0, 'sanity': 0, 'rel': 0, 'fx': {'holding': hid, 'who': 'a client'}}
                    for i in 'ab']
    first = cast.send(player, 'business', 'first', week=41, replies=reps())
    second = cast.send(player, 'business', 'second', week=41, replies=reps())
    row = lambda m: next(r for r in fake_supabase.rows('cast_messages') if r['id'] == m['id'])
    assert not row(first).get('held') and row(second).get('held')          # the second waits behind the first
    for wk in range(42, 42 + B.TEXT_OPEN_WEEKS):                     # playing on doesn't close the first
        B._expire_texts(player, wk)
    assert row(first)['replied_with'] is None and row(second).get('held')
    cast.reply(player, first['id'], 'a')                             # answer it: the next one arrives
    assert not row(second).get('held')


def test_a_queued_owner_text_gets_its_full_time_once_it_arrives(fake_supabase, player):
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.run_card(player, 10)
    reps = lambda: [{'id': i, 'label': 'x', 'response': None, 'cash': 0, 'sanity': 0, 'rel': 0, 'fx': {'holding': hid, 'who': 'a client'}}
                    for i in 'ab']
    first = cast.send(player, 'business', 'first', week=10, replies=reps())
    second = cast.send(player, 'business', 'second', week=10, replies=reps())
    row = lambda m: next(r for r in fake_supabase.rows('cast_messages') if r['id'] == m['id'])
    lapse = 10 + B.TEXT_OPEN_WEEKS + 1
    B._expire_texts(player, lapse)                                   # the first lapses, the second arrives now
    assert row(first)['replied_with'] == '_none'
    assert not row(second).get('held') and row(second)['week'] == lapse - 1
    B._expire_texts(player, lapse + 1)                               # and isn't closed straight away
    assert row(second)['replied_with'] is None


def test_a_reply_about_a_business_you_sold_does_nothing(fake_supabase, player, balance):
    msg = {'id': 'm', 'week': 10}
    B.apply_reply(player, msg, {'id': 'a', 'fx': {'holding': 'gone', 'p0': 100, 'rep': 3}})
    assert fake_supabase.rows('business_runs') == []


# --- payday --------------------------------------------------------------------------------------------

def test_payday_sums_up_the_month(fake_supabase, player):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    for w in (9, 10, 11, 12):
        B.settle_week(player, w)
    summ = Summary()
    B.month(player, summ, 12)
    [(label, note)] = summ.notes
    assert label.endswith('Hair Salon this month') and 'over 4 weeks' in note and 'customers' in note
    assert summ.lines == []


def test_at_most_three_owner_texts_a_week_and_no_quick_repeats(fake_supabase, player):
    for name in ('Hair Salon', 'Mama Mboga Kiosk', 'Car Wash', 'Bakery', 'Boutique'):
        _own(fake_supabase, player, name, 1500)
    assert B.after_week(player, 10) == 3
    fake_supabase.rows('cast_messages').clear()
    fake_supabase.rows('user_assets')[:] = fake_supabase.rows('user_assets')[:1]
    keys = []
    for w in range(11, 25):
        B.after_week(player, w)
        fake_supabase.rows('cast_messages').clear()
        keys = fake_supabase.rows('business_runs')[0]['texts_used']
    pool = sum(1 for t in L.TEXTS if L.kind_of('Hair Salon') in (t[1] if t[1] != 'any' else (L.kind_of('Hair Salon'),)))
    window = min(B.NO_REPEAT_TEXTS, pool - 3)
    for i in range(len(keys)):
        assert keys[i] not in keys[max(0, i - window):i]


# --- life events about your business (story.py "biz" steps) ------------------------------------------

def test_the_event_language_reads_business_steps_and_conditions():
    from app.game import story_text as T
    assert T.atom('biz rep +5') == {'act': 'biz', 'rep': 5}
    assert T.atom('biz demand +20% 3w') == {'act': 'biz', 'demand': 0.2, 'w': 3}
    assert T.atom('biz cap -30% 2w') == {'act': 'biz', 'cap': -0.3, 'w': 2}
    assert T.atom('biz cash -1.5') == {'act': 'biz', 'cash': -1.5}
    assert all(T.condition_ok(c) for c in ('business', '!business', 'business:food', '!business:online'))
    assert not T.condition_ok('business:spaceport')
    assert {'business', 'Business'} <= T.TOKENS


def test_business_conditions_fit_your_biggest_business():
    from app.game import story
    ctx = {'business': {'id': 'x', 'name': 'Hair Salon', 'kind': 'beauty'}}
    d = story.blank()
    assert story.fits(['business', 'business:beauty'], ctx, d, 10)
    assert not story.fits(['business:food'], ctx, d, 10)
    assert story.fits(['!business'], {}, d, 10) and not story.fits(['business'], {}, d, 10)
    assert story.fill('A buyer wants {business}.', {**d, 'business_name': 'Hair Salon'}) == 'A buyer wants Hair Salon.'


def test_a_life_event_changes_your_biggest_business(fake_supabase, player, balance):
    from app.game import story
    _own(fake_supabase, player, 'Mama Mboga Kiosk', 1300)
    big = _own(fake_supabase, player, 'Hair Salon', 2200)
    ctx = {'business': B.summary(player), 'week': 10}
    assert ctx['business']['id'] == big
    out = story.apply_choice(player, [{'act': 'biz', 'rep': 6}, {'act': 'biz', 'demand': 0.2, 'w': 2},
                                      {'act': 'biz', 'cash': -1}], 10, ctx)
    run = next(r for r in fake_supabase.rows('business_runs') if r['user_asset_id'] == big)
    assert run['reputation'] == 56 and run['next_fx'] == {'demand': [0.2, 0.2]}
    p0 = 2200 * 12 / 52
    assert balance['amount'] == Decimal('5000') - round(p0)
    assert any(c['area'] == 'business' for c in out['chips'])
    assert story.preview([{'act': 'biz', 'rep': 2}])['areas'] == ['business']


def _business_events():
    import importlib.util, os
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'build_story_events.py')
    spec = importlib.util.spec_from_file_location('build_story_events', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    events, errors = mod.parse_new()
    assert not errors
    return [e for e in events if e['file'] == '17_business.txt']


def test_business_events_split_between_owners_and_people_who_could_start_one():
    events = _business_events()
    owners = [e for e in events if any(c == 'business' or c.startswith('business:') for c in e['conditions'])]
    nudges = [e for e in events if '!business' in e['conditions']]
    assert len(events) == 121 and len(owners) == 92 and len(nudges) == 29
    # Owner events change the business; nudges never try to (there's none to change).
    assert sum(1 for e in owners if any(s.get('act') == 'biz' for c in e['choices'] for s in __import__('app.game.story_text', fromlist=['walk']).walk(c['effects']))) >= 80
    assert not any(s.get('act') == 'biz' for e in nudges for c in e['choices'] for s in __import__('app.game.story_text', fromlist=['walk']).walk(c['effects']))


def test_every_business_event_plays_through_the_engine(fake_supabase, player, balance):
    import random as _r
    from app.game import story
    _own(fake_supabase, player, 'Hair Salon', 2200)
    ctx = {'business': B.summary(player), 'week': 10, 'age': 25, 'job': True, 'vehicle': True}
    for e in _business_events():
        for i, c in enumerate(e['choices']):
            balance['amount'] = Decimal('50000')
            out = story.apply_choice(player, c['effects'], 10, ctx, rng=_r.Random(i), conditions=e['conditions'])
            assert '{' not in (out['say'] or ''), e['title']


# --- an investor's share, a lasting cost, and the buy screen's range (review fixes) ------------------

def test_the_event_language_reads_a_lasting_cost_and_an_investors_share():
    from app.game import story_text as T
    assert T.atom('biz cost +20% 52w') == {'act': 'biz', 'cost': 0.2, 'w': 52}
    assert T.atom('biz share +40% 104w') == {'act': 'biz', 'share': 0.4, 'w': 104}
    for bad in ('biz share -40% 104w', 'biz share +100% 4w'):
        with pytest.raises(T.EffectError):
            T.atom(bad)


def test_an_investor_takes_their_share_of_a_profit_and_none_of_a_loss(fake_supabase, player, balance, monkeypatch):
    from app.game import story
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    out = story.apply_choice(player, [{'act': 'biz', 'share': 0.4, 'w': 2}], 10, {'business': B.summary(player), 'week': 10})
    assert any('investor takes 40%' in c['text'] for c in out['chips'])
    [line] = B.settle_week(player, 10)
    row = fake_supabase.rows('business_weeks')[0]
    cut = next(c for c in line['causes'] if c['key'] == 'share')
    assert cut['amount'] < 0 and line['amount'] > 0
    # Without the cut, the investor's 40% and your 60% make the whole profit.
    assert abs((line['amount'] - cut['amount']) * 0.6 - line['amount']) < 0.02
    parts = row['revenue'] - row['goods'] - row['waste'] - row['wages'] - row['overheads'] - row['marketing'] - row['events']
    assert parts == pytest.approx(row['profit'], abs=0.05)   # each part is rounded to the cent
    run = next(r for r in fake_supabase.rows('business_runs') if r['user_asset_id'] == hid)
    assert run['next_fx'] == {'share': [0.4]}
    # A losing week: the investor takes nothing, and their week is used up.
    real = B.week_math
    monkeypatch.setattr(B, 'week_math', lambda *a, **k: {**real(*a, **k), 'profit': -0.5})
    [loss] = B.settle_week(player, 11)
    assert loss['amount'] < 0 and not any(c['key'] == 'share' for c in loss['causes'])
    run = next(r for r in fake_supabase.rows('business_runs') if r['user_asset_id'] == hid)
    assert run['next_fx'] == {}


def test_a_rent_rise_costs_every_week_it_lasts(fake_supabase, player, balance):
    from app.game import story
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    out = story.apply_choice(player, [{'act': 'biz', 'cost': 0.2, 'w': 3}], 10, {'business': B.summary(player), 'week': 10})
    assert any("Costs up 20% of a usual week's profit, 3 weeks" in c['text'] for c in out['chips'])
    run = next(r for r in fake_supabase.rows('business_runs') if r['user_asset_id'] == hid)
    assert run['next_fx'] == {'cost': [0.2, 0.2, 0.2]}
    B.settle_week(player, 10)
    p0 = 2200 * 12 / 52
    assert fake_supabase.rows('business_weeks')[0]['events'] == pytest.approx(0.2 * p0, abs=0.01)


def test_the_buy_screen_range_comes_from_the_weekly_model():
    for name, risk in (('Hair Salon', 'low'), ('Mama Mboga Kiosk', 'medium'), ('Food Truck', 'high'), ('Online Store', 'very_high')):
        low, high = B.profit_range(name, risk, 1000)
        assert low < 1000 < high
    # Riskier local markets swing more.
    calm, wild = B.profit_range('Bakery', 'low', 1000), B.profit_range('Bakery', 'very_high', 1000)
    assert wild[0] < calm[0] and wild[1] > calm[1]


def test_the_card_has_a_break_even_for_every_plan(fake_supabase, player):
    _own(fake_supabase, player, 'Hair Salon', 2200)
    card = B.run_card(player, 10)
    row = card['businesses'][0]
    assert len(row['break_even_by']) == 9 and row['break_even_by']['usual|usual'] == row['break_even']
    # A price cut needs more customers to cover the same costs; a premium needs fewer.
    assert row['break_even_by']['low|usual'] > row['break_even'] > row['break_even_by']['high|usual']


def test_a_tiny_pool_of_texts_still_sends_one(fake_supabase, player, monkeypatch):
    # Three texts that fit: no repeat window, so even after using them all, one still goes out.
    monkeypatch.setattr(L, 'TEXTS', [t for t in L.TEXTS if t[1] == 'any'][:3])
    hid = _own(fake_supabase, player, 'Hair Salon', 2200)
    B.after_week(player, 10)
    run = next(r for r in fake_supabase.rows('business_runs') if r['user_asset_id'] == hid)
    B._update_run(hid, texts_used=[t[0] for t in L.TEXTS])
    fake_supabase.rows('cast_messages').clear()
    assert B.after_week(player, 11) == 1


def test_running_several_businesses_lean_shows_only_the_sanity_it_takes(fake_supabase, player):
    hids = [_own(fake_supabase, player, n, 1500) for n in ('Hair Salon', 'Car Wash', 'Barber Shop', 'Nail Bar')]
    B.run_card(player, 10)
    B.apply_plan(player, {h: {'staff': 'lean'} for h in hids})
    lines = B.settle_week(player, 10)
    assert len(lines) == 4
    assert sum(l['sanity'] for l in lines) == B.SANITY_FLOOR == _sanity(fake_supabase, player) - 50
    assert sorted(l['sanity'] for l in lines) == [-2, -2, -2, 0]
    # Settling again (a retried request) shows the same lines and takes nothing more.
    again = B.settle_week(player, 10)
    assert sum(l['sanity'] for l in again) == B.SANITY_FLOOR and _sanity(fake_supabase, player) == 50 + B.SANITY_FLOOR


def test_a_week_recalculates_net_worth_once_not_after_every_money_move(fake_supabase, player, balance, monkeypatch):
    """Each recalculation is ~8 database reads; a payday week used to do 30+ of them (docs: the slow receipt)."""
    from app.services.profile_service import ProfileService
    _own(fake_supabase, player, 'Hair Salon', 2200)
    _own(fake_supabase, player, 'Mama Mboga Kiosk', 1300)
    real = ProfileService.recalculate_net_worth.__func__ if hasattr(ProfileService.recalculate_net_worth, '__func__') else ProfileService.recalculate_net_worth
    done = []
    pending_calls = []

    def counting(user_id):
        from app.services import profile_service as ps
        if ps._DEFERRED_NET_WORTH.get() is None:
            done.append(str(user_id))
        else:
            pending_calls.append(str(user_id))
        return real(user_id)
    monkeypatch.setattr(ProfileService, 'recalculate_net_worth', staticmethod(counting))
    monkeypatch.setattr(week_service, '_check_life', lambda uid, week: 25)
    monkeypatch.setattr(week_service, 'state', lambda uid, last_receipt=None: {})
    fake_supabase.rows('player_weeks').append({'id': 'pw', 'user_id': player, 'week': 12, 'version': 0, 'status': 'open',
                                               'cards': [{'id': 'w12c1', 'title': 'x', 'kind': 'everyday', 'chosen': 'left',
                                                          'choices': [{'id': 'left', 'label': 'ok', 'cash': 0, 'sanity': 0}],
                                                          'result': {'cash': 0, 'sanity': 0, 'income': 0}}]})
    next(c for c in fake_supabase.rows('player_game_clock') if c['user_id'] == player)['week'] = 12      # a payday week
    # (the balance fixture stands in for BalanceService; real money moves ask for a recalculation like this)
    real_gigs = week_service._pay_gigs
    monkeypatch.setattr(week_service, '_pay_gigs', lambda uid: [ProfileService.recalculate_net_worth(uid) for _ in range(5)] and real_gigs(uid))
    week_service.complete_week(player)
    assert len(pending_calls) >= 5                         # money moved 5+ times: held, not recalculated...
    assert done.count(player) <= 2                         # ...then once at the end (plus at most the missions check)


def test_deferred_net_worth_recalculates_at_the_end_even_after_an_error(monkeypatch):
    from app.services.profile_service import ProfileService
    from app.services import profile_service as ps
    real_calls = []
    monkeypatch.setattr(ProfileService, 'recalculate_net_worth',
                        staticmethod(lambda u: (ps._DEFERRED_NET_WORTH.get() is not None and ps._DEFERRED_NET_WORTH.get().add(str(u)))
                                     or (ps._DEFERRED_NET_WORTH.get() is None and real_calls.append(str(u)))))
    uid = '7c338e01-21aa-4b94-9ad6-b67d2b33259a'
    with pytest.raises(RuntimeError):
        with ProfileService.deferred_net_worth():
            ProfileService.recalculate_net_worth(uid)
            ProfileService.recalculate_net_worth(uid)
            raise RuntimeError('boom')
    assert real_calls == [uid]


# --- settling several businesses at once -----------------------------------------------------------------

def _chain(fake, uid, n=5):
    return [_own(fake, uid, name, 1500) for name in ('Hair Salon', 'Bakery', 'Gym', 'Laundromat', 'Bookshop')[:n]]


def test_a_retried_week_with_one_business_already_settled_settles_the_others_once(fake_supabase, player, balance, monkeypatch):
    """The insert covers every business; if another request got to one first, the rest are still claimed one by one."""
    ids = _chain(fake_supabase, player, 3)
    real, claims = B._claim, []

    def claim(rows):
        claims.append(len(rows))
        return real(rows) if len(rows) == 1 and rows[0]['user_asset_id'] != ids[1] else False
    monkeypatch.setattr(B, '_claim', claim)
    lines = B.settle_week(player, 10)
    assert claims == [3, 1, 1, 1] and {l['id'] for l in lines} == {ids[0], ids[2]}
    assert balance['amount'] == Decimal('5000') + sum(Decimal(str(l['amount'])) for l in lines)
    assert {r['user_asset_id'] for r in fake_supabase.rows('business_weeks')} == {ids[0], ids[2]}


def test_a_loss_can_be_paid_from_the_profits_before_it(player, balance):
    balance['amount'] = Decimal('0')
    h = [{'id': str(i), 'name': f'B{i}'} for i in range(4)]
    assert B._move_money(player, list(zip(h, map(Decimal, ('30', '20', '-45', '10'))))) == set()
    assert balance['amount'] == Decimal('15')
    balance['amount'] = Decimal('0')
    B._move_money(player, list(zip(h, map(Decimal, ('30', '-45', '20', '10')))))     # only the 30 was there to take
    assert balance['amount'] == Decimal('30')


def test_one_payment_that_fails_says_so_and_the_other_businesses_are_paid(fake_supabase, player, balance, monkeypatch):
    from app.services.balance_service import BalanceService
    ids = _chain(fake_supabase, player, 3)
    monkeypatch.setattr(B, 'drivers', lambda *a: {'season': 1.0, 'month': 1.0, 'week': 1.0})   # an ordinary week: all make a profit
    real = BalanceService.add_balance

    def flaky(uid, amount, reason, category='x'):
        if reason.startswith('Bakery'):
            raise RuntimeError('db blip')
        return real(uid, amount, reason, category)
    monkeypatch.setattr(BalanceService, 'add_balance', staticmethod(flaky))
    lines = {l['id']: l for l in B.settle_week(player, 10)}
    assert len(lines) == 3 and lines[ids[1]]['amount'] == 0 and 'wrong on our side' in lines[ids[1]]['detail']
    assert balance['amount'] == Decimal('5000') + sum(Decimal(str(l['amount'])) for l in lines.values())


def test_five_businesses_take_about_as_long_as_one(fake_supabase, player, balance, monkeypatch):
    import time
    from tests.fakes import _Query
    _chain(fake_supabase, player)
    B.settle_week(player, 9)                                            # (their runs are made on first sight)
    real, wait = _Query.execute, 0.03
    monkeypatch.setattr(_Query, 'execute', lambda self: time.sleep(wait) or real(self))
    t = time.perf_counter()
    assert len(B.settle_week(player, 10)) == 5
    assert time.perf_counter() - t < 8 * wait                           # it was 14 waits in a row
