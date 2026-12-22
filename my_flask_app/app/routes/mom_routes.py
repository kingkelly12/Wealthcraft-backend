"""
Retire Mom (app/game/mom.py).

GET  /api/mom/                    Mom's Freedom: her stage, the gap, the fund, your allowance, her cover
POST /api/mom/fund/   {"amount"}  put money in her fund (it's hers: it leaves your balance)
PUT  /api/mom/allowance/ {"amount"}  what you send her every payday (0 to stop)
PUT  /api/mom/cover/  {"on"}      health cover for her
POST /api/mom/seen/               the app has celebrated her latest stage
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import mom
from app.game.mom import MomError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

mom_bp = Blueprint('mom', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args, status=200):
    try:
        return jsonify({'success': True, 'data': fn(*args)}), status
    except MomError as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message}), e.status
    except Exception as e:
        logger.exception("Mom's Freedom failed")
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


def _body():
    return request.get_json(silent=True) or {}


@mom_bp.route('/', methods=['GET'])
@require_auth
def view(current_user_id: str):
    return _run(mom.view, current_user_id)


@mom_bp.route('/fund/', methods=['POST'])
@require_auth
def fund(current_user_id: str):
    return _run(mom.add_to_fund, current_user_id, _body().get('amount'))


@mom_bp.route('/allowance/', methods=['PUT'])
@require_auth
def allowance(current_user_id: str):
    return _run(mom.set_allowance, current_user_id, _body().get('amount'))


@mom_bp.route('/cover/', methods=['PUT'])
@require_auth
def cover(current_user_id: str):
    return _run(mom.set_cover, current_user_id, bool(_body().get('on')))


@mom_bp.route('/seen/', methods=['POST'])
@require_auth
def seen(current_user_id: str):
    return _run(mom.seen, current_user_id)
