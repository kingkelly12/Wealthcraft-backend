"""
Retire Mum: a life goal. Mum works long shifts as a nurse's aide; you can help her stop.

She's AGE_GAP years older than you. From about 20 a life event ("Mum Fell Asleep in Her Uniform")
can start the dream; from then on the Life tab shows Mum's Freedom.

Her month costs NEED and her savings and pension cover PENSION, both in game-start dollars, rising
with prices like everything else (economy.INFLATION). The gap is what you cover, two ways:

* Mum's Freedom Fund: money you put in grows GROWTH a year; it can safely pay her DRAW a year
  (the 4% rule). Slow, then strong. It's her retirement money: she only draws on it once she has
  retired (until then it grows, and counts towards how ready she is).
* A monthly allowance from your own money. Fast, but it rests on your job: miss a month and she
  slides back, and Mum notices.

Tuned so about $1,000 a month in total (an allowance and fund top-ups, ~15% of a mid-level salary)
retires her in 8-10 game years; a fund alone takes 13+, an allowance alone is quick but fragile.

Coverage = (allowance + what the fund can safely pay) / the gap. At 25% she drops the night shifts,
at 60% she goes part-time, at 100% she retires. Below 80% of a stage's mark for DROP_AFTER months in
a row she slides back a stage (prices rise; an allowance that stays the same covers less each year).

Health cover for her (the mom_cover flag) costs COVER a month; without it, her yearly health scare
("Mum's Hospital Visit") eats the fund. Money for Mum is hers: it isn't in your net worth.

Everything lives in the life story (player_story.data['mom']), so it resets with a new life:
    {started, fund, allowance, stage, best, seen, low_months, missed, retired_at, last_month}
"""
import logging
import random
from decimal import Decimal

from app import supabase
from app.services.balance_service import BalanceService
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

AGE_GAP = 27
JOB = "nurse's aide"
NEED = Decimal('1100')       # her month, in game-start dollars
PENSION = Decimal('500')     # what her savings and pension pay her a month
COVER = Decimal('45')        # health cover for her, a month
GROWTH = 0.08                # the fund, a year
DRAW = Decimal('0.04')       # what the fund can safely pay a year (the 4% rule)
MONTHS_PER_YEAR = 13         # game months: every 4th of 52 weeks
INFLATION = 1.05             # a game year (economy.INFLATION)
DREAM_FROM_AGE = 20

STAGES = ['working', 'no_nights', 'part_time', 'retired']
MARK = {'working': 0.0, 'no_nights': 0.25, 'part_time': 0.6, 'retired': 1.0}
DROP_AFTER = 2               # months in a row below 80% of the stage's mark
STAGE_INFO = {
    'working': {'emoji': '😮‍💨', 'title': 'Working double shifts', 'line': 'Twelve-hour shifts, nights included. Her feet hurt.'},
    'no_nights': {'emoji': '🌙', 'title': 'No more night shifts', 'line': 'She sleeps at night now. Like a person.'},
    'part_time': {'emoji': '🌤️', 'title': 'Part-time', 'line': 'Three days a week. She joined a choir. It is loud.'},
    'retired': {'emoji': '🏖️', 'title': 'Retired', 'line': 'Mum is retired. She texts you photos of her garden at 6am.'},
}
MILESTONE_EVENT = {'no_nights': 'Mum Dropped the Night Shifts', 'part_time': 'Mum Went Part-Time', 'retired': "Mum's Retirement Party"}
SLIDE_EVENT = 'Mum Picked Up Shifts Again'
HOSPITAL_EVENT = "Mum's Hospital Visit"
CAREFUL_EVENT = 'Look After Yourself First, Baby'
HOSPITAL_ODDS = 1 / MONTHS_PER_YEAR   # about once a game year
HOSPITAL_COVERED = 'mom_hospital_covered'   # flag: she had cover when the hospital visit happened
CAREFUL_EVERY_WEEKS = 26
MAX_ALLOWANCE_TIMES_GAP = 2


class MomError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _d(x) -> Decimal:
    return Decimal(str(x or 0))


def _cents(x) -> Decimal:
    return _d(x).quantize(Decimal('0.01'))


def game_years(week) -> float:
    """Years of prices rising, the same count the monthly job uses (week / 52)."""
    return max(0.0, int(week) / 52)


def numbers(week) -> dict:
    """Her month in today's prices: {'need', 'pension', 'gap', 'cover'}."""
    rise = _d(INFLATION ** min(game_years(week), 40))
    need, pension = _cents(NEED * rise), _cents(PENSION * rise)
    return {'need': need, 'pension': pension, 'gap': need - pension, 'cover': _cents(COVER * rise)}


def fund_pays(fund) -> Decimal:
    """What the fund can safely pay her a month."""
    return _cents(_d(fund) * DRAW / MONTHS_PER_YEAR)


def coverage(m, gap) -> float:
    gap = _d(gap)
    if gap <= 0:
        return 1.0
    return float((_d(m.get('allowance')) + fund_pays(m.get('fund'))) / gap)


def stage_for(cov) -> str:
    return [s for s in STAGES if cov >= MARK[s]][-1]


def _new() -> dict:
    return {'fund': 0.0, 'allowance': 0.0, 'stage': 'working', 'best': 'working', 'seen': 'working',
            'low_months': 0, 'missed': 0, 'retired_at': None, 'last_month': None}


def start(d, week):
    """The dream begins (the mom_dream effect). Safe to repeat."""
    if not d.get('mom'):
        d['mom'] = {**_new(), 'started': int(week)}
        return True
    return False


def _settle(d, week, age, cov, monthly):
    """
    Move her stage for this coverage: up at once, down only after DROP_AFTER low months (monthly
    checks only). Schedules the milestone or slide event. Returns the new stage.
    """
    m = d['mom']
    now = m.get('stage') or 'working'
    target = stage_for(cov)
    i, t = STAGES.index(now), STAGES.index(target)
    if t > i:
        m['stage'] = target
        m['low_months'] = 0
        if STAGES.index(target) > STAGES.index(m.get('best') or 'working'):
            m['best'] = target
            d.setdefault('followups', []).append({'title': MILESTONE_EVENT[target], 'week': int(week)})
            if target == 'retired' and m.get('retired_at') is None:
                m['retired_at'] = age
    elif monthly and i > 0 and cov < MARK[now] * 0.8:
        m['low_months'] = int(m.get('low_months') or 0) + 1
        if m['low_months'] >= DROP_AFTER:
            m['stage'] = STAGES[i - 1]
            m['low_months'] = 0
            d.setdefault('followups', []).append({'title': SLIDE_EVENT, 'week': int(week)})
    elif monthly:
        m['low_months'] = 0
    return m['stage']


# --- reading --------------------------------------------------------------------------------------

def _where(uid):
    """(story data, week, player's age)."""
    from app.game import life, story
    d, _ = story.load(uid)
    week = life._clock_week(str(uid))
    cur = life.current_life(str(uid))
    age = life.age_at(week, cur['start_age'])['years'] if cur else None
    return d, week, age


def view(uid) -> dict:
    """Mum's Freedom, for the Life tab."""
    from app.game import story
    d, week, age = _where(uid)
    mom_age = (age + AGE_GAP) if age is not None else None
    m = d.get('mom')
    n = numbers(week)
    base = {'mom_age': mom_age, 'job': JOB, 'player_age': age, 'started': bool(m)}
    if not m:
        return {**base, 'dream_from_age': DREAM_FROM_AGE}
    cov = coverage(m, n['gap'])
    stage = m.get('stage') or 'working'
    nxt = next((s for s in STAGES if MARK[s] > MARK[stage]), None)
    allowance = _d(m.get('allowance'))
    # The fund that would retire her on its own, alongside the allowance she has now.
    fund_needed = _cents(max(Decimal('0'), n['gap'] - allowance) * MONTHS_PER_YEAR / DRAW)
    return {
        **base,
        'stage': stage,
        'stage_info': STAGE_INFO[stage],
        'stages': [{'key': s, 'mark': MARK[s], **STAGE_INFO[s], 'reached': STAGES.index(s) <= STAGES.index(m.get('best') or 'working')}
                   for s in STAGES],
        'next': {'key': nxt, 'mark': MARK[nxt], **STAGE_INFO[nxt]} if nxt else None,
        'coverage': round(min(cov, 9.99), 4),
        'need': float(n['need']), 'pension': float(n['pension']), 'gap': float(n['gap']),
        'fund': float(_cents(m.get('fund'))), 'fund_pays': float(fund_pays(m.get('fund'))),
        'fund_needed': float(fund_needed),
        'allowance': float(allowance),
        'max_allowance': float(n['gap'] * MAX_ALLOWANCE_TIMES_GAP),
        'cover': story.flag_on(d, 'mom_cover', week), 'cover_cost': float(n['cover']),
        'missed': int(m.get('missed') or 0),
        'retired_at': m.get('retired_at'),
        # A stage reached since the app last celebrated one.
        'celebrate': stage if STAGES.index(m.get('best') or 'working') > STAGES.index(m.get('seen') or 'working') and stage == m.get('best') else None,
    }


def summary_fields(uid) -> dict:
    """For the life summary and legacy: did you retire Mum, and when."""
    from app.game import story
    m = (story.load(uid)[0] or {}).get('mom') or {}
    return {'mom_stage': m.get('best') if m else None, 'mom_retired': m.get('best') == 'retired',
            'mom_retired_at': m.get('retired_at')}


# --- doing ----------------------------------------------------------------------------------------

def _amount(x) -> Decimal:
    """A dollar amount from the app, or VALIDATION_ERROR (also for NaN and Infinity)."""
    if x is None or isinstance(x, bool) or (isinstance(x, str) and not x.strip()):
        raise MomError('VALIDATION_ERROR', 'Pick an amount.')
    try:
        amount = _cents(x)
    except Exception:
        raise MomError('VALIDATION_ERROR', 'Pick an amount.')
    if not amount.is_finite():
        raise MomError('VALIDATION_ERROR', 'Pick an amount.')
    return amount


def _need_started(d):
    if not d.get('mom'):
        raise MomError('NOT_STARTED', "Mum's Freedom starts with a life event, from age 20.", 409)


def _careful(uid, d, week, balance_after):
    """Helping Mum before you have a safety net: she worries (a follow-up from her, now and then)."""
    from app.game import story
    if story.flag_on(d, 'mom_careful', week):
        return
    prof = supabase.table('profiles').select('monthly_income').eq('user_id', str(uid)).limit(1).execute().data
    income = _d((prof[0] if prof else {}).get('monthly_income'))
    debts = supabase.table('liabilities').select('interest_rate, remaining_balance').eq('user_id', str(uid)) \
        .gt('remaining_balance', 0).execute().data or []
    pricey = any(float(x.get('interest_rate') or 0) >= 15 for x in debts)
    if pricey or balance_after < max(income, Decimal('500')):
        d['flags']['mom_careful'] = week + CAREFUL_EVERY_WEEKS
        d.setdefault('followups', []).append({'title': CAREFUL_EVENT, 'week': week + 1})


def add_to_fund(uid, amount) -> dict:
    from app.game import story
    amount = _amount(amount)
    if amount <= 0:
        raise MomError('VALIDATION_ERROR', 'Pick an amount.')
    d, week, age = _where(uid)
    _need_started(d)
    balance = _d(BalanceService.get_current_balance(str(uid)))
    if amount > balance:
        raise MomError('INSUFFICIENT_FUNDS', f"You have ${balance:,.2f}.", 400)
    BalanceService.subtract_balance(str(uid), amount, "Mum's Freedom Fund", category='mom_fund')
    gap = numbers(week)['gap']

    def apply(data):
        if not data.get('mom'):
            return False
        data['mom']['fund'] = float(_cents(_d(data['mom'].get('fund')) + amount))
        _settle(data, week, age, coverage(data['mom'], gap), monthly=False)
        _careful(uid, data, week, balance - amount)

    try:
        saved = story.mutate(uid, apply).get('mom')
    except Exception:
        saved = None
    if not saved:   # a new life started in between, or the save failed: give the money back
        BalanceService.add_balance(str(uid), amount, "Mum's Freedom Fund (returned)", category='mom_fund')
        raise MomError('OPERATION_FAILED', "Couldn't add to her fund. Your money is back in your account.", 500)
    return view(uid)


def set_allowance(uid, amount) -> dict:
    from app.game import story
    amount = _amount(amount)
    d, week, age = _where(uid)
    _need_started(d)
    gap = numbers(week)['gap']
    if amount < 0 or amount > gap * MAX_ALLOWANCE_TIMES_GAP:
        raise MomError('VALIDATION_ERROR', f'Between $0 and ${gap * MAX_ALLOWANCE_TIMES_GAP:,.0f} a month.')
    balance = _d(BalanceService.get_current_balance(str(uid)))

    def apply(data):
        if not data.get('mom'):
            return False
        before = _d(data['mom'].get('allowance'))
        data['mom']['allowance'] = float(amount)
        _settle(data, week, age, coverage(data['mom'], gap), monthly=False)
        if amount > before:
            _careful(uid, data, week, balance - amount)

    story.mutate(uid, apply)
    return view(uid)


def set_cover(uid, on) -> dict:
    from app.game import story
    d, week, _ = _where(uid)
    _need_started(d)

    def apply(data):
        if on:
            data['flags']['mom_cover'] = None
        else:
            data['flags'].pop('mom_cover', None)

    story.mutate(uid, apply)
    return view(uid)


def seen(uid) -> dict:
    """The app celebrated her latest stage."""
    from app.game import story

    def apply(data):
        m = data.get('mom')
        if not m or m.get('seen') == m.get('best'):
            return False
        m['seen'] = m.get('best')

    story.mutate(uid, apply)
    return view(uid)


# --- the month ------------------------------------------------------------------------------------

def for_month(uid):
    """What month() reads: (story data, the player's age; None when Mum's Freedom hasn't started)."""
    from app.game import life, story
    d, _ = story.load(uid)
    if not d.get('mom'):
        return d, None
    now, cur = parallel(lambda: life._clock_week(str(uid)), lambda: life.current_life(str(uid)))
    return d, life.age_at(now, cur['start_age'])['years'] if cur else None


def month(uid, week, summ, rng=None, known=None):
    """
    Her month, on your payday: the fund grows, your allowance and her cover are paid, she draws what
    she needs from the fund, and her stage moves. summ: the month's receipt (jobs/monthly_loan_deductions).
    known: for_month(uid), if already read.
    """
    from app.game import cast, story
    rng = rng or random.Random()
    uid = str(uid)
    d, age = known or for_month(uid)
    m = d.get('mom')
    if not m or m.get('last_month') == int(week):
        return None
    n = numbers(week)

    paid = Decimal('0')
    allowance = _d(m.get('allowance'))
    missed = False
    if allowance > 0:
        if BalanceService.try_subtract(uid, allowance, 'Allowance for Mum', category='family'):
            summ.debit(allowance, 'Allowance for Mum', note=STAGE_INFO[m.get('stage') or 'working']['title'])
            paid = allowance
        else:
            missed = True
            summ.missed(allowance, 'Missed: allowance for Mum', f'⚠️ Missed Mum\'s allowance (${allowance:,.2f})')
            cast.adjust(uid, 'mom', -8)

    cover_on = story.flag_on(d, 'mom_cover', week)
    cover_lapsed = False
    if cover_on:
        if BalanceService.try_subtract(uid, n['cover'], "Mum's health cover", category='family'):
            summ.debit(n['cover'], "Mum's health cover")
        else:
            cover_lapsed = True
            summ.missed(n['cover'], "Missed: Mum's health cover", "⚠️ Mum's health cover lapsed")

    hospital = rng.random() < HOSPITAL_ODDS

    def apply(data):
        mm = data.get('mom')
        if not mm or mm.get('last_month') == int(week):
            return False
        fund = _d(mm.get('fund'))
        safe = fund_pays(fund)
        fund = fund * _d((1 + GROWTH) ** (1 / MONTHS_PER_YEAR))
        # Retired, she lives on it: only what the allowance doesn't cover, never more than is safe.
        draw = min(safe, max(Decimal('0'), n['gap'] - paid)) if mm.get('stage') == 'retired' else Decimal('0')
        mm['fund'] = float(_cents(max(Decimal('0'), fund - draw)))
        if missed:
            mm['missed'] = int(mm.get('missed') or 0) + 1
        if cover_lapsed:
            data['flags'].pop('mom_cover', None)
        cov = float((paid + safe) / n['gap']) if n['gap'] > 0 else 1.0
        _settle(data, week, age, cov, monthly=True)
        if hospital and not any(f['title'] == HOSPITAL_EVENT for f in data.get('followups') or []):
            data['followups'].append({'title': HOSPITAL_EVENT, 'week': int(week) + 1})
            # The bill depends on the cover she had when it happened, not cover bought afterwards.
            if cover_on and not cover_lapsed:
                data['flags'][HOSPITAL_COVERED] = None
            else:
                data['flags'].pop(HOSPITAL_COVERED, None)
        mm['last_month'] = int(week)

    story.mutate(uid, apply)
    return True
