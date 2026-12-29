"""
What going public pays (docs/STARTUP_SPEC.md section 14.6): the simulated founders of tests/startup_policies.py play the
real engine, and list when they can, with the real prices of E.listing_value, E.first_day and E.next_share_price:

    cd my_flask_app && ../.venv/bin/python -m tests.listing_returns 60 [seed]
"""
import random
import sys
from unittest import mock

from app.game import listing as P, startup_engine as E
from tests import startup_policies as S
from tests.backer_returns import PUT


class Listed(Exception):
    pass


def play(n, seed='listing', policies=('good', 'average'), hold=True):
    """One dict per founder. hold: they turn buyers away once listing is close (or sell as they do now)."""
    gates, sign, init, accept = E.gates, E.sign_round, S.Founder.__init__, S.Founder.accept

    def start(self, sector, policy, rng, **kw):
        init(self, sector, policy, rng, **kw)
        self.dice = random.Random(f'{seed}:{sector}:{policy}:{self.s["market"]}')
        self.waits = {x: self.dice.randint(4, 30) for x in E.STAGES}
        self.stakes, self.filed, self.first, self.off, self.res, self.again = {}, None, None, 0, None, 0
        self.s['_founder'] = self

    def diluted(s, holders, *a):
        holders += s['_founder'].stakes.values()
        sign(s, holders, *a)
        holders[:] = [h for h in holders if not str(h['key']).startswith('stake:')]
        return holders

    def turn_away(self, price, small=False, team=False):
        s = self.s
        if hold and (self.filed is not None or E.arr(s) >= 3e6 and E.growth_year(s) > .25 and s['week'] < 416):
            return False
        return accept(self, price, small, team)

    def week(s, team, power, rng):
        moved = gates(s, team, power, rng)
        f, st, w = s['_founder'], s['stage'], s['week']
        cl, d = f.climate[w], f.dice
        if st not in f.stakes and s.get('weeks_in_stage', 0) >= f.waits[st] and s['age_weeks'] >= 4 and (st != 'build' or s['quality'] >= 10):
            f.stakes[st] = {'key': f'stake:{st}', 'kind': 'preferred', 'players': True, 'pref': PUT, 'share': PUT / (E.backer_price(s, power) + PUT)}
        if f.filed is None and w >= f.again and st == 'lead' and E.arr(s) >= E.LISTING_ARR and E.growth_year(s) >= E.LISTING_GROWTH \
                and w >= E.LISTING_AGE and cl != 'winter':
            f.filed, f.first, f.waited = w, f.first or w, False
            f.picks = {k: d.choice(list(v)) for k, v in E.LISTING_CHOICES.items()}
            pay = E.waterfall(E.price_offer(s, team, {'climate': cl}, d), f.holders + list(f.stakes.values()), s.get('debt', 0))
            f.sale, f.sold = pay.get('founder', 0), {k: min(E.BACKER_CAP, pay.get(h['key'], 0) / PUT) for k, h in f.stakes.items()}
        if f.filed is None:
            return moved
        if w == f.filed + P.STEPS['story']:
            f.told = E.growth_year(s)
        if w >= f.filed + P.WEEKS:
            if cl == 'winter' or s['cash'] < 0:
                f.waited = True
                if w >= f.filed + P.WEEKS + P.WAITS:
                    f.filed, f.again, f.off = None, w + P.AGAIN, f.off + 1
                return moved
            g = E.growth_year(s)
            slow = g < P.SLOW                       # they list anyway
            value = E.listing_value(s, cl, E.listing_prep(f.picks, d.choice((0, 0, 0, 1)), slow))
            price = value * (1 + E.first_day(d, f.picks, f.picks['story'] == 'ambitious' and g < f.told - .02))
            when, day1, grow, c = d.randint(7, P.DAYS), price, g, cl
            for day in range(1, when + 1):
                price, grow, c, _ = E.next_share_price(d, day, price / E.LISTING_SHARES, grow, c)
                price *= E.LISTING_SHARES
            holders = f.holders + list(f.stakes.values())
            total = sum(h['share'] for h in holders)
            part = {h['key']: h['share'] / total * (1 - E.LISTING_SOLD) for h in holders}
            f.res = {'week': w, 'value': value, 'day1': day1 / value, 'later': price / day1, 'founder': part['founder'] * price, 'sale': f.sale, 'waited': f.waited,
                     'slow': slow, 'sold': f.sold, 'stakes': {k: min(E.BACKER_CAP, part[h['key']] * price / PUT) for k, h in f.stakes.items()}}
            raise Listed
        return moved

    out = []
    with mock.patch.object(E, 'gates', week), mock.patch.object(E, 'sign_round', diluted), \
            mock.patch.object(S.Founder, '__init__', start), mock.patch.object(S.Founder, 'accept', turn_away):
        for sector in E.SECTORS:
            for policy in policies:
                for i in range(n):
                    f = S.Founder(sector, policy, random.Random(f'{seed}:{sector}:{policy}:{i}'))
                    try:
                        f.run()
                    except Listed:
                        pass
                    out.append({'policy': policy, 'filed': f.first is not None, 'off': f.off, 'listed': f.res, 'bought': list(f.stakes)})
    return out


def middle(xs, p=.5):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))] if xs else 0.0


def gain(rows):
    """How much more each $1 put into a stage pays on average, over every stake (most companies never list), against selling."""
    out = {}
    for st in E.STAGES:
        n = sum(st in r['bought'] for r in rows)
        out[st] = sum(r['listed']['stakes'][st] - r['listed']['sold'].get(st, 0) for r in rows if r['listed'] and st in r['listed']['stakes']) / max(1, n)
    return out


def summary(rows):
    ls = [r['listed'] for r in rows if r['listed']]
    return {'n': len(rows), 'filed': sum(r['filed'] for r in rows) / len(rows), 'listed': len(ls) / len(rows), 'count': len(ls),
            'off': sum(r['off'] > 0 for r in rows) / max(1, sum(r['filed'] for r in rows)), 'waited': sum(x['waited'] for x in ls) / max(1, len(ls)),
            'beats': sum(x['founder'] > x['sale'] for x in ls) / max(1, len(ls)), 'value': middle([x['value'] for x in ls]),
            'founder': middle([x['founder'] for x in ls]), 'sale': middle([x['sale'] for x in ls]),
            'stakes': {k: (len(v), middle(v), sum(v)) for k in E.STAGES for v in [[x['stakes'][k] for x in ls if k in x['stakes']]]}}


if __name__ == '__main__':
    import json
    rows = play(int(sys.argv[1]) if len(sys.argv) > 1 else 40, *sys.argv[2:3], hold='sell' not in sys.argv)
    if 'json' in sys.argv:
        print(json.dumps(rows))
    else:
        for pol in ('good', 'average'):
            x = summary([r for r in rows if r['policy'] == pol])
            print(f"{pol:8} {x['n']} founders: {100 * x['filed']:.1f}% could file, {100 * x['listed']:.1f}% listed ({x['count']}), {100 * x['off']:.0f}% of filers called off, "
                  f"{100 * x['waited']:.0f}% waited. Company {x['value'] / 1e6:,.0f}M, founder {x['founder'] / 1e6:,.0f}M against {x['sale'] / 1e6:,.0f}M sold; "
                  f"listing won {100 * x['beats']:.0f}%")
            print('         ' + '  '.join(f'{k} {m:.0f}x ({n})' for k, (n, m, _) in x['stakes'].items()))
