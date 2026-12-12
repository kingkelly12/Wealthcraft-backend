"""
Life milestones the cast keeps an eye on (cast.py texts about them; the lines are in cast_lines.py).

Close to one (NUDGE_FROM of the way there), the person who'd naturally bring it up nudges you, with a
reply that opens the screen to do it. The week you hit one, they celebrate (and your ex sometimes notices).

    emergency_fund    Mom      cash covering EMERGENCY_MONTHS of rent, loan payments and living costs
    debt_free         Mom      paying off every loan you've had (a mortgage doesn't count)
    first_investment  Jordan   your first stocks, funds or bonds, once your emergency fund is there
    first_home        Sam, your partner or Mom: the deposit on the cheapest home for sale
    mom_freedom       Jordan   nearly covering Mom's month (app/game/mom.py); her own texts celebrate it

Age windows (BY_AGE): in the WINDOW_YEARS before a milestone's age, its owner nudges sooner (from
WARM_FROM of the way there) with warmer lines that offer help (nudge_<milestone>_warm). Once the age has
passed, nothing more is said about the age: only the usual "you're nearly there" nudges, at any age.

Rules: at most one nudge a week; the same milestone at most every NUDGE_GAP_WEEKS; ignore it twice and it
goes quiet for QUIET_WEEKS; no nudges while sanity is low. CONTROL_SHARE of players (fixed per player) get
no nudges, only the celebrations, so we can tell whether nudging helps players hit milestones.

State, in the life story: d['milestones'] = {'hit': {key: week}, 'nudges': {key: {...}}, 'peak_debt': x}.
"""
import hashlib
from decimal import Decimal

from app import supabase
from app.services.balance_service import BalanceService

TEST = 'milestone_nudges_v1'
CONTROL_SHARE = 0.10

EMERGENCY_MONTHS = 3
LIVING = Decimal('600')         # game-start dollars a month: food, phone, getting around (inflated)
INFLATION = 1.05                # a game year (economy.INFLATION)
MIN_DEBT = Decimal('500')       # smaller debts don't make clearing them a milestone
HOME_DEPOSIT = Decimal('0.20')  # homes.DOWN_PAYMENT

NUDGE_FROM = 0.7
WARM_FROM = 0.3
WINDOW_YEARS = 2
# A loose age for each: most people would like to be there by then. Mom's is when she'd be 62.
BY_AGE = {'emergency_fund': 23, 'first_investment': 26, 'debt_free': 30, 'first_home': 35, 'mom_freedom': 35}
NUDGE_GAP_WEEKS = 8
IGNORES_BEFORE_QUIET = 2
QUIET_WEEKS = 26
LOW_SANITY = 30
EX_NOTICES = 0.4                # chance your ex texts the week you hit a big one
HOLD_HIT_WEEKS = 4              # a celebration crowded out of a week's texts waits this long for a free slot

ORDER = ('emergency_fund', 'debt_free', 'first_investment', 'first_home', 'mom_freedom')
LINK = {
    'emergency_fund': '/bank',
    'debt_free': '/loans',
    'first_investment': '/(tabs)/investments',
    'first_home': '/(tabs)/rent',
    'mom_freedom': '/(tabs)/life',
}
# What your ex heard about ("saw you {what}").
EX_WHAT = {'debt_free': 'paid off all your debt', 'first_investment': 'started investing', 'first_home': 'bought a place'}


def variant(uid) -> str:
    """'control' (no nudges) or 'nudge', fixed per player (a hash, so no table is needed)."""
    h = int(hashlib.sha256(f'{TEST}:{uid}'.encode()).hexdigest()[:8], 16)
    return 'control' if h / 0xFFFFFFFF < CONTROL_SHARE else 'nudge'


def _d(x):
    return Decimal(str(x or 0))


def _money(x) -> str:
    return f'${max(Decimal("0"), _d(x)).quantize(Decimal("1")):,}'


def window(key, age) -> str:
    """'open' (plenty of time), 'closing' (the WINDOW_YEARS before BY_AGE) or 'passed'."""
    if age is None:
        return 'open'
    by = BY_AGE[key]
    return 'passed' if age >= by else 'closing' if age >= by - WINDOW_YEARS else 'open'


def owner(key, present):
    """Who texts about it: for a home, whoever you live with (Sam, then your partner), else Mom."""
    if key in ('first_investment', 'mom_freedom'):   # Mom won't push you to retire her; Jordan will
        return 'bestie'
    if key == 'first_home':
        return next((c for c in ('roommate', 'partner') if c in present), 'mom')
    return 'mom'


# --- where you are --------------------------------------------------------------------------------

def facts(uid, d, week) -> dict:
    """Everything the milestones look at, read once a week."""
    from app.game import economy, life, mom
    uid = str(uid)
    cur = life.current_life(uid)
    prof = (supabase.table('profiles').select('sanity').eq('user_id', uid).limit(1).execute().data or [{}])[0]
    loans = supabase.table('liabilities').select('*').eq('user_id', uid).gt('remaining_balance', 0).execute().data or []
    rental = supabase.table('player_rentals').select('monthly_rent').eq('player_id', uid).eq('is_active', True).limit(1).execute().data or []
    assets = supabase.table('user_assets').select('asset_type').eq('user_id', uid).execute().data or []
    homes = supabase.table('player_homes').select('id').eq('player_id', uid).eq('is_active', True).execute().data or []
    prices = [_d(l.get('price')) for l in supabase.table('home_listings').select('price').execute().data or [] if l.get('price')]

    debts = [l for l in loans if not l.get('player_home_id')]   # a mortgage isn't "debt" here
    m = (d or {}).get('mom')
    return {
        'cash': _d(BalanceService.get_current_balance(uid)),
        'sanity': int(prof.get('sanity') if prof.get('sanity') is not None else 100),
        'costs': _d((rental[0] if rental else {}).get('monthly_rent')) + sum(_d(l.get('monthly_payment')) for l in loans)
                 + LIVING * _d(INFLATION ** (max(0, int(week or 0)) / 52)),
        'owed': sum((economy.payoff_amount(l) for l in debts), Decimal('0')),
        'invested': any((a.get('asset_type') or '') == 'stocks' for a in assets),
        'owns_home': bool(homes),
        'deposit': min(prices) * HOME_DEPOSIT if prices else None,
        'mom_started': bool(m),
        'mom_retired': bool(m) and m.get('best') == 'retired',
        'mom_coverage': mom.coverage(m, mom.numbers(week)['gap']) if m else 0.0,
        'age': life.age_at(week, cur['start_age'])['years'] if cur else None,
    }


def progress(key, f, peak_debt) -> tuple:
    """(done, how far along 0..1 or None if it doesn't apply yet, fill for the lines)."""
    target = f['costs'] * EMERGENCY_MONTHS
    if key == 'emergency_fund':
        return f['cash'] >= target, float(f['cash'] / target) if target > 0 else 1.0, {'left': _money(target - f['cash'])}
    if key == 'debt_free':
        if _d(peak_debt) < MIN_DEBT:
            return False, None, {}
        return f['owed'] <= 0, float(1 - f['owed'] / _d(peak_debt)), {'left': _money(f['owed'])}
    if key == 'first_investment':
        # Ready once there's a safety net; until then, investing isn't the next step.
        return f['invested'], (0.85 if f['cash'] >= target else None), {}
    if key == 'first_home':
        if f['deposit'] is None:
            return f['owns_home'], None, {}
        return f['owns_home'], float(f['cash'] / f['deposit']) if f['deposit'] > 0 else 1.0, {'left': _money(f['deposit'] - f['cash'])}
    if key == 'mom_freedom':
        if not f['mom_started']:
            return False, None, {}
        return f['mom_retired'], float(f['mom_coverage']), {'left': f"{max(0, round((1 - f['mom_coverage']) * 100))}%"}
    raise KeyError(key)


# --- the week's plan -------------------------------------------------------------------------------

def _replied(message_ids) -> dict:
    """{message id: replied?} for earlier nudges."""
    ids = [i for i in message_ids if i]
    if not ids:
        return {}
    rows = supabase.table('cast_messages').select('id, replied_with').in_('id', ids).execute().data or []
    return {str(r['id']): bool(r.get('replied_with')) for r in rows}


def plan(uid, d, week, present) -> dict:
    """
    This week: milestones just hit (to celebrate) and the one to nudge, if any. Records hits, the
    biggest debt so far and ignored nudges in the life story. A life's first look records what's already
    done without celebrating it (old news).
        {'hits': [key, ...], 'nudge': {'key', 'character', 'fill', 'link'} or None, 'group'}
    """
    from app.game import story
    uid = str(uid)
    f = facts(uid, d, week)
    old = (d or {}).get('milestones') or {}
    replied = _replied([n.get('msg') for n in (old.get('nudges') or {}).values()])
    group = variant(uid)
    out = {'hits': [], 'nudge': None, 'group': group}

    def apply(data):
        out['hits'], out['nudge'] = [], None
        first_look = 'milestones' not in data
        ms = data.setdefault('milestones', {'hit': {}, 'nudges': {}, 'peak_debt': 0.0})
        ms.setdefault('hit', {})
        ms.setdefault('nudges', {})
        # Celebrations crowded out of earlier weeks come first, while they're still news.
        held = ms.pop('held', {}) or {}
        out['hits'] = [k for k, since in held.items() if int(week) - int(since) <= HOLD_HIT_WEEKS]
        ms['group'] = group
        ms['peak_debt'] = float(max(_d(ms.get('peak_debt')), f['owed']))
        candidates = []
        for key in ORDER:
            done, how_far, fill = progress(key, f, ms['peak_debt'])
            if key in ms['hit']:
                continue
            if done:
                ms['hit'][key] = int(week)
                if not first_look:
                    out['hits'].append(key)
                continue
            if how_far is None or how_far >= 1:
                continue
            warm = window(key, f['age']) == 'closing' and how_far >= WARM_FROM
            if how_far < NUDGE_FROM and not warm:
                continue
            n = ms['nudges'].get(key) or {}
            if int(week) - int(n.get('last') or -999) < NUDGE_GAP_WEEKS:
                continue
            # Time for another: was the last one answered? Ignored twice in a row, it goes quiet.
            if n.get('msg') and not n.get('counted') and n['msg'] in replied:
                n['counted'] = True
                n['ignored'] = 0 if replied[n['msg']] else int(n.get('ignored') or 0) + 1
                if n['ignored'] >= IGNORES_BEFORE_QUIET:
                    n['quiet_until'], n['ignored'] = int(week) + QUIET_WEEKS, 0
                ms['nudges'][key] = n
            if int(week) < int(n.get('quiet_until') or 0):
                continue
            candidates.append((how_far, key, fill, warm))
        if candidates and group == 'nudge' and f['sanity'] >= LOW_SANITY:
            # The player's own dreams first (dreams.py), then the closest to done.
            from app.game import dreams
            mine = {dreams.MILESTONE_OF.get(k) for k in dreams.chosen(data)}
            how_far, key, fill, warm = max(candidates, key=lambda c: (c[1] in mine, c[0]))
            out['nudge'] = {'key': key, 'character': owner(key, present), 'fill': fill, 'link': LINK[key], 'warm': warm}

    story.mutate(uid, apply)
    return out


def hold(uid, keys, week):
    """Celebrations that didn't fit in this week's texts: try again next week (see HOLD_HIT_WEEKS)."""
    from app.game import story
    if not keys:
        return

    def apply(data):
        ms = data.setdefault('milestones', {'hit': {}, 'nudges': {}, 'peak_debt': 0.0})
        held = ms.setdefault('held', {})
        for k in keys:
            held.setdefault(k, int(ms.get('hit', {}).get(k, week)))

    story.mutate(uid, apply)


def nudged(uid, key, week, message_id):
    """A nudge went out: remember when, and which text (to see later whether it was answered)."""
    from app.game import story

    def apply(data):
        ms = data.setdefault('milestones', {'hit': {}, 'nudges': {}, 'peak_debt': 0.0})
        n = ms.setdefault('nudges', {}).get(key) or {}
        ms['nudges'][key] = {**n, 'last': int(week), 'msg': str(message_id) if message_id else None, 'counted': False}

    story.mutate(uid, apply)
