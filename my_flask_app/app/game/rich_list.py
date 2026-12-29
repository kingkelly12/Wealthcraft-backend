"""
The Rich List (docs/STARTUP_SPEC.md section 24): an issue every 13 real days, for everyone at once, ranking the
game's wealthiest players. Four lists: The Rich List ($10M+, top 100), 30 under 30 ($1M+, game age under 30, top 30),
Founders to watch (running startups by valuation, top 20) and The Billionaires ($1B+, everyone).

Net worth is fixed on publication day (profiles.net_worth, which counts startup shares at half the last round's
price). Only players who played at least 4 weeks since the last issue are listed. A player can be listed as
Anonymous: they keep their place, their entry hides their name and face.

jobs: POST /api/cron/rich-list/ once a day; it publishes when 13 days have passed (publish()).
"""
import logging
from datetime import datetime, timedelta, timezone

from app import supabase
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

EVERY = timedelta(days=13)
MIN_WEEKS_PLAYED = 4
LISTS = {
    'rich': {'title': 'The Rich List', 'rule': '$10M+', 'size': 100, 'emoji': '📰'},
    'under30': {'title': '30 under 30', 'rule': 'Under 30 · $1M+', 'size': 30, 'emoji': '🌟'},
    'founders': {'title': 'Founders to watch', 'rule': 'Startups still running', 'size': 20, 'emoji': '🚀'},
    'billionaires': {'title': 'The Billionaires', 'rule': '$1B+', 'size': None, 'emoji': '💎'},
}
RICH_MIN, UNDER30_MIN, BILLION = 10e6, 1e6, 1e9
SOURCE_LABEL = {'property': 'Property', 'investing': 'Investing', 'businesses': 'Businesses', 'career': 'Career'}


def _now():
    return datetime.now(timezone.utc)


def _parse(ts):
    return datetime.fromisoformat(str(ts).replace('Z', '+00:00'))


def latest_issue():
    rows = supabase.table('rich_list_issues').select('*').order('number', desc=True).limit(1).execute().data
    return rows[0] if rows else None


def fmt(x):
    x = float(x)
    if x >= 1e9:
        return f'${x / 1e9:,.2f}B'
    if x >= 1e6:
        return f'${x / 1e6:,.1f}M'
    return f'${x / 1e3:,.0f}k' if x >= 10_000 else f'${x:,.0f}'


# --- building an issue --------------------------------------------------------------------------------

PAGE = 1000      # Supabase returns at most 1,000 rows a request: anything bigger is read page by page
BATCH = 150      # user ids per .in_() filter (the URL has a length limit)


def _all(make):
    """Every row of a query, page by page. make() builds the query (it must be ordered, so pages don't overlap)."""
    out, start = [], 0
    while True:
        rows = make().range(start, start + PAGE - 1).execute().data or []
        out += rows
        if len(rows) < PAGE:
            return out
        start += PAGE


def _batches(ids):
    ids = list(ids)
    for i in range(0, len(ids), BATCH):
        yield ids[i:i + BATCH]


def _played_since(uids, since):
    """{user_id: weeks completed since `since`}."""
    out = {}
    for ids in _batches(uids):
        rows = _all(lambda: supabase.table('player_weeks').select('user_id, week').in_('user_id', ids).eq('status', 'completed')
                    .gte('completed_at', since.isoformat()).order('user_id').order('week'))
        for r in rows:
            out[str(r['user_id'])] = out.get(str(r['user_id']), 0) + 1
    return out


def _lives(uids):
    from app.game import life as life_mod
    lives, clocks = [], {}
    for ids in _batches(uids):
        lives += supabase.table('player_lives').select('user_id, start_age, background').in_('user_id', ids).eq('is_current', True).execute().data or []
        clocks.update({str(c['user_id']): int(c['week']) for c in
                       supabase.table('player_game_clock').select('user_id, week').in_('user_id', ids).execute().data or []})
    out = {}
    for l in lives:
        uid = str(l['user_id'])
        info = life_mod.background_info(l.get('background')) or life_mod.ORIGINAL
        age = life_mod.age_at(clocks.get(uid, 1), l['start_age'])['years']
        out[uid] = {'age': age, 'years': max(0, int(age) - int(l['start_age'] or age)),
                    'background': f"{info['emoji']} {_start_line(l.get('background'), info)}"}
    return out


def _start_line(key, info):
    return {'rich_parents': 'Started with family money', 'inheritance': 'Started with an inheritance',
            'family_business': 'Grew up in the family business', 'student_loans': 'Started in student debt',
            'moved_out_17': 'Started with nothing', 'scholarship': 'Started on a scholarship',
            'connected': 'Started with the right contacts'}.get(key, f"Started as {info['name']}")


def _source(uid, net_worth, startup_row, founder):
    """Where the money came from: the biggest part of their net worth."""
    from app.game import homes, land
    from app.game import startup_engine as E
    exits = [h for h in (founder or {}).get('history') or [] if h.get('outcome') in ('sold', 'acquihire', 'listed') and float(h.get('you_got') or 0) > 0]
    best = max(exits, key=lambda h: float(h.get('you_got') or 0)) if exits else None
    paper = E.paper_value(startup_row['state'], startup_row.get('holders') or []) if startup_row else 0
    parts = {}
    try:
        parts['property'] = float(homes.total_value(uid)) + float(land.total_value(uid))
    except Exception:
        parts['property'] = 0
    assets = supabase.table('user_assets').select('value, asset_type').eq('user_id', uid).execute().data or []
    parts['businesses'] = sum(float(a.get('value') or 0) for a in assets if (a.get('asset_type') or '') == 'business')
    parts['investing'] = sum(float(a.get('value') or 0) for a in assets if (a.get('asset_type') or '') != 'business')
    if best and float(best['you_got']) >= max(parts.values()) and float(best['you_got']) >= paper:
        took = round(float(best.get('years') or 0))
        after = f" after {took} year{'' if took == 1 else 's'}" if took >= 1 else ''
        if best['outcome'] == 'listed':
            return {'kind': 'exit', 'label': f"Took {best['name']} public{after}", 'company': best['name']}
        return {'kind': 'exit', 'label': f"Founder of {best['name']}, sold{after}", 'company': best['name']}
    if startup_row and paper >= max(parts.values()):
        return {'kind': 'founder', 'label': f"Founder of {startup_row['name']}", 'company': startup_row['name']}
    top = max(parts, key=parts.get)
    if parts[top] < 0.3 * float(net_worth):
        top = 'career'
    return {'kind': top, 'label': SOURCE_LABEL[top]}


def _listed():
    """{founder: their biggest company on the market {name, sector, value}}, while they still hold shares in it. (Without
    it the list still comes out.)"""
    from app.game import startup_engine as E
    out = {}
    try:
        held = {str(h['listing_id']) for h in _all(lambda: supabase.table('startup_shares').select('listing_id').eq('status', 'held')
                                                   .is_('pledge_id', 'null').order('id'))}
        for l in _all(lambda: supabase.table('startup_listings').select('id, founder_id, company, price').eq('status', 'open').order('id')):
            if str(l['id']) not in held:
                continue
            uid, value = str(l['founder_id']), float(l['price']) * E.LISTING_SHARES
            if value > out.get(uid, {'value': 0})['value'] and l['company'].get('sector') in E.SECTORS:
                out[uid] = {'name': l['company'].get('name'), 'sector': l['company']['sector'], 'value': value}
    except Exception as e:
        logger.warning(f'Listed companies left out of the Rich List: {e}')
    return out


def _ranked(rows, key, size):
    rows = sorted(rows, key=lambda r: -r[key])
    return rows[:size] if size else rows


def build(since, prev_entries):
    """The lists for a new issue: {list: [entry, ...]} (entries without issue_id)."""
    from app.game import startup_engine as E
    profiles = _all(lambda: supabase.table('profiles').select('user_id, net_worth').gte('net_worth', UNDER30_MIN).order('user_id'))
    running = _all(lambda: supabase.table('startups').select('*').eq('status', 'running').order('id'))
    listed = _listed()
    uids = list({str(p['user_id']) for p in profiles} | {str(r['founder_id']) for r in running} | set(listed))
    if not uids:
        return {k: [] for k in LISTS}
    played = _played_since(uids, since)
    active = {u for u in uids if played.get(u, 0) >= MIN_WEEKS_PLAYED}
    lives = _lives(list(active)) if active else {}
    anon, founders = set(), {}
    for ids in _batches(active):
        anon |= {str(p['user_id']) for p in supabase.table('rich_list_prefs').select('user_id').in_('user_id', ids)
                 .eq('anonymous', True).execute().data or []}
        founders.update({str(f['user_id']): f for f in supabase.table('player_founder').select('*').in_('user_id', ids).execute().data or []})
    startup_of = {str(r['founder_id']): r for r in running}
    worth = {str(p['user_id']): float(p['net_worth'] or 0) for p in profiles}

    people = []
    for uid in active:
        if uid not in lives:
            continue
        people.append({'user_id': uid, 'net_worth': worth.get(uid, 0.0), 'age': lives[uid]['age'], 'years': lives[uid].get('years'),
                       'start_background': lives[uid]['background'], 'anonymous': uid in anon})
    sources = {}

    def src(p):
        if p['user_id'] not in sources:
            sources[p['user_id']] = _source(p['user_id'], p['net_worth'], startup_of.get(p['user_id']), founders.get(p['user_id']))
        return sources[p['user_id']]

    lists = {
        'rich': _ranked([dict(p, value=p['net_worth']) for p in people if p['net_worth'] >= RICH_MIN], 'value', LISTS['rich']['size']),
        'under30': _ranked([dict(p, value=p['net_worth']) for p in people if p['net_worth'] >= UNDER30_MIN and p['age'] < 30], 'value', LISTS['under30']['size']),
        'billionaires': _ranked([dict(p, value=p['net_worth']) for p in people if p['net_worth'] >= BILLION], 'value', None),
    }
    fts = []
    for p in people:
        r = startup_of.get(p['user_id'])
        if not r:
            continue
        val = E.marked_post(r['state'])
        if val <= 0:
            continue
        fts.append(dict(p, value=val, source={'kind': 'startup', 'label': f"{r['name']} · {E.SECTORS[r['sector']]['label']} · {E.STAGE_LABEL[r['state']['stage']]}",
                                              'company': r['name'], 'sector': r['sector'], 'stage': E.STAGE_LABEL[r['state']['stage']],
                                              'company_years': round(int(r['state'].get('age_weeks') or 0) / 52, 1)}))
    # Companies on the market, at today's price: a founder is listed once, with the bigger of what they run and what they took public.
    by = {f['user_id']: f for f in fts}
    for p in people:
        x = listed.get(p['user_id'])
        if x and x['value'] > by.get(p['user_id'], {'value': 0})['value']:
            by[p['user_id']] = dict(p, value=x['value'], source={'kind': 'startup', 'label': f"{x['name']} · {E.SECTORS[x['sector']]['label']} · Public",
                                                                 'company': x['name'], 'sector': x['sector'], 'stage': 'Public'})
    fts = list(by.values())
    lists['founders'] = _ranked(fts, 'value', LISTS['founders']['size'])

    out = {}
    for key, rows in lists.items():
        prev = {e['user_id']: e['rank'] for e in prev_entries if e['list'] == key}
        entries = []
        for i, p in enumerate(rows):
            e = {'list': key, 'rank': i + 1, 'user_id': p['user_id'], 'net_worth': round(p['net_worth'], 2), 'value': round(p['value'], 2),
                 'source': {**(p.get('source') or src(p)), 'years': p.get('years')}, 'start_background': p['start_background'], 'age': p['age'],
                 'prev_rank': prev.get(p['user_id']), 'anonymous': p['anonymous'], 'tags': []}
            if e['prev_rank'] is None:
                e['tags'].append('new')
            entries.append(e)
        if entries:
            youngest = min(entries, key=lambda e: e['age'])
            youngest['tags'].append('youngest')
            risers = [e for e in entries if e['prev_rank'] and e['prev_rank'] - e['rank'] >= 3]
            if risers:
                max(risers, key=lambda e: e['prev_rank'] - e['rank'])['tags'].append('riser')
        out[key] = entries
    return out


def publish(force=False, now=None):
    """Publish the next issue if it's due (13 days after the last one). Returns {'published': number} or {'skipped': why}."""
    now = now or _now()
    last = latest_issue()
    # (an hour's slack: the daily job runs a few seconds after the one that published, and must not slip a day)
    if last and not force and now < _parse(last['next_at']) - timedelta(hours=1):
        return {'skipped': 'not due', 'next_at': last['next_at']}
    number = int(last['number']) + 1 if last else 1
    since = _parse(last['published_at']) if last else now - EVERY
    prev_entries = supabase.table('rich_list_entries').select('list, rank, user_id').eq('issue_id', last['id']).execute().data or [] if last else []
    lists = build(since, prev_entries)
    issue = {'number': number, 'title': f'The Rich List · No. {number}', 'published_at': now.isoformat(), 'next_at': (now + EVERY).isoformat()}
    try:
        row = supabase.table('rich_list_issues').insert(issue).execute().data[0]
    except Exception as e:   # another run published it at the same moment
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            return {'skipped': 'already published'}
        raise
    entries = [dict(e, issue_id=row['id']) for es in lists.values() for e in es]
    try:
        for i in range(0, len(entries), 200):
            supabase.table('rich_list_entries').insert(entries[i:i + 200]).execute()
    except Exception:
        # Half an issue must never stand: remove it (its entries go with it), so tomorrow's run publishes it whole.
        supabase.table('rich_list_issues').delete().eq('id', row['id']).execute()
        raise
    try:
        _announce(number, lists, prev_entries, since)
    except Exception as e:
        logger.warning(f'Rich List pushes failed: {e}')
    return {'published': number, 'entries': {k: len(v) for k, v in lists.items()}}


def _announce(number, lists, prev_entries, since):
    """Everyone who played since the last issue hears it's out; listed players get their own line; drop-offs are told."""
    from app.services.push_notification_service import ExpoPushService
    title = f'The Rich List No. {number}'
    listed = {}
    for key in ('billionaires', 'rich', 'under30', 'founders'):
        for e in lists[key]:
            listed.setdefault(e['user_id'], (key, e['rank']))
    rows = _all(lambda: supabase.table('player_weeks').select('user_id, week').eq('status', 'completed')
                .gte('completed_at', since.isoformat()).order('user_id').order('week'))
    audience = {str(r['user_id']) for r in rows}
    dropped = {e['user_id']: e['rank'] for e in prev_entries if e['list'] == 'rich'}
    msgs = []
    for uid in audience:
        if uid in listed:
            key, rank = listed[uid]
            body = f"You made {LISTS[key]['title']} at #{rank}. 📰"
        elif uid in dropped:
            body = f"You dropped off The Rich List this time. You were #{dropped[uid]}."
        else:
            body = 'See who made it. 📰'
        msgs.append({'user_id': uid, 'title': f'📰 {title} is out', 'body': body, 'data': {'screen': '/leaderboard'}})
    if msgs:
        ExpoPushService.send_notifications_to_users(supabase, msgs, notification_type='rich_list')


# --- reading it ---------------------------------------------------------------------------------------

def _people(entries):
    """(profiles, avatars) of everyone in these entries, by id."""
    ids = list(dict.fromkeys(str(e['user_id']) for e in entries))

    def looks():
        try:
            from app.game.life import avatars_for
            return avatars_for(ids)
        except Exception:
            return {}
    avatars, *batches = parallel(looks, *[
        (lambda b=b: supabase.table('profiles').select('user_id, username, profile_picture_url').in_('user_id', b).execute().data or [])
        for b in _batches(ids)])
    return {str(p['user_id']): p for rows in batches for p in rows}, avatars


def _display(entries, people=None):
    """Entries with name, photo and avatar (hidden for anonymous ones). people: from _people, when already read."""
    profs, avatars = people or _people(entries)
    out = []
    for e in sorted(entries, key=lambda e: e['rank']):
        p = profs.get(str(e['user_id']), {})
        anon = bool(e.get('anonymous'))
        prev = e.get('prev_rank')
        out.append({
            'rank': e['rank'], 'user_id': None if anon else str(e['user_id']), 'anonymous': anon,
            'username': 'Anonymous' if anon else p.get('username') or 'A player',
            'profile_picture_url': None if anon else p.get('profile_picture_url'),
            'avatar': None if anon else (avatars.get(str(e['user_id'])) or {}).get('avatar'),
            'net_worth': float(e['net_worth']), 'value': float(e['value']), 'source': e.get('source') or {},
            'start_background': e.get('start_background'), 'age': e.get('age'), 'tags': e.get('tags') or [],
            'change': None if prev is None else prev - e['rank'],
        })
    return out


def _rung(nw):
    """The next goal on the live ranking: your place, and what passes the next 10 players. None if nobody's ahead."""
    try:
        ahead, nxt = parallel(
            lambda: supabase.table('profiles').select('id', count='exact', head=True).gt('net_worth', nw).execute().count or 0,   # the count only
            lambda: supabase.table('profiles').select('net_worth').gt('net_worth', nw).order('net_worth').limit(10).execute().data or [])
    except Exception as e:
        logger.warning(f'Live rank for the Rich List failed: {e}')
        return None
    if not nxt:
        return None
    # A goal within reach: the furthest of the next 10 that's at most double your worth (or $25k more).
    reach = max(2 * max(0.0, nw), nw + 25_000)
    n = max([i + 1 for i, r in enumerate(nxt) if float(r['net_worth']) <= reach] or [1])
    target = float(nxt[n - 1]['net_worth'])
    if target <= 0:          # still in debt: a goal below zero reads badly; the long goal shows instead
        return None
    return {'rank': ahead + 1, 'target': target, 'passes': n,
            'text': f"You're #{ahead + 1:,} on the live ranking. {fmt(max(1, target - nw))} more passes {n} player{'' if n == 1 else 's'}."}


def _founders_hook(uid, entries, running):
    """Founders to watch has no money bar: the one list a player can reach by starting a company. None if you're on it.
    running: their company, as (row or None,), or None if it couldn't be read."""
    from app.game import startup_engine as E
    on = [e for e in entries if e['list'] == 'founders']
    if any(str(e['user_id']) == str(uid) for e in on):
        return None
    size = LISTS['founders']['size']
    open_ = max(0, size - len(on))
    cutoff = min((float(e['value']) for e in on), default=0.0) if open_ == 0 else 0.0
    places = f"{open_} open place{'' if open_ == 1 else 's'}"
    if running is None:         # unknown: say nothing rather than tell a founder to start a company
        return None
    row = running[0]
    if not row:
        text = (f"Founders to watch has {places}. Start a company and raise a round to get on it." if open_
                else f"Founders to watch starts at a {fmt(cutoff)} valuation. Start a company to get on it.")
        return {'text': text, 'open': open_, 'cta': 'Start a company'}
    val = E.marked_post(row['state'])
    if val <= 0:
        text = f"Founders to watch ranks startups by their last round. Raise one for {row['name']} to get on it ({places})."
    elif open_ or val >= cutoff:
        text = f"{row['name']} is valued at {fmt(val)}: on track for Founders to watch. Keep playing to be in the next issue."
    else:
        text = f"{row['name']} is valued at {fmt(val)}. Founders to watch starts at {fmt(cutoff)}."
    return {'text': text, 'open': open_, 'cta': f"Open {row['name']}"}


def _age(uid):
    try:
        return _lives([str(uid)]).get(str(uid), {}).get('age')
    except Exception:
        return None


def _worth(uid):
    p = supabase.table('profiles').select('net_worth').eq('user_id', str(uid)).limit(1).execute().data
    return float((p[0] if p else {}).get('net_worth') or 0)


def _running(uid):
    """Their company, as (row or None,), or None if it couldn't be read."""
    try:
        from app.game import startup
        return (startup.current(uid),)
    except Exception as e:
        logger.warning(f'Startup lookup for the Founders to watch card ({uid}) failed: {e}')
        return None


def _next_goal(uid, nw):
    """(age, the next goal on the live ranking), which only a player far from $1M is shown."""
    return (None, None) if nw >= UNDER30_MIN else parallel(lambda: _age(uid), lambda: _rung(nw))


def _place(uid, issue, entries, prefs, nw, goal_info):
    mine = [e for e in entries if str(e['user_id']) == str(uid)]
    if mine:
        order = ('billionaires', 'rich', 'under30', 'founders')
        e = min(mine, key=lambda e: order.index(e['list']))
        prev = e.get('prev_rank')
        change = None if prev is None else prev - e['rank']
        if e.get('anonymous'):
            return {'kind': 'anonymous', 'text': f"You're listed as Anonymous (#{e['rank']} on {LISTS[e['list']]['title']})", 'rank': e['rank'], 'list': e['list'], 'change': change}
        shared = prefs.get('shared_issue') == issue.get('number')
        return {'kind': 'listed', 'text': f"You're #{e['rank']} on {LISTS[e['list']]['title']} No. {issue['number']}", 'rank': e['rank'],
                'list': e['list'], 'list_title': LISTS[e['list']]['title'], 'change': change, 'can_share': not shared and 'id' in issue}
    if nw >= RICH_MIN:
        return {'kind': 'close', 'text': f"You're worth {fmt(nw)}. Play {MIN_WEEKS_PLAYED} weeks before the next issue to be on it",
                'net_worth': nw, 'target': RICH_MIN, 'progress': 1.0}
    if nw >= UNDER30_MIN:
        return {'kind': 'close', 'text': f"You're {fmt(RICH_MIN - nw)} away from The Rich List", 'net_worth': nw, 'target': RICH_MIN,
                'progress': min(1.0, nw / RICH_MIN)}
    # Far from $1M: the long goal fits your age, and the bar shows a goal you can reach soon (the next 10 players).
    age, rung = goal_info
    goal = (f"30 under 30 starts at $1M. You're at {fmt(max(0, nw))}." if age is None or age < 30
            else f"The Rich List starts at $10M. You're at {fmt(max(0, nw))}.")
    if not rung:
        target = UNDER30_MIN if age is None or age < 30 else RICH_MIN
        return {'kind': 'far', 'text': goal, 'net_worth': nw, 'target': target, 'progress': max(0.0, min(1.0, nw / target))}
    return {'kind': 'far', 'text': rung['text'], 'goal': goal, 'live_rank': rung['rank'], 'net_worth': nw, 'target': rung['target'],
            'progress': max(0.0, min(1.0, nw / rung['target'])) if rung['target'] > 0 else 0.0}


def _prefs(uid):
    rows = supabase.table('rich_list_prefs').select('*').eq('user_id', str(uid)).limit(1).execute().data
    return rows[0] if rows else {'user_id': str(uid), 'anonymous': False, 'seen_issue': None}


def view(uid):
    """The Worth tab: the cover, your place, the side lists and who on the live ranking is in this issue."""
    issue, prefs, nw, running = parallel(latest_issue, lambda: _prefs(uid), lambda: _worth(uid), lambda: _running(uid))
    entries, goal_info = parallel(
        lambda: (supabase.table('rich_list_entries').select('*').eq('issue_id', issue['id']).execute().data or []) if issue else [],
        lambda: _next_goal(uid, nw))
    me = {**_place(uid, issue or {'number': 1}, entries, prefs, nw, goal_info), 'founders': _founders_hook(uid, entries, running)}
    if not issue:
        return {'issue': None, 'anonymous': bool(prefs.get('anonymous')), 'lists': [{'key': k, **v} for k, v in LISTS.items()],
                'me': me, 'listed_ids': [], 'reveal': False}
    by = {k: [e for e in entries if e['list'] == k] for k in LISTS}
    first = {k: sorted(by[k], key=lambda e: e['rank'])[:3 if k == 'rich' else 1] for k in LISTS}
    people = _people([e for top in first.values() for e in top])
    cover = _display(first['rich'], people)
    side = [{'key': k, **LISTS[k], 'count': len(by[k]), 'top': (_display(first[k], people) or [None])[0]}
            for k in ('under30', 'founders', 'billionaires')]
    days = max(0, (_parse(issue['next_at']) - _now()).days + (1 if (_parse(issue['next_at']) - _now()).seconds else 0))
    return {
        'issue': {'number': issue['number'], 'title': issue['title'], 'published_at': issue['published_at'], 'next_at': issue['next_at'],
                  'days_to_next': days, 'size': len(by['rich'])},
        'cover': cover, 'side': side, 'me': me,
        'listed_ids': sorted({str(e['user_id']) for e in entries if not e.get('anonymous')}),
        'reveal': prefs.get('seen_issue') != issue['number'], 'anonymous': bool(prefs.get('anonymous')),
        'lists': [{'key': k, **v} for k, v in LISTS.items()],
    }


def _runs_startup(uid):
    """True / False, or None if it couldn't be checked (the app then shows no "Start yours" links)."""
    try:
        from app.game import startup
        return bool(startup.current(uid))
    except Exception as e:
        logger.warning(f'Startup lookup for the Rich List ({uid}) failed: {e}')
        return None


def list_view(uid, key):
    if key not in LISTS:
        raise ValueError('Unknown list')
    issue = latest_issue()
    if not issue:
        return {'issue': None, 'list': {'key': key, **LISTS[key]}, 'entries': [], 'anonymous': bool(_prefs(uid).get('anonymous')),
                'you_run_startup': _runs_startup(uid), 'you': None}
    entries = supabase.table('rich_list_entries').select('*').eq('issue_id', issue['id']).eq('list', key).execute().data or []
    shown, prefs, runs = parallel(lambda: _display(entries), lambda: _prefs(uid), lambda: _runs_startup(uid))
    return {'issue': {'number': issue['number'], 'title': issue['title'], 'published_at': issue['published_at'], 'next_at': issue['next_at']},
            'list': {'key': key, **LISTS[key]}, 'entries': shown, 'anonymous': bool(prefs.get('anonymous')),
            'you_run_startup': runs, 'you': _you_in(uid, entries)}


def _save_prefs(uid, **fields):
    supabase.table('rich_list_prefs').upsert({**_prefs(uid), **fields, 'user_id': str(uid), 'updated_at': _now().isoformat()},
                                             on_conflict='user_id').execute()


def seen(uid):
    issue = latest_issue()
    if issue:
        _save_prefs(uid, seen_issue=issue['number'])
    return {'ok': True}


def set_anonymous(uid, anonymous):
    """Takes effect from the next issue (this one is printed), and hides you on the current one at once."""
    _save_prefs(uid, anonymous=bool(anonymous))
    issue = latest_issue()
    if issue:
        supabase.table('rich_list_entries').update({'anonymous': bool(anonymous)}).eq('issue_id', issue['id']).eq('user_id', str(uid)).execute()
    return view(uid)


def _you_in(uid, entries):
    """Your own row in a list (for the sticky "You" row), even when you're listed as Anonymous."""
    mine = next((e for e in entries if str(e['user_id']) == str(uid)), None)
    return mine and {'rank': mine['rank'], 'value': float(mine['value']), 'anonymous': bool(mine.get('anonymous'))}


def share(uid):
    """Tell people you made the list: a line on your profile, your followers, your squad's feed. Once an issue."""
    issue = latest_issue()
    if not issue:
        raise ValueError('There is no issue yet.')
    mine = [b for b in badges(uid)]
    if not mine:
        raise ValueError("You're not on this issue (or you're listed as Anonymous).")
    order = ('billionaires', 'rich', 'under30', 'founders')
    b = min(mine, key=lambda b: order.index(b['list']))
    if _prefs(uid).get('shared_issue') == issue['number']:
        return view(uid)
    _save_prefs(uid, shared_issue=issue['number'])
    item = f"{b['title']} No. {issue['number']} at #{b['rank']}"
    from app.services.push_notification_service import ExpoPushService
    ExpoPushService.notify_followers_of_financial_move(supabase, str(uid), 'rich_list', item)
    try:
        from app.game import squads
        m = squads.membership(uid)
        if m:
            squads._post(m['squad_id'], uid, 'rich_list', b['emoji'], f"made {item}")
    except Exception as e:
        logger.warning(f'Rich List squad post for {uid} failed: {e}')
    return view(uid)


def badges(uid):
    """For the profile: the lists you're on in the current issue [{list, emoji, title, rank}]."""
    issue = latest_issue()
    if not issue:
        return []
    rows = supabase.table('rich_list_entries').select('list, rank, anonymous').eq('issue_id', issue['id']).eq('user_id', str(uid)).execute().data or []
    return [{'list': r['list'], 'emoji': LISTS[r['list']]['emoji'], 'title': LISTS[r['list']]['title'], 'rank': r['rank']}
            for r in rows if not r.get('anonymous')]
