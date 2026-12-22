"""
Chat management routes
Handles sending messages with JWT authentication to prevent impersonation
"""
from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.utils.jwt_helper import require_auth
from app.schemas.chat_schema import ReactRequest, SendMessageRequest, SendMessageResponse
from app import supabase
import os
import uuid
from datetime import datetime, timezone
import logging
from datetime import timedelta
from app.services.push_notification_service import ExpoPushService
from app.utils import background_task
from app.utils.perf import parallel
from app.utils.errors import oops

logger = logging.getLogger(__name__)

# Each message is a notification and a push on the other player's phone: cap how fast anyone can send.
SEND_LIMIT, SEND_WINDOW_S = 20, 60


chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/send/', methods=['POST'])
@require_auth
def send_message(current_user_id: str):
    """
    Send a chat message
    
    This endpoint:
    1. Validates the request
    2. Verifies sender_id matches JWT (prevents impersonation)
    3. Creates message with server-controlled sender_id
    4. Creates notification for recipient
    
    Security: sender_id is taken from JWT, not from request
    """
    try:
        # Validate request
        data = SendMessageRequest(**(request.get_json(silent=True) or {}))
        
        # Validate content
        content = data.content.strip()
        if not content:
            return jsonify({
                'success': False,
                'error': 'EMPTY_MESSAGE',
                'message': 'Message content cannot be empty'
            }), 400
        
        # Check if trying to message self
        if str(data.recipient_id) == current_user_id:
            return jsonify({
                'success': False,
                'error': 'INVALID_RECIPIENT',
                'message': 'You cannot send messages to yourself'
            }), 400
        
        recipient_id = str(data.recipient_id)
        reply_to_id = str(data.reply_to_id) if data.reply_to_id else None
        since = (datetime.now(timezone.utc) - timedelta(seconds=SEND_WINDOW_S)).isoformat()
        # These reads don't depend on each other: one wait instead of four.
        recipient, quoted, sent_lately, me = parallel(
            lambda: supabase.table('profiles').select('id').eq('user_id', recipient_id).limit(1).execute().data,
            lambda: supabase.table('chat_messages').select('sender_id, recipient_id').eq('id', reply_to_id).limit(1).execute().data
            if reply_to_id else None,
            lambda: supabase.table('chat_messages').select('id', count='exact').eq('sender_id', current_user_id)
            .gte('timestamp', since).limit(SEND_LIMIT + 1).execute(),
            lambda: supabase.table('profiles').select('username').eq('user_id', current_user_id).limit(1).execute().data,
        )

        if not recipient:
            return jsonify({
                'success': False,
                'error': 'RECIPIENT_NOT_FOUND',
                'message': 'Recipient user not found'
            }), 404

        sent = sent_lately.count if sent_lately.count is not None else len(sent_lately.data or [])
        if sent >= SEND_LIMIT:
            return jsonify({
                'success': False,
                'error': 'RATE_LIMITED',
                'message': "You're sending messages too fast. Wait a minute and try again."
            }), 429

        # A reply must quote a message from this same conversation (either side of it).
        if reply_to_id:
            pair = {current_user_id, recipient_id}
            if not quoted or {str(quoted[0]['sender_id']), str(quoted[0]['recipient_id'])} != pair:
                return jsonify({
                    'success': False,
                    'error': 'INVALID_REPLY',
                    'message': "That message isn't in this chat."
                }), 400

        # Create message (sender_id from JWT, not request!)
        message_id = str(uuid.uuid4())
        row = {
            'id': message_id,
            'sender_id': current_user_id,  # From JWT - cannot be spoofed!
            'recipient_id': recipient_id,
            'content': content,
            'status': 'sent',
            'type': 'text',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        if reply_to_id:
            row['reply_to_id'] = reply_to_id
        supabase.table('chat_messages').insert(row).execute()

        sender_name = ((me or [{}])[0].get('username')) or 'Someone'

        def tell_recipient():
            """The notification row and the push, after the reply: the sender's message is already saved."""
            supabase.table('notifications').insert({
                'user_id': recipient_id,
                'type': 'system',
                'title': 'New Message',
                'message': content[:80] + ('...' if len(content) > 80 else ''),
                'related_user_id': current_user_id,
                'read': False
            }).execute()
            ExpoPushService.send_notification_to_user(
                supabase_client=supabase,
                user_id=recipient_id,
                title=f'💬 Message from {sender_name}',
                body=content[:50] + ('...' if len(content) > 50 else ''),
                notification_type='message',
                data={
                    'sender_id': current_user_id,
                    'sender_name': sender_name,
                    'message_id': message_id,
                    'screen': f'/chat/{current_user_id}'
                }
            )

        background_task.run_in_background(tell_recipient)

        return jsonify({
            'success': True,
            'message': 'Message sent successfully',
            'message_id': uuid.UUID(message_id)
        }), 200
        
    except ValidationError as e:
        return jsonify({
            'success': False,
            'error': 'VALIDATION_ERROR',
            'message': 'Invalid request data',
            'details': e.errors()
        }), 400
    except Exception:
        logger.exception('Sending a chat message failed')
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': "Your message didn't send. Try again."
        }), 500


# The reaction bar in the app (components/chat/ChatKit.tsx REACTIONS): keep the two lists the same.
REACTIONS = ('👍', '❤️', '😂', '😮', '😢', '🙏', '🔥')
VS16 = '\ufe0f'


def _reaction(emoji):
    """One of REACTIONS (with or without the emoji variation selector), else None."""
    if not emoji:
        return None
    e = emoji.strip()
    for r in REACTIONS:
        if e == r or e == r.replace(VS16, '') or e + VS16 == r:
            return r
    return None


@chat_bp.route('/react/', methods=['POST'])
@require_auth
def react(current_user_id: str):
    """
    React to a message in one of your chats, like WhatsApp: one reaction each, the same emoji again
    removes it, another replaces it. The other person sees it live (realtime on chat_messages) and,
    when it's on their message and new, gets a push. Returns the message's reactions.
    """
    try:
        data = ReactRequest(**(request.get_json(silent=True) or {}))
    except ValidationError as e:
        return jsonify({'success': False, 'error': 'VALIDATION_ERROR', 'message': 'Invalid request data', 'details': e.errors()}), 400
    try:
        emoji = _reaction(data.emoji)
        if data.emoji and not emoji:
            return jsonify({'success': False, 'error': 'INVALID_REACTION', 'message': "That reaction isn't available."}), 400
        message_id = str(data.message_id)
        rows = supabase.table('chat_messages').select('id, sender_id, recipient_id, content, reactions') \
            .eq('id', message_id).limit(1).execute().data
        if not rows or current_user_id not in (str(rows[0]['sender_id']), str(rows[0]['recipient_id'])):
            return jsonify({'success': False, 'error': 'NOT_FOUND', 'message': "That message isn't in your chats."}), 404
        msg = rows[0]
        before = (msg.get('reactions') or {}).get(current_user_id)
        if emoji == before:
            emoji = None                                     # the same one again: take it back
        res = supabase.rpc('chat_react', {'p_message': message_id, 'p_user': current_user_id, 'p_emoji': emoji}).execute()
        reactions = res.data if isinstance(res.data, dict) else (msg.get('reactions') or {})

        # A new reaction on their message tells them (a changed or removed one doesn't: no buzzing on every tap).
        author = str(msg['sender_id'])
        if emoji and not before and author != current_user_id:
            try:
                me = supabase.table('profiles').select('username').eq('user_id', current_user_id).limit(1).execute().data
                name = (me[0].get('username') if me else None) or 'Someone'
                text = msg.get('content') or ''
                ExpoPushService.send_notification_to_user(
                    supabase_client=supabase,
                    user_id=author,
                    title=f'{name} reacted {emoji} to your message',
                    body=f'"{text[:60]}{"…" if len(text) > 60 else ""}"',
                    notification_type='message',
                    data={'sender_id': current_user_id, 'sender_name': name, 'message_id': message_id,
                          'screen': f'/chat/{current_user_id}'},
                )
            except Exception as e:  # the reaction is saved; the push is a bonus
                print(f"Failed to send reaction push: {e}")

        return jsonify({'success': True, 'data': {'message_id': message_id, 'reactions': reactions, 'emoji': emoji}}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': oops(e)}), 500
