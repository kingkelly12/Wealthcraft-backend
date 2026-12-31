"""
Your businesses (app/game/business.py runs the weeks, business_growth.py the growing).

GET  /api/business/                       every business: is running it paying, your people, the rival, what's next
POST /api/business/<id>/manager/          hire a manager
POST /api/business/<id>/manager/leave/    let them go
POST /api/business/<id>/manager/runs/     {"on": true}: let them run it alone (no weekly card), false: take it back
POST /api/business/<id>/branch/           open another branch
POST /api/business/<id>/rival/            buy the rival out
Each POST answers with the same thing as GET. Selling is the ordinary asset sale (/api/assets/sell/).
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import business_growth
from app.game.business import BusinessError
from app.utils.errors import oops
from app.utils.jwt_helper import require_auth

business_bp = Blueprint('business', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args):
    try:
        return jsonify({'success': True, 'data': fn(*args)}), 200
    except BusinessError as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message}), e.status
    except Exception as e:
        logger.exception('Business request failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@business_bp.route('/', methods=['GET'])
@require_auth
def get_state(current_user_id: str):
    return _run(business_growth.state, current_user_id)


@business_bp.route('/<uuid:business_id>/manager/', methods=['POST'])
@require_auth
def hire(current_user_id: str, business_id):
    return _run(business_growth.hire_manager, current_user_id, str(business_id))


@business_bp.route('/<uuid:business_id>/manager/leave/', methods=['POST'])
@require_auth
def let_go(current_user_id: str, business_id):
    return _run(business_growth.let_manager_go, current_user_id, str(business_id))


@business_bp.route('/<uuid:business_id>/manager/runs/', methods=['POST'])
@require_auth
def runs(current_user_id: str, business_id):
    body = request.get_json(silent=True)
    return _run(business_growth.hand_over, current_user_id, str(business_id), body.get('on') if isinstance(body, dict) else None)


@business_bp.route('/<uuid:business_id>/branch/', methods=['POST'])
@require_auth
def branch(current_user_id: str, business_id):
    return _run(business_growth.open_branch, current_user_id, str(business_id))


@business_bp.route('/<uuid:business_id>/rival/', methods=['POST'])
@require_auth
def rival(current_user_id: str, business_id):
    return _run(business_growth.buy_rival, current_user_id, str(business_id))
