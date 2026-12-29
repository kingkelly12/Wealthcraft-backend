"""
Taking a startup public (docs/STARTUP_SPEC.md section 14.6).

A founder whose company passes every check files to list it. The run-up takes 26 game weeks: pick a bank, have the books
checked, tell the story, set the price. They keep running the company, and can still sell it instead. On listing day
everyone's part turns into shares, the founder steps back, and from then on it runs on real days, because every
player's game weeks move at their own pace:

* one price for everyone, set by the game once a real day (E.next_share_price). Players never move it;
* nobody sells for 7 days. Then backers sell when they like, and the founder up to a quarter of theirs each week;
* a backer gets at most their stake's limit (100 times, or 5 in older rounds);
* after 60 days a larger company buys the rest: nobody's money waits for ever.

Money: startup_go_public and startup_share_sell (supabase/migrations/20270120000000_startup_listings.sql) each change
everything in one step. tick() moves prices and pays what's due, and can be repeated safely.
"""
import logging
import time
import uuid
from datetime import datetime, timedelta, timezone

from app import supabase
from app.game import startup as S
from app.game import startup_engine as E
from app.game import startup_lines as L
from app.game.startup import StartupError
from app.utils.perf import every_row

logger = logging.getLogger(__name__)

WEEKS = 26                          # the run-up, in game weeks...
WAITS = 26                          # ...and how long it waits for a better moment before it's called off
AGAIN = 26                          # called off: not again for this long
BACKER_GAP = 26                     # game weeks since players last put money in
SLOW = .10                          # growing less than this at the end: the founder decides
STEPS = {'bank': 0, 'books': 8, 'story': 16, 'price': 24}
OPENS = timedelta(days=7)
DAYS = 60
DAY = timedelta(days=1)
QUARTER_WEEK = timedelta(days=7)
CALLED_OFF_MORALE = 5
CRUMB = .01                         # of a share: the database allows this much for rounding, too
ICON = '🔔'

CHOICES = {
    'bank': {'title': 'Pick a bank', 'body': 'A bank finds people to buy your shares on the first day.', 'options': (
        ('careful', 'A careful bank', 'A slightly lower price. The first day swings less.'),
        ('known', 'A well-known bank', 'A fair price, and a normal first day.'),
        ('bold', 'A bold bank', 'A slightly higher price. The first day swings more.'))},
    'story': {'title': 'Tell your story', 'body': 'You meet the people who might buy shares. What do you tell them?', 'options': (
        ('plain', 'What we do today', 'Honest and safe. It changes nothing.'),
        ('ambitious', 'What we could become', 'A price about 10% higher. If growth slows before you list, the first day is worse.'))},
    'price': {'title': 'Set the price', 'body': 'What should the first shares cost?', 'options': (
        ('low', 'A bit low', 'A lower price, and usually a better first day.'),
        ('middle', 'In the middle', 'What the bank suggests.'),
        ('high', 'A bit high', 'A higher price, and more chance it falls on the first day.'))},
}
WAITING = {
    'winter': "It's a funding winter, so nobody is buying. You'll list when it ends.",
    'crunch': "The company can't pay its team. Sort that out, and it can list.",
    'slow': "Growth has nearly stopped. List anyway at a lower price, or call it off.",
}
NEWS = {'good': 'Results came in better than people expected.', 'bad': 'Results came in worse than people expected.',
        'hot': 'Investors are excited again.', 'winter': 'A funding winter has started.'}
# (what's being checked, how to say it isn't there yet)
CHECKS = {
    'revenue': 'At least $10M a year in revenue',
    'age': 'At least 4 game years old',
    'growth': 'Growing 25% a year or more',
    'climate': 'Not in a funding winter',
    'team': "You're full-time, and the team gets paid",
    'clear': 'No sale closing, and not raising money',
    'backers': '26 weeks since players last backed you',
}


def _now():
    return datetime.now(timezone.utc)


def _when(v):
    d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _up(x):
    return f"{'up' if x >= 0 else 'down'} {abs(x) * 100:.0f}%"


# --- can it list? ---------------------------------------------------------------------------------------

def checks(row, climate, week):
    """[{key, label, ok, now}]: what a company needs before its founder can file."""
    s = row['state']
    last, age = s.get('last_backers_week'), int(s.get('age_weeks') or 0)
    arr, g = E.arr(s, S._plan(row)['price']), E.growth_year(s)          # (the revenue the founder sees)
    since = None if last is None else week - int(last)
    ok = {
        'revenue': (s['stage'] == 'lead' and arr >= E.LISTING_ARR, f'{S.fmt(arr)} now'),
        'age': (age >= E.LISTING_AGE, f'{age / 52:.1f} years now'),
        'growth': (g >= E.LISTING_GROWTH, f'{g * 100:.0f}% now'),
        'climate': (climate != 'winter', None),
        'team': (row['mode'] == 'full' and not s.get('crunch'), None),
        'clear': (not s.get('closing') and not s.get('raising') and not S.round_open(s)
                  and not any(o['kind'] == 'term_sheet' for o in row.get('offers') or []), None),
        'backers': (since is None or since >= BACKER_GAP, None if since is None else f"{since} week{'' if since == 1 else 's'} now"),
    }
    return [{'key': k, 'label': CHECKS[k], 'ok': bool(v), 'now': None if v else now} for k, (v, now) in ok.items()]


STOPPED = {'you': 'You called it off recently.', 'sale': 'You agreed to sell, which stopped it last time.', 'moment': 'The right moment never came last time.'}


def _wait(row, week):
    """Why it's too soon to try again, or None."""
    s = row['state']
    left = int(s['ipo_again']) - week if s.get('ipo_again') is not None else 0
    return f"{STOPPED[s.get('ipo_stopped') or 'you']} You can try again in {left} game week{'' if left == 1 else 's'}." if left > 0 else None


def _why_not(row, listed, week):
    wait = _wait(row, week)
    if wait:
        return wait
    return None if all(c['ok'] for c in listed) else 'Not everything is ready yet.'


def _owned(row):
    """{holder: their part of the company once it's listed}. Shares nobody has earned yet don't count, as at a sale."""
    vested = S._vested(row)
    parts = {h['key']: float(vested.get(h['key'], h['share'])) for h in row.get('holders') or []}
    total = sum(parts.values()) or 1.0
    return {k: v / total * (1 - E.LISTING_SOLD) for k, v in parts.items()}


def _price_all(s, climate, prep=1.0):
    """What the whole company lists at. A bridge loan is paid back first, as at a sale."""
    return max(0.0, E.listing_value(s, climate, prep) - float(s.get('debt') or 0))


def _preview(row, climate, prep=1.0):
    """What the founder would get: listing against selling, on a bad, a middling and a good result."""
    s, mine = row['state'], _owned(row).get('founder', 0.0)
    value = _price_all(s, climate, prep)
    offer = E.arr(s) * (1 + max(0.0, E.growth_year(s))) ** .5 * E.CLIMATE[climate]['val']
    return {'value': round(value, -3), 'loan': round(float(s.get('debt') or 0), 2),
            'list': [round(value * m * mine, -3) for m in (.9, 1 + E.FIRST_DAY_MEAN, 1.5)],
            'sell': [round(S.founder_take(row, offer * m)[0], -3) for m in (3.7, 6.5, 9.3)]}


def founder_view(uid, row, climate, week):
    """The Startup screen's part: the checklist from Scale on, or the run-up. None before that."""
    s, ipo = row['state'], row['state'].get('ipo')
    if ipo:
        return {'run_up': _run_up(row, ipo, climate, week)}
    if s['stage'] not in ('scale', 'lead'):
        return None
    listed = checks(row, climate, week)
    why = _why_not(row, listed, week)
    return {'run_up': None, 'checks': listed, 'can_file': not why, 'why_not': why, 'wait': _wait(row, week), 'weeks': WEEKS, 'days': DAYS, 'wait_days': OPENS.days,
            'new_shares': E.LISTING_SOLD, 'preview': _preview(row, climate) if not why else None}


def _failed(row, ipo):
    return [c for c in S._diligence(row, row['state'], ipo)[0] if not c['ok']]


def _prep(row, ipo):
    n = len(ipo['failed']) if 'failed' in ipo else len(_failed(row, ipo))
    return E.listing_prep(ipo.get('picks'), n, slow=bool(ipo.get('go')) and E.growth_year(row['state']) < SLOW)


def _run_up(row, ipo, climate, week):
    n = max(0, week - int(ipo['filed']))
    picks, told = ipo.get('picks') or {}, ipo.get('told') or []
    steps = []
    for key, at in STEPS.items():
        if key == 'books':
            steps.append({'key': key, 'title': 'The books are checked', 'week': at, 'open': False, 'done': 'failed' in ipo,
                          'checks': ipo.get('checked') or S._diligence(row, row['state'], ipo)[0]})
            continue
        c = CHOICES[key]
        steps.append({'key': key, 'title': c['title'], 'body': c['body'], 'week': at, 'open': key in told and key not in picks, 'done': key in picks,
                      'picked': picks.get(key), 'options': [{'key': k, 'label': a, 'detail': b} for k, a, b in c['options']]})
    waiting = ipo.get('waiting')
    return {'week': min(n, WEEKS), 'weeks': WEEKS, 'weeks_left': max(0, WEEKS - n), 'steps': steps,
            'waiting': waiting and {'key': waiting, 'text': WAITING[waiting], 'weeks_left': max(0, WEEKS + WAITS - n),
                                    'can_go': waiting == 'slow' and not ipo.get('go')},
            'go': bool(ipo.get('go')), 'preview': _preview(row, climate, _prep(row, ipo))}


def alert(row):
    """For the weekly card: (key, text) when the run-up needs an answer, or None."""
    ipo = row['state'].get('ipo')
    if not ipo:
        return None
    if ipo.get('waiting') == 'slow' and not ipo.get('go'):
        return 'ipo', f"{ICON} Growth has nearly stopped. List anyway, or call it off? Decide in the Startup app."
    for key in ipo.get('told') or []:
        if key in CHOICES and key not in (ipo.get('picks') or {}):
            return 'ipo', f"{ICON} Going public: {CHOICES[key]['title'][0].lower() + CHOICES[key]['title'][1:]} in the Startup app."
    return None


# --- the run-up -----------------------------------------------------------------------------------------

def file(uid):
    from app.game import backers
    uid = str(uid)
    row = S._need(uid)
    s, week = row['state'], S._clock_week(uid)
    if s.get('ipo'):
        raise StartupError('FILED', "You're already going public.", 409)
    listed = checks(row, S.climate(uid, week), week)
    why = _why_not(row, listed, week)
    if why:
        missing = [c['label'] for c in listed if not c['ok']]
        raise StartupError('CANT_LIST', f"{why} Missing: {'; '.join(missing)}." if missing else why, 409)
    if backers._life_over(row) or backers._life_done(uid):
        raise StartupError('LIFE_OVER', 'This life is over. Start a new one first.', 409)
    s['ipo'] = {'filed': week, 'customers_at': float(s['customers']), 'picks': {}, 'told': ['bank']}
    S._save(row, state=s)
    emoji = E.SECTORS[row['sector']]['emoji']
    S._text(uid, f"{ICON} {row['name']} is going public. It takes {WEEKS} weeks. First, pick a bank in the Startup app.", week, push=True)
    backers._later('listing_planned', _named(row), emoji)
    return {'said': f"You've filed. {WEEKS} game weeks to go.", **S.view(uid)}


def _named(row):
    """All that telling people about a company needs of it."""
    return {k: row[k] for k in ('id', 'name', 'founder_id')}


def _tell_planned(row, emoji):
    from app.game import backers
    backers._tell([p['user_id'] for p in _pledges(row['id'])], f"{ICON} {row['name']} plans to go public",
                  f"If it does, your stake in {emoji} {row['name']} turns into shares you can sell. You'd no longer get your money back first.",
                  related=row['founder_id'], company=row['id'])


def choose(uid, step, choice):
    uid = str(uid)
    row = S._need(uid)
    s = row['state']
    ipo = s.get('ipo')
    if not ipo:
        raise StartupError('NOT_FILED', "You aren't going public right now.", 404)
    if step == 'slow':
        if ipo.get('waiting') != 'slow' or choice != 'go':
            raise StartupError('BAD_CHOICE', 'Pick one of the choices.')
        ipo['go'] = True
        S._save(row, state=s)
        return {'said': 'Then it lists at a lower price, at the end of this week.', **S.view(uid)}
    options = {k: label for k, label, _ in (CHOICES.get(step) or {'options': ()})['options']}
    if choice not in options:
        raise StartupError('BAD_CHOICE', 'Pick one of the choices.')
    if step not in (ipo.get('told') or []):
        raise StartupError('NOT_YET', "You're not at that step yet.", 409)
    if step in ipo['picks']:
        raise StartupError('PICKED', "You've already decided that.", 409)
    ipo['picks'][step] = choice
    if step == 'story':
        ipo['story_growth'] = round(E.growth_year(s), 4)
    S._save(row, state=s)
    return {'said': f'{options[choice]}. Noted.', **S.view(uid)}


def _call_off(s, week, why='you'):
    """why: a key of STOPPED."""
    s['ipo'], s['ipo_again'], s['ipo_stopped'] = None, week + AGAIN, why
    s['morale'] = max(0, S._level(s, 'morale') - CALLED_OFF_MORALE)


def call_off(uid):
    from app.game import backers
    uid = str(uid)
    row = S._need(uid)
    if not row['state'].get('ipo'):
        raise StartupError('NOT_FILED', "You aren't going public right now.", 404)
    _call_off(row['state'], S._clock_week(uid))
    S._save(row, state=row['state'])
    backers._later('listing_off', _named(row))
    return {'said': f'Called off. You can try again in {AGAIN} game weeks.', **S.view(uid)}


def _tell_off(row):
    from app.game import backers
    backers._tell([p['user_id'] for p in _pledges(row['id'])], f"{ICON} {row['name']} isn't going public for now",
                  'Your stake stays as it was.', related=row['founder_id'], push=False, company=row['id'])


def week_on(uid, row, s, week):
    """After a week is saved: the next step of the run-up, or listing day. Returns the outcome if it listed."""
    ipo = s.get('ipo')
    if not ipo or row['status'] != 'running' or s.get('closing'):
        return None
    n, changed, say = week - int(ipo['filed']), False, []
    if s.get('crunch') and not ipo.get('crunch_seen'):
        ipo['crunch_seen'] = changed = True
    for key, at in STEPS.items():
        if n < at or key in ipo['told']:
            continue
        ipo['told'].append(key)
        changed = True
        if key == 'books':
            ipo['checked'] = S._diligence(row, s, ipo)[0]
            ipo['failed'] = [c['key'] for c in ipo['checked'] if not c['ok']]
            say.append(f"{ICON} The books are checked, and everything is in order." if not ipo['failed'] else
                       f"{ICON} The books are checked. They found {' and '.join(L.DILIGENCE[k][1] for k in ipo['failed'][:2])}. "
                       f"That takes {round(E.LISTING_CHECK_CUT * 100) * len(ipo['failed'])}% off the price.")
        else:
            say.append(f"{ICON} Going public: {CHOICES[key]['title'][0].lower() + CHOICES[key]['title'][1:]} in the Startup app. "
                       f"{max(1, WEEKS - n)} week{'' if WEEKS - n <= 1 else 's'} to go.")
    if n >= WEEKS:
        cl = S.climate(uid, week)
        why = ('winter' if cl == 'winter' else 'crunch' if s.get('crunch') else
               'slow' if E.growth_year(s) < SLOW and not ipo.get('go') else None)
        if not why:
            return _go_public(uid, row, s, week, cl)
        if n >= WEEKS + WAITS:
            _call_off(s, week, 'moment')
            S._save(row, state=s)
            S._text(uid, f"{ICON} The right moment never came, so {row['name']} isn't going public for now. It's still yours to run.", week, push=True)
            _tell_off(row)
            return None
        if ipo.get('waiting') != why:
            ipo['waiting'], changed = why, True
            say.append(f"{ICON} {row['name']} was ready to list. {WAITING[why]}")
    if changed:
        S._save(row, state=s)
        for body in say:
            S._text(uid, body, week, push=True)
    return None


# --- listing day ------------------------------------------------------------------------------------------

def _pledges(startup_id):
    return supabase.table('startup_pledges').select('*').eq('startup_id', str(startup_id)).eq('status', 'invested').execute().data or []


def _holdings(row, price):
    """Everyone's shares: the founder's, and each backer's by what they put in. A stake already at its limit on the first
    day keeps only the shares that pay it: the rest are the founder's, as at a sale."""
    owned = _owned(row)
    out, spare = [], 0.0
    rounds = {h['key'][len(E.BACKERS):]: h for h in E.backer_holders(row.get('holders') or [])}
    for p in _pledges(row['id']) if rounds else []:
        h = rounds.get(str(p['raise_id']))
        if not h:
            logger.error(f"Pledge {p['id']} has no shares in {row['id']}")
            continue
        part = float(p['amount']) / (float(h['invested']) or 1.0)
        shares = owned[h['key']] * E.LISTING_SHARES * part
        most = round(float(h.get('cap') or float(h['invested']) * E.FIRST_BACKER_CAP) * part, 2)
        full = shares * price >= most
        if full:
            spare += shares - most / price
            shares = most / price
        out.append({'id': str(uuid.uuid4()), 'user_id': str(p['user_id']), 'pledge_id': str(p['id']), 'put_in': float(p['amount']),
                    'shares': round(shares, 6), 'most': most, 'locked_price': price if full else None})
    out.insert(0, {'id': str(uuid.uuid4()), 'user_id': str(row['founder_id']), 'pledge_id': None, 'put_in': round(float(row['state'].get('put_in') or 0), 2),
                   'shares': round(owned.get('founder', 0.0) * E.LISTING_SHARES + spare, 6), 'most': None, 'locked_price': None})
    return out


def _go_public(uid, row, s, week, climate):
    from app.game import backers
    ipo, now, name = s['ipo'], _now(), row['name']
    emoji = E.SECTORS[row['sector']]['emoji']
    rng = S._rng(row['id'], ipo['filed'], 'listing')
    growth = E.growth_year(s)
    value = _price_all(s, climate, _prep(row, ipo))
    let_down = (ipo['picks'].get('story') == 'ambitious' and growth < float(ipo.get('story_growth') or 0) - .02)
    first = max(.01, round(value / E.LISTING_SHARES, 4))
    price = max(.01, round(first * (1 + E.first_day(rng, ipo['picks'], let_down)), 4))
    move = price / first - 1
    shares = _holdings(row, price)
    mine = shares[0]['shares'] * price
    head = f"{name} went public at ${first:,.2f} a share, and ended its first day at ${price:,.2f}, {_up(move)}."
    outcome = {'kind': 'listed', 'price': round(first * E.LISTING_SHARES, 2), 'you_got': 0, 'your_shares': round(mine, 2), 'week': week,
               'put_in': float(s.get('put_in') or 0), 'headline': head}
    done = {k: v for k, v in s.items() if k not in ('ipo', 'settling', 'backer_round')}
    done.update(closing=None, raising=None, debt=0.0, cash=float(s['cash']) + value * E.LISTING_SOLD, celebrate=[{
        'key': 'listed', 'week': week, 'title': f'{name} is public', 'emoji': emoji, 'from': first, 'to': price, 'worth': round(mine, 2),
        'body': f"{head} Your shares are worth {S.fmt(mine)}. You can start selling in {OPENS.days} days."}])
    info = {'id': str(uuid.uuid4()), 'company': {'name': name, 'emoji': emoji, 'sector': row['sector']}, 'listing_price': first, 'price': price,
            'growth': round(growth, 4), 'climate': climate, 'listed_at': now.isoformat(), 'next_price_at': (now + DAY).isoformat(),
            'opens_at': (now + OPENS).isoformat(), 'ends_at': (now + DAYS * DAY).isoformat()}
    if not supabase.rpc('startup_go_public', {'p_startup': row['id'], 'p_seen': row['updated_at'], 'p_week': week, 'p_state': done, 'p_outcome': outcome,
                                              'p_listing': info, 'p_shares': shares}).execute().data:
        raise S._busy({})               # something changed it just now: it lists next week
    row.update(status='listed', closed_week=week, state=done, outcome=outcome, offers=[])

    # It's listed. Nothing below can undo that, or stop the week.
    from app.game import story
    for fn in (lambda: story.mutate(uid, lambda d: d.update(went_public=str(row['id']))),    # (moments.py: it didn't fail)
               lambda: S._badge(uid, 'listed', name, week), lambda: S._drop_questions(uid),
               lambda: S._record(uid, row, {**outcome, 'you_got': round(mine, 2)}),
               lambda: S._text(uid, f"{ICON} {head} Your shares are worth {S.fmt(mine)}. A new boss runs it from here, and you can start "
                                    f"selling in {OPENS.days} days.", week, push=True),
               lambda: S._net_worth(uid),
               lambda: backers._later('listed', _named(row), shares, head)):
        try:
            fn()
        except Exception as e:
            logger.error(f"After {row['id']} listed: {e}", exc_info=True)
    return outcome


def _tell_listed(row, shares, head):
    from app.game import backers
    me = str(row['founder_id'])
    holders = {x['user_id'] for x in shares} - {me}
    title, can_sell = f"{ICON} {row['name']} is public", {x['user_id'] for x in shares if x['locked_price'] is None} - {me}
    backers._tell(can_sell, title, f"{head} You can sell your shares in {OPENS.days} days.", related=me, company=row['id'])
    for u in holders - can_sell:        # all of theirs reached the limit on the first day: there's nothing for them to do
        most = sum(x['most'] for x in shares if x['user_id'] == u)
        backers._tell(u, title, f"{head} Your shares hit their limit, so they'll be sold for you for ${most:,.0f} in {OPENS.days} days.", related=me, company=row['id'])
    fans = {str(f['follower_id']) for f in every_row(lambda: supabase.table('user_follows').select('follower_id').eq('following_id', me).order('id'))}
    backers._tell(fans - holders - {me}, f"{ICON} {backers._name(me)} took {row['name']} public", head, related=me, push=False, company=row['id'])
    for u in holders:
        S._net_worth(u)


# --- holding and selling ------------------------------------------------------------------------------------

def _worth(h, price):
    """What a holding would pay today, all of it: never more than its limit."""
    v = float(h['shares']) * float(h.get('locked_price') or price)
    return min(v, float(h['most']) - float(h['paid'])) if h.get('most') is not None else v


def _counts(h, l, now):
    """What it counts for in net worth. Until it can be sold: half for the founder, never more than was put in for a backer."""
    v = _worth(h, l['price'])
    if now >= _when(l['opens_at']):
        return v
    return min(v, float(h['put_in'])) if h.get('pledge_id') else v * .5


def _mine(uid, statuses=('held',)):
    """[(holding, its listing)] of this player."""
    hs = supabase.table('startup_shares').select('*').eq('user_id', str(uid)).in_('status', list(statuses)).order('created_at', desc=True).limit(60).execute().data or []
    if not hs:
        return []
    ls = {str(l['id']): l for l in supabase.table('startup_listings').select('*').in_('id', list({str(h['listing_id']) for h in hs})).execute().data or []}
    return [(h, ls[str(h['listing_id'])]) for h in hs if str(h['listing_id']) in ls]


def values(uid):
    """For net worth: (their shares in companies they founded, their shares in others'). A failed read counts as nothing."""
    try:
        now, out = _now(), [0.0, 0.0]
        for h, l in _mine(uid):
            out[bool(h.get('pledge_id'))] += _counts(h, l, now)
        return tuple(out)
    except Exception as e:
        logger.warning(f'Shares of {uid} not counted: {e}')
        return 0.0, 0.0


def _founder_now(h, l, now):
    """(shares the founder can sell now, when the next quarter opens if they're out)."""
    since = now - _when(l['opens_at'])
    if since < timedelta(0):
        return 0.0, l['opens_at']
    n = since // QUARTER_WEEK
    sold = float(h['week_sold']) if int(h['week_no']) == n else 0.0
    can = min(float(h['shares']), max(0.0, round(float(h['granted']) / 4 - sold, 6)))
    if can < CRUMB <= float(h['shares']):       # (what rounding leaves of a quarter isn't worth a button)
        can = 0.0
    after = (_when(l['opens_at']) + (n + 1) * QUARTER_WEEK).isoformat()
    return can, after if can < float(h['shares']) else None


def holding_view(h, l, now=None):
    now = now or _now()
    founder = not h.get('pledge_id')
    price = float(h.get('locked_price') or l['price'])
    worth, paid, put = _worth(h, l['price']), float(h['paid']), float(h['put_in'])
    is_open = l['status'] == 'open' and h['status'] == 'held' and now >= _when(l['opens_at'])
    can, later = _founder_now(h, l, now) if founder else (float(h['shares']) if is_open else 0.0, None if is_open else l['opens_at'])
    return {'id': h['id'], 'listing_id': l['id'], 'startup_id': l['startup_id'], 'name': l['company'].get('name') or 'the startup', 'emoji': l['company'].get('emoji') or '🚀',
            'role': 'founder' if founder else 'backer', 'status': h['status'], 'shares': float(h['shares']), 'price': price, 'worth': round(worth, 2),
            'put_in': put, 'paid': paid, 'times': round((worth + paid) / put, 2) if put and not founder else None,
            'most': None if h.get('most') is None else float(h['most']), 'at_limit': h.get('locked_price') is not None,
            'can_sell': is_open and can > 0, 'sell_now': round(min(can * price, worth), 2) if is_open else 0.0, 'opens_at': l['opens_at'],
            'next_sell_at': later if h['status'] == 'held' else None, 'ends_at': l['ends_at'], 'listing_price': float(l['listing_price']),
            'day_price': float(l['price'])}


def my_shares(uid, role=None):
    """What they hold now, as the app shows it. Empty if it can't be read: the rest of the screen still opens."""
    try:
        out = [holding_view(h, l) for h, l in _mine(uid)]
        return [x for x in out if not role or x['role'] == role]
    except Exception as e:
        logger.warning(f'Shares of {uid} not read: {e}')
        return []


def by_pledge(pledge_ids):
    """{pledge id: holding view}, for the list of startups someone backed."""
    if not pledge_ids:
        return {}
    hs = supabase.table('startup_shares').select('*').in_('pledge_id', [str(i) for i in pledge_ids]).execute().data or []
    ls = {str(l['id']): l for l in (supabase.table('startup_listings').select('*').in_('id', list({str(h['listing_id']) for h in hs})).execute().data or [])} if hs else {}
    return {str(h['pledge_id']): holding_view(h, ls[str(h['listing_id'])]) for h in hs if str(h['listing_id']) in ls}


def page(startup_id):
    """A listed company's price, for its page: the same for everyone."""
    l = (supabase.table('startup_listings').select('*').eq('startup_id', str(startup_id)).limit(1).execute().data or [None])[0]
    if not l:
        return None
    days = supabase.table('startup_listing_prices').select('day, price, news').eq('listing_id', l['id']).order('day').limit(100).execute().data or []
    price, start = float(l['price']), float(l['listing_price'])
    before = float(days[-2]['price']) if len(days) > 1 else start
    return {'id': l['id'], 'status': l['status'], 'price': price, 'listing_price': start, 'first_price': float(l['first_price']),
            'value': round(price * E.LISTING_SHARES, 2), 'day_move': round(price / before - 1, 4), 'move': round(price / start - 1, 4),
            'listed_at': l['listed_at'], 'opens_at': l['opens_at'], 'ends_at': l['ends_at'], 'next_price_at': l['next_price_at'] if l['status'] == 'open' else None,
            'chart': [{'day': int(d['day']), 'price': float(d['price'])} for d in days],
            'news': [{'day': int(d['day']), 'text': NEWS[d['news']]} for d in days[::-1] if d.get('news') in NEWS][:5]}


SAY = {'SHARES_GONE': ('SHARES_GONE', "You don't have those shares any more.", 404), 'TOO_EARLY': ('TOO_EARLY', "Shares can't be sold yet.", 409),
       'PRICE_CHANGED': ('PRICE_CHANGED', 'The price has just changed. Take a look and try again.', 409),
       'SHARES_CHANGED': ('SHARES_CHANGED', 'You just sold some of these. Take a look at what you have now.', 409),
       'BAD_SHARES': ('BAD_SHARES', 'Pick how much to sell.', 400),
       'QUARTER_SOLD': ('QUARTER_SOLD', "You've sold the most a founder can this week: a quarter of your shares.", 409)}


def _rpc_sell(h, shares, price, reason, all_=False):
    """What was paid. Python's numbers are rounded to what the database keeps, so the two always agree."""
    try:
        return float(supabase.rpc('startup_share_sell', {
            'p_share': h['id'], 'p_user': str(h['user_id']), 'p_shares': shares, 'p_price': price, 'p_held': h['shares'], 'p_reason': reason,
            'p_all': all_}).execute().data or 0)
    except Exception as e:
        for key, (code, message, status) in SAY.items():
            if key in str(e):
                raise StartupError(code, message, status)
        raise


def _tax(paid):
    """As when a founder sells the whole company: a note, nothing is taken (STARTUP_SPEC.md 14.7)."""
    return f" Set aside for tax ~{S.fmt(paid * float(S.TAX_RATE))}."


def sell(uid, share_id, part, price, held):
    """Sell part (0.25, 0.5 or 1) of what can be sold now, at the price on their screen. held: the shares on their screen."""
    uid = str(uid)
    try:
        part, price, held = float(part), float(price), float(held)
    except (TypeError, ValueError):
        raise StartupError('BAD_SHARES', 'Pick how much to sell.')
    if part not in (.25, .5, 1.0):
        raise StartupError('BAD_SHARES', 'Pick how much to sell.')
    found = next(((h, l) for h, l in _mine(uid) if str(h['id']) == str(share_id)), None)
    if not found:
        raise StartupError(*SAY['SHARES_GONE'])
    h, l = found
    now, v = _now(), holding_view(*found)
    if now < _when(l['opens_at']):
        raise StartupError(*SAY['TOO_EARLY'])
    if abs(v['price'] - price) > 1e-6:
        raise StartupError(*SAY['PRICE_CHANGED'], data={'holding': v})
    if abs(v['shares'] - held) > 1e-6:
        raise StartupError(*SAY['SHARES_CHANGED'], data={'holding': v})
    can = _founder_now(h, l, now)[0] if v['role'] == 'founder' else v['shares']
    if can <= 0:
        raise StartupError(*SAY['QUARTER_SOLD'])
    n = h['shares'] if part == 1 and can >= v['shares'] - CRUMB else round(can * part, 6)
    if float(n) <= 0:
        raise StartupError(*SAY['BAD_SHARES'])
    paid = _rpc_sell(h, n, h.get('locked_price') or l['price'], f"Shares in {v['name']}")
    S._net_worth(uid)
    return {'said': f"Sold. ${paid:,.0f} is in your account.{_tax(paid) if v['role'] == 'founder' else ''}", 'paid': paid, 'shares': my_shares(uid)}


def new_life(uid):
    """A new life keeps nothing from the old one, and nobody else gets it. Raises if that can't be done: the new life waits,
    or it would start with the old one's money."""
    for left in (2, 1, 0):
        try:
            supabase.rpc('startup_shares_leave', {'p_user': str(uid)}).execute()
            return
        except Exception:
            if not left:
                raise
            time.sleep(.3)


# --- every 15 minutes -----------------------------------------------------------------------------------------

def tick():
    """A new price each day, a message when shares can be sold, holdings at their limit paid, and the last day. Each company
    stands alone: one failing never holds up the rest."""
    did = {'priced': 0, 'opened': 0, 'paid': 0, 'ended': 0}
    for l in supabase.table('startup_listings').select('*').eq('status', 'open').order('listed_at').limit(500).execute().data or []:
        try:
            _tick(l, did)
        except Exception as e:
            logger.error(f"Listing {l.get('id')}: {e}", exc_info=True)
    return did


def _held(l):
    out, size = [], 500
    while True:
        got = supabase.table('startup_shares').select('*').eq('listing_id', l['id']).eq('status', 'held').order('id') \
            .range(len(out), len(out) + size - 1).execute().data or []
        out += got
        if len(got) < size:
            return out


def _lock_full(l, price):
    """Holdings that reach their limit at the next price keep it, even if a later one is lower. Done before that price is
    saved: if any of it fails, the day is tried again (with the same price), so nobody can miss theirs. Returns them."""
    out = []
    for _ in range(4):
        full = [h for h in _held(l) if h.get('most') is not None and h.get('locked_price') is None
                and float(h['paid']) + float(h['shares']) * price >= float(h['most'])]
        if not full:
            return out
        for h in full:                  # (they may be selling right now: then it's looked at again)
            keep = round((float(h['most']) - float(h['paid'])) / price, 6)
            out += supabase.table('startup_shares').update({'locked_price': price, 'shares': keep}).eq('id', h['id']).eq('status', 'held') \
                .eq('shares', h['shares']).execute().data or []
    raise RuntimeError(f"Shares of listing {l['id']} keep changing")


def _next_day(l):
    """The next day's price, once: its dice are the listing's own, so a second try gives the same one. Returns the holdings
    that reached their limit, or None if another pass has this day."""
    day = int(l['day']) + 1
    price, growth, climate, news = E.next_share_price(S._rng(l['id'], day, 'price'), day, float(l['price']), float(l['growth']), l['climate'])
    full = _lock_full(l, price)
    supabase.table('startup_listing_prices').upsert({'listing_id': l['id'], 'day': day, 'price': price, 'news': news}, on_conflict='listing_id,day').execute()
    got = supabase.table('startup_listings').update({
        'day': day, 'price': price, 'growth': growth, 'climate': climate, 'next_price_at': (_when(l['next_price_at']) + DAY).isoformat()}) \
        .eq('id', l['id']).eq('day', l['day']).execute().data
    if not got:
        return None
    l.update(got[0])
    return full


def _tick(l, did):
    from app.game import backers
    now, moved, name = _now(), False, l['company'].get('name') or 'the startup'
    while _when(l['next_price_at']) <= now and int(l['day']) < DAYS:
        full = _next_day(l)
        if full is None:
            return                      # another pass has it
        moved = True
        for h in full:
            if now < _when(l['opens_at']):
                backers._tell(str(h['user_id']), f'{ICON} Your shares in {name} hit their limit',
                              f"They'll be sold for ${float(h['most']) - float(h['paid']):,.0f} as soon as shares can be sold.", related=l['founder_id'], company=l['startup_id'])
    did['priced'] += moved
    opened = now >= _when(l['opens_at']) and not l.get('opened_at')
    over = now >= _when(l['ends_at'])
    if not (moved or opened or over) and now < _when(l['opens_at']):
        return
    held = _held(l)
    due = [h for h in held if over or h.get('locked_price') is not None] if now >= _when(l['opens_at']) else []
    gone, failed = set(), False
    for h in due:
        before = float(h['paid'])
        try:
            paid = _rpc_sell(h, h['shares'], h.get('locked_price') or l['price'], f'Shares in {name}', all_=True)
        except StartupError as e:           # sold in between, or they're selling right now: the next pass looks again
            failed = failed or e.code != 'SHARES_GONE'
            continue
        except Exception as e:              # one player's payout never holds up the others'
            logger.error(f"Shares {h['id']} not paid yet: {e}", exc_info=True)
            failed = True
            continue
        gone.add(h['id'])
        did['paid'] += 1
        S._net_worth(h['user_id'])
        total = before + paid
        put = f"You put in ${float(h['put_in']):,.0f} and got ${total:,.0f} in all." if h.get('pledge_id') else f'You got ${total:,.0f} for your shares in all.{_tax(paid)}'
        backers._tell(str(h['user_id']), f'{ICON} Your shares in {name} were sold',
                      (f'They hit their limit. {put}' if h.get('locked_price') is not None else f'A larger company bought {name}. {put}'),
                      related=l['founder_id'], mine=not h.get('pledge_id'), company=l['startup_id'])
    if over:
        if not failed:
            supabase.table('startup_listings').update({'status': 'ended'}).eq('id', l['id']).execute()
            did['ended'] += 1
        return
    rest = [h for h in held if h['id'] not in gone]
    if opened and supabase.table('startup_listings').update({'opened_at': now.isoformat()}).eq('id', l['id']).is_('opened_at', 'null').execute().data:
        did['opened'] += 1
        end = f"You have until day {DAYS}: then a larger company buys what's left."
        backers._tell({str(h['user_id']) for h in rest if h.get('pledge_id')}, f'{ICON} You can sell your shares in {name}',
                      f"They're at ${float(l['price']):,.2f} each. {end}", related=l['founder_id'], company=l['startup_id'])
        backers._tell({str(h['user_id']) for h in rest if not h.get('pledge_id')}, f'{ICON} You can sell your shares in {name}',
                      f"Up to a quarter of them each week. {end}", mine=True)
    if moved or opened:
        for u in {str(h['user_id']) for h in rest}:
            S._net_worth(u)
