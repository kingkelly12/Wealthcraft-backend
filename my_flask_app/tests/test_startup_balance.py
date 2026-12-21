"""
The startup path's balance (docs/STARTUP_SPEC.md section 20): simulated founders play the real engine. The seeds are
fixed, so the results are too; the bands leave room for small tuning. More founders: STARTUP_BALANCE_N=400.
"""
import os

import pytest

from tests import startup_policies as P

N = int(os.environ.get('STARTUP_BALANCE_N', '60'))


@pytest.fixture(scope='module')
def results():
    return P.play(N, seed='balance')[0]


def big(r):
    return r['100M-1B'] + r['1B+']


@pytest.fixture(scope='module')
def proven():
    return P.play(N, seed='balance', proven=True)[0]


def test_a_proven_idea_helps_good_founders_but_careless_ones_still_fail(results, proven):
    """The lesson of section 26: a famous idea is easier to want, and still fails when run badly."""
    g, pg, pr = results[('ALL', 'good')], proven[('ALL', 'good')], proven[('ALL', 'random')]
    assert pg['shut down'] < g['shut down']
    assert pr['shut down'] >= .65
    assert pg['unicorn'] <= .05


def test_good_play_hits_the_targets(results):
    g = results[('ALL', 'good')]
    assert .50 <= g['shut down'] <= .68
    assert .08 <= g['10M-100M'] <= .20
    assert .06 <= big(g) <= .16
    assert g['still running'] <= .16
    assert g['unicorn'] <= .05


def test_decisions_matter_good_beats_average_beats_random(results):
    g, a, r = (results[('ALL', p)] for p in ('good', 'average', 'random'))
    assert big(g) >= 1.8 * big(a)
    assert big(a) + a['10M-100M'] > big(r) + r['10M-100M']
    assert r['shut down'] > g['shut down'] + .1


def test_logistics_stays_the_hard_sector(results):
    lg = results[('logistics', 'good')]
    others = [results[(s, 'good')] for s in ('software', 'consumer', 'fintech', 'hardware')]
    assert big(lg) < min(big(o) for o in others)


def test_hiring_five_before_fit_usually_fails():
    shares, _ = P.play(max(20, N // 2), seed='hire5', policies=('good',), hire_before_fit=5)
    assert shares[('ALL', 'good')]['shut down'] >= .85


def test_changing_focus_every_week_makes_less_progress_than_keeping_it():
    """
    Momentum (section 6): the same build/sell split, flipped weekly or kept in 4-week blocks, for a year after
    launch. Flipping builds a worse product and finds fewer customers. (Over a whole run, luck and fit decide more
    than momentum, so the test looks at the year's progress.)
    """
    import random
    from app.game import startup_engine as E

    def year(rule, seed):
        rng = random.Random(seed)
        s = {'sector': 'software', 'stage': 'fit', 'pmf': .45, 'market': 5000, 'quality': 30.0, 'customers': 3.0,
             'cash': 1e6, 'learning': 30, 'brand': 50, 'morale': 70}
        for w in range(52):
            s['week'] = w
            E.week(s, [{'role': 'engineer', 'level': 'mid'}, {'role': 'sales', 'level': 'mid'}],
                   {'focus': rule(w)}, {'mode': 'full'}, rng)
        return s['quality'], s['customers']

    flip = [year(lambda w: ('build', 'sell')[w % 2], i) for i in range(60)]
    keep = [year(lambda w: ('build', 'sell')[(w // 4) % 2], i) for i in range(60)]
    mean = lambda xs, k: sum(x[k] for x in xs) / len(xs)
    assert mean(flip, 0) < mean(keep, 0) and mean(flip, 1) < .9 * mean(keep, 1)
