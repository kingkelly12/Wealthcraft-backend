"""
Roommate co-op: a real friend moves into your rental.

* The leaseholder (who rents the place) invites people they follow: one roommate per
  spare bedroom (bedrooms minus the leaseholder's own, at most MAX_ROOMMATES).
* The invitee accepts only if they don't rent a place of their own or live in a home they own.
  Moving out of it keeps the invites they've received, so they can go back and accept.
* The rent splits evenly between everyone who lives there (the leaseholder, their
  roommates, and a partner who moved in): each roommate's rent_share is 1/people,
  recalculated whenever someone moves in or out (_rebalance).
* On each of the roommate's game months, they pay rent_share of the rent to
  the leaseholder (monthly_loan_deductions._roommate_rent). The leaseholder
  still pays the landlord the full rent.
* Either side can leave; moving out or starting a new life ends it too. Whoever didn't make the
  change is always told (_tell), and a message that fails never undoes or blocks the change.
* Moving in with a partner (app/game/story.py): a roommate in someone else's place moves out; a
  leaseholder's roommates stay and the rent splits one more way, until the leaseholder asks them
  to leave (four weeks' notice, then the "Your Roommate Moves Out" event ends it). The partner
  shares the leaseholder's room, so it doesn't take a spare bedroom.
"""
import logging
from datetime import datetime, timezone


from app import supabase
from app.utils import after_reply
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

MAX_ROOMMATES = 7   # a house of eight, however many bedrooms the castle has


class RoommateError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _now():
    return datetime.now(timezone.utc).isoformat()


def _is_duplicate(e):
    return '23505' in str(e) or 'duplicate' in str(e).lower()


def _active_rental(uid):
    res = supabase.table('player_rentals').select('*, rental_properties(*)').eq('player_id', str(uid)).eq('is_active', True).limit(1).execute()
    return res.data[0] if res.data else None


def _usernames(ids):
    ids = [str(i) for i in ids if i]
    if not ids:
        return {}
    rows = supabase.table('profiles').select('user_id, username, profile_picture_url').in_('user_id', ids).execute().data or []
    return {r['user_id']: r for r in rows}


def spare_rooms(rental):
    """Roommates a rental has room for: one per bedroom beyond the leaseholder's own. Studios and
    one-beds still take one (the sofa bed, the box room, a curtain across the lounge)."""
    if not rental:
        return 0
    beds = (rental.get('rental_properties') or {}).get('bedrooms')
    return max(1, min(MAX_ROOMMATES, int(beds if beds is not None else 1) - 1))


def _on_staybnb(uid):
    """A room on Staybnb (app/game/staybnb.py) isn't free for a roommate: 0 or 1."""
    try:
        from app.game import staybnb
        return staybnb.rooms_taken(uid)
    except Exception as e:
        logger.warning(f'Staybnb room check for {uid} failed: {e}')
        return 0


def housemates(holder):
    """The leaseholder's active arrangements (one per roommate)."""
    return supabase.table('roommates').select('*').eq('leaseholder_id', str(holder)).eq('status', 'active') \
        .order('accepted_at').execute().data or []


def _cohabiting(holder):
    from app.game import story
    return bool((story.load(str(holder))[0].get('partner') or {}).get('cohabiting'))


def _share(holder, roommates_count, partner=None):
    """Everyone's even share of the rent: the leaseholder, a partner who lives there, and the roommates."""
    partner = _cohabiting(holder) if partner is None else partner
    return round(1 / (1 + (1 if partner else 0) + max(1, roommates_count)), 3)


def _rebalance(holder, partner=None):
    """Someone moved in or out: every roommate's share goes back to an even split. Returns the share."""
    rows = housemates(holder)
    if not rows:
        return None
    share = _share(holder, len(rows), partner)
    for r in rows:
        if abs(float(r.get('rent_share') or 0) - share) > 0.0005:
            supabase.table('roommates').update({'rent_share': share}).eq('id', r['id']).execute()
    return share


def _split_text(share):
    n = round(1 / share) if share else 2
    words = {3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}
    return '50/50' if n == 2 else f'{words.get(n, n)} ways'


def active_for(uid):
    """The active arrangement this player is part of (either side), or None. A leaseholder with
    several roommates gets the first; use housemates() for all of them."""
    uid = str(uid)
    for col in ('leaseholder_id', 'roommate_id'):
        res = supabase.table('roommates').select('*').eq(col, uid).eq('status', 'active').limit(1).execute()
        if res.data:
            return res.data[0]
    return None


def roommate_name(uid):
    """Display name of your real roommate, for cards that mention them."""
    arr = active_for(uid)
    if not arr:
        return None
    other = arr['roommate_id'] if str(arr['leaseholder_id']) == str(uid) else arr['leaseholder_id']
    return _usernames([other]).get(str(other), {}).get('username')


def _rental_view(rental):
    if not rental:
        return None
    prop = rental.get('rental_properties') or {}
    return {'id': rental['id'], 'name': prop.get('name') or 'Your place', 'monthly_rent': float(rental.get('monthly_rent') or 0)}


def state(uid):
    from app.game.life import avatars_for
    uid = str(uid)
    rows, my_rental = parallel(
        lambda: supabase.table('roommates').select('*').in_('status', ['active', 'pending'])
        .or_(f'leaseholder_id.eq.{uid},roommate_id.eq.{uid}').order('accepted_at').execute().data or [],
        lambda: _active_rental(uid))
    pending = [r for r in rows if r['status'] == 'pending']
    living = [r for r in rows if r['status'] == 'active']
    # A leaseholder can live with several people: one per spare bedroom.
    mine = [r for r in living if str(r['leaseholder_id']) == uid]
    arr = next(iter(mine or living), None)
    guest = bool(arr and str(arr['roommate_id']) == uid)
    hosting = bool(my_rental and not guest)     # could have (more) roommates of your own
    received = [r for r in pending if str(r['roommate_id']) == uid]
    people_ids = {i for r in rows for i in (r['leaseholder_id'], r['roommate_id'])} - {uid}
    names, avatars, their_rental, on_staybnb, partner, splits = parallel(
        lambda: _usernames(people_ids), lambda: avatars_for(list(people_ids)),
        lambda: _active_rental(arr['leaseholder_id']) if guest else my_rental,
        lambda: _on_staybnb(uid) if hosting else 0, lambda: _cohabiting(uid) if hosting else False,
        lambda: parallel(*[(lambda h=r['leaseholder_id']: _split_text(_share(h, len(housemates(h)) + 1))) for r in received]))

    def person(pid):
        p = names.get(str(pid), {})
        return {'user_id': str(pid), 'username': p.get('username', 'Someone'), 'profile_picture_url': p.get('profile_picture_url'),
                'avatar': (avatars.get(str(pid)) or {}).get('avatar')}

    active = None
    if arr:
        is_leaseholder = str(arr['leaseholder_id']) == uid
        other = arr['roommate_id'] if is_leaseholder else arr['leaseholder_id']
        view = _rental_view(their_rental)
        active = {
            'id': arr['id'], 'role': 'leaseholder' if is_leaseholder else 'roommate', 'with': person(other),
            'rental': view, 'rent_share': float(arr['rent_share']),
            'share_amount': round((view or {}).get('monthly_rent', 0) * float(arr['rent_share']), 2),
        }
    rooms = max(0, spare_rooms(my_rental) - on_staybnb) if hosting else 0
    my_view = _rental_view(my_rental)
    living_with = [{
        'id': r['id'], 'with': person(r['roommate_id']), 'rent_share': float(r['rent_share']),
        'share_amount': round((my_view or {}).get('monthly_rent', 0) * float(r['rent_share']), 2),
    } for r in mine]
    sent = [r for r in pending if str(r['leaseholder_id']) == uid]
    return {
        'active': active,
        'invites_received': [{'id': r['id'], 'from': person(r['leaseholder_id']), 'split': split}
                             for r, split in zip(received, splits)],
        'invites_sent': [{'id': r['id'], 'to': person(r['roommate_id'])} for r in sent],
        # Everyone who lives at your place (you hold the lease).
        'roommates': living_with,
        'rental': my_view,
        'spare_rooms': rooms,
        'rooms_free': max(0, rooms - len(mine) - len(sent)),
        'can_invite': rooms - len(mine) - len(sent) > 0,
        # How the rent would split with one more roommate ("50/50", "three ways"), for the invite copy.
        'next_split': _split_text(_share(uid, len(mine) + len(sent) + 1, partner)) if rooms - len(mine) - len(sent) > 0 else None,
    }


def invite(uid, target):
    uid, target = str(uid), str(target or '')
    if not target or target == uid:
        raise RoommateError('INVALID_TARGET', 'Pick a friend to invite.', 400)
    rental = _active_rental(uid)
    if not rental:
        raise RoommateError('NO_RENTAL', 'Rent a place first. Then you can invite a roommate.', 409)
    if supabase.table('roommates').select('id').eq('roommate_id', uid).eq('status', 'active').limit(1).execute().data:
        raise RoommateError('ALREADY_ROOMMATES', "You live at someone else's place.", 409)
    follows = supabase.table('user_follows').select('id').eq('follower_id', uid).eq('following_id', target).limit(1).execute()
    if not follows.data:
        raise RoommateError('NOT_FOLLOWING', 'You can only invite people you follow.', 403)
    if active_for(target):
        raise RoommateError('TARGET_TAKEN', 'They already live with someone.', 409)
    existing = supabase.table('roommates').select('id').eq('leaseholder_id', uid).eq('roommate_id', target).eq('status', 'pending').limit(1).execute()
    if existing.data:
        raise RoommateError('ALREADY_INVITED', 'You already invited them.', 409)
    rooms = spare_rooms(rental) - _on_staybnb(uid)
    if rooms <= 0:
        raise RoommateError('NO_SPARE_ROOM', 'Your place has no room for a roommate.' if not _on_staybnb(uid)
                            else 'Your spare room is on Staybnb. Close the listing to take a roommate.', 409)
    waiting = supabase.table('roommates').select('id').eq('leaseholder_id', uid).eq('status', 'pending').execute().data or []
    if len(housemates(uid)) + len(waiting) >= rooms:
        raise RoommateError('HOUSE_FULL', f"Every spare bedroom is taken or promised ({rooms}). Wait for an answer, or cancel an invite.", 409)

    share = _share(uid, len(housemates(uid)) + 1)
    try:
        row = supabase.table('roommates').insert({
            'leaseholder_id': uid, 'roommate_id': target, 'rental_id': rental['id'], 'status': 'pending', 'rent_share': share,
        }).execute().data[0]
    except Exception as e:  # unique index: a double tap sent it twice
        if _is_duplicate(e):
            raise RoommateError('ALREADY_INVITED', 'You already invited them.', 409)
        raise

    me = _usernames([uid]).get(uid, {}).get('username', 'A friend')
    place = _rental_view(rental)
    _tell(target, f'🏠 {me} wants you as a roommate',
          f"Move into {place['name']} and split the ${place['monthly_rent']:,.0f}/mo rent {_split_text(share)}. Answer in Squad.", about=uid)
    return row


def _pending_for(arr_id, uid, side):
    res = supabase.table('roommates').select('*').eq('id', arr_id).eq(side, str(uid)).eq('status', 'pending').limit(1).execute()
    if not res.data:
        raise RoommateError('NOT_FOUND', 'That invite is gone.', 404)
    return res.data[0]


def accept(uid, arr_id):
    uid = str(uid)
    arr = _pending_for(arr_id, uid, 'roommate_id')
    holder = str(arr['leaseholder_id'])
    if _active_rental(uid):
        raise RoommateError('MOVE_OUT_FIRST', 'You rent your own place. Move out first, then accept.', 409)
    if supabase.table('player_homes').select('id').eq('player_id', uid).eq('is_active', True).eq('lives_in', True).limit(1).execute().data:
        # They'd pay for both: their own home's bills and a share of this place.
        raise RoommateError('MOVE_OUT_FIRST', 'You live in a home you own. Let it out first, then accept.', 409)
    if active_for(uid) or supabase.table('roommates').select('id').eq('roommate_id', holder).eq('status', 'active').limit(1).execute().data:
        raise RoommateError('TAKEN', 'One of you already lives with someone else.', 409)
    rental = _active_rental(holder)
    if not rental:
        supabase.table('roommates').update({'status': 'ended', 'ended_at': _now()}).eq('id', arr_id).execute()
        raise RoommateError('PLACE_GONE', 'They moved out of that place.', 409)
    rooms = spare_rooms(rental) - _on_staybnb(holder)
    if len(housemates(holder)) >= rooms:
        supabase.table('roommates').update({'status': 'declined', 'ended_at': _now()}).eq('id', arr_id).execute()
        raise RoommateError('HOUSE_FULL', 'Every spare bedroom there is taken now.', 409)
    try:
        done = supabase.table('roommates').update({'status': 'active', 'accepted_at': _now()}) \
            .eq('id', arr_id).eq('status', 'pending').execute()
    except Exception as e:  # unique index: you moved in somewhere else first
        if _is_duplicate(e):
            raise RoommateError('TAKEN', 'You already live with someone else.', 409)
        raise
    if not done.data:
        raise RoommateError('NOT_FOUND', 'That invite is gone.', 404)
    if len(housemates(holder)) > rooms:
        # Someone else took the last room between the check above and now: step back out, keep the invite.
        supabase.table('roommates').update({'status': 'pending', 'accepted_at': None}).eq('id', arr_id).eq('status', 'active').execute()
        raise RoommateError('JUST_TAKEN', 'Someone else was moving in at the same moment. Try again.', 409)
    try:
        _settle_in(uid, holder, rooms)
    except Exception as e:  # you live there now: tidying up mustn't say otherwise
        logger.exception(f'Tidying up after {uid} moved in with {holder} failed: {e}')
    from app.game import staybnb
    staybnb.after_move(uid)
    return state(uid)


def _settle_in(uid, holder, rooms):
    """After someone moves in: invites that no longer make sense lapse, the rent re-splits, and everyone hears."""
    me, host = _name(uid), _name(holder)
    # Your other invites no longer make sense: you live somewhere now.
    for r in _lapse('roommate_id', uid):
        _tell(r['leaseholder_id'], f"🏠 {me} can't move in", f'{me} moved in with someone else.', about=uid, push=False)
    mates = housemates(holder)
    # The house is full: the rest of the leaseholder's invites lapse.
    if len(mates) >= rooms:
        for r in _lapse('leaseholder_id', holder):
            _tell(r['roommate_id'], f"🏠 {host}'s place is full", 'Someone else took the last room, so your invite is off.', about=holder, push=False)
    split = _split_text(_rebalance(holder) or 0.5)
    _tell(holder, f'🔑 {me} moved in', f'You have a new roommate. The rent now splits {split}.', about=uid)
    for r in mates:
        if str(r['roommate_id']) != uid:
            _tell(r['roommate_id'], f'🔑 {me} moved in', f'One more person at home: the rent now splits {split}.', about=uid, push=False)


def _lapse(col, uid, status='declined'):
    """Close every unanswered invite to ('roommate_id') or from ('leaseholder_id') a player. Returns them."""
    return supabase.table('roommates').update({'status': status, 'ended_at': _now()}) \
        .eq(col, str(uid)).eq('status', 'pending').execute().data or []


def decline(uid, arr_id):
    uid = str(uid)
    res = supabase.table('roommates').update({'status': 'declined', 'ended_at': _now()}) \
        .eq('id', arr_id).eq('status', 'pending').or_(f'leaseholder_id.eq.{uid},roommate_id.eq.{uid}').execute()
    if not res.data:
        raise RoommateError('NOT_FOUND', 'That invite is gone.', 404)
    arr, me = res.data[0], _name(uid)
    if str(arr['leaseholder_id']) == uid:
        _tell(arr['roommate_id'], f'🏠 {me} took back their invite', "You're not moving in after all.", about=uid, push=False)
    else:
        _tell(arr['leaseholder_id'], f'🏠 {me} said no thanks', "They won't be moving in. The room is free for someone else.", about=uid)
    return state(uid)


def leave(uid, arr_id=None):
    """A roommate moves out, or the leaseholder ends one arrangement (arr_id) or, with one roommate, theirs."""
    uid = str(uid)
    if arr_id:
        rows = supabase.table('roommates').select('*').eq('id', arr_id).eq('status', 'active') \
            .or_(f'leaseholder_id.eq.{uid},roommate_id.eq.{uid}').limit(1).execute().data
        arr = rows[0] if rows else None
    else:
        arr = active_for(uid)
    if not arr:
        raise RoommateError('NOT_FOUND', "You don't have a roommate.", 404)
    _moved_out(arr, asked=str(arr['leaseholder_id']) == uid)
    return state(uid)


def end(arr_id):
    """True if this call ended it (False: it was already over, so whoever ended it did the telling)."""
    return bool(supabase.table('roommates').update({'status': 'ended', 'ended_at': _now()})
                .eq('id', arr_id).eq('status', 'active').execute().data)


def _moved_out(arr, asked=False, why=''):
    """
    One roommate leaves a place that carries on: the rent re-splits between whoever is left, and
    they hear about it. `asked`: the leaseholder asked them to go, so it's the roommate who's told.
    """
    if not end(arr['id']):
        return
    mate, holder = str(arr['roommate_id']), str(arr['leaseholder_id'])
    who = _name(mate)
    left, rent = [], ''
    try:
        share = _rebalance(holder)
        left = housemates(holder)
        rent = f'The rent now splits {_split_text(share)}.' if share else 'The rent is all yours again.'
    except Exception as e:  # they've moved out either way
        logger.exception(f'Splitting the rent again at {holder} failed: {e}')
    if asked:
        _tell(mate, f'🏠 {_name(holder)} asked you to move out',
              "You don't live there any more. Find a new home on the Rentals screen.", about=holder)
    else:
        _tell(holder, f'🏠 {who} moved out', f'{why} {rent}'.strip() or 'Their room is free.', about=mate)
    for r in left:
        _tell(r['roommate_id'], f'🏠 {who} moved out', f'One less person at home. {rent}', about=mate, push=False)


def lease_ended(arr):
    """The leaseholder gave up the place, so this roommate has nowhere to live: end it and tell them."""
    if end(arr['id']):
        holder = arr['leaseholder_id']
        _tell(arr['roommate_id'], '🏠 You need a new place',
              f'{_name(holder)} left the place you shared. Find a new home on the Rentals screen.', about=holder)


def _push(uid, title, message):
    from app.services.push_notification_service import ExpoPushService
    ExpoPushService.send_notification_to_user(supabase, uid, title, message, notification_type='social', data={'screen': '/(tabs)/squad'})


def _tell(uid, title, message, about=None, push=True):
    """
    An entry in Notifications, and a push, for the other side of an arrangement. Never raises: what
    happened is already saved. `about` is the player it's about (their face shows on the row).
    """
    try:
        supabase.table('notifications').insert({
            'user_id': str(uid), 'type': 'social', 'title': title, 'message': message,
            'related_user_id': str(about) if about else None, 'read': False,
        }).execute()
    except Exception as e:
        logger.error(f'Roommate notification for {uid} was not saved: {e}')
    if not push:
        return
    after_reply.later('roommate_push', str(uid), title, message)     # a player may be waiting for the answer


def _name(uid):
    return _usernames([uid]).get(str(uid), {}).get('username', 'Your roommate')


def partner_moves_in(uid, partner_name):
    """
    You and your partner move in together. Returns (chips, three_way):
    * you're someone's roommate: you move out of their place (and they're told);
    * you hold the lease and have roommates: they stay, and the rent splits one more way;
    * you rent alone: Sam, the made-up roommate, moves out to make room.
    """
    uid = str(uid)
    arr = active_for(uid)
    if arr and str(arr['roommate_id']) == uid:
        holder = arr['leaseholder_id']
        _moved_out(arr, why=f'{_name(uid)} moved in with their partner.')
        return [{'area': 'home', 'text': f"📦 You moved out of {_name(holder)}'s place", 'tone': 'neutral'}], False
    if arr:
        share = _rebalance(uid, partner=True)
        mates = [r['roommate_id'] for r in housemates(uid)]
        ways = _split_text(share)
        for mate in mates:
            _tell(mate, f"🏠 {_name(uid)}'s partner moved in", f'One more person shares the place: the rent now splits {ways}.')
        who = ', '.join(_name(m) for m in mates)
        return [{'area': 'home', 'text': f'🏠 The rent now splits {ways} with {who}', 'tone': 'good'}], True
    if _active_rental(uid):
        return [{'area': 'home', 'text': '🎧 Sam moved out: "guess I\'m being replaced by love. keep the bass amp"', 'tone': 'neutral'}], False
    return [], False


def partner_moves_out(uid):
    """Your partner moved out (a breakup, a separation): the roommates' shares grow back."""
    rows = housemates(uid)
    if not rows:
        return
    before = float(rows[0].get('rent_share') or 0)
    share = _rebalance(uid, partner=False)
    if share and share > before:
        for r in rows:
            _tell(r['roommate_id'], f"🏠 {_name(uid)}'s partner moved out", f'One less person at home: the rent now splits {_split_text(share)}.')


def give_notice(uid):
    """The leaseholder asks their roommates to leave: four weeks' notice (the end comes with a follow-up event)."""
    rows = housemates(uid)
    if not rows:
        return None
    for r in rows:
        _tell(r['roommate_id'], f'🏠 {_name(uid)} needs the room back', 'You have four weeks to find a new place.')
    return ', '.join(_name(r['roommate_id']) for r in rows)


def roommate_leaves(uid):
    """The notice is up: the roommates move out of the leaseholder's place."""
    rows = housemates(uid)
    if not rows:
        return None
    for r in rows:
        end(r['id'])
        _tell(r['roommate_id'], '🏠 Moving day', f"Your time at {_name(uid)}'s place is up. Find a new home on the Rentals screen.")
    return ', '.join(_name(r['roommate_id']) for r in rows)


def end_all_for(uid, new_life=False):
    """
    The player left where they lived: whoever shared it with them is told, and the invites they sent
    are off. Invites they've received stay (accept() asks them to move out first, then come back);
    only a new life clears those too.
    """
    uid = str(uid)
    if not (supabase.table('roommates').select('id').in_('status', ['active', 'pending'])
            .or_(f'leaseholder_id.eq.{uid},roommate_id.eq.{uid}').limit(1).execute().data):
        return      # shares with nobody, no invites either way
    for arr in housemates(uid):
        lease_ended(arr)
    for arr in supabase.table('roommates').select('*').eq('roommate_id', uid).eq('status', 'active').execute().data or []:
        _moved_out(arr)
    for r in _lapse('leaseholder_id', uid, 'ended'):
        _tell(r['roommate_id'], f"🏠 {_name(uid)}'s invite is off", 'They left the place they invited you to.', about=uid, push=False)
    if new_life:
        for r in _lapse('roommate_id', uid, 'ended'):
            _tell(r['leaseholder_id'], f"🏠 {_name(uid)} can't move in", 'They started a new life.', about=uid, push=False)
