"""
Simulated founders for the balance test (tests/test_startup_balance.py) and for tuning by hand:

    cd my_flask_app && ../.venv/bin/python -m tests.startup_policies 2000

They play app/game/startup_engine.py directly: the good, average and random founders of
docs/STARTUP_SPEC.md section 20. The average founder follows the Talk to customers tip about a third of the time.
"""
import math
import random
import sys
from collections import Counter, defaultdict

from app.game import startup_engine as E

YEARS = 10
TIP_FOLLOW = .35
SIDE_MONEY_IN = 150


def climate_path(rng, weeks):
    out, c = [], 'normal'
    for w in range(weeks):
        if w % 13 == 0 and w:
            r = rng.random()
            c = {'hot': 'normal' if r < .45 else 'winter' if r < .55 else 'hot',
                 'normal': 'hot' if r < .2 else 'winter' if r < .4 else 'normal',
                 'winter': 'normal' if r < .4 else 'winter'}[c]
        out.append(c)
    return out


class Founder:
    def __init__(self, sector, policy, rng, tip=True, hire_before_fit=None, focus_rule=None, proven=False):
        self.sector, self.policy, self.rng, self.tip = sector, policy, rng, tip
        self.hire_before_fit, self.focus_rule = hire_before_fit, focus_rule
        self.climate = climate_path(rng, YEARS * 52)
        ideas = [(E.roll_pmf(rng, proven=proven), E.roll_market(rng, sector, proven)) for _ in range(3)]
        if policy == 'random':
            pmf, market = rng.choice(ideas)
        else:
            pmf, market = max(ideas, key=lambda i: i[1] * rng.lognormvariate(0, .6))
        cash = {'good': 3000, 'average': 2000, 'random': rng.uniform(1000, 5000)}[policy]
        self.s = {'sector': sector, 'stage': 'build', 'pmf': pmf, 'market': market, 'quality': 0.0, 'customers': 0.0,
                  'cash': cash, 'learning': 0.0, 'brand': 50, 'morale': 70, 'conf': 60.0, 'licence': sector != 'fintech',
                  'built_paid': E.SECTORS[sector]['build_cost'] == 0, 'week': 0, 'age_weeks': 0,
                  'crowd': E.PROVEN['crowd'] if proven else 0}
        self.team = []
        self.holders = [{'key': 'founder', 'name': 'You', 'kind': 'common', 'share': 1.0}]
        self.mode = 'full' if policy != 'good' else 'side'
        if policy == 'random':
            self.mode = rng.choice(['full', 'side'])
        self.eng_share = .45 if policy != 'random' else rng.uniform(.1, .9)
        self.last_tip = -99

    # --- choices ------------------------------------------------------------------------------------
    def focus(self):
        s, p, w = self.s, self.policy, self.s['week']
        if self.focus_rule:
            return self.focus_rule(self)
        if p == 'random':
            return self.rng.choice(E.FOCUS)
        if s['stage'] == 'build':
            if (p == 'good' and w < 6) or (p == 'average' and w < 2):
                return 'talk'
            return 'build'
        if p == 'average' and self.tip and s['stage'] in ('build', 'fit') and w - s.get('last_talk', 0) >= 4 \
                and w - self.last_tip >= 8 and s['learning'] < 60:
            self.last_tip = w
            if self.rng.random() < TIP_FOLLOW:
                return 'talk'
        power = E.team_power(self.team)
        if p == 'average':
            if s['quality'] < 50:
                return 'build'
            sig, _ = E.signal(s, power, self.rng)
            return 'fix' if sig < E.SECTORS[self.sector]['target'] and self.rng.random() < .5 else 'sell'
        if s['stage'] == 'fit' and s['learning'] < 60 and w % 4 == 0:
            return 'talk'
        if s['quality'] < 60:
            return 'build'
        sig, _ = E.signal(s, power, self.rng)
        if s['stage'] == 'fit' and sig < E.SECTORS[self.sector]['target']:
            return 'fix'
        return 'sell' if (w // 4) % 3 else 'build'

    def pace(self):
        if self.policy == 'random':
            return self.rng.choice(list(E.PACE))
        if self.policy == 'average':
            return 'blitz' if self.rng.random() < .3 else 'normal'
        runway = E.runway_months(self.s, self.team, E.team_power(self.team))
        hot = self.climate[self.s['week']] == 'hot'
        return 'blitz' if hot and (runway is None or runway > 12) and self.s['stage'] != 'build' else 'normal'

    def runway_target(self):
        return {'good': 78, 'average': 52}.get(self.policy) or self.rng.choice([26, 52, 78])

    def want_team(self):
        s = self.s
        gross = E.revenue_week(s) * E.margin(s, E.team_power(self.team))
        budget = max(0.0, s['cash']) / self.runway_target() + gross
        n = int(max(0, budget * .7 - 100) / (E.HEAD_COST[s['stage']] + 40))
        if s['stage'] in ('build', 'fit'):
            cap = self.hire_before_fit if self.hire_before_fit is not None else \
                {'good': 1 if len(self.holders) > 1 else 0, 'average': 3, 'random': self.rng.randint(0, 6)}[self.policy]
            n = min(n, cap) if self.hire_before_fit is None else max(cap, 0)
        elif self.policy == 'random':
            n = int(n * self.rng.uniform(.2, 4))
        return n

    def hire_one(self):
        r = self.rng.random()
        role = 'engineer' if r < self.eng_share else 'sales' if r < .8 else self.rng.choice(['designer', 'marketing', 'ops', 'support'])
        self.team.append({'role': role, 'level': 'mid'})

    def wants_to_raise(self):
        s = self.s
        r, why = E.can_raise(s, self.mode)
        if r is None:
            return None
        if self.policy == 'random':
            return r if self.rng.random() < .05 else None
        if r == 'pre-seed':
            return r if s['quality'] >= (15 if self.policy == 'good' else 5) else None
        runway = E.runway_months(s, self.team, E.team_power(self.team))
        limit = 12 if self.policy == 'good' else 6
        return r if (runway is not None and runway < limit) or s['week'] % 52 == 0 else None

    def accept(self, price, small=False, team=False):
        mine = E.waterfall(price + max(0, self.s['cash']), self.holders, self.s.get('debt', 0)).get('founder', 0)
        g = max(0.0, E.growth_year(self.s))
        runway = E.runway_months(self.s, self.team, E.team_power(self.team))
        runway = 99 if runway is None else runway
        if self.policy == 'random':
            return self.rng.random() < .3
        if small:
            if self.policy == 'average':
                return mine >= 1e6 or (team and self.s['week'] >= 7 * 52)
            return (E.growth_year(self.s) < .4 and mine >= 5e5) or (team and E.growth_year(self.s) < .2)
        if self.policy == 'average':
            return mine >= 2e6
        a = max(1.0, E.arr(self.s))
        if mine >= 300e6:
            return True
        if g > .8 and price < 15 * a and runway > 9:
            return False
        if mine >= 5e6 and (g < .5 or runway < 6):
            return True
        if mine >= 1e6 and (g < .3 or runway < 4):
            return True
        if self.s['week'] > 4 * 52 and mine >= 2e6:
            return True
        return mine >= 40e6

    # --- a run -----------------------------------------------------------------------------------------
    def end(self, kind, price=0.0):
        mine = E.waterfall(price, self.holders, self.s.get('debt', 0)).get('founder', 0) if price else 0.0
        return kind, price, mine, self.s['week'], float(self.s.get('max_val') or 0)

    def run(self):
        s, rng = self.s, self.rng
        for w in range(YEARS * 52):
            s['week'] = s['age_weeks'] = w
            ctx = {'climate': self.climate[w], 'mode': self.mode, 'raising': bool(s.get('raising'))}
            want = self.want_team()
            if want > len(self.team):
                for _ in range(min(2, want - len(self.team))):
                    self.hire_one()
            elif want < len(self.team) and self.policy != 'random':
                del self.team[-max(1, (len(self.team) - want) // 3):]
            plan = {'focus': self.focus(), 'pace': self.pace(), 'price': 'usual'}
            E.week(s, self.team, plan, ctx, rng)
            if self.mode == 'side':
                s['cash'] += SIDE_MONEY_IN          # a side-project founder tops it up from their salary
            power = E.team_power(self.team)
            if s.get('conf') is not None and len(self.holders) > 1 and w % 4 == 0:
                g = E.growth_13(s)
                s['conf'] = max(0, min(100, s['conf'] + (5 if g > .15 else -8 if g < 0 else 0)))
            E.gates(s, self.team, power, rng)
            if s['stage'] == 'fit':
                pivot = False
                if s.get('pivots', 0) < 2:
                    sig, _ = E.signal(s, power, rng)
                    target = E.SECTORS[self.sector]['target']
                    if self.policy == 'good':
                        pivot = s['weeks_in_stage'] >= 20 and s['customers'] >= 20 and sig < target - .08
                    elif self.policy == 'average':
                        pivot = s['weeks_in_stage'] >= 40 and sig < target - .15
                    else:
                        pivot = rng.random() < .01
                give_up = {'good': 104, 'average': 156, 'random': 130}[self.policy]
                if E.fit_years_used(s) >= give_up and not pivot:
                    return self.end('shutdown')
                if pivot:
                    s['pivots'] = s.get('pivots', 0) + 1
                    s['pmf'] = E.roll_pmf(rng, s['learning'])
                    s['crowd'] = 0
                    s['market'] = max((E.roll_market(rng, self.sector) for _ in range(3)), key=lambda m: m * rng.lognormvariate(0, .6))
                    s['quality'] *= .5
                    s['customers'] *= .1
                    s['weeks_in_stage'] = -4
            r = self.wants_to_raise()
            if r:
                s['raising'] = {'round': r, 'weeks_left': E.ROUND_WEEKS, 'size': 'standard'}
            if s.get('raising'):
                r = s['raising']['round']
                if rng.random() < E.term_sheet_chance(s, power, r, ctx):
                    terms = E.price_round(s, power, r, ctx, rng)
                    E.sign_round(s, self.holders, r, terms, 'VC', w)
                    if r == 'pre-seed' and self.policy == 'good':
                        self.mode = 'full'
                else:
                    s['raising']['weeks_left'] -= 1
                    if s['raising']['weeks_left'] <= 0:
                        s['raising'] = None
                        s['conf'] = max(0, s['conf'] - 10)
            if w >= 6 * 52 and E.arr(s) >= 100e6 and E.growth_13(s) > .057 and self.climate[w] != 'winter':
                if self.policy != 'random' or rng.random() < .1:
                    val = E.arr(s) * rng.uniform(6, 15) * E.CLIMATE[self.climate[w]]['val']
                    s['max_val'] = max(s.get('max_val') or 0, val)
                    return self.end('ipo', val)
            if rng.random() < E.steady_buyer_chance(s):
                price = E.price_steady(s, ctx, rng)
                if self.accept(price, small=True):
                    return self.end('sold', price)
            if w % 13 == 0 and E.team_buyout_price(s) and self.accept(E.team_buyout_price(s), small=True, team=True):
                return self.end('sold', E.team_buyout_price(s))
            if rng.random() < E.offer_chance(s, ctx):
                price = E.price_offer(s, self.team, ctx, rng)
                if price and self.accept(price):
                    return self.end('sold', price)
            if s['cash'] < 0:
                gross, parts = E.burn_parts(s, self.team, power)
                burn = sum(parts.values())
                if len(self.holders) > 1 and s['conf'] >= 40 and s.get('debt', 0) < 3 * burn * E.WPM * 2:
                    bridge = 3 * E.WPM * max(0.0, burn - gross) + (-s['cash'])
                    s['debt'] = s.get('debt', 0) + bridge
                    s['cash'] += bridge
                    s['conf'] -= 10
                elif E.acquihire_possible(s, self.team) and rng.random() < .25:
                    return self.end('acquihire', E.acquihire_price(self.team, rng))
                elif self.team and self.policy != 'random':
                    del self.team[int(len(self.team) * .4):]
                    if s['cash'] < -2000:
                        return self.end('shutdown')
                else:
                    return self.end('shutdown')
        val = max(float(s.get('post') or 0), E.arr(s) * 5)
        return 'alive', val, 0.0, s['week'], max(float(s.get('max_val') or 0), val)


def bucket(kind, price):
    if kind == 'shutdown':
        return 'shut down'
    if kind == 'alive':
        return 'still running'
    if kind == 'acquihire' or price < 10e6:
        return 'small'
    if price < 100e6:
        return '10M-100M'
    if price < 1e9:
        return '100M-1B'
    return '1B+'


def play(n, seed='t', sectors=None, policies=('good', 'average', 'random'), **kw):
    """{(sector or 'ALL', policy): Counter of buckets (shares)} plus raw outcomes."""
    raw = defaultdict(list)
    for sec in sectors or E.SECTORS:
        for p in policies:
            for i in range(n):
                rng = random.Random(f'{seed}:{sec}:{p}:{i}')
                o = Founder(sec, p, rng, **kw).run()
                raw[(sec, p)].append(o)
                raw[('ALL', p)].append(o)
    shares = {}
    for k, os_ in raw.items():
        c = Counter(bucket(o[0], o[1]) for o in os_)
        shares[k] = {b: c[b] / len(os_) for b in ('shut down', 'small', '10M-100M', '100M-1B', '1B+', 'still running')}
        shares[k]['unicorn'] = sum(1 for o in os_ if o[4] >= 1e9) / len(os_)
    return shares, raw


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    shares, _ = play(n, proven='proven' in sys.argv)
    cols = ('shut down', 'small', '10M-100M', '100M-1B', '1B+', 'still running', 'unicorn')
    for sec in ('ALL', *E.SECTORS):
        print(f'\n== {sec}')
        print(f"{'':9}" + ''.join(f'{c:>14}' for c in cols))
        for p in ('good', 'average', 'random'):
            print(f'{p:9}' + ''.join(f'{100 * shares[(sec, p)][c]:13.1f}%' for c in cols))
