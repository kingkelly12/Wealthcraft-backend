"""
The Daily Money Question (app/game/daily_question.py).

GET  /api/daily/?tz=<minutes east of UTC>    today's question, the player's answer and how everyone answered (once answered), streak
POST /api/daily/    {"question_id", "choice": option index, "tz"}: answer today's question, once
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import daily_question
from app.game.daily_question import DailyError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

daily_bp = Blueprint('daily', __name__)
logger = logging.getLogger(__name__)


@daily_bp.route('/', methods=['GET'])
@require_auth
def daily_state(current_user_id: str):
    try:
        return jsonify({'success': True, 'data': daily_question.state(current_user_id, tz=daily_question.zone(request.args.get('tz')))}), 200
    except Exception as e:
        logger.exception('Daily question state failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@daily_bp.route('/', methods=['POST'])
@require_auth
def daily_answer(current_user_id: str):
    body = request.get_json(silent=True) or {}
    try:
        data = daily_question.answer(current_user_id, body.get('question_id'), body.get('choice'),
                                     tz=daily_question.zone(body.get('tz')))
        return jsonify({'success': True, 'data': data}), 201
    except DailyError as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message}), e.status
    except Exception as e:
        logger.exception('Daily question answer failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500
