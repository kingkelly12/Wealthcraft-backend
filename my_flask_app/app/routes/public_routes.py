"""
Endpoints for the public website (no sign-in).

GET  /api/public/founding-testers/   {"claimed", "limit", "left"}  how many Founding Tester badges are gone
POST /api/public/enquiries/          {"kind", "name", "email", "organisation", "role", "message"}  the contact form

The site's origin must be in CORS_ORIGINS in production.
"""
import logging
import re
import threading
import time

from flask import Blueprint, jsonify, request

from app import supabase

public_bp = Blueprint('public', __name__)
logger = logging.getLogger(__name__)

FOUNDING_LIMIT = 1000
KINDS = {'pilot', 'partner', 'advisor', 'ios', 'other'}
EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]{2,}$')
LIMITS = {'name': (2, 120), 'email': (5, 200), 'organisation': (0, 200), 'role': (0, 120), 'message': (0, 4000)}

_count_cache = {'at': 0.0, 'value': None}
_recent = {}               # ip -> [timestamps]: at most 5 enquiries an hour from one address
_lock = threading.Lock()


def _claimed():
    now = time.time()
    if _count_cache['value'] is not None and now - _count_cache['at'] < 60:
        return _count_cache['value']
    res = supabase.table('profiles').select('id', count='exact').not_.is_('founding_tester_no', 'null').execute()
    value = min(int(res.count if res.count is not None else len(res.data or [])), FOUNDING_LIMIT)
    _count_cache.update(at=now, value=value)
    return value


@public_bp.route('/founding-testers/', methods=['GET'])
def founding_testers():
    try:
        claimed = _claimed()
    except Exception:
        logger.exception('Founding tester count failed')
        return jsonify({'success': False, 'error': 'UNAVAILABLE'}), 503
    resp = jsonify({'success': True, 'data': {'claimed': claimed, 'limit': FOUNDING_LIMIT, 'left': FOUNDING_LIMIT - claimed}})
    resp.headers['Cache-Control'] = 'public, max-age=60'
    return resp, 200


def _too_many(ip):
    now = time.time()
    with _lock:
        hits = [t for t in _recent.get(ip, []) if now - t < 3600]
        if len(hits) >= 5:
            _recent[ip] = hits
            return True
        _recent[ip] = hits + [now]
        return False


@public_bp.route('/enquiries/', methods=['POST'])
def enquiry():
    body = request.get_json(silent=True) or {}
    if body.get('website'):                       # the hidden field only bots fill in: pretend it worked
        return jsonify({'success': True}), 201
    row = {k: str(body.get(k) or '').strip() for k in LIMITS}
    kind = str(body.get('kind') or 'pilot')
    for k, (lo, hi) in LIMITS.items():
        if not lo <= len(row[k]) <= hi:
            return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'field': k,
                            'message': 'Please add your name.' if k == 'name' else f'Please check the {k} field.'}), 400
    if not EMAIL.match(row['email']):
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'field': 'email', 'message': 'Please check your email address.'}), 400
    if kind not in KINDS:
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'field': 'kind', 'message': 'Unknown enquiry type.'}), 400
    ip = (request.headers.get('X-Forwarded-For') or request.remote_addr or '').split(',')[0].strip()
    if _too_many(ip):
        return jsonify({'success': False, 'error': 'RATE_LIMITED', 'message': 'Too many messages. Please try again later.'}), 429
    try:
        supabase.table('partner_enquiries').insert({**{k: (v or None) for k, v in row.items()}, 'kind': kind}).execute()
    except Exception:
        logger.exception('Saving enquiry failed')
        return jsonify({'success': False, 'error': 'SAVE_FAILED', 'message': 'Something went wrong. Please try again.'}), 500
    return jsonify({'success': True}), 201
