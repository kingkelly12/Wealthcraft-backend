"""Staybnb: a spare room for short stays (app/game/staybnb.py, docs/STAYBNB_SPEC.md)."""
import random
import uuid
from decimal import Decimal

import pytest

from app.game import cast, roommates, staybnb, staybnb_lines as L, week_service
from app.game.staybnb import StaybnbError


class Summary:
    """Stands in for jobs.monthly_loan_deductions._MonthSummary."""
    def __init__(self):
        self.lines, self.notes = [], []

    def debit(self, amount, label, detail=None, note=None):
        self.lines.append(('debit', float(amount), label))

    def missed(self, amount, label, detail, note=None):
        self.lines.append(('missed', float(amount), label))

    def credit(self, amount, label, detail=None, note=None):
        self.lines.append(('credit', float(amount), label))

    def note(self, label, note):
        self.notes.append((label, note))


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 50, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 700})
    fake_supabase.rows('player_game_clock').append({'user_id': user_id, 'week': 10, 'banked_weeks': 50,
                                                    'bank_updated_on': week_service._today().isoformat()})
    balance['amount'] = Decimal('5000')
    return fake_supabase.rows('profiles')[0]


def _clock(fake, uid, week):
    next(c for c in fake.rows('player_game_clock') if c['user_id'] == uid)['week'] = week


def _rent(fake, uid, rent=1200, bedrooms=2, ptype='apartment'):
    rid = f'r-{uuid.uuid4().hex[:6]}'
    fake.rows('player_rentals').append({'id': rid, 'player_id': uid, 'monthly_rent': rent, 'is_active': True,
                                        'rental_properties': {'name': 'Kilimani 2BR', 'bedrooms': bedrooms,
                                                              'property_type': ptype, 'monthly_rent': rent}})
    return rid


def _listed(fake, uid, **kw):
    """A renter's listing, hosted without permission unless told otherwise."""
    _rent(fake, uid, **{k: kw.pop(k) for k in ('rent', 'bedrooms', 'ptype') if k in kw})
    staybnb.setup(uid, without_permission=True, **kw)
    return staybnb._listing(uid)


def _stay(fake, listing, week, day=0, nights=2, price=None, status='upcoming', **fx):
    row = {'id': str(uuid.uuid4()), 'listing_id': listing['id'], 'user_id': listing['user_id'],
           'guest': {'name': 'Wanjiru', 'emoji': '🎒'}, 'start_week': week, 'start_day': day, 'nights': nights,
           'price': float(price or listing['price']), 'booked_week': week - 1, 'status': status, 'text_effects': fx,
           'cancel_fee': 0, 'review_stars': None, 'review_text': None, 'created_at': f'2026-12-{10 + day:02d}'}
    fake.rows('staybnb_stays').append(row)
    return row


# --- the lines -----------------------------------------------------------------------------

def test_there_are_60_guest_texts_with_two_short_replies_each():
    assert len(L.TEXTS) == 60 and len({t[0] for t in L.TEXTS}) == 60
    assert len({t[1] for t in L.TEXTS}) == 60
    for key, body, replies, when in L.TEXTS:
        assert body and len(replies) == 2, key
        # A reply either answers straight away or rolls a chance whose outcome speaks for itself.
        assert all(len(r['label']) <= 30 and (r['response'] or 'chance' in r['fx']) for r in replies), key
        for r in replies:
            if 'chance' in r['fx']:
                assert r['fx']['chance']['yes']['say'] and r['fx']['chance']['no']['say'], key
        assert set(when) <= {'nights_2', 'no_parties', 'neighbour'}, key

        # The co-host always sends reply A, so A is never the gamble that can lose the booking.
        assert not ({'cancel', 'lose_stay'} & set(replies[0]['fx'])), key
        assert not ({'cancel', 'lose_stay'} & set((replies[0]['fx'].get('chance') or {}).get('no', {}))), key


def test_there_are_about_100_reviews_and_none_twice():
    every = [line for floor, lines in L.REVIEWS for line in lines]
    assert len(every) >= 100 and len(set(every)) == len(every)
    floors = [floor for floor, lines in L.REVIEWS]
    assert floors == sorted(floors, reverse=True) and floors[-1] == 0.0
    # Most stays score 4.0 or more (the tiers start at 4.4), so those bands need the most lines.
    assert all(len(lines) >= 20 for floor, lines in L.REVIEWS if floor >= 4.0)
    assert all(len(lines) >= 12 for floor, lines in L.REVIEWS)


def test_a_listing_repeats_a_review_only_after_using_the_whole_band():
    rng = random.Random(1)
    band = next(lines for floor, lines in L.REVIEWS if floor == 4.5)
    recent = []
    for _ in range(len(band)):
        recent.append(staybnb._review_text(4.7, rng, recent))
    assert sorted(recent) == sorted(band)                 # every line once before any comes back
    again = staybnb._review_text(4.7, rng, recent)
    assert again == recent[0]                             # then the one used longest ago
    assert staybnb._review_text(-1, rng) in L.REVIEWS[-1][1]


def test_settling_avoids_the_listing_s_past_reviews(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    band = next(lines for floor, lines in L.REVIEWS if floor == 4.5)
    monkeypatch.setattr(L, 'REVIEWS', [(0.0, band)])          # whatever the stars, this band
    for i, line in enumerate(band[:-1]):                  # all but one line already on the listing
        _stay(fake_supabase, listing, 5, day=i % 7, status='completed').update(review_stars=4.6, review_text=line)
    s = _stay(fake_supabase, listing, 10, day=0, nights=2)
    staybnb.settle_week(user_id, 10)
    assert s['status'] == 'completed' and s['review_text'] == band[-1]


def test_guest_texts_dont_repeat_within_the_window(player, fake_supabase, user_id, monkeypatch):
    monkeypatch.setattr(staybnb, 'TEXT_CHANCE', 1.0)
    monkeypatch.setattr(staybnb, 'MAX_TEXTS', 2)
    listing = _listed(fake_supabase, user_id)
    for w in range(11, 11 + staybnb.TEXT_MEMORY // 2):
        _stay(fake_supabase, listing, w, day=0, nights=2)
        _stay(fake_supabase, listing, w, day=3, nights=2)
        staybnb._send_texts(user_id, staybnb._listing(user_id), w - 1, random.Random(w))
    used = staybnb._listing(user_id)['texts_used']
    assert len(used) == staybnb.TEXT_MEMORY and len(set(used)) == len(used)


# --- who can host --------------------------------------------------------------------------

def test_you_need_a_place_and_must_hold_the_lease(player, fake_supabase, user_id):
    s = staybnb.state(user_id)
    assert not s['eligible'] and s['reason_code'] == 'NO_HOME'
    holder = str(uuid.uuid4())
    fake_supabase.rows('roommates').append({'id': 'a1', 'leaseholder_id': holder, 'roommate_id': user_id, 'status': 'active'})
    assert staybnb.state(user_id)['reason_code'] == 'ROOMMATE'
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id, without_permission=True)
    assert e.value.code == 'NOT_ELIGIBLE'


def test_a_renter_is_warned_before_hosting_without_permission(player, fake_supabase, user_id, balance):
    _rent(fake_supabase, user_id)
    s = staybnb.state(user_id)
    assert s['eligible'] and s['place']['room_kind'] == 'bedroom' and s['roommate_value'] == 600
    assert s['permission'] == {'state': 'none', 'weeks_until_ask': 0, 'can_ask': True, 'fee_monthly': 120.0,
                               'strikes': 0, 'eviction_week': None}
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id)
    assert e.value.code == 'NEEDS_CONFIRM'
    assert balance['amount'] == Decimal('5000')                   # nothing charged
    out = staybnb.setup(user_id, without_permission=True)
    assert balance['amount'] == Decimal('3800')                   # cosy furnishing
    assert out['listing']['status'] == 'listed' and out['listing']['price'] == 66   # 600 x 0.11
    assert out['listing']['is_new'] and len(out['listing']['calendar']) == 4


def test_furnishing_needs_the_money(player, fake_supabase, user_id, balance):
    _rent(fake_supabase, user_id)
    balance['amount'] = Decimal('1000')
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id, tier='cosy', without_permission=True)
    assert e.value.code == 'INSUFFICIENT_FUNDS' and e.value.data == {'short': 200.0}
    assert not fake_supabase.rows('staybnb_listings')


def test_a_one_bed_hosts_on_the_sofa_basic_only_and_rated_lower(player, fake_supabase, user_id):
    _rent(fake_supabase, user_id, rent=1000, bedrooms=1)
    assert staybnb.state(user_id)['place']['room_kind'] == 'sofa'
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id, tier='cosy', without_permission=True)
    assert e.value.code == 'INVALID_TIER'
    staybnb.setup(user_id, tier='basic', without_permission=True)
    listing = staybnb._listing(user_id)
    assert listing['room_kind'] == 'sofa' and listing['price'] == 47   # 500 x 0.11 x 0.85
    for d in range(3):
        _stay(fake_supabase, listing, 10, day=d * 2, nights=1, stars=1.0)   # glowing reviews still cap
    staybnb.settle_week(user_id, 10)
    assert all(s['review_stars'] <= staybnb.SOFA_RATING_CAP for s in fake_supabase.rows('staybnb_stays'))


def test_a_listed_room_isnt_free_for_a_roommate_and_the_other_way_round(player, fake_supabase, user_id):
    _listed(fake_supabase, user_id)
    assert staybnb.rooms_taken(user_id) == 1
    friend = str(uuid.uuid4())
    fake_supabase.rows('profiles').append({'user_id': friend, 'username': 'alex', 'sanity': 50, 'monthly_income': 0,
                                           'base_monthly_income': 0})
    fake_supabase.rows('user_follows').append({'id': 'f1', 'follower_id': user_id, 'following_id': friend})
    with pytest.raises(roommates.RoommateError) as e:
        roommates.invite(user_id, friend)
    assert e.value.code == 'NO_SPARE_ROOM' and 'Staybnb' in e.value.message
    assert roommates.state(user_id)['rooms_free'] == 0

    other = str(uuid.uuid4())
    fake_supabase.rows('profiles').append({'user_id': other, 'username': 'sam', 'sanity': 50, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 700})
    fake_supabase.rows('player_game_clock').append({'user_id': other, 'week': 3, 'banked_weeks': 5,
                                                    'bank_updated_on': week_service._today().isoformat()})
    _rent(fake_supabase, other)
    fake_supabase.rows('roommates').append({'id': 'r1', 'leaseholder_id': other, 'roommate_id': friend, 'status': 'active'})
    s = staybnb.state(other)
    assert not s['eligible'] and s['reason_code'] == 'NO_FREE_ROOM'


# --- price ---------------------------------------------------------------------------------

def test_price_stays_inside_the_range(player, fake_supabase, user_id):
    _listed(fake_supabase, user_id)
    for bad in (20, 140, 'lots'):
        with pytest.raises(StaybnbError) as e:
            staybnb.change(user_id, price=bad)
        assert e.value.code == 'INVALID_PRICE'
    out = staybnb.change(user_id, price=80, cleaning='diy', parties=True, min_nights=2, status='paused')
    l = out['listing']
    assert (l['price'], l['cleaning'], l['parties'], l['min_nights'], l['status']) == (80, 'diy', True, 2, 'paused')
    assert l['price_range'] == [27, 132] and l['hint'] == [58, 74]   # 66 x 0.4 = 26.4: $26 would be refused
    for edge in l['price_range']:
        assert staybnb.change(user_id, price=edge)['listing']['price'] == edge


def test_the_price_curve_rewards_the_market_price():
    assert staybnb.price_factor(100, 100) == pytest.approx(1.0)
    assert staybnb.price_factor(50, 100) > 1.5 and staybnb.price_factor(200, 100) < 0.1


# --- the week ------------------------------------------------------------------------------

def test_guests_book_at_the_price_on_the_day_they_booked(player, fake_supabase, user_id, monkeypatch):
    for k in ('FOUND_BASE', 'FOUND_PER_STAY', 'FOUND_NOISE'):
        monkeypatch.setattr(staybnb, k, 0.0)                   # the landlord never finds out here
    listing = _listed(fake_supabase, user_id)
    made = 0
    for week in range(10, 16):
        out = staybnb.after_week(user_id, week)
        made += out['bookings']
    assert made > 0
    first = list(fake_supabase.rows('staybnb_stays'))
    assert all(s['price'] == 66 and s['booked_week'] >= 10 for s in first)
    assert all(11 <= s['start_week'] <= 18 for s in first)
    staybnb.change(user_id, price=90)
    assert all(s['price'] == 66 for s in fake_supabase.rows('staybnb_stays') if s in first)
    # No two stays share a night.
    nights = [n for s in fake_supabase.rows('staybnb_stays') if s['status'] in staybnb.LIVE for n in staybnb._nights(s)]
    assert len(nights) == len(set(nights))
    news = [m for m in fake_supabase.rows('cast_messages') if m['character'] == 'staybnb' and 'new booking' in m['body']]
    assert news and all(m.get('push_due_at') for m in news)
    assert listing['id']


def test_settling_a_week_pays_its_nights_once(player, fake_supabase, user_id, balance):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, day=4, nights=2)       # Fri-Sat, checks out this week
    _stay(fake_supabase, listing, 10, day=6, nights=3)       # Sunday, still here next week
    before = balance['amount']
    line = staybnb.settle_week(user_id, 10)
    # 3 nights x $66 = 198; fee 3% = 5.94; one turnover cleaned $15; supplies 3 x $6.
    assert line['nights'] == 3 and line['revenue'] == 198
    assert line['amount'] == pytest.approx(198 - 5.94 - 15 - 18)
    assert balance['amount'] == before + Decimal(str(line['amount']))
    assert staybnb.settle_week(user_id, 10) == line            # again: same line, no second payment
    assert balance['amount'] == before + Decimal(str(line['amount']))
    done, staying = sorted(fake_supabase.rows('staybnb_stays'), key=lambda s: s['start_day'])
    assert done['status'] == 'completed' and done['review_stars'] and done['review_text']
    assert staying['status'] == 'staying' and staying['review_stars'] is None
    nxt = staybnb.settle_week(user_id, 11)
    assert nxt['nights'] == 2 and staying['status'] == 'completed'


def test_doing_your_own_cleaning_costs_sanity_not_money(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id, cleaning='diy')
    _stay(fake_supabase, listing, 10, day=0, nights=1)
    _stay(fake_supabase, listing, 10, day=2, nights=1)
    line = staybnb.settle_week(user_id, 10)
    week = fake_supabase.rows('staybnb_weeks')[0]
    reviews = week['reviews']
    mood = sum(1 for r in reviews if r >= 5.0) - 2 * sum(1 for r in reviews if r <= 3.5)   # great or awful reviews
    assert line['sanity'] == 2 * staybnb.DIY_SANITY + mood and week['cleaning'] == 0
    assert player['sanity'] == 50 + line['sanity']


def test_an_empty_week_says_why(player, fake_supabase, user_id):
    _listed(fake_supabase, user_id)
    assert staybnb.settle_week(user_id, 14)['detail'] == 'no guests this week (rainy season)'   # April
    staybnb.change(user_id, status='paused')
    assert staybnb.settle_week(user_id, 30)['detail'] == 'listing paused'


def test_the_rating_needs_three_reviews_and_uses_the_last_twenty(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    assert staybnb.rating(listing['id']) == (None, 0)
    for i in range(25):
        s = _stay(fake_supabase, listing, i, nights=1, status='completed')
        s['review_stars'] = 3.0 if i < 5 else 5.0
    assert staybnb.rating(listing['id']) == (5.0, 25)


def test_a_guest_cancelling_late_leaves_half_a_night(player, fake_supabase, user_id, balance, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, day=2)
    monkeypatch.setattr(staybnb, 'LATE_CANCEL', 1.0)
    monkeypatch.setattr(staybnb, 'book', lambda *a, **k: [])  # no new bookings in the way
    staybnb.after_week(user_id, 10)
    assert s['status'] == 'cancelled_guest' and s['cancel_fee'] == 33
    assert staybnb.settle_week(user_id, 11)['revenue'] == 33


# --- texts ---------------------------------------------------------------------------------

@pytest.fixture
def chatty(monkeypatch):
    monkeypatch.setattr(staybnb, 'TEXT_CHANCE', 1.0)
    monkeypatch.setattr(staybnb, 'book', lambda *a, **k: [])   # only the test's own stays
    # No guest cancels first (3% each, seeded by the random test player): the stays must be there to text about.
    monkeypatch.setattr(staybnb, 'LATE_CANCEL', 0.0)
    monkeypatch.setattr(staybnb, 'EARLY_CANCEL', 0.0)


def test_guests_text_and_your_reply_changes_their_stay(client, auth_headers, player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=3)
    staybnb.after_week(user_id, 10)
    msg = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'staybnb' and m.get('replies'))
    assert ('Wanjiru' in msg['body'] and 'arrives Mon, 3 nights' in msg['body']) or msg['body'].startswith('🏘️ Your neighbour')
    assert msg.get('push_due_at')
    assert all(r['fx']['stay'] == s['id'] for r in msg['replies'])
    threads = client.get('/api/texts/', headers=auth_headers).get_json()['data']['threads']
    inbox = next(t for t in threads if t['character'] == 'staybnb')
    assert inbox['relationship']['none'] and inbox['name'] == 'Staybnb guests'
    res = client.post(f"/api/texts/messages/{msg['id']}/reply/", json={'reply_id': 'a'}, headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['relationship']['none']
    key = next(t[0] for t in L.TEXTS if t[1] in msg['body'])
    assert key in staybnb._listing(user_id)['texts_used']
    fx = next(t for t in L.TEXTS if t[0] == key)[2][0]['fx']
    if any(k in fx for k in ('stars', 'extra', 'cost', 'refund', 'noise', 'late_out')):
        assert s['text_effects']


def test_a_guest_text_you_opened_and_ignored_costs_stars(player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    staybnb.after_week(user_id, 10)
    msg = next(m for m in fake_supabase.rows('cast_messages') if m.get('replies'))
    msg['read_at'] = '2026-12-19T10:00:00+00:00'               # opened the thread, didn't answer
    staybnb.settle_week(user_id, 11)
    assert msg['replied_with'] == '_none'
    assert s['text_effects'] == {'stars': staybnb.NO_REPLY_STARS}
    assert any('No reply in time' in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_a_guest_text_you_never_saw_just_lapses(player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    staybnb.after_week(user_id, 10)                            # played straight on: never opened Messages
    staybnb.settle_week(user_id, 11)
    msg = next(m for m in fake_supabase.rows('cast_messages') if m.get('replies'))
    assert msg['replied_with'] == '_none' and not s['text_effects']
    assert not any('No reply in time' in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_a_chance_reply_lands_one_way_and_says_so(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    option = {'label': 'Sure', 'fx': {'stay': s['id'], 'guest': 'Kip',
                                      'chance': {'p': 1.0, 'yes': {'extra': 20, 'say': 'legend'}, 'no': {'cost': 50, 'say': 'oops'}}}}
    staybnb.apply_reply(user_id, {'week': 10}, option)
    assert s['text_effects'] == {'extra': 20.0}
    assert any(m['body'] == 'Kip: legend' for m in fake_supabase.rows('cast_messages'))


def test_a_guest_who_stays_longer_books_the_free_nights_after(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, day=0, nights=2)
    _stay(fake_supabase, listing, 11, day=3, nights=2)       # Thursday is taken
    staybnb.apply_reply(user_id, {'week': 10}, {'label': 'x', 'fx': {'stay': s['id'], 'extend': {'nights': 3, 'pct': 0.8}}})
    ext = fake_supabase.rows('staybnb_stays')[-1]
    assert (ext['start_week'], ext['start_day'], ext['nights'], ext['price']) == (11, 2, 1, pytest.approx(52.8))


def test_a_co_host_answers_for_you(player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id, cleaning='cohost')
    _stay(fake_supabase, listing, 11, nights=2)
    staybnb.after_week(user_id, 10)
    msgs = [m for m in fake_supabase.rows('cast_messages') if m['character'] == 'staybnb']
    assert msgs and all(not m.get('replies') for m in msgs)
    assert any('co-host handled it' in m['body'] for m in msgs)
    _stay(fake_supabase, listing, 10, day=0, nights=1)
    row_line = staybnb.settle_week(user_id, 10)
    assert fake_supabase.rows('staybnb_weeks')[0]['cohost'] == pytest.approx(66 * 0.18)
    assert row_line['sanity'] >= 0


# --- the landlord --------------------------------------------------------------------------

def test_asking_permission_then_the_answer_and_the_fee(player, fake_supabase, user_id, monkeypatch):
    _rent(fake_supabase, user_id)
    out = staybnb.ask_permission(user_id)
    assert out['permission']['state'] == 'pending' and not out['permission']['can_ask']
    with pytest.raises(StaybnbError) as e:
        staybnb.ask_permission(user_id)
    assert e.value.code == 'ALREADY_ASKED'
    monkeypatch.setattr(staybnb, 'APPROVAL_ODDS', {'apartment': 1.0})
    assert staybnb.after_week(user_id, 10)['event'] == 'approved'
    assert any('$120' in m['body'] for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    staybnb.setup(user_id)                                    # no confirmation needed now
    summ = Summary()
    staybnb.month(user_id, summ, 12)
    assert ('debit', 120.0, 'Staybnb hosting fee') in summ.lines


def test_a_refusal_means_waiting_before_asking_again(player, fake_supabase, user_id, monkeypatch):
    _rent(fake_supabase, user_id)
    staybnb.ask_permission(user_id)
    monkeypatch.setattr(staybnb, 'APPROVAL_ODDS', {'apartment': 0.0})
    assert staybnb.after_week(user_id, 10)['event'] == 'refused'
    with pytest.raises(StaybnbError) as e:
        staybnb.ask_permission(user_id)
    assert e.value.code == 'ASKED_RECENTLY' and e.value.data == {'weeks_left': 13}
    _clock(fake_supabase, user_id, 23)
    assert staybnb.ask_permission(user_id)['permission']['state'] == 'pending'


def test_hosting_without_permission_warning_then_notice_then_moving_day(player, fake_supabase, user_id, balance, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    monkeypatch.setattr(staybnb, 'FOUND_BASE', 1.0)
    monkeypatch.setattr(staybnb, 'book', lambda *a, **k: [])
    _stay(fake_supabase, listing, 10)
    assert staybnb.after_week(user_id, 10)['event'] == 'warning'
    warn = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    assert len(warn['replies']) == 3

    _stay(fake_supabase, listing, 11)
    later = _stay(fake_supabase, listing, 13)
    assert staybnb.after_week(user_id, 11)['event'] == 'eviction'
    listing = staybnb._listing(user_id)
    assert listing['status'] == 'frozen' and listing['eviction_week'] == 15
    assert later['status'] == 'cancelled_host' and later['review_stars'] == staybnb.HOST_CANCEL_STARS
    with pytest.raises(StaybnbError) as e:
        staybnb.close_listing(user_id)
    assert e.value.code == 'FROZEN'

    before = balance['amount']
    assert staybnb.after_week(user_id, 15)['event'] == 'evicted'
    assert not any(r['is_active'] for r in fake_supabase.rows('player_rentals'))
    assert staybnb._listing(user_id) is None
    assert player['credit_score'] == 660
    assert balance['amount'] == before + Decimal('360')        # furniture sold at 30%
    fake_supabase.rows('rental_properties').extend({'monthly_rent': r} for r in (500, 700, 900, 1200, 1500, 2000, 2500, 3000, 3500, 4000))
    _clock(fake_supabase, user_id, 16)
    assert 'references' in staybnb.rent_blocked(user_id, 2500)
    assert staybnb.rent_blocked(user_id, 700) is None
    _clock(fake_supabase, user_id, 15 + staybnb.REFERENCES_WEEKS)
    assert staybnb.rent_blocked(user_id, 2500) is None


def test_answering_the_warning(player, fake_supabase, user_id, monkeypatch):
    _listed(fake_supabase, user_id)
    staybnb._landlord_choice(user_id, 'quiet')
    assert staybnb._listing(user_id)['quiet_doubling']
    staybnb._landlord_choice(user_id, 'ask')
    l = staybnb._listing(user_id)
    assert (l['status'], l['permission'], l['ask_halved']) == ('paused', 'pending', True)
    staybnb._landlord_choice(user_id, 'stop')
    assert staybnb._listing(user_id) is None


def test_owners_never_need_permission(player, fake_supabase, user_id, monkeypatch):
    from app.game import homes
    monkeypatch.setattr(homes, 'lived_in', lambda uid: {'id': 'h1', 'home': {'name': 'Runda', 'market_rent': 3000, 'bedrooms': 3,
                                                                            'home_type': 'house'}})
    s = staybnb.state(user_id)
    assert s['eligible'] and s['permission'] is None and s['place']['room_value'] == 1000
    staybnb.setup(user_id, tier='boutique')
    l = staybnb._listing(user_id)
    assert l['permission'] == 'owner' and l['price'] == 143
    monkeypatch.setattr(staybnb, 'FOUND_BASE', 1.0)
    _stay(fake_supabase, l, 10)
    assert staybnb.after_week(user_id, 10)['event'] is None
    with pytest.raises(StaybnbError) as e:
        staybnb.ask_permission(user_id)
    assert e.value.code == 'NOT_RENTER'


# --- moving, closing, new life ---------------------------------------------------------------

def test_moving_out_closes_the_listing_and_sells_the_furniture(player, fake_supabase, user_id, balance):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 12)
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    before = balance['amount']
    assert staybnb.state(user_id)['listing'] is None
    assert s['status'] == 'cancelled_host' and balance['amount'] == before + Decimal('360')
    assert staybnb.settle_week(user_id, 12) is None


def test_closing_and_a_new_life(player, fake_supabase, user_id, balance):
    _listed(fake_supabase, user_id)
    assert staybnb.close_listing(user_id)['listing'] is None
    _listed(fake_supabase, user_id)
    fake_supabase.rows('staybnb_listings')[0]['references_until_week'] = 40
    staybnb.clear_for_new_life(user_id)
    assert all(l['status'] == 'closed' and l['references_until_week'] is None for l in fake_supabase.rows('staybnb_listings'))


# --- payday --------------------------------------------------------------------------------

def test_the_month_statement_compares_with_a_roommate(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    for w, net in ((9, 150), (10, 200), (11, 0), (12, 250)):
        fake_supabase.rows('staybnb_weeks').append({'listing_id': listing['id'], 'user_id': user_id, 'week': w, 'nights': 4,
                                                    'revenue': net + 60, 'net': net})
    summ = Summary()
    staybnb.month(user_id, summ, 12)
    [(label, text)] = summ.notes                               # no tax line: tax differs by country
    assert '16 nights' in text and '57% booked' in text and '$600 profit' in text and '~$600' in text
    assert not summ.lines                                      # no hosting fee without permission


# --- the routes and the week -----------------------------------------------------------------

def test_routes(client, auth_headers, player, fake_supabase, user_id):
    _rent(fake_supabase, user_id)
    res = client.get('/api/staybnb/', headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['eligible']
    res = client.post('/api/staybnb/setup/', json={'tier': 'cosy'}, headers=auth_headers)
    assert res.status_code == 409 and res.get_json()['error'] == 'NEEDS_CONFIRM'
    res = client.post('/api/staybnb/setup/', json={'tier': 'cosy', 'without_permission': True}, headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['listing']['status'] == 'listed'
    res = client.put('/api/staybnb/listing/', json={'price': 75}, headers=auth_headers)
    assert res.get_json()['data']['listing']['price'] == 75
    res = client.put('/api/staybnb/listing/', json={'price': 500}, headers=auth_headers)
    assert res.status_code == 400 and res.get_json()['error'] == 'INVALID_PRICE'
    res = client.post('/api/staybnb/close/', headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['listing'] is None


def test_the_week_receipt_has_a_staybnb_line(client, auth_headers, player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, day=4, nights=2)
    data = client.get('/api/week/', headers=auth_headers).get_json()['data']
    for card in data['deck']['cards']:
        free = next(c['id'] for c in card['choices'] if c['cash'] >= 0)
        client.post(f"/api/week/cards/{card['id']}/choose/", json={'choice_id': free}, headers=auth_headers)
    res = client.post('/api/week/complete/', headers=auth_headers)
    assert res.status_code == 200, res.get_json()
    receipt = res.get_json()['data']['receipt']
    line = receipt['staybnb']
    assert line['nights'] == 2 and line['label'] == '🛏️ Staybnb' and 'bookings' in line


def test_a_rental_route_asks_for_references_after_an_eviction(client, auth_headers, player, fake_supabase, user_id, monkeypatch):
    monkeypatch.setattr(staybnb, 'rent_blocked', lambda uid, rent: 'Landlords want references.' if rent > 1000 else None)
    pid = str(uuid.uuid4())
    fake_supabase.rows('rental_properties').append({'id': pid, 'name': 'Upper Hill', 'monthly_rent': 2000, 'is_available': True,
                                                    'bedrooms': 2, 'property_type': 'apartment'})
    res = client.post('/api/rentals/rent/', json={'property_id': pid}, headers=auth_headers)
    assert res.status_code == 409 and res.get_json()['error'] == 'NEEDS_REFERENCES'


# --- the balance (section 16 of the spec) ----------------------------------------------------

def _season(place_rent=1200, price_mult=1.0, seed=1, weeks=52):
    place = {'room_value': place_rent / 2}
    market = round(place['room_value'] * staybnb.NIGHT_VALUE)
    ctx = {'uid': f'sim{seed}', 'quality': 1.0, 'rules': 1.0, 'price': market * price_mult, 'market': market,
           'listed_week': -10, 'boost_until': 0}
    rng, taken, nights = random.Random(seed), set(), 0
    for week in range(1, weeks + 1):
        staybnb.book(ctx, week, taken, rng)
    nights = sum(1 for n in taken if 14 <= n < (weeks + 1) * 7)
    return nights / ((weeks - 1) * 7), market


def test_a_sensible_host_fills_about_half_to_two_thirds_of_nights():
    occ = sum(_season(seed=s)[0] for s in range(12)) / 12
    assert 0.5 <= occ <= 0.7


def test_profit_peaks_near_the_market_price():
    def profit(mult):
        total = 0
        for s in range(10):
            occ, market = _season(price_mult=mult, seed=s)
            total += occ * 7 * 52 * (market * mult * 0.97 - 6) - occ * 7 * 52 / staybnb.MEAN_STAY * 15
        return total
    at_market = profit(1.0)
    assert at_market > profit(0.5) and at_market > profit(1.6)


# --- found in review -------------------------------------------------------------------------

def test_a_shared_room_cant_host(player, fake_supabase, user_id):
    _rent(fake_supabase, user_id, rent=450, bedrooms=1, ptype='room')
    s = staybnb.state(user_id)
    assert not s['eligible'] and s['reason_code'] == 'SHARED_ROOM'


def test_a_listing_at_the_old_place_doesnt_block_a_roommate_at_the_new_one(player, fake_supabase, user_id):
    _listed(fake_supabase, user_id)
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    _rent(fake_supabase, user_id)                               # moved; Staybnb not opened since
    assert staybnb.rooms_taken(user_id) == 0
    assert roommates.state(user_id)['rooms_free'] == 1
    assert staybnb._listing(user_id) is None                    # the old listing closed


def test_no_asking_permission_under_notice(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    staybnb._update(listing, status='frozen', strikes=2, eviction_week=14)
    with pytest.raises(StaybnbError) as e:
        staybnb.ask_permission(user_id)
    assert e.value.code == 'FROZEN'


def test_closing_ends_open_guest_questions(player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 11, nights=2)
    _stay(fake_supabase, listing, 11, day=3, nights=2)
    staybnb.after_week(user_id, 10)
    assert [m for m in fake_supabase.rows('cast_messages') if m.get('replies') and not m.get('held')]
    staybnb.close_listing(user_id)
    left = [m for m in fake_supabase.rows('cast_messages') if m.get('replies')]
    assert left and all(m['replied_with'] == '_none' and not m.get('held') for m in left)


def test_followers_hear_about_a_new_listing_and_the_tap_opens_their_own_staybnb(fake_supabase, player, user_id, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    told = []
    monkeypatch.setattr(ExpoPushService, 'notify_followers_of_financial_move', classmethod(lambda cls, **kw: told.append(kw)))
    _listed(fake_supabase, user_id)
    assert [(t['move_type'], t['item_name']) for t in told] == [('list_staybnb', 'spare room')]
    staybnb.change(user_id, status='paused')
    staybnb.change(user_id, status='listed')
    assert len(told) == 1   # unpausing isn't news
    assert ExpoPushService.follower_destination('list_staybnb', 'u1') == ('discover_staybnb', '/staybnb?from=u1')
    assert ExpoPushService.follower_destination('start_business', 'u1', 'biz-1') == \
        ('discover_business', '/(tabs)/investments?category=business&from=u1&focus=biz-1')
    assert ExpoPushService.follower_destination('buy_asset', 'u1') == ('student_move', '/profile?id=u1')


def test_life_events_can_find_hosts_and_boost_their_bookings(fake_supabase, player, user_id):
    from app.game import story, story_text
    assert story_text.atom('staybnb boost 3w') == {'act': 'staybnb_boost', 'w': 3}
    assert story_text.condition_ok('staybnb') and story_text.condition_ok('!mortgage')
    assert not staybnb.hosting(user_id)
    _listed(fake_supabase, user_id)
    assert staybnb.hosting(user_id)
    assert story.fits(['staybnb'], {'staybnb': True}, story.blank(), 10) and not story.fits(['staybnb'], {}, story.blank(), 10)
    out = story.apply_choice(user_id, [{'act': 'staybnb_boost', 'w': 3}], 10, {'staybnb': True})
    assert staybnb._listing(user_id)['boost_until_week'] == 13
    assert out['chips'][0]['text'] == '🛏️ More Staybnb bookings'


# --- the audit's fixes: money once, warnings that stay with their listing, nothing silent ------

@pytest.fixture
def ledger(player, fake_supabase, user_id, balance, monkeypatch):
    """Payments also write their transactions row, and can fail before ('down') or after ('lost') the money moved."""
    from datetime import datetime, timezone
    from app.services.balance_service import BalanceService
    plain, mode = BalanceService.add_balance, {'fail': None}

    def add(uid, amount, reason, category='x'):
        if mode['fail'] == 'down':
            raise RuntimeError('timeout')
        plain(uid, amount, reason, category=category)
        fake_supabase.rows('transactions').append({'user_id': user_id, 'category': category, 'description': reason,
                                                   'created_at': datetime.now(timezone.utc).isoformat()})
        if mode['fail'] == 'lost':
            raise RuntimeError('timeout')
    monkeypatch.setattr(BalanceService, 'add_balance', staticmethod(add))
    return mode


@pytest.fixture
def copied(monkeypatch):
    """Requests hold their own copy of the listing, as with a real database."""
    import copy
    real = staybnb._listing
    monkeypatch.setattr(staybnb, '_listing', lambda uid: copy.deepcopy(real(uid)))


def _said(fake, who='staybnb'):
    return [m['body'] for m in fake.rows('cast_messages') if m['character'] == who]


def _age(fake, minutes=10):
    from datetime import datetime, timedelta, timezone
    def back(row, col):
        if row.get(col):
            row[col] = (datetime.fromisoformat(row[col]) - timedelta(minutes=minutes)).astimezone(timezone.utc).isoformat()
    for r in fake.rows('staybnb_weeks') + fake.rows('transactions'):
        back(r, 'created_at')
    for r in fake.rows('staybnb_listings'):
        back(r, 'closed_at')


def test_two_closes_at_once_sell_the_furniture_once(player, fake_supabase, user_id, balance, copied):
    _listed(fake_supabase, user_id, tier='boutique')
    before = balance['amount']
    a, b = staybnb._listing(user_id), staybnb._listing(user_id)
    assert staybnb.close(user_id, a) == 900 and staybnb.close(user_id, b) is None
    assert balance['amount'] == before + 900
    assert len([m for m in _said(fake_supabase) if 'listing is closed' in m]) == 1


def test_listing_an_approved_draft_twice_at_once_charges_once(player, fake_supabase, user_id, balance, copied, monkeypatch):
    _rent(fake_supabase, user_id)
    staybnb.ask_permission(user_id)
    fake_supabase.rows('staybnb_listings')[0]['permission'] = 'approved'
    before, real, hit = balance['amount'], staybnb._check_price, []

    def slow(*a):
        if not hit:
            hit.append(1)
            staybnb.setup(user_id)
        return real(*a)
    monkeypatch.setattr(staybnb, '_check_price', slow)
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id)
    assert e.value.code == 'ALREADY_LISTED' and balance['amount'] == before - 1200


def test_a_payout_that_fails_says_so_and_arrives_later_once(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    before = balance['amount']
    ledger['fail'] = 'down'
    line = staybnb.settle_week(user_id, 10)
    assert line['amount'] == 0 and 'payout delayed' in line['detail'] and balance['amount'] == before
    ledger['fail'] = None
    _age(fake_supabase)
    line = staybnb.settle_week(user_id, 11)
    owed = Decimal(str(fake_supabase.rows('staybnb_weeks')[0]['net']))
    assert owed > 0 and line['amount'] == float(owed) and 'late from week 10' in line['detail']
    assert balance['amount'] == before + owed
    _age(fake_supabase)
    staybnb.settle_week(user_id, 12)
    assert balance['amount'] == before + owed                  # not again


def test_a_payout_whose_answer_got_lost_isnt_paid_twice(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    before = balance['amount']
    ledger['fail'] = 'lost'
    line = staybnb.settle_week(user_id, 10)
    assert line['amount'] > 0 and 'delayed' not in line['detail']
    ledger['fail'] = None
    _age(fake_supabase)
    staybnb.settle_week(user_id, 11)
    assert balance['amount'] == before + Decimal(str(line['amount']))


def test_weeks_paid_before_late_payments_existed_arent_paid_again(player, fake_supabase, user_id, balance, ledger):
    from datetime import datetime, timedelta, timezone
    listing = _listed(fake_supabase, user_id)
    at = datetime.now(timezone.utc) - timedelta(hours=3)
    fake_supabase.rows('staybnb_weeks').append({'listing_id': listing['id'], 'user_id': user_id, 'week': 10, 'nights': 2, 'revenue': 100,
                                                'net': 80, 'created_at': at.isoformat()})
    fake_supabase.rows('transactions').append({'user_id': user_id, 'category': 'staybnb', 'description': 'Staybnb: this week',
                                               'created_at': (at + timedelta(seconds=1)).isoformat()})
    before = balance['amount']
    assert staybnb.settle_week(user_id, 11)['amount'] == 0 and balance['amount'] == before


def test_a_week_that_couldnt_be_settled_is_settled_with_the_next(player, fake_supabase, user_id, balance, ledger, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 10, nights=3)
    before = balance['amount']
    with monkeypatch.context() as m:
        m.setattr(staybnb, '_settle_one', lambda *a, **k: 1 / 0)
        line = staybnb.settle_week(user_id, 10)
    assert line['amount'] == 0 and 'payout delayed' in line['detail']
    line = staybnb.settle_week(user_id, 11)
    assert s['status'] == 'completed' and line['amount'] > 0 and 'late from week 10' in line['detail']
    assert balance['amount'] == before + Decimal(str(line['amount']))
    assert sorted(w['week'] for w in fake_supabase.rows('staybnb_weeks')) == [10, 11]


def test_a_checkout_that_wasnt_saved_is_finished_later(player, fake_supabase, user_id, balance, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 10, nights=2)
    with monkeypatch.context() as m:
        m.setattr(staybnb, '_check_out', lambda *a: 1 / 0)
        assert staybnb.settle_week(user_id, 10)['amount'] > 0
    paid = balance['amount']
    assert s['status'] == 'upcoming'
    staybnb.settle_week(user_id, 11)
    assert s['status'] == 'completed' and balance['amount'] == paid
    assert s['review_stars'] == fake_supabase.rows('staybnb_weeks')[0]['reviews'][0]


def test_furniture_money_that_fails_arrives_later_once(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    c = _stay(fake_supabase, listing, 11, status='cancelled_guest')
    c['cancel_fee'] = 33
    before = balance['amount']
    ledger['fail'] = 'down'
    staybnb.close_listing(user_id)
    assert listing['status'] == 'closed' and listing['owed'] == 393 and balance['amount'] == before
    assert 'That money is delayed' in _said(fake_supabase)[-1]
    line = staybnb.settle_week(user_id, 10)                      # too soon to try again, but it says so
    assert line['amount'] == 0 and 'still on its way' in line['detail']
    _age(fake_supabase)
    line = staybnb.settle_week(user_id, 11)                      # fails again: still mentioned
    assert line['amount'] == 0 and 'still on its way' in line['detail']
    ledger['fail'] = None
    _age(fake_supabase)
    line = staybnb.settle_week(user_id, 12)
    assert line['amount'] == 393 and line['detail'] == '+$393.00 late for the furniture you sold'
    assert balance['amount'] == before + 393 and listing['owed'] == 0
    _age(fake_supabase)
    assert staybnb.settle_week(user_id, 13) is None and balance['amount'] == before + 393


def test_a_slow_furniture_payment_that_lands_late_isnt_paid_again(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    before = balance['amount']
    ledger['fail'] = 'down'
    staybnb.close_listing(user_id)
    ledger['fail'] = None
    staybnb.BalanceService.add_balance(user_id, 360, staybnb._sale_reason(listing), category='staybnb')     # there it is
    _age(fake_supabase)
    assert staybnb.settle_week(user_id, 11) is None
    assert balance['amount'] == before + 360 and listing['owed'] == 0


def test_two_retries_at_once_pay_once(player, fake_supabase, user_id, balance, ledger, monkeypatch):
    import copy
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    before = balance['amount']
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 10)
    _clock(fake_supabase, user_id, 11)
    staybnb.close_listing(user_id)
    ledger['fail'] = None
    _age(fake_supabase)
    rows, sales = copy.deepcopy(fake_supabase.rows('staybnb_weeks')), copy.deepcopy(staybnb._sales_owed(user_id))
    owed = Decimal(str(rows[0]['net']))
    # Both have looked at the ledger before either pays.
    monkeypatch.setattr(staybnb, '_unpaid', lambda uid, r: copy.deepcopy(rows))
    monkeypatch.setattr(staybnb, '_ledger', lambda *a: [])
    for _ in range(2):
        staybnb._pay_owed(user_id, rows, staybnb._nothing_late())
        staybnb._pay_sales(user_id, sales, staybnb._nothing_late())
    assert balance['amount'] == before + owed + 360


def test_a_new_life_leaves_old_payouts_behind(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 10)
    _clock(fake_supabase, user_id, 11)
    staybnb.close_listing(user_id)
    ledger['fail'] = None
    staybnb.clear_for_new_life(user_id)
    _age(fake_supabase)
    before = balance['amount']
    assert staybnb.settle_week(user_id, 12) is None and balance['amount'] == before


def test_closing_mentions_a_payout_that_only_just_failed(player, fake_supabase, user_id, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 10)
    ledger['fail'] = None
    _clock(fake_supabase, user_id, 11)
    staybnb.close_listing(user_id)
    assert _said(fake_supabase)[-1].endswith('A late payout is still on its way.')


def test_a_failed_lookup_at_week_end_still_has_a_line(player, fake_supabase, user_id, balance, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    with monkeypatch.context() as m:
        m.setattr(staybnb, 'place_of', lambda *_: 1 / 0)
        assert 'payout delayed' in staybnb.settle_week(user_id, 10)['detail']
        assert listing['status'] == 'listed'
    assert staybnb.settle_week(user_id, 11)['amount'] > 0


def test_closing_works_before_the_migration(player, fake_supabase, user_id, balance, monkeypatch):
    _listed(fake_supabase, user_id)
    before, real = balance['amount'], staybnb._update

    def old(listing, only=None, **fields):
        if 'owed' in fields:
            raise RuntimeError("Could not find the 'owed' column of 'staybnb_listings' in the schema cache")
        return real(listing, only, **fields)
    monkeypatch.setattr(staybnb, '_update', old)
    staybnb.close_listing(user_id)
    assert staybnb._listing(user_id) is None and balance['amount'] == before + 360


def test_closing_pays_what_was_still_owed(player, fake_supabase, user_id, balance, ledger):
    listing = _listed(fake_supabase, user_id)
    _clock(fake_supabase, user_id, 11)                          # week 10 was played, but never settled
    s = _stay(fake_supabase, listing, 10, day=5, nights=5)      # two nights slept, three to come
    c = _stay(fake_supabase, listing, 11, status='cancelled_guest')
    c['cancel_fee'] = 33
    before = balance['amount']
    staybnb.close_listing(user_id)
    net = Decimal(str(fake_supabase.rows('staybnb_weeks')[0]['net']))
    assert fake_supabase.rows('staybnb_weeks')[0]['nights'] == 2
    assert s['status'] == 'cancelled_host' and balance['amount'] == before + 360 + 33 + net
    assert any('1 guest was cancelled' in m and 'still owed to you' in m for m in _said(fake_supabase))


def test_ten_dollars_off_is_ten_dollars_a_night(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 10, nights=2, price=66)
    sure = next(t for t in L.TEXTS if t[0] == 'discount_haggle')[2][0]
    staybnb.apply_reply(user_id, {'week': 10}, dict(sure, fx=dict(sure['fx'], stay=s['id'])))
    assert staybnb.settle_week(user_id, 10)['revenue'] == 112
    cheap = _stay(fake_supabase, listing, 11, nights=1, price=6, discount=10)
    assert staybnb.settle_week(user_id, 11)['revenue'] == 0 and cheap['status'] == 'completed'


def test_a_loss_shows_what_really_left_your_account(player, fake_supabase, user_id, balance):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=1, price=26, refund=1, cost=40)
    balance['amount'] = Decimal('5')
    assert staybnb.settle_week(user_id, 10)['amount'] == -5 and balance['amount'] == 0
    _clock(fake_supabase, user_id, 11)
    last = staybnb.state(user_id)['listing']['last_week']
    costs = last['fee'] + last['cohost'] + last['cleaning'] + last['supplies']
    assert last['net'] == -5 and last['revenue'] - costs + last['let_off'] == pytest.approx(-5)


def test_the_apps_profit_counts_the_hosting_fee_like_the_statement(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    listing.update(permission='approved', permission_rent_uplift=120, listed_week=9)
    for w in (9, 10, 11):
        fake_supabase.rows('staybnb_weeks').append({'listing_id': listing['id'], 'user_id': user_id, 'week': w, 'nights': 4, 'revenue': 200,
                                                    'net': 150, 'fee': 0, 'cohost': 0, 'cleaning': 0, 'supplies': 50, 'sanity': 0})
    _clock(fake_supabase, user_id, 12)
    month = staybnb.state(user_id)['listing']['month']
    assert month['fee'] == 90 and month['profit'] == 360        # three of the four weeks' share
    fake_supabase.rows('staybnb_weeks').append(dict(fake_supabase.rows('staybnb_weeks')[0], week=12))
    assert staybnb.state(user_id)['listing']['month']['profit'] == 480
    summ = Summary()
    staybnb.month(user_id, summ, 12)
    assert '$480 profit' in summ.notes[0][1]


def test_an_old_warning_leaves_the_next_listing_alone(player, fake_supabase, user_id, copied):
    old = _listed(fake_supabase, user_id)
    staybnb._strike(user_id, old, 10)
    warn = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    _listed(fake_supabase, user_id)
    assert warn['replied_with'] == '_none'                      # closed with its listing
    new = staybnb._listing(user_id)
    for choice in ('stop', 'ask', 'quiet'):
        staybnb.apply_reply(user_id, warn, {'fx': {'landlord': choice, 'listing': old['id']}})
        staybnb.apply_reply(user_id, dict(warn, created_at='2020-01-01T00:00:00+00:00'), {'fx': {'landlord': choice}})   # one sent before this fix
    assert staybnb._listing(user_id) == new and new['status'] == 'listed' and not new['quiet_doubling']


def test_asking_after_a_yes_keeps_the_yes(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    staybnb._strike(user_id, listing, 10)
    listing['permission'] = 'approved'
    warn = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    cast.reply(user_id, warn['id'], 'b')
    assert (listing['permission'], listing['status']) == ('approved', 'listed')
    assert L.LANDLORD['already_yes'] in _said(fake_supabase, 'landlord')


def test_closing_doesnt_wipe_your_record_with_the_landlord(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    listing.update(strikes=1, quiet_doubling=True, permission='refused', permission_asked_week=8)
    staybnb.close_listing(user_id)
    p = staybnb.state(user_id)['permission']
    assert (p['state'], p['weeks_until_ask'], p['can_ask'], p['strikes']) == ('refused', 11, False, 1)
    with pytest.raises(StaybnbError) as e:
        staybnb.ask_permission(user_id)
    assert e.value.code == 'ASKED_RECENTLY' and staybnb._listing(user_id) is None
    staybnb.setup(user_id, without_permission=True)
    again = staybnb._listing(user_id)
    assert again['strikes'] == 1 and again['quiet_doubling'] and again['permission_asked_week'] == 8
    fake_supabase.rows('player_rentals')[0]['is_active'] = False      # a new landlord knows nothing
    _listed(fake_supabase, user_id)
    assert staybnb._listing(user_id)['strikes'] == 0


@pytest.mark.parametrize('how', ['looked at later', 'renting straight away'])
def test_moving_out_under_notice_is_still_an_eviction_once(player, fake_supabase, user_id, balance, how):
    listing = _listed(fake_supabase, user_id)
    listing['strikes'] = 1
    staybnb._strike(user_id, listing, 10)
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    fake_supabase.rows('rental_properties').extend({'monthly_rent': r} for r in (500, 900, 1500, 2500, 4000))
    if how == 'looked at later':
        staybnb.after_move(user_id)
    assert 'references' in staybnb.rent_blocked(user_id, 4000)
    staybnb.after_move(user_id)
    assert player['credit_score'] == 660
    assert sum('counts as an eviction.' in m and 'You moved out under notice' in m for m in _said(fake_supabase)) == 1


def test_a_new_life_under_notice_has_no_eviction(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    listing.update(status='frozen', eviction_week=14)
    staybnb.clear_for_new_life(user_id)
    assert player['credit_score'] == 700 and listing['references_until_week'] is None


def test_staying_longer_says_how_many_nights_fitted(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, day=0, nights=2)
    _stay(fake_supabase, listing, 11, day=3, nights=2)
    more = {'label': 'x', 'fx': {'stay': s['id'], 'guest': 'Kip', 'extend': {'nights': 7, 'pct': 1.0}}}
    staybnb.apply_reply(user_id, {'week': 10}, more)
    assert _said(fake_supabase)[-1] == '📅 Only 1 of those 7 nights was free, so Kip booked 1 more night.'
    staybnb.apply_reply(user_id, {'week': 10}, more)
    assert "couldn't stay longer" in _said(fake_supabase)[-1]


def test_guests_ask_to_stay_on_only_when_the_next_night_is_free(player, fake_supabase, user_id, chatty, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    monkeypatch.setattr(L, 'TEXTS', [t for t in L.TEXTS if staybnb._asks_to_stay(t[2])])
    assert len(L.TEXTS) >= 2
    staybnb._send_texts(user_id, listing, 10, random.Random(1), {max(staybnb._nights(s)) + 1})
    assert not _said(fake_supabase)
    staybnb._send_texts(user_id, listing, 10, random.Random(1), set())
    assert len(_said(fake_supabase)) == 1


def test_a_cancelled_guest_is_on_the_receipt_and_takes_their_extra_nights(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    staybnb._extend(user_id, s, 3, 1.0)
    monkeypatch.setattr(staybnb, 'LATE_CANCEL', 1.0)
    monkeypatch.setattr(staybnb, 'book', lambda *a, **k: [])
    assert staybnb.after_week(user_id, 10)['cancelled'] == ['Wanjiru cancelled (you keep $33)']
    assert all(x['status'] == 'cancelled_guest' for x in fake_supabase.rows('staybnb_stays'))


def test_moving_says_what_happened_to_the_listing(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 12)
    _stay(fake_supabase, listing, 13)
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    staybnb.after_move(user_id)
    assert _said(fake_supabase)[-1] == '📦 You moved, so your old Staybnb listing closed. 2 guests were cancelled. The furniture sold for $360.'


def test_a_viral_post_never_shortens_a_boost(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    staybnb.boost(user_id, 4)
    s = _stay(fake_supabase, listing, 11)
    staybnb.apply_reply(user_id, {'week': 10}, {'label': 'x', 'fx': {'stay': s['id'], 'boost': True}})
    assert listing['boost_until_week'] == 14


def test_two_guests_questions_both_arrive(player, fake_supabase, user_id, chatty):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 11, nights=2)
    _stay(fake_supabase, listing, 11, day=3, nights=2)
    staybnb.after_week(user_id, 10)
    asked = [m for m in fake_supabase.rows('cast_messages') if m.get('replies')]
    assert len(asked) == 2 and not any(m.get('held') for m in asked)


def test_bad_values_and_double_requests_get_an_answer(client, auth_headers, player, fake_supabase, user_id, copied, monkeypatch):
    _rent(fake_supabase, user_id)
    for body in ({'min_nights': 'lots'}, {'tier': ['cosy']}):
        res = client.post('/api/staybnb/setup/', json={'without_permission': True, **body}, headers=auth_headers)
        assert res.status_code == 400, res.get_json()
    assert client.post('/api/staybnb/setup/', json=[1], headers=auth_headers).status_code == 409
    real = fake_supabase.table

    def taken(name):
        q = real(name)
        if name == 'staybnb_listings':
            q.insert = lambda *_: (_ for _ in ()).throw(RuntimeError('duplicate key value violates unique constraint 23505'))
        return q
    with monkeypatch.context() as m:
        m.setattr(fake_supabase, 'table', taken)
        res = client.post('/api/staybnb/permission/', headers=auth_headers)
        assert res.status_code == 409 and res.get_json()['error'] == 'ALREADY_ASKED'
        before = staybnb.BalanceService.get_current_balance(user_id)
        res = client.post('/api/staybnb/setup/', json={'without_permission': True}, headers=auth_headers)
        assert res.status_code == 409 and res.get_json()['error'] == 'ALREADY_LISTED'
        assert staybnb.BalanceService.get_current_balance(user_id) == before
    staybnb.setup(user_id, without_permission=True)
    stale = staybnb._listing(user_id)
    staybnb.close_listing(user_id)
    monkeypatch.setattr(staybnb, 'current', lambda uid: (stale, staybnb.place_of(uid)[0]))
    with pytest.raises(StaybnbError):
        staybnb.change(user_id, status='listed')                # a late change can't reopen a closed listing
    assert staybnb._listing(user_id) is None


# --- second look at those fixes ------------------------------------------------------------------

def _blip(*a, **k):
    raise RuntimeError('db blip')


def test_a_blip_while_closing_leaves_everything_to_try_again(player, fake_supabase, user_id, balance, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 12)
    _clock(fake_supabase, user_id, 11)                          # (week 10 still has to be settled on the way)
    before = balance['amount']
    for broken in ('_stays', '_catch_up'):
        with monkeypatch.context() as m:
            m.setattr(staybnb, broken, _blip)
            with pytest.raises(RuntimeError):
                staybnb.close_listing(user_id)
        assert listing['status'] == 'listed' and s['status'] == 'upcoming' and balance['amount'] == before
    staybnb.close_listing(user_id)
    assert balance['amount'] == before + 360 and s['status'] == 'cancelled_host'


@pytest.mark.parametrize('how', ['closed at once', 'fails again while closing', 'moved and hosting again'])
def test_a_delayed_payout_outlives_its_listing(player, fake_supabase, user_id, balance, ledger, monkeypatch, how):
    listing = _listed(fake_supabase, user_id)
    listing['furnish_cost'] = 0
    _stay(fake_supabase, listing, 10, nights=3)
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 10)
    owed = fake_supabase.rows('staybnb_weeks')[0]['net']
    _clock(fake_supabase, user_id, 11)
    if how == 'fails again while closing':
        _age(fake_supabase)
        staybnb.close_listing(user_id)
        assert 'still on its way' in _said(fake_supabase)[-1]
        ledger['fail'] = None
        _age(fake_supabase)
    else:
        ledger['fail'] = None
        staybnb.close_listing(user_id)
        _age(fake_supabase)
    if how == 'moved and hosting again':
        fake_supabase.rows('player_rentals')[0]['is_active'] = False
        _listed(fake_supabase, user_id)
    before = balance['amount']
    line = staybnb.settle_week(user_id, 11)
    assert line['amount'] == owed > 0 and 'late from week 10' in line['detail']
    assert balance['amount'] == before + Decimal(str(owed))
    _age(fake_supabase)
    again = staybnb.settle_week(user_id, 12)
    assert (again or {'amount': 0})['amount'] == 0 and balance['amount'] == before + Decimal(str(owed))


def test_players_who_never_hosted_get_no_line(player, fake_supabase, user_id):
    assert staybnb.settle_week(user_id, 10) is None
    _rent(fake_supabase, user_id)
    staybnb.ask_permission(user_id)
    assert staybnb.settle_week(user_id, 10) is None


def test_every_late_dollar_is_on_the_receipt(player, fake_supabase, user_id, balance, ledger, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    c = _stay(fake_supabase, listing, 10, status='cancelled_guest')
    c['cancel_fee'] = 33
    before = balance['amount']
    line = staybnb.settle_week(user_id, 11)                     # week 10 was missed: only a cancellation fee in it
    assert line['amount'] == pytest.approx(32.01) and balance['amount'] == before + Decimal('32.01')
    # A late payout arrives, then settling another missed week fails.
    _stay(fake_supabase, listing, 12, nights=3)
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 12)
    ledger['fail'] = None
    _age(fake_supabase)
    fake_supabase.rows('staybnb_weeks')[:] = [w for w in fake_supabase.rows('staybnb_weeks') if w['week'] != 11]
    real, before = staybnb._settle_one, balance['amount']
    monkeypatch.setattr(staybnb, '_settle_one', lambda u, l, w, *a: _blip() if w == 11 else real(u, l, w, *a))
    line = staybnb.settle_week(user_id, 13)
    assert line['amount'] > 0 and Decimal(str(line['amount'])) == balance['amount'] - before


def test_a_payout_that_fails_twice_doesnt_claim_zero_dollars_arrived(player, fake_supabase, user_id, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    ledger['fail'] = 'down'
    line = staybnb.settle_week(user_id, 11)
    assert line['amount'] == 0 and '$0.00' not in line['detail'] and 'still on its way' in line['detail']


def test_the_app_and_statement_say_a_payout_is_on_its_way(player, fake_supabase, user_id, ledger):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    _stay(fake_supabase, listing, 11, nights=3)
    ledger['fail'] = 'down'
    staybnb.settle_week(user_id, 10)
    owed = fake_supabase.rows('staybnb_weeks')[0]['net']
    _clock(fake_supabase, user_id, 11)
    out = staybnb.state(user_id)['listing']
    assert out['last_week']['delayed'] and out['month']['on_the_way'] == owed
    summ = Summary()
    staybnb.month(user_id, summ, 12)
    assert 'still on its way' in summ.notes[0][1]
    ledger['fail'] = None
    staybnb.settle_week(user_id, 11)
    _clock(fake_supabase, user_id, 12)
    assert not staybnb.state(user_id)['listing']['last_week']['delayed']


def test_a_guest_already_staying_isnt_treated_as_an_arrival(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    staybnb._extend(user_id, s, 7, 1.0)
    extra = fake_supabase.rows('staybnb_stays')[-1]
    extra['start_week'] = 12
    keys = {t[1]: t[0] for t in L.TEXTS}
    assert L.STAYING_ON <= set(keys.values()) and not L.STAYING_ON & {'lost_keys', 'lockbox', 'early_checkin', 'cant_find_it', 'long_stay'}
    seen = set()
    for seed in range(150):
        fake_supabase.rows('cast_messages').clear()
        listing['texts_used'] = []
        staybnb._send_texts(user_id, listing, 11, random.Random(seed), set())
        for body in _said(fake_supabase):
            head, text = body.split('\n', 1)
            seen.add(keys[text])
            assert 'arrives' not in head and ('staying on from' in head or 'neighbour' in head)
    assert len(seen) > 15 and seen <= L.STAYING_ON
    monkeypatch.setattr(staybnb, 'LATE_CANCEL', 1.0)
    monkeypatch.setattr(staybnb, 'book', lambda *a, **k: [])
    assert staybnb.after_week(user_id, 11)['cancelled'] == ['Wanjiru cancelled the extra nights (you keep $33)']


def test_ill_stop_hosting_can_be_said_again_if_it_didnt_work(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    staybnb._strike(user_id, listing, 10)
    warn = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    _clock(fake_supabase, user_id, 11)
    with monkeypatch.context() as m:
        m.setattr(staybnb, '_catch_up', _blip)
        cast.reply(user_id, warn['id'], 'a')
    assert listing['status'] == 'listed' and warn['replied_with'] is None and warn['week'] == 11
    assert _said(fake_supabase, 'landlord')[-1] == L.LANDLORD['again']
    cast.reply(user_id, warn['id'], 'a')
    assert listing['status'] == 'closed' and warn['replied_with'] == 'a'
    assert _said(fake_supabase, 'landlord')[-1] == L.LANDLORD['warning_stop']


def test_a_lost_thank_you_doesnt_reopen_the_question(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    staybnb._strike(user_id, listing, 10)
    warn = next(m for m in fake_supabase.rows('cast_messages') if m['character'] == 'landlord')
    monkeypatch.setattr(staybnb, '_landlord_say', _blip)
    cast.reply(user_id, warn['id'], 'a')
    assert listing['status'] == 'closed' and warn['replied_with'] == 'a'


def test_a_blip_on_moving_day_still_tells_the_right_story(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    listing.update(status='frozen', strikes=2, eviction_week=10)
    fake_supabase.rows('rental_properties').extend({'monthly_rent': r} for r in (500, 900, 1500, 2500, 4000))
    _clock(fake_supabase, user_id, 11)
    with monkeypatch.context() as m:
        m.setattr(staybnb, '_catch_up', _blip)
        with pytest.raises(RuntimeError):
            staybnb.after_week(user_id, 10)
        staybnb.after_move(user_id)                             # still down
        assert not _said(fake_supabase) and player['credit_score'] == 700
        assert 'references' in staybnb.rent_blocked(user_id, 4000)
    staybnb.after_move(user_id)
    assert _said(fake_supabase)[-1].startswith("📦 You've been evicted.") and player['credit_score'] == 660
    assert _said(fake_supabase, 'landlord') == [L.LANDLORD['keys']]


def test_leaving_early_during_a_blip_is_on_record_at_once(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    listing.update(status='frozen', strikes=2, eviction_week=12)
    fake_supabase.rows('rental_properties').extend({'monthly_rent': r} for r in (500, 900, 1500, 2500, 4000))
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    with monkeypatch.context() as m:
        m.setattr(staybnb, '_catch_up', _blip)
        staybnb.after_move(user_id)
        assert listing['status'] == 'frozen' and listing['references_until_week'] == 36
        assert 'references' in staybnb.rent_blocked(user_id, 4000)
    _clock(fake_supabase, user_id, 14)                          # sorted out only after moving day: still "you left early"
    staybnb.after_move(user_id)
    assert _said(fake_supabase)[-1].startswith('📦 You moved out under notice') and listing['references_until_week'] == 36
    assert player['credit_score'] == 660


def test_moving_says_how_many_people_were_cancelled_not_stays(player, fake_supabase, user_id):
    listing = _listed(fake_supabase, user_id)
    s = _stay(fake_supabase, listing, 11, nights=2)
    staybnb._extend(user_id, s, 2, 1.0)
    assert staybnb.state(user_id)['listing']['leaving'] == {'guests': 1, 'furniture': 360.0, 'eviction': None}
    listing['status'] = 'frozen'
    assert staybnb.state(user_id)['listing']['leaving']['eviction'] == {'credit': 40, 'weeks': 26}
    listing['status'] = 'listed'
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    staybnb.after_move(user_id)
    assert '1 guest was cancelled.' in _said(fake_supabase)[-1]


def test_a_week_settled_by_another_request_still_shows_its_line(player, fake_supabase, user_id, monkeypatch):
    listing = _listed(fake_supabase, user_id)
    _stay(fake_supabase, listing, 10, nights=3)
    real = staybnb._settle_one

    def beaten(*a, **k):
        real(*a, **k)
        return None, Decimal('0'), True
    monkeypatch.setattr(staybnb, '_settle_one', beaten)
    line = staybnb.settle_week(user_id, 10)
    assert line['nights'] == 3 and line['detail'] and line['amount'] == fake_supabase.rows('staybnb_weeks')[0]['net']


def test_an_old_listing_still_closing_is_explained(player, fake_supabase, user_id, balance, ledger, monkeypatch):
    old = _listed(fake_supabase, user_id)
    fake_supabase.rows('player_rentals')[0]['is_active'] = False
    _rent(fake_supabase, user_id)
    real = fake_supabase.table

    def one_open(name):
        q = real(name)
        if name == 'staybnb_listings':
            q.insert = lambda *_: (_ for _ in ()).throw(RuntimeError('duplicate key 23505'))
        return q
    monkeypatch.setattr(staybnb, 'close', _blip)
    monkeypatch.setattr(fake_supabase, 'table', one_open)
    before = balance['amount']
    with pytest.raises(StaybnbError) as e:
        staybnb.setup(user_id, without_permission=True)
    assert e.value.code == 'STILL_CLOSING' and balance['amount'] == before and old['status'] == 'listed'
