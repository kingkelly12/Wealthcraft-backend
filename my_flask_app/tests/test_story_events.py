"""Every written consequence event (scripts/events/story, scripts/events/upgrades) parses, and every choice runs."""
import importlib.util
import os
import random
from decimal import Decimal

import pytest

from app.game import story, week_service

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
_spec = importlib.util.spec_from_file_location('build_story_events', os.path.join(ROOT, 'scripts', 'events', 'build_story_events.py'))
builder = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(builder)

EVENTS, ERRORS = builder.parse_new()
UPGRADES, UP_ERRORS = builder.parse_upgrades()


def test_the_event_files_are_valid():
    assert ERRORS + UP_ERRORS + builder.check(EVENTS, UPGRADES) == []


def _full_life(uid, gender, into):
    """A life with everything a token can refer to: partner, ex, a child, a pregnancy."""
    d = story.blank()
    partner_gender = 'guy' if into == 'guys' else 'girl'
    d.update(identity={'gender': gender, 'into': into},
             partner={'name': 'Amani', 'gender': partner_gender, 'avatar': {}, 'stage': 'married', 'score': 60,
                      'since': 1, 'cohabiting': True},
             exes=[{'name': 'Riley', 'gender': partner_gender, 'was': 'dating'}],
             kids=[{'name': 'Neema', 'gender': 'girl', 'born': 1, 'lives_with': 'you', 'other_parent': 'Amani'}],
             pregnancy={'due': 400, 'who': 'partner', 'other_parent': 'Amani'})
    story._save(uid, d, None)
    return d


CHOICES = [(e['title'], i, c) for e in EVENTS for i, c in enumerate(e['choices'])] + \
          [(u['title'], i, c) for u in UPGRADES for i, c in enumerate(u['choices'])]


@pytest.mark.parametrize('title,i,choice', CHOICES, ids=[f'{t}#{i}' for t, i, _ in CHOICES])
def test_every_choice_runs(title, i, choice, fake_supabase, user_id, balance):
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 't', 'sanity': 60, 'monthly_income': 2000,
                                           'base_monthly_income': 2000, 'credit_score': 650})
    fake_supabase.rows('jobs').append({'id': 'j1', 'user_id': user_id, 'title': 'Analyst', 'is_current': True, 'salary': 24000, 'kind': 'job'})
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': user_id, 'is_active': True, 'monthly_rent': 600})
    balance['amount'] = Decimal('5000')
    for gender, into in (('girl', 'guys'), ('guy', 'girls')):
        d = _full_life(user_id, gender, into)
        texts = [title, choice['label'], choice.get('outcome') or '']
        for t in texts:
            assert '{' not in story.fill(t, d), t
        ctx = week_service._player_context(user_id, 200)
        for seed in range(3):   # different chance branches
            out = story.apply_choice(user_id, choice['effects'], 200, ctx, rng=random.Random(seed))
            assert '{' not in out['say'] and all('{' not in c['text'] for c in out['chips'])


# The only events that can reach a married couple who are separated: part of it, the result of an earlier choice, or
# just as true apart. Anything else about a partner needs "!flag:separated".
WHILE_SEPARATED = {
    'The Separation', 'Marriage Counselling', 'The Divorce Papers', 'The Custody Question', 'The Couples Therapy Offer',
    'We Need to Talk', '{His} Affair', 'The Guilt', 'The Message on Your Screen', 'The Smoothie Becomes Dinner',
    'The Test Is Positive', 'Two Lines', 'Asking Permission to Spend', 'The Joint Emergency Fund', "Jordan's Honest Opinion",
    'The Sorry You Owe', 'In-Law Boundaries', 'The Baby Name Fight', 'Their Family Needs Money',
    'Holding Your Bank Card', 'Next of Kin', 'Temptation on the Work Trip', 'The Wandering Eye', 'The Gym Partner',
    'The Call From the Agency', 'The Long-Distance Months',
    'The Statement on the Counter', 'The Song at the Wedding',
}


def test_events_about_a_couple_wait_while_they_are_separated():
    apart = ('cohabiting', 'single', '!partner', 'stage:single', 'stage:dating', 'stage:committed', 'stage:engaged',
             'just:new_love', 'just:committed', 'just:engaged', 'just:moved_in')   # never true of a separated couple
    for e in EVENTS + UPGRADES:
        conds = e['conditions']
        if not any(c.startswith(('partner', 'stage:')) for c in conds) or set(conds) & set(apart):
            continue
        assert ('!flag:separated' in conds) != (e['title'] in WHILE_SEPARATED), e['title']
