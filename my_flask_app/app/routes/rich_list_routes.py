"""
The Rich List (app/game/rich_list.py, docs/STARTUP_SPEC.md section 24).

GET  /api/rich-list/               the current issue: the cover, your place, the side lists, who's listed
GET  /api/rich-list/<list>/        a whole list: rich | under30 | founders | billionaires
POST /api/rich-list/seen/          the publication-day reveal was played
POST /api/rich-list/anonymous/     {"anonymous": true | false}
POST /api/rich-list/share/         tell your followers and squad you made this issue (once an issue)
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import rich_list
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

rich_list_bp = Blueprint('rich_list', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args):
    try:
        return jsonify({'success': True, 'data': fn(*args)}), 200
    except ValueError as e:
        return jsonify({'success': False, 'error': 'NOT_FOUND', 'message': str(e)}), 404
    except Exception as e:
        logger.exception('Rich List request failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@rich_list_bp.route('/', methods=['GET'])
@require_auth
def current(current_user_id: str):
    return _run(rich_list.view, current_user_id)


@rich_list_bp.route('/<key>/', methods=['GET'])
@require_auth
def one_list(current_user_id: str, key: str):
    return _run(rich_list.list_view, current_user_id, key)


@rich_list_bp.route('/seen/', methods=['POST'])
@require_auth
def seen(current_user_id: str):
    return _run(rich_list.seen, current_user_id)


@rich_list_bp.route('/anonymous/', methods=['POST'])
@require_auth
def anonymous(current_user_id: str):
    return _run(rich_list.set_anonymous, current_user_id, bool((request.get_json(silent=True) or {}).get('anonymous')))


@rich_list_bp.route('/share/', methods=['POST'])
@require_auth
def share(current_user_id: str):
    return _run(rich_list.share, current_user_id)
