"""Retire Mom (app/game/mom.py): her numbers, the fund, the allowance, her stages, and the events."""
import os
import random
import re
import uuid
from decimal import Decimal

import pytest

from app.game import cast, cast_lines, legacy, mom, story, story_text
from tests.conftest import make_token

START_AGE = 18
WEEK_AT_20 = 2 * 52 + 1


class _Receipt:
    """Stands in for the month's receipt (jobs/monthly_loan_deductions._MonthSummary)."""
    def __init__(self):
        self.lines = []

    def debit(self, amount, label, detail=None, note=None):
        self.lines.append(('paid', label, Decimal(str(amount))))

    def missed(self, amount, label, detail, note=None):
        self.lines.append(('missed', label, Decimal(str(amount))))


@pytest.fixture
def player(app, fake_supabase, balance):
    uid = str(uuid.uuid4())
    fake_supabase.tables.update({
        'player_story': [],
        'player_game_clock': [{'user_id': uid, 'week': WEEK_AT_20}],
        'player_lives': [{'id': str(uuid.uuid4()), 'user_id': uid, 'is_current': True, 'start_age': START_AGE, 'life_number': 1}],
        'profiles': [{'user_id': uid, 'monthly_income': 3000}],
        'liabilities': [],
        'player_relationships': [],
    })
    balance['amount'] = Decimal('20000')
    return uid


def _start(uid, week=WEEK_AT_20):
    story.mutate(uid, lambda d: mom.start(d, week))


def _mom(uid):
    return story.load(uid)[0]['mom']


def _followups(uid):
    return [f['title'] for f in story.load(uid)[0]['followups']]


def _week(fake, uid, week):
    fake.tables['player_game_clock'][0]['week'] = week


# --- her numbers ------------------------------------------------------------------------------------

def test_her_costs_rise_with_prices_like_everything_else():
    now, later = mom.numbers(0), mom.numbers(52 * 10)
    assert now['gap'] == mom.NEED - mom.PENSION
    assert abs(later['gap'] - now['gap'] * Decimal(str(1.05 ** 10))) <= Decimal('0.01')


def test_the_fund_pays_four_percent_a_year():
    assert mom.fund_pays(130_000) == (Decimal('130000') * Decimal('0.04') / 13).quantize(Decimal('0.01'))


@pytest.mark.parametrize('cov, stage', [(0, 'working'), (0.24, 'working'), (0.25, 'no_nights'), (0.59, 'no_nights'),
                                        (0.6, 'part_time'), (0.99, 'part_time'), (1.0, 'retired'), (3, 'retired')])
def test_stages_follow_coverage(cov, stage):
    assert mom.stage_for(cov) == stage


def test_about_1000_a_month_retires_her_in_8_to_12_game_years():
    """The tuning behind the numbers: an allowance and fund top-ups, both rising with prices."""
    allowance, fund, week = 400.0, 0.0, WEEK_AT_20
    for month in range(13 * 30):
        if month and month % 13 == 0:
            allowance *= 1.05
        fund = (fund + 600 * 1.05 ** (month / 13)) * (1 + mom.GROWTH) ** (1 / 13)
        if mom.coverage({'allowance': allowance, 'fund': fund}, mom.numbers(week)['gap']) >= 1:
            break
        week += 4
    assert 8 <= month / 13 <= 12


# --- reading ----------------------------------------------------------------------------------------

def test_before_the_dream_starts_you_see_moms_age_and_job(player):
    v = mom.view(player)
    assert v['started'] is False and v['mom_age'] == 20 + mom.AGE_GAP and v['job'] == mom.JOB


def test_the_view_once_started(player):
    _start(player)
    v = mom.view(player)
    assert v['started'] and v['stage'] == 'working' and v['coverage'] == 0
    assert v['next']['key'] == 'no_nights'
    assert v['fund_needed'] == pytest.approx(v['gap'] * 13 / 0.04, rel=1e-3)


# --- the fund and the allowance --------------------------------------------------------------------

def test_money_for_her_fund_leaves_your_balance(player, balance):
    _start(player)
    mom.add_to_fund(player, 2500)
    assert balance['amount'] == Decimal('17500')
    assert _mom(player)['fund'] == 2500


def test_you_cant_put_in_more_than_you_have(player, balance):
    _start(player)
    with pytest.raises(mom.MomError) as e:
        mom.add_to_fund(player, 50_000)
    assert e.value.code == 'INSUFFICIENT_FUNDS' and balance['amount'] == Decimal('20000')


def test_nothing_before_the_dream_starts(player):
    with pytest.raises(mom.MomError) as e:
        mom.add_to_fund(player, 100)
    assert e.value.code == 'NOT_STARTED'


def test_an_allowance_moves_her_up_at_once_and_the_milestone_event_follows(player):
    _start(player)
    gap = mom.numbers(WEEK_AT_20)['gap']
    mom.set_allowance(player, gap * Decimal('0.3'))
    assert _mom(player)['stage'] == 'no_nights'
    assert mom.MILESTONE_EVENT['no_nights'] in _followups(player)
    assert mom.view(player)['celebrate'] == 'no_nights'
    mom.seen(player)
    assert mom.view(player)['celebrate'] is None


def test_retiring_her_records_your_age(player):
    _start(player)
    mom.set_allowance(player, mom.numbers(WEEK_AT_20)['gap'])
    m = _mom(player)
    assert m['stage'] == 'retired' and m['retired_at'] == 20
    assert mom.summary_fields(player) == {'mom_stage': 'retired', 'mom_retired': True, 'mom_retired_at': 20}


def test_the_allowance_has_a_ceiling(player):
    _start(player)
    with pytest.raises(mom.MomError):
        mom.set_allowance(player, mom.numbers(WEEK_AT_20)['gap'] * 3)


def test_helping_her_with_no_safety_net_brings_moms_warning(player, balance):
    _start(player)
    mom.add_to_fund(player, Decimal('19900'))   # leaves $100, less than a month's pay
    assert mom.CAREFUL_EVENT in _followups(player)
    mom.add_to_fund(player, 50)                  # not again for a while
    assert _followups(player).count(mom.CAREFUL_EVENT) == 1


def test_expensive_debt_brings_the_warning_too(player, fake_supabase):
    fake_supabase.tables['liabilities'] = [{'user_id': player, 'interest_rate': 24, 'remaining_balance': 900}]
    _start(player)
    mom.add_to_fund(player, 100)
    assert mom.CAREFUL_EVENT in _followups(player)


def test_a_safe_contribution_brings_no_warning(player):
    _start(player)
    mom.add_to_fund(player, 1000)
    assert mom.CAREFUL_EVENT not in _followups(player)


# --- the month --------------------------------------------------------------------------------------

def test_the_month_pays_the_allowance_and_grows_the_fund(player, balance):
    _start(player)
    mom.add_to_fund(player, 10_000)
    mom.set_allowance(player, 100)
    receipt = _Receipt()
    mom.month(player, WEEK_AT_20 + 3, receipt, rng=random.Random(1))
    assert ('paid', 'Allowance for Mom', Decimal('100')) in receipt.lines
    assert _mom(player)['fund'] == pytest.approx(10_000 * 1.08 ** (1 / 13), abs=0.01)   # not retired: no drawing


def test_each_month_runs_once(player, balance):
    _start(player)
    mom.set_allowance(player, 100)
    mom.month(player, WEEK_AT_20 + 3, _Receipt(), rng=random.Random(1))
    before = balance['amount']
    assert mom.month(player, WEEK_AT_20 + 3, _Receipt(), rng=random.Random(1)) is None
    assert balance['amount'] == before


def test_once_retired_she_lives_on_the_fund(player, balance):
    balance['amount'] = Decimal('500000')
    _start(player)
    gap = mom.numbers(WEEK_AT_20)['gap']
    mom.add_to_fund(player, (gap * 13 / Decimal('0.04')).quantize(Decimal('0.01')) - 1000 + 1500)
    assert _mom(player)['stage'] == 'retired'
    before = _mom(player)['fund']
    mom.month(player, WEEK_AT_20 + 3, _Receipt(), rng=random.Random(1))
    grown = before * 1.08 ** (1 / 13)
    assert _mom(player)['fund'] < grown   # she drew on it


def test_a_missed_allowance_hurts_and_two_low_months_slide_her_back(player, balance, fake_supabase):
    _start(player)
    gap = mom.numbers(WEEK_AT_20)['gap']
    mom.set_allowance(player, (gap * Decimal('0.65')).quantize(Decimal('0.01')))
    assert _mom(player)['stage'] == 'part_time'
    balance['amount'] = Decimal('0')
    mom.month(player, WEEK_AT_20 + 3, _Receipt(), rng=random.Random(1))
    assert _mom(player)['stage'] == 'part_time' and _mom(player)['missed'] == 1
    assert any(r['character'] == 'mom' and r['score'] < 50 for r in fake_supabase.tables['player_relationships'])
    mom.month(player, WEEK_AT_20 + 7, _Receipt(), rng=random.Random(1))
    assert _mom(player)['stage'] == 'no_nights'
    assert mom.SLIDE_EVENT in _followups(player)


def test_cover_is_charged_monthly_and_lapses_if_you_cant_pay(player, balance):
    _start(player)
    mom.set_cover(player, True)
    receipt = _Receipt()
    mom.month(player, WEEK_AT_20 + 3, receipt, rng=random.Random(1))
    assert any(kind == 'paid' and label == "Mom's health cover" for kind, label, _ in receipt.lines)
    balance['amount'] = Decimal('0')
    mom.month(player, WEEK_AT_20 + 7, _Receipt(), rng=random.Random(1))
    assert mom.view(player)['cover'] is False


def test_her_health_scare_comes_about_once_a_year(player):
    _start(player)

    class Always(random.Random):
        def random(self):
            return 0.0
    mom.month(player, WEEK_AT_20 + 3, _Receipt(), rng=Always())
    assert mom.HOSPITAL_EVENT in _followups(player)


# --- the story: conditions, effects, events --------------------------------------------------------

def test_events_can_start_the_dream_and_touch_her_fund():
    assert story_text.compile_effects('mom_dream; mom_fund -200') == [{'act': 'mom_dream'}, {'act': 'mom_fund', 'n': -200}]
    for token in ('mom_goal', '!mom_goal', 'mom_stage:part_time+', 'mom_stage:working'):
        assert story_text.condition_ok(token)


def test_conditions_read_her_stage():
    d = story.blank()
    assert not story.ok('mom_goal', {}, d, 10) and story.ok('!mom_goal', {}, d, 10)
    mom.start(d, 10)
    d['mom']['stage'] = 'part_time'
    assert story.ok('mom_goal', {}, d, 10)
    assert story.ok('mom_stage:no_nights+', {}, d, 10) and story.ok('mom_stage:part_time', {}, d, 10)
    assert not story.ok('mom_stage:retired+', {}, d, 10)


def test_the_fund_effect_never_goes_below_zero():
    d = story.blank()
    mom.start(d, 10)
    d['mom']['fund'] = 1000.0
    story._story_step(d, {'act': 'mom_fund', 'n': -3000}, 10, random.Random(), [])
    assert d['mom']['fund'] == 0


def test_every_event_mom_schedules_is_written():
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '15_retire_mom.txt')
    titles = set(re.findall(r'^# ([^|]+?) \|', open(path, encoding='utf-8').read(), re.M))
    wanted = set(mom.MILESTONE_EVENT.values()) | {mom.SLIDE_EVENT, mom.HOSPITAL_EVENT, mom.CAREFUL_EVENT}
    assert wanted <= titles


def test_retiring_mom_is_an_achievement():
    keys = legacy.earned([{'life_number': 1, 'weeks_lived': 600, 'mom_retired': True}])
    assert 'retired_mom' in keys


# --- routes -----------------------------------------------------------------------------------------

def test_the_routes(client, player):
    headers = {'Authorization': f'Bearer {make_token(player)}'}
    assert client.get('/api/mom/', headers=headers).get_json()['data']['started'] is False
    res = client.post('/api/mom/fund/', headers=headers, json={'amount': 100})
    assert res.status_code == 409 and res.get_json()['error'] == 'NOT_STARTED'
    _start(player)
    assert client.post('/api/mom/fund/', headers=headers, json={'amount': 100}).status_code == 200
    assert client.put('/api/mom/allowance/', headers=headers, json={'amount': 50}).get_json()['data']['allowance'] == 50
    assert client.put('/api/mom/cover/', headers=headers, json={'on': True}).get_json()['data']['cover'] is True


# --- her texts (app/game/cast.py, cast_lines.py) ----------------------------------------------------

def _texts(fake):
    return [m['body'] for m in fake.rows('cast_messages') if m['character'] == 'mom']


def _bodies(situation):
    return [body for body, _ in cast_lines.LINES[('mom', situation)]]


@pytest.mark.parametrize('situation', ['stage_working', 'stage_no_nights', 'stage_part_time', 'stage_retired',
                                       'reached_no_nights', 'reached_part_time', 'reached_retired', 'slipped',
                                       'allowance', 'missed_allowance'])
def test_mom_has_texts_for_every_stage_and_moment(situation):
    assert len(cast_lines.LINES[('mom', situation)]) >= 2


def test_mom_texts_the_week_she_moves_up_and_only_once(player, fake_supabase):
    _start(player)
    mom.set_allowance(player, mom.numbers(WEEK_AT_20)['gap'] * Decimal('0.3'))   # off nights
    cast.react_to_week(player, {'week': WEEK_AT_20, 'totals': {}, 'cards': []})
    first = _texts(fake_supabase)
    assert first and first[0] in _bodies('reached_no_nights')
    assert _mom(player)['texted'] == 'no_nights'

    cast.react_to_week(player, {'week': WEEK_AT_20 + 1, 'totals': {}, 'cards': []})
    assert not any(b in _bodies('reached_no_nights') for b in _texts(fake_supabase)[len(first):])


def test_mom_texts_when_she_slips_back(player, fake_supabase):
    _start(player)
    story.mutate(player, lambda d: d['mom'].update(stage='working', best='part_time', texted='part_time'))
    cast.react_to_week(player, {'week': WEEK_AT_20, 'totals': {}, 'cards': []})
    assert _texts(fake_supabase)[0] in _bodies('slipped')


def test_her_everyday_texts_follow_her_stage(player):
    _start(player)
    story.mutate(player, lambda d: d['mom'].update(stage='part_time', texted='part_time'))
    d = story.load(player)[0]
    said = set()
    for seed in range(200):
        for character, body, _ in cast._week_texts({'week': 1, 'totals': {}, 'cards': []}, {'mom': 60}, ['mom'],
                                                    random.Random(seed), d=d):
            said.add(body)
    assert said & set(_bodies('stage_part_time'))
    assert not said & set(_bodies('stage_working') + _bodies('stage_retired'))


def test_she_thanks_you_for_the_allowance_and_asks_if_youre_ok_when_it_misses(player):
    _start(player)
    d = story.load(player)[0]
    paid = {'week': 1, 'is_payday_week': True, 'totals': {}, 'cards': [],
            'month_summary': {'lines': [{'label': cast.MOM_ALLOWANCE, 'missed': False}]}}
    missed = {'week': 1, 'totals': {}, 'cards': [],
              'month_summary': {'lines': [{'label': cast.MOM_ALLOWANCE_MISSED, 'missed': True}]}}
    thanks = {b for s in range(100) for c, b, _ in cast._week_texts(paid, {'mom': 60}, ['mom'], random.Random(s), d=d)}
    assert thanks & set(_bodies('allowance'))
    worried = cast._week_texts(missed, {'mom': 60}, ['mom'], random.Random(1), d=d)
    assert worried[0][1] in _bodies('missed_allowance')


def test_the_receipt_labels_match_what_mom_writes():
    src = open(mom.__file__).read()
    assert f"'{cast.MOM_ALLOWANCE}'" in src and f"'{cast.MOM_ALLOWANCE_MISSED}'" in src



# --- audit fixes ------------------------------------------------------------------------------------

@pytest.mark.parametrize('bad', ['NaN', 'Infinity', '-Infinity', 'abc', None, '', True])
def test_nonsense_amounts_are_refused_not_a_crash(player, bad):
    _start(player)
    for call in (mom.add_to_fund, mom.set_allowance):
        with pytest.raises(mom.MomError) as e:
            call(player, bad)
        assert e.value.code == 'VALIDATION_ERROR'


def test_if_her_fund_cant_be_saved_your_money_comes_back(player, balance, monkeypatch):
    _start(player)
    before = balance['amount']
    real = story.mutate
    monkeypatch.setattr(story, 'mutate', lambda uid, fn, attempts=6: (_ for _ in ()).throw(RuntimeError('busy')))
    with pytest.raises(mom.MomError) as e:
        mom.add_to_fund(player, 500)
    assert e.value.code == 'OPERATION_FAILED'
    monkeypatch.setattr(story, 'mutate', real)
    assert balance['amount'] == before


@pytest.mark.parametrize('covered', [True, False])
def test_the_hospital_bill_depends_on_cover_she_had_when_it_happened(player, covered):
    _start(player)
    if covered:
        mom.set_cover(player, True)
    rng = random.Random()
    rng.random = lambda: 0.0          # the hospital visit happens this month
    mom.month(player, WEEK_AT_20, _Receipt(), rng)
    d = story.load(player)[0]
    assert mom.HOSPITAL_EVENT in _followups(player)
    assert story.flag_on(d, mom.HOSPITAL_COVERED, WEEK_AT_20) is covered
    # Buying cover after it happened doesn't change the bill.
    mom.set_cover(player, True)
    assert story.flag_on(story.load(player)[0], mom.HOSPITAL_COVERED, WEEK_AT_20) is covered


def test_the_hospital_event_reads_the_cover_she_had_then():
    text = open(os.path.join(os.path.dirname(__file__), '..', '..', 'scripts', 'events', 'story', '15_retire_mom.txt')).read()
    assert 'flag:mom_cover' not in text and text.count(f'flag:{mom.HOSPITAL_COVERED}') == 2
