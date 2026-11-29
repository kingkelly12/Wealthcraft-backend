"""Which profile picture links a player may save.

Every other player's phone loads these automatically, so an arbitrary link would let whoever set
it log the address of everyone who sees their face (or show anything at all). Only two kinds are
accepted: a photo in the player's own folder of our `avatars` bucket, and a Google account picture
(what Google sign-in brings).
"""
from urllib.parse import unquote, urlsplit

AVATARS_PATH = '/storage/v1/object/public/avatars/'


def _is_google(host: str) -> bool:
    return host == 'googleusercontent.com' or host.endswith('.googleusercontent.com')


def allowed_profile_photo(url: str, user_id: str, supabase_url: str | None) -> bool:
    try:
        parts = urlsplit(url)
        ours = urlsplit(supabase_url or '')
    except ValueError:
        return False
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password or parts.port:
        return False
    host = parts.hostname.lower()
    if _is_google(host):
        return True
    if not ours.hostname or host != ours.hostname.lower():
        return False
    path = unquote(parts.path)
    if not path.startswith(AVATARS_PATH) or '..' in path:
        return False
    # Their own folder only: another player's photo is theirs to change or delete.
    return path[len(AVATARS_PATH):].startswith(f'{user_id}/')
