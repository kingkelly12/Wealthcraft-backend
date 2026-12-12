"""Life milestones the cast texts about (app/game/milestones.py): nudges when you're close, celebrations when you hit one."""
import uuid
from decimal import Decimal

import pytest

from app.game import cast, milestones, mom, story
from app.game.cast_lines import LINES

WEEK = 60
LIVING = milestones.LIVING * Decimal(str(milestones.INFLATION ** (WEEK / 52)))


@pytest.fixture
def player(app, fake_supabase, balance, monkeypatch):
    uid = str(uuid.uuid4())
    fake_supabase.tables.update({
        'player_story': [], 'cast_messages': [], 'player_relationships': [],
        'profiles': [{'user_id': uid, 'sanity': 70, 'monthly_income': 3000}],
        'liabilities': [], 'player_rentals': [], 'user_assets': [], 'player_homes': [],
        'home_listings': [{'id': 'h1', 'price': 50000}, {'id': 'h2', 'price': 90000}],
        'player_game_clock': [{'user_id': uid, 'week': WEEK}],
        'player_lives': [{'id': str(uuid.uuid4()), 'user_id': uid, 'is_current': True, 'start_age': 18, 'life_number': 1}],
    })
    monkeypatch.setattr(milestones, 'variant', lambda uid: 'nudge')
    balance['amount'] = Decimal('0')
    return uid


def _target(rent=0):
    return (Decimal(rent) + LIVING) * milestones.EMERGENCY_MONTHS


def _plan(uid, week=WEEK, present=('mom', 'bestie', 'ex')):
    return milestones.plan(uid, story.load(uid)[0], week, list(present))


def _ms(uid):
    return story.load(uid)[0]['milestones']


def _texts(fake, who=None):
    return [m for m in fake.rows('cast_messages') if not m['from_player'] and (who is None or m['character'] == who)]


def _bodies(who, situation, **fill):
    return [cast._fill(b, fill) for b, _ in LINES[(who, situation)]]


# --- progress ----------------------------------------------------------------------------------------

def test_an_emergency_fund_is_three_months_of_rent_loans_and_living(player, fake_supabase, balance):
    fake_supabase.rows('player_rentals').append({'player_id': player, 'monthly_rent': 1000, 'is_active': True})
    fake_supabase.rows('liabilities').append({'user_id': player, 'remaining_balance': 900, 'amount': 900, 'monthly_payment': 100})
    f = milestones.facts(player, {}, WEEK)
    assert f['costs'] == Decimal('1100') + LIVING
    balance['amount'] = (Decimal('1100') + LIVING) * 3
    assert milestones.progress('emergency_fund', milestones.facts(player, {}, WEEK), 0)[0] is True


def test_a_mortgage_isnt_debt_here(player, fake_supabase):
    fake_supabase.rows('liabilities').append({'user_id': player, 'remaining_balance': 80000, 'amount': 80000,
                                              'monthly_payment': 600, 'player_home_id': 'ph1'})
    assert milestones.facts(player, {}, WEEK)['owed'] == 0


def test_investing_is_only_the_next_step_once_the_safety_net_is_there(player, balance):
    balance['amount'] = _target() / 2
    assert milestones.progress('first_investment', milestones.facts(player, {}, WEEK), 0)[1] is None
    balance['amount'] = _target()
    assert milestones.progress('first_investment', milestones.facts(player, {}, WEEK), 0)[1] >= milestones.NUDGE_FROM


# --- celebrating -------------------------------------------------------------------------------------

def test_a_lifes_first_look_doesnt_celebrate_old_news(player, balance):
    balance['amount'] = _target() * 2
    assert _plan(player)['hits'] == []
    assert 'emergency_fund' in _ms(player)['hit']


def test_hitting_a_milestone_brings_a_text_from_its_owner(player, fake_supabase, balance):
    _plan(player)                                    # first look: nothing done yet
    balance['amount'] = _target() + 10
    cast.react_to_week(player, {'week': WEEK + 1, 'totals': {}, 'cards': []})
    assert _texts(fake_supabase, 'mom')[0]['body'] in _bodies('mom', 'hit_emergency_fund')
    assert _ms(player)['hit']['emergency_fund'] == WEEK + 1
    # Once only.
    cast.react_to_week(player, {'week': WEEK + 2, 'totals': {}, 'cards': []})
    hits = [m for m in _texts(fake_supabase, 'mom') if m['body'] in _bodies('mom', 'hit_emergency_fund')]
    assert len(hits) == 1


def test_your_ex_sometimes_hears_about_a_big_one(player, fake_supabase, monkeypatch):
    monkeypatch.setattr(milestones, 'EX_NOTICES', 1.0)
    plan = {'hits': ['first_home'], 'nudge': None}
    texts = cast._milestone_hits(plan, ['mom', 'bestie', 'ex'], __import__('random').Random(1), [], {})
    assert texts[-1][:2] == (None, 'ex')
    assert texts[-1][2] in _bodies('ex', 'noticed', what=milestones.EX_WHAT['first_home'])


# --- nudging -----------------------------------------------------------------------------------------

def test_close_to_a_milestone_its_owner_nudges_with_a_reply_that_opens_the_screen(player, fake_supabase, balance):
    _plan(player)
    balance['amount'] = _target() * Decimal('0.8')
    cast.react_to_week(player, {'week': WEEK + 1, 'totals': {}, 'cards': []})
    nudge = _texts(fake_supabase, 'mom')[0]
    costs = milestones.facts(player, {}, WEEK + 1)['costs']        # that week's prices
    left = milestones._money(costs * milestones.EMERGENCY_MONTHS - balance['amount'])
    assert nudge['body'] in _bodies('mom', 'nudge_emergency_fund', left=left)
    assert nudge['replies'][0]['action'] == 'open:/bank'
    assert _ms(player)['nudges']['emergency_fund']['msg'] == str(nudge['id'])


def test_far_from_it_nobody_nudges(player, balance):
    _plan(player)
    balance['amount'] = _target() * Decimal('0.3')
    assert _plan(player, WEEK + 1)['nudge'] is None


def test_the_closest_milestone_is_the_one_nudged(player, fake_supabase, balance):
    _plan(player)
    fake_supabase.rows('player_rentals').append({'player_id': player, 'monthly_rent': 3000, 'is_active': True})
    deposit = Decimal('50000') * milestones.HOME_DEPOSIT        # 10,000
    balance['amount'] = deposit * Decimal('0.95')               # the home 95%, the emergency fund less
    assert milestones.progress('emergency_fund', milestones.facts(player, {}, WEEK), 0)[1] < 0.95
    n = _plan(player, WEEK + 1, present=('mom', 'bestie', 'roommate', 'ex'))['nudge']
    assert (n['key'], n['character'], n['link']) == ('first_home', 'roommate', '/(tabs)/rent')


def test_home_nudges_come_from_whoever_you_live_with():
    assert milestones.owner('first_home', ['mom', 'bestie', 'roommate']) == 'roommate'
    assert milestones.owner('first_home', ['partner', 'mom', 'bestie']) == 'partner'
    assert milestones.owner('first_home', ['mom', 'bestie']) == 'mom'
    assert milestones.owner('mom_freedom', ['mom', 'bestie']) == 'bestie'


def test_paying_debt_down_is_measured_against_the_most_you_owed(player, fake_supabase, balance):
    loan = {'user_id': player, 'remaining_balance': 2000, 'amount': 2000, 'monthly_payment': 100}
    fake_supabase.rows('liabilities').append(loan)
    _plan(player)
    assert _ms(player)['peak_debt'] == 2000
    loan['remaining_balance'] = 400
    loan['amount'] = 400
    n = _plan(player, WEEK + 1)['nudge']
    assert n['key'] == 'debt_free' and n['fill']['left'] == '$400'
    fake_supabase.rows('liabilities').clear()
    assert _plan(player, WEEK + 2)['hits'] == ['debt_free']


def test_one_nudge_per_milestone_every_few_weeks(player, balance):
    _plan(player)
    balance['amount'] = _target() * Decimal('0.8')
    n = _plan(player, WEEK + 1)['nudge']
    milestones.nudged(player, n['key'], WEEK + 1, 'm1')
    assert _plan(player, WEEK + 2)['nudge'] is None
    assert _plan(player, WEEK + 1 + milestones.NUDGE_GAP_WEEKS)['nudge'] is not None


def test_ignored_twice_it_goes_quiet_answered_it_keeps_coming(player, fake_supabase, balance):
    _plan(player)
    balance['amount'] = _target() * Decimal('0.8')
    gap = milestones.NUDGE_GAP_WEEKS
    msgs = fake_supabase.rows('cast_messages')
    week = WEEK + 1
    for i in range(2):
        assert _plan(player, week)['nudge'] is not None
        msgs.append({'id': f'n{i}', 'user_id': player, 'character': 'mom', 'from_player': False, 'replied_with': None})
        milestones.nudged(player, 'emergency_fund', week, f'n{i}')
        week += gap
    assert _plan(player, week)['nudge'] is None                     # ignored twice: quiet
    assert _plan(player, week + milestones.QUIET_WEEKS)['nudge'] is not None

    msgs[-1]['replied_with'] = 'a'
    assert _ms(player)['nudges']['emergency_fund']['ignored'] == 0


def test_no_nudges_while_sanity_is_low_or_for_the_control_group(player, fake_supabase, balance, monkeypatch):
    _plan(player)
    balance['amount'] = _target() * Decimal('0.8')
    fake_supabase.rows('profiles')[0]['sanity'] = milestones.LOW_SANITY - 1
    assert _plan(player, WEEK + 1)['nudge'] is None
    fake_supabase.rows('profiles')[0]['sanity'] = 70
    monkeypatch.setattr(milestones, 'variant', lambda uid: 'control')
    plan = _plan(player, WEEK + 1)
    assert plan['nudge'] is None and _ms(player)['group'] == 'control'


def test_the_control_group_is_about_one_in_ten_and_fixed():
    real = milestones.__dict__['variant']
    groups = [real(str(uuid.UUID(int=i))) for i in range(2000)]
    assert 0.06 < groups.count('control') / len(groups) < 0.14
    assert real('abc') == real('abc')


def test_moms_freedom_nudge_counts_her_coverage(player, balance):
    story.mutate(player, lambda d: mom.start(d, WEEK))
    _plan(player)
    gap = mom.numbers(WEEK)['gap']
    story.mutate(player, lambda d: d['mom'].update(allowance=float(gap * Decimal('0.85'))))
    n = _plan(player, WEEK + 1)['nudge']
    assert (n['key'], n['character'], n['fill']['left']) == ('mom_freedom', 'bestie', '15%')


# --- the lines ---------------------------------------------------------------------------------------

@pytest.mark.parametrize('key', milestones.ORDER)
def test_every_milestone_has_lines_for_everyone_who_might_text_about_it(key):
    owners = {milestones.owner(key, p) for p in (['mom', 'bestie'], ['roommate', 'mom', 'bestie'], ['partner', 'mom', 'bestie'])}
    for who in owners:
        assert len(LINES.get((who, f'nudge_{key}'), [])) >= 3, (who, key)
        if key != 'mom_freedom':                                     # Mom's own texts celebrate that one
            assert len(LINES.get((who, f'hit_{key}'), [])) >= 2, (who, key)
    assert key in milestones.LINK


# --- age windows -------------------------------------------------------------------------------------

def _week_at(age):
    return (age - 18) * 52 + 1


def test_each_milestone_has_an_age_window():
    assert set(milestones.BY_AGE) == set(milestones.ORDER)
    assert milestones.window('emergency_fund', 20) == 'open'
    assert milestones.window('emergency_fund', 21) == 'closing'
    assert milestones.window('emergency_fund', 22) == 'closing'
    assert milestones.window('emergency_fund', 23) == 'passed'
    assert milestones.window('emergency_fund', None) == 'open'


def _halfway(uid, balance, age):
    week = _week_at(age)
    costs = milestones.facts(uid, {}, week)['costs']
    balance['amount'] = costs * milestones.EMERGENCY_MONTHS * Decimal('0.4')
    return week


def test_halfway_there_with_time_to_spare_nobody_says_anything(player, balance):
    _plan(player)
    week = _halfway(player, balance, 19)
    assert _plan(player, week)['nudge'] is None


def test_as_the_window_closes_a_warm_nudge_comes_sooner(player, fake_supabase, balance):
    _plan(player)
    week = _halfway(player, balance, 22)
    n = _plan(player, week)['nudge']
    assert (n['key'], n['warm']) == ('emergency_fund', True)

    story.mutate(player, lambda d: d['milestones']['nudges'].pop('emergency_fund', None))
    cast.react_to_week(player, {'week': week, 'totals': {}, 'cards': []})
    text = _texts(fake_supabase, 'mom')[0]
    costs = milestones.facts(player, {}, week)['costs']
    left = milestones._money(costs * milestones.EMERGENCY_MONTHS - balance['amount'])
    assert text['body'] in _bodies('mom', 'nudge_emergency_fund_warm', left=left)
    assert text['replies'][0]['action'] == 'open:/bank'


def test_once_the_age_has_passed_the_age_nudges_stop(player, balance):
    _plan(player)
    week = _halfway(player, balance, 24)
    assert _plan(player, week)['nudge'] is None


def test_nearly_there_still_gets_the_usual_nudge_at_any_age(player, balance):
    _plan(player)
    week = _week_at(24)
    balance['amount'] = milestones.facts(player, {}, week)['costs'] * milestones.EMERGENCY_MONTHS * Decimal('0.8')
    n = _plan(player, week)['nudge']
    assert (n['key'], n['warm']) == ('emergency_fund', False)


@pytest.mark.parametrize('key', milestones.ORDER)
def test_every_milestone_has_warm_lines_for_everyone_who_might_text(key):
    for present in (['mom', 'bestie'], ['roommate', 'mom', 'bestie'], ['partner', 'mom', 'bestie']):
        who = milestones.owner(key, present)
        lines = LINES.get((who, f'nudge_{key}_warm'), [])
        assert len(lines) >= 3, (who, key)


def test_a_celebration_crowded_out_by_moms_news_comes_the_next_week(player, fake_supabase, balance):
    _plan(player)
    # Mom has stage news this week (she texts it first), and the emergency fund is hit the same week.
    story.mutate(player, lambda d: mom.start(d, WEEK))
    story.mutate(player, lambda d: d['mom'].update(stage='no_nights', best='no_nights'))
    balance['amount'] = _target() * 2
    cast.react_to_week(player, {'week': WEEK + 1, 'totals': {}, 'cards': []})
    assert not any(m['body'] in _bodies('mom', 'hit_emergency_fund') for m in _texts(fake_supabase, 'mom'))
    assert 'emergency_fund' in _ms(player)['held']

    cast.react_to_week(player, {'week': WEEK + 2, 'totals': {}, 'cards': []})
    assert any(m['body'] in _bodies('mom', 'hit_emergency_fund') for m in _texts(fake_supabase, 'mom'))
    assert not _ms(player).get('held')


def test_a_held_celebration_is_dropped_once_its_old_news(player):
    story.mutate(player, lambda d: d.update(milestones={'hit': {'first_home': WEEK}, 'nudges': {}, 'peak_debt': 0,
                                                         'held': {'first_home': WEEK}}))
    assert _plan(player, WEEK + milestones.HOLD_HIT_WEEKS)['hits'] == ['first_home']
    story.mutate(player, lambda d: d['milestones'].update(held={'first_home': WEEK}))
    assert _plan(player, WEEK + milestones.HOLD_HIT_WEEKS + 1)['hits'] == []
