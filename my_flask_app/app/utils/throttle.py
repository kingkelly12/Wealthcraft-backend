"""
A small in-memory limit on repeated failures (wrong passwords), per key.

Per process: each server instance and gunicorn worker counts on its own, so the real limit is a few
times higher. That's enough to stop scripted guessing at one account through /api/auth/login (the app
now signs in with Supabase directly; this covers older app versions still calling the server).
"""
import threading
import time
from collections import defaultdict, deque

_lock = threading.Lock()
_fails = defaultdict(deque)


def blocked(key, limit, window_s, now=None):
    """True if `key` has failed `limit` times in the last `window_s` seconds."""
    now = time.monotonic() if now is None else now
    with _lock:
        q = _fails.get(key)
        if not q:
            return False
        while q and now - q[0] > window_s:
            q.popleft()
        if not q:
            _fails.pop(key, None)
            return False
        return len(q) >= limit


MAX_KEYS = 20000      # many made-up emails must not grow this forever
MAX_AGE_S = 60 * 60   # failures older than this never matter to any limit here


def failed(key, now=None):
    now = time.monotonic() if now is None else now
    with _lock:
        if len(_fails) >= MAX_KEYS:
            for k in [k for k, q in _fails.items() if not q or now - q[-1] > MAX_AGE_S]:
                del _fails[k]
            if len(_fails) >= MAX_KEYS:          # still full: forget the oldest half
                for k in sorted(_fails, key=lambda k: _fails[k][-1])[:MAX_KEYS // 2]:
                    del _fails[k]
        _fails[key].append(now)


def clear(key):
    with _lock:
        _fails.pop(key, None)


def hit(key, now=None):
    """Count one use of something limited by number of uses, not failures (sign-ups, contact form)."""
    failed(key, now)


def client_ip(request):
    """
    The caller's address. Cloud Run's front end adds the address it saw to the END of
    X-Forwarded-For; anything before that came from the caller and can be made up, so the
    first entry can't be used for a limit (a script could send a new one every time).
    """
    hops = [h.strip() for h in (request.headers.get('X-Forwarded-For') or '').split(',') if h.strip()]
    return hops[-1] if hops else (request.remote_addr or '')
