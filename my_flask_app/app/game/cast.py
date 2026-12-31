"""
The cast: characters who text you.

They react to your weeks (written when a week ends, from the receipt), and a
text can offer two quick replies with small effects on the relationship,
sanity or cash. Relationships (0..100, start at 50) also gate a few weekly
cards (weekly_cards.py: `character`, `min_rel`, `max_rel`).

What they say is in cast_lines.py. A line a player has had in the last REPEAT_DAYS
isn't sent again; if someone has run out, they simply stay quiet. Back-and-forth chats, and what
people bring up weeks later, are in cast_chats.py (memories.py keeps track).
"""
import logging
import random
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import supabase
from app.game import memories
from app.game.cast_chats import CHATS, NEEDS_OWN_PLACE, OWN_PLACE_TOPICS, RECALLS, SHARED_HOME_TOPICS
from app.game.cast_lines import LINES
from app.services.balance_service import BalanceService
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

CAST = {
    'mom': {'name': 'Mum', 'emoji': '👩‍🦱', 'bio': 'Loves you. Worries professionally.'},
    'bestie': {'name': 'Jordan', 'emoji': '🧢', 'bio': 'Best friend since 7th grade. Chaotic good.'},
    'roommate': {'name': 'Sam', 'emoji': '🎧', 'bio': 'Your roommate. Plays bass at 2am.'},
    'ex': {'name': 'Riley', 'emoji': '💔', 'bio': 'Your ex. Texts at the worst possible times.'},
    # Whoever you're with (app/game/story.py). Name, face and score come from your life story.
    'partner': {'name': 'Your partner', 'emoji': '💖', 'bio': 'Your person.'},
    # Staybnb (app/game/staybnb.py): your guests' questions and your landlord. No relationship bar.
    'staybnb': {'name': 'Staybnb guests', 'emoji': '🛏️', 'bio': 'Your guests. They have questions.'},
    'landlord': {'name': 'Landlord', 'emoji': '🏢', 'bio': 'Owns your flat. Reads the lease closely.'},
    # Your businesses (app/game/business.py): staff, customers and suppliers. No relationship bar.
    'business': {'name': 'Your businesses', 'emoji': '🏪', 'bio': 'Staff, customers, suppliers. Somebody always needs you.'},
    # Your startup (app/game/startup.py): the team, customers, investors and the market. No relationship bar.
    'startup': {'name': 'Your startup', 'emoji': '🚀', 'bio': 'Your team, your customers, your investors.'},
}
# Contacts with no relationship score: the app shows a label instead of the bar.
NO_RELATIONSHIP = {'staybnb': 'Host inbox', 'landlord': 'Your landlord', 'business': 'Owner inbox', 'startup': 'Founder inbox'}

START_SCORE = 50
MAX_TEXTS_PER_WEEK = 2
REPEAT_DAYS = 30               # no line twice within this many real days
PUSH_DELAY = timedelta(hours=1)  # a week's texts reach the phone this much later, if unread


def relationship_label(score):
    return 'Ride or die' if score >= 85 else 'Close' if score >= 65 else 'Good' if score >= 45 else 'Distant' if score >= 25 else 'Cold'


# --- relationships ---------------------------------------------------------------------

def _story(uid):
    from app.game import story
    return story.load(uid)[0]


def people(uid, d=None):
    """
    Who the cast members are for this player: your partner and your latest ex come from your life
    story (name, face, pronoun-free bio); everyone else is fixed. {key: {'name', 'emoji', 'bio', 'avatar'?}}.
    """
    d = d if d is not None else _story(uid)
    out = {k: dict(v) for k, v in CAST.items()}
    p = (d or {}).get('partner')
    if p:
        from app.game.partners import face
        from app.game.story import STAGE_LABEL
        out['partner'].update(name=p['name'], avatar=face(p),
                              bio=f"{STAGE_LABEL.get(p.get('stage'), 'Dating')}{' · living together' if p.get('cohabiting') else ''}.")
    exes = (d or {}).get('exes') or []
    if exes:
        last = exes[-1]
        out['ex'].update(name=last['name'], avatar=_ex_avatar(d, last),
                         bio='Your ex-spouse.' if last.get('divorced') else 'Your ex. Texts at the worst possible times.')
    return out


def _ex_avatar(d, ex):
    from app.game.partners import face
    return face(ex)


def relationships(uid, d=None):
    rows = supabase.table('player_relationships').select('character, score').eq('user_id', str(uid)).execute().data or []
    scores = {k: START_SCORE for k in CAST}
    scores.update({r['character']: int(r['score']) for r in rows if r['character'] in CAST})
    p = (d if d is not None else _story(uid)).get('partner')
    scores['partner'] = int(p.get('score', START_SCORE)) if p else 0
    return scores


def adjust(uid, character, delta, current=None):
    """Nudge a relationship, clamped 0..100. Returns the new score. `current`: already read by the caller."""
    if character not in CAST or not delta:
        return current if current is not None else relationships(uid).get(character, START_SCORE)
    if character == 'partner':   # lives in the life story, with the partner
        from app.game import story
        after = story.mutate(uid, lambda d: False if not d.get('partner') else d['partner'].update(
            score=max(0, min(100, int(d['partner'].get('score', START_SCORE)) + int(delta)))))
        return int((after.get('partner') or {}).get('score', 0))
    uid = str(uid)
    if current is None:
        current = relationships(uid)[character]
    new = max(0, min(100, current + int(delta)))
    now = datetime.now(timezone.utc).isoformat()
    upd = supabase.table('player_relationships').update({'score': new, 'updated_at': now}) \
        .eq('user_id', uid).eq('character', character).execute()
    if not upd.data:
        supabase.table('player_relationships').insert({'user_id': uid, 'character': character, 'score': new, 'updated_at': now}).execute()
    return new


# --- presence -------------------------------------------------------------------------

def present_cast(uid, d=None):
    """Who's in your life right now. Sam only exists if you rent and have no real roommate; your partner if you have one."""
    from app.game import roommates
    keys = ['mom', 'bestie', 'ex']
    if (d if d is not None else _story(uid)).get('partner'):
        keys.insert(0, 'partner')
    # The rental check and the Staybnb/landlord check don't depend on each other: ask both at once.
    rental, rows = parallel(
        lambda: supabase.table('player_rentals').select('id').eq('player_id', str(uid)).eq('is_active', True).limit(1).execute().data,
        # Staybnb guests and the landlord, once they've texted you.
        lambda: supabase.table('cast_messages').select('character').eq('user_id', str(uid))
        .in_('character', list(NO_RELATIONSHIP)).limit(1000).execute().data or [],
    )
    # Sam moves out when your partner moves in.
    cohabiting = ((d if d is not None else _story(uid)).get('partner') or {}).get('cohabiting')
    if rental and not cohabiting and not roommates.active_for(uid):
        keys.insert(2, 'roommate')
    keys += [k for k in NO_RELATIONSHIP if any(r['character'] == k for r in rows)]
    return keys


def _relationship(key, score):
    if key in NO_RELATIONSHIP:
        return {'score': 0, 'label': NO_RELATIONSHIP[key], 'none': True}
    return {'score': score, 'label': relationship_label(score)}


# --- messages -------------------------------------------------------------------------

MAX_HELD = 2   # questions waiting behind an unanswered one, per person; casual texts beyond that are skipped


def _waiting(uid, character):
    """This person's questions you haven't answered: [{id, held}]."""
    return supabase.table('cast_messages').select('id, held').eq('user_id', str(uid)).eq('character', character) \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute().data or []


def send(uid, character, body, week=None, replies=None, from_player=False, push_due_at=None, keep=False, hold=True):
    """
    A text. A question (one with replies) waits its turn: if this person already has a question you
    haven't answered, it's held and arrives when you answer (release_next). Returns None when it was
    skipped (MAX_HELD already waiting). keep=True: never skipped (Jordan's matchmaking question).
    hold=False: arrives now, whatever else is waiting (Staybnb guests are different people).
    """
    row = {
        'user_id': str(uid), 'character': character, 'week': week, 'body': body,
        'from_player': from_player, 'replies': replies, 'replied_with': None,
        'read_at': datetime.now(timezone.utc).isoformat() if from_player else None,
        'created_at': datetime.now(timezone.utc).isoformat(),
    }
    if replies and not from_player and hold:
        waiting = _waiting(uid, character)
        if waiting:
            if sum(1 for w in waiting if w.get('held')) >= MAX_HELD and not keep:
                return None
            return supabase.table('cast_messages').insert({**row, 'held': True}).execute().data[0]
    if push_due_at:  # jobs/cast_pushes.py sends it then, if it's still unread
        try:
            return supabase.table('cast_messages').insert({**row, 'push_due_at': push_due_at.isoformat()}).execute().data[0]
        except Exception as e:  # the column isn't there yet: the text matters more than its push
            if 'push_due_at' not in str(e):
                raise
            logger.warning('cast_messages.push_due_at is missing: run migration 20261214000000')
    return supabase.table('cast_messages').insert(row).execute().data[0]


def _opt(id_, label, response, rel=0, sanity=0, cash=0, then=None, remember=None):
    """`then`: their answer is a question itself, with these replies. `remember`: a topic they bring up later."""
    return {'id': id_, 'label': label, 'response': response, 'rel': rel, 'sanity': sanity, 'cash': cash,
            **({'then': then} if then else {}), **({'remember': remember} if remember else {})}


INTROS = {
    'mom': ("hi sweetie!! did you eat today? call your mother 😘", [
        _opt('a', 'Yes mum ❤️', 'good. was there a vegetable. crisps are not a vegetable', then=[
            _opt('a', 'There was a tomato', "one tomato. it's a start. I love you", rel=3),
            _opt('b', 'Crisps are potatoes', "you got that from your father. eat a carrot, for me", rel=2, sanity=1),
        ]),
        _opt('b', 'define "eat"', "a meal. on a plate. sitting down. when was the last one", then=[
            _opt('a', 'Does toast count?', "with something ON it, yes. I'm sending you soup recipes. don't argue", rel=3, sanity=1),
            _opt('b', "I'll cook tonight", "send me a photo. I'll know if it's from the internet", rel=4),
        ]),
    ]),
    'bestie': ("yo. adulting update?? are we thriving or surviving 💀", [
        _opt('a', 'Surviving. Barely.', "same. I had cereal for dinner. what's the plan, do we have a plan", then=[
            _opt('a', 'Get rich, somehow', "love it. no notes. we ride at dawn (to the discount aisle)", rel=3, sanity=2),
            _opt('b', 'One week at a time', "wise. annoying, but wise. I'm here for all of them", rel=3, sanity=2),
        ]),
        _opt('b', 'Thriving obviously', "liar. what's in your fridge right now. be specific", then=[
            _opt('a', 'Half a lemon', "HALF A LEMON. ok we're the same person. we've got this", rel=3, sanity=2),
            _opt('b', 'I have a meal plan', "who are you and where is my best friend. (teach me)", rel=2, sanity=1),
        ]),
    ]),
}


# Jordan asks who you are and who you're into, by text, after your first week: answering starts the
# romance events (app/game/story.py). The "Your life" card on the Life tab asks the same, as a fallback.
WHO_ASK = "ok real question. I'm setting you up with someone 😏 first things first: you're a..."
INTO_ASK = "love that. and who are we looking for?"


def _ask_identity(uid, d, week):
    """Jordan's question, once per life, if you haven't answered it anywhere yet."""
    if ((d or {}).get('identity') or {}).get('into'):
        return False
    asked = supabase.table('cast_messages').select('id').eq('user_id', str(uid)).eq('character', 'bestie') \
        .eq('body', WHO_ASK).limit(1).execute().data
    if asked:
        return False
    # It starts the love story, so it doesn't wait behind his welcome text: one they never answered closes.
    # Only a conversation they're in the middle of (or another open question of his) comes first.
    waiting = supabase.table('cast_messages').select('id, body, held').eq('user_id', str(uid)).eq('character', 'bestie') \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute().data or []
    here = [m for m in waiting if not m.get('held')]
    hello = [m['id'] for m in here if m['body'] == INTROS['bestie'][0]]
    if hello:
        supabase.table('cast_messages').update({'replied_with': '_none'}).in_('id', hello).is_('replied_with', 'null').execute()
    send(uid, 'bestie', WHO_ASK, week=week, push_due_at=datetime.now(timezone.utc) + PUSH_DELAY, keep=True, hold=len(here) > len(hello), replies=[
        {**_opt('a', 'A guy', 'noted 📝', rel=2), 'action': 'gender:guy'},
        {**_opt('b', 'A girl', 'noted 📝', rel=2), 'action': 'gender:girl'},
    ])
    return True


def _identity_reply(uid, action, week):
    """What happens after answering Jordan: the second question, or the matchmaking starts."""
    from app.game import story
    kind, _, value = (action or '').partition(':')
    if kind == 'gender':
        story.set_gender(uid, value)
        # hold=False: it's the second half of the question just answered, ahead of anything waiting.
        send(uid, 'bestie', INTO_ASK, week=week, hold=False, replies=[
            {**_opt('a', 'Girls', "say less. I know someone 👀", rel=3, sanity=2), 'action': 'into:girls'},
            {**_opt('b', 'Guys', "say less. I know someone 👀", rel=3, sanity=2), 'action': 'into:guys'},
        ])
    elif kind == 'into':
        gender = (story.load(uid)[0].get('identity') or {}).get('gender') or 'guy'
        story.set_identity(uid, gender, value)


def ensure_intros(uid):
    """A first-time player's phone shouldn't be empty. Unread an hour later, they reach the phone like any other text."""
    any_msg = supabase.table('cast_messages').select('id').eq('user_id', str(uid)).limit(1).execute().data
    if any_msg:
        return
    for character, (body, replies) in INTROS.items():
        send(uid, character, body, week=None, replies=replies, push_due_at=datetime.now(timezone.utc) + PUSH_DELAY)


def _was_sent(template, recent):
    """Has this line gone out lately? A line with {age}, {what}, {kid}... counts whatever was filled in."""
    # ({age}th goes out as 21st, 22nd...: see _fill)
    pattern = re.sub(r'\\\{\w+\\\}(?:th\b|TH\b)?', '.+', re.escape(template))
    return any(re.fullmatch(pattern, body, re.DOTALL) for body in recent)


def _ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _fill(text, fill):
    if not text:
        return text
    for key, value in fill.items():
        if key == 'age':        # "happy {age}th": 21st, 22nd, 23rd
            nth = _ordinal(int(value))
            text = text.replace('{age}th', nth).replace('{age}TH', nth.upper())
        text = text.replace('{' + key + '}', str(value))
    return text


def _replies(options, fill):
    """Written options as a text's replies. A sixth item holds the extras: {then: [options], remember: topic}."""
    out = []
    for id_, (label, response, rel, sanity, cash, *more) in zip('ab', options):
        extra = more[0] if more else {}
        out.append(_opt(id_, _fill(label, fill), _fill(response, fill), rel=rel, sanity=sanity, cash=cash,
                        then=_replies(extra['then'], fill) if extra.get('then') else None, remember=extra.get('remember')))
    return out


def _choose(lines, rng, recent, fill):
    fresh = [line for line in lines if not _was_sent(line[0], recent)]
    if not fresh:
        return None
    body, options = rng.choice(fresh)
    return _fill(body, fill), _replies(options, fill)


def _pick(character, situation, rng, recent, **fill):
    """(body, replies) for a line this player hasn't had in the last REPEAT_DAYS, or None if they've had them all."""
    return _choose(LINES.get((character, situation), []), rng, recent, fill)


CHAT_ODDS = 0.5     # a text out of the blue is a back-and-forth chat this often, while they have a fresh one


def _with_mum(d):
    """You have no place of your own, so you live with Mum (from the last deal's snapshot, moments.py)."""
    snap = (d or {}).get('snap')
    return bool(snap) and not (snap.get('rental') or snap.get('home') or snap.get('cohabiting'))


def _apart(d, week):
    """Your partner is in another city, or you're separated: nothing about sofas and Saturdays."""
    from app.game import story
    return 'separated' in ((d or {}).get('flags') or {}) or story.away(d or {}, week or 0)


def _chat(character, rng, recent, d, week=None):
    """(body, replies) for a chat with this person that fits your life and hasn't come up lately, or None."""
    lines = CHATS.get((character, 'chat'), [])
    if character == 'partner':
        p = d['partner']
        if _apart(d, week):
            return None
        lines = CHATS[('partner', 'chat_dating' if (p.get('stage') or 'dating') == 'dating' else 'chat_together')]
        if p.get('cohabiting'):
            lines = lines + CHATS[('partner', 'chat_home')]
    elif character == 'mom' and _with_mum(d):
        lines = [line for line in lines if line[0] not in NEEDS_OWN_PLACE]
    return _choose(lines, rng, recent, _names(d))


def _recall(d, week, present, rng, recent, full=lambda character: False):
    """
    Something from a few weeks ago that somebody brings up: ((topic, moment), character, body, replies), or None.
    `full`: this person has too many texts waiting for an answer already, so it keeps for another week.
    """
    for said in memories.due(d, week):
        topic = said[0]
        if (topic in OWN_PLACE_TOPICS and _with_mum(d)) or (topic in SHARED_HOME_TOPICS and not ((d or {}).get('partner') or {}).get('cohabiting')):
            continue
        for character, lines in RECALLS[topic].items():
            if character not in present or (character == 'partner' and _apart(d, week)):
                continue
            line = _choose(lines, rng, recent, _names(d))
            if line and not full(character):
                return (said, character, *line)
    return None


def _queue_full(uid, character):
    return sum(1 for w in _waiting(uid, character) if w.get('held')) >= MAX_HELD


def _save_memories(uid, week, new, said):
    """Keep what this week added, and strike off what's being brought up (first, so a retry never says it twice)."""
    from app.game import story
    story.mutate(uid, lambda d: memories.settle(d, week, random.Random(f'{uid}:{week}:memories'), new, said))


def _remember(uid, topic, character, week):
    """A reply they'll bring up again. Flavour: never fails the reply."""
    from app.game import story
    if character not in (RECALLS.get(topic) or {}):
        return
    try:
        # From the week you answer in, which can be long after the text came.
        clock = supabase.table('player_game_clock').select('week').eq('user_id', uid).limit(1).execute().data
        week = max(int(week or 0), int(clock[0]['week']) if clock else 0)
        story.mutate(uid, lambda d: memories.add(d, topic, week, random.Random(f'{uid}:{week}:{topic}')))
    except Exception as e:
        logger.error(f'Could not remember {topic} for {uid}: {e}')


def _names(d):
    """What lines can fill in from your life story."""
    exes = (d or {}).get('exes') or []
    kids = (d or {}).get('kids') or []
    gender = ((d or {}).get('identity') or {}).get('gender')
    ex = exes[-1]['name'] if exes else CAST['ex']['name']
    fiance = 'fiancée' if gender == 'girl' else 'fiancé'
    return {'ex': ex, 'EX': ex.upper(), 'kid': kids[-1]['name'] if kids else 'the baby',
            'spouse': 'wife' if gender == 'girl' else 'husband', 'fiance': fiance, 'FIANCE': fiance.upper()}


def recent_bodies(uid, now=None):
    """What the cast has texted this player in the last REPEAT_DAYS."""
    since = ((now or datetime.now(timezone.utc)) - timedelta(days=REPEAT_DAYS)).isoformat()
    rows = supabase.table('cast_messages').select('body').eq('user_id', str(uid)).eq('from_player', False) \
        .gte('created_at', since).limit(1000).execute().data or []
    return [r['body'] for r in rows]


def _week_texts(receipt, rel, present, rng, recent=(), d=None, nudge=None, recall=None):
    """
    Candidate texts for a finished week, most relevant first: (character, body, replies). recall: something
    from weeks ago (_recall), then nudge: a milestone nudge (milestones.py). Both come after the texts
    reacting to the week and before the casual ones.
    """
    out = []
    names = _names(d)
    p = (d or {}).get('partner')
    month = receipt.get('month_summary') or {}
    missed = [l for l in month.get('lines', []) if l.get('missed') and not l.get('error')]
    totals = receipt.get('totals') or {}
    cards = receipt.get('cards') or []

    def add(character, situation, **fill):
        line = _pick(character, situation, rng, recent, **{**names, **fill})
        if line:
            out.append((character, *line))

    if receipt.get('birthday'):
        if p:
            add('partner', 'birthday', age=receipt['birthday'])
        add('mom', 'birthday', age=receipt['birthday'])
        add('bestie', 'birthday', age=receipt['birthday'])

    # Your partner: when things are cold, that comes first; otherwise they notice a hard week.
    if p and int(p.get('score', 50)) < 40 and rng.random() < 0.6:
        add('partner', 'distant')
    elif p and (totals.get('sanity') or 0) <= -8:
        add('partner', 'rough')
    elif p and (totals.get('cash') or 0) <= -150 and p.get('stage') != 'dating':
        add('partner', 'broke')

    # Mum's own allowance missing is her business, not a bill: she asks if you're ok.
    allowance_missed = [l for l in missed if l['label'] == MOM_ALLOWANCE_MISSED]
    missed = [l for l in missed if l['label'] != MOM_ALLOWANCE_MISSED]
    allowance_paid = any(l.get('label') == MOM_ALLOWANCE and not l.get('missed') for l in month.get('lines', []))

    if allowance_missed and not missed:
        add('mom', 'missed_allowance')
    elif missed:
        what = missed[0]['label'].replace('Missed: ', '').replace('Missed rent: ', 'rent')
        add('mom', 'missed', what=what.lower())
        # Mum only lends when you're on good terms.
        if out and out[-1][0] == 'mom' and rel['mom'] < 50:
            for option in out[-1][2]:
                if option['cash'] > 0:
                    option.update(response="sweetie I can't right now. maybe call the bank?", rel=-2, sanity=-2, cash=0)
    elif receipt.get('is_payday_week') and rng.random() < 0.6:
        if p and p.get('cohabiting') and rng.random() < 0.5:
            add('partner', 'payday')
        elif allowance_paid and rng.random() < 0.6:
            add('mom', 'allowance')
        else:
            add('mom', 'payday')

    if (totals.get('sanity') or 0) <= -8:
        add('bestie', 'rough')
    elif (totals.get('cash') or 0) <= -150:
        add('bestie', 'broke')
    elif any(c.get('category') == 'social' and (c.get('cash') or 0) < 0 for c in cards):
        add('bestie', 'social')

    if recall:
        out.append(recall)
    if nudge:
        out.append(nudge)

    # Out of the blue. Shuffled, so the same person doesn't always get the free slot.
    odds = {'roommate': 0.35, 'ex': 0.2 if (totals.get('sanity') or 0) < 0 else 0.1, 'mom': 0.2, 'bestie': 0.25, 'partner': 0.5}
    chatty = [c for c, chance in odds.items() if c in present and rng.random() < chance]
    rng.shuffle(chatty)
    for character in chatty:
        chat = _chat(character, rng, recent, d, receipt.get('week')) if rng.random() < CHAT_ODDS else None
        if chat:
            out.append((character, *chat))
        elif character == 'partner':
            kids_home = any(k.get('lives_with', 'you') == 'you' for k in (d or {}).get('kids') or [])
            add('partner', 'parents' if kids_home and rng.random() < 0.5
                else 'casual_dating' if p.get('stage') == 'dating' else 'casual_together')
        elif character == 'mom' and (d or {}).get('mom') and rng.random() < 0.6:
            add('mom', 'stage_' + (d['mom'].get('stage') or 'working'))
        else:
            add(character, 'casual')
    return out


def _milestone_plan(uid, d, week, present):
    from app.game import milestones
    try:
        return milestones.plan(uid, d, week, present)
    except Exception as e:   # flavour: never lose the week's texts over it
        logger.error(f'Milestones failed for {uid} week {week}: {e}')
        return {'hits': [], 'nudge': None}


def _milestone_hits(plan, present, rng, recent, d):
    """
    Texts for milestones just hit: whoever owns it, and sometimes your ex heard about it.
    [(milestone or None for the ex, character, body, replies)]
    """
    from app.game import milestones
    out, names = [], _names(d)
    for key in plan['hits']:
        who = milestones.owner(key, present)
        line = _pick(who, f'hit_{key}', rng, recent, **names)
        if line:
            out.append((key, who, *line))
    big = [k for k in plan['hits'] if k in milestones.EX_WHAT]
    if big and 'ex' in present and rng.random() < milestones.EX_NOTICES:
        line = _pick('ex', 'noticed', rng, recent, **names, what=milestones.EX_WHAT[big[0]])
        if line:
            out.append((None, 'ex', *line))
    return out


def _milestone_nudge(plan, rng, recent, d):
    """(character, body, replies) for this week's nudge, its first reply opening the screen to act on it."""
    n = plan.get('nudge')
    if not n:
        return None
    situation = f"nudge_{n['key']}" + ('_warm' if n.get('warm') else '')
    line = _pick(n['character'], situation, rng, recent, **_names(d), **n['fill'])
    if not line:
        return None
    body, replies = line
    replies[0]['action'] = f"open:{n['link']}"
    return n['character'], body, replies


def _hold_hits(uid, keys, week):
    from app.game import milestones
    try:
        milestones.hold(uid, keys, week)
    except Exception as e:
        logger.error(f'Could not hold milestone texts {keys} for {uid}: {e}')


def _remember_nudge(uid, key, week, message_id):
    from app.game import milestones
    try:
        milestones.nudged(uid, key, week, message_id)
    except Exception as e:
        logger.error(f'Could not record the {key} nudge for {uid}: {e}')


MOM_ALLOWANCE = 'Allowance for Mum'                   # the month's receipt lines (app/game/mom.py)
MOM_ALLOWANCE_MISSED = 'Missed: allowance for Mum'


def _mom_news(d):
    """Mum's Freedom: has her stage changed since she last texted about it? 'reached_<stage>', 'slipped' or None."""
    from app.game.mom import STAGES
    m = (d or {}).get('mom')
    if not m:
        return None
    now, told = m.get('stage') or 'working', m.get('texted') or 'working'
    if now == told:
        return None
    return f'reached_{now}' if STAGES.index(now) > STAGES.index(told) else 'slipped'


def _tell_mom_news(uid, d, week, recent, push_at):
    """The week her stage changed, Mum texts about it first. Returns True if she sent something."""
    from app.game import story
    news = _mom_news(d)
    if not news:
        return False
    stage = d['mom'].get('stage') or 'working'

    def told(data):
        if not data.get('mom'):
            return False
        data['mom']['texted'] = stage

    story.mutate(uid, told)   # first, so a retry never sends it twice
    line = _pick('mom', news, random.Random(f'{uid}:{week}:mom'), recent, **_names(d))
    if not line:
        return False
    send(uid, 'mom', line[0], week=week, replies=line[1], push_due_at=push_at)
    return True


def react_to_week(uid, receipt):
    """Write this week's texts (at most MAX_TEXTS_PER_WEEK). Returns how many were sent."""
    uid = str(uid)
    week = receipt.get('week')
    try:
        d = _story(uid)
        rel = relationships(uid, d)
        present = present_cast(uid, d)
        rng = random.Random(f'{uid}:{week}:texts')
        sent, used = 0, set()
        push_at = datetime.now(timezone.utc) + PUSH_DELAY
        recent = recent_bodies(uid)
        if 'mom' in present and _tell_mom_news(uid, d, week, recent, push_at):
            used.add('mom')
            sent += 1

        # Life milestones: celebrate the ones just hit, then maybe one nudge (milestones.py).
        plan = _milestone_plan(uid, d, week, present)
        crowded = []
        for key, character, body, replies in _milestone_hits(plan, present, rng, recent, d):
            if sent >= MAX_TEXTS_PER_WEEK or character in used:
                if key:
                    crowded.append(key)   # they'll say it next week
                continue
            send(uid, character, body, week=week, replies=replies, push_due_at=push_at)
            used.add(character)
            sent += 1
        _hold_hits(uid, crowded, week)
        nudge = _milestone_nudge(plan, rng, recent, d)

        # Something they remember, from someone who hasn't texted this week yet.
        recall = _recall(d, week, [c for c in present if c not in used], random.Random(f'{uid}:{week}:recall'), recent,
                         full=lambda character: _queue_full(uid, character))
        chosen = []
        for character, body, replies in _week_texts(receipt, rel, present, rng, recent, d=d, nudge=nudge, recall=recall and recall[1:]):
            if sent + len(chosen) >= MAX_TEXTS_PER_WEEK:
                break
            if character in used or character not in present:
                continue
            chosen.append((character, body, replies))
            used.add(character)
        said = recall[0] if recall and recall[1:] in chosen else None
        try:
            new = memories.from_cards(receipt)
            if new or said or d.get('memories'):
                _save_memories(uid, week, new, said)
        except Exception as e:   # not struck off: they'd say it again next week, so it waits
            logger.error(f'Could not save memories for {uid} week {week}: {e}')
            chosen = [c for c in chosen if not (said and c == recall[1:])]
        for character, body, replies in chosen:
            row = send(uid, character, body, week=week, replies=replies, push_due_at=push_at)
            sent += 1
            if nudge and row and (character, body) == nudge[:2]:
                _remember_nudge(uid, plan['nudge']['key'], week, row.get('id'))
        # Jordan's matchmaking question, on top of the week's texts (it starts the romance events).
        _ask_identity(uid, d, week)
        return sent
    except Exception as e:  # texts are flavour: never fail the week over them
        logger.error(f'Cast texts failed for {uid} week {week}: {e}')
        return 0


MILESTONE_ORDER = ('baby', 'married', 'engaged', 'committed', 'met')


def milestone(uid, situations, d):
    """Your partner texts the moment something big happens (you met, it's official, engaged, married, a baby)."""
    for situation in MILESTONE_ORDER:
        if situation not in situations or not (d or {}).get('partner'):
            continue
        rng = random.Random()
        line = _pick('partner', situation, rng, recent_bodies(uid), **_names(d))
        if line:
            send(uid, 'partner', line[0], replies=line[1], push_due_at=datetime.now(timezone.utc) + PUSH_DELAY)
        return


def partner_became_ex(uid, score) -> list:
    """
    A breakup: the partner's thread becomes the ex's thread, and the ex starts where you two left off.
    Returns the ids of the texts that moved, the newest THREAD_LIMIT (all a chat ever shows), oldest first.
    """
    uid = str(uid)
    # What they were still asking was between a couple ("what's for dinner?"): it closes, and what never arrived goes.
    supabase.table('cast_messages').delete().eq('user_id', uid).eq('character', 'partner').eq('held', True).execute()
    supabase.table('cast_messages').update({'replied_with': '_none'}).eq('user_id', uid).eq('character', 'partner') \
        .eq('from_player', False).not_.is_('replies', 'null').is_('replied_with', 'null').execute()
    moved = supabase.table('cast_messages').update({'character': 'ex'}).eq('user_id', uid).eq('character', 'partner').execute().data or []
    current = relationships(uid, {}).get('ex', START_SCORE)
    adjust(uid, 'ex', int(score) - current, current=current)
    return [str(m['id']) for m in sorted(moved, key=lambda m: str(m.get('created_at') or ''))][-THREAD_LIMIT:]


def ex_became_partner(uid, texts=None, ended_at=None):
    """
    Back together: their texts move back to your partner's thread, and the ex's seat is a clean slate. Only
    theirs: `texts` (ids, from partner_became_ex) and anything since `ended_at`. Another ex's stay where they
    are, and so do all of them for a breakup from before these were kept.
    """
    uid = str(uid)

    def ex_texts():
        return supabase.table('cast_messages').update({'character': 'partner'}).eq('user_id', uid).eq('character', 'ex')
    if texts:
        ex_texts().in_('id', texts).execute()
    if ended_at:
        ex_texts().gt('created_at', ended_at).execute()
    current = relationships(uid, {}).get('ex', START_SCORE)
    adjust(uid, 'ex', START_SCORE - current, current=current)


class CastError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def reply(uid, message_id, reply_id):
    """Answer a text with one of its quick replies, once."""
    uid = str(uid)
    res = supabase.table('cast_messages').select('*').eq('id', message_id).eq('user_id', uid).limit(1).execute()
    if not res.data:
        raise CastError('NOT_FOUND', 'That text no longer exists.', 404)
    msg = res.data[0]
    option = next((o for o in (msg.get('replies') or []) if o['id'] == reply_id), None)
    if option is None:
        raise CastError('INVALID_REPLY', "That's not one of the replies.", 400)
    if msg.get('replied_with'):
        raise CastError('ALREADY_REPLIED', 'You already replied.', 409)

    if msg['character'] == 'business':
        from app.game import business
        hid = (option.get('fx') or {}).get('holding')
        if hid and not business.owned(uid, hid):        # before any money moves
            business.close_texts(uid, hid)
            raise CastError('ALREADY_REPLIED', "You don't own that business any more, so this one is closed.", 409)

    cash = Decimal(str(option.get('cash') or 0))
    if cash < 0 and BalanceService.get_current_balance(uid) < -cash:
        raise CastError('INSUFFICIENT_FUNDS', f"You can't afford that (${-cash:,.0f}).", 400)

    claimed = supabase.table('cast_messages').update({'replied_with': reply_id}) \
        .eq('id', message_id).is_('replied_with', 'null').execute()
    if not claimed.data:
        raise CastError('ALREADY_REPLIED', 'You already replied.', 409)

    name = people(uid).get(msg['character'], {}).get('name', 'them')
    try:
        if cash > 0:
            BalanceService.add_balance(uid, cash, f'From {name}', category='cast')
        elif cash < 0:
            BalanceService.subtract_balance(uid, -cash, f'For {name}', category='cast')
    except Exception:
        # Nothing happened, so the reply stays open.
        supabase.table('cast_messages').update({'replied_with': None}).eq('id', message_id).eq('replied_with', reply_id).execute()
        raise
    new_sanity = None
    if option.get('sanity'):
        new_sanity = supabase.rpc('adjust_sanity', {'p_user_id': uid, 'p_delta': int(option['sanity'])}).execute().data
    score = adjust(uid, msg['character'], option.get('rel') or 0)

    send(uid, msg['character'], option['label'], week=msg.get('week'), from_player=True)
    if option.get('response'):
        # In a chat their answer is a question too. It arrives now, ahead of anything held: that waits
        # until the chat is over (release_next).
        send(uid, msg['character'], option['response'], week=msg.get('week'), replies=option.get('then'), hold=False)
        mark_read(uid, msg['character'])
    if option.get('remember'):
        _remember(uid, option['remember'], msg['character'], msg.get('week'))
    if option.get('action'):
        _identity_reply(uid, option['action'], msg.get('week'))
    if msg['character'] in NO_RELATIONSHIP:
        try:
            if msg['character'] == 'business':
                from app.game import business
                business.apply_reply(uid, msg, option)
            elif msg['character'] == 'startup':
                from app.game import startup
                startup.apply_reply(uid, msg, option)
            else:
                from app.game import staybnb
                staybnb.apply_reply(uid, msg, option)
        except Exception as e:   # the reply is sent either way; log what didn't apply
            logger.error(f'{msg["character"]} reply for {uid} failed: {e}', exc_info=True)
    release_next(uid, msg['character'])
    return {
        'relationship': _relationship(msg['character'], score),
        'effects': {'cash': float(cash), 'sanity': int(option.get('sanity') or 0), 'rel': int(option.get('rel') or 0)},
        'new_sanity': new_sanity,
    }


def release_next(uid, character, week=None):
    """
    You answered: their next held question arrives now (if nothing else from them is waiting on you).
    Owner texts are re-dated to the week they arrive (`week`, else the clock's), so their time to answer starts then.
    """
    waiting = _waiting(uid, character)
    if not waiting or any(not w.get('held') for w in waiting):
        return None
    nxt = supabase.table('cast_messages').select('id').eq('user_id', str(uid)).eq('character', character) \
        .eq('held', True).order('created_at').limit(1).execute().data
    if not nxt:
        return None
    now = datetime.now(timezone.utc)
    upd = {
        'held': False, 'read_at': None, 'created_at': (now + timedelta(seconds=1)).isoformat(),
        'push_due_at': (now + PUSH_DELAY).isoformat(), 'pushed_at': None,
    }
    if character in ('business', 'startup'):
        if week is None:   # the week you're on now; owner texts carry the week just played
            clock = supabase.table('player_game_clock').select('week').eq('user_id', str(uid)).limit(1).execute().data
            week = int(clock[0]['week']) - 1 if clock else None
        if week is not None:
            upd['week'] = week
    supabase.table('cast_messages').update(upd).eq('id', nxt[0]['id']).execute()
    return nxt[0]['id']


def mark_read(uid, character):
    supabase.table('cast_messages').update({'read_at': datetime.now(timezone.utc).isoformat()}) \
        .eq('user_id', str(uid)).eq('character', character).is_('read_at', 'null').execute()


# --- views ----------------------------------------------------------------------------

def threads(uid):
    return inbox(uid)['threads']


def inbox(uid):
    """
    The texts list and its unread badge in one go. The reads that don't depend on each other run at once:
    this used to be about 12 trips to the database one after another (the life story and the cast were
    each loaded twice, once for the list and once for the badge).
    """
    uid = str(uid)
    _, d = parallel(lambda: ensure_intros(uid), lambda: _story(uid))   # intros land before the messages are read
    rel, msgs, present, unread_rows = parallel(
        lambda: relationships(uid, d),
        lambda: supabase.table('cast_messages').select('*').eq('user_id', uid).neq('held', True)
        .order('created_at', desc=True).limit(200).execute().data or [],
        lambda: present_cast(uid, d),
        lambda: _unread_rows(uid),
    )
    who = people(uid, d)
    out = []
    for key in present:
        mine = [m for m in msgs if m['character'] == key]
        last = mine[0] if mine else None
        out.append({
            'character': key, **who[key],
            'relationship': _relationship(key, rel[key]),
            'last': {'body': last['body'], 'from_player': last['from_player'], 'created_at': last['created_at']} if last else None,
            'unread': sum(1 for m in mine if not m['from_player'] and not m.get('read_at')),
            'awaiting_reply': any(m.get('replies') and not m.get('replied_with') for m in mine),
        })
    out.sort(key=lambda t: (t['last'] or {}).get('created_at') or '', reverse=True)
    here = set(present)
    return {'threads': out, 'unread': sum(1 for r in unread_rows if r['character'] in here)}


THREAD_LIMIT = 60


def thread(uid, character, read=True):
    """One conversation. Opening it marks it read; read=False only looks (the app loading it ahead of a tap)."""
    uid = str(uid)
    if character not in CAST:
        raise CastError('NOT_FOUND', 'Unknown contact.', 404)
    d, msgs, scores = parallel(
        lambda: _story(uid),
        lambda: supabase.table('cast_messages').select('*').eq('user_id', uid).eq('character', character).neq('held', True)
        .order('created_at', desc=True).limit(THREAD_LIMIT).execute().data or [],
        lambda: relationships(uid, {}),      # your partner's score is in the story, below
    )
    if character == 'partner' and not d.get('partner'):
        raise CastError('NOT_FOUND', 'Unknown contact.', 404)
    # Nothing unread: no need to wait for a save. (A full page may have older unread ones behind it.)
    if read and (len(msgs) >= THREAD_LIMIT or any(not m['from_player'] and not m.get('read_at') for m in msgs)):
        mark_read(uid, character)
    rel = int(d['partner'].get('score', START_SCORE)) if character == 'partner' else scores[character]
    return {
        'character': character, **people(uid, d)[character],
        'relationship': _relationship(character, rel),
        'messages': list(reversed(msgs)),
    }


def _unread_rows(uid):
    return supabase.table('cast_messages').select('id, character').eq('user_id', str(uid)).eq('from_player', False) \
        .neq('held', True).is_('read_at', 'null').execute().data or []


def unread_count(uid):
    """Unread texts you can actually open: someone who left your life has no thread to clear them."""
    rows, present = parallel(lambda: _unread_rows(uid), lambda: set(present_cast(uid)))
    return sum(1 for r in rows if r['character'] in present)


def reset(uid):
    """New life, new relationships."""
    parallel(*[(lambda t=t: supabase.table(t).delete().eq('user_id', str(uid)).execute()) for t in ('player_relationships', 'cast_messages')])
