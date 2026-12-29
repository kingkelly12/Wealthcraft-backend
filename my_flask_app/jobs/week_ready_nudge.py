"""
The daily push that brings players back, sent by a cast member. Run DAILY (pg_cron).

Rules (the game's no-dark-patterns promise):
  * at most one push per player per day (player_game_clock.last_nudged_on);
  * only when a week is actually waiting to be played;
  * never between lives or after a life is over;
  * the message is about something real.

Event tease (test TEASE_TEST): the player's next week is dealt now (decks are dealt once and stored,
so this is the deck they will play) and the push teases a life event in it by title, without its
choices or costs. Tapping opens the Showroom with that card first. A fixed CONTROL_SHARE of players
keep the original "your week is ready" push to /week, so the two can be compared: every send is
logged in push_test_sends, and the push_test_results view counts weeks finished afterwards.
"""
import hashlib
import logging
import random
from datetime import date, datetime, timezone

from app import supabase
from app.game.cast import CAST, relationships
from app.game.week_service import get_week, topped_up
from app.services.push_notification_service import ExpoPushService
from app.utils.perf import every_row

logger = logging.getLogger(__name__)

TEASE_TEST = 'event_tease_v1'
CONTROL_SHARE = 0.10
BATCH = 150      # user ids per .in_() filter (the URL has a length limit)


def variant(uid: str) -> str:
    """'control' or 'tease', fixed per player for the whole test (a hash, so no table is needed)."""
    h = int(hashlib.sha256(f'{TEASE_TEST}:{uid}'.encode()).hexdigest()[:8], 16)
    return 'control' if h / 0xFFFFFFFF < CONTROL_SHARE else 'tease'


def _available_weeks(clock, today):
    last = date.fromisoformat(str(clock['bank_updated_on'])[:10])
    return topped_up(clock['banked_weeks'], (today - last).days)


def _teaser(uid, week):
    res = supabase.table('player_weeks').select('cards').eq('user_id', uid).eq('week', week).limit(1).execute().data
    cards = (res[0].get('cards') if res else None) or []
    return next((c.get('teaser') for c in cards if not c.get('chosen')), None)


def _sender(uid, rng):
    rel = relationships(uid)
    return 'bestie' if rel['bestie'] >= rel['mom'] or rng.random() < 0.5 else 'mom'


def _message(uid, week, teaser, rng):
    """The original push (the control group, and anyone with no event to tease)."""
    payday = week % 4 == 0
    if payday:
        who = 'mom'
        body = f"it's payday week, sweetie 💸 week {week} is ready. pay rent FIRST ok?"
    else:
        who = _sender(uid, rng)
        hook = f" {teaser}" if teaser else ''
        body = (f"week {week} just dropped.{hook}" if who == 'bestie'
                else f"your week {week} is ready honey.{hook} call me after ❤️")
    c = CAST[who]
    return f"{c['emoji']} {c['name']}", body


# --- the tease -----------------------------------------------------------------------------------
# Hints at the kind of week without giving away the choices, the cost or how it ends. Never alarming:
# the event is real, and it waits for them.
TEASES = {
    'bestie': {
        'opportunity': ['ok something good might be coming your way 👀 "{title}"', 'not to be dramatic but your next week could be a W. "{title}" 👀'],
        'challenge': ['bestie… your next week is gonna test you 😬 "{title}"', 'your next week has a plot twist. "{title}" 🍿'],
        'emergency': ['uh oh. you\'ll want to see this one 🫣 "{title}"', 'ok don\'t freak out but… "{title}" 😅'],
        'neutral': ['your next week is getting interesting 👀 "{title}"', 'guess what\'s in your next week. "{title}" 😂'],
    },
    'mom': {
        'opportunity': ['I have a good feeling about your next week honey 🙏 "{title}"'],
        'challenge': ['your next week looks a little tricky sweetie. "{title}" call me after ❤️'],
        'emergency': ['no panicking, but your next week has a situation. "{title}" you\'ve got this ❤️'],
        'neutral': ['something\'s coming up in your next week. "{title}" tell me what you decide ❤️'],
    },
}


def _event_card(deck):
    """The first life event in the deck still waiting for a choice."""
    return next((c for c in deck.get('cards') or [] if c.get('kind') == 'life_event' and not c.get('chosen')), None)


def _tease(uid, week, rng):
    """(title, body, data, card) teasing a life event in the player's next week, or None if it has none."""
    try:
        deck = get_week(uid, week)   # deals it now if it hasn't been; the same deck they'll play
    except Exception:
        logger.exception('Event tease: could not deal week %s', week)
        return None
    card = _event_card(deck)
    if not card or not card.get('title'):
        return None
    payday = week % 4 == 0
    who = 'mom' if payday else _sender(uid, rng)   # Mom owns payday
    kind = card.get('event_type') if card.get('event_type') in TEASES[who] else 'neutral'
    body = rng.choice(TEASES[who][kind]).format(title=card['title'])
    if payday:
        body = f"payday week 💸 pay rent FIRST ok? and {body}"
    c = CAST[who]
    data = {'screen': f"/(tabs)?card={card['id']}&from={who}", 'type': 'event_tease'}
    return f"{c['emoji']} {c['name']}", body, data, card


def _log_sends(rows):
    if not rows:
        return
    try:
        supabase.table('push_test_sends').insert(rows).execute()
    except Exception as e:   # the push matters more than the log
        logger.warning(f'Could not log push test sends: {e}')


def run_week_ready_nudge():
    from jobs.run_guard import claim_daily_run
    period = claim_daily_run('week_ready_nudge')
    if not period:
        return {'skipped': True}

    now = datetime.now(timezone.utc)
    today = now.date()
    clocks = every_row(lambda: supabase.table('player_game_clock').select('*').order('user_id'))
    ids = [str(c['user_id']) for c in clocks]
    if not ids:
        return {'sent': 0, 'eligible': 0}
    tokens, current_lives, ever_lived = set(), {}, set()
    for i in range(0, len(ids), BATCH):
        some = ids[i:i + BATCH]
        profiles, lives = every_row(
            lambda: supabase.table('profiles').select('user_id, expo_push_token').in_('user_id', some).order('user_id'),
            lambda: supabase.table('player_lives').select('user_id, start_age, is_current').in_('user_id', some).order('id'))
        tokens |= {str(p['user_id']) for p in profiles if p.get('expo_push_token')}
        ever_lived |= {str(l['user_id']) for l in lives}
        current_lives.update({str(l['user_id']): l for l in lives if l.get('is_current')})

    from app.game.life import MAX_AGE, age_at
    sent = eligible = 0
    plain, teases, log = [], [], []
    for clock in clocks:
        uid = str(clock['user_id'])
        if uid not in tokens or str(clock.get('last_nudged_on') or '')[:10] == today.isoformat():
            continue
        if _available_weeks(clock, today) < 1:
            continue
        week = int(clock['week'])
        life = current_lives.get(uid)
        if uid in ever_lived and not life:
            continue  # between lives
        if life and age_at(week, life['start_age'])['years'] >= MAX_AGE:
            continue  # life over: nothing to play
        eligible += 1

        claimed = supabase.table('player_game_clock').update({'last_nudged_on': today.isoformat()}) \
            .eq('user_id', uid).execute()
        if not claimed.data:
            continue
        rng = random.Random(f'{uid}:{today}')
        group = variant(uid)
        tease = _tease(uid, week, rng) if group == 'tease' else None
        entry = {'user_id': uid, 'test': TEASE_TEST, 'sent_on': today.isoformat(), 'sent_at': now.isoformat(), 'week': week}
        if tease:
            title, body, data, card = tease
            teases.append({'user_id': uid, 'title': title, 'body': body, 'data': data})
            log.append({**entry, 'variant': 'tease', 'card_id': card['id'], 'event_id': card.get('life_event_id')})
        else:
            title, body = _message(uid, week, _teaser(uid, week), rng)
            plain.append({'user_id': uid, 'title': title, 'body': body, 'data': {'screen': '/week'}})
            # A tease-group player with no event in their week is logged apart, so the comparison
            # can count them (everyone offered the tease) or leave them out.
            log.append({**entry, 'variant': 'control' if group == 'control' else 'tease_no_event'})

    for batch, kind in ((teases, 'event_tease'), (plain, 'week_ready')):
        for i in range(0, len(batch), 50):
            result = ExpoPushService.send_notifications_to_users(
                supabase_client=supabase, user_notifications=batch[i:i + 50], notification_type=kind)
            sent += (result or {}).get('success', 0)
    _log_sends(log)
    queued = len(teases) + len(plain)
    logger.info(f'Daily push: {eligible} eligible, {queued} queued ({len(teases)} event teases), {sent} sent')
    return {'eligible': eligible, 'queued': queued, 'teases': len(teases), 'sent': sent}
