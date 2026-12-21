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
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from app import supabase
from app.game import startup_engine as E
from app.game import startup_lines as L
from app.services.balance_service import BalanceService

logger = logging.getLogger(__name__)

FOUNDING_FEE = 500
MIN_MONEY_IN = 1000
TEXT_OPEN_WEEKS = 4
NO_REPLY_MORALE = -3
OFFER_WEEKS = 3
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


def _save(row, **fields):
    fields['updated_at'] = _now()
    supabase.table('startups').update(fields).eq('id', row['id']).execute()
    row.update(fields)
    return row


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


def _has_job(uid):
    return any((j.get('kind') or 'job') != 'gig' for j in _current_jobs(uid))


def _gig_count(uid):
    """Gigs held now. A startup is your side gig: you can't found one while you have gigs, or take one while you run it."""
    return sum(1 for j in _current_jobs(uid) if j.get('kind') == 'gig')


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

def climate(uid, week):
    """Hot / normal / winter for this player's game: drifts every 13 weeks; a stock crash brings winter, a bull run heat."""
    life = _life_number(uid)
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


def hot_sector(uid, week):
    """One sector is in fashion each game year."""
    year = (int(week) - 1) // 52
    return _rng(uid, _life_number(uid), year, 'hot_sector').choice(list(E.SECTORS))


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


def founding_view(uid):
    uid = str(uid)
    f = _founder(uid)
    life = _life_number(uid)
    extra = min(MAX_EXPERIENCE, int(f.get('experience') or 0))
    n = int(f.get('founded') or 0)
    return {
        'sectors': [{'key': k, 'label': v['label'], 'emoji': v['emoji'], 'pitch': L.SECTOR_PITCH[k],
                     'ideas': [_public_idea(i) for i in _deal(uid, life, n, k, extra)]} for k, v in E.SECTORS.items()],
        'cofounders': _cofounders(uid, life, n),
        'fee': FOUNDING_FEE, 'min_money': MIN_MONEY_IN, 'cash': float(BalanceService.get_current_balance(uid)),
        'has_job': _has_job(uid), 'gigs': _gig_count(uid), 'experience': extra,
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
    _tell_followers(uid, name)
    return row


def _tell_followers(uid, name):
    """A new company goes on the founder's timeline, and their followers see it in their notifications
    screen (no push: founding is news, not an alert)."""
    try:
        from app.services.push_notification_service import ExpoPushService
        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase, user_id=uid, move_type='start_startup', item_name=name, push=False)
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


def _diligence(row, s):
    """What a buyer checks while a sale closes (section 27.1): [{key, label, ok}], and the risk it fails."""
    c = s.get('closing') or {}
    week = int(s.get('week') or 0)
    investors = any(h.get('kind') == 'preferred' for h in row.get('holders') or [])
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


def view(uid):
    """The Startup app screen: the company, or the founding screen's data."""
    uid = str(uid)
    row = current(uid)
    if not row:
        last = last_outcome(uid)
        return {'startup': None, 'founding': founding_view(uid), 'earnout': _earnout_view(uid),
                'last': last and {'name': last['name'], 'sector': last['sector'], 'outcome': last.get('outcome'),
                                  'celebrate': (last.get('state') or {}).get('celebrate') or []}}
    s = row['state']
    team = row.get('team') or []
    power = _power(row)
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    gross, parts = E.burn_parts(s, team, power, plan['pace'], plan['price'])
    runway = E.runway_months(s, team, power, plan['pace'], plan['price'])
    progress, gate = E.stage_progress(s, power, plan['price'])
    weeks = _last_weeks(row['id'])
    last = weeks[-1] if weeks else None
    holders = row.get('holders') or []
    post = float(s.get('post') or 0)
    r, why_not = E.can_raise(s, row['mode'])
    week = _clock_week(uid)
    cl = climate(uid, week)
    hot = hot_sector(uid, week)
    closing = bool(s.get('closing'))
    if closing:
        r, why_not = None, "You agreed not to raise while the sale closes."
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
            'quality': round(float(s['quality'])), 'brand': round(float(s.get('brand') or 50)),
            'morale': round(float(s.get('morale') or 70)), 'learning': round(float(s.get('learning') or 0)),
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
            'investor_confidence': round(float(s.get('conf') or 60)) if len(holders) > 1 and any(h.get('kind') == 'preferred' for h in holders) else None,
            'funding': {'rounds': row.get('rounds') or [], 'next': r and E.ROUND_LABEL[r], 'next_key': r, 'why_not': why_not,
                        'raising': s.get('raising'), 'climate': cl, 'climate_line': CLIMATE_LINE[cl],
                        'hot_sector': E.SECTORS[hot]['label'], 'is_hot': hot == row['sector']},
            'offers': [_offer_view(row, o) for o in row.get('offers') or []],
            'crunch': s.get('crunch'), 'two_year': s.get('two_year'),
            'team_buyout': None if closing else (lambda p: p and {'price': p, 'you_get': round(founder_take(row, p)[0], 2)})(E.team_buyout_price(s)),
            'can_pivot': pivot_ok, 'pivots': int(s.get('pivots') or 0),
            'celebrate': s.get('celebrate') or [],
            'closing': _closing_view(row, s, week), 'default_alive': _alive_view(s, team, power, plan), 'big_customer': _big_view(s),
        },
        'earnout': _earnout_view(uid),
    }


def settings_view(row):
    side = row['mode'] != 'full'
    out = [{'key': 'focus', 'label': 'Focus', 'options': [
        {'key': 'build', 'label': 'Build', 'hint': 'a better product'},
        {'key': 'sell', 'label': 'Sell', 'hint': 'more customers'},
        {'key': 'fix', 'label': 'Fix', 'hint': 'fewer leave'},
        {'key': 'talk', 'label': 'Talk to customers', 'hint': 'learn what they need'}]}]
    if not side:
        out += [{'key': 'pace', 'label': 'Pace', 'options': [
                    {'key': 'lean', 'label': 'Lean', 'hint': 'half the marketing'},
                    {'key': 'normal', 'label': 'Normal', 'hint': ''},
                    {'key': 'blitz', 'label': 'Blitz', 'hint': '2.5× marketing, −4 sanity'}]},
                {'key': 'price', 'label': 'Price', 'options': [
                    {'key': 'low', 'label': '−20%', 'hint': 'more sign up'},
                    {'key': 'usual', 'label': 'As is', 'hint': ''},
                    {'key': 'high', 'label': '+20%', 'hint': 'fewer sign up'}]}]
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    for o in out:
        o['value'] = plan[o['key']]
    return out


# --- the weekly card ----------------------------------------------------------------------------------

def run_card(uid, week):
    """The "Run your startup" card for this week's deck, or None (no startup, or founded during this week)."""
    uid = str(uid)
    row = current(uid)
    if not row or int(row['founded_week']) >= int(week):
        return None
    s = row['state']
    team = row.get('team') or []
    power = _power(row)
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    runway = E.runway_months(s, team, power, plan['pace'], plan['price'])
    progress, gate = E.stage_progress(s, power, plan['price'])
    weeks = _last_weeks(row['id'], 1)
    last = weeks[-1] if weeks else None
    tone = 'green' if runway is None or runway >= 6 else 'amber' if runway >= 3 else 'red'
    teaser = ('⚠️ Payroll is due and the money is short' if s.get('crunch') else
              f"⏳ {runway:.0f} months of runway" if runway is not None else '💚 Making money')
    notes = []
    if s.get('raising'):
        notes.append(f"Raising: investor meetings this week ({s['raising']['weeks_left']} weeks left in the round). The team works at 70%.")
    if s.get('crunch'):
        notes.append("You can't make payroll. Decide in the Startup app, or it's decided for you at the end of the week.")
    if s.get('two_year'):
        notes.append(f"{s['two_year'].get('years', 2)} years without {'a launch' if s['stage'] == 'build' else 'fit'}. "
                     f"Decide in the Startup app: close, or one more year.")
    if s.get('closing'):
        c = s['closing']
        notes.append(f"📋 {c['buyer'][0].upper() + c['buyer'][1:]} is checking the company before the sale closes "
                     f"({max(1, int(c['ends']) - int(week) + 1)} weeks left). Keep the numbers steady.")
    big = _big_view(s)
    if big and big['warning']:
        notes.append(f"🏢 {big['name']} is {big['share'] * 100:.0f}% of your revenue.")
    if [o for o in row.get('offers') or [] if o['kind'] != 'term_sheet']:
        notes.append('🤝 You have an offer for the company. See it in the Startup app.')
    if [o for o in row.get('offers') or [] if o['kind'] == 'term_sheet']:
        notes.append('🧾 A term sheet is waiting in the Startup app.')
    since_talk = int(s.get('week') or week) - int(s.get('last_talk') or row['founded_week'])
    if s['stage'] in ('build', 'fit') and since_talk >= TIP_AFTER_WEEKS and plan['focus'] != 'talk':
        notes.append(f"💡 {since_talk} weeks since you talked to customers.")
    keep = {'cash': 0, 'sanity': 0, 'income': 0}
    return {
        'kind': 'startup', 'category': 'startup', 'icon': '🚀', 'character': None,
        'title': f"Run {row['name']}", 'body': "Set this week's focus. Anything you don't touch runs like last week.",
        'teaser': teaser,
        'choices': [
            {'id': 'left', 'label': 'Same as last week', 'outcome': 'Same plan as last week. Back to work. 🚀', **keep},
            {'id': 'right', 'label': 'Go with this plan', 'outcome': 'Plan set. Back to work. 🚀', **keep},
        ],
        'startup': {
            'id': row['id'], 'name': row['name'], 'emoji': E.SECTORS[row['sector']]['emoji'], 'stage': E.STAGE_LABEL[s['stage']],
            'runway_months': None if runway is None else round(runway, 1), 'runway_tone': tone,
            'cash': round(float(s['cash']), 2), 'customers': round(float(s['customers'])), 'unit': unit(row['sector']),
            'last': last and {'new': round(float(last['new'])), 'churned': round(float(last['churned'])), 'revenue': float(last['revenue']),
                              'costs': float(last['costs']), 'causes': (last.get('causes') or [])[:3]},
            'signal': (last or {}).get('signal') or None, 'fit_target': E.SECTORS[row['sector']]['target'],
            'progress': round(progress, 3), 'gate': gate, 'settings': settings_view(row), 'notes': notes,
            'side_project': row['mode'] != 'full', 'last_focus': s.get('last_focus'),
            'default_alive': (_alive_view(s, team, power, plan) or {}).get('line'),
        },
    }


def apply_plan(uid, plan):
    """The card's plan {focus, pace, price}. A side project only sets its focus. Returns the card's outcome line."""
    row = current(uid)
    if not row or not isinstance(plan, dict):
        return 'Same plan as last week. Back to work. 🚀'
    allowed = {'focus': set(E.FOCUS), 'pace': set(E.PACE), 'price': set(E.PRICE)}
    if row['mode'] != 'full':
        allowed = {'focus': allowed['focus']}
    cur = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    said = []
    for k, v in plan.items():
        if k in allowed and v in allowed[k] and cur.get(k) != v:
            cur[k] = v
            said.append({'build': 'build', 'sell': 'sell', 'fix': 'fix what makes people leave', 'talk': 'talk to customers',
                         'lean': 'lean', 'normal': 'normal pace', 'blitz': 'blitz', 'low': 'price −20%', 'usual': 'price as is',
                         'high': 'price +20%'}[v])
    if not said:
        return 'Same plan as last week. Back to work. 🚀'
    _save(row, plan=cur)
    warn = ' Switching focus slows the team down this week.' if 'focus' in plan and plan['focus'] != row['state'].get('last_focus') \
        and plan['focus'] != 'talk' and row['state'].get('last_focus') else ''
    return f"Plan set: {', '.join(said)}.{warn} 🚀"


# --- the week ---------------------------------------------------------------------------------------

# Badges a founder keeps for good, shown on their profile (section 15.3).
BADGES = {'scale': ('📈', '$1M ARR'), 'lead': ('🏆', '$10M ARR'), 'unicorn': ('🦄', 'Unicorn'), 'exit': ('🎉', 'Sold a startup')}


def _badge(uid, key, company, week):
    """Give a badge once (the exit badge once per company)."""
    if key not in BADGES:
        return
    try:
        f = _founder(uid)
        have = list(f.get('badges') or [])
        if any(b['key'] == key and (key != 'exit' or b.get('company') == company) for b in have):
            return
        emoji, title = BADGES[key]
        new = have + [{'key': key, 'emoji': emoji, 'title': title, 'company': company, 'week': week}]
        exits = [b for b in new if b['key'] == 'exit']
        _update_founder(uid, badges=[b for b in new if b['key'] != 'exit'] + exits[-50:])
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
    for key in ('unicorn', 'exit', 'lead', 'scale'):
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
    row = current(uid) or row        # (a lapsed text may have changed morale)
    s = row['state']
    s['week'] = week
    s['age_weeks'] = week - int(row['founded_week'])
    team = row.get('team') or []
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    cl = climate(uid, week)
    hot = hot_sector(uid, week) == row['sector']
    ctx = {'climate': cl, 'mode': row['mode'], 'raising': bool(s.get('raising')), 'cofounder': row.get('cofounder'),
           'experience': int(s.get('experience') or 0), 'hot_sector': hot}
    rng = _rng(uid, row['id'], week, 'week')
    facts = []
    events = []
    personal = Decimal('0')

    # Last week's crunch, still open: decided for you.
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


def _settle_rest(uid, week, row, s, team, plan, ctx, rng, facts, events, personal):

    brng = _rng(uid, row['id'], week, 'big')          # its own dice: the rest of the week rolls as before
    _big_before(uid, row, s, brng, week, facts)
    r = E.week(s, team, plan, ctx, rng)
    power = r['power']
    if plan['focus'] == 'talk':
        s['talk_weeks'] = int(s.get('talk_weeks') or 0) + 1
    if s['stage'] in ('build', 'fit'):
        s['max_team_before_fit'] = max(int(s.get('max_team_before_fit') or 0), len(team))
    # Morale and brand drift back; blitz wears the team down.
    s['morale'] = max(0, min(100, float(s.get('morale') or 70) + (70 - float(s.get('morale') or 70)) * .05
                             + {'blitz': -2, 'lean': .5}.get(r['pace'], 0)))
    s['brand'] = max(0, min(100, float(s.get('brand') or 50) + (50 - float(s.get('brand') or 50)) * .02))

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
            _text(uid, say, week, push=ev in ('launch', 'fit', 'scale', 'lead'))
        if ev in ('launch', 'fit', 'scale', 'lead'):
            s['morale'] = min(100, float(s['morale']) + 5)
            _celebrate(s, ev, {'launch': f"{row['name']} is live", 'fit': 'You found product-market fit',
                               'scale': '$1M a year in revenue', 'lead': '$10M a year in revenue'}[ev],
                       say, week)
            _badge(uid, ev, row['name'], week)

    # Investor confidence moves once a month with growth.
    if any(h.get('kind') == 'preferred' for h in row.get('holders') or []) and week % 4 == 0:
        g = E.growth_13(s)
        s['conf'] = max(0, min(100, float(s.get('conf') or 60) + (5 if g > .15 else -8 if g < 0 else 0)
                               - (5 if float(s.get('founder_salary') or 0) > SALARY_NORMAL[s['stage']] else 0)))

    offers = [o for o in row.get('offers') or [] if int(o.get('expires_week') or 0) >= week]
    for o in row.get('offers') or []:
        if o not in offers:
            _text(uid, f"⌛ The {'term sheet' if o['kind'] == 'term_sheet' else 'offer'} from {o.get('investor') or o.get('buyer')} expired.", week)
    _raise_week(uid, row, s, power, ctx, rng, offers, week)
    _offers_week(uid, row, s, team, ctx, rng, offers, week)

    # Two years without fit: ask once at 2 years and again at 3.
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
    _save(row, state=s, stage=s['stage'], offers=offers)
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
    line = _line(row, wk)
    line['amount'] = float(personal)
    if sold:
        line['events'] = list(line['events']) + ['sold']
        line['amount'] += float(sold.get('you_got') or 0)
        line['facts'] = list(line['facts']) + [sold['headline']]
    return line


# --- closing a sale (section 27.1) ----------------------------------------------------------------

def _start_closing(uid, row, o, week, earnout=False):
    s = row['state']
    weeks = CLOSING_WEEKS[o['kind']]
    s['closing'] = {'id': o['id'], 'kind': o['kind'], 'buyer': o['buyer'], 'price': float(o['price']),
                    'earnout': o.get('earnout') if earnout else None, 'started': week, 'ends': week + weeks - 1,
                    'customers_at': float(s['customers']), 'crunch_seen': bool(s.get('crunch'))}
    s['raising'] = None                       # a no-shop clause: no other offers, no raise
    _save(row, state=s, offers=[])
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
        s['morale'] = max(0, float(s.get('morale') or 70) - 10)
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
    s['morale'] = max(0, float(s.get('morale') or 70) - 10)
    facts.append({'key': 'big', 'label': f"{b['name']} left: −{fmt(month)} a month", 'fact': True})
    _text(uid, L.BIG_LEFT.format(client=b['name'], why=why, month=fmt(month), pct=round(share * 100), co=row['name']), week, push=True)
    _text(uid, f"💡 Founder tip: {L.BIG_LEFT_TIP}", week)


def _big_before(uid, row, s, rng, week, facts):
    """Before the week's sales: the big customer may leave (or leave for good after an unanswered renewal)."""
    b = s.get('big')
    if not b:
        return
    if b.get('renew_asked') and week >= int(b['renew_asked']) + BIG['answer_weeks']:
        _big_leave(uid, row, s, week, facts, " (you didn't answer their renewal, so they went with a rival)")
        return
    leave = .01 + (.015 if float(s['quality']) < 60 else 0) + (.01 if float(s.get('morale') or 70) < 40 else 0)
    if rng.random() < leave:
        _big_leave(uid, row, s, week, facts)


def _big_after(uid, row, s, rng, week):
    """After the week: a renewal is due, or a big company asks for a deal (Grow or Scale, at most once a year)."""
    b = s.get('big')
    if b:
        if not b.get('renew_asked') and week >= int(b['renewal']):
            b['renew_asked'] = week
            fx = {'startup': row['id'], 'client': b['name']}
            opts = [{'id': 'a', 'label': 'Give them 20% off', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {**fx, 'big_renew': 'discount'}},
                    {'id': 'b', 'label': 'Hold the price', 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0, 'fx': {**fx, 'big_renew': 'hold'}}]
            _text(uid, L.BIG_RENEW.format(client=b['name'], month=fmt(float(b['week_rev']) * BIG['discount'] * E.WPM),
                                          was=fmt(float(b['week_rev']) * E.WPM), pct=round(E.big_share(s) * 100)), week, replies=opts)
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
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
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
        s['conf'] = max(0, float(s.get('conf') or 60) - 10)
        s['rounds_failed'] = int(s.get('rounds_failed') or 0) + 1
        why = "Investors want to see 3 more months of growth." if s['stage'] != 'build' else \
            "Investors want to see a product, or proof you know your customers."
        _text(uid, f"❌ The {E.ROUND_LABEL[r]} round closed with no term sheet. {why}", week, push=True)
    else:
        s['raising'] = rs


def start_raise(uid, size='standard'):
    row = _need(uid)
    s = row['state']
    if s.get('closing'):
        raise StartupError('CLOSING', "You agreed not to raise while the sale closes.")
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
    prev = [x for x in row.get('rounds') or [] if x.get('post')]
    down = bool(prev) and float(o['terms']['post']) < float(prev[-1]['post'])
    if down:
        s['morale'] = max(0, float(s.get('morale') or 70) - 15)
        s['brand'] = max(0, float(s.get('brand') or 50) - 5)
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
    if s.get('closing') or any(o['kind'] in ('acquisition', 'steady', 'retrade') for o in offers):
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
    has_investors = any(h.get('kind') == 'preferred' for h in row.get('holders') or [])
    bridge = has_investors and float(s.get('conf') or 0) >= 40 and float(s.get('debt') or 0) < 3 * burn * E.WPM * 2
    acq = E.acquihire_possible(s, team)
    return {
        'week': week, 'short': round(-float(s['cash']), 2),
        'bridge': round(3 * E.WPM * max(0.0, burn - gross) + -float(s['cash']), -2) if bridge else None,
        'acquihire': {'price': E.acquihire_price(team, rng), 'buyer': rng.choice(L.BUYERS)} if acq else None,
        'offer': next((o['id'] for o in row.get('offers') or [] if o['kind'] in ('acquisition', 'steady')), None),
    }


def crunch_action(uid, action, amount=None, people=None):
    """bridge / cut (people: ids) / money (amount) / acquihire / shutdown."""
    uid = str(uid)
    row = _need(uid)
    s = row['state']
    c = s.get('crunch')
    if not c:
        raise StartupError('NO_CRUNCH', "There's no crunch to deal with.")
    week = _clock_week(uid)
    if action == 'bridge':
        if not c.get('bridge'):
            raise StartupError('NO_BRIDGE', "Your investors won't bridge you.")
        s['debt'] = float(s.get('debt') or 0) + c['bridge']
        s['cash'] += c['bridge']
        s['conf'] = float(s.get('conf') or 60) - 10
        said = f"Your investors sent a {fmt(c['bridge'])} bridge. It turns into shares, at a discount, at your next round."
    elif action == 'cut':
        ids = set(people or [])
        team = row.get('team') or []
        gone = [p for p in team if p['id'] in ids]
        if not gone:
            raise StartupError('PICK_PEOPLE', 'Pick who leaves.')
        row['team'] = [p for p in team if p['id'] not in ids]
        _layoff_costs(uid, s, len(gone))
        said = f"{', '.join(p['name'] for p in gone)} {'is' if len(gone) == 1 else 'are'} leaving. It's quiet in the office."
    elif action == 'money':
        if _amount(amount) <= 0:
            raise StartupError('BAD_AMOUNT', 'Pick how much to put in.')
        amt = _take_from_founder(uid, amount, f"Into {row['name']}")
        s['cash'] += float(amt)
        s['put_in'] = float(s.get('put_in') or 0) + float(amt)
        said = f"You put in {fmt(amt)}."
    elif action == 'acquihire':
        if not c.get('acquihire'):
            raise StartupError('NO_ACQUIHIRE', 'Nobody wants to acqui-hire you right now.')
        return _exit(uid, row, 'acquihire', c['acquihire']['price'], c['acquihire']['buyer'], week)
    elif action == 'shutdown':
        return close(uid, 'shutdown')
    else:
        raise StartupError('BAD_ACTION', 'Bridge, cut, put money in, sell, or shut down.')
    if s['cash'] >= 0:
        s['crunch'] = None
    else:
        c['short'] = round(-s['cash'], 2)
        s['crunch'] = c
    _save(row, state=s, team=row.get('team') or [])
    return {'said': said, **view(uid)}


def _auto_crunch(uid, row, week):
    """The crunch wasn't decided: a bridge if investors will, else the newest 60% of the team goes, else it closes."""
    s = row['state']
    c = s['crunch']
    if c.get('bridge'):
        s['debt'] = float(s.get('debt') or 0) + c['bridge']
        s['cash'] += c['bridge']
        s['conf'] = float(s.get('conf') or 60) - 10
        s['crunch'] = None
        return {'key': 'crunch', 'label': f"your investors bridged you {fmt(c['bridge'])}", 'fact': True}
    team = row.get('team') or []
    if team and s['cash'] > -2000 * max(1, len(team)):
        keep = int(len(team) * .4)
        gone = team[keep:]
        row['team'] = team[:keep]
        _layoff_costs(uid, s, len(gone))
        s['crunch'] = None
        _save(row, team=row['team'])
        return {'key': 'crunch', 'label': f"{len(gone)} people were let go to make payroll", 'fact': True}
    close(uid, 'shutdown', row=row, week=week)
    return {'key': 'crunch', 'label': 'the company ran out of money', 'fact': True}


def _layoff_costs(uid, s, n):
    s['morale'] = max(0, float(s.get('morale') or 70) - 10)
    s['brand'] = max(0, float(s.get('brand') or 50) - 5)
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
    team.remove(p)
    s = row['state']
    _layoff_costs(uid, s, 1)
    _save(row, team=team, state=s)
    return {'said': f"{p['name']} is leaving. The team is shaken.", **view(uid)}


# --- money and mode --------------------------------------------------------------------------------

def money_in(uid, amount):
    uid = str(uid)
    row = _need(uid)
    if _amount(amount) <= 0:
        raise StartupError('BAD_AMOUNT', 'Pick how much to put in.')
    amt = _take_from_founder(uid, amount, f"Into {row['name']}")
    s = row['state']
    s['cash'] += float(amt)
    s['put_in'] = float(s.get('put_in') or 0) + float(amt)
    if s.get('crunch') and s['cash'] >= 0:
        s['crunch'] = None
    _save(row, state=s)
    return {'said': f"You put {fmt(amt)} in. It belongs to the company now.", **view(uid)}


def set_salary(uid, monthly):
    row = _need(uid)
    s = row['state']
    s['founder_salary'] = float(min(50_000, int(_amount(monthly or 0, 'a salary'))))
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
    if mode == 'full' and _has_job(uid):
        raise StartupError('HAS_JOB', 'Quit your job first (in Jobs). Going full-time means no salary.')
    s = row['state']
    if mode == 'side' and any(h.get('kind') == 'preferred' for h in row.get('holders') or []):
        s['conf'] = max(0, float(s.get('conf') or 60) - 15)
    plan = {**E.DEFAULT_PLAN, **(row.get('plan') or {})}
    if mode == 'side':
        plan.update(pace='normal', price='usual')
    _save(row, mode=mode, state=s, plan=plan)
    return {'said': "Full-time. No salary, all in." if mode == 'full' else 'Back to a side project.', **view(uid)}


def seen(uid):
    row = current(uid) or last_outcome(uid)
    if row and (row.get('state') or {}).get('celebrate'):
        s = row['state']
        s['celebrate'] = []
        _save(row, state=s)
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
    s['fit_weeks'] = 0
    E.queue_fx(s, 'speed', [-.5] * 4)
    _save(row, state=s, idea=_public_idea(idea))
    return {'said': f"Pivoted to: {idea['pitch']}. What you learned from customers comes with you.", **view(uid)}


# --- endings ----------------------------------------------------------------------------------------

def _record(uid, row, outcome):
    f = _founder(uid)
    hist = list(f.get('history') or []) + [{'name': row['name'], 'sector': row['sector'], 'outcome': outcome['kind'],
                                            'years': round(int(row['state'].get('age_weeks') or 0) / 52, 1),
                                            'price': outcome.get('price'), 'you_got': outcome.get('you_got'),
                                            'week': outcome.get('week'), 'life': row.get('life_number')}]
    upd = {'history': hist[-20:]}
    if outcome['kind'] == 'shutdown':
        upd['experience'] = min(MAX_EXPERIENCE, int(f.get('experience') or 0) + 1)
    if float(outcome.get('price') or 0) > float(f.get('best_exit') or 0) and outcome['kind'] != 'shutdown':
        upd['best_exit'] = float(outcome['price'])
    _update_founder(uid, **upd)


def _claim(row, status, week):
    """Move a running company to sold/closed. Only one request can: the others get NOT_RUNNING."""
    res = supabase.table('startups').update({'status': status, 'closed_week': week, 'updated_at': _now()}) \
        .eq('id', row['id']).eq('status', 'running').execute()
    if not res.data:
        raise StartupError('NOT_RUNNING', 'That company has already been sold or closed.', 409)
    row.update(status=status, closed_week=week)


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
    you_got = _pay_founder(uid, mine, f"Sale of {row['name']}")
    invested = sum(float(h.get('invested') or 0) for h in row.get('holders') or [])
    tax = _money(you_got * TAX_RATE)
    label = {'acquihire': 'acqui-hired', 'team': 'sold to your team'}.get(kind, 'sold')
    head = (f"{row['name']} sold to {buyer} for {fmt(paid_now)} now, plus up to {fmt(earnout['later'])} over 2 years. "
            f"You got {fmt(you_got)}, and up to {fmt(later)} more if targets are hit." if earnout else
            f"{row['name']} {label} for {fmt(price)}. You got {fmt(you_got)}.")
    outcome = {'kind': 'acquihire' if kind == 'acquihire' else 'sold', 'price': paid_now, 'buyer': buyer,
               'you_got': float(you_got), 'tax': float(tax), 'week': week, 'put_in': float(row['state'].get('put_in') or 0),
               'investors_put_in': invested, 'waterfall': pay, 'headline': head,
               'earnout': earnout and {**earnout, 'you_get_later': round(later, 2)}}
    s = row['state']
    s['closing'] = None
    s['celebrate'] = [{'key': 'exit', 'week': week, 'title': 'You sold your startup',
                       'body': f"{head} Set aside for tax ~{fmt(tax)}."}] if moment else []
    if kind != 'acquihire':
        _badge(uid, 'exit', row['name'], week)
    _save(row, status='sold', closed_week=week, outcome=outcome, state=s, offers=[])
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
        lines.append(f"You spent {int(s.get('talk_weeks') or 0)} weeks talking to customers. The founders who make it usually spend far more.")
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


def close(uid, reason='shutdown', row=None, week=None):
    """Shut the company down. What's left in its account goes to investors first, then to shareholders."""
    uid = str(uid)
    row = row or _need(uid)
    week = week or _clock_week(uid)
    s = row['state']
    _claim(row, 'closed', week)
    left = max(0.0, float(s.get('cash') or 0)) if reason == 'shutdown' else 0.0
    mine = E.waterfall(left, row.get('holders') or [], float(s.get('debt') or 0), _vested(row)).get('founder', 0) if left else 0
    you_got = _pay_founder(uid, mine, f"What was left of {row['name']}") if mine else Decimal('0')
    lessons = post_mortem(row) if reason == 'shutdown' else []
    outcome = {'kind': 'shutdown' if reason == 'shutdown' else reason, 'price': 0, 'you_got': float(you_got), 'week': week,
               'put_in': float(s.get('put_in') or 0), 'lessons': lessons,
               'headline': f"{row['name']} closed after {round(int(s.get('age_weeks') or 0) / 52, 1)} years."}
    s['crunch'] = None
    _save(row, status='closed', closed_week=week, outcome=outcome, state=s, offers=[])
    if reason == 'shutdown':
        before = int(_founder(uid).get('experience') or 0)
        _record(uid, row, outcome)
        investors = any(h.get('kind') == 'preferred' for h in row.get('holders') or [])
        msg = f"🕯️ {outcome['headline']}" + (" Your investors got a note: \"Here's what we learned.\"" if investors else " What you learned:") + "\n"
        msg += '\n'.join(f'• {x}' for x in lessons)
        if before < MAX_EXPERIENCE:
            msg += "\nFounder experience +1: on your next startup, rounds come easier and you'll have one more idea to pick from."
        _text(uid, msg, week, push=True)
    _net_worth(uid)
    if reason != 'shutdown':
        return outcome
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


def last_outcome(uid):
    """The last company of this life that was sold or shut down (a new life's closing isn't an ending to show)."""
    rows = supabase.table('startups').select('*').eq('founder_id', str(uid)).neq('status', 'running') \
        .eq('life_number', _life_number(uid)).order('created_at', desc=True).limit(1).execute().data
    row = rows[0] if rows else None
    return row if row and (row.get('outcome') or {}).get('kind') != 'new_life' else None


def paper_value_of(uid):
    """For net worth: the founder's shares at 50% of the last round's price (or their share of the company's cash)."""
    try:
        row = current(uid)
    except Exception:
        return 0.0
    return E.paper_value(row['state'], row.get('holders') or []) if row else 0.0


def _net_worth(uid):
    try:
        import uuid as _u
        from app.services.profile_service import ProfileService
        ProfileService.recalculate_net_worth(_u.UUID(str(uid)))
    except Exception as e:
        logger.warning(f'Net worth after a startup change for {uid} failed: {e}')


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
    if week % 4 == 0 and any(h.get('kind') == 'preferred' for h in row.get('holders') or []):
        g = E.growth_13(s)
        lead = next((h['name'] for h in reversed(row['holders']) if h.get('kind') == 'preferred' and h['key'].startswith('inv:')), 'Your investors')
        how = 'growing' if g > .05 else 'flat' if g > -.05 else 'shrinking'
        opts = [{'id': 'a', 'label': "Send the honest numbers", 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0,
                 'fx': {'startup': row['id'], 'update': 'honest', 'growth': round(g, 3)}},
                {'id': 'b', 'label': "Put a positive spin on it", 'response': None, 'rel': 0, 'sanity': 0, 'cash': 0,
                 'fx': {'startup': row['id'], 'update': 'spin', 'growth': round(g, 3)}}]
        if _text(uid, f"📊 {lead}: Can you send the monthly update? (Honestly: you're {how}.)", week, replies=opts):
            sent += 1
    s['texts_used'] = used[-40:]
    _save(row, state=s)
    return sent


def apply_reply(uid, msg, option):
    """A reply to a startup text (cast.reply calls this after the reply's own sanity)."""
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
            s['conf'] = max(0, min(100, float(s.get('conf') or 60) + (5 if g > .05 else -3 if g < -.05 else 1) + 2 * int(s.get('spin_debt') or 0)))
            s['spin_debt'] = 0
            say = 'Thanks for the straight numbers. We appreciate it.'
        else:
            caught = int(s.get('spin_debt') or 0) and g < 0
            if caught:
                s['conf'] = max(0, float(s.get('conf') or 60) - 8 * int(s['spin_debt']))
                s['spin_debt'] = 0
                say = "We compared your last updates with the numbers. We'd rather hear the truth."
            else:
                s['conf'] = min(100, float(s.get('conf') or 60) + 4)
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
            s[k] = max(0.0, min(100.0, float(s.get(k) or 0) + float(fx[k])))
    if fx.get('customers'):
        s['customers'] = max(0.0, float(s['customers']) * (1 + float(fx['customers'])))
    if fx.get('burn'):
        _, parts = E.burn_parts(s, row.get('team') or [], _power(row))
        s['cash'] = float(s['cash']) + float(fx['burn']) * max(200.0, sum(parts.values()))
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
        if row:
            st = row['state']
            st['ignored'] = (list(st.get('ignored') or []) + [int(m.get('week') or before_week)])[-20:]
            if m.get('read_at'):
                st['morale'] = max(0, float(st.get('morale') or 70) + NO_REPLY_MORALE)
            _save(row, state=st)
        cast.release_next(uid, 'startup', week=int(before_week) - 1)
