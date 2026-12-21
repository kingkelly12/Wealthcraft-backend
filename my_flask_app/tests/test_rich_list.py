"""The Rich List (app/game/rich_list.py)."""
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.game import rich_list as R


@pytest.fixture
def pushes(monkeypatch):
    sent = []
    from app.services.push_notification_service import ExpoPushService
    monkeypatch.setattr(ExpoPushService, 'send_notifications_to_users',
                        classmethod(lambda cls, sb, msgs, notification_type='system': sent.extend(msgs) or {'success': len(msgs)}))
    return sent


def _player(fake, name, worth, start_age=18, week=10, played=5, anonymous=False):
    uid = str(uuid.uuid4())
    fake.rows('profiles').append({'user_id': uid, 'username': name, 'net_worth': worth, 'profile_picture_url': None})
    fake.rows('player_lives').append({'user_id': uid, 'start_age': start_age, 'background': 'moved_out_17', 'is_current': True, 'avatar': {}})
    fake.rows('player_game_clock').append({'user_id': uid, 'week': week})
    now = datetime.now(timezone.utc)
    for i in range(played):
        fake.rows('player_weeks').append({'user_id': uid, 'week': i + 1, 'status': 'completed',
                                          'completed_at': (now - timedelta(hours=i + 1)).isoformat()})
    if anonymous:
        fake.rows('rich_list_prefs').append({'user_id': uid, 'anonymous': True, 'seen_issue': None})
    return uid


def test_an_issue_ranks_the_lists_and_only_counts_active_players(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 2e9, start_age=18, week=52 * 20)     # 38 years old
    b = _player(fake_supabase, 'kip', 50e6, start_age=18, week=10)           # 18
    c = _player(fake_supabase, 'zawadi', 3e6, start_age=18, week=100)        # under 30, under $10M
    _player(fake_supabase, 'idle', 80e6, played=2)                           # didn't play enough
    out = R.publish()
    assert out['published'] == 1
    view = R.view(b)
    assert view['issue']['title'] == 'The Rich List · No. 1' and view['issue']['size'] == 2
    assert [e['username'] for e in view['cover']] == ['amani', 'kip']
    side = {s['key']: s for s in view['side']}
    assert side['billionaires']['top']['username'] == 'amani' and side['billionaires']['count'] == 1
    assert [e['username'] for e in R.list_view(b, 'under30')['entries']] == ['kip', 'zawadi']
    assert view['me']['kind'] == 'listed' and view['me']['rank'] == 2 and view['reveal'] is True
    assert set(view['listed_ids']) == {a, b, c}
    first = R.list_view(b, 'rich')['entries'][0]
    assert 'new' in first['tags'] and first['change'] is None
    assert any(m['user_id'] == b and '#2' in m['body'] for m in pushes)


def test_the_next_issue_waits_13_days_and_tracks_rank_changes(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 20e6)
    b = _player(fake_supabase, 'kip', 15e6)
    R.publish()
    assert R.publish()['skipped'] == 'not due'
    next(p for p in fake_supabase.rows('profiles') if p['user_id'] == b)['net_worth'] = 30e6
    later = datetime.now(timezone.utc) + timedelta(days=14)
    for r in fake_supabase.rows('player_weeks'):
        r['completed_at'] = (later - timedelta(hours=1)).isoformat()
    R.publish(now=later)
    entries = {e['username']: e for e in R.list_view(a, 'rich')['entries']}
    assert entries['kip']['rank'] == 1 and entries['kip']['change'] == 1 and entries['amani']['change'] == -1


def test_anonymous_players_keep_their_place_but_not_their_name(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 20e6, anonymous=True)
    R.publish()
    e = R.list_view(a, 'rich')['entries'][0]
    assert e['username'] == 'Anonymous' and e['user_id'] is None and e['rank'] == 1
    assert R.view(a)['me']['kind'] == 'anonymous'
    assert R.badges(a) == []


def test_your_place_points_to_the_nearest_list(fake_supabase, pushes):
    poor = _player(fake_supabase, 'sam', 42_000)
    close = _player(fake_supabase, 'leila', 1.8e6, week=52 * 15)    # 33: too old for 30 under 30
    R.publish()
    me = R.view(poor)['me']
    assert me['goal'] == "30 under 30 starts at $1M. You're at $42k." and me['live_rank'] == 2
    # the nearest goal: leila's $1.8M is far more than double, so it's still one player, but it's the only one ahead
    assert me['text'] == "You're #2 on the live ranking. $1.8M more passes 1 player."
    me = R.view(close)['me']
    assert me['kind'] == 'close' and me['text'] == "You're $8.2M away from The Rich List" and me['progress'] == pytest.approx(.18)


def test_founders_to_watch_ranks_running_startups_by_valuation(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 500)
    fake_supabase.rows('startups').append({'id': 's1', 'founder_id': a, 'name': 'Ledgerly', 'sector': 'software', 'status': 'running',
                                           'state': {'post': 8e6, 'stage': 'fit', 'cash': 0}, 'holders': []})
    R.publish()
    [e] = R.list_view(a, 'founders')['entries']
    assert e['value'] == 8e6 and e['source']['company'] == 'Ledgerly'


def test_the_reveal_plays_once_per_issue(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 20e6)
    R.publish()
    assert R.view(a)['reveal'] is True
    R.seen(a)
    assert R.view(a)['reveal'] is False


def test_more_rows_than_a_page_are_all_counted(fake_supabase, pushes, monkeypatch):
    monkeypatch.setattr(R, 'PAGE', 3)
    a = _player(fake_supabase, 'amani', 20e6, played=7)
    R.publish()
    assert R.view(a)['me']['kind'] == 'listed'


def test_a_rich_player_who_wasnt_listed_is_told_how_to_get_on(fake_supabase, pushes):
    R.publish()
    a = _player(fake_supabase, 'late', 20e6, played=1)
    me = R.view(a)['me']
    assert me['kind'] == 'close' and '-' not in me['text'] and me['progress'] == 1.0


def test_a_failed_issue_is_removed_so_it_can_be_published_whole(fake_supabase, pushes, monkeypatch):
    _player(fake_supabase, 'amani', 20e6)
    real = R.supabase

    class Broken:
        def table(self, name):
            t = real.table(name)
            if name == 'rich_list_entries':
                t.insert = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('db down'))
            return t
    monkeypatch.setattr(R, 'supabase', Broken())
    with pytest.raises(RuntimeError):
        R.publish()
    assert fake_supabase.rows('rich_list_issues') == []


def test_a_far_player_gets_a_goal_within_reach_and_one_that_fits_their_age(fake_supabase, pushes):
    old = _player(fake_supabase, 'otieno', 40_000, week=52 * 15)          # 33
    for i, w in enumerate((45_000, 50_000, 60_000, 70_000, 90_000, 400_000)):
        _player(fake_supabase, f'p{i}', w)
    me = R.view(old)['me']
    assert me['goal'] == "The Rich List starts at $10M. You're at $40k."          # not 30 under 30 at 33
    assert me['live_rank'] == 7 and me['target'] == 70_000                       # up to double: passes 4, not the $90k or $400k ones
    assert me['text'] == "You're #7 on the live ranking. $30k more passes 4 players."


def test_founders_to_watch_is_the_hook_for_players_without_a_startup(fake_supabase, pushes):
    me_ = _player(fake_supabase, 'sam', 42_000)
    a = _player(fake_supabase, 'amani', 500)
    fake_supabase.rows('startups').append({'id': 's1', 'founder_id': a, 'name': 'Ledgerly', 'sector': 'software', 'status': 'running',
                                           'state': {'post': 8e6, 'stage': 'fit', 'cash': 0, 'age_weeks': 104}, 'holders': []})
    R.publish()
    hook = R.view(me_)['me']['founders']
    assert hook['open'] == 19 and hook['cta'] == 'Start a company' and '19 open places' in hook['text']
    assert R.view(a)['me']['founders'] is None                                   # already on it
    [e] = R.list_view(me_, 'founders')['entries']
    assert e['source']['company_years'] == 2.0
    assert R.list_view(me_, 'founders')['you_run_startup'] is False and R.list_view(a, 'founders')['you_run_startup'] is True


def test_entries_say_how_long_it_took(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 20e6, start_age=18, week=52 * 6 + 10)
    R.publish()
    [e] = R.list_view(a, 'rich')['entries']
    assert e['source']['years'] == 6


def test_sharing_your_place_once_an_issue(fake_supabase, pushes, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    told = []
    monkeypatch.setattr(ExpoPushService, 'notify_followers_of_financial_move', classmethod(lambda cls, sb, uid, kind, item, *a, **k: told.append((kind, item))))
    a = _player(fake_supabase, 'amani', 20e6)
    loner = _player(fake_supabase, 'sam', 42_000)
    fake_supabase.rows('squad_members').append({'squad_id': 'sq1', 'user_id': a})
    R.publish()
    me = R.view(a)['me']
    assert me['can_share'] is True
    R.share(a)
    R.share(a)                                                                     # once an issue
    assert told == [('rich_list', 'The Rich List No. 1 at #1')]
    [post] = fake_supabase.rows('squad_feed')
    assert post['body'] == 'made The Rich List No. 1 at #1' and post['emoji'] == '📰'
    assert R.view(a)['me']['can_share'] is False
    with pytest.raises(ValueError):
        R.share(loner)


def test_you_in_a_list(fake_supabase, pushes):
    a = _player(fake_supabase, 'amani', 20e6, anonymous=True)
    b = _player(fake_supabase, 'kip', 30e6)
    R.publish()
    assert R.list_view(a, 'rich')['you'] == {'rank': 2, 'value': 20e6, 'anonymous': True}
    assert R.list_view(b, 'founders')['you'] is None


def test_a_player_in_debt_gets_the_long_goal_not_a_goal_below_zero(fake_supabase, pushes):
    poor = _player(fake_supabase, 'sam', -50_000)
    _player(fake_supabase, 'kip', -40_000)
    me = R.view(poor)['me']
    assert me['kind'] == 'far' and me['text'] == "30 under 30 starts at $1M. You're at $0." and me['target'] == 1e6


def test_a_failed_startup_lookup_shows_no_founders_card_or_links(fake_supabase, pushes, monkeypatch):
    from app.game import startup
    a = _player(fake_supabase, 'amani', 20e6)
    R.publish()
    monkeypatch.setattr(startup, 'current', lambda uid: (_ for _ in ()).throw(RuntimeError('db down')))
    assert R.view(a)['me']['founders'] is None
    assert R.list_view(a, 'rich')['you_run_startup'] is None
