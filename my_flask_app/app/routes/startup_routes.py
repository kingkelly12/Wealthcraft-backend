"""
Startups: the Startup app (app/game/startup.py, docs/STARTUP_SPEC.md).

GET  /api/startup/                   the company, or the founding screen's data
POST /api/startup/                   found one: {"sector", "idea", "name", "money", "mode"?, "cofounder"?}
POST /api/startup/plan/              {"focus"?, "pace"?, "price"?} (also set from the weekly card)
POST /api/startup/mode/              {"mode": "side" | "full"}
POST /api/startup/money-in/          {"amount"}
POST /api/startup/salary/            {"monthly"}
POST /api/startup/topup/             {"monthly"}: moved from your account every week
GET  /api/startup/candidates/<role>/ three people for a role this week
POST /api/startup/hire/              {"role", "index"}
POST /api/startup/fire/              {"id"}
POST /api/startup/raise/             {"size": "small" | "standard" | "big"}; DELETE to stop raising
POST /api/startup/offers/<id>/       {"action": sign | ask | walk | accept | accept_earnout | counter | decline}
POST /api/startup/crunch/            {"action": bridge | cut | money | acquihire | shutdown, "amount"?, "people"?}
POST /api/startup/keep-going/        one more year without fit
GET  /api/startup/pivot/             three new ideas; POST {"idea"} to pivot
POST /api/startup/interview/        {"token", "choice": "a" | "b" | "c"}: ask a customer one of this week's questions
POST /api/startup/sell-to-team/      from year 5, while profitable
POST /api/startup/shutdown/
Raising from other players (app/game/backers.py):
POST /api/startup/backers/           {"goal", "pitch", "public", "ask"?: [user ids]} to open a round; DELETE to call it off
POST /api/startup/backers/ask/       {"ask": [user ids]}: up to 3 friends a day
GET  /api/startup/market/            the Startups category in Investments
GET  /api/startup/companies/<id>/    one company's page: story, growth, who has money in, its open round
POST /api/startup/market/<round>/    {"amount"} to back it; DELETE to take the money back (not on the last day)
POST /api/startup/market/<round>/decline/  say no to a founder who asked you
POST /api/startup/watch/             {"startup_id", "on"}: tell me when they raise
Going public (app/game/listing.py):
POST /api/startup/listing/           file to list it; DELETE to call it off
POST /api/startup/listing/choose/    {"step": bank | story | price | slow, "choice"}
GET  /api/startup/shares/            the shares you hold in listed companies
POST /api/startup/shares/<id>/sell/  {"part": 0.25 | 0.5 | 1, "price", "held"}: the price and shares on the screen
POST /api/startup/seen/              the celebrations were shown
Startup texts are answered with the texts reply route (/api/texts/messages/<id>/reply/).
"""
import logging

from flask import Blueprint, jsonify, request

from app.game import backers, listing, startup
from app.game.startup import StartupError
from app.utils.jwt_helper import require_auth
from app.utils.errors import oops

startup_bp = Blueprint('startup', __name__)
logger = logging.getLogger(__name__)


def _run(fn, *args, **kwargs):
    try:
        return jsonify({'success': True, 'data': fn(*args, **kwargs)}), 200
    except StartupError as e:
        return jsonify({'success': False, 'error': e.code, 'message': e.message, **({'details': e.data} if e.data else {})}), e.status
    except Exception as e:
        logger.exception('Startup request failed')
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500


def _body():
    return request.get_json(silent=True) or {}


@startup_bp.route('/', methods=['GET'])
@require_auth
def get_startup(current_user_id: str):
    return _run(startup.view, current_user_id)    # with no company: the founding screen and the last outcome


@startup_bp.route('/', methods=['POST'])
@require_auth
def found(current_user_id: str):
    b = _body()
    return _run(lambda: (startup.found(current_user_id, b.get('sector'), b.get('idea'), b.get('name'), b.get('money'),
                                       b.get('mode') or 'side', b.get('cofounder')), startup.view(current_user_id))[1])


@startup_bp.route('/plan/', methods=['POST'])
@require_auth
def plan(current_user_id: str):
    return _run(lambda: {'said': startup.apply_plan(current_user_id, _body()), **startup.view(current_user_id)})


@startup_bp.route('/mode/', methods=['POST'])
@require_auth
def mode(current_user_id: str):
    return _run(startup.set_mode, current_user_id, _body().get('mode'))


@startup_bp.route('/money-in/', methods=['POST'])
@require_auth
def money_in(current_user_id: str):
    return _run(startup.money_in, current_user_id, _body().get('amount'))


@startup_bp.route('/salary/', methods=['POST'])
@require_auth
def salary(current_user_id: str):
    return _run(startup.set_salary, current_user_id, _body().get('monthly'))


@startup_bp.route('/topup/', methods=['POST'])
@require_auth
def topup(current_user_id: str):
    return _run(startup.set_topup, current_user_id, _body().get('monthly'))


@startup_bp.route('/candidates/<role>/', methods=['GET'])
@require_auth
def candidates(current_user_id: str, role: str):
    return _run(startup.candidates, current_user_id, role)


@startup_bp.route('/hire/', methods=['POST'])
@require_auth
def hire(current_user_id: str):
    b = _body()
    return _run(startup.hire, current_user_id, b.get('role'), b.get('index', 0))


@startup_bp.route('/fire/', methods=['POST'])
@require_auth
def fire(current_user_id: str):
    return _run(startup.fire, current_user_id, _body().get('id'))


@startup_bp.route('/raise/', methods=['POST', 'DELETE'])
@require_auth
def raise_round(current_user_id: str):
    if request.method == 'DELETE':
        return _run(startup.cancel_raise, current_user_id)
    return _run(startup.start_raise, current_user_id, _body().get('size') or 'standard')


@startup_bp.route('/offers/<offer_id>/', methods=['POST'])
@require_auth
def offer(current_user_id: str, offer_id: str):
    return _run(startup.respond, current_user_id, offer_id, _body().get('action'))


@startup_bp.route('/crunch/', methods=['POST'])
@require_auth
def crunch(current_user_id: str):
    b = _body()
    return _run(startup.crunch_action, current_user_id, b.get('action'), b.get('amount'), b.get('people'))


@startup_bp.route('/keep-going/', methods=['POST'])
@require_auth
def keep_going(current_user_id: str):
    return _run(startup.keep_going, current_user_id)


@startup_bp.route('/pivot/', methods=['GET', 'POST'])
@require_auth
def pivot(current_user_id: str):
    if request.method == 'GET':
        return _run(lambda: {'ideas': startup.pivot_ideas(current_user_id)[0]})
    return _run(startup.pivot, current_user_id, _body().get('idea'))


@startup_bp.route('/interview/', methods=['POST'])
@require_auth
def interview(current_user_id: str):
    b = _body()
    return _run(startup.interview, current_user_id, b.get('token'), b.get('choice'))


@startup_bp.route('/sell-to-team/', methods=['POST'])
@require_auth
def sell_to_team(current_user_id: str):
    return _run(startup.sell_to_team, current_user_id)


@startup_bp.route('/shutdown/', methods=['POST'])
@require_auth
def shutdown(current_user_id: str):
    return _run(startup.close, current_user_id, 'shutdown')


@startup_bp.route('/seen/', methods=['POST'])
@require_auth
def seen(current_user_id: str):
    return _run(startup.seen, current_user_id)


@startup_bp.route('/backers/', methods=['POST'])
@require_auth
def open_backer_round(current_user_id: str):
    b = _body()
    return _run(lambda: backers.open_round(current_user_id, b.get('goal'), b.get('pitch'), b.get('public', True) is not False, b.get('ask')))


@startup_bp.route('/backers/', methods=['DELETE'])
@require_auth
def cancel_backer_round(current_user_id: str):
    return _run(backers.cancel_round, current_user_id)


@startup_bp.route('/backers/ask/', methods=['POST'])
@require_auth
def ask_backers(current_user_id: str):
    return _run(lambda: backers.ask_friends(current_user_id, _body().get('ask')))


@startup_bp.route('/market/', methods=['GET'])
@require_auth
def market(current_user_id: str):
    return _run(backers.market, current_user_id)


@startup_bp.route('/companies/<uuid:startup_id>/', methods=['GET'])
@require_auth
def company_page(current_user_id: str, startup_id):
    return _run(backers.company_page, current_user_id, str(startup_id))


@startup_bp.route('/market/<uuid:raise_id>/', methods=['POST'])
@require_auth
def back_startup(current_user_id: str, raise_id):
    return _run(lambda: backers.pledge(current_user_id, str(raise_id), _body().get('amount')))


@startup_bp.route('/market/<uuid:raise_id>/', methods=['DELETE'])
@require_auth
def unback_startup(current_user_id: str, raise_id):
    return _run(backers.take_back, current_user_id, str(raise_id))


@startup_bp.route('/market/<uuid:raise_id>/decline/', methods=['POST'])
@require_auth
def decline_backing(current_user_id: str, raise_id):
    return _run(backers.decline, current_user_id, str(raise_id))


@startup_bp.route('/listing/', methods=['POST'])
@require_auth
def go_public(current_user_id: str):
    return _run(listing.file, current_user_id)


@startup_bp.route('/listing/', methods=['DELETE'])
@require_auth
def call_off_listing(current_user_id: str):
    return _run(listing.call_off, current_user_id)


@startup_bp.route('/listing/choose/', methods=['POST'])
@require_auth
def choose_listing(current_user_id: str):
    b = _body()
    return _run(lambda: listing.choose(current_user_id, b.get('step'), b.get('choice')))


@startup_bp.route('/shares/', methods=['GET'])
@require_auth
def my_shares(current_user_id: str):
    return _run(lambda: {'shares': listing.my_shares(current_user_id)})


@startup_bp.route('/shares/<uuid:share_id>/sell/', methods=['POST'])
@require_auth
def sell_shares(current_user_id: str, share_id):
    b = _body()
    return _run(lambda: listing.sell(current_user_id, str(share_id), b.get('part'), b.get('price'), b.get('held')))


@startup_bp.route('/watch/', methods=['POST'])
@require_auth
def watch_startup(current_user_id: str):
    b = _body()
    return _run(lambda: backers.watch(current_user_id, b.get('startup_id'), b.get('on', True) is not False))
