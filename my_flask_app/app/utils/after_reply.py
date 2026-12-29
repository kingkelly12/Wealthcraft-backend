"""
Work nobody should wait for: telling followers, a chat push, paying a startup's backers.

later('name', ...) saves a note of it in the after_reply table. The database calls
/api/cron/after-reply/ the moment the note is in (a trigger, migration 20270123000000), and the work runs
inside that request. So it never depends on the server still being awake once a player has their answer:
with request-based billing Cloud Run all but stops the CPU then, and a background thread would stall.

* A call that gets lost: the note is picked up by the job that runs every 15 minutes (cron_routes cast-pushes).
* A note that can't be saved (the migration hasn't run, the database hiccups), or a computer that isn't
  Cloud Run: a background thread does it.
* In a scheduled job, or in work already started from a note, nobody is waiting: it's done on the spot.

Each note is done at most once: it's claimed first, and one that fails is logged, not repeated. Money is safe
either way, because backers.tick() finishes what stopped halfway.

What's passed along is saved as JSON, so pass ids, numbers, text and database rows, never objects.
"""
import importlib
import json
import logging
import os
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from flask import has_request_context, request

from app import supabase
from app.utils import background_task
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

# The only things a note can start. A note with another name is left for the version of the server that knows it.
TASKS = {
    'net_worth': 'app.game.startup:_net_worth',
    'tell_followers': 'app.services.push_notification_service:tell_followers',
    'chat_push': 'app.routes.chat_routes:tell_recipient',
    'roommate_push': 'app.game.roommates:_push',
    'loan_offer': 'app.routes.loan_routes:tell_friends_of_offer',
    'backers_tell': 'app.game.backers:_tell',
    'round_opened': 'app.game.backers:_announce',
    'round_pledged': 'app.game.backers:_after_pledge',
    'round_failed': 'app.game.backers:_fail',
    'company_ended': 'app.game.backers:company_ended',
    'listing_planned': 'app.game.listing:_tell_planned',
    'listing_off': 'app.game.listing:_tell_off',
    'listed': 'app.game.listing:_tell_listed',
}
AT_ONCE = 8
KEEP_GOING = 120            # seconds one call goes on taking new notes
_NOBODY_WAITS = 'adulting.nobody_waits'


def nobody_waits():
    """This request is a job, not a player."""
    request.environ[_NOBODY_WAITS] = True


def _plain(x):
    if isinstance(x, Decimal):
        return float(x)
    if isinstance(x, (datetime, date)):
        return x.isoformat()
    if isinstance(x, (set, frozenset)):
        return sorted(x, key=str)
    return str(x)       # (a UUID)


def _run(name, args):
    module, fn = TASKS[name].split(':')
    try:
        getattr(importlib.import_module(module), fn)(*args)
    except Exception as e:
        logger.error(f'After-reply work {name} failed: {e}', exc_info=True)


def later(name, *args):
    """Do TASKS[name](*args) once the player has their answer. Never raises for what the work itself does."""
    if name not in TASKS:
        raise KeyError(name)
    args = json.loads(json.dumps(args, default=_plain))     # the same everywhere, saved or not
    if not has_request_context() or request.environ.get(_NOBODY_WAITS):
        return _run(name, args)
    if os.environ.get('K_SERVICE'):     # Cloud Run: the address the database calls
        try:
            supabase.table('after_reply').insert({'name': name, 'args': args}).execute()
            return
        except Exception as e:
            logger.warning(f'After-reply work {name} not saved, so a thread does it: {e}')
    background_task.run_in_background(lambda: _run(name, args))


def _iso(ago=0):
    return (datetime.now(timezone.utc) - timedelta(seconds=ago)).isoformat()


def run_waiting(older_than=0):
    """Do the notes nobody has claimed yet (older_than: only ones at least that many seconds old). How many were done."""
    done, end = 0, time.monotonic() + KEEP_GOING
    while time.monotonic() < end:
        q = supabase.table('after_reply').select('id').in_('name', list(TASKS)).is_('claimed_at', 'null')
        if older_than:
            q = q.lt('created_at', _iso(older_than))
        ids = [r['id'] for r in q.order('created_at').limit(AT_ONCE).execute().data or []]
        # Of two calls at once, the database gives each note to one of them.
        mine = supabase.table('after_reply').update({'claimed_at': _iso()}).in_('id', ids).is_('claimed_at', 'null').execute().data if ids else None
        if not mine:
            break
        parallel(*[(lambda n=n: _do(n)) for n in mine])
        done += len(mine)
    return done


def _do(note):
    _run(note['name'], note['args'])
    try:
        supabase.table('after_reply').delete().eq('id', note['id']).execute()
    except Exception as e:      # it's claimed, so it won't be done again; tidy() clears it
        logger.warning(f"After-reply note {note['id']} not cleared: {e}")


def tidy():
    """Notes whose call got lost are done now, and ones the server stopped in the middle of are cleared after a day."""
    done = run_waiting(older_than=120)
    stuck = supabase.table('after_reply').delete().lt('claimed_at', _iso(86400)).execute().data or []
    if stuck:
        logger.warning(f"After-reply work that never finished: {[n['name'] for n in stuck]}")
    return done
