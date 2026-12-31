"""
Turn-based time: the player's game clock and weekly deck ("This Week").

One turn = one in-game week, played as a deck of CARDS_PER_WEEK swipe cards.
Every WEEKS_PER_MONTH-th week ends with the player's month (salary, loans,
rent, living costs, asset income, missions) via process_month_for_user().

WEEKS_PER_DAY weeks unlock per real (UTC) day and up to MAX_BANKED can be saved
up, so a missed weekend can be caught up but a month can't be binged. A life
(18 to 50) takes about two years of real time, ended any time. Set
GAME_CLOCK_UNLIMITED=1 to play any number of weeks a day (playtesting).

Tables: player_game_clock (one row per player on game time) and
player_weeks (one row per dealt week, cards as JSON; receipt.after: see "after the receipt").
"""
import copy
import logging
import os
import random
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from time import perf_counter, sleep

from app import supabase
from app.game.weekly_cards import CARDS
from app.services.balance_service import BalanceService
from app.utils.perf import cached, every_row, parallel

logger = logging.getLogger(__name__)

WEEKS_PER_MONTH = 4
WEEKS_PER_DAY = 4            # four weeks (16 cards, ~7 minutes) a day: a payday every day
FIRST_DAY_WEEKS = 4          # a new player's first day: enough to reach payday (week 4) once
MAX_BANKED = 14              # about three and a half days of catch-up; no binging a season at once
CARDS_PER_WEEK = 4
MAX_LIFE_EVENTS = 2
TWO_EVENTS_CHANCE = 0.3     # most weeks deal one life event; some two (a life of ~1,660 weeks deals ~2,150)
RECENT_DECKS_NO_REPEAT = 4   # a card's default cooldown (cards can set a longer cooldown_weeks)
EVERYDAY_LOOKBACK = 200      # weeks of decks read to cycle everyday cards (one full cycle of ~420 cards at ~2.7 a week)


class WeekError(Exception):
    """A rule the player hit (shown to them), with an HTTP status."""

    def __init__(self, code, message, status=400, data=None):
        super().__init__(message)
        self.code, self.message, self.status, self.data = code, message, status, data


# --- time -------------------------------------------------------------------

def _today() -> date:
    return datetime.now(timezone.utc).date()


def _unlimited() -> bool:
    return os.environ.get('GAME_CLOCK_UNLIMITED', '').lower() in ('1', 'true', 'yes')


def week_meta(week: int) -> dict:
    month = (week - 1) // WEEKS_PER_MONTH + 1
    week_of_month = (week - 1) % WEEKS_PER_MONTH + 1
    return {
        'week': week,
        'month': month,
        'week_of_month': week_of_month,
        'is_payday_week': week_of_month == WEEKS_PER_MONTH,
        'weeks_lived': week - 1,
    }


def _next_unlock_at(today: date) -> str:
    return datetime.combine(today + timedelta(days=1), time.min, tzinfo=timezone.utc).isoformat()


# --- clock --------------------------------------------------------------------

def get_clock(user_id: str) -> dict:
    """The player's clock, created on first use (this moves them onto game time)."""
    uid = str(user_id)
    today = _today()
    res = supabase.table('player_game_clock').select('*').eq('user_id', uid).limit(1).execute()
    if not res.data:
        try:
            supabase.table('player_game_clock').insert({
                'user_id': uid, 'week': 1, 'banked_weeks': FIRST_DAY_WEEKS, 'bank_updated_on': today.isoformat(),
            }).execute()
        except Exception as e:  # lost a creation race: read the winner's row
            if '23505' not in str(e) and 'duplicate' not in str(e).lower():
                raise
        res = supabase.table('player_game_clock').select('*').eq('user_id', uid).limit(1).execute()
    clock = res.data[0]

    # WEEKS_PER_DAY new weeks per day since the bank was last topped up, capped.
    last = date.fromisoformat(str(clock['bank_updated_on'])[:10])
    days = (today - last).days
    if days > 0:
        banked = topped_up(clock['banked_weeks'], days)
        upd = supabase.table('player_game_clock').update({
            'banked_weeks': banked, 'bank_updated_on': today.isoformat(),
        }).eq('user_id', uid).eq('bank_updated_on', clock['bank_updated_on']).execute()
        if upd.data:
            clock = upd.data[0]
        else:  # someone else refreshed it first
            clock = supabase.table('player_game_clock').select('*').eq('user_id', uid).limit(1).execute().data[0]
    return clock


def topped_up(banked, days) -> int:
    """Weeks ready to play after `days` new days."""
    return min(MAX_BANKED, int(banked) + WEEKS_PER_DAY * max(0, int(days)))


def _can_play(clock) -> bool:
    return _unlimited() or int(clock['banked_weeks']) >= 1


def _life_info(uid, week, life=None, _fetch=True):
    """(start_age, age dict, life_over, life) for the player's current life (default start 18)."""
    from app.game import life as life_mod
    if _fetch and life is None:
        life = life_mod.current_life(uid)
    start_age = int(life['start_age']) if life else life_mod.DEFAULT_START_AGE
    age = life_mod.age_at(week, start_age)
    return start_age, age, bool(life) and age['years'] >= life_mod.MAX_AGE, life


def _has_past_life(uid):
    return bool(supabase.table('player_lives').select('id').eq('user_id', uid).limit(1).execute().data)


def _lives(uid, week):
    """(start_age, age, life_over, life, between_lives), with both reads made at once."""
    from app.game import life as life_mod
    life, past = parallel(lambda: life_mod.current_life(uid), lambda: _has_past_life(uid))
    start_age, age, over, life = _life_info(uid, week, life, _fetch=False)
    return start_age, age, over, life, (life is None and past)


def _between_lives(uid, life):
    """A life ended and the next hasn't begun: the old run can't be played."""
    return False if life else _has_past_life(uid)


def _check_life(uid, week):
    """Raises if this life can't be played. Returns its start age."""
    start_age, _, over, _, between = _lives(uid, week)
    if over:
        raise WeekError('LIFE_OVER', 'This life has reached its end. Time to see how it went.', 409)
    if between:
        raise WeekError('NEEDS_NEW_LIFE', 'Start a new life to keep playing.', 409)
    return start_age


# --- deck ---------------------------------------------------------------------

def _player_context(uid: str, week=None) -> dict:
    from app.game import cast, moments, roommates, story
    from app.game import life as life_mod
    from app.game import business as business_mod

    def biggest_business():
        try:
            return business_mod.summary(uid)
        except Exception as e:   # never blocks dealing a week
            logger.warning(f'Business summary for {uid} failed: {e}')
            return None
    def company():
        try:
            from app.game import startup
            row = startup.current(uid)
            return row and {'id': row['id'], 'name': row['name'], 'stage': row['state'].get('stage'), 'crunch': bool(row['state'].get('crunch'))}
        except Exception as e:
            logger.warning(f'Startup check for {uid} failed: {e}')
            return None

    def hosting():
        try:
            from app.game import staybnb
            return staybnb.hosting_since(uid)
        except Exception as e:
            logger.warning(f'Staybnb check for {uid} failed: {e}')
            return None
    jobs, rentals, roommate, owns, balance, rel, items, loans, (story_data, _), prof, life, biz, stay, assets, founder = parallel(
        lambda: supabase.table('jobs').select('id, title, company, industry, level, kind, months_worked').eq('user_id', uid).eq('is_current', True).execute(),
        lambda: supabase.table('player_rentals').select('id').eq('player_id', uid).eq('is_active', True).limit(1).execute(),
        lambda: roommates.roommate_name(uid),
        lambda: supabase.table('player_homes').select('id, months_held').eq('player_id', uid).eq('is_active', True).eq('lives_in', True).limit(1).execute(),
        lambda: BalanceService.get_current_balance(uid),
        lambda: cast.relationships(uid),
        lambda: supabase.table('player_liabilities').select('liability_items(category)').eq('player_id', uid).eq('is_active', True).execute(),
        lambda: supabase.table('liabilities').select('name, player_home_id, liability_type, amount, total_interest, remaining_balance').eq('user_id', uid).gt('remaining_balance', 0).execute(),
        lambda: story.load(uid),
        lambda: supabase.table('profiles').select('credit_score').eq('user_id', uid).limit(1).execute().data,
        lambda: life_mod.current_life(uid),
        biggest_business,
        hosting,
        lambda: supabase.table('user_assets').select('asset_type').eq('user_id', uid).execute(),
        company,
    )
    if founder:   # {startup} in event text
        story_data = {**(story_data or {}), 'startup_name': founder['name']}
    if biz:   # {business} in event text (read-only here: the story is saved from a fresh load)
        story_data = {**(story_data or {}), 'business_name': biz['name']}
    from app.game import careers, economy
    main = next((j for j in jobs.data or [] if (j.get('kind') or 'job') != 'gig'), None)
    work = {'title': main.get('title'), 'company': main.get('company'), 'field': careers.field_of(main.get('industry')),
            'level': (main.get('level') or 'entry').lower(), 'months': int(main.get('months_worked') or 0)} if main else None
    if work:   # {job} and {company} in event text
        story_data = {**(story_data or {}), 'job_title': work['title'], 'company': work['company']}
    start_age = int(life['start_age']) if life else life_mod.DEFAULT_START_AGE
    home = (owns.data or [None])[0]
    debts = sum(1 for l in loans.data or [] if not l.get('player_home_id') and not (l.get('name') or '').startswith('Mortgage'))
    return {
        # Your life story (app/game/story.py): partner, kids, standing, warnings, follow-ups.
        'story': story_data,
        'week': week,
        'age': life_mod.age_at(week, start_age)['years'] if week else None,
        'credit_score': int((prof[0].get('credit_score') if prof else None) or 650),
        # For life events (life_events.requires): a car or motorbike, a student loan, a payday week.
        'vehicle': any(economy.is_vehicle(economy.item_of(i)) for i in items.data or []),
        'student_loan': any((l.get('name') or '').lower() == 'student loan' for l in loans.data or []),
        'mortgage': any((l.get('name') or '').startswith('Mortgage') for l in loans.data or []),
        # Money you owe (a mortgage doesn't count) and money in the stock market: life events "debt" and "invests".
        'debt': debts > 0,
        'debts': debts,
        # A debt an event can pay off (story._pay_debt): a loan from another player is paid back to them, on its own screen.
        'payable_debt': any(not l.get('player_home_id') and not (l.get('name') or '').startswith('Mortgage')
                            and l.get('liability_type') != 'p2p_loan' for l in loans.data or []),
        'loan_app_debt': any('loan app' in (l.get('name') or '').lower() for l in loans.data or []),
        'invests': any((a.get('asset_type') or '') == 'stocks' for a in assets.data or []),
        'crypto': any((a.get('asset_type') or '') == 'crypto' for a in assets.data or []),
        # The startup you run {id, name, stage, crunch}, or None (app/game/startup.py).
        'startup': founder,
        # Which job and home these are, and weeks without a job: for noticing changes (app/game/moments.py).
        'job_id': main.get('id') if main else None,
        'rental_id': (rentals.data or [{}])[0].get('id'),
        'home_id': (home or {}).get('id'),
        'jobless_weeks': moments.jobless_weeks(story_data, week),
        # Your room is on Staybnb (listed or paused): life events for hosts.
        'staybnb': stay is not None,
        # How long you've had things, for life events (home_owned:, biz_owned:, hosted: in months; mortgage_paid: in %).
        'home_months': int(home.get('months_held') or 0) if home else None,
        'biz_months': int(biz.get('months') or 0) if biz else None,
        'hosted_months': max(0, int(week) - stay) // 4 if stay is not None and week else None,
        'mortgage_paid': _mortgage_paid(loans.data or [], home),
        'payday': bool(week and week_meta(week)['is_payday_week']),
        # A main job (a gig alone doesn't count: no boss, no office events, still looking for work).
        'job': bool(work),
        # Your main job (not a gig): {title, company, field, level, months}, or None. Life events: employed, field:X,
        # level:X, tenure:A-B. A side gig: the gig condition.
        'work': work,
        'gig': any(j.get('kind') == 'gig' for j in jobs.data or []),
        # Your biggest business {id, name, kind}, or None: life events with the "business" condition.
        'business': biz,
        # Living in a home you own: no landlord cards, no "move back home" cards.
        'owner': bool(owns.data),
        # Living in a friend's place counts as renting, for the cards.
        'rental': bool(rentals.data) or bool(roommate),
        'real_roommate': bool(roommate),
        'balance': balance,
        'rel': rel,
        'roommate_name': roommate or cast.CAST['roommate']['name'],
    }


def _mortgage_paid(loans, home):
    """Percent of your mortgage paid off (the one on the home you live in, if it has one), or None without one."""
    mortgages = [l for l in loans if (l.get('name') or '').startswith('Mortgage')]
    if not mortgages:
        return None
    m = next((l for l in mortgages if home and l.get('player_home_id') == home.get('id')), mortgages[0])
    total = float(m.get('amount') or 0) + float(m.get('total_interest') or 0)
    if total <= 0:
        return None
    return max(0, min(100, round(100 * (1 - float(m.get('remaining_balance') or 0) / total))))


def _eligible(card, ctx) -> bool:
    req = card.get('requires')
    has_partner = bool((ctx.get('story') or {}).get('partner'))
    ok = {
        None: True,
        'job': ctx['job'],
        'no_job': not ctx['job'],
        'rental': ctx['rental'],
        'no_rental': not ctx['rental'] and not ctx.get('owner'),
        'owner': bool(ctx.get('owner')),
        'vehicle': bool(ctx.get('vehicle')),
        'no_vehicle': not ctx.get('vehicle'),
        'partner': has_partner,
        'single': not has_partner,
    }.get(req, True)
    if card.get('character') == 'partner' and not has_partner:
        ok = False
    if card.get('character') == 'roommate' and not ctx['rental']:
        ok = False
    # Sam, the made-up roommate, moved out when your partner moved in.
    if card.get('character') == 'roommate' and not ctx.get('real_roommate') \
            and ((ctx.get('story') or {}).get('partner') or {}).get('cohabiting'):
        ok = False
    who = card.get('character')
    if who and 'min_rel' in card and ctx['rel'].get(who, 50) < card['min_rel']:
        ok = False
    if who and 'max_rel' in card and ctx['rel'].get(who, 50) > card['max_rel']:
        ok = False
    return ok


def _event_fits(event, ctx) -> bool:
    """
    A life event only goes to players it fits: life_events.requires (no office drama without a job)
    and life_events.conditions (your life story: a partner, kids, a warning, standing...).
    """
    req = event.get('requires')
    if req and not {'job': ctx.get('job'), 'no_job': not ctx.get('job'), 'rental': ctx.get('rental'),
                    'vehicle': ctx.get('vehicle'), 'student_loan': ctx.get('student_loan'),
                    'payday': ctx.get('payday')}.get(req, True):
        return False
    conditions = event.get('conditions')
    if not conditions:
        return True
    from app.game import story
    return story.fits(conditions, ctx, ctx.get('story') or story.blank(), ctx.get('week') or 0)


def _debt_to_pay(event_choices, ctx) -> bool:
    """False for "pay $300 off your debt" events when the only money you owe is to another player (nothing would be paid)."""
    if ctx.get('payable_debt', True) or not ctx.get('debt'):
        return True
    from app.game.story_text import kind, walk
    return not any(kind(s) == 'pay_debt' for c in event_choices or [] for s in walk(c.get('effects')))


def _followup_only(event) -> bool:
    """Events that only come as the consequence of an earlier choice."""
    return 'followup' in (event.get('conditions') or [])


def _everyday_card(card, ctx=None) -> dict:
    from app.game.cast import CAST, people
    name = (ctx or {}).get('roommate_name') or CAST['roommate']['name']
    who = people(None, (ctx or {}).get('story') or {})   # your latest ex from the life story, else Riley

    def fill(text):
        return text.replace('{roommate}', name).replace('{ex}', who['ex']['name']).replace('{partner}', who['partner']['name'])

    def side(sid, c):
        return {
            'id': sid, 'label': fill(c['label']), 'outcome': fill(c['outcome']),
            'cash': float(c.get('cash', 0)), 'sanity': int(c.get('sanity', 0)), 'income': float(c.get('income', 0)),
            'rel': int(c.get('rel', 0)),
        }
    key = card.get('character')
    person = None
    if key:
        person = {'key': key, 'name': name if key == 'roommate' else who[key]['name'], 'emoji': CAST[key]['emoji']}
    return {
        'kind': 'everyday', 'key': card['key'], 'category': card['category'], 'icon': card['icon'],
        'income_to': card.get('income_to'),
        'character': person,
        'title': fill(card['title']), 'body': fill(card['body']), 'teaser': fill(card['teaser']),
        'choices': [side('left', card['left']), side('right', card['right'])],
        **({'because': card['because']} if card.get('because') else {}),
    }


# --- new and seasonal events -----------------------------------------------------
# Events can have a release date (released_at: dealt only from then on, so a
# batch written ahead goes live by itself) and a yearly season window
# (season_start / season_end as 'MM-DD', may wrap the new year). New and
# in-season events are dealt first, with a badge on the card.
NEW_FOR_DAYS = 14


def _parse_ts(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None


def in_season(event, today: date) -> bool:
    start, end = event.get('season_start'), event.get('season_end')
    if not start or not end:
        return True
    md = today.strftime('%m-%d')
    return start <= md <= end if start <= end else (md >= start or md <= end)


def released(event, now: datetime) -> bool:
    ts = _parse_ts(event.get('released_at'))
    return ts is None or ts <= now


def badge(event, now: datetime):
    """{'emoji', 'label'} for a seasonal or newly released event, else None."""
    if event.get('season_start') and event.get('season_label'):
        return {'emoji': event.get('season_emoji') or '📅', 'label': event['season_label'], 'kind': 'season'}
    ts = _parse_ts(event.get('released_at'))
    if ts and now - ts <= timedelta(days=NEW_FOR_DAYS):
        return {'emoji': '✨', 'label': 'New', 'kind': 'new'}
    return None


def _life_event_card(event, choices, user_life_event_id=None, story_data=None, week=None, source=None) -> dict:
    """
    `source`: the earlier choice this is the consequence of (a follow-up). Events about a flag know theirs.
    Effects come from app.game.life_events (shared with the event-screen route). Text is filled in
    from your life story ({partner}, {he}, {kid}...), and each choice says which parts of your life
    it can touch (`areas`, `risky`); what it actually does (`effects`) stays on the server.
    """
    from app.game import story
    from app.game.life_events import choice_effects
    d = story_data or story.blank()
    conds = event.get('conditions')

    def side(sid, ch):
        fx = choice_effects(ch)
        out = {
            'id': sid, 'label': story.fill(ch['choice_label'], d, conds, week),
            'outcome': story.fill(ch.get('outcome_description') or '', d, conds, week),
            'cash': float(fx['cash']), 'sanity': fx['sanity'], 'income': float(fx['income']),
            'choice_id': ch['id'],
        }
        if ch.get('effects'):
            out['effects'] = ch['effects']
            out.update(story.preview(ch['effects']))
            if story.moves_money(ch['effects']):
                out['money'] = True
            # The player's own dreams this choice can change (app/game/dreams.py): their emoji go on it.
            from app.game import dreams
            touched = dreams.touched(ch['effects'], d)
            if touched:
                out['dreams'] = [{'key': k, 'emoji': dreams.DREAMS[k][0]} for k in touched]
        return out
    title = story.fill(event['title'], d, conds, week)
    card = {
        'kind': 'life_event', 'life_event_id': event['id'], 'user_life_event_id': user_life_event_id,
        'category': 'life_event', 'event_type': event.get('event_type') or 'neutral', 'icon': None,
        'title': title, 'body': story.fill(event['description'], d, conds, week), 'teaser': f"{title} 👀",
        'choices': [side('left', choices[0]), side('right', choices[1])],
        'badge': badge(event, datetime.now(timezone.utc)),
    }
    if event.get('conditions'):
        card['conditions'] = event['conditions']
    why = None if event['title'] in story.NO_BECAUSE else story.because(source or story.flag_source(d, conds, week), week)
    if why:
        card['because'] = why
    return card


def _affordable(card, balance) -> bool:
    """At least one choice the player can pay for right now."""
    return any(c['cash'] >= 0 or Decimal(str(-c['cash'])) <= balance for c in card['choices'])


def _event_catalog():
    """All active life events and their choices ({event_id: [choices]}), cached for a few minutes. An old copy
    is used while a new one loads: an event from it plays the same."""
    def load():
        # Read side by side: 2,769 events and twice as many choices are nine pages.
        events, rows = every_row(
            lambda: supabase.table('life_events').select('*').eq('is_active', True).order('id'),
            lambda: supabase.table('life_event_choices').select('*').order('id'), pages=3)
        choices = {}
        for r in sorted(rows, key=lambda r: r.get('choice_order') or 0):
            choices.setdefault(r['life_event_id'], []).append(r)
        return events, choices
    return cached('life_events', load, client=supabase, stale=3600)


def _life_event_history(uid) -> dict:
    """{life_event_id: when it was last dealt} over the player's whole history, every life."""
    last, start, page = {}, 0, 1000
    while True:
        rows = supabase.table('user_life_events').select('life_event_id, created_at').eq('user_id', uid) \
            .order('created_at').range(start, start + page - 1).execute().data or []
        for r in rows:   # oldest first, so the latest time wins
            last[r['life_event_id']] = str(r.get('created_at') or '')
        if len(rows) < page:
            return last
        start += page


def _life_event_cards(uid, rng, ctx, want):
    """Pending life events first (assigned before the player joined game time), then fresh ones."""
    cards = []
    pending, last_seen, (all_events, choices) = parallel(
        lambda: supabase.table('user_life_events').select('id, life_event_id')
        .eq('user_id', uid).is_('choice_id', 'null').order('created_at').limit(MAX_LIFE_EVENTS).execute().data or [],
        lambda: _life_event_history(uid),
        _event_catalog,
    )
    story_data = ctx.get('story')

    now, today = datetime.now(timezone.utc), _today()
    by_id = {e['id']: e for e in all_events}           # pending ones are always answerable
    events = [e for e in all_events if released(e, now) and in_season(e, today) and _event_fits(e, ctx)
              and _debt_to_pay(choices.get(e['id']), ctx)]

    for p in pending:
        event = by_id.get(p['life_event_id'])
        if event and len(choices.get(event['id'], [])) >= 2:
            cards.append(_life_event_card(event, choices[event['id']], user_life_event_id=p['id'], story_data=story_data, week=ctx.get('week')))

    # Consequences of earlier choices come back first ("Your landlord left a letter..."). One that no
    # longer fits your life (you broke up before the wedding argument) is dropped.
    used = {c['life_event_id'] for c in cards}
    majors = sum(1 for c in cards if by_id.get(c['life_event_id'], {}).get('major'))
    by_title = {e['title']: e for e in all_events}
    spent = set()   # dealt now, or no longer possible; the rest wait for next week
    for followup in _due_followups(uid, ctx):
        title = followup['title']
        event = by_title.get(title)
        if not event or event['id'] in used or len(choices.get(event['id'], [])) < 2 or not _event_fits(event, ctx) \
                or not _debt_to_pay(choices[event['id']], ctx):
            spent.add(title)
            continue
        if len(cards) >= MAX_LIFE_EVENTS:
            break
        cards.append(_life_event_card(event, choices[event['id']], story_data=story_data, week=ctx.get('week'),
                                      source=followup.get('because')))
        used.add(event['id'])
        spent.add(title)
        majors += 1 if event.get('major') else 0
    if spent:
        _take_followups(uid, spent, ctx)

    # A life's first weeks: a first step towards each dream the player picked (dreams.py), one a week,
    # in the order they picked them (week 1: their first dream). Dealt even if seen in an earlier life.
    from app.game import dreams as dreams_mod
    start = dreams_mod.start_for_week(story_data, ctx.get('week'))
    if start and len(cards) < MAX_LIFE_EVENTS:
        event = next((e for e in events if f'dream:{start}' in (e.get('conditions') or []) and e['id'] not in used
                      and len(choices.get(e['id'], [])) >= 2), None)
        if event:
            card = _life_event_card(event, choices[event['id']], story_data=story_data, week=ctx.get('week'))
            if _affordable(card, ctx['balance']):
                cards.append(card)
                used.add(event['id'])
                majors += 1 if event.get('major') else 0

    # A picked dream that only opens with an event (Retire Mum, from 20): it comes soon after it fits.
    fitting = {e['title']: e for e in events}
    for title in dreams_mod.openers(story_data):
        event = fitting.get(title)
        if not event or event['id'] in used or len(cards) >= MAX_LIFE_EVENTS or len(choices.get(event['id'], [])) < 2:
            continue
        last = _parse_ts(last_seen.get(event['id']))
        if last and now - last < timedelta(days=dreams_mod.OPENER_EVERY_DAYS):
            continue
        card = _life_event_card(event, choices[event['id']], story_data=story_data, week=ctx.get('week'))
        if _affordable(card, ctx['balance']):
            cards.append(card)
            used.add(event['id'])
            majors += 1 if event.get('major') else 0

    # You've reached a new stage with your partner: an event that only comes with this person (moments.py).
    from app.game import moments
    theirs = None
    for event in moments.theirs_due(events, story_data, ctx.get('week')) if want and len(cards) < MAX_LIFE_EVENTS else []:
        if event['id'] in used or len(choices.get(event['id'], [])) < 2 or (event.get('major') and majors >= 1):
            continue
        card = _life_event_card(event, choices[event['id']], story_data=story_data, week=ctx.get('week'))
        if _affordable(card, ctx['balance']):
            theirs = event
            cards.append(card)
            used.add(event['id'])
            majors += 1 if event.get('major') else 0
            try:
                moments.theirs_dealt(uid, event['title'], ctx['week'])
            except Exception as e:   # at worst it comes again next week
                logger.warning(f"Could not mark {event['title']} as dealt for {uid}: {e}")
            break

    # Something just happened to you (laid off, engaged, a loan cleared): one event about it, 1-3 weeks
    # later (app/game/moments.py). The first moment with an event you haven't had gets the slot.
    # It waits a week if your partner's own event came.
    week = ctx.get('week')
    timely = [e for e in events if not _followup_only(e) and not moments.is_theirs(e) and e['id'] not in last_seen and len(choices.get(e['id'], [])) >= 2]
    rng.shuffle(timely)
    for name in moments.due(story_data, week) if week and want and not theirs and len(cards) < MAX_LIFE_EVENTS else []:
        options = [e for e in timely if moments.about(e, name, story_data)] + \
                  [e for e in timely if moments.suits(e, name) and not moments.about(e, name, story_data)]
        card = None
        for event in options:
            if event['id'] in used or (event.get('major') and majors >= 1):
                continue
            card = _life_event_card(event, choices[event['id']], story_data=story_data, week=week)
            if _affordable(card, ctx['balance']):
                break
            card = None
        if card:
            cards.append(card)
            used.add(card['life_event_id'])
            majors += 1 if by_id[card['life_event_id']].get('major') else 0
            try:
                moments.dealt(uid, name, week)
            except Exception as e:   # at worst the moment gets another event next week
                logger.warning(f'Could not mark the moment {name} for {uid}: {e}')
            break

    # Never a repeat while an event you haven't had still fits your life (across all your lives).
    # Only once you've had every one do repeats come back, the longest-ago first.
    # Events about something that just happened, or about one particular partner, only come through the slots
    # above, at their pace.
    random_pool = [e for e in events if not _followup_only(e) and len(choices.get(e['id'], [])) >= 2
                   and not moments.is_theirs(e) and not any(c.startswith('just:') for c in e.get('conditions') or [])]
    fresh = [e for e in random_pool if e['id'] not in last_seen]
    rng.shuffle(fresh)
    # The rest of the time, half the picks are about your life as it is now, with every part of it getting
    # a turn.
    fresh = moments.interleave(fresh, rng)
    # Urgent events (your partner is about to leave), then new drops and in-season events first
    # (a stable sort keeps the shuffle within each group).
    fresh.sort(key=lambda e: ('urgent' not in (e.get('conditions') or []), badge(e, now) is None))
    seen_before = sorted((e for e in random_pool if e['id'] in last_seen), key=lambda e: last_seen[e['id']])
    for event in fresh + seen_before:
        if len(cards) >= want:
            break
        if event['id'] in used:
            continue
        if event.get('major') and majors >= 1:   # one life-changing event a week at most
            continue
        card = _life_event_card(event, choices[event['id']], story_data=story_data, week=ctx.get('week'))
        if _affordable(card, ctx['balance']):
            cards.append(card)
            used.add(event['id'])
            majors += 1 if event.get('major') else 0
    return cards   # follow-ups can take the week past `want`, up to MAX_LIFE_EVENTS


def _due_followups(uid, ctx):
    from app.game import story
    d = ctx.get('story')
    if not d or not ctx.get('week'):
        return []
    return sorted(story.due_followups(d, ctx['week']), key=lambda f: int(f['week']))


def _take_followups(uid, titles, ctx):
    """Follow-ups that came due are spent once dealt (or dropped, if they no longer fit)."""
    from app.game import story
    week = ctx.get('week') or 0

    def fn(d):
        before = len(d.get('followups') or [])
        d['followups'] = [f for f in d.get('followups') or [] if not (f['title'] in titles and int(f['week']) <= week)]
        return False if len(d['followups']) == before else None
    try:
        story.mutate(uid, fn)
    except Exception as e:
        logger.warning(f'Could not clear follow-ups for {uid}: {e}')


def _recent_everyday_keys(uid, week):
    """Everyday cards on cooldown: dealt within RECENT_DECKS_NO_REPEAT weeks, or their own cooldown_weeks."""
    longest = max([RECENT_DECKS_NO_REPEAT] + [int(c.get('cooldown_weeks') or 0) for c in CARDS])
    rows = supabase.table('player_weeks').select('week, cards').eq('user_id', uid) \
        .gte('week', week - longest).lt('week', week).execute().data or []
    cooldown = {c['key']: int(c.get('cooldown_weeks') or RECENT_DECKS_NO_REPEAT) for c in CARDS}
    return {c.get('key') for r in rows for c in (r.get('cards') or [])
            if c.get('kind') == 'everyday' and week - int(r['week']) <= cooldown.get(c.get('key'), RECENT_DECKS_NO_REPEAT)}


def _everyday_last_dealt(uid, week, played=None) -> dict:
    """{card key: the last week it was dealt} over the recent decks of this life. `played`: a dict to fill with
    the last choice made on each, {card key: {side, week, choice, title}}."""
    longest = max([EVERYDAY_LOOKBACK] + [int(c.get('cooldown_weeks') or 0) for c in CARDS])
    rows = supabase.table('player_weeks').select('week, cards').eq('user_id', uid) \
        .gte('week', week - longest).lt('week', week).execute().data or []
    last = {}
    for r in rows:
        for c in r.get('cards') or []:
            if c.get('kind') == 'everyday' and c.get('key'):
                last[c['key']] = max(last.get(c['key'], 0), int(r['week']))
                if played is not None and c.get('chosen') and int(r['week']) == last[c['key']]:
                    label = next((ch['label'] for ch in c.get('choices') or [] if ch['id'] == c['chosen']), None)
                    played[c['key']] = {'side': c['chosen'], 'week': int(r['week']), 'choice': label, 'title': c.get('title')}
    return last


SEQUEL_AFTER = (3, 6)     # an everyday card's second part comes this many weeks after the choice...
SEQUEL_WITHIN = 12        # ...or as soon as there's room, but not later than this (moments, which know you moved, last 12)
STARTER_ODDS = 0.6        # how often a week has a card that starts a story: about one sequel every two weeks
STARTER_AGAIN = 52        # weeks before a story card can come round again
# A sequel about your home, job or partner stays behind once one of these (moments.py) has happened since.
STAYS_BEHIND = {'same_home': ('moved', 'moved_back', 'bought_home'), 'same_job': ('new_job', 'job_lost'),
                'same_partner': ('breakup', 'new_love')}


def _sequel(uid, week, ctx, last, played):
    """An everyday card that only comes because of an earlier one (weekly_cards_sequels.py), once it's due; or None."""
    from app.game import story
    from app.game.weekly_cards_sequels import SEQUELS
    due, moments = [], (ctx.get('story') or {}).get('moments') or {}
    for c in SEQUELS:
        key, side = c['after']
        was = played.get(key)
        if not was or was['side'] != side or last.get(c['key'], 0) > was['week'] or not _eligible(c, ctx):
            continue
        if any(c.get(tie) and int((moments.get(m) or {}).get('week') or 0) > was['week'] for tie, ms in STAYS_BEHIND.items() for m in ms):
            continue
        wait = random.Random(f"{uid}:{c['key']}:{was['week']}").randint(*SEQUEL_AFTER)
        if wait <= week - was['week'] <= SEQUEL_WITHIN:
            due.append((was['week'], {**c, 'because': story.because(was, week)}))
    return min(due, key=lambda x: x[0])[1] if due else None


def _everyday_picks(uid, week, ctx, rng, slots) -> list:
    """
    Everyday cards cycle like a shuffled deck: one only comes back once you've had every other card
    that fits your life. Cards you haven't had come first, then the ones you had longest ago. A card
    with its own cooldown_weeks (asking for a raise: once a year) never comes back sooner. Only the cards that
    start a story come round quicker (STARTER_AGAIN).
    """
    if slots <= 0:
        return []
    from app.game.weekly_cards_sequels import STARTERS
    played = {}
    last = _everyday_last_dealt(uid, week, played)
    sequel = _sequel(uid, week, ctx, last, played)
    if sequel:   # what came of an earlier choice takes one of the slots
        slots -= 1
    today = _today()
    pool = [c for c in CARDS if _eligible(c, ctx) and in_season(c, today)
            and not (c.get('cooldown_weeks') and c['key'] in last and week - last[c['key']] <= int(c['cooldown_weeks']))]
    rng.shuffle(pool)
    pool.sort(key=lambda c: last.get(c['key'], 0))   # never dealt (0) first; stable, so ties stay shuffled
    fresh = [c for c in pool if c['key'] not in last]
    # A relationship card (it only fits while a friendship is high or low) gets a slot when it's fresh.
    gated = [c for c in fresh if 'min_rel' in c or 'max_rel' in c][:1]
    # So does a card that starts a story, some weeks: what you choose comes back later (_sequel).
    if rng.random() < STARTER_ODDS:
        # (New ones first; after a year one can come round again, before the other cards do: the other answer
        # leads somewhere else.)
        gated += [c for c in pool if c['key'] in STARTERS and c not in gated
                  and (c['key'] not in last or week - last[c['key']] >= STARTER_AGAIN)][:1]
    gated = gated[:slots]
    return ([sequel] if sequel else []) + gated + [c for c in pool if c not in gated][:slots - len(gated)]


def build_deck(user_id: str, week: int) -> list:
    """Deal a week: a life event (sometimes two) and everyday cards, shuffled. Deterministic per (player, week)."""
    uid = str(user_id)
    rng = random.Random(f'{uid}:{week}')
    ctx = _player_context(uid, week)

    try:   # what changed since last week, for well-timed events
        from app.game import moments
        moments.notice(uid, ctx, week)
    except Exception as e:   # never blocks dealing a week
        logger.error(f'Noticing changes failed for {uid} at week {week}: {e}', exc_info=True)

    want_events = MAX_LIFE_EVENTS if rng.random() < TWO_EVENTS_CHANCE else 1
    cards = _life_event_cards(uid, rng, ctx, want_events)

    # Own a business? Planning its week takes one of the everyday slots, and comes first (app/game/business.py).
    run = None
    try:
        from app.game import business
        run = business.run_card(uid, week)
    except Exception as e:   # never blocks dealing a week
        logger.error(f'Business card failed for {uid} at week {week}: {e}', exc_info=True)

    # Run a startup? Its card takes a slot too (with the business card, two at most; app/game/startup.py).
    founder = None
    try:
        from app.game import startup
        founder = startup.run_card(uid, week)
    except Exception as e:   # never blocks dealing a week
        logger.error(f'Startup card failed for {uid} at week {week}: {e}', exc_info=True)
    own = [c for c in (run, founder) if c]

    cards += [_everyday_card(c, ctx) for c in _everyday_picks(uid, week, ctx, rng, CARDS_PER_WEEK - len(cards) - len(own))]

    rng.shuffle(cards)
    cards[:0] = own
    for i, card in enumerate(cards):
        card['id'] = f'w{week}c{i + 1}'
        card['chosen'] = None
        card['result'] = None
    return cards


def get_week(user_id: str, week: int) -> dict:
    """The dealt week, dealing it on first request."""
    uid = str(user_id)
    res = supabase.table('player_weeks').select('*').eq('user_id', uid).eq('week', week).limit(1).execute()
    if res.data:
        return res.data[0]
    try:
        supabase.table('player_weeks').insert({
            'user_id': uid, 'week': week, 'cards': build_deck(uid, week), 'version': 0, 'status': 'open',
        }).execute()
    except Exception as e:
        if '23505' not in str(e) and 'duplicate' not in str(e).lower():
            raise
    return supabase.table('player_weeks').select('*').eq('user_id', uid).eq('week', week).limit(1).execute().data[0]


# --- public views -------------------------------------------------------------

_PRIVATE_CARD_FIELDS = ('user_life_event_id', 'conditions')
_PRIVATE_CHOICE_FIELDS = ('choice_id', 'effects')


def public_card(card) -> dict:
    out = {k: v for k, v in card.items() if k not in _PRIVATE_CARD_FIELDS}
    out['choices'] = [{k: v for k, v in ch.items() if k not in _PRIVATE_CHOICE_FIELDS} for ch in card['choices']]
    return out


def _last_receipt(uid, week):
    if week <= 1:
        return None
    prev = supabase.table('player_weeks').select('receipt').eq('user_id', uid).eq('week', week - 1).limit(1).execute()
    return prev.data[0].get('receipt') if prev.data else None


_UNSET = object()


def state(user_id: str, last_receipt=_UNSET, clock=None) -> dict:
    """Everything the This Week screen and the home card need. `last_receipt`: already known (end of week)."""
    uid = str(user_id)
    today = _today()
    clock = clock or get_clock(uid)
    week = int(clock['week'])
    deck, last, (_, age, life_over, life, needs_new_life) = parallel(
        lambda: get_week(uid, week),
        lambda: _last_receipt(uid, week) if last_receipt is _UNSET else last_receipt,
        lambda: _lives(uid, week),
    )
    if last_receipt is _UNSET and _after_state(last) == 'waiting':   # the app closed before asking for the rest
        last = _catch_up_after(uid, week - 1, grace=AFTER_GRACE_SECONDS) or last
    cards = deck.get('cards') or []
    remaining = sum(1 for c in cards if not c.get('chosen'))

    banked = int(clock['banked_weeks'])
    return {
        **week_meta(week),
        'age': age,
        'has_life': life is not None,
        'life_over': life_over,
        'needs_new_life': needs_new_life,
        'banked_weeks': banked,
        'max_banked': MAX_BANKED,
        'weeks_per_day': WEEKS_PER_DAY,
        'can_play': _can_play(clock) and not life_over and not needs_new_life,
        'unlimited': _unlimited(),
        'next_unlock_at': None if banked >= MAX_BANKED or _unlimited() else _next_unlock_at(today),
        'deck': {
            'id': deck['id'],
            'status': deck['status'],
            'cards': [public_card(c) for c in cards],
            'remaining': remaining,
            'total': len(cards),
        },
        'teaser': next((c.get('teaser') for c in cards if not c.get('chosen')), None),
        'last_receipt': last,
    }


# --- playing ------------------------------------------------------------------

def _sanity_of(uid):
    res = supabase.table('profiles').select('sanity').eq('user_id', uid).limit(1).execute()
    return int(res.data[0].get('sanity') or 0) if res.data else 100


def _save_cards(deck, cards):
    """Optimistic write: fails (returns None) if another request changed the deck first."""
    res = supabase.table('player_weeks').update({'cards': cards, 'version': int(deck['version']) + 1}) \
        .eq('id', deck['id']).eq('version', deck['version']).eq('status', 'open').execute()
    if not res.data:
        return None
    return res.data[0]


def _update_card(uid, week, card_id, mutate, attempts=6):
    """
    Re-read this week's deck, apply `mutate(card)` (return False to skip) and
    save, retrying on version conflicts. A second card played at the same time
    bumps the deck version; a single optimistic write would then silently drop
    this card's result (or fail to release its claim).
    """
    for _ in range(attempts):
        deck = supabase.table('player_weeks').select('*').eq('user_id', uid).eq('week', week).limit(1).execute().data
        if not deck:
            return False
        deck = deck[0]
        cards = copy.deepcopy(deck.get('cards') or [])
        card = next((c for c in cards if c['id'] == card_id), None)
        if card is None or mutate(card) is False:
            return False
        if _save_cards(deck, cards) is not None:
            return True
    logger.error(f"Could not update card {card_id} for {uid} week {week} after {attempts} attempts")
    return False


def refresh_business_card(uid, week):
    """Deal this week's business card again if it hasn't been played (its plan or its manager changed)."""
    from app.game import business
    deck = supabase.table('player_weeks').select('cards').eq('user_id', str(uid)).eq('week', week).limit(1).execute().data
    old = next((c for c in (deck[0].get('cards') if deck else None) or [] if c.get('kind') == 'business' and not c.get('chosen')), None)
    new = business.run_card(uid, week, dealt=False) if old else None
    if new:
        _update_card(str(uid), week, old['id'], lambda c: False if c.get('chosen') else c.update(new))


def _is_insufficient(e):
    return 'Insufficient funds' in str(e)


def choose(user_id: str, card_id: str, choice_id: str, plan=None) -> dict:
    """
    Resolve one card. Returns {'card': public card, 'result': {...}}. `plan`: the Run your businesses card's
    week plan, {business id: {lever: value}} (used with 'right'; 'left' keeps last week's).
    """
    uid = str(user_id)
    clock = get_clock(uid)
    if not _can_play(clock):
        raise WeekError('WEEK_LOCKED', 'Next week unlocks tomorrow.', 403)
    week = int(clock['week'])

    def baseline():  # the squad race measures growth from before your first card this week
        try:
            from app.game import squads
            squads.ensure_baseline(uid)
        except Exception as e:
            logger.warning(f'Squad baseline failed for {uid}: {e}')

    # The life checks, the deck, the squad baseline and the balance are independent: read them at once.
    _, deck, _, balance = parallel(lambda: _check_life(uid, week), lambda: get_week(uid, week), baseline,
                                   lambda: BalanceService.get_current_balance(uid))
    if deck['status'] != 'open':
        raise WeekError('WEEK_COMPLETED', 'This week is already over.', 409)

    cards = copy.deepcopy(deck.get('cards') or [])
    card = next((c for c in cards if c['id'] == card_id), None)
    if card is None:
        raise WeekError('CARD_NOT_FOUND', "That card isn't in this week's deck.", 404)
    if card.get('chosen'):
        raise WeekError('ALREADY_CHOSEN', 'You already made this call.', 409, data={'card': public_card(card)})
    choice = next((c for c in card['choices'] if c['id'] == choice_id), None)
    if choice is None:
        raise WeekError('CHOICE_NOT_FOUND', 'That choice is not on this card.', 404)

    # Your life story: read once if this card can change it (or depends on it).
    story_ctx = None
    if card['kind'] == 'life_event' and (choice.get('effects') or card.get('conditions')):
        story_ctx = _player_context(uid, week)
        if card.get('conditions') and not _event_fits({'conditions': card['conditions']}, story_ctx):
            # An earlier card this week changed your life (you broke up, you moved out): this one no longer applies.
            card['chosen'] = choice_id
            result = {'outcome': 'Life moved on this week. This one no longer applies.', 'cash': 0.0, 'sanity': 0,
                      'income': 0.0, 'rel': 0, 'new_sanity': _sanity_of(uid), 'new_balance': float(balance), 'game_over': False}
            card['result'] = result
            if _save_cards(deck, cards) is None:
                raise WeekError('CONFLICT', 'This week changed in another session. Pull to refresh.', 409)
            return {'card': public_card(card), 'result': result, 'remaining': sum(1 for c in cards if not c.get('chosen'))}

    cash = Decimal(str(choice['cash']))
    if cash < 0:
        if -cash > balance:
            if any(c['cash'] >= 0 for c in card['choices'] if c['id'] != choice_id):
                raise WeekError('INSUFFICIENT_FUNDS', f"You can't afford that (${-cash:,.0f}).", 400)
            # No free way out: pay what you have rather than get stuck on the card.
            cash = -balance

    # 1. Claim the card (so a double swipe can't apply it twice).
    card['chosen'] = choice_id
    claimed = _save_cards(deck, cards)
    if claimed is None:
        raise WeekError('CONFLICT', 'This week changed in another session. Pull to refresh.', 409)

    # 1b. A pending life event can also be answered on the event screen (from
    #     its old push notification). Claim it here BEFORE any money moves; if
    #     it was already answered there, this card is spent with no effect
    #     (it used to pay out a second time).
    if card['kind'] == 'life_event' and card.get('user_life_event_id'):
        taken = supabase.table('user_life_events').update({'choice_id': choice['choice_id']}) \
            .eq('id', card['user_life_event_id']).is_('choice_id', 'null').execute()
        if not taken.data:
            sanity_now = _sanity_of(uid)
            result = {
                'outcome': 'You already dealt with this one.', 'cash': 0.0, 'sanity': 0, 'income': 0.0, 'rel': 0,
                'new_sanity': sanity_now, 'new_balance': float(BalanceService.get_current_balance(uid)),
                'game_over': False,
            }
            card['result'] = result
            _update_card(uid, week, card_id, lambda c: c.update(result=result))
            return {'card': public_card(card), 'result': result,
                    'remaining': sum(1 for c in cards if not c.get('chosen'))}

    # 2. Money. If it fails, release the claim.
    reason = f"{card['title']} - {choice['label']}"
    new_balance = balance
    try:
        if cash > 0:
            new_balance = BalanceService.add_balance(uid, cash, reason, category='weekly_card').get('new_balance', balance + cash)
        elif cash < 0:
            new_balance = BalanceService.subtract_balance(uid, -cash, reason, category='weekly_card').get('new_balance', balance + cash)
    except Exception as e:
        def release(c):
            if c.get('chosen') != choice_id or c.get('result'):
                return False
            c['chosen'] = None
        _update_card(uid, week, card_id, release)
        if card['kind'] == 'life_event' and card.get('user_life_event_id'):
            supabase.table('user_life_events').update({'choice_id': None}) \
                .eq('id', card['user_life_event_id']).eq('choice_id', choice['choice_id']).execute()
        if _is_insufficient(e):
            raise WeekError('INSUFFICIENT_FUNDS', f"You can't afford that (${-cash:,.0f}).", 400)
        raise

    # 3-4. Income, sanity, relationship, history. The money has moved, so a
    #      failure here must not lose the card's result (the receipt reads it).
    income = Decimal('0')
    before = new_sanity = None
    rel_delta = 0
    consequences = None
    try:
        income = Decimal(str(choice.get('income') or 0))
        if income and card.get('income_to') == 'job':
            income = _raise_main_job(uid, income)
        elif income:
            from app.services.profile_service import ProfileService
            ProfileService.update_monthly_income(uuid.UUID(uid), float(income))

        before = _sanity_of(uid)
        new_sanity = before
        who = (card.get('character') or {}).get('key') if isinstance(card.get('character'), dict) else None

        def sanity():
            if not choice.get('sanity'):
                return before
            res = supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': int(choice['sanity'])}).execute()
            return int(res.data) if res.data is not None else before

        def relationship():
            if not (who and choice.get('rel')):
                return 0
            from app.game import cast
            before_rel = cast.relationships(uid)[who]
            return cast.adjust(uid, who, choice['rel'], current=before_rel) - before_rel

        new_sanity, rel_delta = parallel(sanity, relationship)

        # 3b. Consequences: home, job, car, credit, relationships (app/game/story.py).
        if story_ctx is not None and choice.get('effects'):
            from app.game import partners, story
            fx = story.apply_choice(uid, partners.effects_for(card.get('title'), choice['effects']), week, story_ctx,
                                    rng=random.Random(f"{uid}:{week}:{card_id}:{choice_id}"), conditions=card.get('conditions'),
                                    source={'choice': choice['label'], 'title': card['title'], 'week': week})
            consequences = fx
            if fx['cash']:
                cash += fx['cash']
                new_balance = BalanceService.get_current_balance(uid)
            if fx['income']:
                income += fx['income']
            if fx['new_sanity'] is not None:
                new_sanity = fx['new_sanity']

        # 4. Life events keep their history (mentors and analytics read it).
        #    Pending ones were already claimed in step 1b.
        if card['kind'] == 'life_event' and not card.get('user_life_event_id'):
            try:
                supabase.table('user_life_events').insert({
                    'user_id': uid, 'life_event_id': card['life_event_id'], 'choice_id': choice['choice_id'],
                }).execute()
            except Exception as e:
                logger.error(f"Failed to record life event history for {uid}: {e}")

    except Exception as e:
        logger.error(f"Card effects after payment failed for {uid} card {card_id}: {e}")
    if before is None:
        before = new_sanity = _sanity_of(uid)

    outcome = choice['outcome']
    focus = next((x.get('value') for x in (card.get('startup') or {}).get('settings') or [] if x.get('key') == 'focus'), None)
    if card['kind'] == 'business' and choice_id == 'right':
        try:
            from app.game import business
            outcome = business.apply_plan(uid, plan, week)
        except Exception as e:
            logger.error(f"Business plan failed for {uid} card {card_id}: {e}", exc_info=True)
            outcome = "Couldn't save the new plan, so last week's runs again. Doors open. 🔑"
    if card['kind'] == 'startup' and choice_id == 'right':
        try:
            from app.game import startup
            outcome = startup.apply_plan(uid, plan)
            focus = (startup.current(uid) or {}).get('plan', {}).get('focus') or focus
        except Exception as e:
            logger.error(f"Startup plan failed for {uid} card {card_id}: {e}", exc_info=True)
            outcome = "Couldn't save the new plan, so last week's runs again. 🚀"
    if consequences and consequences['say']:
        outcome = f"{outcome} {consequences['say']}".strip()
    result = {
        'outcome': outcome,
        'consequences': (consequences or {}).get('chips') or [],
        'cash': float(cash),
        'sanity': new_sanity - before,
        'income': float(income),
        'rel': rel_delta,
        'new_sanity': new_sanity,
        'new_balance': float(new_balance),
        'game_over': new_sanity <= 0 < before,
    }
    if card['kind'] == 'startup':
        result['focus'] = focus         # the played card says who'll still talk to you (two in a Talk week)
        from app.game import startup
        if focus in startup.FOCUS_TITLE:
            result['label'] = startup.FOCUS_TITLE[focus]       # "Learn from customers", not "Same as last week"
    card['result'] = result
    # Usually nobody touched the deck since the claim: save on top of it, and only re-read on a conflict.
    if _save_cards(claimed, [dict(c, result=result) if c['id'] == card_id else c for c in claimed.get('cards') or cards]) is None:
        _update_card(uid, week, card_id, lambda c: c.update(result=result) if c.get('chosen') == choice_id else False)
    return {'card': public_card(card), 'result': result, 'remaining': sum(1 for c in cards if not c.get('chosen'))}


def _raise_main_job(uid, monthly):
    """Raise the current main job's (annual) salary. Returns the monthly raise applied (0 if no job now)."""
    jobs = supabase.table('jobs').select('id, salary, kind').eq('user_id', uid).eq('is_current', True).execute().data or []
    main = next((j for j in jobs if (j.get('kind') or 'job') != 'gig'), None)
    if not main:
        return Decimal('0')  # quit between the deal and the swipe: nothing to raise
    old_salary = Decimal(str(main.get('salary') or 0))
    new_salary = max(Decimal('0'), old_salary + monthly * 12)   # a pay cut (a negative raise) stops at nothing
    supabase.table('jobs').update({'salary': float(new_salary)}).eq('id', main['id']).execute()
    from app.services.profile_service import ProfileService
    ProfileService.recalculate_monthly_income(uuid.UUID(uid))
    return monthly if new_salary > 0 else -(old_salary / 12).quantize(Decimal('0.01'))


def _pay_gigs(uid):
    """Gigs pay every week (and the hours cost a little sanity). Returns receipt lines."""
    from app.game import economy
    out = []
    try:
        gigs = economy.current_gigs(uid)
    except Exception as e:
        logger.warning(f"Could not load gigs for {uid}: {e}")
        return out
    from app.game import courses
    for g in gigs:
        pay = economy.money(g.get('weekly_pay'))
        try:  # side-hustle courses raise a gig's pay
            pct, titles = courses.gig_bonus(uid, g['title'])
        except Exception as e:
            logger.warning(f"Gig course bonus for {uid} failed: {e}")
            pct, titles = Decimal('0'), []
        if pct > 0:
            pay = economy.money(pay * (1 + pct))
        if pay > 0:
            BalanceService.add_balance(uid, pay, f"Gig: {g['title']}", category='gig')
        sanity = int(g.get('sanity_per_week') or 0)
        if sanity:
            try:
                supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': sanity}).execute()
            except Exception as e:
                logger.warning(f"Gig sanity for {uid} failed: {e}")
        out.append({'title': g['title'], 'pay': float(pay), 'sanity': sanity, **({'bonus_pct': float(pct * 100), 'bonus_from': titles} if pct > 0 else {})})
    return out


def _course_finished(uid, c):
    """Tell the player (push) and their followers that a course is done."""
    from app.services.push_notification_service import ExpoPushService
    what = []
    if c.get('target_gig') and c.get('gig_bonus_pct'):
        what.append(f"+{c['gig_bonus_pct']:g}% pay as a {c['target_gig']}")
    if c.get('experience_months'):
        what.append(f"counts as {c['experience_months']} months in {c['industry']}")
    if c.get('pay_bonus_pct'):
        what.append(f"+{c['pay_bonus_pct']:g}% pay while you work in {c['industry']}")
    try:
        ExpoPushService.send_notification_to_user(supabase, uid, '📜 Course complete', f"You finished {c['title']}: {', '.join(what) or 'well done'}.",
                                                  notification_type='course_complete', data={'type': 'course_complete', 'screen': '/education'})
        ExpoPushService.notify_followers_of_financial_move(supabase_client=supabase, user_id=uid, move_type='complete_course', item_name=c['title'])
    except Exception as e:
        logger.warning(f'Course alerts failed for {uid}: {e}')


def _timed(took, label, fn):
    """Runs fn (errors still raise), noting how long it took."""
    def run():
        t = perf_counter()
        try:
            return fn()
        finally:
            took.append((f'  {label}', round((perf_counter() - t) * 1000)))
    return run


def complete_week(user_id: str, split=False) -> dict:
    """
    End the week: advance the clock, run the month on payday weeks, deal next week. Returns {receipt, next}.
    split: answer as soon as the receipt is settled and saved ({receipt} only). The app then calls after_week()
    while the player reads it. Older apps don't ask for the split and get everything in one answer.
    """
    from app.utils.perf import count_trips
    with count_trips() as trips:
        return _complete_week(user_id, trips, split)


def _complete_week(user_id, trips, split=False):
    uid = str(user_id)
    t0 = last = perf_counter()
    last_trips = 0
    # (step, ms[, database trips]): logged at the end so slow weeks show which step was slow, and why.
    took = []

    def lap(step):
        nonlocal last, last_trips
        now, n = perf_counter(), trips()
        took.append((step, round((now - last) * 1000), n - last_trips))
        last, last_trips = now, n
    clock = get_clock(uid)
    week = int(clock['week'])
    if not _can_play(clock):
        raise WeekError('WEEK_LOCKED', 'Next week unlocks tomorrow.', 403)
    # (The app may have closed before last week's texts and squad update ran: they go out before this week ends.)
    start_age, deck, _ = parallel(lambda: _check_life(uid, week), lambda: get_week(uid, week), lambda: _catch_up_after(uid, week - 1))
    if deck['status'] != 'open':
        raise WeekError('WEEK_COMPLETED', 'This week is already over.', 409)
    cards = deck.get('cards') or []
    left = [c for c in cards if not c.get('chosen')]
    if left:
        raise WeekError('CARDS_REMAINING', f'{len(left)} card(s) still need a decision.', 400)

    # Claim the turn: only one request can move the clock off this week.
    banked = int(clock['banked_weeks'])
    moved = supabase.table('player_game_clock').update({
        'week': week + 1,
        'banked_weeks': max(0, banked - 1) if not _unlimited() else max(1, banked),
    }).eq('user_id', uid).eq('week', week).execute()
    if not moved.data:
        raise WeekError('WEEK_COMPLETED', 'This week is already over.', 409)

    lap('deck')
    meta = week_meta(week)
    from app.services.profile_service import ProfileService
    # Money moves many times below (gigs, Staybnb, businesses, the startup, payday, the market): net worth is
    # worked out once, when the block ends, instead of after every move (that was ~0.4s each, 13s on a payday).
    with ProfileService.deferred_net_worth(always=[uid]):
        gigs, stay, biz, founder, month, month_failed, market_week = _settle_money(uid, week, meta, lap)
    lap('net worth')
    return _finish_week(uid, week, clock, deck, cards, start_age, meta, gigs, stay, biz, founder, month, month_failed,
                        market_week, t0, took, lap, trips, split)


def _settle_money(uid, week, meta, lap):
    """Everything that moves money this week, in order. Returns what the receipt needs."""
    gigs = _pay_gigs(uid)
    lap('gigs')
    # Staybnb pays this week's nights before payday, so the month's statement includes them.
    stay = None
    try:
        from app.game import staybnb
        stay = staybnb.settle_week(uid, week)
    except Exception as e:  # never blocks a week
        logger.error(f"Staybnb settlement failed for {uid} at week {week}: {e}", exc_info=True)
    lap('staybnb')
    # Your businesses' week: customers, profit and why (app/game/business.py). Also before payday.
    biz = []
    try:
        from app.game import business
        biz = business.settle_week(uid, week)
    except Exception as e:  # never blocks a week
        logger.error(f"Business week failed for {uid} at week {week}: {e}", exc_info=True)
    lap('business')
    # Your startup's week (app/game/startup.py): customers, burn, runway. Company cash stays the company's.
    founder = None
    try:
        from app.game import startup
        founder = startup.settle_week(uid, week)
    except Exception as e:  # never blocks a week
        logger.error(f"Startup week failed for {uid} at week {week}: {e}", exc_info=True)
    lap('startup')
    month = None
    month_failed = False
    if meta['is_payday_week']:
        from jobs.monthly_loan_deductions import process_month_for_user
        try:
            month = process_month_for_user(uid, game_years=week / 52, missions=False)   # missions: _run_after
        except Exception as e:  # the week still ends; the receipt says the month didn't run
            month_failed = True
            logger.error(f"Month processing failed for {uid} at week {week}: {e}", exc_info=True)
        lap('payday')

    # The market moves one game week (app/game/market.py). (Net worth is recalculated when the caller's block ends.)
    market_week = None
    try:
        from app.game import market
        market_week = market.advance(uid, week)
        _notice_market(uid, week, market_week)
    except Exception as e:  # the market never blocks a week
        logger.error(f"Market step failed for {uid} at week {week}: {e}")
    lap('market')
    return gigs, stay, biz, founder, month, month_failed, market_week


BIG_MARKET_MOVE = 0.08   # a week that moves your investments this much gets an event


def _notice_market(uid, week, result):
    """A very good or bad week for the player's own investments becomes a moment (app/game/moments.py)."""
    held = sum(m['value'] for m in result.get('moves') or [])
    change = float(result.get('portfolio_change') or 0)
    before = held - change
    if before < 100 or abs(change) / before < BIG_MARKET_MOVE:
        return
    from app.game import moments
    moments.mark(uid, 'market_up' if change > 0 else 'market_down', week + 1)


def _finish_week(uid, week, clock, deck, cards, start_age, meta, gigs, stay, biz, founder, month, month_failed,
                 market_week, t0, took, lap, trips=lambda: 0, split=False):

    lines = []
    for c in cards:
        choice = next((ch for ch in c['choices'] if ch['id'] == c.get('chosen')), {})
        # A result that never got stored (see _update_card) falls back to the
        # card's listed effects rather than showing $0 for money that moved.
        r = c.get('result') or {k: choice.get(k, 0) for k in ('cash', 'sanity', 'income')}
        lines.append({
            'title': c['title'], 'icon': c.get('icon'), 'event_type': c.get('event_type'),
            'category': c.get('category'), 'character': c.get('character'),
            **({'key': c['key'], 'side': c.get('chosen')} if c.get('kind') == 'everyday' and c.get('key') else {}),   # what the cast remembers (memories.py)
            'choice': r.get('label') or choice.get('label'), 'cash': r.get('cash', 0), 'sanity': r.get('sanity', 0), 'income': r.get('income', 0),
            **({'consequences': r['consequences']} if r.get('consequences') else {}),
        })
    card_cash = sum(Decimal(str(l['cash'])) for l in lines)
    card_sanity = sum(int(l['sanity']) for l in lines)
    gig_cash = sum((Decimal(str(g['pay'])) for g in gigs), Decimal('0'))
    gig_sanity = sum(int(g['sanity']) for g in gigs)
    stay_cash = Decimal(str(stay['amount'])) if stay else Decimal('0')
    stay_sanity = int(stay['sanity']) if stay else 0
    biz_cash = sum((Decimal(str(b['amount'])) for b in biz), Decimal('0'))
    biz_sanity = sum(int(b['sanity']) for b in biz)   # each line is already capped (business.SANITY_FLOOR)
    startup_cash = Decimal(str(founder['amount'])) if founder else Decimal('0')
    startup_sanity = int(founder['sanity']) if founder else 0
    month_net = Decimal(str(month['net'])) if month else Decimal('0')
    month_sanity = int(month['sanity_change']) if month else 0

    from app.game import life as life_mod
    balance_after, sanity_after = parallel(lambda: BalanceService.get_current_balance(uid), lambda: _sanity_of(uid))
    receipt = {
        **meta,
        'age': life_mod.age_at(week, start_age),
        'birthday': life_mod.birthday_between(week, week + 1, start_age),
        'cards': lines,
        'gigs': gigs,
        # Your spare room on Staybnb this week (app/game/staybnb.py), or None.
        'staybnb': stay,
        # Each business you run, this week: [{label, detail, amount, causes, ...}].
        'businesses': biz,
        # Your startup this week: {label, detail, amount (your own money), runway_months, events, ...}, or None.
        'startup': founder,
        # Your investments this week, and any crash or boom.
        'market': market_week,
        'month_summary': month,
        'month_failed': month_failed,
        'totals': {
            'cash': float(card_cash + gig_cash + stay_cash + biz_cash + startup_cash + month_net),
            'sanity': card_sanity + gig_sanity + stay_sanity + biz_sanity + startup_sanity + month_sanity,
        },
        'balance_after': float(balance_after),
        'sanity_after': sanity_after,
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    lap('totals')

    # The two after-week steps the receipt itself shows: new Staybnb bookings, and courses finished.
    from app.game import staybnb
    guarded = _guard(uid, week, took)
    courses_finished, stay_next = parallel(
        guarded('Course update', lambda: _courses_done(uid), []),
        guarded('Staybnb', lambda: staybnb.after_week(uid, week), None) if stay else lambda: None,
    )
    receipt['courses_finished'] = courses_finished
    if stay and stay_next:
        receipt['staybnb'] = {**stay, **stay_next}
    lap('bookings and courses')

    # Saved before anything else runs, so nothing after this can lose the player's receipt.
    receipt['after'] = {'state': 'waiting'} if split else _after_running()
    supabase.table('player_weeks').update({
        'status': 'completed', 'receipt': receipt, 'completed_at': receipt['completed_at'],
    }).eq('id', deck['id']).execute()
    lap('save')
    # "business 1007/18" is 1007ms and 18 trips to the database; parallel tasks show their time only.
    logger.info(f"Week {week} for {uid} took {round((perf_counter() - t0) * 1000)}ms, {trips()} db trips: " + _steps(took))
    if split:
        return {'receipt': receipt}
    receipt, nxt = _run_after(uid, deck['id'], receipt, trips)
    return {'receipt': receipt, 'next': nxt}


def _steps(took):
    return ', '.join(f'{t[0].strip()} {t[1]}' + (f'/{t[2]}' if len(t) > 2 else '') for t in took)


def _guard(uid, week, took):
    """guarded(label, fn, default): fn that logs an error and gives default instead, noting its time in took."""
    def guarded(label, fn, default):
        def run():
            t = perf_counter()
            try:
                return fn()
            except Exception as e:
                logger.warning(f'{label} failed for {uid} at week {week}: {e}')
                return default
            finally:
                took.append((f'  {label}', round((perf_counter() - t) * 1000)))
        return run
    return guarded


def _courses_done(uid):
    from app.game import courses
    done = courses.after_week(uid)
    for c in done:
        _course_finished(uid, c)
    return done


# --- after the receipt ----------------------------------------------------------------------------
# What a finished week sets off that isn't on its receipt: texts, the squad, the wishlist, dreams, missions, and dealing
# next week. None of it is safe to run twice (a week would count twice for the squad, texts would double), so
# receipt['after'] says where it is: {'state': 'waiting'}, {'state': 'running', 'since': ...}, or gone once done.
# Whoever moves it from waiting to running does it. If the server dies halfway it is not tried again: a missed
# text is better than two.

AFTER_GRACE_SECONDS = 20    # the app asks for it itself: opening the week only steps in after this long
AFTER_WAIT_SECONDS = 15     # how long a second request waits for the one doing the work


def _after_running():
    return {'state': 'running', 'since': datetime.now(timezone.utc).isoformat()}


def _after_state(receipt):
    return ((receipt or {}).get('after') or {}).get('state')


def _finished_week(uid, week):
    rows = supabase.table('player_weeks').select('id, version, status, receipt').eq('user_id', uid).eq('week', week).limit(1).execute().data
    return rows[0] if rows and rows[0].get('status') == 'completed' and rows[0].get('receipt') else None


def _claim_after(row):
    """The receipt, if this request is the one to do the week's after-work; else None."""
    if _after_state(row['receipt']) != 'waiting':
        return None
    receipt = {**row['receipt'], 'after': _after_running()}
    version = int(row.get('version') or 0)
    # A finished week's cards can't change, so only this moves its version: one request can win.
    won = supabase.table('player_weeks').update({'receipt': receipt, 'version': version + 1}) \
        .eq('id', row['id']).eq('version', version).execute().data
    return receipt if won else None


def _run_after(uid, row_id, receipt, trips=lambda: 0, deal=True):
    """Do the after-work of a week this request has claimed. Returns (the full receipt, the next week or None)."""
    from app.game import business, cast, dreams, showroom, squads, staybnb, startup
    uid, week = str(uid), int(receipt['week'])
    t0, n0, took = perf_counter(), trips(), []
    receipt = {k: v for k, v in receipt.items() if k != 'after'}
    guarded = _guard(uid, week, took)

    def save(extra):
        receipt.update(extra)
        supabase.table('player_weeks').update({'receipt': receipt}).eq('id', row_id).execute()

    # They don't depend on each other, and neither does dealing next week: all at once. None may block the week.
    from jobs.monthly_loan_deductions import advance_missions_for
    texts, squad, wishlist_unlocked, dreams_reached, _stay, _biz_texts, _startup_texts, missions, nxt = parallel(
        guarded('Cast reactions', lambda: cast.react_to_week(uid, receipt), []),
        guarded('Squad update', lambda: squads.record_week(uid, receipt), None),
        guarded('Wishlist check', lambda: showroom.after_week(uid), []),
        guarded('Dreams', lambda: dreams.track(uid), []),
        # A host's bookings are on the receipt, so they were made with it; this is for a listing not hosting yet.
        guarded('Staybnb', lambda: staybnb.after_week(uid, week), None) if not receipt.get('staybnb') else lambda: None,
        guarded('Business texts', lambda: business.after_week(uid, week), 0),
        guarded('Startup texts', lambda: startup.after_week(uid, week), 0),
        # On payday, missions move a month on. They aren't on the receipt: the app shows how one ended by itself.
        guarded('Missions', lambda: advance_missions_for(uid), []) if receipt.get('month_summary') else lambda: [],
        # Deals next week, so the cliffhanger is a real card. An error here is raised below, once the rest is saved.
        _timed(took, 'Next week', lambda: _or_error(lambda: state(uid, last_receipt=receipt))) if deal else lambda: None,
    )
    if receipt.get('month_summary'):
        receipt['month_summary'] = {**receipt['month_summary'], 'missions_finished': missions}
    save({'texts': texts, 'squad': squad, 'wishlist_unlocked': wishlist_unlocked, 'dreams_reached': dreams_reached})
    logger.info(f"After week {week} for {uid} took {round((perf_counter() - t0) * 1000)}ms, {trips() - n0} db trips: " + _steps(took))
    if isinstance(nxt, Exception):
        raise nxt
    if nxt and nxt.get('last_receipt'):
        nxt['last_receipt'] = receipt
    return receipt, nxt


def _or_error(fn):
    try:
        return fn()
    except Exception as e:
        return e


def _catch_up_after(uid, week, grace=0):
    """Do a finished week's after-work if nobody has (the app closed first). Returns its receipt; never raises."""
    if week < 1:
        return None
    try:
        row = _finished_week(uid, week)
        if not row:
            return None
        done = _parse_ts(row['receipt'].get('completed_at'))
        if _after_state(row['receipt']) != 'waiting' or \
                (grace and done and (datetime.now(timezone.utc) - done).total_seconds() < grace):
            return row['receipt']
        receipt = _claim_after(row)
        return _run_after(uid, row['id'], receipt, deal=False)[0] if receipt else row['receipt']
    except Exception as e:
        logger.error(f'Catching up after week {week} for {uid} failed: {e}', exc_info=True)
        return None


def after_week(user_id: str, week: int) -> dict:
    """
    The second half of ending a week (complete_week with split): {receipt, next}, the receipt now with the squad
    and dreams. Safe to repeat: a second call waits for the first one's result instead of doing the work again.
    """
    from app.utils.perf import count_trips
    uid = str(user_id)
    with count_trips() as trips:
        row = _finished_week(uid, week)
        if not row:
            raise WeekError('WEEK_NOT_COMPLETED', "This week isn't over yet.", 409)
        receipt = _claim_after(row)
        if receipt:
            receipt, nxt = _run_after(uid, row['id'], receipt, trips)
            return {'receipt': receipt, 'next': nxt}
        give_up = perf_counter() + AFTER_WAIT_SECONDS
        while True:
            row = _finished_week(uid, week) or row
            since = _parse_ts((row['receipt'].get('after') or {}).get('since'))
            stuck = since and (datetime.now(timezone.utc) - since).total_seconds() > AFTER_WAIT_SECONDS
            if _after_state(row['receipt']) != 'running' or stuck or perf_counter() > give_up:
                break
            sleep(0.4)
        return {'receipt': row['receipt'], 'next': state(uid, last_receipt=row['receipt'])}
