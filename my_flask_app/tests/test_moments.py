"""Well-timed life events (app/game/moments.py): noticing what changed, and one event about it soon after."""
import json
import random
from collections import Counter

import pytest

from app.game import moments, story, week_service
from app.game.story_text import JUST, condition_ok

from tests.test_event_batches import _events

WORK = {'title': 'Bank Teller', 'company': 'FHB', 'field': 'finance', 'level': 'entry', 'months': 3}


def _ctx(**kw):
    return {'week': 10, 'balance': 800, 'credit_score': 650, 'work': None, 'job': False, 'story': story.blank(), **kw}


@pytest.fixture
def life(fake_supabase, user_id):
    """notice(week, **situation): deal-time noticing, returning the saved moments."""
    def notice(week, **kw):
        ctx = _ctx(week=week, **kw)
        ctx['story'] = {**story.load(user_id)[0], **({'partner': kw['partner']} if 'partner' in kw else {})}
        moments.notice(user_id, ctx, week)
        return story.load(user_id)[0].get('moments') or {}
    return notice


def test_every_just_condition_is_a_moment():
    assert set(JUST) == set(moments.MOMENTS) | set(moments.HOW)
    assert all(condition_ok(f'just:{n}') for n in JUST) and not condition_ok('just:nonsense')
    assert moments.BIG <= set(moments.MOMENTS) and set(moments.UNDOES) <= set(moments.MOMENTS)


def test_the_first_look_has_nothing_to_compare_with(life):
    assert life(5, work=WORK, job_id='j1', rental_id='r1') == {}


@pytest.mark.parametrize('before, after, name', [
    ({'work': WORK, 'job_id': 'j1'}, {}, 'job_lost'),
    ({}, {'work': WORK, 'job_id': 'j1'}, 'new_job'),
    ({'work': WORK, 'job_id': 'j1'}, {'work': {**WORK, 'level': 'junior'}, 'job_id': 'j1'}, 'promoted'),
    ({}, {'rental_id': 'r1'}, 'moved'), ({'rental_id': 'r1'}, {}, 'moved_back'), ({}, {'home_id': 'h1'}, 'bought_home'),
    ({'debts': 2}, {'debts': 1}, 'loan_cleared'), ({'debts': 1}, {'debts': 0}, 'debt_free'), ({}, {'debts': 1}, 'new_debt'),
    ({}, {'crypto': True}, 'first_invest'), ({'home_id': 'h', 'mortgage': True}, {'home_id': 'h'}, 'mortgage_free'),
    ({}, {'startup': {'id': 's', 'stage': 'build'}}, 'founded'), ({'startup': {'id': 's', 'stage': 'build'}}, {}, 'startup_ended'),
    ({'startup': {'id': 's', 'stage': 'build'}}, {'startup': {'id': 's', 'stage': 'build', 'crunch': True}}, 'crunch'),
    ({'startup': {'id': 's', 'stage': 'build'}}, {'startup': {'id': 's', 'stage': 'fit'}}, 'startup_stage'),
    ({'balance': 800}, {'balance': 20}, 'went_broke'), ({'balance': 800}, {'balance': 1200}, 'cash_milestone'),
    ({'credit_score': 700}, {'credit_score': 660}, 'credit_down'), ({'credit_score': 700}, {'credit_score': 730}, 'credit_up'),
    ({'partner': None}, {'partner': {'stage': 'dating'}}, 'new_love'), ({'partner': {'stage': 'dating'}}, {'partner': None}, 'breakup'),
    ({'partner': {'stage': 'engaged'}}, {'partner': {'stage': 'married'}}, 'married'),
])
def test_what_changed_becomes_a_moment(life, before, after, name):
    life(10, **before)
    assert list(life(11, **after)) == [name]
    assert list(life(12, **after)) == [name]   # noticed once, not again


def test_small_changes_are_not_moments(life):
    life(10, balance=800, credit_score=700)
    assert life(11, balance=350, credit_score=690) == {}


def test_a_new_job_ends_the_job_hunt(life):
    life(10, work=WORK, job_id='j1')
    assert list(life(11)) == ['job_lost']
    assert list(life(12, work=WORK, job_id='j2')) == ['new_job']


def test_the_game_knows_how_the_job_was_lost(life, user_id):
    life(10, work=WORK, job_id='j1')
    story.mutate(user_id, lambda d: d.update(left_job={'how': 'laid_off', 'week': 10}))
    assert life(11)['job_lost']['how'] == 'laid_off'
    d = story.load(user_id)[0]
    assert moments.just(d, 'laid_off', 11) and moments.just(d, 'job_lost', 11) and not moments.just(d, 'fired', 11)
    assert not moments.just(d, 'laid_off', 11 + moments.JUST_WEEKS + 1)


def test_the_story_row_stays_small(life, fake_supabase, user_id):
    """One row per player, overwritten: a long, busy life must not make it grow."""
    rng, sizes = random.Random(1), []
    for week in range(1, 400):
        life(week, work=rng.choice([None, WORK]), job_id=f'job-{week}', rental_id=rng.choice([None, f'rental-{week}']),
             home_id=rng.choice([None, f'home-{week}']), debts=rng.randint(0, 4), balance=rng.choice([10, 900, 60000]),
             credit_score=rng.randint(400, 800), crypto=rng.random() < .5, vehicle=rng.random() < .5,
             partner=rng.choice([None, {'stage': 'dating'}, {'stage': 'married'}]),
             startup=rng.choice([None, {'id': f'startup-{week}', 'stage': 'build'}]))
        sizes.append(len(json.dumps(story.load(user_id)[0])))
    assert len(fake_supabase.rows('player_story')) == 1
    assert max(sizes) < 5000


def test_a_quiet_week_writes_nothing(life, user_id):
    life(10, work=WORK, job_id='j1')
    version = story.load(user_id)[1]
    life(11, work=WORK, job_id='j1')
    assert story.load(user_id)[1] == version


# --- dealing -----------------------------------------------------------------------------------------------

def _catalog(monkeypatch, timed=6, general=40):
    ev = lambda i, **kw: {'id': i, 'title': i, 'description': 'x', 'event_type': 'neutral', 'icon_name': 'Zap', 'is_active': True, **kw}
    events = [ev(f'laid{i}', conditions=['just:laid_off']) for i in range(timed)] + [ev(f'any{i}') for i in range(general)]
    choice = lambda e, n: {'id': f'{e}-{n}', 'life_event_id': e, 'choice_label': str(n), 'outcome_description': 'y', 'cost': 0,
                           'benefit': 0, 'choice_order': n, 'impact_sanity': 0, 'impact_income': 0, 'effects': None}
    monkeypatch.setattr(week_service, '_event_catalog', lambda: (events, {e['id']: [choice(e['id'], 1), choice(e['id'], 2)] for e in events}))


def _deal(uid, week, want=1):
    data = story.load(uid)[0]
    ctx = _ctx(week=week, story=data, rel={})
    return [c['life_event_id'] for c in week_service._life_event_cards(uid, random.Random(f'{uid}:{week}'), ctx, want)]


def test_a_layoff_event_comes_within_three_weeks_and_at_most_two_in_all(life, user_id, monkeypatch):
    _catalog(monkeypatch)
    life(10, work=WORK, job_id='j1')
    story.mutate(user_id, lambda d: d.update(left_job={'how': 'laid_off', 'week': 10}))
    life(11)
    dealt = {week: [e for e in _deal(user_id, week, want=2) if e.startswith('laid')] for week in range(11, 24)}
    assert all(len(v) <= 1 for v in dealt.values())
    weeks = [w for w, v in dealt.items() if v]
    assert len(weeks) == 2 and weeks[0] <= 13 and moments.NEXT_AFTER[0] <= weeks[1] - weeks[0] <= moments.NEXT_AFTER[1]


def test_dealing_the_same_week_twice_gives_the_same_cards(life, user_id, monkeypatch):
    _catalog(monkeypatch)
    moments.mark(user_id, 'job_lost', 11)
    story.mutate(user_id, lambda d: d['moments']['job_lost'].update(how='laid_off', due=11))
    first = _deal(user_id, 11)
    assert first[0].startswith('laid') and _deal(user_id, 11) == first


def test_moment_events_never_come_at_random(user_id, fake_supabase, monkeypatch):
    _catalog(monkeypatch, timed=40, general=3)
    moments.mark(user_id, 'job_lost', 11)
    story.mutate(user_id, lambda d: d['moments']['job_lost'].update(how='laid_off', due=11, left=0))
    assert all(e.startswith('any') for w in range(12, 20) for e in _deal(user_id, w, want=2))


def test_half_the_picks_are_about_your_life():
    events = [{'id': f'g{i}', 'conditions': []} for i in range(900)] + [{'id': f'w{i}', 'conditions': ['job']} for i in range(190)] \
        + [{'id': f'm{i}', 'conditions': ['mortgage']} for i in range(6)]
    first = Counter(moments.interleave(events, random.Random(i))[0]['id'][0] for i in range(1000))
    assert 420 < first['g'] < 580 and 180 < first['m'] < 320
    out = moments.interleave(events, random.Random(1))
    assert sorted(e['id'] for e in out) == sorted(e['id'] for e in events)


def test_a_big_market_week_is_a_moment(fake_supabase, user_id):
    week_service._notice_market(user_id, 10, {'moves': [{'value': 1000}], 'portfolio_change': -30})
    assert not story.load(user_id)[0].get('moments')
    week_service._notice_market(user_id, 10, {'moves': [{'value': 880}], 'portfolio_change': -120})
    assert list(story.load(user_id)[0]['moments']) == ['market_down']


# --- conditions and the 400 events ---------------------------------------------------------------------------

def test_new_conditions():
    ctx = {'startup': {'id': 's', 'stage': 'grow'}, 'crypto': True, 'debts': 3, 'jobless_weeks': 6}
    fits = lambda *c, x=ctx: story.fits(list(c), x, {}, 10)
    assert fits('startup', 'startup:grow', 'crypto', 'debts:3', 'jobless:6') and not fits('startup:build') and not fits('jobless:7')
    assert not fits('startup', x={}) and fits('!startup', x={}) and not fits('jobless:0', x={}) and not fits('crypto', x={})


def test_400_well_timed_events_cover_every_moment():
    events = _events('24_good_timing.txt') + _events('25_good_timing_more.txt')
    assert len(events) == 400
    count = Counter(c for e in events for c in e['conditions'])
    assert not [n for n in JUST if count[f'just:{n}'] < 2]
    assert all(e['conditions'] for e in events)
    # Asking for cash both ways would leave a broke player stuck.
    assert not [e['title'] for e in events if 'just:went_broke' in e['conditions'] and all(c['cost'] > 0 for c in e['choices'])]
