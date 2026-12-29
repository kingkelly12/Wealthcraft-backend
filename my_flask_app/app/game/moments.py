"""
What just happened in a player's life, so the next life events can feel like good timing.

Each time a week is dealt, the player's situation is compared with a small snapshot from the last deal
(player_story.data['snap']). Whatever changed becomes a moment ("laid off", "engaged", "loan cleared"),
kept in player_story.data['moments']. Comparing means every way a thing can happen is caught (a card,
the app, payday, a missed loan) without a hook in each. The market is the exception: it is marked from
the week's result (mark()).

    moments  {name: {week: when we noticed, due: deal an event about it from this week on,
                     left: how many more, last: the week one was dealt, how: laid_off|fired|quit}}

week_service deals one event about a moment 1-3 weeks after it happened (written for it: the condition
just:NAME; else one that suits it: SUITS), at most one a week, ahead of the random ones.

Your partner's own events (the condition partner_is:KEY) have a slot too. One comes 1-2 weeks after we notice
you're at a new stage together, once a life each:

    theirs   {for: 'kiptoo:dating', due: from this week on, dealt: {title: the week it was dealt}}
"""
import logging
import random

logger = logging.getLogger(__name__)

JUST_WEEKS = 12            # "just:NAME" holds this long
MAX_DELAY = 2              # noticed a week after it happened, then 0-2 more: 1-3 weeks in all
NEXT_AFTER = (4, 6)        # a big moment's second event comes this many weeks after the first
THEIRS_AFTER = (1, 2)      # your partner's own event comes this many weeks after a new stage is noticed
CASH_MARKS = (1000, 5000, 10000, 50000)   # passing one for the first time is a moment
CREDIT_STEP = 25

# Most important first: when two are due in the same week, the first goes first and the other waits.
MOMENTS = ('job_lost', 'breakup', 'startup_ended', 'crunch', 'new_baby', 'married', 'engaged', 'bought_home', 'mortgage_free',
           'founded', 'new_business', 'lost_business', 'new_job', 'promoted', 'moved_back', 'moved', 'moved_in', 'new_love',
           'committed', 'debt_free', 'went_broke', 'market_down', 'market_up', 'startup_stage', 'lost_car', 'new_car', 'first_invest',
           'loan_cleared', 'new_debt', 'cash_milestone', 'credit_down', 'credit_up')
BIG = {'job_lost', 'breakup', 'startup_ended', 'new_baby', 'married', 'bought_home', 'founded'}   # two events, not one
HOW = ('laid_off', 'fired', 'quit')   # just:laid_off etc: how the job was lost

# A moment that undoes another: no "how's the job hunt?" once you're hired.
UNDOES = {'new_job': ('job_lost',), 'job_lost': ('new_job', 'promoted'), 'new_love': ('breakup',),
          'breakup': ('new_love', 'committed', 'engaged', 'married', 'moved_in'), 'moved': ('moved_back',), 'bought_home': ('moved_back', 'moved'),
          'moved_back': ('moved', 'bought_home'), 'founded': ('startup_ended',), 'startup_ended': ('founded', 'startup_stage', 'crunch'),
          'new_business': ('lost_business',), 'lost_business': ('new_business',), 'new_car': ('lost_car',), 'lost_car': ('new_car',),
          'new_debt': ('debt_free', 'loan_cleared'), 'debt_free': ('new_debt', 'loan_cleared'), 'went_broke': ('cash_milestone',),
          'cash_milestone': ('went_broke',), 'market_up': ('market_down',), 'market_down': ('market_up',),
          'credit_up': ('credit_down',), 'credit_down': ('credit_up',),
          'engaged': ('committed', 'new_love'), 'married': ('engaged', 'committed'), 'committed': ('new_love',)}

# Events not written for a moment but that suit it (any of these conditions), once its own have all been seen.
SUITS = {
    'job_lost': ('no_job', '!employed', '!job'), 'new_job': ('tenure:0-1', 'tenure:0-2'), 'breakup': ('flag:heartbreak',),
    'new_love': ('stage:dating',), 'committed': ('stage:committed',), 'engaged': ('stage:engaged',), 'married': ('stage:married',),
    'moved_in': ('cohabiting',), 'new_baby': ('kid_age:0-0', 'kid_age:0-1', 'kid_age:0-2', 'kid_age:0-3'), 'bought_home': ('owner', 'mortgage'),
    'new_business': ('business',), 'founded': ('startup',), 'new_debt': ('debt',), 'new_car': ('vehicle',),
    'went_broke': ('balance<300', 'balance<1000'), 'first_invest': ('invests', 'crypto'),
}


# --- noticing ---------------------------------------------------------------------------------------

def snapshot(ctx, prev=None) -> dict:
    """The parts of the player's situation we watch. Money is kept in coarse steps, so most weeks change nothing."""
    prev = prev or {}
    d = ctx.get('story') or {}
    p = d.get('partner') or {}
    work, biz, co = ctx.get('work') or {}, ctx.get('business') or {}, ctx.get('startup') or {}
    cash, credit = float(ctx.get('balance') or 0), int(ctx.get('credit_score') or 650)
    was_credit = prev.get('credit')
    band = 'broke' if cash < 100 else 'ok' if cash >= 500 else prev.get('cash') or 'ok'
    return {
        'job': str(ctx.get('job_id') or work.get('title')) if work else None, 'level': work.get('level'),
        'jobless_since': None if work else prev.get('jobless_since') or ctx.get('week'),
        'rental': str(ctx['rental_id']) if ctx.get('rental_id') else None, 'home': str(ctx['home_id']) if ctx.get('home_id') else None,
        'stage': p.get('stage'), 'cohabiting': bool(p.get('cohabiting')), 'kids': len(d.get('kids') or []),
        'debts': int(ctx.get('debts') or 0), 'mortgage': bool(ctx.get('mortgage')),
        'investor': bool(ctx.get('invests') or ctx.get('crypto')),
        'business': str(biz['id']) if biz.get('id') else None,
        'startup': str(co['id']) if co.get('id') else None, 'startup_stage': co.get('stage'), 'crunch': bool(co.get('crunch')),
        'vehicle': bool(ctx.get('vehicle')), 'cash': band,
        'cash_mark': max([int(prev.get('cash_mark') or 0)] + [m for m in CASH_MARKS if cash >= m]),
        # Only moves in steps, so a slow drift still counts and a point either way doesn't.
        'credit': credit if was_credit is None or abs(credit - was_credit) >= CREDIT_STEP else was_credit,
    }


def changes(a, b) -> list:
    """What happened between two snapshots."""
    from app.game.careers import LEVELS
    from app.game.startup_engine import STAGES as GROWTH
    from app.game.story import STAGES
    rank = lambda order, x: order.index(x) if x in order else -1
    out = []

    def when(test, name):
        if test:
            out.append(name)
    when(a['job'] and not b['job'], 'job_lost')
    when(b['job'] and b['job'] != a['job'], 'new_job')
    when(b['job'] and b['job'] == a['job'] and rank(LEVELS, b['level']) > rank(LEVELS, a['level']) >= 0, 'promoted')
    when(b['home'] and b['home'] != a['home'], 'bought_home')
    when(b['rental'] and b['rental'] != a['rental'], 'moved')
    when((a['rental'] or a['home']) and not b['rental'] and not b['home'] and not b['cohabiting'], 'moved_back')
    was, now = rank(STAGES, a['stage'] or 'single'), rank(STAGES, b['stage'] or 'single')
    if now > was:
        out.append({'dating': 'new_love'}.get(b['stage'], b['stage']))
    when(was > 0 and now == 0, 'breakup')
    when(b['cohabiting'] and not a['cohabiting'], 'moved_in')
    when(b['kids'] > a['kids'], 'new_baby')
    when(b['debts'] > a['debts'], 'new_debt')
    when(a['debts'] > 0 == b['debts'], 'debt_free')
    when(a['debts'] > b['debts'] > 0, 'loan_cleared')
    when(a['mortgage'] and not b['mortgage'] and b['home'] and b['home'] == a['home'], 'mortgage_free')
    when(b['investor'] and not a['investor'], 'first_invest')
    when(b['business'] and not a['business'], 'new_business')
    when(a['business'] and not b['business'], 'lost_business')
    when(b['startup'] and b['startup'] != a['startup'], 'founded')
    when(a['startup'] and not b['startup'], 'startup_ended')
    if b['startup'] and b['startup'] == a['startup']:
        when(rank(GROWTH, b['startup_stage']) > rank(GROWTH, a['startup_stage']), 'startup_stage')
        when(b['crunch'] and not a['crunch'], 'crunch')
    when(b['vehicle'] and not a['vehicle'], 'new_car')
    when(a['vehicle'] and not b['vehicle'], 'lost_car')
    when(a['cash'] == 'ok' and b['cash'] == 'broke', 'went_broke')
    when(b['cash_mark'] > a['cash_mark'], 'cash_milestone')
    when(b['credit'] < a['credit'], 'credit_down')
    when(b['credit'] > a['credit'], 'credit_up')
    return out


def _add(d, name, week, rng):
    ms = d.setdefault('moments', {})
    for old in UNDOES.get(name, ()):
        ms.pop(old, None)
    ms[name] = {'week': week, 'due': week + rng.randint(0, MAX_DELAY), 'left': 2 if name in BIG else 1, 'last': None}
    if name == 'job_lost':   # leaving through the app is quitting; story.py notes a layoff or a sacking
        left = d.get('left_job') or {}
        ms[name]['how'] = left['how'] if left and week - int(left['week']) <= 2 else 'quit'


def notice(uid, ctx, week) -> None:
    """Compare now with the last deal, save what happened, and put it in ctx. Writes only when something changed."""
    from app.game import story
    d = ctx.get('story') or {}
    prev = d.get('snap')
    snap = snapshot(ctx, prev)
    stale = [k for k, m in (d.get('moments') or {}).items() if week - int(m['week']) > JUST_WEEKS]
    if prev != snap or stale or _new_stage(d, uid, week):
        def fn(fresh):
            turn = _new_stage(fresh, uid, week)
            if turn:
                fresh['theirs'] = turn
            before = fresh.get('snap')
            if before:   # the very first snapshot has nothing to compare with
                fresh.setdefault('moments', {})
                rng = random.Random(f'{uid}:{week}:moments')
                for name in changes({**snap, **before}, snap):
                    if name == 'startup_ended' and before.get('startup') == fresh.get('went_public'):
                        continue        # it's on the market, not over: "I know it ended" would be wrong
                    _add(fresh, name, week, rng)
            fresh['snap'] = snap
            fresh['moments'] = {k: m for k, m in (fresh.get('moments') or {}).items() if week - int(m['week']) <= JUST_WEEKS}
        saved = story.mutate(uid, fn)
        d = {**d, 'snap': saved['snap'], 'moments': saved['moments'], **({'theirs': saved['theirs']} if saved.get('theirs') else {})}
        ctx['story'] = d
    ctx['jobless_weeks'] = jobless_weeks(d, week)


def mark(uid, name, week) -> None:
    """Something no snapshot can show (a market crash). week: the one about to be dealt."""
    from app.game import story

    def fn(d):
        _add(d, name, week, random.Random(f'{uid}:{week}:{name}'))
    story.mutate(uid, fn)


def jobless_weeks(d, week):
    since = ((d or {}).get('snap') or {}).get('jobless_since')
    return None if since is None or week is None else max(0, int(week) - int(since))


# --- reading ------------------------------------------------------------------------------------------

def just(d, name, week) -> bool:
    """The condition just:NAME."""
    ms = (d or {}).get('moments') or {}
    m = ms.get('job_lost') if name in HOW else ms.get(name)
    if not m or (name in HOW and m.get('how') != name):
        return False
    return 0 <= int(week or 0) - int(m['week']) <= JUST_WEEKS


def due(d, week) -> list:
    """Moments an event should come for this week, most important first (the week they were dealt in, still: same deck)."""
    ms = (d or {}).get('moments') or {}
    return [n for n in MOMENTS if n in ms and (ms[n].get('last') == week or (ms[n]['left'] > 0 and int(ms[n]['due']) <= week))]


def about(event, name, d) -> bool:
    """Written for this moment?"""
    names = {f'just:{name}'} | ({f"just:{((d.get('moments') or {}).get(name) or {}).get('how')}"} if name == 'job_lost' else set())
    return bool(names & set(event.get('conditions') or []))


def suits(event, name) -> bool:
    return bool(set(SUITS.get(name, ())) & ({*(event.get('conditions') or []), event.get('requires')}))


def dealt(uid, name, week) -> None:
    from app.game import story

    def fn(d):
        m = (d.get('moments') or {}).get(name)
        if not m or m.get('last') == week:
            return False
        m.update(last=week, left=max(0, int(m['left']) - 1),
                 due=week + random.Random(f'{uid}:{week}:{name}:next').randint(*NEXT_AFTER))
    story.mutate(uid, fn)


# --- your partner's own events ---------------------------------------------------------------------------

def _new_stage(d, uid, week):
    """d['theirs'] with a new due week when you're with someone new, or at a new stage. None if nothing changed."""
    from app.game import partners
    p, was = d.get('partner'), d.get('theirs') or {}
    person = partners.find(p)
    now = person and f"{person['key']}:{p.get('stage')}"
    if not now or was.get('for') == now:
        return None
    return {**was, 'for': now, 'due': week + random.Random(f'{uid}:{week}:theirs').randint(*THEIRS_AFTER)}


def is_theirs(event) -> bool:
    """Only comes with one particular partner."""
    return any(c.startswith('partner_is:') for c in event.get('conditions') or [])


def theirs_due(events, d, week) -> list:
    """Your partner's own events to deal this week, of those that fit (one dealt this week, still: same deck)."""
    t = (d or {}).get('theirs') or {}
    if not t or int(t['due']) > int(week or 0):
        return []
    dealt = t.get('dealt') or {}
    return sorted((e for e in events if is_theirs(e) and dealt.get(e['title'], week) == week), key=lambda e: e['title'])


def theirs_dealt(uid, title, week) -> None:
    from app.game import story

    def fn(d):
        t = d.get('theirs')
        if not t or (t.get('dealt') or {}).get(title) == week:
            return False
        t.setdefault('dealt', {})[title] = week
    story.mutate(uid, fn)


# --- the rest of the time: favour the player's situation ------------------------------------------------

AREAS = (   # condition (without its value) -> the part of life it is about; the first match wins
    ('startup', ('startup',)), ('business', ('business', 'biz_owned')), ('hosting', ('staybnb', 'hosted')),
    ('investing', ('invests', 'crypto')), ('mortgage', ('mortgage', 'mortgage_paid')),
    ('debt', ('debt', 'debts', 'student_loan')), ('jobless', ('no_job', '!employed', '!job', 'jobless')),
    ('gig', ('gig',)), ('kids', ('kids', 'kids_home', 'kid_age', 'pregnant')),
    ('love', ('partner', 'stage', 'cohabiting', 'single', 'ex', 'divorced', 'opposite_sex', 'same_sex')),
    ('money', ('balance', 'credit', 'payday')), ('car', ('vehicle', 'car')),
    ('home', ('owner', 'home_owned', 'rental', 'has_roommate', 'landlord')),
    ('work', ('job', 'employed', 'field', 'level', 'tenure', 'boss')),
)


def _word(token):
    for ch in (':', '<', '>', '='):
        token = token.split(ch)[0]
    return token


def area(event):
    """The part of the player's life an event depends on, or None if it could happen to anyone."""
    words = {_word(t) for t in (event.get('conditions') or []) + ([event['requires']] if event.get('requires') else [])}
    if any(t.startswith('mom') for t in words) and 'mom_goal' in words:
        return 'mom'
    return next((name for name, keys in AREAS if words & set(keys)), None)


def interleave(events, rng) -> list:
    """
    Shuffled events, reordered so each pick is an even chance of "about your life" or "anyone's". Within
    "your life" every part gets an equal turn: six mortgage events aren't lost among 190 about work.
    """
    general, parts = [], {}
    for e in events:
        a = area(e)
        (parts.setdefault(a, []) if a else general).append(e)
    order = sorted(parts)
    out, i = [], 0
    while order or i < len(general):
        if order and (i >= len(general) or rng.random() < 0.5):
            a = rng.choice(order)
            out.append(parts[a].pop(0))
            if not parts[a]:
                order.remove(a)
        else:
            out.append(general[i])
            i += 1
    return out
