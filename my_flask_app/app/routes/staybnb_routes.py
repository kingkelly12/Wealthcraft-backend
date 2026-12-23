"""
Staybnb: host guests in your spare room (app/game/staybnb.py, docs/STAYBNB_SPEC.md).

GET  /api/staybnb/               state: eligibility, the listing, its calendar, money and reviews
POST /api/staybnb/setup/         {"tier", "price"?, "cleaning", "parties", "min_nights", "without_permission"?}
PUT  /api/staybnb/listing/       any of {"price", "cleaning", "parties", "min_nights", "status": "listed"|"paused"}
POST /api/staybnb/permission/    ask your landlord (renters)
POST /api/staybnb/close/         take the room off Staybnb
Guest texts are answered with the texts reply route (/api/texts/messages/<id>/reply/).
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import staybnb
from app.game.staybnb import StaybnbError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

staybnb_bp = Blueprint('staybnb', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args, **kwargs):
    try:
        return jsonify({'success': True, 'data': fn(*args, **kwargs)}), 200
    except StaybnbError as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message, **({'details': e.data} if e.data else {})}), e.status
    except Exception as e:
        logger.exception('Staybnb request failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


def _body():
    b = request.get_json(silent=True)
    return b if isinstance(b, dict) else {}


@staybnb_bp.route('/', methods=['GET'])
@require_auth
def get_state(current_user_id: str):
    return _run(staybnb.state, current_user_id)


@staybnb_bp.route('/setup/', methods=['POST'])
@require_auth
def setup(current_user_id: str):
    b = _body()
    return _run(staybnb.setup, current_user_id, tier=b.get('tier') or 'cosy', price=b.get('price'),
                cleaning=b.get('cleaning') or 'cleaner', parties=bool(b.get('parties')),
                min_nights=b.get('min_nights') or 1, without_permission=bool(b.get('without_permission')))


@staybnb_bp.route('/listing/', methods=['PUT'])
@require_auth
def change(current_user_id: str):
    b = _body()
    return _run(staybnb.change, current_user_id, **{k: b.get(k) for k in ('price', 'cleaning', 'parties', 'min_nights', 'status')})


@staybnb_bp.route('/permission/', methods=['POST'])
@require_auth
def permission(current_user_id: str):
    return _run(staybnb.ask_permission, current_user_id)


@staybnb_bp.route('/close/', methods=['POST'])
@require_auth
def close(current_user_id: str):
    return _run(staybnb.close_listing, current_user_id)
