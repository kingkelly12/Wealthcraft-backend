"""
Founding Testers: the Feedback button and the money quiz (app/game/money_quiz.py).

GET  /api/testers/quiz/       the quiz due now (if any), its questions, and the result once both are done
POST /api/testers/quiz/       {"phase": "pre"|"post", "answers": {question id: option index}, "confidence": 1-5}
POST /api/testers/feedback/   {"kind", "message", "screen", "app_version", "platform", "device", "screenshot", "challenge"}
GET  /api/testers/program/    Build with us (volunteers): this week's Builder Challenge, whether the player has joined, contributions
POST /api/testers/program/    {"heard_from"}; {"status", "course"}; {"ack_role_change": true}
GET  /api/testers/cohort/     the player's class (cohort) or null, and the classes open to pick
POST /api/testers/cohort/     {"code"}: join the class picked from that list
DELETE /api/testers/cohort/   leave the class
"""
import logging
import re
import time

from flask import Blueprint, jsonify, request

from app import supabase
from app.game import builder_program, cohorts, money_quiz
from app.game.builder_program import ProgramError
from app.game.cohorts import CohortError
from app.game.money_quiz import QuizError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

tester_bp = Blueprint('testers', __name__)
logger = logging.getLogger(__name__)

KINDS = ('bug', 'confusing', 'idea', 'love', 'challenge')
FIELDS = {'screen': 200, 'app_version': 60, 'platform': 60, 'device': 120}
MAX_PER_DAY = 20


def _fail(e):
    return jsonify({'success': False, 'error': e.code, 'message': e.message}), e.status


@tester_bp.route('/quiz/', methods=['GET'])
@require_auth
def quiz_state(current_user_id: str):
    try:
        money_quiz.ensure_invited(current_user_id)      # Jordan asks, if it's due and he hasn't yet
    except Exception:
        logger.exception('Quiz invite failed')           # the quiz still works without the text
    try:
        return jsonify({'success': True, 'data': money_quiz.state(current_user_id)}), 200
    except Exception as e:
        logger.exception('Quiz state failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@tester_bp.route('/quiz/', methods=['POST'])
@require_auth
def quiz_submit(current_user_id: str):
    body = request.get_json(silent=True) or {}
    try:
        data = money_quiz.submit(current_user_id, body.get('phase'), body.get('answers'), body.get('confidence'))
        return jsonify({'success': True, 'data': data}), 201
    except QuizError as e:
        return _fail(e)
    except Exception as e:
        logger.exception('Quiz submit failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


def _screenshot(uid, path):
    """Only a file in the player's own folder of the private feedback bucket."""
    if not path:
        return None
    path = str(path)
    if len(path) > 300 or '..' in path or not re.fullmatch(rf'{re.escape(uid)}/[\w.-]+\.(jpg|jpeg|png|webp)', path):
        raise QuizError('VALIDATION_ERROR', "That screenshot didn't upload properly. Try attaching it again.")
    return path


@tester_bp.route('/feedback/', methods=['POST'])
@require_auth
def feedback(current_user_id: str):
    uid = str(current_user_id)
    body = request.get_json(silent=True) or {}
    kind = body.get('kind')
    message = str(body.get('message') or '').strip()
    try:
        if kind not in KINDS:
            raise QuizError('VALIDATION_ERROR', 'Pick what kind of feedback this is.')
        challenge = body.get('challenge') or None
        if kind == 'challenge' and not challenge:
            raise QuizError('VALIDATION_ERROR', 'Which challenge is this for?')
        if challenge and not builder_program.challenge_open(challenge):
            raise QuizError('VALIDATION_ERROR', "That challenge isn't taking entries.")
        if not 3 <= len(message) <= 4000:
            raise QuizError('VALIDATION_ERROR', 'Tell us a little more (at least a few words).')
        row = {'user_id': uid, 'kind': kind, 'message': message, 'screenshot': _screenshot(uid, body.get('screenshot')),
               'challenge': challenge}
        for k, limit in FIELDS.items():
            v = str(body.get(k) or '').strip()[:limit]
            row[k] = v or None
        since = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - 86400))
        recent = supabase.table('tester_feedback').select('id', count='exact').eq('user_id', uid).gte('created_at', since).execute()
        if (recent.count if recent.count is not None else len(recent.data or [])) >= MAX_PER_DAY:
            raise QuizError('RATE_LIMITED', "That's a lot of feedback today, thank you! Please send more tomorrow.", 429)
    except QuizError as e:
        return _fail(e)
    try:
        supabase.table('tester_feedback').insert(row).execute()
    except Exception:
        logger.exception('Saving feedback failed')
        return jsonify({'success': False, 'error': 'SAVE_FAILED', 'message': "Your feedback didn't send. Please try again."}), 500
    return jsonify({'success': True}), 201


@tester_bp.route('/program/', methods=['GET'])
@require_auth
def program_state(current_user_id: str):
    try:
        return jsonify({'success': True, 'data': builder_program.state(current_user_id)}), 200
    except Exception as e:
        logger.exception('Program state failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@tester_bp.route('/program/', methods=['POST'])
@require_auth
def program_save(current_user_id: str):
    body = request.get_json(silent=True) or {}
    try:
        builder_program.save_profile(current_user_id, body)
        return jsonify({'success': True, 'data': builder_program.state(current_user_id)}), 200
    except ProgramError as e:
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': e.message}), e.status
    except Exception as e:
        logger.exception('Program save failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@tester_bp.route('/cohort/', methods=['GET'])
@require_auth
def cohort_get(current_user_id: str):
    try:
        return jsonify({'success': True, 'data': {'cohort': cohorts.mine(current_user_id),
                                                  'options': cohorts.options()}}), 200
    except Exception as e:
        logger.exception('Cohort lookup failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@tester_bp.route('/cohort/', methods=['POST'])
@require_auth
def cohort_join(current_user_id: str):
    body = request.get_json(silent=True) or {}
    try:
        return jsonify({'success': True, 'data': {'cohort': cohorts.join(current_user_id, body.get('code'))}}), 200
    except CohortError as e:
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': e.message}), e.status
    except Exception as e:
        logger.exception('Joining a cohort failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@tester_bp.route('/cohort/', methods=['DELETE'])
@require_auth
def cohort_leave(current_user_id: str):
    try:
        cohorts.leave(current_user_id)
        return jsonify({'success': True, 'data': {'cohort': None}}), 200
    except Exception as e:
        logger.exception('Leaving a cohort failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500
