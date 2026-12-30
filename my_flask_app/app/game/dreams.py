"""
Dreams: what a player wants from this life, picked before the first week (up to MAX_DREAMS).

A new player picks them after their first week, everyone else on the new-life screen. Kept in the life
story (player_story.data['dreams']), changeable from the Life tab. They give the player something of their own to play towards: the Life tab shows
how close each one is, choices that touch one are marked with its emoji, the first-week lesson shows
what the week did to each, and the cast's milestone nudges favour them (milestones.py).
None is guaranteed: each depends on the player's choices, and the app says so.

In weeks 1-3 (or the three after picking), each picked dream gets its first step: an event written for it (conditions
"dream:KEY", in scripts/events/story/16_dream_starts.txt), dealt by week_service.

CONTROL_SHARE of players (fixed per player) don't see dreams at all, so we can measure whether
picking them makes players come back and hit more milestones.
"""
import hashlib
from decimal import Decimal

from app import supabase
from app.services.balance_service import BalanceService

TEST = 'dreams_v1'
CONTROL_SHARE = 0.10
MAX_DREAMS = 3
PICK_BY_WEEK = 4      # first picked later than this: no first-step events, the player knows the game by then

# key: (emoji, title, what it takes). Order is the order on the picker.
DREAMS = {
    'retire_mom': ('👩‍🦱', 'Retire Mum', 'A steady job and years of putting money aside'),
    'find_love': ('❤️', 'Find your person', 'Showing up, and not being broke on every date'),
    'first_car': ('🚗', 'Your first car', 'The price, and running costs you can pay every month'),
    'own_home': ('🏡', 'A home of your own', 'A 20% deposit and a credit score banks trust'),
    'family': ('👶', 'Start a family', 'A partner, a home and room in the budget'),
    'owe_nobody': ('🕊️', 'Owe nobody', 'Saying no to easy credit, and $10,000 to your name'),
    'business': ('🏪', 'Your own business', 'Savings to risk, and nerve'),
    # The key stays 'millionaire': players' saved picks and its first-step event use it.
    'millionaire': ('💎', 'Multi-millionaire', 'Starting early and owning things that grow'),
}
DEBT_FREE_WORTH = Decimal('10000')
MULTI_MILLION = Decimal('10000000')      # $10M: a startup can take a player past $1M quickly

# The milestone texts (milestones.py) that belong to each dream: those come first.
MILESTONE_OF = {'retire_mom': 'mom_freedom', 'own_home': 'first_home', 'owe_nobody': 'debt_free',
                'millionaire': 'first_investment'}

# Story changes (story.py step kinds) that touch a dream: the choice gets the dream's emoji.
TOUCHES = {
    'retire_mom': {'mom_dream', 'mom_fund'},
    'find_love': {'meet', 'stage', 'engage', 'marry', 'partner', 'breakup', 'separate', 'reconcile', 'divorce',
                  'move_in', 'move_out'},
    'family': {'pregnant', 'end_pregnancy', 'birth', 'adopt', 'kids', 'custody'},
    'first_car': {'car_writeoff', 'car_sold'},
    'owe_nobody': {'debt', 'borrow', 'crb'},
}


class DreamError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def variant(uid) -> str:
    """'control' (no dreams) or 'dreams', fixed per player (a hash, so no table is needed)."""
    h = int(hashlib.sha256(f'{TEST}:{uid}'.encode()).hexdigest()[:8], 16)
    return 'control' if h / 0xFFFFFFFF < CONTROL_SHARE else 'dreams'


def catalog() -> list:
    return [{'key': k, 'emoji': e, 'title': t, 'needs': n} for k, (e, t, n) in DREAMS.items()]


def clean(keys) -> list:
    """The valid dreams in a request, in order, without repeats; at most MAX_DREAMS."""
    if keys is None:
        return []
    if not isinstance(keys, list):
        raise DreamError('VALIDATION_ERROR', 'Pick your dreams from the list.')
    out = []
    for k in keys:
        if not isinstance(k, str) or k not in DREAMS:
            raise DreamError('VALIDATION_ERROR', 'Pick your dreams from the list.')
        if k not in out:
            out.append(k)
    if len(out) > MAX_DREAMS:
        raise DreamError('VALIDATION_ERROR', f'Pick up to {MAX_DREAMS}.')
    return out


def chosen(d) -> list:
    return [k for k in (d or {}).get('dreams') or [] if k in DREAMS]


def save(uid, keys) -> list:
    """Set this life's dreams (from the new-life screen or the Life tab)."""
    from app.game import life, story
    uid = str(uid)
    keys = clean(keys)
    d, _ = story.load(uid)
    first_time = bool(keys) and not chosen(d) and 'dreams_from' not in d
    week = life._clock_week(uid) if first_time else 0
    starts = week
    if first_time and week <= PICK_BY_WEEK and supabase.table('player_weeks').select('id').eq('user_id', uid).eq('week', week) \
            .limit(1).execute().data:
        starts = week + 1       # this week's cards are already dealt
    # A dream that's already true when you pick it (a car you bought before) isn't news: it counts as
    # reached, without an age, so nothing celebrates it as if it just happened.
    added = [k for k in keys if k not in chosen(d) and k not in (d.get('dreams_reached') or {})]
    already = []
    if added and life.current_life(uid):
        f = _facts(uid, d, life._clock_week(uid))
        already = [k for k in added if status(k, f, d)['done']]

    def apply(data):
        data['dreams'] = keys
        reached = data.setdefault('dreams_reached', {})
        for k in already:
            reached.setdefault(k, None)
        # New players pick once they're playing: the first steps towards their dreams (start_for_week) begin
        # with the next cards to be dealt.
        if first_time and starts > 1 and week <= PICK_BY_WEEK:
            data['dreams_from'] = starts

    story.mutate(uid, apply)
    return keys


# A dream that only begins with a story event: for players who picked it, that event comes soon after
# it can (no more than every OPENER_EVERY_DAYS real days, until they say yes).
OPENERS = {'retire_mom': "Mum Fell Asleep in Her Uniform"}
OPENER_EVERY_DAYS = 14


def openers(d) -> list:
    """Titles of the events that would open the player's picked dreams (each fits only until it has)."""
    return [OPENERS[k] for k in chosen(d) if k in OPENERS]


def start_for_week(d, week):
    """The dream whose first-step event (scripts/events/story/16_dream_starts.txt) is dealt this week, if any."""
    mine = chosen(d)
    i = int(week or 0) - int((d or {}).get('dreams_from') or 1)
    return mine[i] if 0 <= i < len(mine) else None


def touched(steps, d) -> list:
    """Which of the player's dreams a choice can change (shown on the choice before it's picked)."""
    from app.game import story
    mine = chosen(d)
    if not mine:
        return []
    walked = list(story._walk(steps))
    kinds = {story._kind(s) for s in walked}
    # A dream flag (dream_first_car_saver, dream_own_home_plan) marks a step towards that dream.
    flags = [s.get('flag') or '' for s in walked if story._kind(s) == 'flag']
    return [k for k in mine if TOUCHES.get(k, set()) & kinds or any(f.startswith(f'dream_{k}') for f in flags)]


# --- how close ---------------------------------------------------------------------------------------

def _d(x):
    return Decimal(str(x or 0))


def _money(x) -> str:
    return f'${max(Decimal("0"), _d(x)).quantize(Decimal("1")):,}'


def _cheapest(kind_test):
    from app.game import economy, showroom
    prices = [e['price'] for (kind, _), e in showroom._catalog().items() if kind_test(kind, e, economy)]
    return min(prices) if prices else None


def _facts(uid, d, week) -> dict:
    from app.game import economy, milestones
    uid = str(uid)
    f = milestones.facts(uid, d, week)
    prof = (supabase.table('profiles').select('net_worth').eq('user_id', uid).limit(1).execute().data or [{}])[0]
    owned = supabase.table('player_liabilities').select('liability_items(category)').eq('player_id', uid) \
        .eq('is_active', True).execute().data or []
    assets = supabase.table('user_assets').select('asset_type').eq('user_id', uid).execute().data or []
    return {
        **f,
        'net_worth': _d(prof.get('net_worth')),
        'has_car': any(economy.is_vehicle(economy.item_of(p)) for p in owned),
        'owns_business': any((a.get('asset_type') or '').lower() == 'business' for a in assets),
        'car_price': _cheapest(lambda kind, e, eco: kind == 'item' and eco.is_vehicle(e['row'])),
        'business_price': _cheapest(lambda kind, e, eco: kind == 'business'),
    }


def _toward(cash, price, what):
    """Saving towards a price: (progress, line)."""
    if not price:
        return 0.0, f'Save up for {what}'
    p = min(1.0, float(_d(cash) / _d(price))) if price > 0 else 1.0
    return max(0.0, p), f'{_money(_d(price) - _d(cash))} to go for {what}' if p < 1 else f'You can afford {what}'


def status(key, f, d) -> dict:
    """{'done', 'progress' 0..1, 'line'} for one dream."""
    from app.game import mom
    p = (d or {}).get('partner')
    name = (p or {}).get('name')
    if key == 'retire_mom':
        m = (d or {}).get('mom')
        if not m:
            age = f.get('age')
            if age is not None and age < mom.DREAM_FROM_AGE:
                return {'done': False, 'progress': 0.0, 'line': f'Opens at {mom.DREAM_FROM_AGE}: Mum has years of shifts ahead'}
            return {'done': False, 'progress': 0.0, 'line': 'Mum is still working double shifts'}
        stage = m.get('stage') or 'working'
        done = m.get('best') == 'retired'
        cov = min(1.0, float(f.get('mom_coverage') or 0))
        return {'done': done, 'progress': 1.0 if done else cov,
                'line': 'Mum is retired' if done else f"{mom.STAGE_INFO[stage]['title']} · {round(cov * 100)}% of her month covered"}
    if key == 'find_love':
        stage = (p or {}).get('stage')
        if stage in ('committed', 'engaged', 'married'):
            return {'done': True, 'progress': 1.0, 'line': f'With {name}'}
        if stage == 'dating':
            return {'done': False, 'progress': 0.5, 'line': f'Dating {name}'}
        return {'done': False, 'progress': 0.0, 'line': 'Single, for now'}
    if key == 'first_car':
        if f['has_car']:
            return {'done': True, 'progress': 1.0, 'line': 'You have wheels'}
        prog, line = _toward(f['cash'], f['car_price'], 'the cheapest car')
        return {'done': False, 'progress': prog, 'line': line}
    if key == 'own_home':
        if f['owns_home']:
            return {'done': True, 'progress': 1.0, 'line': 'You own your home'}
        prog, line = _toward(f['cash'], f['deposit'], 'a deposit')
        return {'done': False, 'progress': prog, 'line': line}
    if key == 'family':
        kids = (d or {}).get('kids') or []
        if kids:
            return {'done': True, 'progress': 1.0, 'line': f"{kids[0]['name']} is here"}
        if p and (p.get('cohabiting') or p.get('stage') in ('engaged', 'married')):
            return {'done': False, 'progress': 0.67, 'line': f'Building a life with {name}'}
        if p:
            return {'done': False, 'progress': 0.34, 'line': f'Dating {name}: one step at a time'}
        return {'done': False, 'progress': 0.0, 'line': 'First, find your person'}
    if key == 'owe_nobody':
        owed, worth = f['owed'], f['net_worth']
        if owed > 0:
            peak = max(_d(((d or {}).get('milestones') or {}).get('peak_debt')), owed)
            return {'done': False, 'progress': round(0.5 * float(1 - owed / peak), 4), 'line': f'{_money(owed)} still owed'}
        prog = 0.5 + 0.5 * min(1.0, max(0.0, float(worth / DEBT_FREE_WORTH)))
        if worth >= DEBT_FREE_WORTH:
            return {'done': True, 'progress': 1.0, 'line': 'You owe nobody anything'}
        return {'done': False, 'progress': prog, 'line': f'No debt · {_money(DEBT_FREE_WORTH - worth)} more to your name'}
    if key == 'business':
        if f['owns_business']:
            return {'done': True, 'progress': 1.0, 'line': "You're the boss"}
        prog, line = _toward(f['cash'], f['business_price'], 'a business')
        return {'done': False, 'progress': prog, 'line': line}
    if key == 'millionaire':
        worth = f['net_worth']
        done = worth >= MULTI_MILLION
        return {'done': done, 'progress': 1.0 if done else max(0.0, float(worth / MULTI_MILLION)),
                'line': 'A multi-millionaire' if done else f'Net worth {_money(worth)} of {_money(MULTI_MILLION)}'}
    raise KeyError(key)


def view(uid) -> dict:
    """The player's dreams and how close each one is; the options to pick from."""
    from app.game import life, story
    uid = str(uid)
    d, _ = story.load(uid)
    group = variant(uid)
    mine = chosen(d)
    out = {'group': group, 'max': MAX_DREAMS, 'options': catalog(), 'dreams': []}
    if not mine or group == 'control':
        return out
    f = _facts(uid, d, life._clock_week(uid))
    reached = d.get('dreams_reached') or {}
    for k in mine:
        e, t, n = DREAMS[k]
        s = status(k, f, d)
        if k in reached and not s['done']:   # reached once (the car since sold): it still counts
            age = reached[k]
            s = {'done': True, 'progress': 1.0, 'line': f'Reached at {age}' if age else 'Reached'}
        out['dreams'].append({'key': k, 'emoji': e, 'title': t, 'needs': n, **s})
    return out


# --- reaching them -----------------------------------------------------------------------------------

def track(uid) -> list:
    """
    After each week: dreams reached since last time, with the player's age (kept in the life story as
    dreams_reached {key: age}). Returned for the week's receipt, so the app can celebrate them.
    """
    from app.game import life, story
    uid = str(uid)
    d, _ = story.load(uid)
    mine = chosen(d)
    if not mine or variant(uid) == 'control':
        return []
    before = d.get('dreams_reached') or {}
    todo = [k for k in mine if k not in before]
    if not todo:
        return []
    f = _facts(uid, d, life._clock_week(uid))
    done = [k for k in todo if status(k, f, d)['done']]
    if not done:
        return []
    new = []

    def apply(data):
        new.clear()
        reached = data.setdefault('dreams_reached', {})
        for k in done:
            if k not in reached:
                reached[k] = f.get('age')
                new.append(k)

    story.mutate(uid, apply)
    return [{'key': k, 'emoji': DREAMS[k][0], 'title': DREAMS[k][1], 'age': f.get('age')} for k in new]


def summary_fields(uid) -> dict:
    """For the life summary and the Hall of Lives: each dream, and the age it was reached (or not)."""
    from app.game import life, story
    uid = str(uid)
    d, _ = story.load(uid)
    mine = chosen(d)
    if not mine:
        return {}
    reached = dict(d.get('dreams_reached') or {})
    open_ = [k for k in mine if k not in reached]
    if open_:   # reached in the very last week
        f = _facts(uid, d, life._clock_week(uid))
        for k in open_:
            if status(k, f, d)['done']:
                reached[k] = f.get('age')
    return {'dreams': [{'key': k, 'emoji': DREAMS[k][0], 'title': DREAMS[k][1], 'reached': k in reached,
                        'age': reached.get(k)} for k in mine]}
