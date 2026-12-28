"""
Notification management routes
Handles push token registration and notification management with JWT authentication
"""
from flask import Blueprint, request, jsonify
from pydantic import ValidationError, BaseModel, Field
from app.utils.jwt_helper import require_auth
from app.services.push_notification_service import ExpoPushService
from app.services import fcm
from app import supabase
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Optional
from app.utils.errors import oops

logger = logging.getLogger(__name__)

notification_bp = Blueprint('notification', __name__)


# Pydantic schemas
class RegisterTokenRequest(BaseModel):
    push_token: str = Field(..., min_length=1)
    # Android only: the phone's Firebase token, so pushes can go straight through Firebase (see
    # app/services/fcm.py). Left out by iPhones and older app versions, which clears any old one.
    fcm_token: Optional[str] = None


class TestPushRequest(BaseModel):
    title: Optional[str] = "Test Notification"
    body: Optional[str] = "This is a test push notification from Adulting!"
    # Seconds to wait before sending, so the player can leave the app and see it arrive in the background.
    delay: int = Field(0, ge=0, le=15)


@notification_bp.route('/register-token/', methods=['POST'])
@require_auth
def register_push_token(current_user_id: str):
    """
    Register or update a user's push notification token
    
    This endpoint:
    1. Validates the push token format (must be Expo format: ExponentPushToken[...])
    2. Saves the token to the user's profile in Supabase
    3. Records the timestamp of the update
    4. Returns success only if token is saved
    
    Security: user_id is taken from JWT, not from request
    """
    try:
        # Validate request
        data = RegisterTokenRequest(**(request.get_json(silent=True) or {}))
        
        if not ExpoPushService.validate_push_token(data.push_token):
            return jsonify({
                'success': False,
                'error': 'INVALID_TOKEN_FORMAT',
                'message': 'Invalid Expo push token format. Expected ExponentPushToken[...] or ExpoPushToken[...]'
            }), 400
        
        try:
            # A device belongs to one player. If someone else signed in on this
            # phone before (and never signed out cleanly), take the token off
            # their profile, or they'd keep receiving this player's pushes and
            # this player would receive theirs.
            supabase.table('profiles') \
                .update({'expo_push_token': None, 'push_token_updated_at': datetime.now(timezone.utc).isoformat()}) \
                .eq('expo_push_token', data.push_token) \
                .neq('user_id', current_user_id) \
                .execute()

            fcm_token = data.fcm_token if fcm.valid_token(data.fcm_token) else None
            if fcm_token:  # same rule for the Firebase token: one phone, one player
                supabase.table('profiles').update({'fcm_token': None}) \
                    .eq('fcm_token', fcm_token).neq('user_id', current_user_id).execute()

            row = {
                'expo_push_token': data.push_token,
                # None when this phone has none (iPhone, older app): an old phone's token must not
                # keep getting this player's pushes.
                'fcm_token': fcm_token,
                'push_token_updated_at': datetime.now(timezone.utc).isoformat()
            }
            try:
                result = supabase.table('profiles').update(row).eq('user_id', current_user_id).execute()
            except Exception as e:
                if 'fcm_token' not in str(e):
                    raise
                row.pop('fcm_token')  # database not migrated yet: keep the Expo token working
                result = supabase.table('profiles').update(row).eq('user_id', current_user_id).execute()
            
            if not result.data:
                return jsonify({
                    'success': False,
                    'error': 'UPDATE_FAILED',
                    'message': 'Failed to save push token to profile'
                }), 500
            
            logger.info(f"Push token registered for user {current_user_id}")
            return jsonify({
                'success': True,
                'message': 'Push token registered successfully'
            }), 200
            
        except Exception as db_error:
            logger.error(f"Database error saving push token for user {current_user_id}: {str(db_error)}")
            return jsonify({
                'success': False,
                'error': 'DATABASE_ERROR',
                'message': 'Failed to save push token to database'
            }), 500
        
    except ValidationError as e:
        return jsonify({
            'success': False,
            'error': 'VALIDATION_ERROR',
            'message': 'Invalid request data',
            'details': e.errors()
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500


@notification_bp.route('/update-token/', methods=['PUT'])
@require_auth
def update_push_token(current_user_id: str):
    """
    Update an existing push token (alias for register-token)
    """
    return register_push_token.__wrapped__(current_user_id)  # skip re-running @require_auth


@notification_bp.route('/unregister-token/', methods=['DELETE'])
@require_auth
def unregister_push_token(current_user_id: str):
    """
    Remove the player's push token (called by the app before signing out).

    Optional ?push_token=<this device's token>: only clear it if the profile
    still holds THIS device's token, so signing out on an old phone doesn't
    silence the phone the player actually uses now.
    """
    try:
        query = supabase.table('profiles') \
            .update({
                'expo_push_token': None,
                'fcm_token': None,
                'push_token_updated_at': datetime.now(timezone.utc).isoformat()
            }) \
            .eq('user_id', current_user_id)
        device_token = request.args.get('push_token')
        if device_token:
            query = query.eq('expo_push_token', device_token)
        result = query.execute()
        
        if result.data or device_token:
            logger.info(f"Push token unregistered for user {current_user_id}")
            return jsonify({
                'success': True,
                'message': 'Push token unregistered successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'UPDATE_FAILED',
                'message': 'Failed to unregister push token'
            }), 500
        
    except Exception as e:
        logger.error(f"Error unregistering push token for user {current_user_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500


@notification_bp.route('/test-push/', methods=['POST'])
@require_auth
def test_push_notification(current_user_id: str):
    """
    Send a test push notification to the current user
    
    Useful for debugging and verifying push notifications are working
    """
    try:
        # Parse optional custom message
        data = request.json or {}
        test_data = TestPushRequest(**data)
        if test_data.delay:
            time.sleep(test_data.delay)  # gevent workers: only this request waits

        # Send test notification
        success = ExpoPushService.send_notification_to_user(
            supabase_client=supabase,
            user_id=current_user_id,
            title=test_data.title,
            body=test_data.body,
            notification_type='test',
            data={'test': True}
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Test notification sent successfully'
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': 'SEND_FAILED',
                'message': 'Failed to send test notification. Check if push token is registered.'
            }), 400
        
    except ValidationError as e:
        return jsonify({
            'success': False,
            'error': 'VALIDATION_ERROR',
            'message': 'Invalid request data',
            'details': e.errors()
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500


@notification_bp.route('/mark-read/<notification_id>/', methods=['PUT'])
@require_auth
def mark_notification_read(current_user_id: str, notification_id: str):
    """
    Mark a notification as read
    
    This is handled client-side via Supabase, but provided as a
    backup endpoint for consistency
    """
    try:
        # Verify notification belongs to user and mark as read
        result = supabase.table('notifications').update({
            'read': True
        }).eq('id', notification_id).in_('user_id', resolve_user_ids(current_user_id)).execute()
        
        if not result.data:
            return jsonify({
                'success': False,
                'error': 'NOTIFICATION_NOT_FOUND',
                'message': 'Notification not found or does not belong to user'
            }), 404
        
        return jsonify({
            'success': True,
            'message': 'Notification marked as read'
        }), 200
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': oops(e)
        }), 500


def resolve_user_ids(user_id: str) -> list:
    """Resolve both Auth UID and Profile UUID"""
    try:
        res = supabase.table('profiles').select('id, user_id').eq('user_id', user_id).limit(1).execute()
        if res.data:
            p = res.data[0]
            return list({str(p['user_id']), str(p['id'])})
        res = supabase.table('profiles').select('id, user_id').eq('id', user_id).limit(1).execute()
        if res.data:
            p = res.data[0]
            return list({str(p['user_id']), str(p['id'])})
    except:
        pass
    return [user_id]


@notification_bp.route('/', methods=['GET'])
@require_auth
def get_all_notifications(current_user_id: str):
    """Get all notifications"""
    try:
        user_ids = resolve_user_ids(current_user_id)
        limit = request.args.get('limit', 20, type=int)
        response = supabase.table('notifications').select('*').in_('user_id', user_ids).order('created_at', desc=True).limit(limit).execute()
        return jsonify({'success': True, 'data': _with_people(_with_startups(response.data or []))}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


def _with_startups(rows):
    """Add 'startup_id' to "Friend Founded a Startup" rows, so they open that company's page. Rows from before the id was
    saved: the newest company that player had founded by then."""
    news = [r for r in rows if r.get('type') == 'discover_startup' and r.get('title') == ExpoPushService.FOUNDED_TITLE]
    for r in news:
        r['startup_id'] = r.get('asset_id')
    old = [r for r in news if not r['startup_id'] and r.get('related_user_id')]
    if not old:
        return rows
    try:
        when = lambda t: datetime.fromisoformat(str(t).replace('Z', '+00:00'))
        made = supabase.table('startups').select('id, founder_id, created_at') \
            .in_('founder_id', list({str(r['related_user_id']) for r in old})).execute().data or []
        for r in old:
            # A minute's grace: the company is stamped by our clock, the notification by the database's.
            by_then = [(when(s['created_at']), str(s['id'])) for s in made if str(s['founder_id']) == str(r['related_user_id'])
                       and when(s['created_at']) <= when(r['created_at']) + timedelta(minutes=1)]
            r['startup_id'] = max(by_then)[1] if by_then else None
    except Exception as e:  # the app opens the founder's profile instead
        logger.warning(f'Could not match startups to notifications: {e}')
    return rows


def _with_people(rows):
    """Add 'actor' (who it's about: name and face) to notifications that are about another player."""
    ids = list({str(r['related_user_id']) for r in rows if r.get('related_user_id')})
    if not ids:
        return rows
    try:
        people = {str(p['user_id']): p for p in supabase.table('profiles').select('user_id, username, profile_picture_url')
                  .in_('user_id', ids).execute().data or []}
        from app.game.life import avatars_for
        faces = avatars_for(ids)
        for r in rows:
            who = str(r.get('related_user_id') or '')
            if who in people:
                r['actor'] = {'username': people[who].get('username'), 'profile_picture_url': people[who].get('profile_picture_url'),
                              'avatar': (faces.get(who) or {}).get('avatar')}
    except Exception as e:  # the list matters more than the faces
        logger.warning(f'Could not add people to notifications: {e}')
    return rows


@notification_bp.route('/unread/', methods=['GET'])
@require_auth
def get_unread_count(current_user_id: str):
    """Get count of unread notifications"""
    try:
        user_ids = resolve_user_ids(current_user_id)
        response = supabase.table('notifications').select('id', count='exact').in_('user_id', user_ids).eq('read', False).execute()
        return jsonify({'success': True, 'data': response.count}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500


@notification_bp.route('/read-all/', methods=['PUT'])
@require_auth
def mark_all_read(current_user_id: str):
    """Mark all notifications as read"""
    try:
        supabase.table('notifications').update({'read': True}).in_('user_id', resolve_user_ids(current_user_id)).eq('read', False).execute()
        return jsonify({'success': True, 'message': 'All marked as read'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': oops(e)}), 500
