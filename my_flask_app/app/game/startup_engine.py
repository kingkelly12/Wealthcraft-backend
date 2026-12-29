"""
The startup engine's maths (docs/STARTUP_SPEC.md sections 7, 13 and 14). Pure: no database. app/game/startup.py
runs it for players, and tests/test_startup_balance.py runs it for thousands of simulated founders, so the
numbers that were tuned are the numbers that play.

A company is a plain dict (`state`) plus its team (a list of {role, level}) and its cap table (a list of
holders). Every random draw comes from an `rng` the caller seeds per startup and week.

All money is in dollars, a week is a game week and a month is 4.33 of them.
"""
import math

WPM = 4.33
STAGES = ('build', 'fit', 'grow', 'scale', 'lead')
STAGE_LABEL = {'build': 'Build', 'fit': 'Find fit', 'grow': 'Grow', 'scale': 'Scale', 'lead': 'Lead'}

# arpu: revenue per customer per week. churn: base weekly churn. cpp: marketing $ per prospect. sales: prospects
# per seller per week (at least 15 count). wom: word of mouth. target: monthly retention that means fit. fit_n:
# customers needed for fit. market: (median customers, sigma). build_cost: paid before a hardware launch.
SECTORS = {
    'software':  dict(arpu=35, margin=.80, churn=.24, cpp=40, sales=8, wom=.004, target=.85, fit_n=50, market=(3_000, 1.2), build_cost=0,
                      label='Business software', emoji='💼', unit='customers'),
    'consumer':  dict(arpu=.6, margin=.70, churn=.72, cpp=3, sales=0, wom=.03, target=.40, fit_n=1000, market=(400_000, 1.3), build_cost=0,
                      label='Consumer app', emoji='📱', unit='users'),
    'fintech':   dict(arpu=6, margin=.50, churn=.40, cpp=12, sales=20, wom=.01, target=.70, fit_n=50, market=(60_000, 1.2), build_cost=0,
                      label='Fintech', emoji='💳', unit='customers'),
    'logistics': dict(arpu=40, margin=.25, churn=.40, cpp=45, sales=7, wom=.006, target=.70, fit_n=50, market=(1_600, 1.1), build_cost=0,
                      label='Logistics & agritech', emoji='🚚', unit='customers'),
    'hardware':  dict(arpu=12, margin=.35, churn=.40, cpp=16, sales=10, wom=.008, target=.70, fit_n=50, market=(10_000, 1.2), build_cost=60_000,
                      label='Hardware', emoji='🔧', unit='customers'),
}
HEAD_COST = {'build': 500, 'fit': 600, 'grow': 800, 'scale': 1100, 'lead': 1400}   # a mid-level hire, per week
LEVEL = {'junior': (0.7, 0.75), 'mid': (1.0, 1.0), 'senior': (1.4, 1.45)}            # (power, cost)
# What one hire adds, before their level: engineering, selling. Designers, marketers, ops and support also
# have their own effect (see team_power).
ROLE_POWER = {'engineer': (1.0, 0.0), 'sales': (0.0, 1.0), 'designer': (0.2, 0.0), 'marketing': (0.0, 0.3),
              'ops': (0.2, 0.2), 'support': (0.0, 0.1)}
ROLES = tuple(ROLE_POWER)
COFOUNDER_POWER = {'tech': (0.8, 0.0), 'sales': (0.0, 0.8), 'ops': (0.3, 0.3)}

FOCUS = ('build', 'sell', 'fix', 'talk')
PACE = {'lean': 0.5, 'normal': 1.0, 'blitz': 2.5}
PRICE = {'low': (0.8, 1.25, 0.95), 'usual': (1.0, 1.0, 1.0), 'high': (1.2, 0.78, 1.08)}   # (revenue, sign-ups, churn)
DEFAULT_PLAN = {'focus': 'talk', 'pace': 'normal', 'price': 'usual'}
SIDE_SPEED = 0.4
# How much of a normal week still goes into the product. Keep customers (fix) gives it a little more once there are
# customers: fixing what makes them leave is product work, and it counts toward the next stage.
PRODUCT_SHARE = {'build': 1.6, 'fix': .8}
PRODUCT_SHARE_OTHER = .6
# Before launch everything is quicker, so a first launch comes within days of play (11 to 17 weeks for a solo side
# project, 8 to 12 full-time), and knowing your customers means building the right thing: talking first costs no time.
EARLY = dict(speed=1.4, side=.7, talk=.9, learn=.8)
# On the way there: (key, share of the product needed to launch).
MILESTONES = (('prototype', 1 / 3), ('tester', 2 / 3))
MILESTONE_MORALE = 3
# Learning from one customer interview, by the question asked. It stops at the cap: chatting gets you started, and going
# deeper takes a Talk to customers week. (Without the cap, an average founder stops failing: see spec section 20.)
INTERVIEW_GAIN = {'good': 5, 'ok': 2, 'bad': .5}
INTERVIEW_CAP = 25
RAISING_SPEED = 0.7
SWITCH_SPEED = 0.75
RUNWAY_WEEKS_FOR_BUDGET = 78        # marketing is sized as if aiming for 18 months of runway
FIT_WEEKS = 8
GIVE_UP_WEEKS = 104                 # two years in Find fit (a pivot counts as 26)
LAUNCH_CUSTOMERS = 3
PRODUCTION_CUSHION = 1.2            # a production run needs this many times its cost in the bank
LICENCE_WEEKS = 13
LICENCE_FEE = 40_000                # paid with each application's answer, yes or no

# Rounds: (opened by reaching this stage, the story's base post-money, dilution range).
ROUNDS = {
    'pre-seed': ('build', 1.5e6, (.08, .15)),
    'seed':     ('fit', 9e6, (.15, .20)),
    'A':        ('scale', 40e6, (.18, .25)),     # passing Grow (ARR $1M)
    'B':        ('lead', 200e6, (.12, .20)),     # passing Scale (ARR $10M)
    'C':        ('lead', 600e6, (.10, .15)),     # and ARR $50M
}
ROUND_ORDER = tuple(ROUNDS)
ROUND_LABEL = {'pre-seed': 'Pre-seed', 'seed': 'Seed', 'A': 'Series A', 'B': 'Series B', 'C': 'Series C'}
ARR_MULTIPLE = {'A': (30, 15e6), 'B': (20, 80e6), 'C': (14, 250e6)}
ROUND_GAP_WEEKS = 39
ROUND_WEEKS = 12
POOL_TARGET = .12
CLIMATE = {'hot': dict(rc=1.4, val=1.3, dem=1.1), 'normal': dict(rc=1.0, val=1.0, dem=1.0), 'winter': dict(rc=.5, val=.6, dem=.9)}
HOT_SECTOR = dict(rc=1.2, val=1.3)


# --- ideas ------------------------------------------------------------------------------------------

# Proven ideas (section 26): models that built famous companies elsewhere. Customers really want them and the
# market is bigger, but rivals already exist: until your product is clearly better (quality 80), they take sign-ups
# and customers from you, and ads cost more. The idea is easier; the execution isn't.
PROVEN = dict(pmf=(2.4, 3.8), market=1.6, crowd=.45, clear_quality=80)


def roll_pmf(rng, learning=0.0, proven=False):
    """How much customers will really want it: Beta(1.6, 4), most ideas weak (proven ideas Beta(2.4, 3.8)).
    Customer research shifts it up."""
    a, b = PROVEN['pmf'] if proven else (1.6, 4)
    return min(.98, rng.betavariate(a, b) + learning / 200)


def roll_market(rng, sector_key, proven=False):
    med, sig = SECTORS[sector_key]['market']
    return rng.lognormvariate(math.log(med), sig) * (PROVEN['market'] if proven else 1)


def rivals(s):
    """How much rivals take from a crowded idea this week: 0 with none, or once the product is clearly better."""
    return float(s.get('crowd') or 0) * max(0.0, 1 - s['quality'] / PROVEN['clear_quality'])


def market_hint(rng, sector_key, market):
    """An honest but noisy read of the market's size: the truth x about +-60%."""
    seen = market * rng.lognormvariate(0, .6) / SECTORS[sector_key]['market'][0]
    return 'small' if seen < .6 else 'large' if seen > 1.7 else 'medium'


# --- the team -------------------------------------------------------------------------------------

def team_power(team, cofounder=None):
    """{eng, sell, design, mkt, ops, support, payroll_units} from the hires (and a co-founder)."""
    eng, sell = 0.6, 0.4                                   # the founder
    if cofounder:
        e, s = COFOUNDER_POWER.get(cofounder.get('skill'), (0, 0))
        eng, sell = eng + e, sell + s
    n = {r: 0 for r in ROLES}
    cost = 0.0
    for p in team:
        power, c = LEVEL.get(p.get('level'), LEVEL['mid'])
        e, s = ROLE_POWER.get(p.get('role'), (0, 0))
        eng += e * power
        sell += s * power
        n[p.get('role')] = n.get(p.get('role'), 0) + 1
        cost += c
    return {'eng': eng, 'sell': sell, 'design': min(2, n['designer']), 'mkt': min(2, n['marketing']),
            'ops': min(3, n['ops']), 'support': min(2, n['support']), 'cost_units': cost, 'size': len(team)}


def salary_week(person, stage):
    return HEAD_COST[stage] * LEVEL.get(person.get('level'), LEVEL['mid'])[1]


def payroll_week(team, stage):
    return sum(salary_week(p, stage) for p in team)


def tools_week(team):
    return 100 + 40 * len(team)


# --- the numbers ------------------------------------------------------------------------------------

def margin(s, power):
    m = SECTORS[s['sector']]['margin']
    if s['sector'] in ('logistics', 'hardware'):
        m += .03 * power['ops']                            # operations people take costs out
    return min(.9, m)


def fit_of(s):
    return min(.98, s['pmf'] + s.get('learning', 0) / 600)


def churn_week(s, power, focus='sell', price='usual'):
    sec = SECTORS[s['sector']]
    c = sec['churn'] * (1 - fit_of(s)) ** 1.5 * (1 - s['quality'] / 200)
    c *= (.7 if focus == 'fix' else 1) * (.9 ** power['support']) * PRICE[price][2]
    return min(.95, c)


def retention_month(s, power, focus='sell', price='usual'):
    return (1 - churn_week(s, power, focus, price)) ** WPM


def signal(s, power, rng, price='usual'):
    """Retention as the founder sees it: noisy with few customers, and a little sharper with customer research."""
    n = max(1.0, s['customers'])
    sd = .67 / math.sqrt(n) * (1 - min(100, s.get('learning', 0)) / 200)
    seen = retention_month(s, power, price=price) + rng.gauss(0, sd)
    return max(0.0, min(1.0, seen)), sd


def confidence_note(sd, customers, unit):
    n = int(round(customers))
    if sd >= .12:
        return f'{n} {unit}: too few to be sure'
    if sd >= .05:
        return f'{n} {unit}: getting clearer'
    return 'solid'


def arpu(s, price='usual'):
    return SECTORS[s['sector']]['arpu'] * PRICE[price][0]


def big_week(s):
    """A big customer's contract (section 27.4): a fixed amount a week, on top of the rest."""
    return float((s.get('big') or {}).get('week_rev') or 0)


def revenue_week(s, price='usual'):
    return s['customers'] * arpu(s, price) + big_week(s)


def big_share(s, price='usual'):
    """The big customer's share of revenue (0 without one)."""
    total = revenue_week(s, price)
    return big_week(s) / total if total > 0 else 0.0


def arr(s, price='usual'):
    return revenue_week(s, price) * 52


def growth_13(s):
    h = s.get('history') or []
    if len(h) < 14 or h[-14] < 10:
        return 0.0
    return min(1.0, h[-1] / h[-14] - 1)


def growth_year(s):
    return min(2.0, max(-.9, (1 + growth_13(s)) ** 4 - 1))


def marketing_week(s, power, pace, gross):
    """Marketing and tools spend, set by the pace: sized to the company, nothing before launch."""
    if s['stage'] == 'build':
        return 0.0
    budget = max(0.0, s['cash']) / RUNWAY_WEEKS_FOR_BUDGET + gross
    return max(50.0, .25 * budget) * PACE[pace]


def burn_parts(s, team, power, pace='normal', price='usual'):
    """This week's costs and gross profit, the way the card and runway show them."""
    gross = revenue_week(s, price) * margin(s, power)
    parts = {
        'payroll': payroll_week(team, s['stage']),
        'tools': tools_week(team),
        'marketing': marketing_week(s, power, pace, gross),
        'salary': float(s.get('founder_salary') or 0) / WPM,
    }
    return gross, parts


def runway_months(s, team, power, pace='normal', price='usual'):
    gross, parts = burn_parts(s, team, power, pace, price)
    net = sum(parts.values()) - gross
    if net <= 0:
        return None                                            # profitable: no end in sight
    return max(0.0, s['cash']) / net / WPM


def default_alive(s, team, power, pace='normal', price='usual', years=5):
    """
    Section 27.3: at the last 13 weeks' growth, with costs as they are, is the company profitable before the money
    runs out? None before launch. {alive, months_to_profit (None: never at this growth), months_short}.
    """
    if s['stage'] == 'build':
        return None
    gross, parts = burn_parts(s, team, power, pace, price)
    costs = sum(parts.values())
    if gross >= costs:
        return {'alive': True, 'months_to_profit': 0.0, 'months_short': None}
    g = (1 + max(-.9, growth_13(s))) ** (1 / 13) - 1
    cash = max(0.0, float(s['cash']))
    out_week = profit_week = None
    for w in range(1, years * 52 + 1):
        gross *= 1 + g
        if gross >= costs:
            profit_week = w
            break
        cash -= costs - gross
        if cash < 0 and out_week is None:
            out_week = w
    to_profit = None if profit_week is None else round(profit_week / WPM, 1)
    if out_week is None and profit_week is not None:
        return {'alive': True, 'months_to_profit': to_profit, 'months_short': None}
    short = None if profit_week is None else round((profit_week - out_week) / WPM, 1)
    return {'alive': False, 'months_to_profit': to_profit, 'months_short': short}


def build_step(s, power, focus, speed):
    """How much better the product gets this week."""
    early = s['stage'] == 'build'
    share = PRODUCT_SHARE.get(focus, PRODUCT_SHARE_OTHER)
    if early and focus in ('talk', 'fix'):
        share = EARLY['talk'] if focus == 'talk' else PRODUCT_SHARE_OTHER       # nobody to keep before launch
    boost = EARLY['speed'] * (1 + EARLY['learn'] * s.get('learning', 0) / 100) if early else 1
    return power['eng'] * 3 * share * speed * boost * (1.15 ** power['design']) * (1 - s['quality'] / 100)


def launch_quality(sector):
    return 50 if SECTORS[sector]['build_cost'] else 30


def milestones_kept(s):
    """After a pivot in Build: the steps the product is still good enough for. The others are earned again."""
    need = launch_quality(s['sector'])
    return [k for k in s.get('milestones') or [] if k not in dict(MILESTONES) or s['quality'] >= need * dict(MILESTONES)[k]]


def weeks_to_launch(s, power, focus, mode, until=None):
    """Weeks until the product is ready to launch with this focus (None: launched, or more than a year away), or until it
    reaches `until` (a step on the way). Counts what is already slowing the team: a round being raised, a pivot, a change of focus, low morale."""
    if s['stage'] != 'build':
        return None
    rs, fx = s.get('raising'), s.get('next_fx') or {}
    raising = max(1, int(rs.get('weeks_left') or 0)) if rs else 0
    morale = float(70 if s.get('morale') is None else s['morale'])
    t = {'stage': 'build', 'quality': float(s['quality']), 'learning': float(s.get('learning') or 0)}

    def queued(k, w):
        return float(fx[k][w]) if w < len(fx.get(k) or []) else 0.0
    for w in range(53):
        if t['quality'] >= (until or launch_quality(s['sector'])):
            return max(1, w)
        speed = (1.0 if mode == 'full' else EARLY['side']) * (RAISING_SPEED if w < raising else 1)
        if w == 0 and s.get('last_focus') and focus not in (s['last_focus'], 'talk'):
            speed *= SWITCH_SPEED
        speed *= (.8 if morale < 40 else 1) * max(.2, 1 + queued('speed', w))
        if focus == 'talk':
            t['learning'] += 8 * (1 - t['learning'] / 100) * (1 + .05 * float(s.get('experience') or 0))
        t['quality'] += build_step(t, power, focus, speed) + queued('quality', w)
        morale += (70 - morale) * .05
    return None


def interview_learning(s, grade):
    return INTERVIEW_GAIN[grade] * max(0.0, 1 - s.get('learning', 0) / INTERVIEW_CAP)


def wanted(s):
    """How badly customers want this, against what the sector needs for fit with a decent product: 'yes', 'maybe' or 'no'."""
    sec = SECTORS[s['sector']]
    need = 1 - min(1.0, (1 - sec['target'] ** (1 / WPM)) / (sec['churn'] * .6)) ** (2 / 3)
    fit = fit_of(s)
    return 'yes' if fit >= need - .08 else 'maybe' if fit >= need - .25 else 'no'


# --- one week ---------------------------------------------------------------------------------------

def week(s, team, plan, ctx, rng):
    """
    Move a company one week. s: the state (changed in place). plan: {focus, pace, price}. ctx: {climate, mode,
    raising, cofounder, experience}. Returns the week's numbers and causes.
    """
    sec = SECTORS[s['sector']]
    plan = {**DEFAULT_PLAN, **(plan or {})}
    focus, pace, price = plan['focus'], plan['pace'], plan['price']
    if ctx.get('mode') == 'side':
        pace, price = 'normal', 'usual'                          # a side project only sets its focus
    cl = CLIMATE[ctx.get('climate') or 'normal']
    power = team_power(team, ctx.get('cofounder'))
    fx = pop_fx(s)

    early = s['stage'] == 'build'
    speed = (1.0 if ctx.get('mode') == 'full' else EARLY['side'] if early else SIDE_SPEED) * (RAISING_SPEED if ctx.get('raising') else 1)
    switched = bool(s.get('last_focus')) and focus != s['last_focus'] and focus != 'talk'
    if switched:
        speed *= SWITCH_SPEED
    if s.get('morale', 70) < 40:
        speed *= .8
    speed *= max(.2, 1 + fx.get('speed', 0))
    s['last_focus'] = focus

    causes = []
    learned = 0.0
    if focus == 'talk':
        learned = 8 * (1 - s.get('learning', 0) / 100) * (1 + .05 * ctx.get('experience', 0))
        s['learning'] = min(100.0, s.get('learning', 0) + learned)
        s['last_talk'] = s.get('week', 0)
    q0 = s['quality']
    s['quality'] = min(100.0, s['quality'] + build_step(s, power, focus, speed) + fx.get('quality', 0))

    new = churned = 0.0
    sources = {}
    gross, parts = burn_parts(s, team, power, pace, price)
    if s['stage'] != 'build':
        cac_rise = (1 + 3 * s['customers'] / s['market']) * (1 + float(s.get('crowd') or 0))
        rival = rivals(s)
        from_ads = parts['marketing'] / (sec['cpp'] / (1.25 ** power['mkt']) * cac_rise)
        from_sales = power['sell'] * max(sec['sales'], 15) * (1.5 if focus == 'sell' else .8) * speed
        from_wom = s['customers'] * sec['wom'] * s['pmf'] ** 2 * 100
        conv = .12 * (s['quality'] / 100) ** .7 * s['pmf'] * PRICE[price][1] * (0.85 + 0.3 * s.get('brand', 50) / 100)
        sat = max(0.0, 1 - s['customers'] / s['market'])
        lift = cl['dem'] * rng.uniform(.75, 1.25) * max(.1, 1 + fx.get('demand', 0))
        k = conv * sat * lift * (1 - rival)
        sources = {'ads': from_ads * k, 'sales': from_sales * k, 'wom': from_wom * k}
        new = sum(sources.values())
        churned = s['customers'] * churn_week(s, power, focus, price) * max(0.0, 1 + fx.get('churn', 0)) * (1 + rival)
        s['customers'] = max(0.0, s['customers'] + new - churned)
    hist = list(s.get('history') or [])
    hist.append(round(s['customers'], 2))
    s['history'] = hist[-30:]

    revenue = revenue_week(s, price)
    gross = revenue * margin(s, power)
    costs = sum(parts.values())
    s['cash'] += gross - costs + fx.get('cash', 0)
    profit = gross - costs
    s['profit_hist'] = (list(s.get('profit_hist') or []) + [round(profit, 2)])[-13:]

    if focus == 'talk' and learned:
        causes.append({'key': 'talk', 'label': f'talking to customers: you understand them better (+{learned:.0f})', 'fact': True})
    if switched:
        causes.append({'key': 'switch', 'label': 'changing plans slowed the team down', 'fact': True})
    if ctx.get('raising'):
        causes.append({'key': 'raising', 'label': 'fundraising took your time', 'fact': True})
    if s['stage'] != 'build' and rivals(s) >= .05:
        causes.append({'key': 'rivals', 'label': 'rivals took some of your customers: your product isn\'t clearly better yet', 'fact': True})
    if s['quality'] - q0 >= 1:
        causes.append({'key': 'build', 'label': f'the product got better (+{s["quality"] - q0:.0f})', 'fact': True})
    return {
        'focus': focus, 'pace': pace, 'price': price, 'new': new, 'churned': churned, 'sources': sources,
        'revenue': revenue, 'gross': gross, 'costs': costs, 'parts': parts, 'profit': profit, 'causes': causes,
        'switched': switched, 'power': power,
    }


def pop_fx(s):
    """This week's share of queued effects (from texts): {speed, demand, churn, quality, cash}."""
    q = dict(s.get('next_fx') or {})
    now = {}
    for k in list(q):
        lst = list(q.get(k) or [])
        if lst:
            now[k] = float(lst[0])
            q[k] = lst[1:]
    s['next_fx'] = {k: v for k, v in q.items() if v}
    return now


def queue_fx(s, key, values):
    vals = values if isinstance(values, list) else [values]
    q = dict(s.get('next_fx') or {})
    cur = list(q.get(key) or [])
    for i, v in enumerate(vals):
        if i < len(cur):
            cur[i] = round(float(cur[i]) + float(v), 4)
        else:
            cur.append(float(v))
    q[key] = cur
    s['next_fx'] = q


def production_need(sector):
    """What must be in the bank before a hardware company pays for its first production run."""
    return SECTORS[sector]['build_cost'] * PRODUCTION_CUSHION


def production_short(s):
    """How much money the first production run is waiting for (0: it isn't waiting)."""
    if s['stage'] != 'build' or s.get('built_paid') or s['quality'] < 40:
        return 0.0
    return max(0.0, production_need(s['sector']) - float(s['cash']))


# --- stages -------------------------------------------------------------------------------------------

def gates(s, team, power, rng, price='usual'):
    """Stage moves after a week. Returns the events: ['launch', 'fit', 'licence', 'licence_failed', 'grow', ...]."""
    sec = SECTORS[s['sector']]
    events = []
    s['weeks_in_stage'] = s.get('weeks_in_stage', 0) + 1
    if s['stage'] == 'build':
        if not s.get('built_paid') and s['quality'] >= 40 and s['cash'] >= production_need(s['sector']):
            s['cash'] -= sec['build_cost']
            s['built_paid'] = True
            events.append('production_paid')
        need = launch_quality(s['sector'])
        passed = list(s.get('milestones') or [])
        for key, share in MILESTONES:
            if key not in passed and s['quality'] >= need * share:
                passed.append(key)
                events.append(key)
        s['milestones'] = passed
        if s['quality'] >= need and s.get('built_paid', True):
            events = [e for e in events if e not in dict(MILESTONES)]       # launched: that's the news
            s['stage'], s['weeks_in_stage'] = 'fit', 0
            s['customers'] = max(s['customers'], LAUNCH_CUSTOMERS)
            events.append('launch')
    elif s['stage'] == 'fit':
        # The first money from a customer, the week after launch at the earliest. A pivot right after launch can leave
        # nobody to pay for a while: it still comes, with the first customer who does.
        if 'milestones' not in s:                   # launched before milestones existed: it had its first customer long ago
            s['milestones'] = ['paying']
        if 'paying' not in s['milestones'] and s['customers'] >= 1:
            s['milestones'] = [*s['milestones'], 'paying']
            events.append('paying')
        ok = retention_month(s, power, price=price) >= sec['target'] and s['customers'] >= sec['fit_n']
        s['fit_weeks'] = s.get('fit_weeks', 0) + 1 if ok else 0
        if s['fit_weeks'] >= FIT_WEEKS:
            if s.get('licence', True):
                s['stage'], s['weeks_in_stage'] = 'grow', 0
                events.append('fit')
            else:
                s['licence_weeks'] = s.get('licence_weeks', 0) + 1
                if s['licence_weeks'] == 1:
                    events.append('licence_applied')
                if s['licence_weeks'] >= LICENCE_WEEKS:
                    s['cash'] -= LICENCE_FEE
                    if rng.random() < .7 + s['quality'] / 500 + .1 * min(1, power['ops']):
                        s['licence'] = True
                        events.append('licence')
                    else:
                        s['licence_weeks'] = 0
                        events.append('licence_failed')
    else:
        a = arr(s, price)
        if s['stage'] == 'grow' and a >= 1e6:
            s['stage'], s['weeks_in_stage'] = 'scale', 0
            events.append('scale')
        elif s['stage'] == 'scale' and a >= 10e6:
            s['stage'], s['weeks_in_stage'] = 'lead', 0
            events.append('lead')
    return events


def fit_years_used(s):
    """Weeks toward the two-year question: weeks in Build or Find fit, plus 26 for each pivot."""
    return (s.get('weeks_in_stage', 0) if s['stage'] in ('build', 'fit') else 0) + 26 * s.get('pivots', 0)


def give_up_weeks(s):
    """When the question comes: at 2 years, then a year after each "keep going"."""
    kept = s.get('kept_going') or 0
    kept = 1 if kept is True else int(kept)
    return GIVE_UP_WEEKS + 52 * kept


def stage_progress(s, power, price='usual'):
    """(0-1, a line) toward the next stage."""
    sec = SECTORS[s['sector']]
    if s['stage'] == 'build':
        need = launch_quality(s['sector'])
        line = f"Launch at product {need}: you're at {s['quality']:.0f}"
        if sec['build_cost'] and not s.get('built_paid'):
            want, cash = production_need(s['sector']), max(0.0, float(s['cash']))
            line += f" · the ${sec['build_cost']:,.0f} production run needs ${want:,.0f} in the bank: you have ${cash:,.0f}"
            return min(1.0, s['quality'] / need) * .7 + min(1.0, cash / want) * .3, line
        return min(1.0, s['quality'] / need), line
    if s['stage'] == 'fit':
        n = sec['fit_n']
        if not s.get('licence', True) and s.get('fit_weeks', 0) >= FIT_WEEKS:
            w = min(LICENCE_WEEKS, s.get('licence_weeks', 0))
            return .8 + .2 * w / LICENCE_WEEKS, (f"They're sticking! Now the licence: week {w} of {LICENCE_WEEKS}, "
                                                 f"then a ${LICENCE_FEE:,.0f} fee")
        return (min(1.0, s.get('fit_weeks', 0) / FIT_WEEKS) * .6 + min(1.0, s['customers'] / n) * .4,
                f"{int(sec['target'] * 100)}% retention for {FIT_WEEKS} weeks with {n:,} {sec['unit']}: "
                f"{s.get('fit_weeks', 0)} of {FIT_WEEKS} weeks")
    target = {'grow': 1e6, 'scale': 10e6, 'lead': 50e6}[s['stage']]
    a = arr(s, price)
    return min(1.0, a / target), f"${a / 1e6:,.2f}M of ${target / 1e6:,.0f}M a year in revenue"


# --- funding ---------------------------------------------------------------------------------------

def next_round(s):
    """The round open now: the first one not raised yet that the company has reached. A round closes once the company
    is two stages past it (at $1M a year nobody offers a pre-seed), so a company that grew without money raises from
    where it is, while a pre-seed still works in Find fit."""
    done = set(s.get('rounds_done') or [])
    after = max((ROUND_ORDER.index(r) for r in done), default=-1)
    here = STAGES.index(s['stage'])
    for r in ROUND_ORDER[after + 1:]:
        gate = STAGES.index(ROUNDS[r][0])
        if gate <= here <= gate + 1 and (r != 'C' or arr(s) >= 50e6):
            return r
    return None


def can_raise(s, mode):
    """(round, why not). A side project can only raise a pre-seed; rounds are 9 months apart."""
    r = next_round(s)
    if r is None:
        if 'C' in (s.get('rounds_done') or []):
            return None, "You've raised every round. From here it's growth, and offers to buy the company."
        if 'B' in (s.get('rounds_done') or []):
            return None, 'Series C opens at $50M a year in revenue.'
        return None, 'Reach the next stage to open your next round.'
    if s.get('raising'):
        return None, "You're already raising."
    if mode != 'full' and r != 'pre-seed':
        return None, 'Investors back full-time founders. Go full-time to raise.'
    if r != 'pre-seed' and s.get('week', 0) - s.get('last_round_week', -999) < ROUND_GAP_WEEKS:
        left = ROUND_GAP_WEEKS - (s.get('week', 0) - s.get('last_round_week', -999))
        return None, f'Your last round was recent. Investors expect {left} more weeks of progress first.'
    return r, None


def traction(s, power, r):
    if r == 'pre-seed':
        return .5 + s['quality'] / 60 + s.get('learning', 0) / 200
    ret = retention_month(s, power) / SECTORS[s['sector']]['target']
    return max(.15, min(2.2, ret ** 3 * min(2, (1 + growth_13(s)) / 1.3)))


def term_sheet_chance(s, power, r, ctx):
    cl = CLIMATE[ctx.get('climate') or 'normal']
    hot = HOT_SECTOR['rc'] if ctx.get('hot_sector') else 1
    size = {'small': 1.15, 'standard': 1.0, 'big': .8}.get((s.get('raising') or {}).get('size'), 1)
    return (.10 * traction(s, power, r) * cl['rc'] * hot * size * (s.get('conf', 60) / 60)
            * (.7 if ctx.get('mode') != 'full' else 1) * (1 + .1 * ctx.get('experience', 0)))


def price_round(s, power, r, ctx, rng):
    """A term sheet's numbers: {post, pre, dil, amount, pref_multiple}."""
    cl = CLIMATE[ctx.get('climate') or 'normal']
    val = cl['val'] * (HOT_SECTOR['val'] if ctx.get('hot_sector') else 1)
    if r in ARR_MULTIPLE:
        m, floor = ARR_MULTIPLE[r]
        post = max(floor * val, arr(s) * m * rng.uniform(.7, 1.4) * val * math.sqrt(1 + max(0.0, growth_year(s))) / 1.3)
    else:
        post = ROUNDS[r][1] * rng.lognormvariate(0, .35) * val * math.sqrt(traction(s, power, r))
    lo, hi = ROUNDS[r][2]
    third = (hi - lo) / 3
    size = (s.get('raising') or {}).get('size', 'standard')
    a = {'small': lo, 'standard': lo + third, 'big': lo + 2 * third}.get(size, lo + third)
    dil = rng.uniform(a, a + third)
    mult = 2 if ctx.get('climate') == 'winter' and rng.random() < .25 else 1
    return {'post': round(post, -3), 'pre': round(post * (1 - dil), -3), 'dil': round(dil, 4),
            'amount': round(post * dil, -2), 'pref_multiple': mult}


def sign_round(s, holders, r, terms, investor, week_no):
    """
    Sign a term sheet: the new money comes in, everyone is diluted, the option pool is topped up to 12% (from
    the seed on) and any bridge note converts at a 25% discount. Changes s and holders in place.
    """
    post, dil, amount = float(terms['post']), float(terms['dil']), float(terms['amount'])
    pool = next((h for h in holders if h['key'] == 'pool'), None)
    pool_now = pool['share'] if pool else 0.0
    pool_top = max(0.0, POOL_TARGET - pool_now) if r != 'pre-seed' else 0.0
    keep = (1 - dil) * (1 - pool_top)
    for h in holders:
        h['share'] *= keep
    if pool_top:
        if pool is None:
            pool = {'key': 'pool', 'name': 'Option pool', 'kind': 'common', 'share': 0.0}
            holders.append(pool)
        pool['share'] += pool_top * (1 - dil)
    debt = float(s.get('debt') or 0)
    if debt:
        conv = min(.3, debt / post * 1.25)
        for h in holders:
            h['share'] *= 1 - conv
        holders.append({'key': f'bridge:{week_no}', 'name': 'Bridge note', 'kind': 'preferred', 'share': conv,
                        'invested': debt, 'pref': debt})
        s['debt'] = 0.0
    holders.append({'key': f'inv:{r}', 'name': investor, 'kind': 'preferred', 'share': dil, 'invested': amount,
                    'pref': amount * int(terms.get('pref_multiple') or 1), 'round': r})
    s['cash'] += amount
    s['post'] = post
    s['max_val'] = max(float(s.get('max_val') or 0), post)
    s['rounds_done'] = list(s.get('rounds_done') or []) + [r]
    s['last_round_week'] = week_no
    s['raising'] = None
    s['conf'] = max(float(s.get('conf', 60)), 60.0)
    return holders


# --- backers: other players (section 13.6, app/game/backers.py) ------------------------------------

BACKERS = 'inv:players:'            # a backer round on the cap table: this and the round's id
BACKER_CAP = 100                    # the most a backer gets back, for each $1 they put in...
FIRST_BACKER_CAP = 5                # ...and in rounds opened before it was 100: what their founders agreed to
# What happened to stakes bought at each stage by section 20's good, average and random founders (tests/backer_returns.py):
# how many in 10 got next to nothing, 10 times their money or more, and the most there is. Shown before they decide.
BACKER_ODDS = {'build': {'lost': 7, 'ten': 1, 'full': 0}, 'fit': {'lost': 7, 'ten': 1, 'full': 0},
               'grow': {'lost': 5, 'ten': 1, 'full': 0}, 'scale': {'lost': 2, 'ten': 0, 'full': 0},
               'lead': {'lost': 2, 'ten': 0, 'full': 0}}
# What 1 in 10 get at least, for each $1, at stages too big for anything near 100 times: shown there instead of the most.
BACKER_GOOD = {'scale': 5, 'lead': 2}
FIRST_BACKER_ODDS = {'build': {'lost': 7, 'full': 2}, 'fit': {'lost': 7, 'full': 2}, 'grow': {'lost': 6, 'full': 2},
                     'scale': {'lost': 1, 'full': 1}, 'lead': {'lost': 1, 'full': 0}}


def backer_holders(holders):
    return [h for h in holders if h.get('players')]


def has_investors(holders):
    """Has it raised from investors? Players who backed it don't bridge it, judge it, or ask for updates."""
    return any(h.get('kind') == 'preferred' and not h.get('players') for h in holders or [])


def backer_price(s, power):
    """
    What players pay: the company's worth before their money, from its own progress and nothing else. Set so earlier
    is riskier and pays more: about 4 times the money on average before customers stay, 3 once it's growing, 2 past $1M a
    year and 1 past $10M (more with a good founder, less with a careless one). Most of it comes from a few big wins.
    Moving up a stage never makes it cheaper, so waiting for one is never the better deal.
    """
    a = arr(s)
    if s['stage'] == 'build':
        v = 1.5e6 * (1 + .4 * min(1.0, s['quality'] / 30))
    elif s['stage'] == 'fit':
        kept = retention_month(s, power) / SECTORS[s['sector']]['target']
        v = 2.1e6 + 1.9e6 * max(0.0, min(1.0, (kept - .6) / .4)) + (2e6 if s.get('fit_weeks') else 0)
    else:
        v = max(6e6, 5e6 + 10 * a) if s['stage'] == 'grow' else min(8e6 + 10 * a, 30e6 + 8 * a)
    return float(round(v, -5))


# --- exits ----------------------------------------------------------------------------------------

def offer_chance(s, ctx):
    if STAGES.index(s['stage']) < 1:
        return 0.0
    heat = CLIMATE[ctx.get('climate') or 'normal']['val']
    return .004 + .02 * min(1, arr(s) / 5e6) * heat


def price_offer(s, team, ctx, rng):
    """An acquisition price, or None (in Find fit, nobody buys before the fit customer count)."""
    heat = CLIMATE[ctx.get('climate') or 'normal']['val']
    g = max(0.0, growth_year(s))
    price = arr(s) * rng.uniform(3, 10) * math.sqrt(1 + g) * heat
    if s['stage'] == 'fit':
        if s['customers'] < SECTORS[s['sector']]['fit_n']:
            return None
        price = max(price, (len(team) + 1) * rng.uniform(150e3, 400e3))
    return round(price, -3)


def yearly_profit(s):
    return sum(s.get('profit_hist') or []) * 4


def steady_buyer_chance(s):
    """A company 3+ years old that makes money: a steady buyer may come (section 14.8)."""
    if s['stage'] == 'build' or s.get('age_weeks', 0) < 3 * 52 or yearly_profit(s) <= 0:
        return 0.0
    return .025


def price_steady(s, ctx, rng):
    heat = CLIMATE[ctx.get('climate') or 'normal']['val']
    return round(max(yearly_profit(s) * rng.uniform(3, 6), arr(s) * rng.uniform(.8, 1.5)) * heat, -3)


def team_buyout_price(s):
    """Selling to your team (section 14.8): from year 5, while profitable. 2.5x a year's profit, at least a year's revenue."""
    if s['stage'] == 'build' or s.get('age_weeks', 0) < 5 * 52 or yearly_profit(s) <= 0:
        return None
    return round(max(yearly_profit(s) * 2.5, arr(s)), -3)


def quick_sale_value(s):
    """
    What a company that ends without being sold (its founder closes it, leaves, or starts a new life) is worth to the
    players who backed it, on top of its cash: a year's revenue, once customers stay. Only backers get it: for the
    founder, closing never pays like selling.
    """
    return round(arr(s), 2) if STAGES.index(s['stage']) >= STAGES.index('grow') else 0.0


def acquihire_price(team, rng):
    return round(len(team) * rng.uniform(60e3, 200e3), -3)


def acquihire_possible(s, team):
    return s['stage'] != 'build' and s['quality'] >= 60 and len(team) >= 3


def waterfall(price, holders, debt=0.0, vested=None):
    """
    Who gets what from a sale (section 14.3): debts first; then each investor takes the better of their
    preference or their share as common; the rest is split across common by ownership. vested: {key: share
    that counts} for holders with unvested shares (the rest doesn't count). Returns {key: $}.
    """
    left = max(0.0, float(price) - float(debt))
    hs = []
    for h in holders:
        share = float((vested or {}).get(h['key'], h['share']))
        hs.append({**h, 'share': share})
    pref = [h for h in hs if h.get('kind') == 'preferred']
    converts = {h['key']: True for h in pref}
    total = sum(h['share'] for h in hs) or 1.0
    for _ in range(6):
        prefs = sum(min(h['pref'], left) for h in pref if not converts[h['key']])
        pool = max(0.0, left - prefs)
        common_total = sum(h['share'] for h in hs if h.get('kind') != 'preferred' or converts.get(h['key']))
        changed = False
        for h in pref:
            as_common = h['share'] / common_total * pool if common_total else 0
            want = as_common >= h['pref']
            if want != converts[h['key']]:
                converts[h['key']] = want
                changed = True
        if not changed:
            break
    out = {}
    remaining = left
    for h in sorted([h for h in pref if not converts[h['key']]], key=lambda h: -h['pref']):
        take = min(h['pref'], remaining)
        out[h['key']] = take
        remaining -= take
    common = [h for h in hs if h.get('kind') != 'preferred' or converts.get(h['key'])]
    common_total = sum(h['share'] for h in common) or total
    for h in common:
        out[h['key']] = out.get(h['key'], 0) + h['share'] / common_total * remaining
    for h in hs:                    # players who backed it get up to their round's cap: the rest is the founder's
        over = out.get(h['key'], 0) - float(h['cap']) if h.get('cap') else 0
        if over > 0:
            out[h['key']] -= over
            out['founder'] = out.get('founder', 0) + over
    return {k: round(v, 2) for k, v in out.items()}


def founder_share(holders):
    return next((h['share'] for h in holders if h['key'] == 'founder'), 0.0)


MARK_FRESH_WEEKS = 104      # a round's price holds for 2 years, then fades by half every 2 more...


def marked_post(s):
    """The last round's price, faded once it's old: by half every 2 years after the first 2, never below 3x a year's
    revenue (what a buyer would pay for a business that size) and never above the round's price."""
    post = float(s.get('post') or 0)
    if not post:
        return 0.0
    signed = s.get('last_round_week')
    age = 0 if signed is None else max(0, int(s.get('week') or 0) - int(signed))
    if age <= MARK_FRESH_WEEKS:
        return post
    return min(post, max(post * .5 ** ((age - MARK_FRESH_WEEKS) / MARK_FRESH_WEEKS), 3 * arr(s)))


def paper_value(s, holders):
    """What the founder's shares count for in net worth: 50% of the company's marked price (or their share of the cash)."""
    share = founder_share(holders)
    own = float(s.get('cash') or 0) - float(s.get('backed') or 0)       # other players' money isn't the founder's wealth
    return share * max(marked_post(s) * .5, max(0.0, own))


# --- going public (section 14.6) --------------------------------------------------------------------

LISTING_ARR, LISTING_AGE, LISTING_GROWTH = 10e6, 208, .25
LISTING_SOLD = .12                  # of the company, sold as new shares: everyone else's part shrinks by this much
LISTING_SHARES = 10_000_000         # every listed company has this many, so prices look like share prices
# What the founder picks on the way: (what it does to the price, how much wider the first day swings, what it adds to it).
LISTING_CHOICES = {
    'bank': {'careful': (-.04, .6, 0.0), 'known': (0.0, 1.0, 0.0), 'bold': (.04, 1.3, 0.0)},
    'story': {'plain': (0.0, 1.0, 0.0), 'ambitious': (.10, 1.0, 0.0)},
    'price': {'low': (-.07, .8, .08), 'middle': (0.0, 1.0, 0.0), 'high': (.07, 1.2, -.08)},
}
LISTING_USUAL = {'bank': 'known', 'story': 'plain', 'price': 'middle'}      # for a step nobody answered
LISTING_CHECK_CUT = .05             # each thing wrong in the books
LISTING_SLOW_CUT = .85              # listing anyway, when growth has nearly stopped
LISTING_LET_DOWN = -.20             # a big story, and then slower growth: what it does to the first day
FIRST_DAY = (-.30, .80, .05)        # the worst, the best, the most likely
FIRST_DAY_MEAN = sum(FIRST_DAY) / 3
DAY_MOST = .15                      # a price never moves more than this in a day after the first
CLIMATE_LEVEL = {'hot': .06, 'normal': 0.0, 'winter': -.08}


def _listing_picks(picks):
    return [LISTING_CHOICES[k][(picks or {}).get(k) or usual] for k, usual in LISTING_USUAL.items()]


def listing_prep(picks, failed=0, slow=False):
    """What the run-up did to the price: 0.85 to 1.15 (and less for listing with hardly any growth)."""
    prep = 1 + sum(p[0] for p in _listing_picks(picks)) - LISTING_CHECK_CUT * failed
    return max(.85, min(1.15, prep)) * (LISTING_SLOW_CUT if slow else 1.0)


def listing_value(s, climate, prep=1.0):
    """What the whole company is priced at when it lists. The middle of what buyers offer, or a bit more."""
    return arr(s) * 8 * math.sqrt(1 + max(0.0, growth_year(s))) * CLIMATE[climate]['val'] * prep


def first_day(rng, picks, let_down=False):
    """How far the price moves on the first day: -0.30 to +0.80."""
    moves = _listing_picks(picks)
    swing = math.prod(p[1] for p in moves)
    shift = sum(p[2] for p in moves) + (LISTING_LET_DOWN if let_down else 0.0)
    x = rng.triangular(*FIRST_DAY)
    return max(FIRST_DAY[0], min(FIRST_DAY[1], FIRST_DAY_MEAN + (x - FIRST_DAY_MEAN) * swing + shift))


def next_share_price(rng, day, price, growth, climate):
    """
    One real day later: (price, growth, climate, news). The price already counts on the growth it has, so most of what
    moves it is luck; every 7 days results come out, and the mood among investors can change. Players never move it.
    """
    move = .001 * max(-.5, min(1.5, growth)) + rng.gauss(0, .03)
    news = None
    if day % 7 == 0:
        surprise = rng.gauss(0, .06)
        growth = max(-.3, min(2.0, growth + (.10 - growth) * .1 + surprise * .5))
        r = rng.random()
        new = {'hot': 'normal' if r < .45 else 'winter' if r < .55 else 'hot', 'normal': 'hot' if r < .2 else 'winter' if r < .4 else 'normal',
               'winter': 'normal' if r < .4 else 'winter'}[climate]
        move += surprise + CLIMATE_LEVEL[new] - CLIMATE_LEVEL[climate]
        news = 'good' if surprise > .03 else 'bad' if surprise < -.03 else 'hot' if new == 'hot' != climate else 'winter' if new == 'winter' != climate else None
        climate = new
    return max(.01, round(price * (1 + max(-DAY_MOST, min(DAY_MOST, move))), 4)), round(growth, 4), climate, news
