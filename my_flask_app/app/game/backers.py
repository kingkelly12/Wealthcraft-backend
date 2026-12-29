"""
Backer rounds: players putting money into each other's startups (docs/STARTUP_SPEC.md section 13.6).

A founder opens a round: a goal, a ready-made pitch, and who can see it (everyone, or only the friends they ask). It
runs for 3 real days, because every player's game weeks move at their own pace. At half its goal or more it lands: the
money goes into the company and its backers own a share. Otherwise everyone gets their money back.

What keeps it fair (second accounts can't be ruled out, so they're made not worth having):
* the game sets the price from the company's own progress (E.backer_price); backers' money never moves it, and never
  counts toward the founder's net worth;
* no one puts in more than a quarter of a goal, or 10% of their net worth in one company; new accounts can't at all;
* not while the two owe each other money, and not if one has just backed the other;
* once backed, the founder's salary stays normal, and at the end backers are paid before the founder;
* no round while a sale, an offer or a term sheet is on the table, and none of those arrive while one is open.

A backer gets their money back first at a sale, or their share of it if that's more, up to 100 times what they put in (5 in rounds
opened before that changed: each round keeps the cap it opened with).

Money: startup_pledge and startup_pledge_settle (supabase/migrations/20270109000000_backer_rounds.sql) move the wallet
and the record in one step. Everything after that can be repeated safely: tick() finishes whatever was interrupted.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone

from app import supabase
from app.game import startup as S
from app.game import startup_engine as E
from app.game.startup import StartupError
from app.utils.perf import every_row, parallel

logger = logging.getLogger(__name__)

ROUND_DAYS = 3
OPENING = timedelta(minutes=10)     # the company is marked just before its round is saved: until then, no round isn't news
GAP_WEEKS = 26              # game weeks between one company's rounds...
MOST_ROUNDS = 3             # ...and how many it can have
FIRST_WEEKS = 4             # a company this young has nothing to show yet...
FIRST_SCORE = 10            # ...and neither has one with next to no product (before launch)
LANDS_AT = .5               # of the goal
MOST_OF_GOAL = .25          # one person's part of a goal
MOST_OF_WORTH = .10         # of a backer's net worth, in one company
SMALLEST = 100
ACCOUNT_DAYS = 14
PLAYED_WEEKS = 52
FRIEND_DAYS = 14            # a game year: "you back me, I back you" waits this long
ASKS_A_DAY = 3
NAMED = 3                   # backers named on a round's card
REST_HOURS = 24             # between opening one round and the next, so calling one off can't be used to ping everyone again
IDLE_DAYS, WARN_DAYS = 60, 53
STUCK_SECONDS = 120         # a round someone started finishing and didn't: finished by the next pass
GOALS = {'build': (2500, 5000, 15000, 40000), 'fit': (2500, 5000, 15000, 40000), 'grow': (5000, 15000, 40000, 100000),
         'scale': (40000, 100000, 250000), 'lead': (40000, 100000, 250000)}

# The pitch is picked, never typed: nobody can promise what isn't true, and there's nothing to moderate.
PITCHES = {
    'problem': "I know this problem inside out, and nobody solves it well.",
    'customers': "I talk to my customers every week. They tell me what to build.",
    'build': "Your money goes into the product: more people building it, sooner.",
    'sell': "People like it. Your money helps more of them find it.",
    'long': "I'm in this for the long run. No quick sale.",
    'big': "It's a big swing. If it works, it really works.",
}

FAILED = {
    'short': "It didn't reach half its goal",
    'gone': 'The company closed or was sold',
    'cancelled': 'The founder called it off',
    'crunch': 'The company ran out of money',
    'sale': 'Someone offered to buy the company',
    'life': "The founder's life ended",
}


def _now():
    return datetime.now(timezone.utc)


def _iso(d):
    return d.isoformat()


def _when(v):
    d = datetime.fromisoformat(str(v).replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _one(table, id_):
    rows = supabase.table(table).select('*').eq('id', str(id_)).limit(1).execute().data
    return rows[0] if rows else None


def _people(ids):
    ids = list({str(i) for i in ids if i})
    if not ids:
        return {}
    rows = []
    for i in range(0, len(ids), 100):        # (they go in the address of the request: too many at once wouldn't fit)
        rows += supabase.table('profiles').select('user_id, username, profile_picture_url').in_('user_id', ids[i:i + 100]).execute().data or []
    return {str(r['user_id']): {'user_id': str(r['user_id']), 'username': r.get('username'),
                                'profile_picture_url': r.get('profile_picture_url')} for r in rows}


def _name(uid):
    return (_people([uid]).get(str(uid)) or {}).get('username') or 'A player'


def _company(r):
    c = r.get('company') or {}
    return c.get('name') or 'the startup', c.get('emoji') or '🚀'


def _cap(r):
    """The most this round pays, for each $1: what it was when the round opened."""
    return float((r.get('company') or {}).get('cap') or E.FIRST_BACKER_CAP)


def _odds(r):
    return (E.BACKER_ODDS if _cap(r) == E.BACKER_CAP else E.FIRST_BACKER_ODDS)[r['stage']]


def _tell(uids, title, body, raise_id=None, related=None, push=True, mine=False, company=None):
    """A line in their notifications (and a push). It opens the round in Investments, your own Startup screen, or (company:
    its id) that company's page."""
    uids = list({str(u) for u in ([uids] if isinstance(uids, str) else uids) if u})
    if not uids:
        return
    kind = 'discover_startup' if mine else 'startup_raise'
    screen = '/startup' if mine else f'/company?id={company}' if company else f'/(tabs)/investments?category=startups{f"&raise={raise_id}" if raise_id else ""}'
    try:
        supabase.table('notifications').insert([{
            'user_id': u, 'type': kind, 'title': title, 'message': body, 'read': False,
            'related_user_id': str(related) if related else None, 'asset_id': str(raise_id or company) if raise_id or company else None,
        } for u in uids]).execute()
    except Exception as e:
        logger.warning(f'Backer notification not saved: {e}')
    if not push:
        return
    try:
        from app.services.push_notification_service import ExpoPushService
        ExpoPushService.send_notifications_to_users(
            supabase_client=supabase, notification_type=kind,
            user_notifications=[{'user_id': u, 'title': title, 'body': body, 'data': {'type': kind, 'screen': screen}} for u in uids])
    except Exception as e:
        logger.warning(f'Backer push failed: {e}')


def _later(name, *args):
    from app.utils.after_reply import later
    later(name, *args)


# --- what the rest of the game asks ------------------------------------------------------------------

def stakes_value(uid):
    """For net worth: what they have in other players' startups, listed ones included."""
    from app.game import listing
    return sum(parallel(lambda: pledged_value(uid), lambda: listing.values(uid)[1]))


def pledged_value(uid):
    """Money set aside in open rounds, and stakes at what they'd be worth, never more than was put in."""
    try:
        rows = supabase.table('startup_pledges').select('raise_id, amount, status').eq('user_id', str(uid)) \
            .in_('status', ['held', 'invested']).execute().data or []
        if not rows:
            return 0.0
        ids = list({str(r['raise_id']) for r in rows if r['status'] == 'invested'})
        marks = {str(r['id']): float(r.get('mark') or 0) for r in
                 (supabase.table('startup_raises').select('id, mark').in_('id', ids).execute().data or [])} if ids else {}
        return sum(float(r['amount']) * (1.0 if r['status'] == 'held' else marks.get(str(r['raise_id']), 0.0)) for r in rows)
    except Exception as e:
        logger.warning(f'Startup stakes of {uid} not counted: {e}')
        return 0.0


def tied(a, b):
    """The name of the startup one of these two has money in and the other runs, or None: no loans between them."""
    rows = supabase.table('startup_pledges').select('raise_id, founder_id, user_id') \
        .in_('user_id', [str(a), str(b)]).in_('founder_id', [str(a), str(b)]).in_('status', ['held', 'invested']).limit(1).execute().data
    if not rows:
        return None
    r = _one('startup_raises', rows[0]['raise_id'])
    return _company(r or {})[0]


# --- opening a round ------------------------------------------------------------------------------------

def _why_not_open(row):
    """Why this company can't open a round now, or None."""
    s = row['state']
    week = int(s.get('week') or row['founded_week'])
    if S.round_open(s):
        return "You're already raising from players."
    if s.get('ipo'):
        return "You're going public. Nobody new can come in just before that."
    if s.get('closing') or any(o['kind'] != 'term_sheet' for o in row.get('offers') or []):
        return 'Someone wants to buy the company. Answer them first.'
    if s.get('raising') or any(o['kind'] == 'term_sheet' for o in row.get('offers') or []):
        return "You're raising from investors. Finish that first."
    if s.get('crunch'):
        return "The company can't pay its team. Sort that out first."
    if int(s.get('age_weeks') or 0) < FIRST_WEEKS:
        return f"Run it for {FIRST_WEEKS} weeks first, so backers have something to look at."
    if s['stage'] == 'build' and round(float(s['quality'])) < FIRST_SCORE:
        return f"Build a bit more first: your product score needs to be {FIRST_SCORE}, and it's {round(float(s['quality']))}."
    done = E.backer_holders(row.get('holders') or [])
    if len(done) >= MOST_ROUNDS:
        return f"You've raised from players {MOST_ROUNDS} times. That's the most."
    last = s.get('last_backers_week')
    if last is not None and week - int(last) < GAP_WEEKS:
        left = GAP_WEEKS - (week - int(last))
        return f"You raised from players recently. You can again in {left} game week{'' if left == 1 else 's'}."
    return None


def _too_soon(uid):
    last = supabase.table('startup_raises').select('opened_at').eq('founder_id', str(uid)) \
        .gte('opened_at', _iso(_now() - timedelta(hours=REST_HOURS))).limit(1).execute().data
    return 'You opened a round in the last day. Try again tomorrow.' if last else None


def offer_terms(row):
    """What a founder can ask for today: {price, goals: [{goal, share}]}. share: what they'd give up if it fills."""
    price = E.backer_price(row['state'], S._power(row))
    return {'price': price, 'goals': [{'goal': g, 'share': round(g / (price + g), 4)} for g in GOALS[row['state']['stage']]]}


def founder_view(uid, row):
    """The Startup screen's part: can they raise, at what price, and the round that's open."""
    s = row['state']
    ref = s.get('backer_round')
    out = {'open': None, 'why_not': _why_not_open(row), **offer_terms(row), 'days': ROUND_DAYS, 'asks_a_day': ASKS_A_DAY,
           'most_back': E.BACKER_CAP,
           'pitches': [{'key': k, 'text': t} for k, t in PITCHES.items()],
           'rounds': [{'raised': h['invested'], 'backers': h.get('backers'), 'share': round(h['share'], 4), 'week': h.get('week')}
                      for h in E.backer_holders(row.get('holders') or [])]}
    if not ref:
        out['why_not'] = out['why_not'] or _too_soon(uid)
        return out
    r, pledges, asked = parallel(
        lambda: _one('startup_raises', ref['id']), lambda: _pledges([ref['id']]),
        lambda: supabase.table('startup_asks').select('user_id, declined').eq('raise_id', ref['id']).execute().data or [])
    if not r and _now() < _when(ref['until']) - timedelta(days=ROUND_DAYS) + OPENING:
        return {**out, 'why_not': 'Your round is opening. Take another look in a moment.'}      # (never forget it here)
    if not r or r['status'] not in ('open', 'closing'):
        _unmark(uid, ref['id'])         # it ended while the company was busy
        rest = {k: v for k, v in s.items() if k != 'backer_round'}
        return {**out, 'why_not': _why_not_open({**row, 'state': rest}) or _too_soon(uid)}
    names = _people([p['user_id'] for p in pledges])
    out['open'] = {**_round(r), 'backers': [{**names.get(str(p['user_id']), {}), 'amount': float(p['amount'])} for p in pledges],
                   'asked': [str(a['user_id']) for a in asked]}
    return out


def _pledges(raise_ids, statuses=('held', 'invested')):
    if not raise_ids:
        return []
    return supabase.table('startup_pledges').select('*').in_('raise_id', [str(i) for i in raise_ids]) \
        .in_('status', list(statuses)).order('created_at').execute().data or []


def _round(r):
    return {'id': r['id'], 'goal': float(r['goal']), 'raised': float(r['raised']), 'lands_at': round(float(r['goal']) * LANDS_AT, 2),
            'price': float(r['price']), 'closes_at': r['closes_at'], 'pitch': PITCHES.get(r.get('pitch')) or '', 'public': bool(r.get('public'))}


def open_round(uid, goal, pitch, public=True, ask=None):
    uid = str(uid)
    row = S._need(uid)
    why = _why_not_open(row)
    if why:
        raise StartupError('CANT_RAISE', why, 409)
    s = row['state']
    try:
        goal = int(goal)
    except (TypeError, ValueError):
        goal = 0
    if goal not in GOALS[s['stage']]:
        raise StartupError('BAD_GOAL', 'Pick one of the goals.')
    if pitch not in PITCHES:
        raise StartupError('BAD_PITCH', 'Pick what to say.')
    ask = _ask_list(uid, row, ask)
    if not public and not ask:
        raise StartupError('NOBODY', 'Pick who to ask, or post it to everyone.')
    soon, over, done = parallel(lambda: _too_soon(uid), lambda: _life_over(row), lambda: _life_done(uid))
    if over or done:
        raise StartupError('LIFE_OVER', 'This life is over. Start a new one first.', 409)
    if soon:
        raise StartupError('TOO_SOON', soon, 409)
    now = _now()
    r = {'id': str(uuid.uuid4()), 'startup_id': row['id'], 'founder_id': uid, 'stage': s['stage'],
         'company': {'name': row['name'], 'emoji': E.SECTORS[row['sector']]['emoji'], 'cap': E.BACKER_CAP}, 'price': offer_terms(row)['price'], 'goal': goal,
         'raised': 0, 'pitch': pitch, 'public': bool(public), 'status': 'open', 'mark': 1,
         'opened_at': _iso(now), 'closes_at': _iso(now + timedelta(days=ROUND_DAYS))}
    s['backer_round'] = {'id': r['id'], 'until': r['closes_at']}
    # The company first: if it's busy, nothing was opened. (A mark with no round behind it runs out by itself.)
    S._save(row, state=s)
    try:
        supabase.table('startup_raises').insert(r).execute()
    except Exception as e:
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            _unmark(uid, r['id'])
            raise StartupError('CANT_RAISE', "You're already raising from players.", 409)
        if not _one('startup_raises', r['id']):         # (it may have been saved, with only the answer lost)
            _unmark(uid, r['id'])
            raise
    _send_asks(r, ask)
    _later('round_opened', r, ask)
    return {'said': f"Your round is open for {ROUND_DAYS} days.", **S.view(uid)}


def _announce(r, asked=()):
    """People who asked to be told get a push. Followers and squadmates see it in their notifications."""
    if not r['public']:
        return
    me, (name, emoji) = str(r['founder_id']), _company(r)
    who = _name(me)
    skip = {me, *(str(a) for a in asked)}
    watching = {str(w['user_id']) for w in every_row(
        lambda: supabase.table('startup_watchers').select('user_id').eq('startup_id', r['startup_id']).order('user_id'))} - skip
    around = {str(f['follower_id']) for f in every_row(lambda: supabase.table('user_follows').select('follower_id').eq('following_id', me).order('id'))}
    sq = supabase.table('squad_members').select('squad_id').eq('user_id', me).limit(1).execute().data
    if sq:
        around |= {str(m['user_id']) for m in supabase.table('squad_members').select('user_id').eq('squad_id', sq[0]['squad_id']).execute().data or []}
    title = f'{emoji} {who} is raising money for {name}'
    body = f"The goal is ${float(r['goal']):,.0f}. The round is open for {ROUND_DAYS} days."
    _tell(watching, title, body, r['id'], related=me)
    _tell(around - watching - skip, title, body, r['id'], related=me, push=False)


def _unmark(uid, raise_id):
    """The round is over: offers and term sheets can come again. The mark runs out by itself if this can't be saved."""
    for _ in range(3):
        try:
            row = S.current(uid)
            if not row or (row['state'].get('backer_round') or {}).get('id') != raise_id:
                return
            S._save(row, state={k: v for k, v in row['state'].items() if k != 'backer_round'})
            return
        except StartupError:
            continue
        except Exception as e:
            logger.warning(f'Round {raise_id} is still marked open on the company: {e}')
            return


def cancel_round(uid):
    row = S._need(uid)
    ref = row['state'].get('backer_round')
    r = _one('startup_raises', ref['id']) if ref else None
    if not r or r['status'] != 'open':
        raise StartupError('NO_ROUND', "You aren't raising from players.", 404)
    if not _claim(r):
        raise StartupError('BUSY', 'The round is closing right now. Take another look in a moment.', 409)
    _set_why(r, 'cancelled')
    _later('round_failed', r, 'cancelled')       # (tick() finishes it if this stops halfway)
    return {'said': 'You called it off. Everyone gets their money back.', **S.view(uid)}


# --- asking friends --------------------------------------------------------------------------------------

def _ask_list(uid, row, ids):
    """The friends who can be asked today, or an error that says why not."""
    ids = list(dict.fromkeys(str(i) for i in (ids if isinstance(ids, list) else []) if i))
    if not ids:
        return []
    from app.game import economy
    if not set(ids) <= economy.friend_ids(uid):
        raise StartupError('NOT_FRIENDS', 'You can only ask friends, squadmates or your roommate.', 403)
    today = supabase.table('startup_asks').select('id').eq('founder_id', str(uid)) \
        .gte('created_at', _iso(_now() - timedelta(days=1))).execute().data or []
    if len(today) + len(ids) > ASKS_A_DAY:
        left = ASKS_A_DAY - len(today)
        raise StartupError('TOO_MANY', f'You can ask {ASKS_A_DAY} people a day' + (f': {left} more today.' if left > 0 else '. Try again tomorrow.'))
    no = supabase.table('startup_asks').select('user_id').eq('startup_id', row['id']).eq('declined', True).in_('user_id', ids).execute().data
    if no:
        raise StartupError('SAID_NO', f"{_name(no[0]['user_id'])} already said no to this company.", 409)
    return ids


def _send_asks(r, ids):
    if not ids:
        return
    me, (name, emoji) = str(r['founder_id']), _company(r)
    supabase.table('startup_asks').insert([{'raise_id': r['id'], 'startup_id': r['startup_id'], 'founder_id': me, 'user_id': u,
                                            'declined': False, 'created_at': _iso(_now())} for u in ids]).execute()
    who = _name(me)
    _later('backers_tell', ids, f'{emoji} {who} asked you to back {name}',
           f"The goal is ${float(r['goal']):,.0f}. Take a look and decide. It's fine to say no.", r['id'], me)


def ask_friends(uid, ids):
    row = S._need(uid)
    ref = row['state'].get('backer_round')
    r = _one('startup_raises', ref['id']) if ref else None
    if not r or r['status'] != 'open' or _when(r['closes_at']) <= _now():
        raise StartupError('NO_ROUND', 'Open a round first.', 404)
    ids = _ask_list(uid, row, ids)
    if not ids:
        raise StartupError('NOBODY', 'Pick who to ask.')
    if supabase.table('startup_asks').select('id').eq('raise_id', r['id']).in_('user_id', ids).limit(1).execute().data:
        raise StartupError('ASKED', 'You already asked them. Wait for an answer.', 409)
    _send_asks(r, ids)
    return {'said': 'Asked. They got a notification.', **S.view(uid)}


def decline(uid, raise_id):
    done = supabase.table('startup_asks').update({'declined': True}).eq('raise_id', str(raise_id)).eq('user_id', str(uid)).execute().data
    if not done:
        raise StartupError('NOT_FOUND', 'That request is gone.', 404)
    return market(uid)


# --- backing ---------------------------------------------------------------------------------------------

def _is_done(lives, week, sanity):
    """Is this player between lives, burned out, or at the end of a long life?"""
    from app.game import life as life_mod
    now = next((x for x in lives if x.get('is_current')), None)
    return bool((lives and not now) or (sanity is not None and float(sanity) <= 0) or (
        now and life_mod.age_at(week, int(now.get('start_age') or life_mod.DEFAULT_START_AGE))['years'] >= life_mod.MAX_AGE))


def _lives(uid):
    return supabase.table('player_lives').select('is_current, start_age, summary').eq('user_id', str(uid)).execute().data or []


def _life_done(uid):
    lives, week, p = parallel(lambda: _lives(uid), lambda: S._clock_week(uid), lambda: (
        supabase.table('profiles').select('sanity').eq('user_id', str(uid)).limit(1).execute().data or [{}])[0])
    return _is_done(lives, week, p.get('sanity'))


def _standing(uid):
    """What doesn't depend on the company: {worth, cash, why}. why: this player can't back anyone (yet)."""
    uid = str(uid)
    p, cash, week, lives = parallel(
        lambda: (supabase.table('profiles').select('created_at, net_worth, sanity').eq('user_id', uid).limit(1).execute().data or [{}])[0],
        lambda: float(S.BalanceService.get_current_balance(uid)),
        lambda: S._clock_week(uid),
        lambda: _lives(uid))
    out = {'worth': float(p.get('net_worth') or 0), 'cash': cash, 'why': None}
    # A life that's over is about to lose everything it has: it can't hand it to a friend's company first.
    if _is_done(lives, week, p.get('sanity')):
        out['why'] = 'This life is over. Start a new one to back startups.'
        return out
    days = (_now() - _when(p['created_at'])).days if p.get('created_at') else 0
    if days < ACCOUNT_DAYS:
        left = ACCOUNT_DAYS - days
        out['why'] = f"You can back startups once your account is {ACCOUNT_DAYS} days old: {left} more day{'' if left == 1 else 's'}."
        return out
    played = week - 1 + sum(int((x.get('summary') or {}).get('weeks_lived') or 0) for x in lives if not x.get('is_current'))
    if played < PLAYED_WEEKS:
        left = PLAYED_WEEKS - played
        out['why'] = f"You can back startups after a game year: {left} more week{'' if left == 1 else 's'} to play."
    return out


def _ties(uid):
    """Everyone this player can't back, and why: {their id: reason}. Read once, for a whole list of rounds."""
    uid = str(uid)
    loans = lambda side: supabase.table('p2p_loans').select('lender_id, borrower_id, offered_to').eq(side, uid) \
        .in_('status', ['active', 'requested', 'pending']).execute().data or []
    lent, owed, offered, back = parallel(
        lambda: loans('lender_id'), lambda: loans('borrower_id'), lambda: loans('offered_to'),
        lambda: supabase.table('startup_pledges').select('user_id, status, created_at').eq('founder_id', uid).execute().data or [])
    out, since = {}, _now() - timedelta(days=FRIEND_DAYS)
    for b in back:
        if b['status'] in ('held', 'invested') or (b['status'] in ('listed', 'paid') and _when(b['created_at']) > since):
            out[str(b['user_id'])] = 'They backed your startup, so you can\'t back theirs. No "I back you, you back me".'
    for r in lent + owed + offered:
        pair = {str(r['lender_id']), str(r.get('borrower_id') or r.get('offered_to'))}
        if uid in pair:
            out.update({x: "There's a loan or a loan request between you two. Settle it first." for x in pair - {uid}})
    return out


def _together(uid, founder):
    """Why these two can't be backer and founder, or None."""
    return "It's your own startup." if str(uid) == str(founder) else _ties(uid).get(str(founder))


def _most(me, r, mine_here, mine_company):
    """How much more this player can put in now, and what holds them back if it's too little."""
    room = float(r['goal']) - float(r['raised'])
    by_goal = float(r['goal']) * MOST_OF_GOAL - mine_here
    by_worth = me['worth'] * MOST_OF_WORTH - mine_company
    most = float(int(max(0, min(room, by_goal, by_worth, me['cash']))))
    least = min(SMALLEST, room)
    if room <= 0:
        return 0.0, 'This round is full.'
    if most >= least:
        return most, None
    if mine_here and by_goal < least:
        return 0.0, "You've put in the most one person can: a quarter of the goal."
    if by_worth < least:
        return 0.0, f"One company can hold at most 10% of your net worth{', and yours is there' if mine_company else ''}. The smallest amount is ${SMALLEST}."
    return 0.0, f'You need at least ${least:,.0f} in your account.'


def _in_company(uid, startup_id):
    rows = supabase.table('startup_pledges').select('raise_id, amount, status').eq('user_id', str(uid)).eq('startup_id', str(startup_id)) \
        .execute().data or []
    return rows


def _visible(uid, r):
    return bool(r.get('public')) or str(r['founder_id']) == str(uid) or bool(
        supabase.table('startup_asks').select('id').eq('raise_id', r['id']).eq('user_id', str(uid)).limit(1).execute().data)


SAY = {'ROUND_CLOSED': ('ROUND_CLOSED', 'That round has just closed.', 409), 'ROUND_FULL': ('ROUND_FULL', 'Someone just took part of that. Try a smaller amount.', 409),
       'OVER_LIMIT': ('OVER_LIMIT', "That's more than you can put into this one.", 400), 'OWN_STARTUP': ('OWN_STARTUP', "It's your own startup.", 400),
       'Insufficient funds': ('INSUFFICIENT_FUNDS', "You don't have that much in your account.", 400),
       'TOO_LATE': ('TOO_LATE', "It's the last day, so your money stays in.", 409), 'BAD_AMOUNT': ('BAD_AMOUNT', 'Pick an amount.', 400)}


def _rpc(name, params):
    try:
        return supabase.rpc(name, params).execute().data
    except Exception as e:
        for key, (code, message, status) in SAY.items():
            if key in str(e):
                raise StartupError(code, message, status)
        raise


def pledge(uid, raise_id, amount):
    uid = str(uid)
    r = _one('startup_raises', raise_id)
    if not r or not _visible(uid, r):
        raise StartupError('NOT_FOUND', 'That round is gone.', 404)
    if r['status'] != 'open' or _when(r['closes_at']) <= _now():
        raise StartupError('ROUND_CLOSED', 'That round has closed.', 409)
    try:
        amount = float(int(amount))
    except (TypeError, ValueError, OverflowError):
        raise StartupError('BAD_AMOUNT', 'Pick an amount.')
    me, together, company, had = parallel(lambda: _standing(uid), lambda: _together(uid, r['founder_id']),
                                          lambda: S.current(r['founder_id']), lambda: _in_company(uid, r['startup_id']))
    why = me['why'] or together
    if why:
        raise StartupError('CANT_BACK', why, 403)
    if not company or company['id'] != r['startup_id'] or company['state'].get('crunch'):
        raise StartupError('ROUND_CLOSED', IN_TROUBLE, 409)
    first = not any(p['raise_id'] == r['id'] for p in had)      # (someone who took their money back isn't new)
    had = [p for p in had if p['status'] in ('held', 'invested')]
    here = sum(float(p['amount']) for p in had if p['raise_id'] == r['id'])
    most, why = _most(me, r, here, sum(float(p['amount']) for p in had))
    if why:
        raise StartupError('CANT_BACK', why, 400)
    least = min(SMALLEST, float(r['goal']) - float(r['raised']))
    if amount < least:
        raise StartupError('TOO_LITTLE', f'Put in at least ${least:,.0f}.')
    if amount > most:
        raise StartupError('OVER_LIMIT', f'You can put in up to ${most:,.0f} here.')
    raised = float(_rpc('startup_pledge', {'p_raise': r['id'], 'p_user': uid, 'p_amount': amount, 'p_max': here + most}) or 0)
    full = raised >= float(r['goal'])
    _later('round_pledged', r, uid, amount, raised, first, full)
    name = _company(r)[0]
    return {'said': f"You're in. {name}'s round is full!" if full else
            f"${amount:,.0f} is set aside for {name}. You get it back if the round falls short.", **market(uid)}


def _after_pledge(r, uid, amount, raised, first, full):
    """Nobody waits for this, and tick() finishes a full round if it stops halfway."""
    try:
        S._net_worth(uid)
        if first:
            _new_backer(r, uid, amount, raised)
    finally:
        if full:
            finish(_one('startup_raises', r['id']))


def _new_backer(r, uid, amount, raised):
    """Once per person and round: putting in more, or leaving and coming back, isn't news."""
    name, emoji = _company(r)
    who, founder = _name(uid), str(r['founder_id'])
    # The founder's phone buzzes at most every 3 hours. The rest is in their notifications.
    cut = _iso(_now() - timedelta(hours=3))
    fresh = supabase.table('startup_raises').select('told_at').eq('id', r['id']).limit(1).execute().data
    quiet = bool(fresh and fresh[0].get('told_at') and _when(fresh[0]['told_at']) > _when(cut))
    if not quiet:
        supabase.table('startup_raises').update({'told_at': _iso(_now())}).eq('id', r['id']).execute()
    _tell(founder, f'💸 {who} put ${amount:,.0f} into {name}', f"You've raised ${raised:,.0f} of ${float(r['goal']):,.0f}.",
          r['id'], related=uid, push=not quiet, mine=True)
    if not r['public']:
        return
    fans = {str(f['follower_id']) for f in every_row(lambda: supabase.table('user_follows').select('follower_id').eq('following_id', uid).order('id'))}
    _tell(fans - {founder, uid}, f'{emoji} {who} backed {name}', 'Its round is still open. Take a look.', r['id'], related=uid, push=False)


def take_back(uid, raise_id):
    rows = supabase.table('startup_pledges').select('*').eq('raise_id', str(raise_id)).eq('user_id', str(uid)).eq('status', 'held').limit(1).execute().data
    if not rows:
        raise StartupError('NOT_FOUND', "You don't have money in that round.", 404)
    p = rows[0]
    r = _one('startup_raises', raise_id)
    if not _rpc('startup_pledge_settle', {'p_pledge': p['id'], 'p_from': 'held', 'p_to': 'withdrawn', 'p_amount': float(p['amount']),
                                          'p_reason': f"Taken back: {_company(r or {})[0]}"}):
        raise StartupError('ROUND_CLOSED', 'That round has just closed.', 409)
    _later('net_worth', uid)
    return {'said': f"${float(p['amount']):,.0f} is back in your account.", **market(uid)}


def watch(uid, startup_id, on=True):
    if on:
        row = _one('startups', startup_id)
        if not row or row['status'] != 'running':
            raise StartupError('NOT_FOUND', "That company isn't running any more.", 404)
        supabase.table('startup_watchers').upsert({'startup_id': str(startup_id), 'user_id': str(uid)}, on_conflict='startup_id,user_id').execute()
    else:
        supabase.table('startup_watchers').delete().eq('startup_id', str(startup_id)).eq('user_id', str(uid)).execute()
    return {'watching': bool(on)}


# --- the Startups category ---------------------------------------------------------------------------------

def _public(row, people):
    """What anyone may know of a company: the same numbers its founder sees, never the hidden ones."""
    s, plan = row['state'], S._plan(row)
    runway = E.runway_months(s, row.get('team') or [], S._power(row), plan['pace'], plan['price'])
    sec, idea = E.SECTORS[row['sector']], row.get('idea') or {}
    return {'id': row['id'], 'name': row['name'], 'emoji': sec['emoji'], 'sector': row['sector'], 'sector_label': sec['label'],
            'pitch': idea.get('pitch'), 'proven': bool(idea.get('proven')), 'stage': s['stage'], 'stage_label': E.STAGE_LABEL[s['stage']],
            'score': round(float(s['quality'])), 'launch_at': E.launch_quality(row['sector']), 'customers': round(float(s['customers'])),
            'unit': S.unit(row['sector']), 'arr': round(E.arr(s, plan['price']), 2), 'weeks': int(s.get('age_weeks') or 0),
            'runway_months': None if runway is None else round(runway, 1), 'team': len(row.get('team') or []) + 1 + bool(row.get('cofounder')),
            'trouble': bool(s.get('crunch')), 'founder': people.get(str(row['founder_id'])) or {'user_id': str(row['founder_id']), 'username': 'A player'}}


IN_TROUBLE = "The company is in trouble, so it can't take money right now."


def _card(r, row, uid, me, ties, ask, backers, my, in_company, friends, people, now):
    """An open round as this player sees it. backers: ids. my: what they have in it. in_company: in all its rounds."""
    own = str(r['founder_id']) == uid
    most = 0.0
    # Everything pledge() would refuse is said here, before anyone picks an amount.
    why = "It's your own startup." if own else me['why'] or ties.get(str(r['founder_id'])) or (IN_TROUBLE if row['state'].get('crunch') else None)
    if not why:
        most, why = _most(me, r, my, in_company)
    return {**_round(r), 'example': _example(row, r), 'ahead': _ahead(row, float(r['goal'])), 'company': _public(row, people), 'own': own,
            'friend': str(r['founder_id']) in friends, 'asked': bool(ask and not ask['declined']), 'mine': my,
            'can_take_back': bool(my) and _when(r['closes_at']) > now + timedelta(hours=24),
            'most': most, 'least': min(SMALLEST, float(r['goal']) - float(r['raised'])), 'why_not': why, 'odds': _odds(r), 'most_back': _cap(r),
            'good': E.BACKER_GOOD.get(r['stage']) if _cap(r) == E.BACKER_CAP else None,
            'backers': [people.get(u, {}).get('username') or 'A player' for u in backers[:NAMED]], 'backer_count': len(backers)}


def _each(rows, fn):
    """fn of each row, leaving out any that can't be read: one broken company never hides the others."""
    out = []
    for x in rows:
        try:
            out.append(fn(x))
        except Exception as e:
            logger.error(f"Left out of the Startups list: {x.get('id')}: {e}", exc_info=True)
    return out


def _ahead(row, goal):
    """What's paid before this round if the company sells or closes: its debt, and investors with at least as much in
    (the waterfall pays the biggest preference first)."""
    return round(float(row['state'].get('debt') or 0) + sum(float(h['pref']) for h in row.get('holders') or []
                                                            if h.get('kind') == 'preferred' and float(h['pref']) >= goal), 2)


def _example(row, r):
    """If the company sold for 3 times its price today: what each $1 in this round gets, by the sums a real sale uses."""
    price, goal = float(r['price']), float(r['goal'])
    share = goal / (price + goal)
    holders = [{**h, 'share': h['share'] * (1 - share)} for h in row.get('holders') or []]
    vested = {k: v * (1 - share) for k, v in (S._vested(row) or {}).items()}
    holders.append({'key': 'new', 'kind': 'preferred', 'players': True, 'share': share, 'pref': goal, 'cap': goal * _cap(r)})
    pay = E.waterfall(3 * price, holders, float(row['state'].get('debt') or 0), vested)
    return {'sale': 3 * price, 'per_dollar': round(pay.get('new', 0.0) / goal, 4)}


def market(uid):
    """
    The Startups category in Investments: rounds to back (your friends' first, then closing soonest), companies to
    keep an eye on, and your own stakes.
    """
    from app.game import economy, listing
    uid = str(uid)
    now = _now()
    rounds, asks, mine, running, watching, friends, me, ties = parallel(
        lambda: supabase.table('startup_raises').select('*').eq('status', 'open').gt('closes_at', _iso(now)).order('closes_at').limit(100).execute().data or [],
        lambda: supabase.table('startup_asks').select('raise_id, declined').eq('user_id', uid).execute().data or [],
        lambda: supabase.table('startup_pledges').select('*').eq('user_id', uid).order('created_at', desc=True).limit(60).execute().data or [],
        lambda: supabase.table('startups').select('*').eq('status', 'running').neq('founder_id', uid).order('updated_at', desc=True).limit(20).execute().data or [],
        lambda: supabase.table('startup_watchers').select('startup_id').eq('user_id', uid).execute().data or [],
        lambda: economy.friend_ids(uid), lambda: _standing(uid), lambda: _ties(uid))
    asks = {str(a['raise_id']): a for a in asks}
    watching = {str(w['startup_id']) for w in watching}
    in_it = {str(p['raise_id']) for p in mine if p['status'] == 'held'}
    # A round only some friends can see: theirs until they say no.
    said_no = [str(r['id']) for r in rounds if not r['public'] and (asks.get(str(r['id'])) or {}).get('declined')]
    rounds = [r for r in rounds if r['public'] or not asks.get(str(r['id']), {'declined': True})['declined']
              or str(r['id']) in in_it or str(r['founder_id']) == uid]
    raising = {str(r['startup_id']) for r in rounds}
    missing = raising - {str(x['id']) for x in running}
    pledges, others, stakes, shares = parallel(
        lambda: _pledges([r['id'] for r in rounds], ('held',)),
        lambda: supabase.table('startups').select('*').in_('id', list(missing)).execute().data or [] if missing else [],
        lambda: _stakes(mine), lambda: listing.my_shares(uid))
    companies = {str(x['id']): x for x in running + others}
    rounds = [r for r in rounds if (companies.get(str(r['startup_id'])) or {}).get('status') == 'running']
    inside, put_in = {}, {str(p['raise_id']): float(p['amount']) for p in mine if p['status'] == 'held'}
    for p in pledges:
        inside.setdefault(str(p['raise_id']), []).append(str(p['user_id']))
    # Only the names a card shows: a popular round can have hundreds of backers.
    people = _people([x['founder_id'] for x in companies.values()] + [u for ids in inside.values() for u in ids[:NAMED]])
    per = {}
    for p in mine:
        if p['status'] in ('held', 'invested'):
            per[str(p['startup_id'])] = per.get(str(p['startup_id']), 0.0) + float(p['amount'])

    def card(r):
        rid, sid = str(r['id']), str(r['startup_id'])
        return _card(r, companies[sid], uid, me, ties, asks.get(rid), inside.get(rid, []), put_in.get(rid, 0.0), per.get(sid, 0.0), friends, people, now)

    out = _each(rounds, card)
    out.sort(key=lambda x: (not x['asked'], not x['friend'], x['own'], x['closes_at']))
    live = [x for x in running if str(x['id']) not in raising and _when(x['updated_at']) > now - timedelta(days=14)]
    return {'rounds': out, 'companies': _each(live[:12], lambda x: {**_public(x, people), 'watching': str(x['id']) in watching}),
            # (Each round has its own; app versions before that show this one for all of them: never more than one pays.)
            'stakes': stakes, 'shares': shares, 'said_no': said_no, 'new_most_back': E.BACKER_CAP, 'most_back': min([x['most_back'] for x in out], default=E.BACKER_CAP), 'cash': me['cash'], 'why_not': me['why']}


# --- a company's own page ------------------------------------------------------------------------------------

STORY = {'prototype': ('🧪', 'The first prototype worked'), 'tester': ('👀', 'A stranger used it on their own'),
         'launch': ('🚀', 'Launched'), 'paying': ('💵', 'The first paying customer'), 'fit': ('💚', 'Customers started staying'),
         'scale': ('📈', 'Passed $1M a year in revenue'), 'lead': ('🏆', 'Passed $10M a year in revenue')}


def _story(row, weeks, bought=False):
    """What happened so far, newest first: [{week (of the company's life), emoji, text}]. Only what has already been
    news: nothing about its cash, its plans, or an ending the founder hasn't had."""
    start = int(row['founded_week'])
    out = [(start, '💡', 'Founded')]
    for w in weeks:
        out += [(int(w['week']), *STORY[k]) for k in STORY if k in (w.get('events') or [])]
    out += [(int(x['week']), '🤝', f"Raised {S.fmt(x['amount'])} from {x['investor']} ({x['label']})") for x in row.get('rounds') or []]
    for h in E.backer_holders(row.get('holders') or []):
        n = int(h.get('backers') or 0)
        out.append((int(h.get('week') or start), '🙌', f"Raised {S.fmt(h['invested'])} from {n} player{'' if n == 1 else 's'}"))
    o = row.get('outcome') or {}
    if row['status'] != 'running':
        if row['status'] == 'listed':
            out.append((int(row.get('closed_week') or start), '🔔', f"Went public, valued at {S.fmt(o.get('price') or 0)}"
                        f"{'. A larger company bought it later' if bought else ''}"))
            return _told(out, start)
        sold, later = row['status'] == 'sold', (o.get('earnout') or {}).get('later')
        out.append((int(row.get('closed_week') or start), '🎉' if sold else '🕯️',
                    f"Sold for {S.fmt(o['price'])}{f' now, up to {S.fmt(later)} later' if later else ''}" if sold and o.get('price') else 'Sold' if sold else 'Closed down'))
    return _told(out, start)


def _told(out, start):
    return [{'week': max(1, w - start + 1), 'emoji': e, 'text': t} for w, e, t in sorted(out, key=lambda x: x[0])[::-1]]


def company_page(uid, startup_id):
    """
    Any player's company: its story, its growth, who has put money in, and its open round if this player may see it.
    The numbers are the ones its founder sees, never the game's hidden ones, and never what the founder made.
    """
    from app.game import economy, listing
    uid, now = str(uid), _now()
    row = _one('startups', startup_id)
    if not row or (row.get('outcome') or {}).get('kind') == 'new_life' and not _in_company(uid, startup_id):
        raise StartupError('NOT_FOUND', "That company isn't around any more.", 404)
    sid, founder, running = str(row['id']), str(row['founder_id']), row['status'] == 'running'
    weeks, raises, asks, watching, mine, me, friends, ties = parallel(
        lambda: supabase.table('startup_weeks').select('week, customers, revenue, events').eq('startup_id', sid)
        .order('week', desc=True).limit(1000).execute().data or [],
        lambda: supabase.table('startup_raises').select('*').eq('startup_id', sid).order('opened_at').execute().data or [],
        lambda: supabase.table('startup_asks').select('raise_id, declined').eq('startup_id', sid).eq('user_id', uid).execute().data or [],
        lambda: supabase.table('startup_watchers').select('startup_id').eq('startup_id', sid).eq('user_id', uid).limit(1).execute().data or [],
        lambda: supabase.table('startup_pledges').select('*').eq('startup_id', sid).eq('user_id', uid).order('created_at', desc=True).execute().data or [],
        lambda: _standing(uid), lambda: economy.friend_ids(uid), lambda: _ties(uid))
    IN = ('invested', 'listed', 'paid')     # listed: they hold shares. paid: the company has ended, and they were in it to the end
    weeks = weeks[::-1]
    asks = {str(a['raise_id']): a for a in asks}
    held = {str(p['raise_id']): float(p['amount']) for p in mine if p['status'] == 'held'}
    live = next((r for r in raises if running and r['status'] == 'open' and _when(r['closes_at']) > now and (
        r['public'] or uid == founder or str(r['id']) in held or not asks.get(str(r['id']), {'declined': True})['declined'])), None)
    pledges, stakes, listed, shares = parallel(lambda: _pledges([r['id'] for r in raises if r['status'] in ('funded', 'ended') or r is live], ('held', *IN)),
                                       lambda: _stakes(mine), lambda: listing.page(sid) if row['status'] == 'listed' else None,
                                               lambda: listing.my_shares(uid) if row['status'] == 'listed' else [])
    inside = [str(p['user_id']) for p in pledges if live and str(p['raise_id']) == str(live['id'])]
    # Names, never what each put in. A friends-only round's names are for the founder and those in it.
    named = {str(r['id']) for r in raises if r['public'] or uid == founder} | {str(p['raise_id']) for p in mine if p['status'] in IN}
    into = [p for p in pledges if p['status'] in IN]
    names = list(dict.fromkeys(str(p['user_id']) for p in into if str(p['raise_id']) in named))[:20]
    people = _people([founder] + inside[:NAMED] + names)
    s = row['state']
    if live:
        rid = str(live['id'])
        in_company = sum(float(p['amount']) for p in mine if p['status'] in ('held', 'invested'))
        live = _card(live, row, uid, me, ties, asks.get(rid), inside, held.get(rid, 0.0), in_company, friends, people, now)
    return {'company': _public(row, people), 'status': row['status'], 'own': uid == founder, 'path': S._path(s),
            'chart': [{'week': int(w['week']), 'customers': float(w['customers']), 'revenue': float(w['revenue'])} for w in weeks[-26:]],
            'story': _story(row, weeks, bool(listed) and listed['status'] == 'ended'),
            'investors': [{'name': x['investor'], 'round': x['label'], 'amount': float(x['amount'])} for x in row.get('rounds') or []],
            'backers': [people.get(u) or {'user_id': u, 'username': None} for u in names],
            'backer_count': len({str(p['user_id']) for p in into}), 'round': live, 'stakes': stakes, 'watching': bool(watching), 'listing': listed, 'shares': [x for x in shares if str(x['startup_id']) == sid],
            'most_back': live['most_back'] if live else E.BACKER_CAP, 'cash': me['cash']}


def _stakes(mine):
    """Your money in startups: waiting in a round, in a company, in shares of a listed one, or settled."""
    from app.game import listing
    rows = [p for p in mine if p['status'] in ('held', 'invested', 'listed', 'paid', 'refunded')][:30]
    if not rows:
        return []
    ids = list({str(p['raise_id']) for p in rows})
    listed = [p['id'] for p in rows if p['status'] in ('listed', 'paid')]     # (paid: was it from selling shares?)
    raises, shares = parallel(lambda: supabase.table('startup_raises').select('*').in_('id', ids).execute().data or [],
                              lambda: listing.by_pledge(listed))
    rs = {str(r['id']): r for r in raises}
    out = []
    for p in rows:
        r = rs.get(str(p['raise_id'])) or {}
        name, emoji = _company(r)
        amount, held = float(p['amount']), shares.get(str(p['id']))
        out.append({'shares': held, 'sold_shares': p['status'] == 'paid' and bool(held), 'id': p['id'], 'raise_id': p['raise_id'], 'startup_id': p['startup_id'], 'founder_id': str(p['founder_id']), 'name': name, 'emoji': emoji, 'amount': amount,
                    'status': p['status'], 'most_back': _cap(r), 'returned': float(p.get('returned') or 0), 'why': FAILED.get(r.get('why') or ''),
                    'worth': round(amount * float(r.get('mark') or 0), 2) if p['status'] == 'invested' else amount if p['status'] == 'held' else held['worth'] if held else 0,
                    'closes_at': r.get('closes_at') if p['status'] == 'held' else None,
                    # Full, or out of time: the money lands (or comes back) any moment now.
                    'closing': p['status'] == 'held' and (r.get('status') != 'open' or float(r['raised']) >= float(r['goal']) or _when(r['closes_at']) <= _now())})
    return out


# --- a round ends --------------------------------------------------------------------------------------------

def _claim(r):
    """Only one request finishes a round. From here nobody can put money in or take it out."""
    now = _now()
    q = supabase.table('startup_raises').update({'status': 'closing', 'claimed_at': _iso(now)}).eq('id', r['id'])
    if r['status'] == 'closing':
        if r.get('claimed_at') and _when(r['claimed_at']) > now - timedelta(seconds=STUCK_SECONDS):
            return False
        q = q.eq('status', 'closing').eq('claimed_at', r.get('claimed_at'))
    else:
        q = q.eq('status', 'open')
    done = q.execute().data
    if done:
        r.update(done[0])
    return bool(done)


def _life_over(row):
    """Did the founder's life end since they founded this? (Read here, not with S._life_number: a failed read must
    stop the round being finished, never look like an ended life.)"""
    rows = supabase.table('player_lives').select('life_number').eq('user_id', str(row['founder_id'])).eq('is_current', True).limit(1).execute().data
    return (int(rows[0]['life_number']) if rows else 0) != int(row.get('life_number') or 0)


def finish(r):
    """The round is full or its time is up: the money lands, or everyone gets theirs back."""
    if not r or r['status'] not in ('open', 'closing') or not _claim(r):
        return None
    held = _pledges([r['id']])                  # (a retry finds some already moved on)
    total = round(sum(float(p['amount']) for p in held), 2)
    # The company as it is now, even if it has been sold or closed since: did the money already reach it?
    row = _one('startups', r['startup_id'])
    key = E.BACKERS + str(r['id'])
    mine = bool(row) and row['status'] == 'running'
    landed = next((h for h in (row or {}).get('holders') or [] if h['key'] == key), None)
    if landed:
        total = float(landed['invested'])       # what it really got, whoever has left since
    else:
        why = r.get('why') or (
            'gone' if not mine else
            'life' if _life_over(row) else
            'crunch' if row['state'].get('crunch') else
            'sale' if row['state'].get('closing') or any(o['kind'] != 'term_sheet' for o in row.get('offers') or []) else
            'short' if total < float(r['goal']) * LANDS_AT else None)
        if why:
            return _fail(r, why)
        try:
            _land(r, row, key, held, total)
        except StartupError:                    # its week is being worked out: the next pass lands it
            supabase.table('startup_raises').update({'status': 'open'}).eq('id', r['id']).eq('status', 'closing').execute()
            return None
    supabase.table('startup_pledges').update({'status': 'invested'}).eq('raise_id', r['id']).eq('status', 'held').execute()
    # Tell everyone before the round counts as finished: if this stops halfway, the next pass tells the others.
    name, emoji = _company(r)
    title, backers = f"{emoji} You're a backer of {name}", {str(p['user_id']) for p in held}
    if landed and backers:
        backers -= {str(n['user_id']) for n in supabase.table('notifications').select('user_id').eq('asset_id', str(r['id']))
                    .eq('title', title).execute().data or []}
    _tell(backers, title, f"The round closed at ${total:,.0f}. You'll hear how it ends.", r['id'], related=r['founder_id'])
    if mine:
        n = int(landed['backers']) if landed else len(held)
        text = f"{emoji} Your round closed: ${total:,.0f} from {n} player{'' if n == 1 else 's'}. They're counting on you."
        if not landed or not supabase.table('cast_messages').select('id').eq('user_id', str(r['founder_id'])).eq('body', text) \
                .gte('created_at', r['opened_at']).limit(1).execute().data:
            S._text(r['founder_id'], text, S._clock_week(r['founder_id']), push=True)
    supabase.table('startup_raises').update({'status': 'funded', 'raised': total, 'funded_at': _iso(_now()), 'mark': 1}).eq('id', r['id']).execute()
    if not mine:                        # it ended in the meantime: they're paid what its ending left them
        settle({**r, 'status': 'funded', 'raised': total}, row)
        return 'funded'
    S._net_worth(r['founder_id'])
    return 'funded'


def _land(r, row, key, held, total):
    s, holders = dict(row['state']), [dict(h) for h in row.get('holders') or []]
    share = total / (float(r['price']) + total)
    for h in holders:
        h['share'] *= 1 - share
    week = S._clock_week(r['founder_id'])
    holders.append({'key': key, 'name': f"{len(held)} player{'' if len(held) == 1 else 's'}", 'kind': 'preferred', 'players': True, 'share': share,
                    'invested': total, 'pref': total, 'cap': total * _cap(r), 'backers': len(held), 'week': week})
    s['cash'] = float(s['cash']) + total
    s['backed'] = float(s.get('backed') or 0) + total
    s['last_backers_week'] = int(s.get('week') or week)
    s['founder_salary'] = min(float(s.get('founder_salary') or 0), float(S.SALARY_NORMAL[s['stage']]))
    s.pop('backer_round', None)
    S._save(row, state=s, holders=holders)


def _set_why(r, why):
    """The round failed, for good: a retry can't change its mind halfway. The company is free of it straight away."""
    supabase.table('startup_raises').update({'why': why}).eq('id', r['id']).execute()
    r['why'] = why
    _unmark(r['founder_id'], r['id'])


def _fail(r, why):
    """Give everyone their money back."""
    if r.get('why') != why:
        _set_why(r, why)
    name, emoji = _company(r)
    back = []
    try:
        for p in _pledges([r['id']], ('held',)):
            if _rpc('startup_pledge_settle', {'p_pledge': p['id'], 'p_from': 'held', 'p_to': 'refunded', 'p_amount': float(p['amount']),
                                              'p_reason': f"{name}'s round didn't go ahead"}):
                back.append(p['user_id'])
                S._net_worth(p['user_id'])
    finally:                        # (if it stops halfway, the next pass refunds and tells the others)
        _tell(back, f"{emoji} {name}'s round didn't go ahead", f"{FAILED[why]}. Your money is back in your account.",
              r['id'], related=r['founder_id'])
    supabase.table('startup_raises').update({'status': 'failed', 'settled_at': _iso(_now())}).eq('id', r['id']).execute()
    if why == 'short':
        S._text(r['founder_id'], f"{emoji} Your round fell short" + (", so everyone got their money back" if float(r['raised']) else "") + ". Try a smaller goal, or come back with more to show.",
                S._clock_week(r['founder_id']), push=True)
    return 'failed'


# --- the company ends ------------------------------------------------------------------------------------------

def company_ended(row):
    """Called once an ending is saved (its outcome says what each round's backers share). Refunds an open round and
    pays backers. Whatever fails here is done by tick()."""
    ref = row['state'].get('backer_round')
    if ref:
        try:
            r = _one('startup_raises', ref['id'])
            if r and r['status'] == 'open' and _claim(r):
                _fail(r, 'gone')
        except Exception as e:
            logger.error(f"Open round of ended company {row['id']} not refunded yet: {e}", exc_info=True)
    if not E.backer_holders(row.get('holders') or []):
        return
    try:
        for r in supabase.table('startup_raises').select('*').eq('startup_id', row['id']).in_('status', ['funded', 'ended']).execute().data or []:
            if not r.get('settled_at'):
                settle(r, row)
    except Exception as e:
        logger.error(f"Backers of {row['id']} not paid yet: {e}", exc_info=True)


def settle(r, row):
    """Pay one round's backers their part of what the ending left them."""
    outcome = row.get('outcome')
    if row.get('status') == 'running' or not outcome:
        return
    pot = float((outcome.get('backers') or {}).get(E.BACKERS + str(r['id'])) or 0)
    if r['status'] == 'funded':
        supabase.table('startup_raises').update({'status': 'ended', 'payout': pot}).eq('id', r['id']).eq('status', 'funded').execute()
    name, emoji = _company(r)
    total = float(r['raised']) or 1.0
    how = 'was sold' if outcome.get('kind') in ('sold', 'acquihire') else 'closed'
    quick = " What was left of it was sold off for about a year's revenue." if outcome.get('quick_sale') else ''
    for p in _pledges([r['id']], ('invested',)):
        put = float(p['amount'])
        back = float(S._money(pot * put / total))
        if not _rpc('startup_pledge_settle', {'p_pledge': p['id'], 'p_from': 'invested', 'p_to': 'paid', 'p_amount': back, 'p_reason': f'{name} {how}'}):
            continue
        S._net_worth(p['user_id'])
        _tell(str(p['user_id']), f'{emoji} {name} {how}',
              (f'You put in ${put:,.0f} and got ${back:,.0f} back.{quick}' if back >= 1 else f"You put in ${put:,.0f}. There was nothing left for backers. Most startups end this way."),
              r['id'], related=r['founder_id'])
    supabase.table('startup_raises').update({'settled_at': _iso(_now())}).eq('id', r['id']).execute()


def new_life(uid):
    """A new life keeps nothing from the old one: money waiting in a round and stakes in companies are given up, and
    nobody else gets them. (Not refunded: the wallet is wiped anyway, and a round that's just closing may already have
    counted the money as the company's.)"""
    for p in supabase.table('startup_pledges').select('*').eq('user_id', str(uid)).in_('status', ['held', 'invested']).execute().data or []:
        try:
            to_left = {'p_pledge': p['id'], 'p_to': 'left', 'p_amount': 0, 'p_reason': 'A new life'}
            if not _rpc('startup_pledge_settle', {**to_left, 'p_from': p['status']}) and p['status'] == 'held':
                _rpc('startup_pledge_settle', {**to_left, 'p_from': 'invested'})      # its round landed in between
        except Exception as e:
            logger.error(f"Stake {p['id']} of {uid} not closed for a new life: {e}", exc_info=True)


def mark(row):
    """Once a game week: what each round's stakes count for in its backers' net worth."""
    s, holders = row['state'], row.get('holders') or []
    mine = E.backer_holders(holders)
    if not mine or row.get('status') != 'running':
        return
    left = E.waterfall(max(0.0, float(s['cash'])), holders, float(s.get('debt') or 0))
    for h in mine:
        worth = max(left.get(h['key'], 0.0), h['share'] * E.marked_post(s) * .5)
        now = round(max(0.0, min(1.0, worth / max(1.0, float(h['invested'])))), 4)
        supabase.table('startup_raises').update({'mark': now}).eq('id', h['key'][len(E.BACKERS):]).execute()


# --- every 15 minutes --------------------------------------------------------------------------------------------

def tick():
    """Finish rounds whose time is up, remind people on the last day, pay anything still owed, and wind up companies
    nobody runs. Each part stands alone: one failing never holds up the rest."""
    now, did = _now(), {'finished': 0, 'reminded': 0, 'paid': 0, 'closed': 0}

    def each(rows, fn, key):
        for r in rows:
            try:
                if fn(r) is not False:
                    did[key] += 1
            except Exception as e:
                logger.error(f"Backer round {r.get('id')}: {key} failed: {e}", exc_info=True)

    live = supabase.table('startup_raises').select('*').in_('status', ['open', 'closing']).order('closes_at').limit(500).execute().data or []
    due = [r for r in live if r['status'] == 'closing' or _when(r['closes_at']) <= now or float(r['raised']) >= float(r['goal'])]
    each(due, lambda r: finish(r) or False, 'finished')
    each([r for r in live if r not in due and not r.get('reminded_at') and _when(r['closes_at']) <= now + timedelta(hours=24)], _remind, 'reminded')

    unpaid = supabase.table('startup_raises').select('*').in_('status', ['funded', 'ended']).is_('settled_at', 'null').limit(1000).execute().data or []
    ids = list({str(r['startup_id']) for r in unpaid})
    rows = {}
    for i in range(0, len(ids), 100):
        for x in supabase.table('startups').select('*').in_('id', ids[i:i + 100]).execute().data or []:
            rows[str(x['id'])] = x
    each([r for r in unpaid if (rows.get(str(r['startup_id'])) or {}).get('status') in ('sold', 'closed')],
         lambda r: settle(r, rows[str(r['startup_id'])]), 'paid')

    idle = [x for x in rows.values() if x['status'] == 'running' and _when(x['updated_at']) < now - timedelta(days=WARN_DAYS)]
    each(idle, lambda x: _idle(x, [r for r in unpaid if str(r['startup_id']) == str(x['id'])], now), 'closed')
    return did


def _remind(r):
    """One push on the last day, to people who asked to be told or were asked, and haven't decided."""
    got = supabase.table('startup_raises').update({'reminded_at': _iso(_now())}).eq('id', r['id']).is_('reminded_at', 'null').execute().data
    if not got:
        return False
    asked = supabase.table('startup_asks').select('user_id, declined').eq('raise_id', r['id']).execute().data or []
    watching = every_row(lambda: supabase.table('startup_watchers').select('user_id').eq('startup_id', r['startup_id']).order('user_id')) if r['public'] else []
    people = {str(a['user_id']) for a in asked} | {str(w['user_id']) for w in watching}
    people -= {str(a['user_id']) for a in asked if a['declined']} | {str(p['user_id']) for p in _pledges([r['id']])} | {str(r['founder_id'])}
    name, emoji = _company(r)
    _tell(people, f"{emoji} {name}'s round closes tomorrow", f"It has ${float(r['raised']):,.0f} of ${float(r['goal']):,.0f}.", r['id'], related=r['founder_id'])


def _idle(row, raises, now):
    """Backers' money can't wait for a founder who's gone: a warning, then the company is wound up and they're paid."""
    if _when(row['updated_at']) < now - timedelta(days=IDLE_DAYS):
        S.close(row['founder_id'], 'idle', row=row, week=int(row['state'].get('week') or row['founded_week']))
        return True
    if any(r.get('warned_at') and _when(r['warned_at']) > _when(row['updated_at']) for r in raises):
        return False
    for r in raises:
        supabase.table('startup_raises').update({'warned_at': _iso(now)}).eq('id', r['id']).execute()
    _tell(str(row['founder_id']), f"⚠️ {row['name']} needs you", "It has backers, and nobody has run it for weeks. Play a week in the next 7 days or it's wound up.", mine=True)
    return False
