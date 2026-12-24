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
  SQL Editor shows up within 5 minutes. Tests set the variable to 0.
"""
import contextlib
import contextvars
import os
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor

from flask import current_app, has_app_context

_pool = ThreadPoolExecutor(max_workers=16, thread_name_prefix='db')
# parallel() called from inside a parallel() task (ending a week moves money in its after-week tasks, and
# each move recalculates net worth with its own parallel reads) gets its own pool: a task waiting on the
# same pool it runs in could, under load, leave every worker waiting and none working. One level deeper
# than that runs inline, so nothing ever waits on a pool its own work needs.
_inner_pool = ThreadPoolExecutor(max_workers=32, thread_name_prefix='db-inner')
_depth = contextvars.ContextVar('parallel_depth', default=0)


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
    pool = _pool if depth == 0 else _inner_pool
    # Each call runs in a copy of this context, so current_app and the request still work inside it.
    futures = [pool.submit(contextvars.copy_context().run, _at, depth + 1, f) for f in fns]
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
    return (_pool if depth == 0 else _inner_pool).submit(contextvars.copy_context().run, _at, depth + 1, fn)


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


def _ttl():
    try:
        return float(os.environ.get('CATALOG_CACHE_SECONDS', '300'))
    except ValueError:
        return 300.0


def cached(name, loader, client=None):
    """
    `loader()` at most once per TTL (per process). `client` is the Supabase client the data came from:
    a different client (tests swap in a fake one) never sees another client's data.
    """
    ttl = _ttl()
    if ttl <= 0:
        return loader()
    now = time.monotonic()
    hit = _cache.get(name)
    if hit and hit[0] is client and hit[1] > now:
        return hit[2]
    value = loader()
    with _lock:
        _cache[name] = (client, now + ttl, value)
    return value


def clear_cache(name=None):
    with _lock:
        if name is None:
            _cache.clear()
        else:
            _cache.pop(name, None)
