"""The new life event batches (scripts/events/story/17_business.txt, 18_home.txt): each choice runs."""
import importlib.util
import os
import random
from decimal import Decimal

import pytest

from app.game import story, week_service

BATCHES = ('17_business.txt', '18_home.txt', '19_work.txt', '20_money.txt', '21_people.txt', '22_fun.txt', '23_extra.txt',
           '24_good_timing.txt', '25_good_timing_more.txt', '27_partner_moments.txt',
           '28_partner_moments_later.txt')


def _events(name=None):   # None: every file
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'build_story_events.py')
    spec = importlib.util.spec_from_file_location('build_story_events', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    events, errors = mod.parse_new()
    assert not errors
    return [e for e in events if name in (None, e['file'])]


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 700})
    fake_supabase.rows('player_game_clock').append({'user_id': user_id, 'week': 10, 'banked_weeks': 5,
                                                    'bank_updated_on': week_service._today().isoformat()})
    return user_id


def test_the_home_batch_is_180_events_for_every_kind_of_home():
    events = _events('18_home.txt')
    assert len(events) == 180
    has = lambda word: sum(1 for e in events if word in e['conditions'])
    assert has('owner') >= 35 and has('staybnb') == 25 and has('has_roommate') >= 17 and has('rental') >= 45
    assert has('!owner') >= 20 and has('mortgage') >= 5


@pytest.mark.parametrize('name', BATCHES)
def test_every_choice_in_the_batch_plays_through_the_engine(fake_supabase, player, balance, name):
    ctx = {'week': 10, 'age': 25, 'job': True, 'vehicle': True, 'rental': True, 'owner': True, 'staybnb': True,
           'mortgage': True, 'credit_score': 700, 'business': None, 'rel': {}, 'gig': True,
           'work': {'title': 'Bank Teller', 'company': 'FHB', 'field': 'finance', 'level': 'entry', 'months': 3},
           'debt': True, 'invests': True, 'balance': 50000}
    for e in _events(name):
        for i, c in enumerate(e['choices']):
            balance['amount'] = Decimal('50000')
            out = story.apply_choice(player, c['effects'], 10, ctx, rng=random.Random(i), conditions=e['conditions'])
            assert '{' not in (out['say'] or ''), e['title']


# --- work (19_work.txt): the job conditions, {job} and {company}, promotions, pay cuts and gigs -----------------

WORK = {'title': 'Bank Teller', 'company': 'FHB', 'field': 'finance', 'level': 'junior', 'months': 14}


def test_job_conditions_read_the_main_job():
    ctx = {'work': WORK, 'gig': False, 'job': True}
    fits = lambda conds: story.fits(conds, ctx, {}, 10)
    assert fits(['employed', 'field:finance', 'level:junior', 'level:entry+', 'tenure:12-24', '!gig'])
    assert not fits(['field:tech']) and not fits(['level:mid+']) and not fits(['tenure:0-2']) and not fits(['tenure:24'])
    gig_only = {'work': None, 'gig': True, 'job': True}   # a gig is a job, but not a main job
    assert story.fits(['!employed', 'gig'], gig_only, {}, 10)
    assert not story.fits(['level:entry+'], gig_only, {}, 10) and not story.fits(['tenure:0'], gig_only, {}, 10)


def test_job_tokens_fill_from_the_main_job():
    d = {'job_title': 'Registered Nurse', 'company': 'City Hospital'}
    assert story.fill('Your shift as {job} at {company}.', d) == 'Your shift as Registered Nurse at City Hospital.'
    assert story.fill('{Company} pays late.', {}) == 'Work pays late.'


def test_the_builder_wants_a_main_job_for_job_tokens():
    events = _events('19_work.txt')
    uses = [e for e in events if '{job}' in e['description'] or '{company}' in e['description']]
    assert uses and all(any(c == 'employed' or c.split(':')[0] in ('field', 'level', 'tenure') for c in e['conditions']) for e in uses)


@pytest.fixture
def ladder(fake_supabase, user_id, monkeypatch):
    from app.services.profile_service import ProfileService
    monkeypatch.setattr(ProfileService, 'recalculate_monthly_income', staticmethod(lambda uid: 0))
    fake_supabase.rows('job_market').extend([
        {'id': 'm1', 'title': 'Junior Accountant', 'company': 'Ledger', 'industry': 'Finance', 'salary': 52000, 'level': 'junior', 'kind': 'job'},
        {'id': 'm2', 'title': 'Senior Accountant', 'company': 'FHB', 'industry': 'Finance', 'salary': 30000, 'level': 'junior', 'kind': 'job'},
    ])
    fake_supabase.rows('jobs').extend([
        {'id': 'j1', 'user_id': user_id, 'title': 'Bank Teller', 'company': 'FHB', 'industry': 'Finance', 'salary': 32000,
         'level': 'entry', 'kind': 'job', 'is_current': True, 'months_worked': 8},
        {'id': 'g1', 'user_id': user_id, 'title': 'Dog Walker', 'kind': 'gig', 'weekly_pay': 80, 'is_current': True},
    ])
    return fake_supabase


def _job(sb, jid):
    return next(j for j in sb.rows('jobs') if j['id'] == jid)


def test_a_promotion_climbs_one_rung_in_the_same_field(ladder, user_id, balance):
    out = story.apply_choice(user_id, [{'act': 'promote'}], 10, {})
    job = _job(ladder, 'j1')
    # The same company's next rung, at least 12% more (its listing pays less, so 12% wins).
    assert job['level'] == 'junior' and job['title'] == 'Senior Accountant' and job['salary'] == 35840
    assert any(c['text'].startswith('🎉 Promoted: Senior Accountant') for c in out['chips'])
    assert float(out['income']) == pytest.approx(320)


def test_at_the_top_a_promotion_is_a_raise(ladder, user_id, balance):
    _job(ladder, 'j1').update(level='executive', salary=200000)
    story.apply_choice(user_id, [{'act': 'promote'}], 10, {})
    assert _job(ladder, 'j1')['level'] == 'executive' and _job(ladder, 'j1')['salary'] == 224000


def test_a_pay_cut_never_goes_below_nothing(ladder, user_id, balance):
    out = story.apply_choice(user_id, [{'act': 'raise', 'n': -100}], 10, {})
    assert _job(ladder, 'j1')['salary'] == 30800 and any('Pay cut' in c['text'] for c in out['chips'])
    story.apply_choice(user_id, [{'act': 'raise', 'n': -99999}], 10, {})
    assert _job(ladder, 'j1')['salary'] == 0


def test_gig_pay_and_gig_end_change_the_side_gig(ladder, user_id, balance):
    from app.game.story_text import compile_effects
    story.apply_choice(user_id, compile_effects('> gig_pay +20'), 10, {})
    assert _job(ladder, 'g1')['weekly_pay'] == 100
    story.apply_choice(user_id, compile_effects('> gig_pay -500'), 10, {})
    assert _job(ladder, 'g1')['weekly_pay'] == 0
    out = story.apply_choice(user_id, compile_effects('> gig_end'), 10, {})
    assert _job(ladder, 'g1')['is_current'] is False and _job(ladder, 'j1')['is_current'] is True
    assert any(c['text'].startswith('🧾 Gig ended') for c in out['chips'])


def test_the_work_batch_is_220_events_across_every_field():
    events = _events('19_work.txt')
    assert len(events) == 220
    from app.game.story_text import FIELD_WORDS
    for field in FIELD_WORDS:
        assert sum(1 for e in events if f'field:{field}' in e['conditions']) == 5, field
    assert sum(1 for e in events if '!employed' in e['conditions']) >= 25
    assert sum(1 for e in events if 'gig' in e['conditions']) >= 18


def test_the_week_knows_your_main_job_and_gig(ladder, user_id, balance):
    ctx = week_service._player_context(user_id, 10)
    assert ctx['work'] == {'title': 'Bank Teller', 'company': 'FHB', 'field': 'finance', 'level': 'entry', 'months': 8}
    assert ctx['gig'] is True and ctx['job'] is True
    assert ctx['story']['job_title'] == 'Bank Teller' and ctx['story']['company'] == 'FHB'
    ladder.rows('jobs')[0]['is_current'] = False   # only the gig left: no main job, so no boss and no office events
    ctx = week_service._player_context(user_id, 10)
    assert ctx['job'] is False and ctx['work'] is None and ctx['gig'] is True
    assert story.fits(['no_job'], ctx, {}, 10) and not story.fits(['job'], ctx, {}, 10)


# --- money (20_money.txt): debt, invests, balance, pay_debt ---------------------------------------------------------

def test_money_conditions_read_cash_debt_and_investments():
    from app.game.story_text import condition_ok
    assert all(condition_ok(c) for c in ('debt', '!debt', 'invests', 'balance<500', 'balance>=10000'))
    ctx = {'balance': 300, 'debt': True, 'invests': False}
    assert story.fits(['debt', '!invests', 'balance<500', 'balance>=300'], ctx, {}, 10)
    assert not story.fits(['balance>=1000'], ctx, {}, 10) and not story.fits(['invests'], ctx, {}, 10)


def test_pay_debt_pays_the_costliest_debt_from_cash(fake_supabase, user_id, balance):
    from decimal import Decimal
    fake_supabase.rows('liabilities').extend([
        {'id': 'cheap', 'user_id': user_id, 'name': 'Student loan', 'remaining_balance': 5000, 'interest_rate': 4},
        {'id': 'card', 'user_id': user_id, 'name': 'Credit card', 'remaining_balance': 300, 'interest_rate': 24},
        {'id': 'home', 'user_id': user_id, 'name': 'Mortgage: Flat', 'remaining_balance': 90000, 'interest_rate': 30,
         'player_home_id': 'h1'},
    ])
    balance['amount'] = Decimal('1000')
    out = story.apply_choice(user_id, [{'act': 'pay_debt', 'n': 500}], 10, {})
    assert balance['amount'] == Decimal('700')                       # only what was owed: $300
    assert not any(l['id'] == 'card' for l in fake_supabase.rows('liabilities'))   # paid off and gone
    assert any('Credit card paid off' in c['text'] for c in out['chips']) and out['cash'] == Decimal('-300')
    balance['amount'] = Decimal('200')
    story.apply_choice(user_id, [{'act': 'pay_debt', 'n': 500}], 10, {})
    assert balance['amount'] == 0                                    # only what you have
    assert next(l for l in fake_supabase.rows('liabilities') if l['id'] == 'cheap')['remaining_balance'] == 4800
    assert next(l for l in fake_supabase.rows('liabilities') if l['id'] == 'home')['remaining_balance'] == 90000


def test_the_money_batch_is_180_events_for_every_money_situation():
    events = _events('20_money.txt')
    assert len(events) == 180
    has = lambda pred: sum(1 for e in events if any(pred(c) for c in e['conditions']))
    assert has(lambda c: c == 'debt') >= 35 and has(lambda c: c.startswith('balance<')) >= 24
    assert has(lambda c: c.startswith('balance>=')) >= 20 and has(lambda c: c in ('invests', '!invests')) >= 24
    assert has(lambda c: c.startswith('credit')) >= 20


def test_no_event_claims_a_debt_payment_you_cannot_afford_or_charges_it_twice():
    from app.game.story_text import kind, walk
    for e in _events():
        have = max([int(c[9:]) for c in e['conditions'] if c.startswith('balance>=')] or [0])
        for c in e['choices']:
            steps = list(walk(c['effects']))
            paid = max([s['n'] for s in steps if kind(s) == 'pay_debt'] or [0])
            if not paid:
                continue
            given = sum(s['cash'] for s in steps if kind(s) == 'cash') + sum(s['n'] for s in steps if kind(s) == 'borrow')
            assert paid <= have + given + c['benefit'], e['title']
            assert not c['cost'], f"{e['title']}: pay_debt already takes the money"


def test_money_events_that_assume_months_have_passed_come_as_follow_ups():
    from app.game.story_text import followup_titles
    events = {e['title']: e for e in _events('20_money.txt')}
    booked = {t for e in events.values() for c in e['choices'] for t in followup_titles(c['effects'])}
    for t in ('Halfway There', 'One Debt Nearly Gone', 'The Plan Is Working', 'The Habit Pays Off', 'Your Score Is Climbing',
              'Six Months In', 'One Year of Investing', 'Before the 0% Ends'):
        assert 'followup' in events[t]['conditions'] and t in booked, t


def test_money_events_reach_the_right_players():
    c = {e['title']: e['conditions'] for e in _events('20_money.txt')}
    jobless = {'payday': True, 'work': None, 'balance': 40, 'debt': True, 'debts': 1}
    for t in ('Payday Feeling', 'The $250 Payday Cart', 'Walk or Bus?', 'Three Days Till Payday', "I'm Broke This Month"):
        assert not story.fits(c[t], jobless, {}, 10) and story.fits(c[t], {**jobless, 'work': {'title': 'Clerk'}}, {}, 10), t
    rich = {'balance': 5_000_000}
    assert not story.fits(c['Five Digits'], rich, {}, 10) and story.fits(c['Five Digits'], {'balance': 11000}, {}, 10)
    assert not story.fits(c['Gold, Land or Stocks?'], rich, {}, 10)
    assert not story.fits(c['The Rent Is $80 Short'], {'balance': 290, 'rental': True}, {}, 10)
    assert not story.fits(c['Your Limit Went Up'], jobless, {}, 10) and not story.fits(c['Adding It All Up'], jobless, {}, 10)
    assert not story.fits(c['The Rainy Day'], {'balance': 5000}, {}, 10)
    assert next(e for e in _events('20_money.txt') if e['title'] == 'Christmas in Debt')['season'][:2] == ('12-01', '12-24')


def test_debt_payment_events_skip_someone_who_only_owes_a_player(fake_supabase, user_id, balance):
    pays = [{'effects': [{'chance': 50, 'do': [{'act': 'pay_debt', 'n': 300}]}]}, {'effects': None}]
    fake_supabase.rows('liabilities').append({'user_id': user_id, 'name': 'Loan from a friend', 'liability_type': 'p2p_loan',
                                              'remaining_balance': 400})
    ctx = week_service._player_context(user_id, 30)
    assert ctx['debt'] and not ctx['payable_debt']
    assert not week_service._debt_to_pay(pays, ctx) and week_service._debt_to_pay([{'effects': None}], ctx)
    fake_supabase.rows('liabilities').append({'user_id': user_id, 'name': 'Card', 'liability_type': 'personal_loan', 'remaining_balance': 90})
    assert week_service._debt_to_pay(pays, week_service._player_context(user_id, 30))


def test_the_people_batch_is_200_events_of_love_family_and_friends():
    events = _events('21_people.txt')
    assert len(events) == 200
    touches = lambda area: sum(1 for e in events if area in {a for c in e['choices'] for a in story.preview(c['effects'])['areas']})
    assert touches('love') >= 75 and touches('family') >= 55 and touches('friends') >= 55
    assert sum(1 for e in events if 'single' in e['conditions']) >= 18
    assert sum(1 for e in events if any(c.startswith('kid_age:') for c in e['conditions'])) >= 24


def test_the_fun_batch_is_150_events_with_seasons_that_come_round():
    from datetime import date
    events = _events('22_fun.txt')
    assert len(events) == 150
    seasonal = [e for e in events if e['season']]
    assert len(seasonal) >= 18
    for e in seasonal:   # every window is a real calendar range: in season on its first day
        start, end, label, emoji = e['season']
        m, d = map(int, start.split('-'))
        assert week_service.in_season({'season_start': start, 'season_end': end}, date(2027, m, d)), e['title']
    # Light, everyday life: no event here can cost a job, a home or a relationship.
    from app.game.story_text import MAJOR, kind, walk
    assert not any(kind(s) in MAJOR for e in events for c in e['choices'] for s in walk(c['effects']))


def test_the_extra_50_put_the_job_and_money_options_to_work():
    from app.game.story_text import walk, kind
    events = _events('23_extra.txt')
    assert len(events) == 50
    steps = lambda e: {kind(x) for c in e['choices'] for x in walk(c['effects'])}
    new_conds = ('employed', 'gig', 'debt', 'invests', 'mortgage', 'followup', 'credit')   # followup: a habit's payoff
    uses = lambda e: steps(e) & {'promote', 'gig_pay', 'gig_end', 'pay_debt', 'raise', 'flag', 'then', 'hired'} \
        or any(c.lstrip('!').split(':')[0].split('<')[0].split('>')[0] in new_conds + ('field', 'level', 'tenure', 'balance')
               for c in e['conditions'])
    assert all(uses(e) for e in events)
    count = lambda k: sum(1 for e in events if k in steps(e))
    assert count('promote') >= 10 and count('pay_debt') >= 9 and count('gig_pay') + count('gig_end') >= 6
    assert any(x.get('act') == 'raise' and x['n'] < 0 for e in events for c in e['choices'] for x in walk(c['effects']))


# --- how long you've had it: home_owned, biz_owned, hosted, mortgage_paid ------------------------------------------

def test_ownership_length_conditions_parse_and_fit():
    from app.game.story_text import condition_ok
    assert all(condition_ok(c) for c in ('home_owned:13-16', 'biz_owned:6', 'hosted:2', '!hosted:13', 'mortgage_paid:48-60'))
    assert not condition_ok('home_owned:soon') and not condition_ok('owned:12')
    ctx = {'home_months': 14, 'biz_months': 3, 'hosted_months': 0, 'mortgage_paid': 50}
    assert story.fits(['home_owned:13-16', 'mortgage_paid:48-60', 'hosted:0'], ctx, {}, 10)
    assert not story.fits(['biz_owned:6'], ctx, {}, 10) and story.fits(['!biz_owned:6'], ctx, {}, 10)
    # Not having one at all never fits, whatever the numbers.
    assert not story.fits(['home_owned:0'], {}, {}, 10) and not story.fits(['mortgage_paid:0-100'], {}, {}, 10)


def test_the_week_knows_how_long_you_have_owned_things(fake_supabase, user_id, balance):
    fake_supabase.rows('player_homes').append({'id': 'h1', 'player_id': user_id, 'is_active': True, 'lives_in': True, 'months_held': 14})
    fake_supabase.rows('liabilities').append({'user_id': user_id, 'name': 'Mortgage: Bungalow', 'player_home_id': 'h1',
                                              'amount': 80000, 'total_interest': 20000, 'remaining_balance': 40000})
    fake_supabase.rows('staybnb_listings').append({'id': 'l1', 'user_id': user_id, 'status': 'listed', 'listed_week': 2,
                                                   'created_at': '2026-01-01'})
    ctx = week_service._player_context(user_id, 30)
    assert ctx['home_months'] == 14 and ctx['mortgage_paid'] == 60 and ctx['hosted_months'] == 7
    assert ctx['owner'] and ctx['mortgage'] and ctx['staybnb'] and ctx['biz_months'] is None
    assert story.fits(['home_owned:13-16'], ctx, {}, 30) and not story.fits(['mortgage_paid:48-55'], ctx, {}, 30)


def test_the_events_that_assume_time_has_passed_wait_for_it():
    want = {'Your First Year as an Owner': 'home_owned:13-16', 'Your Mortgage Is Half Paid': 'mortgage_paid:48-60',
            'One Year of Hosting': 'hosted:13-18', 'The Thief Who Comes Back': 'biz_owned:13'}
    events = {e['title']: e for e in _events('17_business.txt') + _events('18_home.txt')}
    for title, cond in want.items():
        assert cond in events[title]['conditions'], title


def test_mums_loan_pays_the_app_not_your_dearest_debt(fake_supabase, user_id, balance):
    fake_supabase.rows('liabilities').extend([
        {'id': 'app', 'user_id': user_id, 'name': 'Loan app', 'interest_rate': 30, 'remaining_balance': 102.5, 'liability_type': 'personal_loan'},
        {'id': 'card', 'user_id': user_id, 'name': 'Store card', 'interest_rate': 35, 'remaining_balance': 400, 'liability_type': 'personal_loan'}])
    balance['amount'] = Decimal('10')
    story.apply_choice(user_id, [{'act': 'borrow', 'n': 130, 'name': 'Loan from Mum', 'rate': 0, 'months': 1},
                                 {'act': 'pay_debt', 'n': 130, 'name': 'loan app'}], 10, {})
    left = {l['name']: float(l['remaining_balance']) for l in fake_supabase.rows('liabilities')}
    assert left == {'Store card': 400.0, 'Loan from Mum': 130.0}
    assert balance['amount'] == Decimal('37.50')


def test_only_someone_who_owes_a_loan_app_gets_its_events():
    assert story.fits(['loan_app_debt'], {'loan_app_debt': True}, story.blank(), 10)
    assert not story.fits(['loan_app_debt'], {'debt': True}, story.blank(), 10)


def test_a_choice_says_when_it_can_move_hidden_money():
    event = {'id': 'e', 'title': 'Fees', 'description': 'd', 'conditions': None}
    choice = lambda i, fx: {'id': i, 'choice_label': i, 'outcome_description': 'o', 'cost': 0, 'benefit': 0,
                            'impact_sanity': 0, 'impact_income': 0, 'effects': fx}
    card = week_service._life_event_card(event, [
        choice('a', [{'chance': 0.5, 'do': [{'cash': -96}], 'else': []}]), choice('b', [{'m': 'boss', 'd': 5}])])
    shown = week_service.public_card(card)['choices']
    assert shown[0]['money'] is True and 'money' not in shown[1] and 'effects' not in shown[0]
