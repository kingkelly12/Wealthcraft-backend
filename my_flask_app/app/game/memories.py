"""
The cast remembers. What a player says in a chat, does on an everyday card, or goes through (moments.py)
is brought up by somebody a few weeks later. The words are in cast_chats.py.

In the life story (story.py), so a new life forgets it all:
    memories  [{t: topic, due: from this week on, with: name}]   things to bring up. `with`: the partner or ex it
              was said to, so a new partner never brings up what you told the last one
    recalled  {moment: the week it happened}         moments somebody has already asked about
"""
from app.game.cast_chats import CARD_TOPICS, MOMENT_TOPICS, RECALLS

DELAY = (3, 6)        # weeks before somebody brings it up
ASK_AFTER = 1         # a big change: they ask from the week after it was noticed...
ASK_WITHIN = 6        # ...and not once it's old news
TOO_LATE = 12         # not brought up this long after it was due: forgotten
MAX_KEPT = 10


def _now(d, who):
    """The name in a seat that changes hands (partner, ex); None for everybody else."""
    if who == 'partner':
        return ((d or {}).get('partner') or {}).get('name')
    if who == 'ex':
        exes = (d or {}).get('exes') or []
        return exes[-1]['name'] if exes else 'Riley'
    return None


def add(d, topic, week, rng):
    """Keep a topic in the story `d` (the newest word on it wins)."""
    if topic not in RECALLS:
        return False
    kept = [m for m in d.get('memories') or [] if m['t'] != topic and _twin(m['t']) != _twin(topic)]
    name = _now(d, next(iter(RECALLS[topic])))
    d['memories'] = (kept + [{'t': topic, 'due': int(week or 0) + rng.randint(*DELAY), **({'with': name} if name else {})}])[-MAX_KEPT:]


def _twin(topic):
    """gig_yes and gig_no are the same thing: only the latest answer counts."""
    return topic.rsplit('_', 1)[0] if topic.endswith(('_yes', '_no')) else topic


def from_cards(receipt) -> list:
    """Topics from the everyday cards just played."""
    keys = [(c.get('key'), c.get('side')) for c in receipt.get('cards') or []]
    return [CARD_TOPICS[k] for k in keys if k in CARD_TOPICS]


def due(d, week) -> list:
    """What could be brought up now, best first: [(topic, moment or None)]."""
    week, moments, asked = int(week or 0), (d or {}).get('moments') or {}, (d or {}).get('recalled') or {}
    out = [(topic, name) for name, topic in MOMENT_TOPICS.items()
           if name in moments and asked.get(name) != moments[name]['week'] and ASK_AFTER <= week - int(moments[name]['week']) <= ASK_WITHIN
           and moments[name].get('how') != 'quit']      # you chose to leave: "it just sucks" would be wrong
    kept = sorted((m for m in (d or {}).get('memories') or [] if m['due'] <= week <= m['due'] + TOO_LATE), key=lambda m: m['due'])
    return out + [(m['t'], None) for m in kept if m['t'] in RECALLS
                  and (not m.get('with') or m['with'] == _now(d, next(iter(RECALLS[m['t']]))))]


def settle(d, week, rng, new=(), said=None) -> bool:
    """After a week: keep the new topics, drop what was brought up (`said`: one of due()) or is forgotten. False if nothing changed."""
    before = (list(d.get('memories') or []), dict(d.get('recalled') or {}))
    if said:
        topic, moment = said
        if moment:
            d.setdefault('recalled', {})[moment] = ((d.get('moments') or {}).get(moment) or {}).get('week')
        else:
            d['memories'] = [m for m in d.get('memories') or [] if m['t'] != topic]
    d['memories'] = [m for m in d.get('memories') or [] if week <= m['due'] + TOO_LATE]
    for topic in new:
        add(d, topic, week, rng)
    return (d['memories'], d.get('recalled') or {}) != before
