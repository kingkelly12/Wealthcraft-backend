"""
Running a business, week by week. Every business a player owns gets a plan each week (the "Run your
businesses" card in the deck), 2-3 owner texts, and a weekly profit with its causes. It replaces the
old payday dice roll for businesses.

How a week works, for one business (all money below is in units of R0, its usual weekly revenue):
  demand   = season x the local market (this month, this week) x reputation x marketing x your texts
             x price ^ -elasticity          (cheaper brings more customers, pricier fewer)
  sold     = min(demand, capacity, stock)   (staff and stock are ceilings: above them, customers walk)
  profit   = price x sold - stock used - spoiled stock - wages - rent and fixed costs - marketing - text costs
             (then an investor's share of it, if you sold one: biz share in a life event)
Each kind of business has its own margins (a salon keeps most of a sale, a shop little), so the same
lever is right for one and wrong for another. Fixed costs are set so that a business left on its usual
plan earns, on average over a year, the monthly profit in its listing. Running it well earns more.

The profit's causes are worked out step by step from a neutral week (usual plan, average demand):
season, then the market, reputation, the texts, then each lever. They add up to the week's profit.

Lessons it teaches (see the levers and business_lines.TEXTS): revenue isn't profit, fixed costs and
break-even, margins decide pricing, capacity, stock against waste, staff against your own time,
reputation, seasons and forecasting, marketing's return, the risks you can't control.

Tables: business_runs (a business's plan, reputation and queued text effects), business_weeks (its
week: the numbers and causes). Randomness is seeded by player, business and week: replaying can't reroll.
"""
import logging
import math
import random
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache

from app import supabase
from app.game import business_lines as L
from app.services.balance_service import BalanceService
from app.utils.perf import cached, parallel, start

logger = logging.getLogger(__name__)

WEEKS_PER_MONTH = Decimal('52') / Decimal('12')

# --- the numbers -----------------------------------------------------------------------------------
# margin   usual profit as a share of sales      var      stock used per $1 of sales (at the usual price)
# spoil    share of unsold stock lost            staff    share of fixed costs that are wages
# cap      customers you can serve, x usual      ticket   a usual sale ($), to count customers
# How strongly customers react to price is set by the margin on each sale (elasticity 1 / (1 - var)): the
# usual price is the best one in an ordinary week, so raising it only pays when you'd be turning people away.
ECON = {
    'food':    {'margin': 0.22, 'var': 0.40, 'spoil': 0.55, 'staff': 0.45, 'cap': 1.40, 'ticket': 6},
    'shop':    {'margin': 0.18, 'var': 0.55, 'spoil': 0.12, 'staff': 0.40, 'cap': 1.40, 'ticket': 9},
    'beauty':  {'margin': 0.34, 'var': 0.10, 'spoil': 0.0, 'staff': 0.60, 'cap': 1.15, 'ticket': 22},
    'service': {'margin': 0.30, 'var': 0.15, 'spoil': 0.0, 'staff': 0.60, 'cap': 1.15, 'ticket': 35},
    'venue':   {'margin': 0.28, 'var': 0.18, 'spoil': 0.0, 'staff': 0.40, 'cap': 1.25, 'ticket': 60},
    'farm':    {'margin': 0.26, 'var': 0.30, 'spoil': 0.0, 'staff': 0.50, 'cap': 1.20, 'ticket': 25},
    'online':  {'margin': 0.24, 'var': 0.35, 'spoil': 0.0, 'staff': 0.45, 'cap': 1.30, 'ticket': 40, 'reach': 1.3},
}
LEVERS_BY_KIND = {
    'food': ('price', 'stock'), 'shop': ('price', 'stock'), 'beauty': ('price', 'staff'), 'service': ('price', 'staff'),
    'venue': ('price', 'marketing'), 'farm': ('price', 'staff'), 'online': ('price', 'marketing'),
}
LEVERS = {
    'price': {'label': 'Price', 'options': (('low', 'Cheaper', '−10%'), ('usual', 'Usual', ''), ('high', 'Premium', '+10%'))},
    'staff': {'label': 'Staff', 'options': (('lean', 'Lean', 'you cover shifts'), ('usual', 'Usual', ''), ('extra', 'Extra hand', 'more wages'))},
    'stock': {'label': 'Stock', 'options': (('lean', 'Lean', 'less waste'), ('usual', 'Usual', ''), ('full', 'Stocked up', 'no sell-outs'))},
    'marketing': {'label': 'Marketing', 'options': (('none', 'None', ''), ('some', 'Some', 'posts & flyers'), ('push', 'Big push', 'paid ads'))},
}
DEFAULTS = {'price': 'usual', 'staff': 'usual', 'stock': 'usual', 'marketing': 'none'}
PRICE = {'low': 0.9, 'usual': 1.0, 'high': 1.1}
STAFF_CAP = {'lean': 0.8, 'usual': 1.0, 'extra': 1.3}
STAFF_WAGE = {'lean': 0.8, 'usual': 1.0, 'extra': 1.2}
STOCK = {'lean': 0.95, 'usual': 1.15, 'full': 1.45}          # stock bought, x a usual week's sales
# Marketing brings a number of extra customers (a share of a usual week), whatever the season, and costs a
# share of a usual week's sales. It pays when there's room for them; when you're full it's money for nothing.
MARKETING = {'none': (0.0, 0.0), 'some': (0.06, 0.035), 'push': (0.12, 0.075)}

SEASON = {   # Jan..Dec; each is scaled to average 1
    'food':    (0.92, 0.95, 0.98, 0.94, 0.94, 0.98, 1.03, 1.06, 1.00, 0.98, 1.00, 1.22),
    'shop':    (0.90, 0.93, 0.98, 0.97, 0.97, 0.98, 1.00, 1.03, 1.00, 0.98, 1.05, 1.24),
    'beauty':  (0.90, 0.95, 1.00, 0.96, 0.96, 1.00, 1.00, 1.06, 1.00, 0.97, 1.00, 1.20),
    'service': (0.97, 0.98, 1.00, 0.98, 0.98, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.06),
    'venue':   (0.88, 0.90, 0.95, 0.90, 0.92, 1.00, 1.08, 1.15, 1.03, 0.98, 0.98, 1.22),
    'farm':    (0.92, 0.92, 0.95, 1.00, 1.03, 1.06, 1.08, 1.08, 1.05, 1.00, 0.95, 0.96),
    'online':  (0.95, 0.95, 0.97, 0.97, 0.97, 0.97, 0.97, 1.00, 1.00, 1.03, 1.15, 1.08),
    'gym':     (1.25, 1.12, 1.00, 0.97, 0.97, 0.95, 0.90, 0.92, 1.00, 0.97, 0.97, 0.88),
}
# The local market: this month (known a little ahead: "word is it's slow") and this week (a surprise).
MONTH_MARKET = {'low': (0.94, 1.06), 'medium': (0.88, 1.12), 'high': (0.80, 1.20), 'very_high': (0.68, 1.32)}
WEEK_MARKET = (0.92, 1.08)

REP_START, REP_MIN, REP_MAX = 50.0, 5.0, 98.0
NO_REPLY_REP = -3
TEXT_OPEN_WEEKS = 4           # an owner text waits this many weeks of play for your answer (the next one queues behind it)
MAX_TEXTS_A_WEEK = 3          # one owner text a week per business, three at most
NO_REPEAT_TEXTS = 26          # a business doesn't get the same text twice in this many of its texts (if it has enough)
MAX_ON_CARD = 4
LEAN_SANITY, SANITY_FLOOR = -2, -6


class BusinessError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _now():
    return datetime.now(timezone.utc).isoformat()


def _money(x):
    return Decimal(str(x)).quantize(Decimal('0.01'))


def _month_index(week):
    return int(((int(week) - 1) % 52) * 12 / 52)


def season_key(kind, name):
    n = (name or '').lower()
    return 'gym' if ('gym' in n or 'fitness' in n) else kind


def season(key, week):
    s = SEASON[key]
    return s[_month_index(week)] / (sum(s) / 12)


def rep_factor(rep):
    return 0.8 + 0.4 * float(rep) / 100


def rep_label(rep):
    rep = float(rep)
    return 'Loved' if rep >= 80 else 'Well liked' if rep >= 65 else 'Steady' if rep >= 45 else 'Shaky' if rep >= 30 else 'Poor'


# --- the week's maths (pure) ------------------------------------------------------------------------

def week_math(kind, plan, drivers, rep, fx, fixed):
    """
    One week, in units of R0. plan: lever values; drivers: {'season', 'month', 'week'}; fx: this week's text
    effects {'demand', 'cap'} (as fractions). Returns every line of the week.
    """
    e = ECON[kind]
    levers = LEVERS_BY_KIND[kind]
    p = {k: plan.get(k, DEFAULTS[k]) if k in levers else DEFAULTS[k] for k in DEFAULTS}
    price = PRICE[p['price']]
    mkt_add, mkt_cost = MARKETING[p['marketing']]
    mkt_add *= e.get('reach', 1.0)          # online ads reach buyers more directly
    d = drivers['season'] * drivers['month'] * drivers['week'] * rep_factor(rep) * max(0.1, 1 + fx.get('demand', 0)) + mkt_add
    demand = max(0.0, d * price ** (-elasticity(kind)))
    cap = e['cap'] * STAFF_CAP[p['staff']] * max(0.3, 1 + fx.get('cap', 0))
    stock = STOCK[p['stock']] if 'stock' in levers else None
    sold = min(demand, cap, stock if stock is not None else cap)
    revenue = price * sold
    goods = e['var'] * sold
    waste = e['var'] * e['spoil'] * max(0.0, stock - sold) if stock is not None else 0.0
    wages = fixed * e['staff'] * STAFF_WAGE[p['staff']]
    overheads = fixed * (1 - e['staff'])
    profit = revenue - goods - waste - wages - overheads - mkt_cost
    return {'demand': demand, 'cap': cap, 'stock': stock, 'sold': sold, 'lost': max(0.0, demand - sold),
            'revenue': revenue, 'goods': goods, 'waste': waste, 'wages': wages, 'overheads': overheads,
            'marketing': mkt_cost, 'profit': profit, 'price': price}


def elasticity(kind):
    return 1 / (1 - ECON[kind]['var'])


def _quantiles(band, n):
    lo, hi = band
    return [lo + (hi - lo) * (i + 0.5) / n for i in range(n)]


@lru_cache(maxsize=None)
def fixed_costs(kind, skey, risk):
    """Fixed costs (wages, rent and the rest, in R0) that make a usual-plan year average the listed profit."""
    e = ECON[kind]
    total, n = 0.0, 0
    for m in range(12):
        week = int(m * 52 / 12) + 2
        for mm in _quantiles(MONTH_MARKET.get(risk, MONTH_MARKET['medium']), 7):
            for ww in _quantiles(WEEK_MARKET, 5):
                r = week_math(kind, DEFAULTS, {'season': season(skey, week), 'month': mm, 'week': ww}, REP_START, {}, 0.0)
                total += r['revenue'] - r['goods'] - r['waste'] - r['marketing']
                n += 1
    return total / n - e['margin']


def _shock(seed, band):
    return random.Random(seed).uniform(*band)


def drivers(uid, holding, week):
    hid = holding['id']
    return {
        'season': season(holding['season'], week),
        'month': _shock(f"{uid}:{hid}:m{(int(week) - 1) // 4}:biz", MONTH_MARKET.get(holding['risk'], MONTH_MARKET['medium'])),
        'week': _shock(f"{uid}:{hid}:w{week}:biz", WEEK_MARKET),
    }


# --- your businesses --------------------------------------------------------------------------------

def _catalog():
    """Every business for sale, by name (cached for a few minutes)."""
    def load():
        rows = supabase.table('assets').select('name, monthly_income, risk_level, category, image_url').eq('category', 'business').execute().data or []
        return {r['name']: r for r in rows}
    return cached('businesses', load, client=supabase)


def holdings(uid):
    """The businesses you own: [{id, name, kind, emoji, quantity, risk, p0 (a usual week's profit), ...}]."""
    catalog, rows = parallel(_catalog, lambda: supabase.table('user_assets').select('*').eq('user_id', str(uid)).execute().data or [])
    out = []
    for ua in rows:
        a = catalog.get(ua.get('name'))
        if not a:
            continue
        qty = Decimal(str(ua.get('quantity') or 1))
        monthly = Decimal(str(a.get('monthly_income') or 0)) * qty
        if monthly <= 0:
            continue
        kind = L.kind_of(ua['name'])
        out.append({
            'id': str(ua['id']), 'name': ua['name'], 'kind': kind, 'emoji': L.emoji_of(ua['name'], kind),
            'quantity': float(qty), 'risk': (a.get('risk_level') or 'medium').lower(), 'season': season_key(kind, ua['name']),
            'monthly': float(monthly), 'p0': float(monthly / WEEKS_PER_MONTH), 'image_url': a.get('image_url'),
            'months_held': int(ua.get('months_held') or 0),
        })
    return sorted(out, key=lambda h: -h['p0'])


def _runs(uid, holding_ids):
    if not holding_ids:
        return {}
    rows = supabase.table('business_runs').select('*').in_('user_asset_id', list(holding_ids)).execute().data or []
    return {str(r['user_asset_id']): r for r in rows}


def _new_run(uid, h, since_week):
    row = {'user_asset_id': h['id'], 'user_id': str(uid), 'plan': {}, 'reputation': REP_START, 'next_fx': {},
           'texts_used': [], 'since_week': int(since_week), 'updated_at': _now()}
    try:
        supabase.table('business_runs').insert(row).execute()
    except Exception as e:   # made at the same moment elsewhere: read that one
        if '23505' not in str(e) and 'duplicate' not in str(e).lower():
            raise
        return supabase.table('business_runs').select('*').eq('user_asset_id', h['id']).limit(1).execute().data[0]
    return row


def _ensure_runs(uid, hs, week, dealt=False, runs=None):
    """
    Each business's run, made on first sight. Bought this week: it opens next week (unless the card included it).
    runs: _runs(...), if already read.
    """
    runs = runs if runs is not None else _runs(uid, [h['id'] for h in hs])
    for h in hs:
        if h['id'] not in runs:
            since = week if (dealt or h['months_held'] > 0) else week + 1
            runs[h['id']] = _new_run(uid, h, since)
    return runs


def _update_run(hid, **fields):
    supabase.table('business_runs').update({**fields, 'updated_at': _now()}).eq('user_asset_id', hid).execute()


def plan_of(h, run):
    saved = (run or {}).get('plan') or {}
    return {k: saved.get(k, DEFAULTS[k]) for k in LEVERS_BY_KIND[h['kind']]}


def _r0(h):
    return h['p0'] / ECON[h['kind']]['margin']


def _customers0(h):
    """Customers in a usual week, and the usual sale."""
    r0 = _r0(h)
    c0 = max(12, min(2000, round(r0 / ECON[h['kind']]['ticket'])))
    return c0, r0 / c0


def break_even(h, plan):
    """Customers a week needed to cover the fixed costs, at this price."""
    e = ECON[h['kind']]
    fixed = fixed_costs(h['kind'], h['season'], h['risk'])
    p = {**DEFAULTS, **plan}
    price = PRICE[p['price']]
    costs = fixed * e['staff'] * STAFF_WAGE[p['staff']] + fixed * (1 - e['staff']) + MARKETING[p['marketing']][1]
    per_unit = price - e['var']
    c0, _ = _customers0(h)
    return round(costs / per_unit * c0) if per_unit > 0 else None


def _break_even_by(h):
    """Break-even for every setting of the card's two levers: {"low|lean": 120, ...} (the levers in card order)."""
    a, b = LEVERS_BY_KIND[h['kind']]
    return {f'{x}|{y}': break_even(h, {a: x, b: y})
            for x, _, _ in LEVERS[a]['options'] for y, _, _ in LEVERS[b]['options']}


def profit_range(name, risk, monthly):
    """
    What a bad and a great month make on the usual plan, from the same model that runs the weeks: the
    quietest season in a slow local month, and the busiest in a good one. (low, high) in $ a month.
    """
    kind = L.kind_of(name)
    skey = season_key(kind, name)
    risk = (risk or 'medium').lower()
    fixed = fixed_costs(kind, skey, risk)
    lo, hi = MONTH_MARKET.get(risk, MONTH_MARKET['medium'])
    seasons = [season(skey, int(m * 52 / 12) + 2) for m in range(12)]

    def month_at(s, market):
        units = week_math(kind, DEFAULTS, {'season': s, 'month': market, 'week': 1.0}, REP_START, {}, fixed)['profit']
        return float(monthly) * units / ECON[kind]['margin']

    return month_at(min(seasons), lo + (hi - lo) * 0.15), month_at(max(seasons), lo + (hi - lo) * 0.85)


# --- the outlook (what the card says about this week) ---------------------------------------------

def outlook(uid, h, week):
    dr = drivers(uid, h, week)
    expected = dr['season'] * dr['month']
    label, tone = (('Very busy', 'up') if expected >= 1.12 else ('Busy', 'up') if expected >= 1.04 else
                   ('Normal', 'flat') if expected >= 0.97 else ('A bit slow', 'down') if expected >= 0.9 else ('Quiet', 'down'))
    why = []
    m = _month_index(week)
    if dr['season'] >= 1.04 or dr['season'] <= 0.96:
        notes = L.GYM_NOTES if h['season'] == 'gym' else L.MONTH_NOTES
        why.append(notes.get(m) or ('busy season' if dr['season'] > 1 else 'quiet season'))
    if dr['month'] >= 1.05:
        why.append("word is it's a good month around here")
    elif dr['month'] <= 0.95:
        why.append("word is it's a slow month around here")
    return {'label': label, 'tone': tone, 'why': '; '.join(why) or 'an ordinary week', 'demand': round(expected, 3)}


# --- the card in the deck ----------------------------------------------------------------------------

def _lever_view(kind, plan):
    return [{'key': k, 'label': LEVERS[k]['label'], 'value': plan[k],
             'options': [{'key': o, 'label': lbl, 'hint': hint} for o, lbl, hint in LEVERS[k]['options']]}
            for k in LEVERS_BY_KIND[kind]]


def _last_week(hid):
    rows = supabase.table('business_weeks').select('*').eq('user_asset_id', hid).order('week', desc=True).limit(1).execute().data
    if not rows:
        return None
    r = rows[0]
    return {'week': r['week'], 'profit': float(r['profit']), 'revenue': float(r['revenue']), 'customers': int(r.get('customers') or 0),
            'lost': int(r.get('lost') or 0), 'causes': (r.get('causes') or [])[:3]}


def row_view(uid, h, run, week):
    plan = plan_of(h, run)
    c0, _ = _customers0(h)
    rep = float(run.get('reputation') or REP_START)
    title = h['name'] + (f" ×{int(h['quantity'])}" if h['quantity'] > 1 else '')
    return {
        'id': h['id'], 'name': title, 'emoji': h['emoji'], 'kind': h['kind'], 'kind_label': L.KINDS[h['kind']]['label'],
        'usual_profit': round(h['p0'], 2), 'customers': c0, 'break_even': break_even(h, plan),
        'break_even_by': _break_even_by(h),
        'reputation': {'score': round(rep), 'label': rep_label(rep)},
        'levers': _lever_view(h['kind'], plan), 'outlook': outlook(uid, h, week), 'last': _last_week(h['id']),
        'opens_next_week': int(run.get('since_week') or week) > week,
    }


def run_card(uid, week):
    """The "Run your businesses" card for this week's deck, or None without a business."""
    uid = str(uid)
    hs = holdings(uid)
    if not hs:
        return None
    runs = _ensure_runs(uid, hs, week, dealt=True)
    rows = [row_view(uid, h, runs[h['id']], week) for h in hs[:MAX_ON_CARD]]
    one = len(hs) == 1
    busy = [r for r in rows if r['outlook']['tone'] == 'up']
    quiet = [r for r in rows if r['outlook']['tone'] == 'down']
    teaser = (f"{busy[0]['emoji']} {busy[0]['outlook']['label']} week ahead" if busy else
              f"{quiet[0]['emoji']} {quiet[0]['outlook']['label']} week ahead" if quiet else 'An ordinary week ahead')
    keep = {'cash': 0, 'sanity': 0, 'income': 0}
    return {
        'kind': 'business', 'category': 'business', 'icon': '🏪', 'character': None,
        'title': f"Run your {hs[0]['name']}" if one else 'Run your businesses',
        'body': "Set this week's plan. Anything you don't touch runs like last week.",
        'teaser': teaser,
        'choices': [
            {'id': 'left', 'label': 'Same as last week', 'outcome': 'Same plan as last week. Doors open. 🔑', **keep},
            {'id': 'right', 'label': 'Open for the week', 'outcome': 'Plan set. Doors open. 🔑', **keep},
        ],
        'businesses': rows, 'more': max(0, len(hs) - MAX_ON_CARD),
    }


def apply_plan(uid, plans):
    """
    The card's plan: {holding id: {lever: value}}. Unknown businesses, levers and values are ignored.
    Returns the outcome line for the card.
    """
    uid = str(uid)
    plans = plans if isinstance(plans, dict) else {}
    hs = {h['id']: h for h in holdings(uid)}
    runs = _runs(uid, [hid for hid in plans if hid in hs])
    said = []
    for hid, wanted in plans.items():
        h, run = hs.get(hid), runs.get(hid)
        if not h or not run or not isinstance(wanted, dict):
            continue
        plan = plan_of(h, run)
        changed = []
        for k, v in wanted.items():
            if k in plan and v in {o for o, _, _ in LEVERS[k]['options']} and plan[k] != v:
                plan[k] = v
                changed.append(next(lbl for o, lbl, _ in LEVERS[k]['options'] if o == v).lower())
        if changed:
            _update_run(hid, plan=plan)
            said.append(f"{h['emoji']} {h['name']}: {', '.join(changed)}")
    return ('Plan set. ' + ' · '.join(said) + '. Doors open. 🔑') if said else 'Same plan as last week. Doors open. 🔑'


# --- the week ----------------------------------------------------------------------------------------

def _pop_fx(run):
    """This week's share of the queued text effects, and what's left for later weeks."""
    q = dict(run.get('next_fx') or {})
    now = {}
    for k in ('demand', 'cost', 'cap', 'share'):
        lst = list(q.get(k) or [])
        if lst:
            now[k] = float(lst[0])
            q[k] = lst[1:]
    return now, {k: v for k, v in q.items() if v}


def _cause_label(step, value, h, dr, plan, r):
    up = value >= 0
    if step == 'season':
        notes = L.GYM_NOTES if h['season'] == 'gym' else L.MONTH_NOTES
        return notes.get(_month_index(r['week'])) or ('busy season' if dr['season'] > 1 else 'quiet season')
    if step == 'market':
        return 'a busy week around here' if up else 'a slow week around here'
    if step == 'reputation':
        return 'your reputation' if up else 'a shaky reputation'
    if step == 'texts':
        return "what you said yes to this week" if up else "this week's surprises"
    v = plan.get(step)
    return {
        ('price', 'low'): 'your price cut', ('price', 'high'): 'your premium price',
        ('staff', 'lean'): 'running short-staffed', ('staff', 'extra'): 'the extra hand',
        ('stock', 'lean'): 'lean stock', ('stock', 'full'): 'stocking up',
        ('marketing', 'some'): 'your marketing', ('marketing', 'push'): 'the big marketing push',
    }.get((step, v), step)


def rep_after(plan, r, rep):
    """
    Reputation after a week: it drifts back toward average, and moves with how customers were treated.
    Turning people away hurts; a rushed, short-staffed week hurts; extra hands, fair prices and being
    seen around help; premium prices cost a little goodwill.
    """
    delta = (REP_START - rep) * 0.03
    lost_share = r['lost'] / r['demand'] if r['demand'] else 0
    if lost_share > 0.04:
        delta -= min(4.0, lost_share * 25)
    if plan.get('staff') == 'lean' and r['sold'] > 0.85 * r['cap']:
        delta -= 1.5
    delta += {'extra': 0.8}.get(plan.get('staff'), 0) + {'low': 0.6, 'high': -0.6}.get(plan.get('price'), 0) \
        + {'push': 0.5}.get(plan.get('marketing'), 0)
    return max(REP_MIN, min(REP_MAX, rep + delta))


def explain(h, plan, dr, rep, fx, fixed):
    """The week step by step from a neutral one: [(step, $)] that add up to the week's profit (in R0 units, then $)."""
    neutral = {'season': 1.0, 'month': 1.0, 'week': 1.0}
    steps = [('base', DEFAULTS, neutral, REP_START, {})]
    steps.append(('season', DEFAULTS, {**neutral, 'season': dr['season']}, REP_START, {}))
    steps.append(('market', DEFAULTS, dr, REP_START, {}))
    steps.append(('reputation', DEFAULTS, dr, rep, {}))
    steps.append(('texts', DEFAULTS, dr, rep, fx))
    applied = dict(DEFAULTS)
    for k in LEVERS_BY_KIND[h['kind']]:
        applied = {**applied, k: plan[k]}
        steps.append((k, dict(applied), dr, rep, fx))
    vals = [(name, week_math(h['kind'], p, d, r, f, fixed)['profit']) for name, p, d, r, f in steps]
    return vals[0][1], [(vals[i][0], vals[i][1] - vals[i - 1][1]) for i in range(1, len(vals))]


def _lapsed_texts(uid, before_week):
    """
    Owner texts nobody answered in TEXT_OPEN_WEEKS weeks of play.
    Queued ones (held) aren't timed: at most cast.MAX_HELD wait, and each gets its full time once it arrives.
    """
    return supabase.table('cast_messages').select('*').eq('user_id', str(uid)).eq('character', 'business') \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null') \
        .neq('held', True).lt('week', int(before_week) - TEXT_OPEN_WEEKS).execute().data or []


def _expire_texts(uid, before_week, lapsed=None):
    """
    Close the texts nobody answered in time. Opened and ignored: the business's reputation slips. Texts
    arrive one at a time, so the next queued one arrives as each lapses. lapsed: _lapsed_texts(...), if already read.
    """
    from app.game import cast
    for m in lapsed if lapsed is not None else _lapsed_texts(uid, before_week):
        supabase.table('cast_messages').update({'replied_with': '_none'}).eq('id', m['id']).execute()
        fx = ((m.get('replies') or [{}])[0].get('fx') or {})
        if fx.get('holding') and m.get('read_at'):
            _nudge_rep(fx['holding'], NO_REPLY_REP)
            cast.send(uid, 'business', f"⏰ {fx.get('who') or 'They'} waited for an answer that never came. Reputation {NO_REPLY_REP}.",
                      week=m.get('week'))
        cast.release_next(uid, 'business', week=int(before_week) - 1)


def _nudge_rep(hid, delta):
    rows = supabase.table('business_runs').select('reputation').eq('user_asset_id', hid).limit(1).execute().data
    if rows:
        rep = max(REP_MIN, min(REP_MAX, float(rows[0].get('reputation') or REP_START) + float(delta)))
        _update_run(hid, reputation=round(rep, 2))


def settle_week(uid, week):
    """
    The week you just played, for every business: customers, money, reputation. Pays the profit (or takes
    the loss). Returns the receipt lines [{label, detail, amount, sanity, causes, ...}] (empty without one).

    Read everything at once, work every business out, claim the week for all of them in one insert, then
    move the money: five businesses take about as long as one.
    """
    uid, week = str(uid), int(week)
    hs, runs, settled, lapsed = parallel(
        lambda: holdings(uid),
        lambda: _runs_of(uid),
        lambda: supabase.table('business_weeks').select('*').eq('user_id', uid).eq('week', week).execute().data or [],
        lambda: _lapsed_texts(uid, week),
    )
    if not hs:
        return []
    if lapsed:      # an ignored text costs reputation: this week is worked out with what's left of it
        _expire_texts(uid, week, lapsed)
        runs = _runs_of(uid)
    runs = _ensure_runs(uid, hs, week, runs=runs)
    done = {str(r['user_asset_id']): r for r in settled}
    # Running lean costs you sanity, but only down to SANITY_FLOOR a week in all: each line shows what it really took,
    # so the receipt's business lines add up to the change applied (a week settled earlier counts toward the floor).
    taken = sum(int(r.get('sanity') or 0) for r in done.values())
    todo = [h for h in hs if h['id'] not in done and int(runs[h['id']].get('since_week') or week) <= week]

    def work_out(h, spent):
        return _work_out(uid, h, runs[h['id']], week, room=min(0, SANITY_FLOOR - taken - spent))
    new, spent = [], 0          # [(holding, row, what's left of its next_fx)]
    for h in todo:
        row, rest = work_out(h, spent)
        spent += row['sanity']
        new.append((h, row, rest))
    if new and not _claim([row for _, row, _ in new]):
        # Another request got to some of them first: claim one at a time, and settle only those that are ours.
        new, spent = [], 0
        for h in todo:
            row, rest = work_out(h, spent)
            if _claim([row]):
                spent += row['sanity']
                new.append((h, row, rest))

    saving = [start(lambda h=h, row=row, rest=rest: _update_run(h['id'], reputation=row['reputation'], next_fx=rest)) for h, row, rest in new]
    if spent:
        saving.append(start(lambda: supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': spent}).execute()))
    unpaid = _move_money(uid, [(h, _money(row['profit'])) for h, row, _ in new])
    for s in saving:
        try:
            s.result()
        except Exception as e:
            logger.error(f'Saving the business week {week} of {uid} failed: {e}')

    done.update({h['id']: row for h, row, _ in new})
    lines = [_line(h, done[h['id']]) for h in hs if h['id'] in done]
    for line in lines:
        if line['id'] in unpaid:
            line.update(amount=0.0, detail="Something went wrong on our side: this week's money didn't move.")
    return lines


def _runs_of(uid):
    rows = supabase.table('business_runs').select('*').eq('user_id', str(uid)).execute().data or []
    return {str(r['user_asset_id']): r for r in rows}


def _claim(rows) -> bool:
    """Record these weeks, all or none. False: one was already settled (a retried request)."""
    try:
        supabase.table('business_weeks').insert(rows).execute()
        return True
    except Exception as e:
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            return False
        raise


def _move_money(uid, profits):
    """
    Pay each business's profit or take its loss, in order. Profits next to each other go together; a loss waits for
    everything before it, as it takes only what you have. Returns the ids whose money failed to move.
    """
    failed, paying = set(), []

    def arrive():
        for h, pay in paying:
            try:
                pay.result()
            except Exception as e:
                logger.error(f"Paying {h['name']} of {uid} failed: {e}")
                failed.add(h['id'])
        paying.clear()
    for h, profit in profits:
        reason = f"{h['name']}: this week"
        if profit > 0:
            paying.append((h, start(lambda p=profit, r=reason: BalanceService.add_balance(uid, p, r, category='business'))))
        elif profit < 0:
            arrive()
            try:
                if not BalanceService.try_subtract(uid, -profit, reason, category='business'):
                    take = min(-profit, BalanceService.get_current_balance(uid))
                    if take > 0:
                        BalanceService.subtract_balance(uid, take, reason, category='business')
            except Exception as e:
                logger.error(f"Taking the loss of {h['name']} from {uid} failed: {e}")
                failed.add(h['id'])
    arrive()
    return failed


def _work_out(uid, h, run, week, room=SANITY_FLOOR):
    """
    One business's week, on paper: (its business_weeks row, the effects left for later weeks). Nothing is saved.
    room: how much more sanity running lean may still cost this week (0 or less).
    """
    e = ECON[h['kind']]
    plan = plan_of(h, run)
    dr = drivers(uid, h, week)
    rep = float(run.get('reputation') or REP_START)
    fx, rest = _pop_fx(run)
    fixed = fixed_costs(h['kind'], h['season'], h['risk'])
    r = week_math(h['kind'], plan, dr, rep, fx, fixed)
    r0 = _r0(h)
    text_cost = fx.get('cost', 0.0) * h['p0']
    profit = _money(r['profit'] * r0 - text_cost)
    # A partner's cut (an investor bought a share of the profits): only of a profit, never of a loss.
    share = min(0.9, max(0.0, fx.get('share', 0.0)))
    partner_cut = _money(profit * Decimal(str(share))) if share and profit > 0 else Decimal('0')
    profit -= partner_cut

    base, steps = explain(h, plan, dr, rep, fx, fixed)
    causes = []
    for step, units in steps:
        amount = units * r0 - (text_cost if step == 'texts' else 0)
        causes.append({'key': step, 'label': _cause_label(step, amount, h, dr, plan, {'week': week}), 'amount': round(amount, 2)})
    if partner_cut:
        causes.append({'key': 'share', 'label': f"your investor's {round(share * 100)}% share", 'amount': -float(partner_cut)})
    c0, _ = _customers0(h)
    lost = round(r['lost'] * c0)
    if lost and r['lost'] > 0.02:
        causes.append({'key': 'lost', 'label': f"{lost} customer{'s' if lost != 1 else ''} turned away "
                                               f"({'sold out' if r['stock'] is not None and r['sold'] >= r['stock'] - 1e-9 else 'no room for them'})",
                       'amount': 0, 'fact': True})
    if r['waste'] * r0 >= 1:
        causes.append({'key': 'waste', 'label': f"${r['waste'] * r0:,.0f} of stock went to waste", 'amount': 0, 'fact': True})
    floor = max(1.0, 0.04 * h['p0'])
    shown = sorted([c for c in causes if c.get('fact') or abs(c['amount']) >= floor], key=lambda c: (c.get('fact', False), -abs(c['amount'])))

    new_rep = round(rep_after(plan, r, rep), 2)
    sanity = max(LEAN_SANITY, room) if plan.get('staff') == 'lean' else 0

    row = {
        'user_asset_id': h['id'], 'user_id': uid, 'week': week, 'name': h['name'],
        'revenue': float(_money(r['revenue'] * r0)), 'goods': float(_money(r['goods'] * r0)), 'waste': float(_money(r['waste'] * r0)),
        'wages': float(_money(r['wages'] * r0)), 'overheads': float(_money(r['overheads'] * r0)),
        'marketing': float(_money(r['marketing'] * r0)), 'events': float(_money(text_cost) + partner_cut), 'profit': float(profit),
        'customers': round(r['sold'] * c0), 'lost': lost, 'causes': shown, 'plan': plan,
        'reputation': new_rep, 'sanity': sanity, 'outlook': outlook(uid, h, week)['label'],
    }
    return row, rest


def _line(h, row):
    causes = row.get('causes') or []
    money = [c for c in causes if not c.get('fact')][:2]
    detail = ' · '.join(f"{c['label']} {'+' if c['amount'] >= 0 else '−'}${abs(c['amount']):,.0f}" for c in money)
    facts = [c['label'] for c in causes if c.get('fact')]
    if not detail:
        detail = f"{row.get('customers', 0)} customers · a usual week"
    return {'id': h['id'], 'label': f"{h['emoji']} {row.get('name') or h['name']}", 'detail': detail, 'facts': facts,
            'amount': float(row['profit']), 'sanity': int(row.get('sanity') or 0), 'causes': causes,
            'revenue': float(row['revenue']), 'customers': int(row.get('customers') or 0), 'reputation': rep_label(row.get('reputation') or REP_START)}


# --- owner texts ---------------------------------------------------------------------------------------

def _who(h, who):
    if who == 'staff':
        name = L.STAFF[int(random.Random(h['id']).random() * len(L.STAFF))]
        return name, f"{name}, your {L.KINDS[h['kind']]['role']}"
    return None, {'customer': 'a customer', 'supplier': 'your supplier', 'neighbour': 'a neighbour',
                  'official': 'the county inspector', 'landlord': 'your landlord', 'client': 'a client'}.get(who, who)


def _fits(text, kind):
    kinds = text[1]
    return kinds == 'any' or kind in kinds


def _scaled(x, p0):
    v = float(x) * p0
    return 0 if not x else int(math.copysign(max(1, round(abs(v))), v))


def after_week(uid, week):
    """One owner text per business about next week (three at most), sent at the end of this one. Returns how many."""
    from app.game import cast
    uid, week = str(uid), int(week)
    hs = holdings(uid)
    if not hs:
        return 0
    runs = _ensure_runs(uid, hs, week)
    rng = random.Random(f'{uid}:{week}:biztexts')
    order = hs if len(hs) <= MAX_TEXTS_A_WEEK else rng.sample(hs, MAX_TEXTS_A_WEEK)
    sent = 0
    for h in order:
        run = runs[h['id']]
        used = list(run.get('texts_used') or [])
        fitting = [t for t in L.TEXTS if _fits(t, h['kind'])]
        n = min(NO_REPEAT_TEXTS, max(0, len(fitting) - 3))
        recent = set(used[-n:]) if n else set()    # (used[-0:] would be all of them)
        options = [t for t in fitting if t[0] not in recent]
        if not options:
            continue
        key, _kinds, who, body, replies = rng.choice(options)
        staff, who_label = _who(h, who)
        fill = {'staff': staff or 'your team', 'biz': h['name']}
        head = f"{h['emoji']} {h['name']} · {who_label}"
        opts = []
        for i, r in enumerate(replies):
            opts.append({'id': 'ab'[i], 'label': r['label'], 'response': (r['response'] or '').format(**fill) or None,
                         'rel': 0, 'sanity': r['sanity'], 'cash': _scaled(r['cash'], h['p0']),
                         'fx': dict(r['fx'], holding=h['id'], p0=round(h['p0'], 2), who=who_label)})
        msg = cast.send(uid, 'business', f"{head}\n{body.format(**fill)}", week=week, replies=opts,
                        push_due_at=datetime.now(timezone.utc) + cast.PUSH_DELAY)
        if msg is None:
            continue
        used.append(key)
        run['texts_used'] = used[-40:]
        _update_run(h['id'], texts_used=used[-40:])
        sent += 1
    return sent


def _queue(q, key, value):
    vals = value if isinstance(value, list) else [value]
    cur = q.get(key) or []
    cur = list(cur) if isinstance(cur, list) else [cur]
    for i, v in enumerate(vals):
        if i < len(cur):
            cur[i] = round(float(cur[i]) + float(v), 4)
        else:
            cur.append(float(v))
    q[key] = cur


def apply_reply(uid, msg, option):
    """A reply to an owner text (cast.reply calls this after paying the reply's own cash and sanity)."""
    from app.game import cast
    uid = str(uid)
    fx = dict(option.get('fx') or {})
    hid = fx.pop('holding', None)
    p0 = float(fx.pop('p0', 0) or 0)
    who = fx.pop('who', None) or 'They'
    lesson = fx.pop('lesson', None)
    say, chance_cash = None, 0.0
    chance = fx.pop('chance', None)
    if chance:   # the gamble lands one way or the other (seeded: replaying a reply can't reroll it)
        rng = random.Random(f"{uid}:{msg.get('id')}:{option.get('id')}:chance")
        outcome = dict(chance['yes'] if rng.random() < chance['p'] else chance['no'])
        say = outcome.pop('say', None)
        for k, v in outcome.items():
            if k in ('demand', 'cost', 'cap'):
                _queue(fx, k, v)
            elif k == 'rep':
                fx['rep'] = float(fx.get('rep') or 0) + float(v)
            elif k == 'cash':
                chance_cash = float(v)
    if not hid:
        return
    rows = supabase.table('business_runs').select('*').eq('user_asset_id', hid).eq('user_id', uid).limit(1).execute().data
    if not rows:
        return   # sold since
    run = rows[0]
    upd = {}
    if fx.get('rep'):
        upd['reputation'] = round(max(REP_MIN, min(REP_MAX, float(run.get('reputation') or REP_START) + float(fx['rep']))), 2)
    q = dict(run.get('next_fx') or {})
    for k in ('demand', 'cost', 'cap'):
        if fx.get(k):
            _queue(q, k, fx[k])
    if q != (run.get('next_fx') or {}):
        upd['next_fx'] = q
    if upd:
        _update_run(hid, **upd)
    cash = _scaled(chance_cash, p0)   # the reply's own cash was paid by cast.reply; this is the gamble's
    if cash > 0:
        BalanceService.add_balance(uid, Decimal(cash), f'{who}: business', category='business')
    elif cash < 0:
        take = min(Decimal(-cash), BalanceService.get_current_balance(uid))
        if take > 0:
            BalanceService.subtract_balance(uid, take, f'{who}: business', category='business')
    if say:
        cast.send(uid, 'business', f"{who[0].upper() + who[1:]}: {say}", week=msg.get('week'))
    if lesson:
        cast.send(uid, 'business', f"💡 Owner tip: {lesson}", week=msg.get('week'))


# --- life events (story.py "biz" steps) -----------------------------------------------------------

def summary(uid):
    """For the deck: your biggest business {id, name, kind, months (owned, in paydays)}, or None."""
    hs = holdings(uid)
    return {'id': hs[0]['id'], 'name': hs[0]['name'], 'kind': hs[0]['kind'], 'months': hs[0]['months_held']} if hs else None


def apply_event(uid, step, chips):
    """
    A life event's change to your (biggest) business: reputation now, customers or capacity for the next
    weeks, or money in weeks of its usual profit. Returns that money (story.py pays it), 0 otherwise.
    """
    hs = holdings(uid)
    if not hs:
        return 0
    h = hs[0]
    run = _ensure_runs(uid, [h], 0)[h['id']]
    if step.get('rep'):
        rep = max(REP_MIN, min(REP_MAX, float(run.get('reputation') or REP_START) + int(step['rep'])))
        _update_run(h['id'], reputation=round(rep, 2))
        chips.append({'area': 'business', 'text': f"{h['emoji']} Reputation {int(step['rep']):+d}", 'tone': 'good' if step['rep'] > 0 else 'bad'})
    for key in ('demand', 'cap', 'cost', 'share'):
        if step.get(key):
            weeks = max(1, int(step.get('w') or 1))
            q = dict(run.get('next_fx') or {})
            _queue(q, key, [float(step[key])] * weeks)
            _update_run(h['id'], next_fx=q)
            pct, span = int(round(step[key] * 100)), f"{weeks} week{'s' if weeks != 1 else ''}"
            text = {'demand': f"{pct:+d}% customers, {span}", 'cap': f"{pct:+d}% capacity, {span}",
                    'cost': f"Costs {'up' if pct > 0 else 'down'} {abs(pct)}% of a usual week's profit, {span}",
                    'share': f"Your investor takes {pct}% of the profit, {span}"}[key]
            good = step[key] > 0 if key in ('demand', 'cap') else step[key] < 0
            chips.append({'area': 'business', 'text': f"{h['emoji']} {text}", 'tone': 'good' if good else 'bad'})
    if step.get('cash'):
        return _scaled(step['cash'], h['p0'])
    return 0


# --- payday -------------------------------------------------------------------------------------------

def for_month(uid, week):
    """The month's statement: [(label, note)], a line per business (the money was paid week by week)."""
    uid, week = str(uid), int(week)
    rows = supabase.table('business_weeks').select('*').eq('user_id', uid).gte('week', week - 3).lte('week', week).execute().data or []
    if not rows:
        return []
    by, out = {}, []
    for r in rows:
        by.setdefault(str(r['user_asset_id']), []).append(r)
    hs = {h['id']: h for h in holdings(uid)}
    for hid, weeks in by.items():
        h = hs.get(hid)
        if not h:
            continue
        profit = sum(Decimal(str(r['profit'])) for r in weeks)
        customers = sum(int(r.get('customers') or 0) for r in weeks)
        lost = sum(int(r.get('lost') or 0) for r in weeks)
        last = max(weeks, key=lambda r: int(r['week']))
        usual = _money(Decimal(str(h['p0'])) * len(weeks))
        note = (f"${profit:,.0f} profit over {len(weeks)} week{'s' if len(weeks) != 1 else ''} (usual ~${usual:,.0f}) · "
                f"{customers:,} customers" + (f", {lost:,} turned away" if lost else '') + f" · {rep_label(last.get('reputation') or REP_START)}")
        out.append((f"{h['emoji']} {h['name']} this month", note))
    return out


def month(uid, summ, week, known=None):
    """Payday: the businesses' lines on the month's statement. known: for_month(uid, week), if already read."""
    for label, note in known if known is not None else for_month(uid, week):
        summ.note(label, note)
