"""
Growing a business (business.py runs its weeks; the words are in business_stories.py).

  Does running it pay?  Every week is also worked out "left alone": the same luck, usual settings, no texts
                        answered, no worker, manager or rival. The difference is what running it earned you.
  Your best worker      has a name, a story and a mood. A happy one brings customers in, an unhappy one leaves.
  Growth goals          run it a while -> hire a manager -> open a second and third branch -> sell it for more
                        than its parts.
  A local rival         turns up once you're really running the place. Wear it down or buy it out.

Everything is in business_runs.growth, one dict per business:
    star     {name, persona, mood 0-100, beat (how far their story is), next (week of the next part)}
    raise    extra pay given so far, in weeks of usual profit a week
    manager  {name, since, star: it's your best worker, runs: you handed the place over to them}
             runs: no weekly card and no everyday texts, only the big moments, for more pay (RUNS_WAGE).
    hands    the week it last changed hands (you to a manager running it alone, or back); hands_before: the time before
    branches [week each opened]              absorbed  how many rivals you bought
    rival    {name, strength 0-100, since, next}   rival_next  no new rival before this week   moves  what they've tried
    active   the last week you changed a plan or answered a text
    manual   a week you set the plan yourself, over the manager's
    alone_rep  the reputation it would have if left alone       reply_cash  see business_weeks.replies
Money is in "weeks of usual profit" (p0) unless it says $.
"""
import copy
import logging
import random
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache

from app import supabase
from app.game import business_lines as L
from app.game import business_stories as W
from app.services.balance_service import BalanceService

logger = logging.getLogger(__name__)

MOOD_START, MOOD_PULL = 55, 0.06      # a worker at mood 100 brings 6% more customers, at 0 loses 6%
MANAGER_WAGE, MANAGER_DEMAND = 0.06, 0.06
RUNS_WAGE = 0.10                      # their pay while they run it alone: a good owner still makes more
MANAGER_FEE, PROMOTE_FEE = 3.0, 1.0   # one-off, in weeks of usual profit: found outside, or your best worker
MANAGER_WEEKS, MANAGER_REP = 8, 50
BRANCH_SHARE, BRANCH_COST = 0.6, 0.5  # adds 60% of the first shop's profit for half its price
BRANCH_MAX, BRANCH_REP, BRANCH_BUILD = 2, 58, 3
BRANCH_WAIT = 12                      # weeks after the manager (or the last branch)
SELL_REP, SELL_AFTER, SELL_MAX = 62, 12, 1.30
RIVAL_FROM, RIVAL_CHANCE, RIVAL_STAYS = 10, 0.10, 26
RIVAL_START, RIVAL_PULL = 55, (0.02, 0.06)
RIVAL_BUY_AT, RIVAL_COST, RIVAL_SHARE, RIVAL_MAX = 45, 0.12, 0.10, 2
ACTIVE_WEEKS = 8
QUIET_WITH_MANAGER = 0.5              # a manager deals with half the everyday texts
TRACK_WEEKS = 12                      # the comparison covers this many weeks at most
ENOUGH_WEEKS = 4                      # ...and says nothing before this many


def of(run) -> dict:
    return copy.deepcopy((run or {}).get('growth') or {})


def change(uid, hid, fn, attempts=6, **fields):
    """
    Re-read a business's growth, apply fn(growth, run) (return False to skip) and save; again if something else saved
    first. fields: other columns to save with it. Returns the run as saved, or None.
    """
    for _ in range(attempts):
        rows = supabase.table('business_runs').select('*').eq('user_asset_id', str(hid)).eq('user_id', str(uid)).limit(1).execute().data
        if not rows:
            return None
        run = rows[0]
        g = of(run)
        if fn(g, run) is False:
            return None
        saved = supabase.table('business_runs').update({**fields, 'growth': g, 'updated_at': datetime.now(timezone.utc).isoformat()}) \
            .eq('user_asset_id', str(hid)).eq('updated_at', run.get('updated_at')).execute().data
        if saved:
            return {**run, **fields, 'growth': g}
    raise RuntimeError(f'Could not save the growth of business {hid}')


# --- what it does to a week --------------------------------------------------------------------------

def scale(g, week=None) -> float:
    """How much bigger than when you bought it. A new branch counts once it's open; week=None counts them all."""
    opened = [b for b in g.get('branches') or [] if week is None or int(week) >= int(b) + BRANCH_BUILD]
    return 1 + BRANCH_SHARE * len(opened) + RIVAL_SHARE * int(g.get('absorbed') or 0)


def opens_in(g, week) -> bool:
    """A new branch opens this very week."""
    return any(int(b) + BRANCH_BUILD == int(week) for b in g.get('branches') or [])


def rival_pull(rival) -> float:
    lo, hi = RIVAL_PULL
    return lo + hi * float(rival.get('strength') or 0) / 100


def runs_alone(g) -> str | None:
    """The manager's name if you've handed this business over to them."""
    m = (g or {}).get('manager') or {}
    return m.get('name') if m.get('runs') else None


def manager_wage(g) -> float:
    return RUNS_WAGE if runs_alone(g) else MANAGER_WAGE


def effects(g) -> list:
    """[(step, change in customers, weekly cost in p0)] on top of the plan: your worker, manager and rival."""
    out = []
    star = g.get('star') or {}
    if star or g.get('raise'):
        out.append(('star', (float(star.get('mood', 50)) - 50) / 50 * MOOD_PULL if star else 0.0, float(g.get('raise') or 0)))
    if g.get('manager'):
        out.append(('manager', MANAGER_DEMAND, manager_wage(g)))
    if g.get('rival'):
        out.append(('rival', -rival_pull(g['rival']), 0.0))
    return out


def best_plan(kind, look, rep, fixed) -> dict:
    """The plan a good manager picks from what the card shows: this week's profit, with an eye on reputation."""
    from app.game import business as B
    return dict(_best(kind, round(look, 2), round(float(rep) / 5) * 5, round(fixed, 4)))


@lru_cache(maxsize=4096)
def _best(kind, look, rep, fixed):
    from app.game import business as B
    care = 0.004 * (1 - B.ECON[kind]['var']) * 20
    weeks = B._quantiles(B.WEEK_MARKET, 5)

    def worth(plan):
        total = 0.0
        for w in weeks:
            r = B.week_math(kind, plan, {'season': look, 'month': 1, 'week': w}, rep, {}, fixed)
            total += r['profit'] + (B.rep_after(plan, r, rep) - B.rep_after(B.DEFAULTS, r, rep)) * care
        return total
    return tuple(max(plans(kind), key=worth).items())


def plans(kind):
    from app.game import business as B
    a, b = B.LEVERS_BY_KIND[kind]
    return [{a: x, b: y} for x, _, _ in B.LEVERS[a]['options'] for y, _, _ in B.LEVERS[b]['options']]


@lru_cache(maxsize=None)
def usual_gain(kind, skey, risk, manager=False) -> float:
    """
    What a well-planned year makes, as a multiple of the same year left alone (with a manager: after their pay). A few
    made-up years, reputation and all, before any texts.
    """
    from app.game import business as B
    fixed, total, alone = B.fixed_costs(kind, skey, risk), 0.0, 0.0
    fx = {'demand': MANAGER_DEMAND} if manager else {}
    for year in range(5):
        h = {'id': f'example{year}', 'kind': kind, 'season': skey, 'risk': risk}
        rep = rep_alone = B.REP_START
        for week in range(1, 53):
            dr = B.drivers('example', h, week)
            r = B.week_math(kind, B.DEFAULTS, dr, rep_alone, {}, fixed)
            rep_alone, alone = B.rep_after(B.DEFAULTS, r, rep_alone), alone + r['profit']
            plan = best_plan(kind, dr['season'] * dr['month'] * (1 + fx.get('demand', 0)), rep, fixed)
            r = B.week_math(kind, plan, dr, rep, fx, fixed)
            rep, total = B.rep_after(plan, r, rep), total + r['profit']
    return total / alone - (MANAGER_WAGE if manager else 0)


def left_alone(h, dr, g, fixed):
    """The same week if nobody had run it: ($ profit, the reputation it would have now)."""
    from app.game import business as B
    rep = float(g.get('alone_rep') or B.REP_START)
    r = B.week_math(h['kind'], B.DEFAULTS, dr, rep, {}, fixed)
    return r['profit'] * B._r0(h), B.rep_after(B.DEFAULTS, r, rep)


# --- does running it pay? -----------------------------------------------------------------------------

def _change_hands(g, week):
    """Whoever runs it now is judged on their own weeks. Changed and changed back in one week: nothing happened."""
    if g.get('hands') == int(week):
        g['hands'] = g.pop('hands_before', None)
    else:
        g['hands_before'], g['hands'] = g.get('hands'), int(week)


def own_weeks(g, weeks) -> list:
    """The weeks run by whoever runs it now, oldest first: what the comparison covers."""
    return sorted((r for r in weeks if r.get('left_alone') is not None and int(r['week']) >= int(g.get('hands') or 0)),
                  key=lambda r: int(r['week']))[-TRACK_WEEKS:]


def compare(h, weeks, g=None) -> dict:
    """
    `weeks`: this business's business_weeks rows. What you made against what it would have made left alone.
    g: its growth. Handed over to a manager, it's about them.
    """
    runner, rows = runs_alone(g), own_weeks(g or {}, weeks)
    n = len(rows)
    you = sum(float(r['profit']) + float(r.get('replies') or 0) for r in rows)
    alone = sum(float(r['left_alone']) for r in rows)
    diff = you - alone
    share = diff / (h['p0'] * n) if n else 0.0
    managed = usual_gain(h['kind'], h['season'], h['risk'], True)
    good = managed - (RUNS_WAGE - MANAGER_WAGE) if runner else usual_gain(h['kind'], h['season'], h['risk'])
    out = {
        'weeks': n, 'you': round(you, 2), 'alone': round(alone, 2), 'diff': round(diff, 2), 'pct': round(share * 100),
        'sanity': sum(int(r.get('sanity') or 0) for r in rows),
        'estimate': {'alone': round(h['p0'], 2), 'you': round(h['p0'] * good, 2),
                     'manager': round(h['p0'] * managed, 2)},
    }
    if n < ENOUGH_WEEKS:
        out.update(state='early', verdict=f"{runner} makes about {usd(h['p0'] * (good - 1))} a week more than leaving it alone, after their pay. "
                                          f"The real result shows after {ENOUGH_WEEKS} weeks." if runner else
                                          f"A good plan makes about {usd(h['p0'] * (good - 1))} a week more than leaving it alone, before your answers to texts. "
                                          f"Your own result shows after {ENOUGH_WEEKS} weeks.")
    elif share >= 0.02:
        out.update(state='better', verdict=f"{f'Leaving it to {runner}' if runner else 'Running it yourself'} pays: {usd(diff)} more than leaving it alone over {n} weeks.")
    elif share <= -0.02:
        out.update(state='worse', verdict=f"Leaving it alone would have made {usd(-diff)} more over {n} weeks. {'Try setting the plan yourself.' if runner else 'Try the usual settings.'}")
    else:
        out.update(state='same', verdict=f"About the same as leaving it alone over {n} weeks.")
    return out


def usd(x):
    x = abs(float(x))
    return f'${x:,.0f}' if x >= 10 else f'${x:,.2f}'


# --- the goals ------------------------------------------------------------------------------------------

def _need(text, done, now=None):
    return {'text': text, 'done': bool(done), **({'now': now} if now is not None and not done else {})}


def branch_price(h) -> float:
    return round(BRANCH_COST * h['price'], 2)


def rival_price(h) -> float:
    return round(RIVAL_COST * h['price'], 2)


def manager_fee(h, g) -> float:
    return round((PROMOTE_FEE if (g.get('star') or {}).get('mood', 0) >= 50 else MANAGER_FEE) * h['p0'], 2)


def premium(g, rep, week) -> float:
    """What a buyer pays, as a multiple of its value. 1 until it runs without you and a branch has proved itself."""
    if not all(n['done'] for n in _sell_needs(g, rep, week)):
        return 1.0
    return round(min(SELL_MAX, 1.05 + 0.07 * len(g['branches']) + max(0.0, float(rep) - SELL_REP) * 0.004), 3)


def of_player(uid) -> dict:
    """{business id: (how much bigger than when you bought it, what a buyer pays as a multiple of its value)}."""
    from app.game import business as B
    rows = supabase.table('business_runs').select('*').eq('user_id', str(uid)).execute().data or []
    rows = [r for r in rows if r.get('growth')]
    if not rows:
        return {}
    week = B.clock_week(uid)
    return {str(r['user_asset_id']): (scale(of(r), week), premium(of(r), r.get('reputation') or B.REP_START, week)) for r in rows}


def _sell_needs(g, rep, week):
    ready = [b for b in g.get('branches') or [] if int(week) - int(b) >= SELL_AFTER]
    return [_need('A manager who runs it', g.get('manager')),
            _need(f'A second branch, {SELL_AFTER} weeks old', ready and len(ready) == len(g.get('branches') or [])),
            _need(f'Reputation {SELL_REP}', float(rep) >= SELL_REP, round(float(rep)))]


def goals(h, run, week) -> list:
    """The ladder, in order: [{key, title, why, done, needs, cost, ready}]."""
    from app.game import business as B
    g, rep = of(run), float(run.get('reputation') or B.REP_START)
    open_for = max(0, int(week) - int(run.get('since_week') or week))
    manager, branches = g.get('manager'), g.get('branches') or []
    last = max([int(b) for b in branches] + [int((manager or {}).get('since') or 0)])
    star = g.get('star') or {}
    promote = star.get('mood', 0) >= 50
    gain = h['p0'] * (usual_gain(h['kind'], h['season'], h['risk'], True) - 1)
    per_branch = h['base_p0'] * BRANCH_SHARE
    ladder = [{
        'key': 'manager', 'title': 'Hire a manager', 'done': bool(manager), 'cost': manager_fee(h, g),
        'why': f"Sets the plan each week and handles half the texts. About {usd(gain)} a week more than leaving it alone, after their pay."
               + (f" {star['name']} is ready for it." if promote else ''),
        'needs': [_need(f'Open for {MANAGER_WEEKS} weeks', open_for >= MANAGER_WEEKS, open_for),
                  _need(f'Reputation {MANAGER_REP}', rep >= MANAGER_REP, round(rep))],
    }]
    for i, title in enumerate(('Open a second branch', 'Open a third branch')[:BRANCH_MAX]):
        ladder.append({
            'key': 'branch', 'title': title, 'done': len(branches) > i, 'cost': branch_price(h),
            'why': f"About {usd(per_branch)} a week more, once it opens in {BRANCH_BUILD} weeks. "
                   f"Pays for itself in about {max(1, round(branch_price(h) / per_branch / 52 * 10) / 10):g} game years, and the business is worth more.",
            'needs': [_need('A manager', manager), *([_need('A second branch', branches)] if i else []),
                      _need(f'Reputation {BRANCH_REP}', rep >= BRANCH_REP, round(rep)),
                      _need(f'{BRANCH_WAIT} weeks since the last step', bool(manager) and int(week) - last >= BRANCH_WAIT, max(0, int(week) - last) if manager else 0)],
        })
    ladder.append({
        'key': 'sell', 'title': 'Sell it for more than its parts', 'done': False, 'cost': 0,
        'why': 'A business that runs without its owner is worth more: up to 30% above its value.',
        'needs': _sell_needs(g, rep, week), 'offer': round(h['value'] * premium(g, rep, week), 2), 'value': round(h['value'], 2),
    })
    for step in ladder:
        step['ready'] = not step['done'] and all(n['done'] for n in step['needs'])
    return ladder


def _refuse(code, message, status=400):
    from app.game import business as B
    raise B.BusinessError(code, message, status)


def _find(uid, hid):
    from app.game import business as B
    h = next((h for h in B.holdings(uid) if h['id'] == str(hid)), None)
    if not h:
        _refuse('NOT_FOUND', "You don't own that business any more.", 404)
    week = B.clock_week(uid)
    run = B._ensure_runs(uid, [h], week)[h['id']]
    return h, run, week


def _pay(uid, h, cost, reason, fn):
    """Take the money, then make the change; the money goes back if somebody else got there first."""
    if cost > 0 and not BalanceService.try_subtract(uid, Decimal(str(cost)), f"{h['name']}: {reason}", category='business'):
        _refuse('INSUFFICIENT_FUNDS', f'You need {usd(cost)} for that.')
    try:
        done = change(uid, h['id'], fn)
    except Exception:
        if cost > 0:
            BalanceService.add_balance(uid, Decimal(str(cost)), f"{h['name']}: {reason}, returned", category='business')
        raise
    if not done:
        if cost > 0:
            BalanceService.add_balance(uid, Decimal(str(cost)), f"{h['name']}: {reason}, returned", category='business')
        _refuse('CONFLICT', 'That changed while you were deciding. Have another look.', 409)
    return done


def _step(h, run, week, key):
    step = next((s for s in goals(h, run, week) if s['key'] == key and not s['done']), None)
    if not step:
        _refuse('ALREADY_DONE', "You've already done that.", 409)
    if not step['ready']:
        missing = next(n['text'] for n in step['needs'] if not n['done'])
        _refuse('NOT_READY', f'Not yet. First: {missing}.')
    return step


def hire_manager(uid, hid):
    h, run, week = _find(uid, hid)
    step = _step(h, run, week, 'manager')

    def fn(g, _run):
        if g.get('manager'):
            return False
        make_manager(g, h, week)
    _pay(uid, h, step['cost'], 'a manager', fn)
    redeal(uid, week)
    return state(uid)


def redeal(uid, week=None):
    """Something about your businesses changed: this week's card, if it's still to play, shows it. week: the clock's."""
    try:
        from app.game import business as B, week_service
        week_service.refresh_business_card(uid, B.clock_week(uid) if week is None else week)
    except Exception as e:      # the card is only out of date until next week
        logger.error(f'Refreshing the business card of {uid} failed: {e}')


def make_manager(g, h, week, promote=False):
    star = g.get('star') or {}
    if star and (promote or star.get('mood', 0) >= 50):
        g['manager'] = {'name': star['name'], 'since': int(week), 'star': True}
    else:
        g['manager'] = {'name': _new_name(g, h, week), 'since': int(week), 'star': False}


def let_manager_go(uid, hid):
    h, _run, week = _find(uid, hid)

    def fn(g, _r):
        if not g.get('manager'):
            return False
        gone = g.pop('manager')
        if gone.get('runs'):
            _change_hands(g, week)
        if gone.get('star') and g.get('star'):
            leave(g, week)          # their raises stop too
        else:
            g['gone'] = (g.get('gone') or [])[-10:] + [gone['name']]
    _pay(uid, h, 0, 'a manager', fn)
    redeal(uid, week)
    return state(uid)


def hand_over(uid, hid, on):
    """
    Let the manager run it alone, or take it back. Alone: no weekly card, no everyday texts, more pay.
    A card already dealt this week stays (it's the last one); taken back, the business is on the next card.
    """
    h, _run, week = _find(uid, hid)
    if not isinstance(on, bool):
        _refuse('VALIDATION_ERROR', 'Say whether they run it or you do.')

    def fn(g, _r):
        if not g.get('manager'):
            return False
        if bool(g['manager'].get('runs')) != on:
            _change_hands(g, week)
        g['manager']['runs'] = on
    if not change(uid, hid, fn):
        _refuse('CONFLICT', "It doesn't have a manager any more. Have another look.", 409)
    if on:
        try:        # the everyday questions still open are theirs to deal with now
            from app.game import business as B
            B.close_texts(uid, hid, everyday=True)
        except Exception as e:
            logger.error(f'Closing the everyday texts of business {hid} failed: {e}')
    redeal(uid, week)
    return state(uid)


def _add_value(uid, h, cost):
    """What you built is part of what it's worth, and of what you paid."""
    for _ in range(4):
        rows = supabase.table('user_assets').select('*').eq('id', h['id']).limit(1).execute().data
        if not rows:
            return
        ua = rows[0]
        qty = float(ua.get('quantity') or 1)
        if supabase.table('user_assets').update({'value': round(float(ua.get('value') or 0) + cost, 2),
                                                 'purchase_price': round(float(ua.get('purchase_price') or 0) + cost / qty, 2)}) \
                .eq('id', h['id']).eq('value', ua.get('value')).execute().data:
            break
    else:
        logger.error(f"Could not add {cost} to the value of business {h['id']} of {uid}")
    refresh_figures(uid)


def refresh_figures(uid):
    import uuid
    from app.services.profile_service import ProfileService
    try:
        ProfileService.recalculate_monthly_income(uuid.UUID(str(uid)))
        ProfileService.recalculate_net_worth(uuid.UUID(str(uid)))
    except Exception as e:
        logger.warning(f'Refreshing the figures of {uid} after a business grew failed: {e}')


def open_branch(uid, hid):
    h, run, week = _find(uid, hid)
    step = _step(h, run, week, 'branch')
    before = len(of(run).get('branches') or [])

    def fn(g, _r):
        if len(g.get('branches') or []) != before:
            return False
        g['branches'] = (g.get('branches') or []) + [int(week)]
    _pay(uid, h, step['cost'], 'a new branch', fn)
    _add_value(uid, h, step['cost'])
    redeal(uid, week)
    return state(uid)


def buy_rival(uid, hid):
    h, run, week = _find(uid, hid)
    rival = of(run).get('rival')
    if not rival:
        _refuse('NO_RIVAL', 'There is nobody to buy out right now.')
    if float(rival['strength']) > RIVAL_BUY_AT:
        _refuse('NOT_READY', f"{rival['name']} won't sell yet. Wear them down to {RIVAL_BUY_AT} first.")
    cost = rival_price(h)

    def fn(g, _r):
        r = g.get('rival')
        if not r or r['name'] != rival['name'] or r['since'] != rival['since']:
            return False
        g['rival'] = None
        g['rival_next'] = int(week) + 40
        g['absorbed'] = min(RIVAL_MAX, int(g.get('absorbed') or 0) + 1)
        g['beaten'] = int(g.get('beaten') or 0) + 1
    _pay(uid, h, cost, f"buying out {rival['name']}", fn)
    _add_value(uid, h, cost)
    redeal(uid, week)
    return state(uid)


# --- the screen ------------------------------------------------------------------------------------------

def state(uid):
    """Every business you own, with how it's doing and what comes next."""
    from app.game import business as B
    uid = str(uid)
    week = B.clock_week(uid)
    hs = B.holdings(uid)
    if not hs:
        return {'week': week, 'businesses': []}
    runs = B._ensure_runs(uid, hs, week)
    tracked = weeks_of(uid, week)
    return {'week': week, 'businesses': [view(h, runs[h['id']], week, tracked.get(h['id'], [])) for h in hs]}


def weeks_of(uid, week):
    """{business id: its last weeks}."""
    out = {}
    for r in supabase.table('business_weeks').select('*').eq('user_id', str(uid)).gte('week', int(week) - TRACK_WEEKS - 1).execute().data or []:
        out.setdefault(str(r['user_asset_id']), []).append(r)
    return out


def view(h, run, week, weeks):
    from app.game import business as B
    g, rep = of(run), float(run.get('reputation') or B.REP_START)
    star, rival, manager = g.get('star'), g.get('rival'), g.get('manager')
    return {
        'id': h['id'], 'name': h['name'], 'emoji': h['emoji'], 'kind_label': L.KINDS[h['kind']]['label'], 'image_url': h.get('image_url'),
        'value': round(h['value'], 2), 'usual_profit': round(h['p0'], 2), 'reputation': {'score': round(rep), 'label': B.rep_label(rep)},
        'branches': 1 + len(g.get('branches') or []),
        'building': next((int(b) + BRANCH_BUILD - int(week) for b in g.get('branches') or [] if int(b) + BRANCH_BUILD > int(week)), None),
        'compare': compare(h, weeks, g),
        'history': [{'week': int(r['week']), 'you': round(float(r['profit']) + float(r.get('replies') or 0), 2), 'alone': float(r['left_alone'])}
                    for r in own_weeks(g, weeks)],
        'star': {'name': star['name'], 'role': L.KINDS[h['kind']]['role'], 'mood': round(star['mood']), 'mood_label': mood_label(star['mood']),
                 'about': W.PERSONAS[star['persona']]['about'] if star.get('beat', 0) >= 1 else "The one customers ask for. You'll get to know them.",
                 'manager': bool((manager or {}).get('star'))} if star else None,
        'manager': {'name': manager['name'], 'weeks': max(0, int(week) - int(manager['since'])), 'pay': round(manager_wage(g) * h['p0'], 2),
                    'runs': bool(manager.get('runs')), 'pay_if': {'runs': round(RUNS_WAGE * h['p0'], 2), 'helps': round(MANAGER_WAGE * h['p0'], 2)}} if manager else None,
        'rival': {'name': rival['name'], 'strength': round(rival['strength']), 'takes': round(rival_pull(rival) * 100),
                  'price': rival_price(h), 'can_buy': float(rival['strength']) <= RIVAL_BUY_AT, 'buy_at': RIVAL_BUY_AT,
                  'adds': round(h['base_p0'] * RIVAL_SHARE, 2) if int(g.get('absorbed') or 0) < RIVAL_MAX else 0} if rival else None,
        'beaten': int(g.get('beaten') or 0), 'goals': goals(h, run, week),
    }


def mood_label(mood):
    return 'Loves it here' if mood >= 80 else 'Happy' if mood >= 60 else 'Fine' if mood >= 45 else 'Restless' if mood >= 25 else 'One foot out the door'


# --- the week ----------------------------------------------------------------------------------------------

def _new_name(g, h, week):
    taken = set(g.get('gone') or []) | {(g.get('star') or {}).get('name'), (g.get('manager') or {}).get('name')}
    names = [n for n in L.STAFF if n not in taken] or list(L.STAFF)
    return random.Random(f"{h['id']}:{week}:name").choice(names)


def after_settle(uid, h, week, row, rest, alone_rep):
    """
    A week is over: save its reputation and what's left of the queued effects, let the rival gain or lose ground, and
    clear what this week counted.
    """
    def fn(g, _run):
        g['alone_rep'] = round(alone_rep, 2)
        g['reply_cash'] = round(float(g.get('reply_cash') or 0) - float(row.get('replies') or 0), 2)
        r = g.get('rival')
        if r:
            step = -(row['reputation'] - 50) / 12 + {'low': -2.0, 'high': 1.5}.get(row['plan'].get('price'), 0.0) - (1.0 if g.get('manager') else 0.0)
            r['strength'] = round(max(0.0, min(100.0, float(r['strength']) + step)), 1)
    return change(uid, h['id'], fn, reputation=row['reputation'], next_fx=rest)


def _who(g, h):
    return f"{g['star']['name']}, your {'manager' if (g.get('manager') or {}).get('star') else L.KINDS[h['kind']]['role']}"


def next_text(g, h, run, week):
    """
    This week's text about growing the business, if one is due: (who, body, replies, extra effects now) and `g` moved on.
    A rival comes first, then your best worker's story. None: an ordinary text.
    Replies: [{label, response, sanity, cash, fx}] like business_lines.TEXTS, with fx['grow'] saying what the answer does.
    """
    rng = random.Random(f"{h['id']}:{week}:growth")
    open_for = int(week) - int(run.get('since_week') or week)
    fill = {'biz': h['name']}

    rival = g.get('rival')
    if rival:
        fill['rival'] = rival['name']
        who = 'word on the street'
        if float(rival['strength']) <= 0:
            g.update(rival=None, rival_next=int(week) + 30 + rng.randint(0, 20), beaten=int(g.get('beaten') or 0) + 1)
            return who, W.RIVAL_BEATEN.format(**fill), None, {'demand': [0.08] * 10, 'rep': 4}
        if int(week) - int(rival['since']) >= RIVAL_STAYS:
            g.update(rival=None, rival_next=int(week) + 20)
            return who, W.RIVAL_LEAVES.format(**fill), None, {}
        if int(week) >= int(rival['next']):
            moves = [m for m in W.RIVAL_MOVES if m['key'] not in (g.get('moves') or [])] or list(W.RIVAL_MOVES)
            if not g.get('star'):
                moves = [m for m in moves if m['key'] != 'poach'] or moves
            move = rng.choice(moves)
            g['moves'] = ((g.get('moves') or []) + [move['key']])[-(len(W.RIVAL_MOVES) - 1):]     # kept from rival to rival
            rival['next'] = int(week) + rng.randint(3, 5)
            if runs_alone(g):        # they answer it themselves
                return None
            fill['staff'] = (g.get('star') or {}).get('name') or 'your team'
            return who, move['body'].format(**fill), _fill(move['replies'], fill), {}
    elif open_for >= RIVAL_FROM and int(week) >= int(g.get('rival_next') or 0) and rng.random() < RIVAL_CHANCE \
            and (g.get('manager') or int(week) - int(g.get('active') or -99) <= ACTIVE_WEEKS):
        name = rng.choice(W.RIVALS[h['kind']])
        g['rival'] = {'name': name, 'strength': RIVAL_START, 'since': int(week), 'next': int(week) + 2}
        fill['rival'] = name
        opener = rng.choice(W.RIVAL_ARRIVES)
        return 'word on the street', opener['body'].format(**fill), _fill(opener['replies'], fill, big=True), {}

    star = g.get('star')
    if not star:
        if open_for >= 1 and int(week) >= int(g.get('star_next') or 0):
            used = g.get('personas') or []
            persona = rng.choice([p for p in W.PERSONAS if p not in used] or list(W.PERSONAS))
            first = not g.get('gone') and not used
            name = _first_name(h) if first else _new_name(g, h, week)
            g['star'] = {'name': name, 'persona': persona, 'mood': MOOD_START, 'beat': 0, 'next': int(week) + rng.randint(1, 3)}
            g['personas'] = (used + [persona])[-(len(W.PERSONAS) - 1):]
        return None
    if int(week) < int(star['next']):
        return None
    beats = list(W.BEATS)
    if (g.get('manager') or {}).get('star'):        # they run the place now, and they're staying
        return None
    beat = beats[star['beat']]
    if beat == 'lead' and g.get('manager'):         # the job is taken
        star['beat'] += 1
        beat = beats[star['beat']]
    elif beat == 'lead' and open_for < MANAGER_WEEKS:
        star['next'] = int(week) + 2
        return None
    fill['staff'] = star['name']
    who, body = _who(g, h), W.PERSONAS[star['persona']][beat].format(**fill)
    star['beat'] += 1
    star['next'] = int(week) + rng.randint(5, 8)
    if beat == 'bye':
        leave(g, week)
    elif beat != 'offer' and runs_alone(g):         # small talk and a raise: between them
        return None
    return who, body, _fill(W.beat_replies(beat), fill, big=beat == 'offer'), {}


def _first_name(h):
    return L.STAFF[int(random.Random(h['id']).random() * len(L.STAFF))]


def staff_name(h, g) -> str:
    """Who texts you about the everyday things: your best worker, or somebody who still works there."""
    if g.get('star'):
        return g['star']['name']
    names = [n for n in L.STAFF if n not in (g.get('gone') or [])] or list(L.STAFF)
    first = _first_name(h)
    return first if first in names else names[int(random.Random(h['id']).random() * len(names))]


def advance(uid, h, week):
    """Move this business's story on by a week. (its run as saved, the text to send or None), or None if nothing changed."""
    out = []

    def fn(g, run):
        before = copy.deepcopy(g)
        out[:] = [next_text(g, h, run, week)]
        return False if g == before else None
    run = change(uid, h['id'], fn)
    return (run, out[0]) if run else None


def _fill(replies, fill, big=False):
    """big: a question that's yours even if a manager runs the place (business.close_texts leaves it open)."""
    out = []
    for r in replies:
        fx = {**copy.deepcopy(r['fx']), **({'big': True} if big else {})}
        if fx.get('grow') and fill.get('staff') and set(fx['grow']) & {'mood', 'raise', 'stay', 'promote'}:
            fx['grow']['who'] = fill['staff']
        for side in ('yes', 'no'):
            if fx.get('chance') and fx['chance'][side].get('say'):
                fx['chance'][side]['say'] = fx['chance'][side]['say'].format(**fill)
        out.append({**r, 'label': r['label'].format(**fill)[:30], 'response': (r['response'] or '').format(**fill) or None, 'fx': fx})
    return out


GONE_ALREADY = "I'd already moved on when this came. no hard feelings 👋"


def answered(uid, h, grow, cash, week, rng):
    """
    An answer to any owner text: you're running the place, and `cash` ($, in or out) counts in the comparison.
    grow: what it does to your worker or the rival {mood, raise, rival, promote, stay (they keep the job if they're
    happy enough)}. who: that answer was about them, by name. Returns (a line from them or None, the change applied).
    """
    grow, said = dict(grow or {}), []
    name = grow.pop('who', None)

    def fn(g, _run):
        said.clear()
        g['active'] = int(week)
        # What a promotion costs is money spent on growing, like a manager you hire: it isn't in the comparison.
        g['reply_cash'] = round(float(g.get('reply_cash') or 0) + (0.0 if grow.get('promote') else float(cash)), 2)
        star, rival = g.get('star'), g.get('rival')
        if rival and grow.get('rival'):
            rival['strength'] = max(0.0, min(100.0, float(rival['strength']) + float(grow['rival'])))
        if not star or (name and star['name'] != name):      # they've left since the text was sent
            if grow.get('promote'):
                said.append(None)
            elif grow.get('stay'):
                said.append(GONE_ALREADY)
            return
        if grow.get('mood'):
            star['mood'] = max(0, min(100, float(star['mood']) + float(grow['mood'])))
        if grow.get('raise'):
            g['raise'] = round(float(g.get('raise') or 0) + float(grow['raise']), 3)
        if grow.get('stay'):
            person = W.PERSONAS[star['persona']]
            # (Your manager stays, whatever they were offered before you gave them the job.)
            if (g.get('manager') or {}).get('star') or random.Random(rng).random() < float(star['mood']) / 100 + 0.1:
                star['mood'] = min(100, float(star['mood']) + 5)
                said.append(person['stays'])
            else:
                said.append(person['goes'])
                leave(g, week)
        if grow.get('promote'):
            if g.get('manager'):
                said.append(None)
            else:
                make_manager(g, h, week, promote=True)
    if not change(uid, h['id'], fn):
        return None, False
    if grow.get('promote') and not said:
        redeal(uid, week)
    return (said[0] if said else None), not (grow.get('promote') and said)


def leave(g, week):
    """Your best worker goes. Their raises go with them; the next one to shine turns up in a few weeks."""
    g['gone'] = (g.get('gone') or [])[-10:] + [g['star']['name']]
    g['star'], g['raise'], g['star_next'] = None, 0.0, int(week) + 4
