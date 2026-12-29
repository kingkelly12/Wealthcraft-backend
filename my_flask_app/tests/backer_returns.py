"""
What a stake bought at each stage pays its backers (docs/STARTUP_SPEC.md section 13.6): the simulated founders of
tests/startup_policies.py play the real engine, and a small stake is followed from each stage to the end. It's where
E.backer_price and E.BACKER_ODDS come from:

    cd my_flask_app && ../.venv/bin/python -m tests.backer_returns 100
"""
import random
import sys
from unittest import mock

from app.game import startup_engine as E
from tests import startup_policies as P

PUT = 1000.0


def stakes(n, seed='backers', wait=(4, 30)):
    """[(policy, stage, how it ended, price, what each $1 got with no cap)], n founders per sector and policy.
    A stake is bought between `wait` weeks into a stage, once backers could (backers.FIRST_WEEKS, FIRST_SCORE)."""
    out = []
    gates, sign, init, end = E.gates, E.sign_round, P.Founder.__init__, P.Founder.end

    def buy(s, team, power, rng):
        moved = gates(s, team, power, rng)
        f, st = s['_founder'], s['stage']
        if st not in f.stakes and s.get('weeks_in_stage', 0) >= f.waits[st] and s['age_weeks'] >= 4 and (st != 'build' or s['quality'] >= 10):
            f.stakes[st] = {'key': f'stake:{st}', 'kind': 'preferred', 'players': True, 'pref': PUT,
                            'share': PUT / (E.backer_price(s, power) + PUT)}
        return moved

    def diluted(s, holders, *a):
        holders += s['_founder'].stakes.values()
        sign(s, holders, *a)
        holders[:] = [h for h in holders if not str(h['key']).startswith('stake:')]
        return holders

    def start(self, sector, policy, rng, **kw):
        init(self, sector, policy, rng, **kw)
        r = random.Random(f'{seed}:{sector}:{policy}:{self.s["market"]}')
        self.stakes, self.waits, self.s['_founder'] = {}, {x: r.randint(*wait) for x in E.STAGES}, self

    def pay(f, kind, price):
        for st, h in f.stakes.items():
            worth = price or max(0.0, f.s['cash']) + E.quick_sale_value(f.s)         # (closed: startup.close)
            got = E.waterfall(worth, f.holders + [h], f.s.get('debt', 0)).get(h['key'], 0) if worth else 0.0
            out.append((f.policy, st, kind, price, got / PUT))

    def over(self, kind, price=0.0):
        pay(self, kind, price)
        return end(self, kind, price)

    with mock.patch.object(E, 'gates', buy), mock.patch.object(E, 'sign_round', diluted), \
            mock.patch.object(P.Founder, '__init__', start), mock.patch.object(P.Founder, 'end', over):
        for sector in E.SECTORS:
            for policy in ('good', 'average', 'random'):
                for i in range(n):
                    f = P.Founder(sector, policy, random.Random(f'{seed}:{sector}:{policy}:{i}'))
                    if f.run()[0] == 'alive':            # still small after 10 years: worth about a year's revenue
                        pay(f, 'alive', E.arr(f.s))
    return out


def summary(rows, cap=E.BACKER_CAP):
    """{stage: {n, lost, ten, full (shares of stakes), good, mean}}: next to nothing, 10 times or more, the most there is,
    and what 1 in 10 get at least."""
    out = {}
    for st in E.STAGES:
        got = sorted(min(cap, r[4]) for r in rows if r[1] == st)
        if got:
            out[st] = {'n': len(got), 'lost': sum(x < .1 for x in got) / len(got), 'ten': sum(x >= 10 for x in got) / len(got),
                       'full': sum(x >= cap for x in got) / len(got), 'mean': sum(got) / len(got),
                       'good': got[int(len(got) * .9)]}
    return out


if __name__ == '__main__':
    for st, x in summary(stakes(int(sys.argv[1]) if len(sys.argv) > 1 else 40)).items():
        print(f"{st:6} {x['n']:5} stakes  next to nothing {100 * x['lost']:4.1f}%  10x or more {100 * x['ten']:4.1f}%  "
              f"the most {100 * x['full']:4.1f}%  1 in 10 get {x['good']:5.1f}x+  average {x['mean']:.2f}x")
