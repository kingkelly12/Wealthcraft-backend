"""Dreams (app/game/dreams.py): picked before the first week, shown with their progress, marked on choices."""
from decimal import Decimal

import pytest

from app.game import dreams, milestones, mom, story


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    monkeypatch.setattr(dreams, 'variant', lambda uid: 'dreams')
    fake_supabase.rows('profiles').append({
        'user_id': user_id, 'username': 'tester', 'sanity': 55, 'net_worth': 4000,
        'monthly_income': 3000, 'base_monthly_income': 100, 'credit_score': 700,
    })
    balance['amount'] = Decimal('4000')
    return user_id


def _begin(client, headers, **body):
    return client.post('/api/life/begin/', json={'background': 'scholarship', 'avatar': {}, **body}, headers=headers)


# --- picking ---------------------------------------------------------------------------------------

def test_the_new_life_screen_gets_the_dreams_to_pick_from(client, auth_headers, player):
    data = client.get('/api/life/', headers=auth_headers).get_json()['data']['dreams']
    assert data['max'] == dreams.MAX_DREAMS and data['group'] == 'dreams'
    assert [o['key'] for o in data['options']] == list(dreams.DREAMS)
    assert all(o['emoji'] and o['title'] and o['needs'] for o in data['options'])


def test_dreams_picked_at_the_start_belong_to_the_new_life(client, auth_headers, player, user_id):
    assert _begin(client, auth_headers, dreams=['own_home', 'retire_mom']).status_code == 200
    assert story.load(user_id)[0]['dreams'] == ['own_home', 'retire_mom']


@pytest.mark.parametrize('bad', [['own_home', 'retire_mom', 'first_car', 'family'], ['a_yacht'], 'own_home',
                                 [{'k': 'own_home'}], [['own_home']], [None], [7]])
def test_bad_dreams_are_refused_before_anything_is_reset(client, auth_headers, player, user_id, bad):
    res = _begin(client, auth_headers, dreams=bad)
    assert res.status_code == 400 and res.get_json()['error'] == 'VALIDATION_ERROR'
    assert client.get('/api/life/', headers=auth_headers).get_json()['data']['needs_setup'] is True


def test_starting_without_dreams_still_works(client, auth_headers, player, user_id):
    assert _begin(client, auth_headers).status_code == 200
    assert dreams.chosen(story.load(user_id)[0]) == []


def test_dreams_can_be_changed_and_repeats_are_dropped(client, auth_headers, player, user_id):
    _begin(client, auth_headers, dreams=['own_home'])
    res = client.put('/api/life/dreams/', json={'dreams': ['find_love', 'find_love', 'millionaire']}, headers=auth_headers)
    assert res.status_code == 200
    assert [x['key'] for x in res.get_json()['data']['dreams']] == ['find_love', 'millionaire']


# --- how close -------------------------------------------------------------------------------------

def _f(**kw):
    base = {'cash': Decimal('0'), 'owed': Decimal('0'), 'net_worth': Decimal('0'), 'has_car': False, 'owns_home': False,
            'owns_business': False, 'car_price': Decimal('8000'), 'business_price': Decimal('40000'),
            'deposit': Decimal('10000'), 'mom_coverage': 0.0, 'age': 22}
    return {**base, **kw}


def test_saving_towards_a_price_says_how_much_is_left():
    s = dreams.status('first_car', _f(cash=Decimal('2000')), {})
    assert s['progress'] == 0.25 and s['line'] == '$6,000 to go for the cheapest car' and not s['done']
    assert dreams.status('first_car', _f(has_car=True), {})['done']
    assert dreams.status('own_home', _f(cash=Decimal('5000')), {})['line'] == '$5,000 to go for a deposit'


def test_love_and_family_follow_your_story():
    dating = {'partner': {'name': 'Amani', 'stage': 'dating'}}
    assert dreams.status('find_love', _f(), {})['line'] == 'Single, for now'
    assert dreams.status('find_love', _f(), dating)['progress'] == 0.5
    assert dreams.status('find_love', _f(), {'partner': {'name': 'Amani', 'stage': 'committed'}})['done']
    assert dreams.status('family', _f(), dating)['progress'] == 0.34
    assert dreams.status('family', _f(), {'partner': {'name': 'Amani', 'stage': 'married'}})['progress'] == 0.67
    assert dreams.status('family', _f(), {'kids': [{'name': 'Zuri'}]})['line'] == 'Zuri is here'


def test_owe_nobody_needs_no_debt_and_ten_thousand():
    assert dreams.status('owe_nobody', _f(owed=Decimal('500')), {'milestones': {'peak_debt': 1000}})['progress'] == 0.25
    halfway = dreams.status('owe_nobody', _f(net_worth=Decimal('5000')), {})
    assert halfway['progress'] == 0.75 and not halfway['done']
    assert dreams.status('owe_nobody', _f(net_worth=Decimal('10000')), {})['done']


def test_retire_mom_opens_at_twenty_and_then_follows_her_stage():
    assert dreams.status('retire_mom', _f(age=18), {})['line'].startswith('Opens at 20')
    m = {'mom': {'stage': 'no_nights', 'best': 'no_nights'}}
    s = dreams.status('retire_mom', _f(mom_coverage=0.3), m)
    assert s['line'] == 'No more night shifts · 30% of her month covered' and s['progress'] == 0.3
    assert dreams.status('retire_mom', _f(), {'mom': {'stage': 'retired', 'best': 'retired'}})['done']


def test_multi_millionaire_is_net_worth_out_of_ten_million():
    assert dreams.DREAMS['millionaire'][1] == 'Multi-millionaire'
    s = dreams.status('millionaire', _f(net_worth=Decimal('2500000')), {})
    assert s == {'done': False, 'progress': 0.25, 'line': 'Net worth $2,500,000 of $10,000,000'}
    assert not dreams.status('millionaire', _f(net_worth=Decimal('9999999')), {})['done']
    assert dreams.status('millionaire', _f(net_worth=Decimal('10000000')), {})['done']


@pytest.mark.parametrize('key', list(dreams.DREAMS))
def test_every_dream_has_a_status(key):
    s = dreams.status(key, _f(), {})
    assert set(s) == {'done', 'progress', 'line'} and 0 <= s['progress'] <= 1 and s['line']


def test_the_life_tab_gets_progress_for_each_dream(client, auth_headers, player):
    _begin(client, auth_headers, dreams=['millionaire', 'owe_nobody'])
    got = client.get('/api/life/dreams/', headers=auth_headers).get_json()['data']['dreams']
    assert [x['key'] for x in got] == ['millionaire', 'owe_nobody']
    assert all('progress' in x and x['emoji'] for x in got)


def test_the_control_group_doesnt_get_dreams(client, auth_headers, player, user_id, monkeypatch):
    _begin(client, auth_headers, dreams=['own_home'])
    monkeypatch.setattr(dreams, 'variant', lambda uid: 'control')
    assert client.get('/api/life/dreams/', headers=auth_headers).get_json()['data']['dreams'] == []


def test_the_control_group_is_about_one_in_ten_and_fixed():
    import uuid
    real = dreams.__dict__['variant']
    groups = [real(str(uuid.UUID(int=i))) for i in range(2000)]
    assert 0.06 < groups.count('control') / len(groups) < 0.14


# --- on choices and in the nudges ------------------------------------------------------------------

def test_a_choice_that_touches_your_dream_is_marked():
    d = {'dreams': ['find_love', 'retire_mom']}
    assert dreams.touched([{'act': 'meet'}], d) == ['find_love']
    assert dreams.touched([{'act': 'mom_fund', 'n': 100}], d) == ['retire_mom']
    assert dreams.touched([{'act': 'mom_fund', 'n': 100}], {'dreams': ['own_home']}) == []
    assert dreams.touched([{'cash': -50}], d) == []


def test_your_own_dream_is_nudged_before_a_closer_milestone(monkeypatch):
    import uuid as _uuid
    uid = str(_uuid.uuid4())
    facts = {'cash': Decimal('0'), 'sanity': 70, 'costs': Decimal('1000'), 'owed': Decimal('0'), 'invested': False,
             'owns_home': False, 'deposit': Decimal('10000'), 'mom_started': True, 'mom_retired': False,
             'mom_coverage': 0.72, 'age': 25}
    facts['cash'] = Decimal('2850')    # emergency fund 95% of the way, Mum's Freedom 72%
    monkeypatch.setattr(milestones, 'facts', lambda *a: facts)
    monkeypatch.setattr(milestones, 'variant', lambda u: 'nudge')
    monkeypatch.setattr(milestones, '_replied', lambda ids: {})
    store = {'milestones': {'hit': {}, 'nudges': {}, 'peak_debt': 0}, 'dreams': []}
    monkeypatch.setattr(story, 'mutate', lambda u, fn, attempts=6: (fn(store), store)[1])
    assert milestones.plan(uid, store, 60, ['mom', 'bestie'])['nudge']['key'] == 'emergency_fund'
    store['dreams'] = ['retire_mom']
    assert milestones.plan(uid, store, 60, ['mom', 'bestie'])['nudge']['key'] == 'mom_freedom'


def test_a_life_event_card_marks_the_choice_with_the_dreams_emoji(app):
    from app.game import week_service
    event = {'id': 'e1', 'title': 'Gloria', 'description': 'Still on nights.', 'event_type': 'neutral', 'conditions': []}
    choices = [
        {'id': 'c1', 'choice_label': 'Start her fund', 'outcome_description': '', 'cost': 100, 'benefit': 0,
         'impact_sanity': 3, 'impact_income': 0, 'effects': [{'act': 'mom_fund', 'n': 100}]},
        {'id': 'c2', 'choice_label': 'Change the subject', 'outcome_description': '', 'cost': 0, 'benefit': 0,
         'impact_sanity': -2, 'impact_income': 0, 'effects': [{'m': 'mom', 'd': -2}]},
    ]
    card = week_service._life_event_card(event, choices, story_data={**story.blank(), 'dreams': ['retire_mom']}, week=10)
    assert card['choices'][0]['dreams'] == [{'key': 'retire_mom', 'emoji': '👩‍🦱'}]
    assert 'dreams' not in card['choices'][1]


# --- batch 2: first steps, reaching them, the life summary ------------------------------------------

def test_each_picked_dream_gets_its_first_step_in_weeks_one_to_three():
    d = {'dreams': ['own_home', 'retire_mom']}
    assert [dreams.start_for_week(d, w) for w in (0, 1, 2, 3)] == [None, 'own_home', 'retire_mom', None]
    assert dreams.start_for_week({}, 1) is None


@pytest.mark.parametrize('week, dealt, first', [(1, False, 1), (1, True, 2), (2, True, 3), (2, False, 2), (4, True, 5)])
def test_dreams_picked_after_the_first_week_still_get_every_first_step(client, auth_headers, player, user_id, fake_supabase, week, dealt, first):
    _begin(client, auth_headers)
    fake_supabase.rows('player_game_clock')[0]['week'] = week
    if dealt:
        fake_supabase.rows('player_weeks').append({'id': 'w', 'user_id': user_id, 'week': week, 'status': 'open', 'cards': []})
    url = '/api/life/dreams/'
    assert client.put(url, json={'dreams': ['own_home', 'retire_mom']}, headers=auth_headers).status_code == 200
    d = story.load(user_id)[0]
    # From the next cards to be dealt: this week's, unless the player has them already.
    assert [dreams.start_for_week(d, w) for w in range(first - 1, first + 3)] == [None, 'own_home', 'retire_mom', None]
    fake_supabase.rows('player_game_clock')[0]['week'] = week + 1
    client.put(url, json={'dreams': ['own_home', 'family']}, headers=auth_headers)
    assert dreams.start_for_week(story.load(user_id)[0], first) == 'own_home'        # changing them doesn't start it over


def test_dreams_first_picked_late_in_a_life_deal_no_first_steps(client, auth_headers, player, user_id, fake_supabase):
    _begin(client, auth_headers)
    fake_supabase.rows('player_game_clock')[0]['week'] = 30
    client.put('/api/life/dreams/', json={'dreams': ['own_home']}, headers=auth_headers)
    assert not any(dreams.start_for_week(story.load(user_id)[0], w) for w in range(2, 60))


def test_a_dream_flag_marks_the_choice():
    d = {'dreams': ['first_car', 'family']}
    assert dreams.touched([{'flag': 'dream_first_car_saver', 'w': 52}], d) == ['first_car']
    assert dreams.touched([{'flag': 'car_itch', 'w': 8}], d) == []
    # An ordinary flag that happens to start with a dream's name isn't a step towards it.
    assert dreams.touched([{'flag': 'family_insurance', 'w': 52}], d) == []


def test_every_flag_in_the_dream_events_is_a_dream_flag():
    import os
    import re
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '16_dream_starts.txt')
    flags = re.findall(r'flag (\w+)', open(path).read())
    assert flags and all(any(f.startswith(f'dream_{k}') for k in dreams.DREAMS) for f in flags), flags


def test_the_rooftop_party_is_only_for_players_with_nobody():
    import os
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '16_dream_starts.txt')
    head = next(l for l in open(path) if l.startswith("# Jordan's Rooftop Party"))
    assert '!partner' in head


def test_the_credit_card_spend_is_debt_not_cash():
    import os
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '16_dream_starts.txt')
    text = open(path).read()
    assert 'debt 500 29% 12m "Credit card"' in text and 'borrow 500' not in text


def test_a_dream_reached_once_still_shows_as_reached(client, auth_headers, player, user_id, monkeypatch):
    _begin(client, auth_headers, dreams=['first_car'])
    story.mutate(user_id, lambda d: d.update(dreams_reached={'first_car': 22}))
    _facts_for(monkeypatch, has_car=False, age=25)          # sold it since
    got = client.get('/api/life/dreams/', headers=auth_headers).get_json()['data']['dreams'][0]
    assert got['done'] is True and got['progress'] == 1.0 and '22' in got['line']


def test_the_dream_condition_reads_your_picks():
    from app.game import story as st
    assert st._test('dream:own_home', {}, {'dreams': ['own_home']}, 1)
    assert not st._test('dream:own_home', {}, {'dreams': ['first_car']}, 1)


def test_every_dream_has_a_first_step_event():
    import os
    import re
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '16_dream_starts.txt')
    text = open(path).read()
    for k in dreams.DREAMS:
        assert len(re.findall(rf'\| dream:{k}[ ,]', text)) == 1, k


def _week_one_deck(fake_supabase, user_id, picked, monkeypatch):
    from app.game import week_service
    events = [
        {'id': 'ev_home', 'title': 'Her First Flat at 26', 'description': 'x', 'event_type': 'opportunity',
         'conditions': ['dream:own_home'], 'is_active': True},
        {'id': 'ev_mom', 'title': 'Mum Called From the Night Shift', 'description': 'x', 'event_type': 'neutral',
         'conditions': ['dream:retire_mom'], 'is_active': True},
    ]
    choices = {e['id']: [{'id': f"{e['id']}_{s}", 'choice_label': s, 'outcome_description': '', 'cost': 0, 'benefit': 0,
                          'impact_sanity': 1, 'impact_income': 0, 'effects': [{'flag': 'dream_own_home_plan', 'w': 52}]}
                         for s in ('a', 'b')] for e in events}
    monkeypatch.setattr(week_service, '_event_catalog', lambda: (events, choices))
    monkeypatch.setattr(week_service, '_life_event_history', lambda uid: {})
    story.mutate(user_id, lambda d: d.update(dreams=picked))
    ctx = {'story': story.load(user_id)[0], 'week': 1, 'balance': 1000}
    import random as _r
    return week_service._life_event_cards(user_id, _r.Random(1), ctx, 0)   # want 0: only the dream start


def _mom_deck(fake_supabase, user_id, picked, monkeypatch, week=40, last=None, stage_fits=True):
    from datetime import datetime, timedelta, timezone
    from app.game import week_service
    events = [{'id': 'ev_uniform', 'title': 'Mum Fell Asleep in Her Uniform', 'description': 'x', 'event_type': 'neutral',
               'conditions': [], 'is_active': True}]
    choices = {'ev_uniform': [{'id': f'u_{s}', 'choice_label': s, 'outcome_description': '', 'cost': 0, 'benefit': 0,
                               'impact_sanity': 0, 'impact_income': 0, 'effects': []} for s in ('a', 'b')]}
    monkeypatch.setattr(week_service, '_event_catalog', lambda: (events, choices))
    seen = {} if last is None else {'ev_uniform': (datetime.now(timezone.utc) - timedelta(days=last)).isoformat()}
    monkeypatch.setattr(week_service, '_life_event_history', lambda uid: seen)
    monkeypatch.setattr(week_service, '_event_fits', lambda e, ctx: stage_fits)
    story.mutate(user_id, lambda d: d.update(dreams=picked))
    ctx = {'story': story.load(user_id)[0], 'week': week, 'balance': 1000}
    import random as _r
    return week_service._life_event_cards(user_id, _r.Random(1), ctx, 0)   # want 0: no random events


def test_a_retire_mom_dreamer_gets_the_event_that_opens_it(fake_supabase, user_id, player, monkeypatch):
    assert [c['life_event_id'] for c in _mom_deck(fake_supabase, user_id, ['retire_mom'], monkeypatch)] == ['ev_uniform']
    # Not for players who didn't pick it, nor before it fits (under 20, or her goal already started).
    assert _mom_deck(fake_supabase, user_id, ['own_home'], monkeypatch) == []
    assert _mom_deck(fake_supabase, user_id, ['retire_mom'], monkeypatch, stage_fits=False) == []


def test_the_mom_event_waits_a_while_after_a_no(fake_supabase, user_id, player, monkeypatch):
    assert _mom_deck(fake_supabase, user_id, ['retire_mom'], monkeypatch, last=3) == []
    assert len(_mom_deck(fake_supabase, user_id, ['retire_mom'], monkeypatch, last=dreams.OPENER_EVERY_DAYS + 1)) == 1


def test_every_opener_is_a_real_event():
    import os
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story')
    text = ''.join(open(os.path.join(path, f)).read() for f in os.listdir(path) if f.endswith('.txt'))
    for title in dreams.OPENERS.values():
        assert f'# {title} |' in text, title


def test_week_one_deals_the_first_dreams_first_step(fake_supabase, user_id, player, monkeypatch):
    cards = _week_one_deck(fake_supabase, user_id, ['retire_mom', 'own_home'], monkeypatch)
    assert [c['life_event_id'] for c in cards] == ['ev_mom']
    cards = _week_one_deck(fake_supabase, user_id, ['own_home'], monkeypatch)
    assert [c['life_event_id'] for c in cards] == ['ev_home']
    assert cards[0]['choices'][0]['dreams'] == [{'key': 'own_home', 'emoji': '🏡'}]


def _facts_for(monkeypatch, **kw):
    monkeypatch.setattr(dreams, '_facts', lambda uid, d, week: _f(**kw))


def test_reaching_a_dream_records_your_age_once(client, auth_headers, player, user_id, monkeypatch):
    _begin(client, auth_headers, dreams=['first_car', 'own_home'])
    _facts_for(monkeypatch, has_car=True, age=21)
    got = dreams.track(user_id)
    assert got == [{'key': 'first_car', 'emoji': '🚗', 'title': 'Your first car', 'age': 21}]
    assert dreams.track(user_id) == []
    assert story.load(user_id)[0]['dreams_reached'] == {'first_car': 21}


def test_a_dream_already_true_when_you_pick_it_isnt_news(client, auth_headers, player, user_id, monkeypatch):
    _begin(client, auth_headers, dreams=['own_home'])
    _facts_for(monkeypatch, has_car=True, age=27)
    client.put('/api/life/dreams/', json={'dreams': ['own_home', 'first_car']}, headers=auth_headers)
    assert story.load(user_id)[0]['dreams_reached'] == {'first_car': None}
    assert dreams.track(user_id) == []


def test_the_life_summary_lists_each_dream_and_when(client, auth_headers, player, user_id, monkeypatch):
    _begin(client, auth_headers, dreams=['own_home', 'family', 'first_car'])
    story.mutate(user_id, lambda d: d.update(dreams_reached={'own_home': 31}))
    _facts_for(monkeypatch, has_car=True, age=40)        # the car came in the last week
    assert dreams.summary_fields(user_id)['dreams'] == [
        {'key': 'own_home', 'emoji': '🏡', 'title': 'A home of your own', 'reached': True, 'age': 31},
        {'key': 'family', 'emoji': '👶', 'title': 'Start a family', 'reached': False, 'age': None},
        {'key': 'first_car', 'emoji': '🚗', 'title': 'Your first car', 'reached': True, 'age': 40},
    ]


def test_no_dreams_no_summary_lines(client, auth_headers, player, user_id):
    _begin(client, auth_headers)
    assert dreams.summary_fields(user_id) == {}
