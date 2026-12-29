"""
A player's two ids: the sign-in id (profiles.user_id) and the profile's own id (profiles.id). Older rows
may carry either, so lookups ask for both.

The pair never changes, so it's remembered for an hour instead of being read on every request. Only a pair
that was really found is remembered: a failed read, or a player with no profile yet, is asked again next time.
"""
import logging
import threading
import time
from collections import OrderedDict

from app import supabase
from app.utils import perf

logger = logging.getLogger(__name__)

KEEP_SECONDS = 3600
MOST = 5000          # players remembered at once; the ones remembered longest ago go first
_known = OrderedDict()   # id -> (the client it came from, good until, [user_id, profile id])
_lock = threading.Lock()


def resolve_user_ids(user_id) -> list:
    """[sign-in id, profile id] for either of the two, or [user_id] when there's no telling."""
    key = str(user_id)
    hit = _known.get(key)
    if hit and hit[0] is supabase and hit[1] > time.monotonic():
        return list(hit[2])
    try:
        for col in ('user_id', 'id'):
            rows = supabase.table('profiles').select('id, user_id').eq(col, key).limit(1).execute().data
            if rows:
                ids = list(dict.fromkeys([str(rows[0]['user_id']), str(rows[0]['id'])]))
                _remember(key, ids)
                return list(ids)
    except Exception as e:
        logger.warning(f'Could not look up the ids of {key}: {e}')
    return [user_id]


def _remember(key, ids):
    if perf._ttl() <= 0:     # tests: every one has its own database
        return
    with _lock:
        _known.pop(key, None)
        _known[key] = (supabase, time.monotonic() + KEEP_SECONDS, ids)
        while len(_known) > MOST:
            _known.popitem(last=False)
