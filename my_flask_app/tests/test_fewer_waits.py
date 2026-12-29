"""How long the big screens wait on the database: reads that don't need each other's answer go out together."""
import time

import pytest

from app.game import staybnb
from app.utils import ids, perf
from tests.fakes import _Query
from tests.test_staybnb import _listed, _stay, player  # noqa: F401

TRIP = .05


@pytest.fixture
def warm(monkeypatch):
    """Lists and ids are remembered, as on the live server."""
    monkeypatch.setenv('CATALOG_CACHE_SECONDS', '300')
    perf.clear_cache()
    ids._known.clear()
    yield
    perf.clear_cache()
    ids._known.clear()


@pytest.mark.parametrize('url, waits', [
    ('/api/banking/overview/', 1), ('/api/liabilities/luxury/overview/', 1), ('/api/testers/program/', 1), ('/api/roommates/', 2),
    ('/api/startup/', 2), ('/api/missions/status/', 2), ('/api/staybnb/', 3), ('/api/rich-list/', 3), ('/api/showroom/', 3), ('/api/life/', 2)])
def test_waits_in_a_row(client, auth_headers, player, fake_supabase, warm, monkeypatch, url, waits):  # noqa: F811
    player['id'] = 'profile-1'
    assert client.get(url, headers=auth_headers).status_code == 200     # what a first visit creates or remembers
    real = _Query.execute
    monkeypatch.setattr(_Query, 'execute', lambda q: time.sleep(TRIP) or real(q))
    quickest = 99.0
    for _ in range(3):      # a busy computer can slow one of them down
        t = time.perf_counter()
        assert client.get(url, headers=auth_headers).status_code == 200
        quickest = min(quickest, (time.perf_counter() - t) / TRIP)
    assert quickest < waits + .9


def test_ids_are_read_once_and_only_remembered_when_found(fake_supabase, warm, monkeypatch):
    def reads():
        return sum(1 for c in fake_supabase.calls if c[1] == 'profiles')
    assert ids.resolve_user_ids('u') == ['u']           # no profile yet: asked again next time
    fake_supabase.rows('profiles').append({'id': 'p', 'user_id': 'u'})
    assert ids.resolve_user_ids('u') == ['u', 'p']
    n = reads()
    ids.resolve_user_ids('u').append('changed')         # a caller's own copy
    assert ids.resolve_user_ids('u') == ['u', 'p'] and reads() == n
    assert ids.resolve_user_ids('p') == ['u', 'p']      # either id finds both

    with monkeypatch.context() as m:
        m.setattr(_Query, 'execute', lambda q: 1 / 0)
        assert ids.resolve_user_ids('v') == ['v']
    fake_supabase.rows('profiles').append({'id': 'q', 'user_id': 'v'})
    assert ids.resolve_user_ids('v') == ['v', 'q']      # the failed read wasn't remembered


def test_a_listing_closes_only_after_a_second_look_at_where_you_live(player, fake_supabase, user_id, monkeypatch):  # noqa: F811
    listing = _listed(fake_supabase, user_id)
    real, looks = staybnb.place_of, []

    def late(uid):          # read just before the move was saved
        looks.append(1)
        return (None, ('NO_HOME', 'x')) if len(looks) == 1 else real(uid)
    monkeypatch.setattr(staybnb, 'place_of', late)
    found, place = staybnb.current(user_id)
    assert found['id'] == listing['id'] and place and len(looks) == 2 and staybnb._listing(user_id)


def test_the_staybnb_screen_reads_its_stays_once(player, fake_supabase, user_id):  # noqa: F811
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, day=1)
    _stay(fake_supabase, listing, 13, day=2)
    old = _stay(fake_supabase, listing, 2, status='completed')
    old.update(review_stars=5, review_text='Lovely')
    fake_supabase.calls.clear()
    out = staybnb.state(user_id)['listing']
    assert sum(1 for c in fake_supabase.calls if c[1] == 'staybnb_stays') == 2      # the rating, and the stays
    assert [r['text'] for r in out['recent_reviews']] == ['Lovely']
    assert [d['state'] for d in out['calendar'][0]['days']][:4] == ['free', 'booked', 'booked', 'free']
    assert out['calendar'][3]['days'][2]['state'] == 'booked'
