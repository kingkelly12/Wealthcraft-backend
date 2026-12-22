"""
Lives: character, age, backgrounds, endings (see app/game/life.py).

GET   /api/life/           current life, backgrounds, past lives
POST  /api/life/begin/     {"background": key | "original", "avatar": {...}, "dreams": [key, ...]}
GET   /api/life/dreams/    your dreams and how close each is (app/game/dreams.py)
PUT   /api/life/dreams/    {"dreams": [key, ...]} change them
POST  /api/life/end/       end the current life -> summary with an ending
PUT   /api/life/avatar/    {"avatar": {...}}
GET   /api/life/avatars/?ids=a,b,c   other players' avatars (max 200)
GET   /api/life/story/     your life story: partner, kids, standing, warnings
PUT   /api/life/identity/  {"gender": "guy"|"girl", "into": "guys"|"girls"}
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import dreams, life
from app.game.dreams import DreamError
from app.game.life import LifeError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

life_bp = Blueprint('life', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args):
    try:
        return jsonify({'success': True, 'data': fn(*args)}), 200
    except (LifeError, DreamError) as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message}), e.status
    except Exception as e:
        logger.exception('Life request failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


@life_bp.route('/', methods=['GET'])
@require_auth
def get_life(current_user_id: str):
    return _run(life.state, current_user_id)


@life_bp.route('/begin/', methods=['POST'])
@require_auth
def begin(current_user_id: str):
    body = request.get_json(silent=True) or {}
    return _run(life.begin_life, current_user_id, body.get('background'), body.get('avatar'), body.get('dreams'))


@life_bp.route('/dreams/', methods=['GET'])
@require_auth
def get_dreams(current_user_id: str):
    return _run(dreams.view, current_user_id)


@life_bp.route('/dreams/', methods=['PUT'])
@require_auth
def set_dreams(current_user_id: str):
    def save_and_view(uid, keys):
        dreams.save(uid, keys)
        return dreams.view(uid)
    return _run(save_and_view, current_user_id, (request.get_json(silent=True) or {}).get('dreams'))


@life_bp.route('/end/', methods=['POST'])
@require_auth
def end(current_user_id: str):
    return _run(life.end_life, current_user_id)


@life_bp.route('/avatar/', methods=['PUT'])
@require_auth
def avatar(current_user_id: str):
    return _run(life.update_avatar, current_user_id, (request.get_json(silent=True) or {}).get('avatar'))


@life_bp.route('/avatars/', methods=['GET'])
@require_auth
def avatars(current_user_id: str):
    ids = [i for i in (request.args.get('ids') or '').split(',') if i][:200]
    return _run(life.avatars_for, ids)


@life_bp.route('/legacy/', methods=['GET'])
@require_auth
def legacy_view(current_user_id: str):
    """The Hall of Lives: achievements, endings collected, unlocks and past lives."""
    from app.game import legacy
    return _run(legacy.view, current_user_id)


# --- your life story (app/game/story.py) ---------------------------------------------
# GET  /api/life/story/      partner, kids, standing, warnings, payments
# PUT  /api/life/identity/   {"gender": "guy"|"girl", "into": "guys"|"girls"}  (romance starts once this is set)

def _story_view(uid):
    from app.game import story, week_service
    week = int(week_service.get_clock(uid)['week'])
    ctx = week_service._player_context(uid, week)
    return story.public(uid, week, ctx)


@life_bp.route('/story/', methods=['GET'])
@require_auth
def get_story(current_user_id: str):
    return _run(_story_view, current_user_id)


@life_bp.route('/identity/', methods=['PUT'])
@require_auth
def set_identity(current_user_id: str):
    from app.game import story
    data = request.get_json(silent=True) or {}
    gender, into = data.get('gender'), data.get('into')
    if gender not in ('guy', 'girl') or into not in ('guys', 'girls'):
        return jsonify({'success': False, 'error': 'BAD_IDENTITY', 'message': 'Choose guy or girl, and guys or girls.'}), 400

    def run(uid):
        story.set_identity(uid, gender, into)
        return _story_view(uid)
    return _run(run, current_user_id)
