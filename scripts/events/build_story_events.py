"""
Life events with consequences (app/game/story.py), written as plain text:

* scripts/events/story/*.txt: new events.

    # Title | type | icon | conditions | season
    Description (one line). May use {partner}, {he}/{him}/{his}, {ex}, {kid}... (story_text.TOKENS)
    - Choice label | cost | benefit | sanity | income | Outcome text
    > effects (optional, one line)
    - Choice label | cost | benefit | sanity | income | Outcome text
    > effects

  conditions: comma separated, e.g. "stage:dating, partner<45" or "followup" (dealt only as a
  follow-up). Effects and conditions: see my_flask_app/app/game/story_text.py.

* scripts/events/upgrades/*.txt: consequences for events already in the game, matched by title
  and choice label (both exactly as they are live).

    @ Existing Title | conditions (optional)
    New description (optional line)
    - Existing choice label | new outcome text (optional)
    > effects

Run:  python3 scripts/events/build_story_events.py > supabase/migrations/<date>_story_events.sql
      python3 scripts/events/build_story_events.py --count     (what's written so far)
      python3 scripts/events/build_story_events.py --only 14_money_lessons.txt > ...   (one file's new events)
The SQL is safe to re-run, and re-running it applies edits: new events are added once (by title)
and then updated in place, so fix text and effects here and run it again. Never rename a choice
label once live (it's how a choice is found).
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'my_flask_app', 'app', 'game'))
import story_text  # noqa: E402  (plain module: no app or database needed)

PARTNERS = {p['key'] for p in json.load(open(os.path.join(ROOT, 'my_flask_app', 'app', 'game', 'partners.json'), encoding='utf-8'))}
TYPES = {'neutral', 'challenge', 'opportunity', 'emergency'}
EDITOR_TRAP = re.compile(r'\b(?:into|table)\s+([\w.]+)', re.I)   # the Supabase SQL Editor misreads these
SEASON = re.compile(r'^(\d\d-\d\d)\.\.(\d\d-\d\d) (.+) (\S+)$')
TOKEN = re.compile(r'\{(\w+)\}')
STORY_MARKER = '-- === Story events'


def _blocks(path):
    return [b.strip() for b in re.split(r'\n\s*\n', open(path, encoding='utf-8').read()) if b.strip()]


def _text_errors(where, texts):
    errs = []
    for t in texts:
        if EDITOR_TRAP.search(t):
            errs.append(f'{where}: reword "{EDITOR_TRAP.search(t).group(0)}" (the SQL Editor trips on it)')
        for tok in TOKEN.findall(t):
            if tok not in story_text.TOKENS:
                errs.append(f'{where}: unknown token {{{tok}}}')
    return errs


def _effects(where, line, errors):
    try:
        return story_text.compile_effects(line)
    except story_text.EffectError as e:
        errors.append(f'{where}: {e}')
        return None


def _conditions(where, field, errors):
    conds = [c.strip() for c in field.split(',') if c.strip()]
    for c in conds:
        if not story_text.condition_ok(c):
            errors.append(f'{where}: unknown condition "{c}"')
    return conds


def _says(steps):
    return [s['say'] for s in story_text.walk(steps) if 'say' in s]


def parse_new():
    events, errors = [], []
    for path in sorted(glob.glob(os.path.join(HERE, 'story', '*.txt'))):
        name = os.path.basename(path)
        for b in _blocks(path):
            lines = [l.rstrip() for l in b.splitlines()]
            head = [x.strip() for x in lines[0].lstrip('#').split('|')]
            where = f'{name}: {head[0]}'
            if not lines[0].startswith('#') or len(head) != 5 or len(lines) < 4:
                errors.append(f'{where}: needs "# Title | type | icon | conditions | season", a description and 2 choices')
                continue
            title, typ, icon, cond_field, season = head
            choices = []
            for line in lines[2:]:
                if line.startswith('>'):
                    if not choices or choices[-1]['effects'] is not None:
                        errors.append(f'{where}: an effects line goes right under its choice')
                        continue
                    choices[-1]['effects'] = _effects(where, line, errors) or []
                    continue
                parts = [x.strip() for x in line.lstrip('-').split('|')]
                if not line.startswith('-') or len(parts) != 6:
                    errors.append(f'{where}: a choice needs 6 fields: {line[:60]}')
                    continue
                label, cost, benefit, sanity, income, outcome = parts
                try:
                    choices.append({'label': label, 'outcome': outcome, 'cost': float(cost), 'benefit': float(benefit),
                                    'sanity': int(sanity), 'income': float(income), 'effects': None})
                except ValueError:
                    errors.append(f'{where}: numbers expected in "{line[:60]}"')
            if len(choices) != 2:
                errors.append(f'{where}: exactly 2 choices')
                continue
            m = SEASON.match(season) if season else None
            if typ not in TYPES:
                errors.append(f'{where}: type "{typ}"')
            if season and not m:
                errors.append(f'{where}: season "{season}"')
            for c in choices:
                if c['cost'] < 0 or c['benefit'] < 0:
                    errors.append(f'{where}: negative cost or benefit')
                if not -10 <= c['sanity'] <= 10:
                    errors.append(f'{where}: sanity {c["sanity"]} out of -10..10')
            conds = _conditions(where, cond_field, errors)
            texts = [title, lines[1]] + [x for c in choices for x in (c['label'], c['outcome'])] \
                + [s for c in choices for s in _says(c['effects'])]
            errors += _text_errors(where, texts)
            if {'job', 'Job', 'company', 'Company'} & {t for x in texts for t in TOKEN.findall(x)} \
                    and not any(c in ('employed',) or c.split(':')[0] in ('field', 'level', 'tenure') for c in conds):
                errors.append(f'{where}: {{job}}/{{company}} need a main job: add "employed" (or field:, level:, tenure:)')
            if story_text.PARTNER_TOKENS & {t for x in texts for t in TOKEN.findall(x)} \
                    and not any(c in ('partner_known', 'partner_working') or c.startswith('partner_is:') for c in conds):
                errors.append(f"{where}: what's on a partner's page needs partner_known (or partner_working)")
            errors += [f'{where}: nobody has the key "{c[11:]}"' for c in conds if c.startswith('partner_is:') and c[11:] not in PARTNERS]
            events.append({'title': title, 'description': lines[1].strip(), 'type': typ, 'icon': icon or 'Zap',
                           'conditions': conds, 'season': m.groups() if m else None, 'choices': choices, 'file': name})
    return events, errors


def parse_upgrades():
    ups, errors = [], []
    for path in sorted(glob.glob(os.path.join(HERE, 'upgrades', '*.txt'))):
        name = os.path.basename(path)
        for b in _blocks(path):
            lines = [l.rstrip() for l in b.splitlines()]
            head = [x.strip() for x in lines[0].lstrip('@').split('|')]
            where = f'{name}: {head[0]}'
            if not lines[0].startswith('@') or len(head) > 2:
                errors.append(f'{where}: needs "@ Existing Title | conditions"')
                continue
            title, cond_field = head[0], (head[1] if len(head) == 2 else '')
            description, choices = None, []
            for line in lines[1:]:
                if line.startswith('>'):
                    if not choices or choices[-1]['effects'] is not None:
                        errors.append(f'{where}: an effects line goes right under its choice')
                        continue
                    choices[-1]['effects'] = _effects(where, line, errors) or []
                elif line.startswith('-'):
                    label, _, outcome = line[1:].partition('|')
                    choices.append({'label': label.strip(), 'outcome': outcome.strip() or None, 'effects': None})
                elif description is None and not choices:
                    description = line.strip()
                else:
                    errors.append(f'{where}: unexpected line: {line[:60]}')
            conds = _conditions(where, cond_field, errors)
            texts = [description or ''] + [c['outcome'] or '' for c in choices] + [s for c in choices for s in _says(c['effects'])]
            errors += _text_errors(where, texts)
            ups.append({'title': title, 'conditions': conds, 'description': description, 'choices': choices, 'file': name})
    return ups, errors


def existing_titles():
    """Titles in the seed before the story events (which this builder appends after STORY_MARKER)."""
    text = open(os.path.join(ROOT, 'supabase', 'seed_life_events.sql'), encoding='utf-8').read().split(STORY_MARKER)[0]
    return {m.group(1).replace("''", "'") for m in re.finditer(r"SELECT (?:gen_random_uuid\(\), )?'((?:[^']|'')*)', '", text)}


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def qj(v):
    # Typed even when null: a VALUES column of bare nulls would be text, which jsonb won't take.
    return 'null::jsonb' if v is None else f"{q(json.dumps(v, ensure_ascii=False, separators=(',', ':')))}::jsonb"


def num(x):
    return f'{x:g}'


def sql(events, ups):
    out = [f'''-- =============================================================================
-- Life events with consequences: {len(events)} new, {len(ups)} upgraded (written in
-- scripts/events/story/ and scripts/events/upgrades/; generated by
-- scripts/events/build_story_events.py). Live as soon as this runs.
-- Needs migration 20261227000000_life_story.sql. Safe to re-run; re-running applies edits.
-- =============================================================================

begin;
''']
    for n, e in enumerate(events, 1):
        major = story_text.is_major([c['effects'] for c in e['choices']])
        season = e['season']
        cols = 'title, description, event_type, impact_cash, impact_income, impact_expenses, impact_sanity, icon_name, is_active, conditions, major'
        vals = f"{q(e['title'])}, {q(e['description'])}, {q(e['type'])}, 0, 0, 0, 0, {q(e['icon'])}, true, {qj(e['conditions'] or None)}, {str(major).lower()}"
        sets = (f"description = {q(e['description'])}, event_type = {q(e['type'])}, icon_name = {q(e['icon'])}, "
                f"conditions = {qj(e['conditions'] or None)}, major = {str(major).lower()}")
        if season:
            start, end, label, emoji = season
            cols += ', season_start, season_end, season_label, season_emoji, pack'
            vals += f", {q(start)}, {q(end)}, {q(label)}, {q(emoji)}, {q(label)}"
            sets += (f", season_start = {q(start)}, season_end = {q(end)}, season_label = {q(label)}, "
                     f"season_emoji = {q(emoji)}, pack = {q(label)}")
        rows = ',\n'.join(f"    ({q(c['label'])}, {q(c['outcome'])}, {num(c['cost'])}, {num(c['benefit'])}, {i}, {c['sanity']}, {num(c['income'])}, {qj(c['effects'])})"
                          for i, c in enumerate(e['choices'], 1))
        updates = '\n'.join(
            f"UPDATE life_event_choices c SET outcome_description = {q(c['outcome'])}, cost = {num(c['cost'])}, benefit = {num(c['benefit'])}, "
            f"impact_sanity = {c['sanity']}, impact_income = {num(c['income'])}, effects = {qj(c['effects'])}\n"
            f"FROM life_events e WHERE c.life_event_id = e.id AND e.title = {q(e['title'])} AND c.choice_label = {q(c['label'])};"
            for c in e['choices'])
        out.append(f'''-- {n}. {e['title']}
WITH e AS (
    INSERT INTO life_events ({cols})
    SELECT {vals}
    WHERE NOT EXISTS (SELECT 1 FROM life_events WHERE title = {q(e['title'])})
    RETURNING id
)
INSERT INTO life_event_choices (id, life_event_id, choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects)
SELECT gen_random_uuid(), e.id, v.* FROM e CROSS JOIN (VALUES
{rows}
) AS v(choice_label, outcome_description, cost, benefit, choice_order, impact_sanity, impact_income, effects);
UPDATE life_events SET {sets} WHERE title = {q(e['title'])};
{updates}
''')
    for n, u in enumerate(ups, 1):
        major = story_text.is_major([c['effects'] for c in u['choices']])
        sets = [f"conditions = {qj(u['conditions'] or None)}", f"major = {str(major).lower()}"]
        if u['description']:
            sets.append(f"description = {q(u['description'])}")
        lines = [f"-- Upgrade {n}. {u['title']}", f"UPDATE life_events SET {', '.join(sets)} WHERE title = {q(u['title'])};"]
        for c in u['choices']:
            cset = [f"effects = {qj(c['effects'])}"] + ([f"outcome_description = {q(c['outcome'])}"] if c['outcome'] else [])
            lines.append(f"UPDATE life_event_choices c SET {', '.join(cset)}\nFROM life_events e WHERE c.life_event_id = e.id "
                         f"AND e.title = {q(u['title'])} AND c.choice_label = {q(c['label'])};")
        out.append('\n'.join(lines) + '\n')
    out.append('commit;\n')
    return '\n'.join(out)


def check(events, ups, live=None):
    """Cross-checks: unique titles, follow-ups that exist, upgrades that match live events."""
    errors = []
    titles = [e['title'] for e in events]
    errors += [f'duplicate title: {t}' for t in sorted({t for t in titles if titles.count(t) > 1})]
    errors += [f'title already in the game: {t}' for t in sorted(existing_titles() & set(titles))]
    up_titles = [u['title'] for u in ups]
    errors += [f'upgraded twice: {t}' for t in sorted({t for t in up_titles if up_titles.count(t) > 1})]
    known = set(titles) | existing_titles() | set(live or {})
    for e in events + ups:
        for c in e['choices']:
            for t in story_text.followup_titles(c['effects']):
                if t not in known:
                    errors.append(f"{e['title']}: follow-up \"{t}\" isn't an event")
    if live is not None:   # {title: [choice labels]} from the database
        for u in ups:
            if u['title'] not in live:
                errors.append(f"upgrade: no live event called \"{u['title']}\"")
                continue
            for c in u['choices']:
                if c['label'] not in live[u['title']]:
                    errors.append(f"upgrade {u['title']}: no choice \"{c['label']}\" (live: {live[u['title']]})")
    return errors


def main():
    events, errors = parse_new()
    ups, up_errors = parse_upgrades()
    errors += up_errors
    live = None
    if '--live' in sys.argv:   # a JSON file of the live events: [{title, choices: [{choice_label}]}]
        rows = json.load(open(sys.argv[sys.argv.index('--live') + 1]))
        live = {r['title']: [c['choice_label'] for c in r.get('choices') or []] for r in rows}
    errors += check(events, ups, live)
    if errors:
        sys.exit('\n'.join(errors))
    if '--count' in sys.argv:
        from collections import Counter
        print(len(events), 'new events,', len(ups), 'upgrades,', len(events) + len(ups), 'with consequences')
        print('by file:', dict(Counter(e['file'] for e in events)))
        print('major:', sum(story_text.is_major([c['effects'] for c in e['choices']]) for e in events + ups))
        print('follow-up only:', sum('followup' in e['conditions'] for e in events))
        return
    # --only FILE: just the new events in story/FILE (no upgrades), for a migration that adds one file.
    if '--only' in sys.argv:
        only = sys.argv[sys.argv.index('--only') + 1]
        events, ups = [e for e in events if e['file'] == only], []
        if not events:
            sys.exit(f'no events in story/{only}')
    # --split N PREFIX: N files PREFIX_1.sql..PREFIX_N.sql, each a complete transaction small enough
    # to paste in the Supabase SQL Editor. Run them in order (later parts' follow-ups refer to earlier events
    # only by title, so any order works, but in order is tidier).
    if '--split' in sys.argv:
        i = sys.argv.index('--split')
        n, prefix = int(sys.argv[i + 1]), sys.argv[i + 2]
        size = -(-len(events) // n)
        chunks = [(events[k * size:(k + 1) * size], []) for k in range(n)]
        chunks[-1] = (chunks[-1][0], ups)   # the upgrades go last
        for k, (evs, us) in enumerate(chunks, 1):
            with open(f'{prefix}_{k}.sql', 'w', encoding='utf-8') as f:
                f.write(sql(evs, us).replace('-- Life events with consequences:', f'-- Part {k} of {n}. Life events with consequences:', 1))
            print(f'{prefix}_{k}.sql: {len(evs)} new, {len(us)} upgraded')
        return
    sys.stdout.write(sql(events, ups))


if __name__ == '__main__':
    main()
