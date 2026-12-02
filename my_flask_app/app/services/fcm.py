"""
Android pushes straight through Firebase Cloud Messaging (FCM HTTP v1), as *notification* messages.

Why: Expo's push service hands Android a data message that the app has to wake up to display. Phones
that put apps to sleep (Vivo, Oppo, Xiaomi...) then drop it unless the player changes battery
settings. A notification message is displayed by Android itself, even when the app is asleep.

The app registers its FCM device token next to its Expo token (profiles.fcm_token). When a player
has one, ExpoPushService sends through here first and falls back to Expo if this fails, so a
misconfiguration here can never cost a push.

Credentials: no key file. On Cloud Run the service's own identity is used (Application Default
Credentials); it needs the "Firebase Cloud Messaging API Admin" role on the Firebase project, which
`./deploy.sh fcm` grants. Without credentials (e.g. tests, a laptop without ADC) FCM is simply off
and everything goes through Expo as before.

Tap data: expo-notifications reads a notification's data from the `body` key (a JSON string), the
same place Expo puts it, so tap routing in the app works unchanged.
"""
import json
import logging
import os
import threading
from typing import Dict, Optional, Tuple

import requests

logger = logging.getLogger(__name__)

PROJECT_ID = os.environ.get('FCM_PROJECT_ID', 'adulting-7e493')   # the Firebase project in google-services.json
SCOPE = 'https://www.googleapis.com/auth/firebase.messaging'
CHANNEL_ID = 'default'   # created by the app (lib/pushRegistration.ts)

# Errors that mean this device token is dead: forget it (the app registers a fresh one on next launch).
DEAD_TOKEN_ERRORS = {'UNREGISTERED', 'NOT_FOUND'}

_lock = threading.Lock()
_credentials = None
_unavailable = False


def valid_token(token) -> bool:
    """FCM registration tokens are long opaque strings without spaces."""
    return isinstance(token, str) and 32 <= len(token) <= 4096 and not any(c.isspace() for c in token)


def _access_token() -> Optional[str]:
    """A fresh OAuth token for FCM, or None when no credentials are available (FCM is then off)."""
    global _credentials, _unavailable
    if os.environ.get('FCM_DISABLED', '').lower() in ('1', 'true', 'yes'):
        return None
    with _lock:
        if _unavailable:
            return None
        try:
            import google.auth
            from google.auth.transport.requests import Request
            if _credentials is None:
                _credentials, _ = google.auth.default(scopes=[SCOPE])
            if not _credentials.valid:
                _credentials.refresh(Request())
            return _credentials.token
        except Exception as e:
            _unavailable = True   # don't retry on every push; a restart tries again
            logger.warning(f"FCM off (no Google credentials): {e}")
            return None


def build_message(token: str, title: str, body: str, data: Dict) -> Dict:
    """An FCM v1 notification message, shown by Android itself, with the app's tap data."""
    return {'message': {
        'token': token,
        'notification': {'title': (title or '')[:200], 'body': (body or '')[:1000]},
        # Every value must be a string. expo-notifications reads title/message/body from here.
        'data': {'title': (title or '')[:200], 'message': (body or '')[:1000], 'body': json.dumps(data, default=str)},
        'android': {
            'priority': 'HIGH',
            'notification': {'channel_id': CHANNEL_ID, 'sound': 'default', 'default_vibrate_timings': True},
        },
    }}


def send(token: str, title: str, body: str, data: Dict) -> Tuple[str, str]:
    """
    Send one push. Returns (outcome, detail):
      'ok'     delivered to FCM
      'dead'   the token is no longer valid (forget it)
      'failed' anything else (no credentials, config, network, rate limit): fall back to Expo
    """
    access = _access_token()
    if not access:
        return 'failed', 'FCM not configured'
    try:
        r = requests.post(
            f'https://fcm.googleapis.com/v1/projects/{PROJECT_ID}/messages:send',
            json=build_message(token, title, body, data),
            headers={'Authorization': f'Bearer {access}', 'Content-Type': 'application/json'},
            timeout=10,
        )
    except Exception as e:
        return 'failed', str(e)
    if r.status_code == 200:
        return 'ok', ''
    try:
        err = (r.json() or {}).get('error') or {}
    except Exception:
        err = {}
    codes = {d.get('errorCode') for d in err.get('details') or [] if isinstance(d, dict)}
    status = err.get('status') or ''
    if codes & DEAD_TOKEN_ERRORS or status == 'NOT_FOUND':
        return 'dead', status or ','.join(sorted(c for c in codes if c))
    if r.status_code in (401, 403):
        logger.error(f"FCM refused our credentials (HTTP {r.status_code}): {err.get('message')}. "
                     f"Run ./deploy.sh fcm to give the server permission.")
    return 'failed', f"HTTP {r.status_code} {status}: {err.get('message', '')}"[:300]
