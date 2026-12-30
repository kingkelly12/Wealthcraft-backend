"""
Everything the app needs when it opens, in one call.

POST /api/open/   {"parts": ["week", "dashboard", ...]}

It used to be about 20 calls. Each part is still answered by its own route, the very same code with the same
sign-in check, so it says exactly what that route would have said on its own. One part failing changes nothing
for the others: the app asks for that one again by itself.

The answer comes back in pieces, a line for each part the moment it's ready, in whatever order they finish:
    {"part": "week", "status": 200, "body": {"success": true, "data": {...}}}
So the Feed's first card never waits for the squad. The parts are started in the order the app lists them.

POST, because `delivered` changes something: messages waiting for you become "delivered".
"""
import json
import logging
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx
from flask import Blueprint, Response, current_app, request

from app.utils.jwt_helper import extract_token_from_header, require_auth

open_bp = Blueprint('open', __name__)
logger = logging.getLogger(__name__)

# The parts answered by a route of their own.
ROUTES = {
    'week': '/api/week/',
    'dashboard': '/api/dashboard/consolidated/',
    'life': '/api/life/',
    'username': '/api/profile/username/',
    'missions': '/api/missions/status/',
    'roommates': '/api/roommates/',
    'extras': '/api/showroom/',
    'mall': '/api/liabilities/luxury/overview/',
    'homes': '/api/homes/',
    'businesses': '/api/assets/overview/?category=business',
    'story': '/api/life/story/',
    'texts': '/api/texts/',
    'interactions': '/api/social/interactions/',
    'mentors': '/api/social/mentors/',
    'unread': '/api/notifications/unread/',
    'squad': '/api/squads/',
}

# The parts the app reads from the database itself. Asked with the player's own sign-in, not the server's
# key, so the database's rules decide what they may see and change, as they do for the app.
FOLLOWING = '*,following_user:profiles!user_follows_following_id_fkey(user_id,username,profile_picture_url,net_worth)'
DIRECT = {
    'chats': lambda uid: ('POST', 'rpc/chat_threads', {}, {}),
    'following': lambda uid: ('GET', 'user_follows', {'select': FOLLOWING, 'follower_id': f'eq.{uid}', 'order': 'created_at.desc'}, None),
    'delivered': lambda uid: ('PATCH', 'chat_messages', {'recipient_id': f'eq.{uid}', 'status': 'eq.sent'}, {'status': 'delivered'}),
}

# Parts worked on at the same time; the rest wait their turn. The server has one processor, so starting them
# all together slows down the ones the Feed is waiting for (measured: the week arrives in 0.8 s with 6, 1.3 s
# with all of them).
AT_ONCE = 6

_http = httpx.Client(timeout=15)


def _from_route(app, name, token):
    """What the route itself answers. Its own request, so its reads run side by side as they always do."""
    with app.test_request_context(ROUTES[name], headers={'Authorization': f'Bearer {token}'}):
        res = app.full_dispatch_request()
        return res.status_code, res.get_data()


def _from_database(app, name, uid, token):
    method, path, params, body = DIRECT[name](uid)
    res = _http.request(method, f"{app.config['SUPABASE_URL'].rstrip('/')}/rest/v1/{path}", params=params, json=body,
                        headers={'apikey': app.config['SUPABASE_KEY'], 'Authorization': f'Bearer {token}'})
    if res.status_code >= 300:
        raise RuntimeError(f'the database said {res.status_code}')
    return 200, b'{"success":true,"data":' + (res.content or b'null') + b'}'


def _line(app, name, uid, token):
    """(the part's line, seconds it took)"""
    began = time.monotonic()
    try:
        status, body = _from_route(app, name, token) if name in ROUTES else _from_database(app, name, uid, token)
        if b'\n' in body.strip():       # spread over lines (debug mode)
            body = json.dumps(json.loads(body)).encode()
        line = b'{"part":"%s","status":%d,"body":%s}\n' % (name.encode(), status, body.strip())
    except Exception as e:
        logger.exception(f'Opening: {name} failed for {uid}: {e}')
        line = b'{"part":"%s","status":500,"body":{"success":false,"error":"OPERATION_FAILED"}}\n' % name.encode()
    return line, time.monotonic() - began


def _lines(app, names, uid, token):
    began, took = time.monotonic(), []
    pool = ThreadPoolExecutor(max_workers=AT_ONCE, thread_name_prefix='open')
    try:
        parts = {pool.submit(_line, app, n, uid, token): n for n in names}
        for done in as_completed(parts):
            line, seconds = done.result()
            took.append(f'{parts[done]} {seconds * 1000:.0f}')
            yield line
        logger.info(f"Opening for {uid}: {(time.monotonic() - began) * 1000:.0f} ms ({', '.join(took)})")
    finally:        # the phone went away: don't start the rest, and leave nothing running behind
        pool.shutdown(wait=True, cancel_futures=True)


def _gzipped(lines):
    """Packed as it goes: each part can be unpacked as soon as it arrives."""
    gz = zlib.compressobj(5, zlib.DEFLATED, 31)
    for line in lines:
        yield gz.compress(line) + gz.flush(zlib.Z_SYNC_FLUSH)
    yield gz.flush()


@open_bp.route('/', methods=['POST'])
@require_auth
def open_app(current_user_id: str):
    asked = (request.get_json(silent=True) or {}).get('parts')
    # Each once, and only ones this server knows: the app asks for anything it didn't get by itself.
    names = [n for n in dict.fromkeys(p for p in (asked if isinstance(asked, list) else []) if isinstance(p, str))
             if n in ROUTES or n in DIRECT]
    lines = _lines(current_app._get_current_object(), names, current_user_id, extract_token_from_header())
    zipped = 'gzip' in request.headers.get('Accept-Encoding', '').lower()
    res = Response(_gzipped(lines) if zipped else lines, mimetype='application/x-ndjson')
    if zipped:
        res.headers['Content-Encoding'] = 'gzip'
    res.vary.add('Accept-Encoding')
    res.headers['Cache-Control'] = 'no-store'
    return res
