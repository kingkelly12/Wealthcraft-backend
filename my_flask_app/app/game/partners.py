"""
The people players can date: 50 made-up characters (partners.json), each with a job and side gig from the
Jobs screen, a bio, a family and, once uploaded, four photos.

A life story keeps only who it is ('key', plus the name, gender and drawn face); everything else is read from
here, so a wording or photo change reaches every player at once. Relationships from before the list have no
key: names are unique, so they're matched by name.

Photos live in the public `avatars` bucket under partners/. A person's show once their entry has "photos": four random
codes, for the profile picture and photos 1 to 3, used in the file names: <key>-profile-<code>.jpg, <key>-1-<code>.jpg, each
with a small copy ending -sm.jpg. The code is what keeps a locked photo locked: without one its address could be worked out
from an open one. Replacing a photo takes a new code, so phones fetch the new file.
"""
import json
import logging
from pathlib import Path

from flask import current_app

from app import supabase

logger = logging.getLogger(__name__)

PEOPLE = {p['key']: p for p in json.loads((Path(__file__).parent / 'partners.json').read_text(encoding='utf-8'))}
_BY_NAME = {(p['name'], p['gender']): p for p in PEOPLE.values()}

# The drawn face (until there's a photo) in roughly the right skin tone: indexes of SKIN in the app's Avatar.tsx.
_SKIN = [('black skin', 5), ('chocolate skin', 4), ('brown skin', 3), ('(Black)', 4), ('Afro-', 4), ('Indian', 3),
         ('mixed', 2), ('Latin', 2), ('Asian', 1), ('white', 0)]

# Each photo opens at a stage, and stays open at the ones after it.
PHOTOS = [('dating', 'At work'), ('committed', 'On the side gig'), ('engaged', 'Day off')]
UNLOCKS = {'committed': "When it's official", 'engaged': 'When you get engaged'}

# Life events whose words say more about the partner than their effects in the database do: who you meet, or
# something in the partner's own life. {title: (what to add to each 'meet', steps to add)}
_EVENTS = {
    'The Second Chance': ({'again': True}, []),           # "You start dating {ex} again"
    'The Office Crush': ({'colleague': True}, []),        # they work where you do
    'The Job Loss': ({}, [{'act': 'partner_job_loss', 'w': 8}]),
}


def effects_for(title, effects):
    """A choice's effects, with what the event says about the partner added (the originals aren't changed)."""
    if title not in _EVENTS:
        return effects
    meeting, extra = _EVENTS[title]

    def mark(steps):
        return [{**s, **(meeting if s.get('act') == 'meet' else {}), **{k: mark(s[k]) for k in ('do', 'else') if s.get(k)}} for s in steps]
    return mark(effects) + extra


def find(p):
    """The character behind a story's partner or ex, or None (a name from before the list)."""
    if not p:
        return None
    return PEOPLE.get(p.get('key')) or _BY_NAME.get((p.get('name'), p.get('gender')))


def skin(person) -> int:
    return next((i for word, i in _SKIN if word in person['background']), 3)


def working(p, week) -> bool:
    """They're on the list and not between jobs, so an event can be about their work."""
    return bool(find(p)) and int(p.get('no_job_until') or 0) <= int(week or 0)


def words(p):
    """What events can say about a partner: {partner_job}, {partner_brother}... (plain words for someone not on the list)."""
    person = find(p)
    if not person:
        return {'partner_job': 'their job', 'partner_gig': 'a side gig', 'partner_mum': 'their mum', 'partner_dad': 'their dad',
                'partner_sister': 'their sister', 'partner_brother': 'their brother', 'partner_likes': 'the little things',
                'partner_dislike': 'being rushed'}
    sibling = lambda word: next(s['name'] for s in person['siblings'] if word in s['relation'])
    mid = lambda text: text[0].lower() + text[1:]   # it goes in the middle of a sentence
    return {'partner_job': person['job'], 'partner_gig': person['gig'], 'partner_mum': person['parents'][0],
            'partner_dad': person['parents'][1], 'partner_sister': sibling('sister'), 'partner_brother': sibling('younger brother'),
            'partner_likes': mid(person['likes']), 'partner_dislike': mid(person['dislikes'])}


def pick(gender, rng, exes=(), avoid=(), field=None):
    """
    Someone new: never an ex, and not someone a friend is already with unless there's nobody else.
    field: your line of work, for a colleague (anyone, if nobody suitable does it).
    """
    past = {x['key'] for x in map(find, exes) if x}
    everyone = [p for p in PEOPLE.values() if p['gender'] == gender]
    fresh = [p for p in everyone if p['key'] not in past] or everyone
    free = [p for p in fresh if p['key'] not in avoid] or fresh
    return rng.choice([p for p in free if field and p['field'] == field] or free)


def taken_around(uid) -> set:
    """Who the people around you (your squad and who you follow) are with. Empty if that can't be read."""
    try:
        uid = str(uid)
        near = {str(f['following_id']) for f in supabase.table('user_follows').select('following_id').eq('follower_id', uid)
                .limit(200).execute().data or []}
        sq = supabase.table('squad_members').select('squad_id').eq('user_id', uid).limit(1).execute().data
        if sq:
            near |= {str(m['user_id']) for m in supabase.table('squad_members').select('user_id')
                     .eq('squad_id', sq[0]['squad_id']).execute().data or []}
        near.discard(uid)
        if not near:
            return set()
        rows = supabase.table('player_story').select('data').in_('user_id', sorted(near)).execute().data or []
        return {x['key'] for x in (find((r.get('data') or {}).get('partner')) for r in rows) if x}
    except Exception as e:
        logger.warning(f'Could not read who is with whom around {uid}: {e}')
        return set()


# --- photos ---------------------------------------------------------------------------

def _photo(person, i, small=False):
    """Photo i's address (0 is the profile picture), or None until it's uploaded."""
    codes = person.get('photos')
    base = current_app.config.get('SUPABASE_URL') if codes else None
    if not base:
        return None
    return f"{base.rstrip('/')}/storage/v1/object/public/avatars/partners/{person['key']}-{i or 'profile'}-{codes[i]}{'-sm' if small else ''}.jpg"


def face(p):
    """
    The avatar to send for a partner or ex: the drawn one in the skin tone on their page (older ones were drawn
    in any), with their 'photo' when they have one.
    """
    person, avatar = find(p), p.get('avatar')
    if not person:
        return avatar
    photo = _photo(person, 0, small=True)
    if not avatar and not photo:
        return avatar
    return {**(avatar or {}), 'skin': skin(person), **({'photo': photo} if photo else {})}


def details(p, week, away=False):
    """Everything on a partner's own page beyond the relationship. None for someone who isn't on the list.
    away: they took a job in another city (long distance)."""
    from app.game.story import STAGES
    person = find(p)
    if not person:
        return None
    reached = STAGES.index(p['stage']) if p.get('stage') in STAGES else 1
    photos = []
    for i, (stage, label) in enumerate(PHOTOS, 1):
        locked = reached < STAGES.index(stage)
        # A locked photo's address isn't sent, and can't be guessed (see the top of this file).
        photos.append({'label': label, 'locked': locked, 'unlocks': UNLOCKS.get(stage) if locked else None,
                       'small': None if locked else _photo(person, i, small=True), 'full': None if locked else _photo(person, i)})
    return {
        **{k: person[k] for k in ('key', 'job', 'gig', 'bio', 'likes', 'dislikes', 'parents', 'siblings')},
        'between_jobs': not working(p, week),
        'away': bool(away),
        'photo_full': _photo(person, 0),
        'photos': photos,
    }
