"""
Crash reports from the app (lib/crashReport.ts), so a crash on a player's phone can be read here:

POST /api/client-errors/   {"reports": [{kind, message, stack, screen, app_version, update_id, platform, device, happened_at}]}

Works signed in or not (a crash can come before sign-in). At most 10 reports a request, text cut to size,
and the same message from the same player within 10 minutes is stored once.
"""
import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from app import supabase
from app.utils.jwt_helper import extract_token_from_header, get_user_id_from_token

client_errors_bp = Blueprint('client_errors', __name__)
logger = logging.getLogger(__name__)

KINDS = {'fatal', 'caught', 'unclean_exit'}
MAX_REPORTS = 10
LIMITS = {'message': 1000, 'stack': 8000, 'screen': 200, 'app_version': 60, 'update_id': 80, 'platform': 20, 'device': 120}
DEDUPE = timedelta(minutes=10)


def _text(value, field):
    return str(value)[:LIMITS[field]] if value not in (None, '') else None


@client_errors_bp.route('/', methods=['POST'])
def report():
    token = extract_token_from_header()
    uid = None
    if token:
        try:
            uid = get_user_id_from_token(token)
        except Exception:
            uid = None   # an expired token still gets its crash stored, without a player
    body = request.get_json(silent=True) or {}
    reports = body.get('reports') if isinstance(body.get('reports'), list) else [body]
    stored, seen_now = 0, set()
    now = datetime.now(timezone.utc)
    since = (now - DEDUPE).isoformat()
    for r in reports[:MAX_REPORTS]:
        if not isinstance(r, dict) or r.get('kind') not in KINDS or not r.get('message'):
            continue
        message = _text(r['message'], 'message')
        if message in seen_now:   # the same crash twice in one batch
            continue
        seen_now.add(message)
        try:
            if uid:
                seen = supabase.table('client_errors').select('id').eq('user_id', uid).eq('message', message) \
                    .gte('created_at', since).limit(1).execute().data
                if seen:
                    continue
            happened = r.get('happened_at')
            supabase.table('client_errors').insert({
                'user_id': uid, 'kind': r['kind'], 'message': message,
                'stack': _text(r.get('stack'), 'stack'), 'screen': _text(r.get('screen'), 'screen'),
                'app_version': _text(r.get('app_version'), 'app_version'), 'update_id': _text(r.get('update_id'), 'update_id'),
                'platform': _text(r.get('platform'), 'platform'), 'device': _text(r.get('device'), 'device'),
                'happened_at': happened if isinstance(happened, str) and len(happened) < 40 else None,
                'created_at': now.isoformat(),
            }).execute()
            stored += 1
            logger.error(f"App {r['kind']} on {r.get('screen')}: {message}")   # also in the server logs
        except Exception as e:
            logger.warning(f'Could not store a crash report: {e}')
    return jsonify({'success': True, 'data': {'stored': stored}}), 200
