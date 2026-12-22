from flask import Blueprint, request, jsonify
from pydantic import ValidationError
from app.services.user_service import UserService
from app.schemas.user_schema import UserCreate
from app.utils import throttle

# Older app versions sign in through here (the current app goes to Supabase directly).
LOGIN_FAILS, LOGIN_WINDOW_S = 5, 15 * 60
# Older app versions also sign up through here (the current app calls Supabase directly).
# From one address, and one address can be many people: a campus Wi-Fi, or a mobile network that puts
# its customers behind one. A freshly installed APK signs up through here until its first update.
SIGNUPS_PER_HOUR = 60

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login/', methods=['POST'])
def login():
    try:
        data = request.get_json(silent=True) or {}
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
             return jsonify({'error': 'Email and password are required'}), 400

        # Scripted guessing at one account: refuse after LOGIN_FAILS wrong passwords in LOGIN_WINDOW_S.
        key = f'login:{str(email).strip().lower()}'
        if throttle.blocked(key, LOGIN_FAILS, LOGIN_WINDOW_S):
            return jsonify({'error': 'Too many sign-in attempts. Wait 15 minutes and try again.'}), 429

        # Authenticate with Supabase
        try:
            auth_response = UserService.authenticate(email, password)
        except ValueError:
            throttle.failed(key)
            raise
        throttle.clear(key)
        session = auth_response.session
        user = auth_response.user

        return jsonify({
            'success': True, 
            'data': {
                'token': session.access_token,
                'refresh_token': session.refresh_token,
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'username': (user.user_metadata or {}).get('username')
                }
            }
        }), 200

    except ValueError as e:
        # Catch explicit auth errors (e.g. "Invalid login credentials")
        return jsonify({'error': str(e)}), 401
    except Exception as e:
        print(f"LOGIN ERROR: {e}")
        return jsonify({'error': 'Internal Server Error'}), 500

@auth_bp.route('/logout/', methods=['POST'])
def logout():
    """
    Log out the user.
    Front-end handles token deletion.
    """
    return jsonify({
        'success': True,
        'message': 'Logged out successfully'
    }), 200

@auth_bp.route('/register/', methods=['POST'])
def register():
    try:
        # Validate input using Pydantic
        user_data = UserCreate(**(request.get_json(silent=True) or {}))

        key = f'signup:{throttle.client_ip(request)}'
        if throttle.blocked(key, SIGNUPS_PER_HOUR, 3600):
            return jsonify({'error': 'Too many new accounts from this network. Try again in an hour.'}), 429
        throttle.hit(key)
        
        # Register with Supabase
        auth_response = UserService.create_user(user_data)
        user = auth_response.user
        session = auth_response.session
        
        response_data = {
            'success': True,
            'data': {
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'username': (user.user_metadata or {}).get('username'),
                    'created_at': user.created_at
                }
            }
        }

        # Add session data if available (Supabase auto-login after sign-up)
        if session:
            response_data['data']['token'] = session.access_token
            response_data['data']['refresh_token'] = session.refresh_token

        return jsonify(response_data), 201

    except ValidationError as e:
        return jsonify(e.errors()), 400
    except ValueError as e:
        # Catch auth API errors (e.g. "User already registered")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        print(f"ERROR: {e}")
        # Check if it is a requests connection error (Supabase unreachable)
        return jsonify({'error': 'Internal Server Error'}), 500

# Google sign-in is handled entirely by Supabase Auth on the client:
#   supabase.auth.signInWithIdToken({ provider: 'google', token: idToken })
# The old /google-signin/ endpoint minted its own JWTs for a separate `users`
# table; Supabase rejected those sessions, so it was removed.
