"""
Cron job routes — called by Supabase pg_cron scheduler.

Separated from user-facing routes (Single Responsibility Principle).
All endpoints are protected by a shared CRON_SECRET to prevent
unauthorized external calls.
"""

from flask import Blueprint, request, jsonify, current_app
import hmac
from functools import wraps

from jobs.daily_mentor_analysis import run_daily_mentor_analysis
from jobs.event_deadlines import run_event_deadlines
from jobs.inactive_users_monitor import run_inactive_users_monitor
from jobs.week_ready_nudge import run_week_ready_nudge
from jobs.cast_pushes import run_cast_pushes
from jobs.tester_quiz import run_tester_quiz
from app.utils import after_reply
from app.utils.errors import oops

cron_bp = Blueprint('cron', __name__)


# ── Auth decorator ──────────────────────────────────────────────
def require_cron_secret(f):
    """Verify the request carries the correct CRON_SECRET bearer token."""
    @wraps(f)
    def decorated(*args, **kwargs):
        cron_secret = current_app.config.get('CRON_SECRET')
        if not cron_secret:
            # If no secret is configured, reject all cron calls
            return jsonify({'success': False, 'error': 'CRON_SECRET not configured'}), 500

        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'error': 'Missing or invalid Authorization header'}), 401

        token = auth_header.split('Bearer ', 1)[1]
        if not hmac.compare_digest(token.encode(), cron_secret.encode()):
            return jsonify({'success': False, 'error': 'Invalid cron secret'}), 401

        after_reply.nobody_waits()
        return f(*args, **kwargs)
    return decorated


# ── Daily Jobs ──────────────────────────────────────────────────

@cron_bp.route('/mentor-analysis/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_mentor_analysis():
    """Daily mentor analysis — Schedule: 0 6 * * * (6 AM daily)"""
    try:
        result = run_daily_mentor_analysis()
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        import traceback
        import logging
        error_logger = logging.getLogger(__name__)
        error_logger.error(f"Mentor analysis failed: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False, 
            'error': oops(e),
            'type': type(e).__name__
        }), 500


@cron_bp.route('/event-deadlines/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_event_deadlines():
    """Answer life events left unanswered past their time limit — Schedule: 0 9 * * * (9 AM daily)"""
    try:
        result = run_event_deadlines()
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        import traceback
        import logging
        error_logger = logging.getLogger(__name__)
        error_logger.error(f"Event deadlines failed: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False, 
            'error': oops(e),
            'type': type(e).__name__
        }), 500

@cron_bp.route('/inactive-users-monitor/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_inactive_users_monitor():
    """Inactive users monitor — Schedule: 0 10 * * * (10 AM daily)"""
    try:
        result = run_inactive_users_monitor()
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        import traceback
        import logging
        error_logger = logging.getLogger(__name__)
        error_logger.error(f"Inactive users monitor failed: {str(e)}\n{traceback.format_exc()}")
        return jsonify({
            'success': False, 
            'error': oops(e),
            'type': type(e).__name__
        }), 500


# ── Monthly Jobs ────────────────────────────────────────────────

@cron_bp.route('/week-ready/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_week_ready():
    """'Your week is ready' push from a cast member, max one a day — Schedule: 0 16 * * *"""
    try:
        return jsonify({'success': True, 'data': run_week_ready_nudge()}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception('Week-ready nudge failed')
        return jsonify({'success': False, 'error': oops(e)}), 500


# ── Diagnostic Endpoint ─────────────────────────────────────────

@cron_bp.route('/mission-deadlines/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_mission_deadlines():
    """Decide mission decisions left past their deadline — Schedule: daily"""
    from app.game.mission_decisions import run_mission_deadlines
    try:
        return jsonify({'success': True, 'data': run_mission_deadlines()}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception('Mission deadlines failed')
        return jsonify({'success': False, 'error': oops(e)}), 500


@cron_bp.route('/push-receipts/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_push_receipts():
    """Read Expo push receipts and clear tokens of uninstalled apps — Schedule: hourly"""
    from app import supabase
    from app.services.push_notification_service import ExpoPushService
    try:
        result = ExpoPushService.check_receipts(supabase)
        return jsonify({'success': True, 'data': result}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Push receipts failed: {e}", exc_info=True)
        return jsonify({'success': False, 'error': oops(e)}), 500


@cron_bp.route('/health/', methods=['GET', 'POST'], strict_slashes=False)
@require_cron_secret
def cron_health():
    """Diagnostic endpoint to verify cron job infrastructure is operational"""
    from app import supabase
    
    diagnostics = {
        'supabase_client_initialized': supabase is not None,
        'cron_secret_configured': bool(current_app.config.get('CRON_SECRET')),
        'supabase_url_set': bool(current_app.config.get('SUPABASE_URL')),
        'service_role_key_set': bool(current_app.config.get('SUPABASE_SERVICE_ROLE_KEY')),
        'regular_key_set': bool(current_app.config.get('SUPABASE_KEY')),
    }
    
    # Test database connection
    try:
        if supabase:
            supabase.table('assets').select('id').limit(1).execute()
            diagnostics['database_accessible'] = True
        else:
            diagnostics['database_accessible'] = False
            diagnostics['error'] = 'Supabase client is None'
    except Exception as e:
        diagnostics['database_accessible'] = False
        diagnostics['error'] = str(e)
    
    return jsonify({
        'success': all([
            diagnostics.get('supabase_client_initialized'),
            diagnostics.get('cron_secret_configured'),
            diagnostics.get('database_accessible')
        ]),
        'diagnostics': diagnostics
    }), 200


@cron_bp.route('/after-reply/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_after_reply():
    """Work saved for after a reply (app/utils/after_reply.py). The database calls this whenever a note is saved."""
    try:
        return jsonify({'success': True, 'data': {'done': after_reply.run_waiting()}}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception('After-reply work failed')
        return jsonify({'success': False, 'error': oops(e)}), 500


@cron_bp.route('/cast-pushes/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_cast_pushes():
    """Unread texts from the cast, an hour after they were written, backer rounds whose time is up
    (app/game/backers.py), the day's price for listed startups (app/game/listing.py), and after-reply work whose call got lost
    (app/utils/after_reply.py). Schedule: */15 * * * *"""
    try:
        after_reply.tidy()
    except Exception as e:      # (or the table isn't there yet)
        import logging
        logging.getLogger(__name__).warning(f"After-reply work not checked: {e}")
    try:
        from app.game import backers
        backers.tick()
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Backer rounds failed: {e}", exc_info=True)
    try:
        from app.game import listing
        listing.tick()
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Listed startups failed: {e}", exc_info=True)
    try:
        return jsonify({'success': True, 'data': run_cast_pushes()}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Cast pushes failed: {e}", exc_info=True)
        return jsonify({'success': False, 'error': oops(e)}), 500


@cron_bp.route('/tester-quiz/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_tester_quiz():
    """Jordan's money-quiz invitations for players who are away — Schedule: 0 15 * * *"""
    try:
        return jsonify({'success': True, 'data': run_tester_quiz()}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception('Tester quiz job failed')
        return jsonify({'success': False, 'error': oops(e)}), 500


@cron_bp.route('/rich-list/', methods=['POST'], strict_slashes=False)
@require_cron_secret
def cron_rich_list():
    """The Rich List: publishes the next issue once 13 days have passed — Schedule: 0 9 * * * (daily)"""
    try:
        from app.game import rich_list
        return jsonify({'success': True, 'data': rich_list.publish()}), 200
    except Exception as e:
        import logging
        logging.getLogger(__name__).exception('Rich List job failed')
        return jsonify({'success': False, 'error': oops(e)}), 500
