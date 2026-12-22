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
from app.services.push_notification_service import ExpoPushService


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
        data = SendMessageRequest(**request.json)
        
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
        
        # Verify recipient exists
        recipient_check = supabase.table('profiles').select('id').eq('user_id', str(data.recipient_id)).execute()
        
        if not recipient_check.data:
            return jsonify({
                'success': False,
                'error': 'RECIPIENT_NOT_FOUND',
                'message': 'Recipient user not found'
            }), 404
        
        # A reply must quote a message from this same conversation (either side of it).
        reply_to_id = str(data.reply_to_id) if data.reply_to_id else None
        if reply_to_id:
            quoted = supabase.table('chat_messages').select('sender_id, recipient_id').eq('id', reply_to_id).limit(1).execute().data
            pair = {current_user_id, str(data.recipient_id)}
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
            'recipient_id': str(data.recipient_id),
            'content': content,
            'status': 'sent',
            'type': 'text',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        if reply_to_id:
            row['reply_to_id'] = reply_to_id
        supabase.table('chat_messages').insert(row).execute()
        
        # Create notification for recipient
        supabase.table('notifications').insert({
            'user_id': str(data.recipient_id),
            'type': 'system',
            'title': 'New Message',
            'message': content[:80] + ('...' if len(content) > 80 else ''),
            'related_user_id': current_user_id,
            'read': False
        }).execute()
        
        # Send push notification to recipient with sender's name
        try:
            # Get sender's name for push notification
            sender_profile = supabase.table('profiles').select('username').eq('user_id', current_user_id).execute()
            sender_name = 'Someone'
            if sender_profile.data and len(sender_profile.data) > 0:
                sender_name = sender_profile.data[0].get('username', 'Someone')
            
            # Create message preview (first 50 chars)
            message_preview = content[:50] + ('...' if len(content) > 50 else '')
            
            ExpoPushService.send_notification_to_user(
                supabase_client=supabase,
                user_id=str(data.recipient_id),
                title=f'💬 Message from {sender_name}',
                body=f'{message_preview}',
                notification_type='message',
                data={
                    'sender_id': current_user_id,
                    'sender_name': sender_name,
                    'message_id': message_id,
                    'screen': f'/chat/{current_user_id}'
                }
            )
        except Exception as e:
            # Log error but don't fail the request
            print(f"Failed to send push notification: {str(e)}")
        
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
    except Exception as e:
        return jsonify({
            'success': False,
            'error': 'OPERATION_FAILED',
            'message': str(e)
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
        data = ReactRequest(**(request.json or {}))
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
        return jsonify({'success': False, 'error': 'OPERATION_FAILED', 'message': str(e)}), 500
