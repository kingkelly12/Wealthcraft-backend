"""Wrong passwords at one account through /api/auth/login are limited (older app versions sign in here)."""
import pytest

from app.routes import auth_routes
from app.utils import throttle


@pytest.fixture(autouse=True)
def fresh():
    throttle._fails.clear()
    yield
    throttle._fails.clear()


def _login(client, email='a@b.co', password='nope'):
    return client.post('/api/auth/login/', json={'email': email, 'password': password})


def test_five_wrong_passwords_then_wait(client, monkeypatch):
    def wrong(email, password):
        raise ValueError('Invalid login credentials')
    monkeypatch.setattr(auth_routes.UserService, 'authenticate', staticmethod(wrong))
    for _ in range(5):
        assert _login(client).status_code == 401
    res = _login(client, email='  A@B.CO ')                        # same account, any spelling
    assert res.status_code == 429 and 'Too many' in res.get_json()['error']
    assert _login(client, email='other@b.co').status_code == 401   # other accounts unaffected


def test_a_right_password_clears_the_count(client, monkeypatch):
    calls = {'n': 0}

    class Ok:
        class session:
            access_token, refresh_token = 'a', 'r'

        class user:
            id, email, user_metadata = 'u', 'a@b.co', {}

    def auth(email, password):
        calls['n'] += 1
        if password != 'right':
            raise ValueError('Invalid login credentials')
        return Ok
    monkeypatch.setattr(auth_routes.UserService, 'authenticate', staticmethod(auth))
    for _ in range(4):
        _login(client)
    assert _login(client, password='right').status_code == 200
    for _ in range(4):
        assert _login(client).status_code == 401                   # counting from zero again


def test_the_window_expires():
    for t in range(5):
        throttle.failed('k', now=t)
    assert throttle.blocked('k', 5, 60, now=10)
    assert not throttle.blocked('k', 5, 60, now=100)


def test_made_up_emails_dont_grow_memory_forever(monkeypatch):
    monkeypatch.setattr(throttle, 'MAX_KEYS', 100)
    for i in range(1000):
        throttle.failed(f'login:{i}@x.co', now=i)
    assert len(throttle._fails) <= 100
