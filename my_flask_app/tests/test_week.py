"""This Week: the game clock, the weekly deck and the month on payday weeks."""
from datetime import timedelta
from decimal import Decimal

import random

import pytest

from app.game import week_service
from app.game.weekly_cards import CARDS, CARDS_BY_KEY


# --- card library invariants ------------------------------------------------------

def test_card_keys_are_unique():
    keys = [c['key'] for c in CARDS]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize('card', CARDS, ids=lambda c: c['key'])
def test_every_card_has_a_free_way_out(card):
    # A broke player must never be stuck on a card.
    assert card['left'].get('cash', 0) >= 0 or card['right'].get('cash', 0) >= 0
    for side in ('left', 'right'):
        assert card[side]['label'] and card[side]['outcome']
    assert card['title'] and card['body'] and card['teaser'] and card['icon']
    assert card.get('requires') in (None, 'job', 'no_job', 'rental', 'no_rental', 'owner',
                                    'vehicle', 'no_vehicle', 'partner', 'single')
    # Longer choice labels get cut off on the card.
    assert len(card['left']['label']) <= 30 and len(card['right']['label']) <= 30
    # Small stakes: big swings belong in life events.
    for side in ('left', 'right'):
        assert -150 <= card[side].get('cash', 0) <= 150 and -8 <= card[side].get('sanity', 0) <= 8


def test_there_are_420_everyday_cards():
    assert len(CARDS) == 420


def test_festive_cards_come_in_december_and_broke_cards_in_january():
    from datetime import date
    from app.game.week_service import in_season
    dec = [c for c in CARDS if c.get('season_start') == '12-01']
    jan = [c for c in CARDS if c.get('season_start') == '01-01']
    assert len(dec) == 30 and len(jan) == 25
    assert all(in_season(c, date(2027, 12, 20)) and not in_season(c, date(2027, 1, 10)) for c in dec)
    assert all(in_season(c, date(2027, 1, 10)) and not in_season(c, date(2027, 6, 1)) for c in jan)
    year_round = [c for c in CARDS if not c.get('season_start')]
    assert all(in_season(c, date(2027, 6, 1)) for c in year_round)


def test_out_of_season_cards_are_not_dealt(fake_supabase, user_id, player, monkeypatch):
    from datetime import date
    import random
    monkeypatch.setattr(week_service, '_today', lambda: date(2027, 6, 15))
    ctx = week_service._player_context(user_id, week=3)
    picks = week_service._everyday_picks(user_id, 3, ctx, random.Random(1), 420)
    assert picks and not any(c.get('season_start') for c in picks)


@pytest.mark.parametrize('card', [c for c in CARDS if c.get('character') == 'partner'], ids=lambda c: c['key'])
def test_partner_cards_use_the_name_not_pronouns(card):
    import re
    text = ' '.join([card['title'], card['body'], card['teaser']]
                    + [card[s][f] for s in ('left', 'right') for f in ('label', 'outcome')])
    assert not re.search(r"\b(he|she|him|her|his|hers|himself|herself)\b", text, re.I)


def test_new_card_gates():
    ctx = {'job': True, 'rental': False, 'owner': False, 'vehicle': False, 'rel': {}, 'story': {}}
    elig = week_service._eligible
    assert not elig({'requires': 'vehicle'}, ctx) and elig({'requires': 'no_vehicle'}, ctx)
    assert not elig({'requires': 'owner'}, ctx) and elig({'requires': 'single'}, ctx)
    assert not elig({'requires': 'partner'}, ctx) and not elig({'character': 'partner'}, ctx)
    ctx = {**ctx, 'vehicle': True, 'owner': True, 'story': {'partner': {'name': 'Alex', 'score': 60}}}
    assert elig({'requires': 'vehicle'}, ctx) and elig({'requires': 'owner'}, ctx)
    assert elig({'character': 'partner'}, ctx) and not elig({'requires': 'single'}, ctx)
    card = week_service._everyday_card(CARDS_BY_KEY['what_to_eat'], ctx)
    assert card['body'].startswith('Alex says') and card['character']['name'] == 'Alex'


def test_week_meta():
    assert week_service.week_meta(1) == {'week': 1, 'month': 1, 'week_of_month': 1, 'is_payday_week': False, 'weeks_lived': 0}
    assert week_service.week_meta(4)['is_payday_week']
    assert week_service.week_meta(5)['month'] == 2


# --- helpers -------------------------------------------------------------------

@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({
        'user_id': user_id, 'username': 'tester', 'sanity': 60,
        'monthly_income': 0, 'base_monthly_income': 0, 'credit_score': 650,
    })
    balance['amount'] = Decimal('1000')
    return fake_supabase.rows('profiles')[0]


def _get(client, headers):
    res = client.get('/api/week/', headers=headers)
    assert res.status_code == 200, res.get_json()
    return res.get_json()['data']


def _choose(client, headers, card_id, choice):
    return client.post(f'/api/week/cards/{card_id}/choose/', json={'choice_id': choice}, headers=headers)


def _free_side(card):
    return next(c['id'] for c in card['choices'] if c['cash'] >= 0)


def _play_week(client, headers):
    data = _get(client, headers)
    for card in data['deck']['cards']:
        assert _choose(client, headers, card['id'], _free_side(card)).status_code == 200
    return client.post('/api/week/complete/', headers=headers)


def _shift_days(monkeypatch, days):
    today = week_service._today()
    monkeypatch.setattr(week_service, '_today', lambda: today + timedelta(days=days))


# --- clock and deck ----------------------------------------------------------------

def test_first_visit_starts_the_clock_and_deals_a_week(client, auth_headers, player, fake_supabase, user_id):
    data = _get(client, auth_headers)
    assert data['week'] == 1 and data['month'] == 1
    assert data['can_play'] and data['banked_weeks'] == week_service.FIRST_DAY_WEEKS == 4
    assert data['deck']['total'] == week_service.CARDS_PER_WEEK == data['deck']['remaining']
    assert data['teaser']
    assert len(fake_supabase.rows('player_game_clock')) == 1
    # Dealing is idempotent.
    assert _get(client, auth_headers)['deck']['cards'] == data['deck']['cards']
    assert len(fake_supabase.rows('player_weeks')) == 1


def test_choosing_applies_cash_and_sanity(client, auth_headers, player, balance):
    card = _get(client, auth_headers)['deck']['cards'][0]
    choice = card['choices'][1]
    res = _choose(client, auth_headers, card['id'], 'right')
    assert res.status_code == 200
    result = res.get_json()['data']['result']
    assert result['cash'] == choice['cash']
    assert balance['amount'] == Decimal('1000') + Decimal(str(choice['cash']))
    assert player['sanity'] == max(0, min(100, 60 + choice['sanity']))
    assert result['outcome'] == choice['outcome']


def test_a_card_can_only_be_chosen_once(client, auth_headers, player, balance):
    card = _get(client, auth_headers)['deck']['cards'][0]
    assert _choose(client, auth_headers, card['id'], 'left').status_code == 200
    after_first = balance['amount']
    res = _choose(client, auth_headers, card['id'], 'right')
    assert res.status_code == 409 and res.get_json()['error'] == 'ALREADY_CHOSEN'
    assert balance['amount'] == after_first


def test_unaffordable_choice_is_refused_when_a_free_one_exists(client, auth_headers, player, balance, fake_supabase):
    balance['amount'] = Decimal('0')
    cards = _get(client, auth_headers)['deck']['cards']
    paid = next(((c, ch) for c in cards for ch in c['choices'] if ch['cash'] < 0), None)
    if paid is None:
        pytest.skip('deck dealt no paid choice')
    card, choice = paid
    res = _choose(client, auth_headers, card['id'], choice['id'])
    assert res.status_code == 400 and res.get_json()['error'] == 'INSUFFICIENT_FUNDS'
    # Not claimed: the free side still works.
    assert _choose(client, auth_headers, card['id'], _free_side(card)).status_code == 200


def _two_prices(fake, left, right):
    card = _card('ask_raise')
    card['choices'][0]['cash'], card['choices'][1]['cash'] = left, right
    _set_deck(fake, [card])


def test_a_dearer_choice_is_refused_while_a_cheaper_one_is_affordable(client, auth_headers, player, balance, fake_supabase):
    _get(client, auth_headers)
    _two_prices(fake_supabase, -10, -25)
    balance['amount'] = Decimal('15')
    res = _choose(client, auth_headers, 'x0', 'right')      # used to take the $15 and give the $25 result
    assert res.status_code == 400 and res.get_json()['error'] == 'INSUFFICIENT_FUNDS'
    assert 'You need $10 more' in res.get_json()['message'] and balance['amount'] == Decimal('15')
    assert _choose(client, auth_headers, 'x0', 'left').status_code == 200
    assert balance['amount'] == Decimal('5')


def test_exactly_enough_buys_the_dearer_choice(client, auth_headers, player, balance, fake_supabase):
    _get(client, auth_headers)
    _two_prices(fake_supabase, -10, -25)
    balance['amount'] = Decimal('25')
    assert _choose(client, auth_headers, 'x0', 'right').status_code == 200 and balance['amount'] == Decimal('0')


@pytest.mark.parametrize('side', ['left', 'right'])
def test_when_every_choice_is_out_of_reach_you_pay_what_you_have(client, auth_headers, player, balance, fake_supabase, side):
    _get(client, auth_headers)
    _two_prices(fake_supabase, -10, -25)
    balance['amount'] = Decimal('6')
    assert _choose(client, auth_headers, 'x0', side).status_code == 200 and balance['amount'] == Decimal('0')


def test_week_cannot_end_with_cards_left(client, auth_headers, player):
    _get(client, auth_headers)
    res = client.post('/api/week/complete/', headers=auth_headers)
    assert res.status_code == 400 and res.get_json()['error'] == 'CARDS_REMAINING'


def test_completing_a_week_advances_the_clock_and_locks_until_tomorrow(client, auth_headers, player, fake_supabase):
    _get(client, auth_headers)
    fake_supabase.rows('player_game_clock')[0]['banked_weeks'] = 2      # two weeks left today
    assert _play_week(client, auth_headers).status_code == 200      # the second-last week today...
    res = _play_week(client, auth_headers)                            # ...and the last
    assert res.status_code == 200
    body = res.get_json()['data']
    assert body['receipt']['week'] == 2 and len(body['receipt']['cards']) == week_service.CARDS_PER_WEEK
    assert body['receipt']['month_summary'] is None  # not a payday week
    nxt = body['next']
    assert nxt['week'] == 3 and not nxt['can_play'] and nxt['next_unlock_at']
    assert nxt['teaser']                              # the cliffhanger is already dealt
    assert nxt['last_receipt']['week'] == 2

    card = nxt['deck']['cards'][0]
    assert _choose(client, auth_headers, card['id'], 'left').status_code == 403
    assert client.post('/api/week/complete/', headers=auth_headers).status_code in (400, 403)


def test_four_weeks_a_day_and_missed_days_bank_up_to_fourteen(client, auth_headers, player, monkeypatch):
    assert week_service.WEEKS_PER_DAY == 4 and week_service.MAX_BANKED == 14
    assert _get(client, auth_headers)['banked_weeks'] == 4           # day one: four, to reach payday
    for week in range(1, 5):
        res = _play_week(client, auth_headers)
        assert res.status_code == 200
        assert bool(res.get_json()['data']['receipt']['month_summary']) == (week == 4)
    assert not _get(client, auth_headers)['can_play']                # that's the first day done
    _shift_days(monkeypatch, 1)
    assert _get(client, auth_headers)['banked_weeks'] == 4
    _shift_days(monkeypatch, 5)                                       # away for a long weekend
    data = _get(client, auth_headers)
    assert data['can_play'] and data['banked_weeks'] == 14 and data['weeks_per_day'] == 4
    for _ in range(14):
        assert _play_week(client, auth_headers).status_code == 200
    assert not _get(client, auth_headers)['can_play']


def test_topped_up_is_capped():
    assert week_service.topped_up(0, 1) == 4
    assert week_service.topped_up(3, 1) == 7
    assert week_service.topped_up(6, 3) == 14
    assert week_service.topped_up(1, 0) == 1


def test_unlimited_mode_for_playtesting(client, auth_headers, player, monkeypatch):
    monkeypatch.setenv('GAME_CLOCK_UNLIMITED', '1')
    for _ in range(3):
        assert _play_week(client, auth_headers).status_code == 200
    assert _get(client, auth_headers)['week'] == 4


def test_everyday_cards_respect_requirements(client, auth_headers, player):
    # No job and no rental: job/rental-only cards must never be dealt.
    keys = {c.get('key') for c in _get(client, auth_headers)['deck']['cards']}
    gated = {c['key'] for c in CARDS if c.get('requires') in ('job', 'rental')}
    assert not keys & gated


# --- life events in the deck ---------------------------------------------------------

def _life_event(fake, eid='ev1'):
    fake.rows('life_events').append({
        'id': eid, 'title': 'The Dental Gamble', 'description': 'Pay now or pray later?',
        'event_type': 'challenge', 'impact_sanity': -10, 'impact_income': 0, 'is_active': True,
    })
    fake.rows('life_event_choices').extend([
        {'id': f'{eid}-a', 'life_event_id': eid, 'choice_label': 'Ignore it', 'outcome_description': 'Music up.',
         'cost': 0, 'benefit': 0, 'choice_order': 1, 'impact_sanity': 0, 'impact_income': 0},
        {'id': f'{eid}-b', 'life_event_id': eid, 'choice_label': 'Dentist', 'outcome_description': 'You survive.',
         'cost': 200, 'benefit': 5, 'choice_order': 2, 'impact_sanity': 5, 'impact_income': 0},
    ])


def test_pending_life_event_is_dealt_and_resolved(client, auth_headers, player, fake_supabase, user_id, balance):
    _life_event(fake_supabase)
    fake_supabase.rows('user_life_events').append(
        {'id': 'ule1', 'user_id': user_id, 'life_event_id': 'ev1', 'choice_id': None, 'created_at': '2026-11-01T00:00:00+00:00'})
    cards = _get(client, auth_headers)['deck']['cards']
    card = next(c for c in cards if c['kind'] == 'life_event')
    assert 'user_life_event_id' not in card and all('choice_id' not in ch for ch in card['choices'])
    assert card['choices'][1]['cash'] == -195.0 and card['choices'][1]['sanity'] == 5
    assert card['choices'][0]['sanity'] == 0          # the choice's own value; no fallback to the event's -10

    assert _choose(client, auth_headers, card['id'], 'right').status_code == 200
    assert fake_supabase.rows('user_life_events')[0]['choice_id'] == 'ev1-b'
    assert balance['amount'] == Decimal('805')


# --- the month on payday weeks ----------------------------------------------------------

def test_fourth_week_runs_the_players_month(client, auth_headers, player, fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.setenv('GAME_CLOCK_UNLIMITED', '1')
    player['monthly_income'] = 3000
    fake_supabase.rows('jobs').append({'user_id': user_id, 'title': 'Barista', 'salary': 36000, 'is_current': True})
    fake_supabase.rows('player_rentals').append({
        'id': 'r1', 'player_id': user_id, 'monthly_rent': 900, 'is_active': True, 'rental_properties': {'name': 'Studio'}})

    for _ in range(3):
        body = _play_week(client, auth_headers).get_json()['data']
        assert body['receipt']['month_summary'] is None
    body = _play_week(client, auth_headers).get_json()['data']
    month = body['receipt']['month_summary']
    assert body['receipt']['month'] == 1
    assert body['receipt']['is_payday_week']
    labels = {l['label']: l['amount'] for l in month['lines']}
    assert labels['Salary'] == 3000.0
    assert labels['Rent: Studio'] == -900.0
    assert labels['Groceries'] == pytest.approx(-360.0, abs=2)                  # 12% of income (+ a month of inflation)
    assert labels['Electricity, water & Wi-Fi'] == pytest.approx(-81.0, abs=1)  # unknown home: scaled from the $900 rent
    assert body['next']['month'] == 2
    assert ('add', Decimal('3000.00'), 'Monthly salary') in balance['log']


# --- robustness and economy fixes ------------------------------------------------------

def _set_deck(fake, cards):
    deck = fake.rows('player_weeks')[0]
    for i, c in enumerate(cards):
        c['id'], c['chosen'], c['result'] = f'x{i}', None, None
    deck['cards'] = cards
    return deck


def _card(key):
    return week_service._everyday_card(next(c for c in CARDS if c['key'] == key))


def test_raise_goes_on_the_job_not_permanent_income(client, auth_headers, player, fake_supabase, user_id):
    fake_supabase.rows('jobs').append({'id': 'j1', 'user_id': user_id, 'salary': 36000, 'is_current': True, 'kind': 'job'})
    _get(client, auth_headers)
    _set_deck(fake_supabase, [_card('ask_raise')])
    r = _choose(client, auth_headers, 'x0', 'right')
    assert r.status_code == 200 and r.get_json()['data']['result']['income'] == 100
    assert fake_supabase.rows('jobs')[0]['salary'] == 37200
    assert player['base_monthly_income'] == 0          # quitting the job loses the raise


def test_raise_without_a_job_now_does_nothing(client, auth_headers, player, fake_supabase):
    _get(client, auth_headers)
    _set_deck(fake_supabase, [_card('ask_raise')])
    assert _choose(client, auth_headers, 'x0', 'right').get_json()['data']['result']['income'] == 0


def test_raise_card_is_not_dealt_again_within_a_year(fake_supabase, user_id):
    fake_supabase.rows('player_weeks').append(
        {'user_id': user_id, 'week': 10, 'cards': [{'kind': 'everyday', 'key': 'ask_raise'}, {'kind': 'everyday', 'key': 'found_twenty'}]})
    recent = week_service._recent_everyday_keys(user_id, 40)
    assert 'ask_raise' in recent and 'found_twenty' not in recent      # 30 weeks later: only the raise is cooling down
    assert 'ask_raise' not in week_service._recent_everyday_keys(user_id, 63)


def test_two_cards_played_at_once_both_keep_their_results(client, auth_headers, player, fake_supabase, user_id, balance, monkeypatch):
    from app.services.balance_service import BalanceService
    _get(client, auth_headers)
    _set_deck(fake_supabase, [_card('found_twenty'), _card('found_twenty')])
    real_add = BalanceService.add_balance
    state = {'nested': False}

    def add_and_play_the_other_card(user, amount, reason, category='balance_adjustment'):
        out = real_add(user, amount, reason, category)
        if not state['nested']:           # while card 1's payment is in flight, card 2 is played
            state['nested'] = True
            week_service.choose(user_id, 'x1', 'left')
        return out
    monkeypatch.setattr(BalanceService, 'add_balance', staticmethod(add_and_play_the_other_card))

    assert _choose(client, auth_headers, 'x0', 'left').status_code == 200
    cards = fake_supabase.rows('player_weeks')[0]['cards']
    assert all(c['chosen'] == 'left' and c['result'] for c in cards)    # card 1's result used to be dropped


def test_cast_failure_does_not_strand_the_week(client, auth_headers, player, fake_supabase, monkeypatch):
    from app.game import cast
    monkeypatch.setattr(cast, 'react_to_week', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('boom')))
    assert _play_week(client, auth_headers).status_code == 200
    week1 = next(w for w in fake_supabase.rows('player_weeks') if w['week'] == 1)
    assert week1['status'] == 'completed' and week1['receipt']['texts'] == []


def test_receipt_falls_back_to_listed_effects_when_a_result_is_missing(client, auth_headers, player, fake_supabase):
    _get(client, auth_headers)
    deck = _set_deck(fake_supabase, [_card('found_twenty')])
    deck['cards'][0]['chosen'] = 'left'           # chosen, result never stored
    r = client.post('/api/week/complete/', headers=auth_headers)
    line = r.get_json()['data']['receipt']['cards'][0]
    assert line['cash'] == deck['cards'][0]['choices'][0]['cash'] == 20


# --- life events only go to players they fit ------------------------------------------------------

def test_life_events_only_go_to_players_they_fit():
    fits = week_service._event_fits
    jobless = {'job': False, 'rental': False, 'vehicle': False, 'student_loan': False, 'payday': False}
    assert fits({'requires': None}, jobless)
    for req in ('job', 'rental', 'vehicle', 'student_loan', 'payday'):
        assert not fits({'requires': req}, jobless)
        assert fits({'requires': req}, {**jobless, req: True})


def test_the_deck_skips_office_events_for_a_player_without_a_job(client, auth_headers, player, fake_supabase):
    _life_event(fake_supabase, 'office')
    fake_supabase.rows('life_events')[-1].update(title='Friday 4PM Meeting', requires='job')
    cards = _get(client, auth_headers)['deck']['cards']
    assert not [c for c in cards if c['kind'] == 'life_event']


def test_what_the_deck_knows_about_the_player(fake_supabase, user_id, player):
    fake_supabase.rows('liabilities').append({'id': 'sl', 'user_id': user_id, 'name': 'Student loan', 'remaining_balance': 20000})
    fake_supabase.rows('player_liabilities').append({'id': 'car', 'player_id': user_id, 'is_active': True,
                                                     'liability_items': {'category': 'vehicle'}})
    ctx = week_service._player_context(user_id, week=4)
    assert ctx['student_loan'] and ctx['vehicle'] and ctx['payday']          # week 4 is payday
    assert not week_service._player_context(user_id, week=5)['payday']


def test_every_event_is_loaded_however_many_there_are(fake_supabase):
    # The database returns 1,000 rows at most, without an error: 1,569 of 2,569 events never came up.
    for i in range(2300):
        fake_supabase.rows('life_events').append({'id': f'e{i:05}', 'title': f'E{i}', 'is_active': i != 7})
        fake_supabase.rows('life_event_choices').extend({'id': f'c{i:05}-{n}', 'life_event_id': f'e{i:05}', 'choice_order': 3 - n} for n in (1, 2))
    events, choices = week_service._event_catalog()
    assert len({e['id'] for e in events}) == len(events) == 2299
    assert all([c['choice_order'] for c in choices[e['id']]] == [1, 2] for e in events)


def test_the_signup_clock_gets_the_first_day_weeks():
    """The signup trigger creates the clock with the column default, so it must be the first-day allowance."""
    import re
    from pathlib import Path
    from app.game.week_service import FIRST_DAY_WEEKS
    schema = (Path(__file__).resolve().parents[2] / 'supabase' / 'schema.sql').read_text()
    default = re.search(r'banked_weeks\s+integer not null default (\d+)', schema)
    assert default and int(default.group(1)) == FIRST_DAY_WEEKS == 4


# --- Freshness: no repeats while something new still fits ------------------------------------------

def _history(fake, user_id, ids):
    for i, eid in enumerate(ids):   # oldest first
        fake.rows('user_life_events').append({'id': f'h{i}', 'user_id': user_id, 'life_event_id': eid,
                                              'choice_id': f'{eid}-a', 'created_at': f'2026-01-01T00:{i // 60:02d}:{i % 60:02d}+00:00'})


def test_a_life_event_never_repeats_while_an_unseen_one_fits(fake_supabase, user_id, player):
    # 40 events had, one never had. The old rule only remembered the last 30, so the 10 oldest
    # could come back while the new one waited.
    for i in range(41):
        _life_event(fake_supabase, f'ev{i}')
    _history(fake_supabase, user_id, [f'ev{i}' for i in range(40)])
    ctx = week_service._player_context(user_id, week=5)
    for seed in range(12):
        cards = week_service._life_event_cards(user_id, random.Random(seed), ctx, 1)
        assert [c['life_event_id'] for c in cards] == ['ev40'], seed


def test_once_every_event_was_had_the_longest_ago_comes_back_first(fake_supabase, user_id, player):
    for i in range(5):
        _life_event(fake_supabase, f'ev{i}')
    _history(fake_supabase, user_id, ['ev3', 'ev1', 'ev4', 'ev0', 'ev2', 'ev3'])   # ev3 again most recently
    ctx = week_service._player_context(user_id, week=5)
    cards = week_service._life_event_cards(user_id, random.Random(1), ctx, 1)
    assert [c['life_event_id'] for c in cards] == ['ev1']


def test_everyday_cards_cycle_like_a_shuffled_deck(fake_supabase, user_id, player, monkeypatch):
    from datetime import date
    from app.game.weekly_cards import CARDS
    from app.game.weekly_cards_sequels import STARTERS
    monkeypatch.setattr(week_service, '_today', lambda: date(2027, 6, 15))   # no seasonal cards in June
    ctx = week_service._player_context(user_id, week=1)
    fits = {c['key'] for c in CARDS if week_service._eligible(c, ctx) and week_service.in_season(c, date(2027, 6, 15))}
    fits -= STARTERS       # cards that start a story come round quicker, but never within a year
    dealt, story_weeks = [], {}
    for week in range(1, 301):
        picks = week_service._everyday_picks(user_id, week, ctx, random.Random(week), 2)
        fake_supabase.rows('player_weeks').append(
            {'user_id': user_id, 'week': week, 'cards': [{'kind': 'everyday', 'key': c['key']} for c in picks]})
        for c in picks:
            if c['key'] in STARTERS:
                assert week - story_weeks.get(c['key'], -99) >= week_service.STARTER_AGAIN
                story_weeks[c['key']] = week
        dealt += [c['key'] for c in picks if c['key'] not in STARTERS]
    first_cycle = dealt[:len(fits)]
    assert len(set(first_cycle)) == len(first_cycle) == len(fits)    # every card once before any repeat
    # After that, no card comes back sooner than about a full cycle (a week can straddle the
    # boundary between two cycles, so allow two deals of slack).
    last_at, gaps = {}, []
    for i, key in enumerate(dealt):
        if key in last_at:
            gaps.append(i - last_at[key])
        last_at[key] = i
    assert gaps and min(gaps) >= len(fits) - 2, (min(gaps), len(fits))


def test_a_dropped_connection_is_read_again(fake_supabase, monkeypatch):
    import httpx
    fake_supabase.rows('life_events').append({'id': 'e1', 'title': 'E', 'is_active': True})
    fails, real = [1, 1], fake_supabase.table

    def flaky(name):
        q = real(name)
        if name == 'life_events' and fails:
            def drop():
                fails.pop()
                raise httpx.RemoteProtocolError('gone')
            q.execute = drop
        return q
    monkeypatch.setattr(fake_supabase, 'table', flaky)
    assert [e['id'] for e in week_service._event_catalog()[0]] == ['e1'] and not fails
