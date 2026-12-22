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
from datetime import datetime, timezone
from decimal import Decimal

from app import supabase
from app.game import staybnb_lines as L
from app.services.balance_service import BalanceService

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


class StaybnbError(Exception):
    def __init__(self, code, message, status=400, data=None):
        super().__init__(message)
        self.code, self.message, self.status, self.data = code, message, status, data


def _now():
    return datetime.now(timezone.utc).isoformat()


def _money(x):
    return Decimal(str(x)).quantize(Decimal('0.01'))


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
    if supabase.table('roommates').select('id').eq('roommate_id', uid).eq('status', 'active').limit(1).execute().data:
        return None, ('ROOMMATE', "You live at someone else's place. Only whoever holds the lease can host.")
    rental = roommates._active_rental(uid)
    if rental:
        prop = rental.get('rental_properties') or {}
        if (prop.get('property_type') or '').lower() == 'room':
            return None, ('SHARED_ROOM', "You rent a shared room. There's no space to host guests.")
        return _shape('rental', rental['id'], prop.get('name') or 'Your place', rental.get('monthly_rent') or prop.get('monthly_rent'),
                      prop.get('bedrooms'), prop.get('property_type'), prop.get('image_url')), None
    home = homes.lived_in(uid)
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
    mates = len(roommates.housemates(uid))
    waiting = len(supabase.table('roommates').select('id').eq('leaseholder_id', str(uid)).eq('status', 'pending').execute().data or [])
    return spare - mates - waiting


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
    uid = str(uid)
    listing = _listing(uid)
    place, _ = place_of(uid)
    if listing and not _matches(listing, place):
        close(uid, listing, reason='moved')
        listing = None
    return listing, place


def _update(listing, **fields):
    supabase.table('staybnb_listings').update(fields).eq('id', listing['id']).execute()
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


# --- demand --------------------------------------------------------------------------------

def season(week):
    return SEASON[int(((int(week) - 1) % 52) * 12 / 52)]


def _shock(uid, key, band):
    return random.Random(f'{uid}:{key}:staybnb').uniform(*band)


def price_factor(price, market):
    return 2 / (1 + math.exp(K * (float(price) / float(market) - 1)))


def demand_context(uid, listing, place, week, stars=None):
    """Everything p_night needs that doesn't change night to night."""
    stars = rating(listing['id'])[0] if stars is None else stars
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

def _blank(uid, place, week):
    return {
        'user_id': str(uid),
        'player_rental_id': place['id'] if place['kind'] == 'rental' else None,
        'player_home_id': place['id'] if place['kind'] == 'home' else None,
        'room_kind': place['room_kind'], 'tier': 'cosy', 'furnish_cost': 0, 'price': market_price(place),
        'cleaning': 'cleaner', 'parties': False, 'min_nights': 1, 'status': 'draft',
        'permission': 'owner' if place['kind'] == 'home' else 'none', 'permission_asked_week': None,
        'permission_rent_uplift': 0, 'ask_halved': False, 'strikes': 0, 'quiet_doubling': False,
        'eviction_week': None, 'references_until_week': None, 'listed_week': week, 'boost_until_week': None,
        'texts_used': [], 'created_at': _now(), 'closed_at': None,
    }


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
    if tier not in TIERS or (place['room_kind'] == 'sofa' and tier != 'basic'):
        raise StaybnbError('INVALID_TIER', 'A sofa bed can only be furnished Basic.' if place['room_kind'] == 'sofa' else 'Pick a furnishing.', 400)
    if cleaning not in ('diy', 'cleaner', 'cohost'):
        raise StaybnbError('INVALID_CLEANING', 'Pick who cleans.', 400)
    permission = listing['permission'] if listing else ('owner' if place['kind'] == 'home' else 'none')
    if place['kind'] == 'rental' and permission != 'approved' and not without_permission:
        raise StaybnbError('NEEDS_CONFIRM', "Your lease doesn't allow short stays. If your landlord finds out, you could be evicted.", 409)
    market = market_price(place, tier)
    price = _check_price(price if price is not None else market, market)
    cost = Decimal(TIERS[tier]['cost'])
    have = BalanceService.get_current_balance(uid)
    if have < cost:
        raise StaybnbError('INSUFFICIENT_FUNDS', f"Furnishing costs ${cost:,.0f}. You're ${cost - have:,.0f} short.", 400,
                           {'short': float(cost - have)})
    BalanceService.subtract_balance(uid, cost, f"Staybnb: furnishing the room ({TIERS[tier]['label']})", category='staybnb')
    week = _clock_week(uid)
    fields = {'tier': tier, 'furnish_cost': float(cost), 'price': price, 'cleaning': cleaning, 'parties': bool(parties),
              'min_nights': max(1, min(3, int(min_nights or 1))), 'status': 'listed', 'listed_week': week,
              'room_kind': place['room_kind']}
    try:
        if listing:
            _update(listing, **fields)
        else:
            supabase.table('staybnb_listings').insert({**_blank(uid, place, week), **fields}).execute()
    except Exception:
        BalanceService.add_balance(uid, cost, 'Staybnb: furnishing refunded', category='staybnb')
        raise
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
        upd['min_nights'] = max(1, min(3, int(fields['min_nights'])))
    if fields.get('status') in ('listed', 'paused'):
        upd['status'] = fields['status']
    if upd:
        _update(listing, **upd)
    return state(uid)


def ask_permission(uid):
    uid = str(uid)
    listing, place = current(uid)
    if not place or place['kind'] != 'rental':
        raise StaybnbError('NOT_RENTER', 'You own your home: no landlord to ask.', 400)
    week = _clock_week(uid)
    if listing is None:
        supabase.table('staybnb_listings').insert(_blank(uid, place, week)).execute()
        listing = _listing(uid)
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
    _update(listing, permission='pending', permission_asked_week=week)
    return state(uid)


def close(uid, listing=None, reason='closed', week=None):
    """
    End a listing: upcoming stays are cancelled and the furniture is sold at 30%.
    reason: 'closed' (you did it), 'moved' (you no longer live there), 'evicted', 'new_life'.
    """
    uid = str(uid)
    listing = listing or _listing(uid)
    if not listing or listing['status'] == 'closed':
        return None
    for s in _stays(listing['id'], status=LIVE):
        supabase.table('staybnb_stays').update({'status': 'cancelled_host'}).eq('id', s['id']).execute()
    _drop_guest_questions(uid)
    resale = _money(Decimal(str(listing.get('furnish_cost') or 0)) * FURNITURE_RESALE)
    if resale > 0 and reason != 'new_life':
        BalanceService.add_balance(uid, resale, 'Staybnb: sold the furniture', category='staybnb')
    fields = {'status': 'closed', 'closed_at': _now()}
    if reason == 'evicted':
        fields['references_until_week'] = int(week or _clock_week(uid)) + REFERENCES_WEEKS
    _update(listing, **fields)
    return float(resale)


def _drop_guest_questions(uid):
    """Guest questions still open when the listing ends: held ones go, shown ones are closed unanswered."""
    rows = supabase.table('cast_messages').select('id, held').eq('user_id', str(uid)).eq('character', 'staybnb') \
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
    """A new life: the listing goes, and so does an old eviction (the clock starts again)."""
    for l in supabase.table('staybnb_listings').select('*').eq('user_id', str(uid)).neq('status', 'closed').execute().data or []:
        close(uid, l, reason='new_life')
    supabase.table('staybnb_listings').update({'references_until_week': None}).eq('user_id', str(uid)).execute()


def rent_blocked(uid, monthly_rent):
    """After an eviction, landlords want references for a while: the dearer rentals say no. A message, or None."""
    uid = str(uid)
    rows = supabase.table('staybnb_listings').select('references_until_week').eq('user_id', uid) \
        .not_.is_('references_until_week', 'null').execute().data or []
    until = max((int(r['references_until_week']) for r in rows), default=0)
    if not until or _clock_week(uid) >= until:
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
            _landlord_choice(uid, 'quiet')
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


def settle_week(uid, week):
    """
    The week you just played: pay its nights, charge cleaning and supplies, review checkouts.
    Returns the receipt line {'label', 'detail', 'amount', 'sanity', 'nights', ...} or None (no listing).
    """
    uid, week = str(uid), int(week)
    listing, place = current(uid)
    if not listing or listing['status'] == 'draft':
        return None
    done = supabase.table('staybnb_weeks').select('*').eq('listing_id', listing['id']).eq('week', week).limit(1).execute().data
    if done:
        return _line(done[0], listing)
    _expire_texts(uid, week)
    tier = TIERS[listing['tier']]
    lo, hi = week * 7, week * 7 + 7
    rng = random.Random(f'{uid}:{week}:settle:staybnb')
    revenue = cost = Decimal('0')
    nights = turnovers = 0
    reviews, sanity, late_rush = [], 0, False
    recent = None                 # the listing's past review texts, fetched at the first checkout
    for s in _stays(listing['id'], from_week=week - 3, to_week=week):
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
        last = max(_nights(s))
        if last >= hi:   # still here next week
            supabase.table('staybnb_stays').update({'status': 'staying'}).eq('id', s['id']).execute()
            continue
        # Checkout this week: settle the texts' money, clean, review.
        turnovers += 1
        late_rush = late_rush or bool(eff.get('late_out'))
        refund = eff.get('refund')
        if refund == 'rest':
            refund = max(0, int(s['nights']) - 1)
        revenue += _money(eff.get('extra') or 0) - price * int(refund or 0)
        cost += _money(eff.get('cost') or 0)
        stars = tier['review'] + (0.1 if listing['cleaning'] != 'diy' else 0) + float(eff.get('stars') or 0) + rng.uniform(-0.4, 0.4)
        stars = round(max(1.0, min(SOFA_RATING_CAP if listing['room_kind'] == 'sofa' else 5.0, stars)), 1)
        reviews.append(stars)
        if recent is None:
            recent = _recent_reviews(listing['id'], week)
        said = _review_text(stars, rng, recent)
        recent.append(said)
        supabase.table('staybnb_stays').update({
            'status': 'completed', 'review_stars': stars, 'review_text': said,
        }).eq('id', s['id']).execute()
    revenue = max(Decimal('0'), revenue)
    fee = _money(revenue * PLATFORM_FEE)
    cohost = _money(revenue * COHOST_CUT) if listing['cleaning'] == 'cohost' else Decimal('0')
    cleaning = _money(turnovers * tier['cleaner']) if listing['cleaning'] == 'cleaner' else Decimal('0')
    supplies = _money(nights * tier['supplies'])
    net = _money(revenue - fee - cohost - cleaning - supplies - cost)
    if listing['cleaning'] == 'diy' and turnovers:
        per = SOFA_DIY_SANITY if listing['room_kind'] == 'sofa' else DIY_SANITY
        sanity += max(DIY_CAP, per * turnovers - (1 if late_rush else 0))
    sanity += sum(1 for r in reviews if r >= 5.0) - 2 * sum(1 for r in reviews if r <= 3.5)

    row = {'listing_id': listing['id'], 'user_id': uid, 'week': week, 'nights': nights, 'revenue': float(revenue),
           'fee': float(fee), 'cohost': float(cohost), 'cleaning': float(cleaning + cost), 'supplies': float(supplies),
           'damage': 0, 'net': float(net), 'sanity': sanity, 'reviews': reviews}
    supabase.table('staybnb_weeks').insert(row).execute()
    if net > 0:
        BalanceService.add_balance(uid, net, 'Staybnb: this week', category='staybnb')
    elif net < 0:
        take = min(-net, BalanceService.get_current_balance(uid))
        if take > 0:
            BalanceService.subtract_balance(uid, take, 'Staybnb: this week', category='staybnb')
    if sanity:
        try:
            supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': int(sanity)}).execute()
        except Exception as e:
            logger.warning(f'Staybnb sanity for {uid} failed: {e}')
    return _line(row, listing)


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
    this week's guest texts. Returns {'bookings', 'booked', 'event'} for the receipt, or None.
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
    for s in _stays(listing['id'], from_week=week + 1, to_week=week + 3, status=('upcoming',)):
        late = int(s['start_week']) == week + 1
        if rng.random() < (LATE_CANCEL if late else EARLY_CANCEL):
            fee = float(_money(Decimal(str(s['price'])) * Decimal('0.5'))) if late else 0
            supabase.table('staybnb_stays').update({'status': 'cancelled_guest', 'cancel_fee': fee}).eq('id', s['id']).execute()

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
    _send_texts(uid, listing, week, rng)
    if made:
        _booking_news(uid, made, booked, week)
    return {'bookings': len(made), 'booked': round(booked, 2), 'event': event}


def _when(stay):
    d = L.DAYS[int(stay['start_day'])]
    n = int(stay['nights'])
    return f"arrives {d}, {n} night{'s' if n != 1 else ''}"


def _send_texts(uid, listing, week, rng):
    """Up to two guest texts about next week's guests (the co-host answers them for you)."""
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
                   and ('no_parties' not in t[3] or not listing.get('parties'))]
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
            apply_reply(uid, {'week': week}, dict(a, fx=dict(a['fx'], stay=s['id'], guest=g.get('name'))), auto=True)
            cast.send(uid, 'staybnb', f"🤝 Your co-host handled it.\n{head}: \"{body}\"\nCo-host: \"{a['label']}\"", week=week)
            continue
        opts = [{'id': 'ab'[i], 'label': r['label'], 'response': r['response'], 'rel': 0, 'sanity': r['sanity'], 'cash': 0,
                 'fx': dict(r['fx'], stay=s['id'], guest=g.get('name'))} for i, r in enumerate(replies)]
        cast.send(uid, 'staybnb', f"{head}\n{body}", week=week, replies=opts,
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
    """A reply to a Staybnb guest or the landlord (cast.reply calls this). Returns nothing."""
    from app.game import cast
    uid = str(uid)
    fx = dict(option.get('fx') or {})
    if 'landlord' in fx:
        _landlord_choice(uid, fx['landlord'])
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
    extend = fx.pop('extend', None)
    if extend:
        _extend(uid, stay, int(extend['nights']), float(extend['pct']))
    if fx.pop('boost', False):
        listing = _listing(uid)
        if listing:
            _update(listing, boost_until_week=_clock_week(uid) + 2)
    effects = {k: v for k, v in fx.items() if k in ('stars', 'extra', 'cost', 'refund', 'noise', 'late_out')}
    if effects:
        if effects.get('refund') == 'rest':
            effects['refund'] = max(0, int(stay['nights']) - 1)
        _add_effects(stay_id, effects)
    if auto:
        return
    if say:
        cast.send(uid, 'staybnb', f"{guest}: {say}", week=msg.get('week'))
    if lesson:
        cast.send(uid, 'staybnb', f"💡 Staybnb tip: {lesson}", week=msg.get('week'))


def _extend(uid, stay, nights, pct):
    """The guest stays longer: a new stay straight after this one, as far as the calendar is free."""
    listing = _listing(uid)
    if not listing:
        return
    start = max(_nights(stay)) + 1
    taken = {n for s in _stays(listing['id'], from_week=int(stay['start_week']) - 1, status=LIVE) for n in _nights(s)}
    fit = 0
    while fit < nights and (start + fit) not in taken:
        fit += 1
    if not fit:
        return
    supabase.table('staybnb_stays').insert({
        'listing_id': listing['id'], 'user_id': str(uid), 'guest': stay.get('guest'), 'start_week': start // 7,
        'start_day': start % 7, 'nights': fit, 'price': float(_money(Decimal(str(stay['price'])) * Decimal(str(pct)))),
        'booked_week': _clock_week(uid), 'status': 'upcoming', 'text_effects': {}, 'cancel_fee': 0,
        'review_stars': None, 'review_text': None, 'created_at': _now(),
    }).execute()


# --- the landlord ---------------------------------------------------------------------------

def _landlord_say(uid, body, week=None, replies=None):
    from app.game import cast
    cast.send(uid, 'landlord', body, week=week, replies=replies, push_due_at=datetime.now(timezone.utc) + cast.PUSH_DELAY)


def _landlord_answers(uid, listing, place, rng):
    odds = APPROVAL_ODDS.get(place['property_type'], PREMIUM_ODDS) * (0.5 if listing.get('ask_halved') else 1)
    week = _clock_week(uid)
    if rng.random() < odds:
        fee = _money(Decimal(str(place['monthly'])) * HOSTING_FEE)
        _update(listing, permission='approved', permission_rent_uplift=float(fee), ask_halved=False,
                **({'status': 'listed'} if listing['status'] == 'paused' and listing.get('strikes') else {}))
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
                 'fx': dict(r['fx'])} for i, r in enumerate(L.LANDLORD_WARNING_REPLIES)]
        _landlord_say(uid, L.LANDLORD['warning'], week=week, replies=opts)
        return 'warning'
    moving = week + EVICTION_WEEKS
    for s in _stays(listing['id'], status=LIVE):
        if min(_nights(s)) >= (week + 1) * 7:   # stays that haven't started: cancelled, with the automated review
            supabase.table('staybnb_stays').update({'status': 'cancelled_host', 'review_stars': HOST_CANCEL_STARS,
                                                    'review_text': L.HOST_CANCELLED}).eq('id', s['id']).execute()
    _update(listing, strikes=2, status='frozen', eviction_week=moving)
    _landlord_say(uid, L.LANDLORD['eviction'].format(week=moving), week=week)
    cast.send(uid, 'staybnb', '🧊 Your listing is frozen: your landlord has given you notice. Upcoming guests were cancelled.', week=week)
    return 'eviction'


def _landlord_choice(uid, choice):
    """Your answer to the landlord's warning (or no answer, which counts as 'quiet')."""
    listing = _listing(uid)
    if not listing or listing['status'] in ('frozen', 'closed'):
        return
    if choice == 'stop':
        close(uid, listing)
        _landlord_say(uid, L.LANDLORD['warning_stop'])
    elif choice == 'ask':
        _update(listing, permission='pending', permission_asked_week=_clock_week(uid), ask_halved=True, status='paused')
        _landlord_say(uid, L.LANDLORD['warning_ask'])
    else:
        _update(listing, quiet_doubling=True)


def _evict(uid, listing, week):
    """Moving day: the lease ends, roommates leave, and the eviction goes on your record."""
    from app.game import cast, roommates
    if listing.get('player_rental_id'):
        supabase.table('player_rentals').update({'is_active': False, 'ended_at': _now()}) \
            .eq('id', listing['player_rental_id']).eq('player_id', uid).execute()
    roommates.end_all_for(uid)
    close(uid, listing, reason='evicted', week=week)
    prof = supabase.table('profiles').select('credit_score').eq('user_id', uid).limit(1).execute().data
    if prof:
        score = max(300, min(850, int(prof[0].get('credit_score') or 650) + EVICTION_CREDIT))
        supabase.table('profiles').update({'credit_score': score}).eq('user_id', uid).execute()
    _landlord_say(uid, L.LANDLORD['keys'], week=week)
    cast.send(uid, 'staybnb', "📦 You've been evicted. You're back at your parents' for now. "
                              f"Credit score {EVICTION_CREDIT}, and landlords will want references for {REFERENCES_WEEKS} weeks.", week=week)


# --- payday ---------------------------------------------------------------------------------

def month(uid, summ, week):
    """Payday: the landlord's hosting fee and the month's statement (notes on the month receipt)."""
    uid, week = str(uid), int(week)
    listing, place = current(uid)
    if listing and listing['permission'] == 'approved' and place and place['kind'] == 'rental' and listing['status'] in OPEN:
        fee = _money(listing.get('permission_rent_uplift') or 0)
        if fee > 0:
            if BalanceService.get_current_balance(uid) >= fee:
                BalanceService.subtract_balance(uid, fee, 'Staybnb hosting fee (landlord)', category='rent')
                summ.debit(fee, 'Staybnb hosting fee', note='10% of the rent, for hosting')
            else:
                summ.missed(fee, 'Missed Staybnb hosting fee', f'⚠️ Missed the Staybnb hosting fee (${fee:,.2f})')
    if not listing:
        return
    rows = [r for r in supabase.table('staybnb_weeks').select('*').eq('listing_id', listing['id'])
            .gte('week', week - 3).lte('week', week).execute().data or []]
    if not rows:
        return
    nights = sum(int(r['nights']) for r in rows)
    revenue = sum(Decimal(str(r['revenue'])) for r in rows)
    profit = sum(Decimal(str(r['net'])) for r in rows) - (_money(listing.get('permission_rent_uplift') or 0)
                                                        if listing['permission'] == 'approved' else 0)
    occ = round(nights / (7 * len(rows)) * 100)
    roommate = place['room_value'] if place else 0
    summ.note('🛏️ Staybnb this month', f"{nights} nights · {occ}% booked · ${revenue:,.0f} in · ${profit:,.0f} profit "
                                       f"(a roommate would pay ~${roommate:,.0f})")


# --- what the app shows ---------------------------------------------------------------------

def state(uid):
    uid = str(uid)
    listing, place = current(uid)
    week = _clock_week(uid)
    _, why = place_of(uid) if not place else (None, None)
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
    elif not listing or listing['status'] == 'draft':
        free = _free_rooms(uid, place)
        out['eligible'] = free >= 1
        if free < 1:
            out.update(reason='Every spare room is taken or promised to a roommate.', reason_code='NO_FREE_ROOM')
    if place and place['kind'] == 'rental':
        l = listing or {}
        asked = l.get('permission_asked_week')
        wait = max(0, ASK_COOLDOWN - (week - int(asked))) if l.get('permission') == 'refused' and asked is not None else 0
        out['permission'] = {
            'state': l.get('permission') or 'none', 'weeks_until_ask': wait,
            'can_ask': (l.get('permission') or 'none') in ('none', 'refused') and wait == 0,
            'fee_monthly': float(_money(Decimal(str(place['monthly'])) * HOSTING_FEE)),
            'strikes': int(l.get('strikes') or 0), 'eviction_week': l.get('eviction_week'),
        }
    if not listing or listing['status'] == 'draft':
        return out

    stars, count = rating(listing['id'])
    market = market_price(place, listing['tier'])
    ctx = demand_context(uid, listing, place, week, stars=stars)
    stays = _stays(listing['id'], from_week=week - 7, to_week=week + 4)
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
    rows = supabase.table('staybnb_weeks').select('*').eq('listing_id', listing['id']).gte('week', week - 4).execute().data or []
    month_start = ((week - 1) // 4) * 4 + 1
    this_month = [r for r in rows if int(r['week']) >= month_start]
    reviews = sorted([s for s in _stays(listing['id'], from_week=week - 30) if s.get('review_stars') is not None],
                     key=lambda s: (int(s['start_week']), int(s['start_day'])), reverse=True)[:5]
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
        'month': {'nights': sum(int(r['nights']) for r in this_month), 'revenue': sum(float(r['revenue']) for r in this_month),
                  'profit': round(sum(float(r['net']) for r in this_month), 2), 'weeks': len(this_month),
                  'occupancy': round(sum(int(r['nights']) for r in this_month) / (7 * len(this_month)) * 100) if this_month else None},
        'last_week': ({k: last[k] for k in ('week', 'nights', 'revenue', 'fee', 'cohost', 'cleaning', 'supplies', 'net', 'sanity')}
                      if last else None),
        'recent_reviews': [{'stars': float(s['review_stars']), 'text': s.get('review_text'), 'guest': (s.get('guest') or {}).get('name')}
                           for s in reviews],
    }
    return out
