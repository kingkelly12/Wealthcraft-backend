"""
Fewer, faster trips to the database.

* parallel(f1, f2, ...): run independent Supabase reads at the same time. Each trip from Cloud Run to
  Supabase takes ~40-60 ms, and most endpoints used to make 10-40 of them one after another.
  Under gunicorn's gevent worker the threads are greenlets, so this is cheap.
  Each task gets its own Flask app context, so its own SQLAlchemy session: moving money recalculates
  net worth through one, and a session can't be used by two tasks at once. Don't pass a loaded model
  (a Profile) into a task; pass its id.

* start(fn): the same for one thing at a time: begin a read or a save now and wait for it later.

* cached(name, loader): catalogs that rarely change (homes for sale, items, businesses, courses,
  life events) are kept in memory for CATALOG_CACHE_SECONDS (default 300). A catalog edited in the
  SQL Editor shows up within 5 minutes. Tests set the variable to 0. One request loads it; others that
  arrive meanwhile wait for that load instead of starting their own.

* every_row(q1, q2, ...): all the rows of each query. Supabase returns at most 1,000 a request, without
  an error, so anything that can grow past that has to be read page by page.
"""
import contextlib
import contextvars
import logging
import os
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

import httpx
from flask import current_app, has_app_context

logger = logging.getLogger(__name__)

_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix='db')
# parallel() called from inside a parallel() task (ending a week moves money in its after-week tasks, and
# each move recalculates net worth with its own parallel reads) gets its own pool: a task waiting on the
# same pool it runs in could, under load, leave every worker waiting and none working. One level deeper
# than that runs inline, so nothing ever waits on a pool its own work needs.
_inner_pool = ThreadPoolExecutor(max_workers=32, thread_name_prefix='db-inner')
_depth = contextvars.ContextVar('parallel_depth', default=0)
# Loading a catalog (cached()) has a pool of its own. Requests waiting for that load can fill the two pools
# above, and the load must never wait behind them. What it starts runs its own reads inline, and a loader
# must not call cached() itself.
_load_pool = ThreadPoolExecutor(max_workers=6, thread_name_prefix='db-load')
_LOADING = -1


def _pool_at(depth):
    """(the pool to use from this depth, the depth its tasks run at)"""
    return (_load_pool, 2) if depth == _LOADING else (_pool if depth == 0 else _inner_pool, depth + 1)


def _at(depth, f):
    _depth.set(depth)
    if not has_app_context():
        return f()
    with current_app._get_current_object().app_context():   # its own database session, closed when it ends
        return f()


def parallel(*fns):
    """Call each function at once and return their results in order. The first error is raised."""
    depth = _depth.get()
    if len(fns) <= 1 or depth >= 2:
        return [f() for f in fns]
    pool, below = _pool_at(depth)
    # Each call runs in a copy of this context, so current_app and the request still work inside it.
    futures = [pool.submit(contextvars.copy_context().run, _at, below, f) for f in fns]
    return [f.result() for f in futures]


def start(fn):
    """
    Begin fn now, at the same time as whatever comes next; .result() waits for it (and raises its error).
    Same rules as parallel(). Whoever starts it must wait for it before the request ends.
    """
    depth = _depth.get()
    if depth >= 2:
        done = Future()
        try:
            done.set_result(fn())
        except Exception as e:
            done.set_exception(e)
        return done
    pool, below = _pool_at(depth)
    return pool.submit(contextvars.copy_context().run, _at, below, fn)


# --- reading more than 1,000 rows -----------------------------------------------------------------
PAGE = 1000


def _page(make, at):
    for tries_left in (2, 1, 0):
        try:
            return make().range(at, at + PAGE - 1).execute().data or []
        except httpx.TransportError:   # a dropped connection: reading again is harmless
            if not tries_left:
                raise


def every_row(*makes, pages=1):
    """
    All the rows of each query: a list for one query, a list of lists for several. Each make() builds its
    query, ordered by something unique so that pages don't overlap. `pages` is how many to ask for at once
    to begin with (a guess that's too low only costs another round).
    """
    out, at, ask = [[] for _ in makes], 0, pages
    going = list(range(len(makes)))
    while going:
        want = [(i, at + k * PAGE) for i in going for k in range(ask)]
        got = parallel(*[(lambda i=i, start=start: _page(makes[i], start)) for i, start in want])
        last = {}
        for (i, _), rows in zip(want, got):
            out[i] += rows
            last[i] = len(rows)
        going = [i for i in going if last[i] == PAGE]
        at, ask = at + ask * PAGE, 3
    return out[0] if len(makes) == 1 else out


# --- counting trips to the database ---------------------------------------------------------------
_trips = contextvars.ContextVar('db_trips', default=None)
_counting_installed = False
_install_lock = threading.Lock()


def _install_counter():
    """Count every HTTP request the Supabase client makes (it's an httpx.Client) while a count is on."""
    global _counting_installed
    with _install_lock:
        if _counting_installed:
            return
        import httpx
        send = httpx.Client.send

        def counted(self, *args, **kwargs):
            box = _trips.get()
            if box is not None:
                with _install_lock:
                    box[0] += 1
            return send(self, *args, **kwargs)
        httpx.Client.send = counted
        _counting_installed = True


@contextlib.contextmanager
def count_trips():
    """
    `with count_trips() as trips:` ... `trips()` is how many database requests this block has made so
    far, including those from parallel() tasks it started (they share the count). For timing logs.
    """
    _install_counter()
    box = [0]
    token = _trips.set(box)
    try:
        yield lambda: box[0]
    finally:
        _trips.reset(token)


_cache = {}
_lock = threading.Lock()
WAIT_FOR_LOAD = 15   # seconds
_loading = {}   # name -> the lock held while that catalog is being loaded


def _ttl():
    try:
        return float(os.environ.get('CATALOG_CACHE_SECONDS', '300'))
    except ValueError:
        return 300.0


def _fresh(name, client):
    hit = _cache.get(name)
    return hit if hit and hit[0] is client and hit[1] > time.monotonic() else None


def _load(name, loader, client, ttl):
    token = _depth.set(_LOADING)
    try:
        value = loader()
    finally:
        _depth.reset(token)
    with _lock:
        _cache[name] = (client, time.monotonic() + ttl, value)
    return value


def _refresh(name, loader, client, ttl, loading):
    """Load it again in the background. `loading` is already held, and let go here."""
    def run():
        try:
            _load(name, loader, client, ttl)
        except Exception as e:   # the old one stays; the next request tries again
            logger.warning(f'Could not refresh {name}: {e}')
        finally:
            loading.release()
    try:
        # A context of its own: this outlives the request that noticed.
        threading.Thread(target=contextvars.Context().run, args=(run,), name=f'refresh-{name}', daemon=True).start()
    except Exception as e:
        loading.release()
        logger.warning(f'Could not start refreshing {name}: {e}')


def cached(name, loader, client=None, stale=0):
    """
    `loader()` at most once per TTL (per process). `client` is the Supabase client the data came from:
    a different client (tests swap in a fake one) never sees another client's data.
    `stale`: for a big catalog, how many seconds past its time the old copy may still be handed out while a
    new one loads in the background, so nobody waits for it. Only for data that's harmless when a bit old.
    """
    ttl = _ttl()
    if ttl <= 0:
        return loader()
    hit = _fresh(name, client)
    if hit:
        return hit[2]
    with _lock:
        loading = _loading.setdefault(name, threading.Lock())
    old = _cache.get(name)
    if old and old[0] is client and old[1] + stale > time.monotonic():
        if loading.acquire(blocking=False):
            if _fresh(name, client):   # somebody finished just now
                loading.release()
            else:
                _refresh(name, loader, client, ttl, loading)
        return _cache.get(name, old)[2]
    # A refresh left behind by a request that has ended can stall (the server sleeps between requests): don't
    # wait for it for ever.
    got = loading.acquire(timeout=WAIT_FOR_LOAD)
    try:
        hit = _fresh(name, client)   # loaded while this one waited
        return hit[2] if hit else _load(name, loader, client, ttl)
    finally:
        if got:
            loading.release()


def clear_cache(name=None):
    with _lock:
        if name is None:
            _cache.clear()
        else:
            _cache.pop(name, None)
