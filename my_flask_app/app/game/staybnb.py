"""
Staybnb: host short-stay guests in your spare room (or on your sofa bed), and run it like a small
business each week you play. The design, the numbers and why they are what they are:
docs/STAYBNB_SPEC.md (phase 1).

* Who: whoever holds the lease or owns the home they live in, with a free room. Renters need the
  landlord's permission (a 10% hosting fee on the rent); hosting without it risks a warning, then
  an eviction notice and, four weeks later, the end of the lease.
* Each week you play (week_service.complete_week):
    settle_week  the week's nights are paid, cleaning and supplies charged, checkouts reviewed;
    after_week   guests book the next three weeks, some cancel, they text you, the landlord may
                 find out (renters without permission) or answer your request.
* The monthly statement and the landlord's hosting fee run with payday (month(), from
  jobs/monthly_loan_deductions.py).
* Guest texts are a Phone thread (cast character 'staybnb'); the landlord has their own ('landlord').
  Replies come back through cast.reply -> apply_reply.

Randomness is seeded by player and week, so replaying a request can't reroll a week.
Tables: staybnb_listings, staybnb_stays, staybnb_weeks.
"""
import logging
import math
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import supabase
from app.game import staybnb_lines as L
from app.services.balance_service import BalanceService
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

# --- the numbers (section 16 of the spec checks them) --------------------------------------

TIERS = {
    'basic':    {'label': 'Basic',    'cost': 400,  'mult': 0.85, 'review': 4.4, 'cleaner': 12, 'supplies': 5, 'quality': 0.95},
    'cosy':     {'label': 'Cosy',     'cost': 1200, 'mult': 1.00, 'review': 4.6, 'cleaner': 15, 'supplies': 6, 'quality': 1.00},
    'boutique': {'label': 'Boutique', 'cost': 3000, 'mult': 1.30, 'review': 4.8, 'cleaner': 22, 'supplies': 9, 'quality': 1.08},
}
NIGHT_VALUE = 0.11            # a night's market price, as a share of the room's monthly value
PRICE_RANGE = (0.4, 2.0)      # the price slider, as a share of the market price
PLATFORM_FEE = Decimal('0.03')
COHOST_CUT = Decimal('0.18')
BASE = 0.85
K = 3.4                       # how fast bookings fall away as the price rises above the market
WEEKDAY = (0.8, 0.8, 0.8, 0.8, 1.5, 1.5, 0.9)                       # Mon..Sun
SEASON = (0.80, 0.85, 0.95, 0.75, 0.75, 0.95, 1.10, 1.25, 1.00, 0.95, 0.85, 1.35)   # Jan..Dec (long rains Apr-May)
WEEK_SHOCK = (0.7, 1.3)
MONTH_SHOCK = (0.6, 1.4)
NEW_BOOST, NEW_WEEKS = 1.25, 4
BOOST = 1.15                  # a guest's post that did well: the next two weeks
PARTY_DEMAND = 1.08
MIN_NIGHTS_DEMAND = {1: 1.0, 2: 0.92, 3: 0.85}
LEAD = {3: 0.25, 2: 0.35, 1: 0.40}                                  # share of a night's bookings made N weeks ahead
LENGTHS = ((1, .30), (2, .30), (3, .20), (4, .10), (5, .04), (6, .03), (7, .03))
MEAN_STAY = sum(n * p for n, p in LENGTHS)
LATE_CANCEL, EARLY_CANCEL = 0.03, 0.015                             # guest cancels: within a week (you keep half a night) / earlier (free)
TEXT_CHANCE, MAX_TEXTS = 0.6, 2
NO_REPLY_STARS = -0.3
HOST_CANCEL_STARS = 2.5       # the automated review a host cancellation leaves
DIY_SANITY, SOFA_DIY_SANITY, DIY_CAP = -2, -3, -6
SOFA_RATING_CAP = 4.6
RATING_REVIEWS, RATING_MIN = 20, 3
REVIEW_MEMORY = 60            # review lines a listing won't repeat until its band runs out
TEXT_MEMORY = 30              # guest texts a listing won't repeat

HOSTING_FEE = Decimal('0.10')
ASK_COOLDOWN = 13
APPROVAL_ODDS = {'bedsitter': 0.25, 'studio': 0.25, 'apartment': 0.40, 'condo': 0.40, 'loft': 0.40,
                 'townhouse': 0.60, 'duplex': 0.60, 'bungalow': 0.60}
PREMIUM_ODDS = 0.35           # penthouse, villa, lakehouse, mansion, manor: managed buildings, stricter
FOUND_BASE, FOUND_PER_STAY, FOUND_NOISE = 0.01, 0.008, 0.06
EVICTION_WEEKS, EVICTION_CREDIT, REFERENCES_WEEKS = 4, -40, 26
FURNITURE_RESALE = Decimal('0.30')

OPEN = ('listed', 'paused', 'frozen')      # a listing that holds a room
LIVE = ('upcoming', 'staying')             # stays still to happen (or happening)

CATCH_UP_WEEKS = 4                         # a week that couldn't be settled or paid is put right for this long
PAY_GRACE = timedelta(minutes=2)           # a payment this recent may still be going through: leave it alone
SOLD_REASON = 'Staybnb: sold the furniture'


class StaybnbError(Exception):
    def __init__(self, code, message, status=400, data=None):
        super().__init__(message)
        self.code, self.message, self.status, self.data = code, message, status, data


def _now():
    return datetime.now(timezone.utc).isoformat()


def _money(x):
    return Decimal(str(x)).quantize(Decimal('0.01'))


def _time(value):
    try:
        t = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _is_duplicate(e):
    return '23505' in str(e) or 'duplicate' in str(e).lower()


def _plural(n, word):
    return f"{n} {word}{'s' if n != 1 else ''}"


def _clock_week(uid):
    from app.game.week_service import get_clock
    return int(get_clock(str(uid))['week'])


# --- where you live --------------------------------------------------------------------------

def _shape(kind, place_id, name, monthly, bedrooms, ptype, image):
    beds = int(bedrooms) if bedrooms else 0
    room_kind = 'bedroom' if beds >= 2 else 'sofa'
    monthly = Decimal(str(monthly or 0))
    room_value = (monthly / beds) if room_kind == 'bedroom' else monthly * Decimal('0.5')
    return {'kind': kind, 'id': str(place_id), 'name': name, 'monthly': float(monthly), 'bedrooms': beds or 1,
            'room_kind': room_kind, 'room_value': float(_money(room_value)), 'property_type': (ptype or '').lower(),
            'image_url': image}


def place_of(uid):
    """(place, None) for where you live and could host, or (None, (code, why))."""
    from app.game import homes, roommates
    uid = str(uid)
    staying, rental, home = parallel(
        lambda: supabase.table('roommates').select('id').eq('roommate_id', uid).eq('status', 'active').limit(1).execute().data,
        lambda: roommates._active_rental(uid), lambda: homes.lived_in(uid))
    if staying:
        return None, ('ROOMMATE', "You live at someone else's place. Only whoever holds the lease can host.")
    if rental:
        prop = rental.get('rental_properties') or {}
        if (prop.get('property_type') or '').lower() == 'room':
            return None, ('SHARED_ROOM', "You rent a shared room. There's no space to host guests.")
        return _shape('rental', rental['id'], prop.get('name') or 'Your place', rental.get('monthly_rent') or prop.get('monthly_rent'),
                      prop.get('bedrooms'), prop.get('property_type'), prop.get('image_url')), None
    if home:
        h = home.get('home') or {}
        return _shape('home', home['id'], h.get('name') or 'Your home', h.get('market_rent'), h.get('bedrooms'),
                      h.get('home_type'), h.get('image_url')), None
    return None, ('NO_HOME', 'Rent or buy a place first. Then you can host guests.')


def market_price(place, tier='cosy'):
    return max(5, int(round(place['room_value'] * NIGHT_VALUE * TIERS[tier]['mult'])))


def rooms_taken(uid):
    """Rooms an open listing holds (0 or 1): roommates.invite counts it as a room in use.
    Through current(), so a listing at a place you've moved out of closes instead of counting."""
    listing, _ = current(uid)
    return 1 if listing and listing['status'] in OPEN else 0


def _free_rooms(uid, place):
    from app.game import roommates
    spare = roommates.spare_rooms({'rental_properties': {'bedrooms': place['bedrooms']}})
    if place['kind'] != 'rental':
        return spare
    # Roommates and the ones you've asked.
    return spare - len(supabase.table('roommates').select('id').eq('leaseholder_id', str(uid)).in_('status', ['active', 'pending']).execute().data or [])


# --- listings ------------------------------------------------------------------------------

def _listing(uid):
    rows = supabase.table('staybnb_listings').select('*').eq('user_id', str(uid)).neq('status', 'closed') \
        .order('created_at', desc=True).limit(1).execute().data
    return rows[0] if rows else None


def _matches(listing, place):
    if not place:
        return False
    key = 'player_rental_id' if place['kind'] == 'rental' else 'player_home_id'
    return str(listing.get(key) or '') == place['id']


def current(uid):
    """(listing or None, place or None). A listing whose place you no longer live in closes here."""
    return _look(uid)[:2]


def _look(uid):
    """current(), and why you can't host when there's no place: (code, text) or None."""
    uid = str(uid)
    listing, (place, why) = parallel(lambda: _listing(uid), lambda: place_of(uid))
    if listing and not _matches(listing, place):
        place, why = place_of(uid)      # closing can't be undone: only on where you live now, read after the listing
    if listing and not _matches(listing, place):
        try:
            close(uid, listing, reason='moved')
        except Exception as e:      # it stays open and the next look closes it; what you were doing goes on
            logger.error(f'Closing the old Staybnb listing of {uid} failed: {e}', exc_info=True)
        listing = None
    return listing, place, why


def after_move(uid):
    """You moved out, bought, sold or moved in with someone: a listing at the old place closes now. Never raises."""
    try:
        current(uid)
    except Exception as e:
        logger.error(f'Staybnb check after {uid} moved failed: {e}', exc_info=True)


def _record(uid, place):
    """
    What the landlord of this rental remembers from a listing you closed: strikes, their answer and when you
    asked. Closing and listing again doesn't wipe it; only moving does. {} for owners and first-timers.
    """
    if not place or place['kind'] != 'rental':
        return {}
    rows = supabase.table('staybnb_listings').select('*').eq('user_id', str(uid)).eq('player_rental_id', place['id']) \
        .eq('status', 'closed').order('created_at', desc=True).limit(1).execute().data
    if not rows:
        return {}
    past = {k: rows[0].get(k) for k in ('permission', 'permission_asked_week', 'ask_halved', 'strikes', 'quiet_doubling')}
    if past['permission'] == 'pending':     # nobody was left to answer it
        past.update(permission='none', permission_asked_week=None)
    past['permission_rent_uplift'] = rows[0].get('permission_rent_uplift') or 0 if past['permission'] == 'approved' else 0
    return {k: v for k, v in past.items() if v is not None}


def _update(listing, only=None, **fields):
    """
    Change an open listing. `only` = {column: allowed values}: it goes through only while they still hold, so two
    requests at once can't both do it. Returns the listing, or None if nothing was changed (a closed one never is).
    """
    q = supabase.table('staybnb_listings').update(fields).eq('id', listing['id']).neq('status', 'closed')
    for col, allowed in (only or {}).items():
        q = q.in_(col, list(allowed))
    if not q.execute().data:
        return None
    listing.update(fields)
    return listing


def _stays(listing_id, from_week=None, to_week=None, status=None):
    q = supabase.table('staybnb_stays').select('*').eq('listing_id', listing_id)
    if from_week is not None:
        q = q.gte('start_week', from_week)
    if to_week is not None:
        q = q.lte('start_week', to_week)
    if status:
        q = q.in_('status', list(status))
    return q.execute().data or []


def _nights(stay):
    start = int(stay['start_week']) * 7 + int(stay['start_day'])
    return range(start, start + int(stay['nights']))


def rating(listing_id):
    """(mean of the last 20 reviews or None, number of reviews)."""
    rows = supabase.table('staybnb_stays').select('review_stars, start_week, start_day').eq('listing_id', listing_id) \
        .not_.is_('review_stars', 'null').execute().data or []
    rows.sort(key=lambda r: (int(r['start_week']), int(r['start_day'])), reverse=True)
    stars = [float(r['review_stars']) for r in rows[:RATING_REVIEWS]]
    return (round(sum(stars) / len(stars), 2) if len(stars) >= RATING_MIN else None), len(rows)


UNREAD = object()


# --- demand --------------------------------------------------------------------------------

def season(week):
    return SEASON[int(((int(week) - 1) % 52) * 12 / 52)]


def _shock(uid, key, band):
    return random.Random(f'{uid}:{key}:staybnb').uniform(*band)


def price_factor(price, market):
    return 2 / (1 + math.exp(K * (float(price) / float(market) - 1)))


def demand_context(uid, listing, place, week, stars=UNREAD):
    """Everything p_night needs that doesn't change night to night. stars: the rating if it's known (None: too few reviews)."""
    stars = rating(listing['id'])[0] if stars is UNREAD else stars
    tier = TIERS[listing['tier']]
    quality = tier['quality'] * ((stars / 4.6) ** 4 if stars else 1.0)
    rules = (PARTY_DEMAND if listing.get('parties') else 1.0) * MIN_NIGHTS_DEMAND.get(int(listing.get('min_nights') or 1), 1.0)
    return {'uid': str(uid), 'quality': quality, 'rules': rules, 'price': float(listing['price']),
            'market': market_price(place, listing['tier']), 'listed_week': int(listing.get('listed_week') or week),
            'boost_until': int(listing.get('boost_until_week') or 0)}


def p_night(ctx, night):
    week, day = divmod(night, 7)
    boost = (NEW_BOOST if week - ctx['listed_week'] < NEW_WEEKS else 1.0) * (BOOST if week <= ctx['boost_until'] else 1.0)
    p = (BASE * season(week) * WEEKDAY[day] * ctx['quality'] * price_factor(ctx['price'], ctx['market']) * boost * ctx['rules']
         * _shock(ctx['uid'], f'w{week}', WEEK_SHOCK) * _shock(ctx['uid'], f'm{(week - 1) // 4}', MONTH_SHOCK))
    return max(0.02, min(0.95, p))


def _length(rng):
    x, acc = rng.random(), 0.0
    for n, p in LENGTHS:
        acc += p
        if x < acc:
            return n
    return LENGTHS[-1][0]


def book(ctx, week, taken, rng, min_nights=1):
    """
    New stays made at the end of `week`, for the next three weeks: [(first night, nights)].
    `taken` (a set of night numbers already booked) is updated. Night number = week * 7 + day.
    """
    out = []
    horizon = (week + 4) * 7
    for lead in (3, 2, 1):
        decided = sum(LEAD[x] for x in LEAD if x > lead)   # what earlier week ends already decided for these nights
        for day in range(7):
            n = (week + lead) * 7 + day
            if n in taken:
                continue
            q = p_night(ctx, n) * LEAD[lead] / (1 - decided) / MEAN_STAY
            if rng.random() >= q:
                continue
            want = max(_length(rng), int(min_nights or 1))
            fit = 0
            while fit < want and (n + fit) not in taken and n + fit < horizon:
                fit += 1
            if fit < max(1, int(min_nights or 1)):
                continue
            taken.update(range(n, n + fit))
            out.append((n, fit))
    return out


def forecast(ctx, week):
    """Likely share of next week's nights booked at this price: (low, high), in %."""
    avg = sum(p_night(dict(ctx, uid=ctx['uid'] + ':forecast'), (week + 1) * 7 + d) for d in range(7)) / 7
    mid = avg * 0.95
    return max(0, int(round(mid * 70))), min(100, int(round(mid * 130)))


# --- setup and changes ---------------------------------------------------------------------

def _blank(uid, place, week, past=None):
    return {
        'user_id': str(uid),
        'player_rental_id': place['id'] if place['kind'] == 'rental' else None,
        'player_home_id': place['id'] if place['kind'] == 'home' else None,
        'room_kind': place['room_kind'], 'tier': 'cosy', 'furnish_cost': 0, 'price': market_price(place),
        'cleaning': 'cleaner', 'parties': False, 'min_nights': 1, 'status': 'draft',
        'permission': 'owner' if place['kind'] == 'home' else 'none', 'permission_asked_week': None,
        'permission_rent_uplift': 0, 'ask_halved': False, 'strikes': 0, 'quiet_doubling': False,
        'eviction_week': None, 'references_until_week': None, 'listed_week': week, 'boost_until_week': None,
        'texts_used': [], 'created_at': _now(), 'closed_at': None, **(past or {}),
    }


def _min_nights(value):
    try:
        return max(1, min(3, int(value)))
    except (TypeError, ValueError, OverflowError):
        raise StaybnbError('INVALID_MIN_NIGHTS', 'Pick a minimum stay of 1, 2 or 3 nights.', 400)


def setup(uid, tier='cosy', price=None, cleaning='cleaner', parties=False, min_nights=1, without_permission=False):
    uid = str(uid)
    listing, place = current(uid)
    if listing and listing['status'] != 'draft':
        raise StaybnbError('ALREADY_LISTED', 'Your room is already on Staybnb.', 409)
    if not place:
        _, why = place_of(uid)
        raise StaybnbError('NOT_ELIGIBLE', why[1], 409, {'reason': why[0]})
    if _free_rooms(uid, place) < 1:
        raise StaybnbError('NO_FREE_ROOM', 'Every spare room is taken or promised to a roommate.', 409)
    if not isinstance(tier, str) or tier not in TIERS or (place['room_kind'] == 'sofa' and tier != 'basic'):
        raise StaybnbError('INVALID_TIER', 'A sofa bed can only be furnished Basic.' if place['room_kind'] == 'sofa' else 'Pick a furnishing.', 400)
    if cleaning not in ('diy', 'cleaner', 'cohost'):
        raise StaybnbError('INVALID_CLEANING', 'Pick who cleans.', 400)
    min_nights = _min_nights(min_nights or 1)
    past = {} if listing else _record(uid, place)
    permission = listing['permission'] if listing else ('owner' if place['kind'] == 'home' else past.get('permission') or 'none')
    if place['kind'] == 'rental' and permission != 'approved' and not without_permission:
        raise StaybnbError('NEEDS_CONFIRM', "Your lease doesn't allow short stays. If your landlord finds out, you could be evicted.", 409)
    market = market_price(place, tier)
    price = _check_price(price if price is not None else market, market)
    cost = Decimal(TIERS[tier]['cost'])
    have = BalanceService.get_current_balance(uid)
    if have < cost:
        raise StaybnbError('INSUFFICIENT_FUNDS', f"Furnishing costs ${cost:,.0f}. You're ${cost - have:,.0f} short.", 400,
                           {'short': float(cost - have)})
    if not BalanceService.try_subtract(uid, cost, f"Staybnb: furnishing the room ({TIERS[tier]['label']})", category='staybnb'):
        raise StaybnbError('INSUFFICIENT_FUNDS', f"Furnishing costs ${cost:,.0f}, and you don't have that any more.", 400)
    week = _clock_week(uid)
    fields = {'tier': tier, 'furnish_cost': float(cost), 'price': price, 'cleaning': cleaning, 'parties': bool(parties),
              'min_nights': min_nights, 'status': 'listed', 'listed_week': week,
              'room_kind': place['room_kind']}
    try:
        if listing:
            listed = _update(listing, only={'status': ('draft',)}, **fields)
        else:
            listed = supabase.table('staybnb_listings').insert({**_blank(uid, place, week, past), **fields}).execute().data
    except Exception as e:
        BalanceService.add_balance(uid, cost, 'Staybnb: furnishing refunded', category='staybnb')
        if _is_duplicate(e):
            open_one = _listing(uid)
            if open_one and not _matches(open_one, place):
                raise StaybnbError('STILL_CLOSING', 'The listing at your old place is still closing. Try again in a minute.', 409)
            raise StaybnbError('ALREADY_LISTED', 'Your room is already on Staybnb.', 409)
        raise
    if not listed:      # the same tap twice: the other one listed it, so this one's money comes back
        BalanceService.add_balance(uid, cost, 'Staybnb: furnishing refunded', category='staybnb')
        raise StaybnbError('ALREADY_LISTED', 'Your room is already on Staybnb.', 409)
    _tell_followers(uid, place['room_kind'])
    return state(uid)


def _tell_followers(uid, room_kind):
    """A new listing goes on the host's timeline, and their followers hear they could host too."""
    try:
        from app.services.push_notification_service import ExpoPushService
        ExpoPushService.notify_followers_of_financial_move(
            supabase_client=supabase, user_id=uid, move_type='list_staybnb',
            item_name='sofa bed' if room_kind == 'sofa' else 'spare room')
    except Exception as e:   # never undoes the listing
        logger.warning(f'Staybnb follower update for {uid} failed: {e}')


def boost(uid, weeks):
    """A life event put your listing in front of more guests: more bookings for `weeks`. True if it applied."""
    listing, _ = current(uid)
    if not listing or listing['status'] not in ('listed', 'paused'):
        return False
    until = max(int(listing.get('boost_until_week') or 0), _clock_week(uid) + int(weeks))
    _update(listing, boost_until_week=until)
    return True


def hosting(uid):
    """Is the player's room on Staybnb (listed or paused)? For life events (the "staybnb" condition)."""
    return bool(hosting_since(uid) is not None)


def hosting_since(uid):
    """The week the room went on Staybnb, while it's listed or paused; otherwise None."""
    listing = _listing(uid)
    return int(listing.get('listed_week') or 0) if listing and listing['status'] in ('listed', 'paused') else None


def _check_price(price, market):
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise StaybnbError('INVALID_PRICE', 'Set a nightly price.', 400)
    lo, hi = market * PRICE_RANGE[0], market * PRICE_RANGE[1]
    if not lo <= price <= hi:
        raise StaybnbError('INVALID_PRICE', f'Pick a price between ${lo:,.0f} and ${hi:,.0f} a night.', 400)
    return round(price, 2)


def change(uid, **fields):
    """The weekly levers: price, cleaning, house rules, listed or paused."""
    uid = str(uid)
    listing, place = current(uid)
    if not listing or listing['status'] not in ('listed', 'paused'):
        raise StaybnbError('NO_LISTING', "You don't have a room on Staybnb.", 404)
    upd = {}
    if fields.get('price') is not None:
        upd['price'] = _check_price(fields['price'], market_price(place, listing['tier']))
    if fields.get('cleaning') is not None:
        if fields['cleaning'] not in ('diy', 'cleaner', 'cohost'):
            raise StaybnbError('INVALID_CLEANING', 'Pick who cleans.', 400)
        upd['cleaning'] = fields['cleaning']
    if fields.get('parties') is not None:
        upd['parties'] = bool(fields['parties'])
    if fields.get('min_nights') is not None:
        upd['min_nights'] = _min_nights(fields['min_nights'])
    if fields.get('status') in ('listed', 'paused'):
        upd['status'] = fields['status']
    if upd and not _update(listing, only={'status': ('listed', 'paused')}, **upd):
        raise StaybnbError('NO_LISTING', "Your room isn't on Staybnb any more.", 409)
    return state(uid)


def ask_permission(uid):
    uid = str(uid)
    listing, place = current(uid)
    if not place or place['kind'] != 'rental':
        raise StaybnbError('NOT_RENTER', 'You own your home: no landlord to ask.', 400)
    week = _clock_week(uid)
    fresh = listing is None
    if fresh:
        listing = _blank(uid, place, week, _record(uid, place))
    if listing['status'] == 'frozen':
        raise StaybnbError('FROZEN', "Your landlord has given you notice. It's too late to ask.", 409)
    if listing['permission'] in ('pending', 'approved'):
        raise StaybnbError('ALREADY_ASKED', 'Your landlord already has your request.' if listing['permission'] == 'pending'
                           else 'Your landlord already said yes.', 409)
    asked = listing.get('permission_asked_week')
    if listing['permission'] == 'refused' and asked is not None and week - int(asked) < ASK_COOLDOWN:
        left = ASK_COOLDOWN - (week - int(asked))
        raise StaybnbError('ASKED_RECENTLY', f'Your landlord said no recently. Ask again in {left} week{"s" if left != 1 else ""}.', 409,
                           {'weeks_left': left})
    already = StaybnbError('ALREADY_ASKED', 'Your landlord already has your request.', 409)
    asking = {'permission': 'pending', 'permission_asked_week': week}
    if fresh:
        try:
            supabase.table('staybnb_listings').insert({**listing, **asking}).execute()
        except Exception as e:
            raise already if _is_duplicate(e) else e
    elif not _update(listing, only={'permission': ('none', 'refused')}, **asking):
        raise already
    return state(uid)


def close(uid, listing=None, reason='closed', week=None):
    """
    End a listing, once: nights already hosted but not paid yet are paid, upcoming stays are cancelled and the
    furniture is sold at 30%. Returns what the furniture brought, or None if it was already closed.
    reason: 'closed' (you did it), 'moved' (you no longer live there), 'evicted', 'new_life'.
    Moving out under notice is an eviction too: leaving early doesn't clear it.
    """
    uid = str(uid)
    listing = listing or _listing(uid)
    if not listing or listing['status'] == 'closed':
        return None
    was, now_week, pays = listing['status'], _clock_week(uid), reason != 'new_life'
    left_early = False
    if reason == 'moved' and was == 'frozen':
        # Under notice. Leaving before moving day goes on record first, so an error further on can't undo it.
        # Once moving day has passed it's the eviction itself, finished late.
        reason = 'evicted'
        left_early = bool(listing.get('references_until_week')) or now_week <= int(listing.get('eviction_week') or now_week)
        if left_early and not listing.get('references_until_week'):
            _update(listing, references_until_week=now_week + REFERENCES_WEEKS)
    # Everything that can fail comes before the listing closes. The weeks can be caught up twice without harm.
    late = _nothing_late()
    fees = resale = Decimal('0')
    if pays:
        if was != 'draft':
            _catch_up(uid, listing, now_week, late)
        fees = sum((_money(s.get('cancel_fee') or 0) for s in _stays(listing['id'], from_week=now_week, status=('cancelled_guest',))),
                   Decimal('0'))
        resale = _money(Decimal(str(listing.get('furnish_cost') or 0)) * FURNITURE_RESALE)
    fields = {'status': 'closed', 'closed_at': _now()}
    if reason == 'evicted':
        fields['references_until_week'] = listing.get('references_until_week') or int(week or now_week) + REFERENCES_WEEKS
    # Claim it: of several requests closing it at once, only one sells the furniture. What it owes you is saved in
    # the same step, so if the payment fails it's paid with a later week (_pay_sales).
    if not _close_row(listing, fields, resale + fees):
        return None
    sold = True
    if resale + fees > 0:
        sold = bool(_pay(uid, resale + fees, _sale_reason(listing)))
        if sold:
            _sale_paid(listing)
    gone = 0
    try:
        gone = _guests(supabase.table('staybnb_stays').update({'status': 'cancelled_host'}).eq('listing_id', listing['id'])
                       .in_('status', list(LIVE)).execute().data or [])
        _drop_questions(uid)
    except Exception as e:      # the listing is closed and paid: leftovers there do nothing
        logger.error(f'Tidying up the closed Staybnb listing of {uid} failed: {e}', exc_info=True)
    if reason == 'evicted':
        _eviction_on_record(uid)
    if pays and was != 'draft':
        _tell_closed(uid, reason, left_early, gone, resale, late['paid'] + (fees if sold else 0), sold, late['waiting'], now_week)
    return float(resale)


def _close_row(listing, fields, owed):
    try:
        return _update(listing, **fields, owed=float(owed))
    except Exception as e:
        if "'owed'" not in str(e) and '.owed' not in str(e):
            raise
        logger.warning('staybnb_listings.owed is missing: run migration 20270106000000')
        return _update(listing, **fields)


def _sale_paid(listing):
    try:
        supabase.table('staybnb_listings').update({'owed': 0}).eq('id', listing['id']).execute()
    except Exception as e:      # the ledger still shows it was paid, so it won't be paid again
        logger.warning(f'Listing {listing["id"]} still says it owes money: {e}')


def _guests(stays):
    """How many guests these stays are: extra nights somebody added are the same guest."""
    ids = {s['id'] for s in stays}
    return sum(1 for s in stays if (s.get('text_effects') or {}).get('extends') not in ids)


def _tell_closed(uid, reason, left_early, gone, resale, owed, sold, waiting, week):
    """What ending the listing did, in the Staybnb thread: guests and furniture never just disappear."""
    from app.game import cast
    record = f"Credit score {EVICTION_CREDIT}, and landlords will want references for {REFERENCES_WEEKS} weeks."
    parts = [f'📦 You moved out under notice, so it still counts as an eviction. {record}' if left_early
             else f"📦 You've been evicted. You're back at your parents' for now. {record}" if reason == 'evicted'
             else '📦 You moved, so your old Staybnb listing closed.' if reason == 'moved'
             else '📦 Your Staybnb listing is closed.']
    if gone:
        parts.append(f"{_plural(gone, 'guest')} {'was' if gone == 1 else 'were'} cancelled.")
    if resale > 0:
        parts.append(f'The furniture sold for ${resale:,.0f}.' + ('' if sold else ' That money is delayed and comes with a later week.'))
    if owed > 0:
        parts.append(f'You were also paid ${owed:,.2f} still owed to you.')
    if waiting:
        parts.append('A late payout is still on its way.')
    try:
        cast.send(uid, 'staybnb', ' '.join(parts), week=week)
        if reason == 'evicted' and not left_early:
            _landlord_say(uid, L.LANDLORD['keys'], week=week)
    except Exception as e:
        logger.warning(f'Staybnb closing text for {uid} failed: {e}')


def _eviction_on_record(uid):
    try:
        prof = supabase.table('profiles').select('credit_score').eq('user_id', uid).limit(1).execute().data
        if prof:
            score = max(300, min(850, int(prof[0].get('credit_score') or 650) + EVICTION_CREDIT))
            supabase.table('profiles').update({'credit_score': score}).eq('user_id', uid).execute()
    except Exception as e:
        logger.error(f'Eviction credit score for {uid} failed: {e}', exc_info=True)


def _drop_questions(uid):
    """Questions from guests and the landlord still open when the listing ends: held ones go, shown ones are closed
    unanswered. An old warning can't touch the next listing."""
    rows = supabase.table('cast_messages').select('id, held').eq('user_id', str(uid)).in_('character', ['staybnb', 'landlord']) \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute().data or []
    for m in rows:
        if m.get('held'):
            supabase.table('cast_messages').delete().eq('id', m['id']).execute()
        else:
            supabase.table('cast_messages').update({'replied_with': '_none'}).eq('id', m['id']).execute()


def close_listing(uid):
    listing, _ = current(uid)
    if not listing:
        raise StaybnbError('NO_LISTING', "You don't have a room on Staybnb.", 404)
    if listing['status'] == 'frozen':
        raise StaybnbError('FROZEN', 'Your landlord has frozen the listing until you move out.', 409)
    close(uid, listing)
    return state(uid)


def clear_for_new_life(uid):
    """A new life: the listing goes, and so do an old eviction and money still owed (the clock starts again)."""
    uid = str(uid)
    ever = supabase.table('staybnb_listings').select('*').eq('user_id', uid).execute().data or []
    if not ever:        # never hosted: nothing below has a row to change
        return
    for l in ever:
        if l['status'] != 'closed':
            close(uid, l, reason='new_life')
    supabase.table('staybnb_listings').update({'references_until_week': None}).eq('user_id', uid).execute()
    try:
        # Payouts that never arrived belong to the old life: its week numbers come round again in the new one.
        for r in _unpaid(uid, supabase.table('staybnb_weeks').select('*').eq('user_id', uid)
                         .order('created_at', desc=True).limit(CATCH_UP_WEEKS * 3).execute().data or []):
            supabase.table('staybnb_weeks').update({'net': 0}).eq('listing_id', r['listing_id']).eq('week', r['week']).execute()
        supabase.table('staybnb_listings').update({'owed': 0}).eq('user_id', uid).execute()
    except Exception as e:      # the new life starts either way
        logger.error(f'Dropping the old Staybnb payouts of {uid} failed: {e}', exc_info=True)


def rent_blocked(uid, monthly_rent):
    """After an eviction, landlords want references for a while: the dearer rentals say no. A message, or None."""
    uid = str(uid)
    after_move(uid)     # just left a place under notice? That goes on your record before the next landlord looks
    rows = supabase.table('staybnb_listings').select('references_until_week, status').eq('user_id', uid).execute().data or []
    until = max((int(r.get('references_until_week') or 0) for r in rows), default=0)
    evicting = any(r.get('status') == 'frozen' for r in rows)      # on your way out, and the record isn't written yet
    if not until and not evicting:
        return None
    week = _clock_week(uid)
    until = max(until, week + REFERENCES_WEEKS) if evicting else until
    if week >= until:
        return None
    rents = sorted(int(r['monthly_rent']) for r in supabase.table('rental_properties').select('monthly_rent').execute().data or [])
    if not rents:
        return None
    limit = rents[max(0, int(len(rents) * 0.3) - 1)]
    if int(monthly_rent) <= limit:
        return None
    return (f"Landlords want references after an eviction. Until week {until}, only the cheaper places "
            f"(up to ${limit:,}/mo) will take you.")


# --- the week ------------------------------------------------------------------------------

def _guest(rng):
    name, emoji = rng.choice(L.GUESTS)
    return {'name': name, 'emoji': emoji, 'trip': rng.choice(L.TRIPS)}


def _review_text(stars, rng, recent=()):
    """
    A line from the stars' band that this listing hasn't shown lately (`recent`: its past review
    texts, oldest first). Once the whole band has been used, the one used longest ago comes back.
    """
    band = next((texts for floor, texts in L.REVIEWS if stars >= floor), L.REVIEWS[-1][1])
    recent = list(recent)
    fresh = [t for t in band if t not in recent]
    if fresh:
        return rng.choice(fresh)
    last = {t: i for i, t in enumerate(recent)}
    return min(band, key=lambda t: last[t])


def _recent_reviews(listing_id, week):
    """The listing's last REVIEW_MEMORY review texts, oldest first."""
    done = _stays(listing_id, from_week=week - 104, status=('completed',))
    done.sort(key=lambda s: (int(s['start_week']), int(s.get('start_day') or 0), str(s.get('created_at') or '')))
    return [s['review_text'] for s in done if s.get('review_text')][-REVIEW_MEMORY:]


def _expire_texts(uid, before_week):
    """
    Questions from earlier weeks nobody answered: the guest (or landlord) takes it as an answer.
    A guest only minds (−0.3★) if you opened the text; one you never saw just lapses.
    """
    from app.game import cast
    rows = supabase.table('cast_messages').select('*').eq('user_id', str(uid)).in_('character', ['staybnb', 'landlord']) \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').lt('week', before_week).execute().data or []
    for m in rows:
        if m.get('held'):   # never reached the phone: it just goes away
            supabase.table('cast_messages').delete().eq('id', m['id']).execute()
            continue
        supabase.table('cast_messages').update({'replied_with': '_none'}).eq('id', m['id']).execute()
        fx = ((m.get('replies') or [{}])[0].get('fx') or {})
        if m['character'] == 'landlord':
            _landlord_choice(uid, 'quiet', fx.get('listing'), m.get('created_at'))
        elif fx.get('stay') and m.get('read_at'):   # opened and left unanswered; one never seen just lapses
            _add_effects(fx['stay'], {'stars': NO_REPLY_STARS})
            cast.send(uid, 'staybnb', f"⏰ No reply in time. {fx.get('guest') or 'Your guest'} noticed (−0.3★ on that stay).", week=m.get('week'))
        cast.release_next(uid, m['character'])


def _add_effects(stay_id, fx):
    rows = supabase.table('staybnb_stays').select('id, text_effects').eq('id', stay_id).limit(1).execute().data
    if not rows:
        return
    eff = dict(rows[0].get('text_effects') or {})
    for k, v in fx.items():
        if isinstance(v, bool):
            eff[k] = eff.get(k) or v
        elif isinstance(v, (int, float)):
            eff[k] = round(float(eff.get(k) or 0) + float(v), 2)
        else:
            eff[k] = v
    supabase.table('staybnb_stays').update({'text_effects': eff}).eq('id', stay_id).execute()


# Money that must arrive exactly once. adjust_balance moves it and writes its transactions row in one step, so the
# ledger says whether a payment that failed on our side went through after all.

# Each payment carries its listing's reference, so it can't be mistaken for another listing's (or another life's).

def _ref(listing_id):
    return str(listing_id).replace('-', '')[:6].upper()


def _week_reason(row):
    return f"Staybnb: week {row['week']} · ref {_ref(row['listing_id'])}"


def _sale_reason(listing):
    return f"{SOLD_REASON} · ref {_ref(listing['id'])}"


def _ledger(uid, reasons):
    """[(reason, when)] of the payments made for any of these reasons, newest first."""
    rows = supabase.table('transactions').select('description, created_at').eq('user_id', uid).eq('category', 'staybnb') \
        .in_('description', sorted(set(reasons))).order('created_at', desc=True).limit(1000).execute().data or []
    return [(t.get('description'), _time(t.get('created_at'))) for t in rows]


def _pay(uid, amount, reason):
    """Pay it. True if it arrived (even if the answer got lost on the way), False if it didn't,
    None if there's no telling right now."""
    try:
        BalanceService.add_balance(uid, amount, reason, category='staybnb')
        return True
    except Exception as e:
        logger.error(f'Staybnb payment to {uid} failed ({reason}): {e}', exc_info=True)
    try:
        return bool(_ledger(uid, [reason]))
    except Exception as e:
        logger.error(f'Could not check the ledger of {uid} for "{reason}": {e}')
        return None


def _nothing_late():
    """What a catch-up did. Filled in as it goes, so money that moved is counted even if a later step fails."""
    return {'paid': Decimal('0'), 'weeks': [], 'sanity': 0, 'waiting': False, 'sales': Decimal('0')}


def _unpaid(uid, rows):
    """The settled weeks among `rows` whose money hasn't arrived, by the ledger."""
    due = [(r, _time(r.get('created_at'))) for r in rows if float(r.get('net') or 0) > 0]
    due = [(r, t) for r, t in due if t]
    if not due:
        return []
    ledger = _ledger(uid, [x for r, _ in due for x in (_week_reason(r), f"Staybnb: week {r['week']}")] + ['Staybnb: this week'])

    def arrived(r, at):
        # The last two are how weeks were labelled before payments carried a reference.
        return any(what == _week_reason(r) or (when and when >= at - timedelta(minutes=1) and (
                       what == f"Staybnb: week {r['week']}" or (what == 'Staybnb: this week' and when <= at + timedelta(minutes=10))))
                   for what, when in ledger)
    return [r for r, at in due if not arrived(r, at)]


def _too_soon(stamp):
    """A payment tried this recently may still be going through."""
    at = _time(stamp)
    return at is not None and datetime.now(timezone.utc) - at < PAY_GRACE


def _pay_owed(uid, rows, late):
    """Settled weeks whose money never arrived are paid now. Never raises: they stay owed, for a later week."""
    try:
        for r in _unpaid(uid, rows):
            if _too_soon(r['created_at']):
                late['waiting'] = True
                continue
            # Claim the retry by moving the row's time on: of two requests at once, only one pays.
            if not supabase.table('staybnb_weeks').update({'created_at': _now()}).eq('listing_id', r['listing_id']) \
                    .eq('week', r['week']).eq('created_at', r['created_at']).execute().data:
                continue        # the other request has it
            if _pay(uid, _money(r['net']), _week_reason(r)):
                late['paid'] += _money(r['net'])
                late['weeks'].append(int(r['week']))
            else:
                late['waiting'] = True
    except Exception as e:
        logger.error(f'Late Staybnb payouts of {uid} failed: {e}', exc_info=True)


def _sales_owed(uid):
    """Closed listings whose furniture money hasn't arrived."""
    try:
        return supabase.table('staybnb_listings').select('*').eq('user_id', uid).eq('status', 'closed').gt('owed', 0).execute().data or []
    except Exception as e:
        logger.warning(f'Reading what Staybnb still owes {uid} failed (migration 20270106000000?): {e}')
        return []


def _pay_sales(uid, listings, late):
    """Furniture money that never arrived is paid now, the same way."""
    try:
        for l in listings:
            if _ledger(uid, [_sale_reason(l)]):
                _sale_paid(l)
                continue
            if _too_soon(l['closed_at']):
                late['waiting'] = True
                continue
            if not supabase.table('staybnb_listings').update({'closed_at': _now()}).eq('id', l['id']) \
                    .eq('closed_at', l['closed_at']).gt('owed', 0).execute().data:
                continue
            amount = _money(l['owed'])
            if _pay(uid, amount, _sale_reason(l)):
                late['paid'] += amount
                late['sales'] += amount
                _sale_paid(l)
            else:
                late['waiting'] = True
    except Exception as e:
        logger.error(f'Late Staybnb furniture money of {uid} failed: {e}', exc_info=True)


def _week_rows(uid, week):
    """Your settled weeks from CATCH_UP_WEEKS back, up to and including `week`: closed listings too."""
    return supabase.table('staybnb_weeks').select('*').eq('user_id', uid) \
        .gte('week', week - CATCH_UP_WEEKS).lte('week', week).execute().data or []


def _catch_up(uid, listing, week, late, rows=None, stays=None):
    """Put right the listing's last few weeks before `week`: ones never settled are settled, ones never paid are paid."""
    first = max(int(listing.get('listed_week') or week), week - CATCH_UP_WEEKS)
    if first >= week:
        return
    rows = [r for r in (_week_rows(uid, week) if rows is None else rows)
            if str(r['listing_id']) == str(listing['id']) and first <= int(r['week']) < week]
    _pay_owed(uid, rows, late)
    have = {int(r['week']) for r in rows}
    for w in range(first, week):
        if w not in have:
            row, moved, arrived = _settle_one(uid, listing, w)
            late['waiting'] = late['waiting'] or not arrived
            if row:
                late['sanity'] += int(row['sanity'])
            if moved:
                late['paid'] += moved
                late['weeks'].append(w)
    # Paid stays whose checkout didn't get saved: their review still counts.
    if stays is None or len(have) < week - first:      # (a week settled just now changed them)
        stays = _stays(listing['id'], from_week=first - 3, to_week=week - 1)
    for s in stays:
        if s['status'] in LIVE and max(_nights(s)) < week * 7:
            _check_out(listing, s, _stars(listing, s), _recent_reviews(listing['id'], week))


def settle_week(uid, week):
    """
    The week you just played: pay its nights, charge cleaning and supplies, review checkouts.
    Returns the receipt line {'label', 'detail', 'amount', 'sanity', 'nights', ...} or None (no listing).
    A week that can't be settled or paid now says so, and is put right with a later one.
    """
    uid, week = str(uid), int(week)

    def settled():
        try:
            return _week_rows(uid, week)
        except Exception as e:
            logger.error(f'Reading the Staybnb weeks of {uid} failed: {e}', exc_info=True)
            return None

    def host():
        """(listing, did the look-up work)"""
        try:
            return current(uid)[0], True
        except Exception as e:
            logger.error(f'Looking up the Staybnb listing of {uid} failed: {e}', exc_info=True)
        try:
            return _listing(uid), False
        except Exception:
            return None, False
    (listing, found), rows, sales = parallel(host, settled, lambda: _sales_owed(uid))      # at once: most players host nothing
    late = _nothing_late()
    hosting_now = bool(listing) and listing['status'] != 'draft'
    here = [r for r in rows or [] if hosting_now and str(r['listing_id']) == str(listing['id'])]
    done = next((r for r in here if int(r['week']) == week), None)
    if done:
        return _line(done, listing)
    # Money still on its way when its listing closed.
    _pay_owed(uid, [r for r in rows or [] if r not in here], late)
    _pay_sales(uid, sales, late)
    line = {'label': '🛏️ Staybnb', 'detail': '', 'amount': 0.0, 'sanity': 0, 'nights': 0, 'revenue': 0.0}
    if not hosting_now:
        return _with_late(line, late, Decimal('0'), True) if late['paid'] or late['waiting'] else None
    row, moved, arrived = None, Decimal('0'), False
    try:
        if rows is None or not found:
            raise RuntimeError('no telling where they live or which weeks are settled')
        _expire_texts(uid, week)
        stays = _stays(listing['id'], from_week=week - CATCH_UP_WEEKS - 3, to_week=week)
        try:
            _catch_up(uid, listing, week, late, here, stays)
        except Exception as e:
            logger.error(f'Staybnb catch-up for {uid} at week {week} failed: {e}', exc_info=True)
        row, moved, arrived = _settle_one(uid, listing, week, stays)
        if row is None:         # another request settled this very week: show what it did
            row = next((r for r in _week_rows(uid, week) if str(r['listing_id']) == str(listing['id']) and int(r['week']) == week), None)
            moved = _money(row['net']) if row else moved
    except Exception as e:
        logger.error(f'Staybnb week {week} for {uid} failed: {e}', exc_info=True)
    return _with_late(_line(row, listing) if row else line, late, moved, arrived)


def _with_late(line, late, moved, arrived):
    """The receipt line with what really moved: this week's money, late money, and what is still on its way."""
    parts = [line['detail']]
    if not arrived:
        parts.append('payout delayed, it comes with a later week')
    if late['weeks']:
        weeks = sorted(set(late['weeks']))
        week_money = late['paid'] - late['sales']
        parts.append(f"{'+' if week_money >= 0 else '−'}${abs(week_money):,.2f} late from week{'s' if len(weeks) > 1 else ''} "
                     f"{', '.join(str(w) for w in weeks)}")
    if late['sales']:
        parts.append(f"+${late['sales']:,.2f} late for the furniture you sold")
    if late['waiting'] and arrived:
        parts.append('an older payout is still on its way')
    return {**line, 'detail': ' · '.join(p for p in parts if p), 'amount': float(moved + late['paid']),
            'sanity': line['sanity'] + late['sanity']}


def _stars(listing, stay):
    """A stay's stars. Seeded by the stay, so working it out again gives the same review."""
    rng = random.Random(f"{stay['id']}:stars:staybnb")
    stars = (TIERS[listing['tier']]['review'] + (0.1 if listing['cleaning'] != 'diy' else 0)
             + float((stay.get('text_effects') or {}).get('stars') or 0) + rng.uniform(-0.4, 0.4))
    return round(max(1.0, min(SOFA_RATING_CAP if listing['room_kind'] == 'sofa' else 5.0, stars)), 1)


def _check_out(listing, stay, stars, recent):
    said = _review_text(stars, random.Random(f"{stay['id']}:review:staybnb"), recent)
    recent.append(said)
    supabase.table('staybnb_stays').update({'status': 'completed', 'review_stars': stars, 'review_text': said}) \
        .eq('id', stay['id']).in_('status', list(LIVE)).execute()


def _settle_one(uid, listing, week, stays=None):
    """
    One week's nights. Everything is worked out first; saving the week's row claims it (one per listing and week), and
    only then does money move, so it can't be paid twice. Returns (row, money that moved, did it arrive).
    """
    tier = TIERS[listing['tier']]
    lo, hi = week * 7, week * 7 + 7
    revenue = cost = Decimal('0')
    nights = turnovers = 0
    late_rush = False
    staying, leaving = [], []     # guests still here next week; checkouts with their stars
    for s in (_stays(listing['id'], from_week=week - 3, to_week=week) if stays is None else stays):
        if s['status'] == 'cancelled_guest' and int(s['start_week']) == week and s.get('cancel_fee'):
            revenue += _money(s['cancel_fee'])
        if s['status'] not in LIVE:
            continue
        here = [n for n in _nights(s) if lo <= n < hi]
        if not here:
            continue
        eff = s.get('text_effects') or {}
        price = _money(s['price'])
        nights += len(here)
        revenue += price * len(here)
        if max(_nights(s)) >= hi:
            staying.append(s['id'])
            continue
        # Checkout this week: settle the texts' money, clean, review.
        turnovers += 1
        late_rush = late_rush or bool(eff.get('late_out'))
        refund = eff.get('refund')
        if refund == 'rest':
            refund = max(0, int(s['nights']) - 1)
        off = min(price, _money(eff.get('discount') or 0)) * max(0, int(s['nights']) - int(refund or 0))
        revenue += _money(eff.get('extra') or 0) - price * int(refund or 0) - off
        cost += _money(eff.get('cost') or 0)
        leaving.append((s, _stars(listing, s)))
    reviews = [stars for _, stars in leaving]
    revenue = max(Decimal('0'), revenue)
    fee = _money(revenue * PLATFORM_FEE)
    cohost = _money(revenue * COHOST_CUT) if listing['cleaning'] == 'cohost' else Decimal('0')
    cleaning = _money(turnovers * tier['cleaner']) if listing['cleaning'] == 'cleaner' else Decimal('0')
    supplies = _money(nights * tier['supplies'])
    net = _money(revenue - fee - cohost - cleaning - supplies - cost)
    if net < 0:      # you can't pay more than you have: the week records what really leaves your account
        net = -min(-net, max(Decimal('0'), _money(BalanceService.get_current_balance(uid))))
    sanity = 0
    if listing['cleaning'] == 'diy' and turnovers:
        per = SOFA_DIY_SANITY if listing['room_kind'] == 'sofa' else DIY_SANITY
        sanity += max(DIY_CAP, per * turnovers - (1 if late_rush else 0))
    sanity += sum(1 for r in reviews if r >= 5.0) - 2 * sum(1 for r in reviews if r <= 3.5)

    row = {'listing_id': listing['id'], 'user_id': uid, 'week': week, 'nights': nights, 'revenue': float(revenue),
           'fee': float(fee), 'cohost': float(cohost), 'cleaning': float(cleaning + cost), 'supplies': float(supplies),
           'damage': 0, 'net': float(net), 'sanity': sanity, 'reviews': reviews, 'created_at': _now()}
    try:
        supabase.table('staybnb_weeks').insert(row).execute()
    except Exception as e:
        if _is_duplicate(e):      # another request is settling this very week: the money is its job
            return None, Decimal('0'), True
        raise
    arrived = True
    if net > 0:
        arrived = bool(_pay(uid, net, _week_reason(row)))     # unknown: the ledger settles it next week
    elif net < 0:
        try:
            taken = BalanceService.try_subtract(uid, -net, _week_reason(row), category='staybnb')
        except Exception as e:
            logger.error(f'Staybnb costs of {uid} for week {week} failed: {e}', exc_info=True)
            taken = False
        if not taken:             # spent in the meantime: let off
            row['net'], net = 0.0, Decimal('0')
            supabase.table('staybnb_weeks').update({'net': 0}).eq('listing_id', listing['id']).eq('week', week).execute()
    try:
        if staying:
            supabase.table('staybnb_stays').update({'status': 'staying'}).in_('id', staying).execute()
        if leaving:
            recent = _recent_reviews(listing['id'], week)     # the listing's past review texts
            for s, stars in leaving:
                _check_out(listing, s, stars, recent)
        if sanity:
            supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': int(sanity)}).execute()
    except Exception as e:        # the week is paid; _catch_up finishes the checkouts next time
        logger.error(f'Staybnb checkouts of {uid} for week {week} failed: {e}', exc_info=True)
    return row, (net if arrived else Decimal('0')), arrived


def _line(row, listing):
    nights, reviews = int(row['nights']), row.get('reviews') or []
    if nights:
        detail = f"{nights} night{'s' if nights != 1 else ''} booked"
        if reviews:
            detail += f" · ⭐ {sum(reviews) / len(reviews):.1f}"
    elif listing['status'] == 'paused':
        detail = 'listing paused'
    elif listing['status'] == 'frozen':
        detail = 'frozen by your landlord'
    else:
        detail = 'no guests this week' + (' (rainy season)' if season(row['week']) <= 0.8 else '')
    return {'label': '🛏️ Staybnb', 'detail': detail, 'amount': float(row['net']), 'sanity': int(row.get('sanity') or 0),
            'nights': nights, 'revenue': float(row['revenue'])}


def after_week(uid, week):
    """
    After the week's receipt: the landlord, cancellations, new bookings for the next three weeks and
    this week's guest texts. Returns {'bookings', 'booked', 'event', 'cancelled'} for the receipt, or None.
    """
    uid, week = str(uid), int(week)
    listing, place = current(uid)
    if not listing:
        return None
    rng = random.Random(f'{uid}:{week}:staybnb')
    event = None
    if listing.get('eviction_week') and week >= int(listing['eviction_week']):
        _evict(uid, listing, week)
        return {'bookings': 0, 'booked': 0, 'event': 'evicted'}
    if listing['permission'] == 'pending' and week >= int(listing.get('permission_asked_week') or week):
        event = _landlord_answers(uid, listing, place, rng)
    if listing['status'] == 'draft':
        return {'bookings': 0, 'booked': 0, 'event': event} if event else None

    # The landlord finds out (a renter hosting without permission).
    if place['kind'] == 'rental' and listing['permission'] != 'approved' and listing['status'] in ('listed', 'paused'):
        started = [s for s in _stays(listing['id'], from_week=week, to_week=week, status=LIVE + ('completed',))]
        if started:
            noisy = any((s.get('text_effects') or {}).get('noise') for s in started)
            p = (FOUND_BASE + FOUND_PER_STAY * len(started) + (FOUND_NOISE if noisy else 0)) * (2 if listing.get('quiet_doubling') else 1)
            if rng.random() < p:
                event = _strike(uid, listing, week)
    if listing['status'] != 'listed':
        return {'bookings': 0, 'booked': 0, 'event': event}

    # Guests cancel: within a week you keep half the first night; earlier it's free.
    cancelled, gone = [], set()
    for s in _stays(listing['id'], from_week=week + 1, to_week=week + 3, status=('upcoming',)):
        if (s.get('text_effects') or {}).get('extends') in gone:     # went with the stay it was added to
            continue
        late = int(s['start_week']) == week + 1
        if rng.random() < (LATE_CANCEL if late else EARLY_CANCEL):
            fee = float(_money(Decimal(str(s['price'])) * Decimal('0.5'))) if late else 0
            supabase.table('staybnb_stays').update({'status': 'cancelled_guest', 'cancel_fee': fee}).eq('id', s['id']).execute()
            _cancel_extra_nights(listing['id'], s['id'])
            gone.add(s['id'])
            extra = (s.get('text_effects') or {}).get('extends')
            cancelled.append(f"{(s.get('guest') or {}).get('name') or 'A guest'} {'cancelled the extra nights' if extra else 'cancelled'}" + (f' (you keep ${fee:,.0f})' if fee else ''))

    # New bookings.
    live = _stays(listing['id'], from_week=week - 6, status=LIVE)
    taken = {n for s in live for n in _nights(s)}
    ctx = demand_context(uid, listing, place, week)
    made = []
    for first, nights in book(ctx, week, taken, rng, listing.get('min_nights') or 1):
        g = _guest(rng)
        made.append(supabase.table('staybnb_stays').insert({
            'listing_id': listing['id'], 'user_id': uid, 'guest': g, 'start_week': first // 7, 'start_day': first % 7,
            'nights': nights, 'price': float(listing['price']), 'booked_week': week, 'status': 'upcoming',
            'text_effects': {}, 'cancel_fee': 0, 'review_stars': None, 'review_text': None, 'created_at': _now(),
        }).execute().data[0])
    booked = sum(float(s['price']) * int(s['nights']) for s in made)
    _send_texts(uid, listing, week, rng, taken)
    if made:
        _booking_news(uid, made, booked, week)
    return {'bookings': len(made), 'booked': round(booked, 2), 'event': event, 'cancelled': cancelled}


def _when(stay):
    d = L.DAYS[int(stay['start_day'])]
    n = int(stay['nights'])
    if (stay.get('text_effects') or {}).get('extends'):      # already in the room
        return f"staying on from {d}, {_plural(n, 'more night')}"
    return f"arrives {d}, {n} night{'s' if n != 1 else ''}"


def _asks_to_stay(replies):
    return any('extend' in r['fx'] or 'extend' in ((r['fx'].get('chance') or {}).get('yes') or {}) for r in replies)


def _send_texts(uid, listing, week, rng, taken=()):
    """Up to two guest texts about next week's guests (the co-host answers them for you). `taken`: booked nights."""
    from app.game import cast
    coming = [s for s in _stays(listing['id'], from_week=week + 1, to_week=week + 1, status=('upcoming',))]
    rng.shuffle(coming)
    used = list(listing.get('texts_used') or [])
    sent = 0
    for s in coming:
        if sent >= MAX_TEXTS or rng.random() >= TEXT_CHANCE:
            continue
        options = [t for t in L.TEXTS if t[0] not in used[-TEXT_MEMORY:]
                   and ('nights_2' not in t[3] or int(s['nights']) >= 2)
                   and ('no_parties' not in t[3] or not listing.get('parties'))
                   # Someone already staying doesn't ask where the key is.
                   and (t[0] in L.STAYING_ON or not (s.get('text_effects') or {}).get('extends'))
                   # Nobody asks to stay on when the very next night is already someone else's.
                   and not (_asks_to_stay(t[2]) and max(_nights(s)) + 1 in taken)]
        if not options:
            continue
        key, body, replies, when = rng.choice(options)
        g = s.get('guest') or {}
        used.append(key)
        sent += 1
        if 'neighbour' in when:
            head = '🏘️ Your neighbour'
        else:
            head = f"{g.get('emoji', '🧳')} {g.get('name', 'Your guest')} · {_when(s)}"
        if listing['cleaning'] == 'cohost':
            a = replies[0]
            note = apply_reply(uid, {'week': week}, dict(a, fx=dict(a['fx'], stay=s['id'], guest=g.get('name'))), auto=True)
            cast.send(uid, 'staybnb', f"🤝 Your co-host handled it.\n{head}: \"{body}\"\nCo-host: \"{a['label']}\""
                      + (f'\n{note}' if note else ''), week=week)
            continue
        opts = [{'id': 'ab'[i], 'label': r['label'], 'response': r['response'], 'rel': 0, 'sanity': r['sanity'], 'cash': 0,
                 'fx': dict(r['fx'], stay=s['id'], guest=g.get('name'))} for i, r in enumerate(replies)]
        # Two guests are two people: the second doesn't wait for the first one's answer (it used to expire unseen).
        cast.send(uid, 'staybnb', f"{head}\n{body}", week=week, replies=opts, hold=False,
                  push_due_at=datetime.now(timezone.utc) + cast.PUSH_DELAY)
    if sent:
        _update(listing, texts_used=used[-TEXT_MEMORY - 10:])


def _booking_news(uid, made, booked, week):
    """One message in the Staybnb thread (and its push, an hour later if unread)."""
    from app.game import cast
    first = ', '.join(f"{(s['guest'] or {}).get('name', 'A guest')} ({L.DAYS[int(s['start_day'])]}, {s['nights']}n)" for s in made[:3])
    more = f" +{len(made) - 3} more" if len(made) > 3 else ''
    n = len(made)
    cast.send(uid, 'staybnb', f"🎉 {n} new booking{'s' if n != 1 else ''}: {first}{more}. ${booked:,.0f} coming up.",
              week=week, push_due_at=datetime.now(timezone.utc) + cast.PUSH_DELAY)


# --- texts back -----------------------------------------------------------------------------

def apply_reply(uid, msg, option, auto=False):
    """A reply to a Staybnb guest or the landlord (cast.reply calls this). With auto (the co-host answered)
    nothing is sent: a note worth passing on is returned instead."""
    from app.game import cast
    uid = str(uid)
    fx = dict(option.get('fx') or {})
    if 'landlord' in fx:
        try:
            _landlord_choice(uid, fx['landlord'], fx.get('listing'), msg.get('created_at'))
        except Exception as e:      # nothing changed: the question opens again, with a week more to answer
            logger.error(f'Landlord answer {fx["landlord"]} of {uid} failed: {e}', exc_info=True)
            supabase.table('cast_messages').update({'replied_with': None, 'week': _clock_week(uid)}).eq('id', msg.get('id')).execute()
            _landlord_say(uid, L.LANDLORD['again'])
        return
    stay_id = fx.pop('stay', None)
    guest = fx.pop('guest', None) or 'Your guest'
    lesson = fx.pop('lesson', None)
    chance = fx.pop('chance', None)
    say = None
    if chance:
        rng = random.Random(f"{uid}:{stay_id}:{option.get('label')}:chance")
        outcome = dict(chance['yes'] if rng.random() < chance['p'] else chance['no'])
        say = outcome.pop('say', None)
        fx.update(outcome)
    if not stay_id:
        return
    rows = supabase.table('staybnb_stays').select('*').eq('id', stay_id).limit(1).execute().data
    if not rows or rows[0]['status'] not in LIVE:
        return
    stay = rows[0]
    if fx.pop('lose_stay', False) or fx.pop('cancel', False):
        supabase.table('staybnb_stays').update({'status': 'cancelled_guest', 'cancel_fee': 0}).eq('id', stay_id).execute()
        _cancel_extra_nights(stay['listing_id'], stay_id)
    extend = fx.pop('extend', None)
    note = None
    if extend:
        want = int(extend['nights'])
        got = _extend(uid, stay, want, float(extend['pct']))
        note = (f"📅 {guest} booked {_plural(got, 'more night')}." if got >= want
                else f"📅 Only {got} of those {want} nights {'was' if got == 1 else 'were'} free, so {guest} booked {_plural(got, 'more night')}."
                if got else f"📅 The next night is already booked, so {guest} couldn't stay longer.")
    if fx.pop('boost', False):
        listing = _listing(uid)
        if listing:
            _update(listing, boost_until_week=max(int(listing.get('boost_until_week') or 0), _clock_week(uid) + 2))
    effects = {k: v for k, v in fx.items() if k in ('stars', 'extra', 'cost', 'refund', 'discount', 'noise', 'late_out')}
    if effects:
        if effects.get('refund') == 'rest':
            effects['refund'] = max(0, int(stay['nights']) - 1)
        _add_effects(stay_id, effects)
    if auto:
        return note
    if say:
        cast.send(uid, 'staybnb', f"{guest}: {say}", week=msg.get('week'))
    if note:
        cast.send(uid, 'staybnb', note, week=msg.get('week'))
    if lesson:
        cast.send(uid, 'staybnb', f"💡 Staybnb tip: {lesson}", week=msg.get('week'))


def _extend(uid, stay, nights, pct):
    """The guest stays longer: a new stay straight after this one, as far as the calendar is free. Returns its nights."""
    listing = _listing(uid)
    if not listing or listing['id'] != stay['listing_id']:
        return 0
    start = max(_nights(stay)) + 1
    taken = {n for s in _stays(listing['id'], from_week=int(stay['start_week']) - 1, status=LIVE) for n in _nights(s)}
    fit = 0
    while fit < nights and (start + fit) not in taken:
        fit += 1
    if not fit:
        return 0
    supabase.table('staybnb_stays').insert({
        'listing_id': listing['id'], 'user_id': str(uid), 'guest': stay.get('guest'), 'start_week': start // 7,
        'start_day': start % 7, 'nights': fit, 'price': float(_money(Decimal(str(stay['price'])) * Decimal(str(pct)))),
        'booked_week': _clock_week(uid), 'status': 'upcoming', 'text_effects': {'extends': stay['id']}, 'cancel_fee': 0,
        'review_stars': None, 'review_text': None, 'created_at': _now(),
    }).execute()
    return fit


def _cancel_extra_nights(listing_id, stay_id):
    """A guest who isn't coming doesn't stay longer either."""
    for s in _stays(listing_id, status=('upcoming',)):
        if (s.get('text_effects') or {}).get('extends') == stay_id:
            supabase.table('staybnb_stays').update({'status': 'cancelled_guest'}).eq('id', s['id']).execute()


# --- the landlord ---------------------------------------------------------------------------

def _landlord_say(uid, body, week=None, replies=None):
    from app.game import cast
    cast.send(uid, 'landlord', body, week=week, replies=replies, push_due_at=datetime.now(timezone.utc) + cast.PUSH_DELAY)


def _landlord_answer_back(uid, line):
    """What you decided already happened: a text that fails mustn't look like it didn't."""
    try:
        _landlord_say(uid, L.LANDLORD[line])
    except Exception as e:
        logger.warning(f'Landlord text {line} for {uid} failed: {e}')


def _landlord_answers(uid, listing, place, rng):
    odds = APPROVAL_ODDS.get(place['property_type'], PREMIUM_ODDS) * (0.5 if listing.get('ask_halved') else 1)
    week = _clock_week(uid)
    if rng.random() < odds:
        fee = _money(Decimal(str(place['monthly'])) * HOSTING_FEE)
        _update(listing, permission='approved', permission_rent_uplift=float(fee), ask_halved=False,
                **({'status': 'listed'} if listing['status'] == 'paused' and listing.get('ask_halved') else {}))
        _landlord_say(uid, L.LANDLORD['approved'].format(fee=f'{fee:,.0f}'), week=week)
        return 'approved'
    _update(listing, permission='refused', ask_halved=False)
    _landlord_say(uid, L.LANDLORD['refused'], week=week)
    return 'refused'


def _strike(uid, listing, week):
    from app.game import cast
    strikes = int(listing.get('strikes') or 0) + 1
    if strikes == 1:
        _update(listing, strikes=1)
        opts = [{'id': 'abc'[i], 'label': r['label'], 'response': None, 'rel': 0, 'sanity': r['sanity'], 'cash': 0,
                 'fx': dict(r['fx'], listing=listing['id'])} for i, r in enumerate(L.LANDLORD_WARNING_REPLIES)]
        _landlord_say(uid, L.LANDLORD['warning'], week=week, replies=opts)
        return 'warning'
    moving = week + EVICTION_WEEKS
    for s in _stays(listing['id'], status=LIVE):
        if min(_nights(s)) >= (week + 1) * 7:   # stays that haven't started: cancelled, with the automated review
            supabase.table('staybnb_stays').update({'status': 'cancelled_host', 'review_stars': HOST_CANCEL_STARS,
                                                    'review_text': L.HOST_CANCELLED}).eq('id', s['id']).execute()
    _update(listing, strikes=2, status='frozen', eviction_week=moving)
    _landlord_say(uid, L.LANDLORD['eviction'].format(week=moving), week=week)
    cast.send(uid, 'staybnb', '🧊 Your listing is frozen: your landlord has given you notice. Upcoming guests were cancelled. '
                              'Moving out early still counts as an eviction.', week=week)
    return 'eviction'


def _landlord_choice(uid, choice, listing_id=None, sent_at=None):
    """
    Your answer to the landlord's warning (or no answer, which counts as 'quiet'). It only touches the listing the
    warning was about (`listing_id`; older warnings don't name one, so then it must be newer than the listing).
    """
    listing = _listing(uid)
    if not listing or listing['status'] in ('frozen', 'closed'):
        return
    sent, made = _time(sent_at), _time(listing.get('created_at'))
    if (str(listing_id) != str(listing['id'])) if listing_id else (sent and made and sent < made):
        return
    if choice != 'stop' and listing['permission'] in ('approved', 'owner'):    # settled since: nothing to ask or hide
        if choice == 'ask':
            _landlord_answer_back(uid, 'already_yes')
        return
    if choice == 'stop':
        close(uid, listing)
        _landlord_answer_back(uid, 'warning_stop')
    elif choice == 'ask':
        # (a request that's already in keeps its place)
        _update(listing, status='paused', ask_halved=True,
                **({} if listing['permission'] == 'pending' else {'permission': 'pending', 'permission_asked_week': _clock_week(uid)}))
        _landlord_answer_back(uid, 'warning_ask')
    else:
        _update(listing, quiet_doubling=True)


def _evict(uid, listing, week):
    """Moving day: the lease ends, roommates leave, and the eviction goes on your record (close does that part)."""
    from app.game import roommates
    if listing.get('player_rental_id'):
        supabase.table('player_rentals').update({'is_active': False, 'ended_at': _now()}) \
            .eq('id', listing['player_rental_id']).eq('player_id', uid).execute()
    roommates.end_all_for(uid)
    close(uid, listing, reason='evicted', week=week)


# --- payday ---------------------------------------------------------------------------------

def for_month(uid, week):
    """What month() reads: (listing, place, the month's settled weeks, what's still on its way)."""
    listing, place = current(uid)
    rows = supabase.table('staybnb_weeks').select('*').eq('listing_id', listing['id']) \
        .gte('week', int(week) - 3).lte('week', int(week)).execute().data or [] if listing else []
    return listing, place, rows, _on_the_way(str(uid), rows) if rows else {}


def month(uid, summ, week, known=None):
    """
    Payday: the landlord's hosting fee and the month's statement (notes on the month receipt).
    known: for_month(uid, week), if already read.
    """
    uid, week = str(uid), int(week)
    listing, place, rows, waiting = known or for_month(uid, week)
    charged = Decimal('0')
    if listing and listing['permission'] == 'approved' and place and place['kind'] == 'rental' and listing['status'] in OPEN:
        fee = _money(listing.get('permission_rent_uplift') or 0)
        if fee > 0:
            if BalanceService.try_subtract(uid, fee, 'Staybnb hosting fee (landlord)', category='rent'):
                charged = fee
                summ.debit(fee, 'Staybnb hosting fee', note='10% of the rent, for hosting')
            else:
                summ.missed(fee, 'Missed Staybnb hosting fee', f'⚠️ Missed the Staybnb hosting fee (${fee:,.2f})')
    if not rows:
        return
    nights = sum(int(r['nights']) for r in rows)
    revenue = sum(Decimal(str(r['revenue'])) for r in rows)
    profit = sum(Decimal(str(r['net'])) for r in rows) - charged
    occ = round(nights / (7 * len(rows)) * 100)
    roommate = place['room_value'] if place else 0
    summ.note('🛏️ Staybnb this month', f"{nights} nights · {occ}% booked · ${revenue:,.0f} in · ${profit:,.0f} profit "
                                       f"(a roommate would pay ~${roommate:,.0f})"
                                       + (f' · ${sum(waiting.values()):,.0f} still on its way' if waiting else ''))


def _on_the_way(uid, rows):
    """{week: amount} settled but not arrived yet. {} when there's no telling."""
    try:
        return {int(r['week']): float(r['net']) for r in _unpaid(uid, rows)}
    except Exception as e:
        logger.warning(f'Could not check the Staybnb payouts of {uid}: {e}')
        return {}


# --- what the app shows ---------------------------------------------------------------------

def state(uid):
    uid = str(uid)
    (listing, place, why), week = parallel(lambda: _look(uid), lambda: _clock_week(uid))
    draft = not listing or listing['status'] == 'draft'
    free, past = parallel(lambda: _free_rooms(uid, place) if place and draft else 0, lambda: _record(uid, place) if not listing else {})
    out = {
        'week': week,
        'eligible': False, 'reason': None, 'reason_code': None,
        'place': place, 'listing': None,
        'tiers': [{'key': k, **{x: t[x] for x in ('label', 'cost', 'review')},
                   'market_price': market_price(place, k) if place else None,
                   'allowed': bool(place) and (place['room_kind'] == 'bedroom' or k == 'basic')} for k, t in TIERS.items()],
        'roommate_value': place['room_value'] if place else None,
        'permission': None,
    }
    if why:
        out.update(reason=why[1], reason_code=why[0])
    elif draft:
        out['eligible'] = free >= 1
        if free < 1:
            out.update(reason='Every spare room is taken or promised to a roommate.', reason_code='NO_FREE_ROOM')
    if place and place['kind'] == 'rental':
        l = listing or past
        asked = l.get('permission_asked_week')
        wait = max(0, ASK_COOLDOWN - (week - int(asked))) if l.get('permission') == 'refused' and asked is not None else 0
        out['permission'] = {
            'state': l.get('permission') or 'none', 'weeks_until_ask': wait,
            'can_ask': (l.get('permission') or 'none') in ('none', 'refused') and wait == 0 and l.get('status') != 'frozen',
            'fee_monthly': float(_money(Decimal(str(place['monthly'])) * HOSTING_FEE)),
            'strikes': int(l.get('strikes') or 0), 'eviction_week': l.get('eviction_week'),
        }
    if draft:
        return out

    # Every stay from the last 30 weeks on: what's coming, the calendar and the latest reviews all come out of it.
    (stars, count), recent, rows = parallel(
        lambda: rating(listing['id']), lambda: _stays(listing['id'], from_week=week - 30),
        lambda: supabase.table('staybnb_weeks').select('*').eq('listing_id', listing['id']).gte('week', week - 4).execute().data or [])
    market = market_price(place, listing['tier'])
    ctx = demand_context(uid, listing, place, week, stars=stars)
    stays = [s for s in recent if week - 7 <= int(s['start_week']) <= week + 4]
    by_night = {}
    for s in stays:
        if s['status'] in LIVE or s['status'] == 'completed':
            for n in _nights(s):
                by_night[n] = s
    calendar = []
    for w in range(week, week + 4):
        days = []
        for d in range(7):
            n = w * 7 + d
            s = by_night.get(n)
            days.append({'day': L.DAYS[d], 'state': 'booked' if s else 'free',
                         **({'stay': {'id': s['id'], 'guest': s.get('guest'), 'nights': s['nights'], 'price': float(s['price']),
                                      'first': n == min(_nights(s))}} if s else {})})
        calendar.append({'week': w, 'days': days})
    month_start = ((week - 1) // 4) * 4 + 1
    this_month = [r for r in rows if int(r['week']) >= month_start]
    reviews = sorted([s for s in recent if s.get('review_stars') is not None],
                     key=lambda s: (int(s['start_week']), int(s['start_day'])), reverse=True)[:5]
    # The landlord's hosting fee is charged on payday: spread over the weeks hosted this month, so profit already counts it.
    uplift = float(listing.get('permission_rent_uplift') or 0) if listing['permission'] == 'approved' and place['kind'] == 'rental' else 0.0
    hosted = max(1, month_start + 4 - max(month_start, int(listing.get('listed_week') or month_start)))
    fee_so_far = round(uplift * min(1.0, len(this_month) / hosted), 2)
    waiting = _on_the_way(uid, rows)
    live = [s for s in recent if s['status'] in LIVE and max(_nights(s)) >= week * 7]
    last = max(rows, key=lambda r: int(r['week'])) if rows else None
    out['listing'] = {
        'id': listing['id'], 'status': listing['status'], 'tier': listing['tier'], 'tier_label': TIERS[listing['tier']]['label'],
        'room_kind': listing['room_kind'], 'price': float(listing['price']), 'market_price': market,
        'price_range': [math.ceil(market * PRICE_RANGE[0]), math.floor(market * PRICE_RANGE[1])],
        'hint': [round(market * 0.88), round(market * 1.12)], 'forecast': list(forecast(ctx, week)),
        'cleaning': listing['cleaning'], 'parties': bool(listing.get('parties')), 'min_nights': int(listing.get('min_nights') or 1),
        'cleaner_cost': TIERS[listing['tier']]['cleaner'], 'supplies': TIERS[listing['tier']]['supplies'],
        'rating': stars, 'reviews': count, 'is_new': week - int(listing.get('listed_week') or week) < NEW_WEEKS,
        'permission': listing['permission'], 'strikes': int(listing.get('strikes') or 0), 'eviction_week': listing.get('eviction_week'),
        'calendar': calendar,
        # What moving out would do, for the warning before it.
        'leaving': {'guests': _guests(live), 'furniture': float(_money(Decimal(str(listing.get('furnish_cost') or 0)) * FURNITURE_RESALE)),
                    'eviction': {'credit': -EVICTION_CREDIT, 'weeks': REFERENCES_WEEKS} if listing['status'] == 'frozen' else None},
        'month': {'nights': sum(int(r['nights']) for r in this_month), 'revenue': sum(float(r['revenue']) for r in this_month),
                  'profit': round(sum(float(r['net']) for r in this_month) - fee_so_far, 2), 'fee': fee_so_far,
                  'on_the_way': round(sum(waiting.values()), 2), 'weeks': len(this_month),
                  'occupancy': round(sum(int(r['nights']) for r in this_month) / (7 * len(this_month)) * 100) if this_month else None},
        # let_off: costs you couldn't cover, so the lines add up to what you kept.
        'last_week': ({**{k: last[k] for k in ('week', 'nights', 'revenue', 'fee', 'cohost', 'cleaning', 'supplies', 'net', 'sanity')},
                       'delayed': int(last['week']) in waiting,
                       'let_off': round(max(0.0, float(last['net']) - (float(last['revenue']) - sum(
                           float(last[k] or 0) for k in ('fee', 'cohost', 'cleaning', 'supplies')))), 2)}
                      if last else None),
        'recent_reviews': [{'stars': float(s['review_stars']), 'text': s.get('review_text'), 'guest': (s.get('guest') or {}).get('name')}
                           for s in reviews],
    }
    return out
