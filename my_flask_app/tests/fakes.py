"""
In-memory stand-in for the supabase-py client, for route and job tests.

Supports the query-builder subset the app uses:
    table(name).select(...).eq/neq/gt/gte/lt/lte/in_/is_(...)
        .or_('col.is.null,col.lt.x').order(col, desc=...).limit(n).single().execute()
    .insert(row|rows) .update(values) .delete() .upsert(row)
    rpc(name, params).execute()   (adjust_sanity is built in; stub others)

Rows are plain dicts held in `fake.tables[name]`. Embedded joins such as
'integrated_missions!mission_id(name, duration_months)' are not resolved:
tests store the nested dict on the row directly, exactly as PostgREST
would return it.
"""
import copy
import itertools
import types
import uuid


MAX_ROWS = 1000   # like the real database: more rows than this are cut off, without an error


class FakeAPIError(Exception):
    """Mirrors postgrest's APIError for .single() on zero or many rows."""


class _Result(types.SimpleNamespace):
    pass


class _Query:
    def __init__(self, fake, table):
        self.fake = fake
        self.table = table
        self.filters = []
        self.op = 'select'
        self.payload = None
        self.is_single = False
        self.order_by = None
        self.limit_n = None
        self.offset_n = 0
        self.count_mode = None

    # -- builders -------------------------------------------------------------
    def select(self, *_cols, count=None, **_kw):
        self.count_mode = count
        return self

    def _filter(self, fn):
        self.filters.append(fn)
        return self

    def eq(self, col, val):
        return self._filter(lambda r: _norm(r.get(col)) == _norm(val))

    def neq(self, col, val):
        return self._filter(lambda r: _norm(r.get(col)) != _norm(val))

    def gt(self, col, val):
        return self._filter(lambda r: r.get(col) is not None and r.get(col) > val)

    def gte(self, col, val):
        return self._filter(lambda r: r.get(col) is not None and r.get(col) >= val)

    def lt(self, col, val):
        return self._filter(lambda r: r.get(col) is not None and r.get(col) < val)

    def lte(self, col, val):
        return self._filter(lambda r: r.get(col) is not None and r.get(col) <= val)

    def ilike(self, col, pattern):
        """SQL ILIKE with % wildcards (escapes ignored: tests don't need them)."""
        import re
        rx = re.compile('^' + '.*'.join(re.escape(p) for p in pattern.split('%')) + '$', re.I | re.S)
        return self._filter(lambda r: r.get(col) is not None and bool(rx.match(str(r.get(col)))))

    def in_(self, col, vals):
        vals = {_norm(v) for v in vals}
        return self._filter(lambda r: _norm(r.get(col)) in vals)

    def is_(self, col, val):
        target = None if val in (None, 'null') else val
        return self._filter(lambda r: r.get(col) is target)

    @property
    def not_(self):
        outer = self

        class _Not:
            def is_(self, col, val):
                target = None if val in (None, 'null') else val
                return outer._filter(lambda r: r.get(col) is not target)

        return _Not()

    def or_(self, expr):
        """PostgREST or-filter, e.g. 'col.is.null,col.lt.2026-01-01T00:00:00'."""
        tests = []
        for part in expr.split(','):
            col, op, val = part.split('.', 2)
            if op == 'is':
                target = None if val == 'null' else val
                tests.append(lambda r, c=col, t=target: r.get(c) is t)
            elif op in _OPS:
                tests.append(lambda r, c=col, o=op, v=val: r.get(c) is not None and _OPS[o](str(r.get(c)), v))
            else:
                raise NotImplementedError(f'or_ operator {op}')
        return self._filter(lambda r: any(t(r) for t in tests))

    def order(self, col, desc=False, **_kw):
        self.order_by = (col, desc)
        return self

    def limit(self, n):
        self.limit_n = n
        return self

    def range(self, start, end):
        """Rows start..end inclusive, like PostgREST paging."""
        self.offset_n, self.limit_n = start, end - start + 1
        return self

    def single(self):
        self.is_single = True
        return self

    def maybe_single(self):
        self.is_single = 'maybe'
        return self

    def insert(self, payload):
        self.op, self.payload = 'insert', payload
        return self

    def upsert(self, payload, on_conflict=None, **_kw):
        self.op, self.payload = 'upsert', payload
        self.conflict = [c.strip() for c in on_conflict.split(',')] if on_conflict else []
        return self

    def update(self, payload):
        self.op, self.payload = 'update', payload
        return self

    def delete(self):
        self.op = 'delete'
        return self

    # -- execution ------------------------------------------------------------
    def _matching(self, rows):
        return [r for r in rows if all(f(r) for f in self.filters)]

    def execute(self):
        rows = self.fake.tables.setdefault(self.table, [])
        self.fake.calls.append((self.op, self.table, copy.deepcopy(self.payload)))

        if self.op in ('insert', 'upsert'):
            new = self.payload if isinstance(self.payload, list) else [self.payload]
            out = []
            for item in new:
                keys = getattr(self, 'conflict', [])
                old = next((r for r in rows if keys and all(_norm(r.get(k)) == _norm(item.get(k)) for k in keys)), None)
                if old is not None:
                    old.update(item)
                    out.append(old)
                    continue
                row = {'id': str(uuid.uuid4()), **item}
                rows.append(row)
                out.append(row)
            return _Result(data=out, count=len(out))

        match = self._matching(rows)
        if self.op == 'update':
            for r in match:
                r.update(self.payload)
            return _Result(data=match, count=len(match))
        if self.op == 'delete':
            for r in match:
                rows.remove(r)
            return _Result(data=match, count=len(match))

        if self.order_by:
            col, desc = self.order_by
            match = sorted(match, key=lambda r: (r.get(col) is None, r.get(col)), reverse=desc)
        if self.offset_n:
            match = match[self.offset_n:]
        match = match[: min(MAX_ROWS, MAX_ROWS if self.limit_n is None else self.limit_n)]
        total = len(match)
        if self.is_single:
            if len(match) != 1:
                if self.is_single == 'maybe' and not match:
                    return _Result(data=None, count=0)
                raise FakeAPIError(f'{self.table}: expected 1 row, got {len(match)}')
            return _Result(data=match[0], count=1)
        return _Result(data=match, count=total)


_OPS = {
    'eq': lambda a, b: a == b,
    'neq': lambda a, b: a != b,
    'lt': lambda a, b: a < b,
    'lte': lambda a, b: a <= b,
    'gt': lambda a, b: a > b,
    'gte': lambda a, b: a >= b,
}


def _adjust_sanity(fake, p_user_id, p_delta):
    """Mirrors public.adjust_sanity: clamp 0..100, return the new value."""
    for row in fake.rows('profiles'):
        if _norm(row.get('user_id')) == _norm(p_user_id):
            row['sanity'] = max(0, min(100, int(row.get('sanity', 100)) + int(p_delta)))
            return row['sanity']
    return None


def _chat_react(fake, p_message, p_user, p_emoji):
    """Mirrors public.chat_react: set or clear one person's reaction, return the reactions."""
    for row in fake.rows('chat_messages'):
        if _norm(row.get('id')) == _norm(p_message):
            r = dict(row.get('reactions') or {})
            if p_emoji is None:
                r.pop(str(p_user), None)
            else:
                r[str(p_user)] = p_emoji
            row['reactions'] = r
            return r
    return None


def _ts(v):
    from datetime import datetime
    return datetime.fromisoformat(str(v).replace('Z', '+00:00'))


def _startup_pledge(fake, p_raise, p_user, p_amount, p_max):
    """Mirrors public.startup_pledge (20270109000000_backer_rounds.sql)."""
    from datetime import datetime, timezone
    from app.services.balance_service import BalanceService
    r = next((x for x in fake.rows('startup_raises') if x['id'] == p_raise), None)
    if not r or r['status'] != 'open' or _ts(r['closes_at']) <= datetime.now(timezone.utc):
        raise FakeAPIError('ROUND_CLOSED')
    if r['founder_id'] == p_user:
        raise FakeAPIError('OWN_STARTUP')
    if r['raised'] + p_amount > r['goal']:
        raise FakeAPIError('ROUND_FULL')
    p = next((x for x in fake.rows('startup_pledges') if x['raise_id'] == p_raise and x['user_id'] == p_user), None)
    had = p['amount'] if p and p['status'] == 'held' else 0
    if had + p_amount > p_max:
        raise FakeAPIError('OVER_LIMIT')
    BalanceService.subtract_balance(p_user, p_amount, f"Backing {r['company']['name']}", category='startup_backing')
    if p:
        p.update(amount=had + p_amount, status='held', returned=0)
    else:
        fake.table('startup_pledges').insert({'raise_id': p_raise, 'startup_id': r['startup_id'], 'founder_id': r['founder_id'], 'user_id': p_user,
                                              'amount': p_amount, 'status': 'held', 'returned': 0,
                                              'created_at': datetime.now(timezone.utc).isoformat()}).execute()
    r['raised'] += p_amount
    return r['raised']


def _startup_pledge_settle(fake, p_pledge, p_from, p_to, p_amount, p_reason):
    """Mirrors public.startup_pledge_settle."""
    from datetime import datetime, timedelta, timezone
    from app.services.balance_service import BalanceService
    p = next((x for x in fake.rows('startup_pledges') if x['id'] == p_pledge), None)
    if not p or p['status'] != p_from:
        return False
    r = next(x for x in fake.rows('startup_raises') if x['id'] == p['raise_id'])
    if p_to == 'withdrawn' and not (r['status'] == 'open' and _ts(r['closes_at']) > datetime.now(timezone.utc) + timedelta(hours=24)):
        raise FakeAPIError('TOO_LATE')
    if p_from == 'held':
        p_amount = 0 if p_to == 'left' else p['amount']
        if r['status'] == 'open':
            r['raised'] -= p['amount']
    p.update(status=p_to, returned=p_amount or 0)
    if p_amount and p_amount > 0:
        BalanceService.add_balance(p['user_id'], round(p_amount, 2), p_reason, category='startup_backing')
    return True


def _startup_go_public(fake, p_startup, p_seen, p_week, p_state, p_outcome, p_listing, p_shares):
    """Mirrors public.startup_go_public (20270120000000_startup_listings.sql)."""
    c = next((x for x in fake.rows('startups') if x['id'] == p_startup), None)
    if not c or c['status'] != 'running' or c['updated_at'] != p_seen:
        return False
    fake.table('startup_listings').insert({**p_listing, 'startup_id': c['id'], 'founder_id': c['founder_id'], 'first_price': p_listing['price'], 'day': 0,
                                           'status': 'open', 'opened_at': None}).execute()
    fake.table('startup_listing_prices').insert({'listing_id': p_listing['id'], 'day': 0, 'price': p_listing['price'], 'news': None}).execute()
    pledges = {p['id']: p for p in fake.rows('startup_pledges') if p['startup_id'] == c['id'] and p['status'] == 'invested'}
    for x in p_shares:
        if x['pledge_id'] and x['pledge_id'] not in pledges:
            continue
        fake.table('startup_shares').insert({**x, 'listing_id': p_listing['id'], 'startup_id': c['id'], 'granted': x['shares'], 'paid': 0, 'status': 'held',
                                             'week_no': -1, 'week_sold': 0, 'created_at': p_listing['listed_at']}).execute()
        if x['pledge_id']:
            pledges[x['pledge_id']]['status'] = 'listed'
    for r in fake.rows('startup_raises'):
        if r['startup_id'] == c['id'] and r['status'] == 'funded':
            r.update(status='ended', settled_at=p_listing['listed_at'])
    c.update(status='listed', closed_week=p_week, state=p_state, outcome=p_outcome, offers=[], updated_at=p_listing['listed_at'])
    return True


def _startup_share_sell(fake, p_share, p_user, p_shares, p_price, p_held, p_reason, p_all=False):
    """Mirrors public.startup_share_sell."""
    from datetime import datetime, timezone
    from app.services.balance_service import BalanceService
    h = next((x for x in fake.rows('startup_shares') if x['id'] == p_share), None)
    l = h and next(x for x in fake.rows('startup_listings') if x['id'] == h['listing_id'])
    if not h or h['user_id'] != p_user or h['status'] != 'held' or l['status'] != 'open':
        raise FakeAPIError('SHARES_GONE')
    since = (datetime.now(timezone.utc) - _ts(l['opens_at'])).total_seconds()
    if since < 0:
        raise FakeAPIError('TOO_EARLY')
    price = h['locked_price'] or l['price']
    if price != p_price:
        raise FakeAPIError('PRICE_CHANGED')
    if h['shares'] != p_held:
        raise FakeAPIError('SHARES_CHANGED')
    if p_shares <= 0 or p_shares > h['shares']:
        raise FakeAPIError('BAD_SHARES')
    week = int(since // 604800)
    before = h['week_sold'] if h['week_no'] == week else 0
    if not h['pledge_id'] and not p_all and before + p_shares > h['granted'] / 4 + .01:
        raise FakeAPIError('QUARTER_SOLD')
    left, paid = round(h['shares'] - p_shares, 6), round(p_shares * price, 2)
    if h['most'] is not None and h['paid'] + paid >= h['most']:
        left, paid = 0, round(h['most'] - h['paid'], 2)
    h.update(shares=left, paid=round(h['paid'] + paid, 2), status='held' if left else 'sold', week_sold=before + p_shares, week_no=week)
    if not left and h['pledge_id']:
        next(p for p in fake.rows('startup_pledges') if p['id'] == h['pledge_id']).update(status='paid', returned=h['paid'])
    if paid > 0:
        BalanceService.add_balance(h['user_id'], paid, p_reason, category='startup_backing' if h['pledge_id'] else 'startup')
    return paid


def _startup_shares_leave(fake, p_user):
    """Mirrors public.startup_shares_leave."""
    mine = [h for h in fake.rows('startup_shares') if h['user_id'] == p_user and h['status'] == 'held']
    for h in mine:
        h.update(status='left', shares=0)
        for p in fake.rows('startup_pledges'):
            if p['id'] == h['pledge_id'] and p['status'] == 'listed':
                p.update(status='left', returned=h['paid'])
    return len(mine)


def _norm(v):
    return str(v) if isinstance(v, uuid.UUID) else v


class FakeSupabase:
    def __init__(self, tables=None):
        self.tables = tables if tables is not None else {}
        self.calls = []
        self.rpc_handlers = {'adjust_sanity': _adjust_sanity, 'chat_react': _chat_react,
                             'startup_pledge': _startup_pledge, 'startup_pledge_settle': _startup_pledge_settle,
                             'startup_go_public': _startup_go_public, 'startup_share_sell': _startup_share_sell,
                             'startup_shares_leave': _startup_shares_leave}
        self._ids = itertools.count(1)

    def table(self, name):
        return _Query(self, name)

    def rpc(self, name, params=None):
        handler = self.rpc_handlers.get(name)
        if handler is None:
            raise FakeAPIError(f'rpc {name} not stubbed')
        data = handler(self, **(params or {}))
        return types.SimpleNamespace(execute=lambda: _Result(data=data))

    # convenience
    def rows(self, table):
        return self.tables.setdefault(table, [])
