"""
This Week: turn-based play (see app/game/week_service.py).

GET  /api/week/                          clock + this week's deck
POST /api/week/cards/<card_id>/choose/   {"choice_id": "left"|"right", "plan"?: {business id: {lever: value}}}
POST /api/week/complete/                 end the week (runs the month on payday weeks). {"split": true}: answer with
                                         the receipt alone, as soon as it's settled
POST /api/week/after/                    {"week": n}: the rest of a split week (texts, squad, dreams, next week's deck)
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import week_service
from app.game.week_service import WeekError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

week_bp = Blueprint('week', __name__)
logger = logging.getLogger(__name__)


def _error(e: WeekError):
    body = {'success': False, 'error': e.code, 'message': e.message}
    if e.data:
        body['data'] = e.data
    return jsonify(body), e.status


@week_bp.route('/', methods=['GET'])
@require_auth
def get_this_week(current_user_id: str):
    try:
        return jsonify({'success': True, 'data': week_service.state(current_user_id)}), 200
    except WeekError as e:
        return _error(e)
    except Exception as e:
        logger.exception(f"This Week state failed for {current_user_id}")
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@week_bp.route('/cards/<card_id>/choose/', methods=['POST'])
@require_auth
def choose_card(current_user_id: str, card_id: str):
    body = request.get_json(silent=True) or {}
    choice_id = body.get('choice_id')
    plan = body.get('plan') if isinstance(body.get('plan'), dict) else None
    if choice_id not in ('left', 'right'):
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'choice_id must be "left" or "right"'}), 400
    try:
        return jsonify({'success': True, 'data': week_service.choose(current_user_id, card_id, choice_id, plan=plan)}), 200
    except WeekError as e:
        return _error(e)
    except Exception as e:
        logger.exception(f"Card choice failed for {current_user_id}")
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@week_bp.route('/complete/', methods=['POST'])
@require_auth
def complete_week(current_user_id: str):
    split = (request.get_json(silent=True) or {}).get('split') is True
    try:
        return jsonify({'success': True, 'data': week_service.complete_week(current_user_id, split=split)}), 200
    except WeekError as e:
        return _error(e)
    except Exception as e:
        logger.exception(f"Week completion failed for {current_user_id}")
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@week_bp.route('/after/', methods=['POST'])
@require_auth
def after_week(current_user_id: str):
    week = (request.get_json(silent=True) or {}).get('week')
    if not isinstance(week, int) or isinstance(week, bool) or not 1 <= week <= 100_000:
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'week must be a whole number'}), 400
    try:
        return jsonify({'success': True, 'data': week_service.after_week(current_user_id, week)}), 200
    except WeekError as e:
        return _error(e)
    except Exception as e:
        logger.exception(f"After-week work failed for {current_user_id}")
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500
