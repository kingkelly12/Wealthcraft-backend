"""
Your life story: what life events change beyond cash and sanity.

A choice can change your home, job, car, credit and relationships, and some
consequences come back weeks later. Everything lives in one row per player
(player_story.data), reset when a new life starts:

    identity   {'gender': 'guy'|'girl', 'into': 'guys'|'girls'}  (asked once; romance needs it)
    standing   {'landlord', 'boss', 'friends', 'car', 'neighbours', 'kids': 0..100}
    flags      {name: last week it lasts, or None for until removed}  e.g. warn_landlord, crb_listed
    partner    {name, gender, avatar, stage, score, since, cohabiting, rent_share} or None
    exes       [{name, gender, was, divorced, until}]
    kids       [{name, gender, born, lives_with: 'you'|'ex', other_parent}]
    pregnancy  {due, who: 'you'|'partner', other_parent} or None
    followups  [{title, week, because}]  events dealt to you on or after that week. because: the choice that
                                led to it, {choice, title, week}, when it was one
    why        {flag: {choice, title, week, until}}  the choice that set each flag
    snap, moments, left_job   what just happened, for well-timed events (app/game/moments.py)
    theirs     {for, due, dealt}  the events that only come with your partner (app/game/moments.py)
    payments   {'alimony': n, 'child_support': n}  a month; negative = you receive it
    last_major_week

Events say who they fit (life_events.conditions, a list of tokens, see fits())
and choices say what they do (life_event_choices.effects, compiled from the
text files by scripts/events/build_new_events.py, see resolve()/apply_choice()).

Mum, Jordan, your roommate and your ex keep their scores in player_relationships
(app/game/cast.py); the rest are here.
"""
import logging
import random
import re
import uuid as _uuid
from datetime import datetime, timezone
from decimal import Decimal

from app import supabase
from app.game import partners
from app.services.balance_service import BalanceService

logger = logging.getLogger(__name__)

STAGES = ['single', 'dating', 'committed', 'engaged', 'married']
STAGE_LABEL = {'single': 'Single', 'dating': 'Dating', 'committed': 'In a relationship', 'engaged': 'Engaged', 'married': 'Married'}
STANDING_START = {'landlord': 50, 'boss': 50, 'friends': 50, 'car': 80, 'neighbours': 50, 'kids': 70}
CAST_METERS = {'mom', 'bestie', 'roommate', 'ex'}
PREGNANCY_WEEKS = 38
BIRTH_EVENT = 'The Baby Is Here'
AWAY_EVENT = 'The Long-Distance Months'   # comes a few weeks after your partner takes a job in another city
WEEKS_PER_YEAR = 52

from app.game.story_text import MAJOR, kind as _kind, walk as _walk, is_major  # noqa: E402,F401

# What each change touches, for the area icons on a choice before you pick it.
AREA_OF = {
    'landlord': 'home', 'neighbours': 'home', 'roommate': 'home', 'evict': 'home', 'move_home': 'home',
    'boss': 'work', 'fired': 'work', 'laid_off': 'work', 'raise': 'work', 'hired': 'work', 'quit': 'work',
    'car': 'car', 'car_writeoff': 'car', 'car_sold': 'car', 'roommate_notice': 'home', 'roommate_out': 'home',
    'credit': 'credit', 'debt': 'credit', 'borrow': 'credit', 'crb': 'credit',
    'partner': 'love', 'ex': 'love', 'meet': 'love', 'stage': 'love', 'move_in': 'love', 'move_out': 'love',
    'breakup': 'love', 'separate': 'love', 'reconcile': 'love', 'divorce': 'love', 'marry': 'love',
    'alimony': 'love', 'engage': 'love',
    'mom': 'family', 'kids': 'family', 'pregnant': 'family', 'end_pregnancy': 'family', 'birth': 'family',
    'adopt': 'family', 'custody': 'family', 'child_support': 'family', 'mom_dream': 'family', 'mom_fund': 'family',
    'bestie': 'friends', 'friends': 'friends',
    'biz': 'business', 'staybnb_boost': 'home', 'promote': 'work', 'gig_pay': 'work', 'gig_end': 'work',
    'pay_debt': 'credit',
}
METER_LABEL = {'landlord': 'Landlord', 'boss': 'Boss', 'friends': 'Friends', 'car': 'Car condition',
               'neighbours': 'Neighbours', 'kids': 'Your kids', 'mom': 'Mum', 'bestie': 'Jordan', 'credit': 'Credit score'}
WARNINGS = {'warn_landlord': '⚠️ Warning from your landlord', 'warn_boss': '⚠️ Warning at work',
            'crb_listed': '🚫 Listed with the credit bureau', 'uninsured': '🚗 Car not insured',
            'heartbreak': '💔 Heartbroken', 'separated': '🏚️ Separated'}

KID_NAMES = {
    'girl': ['Amara', 'Neema', 'Britney', 'Zara', 'Lily', 'Celine', 'Merlin', 'Ella', 'Adele', 'Mariah', 'Jasmine', 'Ruby', 'Rose'],
    'guy': ['Jayden', 'Kendrick', 'Leo', 'Nasir', 'Lewis', 'Bob', 'Jamie', 'Pharrell', 'Morgan', 'Chris', 'Max', 'Cole', 'Ari'],
}
PRONOUNS = {
    'guy': {'he': 'he', 'him': 'him', 'his': 'his', 'himself': 'himself'},
    'girl': {'he': 'she', 'him': 'her', 'his': 'her', 'himself': 'herself'},
}


# --- the row ----------------------------------------------------------------------

def blank() -> dict:
    return {'identity': {}, 'standing': {}, 'flags': {}, 'partner': None, 'exes': [], 'kids': [],
            'pregnancy': None, 'followups': [], 'payments': {}, 'last_major_week': None}


def load(uid):
    """(data, version); version None = no row yet."""
    rows = supabase.table('player_story').select('version, data').eq('user_id', str(uid)).limit(1).execute().data
    if rows:
        return {**blank(), **(rows[0].get('data') or {})}, int(rows[0]['version'])
    return blank(), None


def _save(uid, data, version) -> bool:
    now = datetime.now(timezone.utc).isoformat()
    if version is None:
        try:
            supabase.table('player_story').insert({'user_id': str(uid), 'version': 1, 'data': data, 'updated_at': now}).execute()
            return True
        except Exception as e:
            if '23505' in str(e) or 'duplicate' in str(e).lower():
                return False
            raise
    res = supabase.table('player_story').update({'data': data, 'version': version + 1, 'updated_at': now}) \
        .eq('user_id', str(uid)).eq('version', version).execute()
    return bool(res.data)


def mutate(uid, fn, attempts=6):
    """Re-read, apply fn(data) (return False to skip) and save, retrying if another request saved first."""
    for _ in range(attempts):
        data, version = load(uid)
        if fn(data) is False:
            return data
        if _save(uid, data, version):
            return data
    raise RuntimeError(f'Could not save the life story for {uid}')


def reset(uid):
    """
    A new life starts with a new story: no partner, children, warnings or follow-ups. Who you are and who
    you're into carries over (it's the player, not the character), and so does the mark that a life is
    being started (life._claim_start).
    """
    def fn(d):
        kept = {k: d[k] for k in ('identity', 'starting') if d.get(k)}
        d.clear()
        d.update(blank(), **kept)
    mutate(uid, fn)


def set_gender(uid, gender):
    """Half of the identity question (Jordan asks it in two texts). Romance waits for who you're into."""
    if gender not in ('guy', 'girl'):
        raise ValueError('gender must be guy or girl')
    into = (load(uid)[0].get('identity') or {}).get('into')
    if into:
        return set_identity(uid, gender, into)
    return mutate(uid, lambda d: d.update(identity={'gender': gender}))


def set_identity(uid, gender, into):
    if gender not in ('guy', 'girl') or into not in ('guys', 'girls'):
        raise ValueError('gender must be guy or girl, into must be guys or girls')

    left = []

    def fn(d):
        left.clear()
        d['identity'] = {'gender': gender, 'into': into}
        p = d.get('partner')
        if p and p.get('gender') != _partner_gender(d):   # changed who you're into: that relationship ends quietly
            d['exes'].append({'key': p.get('key'), 'name': p['name'], 'gender': p['gender'], 'avatar': p.get('avatar'), 'was': p.get('stage'),
                              'ended_at': datetime.now(timezone.utc).isoformat()})
            d['partner'] = None
            d['flags'].pop('separated', None)
            _not_away(d)
            left.append(p)
    after = mutate(uid, fn)
    if left:
        try:
            _partner_gone(uid, left[0])
        except Exception as e:   # your answer is saved: never fail it over texts
            logger.warning(f'Tidying up after a partner failed for {uid}: {e}')
    return after


def _partner_gone(uid, was):
    """Outside the story, after a relationship ends: their half of the rent, and their texts (now your ex's)."""
    from app.game import cast, roommates
    uid = str(uid)
    if was.get('cohabiting'):
        roommates.partner_moves_out(uid)
    theirs = cast.partner_became_ex(uid, int(was.get('score', 50)))

    def remember(d):   # which texts are theirs, in case you two get back together
        if not d['exes'] or d['exes'][-1].get('name') != was.get('name'):
            return False
        d['exes'][-1]['texts'] = theirs
    mutate(uid, remember)


# --- reading the story ------------------------------------------------------------------

def _partner_gender(d):
    return {'guys': 'guy', 'girls': 'girl'}.get((d.get('identity') or {}).get('into'))


def stage(d):
    return (d.get('partner') or {}).get('stage') or 'single'


def flag_on(d, name, week) -> bool:
    if name not in (d.get('flags') or {}):
        return False
    until = d['flags'][name]
    return until is None or int(until) >= int(week)


def kid_age(kid, week) -> int:
    return max(0, (int(week) - int(kid['born'])) // WEEKS_PER_YEAR)


def meter(d, ctx, name):
    if name == 'partner':
        return int((d.get('partner') or {}).get('score', 0))
    if name in CAST_METERS:
        return int((ctx.get('rel') or {}).get(name, 50))
    if name == 'credit':
        return int(ctx.get('credit_score') or 650)
    if name in STANDING_START:
        return int((d.get('standing') or {}).get(name, STANDING_START[name]))
    if name == 'kids_count':
        return len(d.get('kids') or [])
    return None


# "home_owned:13-16" and the like: the player context key each one reads (None: you don't have one).
HELD = {'home_owned': 'home_months', 'biz_owned': 'biz_months', 'hosted': 'hosted_months', 'mortgage_paid': 'mortgage_paid',
        'jobless': 'jobless_weeks', 'debts': 'debts'}

_CMP = re.compile(r'^(\w+)\s*(<=|>=|<|>|=)\s*(-?\d+)$')
_ROMANCE = ('stage:', 'partner', 'cohabiting', 'opposite_sex', 'same_sex', 'single')
LEGACY = ('job', 'rental', 'vehicle', 'student_loan', 'payday', 'owner')
SPECIAL = {'followup', 'urgent'}


_BALANCE = re.compile(r'^balance(<=|>=|<|>)(\d+)$')


def _test(t, ctx, d, week) -> bool:
    if t in SPECIAL:
        return True
    if t in LEGACY:
        return bool(ctx.get(t))
    if t == 'no_job':
        return not ctx.get('job')
    if t == 'no_rental':
        return not ctx.get('rental') and not ctx.get('owner')
    if t == 'has_roommate':
        return bool(ctx.get('real_roommate'))
    if t.startswith('player:'):
        return (d.get('identity') or {}).get('gender') == t[7:]
    if t.startswith(_ROMANCE) and not (d.get('identity') or {}).get('into'):
        return False   # romance starts once the player has said who they're into
    if t == 'single':
        return stage(d) == 'single'
    if t.startswith('stage:'):
        want = t[6:]
        plus = want.endswith('+')
        want = want.rstrip('+')
        if want not in STAGES:
            return False
        return STAGES.index(stage(d)) >= STAGES.index(want) if plus else stage(d) == want
    if t == 'partner':
        return d.get('partner') is not None
    if t == 'partner_known':     # on the list (app/game/partners.py), so {partner_job} and the like have something to say
        return partners.find(d.get('partner')) is not None
    if t == 'partner_working':   # ...and not between jobs
        return partners.working(d.get('partner'), week)
    if t.startswith('partner_is:'):   # one particular person (their key in partners.json)
        return (partners.find(d.get('partner')) or {}).get('key') == t[11:]
    if t == 'partner_from:africa':
        return ((partners.find(d.get('partner')) or {}).get('background') or '').startswith('African')
    if t == 'cohabiting':
        return bool((d.get('partner') or {}).get('cohabiting'))
    if t in ('opposite_sex', 'same_sex'):
        p = d.get('partner')
        if not p:
            return False
        differ = p.get('gender') != (d.get('identity') or {}).get('gender')
        return differ if t == 'opposite_sex' else not differ
    if t.startswith('flag:'):
        return flag_on(d, t[5:], week)
    if t == 'kids':
        return bool(d.get('kids'))
    if t == 'kids_home':
        return any(k.get('lives_with', 'you') == 'you' for k in d.get('kids') or [])
    if t.startswith('kid_age:'):
        lo, _, hi = t[8:].partition('-')
        return any(int(lo) <= kid_age(k, week) <= int(hi or lo) for k in d.get('kids') or [])
    if t == 'pregnant':
        return d.get('pregnancy') is not None
    if t == 'ex':
        return bool(d.get('exes'))
    if t == 'divorced':
        return any(e.get('divorced') for e in d.get('exes') or [])
    if t == 'pays_support':
        return any(float(v or 0) > 0 for v in (d.get('payments') or {}).values())
    if t.startswith('dream:'):   # the player picked this dream (app/game/dreams.py)
        return t[6:] in (d.get('dreams') or [])
    if t == 'mom_goal':      # Retire Mum has started (app/game/mom.py)
        return bool(d.get('mom'))
    if t.startswith('mom_stage:'):
        from app.game import mom
        want = t[10:]
        plus = want.endswith('+')
        want = want.rstrip('+')
        have = (d.get('mom') or {}).get('stage')
        if not have or want not in mom.STAGES:
            return False
        return mom.STAGES.index(have) >= mom.STAGES.index(want) if plus else have == want
    if t.startswith('just:'):    # it happened in the last few weeks (app/game/moments.py)
        from app.game import moments
        return moments.just(d, t[5:], week)
    if t == 'startup':
        return bool(ctx.get('startup'))
    if t.startswith('startup:'):
        return (ctx.get('startup') or {}).get('stage') == t[8:]
    if t in ('staybnb', 'mortgage', 'gig', 'debt', 'loan_app_debt', 'invests', 'crypto'):
        return bool(ctx.get(t))
    m = _BALANCE.match(t)
    if m:   # cash in hand
        have, n = float(ctx.get('balance') or 0), float(m.group(2))
        return {'<': have < n, '>': have > n, '<=': have <= n, '>=': have >= n}[m.group(1)]
    if t == 'employed':      # a main job, not only a gig
        return bool(ctx.get('work'))
    if t.startswith('field:'):
        return (ctx.get('work') or {}).get('field') == t[6:]
    if t.startswith('level:'):
        from app.game.careers import LEVELS
        want = t[6:]
        plus = want.endswith('+')
        want = want.rstrip('+')
        have = (ctx.get('work') or {}).get('level')
        if have not in LEVELS or want not in LEVELS:
            return False
        return LEVELS.index(have) >= LEVELS.index(want) if plus else have == want
    if t.startswith('tenure:'):
        work = ctx.get('work')
        if not work:
            return False
        lo, _, hi = t[7:].partition('-')
        return int(lo) <= int(work.get('months') or 0) <= int(hi or 10 ** 6)
    held = t.partition(':')[0]
    if held in HELD:         # how long you've had it: home_owned, biz_owned, hosted (months), mortgage_paid (%)
        have = ctx.get(HELD[held])
        if have is None:
            return False
        lo, _, hi = t[len(held) + 1:].partition('-')
        return int(lo) <= int(have) <= int(hi or 10 ** 6)
    if t == 'business':      # runs a business (app/game/business.py)
        return bool(ctx.get('business'))
    if t.startswith('business:'):
        return (ctx.get('business') or {}).get('kind') == t[9:]
    if t.startswith('age:'):
        lo, _, hi = t[4:].partition('-')
        age = ctx.get('age')
        return age is not None and int(lo) <= int(age) <= int(hi or 99)
    m = _CMP.match(t)
    if m:
        value = meter(d, ctx, m.group(1))
        if value is None or (m.group(1) == 'partner' and not d.get('partner')):
            return False
        n = int(m.group(3))
        return {'<': value < n, '>': value > n, '<=': value <= n, '>=': value >= n, '=': value == n}[m.group(2)]
    logger.warning(f'Unknown event condition: {t}')
    return False


def ok(token, ctx, d, week) -> bool:
    return not _test(token[1:], ctx, d, week) if token.startswith('!') else _test(token, ctx, d, week)


def fits(conditions, ctx, d, week) -> bool:
    return all(ok(t, ctx, d, week) for t in conditions or [])


def due_followups(d, week):
    return [f for f in d.get('followups') or [] if int(f['week']) <= int(week)]


# --- text -----------------------------------------------------------------------------

_TOKEN = re.compile(r'\{(\w+)\}')


def the_kid(d, conditions=None, week=None):
    """
    The child an event is about: the eldest who fits its kid_age (and kids_home) conditions, so
    "The National Exams" names your 17-year-old, not the toddler. Without those: the youngest.
    """
    kids = d.get('kids') or []
    if not kids:
        return None
    conds = conditions or []
    ranges = [c[8:] for c in conds if c.startswith('kid_age:')]
    fits = kids
    if ranges and week is not None:
        lo, _, hi = ranges[0].partition('-')
        fits = [k for k in kids if int(lo) <= kid_age(k, week) <= int(hi or lo)]
    if 'kids_home' in conds:
        fits = [k for k in fits if k.get('lives_with', 'you') == 'you']
    if not fits:
        return kids[-1]
    return min(fits, key=lambda k: int(k['born'])) if ranges else fits[-1]


def fill(text, d, conditions=None, week=None):
    """{partner} and {he}/{him}/{his}/{himself} (capitalised: {He}...), {ex}, {kid} and {kid_he}...,
    {partner_job}, {partner_brother}... (partners.words)"""
    if not text or '{' not in text:
        return text
    p = d.get('partner')
    ex = (d.get('exes') or [None])[-1]
    kid = the_kid(d, conditions, week)
    person = p or ex or {'name': 'them', 'gender': _partner_gender(d) or 'guy'}

    def sub(m):
        key = m.group(1)
        low = key[0].lower() + key[1:]
        cap = key[0].isupper()
        if low == 'partner':
            out = person['name']
        elif low.startswith('partner_') and low in partners.words(person):
            out = partners.words(person)[low]
        elif low == 'ex':
            out = (ex or person)['name']
        elif low == 'kid':
            out = (kid or {}).get('name', 'the baby')
        elif low == 'business':
            out = d.get('business_name') or 'your business'
        elif low == 'startup':
            out = d.get('startup_name') or 'your startup'
        elif low == 'job':
            out = d.get('job_title') or 'your job'
        elif low == 'company':
            out = d.get('company') or 'work'
        elif low.startswith('kid_') and low[4:] in PRONOUNS['guy']:
            out = PRONOUNS[(kid or {}).get('gender', 'guy')][low[4:]]
        elif low.startswith('ex_') and low[3:] in PRONOUNS['guy']:
            out = PRONOUNS[(ex or person).get('gender', 'guy')][low[3:]]
        elif low in PRONOUNS['guy']:
            out = PRONOUNS[person.get('gender', 'guy')][low]
        else:
            return m.group(0)
        return out[0].upper() + out[1:] if cap else out
    return _TOKEN.sub(sub, text)


# --- effects ----------------------------------------------------------------------------

def preview(steps):
    """What a choice can touch, before you pick it: {'areas': [...], 'risky': bool}."""
    areas, risky = [], False
    for s in _walk(steps):
        if 'chance' in s or (_kind(s) in MAJOR):
            risky = True
        area = AREA_OF.get(_kind(s))
        if s.get('flag', '').startswith('warn_'):
            area, risky = AREA_OF.get(s['flag'][5:], area), True
        if area and area not in areas:
            areas.append(area)
    return {'areas': areas, 'risky': risky}


# Steps that move money, or what you're paid or pay each month.
MONEY_STEPS = ('cash', 'income', 'borrow', 'pay_debt', 'alimony', 'child_support')


def moves_money(steps) -> bool:
    """Can this choice move money beyond the cost and pay already on the card? The card then shows 💵 (no amount)."""
    return any(_kind(s) in MONEY_STEPS for s in _walk(steps))


def resolve(steps, ctx, d, week, rng):
    """Roll chances and pick branches: the flat list of things that actually happen."""
    out = []
    for s in steps or []:
        if 'chance' in s:
            p = float(s['chance'])
            if s.get('odds'):   # each point of standing above (below) 50 adds (takes) one percentage point
                p += (meter(d, ctx, s['odds']) or 50) / 100 - 0.5
            p = min(0.95, max(0.05, p))
            out += resolve(s.get('do') if rng.random() < p else s.get('else'), ctx, d, week, rng)
        elif 'if' in s:
            out += resolve(s.get('do') if all(ok(c, ctx, d, week) for c in s['if']) else s.get('else'), ctx, d, week, rng)
        else:
            out.append(s)
    return out


def _avatar(gender, rng, skin):
    hair = rng.choice([0, 2, 4, 5, 6] if gender == 'guy' else [1, 2, 3, 5, 0])
    return {'skin': skin, 'hair': hair, 'hairColor': rng.randrange(6), 'eyes': rng.randrange(4),
            'accessory': rng.choice([0, 0, 1, 2, 4] if gender == 'guy' else [0, 0, 1, 3, 3]), 'bg': rng.randrange(6)}


def _new_person(d, rng, avoid=(), field=None):
    person = partners.pick(_partner_gender(d) or 'girl', rng, exes=d.get('exes') or [], avoid=avoid, field=field)
    return {'key': person['key'], 'name': person['name'], 'gender': person['gender'],
            'avatar': _avatar(person['gender'], rng, partners.skin(person))}


def _take_back(d):
    """Your latest ex, back in your life (off the list of exes), or None if there's nobody to go back to."""
    exes = d.get('exes') or []
    if not exes or exes[-1].get('gender') != (_partner_gender(d) or exes[-1].get('gender')):   # or you're into someone else now
        return None
    d['furthest'] = _furthest(d)   # they leave the list, but what you two reached still happened
    ex = exes.pop()
    d['flags'].pop('heartbreak', None)
    if ex.get('divorced'):
        d['payments'].pop('alimony', None)
    # 'again': which texts are theirs, until _tell_the_cast has moved them back.
    return {**{k: ex.get(k) for k in ('key', 'name', 'gender', 'avatar')}, 'again': {k: ex.get(k) for k in ('texts', 'ended_at')}}


def _furthest(d) -> int:
    """The furthest a relationship has gone in this life, as an index of STAGES."""
    p, exes = d.get('partner') or {}, d.get('exes') or []
    reached = [STAGES.index(x) for x in [p.get('stage'), *(e.get('was') for e in exes)] if x in STAGES]
    return max([0, int(d.get('furthest') or 0), *reached, *(STAGES.index('married') for e in exes if e.get('divorced'))])


def _family_reunited(d, chips):
    """Living with (or married to) an ex again: the children you had together are home, with no support between you."""
    p = d['partner']
    if not p.get('again'):
        return
    home = [k for k in d['kids'] if k.get('other_parent') == p['name'] and k.get('lives_with') == 'ex']
    for k in home:
        k['lives_with'] = 'you'
    if home:
        names = ' and '.join(k['name'] for k in home) if len(home) < 3 else 'The kids'
        chips.append({'area': 'family', 'text': f"🏠 {names} {'lives' if len(home) == 1 else 'live'} with you both now", 'tone': 'good'})
    if not any(k.get('other_parent') not in (None, p['name']) for k in d['kids']):   # else it may be for another ex's child
        d['payments'].pop('child_support', None)


def _not_away(d):
    """Long distance is over: they're home, or it's over between you. What was coming about it doesn't come."""
    was = d['flags'].pop('long_distance', None)
    d['flags'].pop('visiting', None)
    d['followups'] = [f for f in d.get('followups') or [] if f['title'] != AWAY_EVENT]
    return was


def _end_partner(d, week, divorced=False):
    p = d.get('partner')
    if not p:
        return None
    d['exes'].append({'key': p.get('key'), 'name': p['name'], 'gender': p['gender'], 'avatar': p.get('avatar'), 'was': p.get('stage'),
                      'divorced': divorced, 'until': week, 'ended_at': datetime.now(timezone.utc).isoformat()})
    d['partner'] = None
    d['flags']['heartbreak'] = week + 8
    d['flags'].pop('separated', None)   # about this partner, not the next one
    _not_away(d)
    return p


def _clamp(v):
    return max(0, min(100, int(v)))


def _story_step(d, s, week, rng, chips, avoid=(), field=None):
    """One step's change to the story itself (safe to re-apply on a retry: it only touches d). avoid: who your friends
    are with; field: your line of work."""
    kind = _kind(s)
    p = d.get('partner')
    if 'm' in s and s['m'] not in CAST_METERS and s['m'] != 'credit':
        delta = int(s['d'])
        if s['m'] == 'partner':
            if p:
                p['score'] = _clamp(p.get('score', 50) + delta)
                chips.append({'area': 'love', 'text': f"{p['name']} {delta:+d}", 'tone': 'good' if delta > 0 else 'bad'})
        else:
            d['standing'][s['m']] = _clamp(d['standing'].get(s['m'], STANDING_START.get(s['m'], 50)) + delta)
            chips.append({'area': AREA_OF.get(s['m'], 'life'), 'text': f"{METER_LABEL.get(s['m'], s['m'].title())} {delta:+d}",
                          'tone': 'good' if delta > 0 else 'bad'})
    elif kind in ('fired', 'laid_off', 'quit'):   # _external ends the job; this remembers how (moments.py)
        d['left_job'] = {'how': kind, 'week': week}
    elif kind == 'flag':
        d['flags'][s['flag']] = (week + int(s['w'])) if s.get('w') else None
        if s['flag'] == 'long_distance' and p:
            p.pop('no_job_until', None)   # they left for a job
        if s['flag'] in WARNINGS:
            chips.append({'area': AREA_OF.get(s['flag'][5:], 'life'), 'text': WARNINGS[s['flag']], 'tone': 'bad'})
    elif kind == 'unflag':
        d['flags'].pop(s['unflag'], None)
    elif kind == 'then':
        d['followups'].append({'title': s['then'], 'week': week + max(1, int(s.get('w') or 1))})
    elif kind == 'meet':
        if not p:
            back = _take_back(d) if s.get('again') else None
            person = back or _new_person(d, rng, avoid, field if s.get('colleague') else None)
            d['partner'] = {**person, 'stage': 'dating', 'score': 55, 'since': week, 'cohabiting': False}
            chips.append({'area': 'love', 'text': f"💘 You're seeing {person['name']}{' again' if back else ''}", 'tone': 'good'})
    elif kind == 'partner_job_loss':   # shown on their page until they find the next one
        if p:
            p['no_job_until'] = week + int(s.get('w') or 8)
            chips.append({'area': 'love', 'text': f"💼 {p['name']} is between jobs", 'tone': 'bad'})
            if int(_not_away(d) or 0) >= int(week):   # the job was what kept them in another city
                chips.append({'area': 'love', 'text': f"📍 {p['name']} is back from the other city", 'tone': 'good'})
    elif kind in ('stage', 'engage', 'marry'):
        to = {'engage': 'engaged', 'marry': 'married'}.get(kind) or s.get('to')
        if p and to in STAGES and to != 'single':
            p['stage'] = to
            text = {'dating': f"💘 Dating {p['name']}", 'committed': "❤️ It's official",
                    'engaged': '💍 Engaged', 'married': f"💒 Married to {p['name']}"}[to]
            chips.append({'area': 'love', 'text': text, 'tone': 'good'})
            if to == 'married':
                _family_reunited(d, chips)
    elif kind == 'move_in':
        if p:
            p['cohabiting'] = True
            p['rent_share'] = float(s.get('n') or 300)
            chips.append({'area': 'love', 'text': f"🏠 Living with {p['name']}", 'tone': 'good'})
            _family_reunited(d, chips)
    elif kind == 'move_out':
        if p and p.get('cohabiting'):
            p['cohabiting'] = False
            chips.append({'area': 'love', 'text': f"📦 {p['name']} moved out", 'tone': 'bad'})
    elif kind in ('breakup', 'divorce'):
        gone = _end_partner(d, week, divorced=kind == 'divorce')
        if gone:
            text = f"📄 Divorced from {gone['name']}" if kind == 'divorce' else f"💔 Broke up with {gone['name']}"
            chips.append({'area': 'love', 'text': text, 'tone': 'bad'})
    elif kind == 'separate':
        if p:
            d['flags']['separated'] = None
            p['cohabiting'] = False
            chips.append({'area': 'love', 'text': WARNINGS['separated'], 'tone': 'bad'})
    elif kind == 'reconcile':
        if p and 'separated' in d['flags']:
            d['flags'].pop('separated', None)
            p['cohabiting'] = True
            chips.append({'area': 'love', 'text': '🤝 Back together', 'tone': 'good'})
    elif kind in ('alimony', 'child_support'):
        d['payments'][kind] = float(s.get('n') or 0)
        n = d['payments'][kind]
        label = 'Alimony' if kind == 'alimony' else 'Child support'
        if n:
            chips.append({'area': 'family', 'text': f"{label}: {'you pay' if n > 0 else 'you get'} ${abs(n):,.0f} a month",
                          'tone': 'bad' if n > 0 else 'good'})
    elif kind == 'custody':
        for k in d['kids']:
            k['lives_with'] = 'ex' if s.get('to') == 'ex' else 'you'
        chips.append({'area': 'family', 'text': '👧 The kids live with you' if s.get('to') != 'ex' else '👧 The kids live with their other parent',
                      'tone': 'neutral'})
    elif kind == 'pregnant':
        me = (d.get('identity') or {}).get('gender')
        if p and p.get('gender') != me and not d.get('pregnancy'):
            d['pregnancy'] = {'due': week + PREGNANCY_WEEKS, 'who': 'you' if me == 'girl' else 'partner', 'other_parent': p['name']}
            d['followups'].append({'title': BIRTH_EVENT, 'week': week + PREGNANCY_WEEKS})
            chips.append({'area': 'family', 'text': '🍼 A baby is on the way', 'tone': 'neutral'})
    elif kind == 'end_pregnancy':
        if d.get('pregnancy'):
            d['pregnancy'] = None
            d['followups'] = [f for f in d['followups'] if f['title'] != BIRTH_EVENT]
            chips.append({'area': 'family', 'text': 'The pregnancy has ended', 'tone': 'neutral'})
    elif kind in ('birth', 'adopt'):
        gender = rng.choice(['girl', 'guy'])
        other = (d.get('pregnancy') or {}).get('other_parent') or (p or {}).get('name')
        born = week if kind == 'birth' else week - rng.randrange(0, 3) * WEEKS_PER_YEAR
        kid = {'name': rng.choice(KID_NAMES[gender]), 'gender': gender, 'born': born, 'lives_with': 'you', 'other_parent': other}
        d['kids'].append(kid)
        if kind == 'birth':
            d['pregnancy'] = None
        chips.append({'area': 'family', 'text': f"👶 {kid['name']} {'is born' if kind == 'birth' else 'is home'}", 'tone': 'good'})
    elif kind == 'mom_dream':
        from app.game import mom
        if mom.start(d, week):
            chips.append({'area': 'family', 'text': "👩‍🦱 New goal: Mum's Freedom", 'tone': 'good'})
    elif kind == 'mom_fund':
        m = d.get('mom')
        if m:
            n = Decimal(str(s.get('n') or 0))
            before = Decimal(str(m.get('fund') or 0))
            after = max(Decimal('0'), before + n)
            m['fund'] = float(after.quantize(Decimal('0.01')))
            moved = after - before
            if moved:
                chips.append({'area': 'family', 'text': f"Mum's fund {'+' if moved > 0 else '-'}${abs(float(moved)):,.0f}",
                              'tone': 'good' if moved > 0 else 'bad'})
    elif kind == 'crb':
        d['flags']['crb_listed'] = week + int(s.get('w') or 26)
        chips.append({'area': 'credit', 'text': WARNINGS['crb_listed'], 'tone': 'bad'})
    if kind in MAJOR:
        d['last_major_week'] = week


def _money(uid, amount, reason):
    amount = Decimal(str(amount))
    if amount > 0:
        BalanceService.add_balance(uid, amount, reason, category='life_story')
        return amount
    if amount < 0:
        have = max(Decimal('0'), BalanceService.get_current_balance(uid))
        take = min(have, -amount)   # a consequence takes what you have; it doesn't block the card
        if take > 0:
            BalanceService.subtract_balance(uid, take, reason, category='life_story')
        return -take
    return Decimal('0')


def _credit(uid, delta):
    prof = supabase.table('profiles').select('credit_score').eq('user_id', uid).limit(1).execute().data
    score = int((prof[0].get('credit_score') if prof else None) or 650)
    new = max(300, min(850, score + int(delta)))
    supabase.table('profiles').update({'credit_score': new}).eq('user_id', uid).execute()
    return new - score


def _end_rental(uid):
    from app.game import roommates
    rows = supabase.table('player_rentals').select('id').eq('player_id', uid).eq('is_active', True).execute().data or []
    for r in rows:
        supabase.table('player_rentals').update({'is_active': False, 'ended_at': datetime.now(timezone.utc).isoformat()}) \
            .eq('id', r['id']).execute()
    roommates.end_all_for(uid)
    from app.game import staybnb
    staybnb.after_move(uid)
    return bool(rows)


def _lose_job(uid):
    jobs = supabase.table('jobs').select('id, title, kind').eq('user_id', uid).eq('is_current', True).execute().data or []
    main = next((j for j in jobs if (j.get('kind') or 'job') != 'gig'), None)
    if not main:
        return None
    supabase.table('jobs').update({'is_current': False, 'end_date': datetime.now(timezone.utc).isoformat()}).eq('id', main['id']).execute()
    from app.services.profile_service import ProfileService
    ProfileService.recalculate_monthly_income(_uuid.UUID(uid))
    return main['title']


def _hire(uid):
    """A job offer that came out of a story (an interview that went well): the best-paid main job you qualify for."""
    from app.game import careers
    current = supabase.table('jobs').select('id, kind').eq('user_id', uid).eq('is_current', True).execute().data or []
    if any((j.get('kind') or 'job') != 'gig' for j in current):
        return None
    from app.game import startup
    if startup.full_time_company(uid):      # a full-time founder has no main job (app/game/startup.py)
        return None
    listings = [j for j in supabase.table('job_market').select('*').execute().data or [] if j.get('kind') != 'gig']
    exp = careers.experience(uid)
    fits = [j for j in listings if careers.check(j, exp)['eligible']]
    if not fits:
        return None
    job = max(fits, key=lambda j: float(j.get('salary') or 0))
    supabase.table('jobs').insert({
        'id': str(_uuid.uuid4()), 'user_id': uid, 'job_market_id': job['id'], 'title': job['title'],
        'company': job.get('company'), 'salary': job['salary'], 'level': job.get('level', 'entry'),
        'experience_months': job.get('experience_months', 0), 'industry': job.get('industry'),
        'months_worked': 0, 'is_current': True, 'kind': 'job', 'weekly_pay': 0, 'sanity_per_week': 0,
    }).execute()
    from app.services.profile_service import ProfileService
    ProfileService.recalculate_monthly_income(_uuid.UUID(uid))
    return job


def _pay_debt(uid, amount, named=None):
    """Pay up to `amount` off your costliest debt (not a mortgage or a friend's loan), from your cash.
    `named`: only a debt with this in its name ("loan app").
    Returns (paid, name, cleared) or None if there's nothing to pay or nothing to pay with."""
    from app.services.balance_service import BalanceService
    loans = [l for l in supabase.table('liabilities').select('*').eq('user_id', uid).gt('remaining_balance', 0).execute().data or []
             if not l.get('player_home_id') and not (l.get('name') or '').startswith('Mortgage')
             and l.get('liability_type') != 'p2p_loan' and (not named or named.lower() in (l.get('name') or '').lower())]
    if not loans:
        return None
    loan = max(loans, key=lambda l: float(l.get('interest_rate') or 0))
    owed = Decimal(str(loan['remaining_balance']))
    have = max(Decimal('0'), Decimal(str(BalanceService.get_current_balance(uid) or 0)))
    paid = min(Decimal(str(amount)), owed, have).quantize(Decimal('0.01'))
    if paid <= 0:
        return None
    name = loan.get('name') or 'Loan'
    BalanceService.subtract_balance(uid, paid, f'Extra payment: {name}', category='loan_payment')
    left = owed - paid
    if left <= 0:
        supabase.table('liabilities').delete().eq('id', loan['id']).execute()
        if loan.get('bank_loan_id'):
            supabase.table('bank_loans').update({'status': 'completed'}).eq('id', loan['bank_loan_id']).execute()
    else:
        supabase.table('liabilities').update({'remaining_balance': float(left)}).eq('id', loan['id']).execute()
    return paid, name, left <= 0


def _add_debt(uid, s):
    principal = Decimal(str(s['n']))
    months = max(1, int(s.get('months') or 12))
    rate = Decimal(str(s.get('rate') or 0))
    r = rate / 1200
    payment = principal / months if r == 0 else principal * r / (1 - (1 + r) ** -months)
    payment = payment.quantize(Decimal('0.01'))
    owed = payment * months
    supabase.table('liabilities').insert({
        'user_id': uid, 'name': s.get('name') or 'Personal loan', 'liability_type': 'personal_loan',
        'amount': float(principal), 'interest_rate': float(rate), 'monthly_payment': float(payment),
        'remaining_balance': float(owed), 'total_interest': float(owed - principal), 'remaining_term': months,
    }).execute()
    return payment


def _external(uid, s, chips, totals):
    """One step's change outside the story: money, jobs, homes, debts, the cast. Runs once."""
    kind = _kind(s)
    if 'm' in s and s['m'] in CAST_METERS:
        from app.game import cast
        new = cast.adjust(uid, s['m'], int(s['d']))
        name = {'mom': 'Mum', 'bestie': 'Jordan'}.get(s['m']) or cast.CAST[s['m']]['name']
        if s['m'] == 'roommate':
            from app.game import roommates
            name = roommates.roommate_name(uid) or name
        chips.append({'area': AREA_OF[s['m']], 'text': f"{name} {int(s['d']):+d}", 'tone': 'good' if s['d'] > 0 else 'bad'})
        return new
    if 'm' in s and s['m'] == 'credit':
        moved = _credit(uid, s['d'])
        if moved:
            chips.append({'area': 'credit', 'text': f'Credit score {moved:+d}', 'tone': 'good' if moved > 0 else 'bad'})
    elif kind == 'cash':
        totals['cash'] += _money(uid, s['cash'], 'Life')
    elif kind == 'sanity':
        res = supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': int(s['sanity'])}).execute()
        totals['sanity'] += int(s['sanity'])
        totals['new_sanity'] = int(res.data) if res.data is not None else None
    elif kind == 'income':
        from app.services.profile_service import ProfileService
        ProfileService.update_monthly_income(_uuid.UUID(uid), float(s['income']))
        totals['income'] += Decimal(str(s['income']))
    elif kind in ('evict', 'move_home'):
        if _end_rental(uid):
            chips.append({'area': 'home', 'text': '🏠 Evicted: back at your parents\'' if kind == 'evict' else "🏠 Moved back to your parents'",
                          'tone': 'bad'})
    elif kind in ('fired', 'laid_off', 'quit'):
        title = _lose_job(uid)
        if title:
            label = {'fired': 'Fired', 'laid_off': 'Laid off', 'quit': 'You resigned'}[kind]
            chips.append({'area': 'work', 'text': f"💼 {label}: {title}", 'tone': 'neutral' if kind == 'quit' else 'bad'})
            if kind == 'laid_off' and s.get('n'):
                totals['cash'] += _money(uid, s['n'], 'Redundancy pay')
    elif kind == 'move_in':
        from app.game import roommates
        d = load(uid)[0]
        more, three_way = roommates.partner_moves_in(uid, (d.get('partner') or {}).get('name'))
        chips.extend(more)
        if three_way:
            totals.setdefault('then', []).append(("Three's a Crowd", 3))
    elif kind == 'roommate_notice':
        from app.game import roommates
        name = roommates.give_notice(uid)
        if name:
            chips.append({'area': 'home', 'text': f'📝 {name} has four weeks to move out', 'tone': 'neutral'})
            totals.setdefault('then', []).append(('Your Roommate Moves Out', 4))
    elif kind == 'roommate_out':
        from app.game import roommates
        name = roommates.roommate_leaves(uid)
        if name:
            chips.append({'area': 'home', 'text': f'📦 {name} moved out', 'tone': 'neutral'})
    elif kind == 'hired':
        job = _hire(uid)
        if job:
            chips.append({'area': 'work', 'text': f"💼 Hired: {job['title']}{' at ' + job['company'] if job.get('company') else ''}", 'tone': 'good'})
    elif kind == 'raise':
        from app.game import week_service
        got = week_service._raise_main_job(uid, Decimal(str(s['n'])))
        if got > 0:
            totals['income'] += got
            chips.append({'area': 'work', 'text': f"💼 Raise: +${float(got):,.0f} a month", 'tone': 'good'})
        elif got < 0:
            totals['income'] += got
            chips.append({'area': 'work', 'text': f"💼 Pay cut: −${float(-got):,.0f} a month", 'tone': 'bad'})
    elif kind == 'pay_debt':
        got = _pay_debt(uid, Decimal(str(s['n'])), s.get('name'))
        if got:
            paid, name, cleared = got
            totals['cash'] -= paid
            chips.append({'area': 'credit', 'text': f"💳 {name} paid off (${float(paid):,.0f})" if cleared
                          else f"💳 ${float(paid):,.0f} off {name}", 'tone': 'good'})
    elif kind == 'promote':
        from app.game import careers
        got = careers.promote(uid)
        if got:
            totals['income'] += got['monthly']
            chips.append({'area': 'work', 'text': f"🎉 Promoted: {got['title']} (+${float(got['monthly']):,.0f} a month)", 'tone': 'good'})
    elif kind in ('gig_pay', 'gig_end'):
        from app.game import economy
        gigs = sorted(economy.current_gigs(uid), key=lambda g: -float(g.get('weekly_pay') or 0))
        if gigs:
            g = gigs[0]
            if kind == 'gig_end':
                supabase.table('jobs').update({'is_current': False, 'end_date': datetime.now(timezone.utc).isoformat()}).eq('id', g['id']).execute()
                chips.append({'area': 'work', 'text': f"🧾 Gig ended: {g['title']}", 'tone': 'neutral'})
            else:
                old = float(g.get('weekly_pay') or 0)
                new = max(0.0, old + float(s['n']))
                supabase.table('jobs').update({'weekly_pay': new}).eq('id', g['id']).execute()
                chips.append({'area': 'work', 'text': f"🧾 {g['title']}: ${new:,.0f} a week (was ${old:,.0f})",
                              'tone': 'good' if new > old else 'bad'})
            from app.services.profile_service import ProfileService
            ProfileService.recalculate_monthly_income(_uuid.UUID(uid))
    elif kind in ('debt', 'borrow'):
        payment = _add_debt(uid, s)
        if kind == 'borrow':
            totals['cash'] += _money(uid, s['n'], s.get('name') or 'Loan')
        chips.append({'area': 'credit', 'text': f"💳 New debt: ${float(s['n']):,.0f} (${float(payment):,.0f} a month)", 'tone': 'bad'})
    elif kind == 'crb':
        _credit(uid, -int(s.get('n') or 60))
    elif kind == 'staybnb_boost':
        from app.game import staybnb
        if staybnb.boost(uid, int(s.get('w') or 2)):
            chips.append({'area': 'home', 'text': '🛏️ More Staybnb bookings', 'tone': 'good'})
    elif kind == 'biz':
        from app.game import business
        cash = business.apply_event(uid, s, chips)
        if cash:
            totals['cash'] += _money(uid, cash, 'Your business')
    elif kind in ('car_writeoff', 'car_sold'):
        rows = supabase.table('player_liabilities').select('id, liability_items(category)').eq('player_id', uid).eq('is_active', True).execute().data or []
        from app.game import economy
        car = next((r for r in rows if economy.is_vehicle(r.get('liability_items') or {})), None)
        if car:
            supabase.table('player_liabilities').update({'is_active': False}).eq('id', car['id']).execute()
            chips.append({'area': 'car', 'text': '🚗 Car sold' if kind == 'car_sold' else '🚗 Your car is written off',
                          'tone': 'neutral' if kind == 'car_sold' else 'bad'})


def apply_choice(uid, effects, week, ctx, rng=None, conditions=None, source=None) -> dict:
    """
    `source`: the choice being made, {choice, title, week}, so what comes of it can say "because you...".
    Carry out a choice's effects. Returns {'chips', 'say', 'cash', 'sanity', 'income', 'new_sanity'}:
    the consequence chips for the outcome screen, extra outcome text from the branch that happened,
    and any extra money, sanity and income on top of the choice's own.
    """
    uid = str(uid)
    totals = {'chips': [], 'say': '', 'cash': Decimal('0'), 'sanity': 0, 'income': Decimal('0'), 'new_sanity': None}
    if not effects:
        return totals
    rng = rng or random.Random()
    data, _ = load(uid)
    if (ctx or {}).get('business'):
        data = {**data, 'business_name': ctx['business']['name']}   # for {business} in the outcome (not saved)
    if (ctx or {}).get('work'):
        data = {**data, 'job_title': ctx['work'].get('title'), 'company': ctx['work'].get('company')}
    if (ctx or {}).get('startup'):
        data = {**data, 'startup_name': ctx['startup']['name']}
    flat = resolve(effects, ctx, data, week, rng)

    # 1. The story (pure, retried on a conflict). The same random generator state is replayed each try.
    seed = rng.random()
    story_chips = []
    avoid = partners.taken_around(uid) if any(_kind(s) == 'meet' for s in flat) and not data.get('partner') else ()
    field = ((ctx or {}).get('work') or {}).get('field')

    def fn(d):
        story_chips.clear()
        local = random.Random(seed)
        flags, known = dict(d.get('flags') or {}), list(d.get('followups') or [])
        for s in flat:
            _story_step(d, s, week, local, story_chips, avoid, field)
        _note_why(d, source, flags, known, {s['flag'] for s in flat if 'flag' in s})
    after = mutate(uid, fn)
    # As things were before the choice (a breakup's words are about who you just left), but someone you met is in it.
    told = data if data.get('partner') else {**data, 'partner': after.get('partner')}
    totals['say'] = ' '.join(fill(s['say'], told, conditions, week) for s in flat if 'say' in s)

    # 2. Everything outside the story, once.
    chips = list(story_chips)
    for s in flat:
        try:
            _external(uid, s, chips, totals)
        except Exception as e:
            logger.error(f'Life story effect {s} failed for {uid}: {e}', exc_info=True)
    if any(_kind(s) in ('debt', 'borrow', 'car_writeoff', 'car_sold', 'cash') for s in flat):
        try:
            from app.services.profile_service import ProfileService
            ProfileService.recalculate_net_worth(_uuid.UUID(uid))
        except Exception as e:
            logger.warning(f'Net worth refresh after life story effects failed for {uid}: {e}')
    if totals.get('then'):   # follow-ups that depend on what happened outside the story (a roommate)
        later = totals.pop('then')
        after = mutate(uid, lambda d: d['followups'].extend(
            {'title': t, 'week': week + w, **({'because': source} if source else {})} for t, w in later))
    if any('then' in s for s in flat):
        chips.append({'area': 'life', 'text': "⏳ You'll hear more about this", 'tone': 'neutral'})
    _tell_the_cast(uid, flat, data, after)
    totals['chips'] = [dict(c, text=fill(c['text'], after, conditions, week)) for c in chips]
    return totals


def _note_why(d, source, flags, known, stepped):
    """Which choice led to each new follow-up and flag. `flags` and `known`: as they were before it."""
    now, why = d.get('flags') or {}, d.get('why') or {}
    why = {k: v for k, v in why.items() if k in now}
    changed = {f for f in now if f in stepped or f not in flags or flags[f] != now[f]}
    for f in changed:
        why.pop(f, None)
        if source:
            why[f] = {**source, 'until': now[f]}
    if why or d.get('why'):
        d['why'] = why
    if source:
        for f in d.get('followups') or []:
            if not any(f is k for k in known):
                f['because'] = source


# Cards that never name an earlier choice: it didn't cause this (an affair, a layoff), or saying so would be unkind.
NO_BECAUSE = {'{His} Affair', 'The Pregnancy Scare', 'Two Lines', 'The Test Is Positive', BIRTH_EVENT, 'Still Trying',
              'Marriage Counselling', 'The Separation', 'The Divorce Papers', 'The Custody Question', 'Back in Your Old Bedroom',
              'Restructuring', 'The Toxic Job Breaks You', 'Heartbreak Week', 'Dating Sabbatical', 'Blocking {Ex}', 'The Rebound',
              'Getting Back Out There'}


def because(source, week):
    """For the card: {'choice', 'title', 'ago'}, or None when it wasn't a choice (or was made before we kept them)."""
    if not source or not source.get('choice') or not week:
        return None
    n = int(week) - int(source['week'])
    ago = ('earlier this week' if n <= 0 else 'last week' if n == 1 else f'{n} weeks ago' if n < 9
           else f'{n // 4} months ago' if n < WEEKS_PER_YEAR else 'a year ago' if n < 2 * WEEKS_PER_YEAR
           else f'{n // WEEKS_PER_YEAR} years ago')
    return {'choice': source['choice'], 'title': source['title'], 'ago': ago}


def flag_source(d, conditions, week):
    """The choice behind an event that only comes because of a flag (flag:NAME), if we know it."""
    for t in conditions or []:
        if t.startswith('flag:') and flag_on(d, t[5:], week or 0):
            w = (d.get('why') or {}).get(t[5:])
            if w and w.get('until') == d['flags'][t[5:]]:   # set again since by something else: not this choice
                return w
    return None


def _tell_the_cast(uid, flat, before, after):
    """Your partner is in your phone too: a breakup moves their texts to your ex's thread; big moments get a text."""
    from app.game import cast
    kinds = {_kind(s) for s in flat}
    was, now = before.get('partner'), after.get('partner')
    try:
        if was and kinds & {'breakup', 'divorce'} and (not now or now.get('name') != was.get('name')):
            _partner_gone(uid, was)
        elif (was or {}).get('cohabiting') and not (now or {}).get('cohabiting'):   # moved out, still together
            from app.game import roommates
            roommates.partner_moves_out(uid)
        stages = {s.get('to') for s in flat if _kind(s) == 'stage'}
        moments = set()
        if 'meet' in kinds and now and (not was or now.get('name') != was.get('name')):
            # An ex taken back has no "nice to meet you" to send: their old texts come back with them.
            if now.get('again'):
                cast.ex_became_partner(uid, **now['again'])
                mutate(uid, lambda d: d['partner'].update(again=True) if (d.get('partner') or {}).get('again') else False)
            else:
                moments.add('met')
        if 'committed' in stages:
            moments.add('committed')
        if 'engage' in kinds or 'engaged' in stages:
            moments.add('engaged')
        if 'marry' in kinds or 'married' in stages:
            moments.add('married')
        if kinds & {'birth', 'adopt'}:
            moments.add('baby')
        if moments:
            cast.milestone(uid, moments, after)
    except Exception as e:   # texts are flavour: never fail a choice over them
        logger.warning(f'Partner texts after a choice failed for {uid}: {e}')


# --- the month ------------------------------------------------------------------------------

KID_MONTHLY = ((0, 220), (1, 200), (3, 180), (6, 220), (13, 260))   # (from age, $ a month): food, clothes, health
ADULT = 18           # from 18 a child costs nothing a month, unless they're at university (until 22)
UNIVERSITY = 300     # a month, with the kid_university flag
DAYCARE = 250        # a month, under 5, with the daycare flag
SCHOOL = {'public': 40, 'private': 300}   # a month, from age 4


def month_lines(uid, week, game_years, rent=None, partner_share=0.5, d=None):
    """
    The family's month: [(label, amount, note)], amount > 0 is a cost, < 0 is money in.
    Children living with you, alimony and child support, and a partner's share of the rent. d: the story, if already read.
    """
    d = d if d is not None else load(uid)[0]
    inflation = Decimal(str(1.05 ** max(0.0, float(game_years))))
    lines = []
    for k in d.get('kids') or []:
        if k.get('lives_with', 'you') != 'you':
            continue
        age = kid_age(k, week)
        if age >= ADULT:
            if age <= 22 and flag_on(d, 'kid_university', week):
                lines.append((f"{k['name']}'s university", (Decimal(UNIVERSITY) * inflation).quantize(Decimal('0.01')), f'age {age}'))
            continue   # grown up: they pay their own way
        cost = next(c for a, c in reversed(KID_MONTHLY) if age >= a)
        note = [f'age {age}']
        if age < 5 and flag_on(d, 'daycare', week):
            cost += DAYCARE
            note.append('daycare')
        if age >= 4:
            school = 'private' if flag_on(d, 'school_private', week) else 'public'
            cost += SCHOOL[school]
            note.append(f'{school} school')
        lines.append((f"Raising {k['name']}", (Decimal(cost) * inflation).quantize(Decimal('0.01')), ' · '.join(note)))
    minors = any(kid_age(k, week) < ADULT for k in d.get('kids') or [])
    for key, label in (('alimony', 'Alimony'), ('child_support', 'Child support')):
        n = Decimal(str((d.get('payments') or {}).get(key) or 0))
        if key == 'child_support' and not minors:
            continue   # support ends when the youngest turns 18
        if n:
            lines.append((label if n > 0 else f'{label} received', n.quantize(Decimal('0.01')), None))
    p = d.get('partner')
    if p and p.get('cohabiting'):
        if rent:
            share = Decimal(str(partner_share))
            ways = round(1 / float(share)) if share else 2
            part = {2: 'half', 3: 'third', 4: 'quarter'}.get(ways, 'share')
            label = f"{p['name']}'s {part} of the rent"
            note = 'Living together' if ways <= 2 else ('Living together, with your roommate' if ways == 3 else 'Living together, with your roommates')
            lines.append((label, -(Decimal(str(rent)) * share).quantize(Decimal('0.01')), note))
        else:
            share = (Decimal(str(p.get('rent_share') or 300)) * inflation).quantize(Decimal('0.01'))
            lines.append((f"Your half of the rent at {p['name']}'s", share, 'Living together'))
    return lines


# --- the app's view ---------------------------------------------------------------------------

def away(d, week) -> bool:
    """Your partner took a job in another city and you're long distance for now."""
    return bool(d.get('partner')) and flag_on(d, 'long_distance', week)


def love_status(d, week=None):
    """
    A player's relationship status for their profile, as everyone sees it: "💍 Engaged to Amani",
    "📄 Divorced", "💘 Single". {'emoji', 'text', 'stage'}.
    """
    p = d.get('partner')
    if p:
        name = p.get('name') or 'someone'
        if 'separated' in (d.get('flags') or {}):
            return {'emoji': '🏚️', 'text': f'Separated from {name}', 'stage': 'separated'}
        emoji, text = {
            'dating': ('💘', f'Dating {name}'),
            'committed': ('❤️', f'In a relationship with {name}'),
            'engaged': ('💍', f'Engaged to {name}'),
            'married': ('💒', f'Married to {name}'),
        }.get(p.get('stage'), ('💘', f'Seeing {name}'))
        if week is not None and away(d, week):
            text += ', long distance'
        elif p.get('cohabiting') and p.get('stage') in ('dating', 'committed'):
            text += ', living together'
        return {'emoji': emoji, 'text': text, 'stage': p.get('stage')}
    if any(e.get('divorced') for e in d.get('exes') or []):
        return {'emoji': '📄', 'text': 'Divorced', 'stage': 'divorced'}
    return {'emoji': '💘', 'text': 'Single', 'stage': 'single'}


def partner_card(d, week):
    """
    The partner's card on a profile, and all their own page needs: name, face, stage, how long together
    ("2 years together", or 'together_short' "2 yrs"), and 'details' (app/game/partners.py). None when single.
    Anyone can see it, so how close the two are (the score) isn't in it.
    """
    p = d.get('partner')
    if not p:
        return None
    weeks = max(0, int(week) - int(p.get('since') or week))
    years, rest = divmod(weeks, WEEKS_PER_YEAR)
    months = rest * 12 // WEEKS_PER_YEAR
    together = (f"{years} year{'s' if years != 1 else ''} together" if years
                else f"{months} month{'s' if months != 1 else ''} together" if months
                else 'Just started')
    short = (f"{years} yr{'s' if years != 1 else ''}" if years else f'{months} mo' if months
             else f"{weeks} wk{'s' if weeks != 1 else ''}" if weeks else 'New')
    stage = 'Separated' if 'separated' in (d.get('flags') or {}) else STAGE_LABEL.get(p.get('stage'), 'Dating')
    return {'name': p['name'], 'gender': p.get('gender'), 'avatar': partners.face(p),
            'stage': p.get('stage'), 'stage_label': stage,
            'together': together, 'together_short': short,
            'living_together': bool(p.get('cohabiting')) and not away(d, week), 'details': partners.details(p, week, away(d, week))}


def family_status(d, week):
    """
    A player's children for their profile: "👧 Neema (6) · 👦 Leo (2)", with "🍼 Baby on the way" when
    one is coming. None without either.
    """
    kids = sorted(d.get('kids') or [], key=lambda k: int(k['born']))   # eldest first
    parts = [f"{'👧' if k.get('gender') == 'girl' else '👦'} {k['name']} ({kid_age(k, week)})" for k in kids]
    if d.get('pregnancy'):
        parts.append('🍼 Baby on the way')
    return ' · '.join(parts) or None


def milestones(d, ctx):
    """
    The path a life can take, for the "Your life" card: what you've reached so far this life, and what's
    still ahead (so a new player can see that dating, marriage and children are in the game).
    """
    p = d.get('partner') or {}
    exes = d.get('exes') or []
    top = _furthest(d)
    path = [
        ('job', '💼', 'First job', bool(ctx.get('job'))),
        ('place', '🔑', 'Own place', bool(ctx.get('rental') or ctx.get('owner'))),
        ('date', '💘', 'First date', bool(p or exes)),
        ('official', '❤️', 'Official', top >= STAGES.index('committed')),
        ('engaged', '💍', 'Engaged', top >= STAGES.index('engaged')),
        ('married', '💒', 'Married', top >= STAGES.index('married')),
        ('child', '👶', 'First child', bool(d.get('kids'))),
        ('home', '🏡', 'Own a home', bool(ctx.get('owner'))),
        ('fifty', '🎂', 'Reach 50', int(ctx.get('age') or 0) >= 50),
    ]
    return [{'key': k, 'emoji': e, 'label': label, 'done': done} for k, e, label, done in path]


def standing_keys(d, ctx):
    """The people (and the car) in your life right now: no landlord when you own your home, no boss
    without a job, no car tile without a car. Friends are always there. With no context, show them all."""
    if not ctx:
        keys = ['landlord', 'boss', 'friends', 'car', 'neighbours']
    else:
        has = {'landlord': ctx.get('rental'), 'boss': ctx.get('job'), 'friends': True,
               'car': ctx.get('vehicle'), 'neighbours': ctx.get('rental') or ctx.get('owner')}
        keys = [k for k, on in has.items() if on]
    return keys + (['kids'] if d.get('kids') else [])


def public(uid, week, ctx=None):
    """Your life at a glance: identity, standing, partner, kids, warnings, payments."""
    d, _ = load(uid)
    ctx = ctx or {}
    p = d.get('partner')
    from app.game import cast
    out = {
        'identity': d.get('identity') or None,
        'standing': [{'key': k, 'label': METER_LABEL[k], 'score': meter(d, ctx, k)} for k in standing_keys(d, ctx)],
        'partner': p and {
            'name': p['name'], 'gender': p['gender'], 'avatar': partners.face(p), 'stage': p.get('stage'),
            'stage_label': STAGE_LABEL.get(p.get('stage'), ''), 'score': int(p.get('score', 50)),
            'label': cast.relationship_label(int(p.get('score', 50))), 'cohabiting': bool(p.get('cohabiting')) and not away(d, week),
            'weeks': max(0, int(week) - int(p.get('since') or week)),
        },
        'exes': [{'name': e['name'], 'divorced': bool(e.get('divorced'))} for e in d.get('exes') or []],
        'kids': [{'name': k['name'], 'gender': k['gender'], 'age': kid_age(k, week), 'lives_with': k.get('lives_with', 'you')}
                 for k in d.get('kids') or []],
        'pregnancy': d.get('pregnancy') and {'weeks_left': max(0, int(d['pregnancy']['due']) - int(week)), 'who': d['pregnancy']['who']},
        'warnings': [WARNINGS[f] for f in WARNINGS if flag_on(d, f, week)],
        'milestones': milestones(d, ctx),
        'payments': {k: float(v) for k, v in (d.get('payments') or {}).items() if v},
    }
    return out
