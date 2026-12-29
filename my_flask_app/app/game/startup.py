"""
Startups: from an idea to an exit (docs/STARTUP_SPEC.md). The maths is in app/game/startup_engine.py; this module
runs it for a player: founding, the weekly "Run your startup" card, each week's settlement and receipt line, the
"Your startup" texts, raising money, offers, the crunch, pivots and the endings.

Company cash is the company's own: it never shows in the founder's balance. Only the founder's salary, money they
put in and what they take home from a sale move personal cash.

Randomness is seeded by player, company and week (and the offer or text it's for), so a replayed request can't
re-roll anything.
"""
import logging
import random
import copy
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import supabase
from app.game import startup_engine as E
from app.utils.perf import parallel
from app.game import startup_lines as L
from app.services.balance_service import BalanceService

logger = logging.getLogger(__name__)

FOUNDING_FEE = 500
MIN_MONEY_IN = 1000
TEXT_OPEN_WEEKS = 4
NO_REPLY_MORALE = -3
OFFER_WEEKS = 3
ROUND_GRACE = timedelta(hours=2)     # a backer round whose time is up is finished within this
TERM_SHEET_WEEKS = 2
TIP_AFTER_WEEKS = 4
TIP_EVERY_WEEKS = 8
MAX_EXPERIENCE = 3
SALARY_NORMAL = {'build': 800, 'fit': 2500, 'grow': 6000, 'scale': 9000, 'lead': 12000}   # a month, before investors frown
TAX_RATE = Decimal('0.15')
CLOSING_WEEKS = {'acquisition': 4, 'steady': 3}      # due diligence before a sale closes (section 27.1)
RETRADE_WEEKS = 2
EARNOUT = dict(now=.75, later=.65, weeks=104, title='General Manager', salary=85000)   # section 27.2
BIG = dict(ask=.04, every=52, size=.6, slow=-.2, slow_weeks=6, renew=52, discount=.8, answer_weeks=4)  # section 27.4


class StartupError(Exception):
    def __init__(self, code, message, status=400, data=None):
        super().__init__(message)
        self.code, self.message, self.status, self.data = code, message, status, data


def _now():
    return datetime.now(timezone.utc).isoformat()


def _money(x):
    return Decimal(str(x)).quantize(Decimal('0.01'))


def _rng(*parts):
    return random.Random(':'.join(str(p) for p in parts))


def _life_number(uid):
    try:
        res = supabase.table('player_lives').select('life_number').eq('user_id', str(uid)).eq('is_current', True).limit(1).execute()
        return int(res.data[0]['life_number']) if res.data else 0
    except Exception:
        return 0


def _clock_week(uid):
    rows = supabase.table('player_game_clock').select('week').eq('user_id', str(uid)).limit(1).execute().data
    return int(rows[0]['week']) if rows else 1


def current(uid):
    rows = supabase.table('startups').select('*').eq('founder_id', str(uid)).eq('status', 'running').limit(1).execute().data
    return rows[0] if rows else None


LEVELS = {'morale': 70, 'conf': 60, 'brand': 50}      # where each starts


def _level(s, key):
    """Morale, investor confidence or brand. 0 is a real value: only a missing one gets the starting level."""
    v = s.get(key)
    return float(LEVELS[key] if v is None else v)


SETTLING_SECONDS = 60       # a settlement that died stops holding the company after this


def _settling(row):
    """Is this company's week being worked out right now (by someone else)? Nothing else may change it meanwhile."""
    at = (row.get('state') or {}).get('settling')
    if not at or row.get('_mine'):
        return False
    return (datetime.now(timezone.utc) - datetime.fromisoformat(at)).total_seconds() < SETTLING_SECONDS


def _busy(row):
    return StartupError('BUSY', "This week is still being worked out. Try again in a moment." if _settling(row) else
                        'The company changed while you were doing that. Take a look and try again.', 409)


def _start_settling(uid, row):
    """Hold the company while its week is worked out: from here every other change gets BUSY (and its money back), so none
    is overwritten when the week is saved. Returns the newest company, or None if it's gone."""
    for _ in range(5):
        if not row:
            return None
        row = {**row, '_mine': True}
        try:
            return _save(row, state={**row['state'], 'settling': _now()})
        except StartupError:            # something changed it just now: hold that version instead
            row = current(uid)
    raise _busy(row or {})


def _stop_settling(uid):
    """The week couldn't be saved: let go of the company."""
    try:
        row = current(uid)
        if row and row['state'].get('settling'):
            _save({**row, '_mine': True}, state={k: v for k, v in row['state'].items() if k != 'settling'})
    except Exception as e:              # it lets go by itself after SETTLING_SECONDS
        logger.warning(f'Startup of {uid} is still held after its week failed: {e}')


def _save(row, lock=True, **fields):
    """
    Write to the company. The whole state is written at once, so with `lock` this only goes through if nothing
    else changed the company since `row` was read: two requests at once can't undo each other (the second gets BUSY).
    """
    if lock and _settling(row):
        raise _busy(row)
    seen = row.get('updated_at')
    fields['updated_at'] = _now()
    q = supabase.table('startups').update(fields).eq('id', row['id'])
    if lock and seen:
        q = q.eq('updated_at', seen)
    if not q.execute().data and lock and seen:
        raise _busy({})
    row.update(fields)
    return row


def _put_in(uid, row, amount, **more):
    """The founder's money goes into the company (and comes back if that can't be saved). Ends a crunch it covers."""
    if _settling(row):              # (before the money moves, so there's nothing to refund)
        raise _busy(row)
    s = row['state']
    amt = _take_from_founder(uid, amount, f"Into {row['name']}")
    s['cash'] = float(s['cash']) + float(amt)
    s['put_in'] = float(s.get('put_in') or 0) + float(amt)
    _crunch_over(s)
    try:
        _save(row, state=s, **more)
    except Exception:
        BalanceService.add_balance(str(uid), amt, f"Into {row['name']} failed: refunded", category='startup')
        raise
    return amt


def _crunch_over(s):
    """Payroll is covered, wherever the money came from (your own, a round, a bridge): the crunch is over."""
    c = s.get('crunch')
    if c and float(s['cash']) >= 0:
        s['crunch'] = None
    elif c:
        c['short'] = round(-float(s['cash']), 2)


def _founder(uid):
    rows = supabase.table('player_founder').select('*').eq('user_id', str(uid)).limit(1).execute().data
    if rows:
        return rows[0]
    row = {'user_id': str(uid), 'experience': 0, 'founded': 0, 'best_exit': 0, 'history': [], 'badges': [], 'updated_at': _now()}
    try:
        supabase.table('player_founder').insert(row).execute()
    except Exception as e:
        if '23505' not in str(e) and 'duplicate' not in str(e).lower():
            raise
        return supabase.table('player_founder').select('*').eq('user_id', str(uid)).limit(1).execute().data[0]
    return row


def _founder_earnout(uid):
    """The founder's earn-out, read only (no founder row is made for players who never founded)."""
    try:
        rows = supabase.table('player_founder').select('earnout').eq('user_id', str(uid)).limit(1).execute().data
    except Exception as e:      # (e.g. the earnout column isn't there yet): skipped this week, never blocks it
        logger.warning(f'Earn-out lookup for {uid} failed: {e}')
        return None
    return (rows[0].get('earnout') if rows else None) or None


def _update_founder(uid, **fields):
    _founder(uid)
    supabase.table('player_founder').update({**fields, 'updated_at': _now()}).eq('user_id', str(uid)).execute()


def full_time_company(uid):
    """The name of the startup this player runs full-time, or None (a main job needs it to be a side project)."""
    try:
        row = current(uid)
    except Exception:
        return None
    return row['name'] if row and row.get('mode') == 'full' else None


def _current_jobs(uid):
    return supabase.table('jobs').select('id, kind').eq('user_id', str(uid)).eq('is_current', True).execute().data or []


def _has_job(uid, jobs=None):
    return any((j.get('kind') or 'job') != 'gig' for j in (_current_jobs(uid) if jobs is None else jobs))


def _gig_count(uid, jobs=None):
    """Gigs held now. A startup is your side gig: you can't found one while you have gigs, or take one while you run it."""
    return sum(1 for j in (_current_jobs(uid) if jobs is None else jobs) if j.get('kind') == 'gig')


def runs_startup(uid):
    """The name of the startup this player runs (any mode), or None. The jobs screen uses it to refuse gigs."""
    try:
        row = current(uid)
    except Exception:
        return None
    return row['name'] if row else None


def _pay_founder(uid, amount, reason):
    amount = _money(amount)
    if amount > 0:
        BalanceService.add_balance(str(uid), amount, reason, category='startup')
    return amount


def _amount(x, what='an amount'):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise StartupError('BAD_AMOUNT', f'Pick {what}.')
    if v != v or v < 0:
        raise StartupError('BAD_AMOUNT', f'Pick {what}.')
    return v


def _take_from_founder(uid, amount, reason):
    amount = _money(amount)
    if amount <= 0:
        return Decimal('0')
    if BalanceService.get_current_balance(str(uid)) < amount:
        raise StartupError('INSUFFICIENT_FUNDS', f"You don't have ${amount:,.0f} in your account.")
    BalanceService.subtract_balance(str(uid), amount, reason, category='startup')
    return amount


def unit(sector, one=False):
    u = E.SECTORS[sector]['unit']
    return u[:-1] if one else u


def fmt(x):
    x = float(x)
    if abs(x) >= 1e9:
        return f'${x / 1e9:,.2f}B'
    if abs(x) >= 1e6:
        return f'${x / 1e6:,.1f}M'
    if abs(x) >= 10_000:
        return f'${x / 1e3:,.0f}k'
    return f'${x:,.0f}'


# --- the climate --------------------------------------------------------------------------------------

def climate(uid, week, life=None):
    """Hot / normal / winter for this player's game: drifts every 13 weeks; a stock crash brings winter, a bull run heat."""
    life = _life_number(uid) if life is None else life
    c = 'normal'
    for q in range(1, int(week) // 13 + 1):
        r = _rng(uid, life, q, 'climate').random()
        c = {'hot': 'normal' if r < .45 else 'winter' if r < .55 else 'hot',
             'normal': 'hot' if r < .2 else 'winter' if r < .4 else 'normal',
             'winter': 'normal' if r < .4 else 'winter'}[c]
    try:
        ev = supabase.table('player_market_events').select('kind, week').eq('user_id', str(uid)) \
            .gte('week', int(week) - 13).execute().data or []
        kinds = {e['kind'] for e in ev}
        if 'stock_crash' in kinds:
            c = 'winter'
        elif 'bull_run' in kinds:
            c = 'hot'
    except Exception:
        pass
    return c


def hot_sector(uid, week, life=None):
    """One sector is in fashion each game year."""
    year = (int(week) - 1) // 52
    return _rng(uid, _life_number(uid) if life is None else life, year, 'hot_sector').choice(list(E.SECTORS))


CLIMATE_LINE = {'hot': '🔥 Investors are excited right now', 'normal': 'Investors are in a normal mood',
                'winter': '🥶 A funding winter: investors are cautious'}


# --- founding ---------------------------------------------------------------------------------------

def _deal(uid, life, n, sector, extra=0):
    """The ideas offered for a sector: three (plus one per level of founder experience). Hidden numbers included."""
    rng = _rng(uid, life, n, sector, 'ideas')
    pool = list(L.IDEAS[sector])
    rng.shuffle(pool)
    out = []
    for i, (key, pitch, customer, price) in enumerate(pool[:3 + extra]):
        r = _rng(uid, life, n, sector, key)
        proven = key in L.PROVEN_IDEAS
        market = E.roll_market(r, sector, proven)
        out.append({'index': i, 'key': key, 'pitch': pitch, 'customer': customer, 'price': price, 'proven': proven,
                    'pmf': E.roll_pmf(r, proven=proven), 'market': market, 'hint': E.market_hint(r, sector, market)})
    return out


def _cofounders(uid, life, n):
    rng = _rng(uid, life, n, 'cofounders')
    names = rng.sample(L.FIRST_NAMES, 3)
    skills = rng.sample(list(L.COFOUNDER_SKILL), 3)
    traits = rng.sample(list(L.TRAITS), 3)
    return [{'index': i, 'name': names[i], 'skill': skills[i], 'skill_label': L.COFOUNDER_SKILL[skills[i]],
             'trait': traits[i], 'trait_label': L.TRAITS[traits[i]], 'ask': round(rng.uniform(.20, .40), 2)} for i in range(3)]


def _public_idea(i):
    proven = L.PROVEN_IDEAS.get(i['key'])
    return {'index': i['index'], 'key': i['key'], 'pitch': i['pitch'], 'customer': i['customer'], 'price': i['price'],
            'hint': i['hint'], 'hint_label': L.HINT_LABEL[i['hint']],
            'proven': bool(proven), 'history': proven[0] if proven else None}


def founding_view(uid, life=None):
    uid = str(uid)
    f, life, cash, jobs = parallel(lambda: _founder(uid), lambda: _life_number(uid) if life is None else life,
                                   lambda: BalanceService.get_current_balance(uid), lambda: _current_jobs(uid))
    extra = min(MAX_EXPERIENCE, int(f.get('experience') or 0))
    n = int(f.get('founded') or 0)
    return {
        'sectors': [{'key': k, 'label': v['label'], 'emoji': v['emoji'], 'pitch': L.SECTOR_PITCH[k],
                     'ideas': [_public_idea(i) for i in _deal(uid, life, n, k, extra)]} for k, v in E.SECTORS.items()],
        'cofounders': _cofounders(uid, life, n),
        'fee': FOUNDING_FEE, 'min_money': MIN_MONEY_IN, 'cash': float(cash),
        'has_job': _has_job(uid, jobs), 'gigs': _gig_count(uid, jobs), 'experience': extra,
        'stats': ["Most startups close within 2 years.", "Founders who talk to customers early do better.",
                  "A big exit can change your life."],
        'history': (f.get('history') or [])[-5:],
    }


NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 &'.\-]{1,28}[A-Za-z0-9.]$")


def _check_name(name):
    name = ' '.join((name or '').split())
    if not NAME_RE.match(name):
        raise StartupError('BAD_NAME', 'Pick a name of 3 to 30 letters, numbers or spaces.')
    return name


def found(uid, sector, idea_index, name, money, mode='side', cofounder_index=None):
    uid = str(uid)
    if current(uid):
        raise StartupError('ALREADY_FOUNDED', 'You already run a startup. One at a time.', 409)
    if sector not in E.SECTORS:
        raise StartupError('BAD_SECTOR', 'Pick a sector.')
    name = _check_name(name)
    money = _money(money or 0)
    if money < MIN_MONEY_IN:
        raise StartupError('TOO_LITTLE', f'Put in at least ${MIN_MONEY_IN:,}.')
    if mode not in ('side', 'full'):
        mode = 'side'
    if mode == 'full' and _has_job(uid):
        raise StartupError('HAS_JOB', 'Going full-time means quitting your job first. Start it as a side project, or quit in Jobs.')
    if _gig_count(uid):
        raise StartupError('HAS_GIGS', 'A startup is your side gig. Drop your gigs in Jobs first.')
    if BalanceService.get_current_balance(uid) < money + FOUNDING_FEE:
        raise StartupError('INSUFFICIENT_FUNDS', f'You need ${money + FOUNDING_FEE:,.0f}: ${FOUNDING_FEE} to register and ${money:,.0f} to put in.')
    f = _founder(uid)
    life = _life_number(uid)
    extra = min(MAX_EXPERIENCE, int(f.get('experience') or 0))
    n = int(f.get('founded') or 0)
    ideas = _deal(uid, life, n, sector, extra)
    try:
        idea = ideas[int(idea_index)]
    except (TypeError, ValueError, IndexError):
        raise StartupError('BAD_IDEA', 'Pick one of the ideas.')
    co = None
    if cofounder_index is not None:
        try:
            co = _cofounders(uid, life, n)[int(cofounder_index)]
        except (TypeError, ValueError, IndexError):
            raise StartupError('BAD_COFOUNDER', 'Pick one of the co-founders, or none.')

    week = _clock_week(uid)
    holders = [{'key': 'founder', 'name': 'You', 'kind': 'common', 'share': 1.0 - (co['ask'] if co else 0)}]
    if co:
        holders.append({'key': 'cofounder', 'name': co['name'], 'kind': 'common', 'share': co['ask']})
    state = {
        'sector': sector, 'stage': 'build', 'pmf': idea['pmf'], 'market': idea['market'], 'quality': 0.0, 'customers': 0.0,
        'crowd': E.PROVEN['crowd'] if idea.get('proven') else 0,
        'cash': float(money), 'learning': 5.0 * extra, 'brand': 50, 'morale': 70, 'conf': 60.0,
        'licence': sector != 'fintech', 'built_paid': E.SECTORS[sector]['build_cost'] == 0,
        'week': week, 'age_weeks': 0, 'founder_salary': 0, 'topup_month': 0, 'put_in': float(money),
        'experience': extra, 'celebrate': [], 'talk_weeks': 0, 'max_team_before_fit': 0, 'rounds_failed': 0,
    }
    row = {
        'id': str(uuid.uuid4()), 'founder_id': uid, 'life_number': life, 'name': name, 'sector': sector,
        'idea': _public_idea(idea), 'stage': 'build', 'mode': mode, 'status': 'running', 'plan': dict(E.DEFAULT_PLAN),
        'state': state, 'holders': holders, 'team': [], 'cofounder': co, 'rounds': [], 'offers': [],
        'founded_week': week, 'created_at': _now(), 'updated_at': _now(),
    }
    _take_from_founder(uid, money + FOUNDING_FEE, f'Founded {name}')
    try:
        supabase.table('startups').insert(row).execute()
    except Exception:
        BalanceService.add_balance(uid, money + FOUNDING_FEE, f'Founding {name} failed: refunded', category='startup')
        raise
    _update_founder(uid, founded=n + 1)
    _text(uid, f"🚀 {name} is registered. You own {holders[0]['share'] * 100:.0f}%. The company has {fmt(money)} in the bank.\n"
               f"First week tip: talk to the people you want as customers before you build much.", week)
    _tell_followers(uid, name, row['id'])
    return row


def _tell_followers(uid, name, startup_id):
    """A new company goes on the founder's timeline, and their followers see it in their notifications
    screen (no push: founding is news, not an alert). It opens the company's page."""
    try:
        from app.services.push_notification_service import ExpoPushService
        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase, user_id=uid, move_type='start_startup', item_name=name, asset_id=startup_id, push=False)
    except Exception as e:   # never undoes the founding
        logger.warning(f'Startup follower update for {uid} failed: {e}')


# --- the view -----------------------------------------------------------------------------------------

def _power(row):
    return E.team_power(row.get('team') or [], row.get('cofounder'))


def _vested(row):
    """The shares that would count at a sale today: a co-founder vests over 4 years after a 1-year cliff; the pool counts what's granted."""
    s = row['state']
    age = int(s.get('age_weeks') or 0)
    out = {}
    for h in row.get('holders') or []:
        if h['key'] == 'cofounder':
            out['cofounder'] = h['share'] * (0 if age < 52 else min(1.0, age / 208))
        elif h['key'] == 'pool':
            granted = sum(float(p.get('equity') or 0) for p in row.get('team') or [])
            out['pool'] = min(h['share'], granted)
    return out


def founder_take(row, price):
    s = row['state']
    pay = E.waterfall(float(price) + max(0.0, float(s.get('cash') or 0)), row.get('holders') or [], float(s.get('debt') or 0), _vested(row))
    return pay.get('founder', 0.0), pay


def _last_weeks(startup_id, n=26):
    rows = supabase.table('startup_weeks').select('*').eq('startup_id', startup_id).order('week', desc=True).limit(n).execute().data or []
    return list(reversed(rows))


def _offer_view(row, o):
    out = {k: v for k, v in o.items() if k not in ('hidden',)}
    if o['kind'] in ('acquisition', 'steady', 'team', 'retrade'):
        mine, pay = founder_take(row, o['price'])
        out['you_get'] = round(mine, 2)
        out['tax'] = float(_money(Decimal(str(mine)) * TAX_RATE))
        out['investors_get'] = round(sum(v for k, v in pay.items() if k.startswith(('inv:', 'bridge:'))), 2)
    if o.get('earnout'):
        e = o['earnout']
        now, later = _earnout_split(row, e)
        out['earnout'] = {**e, 'you_get_now': round(now, 2), 'you_get_later': round(later, 2),
                          'tax_now': float(_money(Decimal(str(now)) * TAX_RATE))}
    return out


def _earnout_split(row, e):
    """An earn-out's (founder now, founder later): investors are paid first, from the money paid now."""
    now = founder_take(row, e['now'])[0]
    total = founder_take(row, float(e['now']) + float(e['later']))[0]
    return now, max(0.0, total - now)


def _diligence(row, s, since=None):
    """What a buyer checks while a sale closes (section 27.1): [{key, label, ok}], and the risk it fails. A company going
    public has its books checked the same way (app/game/listing.py): `since` is its run-up."""
    c = since or s.get('closing') or {}
    week = int(s.get('week') or 0)
    investors = E.has_investors(row.get('holders'))
    ok = {
        'books': not investors or not int(s.get('spin_debt') or 0),
        'loose': not [w for w in s.get('ignored') or [] if int(w) >= week - 13],
        'customers': float(s['customers']) >= .92 * float(c.get('customers_at') or 0),
        'big': E.big_share(s) < .25,
        'cash': not s.get('crunch') and not c.get('crunch_seen'),
    }
    checks = [{'key': k, 'label': L.DILIGENCE[k][0], 'ok': bool(v)} for k, v in ok.items()]
    risk = .06 + sum((.12 if x['key'] == 'books' else .10) for x in checks if not x['ok'])
    return checks, min(.6, risk)


def _closing_view(row, s, week):
    """week: the week being played now (the sale is decided when week `ends` is played)."""
    c = s.get('closing')
    if not c:
        return None
    checks, risk = _diligence(row, s)
    out = {k: c.get(k) for k in ('id', 'kind', 'buyer', 'price', 'ends', 'started')}
    out.update(weeks_left=max(1, int(c['ends']) - int(week) + 1), checks=checks,
               risk='low' if risk < .15 else 'medium' if risk < .3 else 'high')
    if c.get('earnout'):
        now, later = _earnout_split(row, c['earnout'])
        out['earnout'] = {**c['earnout'], 'you_get_now': round(now, 2), 'you_get_later': round(later, 2)}
    else:
        out['you_get'] = round(founder_take(row, c['price'])[0], 2)
    return out


def _alive_view(s, team, power, plan):
    """Default alive or dead (section 27.3), with its line. None before launch or while making money."""
    da = E.default_alive(s, team, power, plan['pace'], plan['price'])
    if not da or da['months_to_profit'] == 0:
        return None
    if da['alive']:
        line = f"🟢 Default alive: at this growth you'd make a profit in ~{max(1, round(da['months_to_profit']))} months, before the money runs out."
    elif da['months_short'] is not None:
        line = f"🔴 Default dead: at this growth the money runs out ~{max(1, round(da['months_short']))} months before you'd make a profit."
    else:
        line = "🔴 Default dead: at this growth you never make a profit. Grow faster, spend less, or raise."
    return {**da, 'line': line}


def _big_view(s):
    b = s.get('big')
    if not b:
        return None
    share = E.big_share(s)
    return {'name': b['name'], 'share': round(share, 3), 'month': round(float(b['week_rev']) * E.WPM, 2),
            'renewal_week': b.get('renewal'), 'warning': share >= .25}


def _backers_view(uid, row):
    """Raising from players. None if it can't be read (the rest of the screen still opens)."""
    try:
        from app.game import backers
        return backers.founder_view(uid, row)
    except Exception as e:
        logger.warning(f'Backer rounds of {uid} not read: {e}')
        return None


def _listing_view(uid, row, climate_now, week):
    """Going public. None if it can't be read (the rest of the screen still opens)."""
    try:
        from app.game import listing
        return listing.founder_view(uid, row, climate_now, week)
    except Exception as e:
        logger.warning(f'Going public for {uid} not read: {e}')
        return None


def view(uid, deck=None):
    """The Startup app screen: the company, or the founding screen's data. shares: what they hold in ones they took public."""
    from app.game import listing
    uid = str(uid)
    row, shares, week, life = parallel(lambda: current(uid), lambda: listing.my_shares(uid, 'founder'),
                                       lambda: _clock_week(uid), lambda: _life_number(uid))
    if not row:
        last, founding, earnout = parallel(lambda: last_outcome(uid, life), lambda: founding_view(uid, life), lambda: _earnout_view(uid))
        return {'startup': None, 'founding': founding, 'earnout': earnout, 'shares': shares,
                'last': last and {'name': last['name'], 'sector': last['sector'], 'outcome': last.get('outcome'),
                                  'celebrate': (last.get('state') or {}).get('celebrate') or []}}
    s = row['state']
    team = row.get('team') or []
    power = _power(row)
    plan = _plan(row)
    gross, parts = E.burn_parts(s, team, power, plan['pace'], plan['price'])
    runway = E.runway_months(s, team, power, plan['pace'], plan['price'])
    progress, gate = E.stage_progress(s, power, plan['price'])
    weeks, cl, talks, backing, earnout = parallel(
        lambda: _last_weeks(row['id']), lambda: climate(uid, week, life), lambda: _interview_view(uid, row, week, deck),
        lambda: _backers_view(uid, row), lambda: _earnout_view(uid))
    last = weeks[-1] if weeks else None
    holders = row.get('holders') or []
    post = float(s.get('post') or 0)
    r, why_not = E.can_raise(s, row['mode'])
    hot = hot_sector(uid, week, life)
    closing = bool(s.get('closing'))
    if closing:
        r, why_not = None, "You agreed not to raise while the sale closes."
    elif s.get('ipo'):
        r, why_not = None, "You're going public. The new shares bring the money in."
    pivot_ok = not closing and s['stage'] in ('build', 'fit') and int(s.get('pivots') or 0) < 2
    return {
        'startup': {
            'id': row['id'], 'name': row['name'], 'sector': row['sector'], 'sector_label': E.SECTORS[row['sector']]['label'],
            'emoji': E.SECTORS[row['sector']]['emoji'], 'idea': row['idea'], 'mode': row['mode'],
            'stage': s['stage'], 'stage_label': E.STAGE_LABEL[s['stage']], 'stages': [E.STAGE_LABEL[x] for x in E.STAGES],
            'progress': round(progress, 3), 'gate': gate, 'age_weeks': int(s.get('age_weeks') or 0),
            'cash': round(float(s['cash']), 2), 'put_in': round(float(s.get('put_in') or 0), 2),
            'runway_months': None if runway is None else round(runway, 1),
            'burn': {k: round(v * E.WPM, 2) for k, v in parts.items()}, 'gross_month': round(gross * E.WPM, 2),
            'customers': round(float(s['customers'])), 'unit': unit(row['sector']), 'arr': round(E.arr(s, plan['price']), 2),
            'quality': round(float(s['quality'])), 'brand': round(_level(s, 'brand')),
            'morale': round(_level(s, 'morale')), 'learning': round(float(s.get('learning') or 0)),
            'signal': (last or {}).get('signal') or None, 'fit_target': E.SECTORS[row['sector']]['target'],
            'chart': [{'week': w['week'], 'customers': float(w['customers']), 'revenue': float(w['revenue']),
                       'cash': float(w['cash_after'])} for w in weeks],
            'plan': plan, 'settings': settings_view(row),
            'cap_table': [{'key': h['key'], 'name': h['name'], 'kind': h.get('kind'), 'share': round(h['share'], 4)} for h in holders],
            'you_own': round(E.founder_share(holders), 4), 'valuation': post or None,
            'paper_value': round(E.paper_value(s, holders), 2),
            'team': [{**p, 'role_label': L.ROLE_LABEL[p['role']], 'emoji': L.ROLE_EMOJI[p['role']],
                      'trait_label': L.TRAITS.get(p.get('trait'), ''), 'salary': round(E.salary_week(p, s['stage']) * E.WPM)} for p in team],
            'cofounder': row.get('cofounder'),
            'founder_salary': float(s.get('founder_salary') or 0), 'salary_normal': SALARY_NORMAL[s['stage']],
            'topup_month': float(s.get('topup_month') or 0),
            'investor_confidence': round(_level(s, 'conf')) if E.has_investors(holders) else None,
            'funding': {'rounds': row.get('rounds') or [], 'next': r and E.ROUND_LABEL[r], 'next_key': r, 'why_not': why_not,
                        'raising': s.get('raising') and {**s['raising'], 'label': E.ROUND_LABEL.get(s['raising']['round'])}, 'climate': cl, 'climate_line': CLIMATE_LINE[cl],
                        'hot_sector': E.SECTORS[hot]['label'], 'is_hot': hot == row['sector']},
            'offers': [_offer_view(row, o) for o in row.get('offers') or []],
            'week': int(week), 'alerts': _alerts(row, week, plan)[1], 'runway_tone': _runway_tone(runway),
            'path': _path(s), 'goal': _goal(row, power, plan, (last or {}).get('signal') or None),
            'road': _road(s), 'launch_weeks': _launch_weeks(row, power, plan), 'interview': talks,
            'crunch': _crunch_view(s, team), 'two_year': _two_year(s),
            'team_buyout': None if closing else (lambda p: p and {'price': p, 'you_get': round(founder_take(row, p)[0], 2)})(E.team_buyout_price(s)),
            'can_pivot': pivot_ok, 'pivots': int(s.get('pivots') or 0),
            'celebrate': s.get('celebrate') or [],
            'backers': backing, 'listing': _listing_view(uid, row, cl, week),
            'closing': _closing_view(row, s, week), 'default_alive': _alive_view(s, team, power, plan), 'big_customer': _big_view(s),
        },
        'earnout': earnout, 'shares': shares,
    }


def _plan(row):
    """The week's plan. Before launch there's nobody to find or keep, so an old Sell or Fix plan builds
    instead, and pace and price (which only touch marketing and sign-ups) wait."""
    p = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    if row['state']['stage'] == 'build':
        p.update(focus=_early_focus(p['focus']), pace=E.DEFAULT_PLAN['pace'], price=E.DEFAULT_PLAN['price'])
    return p


def _early_focus(focus):
    return 'build' if focus in ('sell', 'fix') else focus


def _path(s):
    """The whole way in six steps, for the Startup screen: [{key, label, emoji, done}]."""
    done, live = s.get('milestones') or [], s['stage'] != 'build'
    return [{'key': 'idea', 'label': 'Idea', 'emoji': '💡', 'done': True},
            {'key': 'prototype', 'label': 'Prototype', 'emoji': '🧪', 'done': live or 'prototype' in done},
            {'key': 'tester', 'label': 'First tester', 'emoji': '👀', 'done': live or 'tester' in done},
            {'key': 'launch', 'label': 'Launch', 'emoji': '🚀', 'done': live},
            {'key': 'stay', 'label': 'Customers stay', 'emoji': '💚', 'done': s['stage'] in ('grow', 'scale', 'lead')},
            {'key': 'grow', 'label': 'Grow', 'emoji': '📈', 'done': s['stage'] == 'lead'}]


GOALS = (('prototype', 'A working prototype', 1 / 3), ('tester', 'A stranger tries it', 2 / 3), ('launch', 'Launch', 1))


def _goal(row, power, plan, signal=None):
    """The one next step, in plain words: {key, title, line, progress, weeks: {focus: weeks or None} or None}."""
    s, sec = row['state'], E.SECTORS[row['sector']]
    progress, gate = E.stage_progress(s, power, plan['price'])
    u = unit(row['sector'])
    out = {'line': None, 'progress': round(progress, 3), 'weeks': None}
    if s['stage'] == 'build':
        want, cash = E.production_need(row['sector']), max(0.0, float(s['cash']))
        if E.production_short(s):
            return {**out, 'key': 'production', 'title': 'Pay for your first production run', 'progress': round(min(1.0, cash / want), 3),
                    'line': f"It needs {fmt(want)} in the bank. You have {fmt(cash)}. Put money in, or raise a round."}
        need, at = E.launch_quality(row['sector']), float(s['quality']) / E.launch_quality(row['sector'])
        passed = s.get('milestones') or []
        start = 0.0
        for key, title, share in GOALS:
            if key not in passed:
                break
            start = share
        launch = key == 'launch'
        if launch and not s.get('built_paid', True) and cash < want:
            out['line'] = f"The first production run will need {fmt(want)} in the bank. You have {fmt(cash)}."
        return {**out, 'key': key, 'title': title, 'progress': round(max(0.0, min(1.0, (at - start) / (share - start))), 3),
                'weeks': {f: _launch_weeks(row, power, {'focus': f}) if launch
                          else E.weeks_to_launch(s, power, f, row['mode'], until=need * share) for f in ('build', 'talk')}}
    if s['stage'] == 'fit':
        if not s.get('licence', True) and s.get('fit_weeks', 0) >= E.FIT_WEEKS:
            return {**out, 'key': 'licence', 'title': 'Get your licence', 'line': gate}
        n, have, target = sec['fit_n'], round(float(s['customers'])), sec['target']
        good = int(s.get('fit_weeks') or 0)
        if have < n:
            line = f"You have {have:,} of the {n:,} {u} you need."
        elif good:
            line = f"They're staying: {good} of {E.FIT_WEEKS} good weeks in a row."
        elif signal:
            line = f"~{signal['retention'] * 100:.0f}% stay a month. You need {target * 100:.0f}% for {E.FIT_WEEKS} weeks."
        else:
            line = f"{target * 100:.0f}% must stay each month, {E.FIT_WEEKS} weeks in a row."
        return {**out, 'key': 'stay', 'title': 'Customers who stay', 'line': line}
    target = {'grow': 1e6, 'scale': 10e6, 'lead': 50e6}[s['stage']]
    return {**out, 'key': 'grow', 'title': f"${target / 1e6:.0f}M a year in revenue", 'line': f"You make {fmt(E.arr(s, plan['price']))} a year now."}


DID = {'build': 'Last week you built', 'sell': 'Last week you looked for customers', 'fix': 'Last week you looked after customers',
       'talk': 'Last week you learned from customers'}
HAPPENED = {'fit': 'they really are staying 🎯', 'launch': 'and you launched 🚀', 'paying': 'and got your first paying customer 💵',
            'tester': 'a stranger used it on their own 👀', 'prototype': 'the first prototype works 🧪'}
EXPECTED = ('new', 'churn', 'build', 'talk', *HAPPENED)
EVERYDAY = ('switch', 'raising', 'rivals')


def _what_happened(row, last):
    """Last week's choice and what came of it: {focus, line, also}. None in the first week."""
    focus = ((last or {}).get('plan') or {}).get('focus')
    if focus not in DID:
        return None
    u = lambda n: unit(row['sector'], n == 1)
    new, left = round(float(last['new'])), round(float(last['churned']))
    causes = [c for c in last.get('causes') or [] if c.get('fact')]
    big = next((HAPPENED[k] for k in HAPPENED if k in (last.get('events') or [])), None)
    said = big or {
        'build': 'the product got better' if any(c['key'] == 'build' for c in causes) else 'small steps forward on the product',
        'sell': f"{new:,} new {u(new)}" if new else 'nobody new this time',
        'fix': f"you lost {left:,}" if left else 'you lost nobody',
        'talk': 'you know better what they need',
    }[focus]
    up = lambda x: x[0].upper() + x[1:]
    # The rest of the news, the serious first: rivals come up most weeks and mustn't hide that people were let go.
    rest = sorted((c for c in causes if c['key'] not in EXPECTED), key=lambda c: (c['key'] in EVERYDAY, c['key'] != 'crunch'))
    return {'focus': focus, 'line': f"{DID[focus]}{' ' if said.startswith('and ') else ': '}{said}",
            'also': up(rest[0]['label']) if rest else None, 'reasons': [up(c['label']) for c in causes if c['key'] not in ('new', 'churn')]}


def _road(s):
    """The way to launch, while it's still ahead: [{key, label, emoji, done}]."""
    if s['stage'] != 'build':
        return None
    done = s.get('milestones') or []
    return [{'key': 'idea', 'label': 'Idea', 'emoji': '💡', 'done': True},
            {'key': 'prototype', 'label': 'Prototype', 'emoji': '🧪', 'done': 'prototype' in done},
            {'key': 'tester', 'label': 'First tester', 'emoji': '👀', 'done': 'tester' in done},
            {'key': 'launch', 'label': 'Launch', 'emoji': '🚀', 'done': False}]


def _launch_weeks(row, power, plan):
    """Weeks to launch at this focus, or None (launched, more than a year away, or waiting for money, which the gate says)."""
    s = row['state']
    if not s.get('built_paid', True) and float(s['cash']) < E.production_need(row['sector']):
        return None
    return E.weeks_to_launch(s, power, plan['focus'], row['mode'])


def _launch_by_focus(row, power):
    """The countdown for each focus, so the card can follow the one you tap. None once launched."""
    if row['state']['stage'] != 'build':
        return None
    return {f: _launch_weeks(row, power, {'focus': f}) for f in E.FOCUS}


# --- customer interviews (docs/STARTUP_SPEC.md section 28) ----------------------------------------------

def _talks(s, week):
    """The interviews so far, with this week's count started again when the week is new."""
    iv = {'asked': [], 'said': [], 'notes': [], 'heard': {}, **(s.get('interview') or {})}
    if int(iv.get('week') or -1) != int(week):
        iv.update(week=int(week), done=0)
    return iv


def _next_person(uid, row, week, iv):
    """Who's waiting to talk, and the three questions you could ask (one of each kind, in any order). The same until
    you ask one."""
    rng = _rng(uid, row['id'], week, iv['done'], 'interview')
    asked = iv['asked'][-8:]
    picks = []
    for grade, bank in (('good', L.ASK_GOOD), ('ok', L.ASK_OK), ('bad', L.ASK_BAD)):
        # Not one you asked lately: with a small bank, at least the last one of its kind is left out.
        keys = [q[0] for q in bank]
        lately = [k for k in asked if k in keys][-(len(bank) - 2):]
        picks.append((grade, rng.choice([q for q in bank if q[0] not in lately])))
    rng.shuffle(picks)
    return rng.choice(L.FIRST_NAMES), picks, rng


class _Deck:
    """This week's cards, read once at most and only if someone asks."""
    def __init__(self, uid, week):
        self.uid, self.week, self._row = uid, int(week), None

    @property
    def row(self):
        if self._row is None:
            self._row = (supabase.table('player_weeks').select('*').eq('user_id', self.uid).eq('week', self.week)
                         .limit(1).execute().data or [{}])[0]
        return self._row

    @property
    def card(self):
        return next((c for c in self.row.get('cards') or [] if c.get('kind') == 'startup'), None)

    @property
    def played(self):
        """Has the Run your startup card been played? Until then the plan on the company is last week's."""
        return bool(self.card and self.card.get('chosen'))

    def note_interviews(self, done):
        """The card shows how many you've done, so its link never promises a customer who isn't there."""
        try:
            card = self.card
            if not card:
                return
            from app.game import week_service
            noted = {**(card.get('startup') or {}), 'interviews_done': done}
            cards = [{**c, 'startup': noted} if c is card else c for c in self.row['cards']]
            if week_service._save_cards(self.row, cards) is None:       # a card was played at the same moment
                week_service._update_card(self.uid, self.week, card['id'], lambda c: c['startup'].update(interviews_done=done))
        except Exception as e:          # only a label on a card: never costs the interview
            logger.warning(f'Interview count on the card for {self.uid} failed: {e}')


def _interviews_left(row, week, deck, iv=None):
    """One a week, two in a Talk to customers week, until the company has found fit. It's a Talk week once this week's
    card says so (or in the founding week, which has no card). deck None: the card is only being dealt now."""
    s = row['state']
    if s['stage'] not in ('build', 'fit') or s.get('closing'):
        return 0
    iv = iv or _talks(s, week)
    talk = _plan(row)['focus'] == 'talk' and int(iv['done']) < 2 and deck is not None \
        and (int(week) <= int(row['founded_week']) or deck.played)
    return max(0, (2 if talk else 1) - int(iv['done']))


def _say(answers, tag, iv, rng):
    """One of these answers: one never heard, or the one heard longest ago. Remembers it in iv."""
    said = list(iv['said'])
    ids = [f'{tag}:{i}' for i in range(len(answers))]
    new = [i for i in ids if i not in said]
    pick = rng.choice(new) if new else min(ids, key=lambda i: len(said) - 1 - said[::-1].index(i))
    iv['said'] = ([x for x in said if x != pick] + [pick])[-90:]
    return answers[ids.index(pick)]


def _interview_view(uid, row, week, deck=None):
    s = row['state']
    deck = deck or _Deck(uid, week)
    if s['stage'] not in ('build', 'fit') or s.get('closing'):
        return None
    iv = _talks(s, week)
    out = {'left': _interviews_left(row, week, deck, iv), 'who': (row.get('idea') or {}).get('customer') or 'Your customers',
           'heard': {k: int(iv['heard'].get(k) or 0) for k in ('yes', 'maybe', 'no')}, 'notes': iv['notes'][-3:],
           'person': None, 'token': None, 'questions': [], 'more': None}
    if not out['left']:
        again = int(iv['done']) == 1 and int(week) > int(row['founded_week']) and not deck.played
        out['more'] = "Pick Learn from customers on this week's card, and one more person will talk to you." if again \
            else 'More people will talk to you next week.'
    if out['left']:
        name, picks, _ = _next_person(uid, row, week, iv)
        out.update(person=name, token=f"{week}:{iv['done']}", questions=[{'id': 'abc'[i], 'text': q[1]} for i, (_, q) in enumerate(picks)])
    return out


def interview(uid, token, choice):
    """Ask one of the three questions. A good one gets the truth (mostly); a bad one gets a polite yes."""
    uid = str(uid)
    row = _need(uid)
    s = row['state']
    week = _clock_week(uid)
    iv = _talks(s, week)
    deck = _Deck(uid, week)
    if not _interviews_left(row, week, deck, iv):
        raise StartupError('NO_INTERVIEW', 'Nobody else is free this week. More people next week.', 409)
    if token != f"{week}:{iv['done']}":
        raise StartupError('MOVED_ON', 'That conversation is over. Someone new is waiting.', 409)
    if choice not in ('a', 'b', 'c'):
        raise StartupError('BAD_QUESTION', 'Pick one of the questions.')
    name, picks, rng = _next_person(uid, row, week, iv)
    grade, (key, question, answers, why) = picks['abc'.index(choice)]
    heard = None
    if grade == 'good':
        heard = E.wanted(s)
        if rng.random() < .2:           # people differ: one answer isn't proof
            heard = {'yes': 'maybe', 'maybe': rng.choice(['yes', 'no']), 'no': 'maybe'}[heard]
        kind = L.customer_kind(row['sector'], (row.get('idea') or {}).get('key'))
        answer = _say(L.answers_for(answers[heard], kind), f'{key}:{heard}:{kind}', iv, rng)
        iv['heard'] = {**iv['heard'], heard: int(iv['heard'].get(heard) or 0) + 1}
    else:
        answer = _say(answers, key, iv, rng)
    learned = E.interview_learning(s, grade)
    s['learning'] = min(100.0, float(s.get('learning') or 0) + learned)
    s['last_talk'] = week
    if not int(iv['done']):             # a week with an interview is a week spent talking (the settlement won't count it again)
        s['talk_weeks'] = int(s.get('talk_weeks') or 0) + 1
    iv['done'] = int(iv['done']) + 1
    iv['asked'] = (list(iv['asked']) + [key])[-20:]
    iv['notes'] = (list(iv['notes']) + [{'name': name, 'question': question, 'answer': answer, 'grade': grade, 'heard': heard, 'week': week}])[-6:]
    s['interview'] = iv
    _save(row, state=s)
    if week > int(row['founded_week']):
        deck.note_interviews(iv['done'])
    return {'interview_result': {'name': name, 'question': question, 'answer': answer, 'grade': grade, 'heard': heard, 'why': why,
                                 'learned': round(learned, 1), 'capped': E.interview_learning(s, 'good') < .5}, **view(uid, deck)}


def _since_talk(row, week=None):
    """Weeks since the founder last talked to customers."""
    s = row['state']
    return int(week or s.get('week') or row['founded_week']) - int(s.get('last_talk') or row['founded_week'])


def _focus_options(row):
    """What you can do this week. Before launch only the two that help; each says what it does now."""
    s, u = row['state'], unit(row['sector'])
    build = {'key': 'build', 'label': 'Build', 'hint': 'a better product', 'emoji': '🔨', 'title': FOCUS_TITLE['build']}
    talk = {'key': 'talk', 'label': 'Learn', 'hint': 'learn what they need', 'emoji': '🎤', 'title': FOCUS_TITLE['talk']}
    if s['stage'] == 'build':
        weeks = _launch_by_focus(row, _power(row))
        away = lambda f: weeks[f] and f"Launch in about {weeks[f]} week{'' if weeks[f] == 1 else 's'}"
        slower = weeks['build'] and weeks['talk'] and weeks['talk'] > weeks['build']
        return [{**build, 'does': f"{away('build')}{', the fastest way' if slower else ''}" if away('build') else 'A better product, sooner'},
                {**talk, 'does': f"{away('talk')}, built for them" if away('talk') else 'Find out what people want before you build it'}]
    quiet = _since_talk(row) if s['stage'] == 'fit' else 0
    talk_line = f"It's been {quiet} weeks. Ask why people stay" if quiet >= TIP_AFTER_WEEKS else 'Find out why people stay or leave'
    return [{**build, 'does': 'More people join, fewer leave'},
            {'key': 'sell', 'label': 'Find', 'hint': 'more customers', 'emoji': '📣', 'title': FOCUS_TITLE['sell'], 'does': f"More new {u} this week"},
            {'key': 'fix', 'label': 'Keep', 'hint': 'fewer leave', 'emoji': '💚', 'title': FOCUS_TITLE['fix'],
             'does': 'Fewer leave, and a slightly better product'},
            {**talk, 'does': talk_line}]


def settings_view(row):
    out = [{'key': 'focus', 'label': 'This week', 'options': _focus_options(row)}]
    if row['mode'] == 'full' and row['state']['stage'] != 'build':     # nothing to sell yet: pace and price do nothing
        out += [{'key': 'pace', 'label': 'Pace', 'options': [
                    {'key': 'lean', 'label': 'Lean', 'hint': 'half the marketing'},
                    {'key': 'normal', 'label': 'Normal', 'hint': ''},
                    {'key': 'blitz', 'label': 'Blitz', 'hint': '2.5× marketing, −4 sanity'}]},
                {'key': 'price', 'label': 'Price', 'options': [
                    {'key': 'low', 'label': '−20%', 'hint': 'more sign up'},
                    {'key': 'usual', 'label': 'As is', 'hint': ''},
                    {'key': 'high', 'label': '+20%', 'hint': 'fewer sign up'}]}]
    plan = _plan(row)
    for o in out:
        o['value'] = plan[o['key']]
    for o in out[0]['options']:         # what the card says once you've picked it
        o['say'] = _this_week(row, {**plan, 'focus': o['key']})
    return out


# --- the weekly card ----------------------------------------------------------------------------------

FOCUS_TITLE = {'build': 'Build the product', 'sell': 'Find customers', 'fix': 'Keep customers', 'talk': 'Learn from customers'}
WEEK_OF = {'build': 'This week you build the product', 'sell': 'This week you look for customers', 'fix': 'This week you look after your customers',
           'talk': 'This week you learn from customers'}


def _this_week(row, plan):
    return f"{WEEK_OF[plan['focus']]}. 🚀{_second_talk(row, plan)}"


def _second_talk(row, plan):
    """What a Talk to customers week opens, for the card's outcome line."""
    s = row['state']
    ok = plan.get('focus') == 'talk' and s['stage'] in ('build', 'fit') and not s.get('closing')
    return ' A customer is ready to talk to you. 🎤' if ok else ''       # (one or two: you may have met one already)


def _runway_tone(runway):
    return 'green' if runway is None or runway >= 6 else 'amber' if runway >= 3 else 'red'


def _alerts(row, week, plan):
    """What to know this week: (lines for older apps, warnings with the most urgent first). The Startup screen's data
    has them too, so a card on screen drops a warning once it's dealt with."""
    s = row['state']
    notes, alerts = [], []

    def note(rank, key, text, tone='amber', act=False):
        """`notes` in this order for older apps; `alerts` by rank, so the card shows only the most urgent."""
        notes.append(text)
        alerts.append((rank, {'key': key, 'text': text, 'tone': tone, 'act': act}))
    if s.get('raising'):
        note(7, 'raising', f"Raising: investor meetings this week ({s['raising']['weeks_left']} weeks left in the round). The team works at 70%.")
    if s.get('crunch'):
        note(0, 'crunch', "⚠️ You can't make payroll. Decide in the Startup app, or it's decided for you at the end of the week.", 'red', True)
    if _two_year(s):
        note(2, 'two_year', f"{s['two_year'].get('years', 2)} years without {'a launch' if s['stage'] == 'build' else 'customers who stay'}. "
             f"Decide in the Startup app: close, or one more year.", 'amber', True)
    if s.get('closing'):
        c = s['closing']
        note(4, 'closing', f"📋 {c['buyer'][0].upper() + c['buyer'][1:]} is checking the company before the sale closes "
             f"({max(1, int(c['ends']) - int(week) + 1)} weeks left). Keep the numbers steady.")
    if s.get('ipo'):
        from app.game import listing
        ask = listing.alert(row)
        if ask:
            note(2, *ask, 'amber', True)
    big = _big_view(s)
    if big and big['warning']:
        note(6, 'big', f"🏢 {big['name']} is {big['share'] * 100:.0f}% of your revenue.")
    if [o for o in row.get('offers') or [] if o['kind'] != 'term_sheet']:
        note(1, 'offer', '🤝 You have an offer for the company. See it in the Startup app.', 'green', True)
    if [o for o in row.get('offers') or [] if o['kind'] == 'term_sheet']:
        note(3, 'term_sheet', '🧾 An investor wants in: their offer is waiting in the Startup app.', 'green', True)
    since_talk = _since_talk(row, s.get('week') or week)
    if s['stage'] in ('build', 'fit') and since_talk >= TIP_AFTER_WEEKS and plan['focus'] != 'talk':
        notes.append(f"💡 {since_talk} weeks since you talked to customers.")         # the new card says it on Learn from customers
    return notes, [a for _, a in sorted(alerts, key=lambda x: x[0])]


def run_card(uid, week):
    """The "Run your startup" card for this week's deck, or None (no startup, or founded during this week)."""
    uid = str(uid)
    row = current(uid)
    if not row or int(row['founded_week']) >= int(week):
        return None
    s = row['state']
    team = row.get('team') or []
    power = _power(row)
    plan = _plan(row)
    runway = E.runway_months(s, team, power, plan['pace'], plan['price'])
    progress, gate = E.stage_progress(s, power, plan['price'])
    weeks = _last_weeks(row['id'], 1)
    last = weeks[-1] if weeks else None
    teaser = ('⚠️ Payroll is due and the money is short' if s.get('crunch') else
              f"⏳ {runway:.0f} months of runway" if runway is not None else '💚 Making money')
    notes, alerts = _alerts(row, week, plan)
    keep = {'cash': 0, 'sanity': 0, 'income': 0}
    return {
        'kind': 'startup', 'category': 'startup', 'icon': '🚀', 'character': None,
        'title': f"Run {row['name']}", 'body': 'What will you do this week?',
        'teaser': teaser,
        'choices': [
            {'id': 'left', 'label': 'Same as last week', 'outcome': _this_week(row, plan), **keep},
            {'id': 'right', 'label': 'Go with this plan', 'outcome': 'Plan set. Back to work. 🚀', **keep},
        ],
        'startup': {
            'id': row['id'], 'name': row['name'], 'emoji': E.SECTORS[row['sector']]['emoji'], 'stage': E.STAGE_LABEL[s['stage']],
            'runway_months': None if runway is None else round(runway, 1), 'runway_tone': _runway_tone(runway),
            'cash': round(float(s['cash']), 2), 'customers': round(float(s['customers'])), 'unit': unit(row['sector']),
            'last': last and {'new': round(float(last['new'])), 'churned': round(float(last['churned'])), 'revenue': float(last['revenue']),
                              'costs': float(last['costs']), 'causes': (last.get('causes') or [])[:3]},
            'signal': (last or {}).get('signal') or None, 'fit_target': E.SECTORS[row['sector']]['target'],
            'progress': round(progress, 3), 'gate': gate, 'settings': settings_view(row), 'notes': notes,
            'road': _road(s), 'launch_weeks': _launch_weeks(row, power, plan), 'launch_by_focus': _launch_by_focus(row, power),
            'interviews_left': _interviews_left(row, week, None), 'interviews_done': int(_talks(s, week)['done']),
            'side_project': row['mode'] != 'full', 'last_focus': s.get('last_focus'),
            'default_alive': (_alive_view(s, team, power, plan) or {}).get('line'),
            'goal': _goal(row, power, plan, (last or {}).get('signal') or None), 'happened': _what_happened(row, last),
            'alerts': alerts, 'week': int(week),
        },
    }


def apply_plan(uid, plan):
    """The card's plan {focus, pace, price}. A side project only sets its focus. Returns the card's outcome line."""
    row = current(uid)
    if not row or not isinstance(plan, dict):
        return 'Back to work. 🚀'
    allowed = {'focus': set(E.FOCUS), 'pace': set(E.PACE), 'price': set(E.PRICE)}
    if row['mode'] != 'full' or row['state']['stage'] == 'build':
        allowed = {'focus': allowed['focus']}
    cur = _plan(row)
    said, changed = [], False
    for k, v in plan.items():
        if k == 'focus' and row['state']['stage'] == 'build':
            v = _early_focus(v)
        if k in allowed and v in allowed[k] and cur.get(k) != v:
            cur[k] = v
            changed = True
            if k != 'focus':
                said.append({'lean': 'at a lean pace', 'normal': 'at a normal pace', 'blitz': 'at a blitz pace', 'low': 'with prices down 20%',
                             'usual': 'at the usual price', 'high': 'with prices up 20%'}[v])
    if not changed:
        return _this_week(row, cur)
    _save(row, plan=cur)
    warn = ' Changing plans slows the team down this week.' if 'focus' in plan and cur['focus'] != row['state'].get('last_focus') \
        and cur['focus'] != 'talk' and row['state'].get('last_focus') else ''
    return f"{', '.join([WEEK_OF[cur['focus']], *said])}.{warn} 🚀{_second_talk(row, cur)}"


# --- the week ---------------------------------------------------------------------------------------

# Badges a founder keeps for good, shown on their profile (section 15.3).
BADGES = {'scale': ('📈', '$1M ARR'), 'lead': ('🏆', '$10M ARR'), 'unicorn': ('🦄', 'Unicorn'), 'exit': ('🎉', 'Sold a startup'),
          'listed': ('🔔', 'Took a startup public')}
PER_COMPANY = ('exit', 'listed')      # a founder can earn these again with another company


def _badge(uid, key, company, week):
    """Give a badge once (selling and going public: once per company)."""
    if key not in BADGES:
        return
    try:
        f = _founder(uid)
        have = list(f.get('badges') or [])
        if any(b['key'] == key and (key not in PER_COMPANY or b.get('company') == company) for b in have):
            return
        emoji, title = BADGES[key]
        new = have + [{'key': key, 'emoji': emoji, 'title': title, 'company': company, 'week': week}]
        exits = [b for b in new if b['key'] in PER_COMPANY]
        _update_founder(uid, badges=[b for b in new if b['key'] not in PER_COMPANY] + exits[-50:])
    except Exception as e:
        logger.warning(f"Founder badge failed: {e}")


def founder_badges(uid):
    """For the profile: one chip per kind of badge, newest company named, with a count for exits."""
    try:
        rows = supabase.table('player_founder').select('badges').eq('user_id', str(uid)).limit(1).execute().data
    except Exception:
        return []
    have = (rows[0].get('badges') if rows else None) or []
    out = []
    for key in ('unicorn', 'listed', 'exit', 'lead', 'scale'):
        mine = [b for b in have if b.get('key') == key]
        if mine:
            emoji, title = BADGES[key]
            out.append({'key': key, 'emoji': emoji, 'title': title if len(mine) == 1 else f"{title} ×{len(mine)}",
                        'company': mine[-1].get('company')})
    # $10M ARR implies $1M: show only the bigger one.
    if any(b['key'] == 'lead' for b in out):
        out = [b for b in out if b['key'] != 'scale']
    return out


def _celebrate(s, key, title, body, week):
    s['celebrate'] = (list(s.get('celebrate') or []) + [{'key': key, 'title': title, 'body': body, 'week': week}])[-6:]


def settle_week(uid, week):
    """
    The week you just played, for your startup. Returns the receipt line {label, detail, amount, sanity, ...} or
    None. amount is what moved in your own account (salary in, a top-up out, an earn-out paid).
    """
    uid, week = str(uid), int(week)
    try:
        paid, said = _earnout_week(uid, week)
    except Exception as e:          # an earn-out never blocks the week
        logger.warning(f'Earn-out week for {uid} failed: {e}')
        paid, said = 0.0, []
    line = _settle_company(uid, week)
    if not said:
        return line
    if not line:
        return {'id': 'earnout', 'label': '🤝 Earn-out', 'detail': ' · '.join(said), 'facts': [], 'amount': paid, 'sanity': 0,
                'causes': [], 'runway_months': None, 'cash': 0, 'stage': 'Sold', 'events': ['earnout'], 'signal': None}
    line['amount'] = float(line.get('amount') or 0) + paid
    line['facts'] = list(line.get('facts') or []) + said
    return line


def _settle_company(uid, week):
    row = current(uid)
    if not row or int(row['founded_week']) >= week:
        return None
    done = supabase.table('startup_weeks').select('*').eq('startup_id', row['id']).eq('week', week).limit(1).execute().data
    if done:
        return _line(row, done[0])
    _expire_texts(uid, week)
    row = _start_settling(uid, current(uid))        # (a lapsed text may have changed morale)
    if not row:
        return None
    try:
        return _settle_held(uid, week, row)
    finally:
        if not row.get('_saved'):
            _stop_settling(uid)


def _settle_held(uid, week, row):
    s = row['state']
    s['week'] = week
    s['age_weeks'] = week - int(row['founded_week'])
    team = row.get('team') or []
    plan = _plan(row)
    if plan != {**E.DEFAULT_PLAN, **(row.get('plan') or {})}:
        row['_new_plan'] = plan         # saved with the week, or an old Sell or Blitz would wake up at launch
    cl = climate(uid, week)
    hot = hot_sector(uid, week) == row['sector']
    ctx = {'climate': cl, 'mode': row['mode'], 'raising': bool(s.get('raising')), 'cofounder': row.get('cofounder'),
           'experience': int(s.get('experience') or 0), 'hot_sector': hot}
    rng = _rng(uid, row['id'], week, 'week')
    facts = []
    events = []
    personal = Decimal('0')

    ctx['base'] = {'cash': float(s['cash']), 'put_in': float(s.get('put_in') or 0), 'learning': float(s.get('learning') or 0),
                   'talk_weeks': int(s.get('talk_weeks') or 0), 'interview': s.get('interview')}
    # Last week's crunch, still open: decided for you (unless the money has come in since).
    _crunch_over(s)
    if s.get('crunch'):
        facts.append(_auto_crunch(uid, row, week))
        if row['status'] != 'running':
            return _closed_line(row)
        team = row.get('team') or []

    # A weekly top-up from your account (a side project's lifeline). Refunded if the week can't be saved.
    top = Decimal(str(s.get('topup_month') or 0)) / Decimal('4.33')
    topped = Decimal('0')
    if top > 0:
        top = _money(top)
        if BalanceService.get_current_balance(uid) >= top:
            BalanceService.subtract_balance(uid, top, f"Top-up: {row['name']}", category='startup')
            topped = top
            s['cash'] += float(top)
            s['put_in'] = float(s.get('put_in') or 0) + float(top)
            personal -= top
        else:
            facts.append({'key': 'topup', 'label': "your top-up didn't go through: not enough in your account", 'fact': True})
    try:
        return _settle_rest(uid, week, row, s, team, plan, ctx, rng, facts, events, personal)
    except Exception:
        if topped:
            BalanceService.add_balance(uid, topped, f"Top-up refunded: {row['name']}", category='startup')
        raise


STEPS = {'prototype': '🧪 the first prototype works', 'tester': '👀 a stranger tested it', 'paying': '💵 your first paying customer'}


def _settle_rest(uid, week, row, s, team, plan, ctx, rng, facts, events, personal):

    brng = _rng(uid, row['id'], week, 'big')          # its own dice: the rest of the week rolls as before
    _big_before(uid, row, s, brng, week, facts)
    r = E.week(s, team, plan, ctx, rng)
    power = r['power']
    iv = s.get('interview') or {}
    if plan['focus'] == 'talk' and not (int(iv.get('week') or -1) == week and int(iv.get('done') or 0)):
        s['talk_weeks'] = int(s.get('talk_weeks') or 0) + 1
    if s['stage'] in ('build', 'fit'):
        s['max_team_before_fit'] = max(int(s.get('max_team_before_fit') or 0), len(team))
    # Morale and brand drift back; blitz wears the team down.
    s['morale'] = max(0, min(100, _level(s, 'morale') + (70 - _level(s, 'morale')) * .05
                             + {'blitz': -2, 'lean': .5}.get(r['pace'], 0)))
    s['brand'] = max(0, min(100, _level(s, 'brand') + (50 - _level(s, 'brand')) * .02))

    # The founder's salary, if the company can pay it (paid once the week is saved, below).
    salary = _money(float(s.get('founder_salary') or 0) / E.WPM)
    if salary > 0:
        if s['cash'] >= 0:          # (the week's costs already included it)
            personal += salary
        else:
            s['cash'] += float(salary)          # it was counted in the costs; not paid
            salary = Decimal('0')
            facts.append({'key': 'salary', 'label': "you skipped your salary: the company couldn't pay it", 'fact': True})

    for ev in E.gates(s, team, power, rng, plan['price']):
        events.append(ev)
        line = L.STAGE_SAY.get(ev)
        nxt = E.can_raise(s, row['mode'])[0] if ev in ('fit', 'scale', 'lead') else None   # only a round you can raise
        say = line and line.format(co=row['name'], unit=unit(row['sector']),
                                   round=f" Your {E.ROUND_LABEL[nxt]} round is open." if nxt else '')
        if say:
            _text(uid, say, week, push=ev in ('paying', 'launch', 'fit', 'scale', 'lead'))
        if ev in STEPS:             # a step on the way: the team feels it, and the receipt says so
            s['morale'] = min(100, _level(s, 'morale') + E.MILESTONE_MORALE)
            facts.append({'key': ev, 'label': STEPS[ev], 'fact': True})
        if ev == 'paying':
            _celebrate(s, ev, 'Your first paying customer', say, week)
        if ev in ('launch', 'fit', 'scale', 'lead'):
            s['morale'] = min(100, float(s['morale']) + 5)
            _celebrate(s, ev, {'launch': f"{row['name']} is live", 'fit': 'You found product-market fit',
                               'scale': '$1M a year in revenue', 'lead': '$10M a year in revenue'}[ev],
                       say, week)
            _badge(uid, ev, row['name'], week)

    # Investor confidence moves once a month with growth.
    if E.has_investors(row.get('holders')) and week % 4 == 0:
        g = E.growth_13(s)
        s['conf'] = max(0, min(100, _level(s, 'conf') + (5 if g > .15 else -8 if g < 0 else 0)
                               - (5 if float(s.get('founder_salary') or 0) > SALARY_NORMAL[s['stage']] else 0)))

    offers = [o for o in row.get('offers') or [] if int(o.get('expires_week') or 0) >= week]
    for o in row.get('offers') or []:
        if o not in offers:
            _text(uid, f"⌛ The {'term sheet' if o['kind'] == 'term_sheet' else 'offer'} from {o.get('investor') or o.get('buyer')} expired.", week)
    _raise_week(uid, row, s, power, ctx, rng, offers, week)
    _offers_week(uid, row, s, team, ctx, rng, offers, week)

    # A finished product waiting for its production run: say what's missing, at most every 13 weeks.
    short = E.production_short(s)
    if short and week - int(s.get('production_tip') or -99) >= 13:
        s['production_tip'] = week
        cost = E.SECTORS[row['sector']]['build_cost']
        _text(uid, f"🏭 {row['name']}'s product is ready for its first production run: ${cost:,.0f}, and you need "
                   f"${E.production_need(row['sector']):,.0f} in the bank so there's money left to sell it. You're {fmt(short)} short. "
                   f"Put money in, or raise a round.", week, push=True)

    # Two years without fit: ask once at 2 years and again at 3.
    s['two_year'] = _two_year(s)
    used = E.fit_years_used(s)
    if s['stage'] in ('build', 'fit') and not s.get('two_year') and used >= E.give_up_weeks(s):
        s['two_year'] = {'week': week, 'years': round(used / 52), 'stage': s['stage']}
        what = "it still hasn't launched" if s['stage'] == 'build' else f"{unit(row['sector'])} still aren't sticking"
        _text(uid, f"It's been {round(used / 52)} years and {what}. Most founders would close here. "
                   f"Decide in the Startup app: close, or one more year.", week, push=True)

    _big_after(uid, row, s, brng, week)

    # Out of money: a crunch, decided in the Startup app this week.
    if s['cash'] < 0 and not s.get('crunch'):
        s['crunch'] = _crunch(uid, row, s, team, rng, week)
        _text(uid, f"⚠️ {row['name']} can't make payroll: {fmt(-s['cash'])} short. Decide in the Startup app this week.", week, push=True)

    # The Talk to customers nudge (a Founder tip), at most every 8 weeks.
    since_talk = week - int(s.get('last_talk') or row['founded_week'])
    if s['stage'] in ('build', 'fit') and since_talk >= TIP_AFTER_WEEKS and week - int(s.get('last_tip') or -99) >= TIP_EVERY_WEEKS \
            and float(s.get('learning') or 0) < 60:
        s['last_tip'] = week
        tip = rng.choice(L.TALK_TIPS).format(weeks=since_talk)
        _text(uid, f"💡 Founder tip: {tip}", week)

    if s.get('crunch') and s.get('closing'):
        s['closing']['crunch_seen'] = True

    # Default alive to default dead: a tip, at most every 13 weeks (section 27.3).
    da = E.default_alive(s, team, power, r['pace'], r['price'])
    alive = None if not da else da['alive']
    if s.get('alive') is True and alive is False and week - int(s.get('alive_tip') or -99) >= 13:
        s['alive_tip'] = week
        _text(uid, f"💡 Founder tip: {L.ALIVE_TIP.format(co=row['name'])}", week)
    s['alive'] = alive

    signal, sd = E.signal(s, power, rng, plan['price']) if s['stage'] != 'build' else (None, None)
    sig = None if signal is None else {'retention': round(signal, 3), 'sure': E.confidence_note(sd, s['customers'], unit(row['sector'])),
                                       'target': E.SECTORS[row['sector']]['target']}
    causes = _causes(row, r) + r['causes'] + facts
    sanity = {'blitz': -4}.get(r['pace'], -2 if row['mode'] == 'full' else -1)
    wk = {
        'startup_id': row['id'], 'user_id': uid, 'week': week, 'stage': s['stage'],
        'customers': round(float(s['customers']), 2), 'new': round(r['new'], 2), 'churned': round(r['churned'], 2),
        'revenue': round(r['revenue'], 2), 'costs': round(r['costs'], 2), 'profit': round(r['profit'], 2),
        'cash_after': round(float(s['cash']), 2), 'salary': float(salary), 'sanity': sanity, 'signal': sig or {},
        'causes': causes, 'plan': {'focus': r['focus'], 'pace': r['pace'], 'price': r['price']}, 'events': events,
    }
    try:
        supabase.table('startup_weeks').insert(wk).execute()
    except Exception as ex:
        if '23505' in str(ex) or 'duplicate' in str(ex).lower():
            again = supabase.table('startup_weeks').select('*').eq('startup_id', row['id']).eq('week', week).limit(1).execute().data
            return _line(row, again[0]) if again else None
        raise
    _save_week(row, s, offers, ctx.get('base'))
    if salary > 0:
        _pay_founder(uid, salary, f"Salary from {row['name']}")
    try:
        supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': sanity}).execute()
    except Exception as e:
        logger.warning(f'Startup sanity for {uid} failed: {e}')
    try:
        sold = _closing_week(uid, row, s, week)
    except Exception as e:      # the week is saved: tried again next week (the closing is still on the company)
        logger.error(f'Closing the sale of {row["id"]} for {uid} failed: {e}', exc_info=True)
        sold = None
    if s.get('ipo') and not sold:
        try:
            from app.game import listing
            sold = listing.week_on(uid, row, s, week)
        except Exception as e:  # nothing listed: tried again next week
            logger.error(f'Taking {row["id"]} public for {uid} failed: {e}', exc_info=True)
    if E.backer_holders(row.get('holders') or []):
        try:
            from app.game import backers
            backers.mark(row)
        except Exception as e:
            logger.warning(f"Stakes in {row['id']} not revalued: {e}")
    line = _line(row, wk)
    line['amount'] = float(personal)
    if sold:
        line['events'] = list(line['events']) + ['listed' if sold['kind'] == 'listed' else 'sold']
        line['amount'] += float(sold.get('you_got') or 0)
        line['facts'] = list(line['facts']) + [sold['headline']]
    return line


def _save_week(row, s, offers, base):
    """The week is played either way. If something changed the company meanwhile, the money it brought in and
    any customer interview are kept. (Only if the hold ran out: see _start_settling.)"""
    s.pop('settling', None)
    try:
        _save(row, state=s, stage=s['stage'], offers=offers, **({'plan': row['_new_plan']} if row.get('_new_plan') else {}))
    except StartupError:
        now = (supabase.table('startups').select('state').eq('id', row['id']).limit(1).execute().data or [{}])[0].get('state')
        if base and now:
            s['cash'] = float(s['cash']) + float(now['cash']) - base['cash']
            s['put_in'] = float(s.get('put_in') or 0) + float(now.get('put_in') or 0) - base['put_in']
            if now.get('interview') != base['interview']:
                s['interview'], s['last_talk'] = now['interview'], now.get('last_talk')
                s['learning'] = min(100.0, float(s.get('learning') or 0) + float(now.get('learning') or 0) - base['learning'])
                s['talk_weeks'] = int(s.get('talk_weeks') or 0) + int(now.get('talk_weeks') or 0) - base['talk_weeks']
            _crunch_over(s)
        _save(row, lock=False, state=s, stage=s['stage'], offers=offers)
    row['_saved'] = True


# --- closing a sale (section 27.1) ----------------------------------------------------------------

def _start_closing(uid, row, o, week, earnout=False):
    s = row['state']
    weeks = CLOSING_WEEKS[o['kind']]
    s['closing'] = {'id': o['id'], 'kind': o['kind'], 'buyer': o['buyer'], 'price': float(o['price']),
                    'earnout': o.get('earnout') if earnout else None, 'started': week, 'ends': week + weeks - 1,
                    'customers_at': float(s['customers']), 'crunch_seen': bool(s.get('crunch'))}
    s['raising'] = None                       # a no-shop clause: no other offers, no raise
    stopped = bool(s.get('ipo'))
    if stopped:                               # and it isn't going public any more: the same as calling it off
        from app.game import backers, listing
        listing._call_off(s, week, 'sale')
    _save(row, state=s, offers=[])
    if stopped:
        backers._later('listing_off', listing._named(row))
    _text(uid, L.DILIGENCE_START.format(buyer=o['buyer'][0].upper() + o['buyer'][1:], weeks=weeks), week, push=True)
    return {'said': f"Agreed. {o['buyer'][0].upper() + o['buyer'][1:]} starts due diligence: {weeks} weeks until it closes.", **view(uid)}


def _closing_week(uid, row, s, week):
    """At the end of diligence: the sale closes, the price is cut, or the buyer walks. Returns the outcome if sold."""
    c = s.get('closing')
    if not c or week < int(c['ends']) or row['status'] != 'running':
        return None
    checks, risk = _diligence(row, s)
    failed = [x['key'] for x in checks if not x['ok']]
    found = ' and '.join(L.DILIGENCE[k][1] for k in failed[:2])
    rng = _rng(uid, row['id'], c['id'], 'closing')
    roll = rng.random()
    buyer = c['buyer'][0].upper() + c['buyer'][1:]
    tip = L.DILIGENCE[failed[0]][2] if failed else None
    if roll < risk * .35:
        s['closing'] = None
        s['morale'] = max(0, _level(s, 'morale') - 10)
        _save(row, state=s)
        _text(uid, (L.DILIGENCE_WALK.format(buyer=buyer, found=found, co=row['name']) if failed
                    else L.DILIGENCE_WALK_CLEAN.format(buyer=buyer, co=row['name'])), week, push=True)
        if tip:
            _text(uid, f"💡 Founder tip: {tip}", week)
        return None
    if roll < risk:
        cut = min(.3, .10 + .05 * len(failed))
        e = c.get('earnout')
        offer = {'id': uuid.uuid4().hex[:12], 'kind': 'retrade', 'was_kind': c['kind'], 'buyer': c['buyer'],
                 'price': round(float(c['price']) * (1 - cut), -3), 'was': float(c['price']), 'reason': found or None,
                 'earnout': e and {**e, 'now': round(float(e['now']) * (1 - cut), -3), 'later': round(float(e['later']) * (1 - cut), -3)},
                 'expires_week': week + RETRADE_WEEKS, 'countered': True, 'week': week}
        s['closing'] = None
        _save(row, state=s, offers=[offer])
        price = fmt(offer['earnout']['now'] if offer['earnout'] else offer['price'])
        _text(uid, (L.DILIGENCE_RETRADE.format(buyer=buyer, found=found, co=row['name'], price=price, cut=round(cut * 100)) if failed
                    else L.DILIGENCE_RETRADE_CLEAN.format(buyer=buyer, price=price, cut=round(cut * 100))), week, push=True)
        if tip:
            _text(uid, f"💡 Founder tip: {tip}", week)
        return None
    return _exit(uid, row, c['kind'], c['price'], c['buyer'], week, earnout=c.get('earnout'), moment=True, reply=False)


# --- one big customer (section 27.4) --------------------------------------------------------------

def _big_leave(uid, row, s, week, facts, why=''):
    b = s['big']
    share = E.big_share(s)
    month = float(b['week_rev']) * E.WPM
    s['big'] = None
    s['morale'] = max(0, _level(s, 'morale') - 10)
    facts.append({'key': 'big', 'label': f"{b['name']} left: −{fmt(month)} a month", 'fact': True})
    _text(uid, L.BIG_LEFT.format(client=b['name'], why=why, month=fmt(month), pct=round(share * 100), co=row['name']), week, push=True)
    _text(uid, f"💡 Founder tip: {L.BIG_LEFT_TIP}", week)


def _renewal_seen(uid, b):
    """The week their renewal question reached you. It can wait behind another unanswered text: that time doesn't count."""
    try:
        rows = supabase.table('cast_messages').select('week, held, replies').eq('user_id', str(uid)).eq('character', 'startup') \
            .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute().data or []
    except Exception as e:      # never lose a customer over a failed lookup
        logger.warning(f'Renewal lookup for {uid} failed: {e}')
        return 10 ** 6
    for m in rows:
        if any((o.get('fx') or {}).get('big_renew') for o in m['replies'] or []):
            return 10 ** 6 if m.get('held') else max(int(m.get('week') or 0), int(b['renew_asked']))
    return int(b['renew_asked'])


def _big_before(uid, row, s, rng, week, facts):
    """Before the week's sales: the big customer may leave (or leave for good after an unanswered renewal)."""
    b = s.get('big')
    if not b:
        return
    if b.get('renew_asked') and week >= _renewal_seen(uid, b) + BIG['answer_weeks']:
        _big_leave(uid, row, s, week, facts, " (you didn't answer their renewal, so they went with a rival)")
        return
    leave = .01 + (.015 if float(s['quality']) < 60 else 0) + (.01 if _level(s, 'morale') < 40 else 0)
    if rng.random() < leave:
        _big_leave(uid, row, s, week, facts)


def _big_after(uid, row, s, rng, week):
    """After the week: a renewal is due, or a big company asks for a deal (Grow or Scale, at most once a year)."""
    b = s.get('big')
    if b:
        if not b.get('renew_asked') and week >= int(b['renewal']):
            fx = {'startup': row['id'], 'client': b['name']}
            opts = [{'id': 'a', 'label': 'Give them 20% off', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {**fx, 'big_renew': 'discount'}},
                    {'id': 'b', 'label': 'Hold the price', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {**fx, 'big_renew': 'hold'}}]
            sent = _text(uid, L.BIG_RENEW.format(client=b['name'], month=fmt(float(b['week_rev']) * BIG['discount'] * E.WPM),
                                                 was=fmt(float(b['week_rev']) * E.WPM), pct=round(E.big_share(s) * 100)), week, replies=opts)
            if sent:            # (not sent, with too many texts waiting: asked again next week)
                b['renew_asked'] = week
        return
    if s['stage'] not in ('grow', 'scale') or week - int(s.get('big_asked') or -999) < BIG['every'] or rng.random() >= BIG['ask']:
        return
    rev = E.revenue_week(s)
    if rev <= 0:
        return
    s['big_asked'] = week
    client = rng.choice(L.BIG_CLIENTS)
    week_rev = round(rev * BIG['size'], 2)
    fx = {'startup': row['id'], 'client': client, 'week_rev': week_rev}
    opts = [{'id': 'a', 'label': 'Sign it', 'response': f"Signed. The team starts on {client[0].lower() + client[1:]}'s custom work.",
             'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {**fx, 'big': 'take'}},
            {'id': 'b', 'label': 'Pass', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0,
             'fx': {**fx, 'big': 'pass', 'lesson': L.BIG_TIP}}]
    _text(uid, L.BIG_ASK.format(client=client, month=fmt(week_rev * E.WPM), pct=round(BIG['size'] * 100)), week, replies=opts)


def _big_reply(uid, row, s, fx, msg, option, week):
    if fx.get('big') == 'take' and not s.get('big'):
        s['big'] = {'name': fx['client'], 'week_rev': float(fx['week_rev']), 'since': week, 'renewal': week + BIG['renew']}
        E.queue_fx(s, 'speed', [BIG['slow']] * BIG['slow_weeks'])
        return None
    b = s.get('big')
    if fx.get('big_renew') and not (b and b.get('renew_asked')):
        who = fx.get('client')
        return f"🏢 Too late: {who[0].lower() + who[1:] if who else 'they'} already went with a rival."
    if not fx.get('big_renew'):
        return None
    if fx['big_renew'] == 'discount':
        b['week_rev'] = round(float(b['week_rev']) * BIG['discount'], 2)
        say = f"🏢 {b['name']} renewed for another year, at the lower price."
    elif _rng(uid, msg.get('id'), option.get('id'), 'renew').random() < .5:
        facts = []
        _big_leave(uid, row, s, week, facts, ' (they wanted the discount and went with a rival)')
        return None
    else:
        say = f"🏢 {b['name']} renewed for another year at the full price."
    b['renew_asked'] = None
    b['renewal'] = int(b['renewal']) + BIG['renew']
    return say


# --- earn-outs (section 27.2) -----------------------------------------------------------------

def _earnout_view(uid):
    try:
        e = _founder_earnout(uid)
    except Exception:
        return None
    if not e:
        return None
    left = [x for x in e['parts'] if not x.get('done')]
    return {'company': e['company'], 'buyer': e['buyer'], 'title': e.get('title'), 'chance': e['p'],
            'parts': e['parts'], 'still_to_come': round(sum(float(x['amount']) for x in left), 2)}


def _still_there(uid, e):
    """Still working at the buyer: the same job row, still current (a promotion renames it, so match the id)."""
    if not e.get('job_id'):
        return True
    rows = supabase.table('jobs').select('id').eq('id', e['job_id']).eq('user_id', str(uid)).eq('is_current', True) \
        .limit(1).execute().data
    return bool(rows)


def _earnout_week(uid, week):
    """An earn-out's week: a part comes due (paid or missed), or you left the buyer and lose the rest. (paid, lines)."""
    e = copy.deepcopy(_founder_earnout(uid))         # changed only once it's saved
    if not e:
        return 0.0, []
    left = [x for x in e['parts'] if not x.get('done')]
    if not _still_there(uid, e):
        lost = sum(float(x['amount']) for x in left)
        _update_founder(uid, earnout=None)
        _text(uid, f"🤝 You left {e['buyer']}, so the rest of the {e['company']} earn-out ({fmt(lost)}) is gone. "
                   f"Earn-outs only pay if you stay.", week)
        return 0.0, [f"left {e['buyer']}: the rest of the earn-out ({fmt(lost)}) is gone"]
    due = [(i, x) for i, x in enumerate(e['parts']) if not x.get('done') and week >= int(x['week'])]
    if not due:
        return 0.0, []
    tip = False
    for i, x in due:
        x['done'] = True
        x['paid'] = _rng(uid, e['company'], e['start'], 'earnout', i).random() < float(e['p'])
        if not x['paid'] and not e.get('tipped'):
            e['tipped'] = tip = True
    # Saved first: if this fails, nothing is paid and the part comes due again next week.
    _update_founder(uid, earnout=None if all(x.get('done') for x in e['parts']) else e)
    paid, said = 0.0, []
    for i, x in due:
        n = i + 1
        if x['paid']:
            try:
                got = _pay_founder(uid, float(x['amount']), f"Earn-out: {e['company']}")
            except Exception as ex:
                logger.error(f"Earn-out payment of {x['amount']} for {uid} failed after it was recorded: {ex}", exc_info=True)
                continue
            paid += float(got)
            said.append(f"{e['company']} hit its year-{n} target: +{fmt(got)}")
            _text(uid, f"🎯 {e['company']} hit its year-{n} target at {e['buyer']}: {fmt(got)} of the earn-out is paid. "
                       f"Set aside for tax ~{fmt(_money(Decimal(str(got)) * TAX_RATE))}.", week, push=True)
        else:
            why = _rng(uid, e['company'], e['start'], 'why', i).choice(L.EARNOUT_MISSES)
            said.append(f"{e['company']} missed its year-{n} target: {fmt(x['amount'])} not paid")
            _text(uid, f"📉 {e['buyer']} says {e['company']} missed its year-{n} target: {why}. That part of the earn-out "
                       f"({fmt(x['amount'])}) is gone.", week, push=True)
    if tip:
        _text(uid, f"💡 Founder tip: {L.EARNOUT_TIP}", week)
    if paid:
        _net_worth(uid)
    return paid, said


def _causes(row, r):
    u = unit(row['sector'])
    out = []
    src = r['sources']
    if src:
        top = max(src, key=src.get)
        if src[top] >= 1:
            what = {'ads': 'your marketing', 'sales': 'selling', 'wom': 'word of mouth'}[top]
            out.append({'key': 'new', 'label': f"+{round(r['new']):,} {u} (most from {what})", 'fact': True})
    if r['churned'] >= 1:
        out.append({'key': 'churn', 'label': f"{round(r['churned']):,} {u} left", 'fact': True})
    return out


def _line(row, wk):
    s = row['state']
    team = row.get('team') or []
    plan = _plan(row)
    runway = E.runway_months(s, team, _power(row), plan['pace'], plan['price'])
    u = unit(row['sector'])
    bits = []
    if float(wk['new']) >= 1 or float(wk['churned']) >= 1:
        bits.append(f"+{round(float(wk['new'])):,} {u} · {round(float(wk['churned'])):,} left")
    if float(wk['revenue']) >= 1:
        bits.append(f"revenue {fmt(wk['revenue'])}")
    bits.append(f"costs {fmt(wk['costs'])}")
    facts = [c['label'] for c in wk.get('causes') or [] if c.get('fact') and c['key'] not in ('new', 'churn')]
    return {'id': row['id'], 'label': f"{E.SECTORS[row['sector']]['emoji']} {row['name']}", 'detail': ' · '.join(bits), 'facts': facts,
            'amount': float(wk.get('salary') or 0), 'sanity': int(wk.get('sanity') or 0), 'causes': wk.get('causes') or [],
            'runway_months': None if runway is None else round(runway, 1), 'cash': round(float(s['cash']), 2),
            'stage': E.STAGE_LABEL[s['stage']], 'events': wk.get('events') or [], 'signal': wk.get('signal') or None}


def _closed_line(row):
    o = row.get('outcome') or {}
    return {'id': row['id'], 'label': f"{E.SECTORS[row['sector']]['emoji']} {row['name']}", 'detail': o.get('headline') or 'Closed',
            'facts': [], 'amount': float(o.get('you_got') or 0), 'sanity': 0, 'causes': [], 'runway_months': None, 'cash': 0,
            'stage': 'Closed', 'events': ['closed'], 'signal': None}


# --- raising --------------------------------------------------------------------------------------

def _raise_week(uid, row, s, power, ctx, rng, offers, week):
    rs = s.get('raising')
    if not rs:
        return
    r = rs['round']
    if int(rs['weeks_left']) > 0 and rng.random() < E.term_sheet_chance(s, power, r, ctx):
        terms = E.price_round(s, power, r, ctx, rng)
        used = {o.get('investor') for o in offers}
        investor = rng.choice([i for i in L.INVESTORS if i not in used] or L.INVESTORS)
        perk = rng.choice(L.PERKS)
        offers.append({'id': uuid.uuid4().hex[:12], 'kind': 'term_sheet', 'round': r, 'round_label': E.ROUND_LABEL[r],
                       'investor': investor, 'terms': terms, 'perk': perk[0], 'perk_fx': [perk[1], perk[2]],
                       'expires_week': week + TERM_SHEET_WEEKS, 'asked': False, 'week': week})
        _text(uid, f"🧾 {investor} sent a term sheet: {fmt(terms['amount'])} for {terms['dil'] * 100:.0f}%, valuing {row['name']} at "
                   f"{fmt(terms['post'])} after the money. It expires in {TERM_SHEET_WEEKS} weeks.", week, push=True)
    rs['weeks_left'] = int(rs['weeks_left']) - 1
    if rs['weeks_left'] <= 0 and not any(o['kind'] == 'term_sheet' for o in offers):
        s['raising'] = None
        s['conf'] = max(0, _level(s, 'conf') - 10)
        s['rounds_failed'] = int(s.get('rounds_failed') or 0) + 1
        # What E.traction and E.term_sheet_chance really look at: a pre-seed doesn't count growth, and nothing makes you wait.
        why = "Investors want a better product, and proof you know your customers. Build it up or talk to customers." if r == 'pre-seed' \
            else "Investors want customers who stay, and steady growth. Work on keeping your customers."
        why += " You can try again any time" + ("." if rs.get('size') == 'small' else ", and a small round is easier to close.")
        _text(uid, f"❌ The {E.ROUND_LABEL[r]} round closed with no term sheet. {why}", week, push=True)
    else:
        s['raising'] = rs


def start_raise(uid, size='standard'):
    row = _need(uid)
    s = row['state']
    if s.get('closing'):
        raise StartupError('CLOSING', "You agreed not to raise while the sale closes.")
    if s.get('ipo'):
        raise StartupError('GOING_PUBLIC', "You're going public. The new shares bring the money in.", 409)
    _no_round(row, 'Let that round finish first.')
    r, why = E.can_raise(s, row['mode'])
    if r is None:
        raise StartupError('CANT_RAISE', why)
    if size not in ('small', 'standard', 'big'):
        size = 'standard'
    s['raising'] = {'round': r, 'weeks_left': E.ROUND_WEEKS, 'size': size, 'started_week': _clock_week(uid)}
    _save(row, state=s)
    return view(uid)


def cancel_raise(uid):
    row = _need(uid)
    s = row['state']
    if s.get('raising'):
        s['raising'] = None
        _save(row, state=s, offers=[o for o in row.get('offers') or [] if o['kind'] != 'term_sheet'])
    return view(uid)


def _sign(uid, row, o):
    s = row['state']
    holders = E.sign_round(s, list(row.get('holders') or []), o['round'], o['terms'], o['investor'], _clock_week(uid))
    if o.get('perk_fx') and o['perk_fx'][0]:
        key, val = o['perk_fx']
        E.queue_fx(s, {'reach': 'demand'}.get(key, key), [val] * 52)
    rounds = list(row.get('rounds') or []) + [{'round': o['round'], 'label': o['round_label'], 'investor': o['investor'],
                                               'amount': o['terms']['amount'], 'post': o['terms']['post'], 'dil': o['terms']['dil'],
                                               'pref_multiple': o['terms'].get('pref_multiple', 1), 'week': _clock_week(uid)}]
    _crunch_over(s)
    prev = [x for x in row.get('rounds') or [] if x.get('post')]
    down = bool(prev) and float(o['terms']['post']) < float(prev[-1]['post'])
    if down:
        s['morale'] = max(0, _level(s, 'morale') - 15)
        s['brand'] = max(0, _level(s, 'brand') - 5)
    offers = [x for x in row.get('offers') or [] if x['kind'] != 'term_sheet']
    _celebrate(s, f"round_{o['round']}", f"{o['round_label']} closed", f"{fmt(o['terms']['amount'])} from {o['investor']}. "
               f"{row['name']} is valued at {fmt(o['terms']['post'])}. You own {E.founder_share(holders) * 100:.1f}%.", _clock_week(uid))
    if o['terms']['post'] >= 1e9:
        _celebrate(s, 'unicorn', '🦄 A unicorn', f"{row['name']} is valued at {fmt(o['terms']['post'])}.", _clock_week(uid))
        _badge(uid, 'unicorn', row['name'], _clock_week(uid))
    _save(row, state=s, holders=holders, rounds=rounds, offers=offers)
    _text(uid, f"✅ {o['round_label']} closed: {fmt(o['terms']['amount'])} from {o['investor']}." + (" It's a down round: the team took it hard." if down else ''),
          _clock_week(uid))
    _net_worth(uid)


# --- offers ---------------------------------------------------------------------------------------

def _offers_week(uid, row, s, team, ctx, rng, offers, week):
    if s.get('closing') or round_open(s) or any(o['kind'] in ('acquisition', 'steady', 'retrade') for o in offers):
        return
    if rng.random() < E.offer_chance(s, ctx):
        price = E.price_offer(s, team, ctx, rng)
        if price:
            buyer = rng.choice(L.BUYERS)
            o = {'id': uuid.uuid4().hex[:12], 'kind': 'acquisition', 'buyer': buyer, 'price': price,
                 'expires_week': week + OFFER_WEEKS, 'countered': False, 'week': week}
            if row['mode'] == 'full' and _rng(uid, row['id'], week, 'earnout').random() < .5 and not _founder_earnout(uid):
                o['earnout'] = _earnout_terms(price)
            offers.append(o)
            _text(uid, f"🤝 {buyer} wants to buy {row['name']} for {fmt(price)}. See what you'd get in the Startup app. It expires in {OFFER_WEEKS} weeks.",
                  week, push=True)
            return
    if rng.random() < E.steady_buyer_chance(s):
        price = E.price_steady(s, ctx, rng)
        buyer = rng.choice(L.STEADY_BUYERS)
        offers.append({'id': uuid.uuid4().hex[:12], 'kind': 'steady', 'buyer': buyer, 'price': price,
                       'expires_week': week + OFFER_WEEKS, 'countered': False, 'week': week})
        _text(uid, f"🤝 {buyer[0].upper() + buyer[1:]} likes that {row['name']} makes money, and offers {fmt(price)} for it. "
                   f"See it in the Startup app.", week, push=True)


def _earnout_terms(price):
    return {'now': round(price * EARNOUT['now'], -3), 'later': round(price * EARNOUT['later'], -3), 'weeks': EARNOUT['weeks']}


def respond(uid, offer_id, action):
    """Answer a term sheet (sign / ask / walk) or an offer (accept / counter / decline)."""
    uid = str(uid)
    row = _need(uid)
    offers = list(row.get('offers') or [])
    o = next((x for x in offers if x['id'] == offer_id), None)
    if not o:
        raise StartupError('NO_OFFER', 'That offer has gone.', 404)
    week = _clock_week(uid)
    rng = _rng(uid, row['id'], offer_id, action)
    if o['kind'] == 'term_sheet':
        if action == 'sign':
            if row['mode'] != 'full' and o['round'] != 'pre-seed':
                raise StartupError('FULL_TIME_ONLY', 'This round is for full-time founders. Go full-time to sign it.')
            _sign(uid, row, o)
            return {'said': f"Signed. {fmt(o['terms']['amount'])} is in the company's account.", **view(uid)}
        if action == 'ask' and not o.get('asked'):
            o['asked'] = True
            roll = rng.random()
            if roll < .2:
                offers.remove(o)
                said = f"{o['investor']} walked away."
            elif roll < .7:
                t = o['terms']
                t['post'] = round(t['post'] * 1.15, -3)
                t['amount'] = round(t['post'] * t['dil'], -2)
                t['pre'] = round(t['post'] * (1 - t['dil']), -3)
                said = f"{o['investor']} came up: now {fmt(t['amount'])} at {fmt(t['post'])}."
            else:
                said = f"{o['investor']} is holding firm."
            _save(row, offers=offers)
            return {'said': said, **view(uid)}
        if action == 'walk':
            offers.remove(o)
            _save(row, offers=offers)
            return {'said': 'You walked away. The round goes on.', **view(uid)}
        raise StartupError('BAD_ACTION', 'Sign, ask for more, or walk away.')
    if o['kind'] == 'retrade':
        if action == 'accept':
            return _exit(uid, row, o['was_kind'], float(o['price']), o['buyer'], week, earnout=o.get('earnout'))
        if action == 'decline':
            offers.remove(o)
            _save(row, offers=offers)
            return {'said': f"You walked away. {row['name']} is still yours.", **view(uid)}
        raise StartupError('BAD_ACTION', 'Accept the new price, or walk away.')
    if action in ('accept', 'accept_earnout'):
        earnout = action == 'accept_earnout'
        if earnout and not o.get('earnout'):
            raise StartupError('NO_EARNOUT', "This offer is cash only.")
        if earnout and (row['mode'] != 'full' or _founder_earnout(uid)):
            raise StartupError('NO_EARNOUT', "An earn-out needs you full-time, and with no other earn-out running.")
        if o['kind'] in CLOSING_WEEKS:
            return _start_closing(uid, row, o, week, earnout=earnout)
        return _exit(uid, row, o.get('kind'), float(o['price']), o.get('buyer'), week)
    if action == 'counter' and not o.get('countered'):
        o['countered'] = True
        roll = rng.random()
        if roll < .25:
            offers.remove(o)
            said = f"{o['buyer'][0].upper() + o['buyer'][1:]} withdrew the offer."
        elif roll < .65:
            o['price'] = round(o['price'] * rng.uniform(1.15, 1.30), -3)
            if o.get('earnout'):
                o['earnout'] = _earnout_terms(o['price'])
            said = f"They came up to {fmt(o['price'])}."
        else:
            said = "They're holding at their price."
        _save(row, offers=offers)
        return {'said': said, **view(uid)}
    if action == 'decline':
        offers.remove(o)
        _save(row, offers=offers)
        return {'said': 'You declined. Back to building.', **view(uid)}
    raise StartupError('BAD_ACTION', 'Accept, counter, or decline.')


def sell_to_team(uid):
    row = _need(uid)
    if row['state'].get('closing'):
        raise StartupError('CLOSING', 'A sale is closing. Wait for diligence to finish.')
    price = E.team_buyout_price(row['state'])
    if not price:
        raise StartupError('NOT_YET', 'Your team can buy the company once it is 5 years old and making money.')
    return _exit(uid, row, 'team', price, 'your team', _clock_week(uid))


# --- the crunch ----------------------------------------------------------------------------------

def _crunch(uid, row, s, team, rng, week):
    power = _power(row)
    gross, parts = E.burn_parts(s, team, power)
    burn = sum(parts.values())
    has_investors = E.has_investors(row.get('holders'))
    bridge = has_investors and _level(s, 'conf') >= 40 and float(s.get('debt') or 0) < 3 * burn * E.WPM * 2
    acq = E.acquihire_possible(s, team)
    return {
        'week': week, 'short': round(-float(s['cash']), 2), 'team_was': len(team),
        'bridge': round(3 * E.WPM * max(0.0, burn - gross) + -float(s['cash']), -2) if bridge else None,
        'acquihire': {'price': E.acquihire_price(team, rng), 'buyer': rng.choice(L.BUYERS)} if acq else None,
        'offer': next((o['id'] for o in row.get('offers') or [] if o['kind'] in ('acquisition', 'steady')), None),
    }


CUT_KEEPS = .4              # a cut that makes payroll leaves this much of the team...
CUT_DEBT = 2000             # ...and only works while the company is less than this much short per person


def _cut_plan(s, team):
    """(people who can stay if the cut is to make payroll, whether a cut can do it at all). Counted from the team the
    crunch started with, so cutting in two goes is the same as in one."""
    was = max(int((s.get('crunch') or {}).get('team_was') or 0), len(team))
    return int(was * CUT_KEEPS), was > 0 and float(s['cash']) > -CUT_DEBT * was


def _crunch_view(s, team):
    """The crunch for the screen, with how many must go for a cut to settle it, and what happens if it's ignored."""
    c = s.get('crunch')
    if not c:
        return None
    keep, works = _cut_plan(s, team)
    return {**c, 'cut_needed': max(1, len(team) - keep) if team and works else None,
            'if_ignored': 'bridge' if c.get('bridge') else 'cut' if team and works else 'close'}


def _two_year(s):
    """The two-years question, while it's still true: launching or finding fit answers it."""
    q = s.get('two_year')
    return q if q and s['stage'] in ('build', 'fit') and s['stage'] == (q.get('stage') or s['stage']) else None


def crunch_action(uid, action, amount=None, people=None):
    """bridge / cut (people: ids) / money (amount) / acquihire / shutdown."""
    uid = str(uid)
    row = _need(uid)
    s = row['state']
    c = s.get('crunch')
    if not c:
        raise StartupError('NO_CRUNCH', "There's no crunch to deal with.")
    week = _clock_week(uid)
    gone_n = 0
    if action == 'bridge':
        if not c.get('bridge'):
            raise StartupError('NO_BRIDGE', "Your investors won't bridge you.")
        s['debt'] = float(s.get('debt') or 0) + c['bridge']
        s['cash'] += c['bridge']
        s['conf'] = _level(s, 'conf') - 10
        said = f"Your investors sent a {fmt(c['bridge'])} bridge. It turns into shares, at a discount, at your next round."
    elif action == 'cut':
        ids = set(people or [])
        team = row.get('team') or []
        gone = [p for p in team if p['id'] in ids]
        if not gone:
            raise StartupError('PICK_PEOPLE', 'Pick who leaves.')
        c['team_was'] = max(int(c.get('team_was') or 0), len(team))
        row['team'] = [p for p in team if p['id'] not in ids]
        keep, works = _cut_plan(s, row['team'])
        said = f"{', '.join(p['name'] for p in gone)} {'is' if len(gone) == 1 else 'are'} leaving. "
        if works and len(row['team']) <= keep:
            s['crunch'] = None              # deep enough: the same cut the week's end would have made
            said += "Payroll is met. It's quiet in the office."
        elif works:
            said += f"It's not enough yet: {len(row['team']) - keep} more, or find {fmt(-s['cash'])}."
        else:
            said += f"The company is still {fmt(-s['cash'])} short, too much for a cut to cover."
        gone_n = len(gone)
    elif action == 'money':
        if _amount(amount) <= 0:
            raise StartupError('BAD_AMOUNT', 'Pick how much to put in.')
        amt = _put_in(uid, row, amount)
        return {'said': f"You put in {fmt(amt)}." + (f" Still {fmt(s['crunch']['short'])} short." if s.get('crunch') else ''), **view(uid)}
    elif action == 'acquihire':
        if not c.get('acquihire'):
            raise StartupError('NO_ACQUIHIRE', 'Nobody wants to acqui-hire you right now.')
        return _exit(uid, row, 'acquihire', c['acquihire']['price'], c['acquihire']['buyer'], week)
    elif action == 'shutdown':
        return close(uid, 'shutdown')
    else:
        raise StartupError('BAD_ACTION', 'Bridge, cut, put money in, sell, or shut down.')
    _crunch_over(s)
    if gone_n:
        _layoff_mood(s)
    _save(row, state=s, team=row.get('team') or [])
    if gone_n:
        _layoff_sanity(uid, gone_n)
    return {'said': said, **view(uid)}


def _auto_crunch(uid, row, week):
    """The crunch wasn't decided: a bridge if investors will, else the newest 60% of the team goes, else it closes."""
    s = row['state']
    c = s['crunch']
    if c.get('bridge'):
        s['debt'] = float(s.get('debt') or 0) + c['bridge']
        s['cash'] += c['bridge']
        s['conf'] = _level(s, 'conf') - 10
        s['crunch'] = None
        return {'key': 'crunch', 'label': f"your investors bridged you {fmt(c['bridge'])}", 'fact': True}
    team = row.get('team') or []
    keep, works = _cut_plan(s, team)
    if team and works:
        gone = team[keep:]
        row['team'] = team[:keep]
        _layoff_costs(uid, s, len(gone))
        s['crunch'] = None
        _save(row, lock=False, team=row['team'])
        return {'key': 'crunch', 'label': f"{len(gone)} {'person was' if len(gone) == 1 else 'people were'} let go to make payroll", 'fact': True}
    close(uid, 'shutdown', row=row, week=week)
    return {'key': 'crunch', 'label': 'the company ran out of money', 'fact': True}


def _layoff_costs(uid, s, n):
    _layoff_mood(s)
    _layoff_sanity(uid, n)


def _layoff_mood(s):
    s['morale'] = max(0, _level(s, 'morale') - 10)
    s['brand'] = max(0, _level(s, 'brand') - 5)


def _layoff_sanity(uid, n):
    try:
        supabase.rpc('adjust_sanity', {'p_user_id': str(uid), 'p_delta': -min(8, 3 * n)}).execute()
    except Exception as e:
        logger.warning(f'Layoff sanity for {uid} failed: {e}')


def keep_going(uid):
    row = _need(uid)
    s = row['state']
    if not s.get('two_year'):
        raise StartupError('NOTHING_TO_DECIDE', 'Nothing to decide right now.')
    s['two_year'] = None
    kept = s.get('kept_going') or 0
    s['kept_going'] = (1 if kept is True else int(kept)) + 1      # the next question comes a year later
    _save(row, state=s)
    return {'said': 'One more year. Make it count: talk to customers, fix what makes them leave.', **view(uid)}


# --- the team ---------------------------------------------------------------------------------------

def candidates(uid, role):
    row = _need(uid)
    if role not in L.ROLE_LABEL:
        raise StartupError('BAD_ROLE', 'Pick a role.')
    week = _clock_week(uid)
    rng = _rng(uid, row['id'], week, role, 'candidates')
    s = row['state']
    names = rng.sample(L.FIRST_NAMES, 3)
    out = []
    for i, level in enumerate(rng.sample(list(E.LEVEL), 3)):
        person = {'role': role, 'level': level}
        eq = 0 if s['stage'] in ('scale', 'lead') and level == 'junior' else round(rng.uniform(.001, .02) * (1.5 if s['stage'] in ('build', 'fit') else 1), 4)
        out.append({'index': i, 'name': names[i], 'role': role, 'role_label': L.ROLE_LABEL[role], 'level': level,
                    'trait': rng.choice(list(L.TRAITS)), 'equity': min(.02, eq),
                    'salary': round(E.salary_week(person, s['stage']) * E.WPM), 'what': L.ROLE_WHAT[role]})
    hired = {(p['name'], p['role']) for p in row.get('team') or []}
    out = [c for c in out if (c['name'], c['role']) not in hired]
    for c in out:
        c['trait_label'] = L.TRAITS[c['trait']]
    warn = "Hiring before customers love it is the #1 way startups run out of money." if s['stage'] in ('build', 'fit') else None
    return {'candidates': out, 'warning': warn}


def hire(uid, role, index):
    uid = str(uid)
    row = _need(uid)
    if row['state'].get('crunch'):
        raise StartupError('IN_CRUNCH', "You can't make payroll right now. Sort out the crunch before you hire.")
    try:
        index = int(index)
    except (TypeError, ValueError):
        raise StartupError('NO_CANDIDATE', 'Pick someone to hire.')
    c = next((x for x in candidates(uid, role)['candidates'] if x['index'] == index), None)
    if not c:
        raise StartupError('NO_CANDIDATE', 'That person is no longer available.')
    team = list(row.get('team') or [])
    if any(p['name'] == c['name'] and p['role'] == role for p in team):
        raise StartupError('ALREADY_HIRED', f"{c['name']} already works for you.")
    holders = list(row.get('holders') or [])
    if c['equity']:
        holders = _grant(holders, team, c['equity'])
    team.append({'id': uuid.uuid4().hex[:10], 'name': c['name'], 'role': role, 'level': c['level'], 'trait': c['trait'],
                 'equity': c['equity'], 'hired_week': _clock_week(uid)})
    _save(row, team=team, holders=holders)
    return {'said': f"{c['name']} joins as {L.ROLE_LABEL[role].lower()} ({c['level']}). {fmt(c['salary'])} a month.", **view(uid)}


def _grant(holders, team, equity):
    """Equity for a hire comes from the option pool; if there isn't room, new shares are made (everyone is diluted)."""
    pool = next((h for h in holders if h['key'] == 'pool'), None)
    granted = sum(float(p.get('equity') or 0) for p in team)
    room = (pool['share'] if pool else 0) - granted
    if room >= equity:
        return holders
    need = equity - max(0.0, room)
    for h in holders:
        h['share'] *= 1 - need
    if pool is None:
        pool = {'key': 'pool', 'name': 'Option pool', 'kind': 'common', 'share': 0.0}
        holders.append(pool)
    pool['share'] += need
    return holders


def fire(uid, person_id):
    uid = str(uid)
    row = _need(uid)
    team = list(row.get('team') or [])
    p = next((x for x in team if x['id'] == person_id), None)
    if not p:
        raise StartupError('NOT_FOUND', "That person doesn't work for you.", 404)
    s = row['state']
    if s.get('crunch'):                 # letting people go here counts toward making payroll, like the crunch's own cut
        s['crunch']['team_was'] = max(int(s['crunch'].get('team_was') or 0), len(team))
    team.remove(p)
    keep, works = _cut_plan(s, team)
    if s.get('crunch') and works and len(team) <= keep:
        s['crunch'] = None
    _layoff_mood(s)
    _save(row, team=team, state=s)
    _layoff_sanity(uid, 1)
    return {'said': f"{p['name']} is leaving. The team is shaken.", **view(uid)}


# --- money and mode --------------------------------------------------------------------------------

def money_in(uid, amount):
    uid = str(uid)
    row = _need(uid)
    if _amount(amount) <= 0:
        raise StartupError('BAD_AMOUNT', 'Pick how much to put in.')
    amt = _put_in(uid, row, amount)
    return {'said': f"You put {fmt(amt)} in. It belongs to the company now.", **view(uid)}


def set_salary(uid, monthly):
    row = _need(uid)
    s = row['state']
    s['founder_salary'] = float(min(50_000, int(_amount(monthly or 0, 'a salary'))))
    if E.backer_holders(row.get('holders') or []) and s['founder_salary'] > SALARY_NORMAL[s['stage']]:
        raise StartupError('TOO_MUCH', f"Players backed this company, so your salary stays normal: up to ${SALARY_NORMAL[s['stage']]:,} a month.")
    _save(row, state=s)
    over = s['founder_salary'] > SALARY_NORMAL[s['stage']]
    return {'said': "Investors will frown at that salary." if over else 'Salary set.', **view(uid)}


def set_topup(uid, monthly):
    row = _need(uid)
    s = row['state']
    s['topup_month'] = float(min(100_000, int(_amount(monthly or 0, 'a top-up'))))
    _save(row, state=s)
    return {'said': f"Every week, {fmt(s['topup_month'] / 4.33)} moves from your account to the company." if s['topup_month'] else 'Top-up stopped.',
            **view(uid)}


def set_mode(uid, mode):
    uid = str(uid)
    row = _need(uid)
    if mode not in ('side', 'full') or mode == row['mode']:
        return view(uid)
    if row['state'].get('closing'):
        raise StartupError('CLOSING', "You can't change how you work on it while the sale closes.")
    if row['state'].get('ipo'):
        raise StartupError('GOING_PUBLIC', "Going public needs you full-time. Call it off first.", 409)
    if mode == 'full' and _has_job(uid):
        raise StartupError('HAS_JOB', 'Quit your job first (in Jobs). Going full-time means no salary.')
    s = row['state']
    if mode == 'side' and E.has_investors(row.get('holders')):
        s['conf'] = max(0, _level(s, 'conf') - 15)
    plan = _plan(row)
    if mode == 'side':
        plan.update(pace='normal', price='usual')
    said, offers = "Full-time. No salary, all in." if mode == 'full' else 'Back to a side project.', list(row.get('offers') or [])
    raising = (s.get('raising') or {}).get('round')
    if mode == 'side' and raising and raising != 'pre-seed':
        # Investors in every later round back full-time founders, so this one is over.
        s['raising'] = None
        offers = [o for o in offers if o['kind'] != 'term_sheet']
        said += f" Your {E.ROUND_LABEL[raising]} round is off: those investors only back full-time founders."
    _save(row, mode=mode, state=s, plan=plan, offers=offers)
    return {'said': said, **view(uid)}


def seen(uid):
    row = current(uid) or last_outcome(uid)
    if row and (row.get('state') or {}).get('celebrate'):
        s = row['state']
        s['celebrate'] = []
        try:
            _save(row, state=s)
        except StartupError:        # something newer was saved: the moments are cleared next time
            pass
    return {'ok': True}


# --- pivots -----------------------------------------------------------------------------------------

def pivot_ideas(uid):
    row = _need(uid)
    s = row['state']
    life = _life_number(uid)
    ideas = _deal(uid, life, f"{row['id']}:p{int(s.get('pivots') or 0)}", row['sector'], int(s.get('experience') or 0))
    ideas = [i for i in ideas if i['key'] != row['idea'].get('key')] or ideas
    return [_public_idea(i) for i in ideas], ideas


def pivot(uid, idea_index):
    uid = str(uid)
    row = _need(uid)
    s = row['state']
    if s.get('closing'):
        raise StartupError('CLOSING', "You can't pivot while a sale closes.")
    _no_round(row, "You can't change the idea people are backing.")
    if s['stage'] not in ('build', 'fit'):
        raise StartupError('TOO_LATE', 'You can pivot before Grow. After that, you have a business to run.')
    if int(s.get('pivots') or 0) >= 2:
        raise StartupError('NO_MORE_PIVOTS', 'Two pivots is the limit.')
    _, ideas = pivot_ideas(uid)
    try:
        idea = next(i for i in ideas if i['index'] == int(idea_index))
    except (TypeError, ValueError, StopIteration):
        raise StartupError('BAD_IDEA', 'Pick one of the ideas.')
    s['pivots'] = int(s.get('pivots') or 0) + 1
    s['pmf'] = min(.98, idea['pmf'] + float(s.get('learning') or 0) / 200)
    s['market'] = idea['market']
    s['crowd'] = E.PROVEN['crowd'] if idea.get('proven') else 0
    s['quality'] = float(s['quality']) * .5
    s['customers'] = float(s['customers']) * .1
    s['weeks_in_stage'] = -4
    if s.get('milestones') and s['stage'] == 'build':
        s['milestones'] = E.milestones_kept(s)
    s['fit_weeks'] = 0
    s['interview'] = {**_talks(s, _clock_week(uid)), 'heard': {}, 'notes': []}      # what you heard was about the old idea
    s['two_year'] = None                # a new idea is an answer to the two-years question
    E.queue_fx(s, 'speed', [-.5] * 4)
    _save(row, state=s, idea=_public_idea(idea))
    return {'said': f"Pivoted to: {idea['pitch']}. What you learned from customers comes with you.", **view(uid)}


# --- endings ----------------------------------------------------------------------------------------

LESSON_WEEKS = 13           # a company closed sooner than this teaches nothing: no founder experience


def _taught(row):
    return int(row['state'].get('age_weeks') or 0) >= LESSON_WEEKS


def _lived(row):
    weeks = int(row['state'].get('age_weeks') or 0)
    if weeks < 1:
        return 'in its first week'
    return f"after {weeks} week{'' if weeks == 1 else 's'}" if weeks < 52 else f"after {round(weeks / 52, 1):g} year{'' if weeks == 52 else 's'}"


def _record(uid, row, outcome):
    f = _founder(uid)
    hist = list(f.get('history') or []) + [{'name': row['name'], 'sector': row['sector'], 'outcome': outcome['kind'],
                                            'years': round(int(row['state'].get('age_weeks') or 0) / 52, 1),
                                            'price': outcome.get('price'), 'you_got': outcome.get('you_got'),
                                            'week': outcome.get('week'), 'life': row.get('life_number')}]
    upd = {'history': hist[-20:]}
    if outcome['kind'] == 'shutdown' and _taught(row):
        upd['experience'] = min(MAX_EXPERIENCE, int(f.get('experience') or 0) + 1)
    if float(outcome.get('price') or 0) > float(f.get('best_exit') or 0) and outcome['kind'] != 'shutdown':
        upd['best_exit'] = float(outcome['price'])
    _update_founder(uid, **upd)


def _claim(row, status, week, lock=True):
    """Move a running company to sold/closed. Only one request can: the others get NOT_RUNNING. With `lock`, only the company
    as it was read (never one whose week is being worked out), so what's paid out is right."""
    if lock and _settling(row):
        raise _busy(row)
    q = supabase.table('startups').update({'status': status, 'closed_week': week, 'updated_at': _now()}) \
        .eq('id', row['id']).eq('status', 'running')
    if lock and row.get('updated_at'):
        q = q.eq('updated_at', row['updated_at'])
    if not q.execute().data:
        now = supabase.table('startups').select('status').eq('id', row['id']).limit(1).execute().data
        if lock and now and now[0]['status'] == 'running':
            raise _busy({})
        raise StartupError('NOT_RUNNING', 'That company has already been sold or closed.', 409)
    row.update(status=status, closed_week=week)


def _pay_ending(uid, row, amount, reason):
    """The founder's money from a claimed ending. If it can't be paid, the company runs on, so it can be tried again."""
    try:
        return _pay_founder(uid, amount, reason)
    except Exception:
        logger.error(f"Paying {uid} for the end of {row['id']} failed: the company is running again", exc_info=True)
        _save(row, lock=False, status='running', closed_week=None)
        raise


def _closing_backers(row, s, left, pay):
    """What backers get when the company ends without a sale: their part of its cash and of a quick sale (E.quick_sale_value)."""
    got, value = _backers_get(row, pay), E.quick_sale_value(s)
    if not got or not value:
        return got, 0.0
    sold = _backers_get(row, E.waterfall(left + value, row['holders'], float(s.get('debt') or 0), _vested(row)))
    return {k: max(v, sold[k]) for k, v in got.items()}, value


def _backers_get(row, pay):
    return {h['key']: pay.get(h['key'], 0.0) for h in E.backer_holders(row.get('holders') or [])}


def _tell_backers(row):
    """The ending is saved: pay the players who backed it. It never undoes or holds up the ending."""
    if not row['state'].get('backer_round') and not E.backer_holders(row.get('holders') or []):
        return
    from app.game import backers
    backers._later('company_ended', row)        # after the reply; backers.tick() pays any it misses


def _drop_questions(uid):
    """The company is gone, and so are its unanswered texts: they mustn't wait on (or count against) the next one."""
    try:
        supabase.table('cast_messages').update({'replied_with': '_none'}).eq('user_id', str(uid)).eq('character', 'startup') \
            .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute()
    except Exception as e:
        logger.warning(f'Dropping old startup texts for {uid} failed: {e}')


def _exit(uid, row, kind, price, buyer, week, earnout=None, moment=False, reply=True):
    """
    The company is sold: the waterfall decides who gets what. Pays the founder. earnout: {now, later} (section 27.2):
    the waterfall runs on the money paid now, and the founder's extra from the later money comes over two years.
    moment: the sale closed during the week, so its full-screen moment waits on the sold company.
    """
    uid = str(uid)
    _claim(row, 'sold', week)
    paid_now = float(earnout['now']) if earnout else float(price)
    mine, pay = founder_take(row, paid_now)
    later = _earnout_split(row, earnout)[1] if earnout else 0.0
    you_got = _pay_ending(uid, row, mine, f"Sale of {row['name']}")
    _drop_questions(uid)
    # Players who backed it are paid on the cash price: an earn-out is the founder's own bet.
    backers = _backers_get(row, pay if not earnout else founder_take(row, price)[1])
    invested = sum(float(h.get('invested') or 0) for h in row.get('holders') or [])
    tax = _money(you_got * TAX_RATE)
    label = {'acquihire': 'acqui-hired', 'team': 'sold to your team'}.get(kind, 'sold')
    head = (f"{row['name']} sold to {buyer} for {fmt(paid_now)} now, plus up to {fmt(earnout['later'])} over 2 years. "
            f"You got {fmt(you_got)}, and up to {fmt(later)} more if targets are hit." if earnout else
            f"{row['name']} {label} for {fmt(price)}. You got {fmt(you_got)}.")
    outcome = {'kind': 'acquihire' if kind == 'acquihire' else 'sold', 'price': paid_now, 'buyer': buyer,
               'you_got': float(you_got), 'tax': float(tax), 'week': week, 'put_in': float(row['state'].get('put_in') or 0),
               'investors_put_in': invested, 'waterfall': pay, 'backers': backers, 'headline': head,
               'earnout': earnout and {**earnout, 'you_get_later': round(later, 2)}}
    s = row['state']
    s['closing'] = s['ipo'] = None
    s.pop('settling', None)
    s['celebrate'] = [{'key': 'exit', 'week': week, 'title': 'You sold your startup',
                       'body': f"{head} Set aside for tax ~{fmt(tax)}."}] if moment else []
    if kind != 'acquihire':
        _badge(uid, 'exit', row['name'], week)
    _save(row, lock=False, status='sold', closed_week=week, outcome=outcome, state=s, offers=[])
    _tell_backers(row)
    _record(uid, row, outcome)
    if kind == 'acquihire':
        _acquihire_job(uid, buyer)
    if earnout:
        try:
            _start_earnout(uid, row, buyer, later, week)
        except Exception as e:
            logger.error(f'Earn-out for {uid} failed to start: {e}', exc_info=True)
    _text(uid, f"🎉 {outcome['headline']} You'd put in {fmt(outcome['put_in'])}. Set aside for tax ~{fmt(tax)}.", week, push=True)
    _net_worth(uid)
    if not reply:
        return outcome
    return {'said': outcome['headline'], 'outcome': outcome, **view(uid)}


def _start_earnout(uid, row, buyer, later, week):
    if later < 1:            # investors' preferences take all of the later money: nothing to wait for
        _text(uid, f"🤝 The earn-out from {buyer} would all go to your investors' preferences, so there's nothing more to come for you.", week)
        return
    s = row['state']
    conc = E.big_share(s) >= .25
    p = max(.25, min(.8, .5 + .2 * min(1.0, max(0.0, E.growth_year(s))) - (.15 if conc else 0)))
    job_id = _acquihire_job(uid, buyer, EARNOUT['title'], EARNOUT['salary'])
    title = EARNOUT['title'] if job_id else None
    half = round(later / 2, 2)
    _update_founder(uid, earnout={'company': row['name'], 'buyer': buyer, 'title': title, 'job_id': job_id, 'start': week,
                                  'p': round(p, 3),
                                  'parts': [{'week': week + 52, 'amount': half}, {'week': week + EARNOUT['weeks'], 'amount': round(later - half, 2)}]})
    if title:
        _text(uid, f"🤝 You now work for {buyer} as {title} of {row['name']}. Stay two years and hit the targets to get the rest. "
                   f"Leave, and it's gone.", week)


def _acquihire_job(uid, buyer, title='Head of Product', salary=72000):
    """A job at the buyer. Its id if it was created, else None."""
    if _has_job(uid):
        return None
    job_id = str(uuid.uuid4())
    try:
        supabase.table('jobs').insert({
            'id': job_id, 'user_id': str(uid), 'title': title, 'company': buyer, 'salary': salary,
            'level': 'senior', 'experience_months': 0, 'industry': 'tech', 'months_worked': 0, 'is_current': True, 'kind': 'job',
            'weekly_pay': 0, 'sanity_per_week': 0,
        }).execute()
        import uuid as _u
        from app.services.profile_service import ProfileService
    except Exception as e:
        logger.warning(f'Acqui-hire job for {uid} failed: {e}')
        return None
    try:
        ProfileService.recalculate_monthly_income(_u.UUID(str(uid)))
    except Exception as e:
        logger.warning(f'Income after the acqui-hire job for {uid} failed: {e}')
    return job_id


def post_mortem(row):
    """What killed it, in plain words."""
    s = row['state']
    u = unit(row['sector'])
    sec = E.SECTORS[row['sector']]
    team_n = max(int(s.get('max_team_before_fit') or 0), len(row.get('team') or []) if s['stage'] in ('build', 'fit') else 0)
    weeks = _last_weeks(row['id'], 4)
    burn = sum(float(w['costs']) for w in weeks) / max(1, len(weeks)) * E.WPM if weeks else 0
    lines = []
    if team_n >= 3 and s['stage'] in ('build', 'fit'):
        lines.append(f"You hired {team_n} people before you had {sec['fit_n']} {u} who stayed. Your burn was {fmt(burn)} a month.")
    if int(s.get('talk_weeks') or 0) <= 2 and s['stage'] in ('build', 'fit'):
        n = int(s.get('talk_weeks') or 0)
        lines.append(f"You spent {n} week{'' if n == 1 else 's'} talking to customers. The founders who make it usually spend far more.")
    if s['stage'] == 'fit':
        ret = E.retention_month(s, _power(row))
        lines.append(f"{u.capitalize()} didn't stick: about {ret * 100:.0f}% stayed each month, against {sec['target'] * 100:.0f}% needed.")
    if s['stage'] == 'build':
        lines.append("It never launched. Ship something small sooner, then learn from real customers.")
    if float(s['market']) < sec['market'][0] * .4 and s['stage'] != 'build':
        lines.append("The market was small: even everyone who could buy it wasn't enough.")
    if int(s.get('rounds_failed') or 0):
        lines.append("A round failed when the money was low. Start raising with 12 months of runway, not 3.")
    if not lines:
        lines.append("The money ran out before the growth came. Runway is time to learn, and it went faster than the learning.")
    proven = L.PROVEN_IDEAS.get((row.get('idea') or {}).get('key'))
    if proven and float(s.get('crowd') or 0):
        head = ["The idea was proven: others built big companies on it. The execution is what sank yours."]
        if s['stage'] != 'build' and float(s['quality']) < E.PROVEN['clear_quality']:
            head.append(f"Rivals were already there, and your product never got clearly better than theirs "
                        f"(quality {float(s['quality']):.0f}, and about {E.PROVEN['clear_quality']} beats them).")
        return head + lines[:2] + [f"💡 Where most companies with this idea failed: {proven[1]}"]
    return lines[:3]


def _latest(row):
    """The company's state and cap table as saved now. Once it's claimed nothing else can change them."""
    try:
        now = supabase.table('startups').select('state, holders').eq('id', row['id']).limit(1).execute().data
        if now:
            row.update(state=now[0]['state'], holders=now[0]['holders'])
    except Exception as e:          # its ending is worked out from what was read before
        logger.warning(f"Re-reading {row['id']} as it closes failed: {e}")
    return row['state']


def close(uid, reason='shutdown', row=None, week=None):
    """Shut the company down. What's left in its account goes to investors first, then to shareholders."""
    uid = str(uid)
    row = row or _need(uid)
    week = week or _clock_week(uid)
    s = row['state']
    _claim(row, 'closed', week, lock=reason != 'new_life')
    if reason == 'new_life':        # (claimed without the lock: a backer round may have landed since `row` was read)
        s = _latest(row)
    # A founder's new life keeps nothing, but the players who backed them still get what's left.
    wound_up = reason in ('shutdown', 'idle')
    left = max(0.0, float(s.get('cash') or 0))
    pay = E.waterfall(left, row.get('holders') or [], float(s.get('debt') or 0), _vested(row)) if left else {}
    mine = pay.get('founder', 0) if wound_up else 0
    backers, quick_sale = _closing_backers(row, s, left, pay)
    you_got = _pay_ending(uid, row, mine, f"What was left of {row['name']}") if mine else Decimal('0')
    _drop_questions(uid)
    lessons = post_mortem(row) if wound_up else []
    outcome = {'kind': 'shutdown' if wound_up else reason, 'backers': backers, 'quick_sale': quick_sale, 'price': 0, 'you_got': float(you_got), 'week': week,
               'put_in': float(s.get('put_in') or 0), 'lessons': lessons,
               'headline': f"{row['name']} closed {_lived(row)}."}
    s['crunch'] = s['ipo'] = None
    s.pop('settling', None)
    _save(row, lock=False, status='closed', closed_week=week, outcome=outcome, state=s, offers=[])
    _tell_backers(row)
    if wound_up:
        before = int(_founder(uid).get('experience') or 0)
        _record(uid, row, outcome)
        investors = E.has_investors(row.get('holders'))
        msg = f"🕯️ {outcome['headline']}" + (" Your investors got a note: \"Here's what we learned.\"" if investors else " What you learned:") + "\n"
        msg += '\n'.join(f'• {x}' for x in lessons)
        if not _taught(row):
            msg += f"\nIt closed too soon to count as founder experience: that takes {LESSON_WEEKS} weeks of running a company."
        elif before < MAX_EXPERIENCE:
            msg += "\nFounder experience +1: on your next startup, rounds come easier and you'll have one more idea to pick from."
        _text(uid, msg, week, push=True)
    _net_worth(uid)
    if reason != 'shutdown':
        return outcome              # (nobody is looking at the screen)
    return {'said': outcome['headline'], 'outcome': outcome, **view(uid)}


def reset_for_new_life(uid):
    """A new life: the company doesn't come along, and neither does an earn-out."""
    row = current(uid)
    if row:
        close(uid, 'new_life', row=row)
    try:
        if _founder_earnout(uid):
            _update_founder(uid, earnout=None)
    except Exception as e:
        logger.warning(f'Earn-out reset for {uid} failed: {e}')


def last_outcome(uid, life=None):
    """The last company of this life that was sold or shut down (a new life's closing isn't an ending to show)."""
    life = _life_number(uid) if life is None else life
    rows = supabase.table('startups').select('*').eq('founder_id', str(uid)).neq('status', 'running') \
        .eq('life_number', life).order('created_at', desc=True).limit(1).execute().data
    row = rows[0] if rows else None
    return row if row and (row.get('outcome') or {}).get('kind') != 'new_life' else None


def _running_value_of(uid):
    try:
        row = current(uid)
    except Exception:
        return 0.0
    return E.paper_value(row['state'], row.get('holders') or []) if row else 0.0


def own_value_of(uid):
    """The founder's shares in the startup they run (50% of the last round's price, or their share of the company's cash),
    and in any they took public (app/game/listing.py)."""
    from app.game import listing
    return sum(parallel(lambda: _running_value_of(uid), lambda: listing.values(uid)[0]))


def paper_value_of(uid):
    """For net worth: their shares in the startups they founded, and their stakes in other players' startups."""
    from app.game import backers, listing
    mine, stakes, shares = parallel(lambda: _running_value_of(uid), lambda: backers.pledged_value(uid), lambda: listing.values(uid))
    return mine + stakes + sum(shares)


def _net_worth(uid):
    try:
        import uuid as _u
        from app.services.profile_service import ProfileService
        ProfileService.recalculate_net_worth(_u.UUID(str(uid)))
    except Exception as e:
        logger.warning(f'Net worth after a startup change for {uid} failed: {e}')


def round_open(s):
    """Is a backer round open (app/game/backers.py)? Then no offers or term sheets come: nobody gets a tip-off."""
    ref = s.get('backer_round')
    return bool(ref) and datetime.now(timezone.utc) < datetime.fromisoformat(ref['until']) + ROUND_GRACE


def _no_round(row, what):
    if round_open(row['state']):
        raise StartupError('ROUND_OPEN', f"You're raising from players. {what}", 409)


def _need(uid):
    row = current(uid)
    if not row:
        raise StartupError('NO_STARTUP', "You don't run a startup.", 404)
    return row


# --- texts -----------------------------------------------------------------------------------------

def _text(uid, body, week, replies=None, push=False):
    from app.game import cast
    try:
        return cast.send(uid, 'startup', body, week=week, replies=replies,
                         push_due_at=(datetime.now(timezone.utc) + cast.PUSH_DELAY) if push or replies else None)
    except Exception as e:
        logger.warning(f'Startup text for {uid} failed: {e}')
        return None


def _fits(t, row):
    sectors, stages = t[1], t[2]
    return (sectors == 'any' or row['sector'] in sectors) and row['state']['stage'] in stages


def after_week(uid, week):
    """A text from the team, customers or the market (most weeks), and the monthly investor update. Returns how many."""
    uid, week = str(uid), int(week)
    row = current(uid)
    if not row or int(row['founded_week']) >= week:
        return 0
    s = row['state']
    rng = _rng(uid, row['id'], week, 'texts')
    sent = 0
    used = list(s.get('texts_used') or [])
    if rng.random() < .7:
        fitting = [t for t in L.TEXTS if _fits(t, row) and t[0] not in used[-min(20, max(0, len(L.TEXTS) - 5)):]]
        own = [(k, row['sector'], st, who, body, reps) for k, st, who, body, reps in L.IDEA_TEXTS.get((row.get('idea') or {}).get('key'), [])
               if s['stage'] in st and k not in used]
        alone = not row.get('team') and row.get('cofounder') is None
        if alone:
            own = [t for t in own if t[3] != 'team']
        if own and rng.random() < .4:
            fitting = own
        if alone:
            fitting = [t for t in fitting if t[3] != 'team'] or fitting
        if fitting:
            key, _, _, who, body, replies = rng.choice(fitting)
            name = (rng.choice(row['team'])['name'] if row.get('team') else (row.get('cofounder') or {}).get('name')) or 'Your first hire'
            fill = {'name': name, 'co': row['name'], 'unit': unit(row['sector']), 'unit_one': unit(row['sector'], one=True)}
            opts = []
            for i, rep in enumerate(replies):
                fx = dict(rep.get('fx') or {})
                sanity = int(fx.pop('sanity', 0) or 0)
                if rep.get('lesson'):
                    fx['lesson'] = rep['lesson']
                opts.append({'id': 'ab'[i], 'label': rep['label'], 'response': (rep.get('response') or '').format(**fill) or None,
                             'rel': 0, 'sanity': sanity, 'cash': 0, 'fx': {**fx, 'startup': row['id']}})
            if _text(uid, f"{E.SECTORS[row['sector']]['emoji']} {row['name']}\n{body.format(**fill)}", week, replies=opts):
                used.append(key)
                sent += 1
    if week % 4 == 0 and E.has_investors(row.get('holders')):
        g = E.growth_13(s)
        lead = next((h['name'] for h in reversed(row['holders']) if h.get('kind') == 'preferred' and not h.get('players') and h['key'].startswith('inv:')), 'Your investors')
        how = 'growing' if g > .05 else 'flat' if g > -.05 else 'shrinking'
        opts = [{'id': 'a', 'label': "Send the honest numbers", 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0,
                 'fx': {'startup': row['id'], 'update': 'honest', 'growth': round(g, 3)}},
                {'id': 'b', 'label': "Put a positive spin on it", 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0,
                 'fx': {'startup': row['id'], 'update': 'spin', 'growth': round(g, 3)}}]
        if _text(uid, f"📊 {lead}: Can you send the monthly update? (Honestly: you're {how}.)", week, replies=opts):
            sent += 1
    s['texts_used'] = used[-40:]
    try:
        _save(row, state=s)
    except StartupError:            # you did something meanwhile: add only the list of texts to the newer state
        row = current(uid)
        if row:
            _save(row, state={**row['state'], 'texts_used': used[-40:]})
    return sent


def apply_reply(uid, msg, option):
    """A reply to a startup text (cast.reply calls this after the reply's own sanity)."""
    for wait in (.4, .8, 1.6, 3.2, None):
        try:
            return _apply_reply(uid, msg, option)
        except StartupError as e:   # the company changed at the same moment, or its week is being worked out: on top of that
            if e.code != 'BUSY' or wait is None:
                raise
            time.sleep(wait)


def _apply_reply(uid, msg, option):
    uid = str(uid)
    fx = dict(option.get('fx') or {})
    sid = fx.pop('startup', None)
    row = current(uid)
    if not row or row['id'] != sid:
        return
    s = row['state']
    lesson = fx.pop('lesson', None)
    week = msg.get('week') or _clock_week(uid)
    say = None
    if 'big' in fx or 'big_renew' in fx:
        say = _big_reply(uid, row, s, fx, msg, option, int(week))
        _save(row, state=s)
        if say:
            _text(uid, say, week)
        if lesson:
            _text(uid, f"💡 Founder tip: {lesson}", week)
        return
    if 'update' in fx:
        g = float(fx.get('growth') or 0)
        if fx['update'] == 'honest':
            s['conf'] = max(0, min(100, _level(s, 'conf') + (5 if g > .05 else -3 if g < -.05 else 1) + 2 * int(s.get('spin_debt') or 0)))
            s['spin_debt'] = 0
            say = 'Thanks for the straight numbers. We appreciate it.'
        else:
            caught = int(s.get('spin_debt') or 0) and g < 0
            if caught:
                s['conf'] = max(0, _level(s, 'conf') - 8 * int(s['spin_debt']))
                s['spin_debt'] = 0
                say = "We compared your last updates with the numbers. We'd rather hear the truth."
            else:
                s['conf'] = min(100, _level(s, 'conf') + 4)
                s['spin_debt'] = int(s.get('spin_debt') or 0) + 1
                say = 'Sounds great! Keep it up.'
        _save(row, state=s)
        _text(uid, f"📊 {say}", week)
        return
    chance = fx.pop('chance', None)
    if chance:
        rng = _rng(uid, msg.get('id'), option.get('id'), 'chance')
        out = dict(chance['yes'] if rng.random() < chance['p'] else chance['no'])
        say = out.pop('say', None)
        for k, v in out.items():
            if isinstance(v, list):
                fx[k] = v
            else:
                fx[k] = float(fx.get(k) or 0) + float(v)
    _apply_fx(row, s, fx)
    _save(row, state=s)
    if say:
        _text(uid, say, week)
    if lesson:
        _text(uid, f"💡 Founder tip: {lesson}", week)


def _apply_fx(row, s, fx):
    for k in ('quality', 'learning', 'brand', 'morale', 'conf'):
        if fx.get(k):
            now = _level(s, k) if k in LEVELS else float(s.get(k) or 0)
            s[k] = max(0.0, min(100.0, now + float(fx[k])))
    if fx.get('customers'):
        s['customers'] = max(0.0, float(s['customers']) * (1 + float(fx['customers'])))
    if fx.get('burn'):
        _, parts = E.burn_parts(s, row.get('team') or [], _power(row))
        s['cash'] = float(s['cash']) + float(fx['burn']) * max(200.0, sum(parts.values()))
    _crunch_over(s)
    for k in ('speed', 'demand', 'churn'):
        if fx.get(k):
            E.queue_fx(s, k, fx[k])


def _expire_texts(uid, before_week):
    """Startup texts nobody answered in TEXT_OPEN_WEEKS weeks lapse; opened and ignored, the team's morale slips."""
    from app.game import cast
    cutoff = int(before_week) - TEXT_OPEN_WEEKS
    try:
        rows = supabase.table('cast_messages').select('*').eq('user_id', str(uid)).eq('character', 'startup') \
            .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null') \
            .neq('held', True).lt('week', cutoff).execute().data or []
    except Exception as e:
        logger.warning(f'Startup text expiry for {uid} failed: {e}')
        return
    for m in rows:
        supabase.table('cast_messages').update({'replied_with': '_none'}).eq('id', m['id']).execute()
        row = current(uid)
        about = {(o.get('fx') or {}).get('startup') for o in m.get('replies') or []} - {None}
        for _ in range(3):
            if not row or (about and row['id'] not in about):       # (a question about an earlier company isn't this one's fault)
                break
            st = row['state']
            ignored = (list(st.get('ignored') or []) + [int(m.get('week') or before_week)])[-20:]
            morale = {'morale': max(0, _level(st, 'morale') + NO_REPLY_MORALE)} if m.get('read_at') else {}
            try:
                _save({**row, '_mine': True}, state={**st, 'ignored': ignored, **morale})
                break
            except StartupError:        # changed just now: on top of that
                row = current(uid)
        cast.release_next(uid, 'startup', week=int(before_week) - 1)
