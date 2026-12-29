"""The 50 people players can date, and what their page shows."""
import importlib.util
import json
import random
import uuid
from collections import Counter
from pathlib import Path

import pytest

from app.game import cast, partners, story
from app.game.story_text import walk


def _story(**partner):
    d = story.blank()
    d['identity'] = {'gender': 'guy', 'into': 'girls'}
    if partner:
        d['partner'] = {'key': 'amani', 'name': 'Amani', 'gender': 'girl', 'avatar': {'skin': 3}, 'stage': 'dating', 'score': 55,
                        'since': 1, 'cohabiting': False, **partner}
    return d


def test_everyone_on_the_list_is_complete():
    people = list(partners.PEOPLE.values())
    assert Counter(p['gender'] for p in people) == {'girl': 25, 'guy': 25}
    assert len({p['name'] for p in people}) == 50 and len({p['job'] for p in people}) == 50
    for p in people:
        assert all(p[k] for k in ('background', 'job', 'gig', 'bio', 'likes', 'dislikes')), p['key']
        # Life events mention their parents, their siblings' group chat and a younger brother's school fees.
        assert len(p['parents']) == 2 and len(p['siblings']) >= 2, p['key']
        assert any(s['relation'] == 'younger brother' for s in p['siblings']), p['key']
        assert 0 <= partners.skin(p) <= 5


def test_uploaded_photos_have_codes_nobody_could_guess():
    people = json.loads((Path(partners.__file__).parent / 'partners.json').read_text(encoding='utf-8'))
    everyone = [c for p in people for c in p.get('photos') or []]
    assert len(set(everyone)) == len(everyone) and all(len(c) >= 12 for c in everyone)
    assert all(len(p['photos']) == 4 for p in people if p.get('photos'))   # the profile photo and three more


def test_a_new_partner_is_never_an_ex_nor_a_friends_partner():
    rng = random.Random(1)
    girls = [k for k, p in partners.PEOPLE.items() if p['gender'] == 'girl']
    exes = [{'name': partners.PEOPLE[k]['name'], 'gender': 'girl'} for k in girls[:10]]   # exes from before the list have no key
    picked = {partners.pick('girl', rng, exes=exes, avoid=set(girls[10:20]))['key'] for _ in range(300)}
    assert picked == set(girls[20:])
    # A friend's partner is better than nobody; and with everyone an ex, somebody still turns up.
    assert partners.pick('girl', rng, exes=exes, avoid=set(girls))['key'] in girls[10:]
    assert partners.pick('girl', rng, exes=[{'key': k} for k in girls])['key'] in girls


def test_meeting_someone_skips_who_your_friends_are_with(app, fake_supabase, user_id):
    girls = [k for k, p in partners.PEOPLE.items() if p['gender'] == 'girl']
    with app.app_context():
        for k in girls[1:]:
            friend = str(uuid.uuid4())
            fake_supabase.rows('user_follows').append({'follower_id': user_id, 'following_id': friend})
            fake_supabase.rows('player_story').append({'user_id': friend, 'version': 1, 'data': {'partner': {'key': k}}})
        story.set_identity(user_id, 'guy', 'girls')
        story.apply_choice(user_id, [{'act': 'meet'}], 5, {}, rng=random.Random(3))
        p = story.load(user_id)[0]['partner']
    assert p['key'] == girls[0] and p['name'] == partners.PEOPLE[girls[0]]['name']
    assert p['avatar']['skin'] == partners.skin(partners.PEOPLE[girls[0]])


@pytest.mark.parametrize('stage, open_', [('dating', 1), ('committed', 2), ('engaged', 3), ('married', 3)])
def test_photos_open_as_you_get_closer(app, monkeypatch, stage, open_):
    monkeypatch.setitem(partners.PEOPLE['amani'], 'photos', ['c0de', 'c1de', 'c2de', 'c3de'])
    monkeypatch.setitem(app.config, 'SUPABASE_URL', 'https://db.example')
    with app.app_context():
        details = partners.details(_story(stage=stage)['partner'], 5)
    photos = details['photos']
    sent = str(details)   # a locked photo's code is nowhere in what the phone gets
    assert [f'c{i}de' in sent for i in (1, 2, 3)] == [i <= open_ for i in (1, 2, 3)]
    assert [p['locked'] for p in photos] == [i >= open_ for i in range(3)]
    for p in photos:
        if p['locked']:
            assert p['small'] is None and p['full'] is None and p['unlocks']   # the address isn't sent early
        else:
            assert p['unlocks'] is None and '/avatars/partners/amani-' in p['full']
    assert photos[0]['small'] == 'https://db.example/storage/v1/object/public/avatars/partners/amani-1-c1de-sm.jpg'


def test_the_same_face_everywhere(app, monkeypatch):
    monkeypatch.setitem(app.config, 'SUPABASE_URL', 'https://db.example')
    d = _story(stage='engaged')
    d['exes'] = [{'name': 'Grace', 'gender': 'girl', 'avatar': {'skin': 4}}]
    with app.app_context():
        assert cast.people('x', d)['partner']['avatar'] == {'skin': 3}   # no photos yet: the drawn face
        for k in ('amani', 'grace'):
            monkeypatch.setitem(partners.PEOPLE[k], 'photos', ['aa', 'bb', 'cc', 'dd'])
        photo = cast.people('x', d)['partner']['avatar']['photo']
        assert photo.endswith('/amani-profile-aa-sm.jpg') and story.partner_card(d, 5)['avatar']['photo'] == photo
        assert cast.people('x', d)['ex']['avatar']['photo'].endswith('/grace-profile-aa-sm.jpg')
    assert 'photo' not in d['partner']['avatar']   # never written back to the story


def test_a_lost_job_shows_until_they_find_the_next(app):
    d, chips = _story(stage='committed'), []
    for step in partners.effects_for('The Job Loss', [{'m': 'partner', 'd': 7}]):
        story._story_step(d, step, 10, random.Random(1), chips)
    assert d['partner']['score'] == 62 and 'between jobs' in chips[1]['text']
    with app.app_context():
        assert partners.details(d['partner'], 10)['between_jobs'] and partners.details(d['partner'], 17)['between_jobs']
        assert not partners.details(d['partner'], 18)['between_jobs']


def test_a_breakup_remembers_who_it_was():
    d = _story(stage='committed')
    story._end_partner(d, 9)
    assert d['partner'] is None and partners.find(d['exes'][0])['key'] == 'amani'


def test_the_drawn_face_has_the_skin_on_their_page(app):
    with app.app_context():
        assert partners.face({'name': 'Grace', 'gender': 'girl', 'avatar': {'skin': 1, 'hair': 2}}) == {'skin': 4, 'hair': 2}
        assert partners.face({'name': 'Nobody', 'gender': 'girl', 'avatar': {'skin': 1}}) == {'skin': 1}


def _life(user_id, **kw):
    story.set_identity(user_id, 'guy', 'girls')
    story.mutate(user_id, lambda d: d.update(kw))

    def go(effects, week, title=None):
        return story.apply_choice(user_id, partners.effects_for(title, effects), week, {}, rng=random.Random(1))
    return go


def _done(user_id):
    return [m['key'] for m in story.milestones(story.load(user_id)[0], {}) if m['done']]


IVY = {'key': 'ivy', 'name': 'Ivy', 'gender': 'girl', 'avatar': {'skin': 2}, 'stage': 'married', 'score': 40, 'since': 1, 'cohabiting': True}


def test_a_second_chance_brings_the_ex_back(app, fake_supabase, user_id):
    texts = fake_supabase.rows('cast_messages')

    def say(i, who, body, at):
        texts.append({'id': i, 'user_id': user_id, 'character': who, 'body': body, 'created_at': at})
    with app.app_context():
        go = _life(user_id, partner=dict(IVY), exes=[{'name': 'Chloe', 'gender': 'girl', 'was': 'dating'}])
        say('m1', 'ex', 'Chloe, before Ivy', '2026-01-01T00:00:00+00:00')
        say('m2', 'partner', 'Ivy, as your partner', '2026-02-01T00:00:00+00:00')
        say('m3', 'ex', 'Chloe, while you were with Ivy', '2026-02-02T00:00:00+00:00')
        go([{'act': 'divorce'}], 10)
        assert story.load(user_id)[0]['exes'][-1]['texts'] == ['m2']
        say('m4', 'ex', 'Ivy, as your ex', '2999-01-01T00:00:00+00:00')
        before = _done(user_id)
        out = go([{'act': 'meet'}, {'m': 'partner', 'd': 10}], 12, 'The Second Chance')
        d = story.load(user_id)[0]
        assert _done(user_id) == before and 'married' in before   # what you reached stays reached
    assert d['partner']['name'] == 'Ivy' and d['partner']['score'] == 65 and d['partner']['since'] == 12 and d['partner']['again'] is True
    assert [e['name'] for e in d['exes']] == ['Chloe'] and 'heartbreak' not in d['flags']
    assert out['chips'][0]['text'] == "💘 You're seeing Ivy again"
    # Ivy's texts come back, Chloe's stay, and there's no "nice to meet you" from someone you married.
    assert {m['body']: m['character'] for m in texts} == {
        'Chloe, before Ivy': 'ex', 'Ivy, as your partner': 'partner', 'Chloe, while you were with Ivy': 'ex', 'Ivy, as your ex': 'partner'}


def test_an_ex_from_before_texts_were_kept_leaves_them_all_in_the_ex_chat(app, fake_supabase, user_id):
    with app.app_context():
        go = _life(user_id, exes=[{'name': 'Ivy', 'gender': 'girl', 'was': 'dating'}])
        fake_supabase.rows('cast_messages').append({'id': 'm1', 'user_id': user_id, 'character': 'ex', 'body': 'hey', 'created_at': '2026-01-01'})
        go([{'act': 'meet'}], 12, 'The Second Chance')
        assert story.load(user_id)[0]['partner']['name'] == 'Ivy'
    assert [m['character'] for m in fake_supabase.rows('cast_messages')] == ['ex']


@pytest.mark.parametrize('home', [{'act': 'marry'}, {'act': 'move_in'}])
def test_back_with_your_childrens_other_parent(app, fake_supabase, user_id, home):
    leo = {'name': 'Leo', 'gender': 'guy', 'born': 1, 'lives_with': 'you', 'other_parent': 'Ivy'}
    with app.app_context():
        go = _life(user_id, partner=dict(IVY), kids=[leo])
        go([{'act': 'divorce'}, {'act': 'alimony', 'n': 400}, {'act': 'child_support', 'n': 250}, {'act': 'custody', 'to': 'ex'}], 10)
        go([{'act': 'meet'}], 20, 'The Second Chance')
        d = story.load(user_id)[0]
        assert d['payments'] == {'child_support': 250.0} and d['kids'][0]['lives_with'] == 'ex'   # dating: only alimony stops
        out = go([home], 30)
        d = story.load(user_id)[0]
    assert not d['payments'] and d['kids'][0]['lives_with'] == 'you'
    assert any(c['text'] == '🏠 Leo lives with you both now' for c in out['chips'])


def test_another_exs_child_and_support_are_left_alone(app, fake_supabase, user_id):
    kids = [{'name': 'Leo', 'gender': 'guy', 'born': 1, 'lives_with': 'ex', 'other_parent': 'Ivy'},
            {'name': 'Zara', 'gender': 'girl', 'born': 1, 'lives_with': 'ex', 'other_parent': 'Chloe'}]
    with app.app_context():
        go = _life(user_id, kids=kids, payments={'child_support': 250.0, 'alimony': 90.0},
                   exes=[{'name': 'Chloe', 'gender': 'girl', 'divorced': True}, {'name': 'Ivy', 'gender': 'girl', 'was': 'committed'}])
        go([{'act': 'meet'}, {'act': 'move_in'}], 20, 'The Second Chance')
        d = story.load(user_id)[0]
        assert [k['lives_with'] for k in d['kids']] == ['you', 'ex'] and d['payments'] == {'child_support': 250.0, 'alimony': 90.0}
        # Someone new moving in changes nothing for the children.
        go([{'act': 'breakup'}, {'act': 'meet'}, {'act': 'move_in'}], 40)
        assert [k['lives_with'] for k in story.load(user_id)[0]['kids']] == ['you', 'ex']


def test_the_rebound_names_the_person_you_met(app, fake_supabase, user_id):
    with app.app_context():
        go = _life(user_id, exes=[{'name': 'Ivy', 'gender': 'girl'}])
        out = go([{'act': 'meet'}, {'say': "Two weeks in, you call {partner} by {ex}'s name."}], 5)
        new = story.load(user_id)[0]['partner']['name']
        assert new != 'Ivy' and out['say'] == f"Two weeks in, you call {new} by Ivy's name."
        # A breakup's words are still about the person you just left.
        assert go([{'act': 'breakup'}, {'say': '{partner} takes the lamp.'}], 9)['say'] == f'{new} takes the lamp.'


def test_a_second_chance_without_an_ex_to_go_back_to_is_someone_new():
    step = partners.effects_for('The Second Chance', [{'act': 'meet'}])[0]
    d = _story()
    d['exes'] = [{'name': 'Liam', 'gender': 'guy'}]   # you're into girls now
    story._story_step(d, step, 5, random.Random(1), [])
    assert d['partner']['gender'] == 'girl' and len(d['exes']) == 1


def test_an_office_crush_works_in_your_field():
    raw = [{'chance': 0.6, 'do': [{'act': 'meet'}, {'say': 'yes'}], 'else': [{'say': 'no'}]}]
    marked = partners.effects_for('The Office Crush', raw)
    assert marked[0]['do'][0] == {'act': 'meet', 'colleague': True} and raw[0]['do'][0] == {'act': 'meet'}
    fields = set()
    for i in range(40):
        d = _story()
        story._story_step(d, marked[0]['do'][0], 5, random.Random(i), [], (), 'health')
        fields.add(partners.PEOPLE[d['partner']['key']]['field'])
    assert fields == {'health'}
    d = _story()
    story._story_step(d, marked[0]['do'][0], 5, random.Random(1), [], (), 'nothing-like-it')   # nobody does that: anyone
    assert d['partner']
    assert partners.effects_for('The Blind Date', raw) is raw


def test_changing_who_youre_into_ends_it_properly(app, fake_supabase, user_id, monkeypatch):
    from app.game import roommates
    moved_out = []
    monkeypatch.setattr(roommates, 'partner_moves_out', moved_out.append)
    texts = fake_supabase.rows('cast_messages')
    with app.app_context():
        _life(user_id, partner=dict(IVY), flags={'separated': None})
        texts.append({'id': 'm1', 'user_id': user_id, 'character': 'partner', 'body': 'home soon', 'created_at': '2026-01-01'})
        story.set_identity(user_id, 'girl', 'girls')   # still into girls: nothing ends
        assert story.load(user_id)[0]['partner'] and texts[0]['character'] == 'partner' and not moved_out
        story.set_identity(user_id, 'girl', 'guys')
        d = story.load(user_id)[0]
        assert d['partner'] is None and d['exes'][-1]['texts'] == ['m1'] and 'separated' not in d['flags']
        assert 'heartbreak' not in d['flags']   # it ends quietly
        assert texts[0]['character'] == 'ex' and moved_out == [user_id]   # the next partner starts with an empty chat
        story.set_identity(user_id, 'girl', 'guys')   # saving the same answer again does nothing more
        assert len(story.load(user_id)[0]['exes']) == 1 and moved_out == [user_id]


# --- events that know who they are (scripts/events/story/26_partner_profiles.txt) ------------------------------

def _written(name='26_partner_profiles.txt'):
    path = Path(__file__).parents[2] / 'scripts' / 'events' / 'build_story_events.py'
    spec = importlib.util.spec_from_file_location('build_story_events', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    events, errors = mod.parse_new()
    assert not errors
    return [e for e in events if e['file'] == name]


def test_the_partner_events_read_well_for_all_50():
    events = _written()
    assert len(events) == 12
    for person in partners.PEOPLE.values():
        d = _story(key=person['key'], name=person['name'], gender=person['gender'])
        for e in events:
            say = [s['say'] for c in e['choices'] for s in walk(c['effects']) if 'say' in s]
            for text in [e['title'], e['description'], *say, *(c['label'] for c in e['choices']), *(c['outcome'] for c in e['choices'])]:
                out = story.fill(text, d)
                assert '{' not in out and '..' not in out.replace('...', ''), out
            assert len(story.fill(e['title'], d)) <= 45 and all(len(story.fill(c['label'], d)) <= 48 for c in e['choices'])
    amani = story.fill('{partner_job}, {partner_gig}, {partner_mum}, {partner_dad}, {partner_sister}, {partner_brother}: {partner_likes}', _story(stage='dating'))
    assert amani == 'Registered Nurse, Event Photographer, Esther, Daniel, Rehema, Juma: thrifted jackets, old love songs, window seats'


def test_each_partner_event_comes_up_when_it_should():
    fits = lambda d, week=10: {e['title'] for e in _written() if story.fits(e['conditions'], {}, d, week)}
    assert fits(story.blank()) == set() and len(fits(_story(stage='dating'))) == 5 and len(fits(_story(stage='committed'))) == 9
    married = _story(stage='married')
    assert len(fits(married)) == 11   # all but the one for when you've just met
    assert not {'The Work Party', 'The Fourth Late Night', 'The Full-Time Dream'} & fits(_story(stage='married', no_job_until=18))
    assert 'The Work Party' in fits(_story(stage='married', no_job_until=18), 18)
    married['flags']['long_distance'] = 30
    assert 'The Work Party' not in fits(married) and '{partner_mum} Called You First' in fits(married)
    assert fits(_story(key=None, name='Somebody Else')) == set()   # from before the list: nothing to say about them


def test_bride_price_is_only_for_african_partners():
    price = [e for f in ('03_romance_marriage.txt', '12_more_life.txt') for e in _written(f) if 'Bride Price' in e['title']]
    assert len(price) == 2
    for person in partners.PEOPLE.values():
        d = _story(key=person['key'], name=person['name'], gender=person['gender'], stage='engaged')
        assert {story.fits(e['conditions'], {}, d, 10) for e in price} == {person['background'].startswith('African')}, person['name']


def test_a_job_in_another_city_shows_on_their_page(app, fake_supabase, user_id, balance):
    with app.app_context():
        go = _life(user_id, partner=_story(stage='committed', cohabiting=True, no_job_until=40)['partner'])
        go([{'flag': 'long_distance', 'w': 26}], 10)
        d = story.load(user_id)[0]
        card = story.partner_card(d, 12)
        assert card['details']['away'] and not card['details']['between_jobs'] and not card['living_together']
        assert story.love_status(d, 12)['text'] == 'In a relationship with Amani, long distance'
        assert not story.public(user_id, 12)['partner']['cohabiting']
        later = story.partner_card(d, 37)   # 26 weeks on, they're back
        assert not later['details']['away'] and later['living_together']
        go([{'act': 'breakup'}], 13)
        assert 'long_distance' not in story.load(user_id)[0]['flags']   # the next partner isn't in another city


def test_partner_events_wait_out_a_separation():
    d = _story(stage='married')
    d['flags']['separated'] = None
    assert not [e['title'] for e in _written() if story.fits(e['conditions'], {}, d, 10)]


def test_long_distance_from_the_offer_to_coming_home(app, fake_supabase, user_id, balance):
    events = {e['title']: e for f in ('02_romance_together.txt', '21_people.txt') for e in _written(f)}
    fits = lambda title, week: story.fits(events[title]['conditions'], {}, story.load(user_id)[0], week)
    card = lambda week: story.partner_card(story.load(user_id)[0], week)
    coming = lambda: [f['title'] for f in story.load(user_id)[0]['followups']]
    go_away, visit = events['The Long-Distance Offer']['choices'][0]['effects'], events['The Long-Distance Months']['choices'][0]['effects']
    with app.app_context():
        go = _life(user_id, partner=_story(stage='committed', cohabiting=True)['partner'])
        assert fits('The Big Job Offer', 10) and not fits('The Long-Distance Weekend', 10)
        go(go_away, 10)
        assert coming() == [story.AWAY_EVENT] and fits(story.AWAY_EVENT, 16) and fits('The Long-Distance Weekend', 12)
        assert not fits('The Big Job Offer', 12) and not fits('The Long-Distance Offer', 12)   # one city at a time
        go(visit, 16)   # you see each other more, but they still work there
        assert card(16)['details']['away'] and not card(16)['living_together'] and not fits('The Long-Distance Weekend', 36)
        assert not card(37)['details']['away'] and card(37)['living_together'] and fits('The Big Job Offer', 37)
        # Losing that job brings them home...
        out = go([{'act': 'partner_job_loss', 'w': 8}], 20)
        assert card(21)['details']['between_jobs'] and not card(21)['details']['away'] and coming() == []
        assert '📍 Amani is back from the other city' in [c['text'] for c in out['chips']]
        out = go([{'act': 'partner_job_loss', 'w': 8}], 40)   # they weren't away this time
        assert not any('back from' in c['text'] for c in out['chips'])
        # ...and a breakup ends it: nothing about it reaches the next partner.
        go(go_away, 50)
        go([{'act': 'breakup'}], 51)
        assert coming() == [] and not {'long_distance', 'visiting'} & set(story.load(user_id)[0]['flags'])


# --- events that only come with one person (scripts/events/story/27_ and 28_partner_moments*.txt) -------------------------

def _theirs():
    return _written('27_partner_moments.txt') + _written('28_partner_moments_later.txt')


def _with(key, stage='dating', listed=True):
    p = partners.PEOPLE[key]
    d = _story(key=key if listed else None, name=p['name'], gender=p['gender'], stage=stage)
    d['identity'] = {'gender': 'guy', 'into': {'girl': 'girls', 'guy': 'guys'}[p['gender']]}
    return d


def test_everyone_has_one_event_of_their_own_at_each_stage():
    events = _theirs()
    assert len(events) == 200
    fits = lambda d: [e['title'] for e in events if story.fits(e['conditions'], {}, d, 10)]
    seen = set()
    for key, person in partners.PEOPLE.items():
        for stage in ('dating', 'committed', 'engaged', 'married'):
            mine = fits(_with(key, stage))
            assert len(mine) == 1, (key, stage)
            seen |= set(mine)
            assert fits(_with(key, stage, listed=False)) == mine   # from before the list: matched by name
        apart = _with(key, 'committed')
        apart['flags']['long_distance'] = 30
        assert not fits(apart)
    assert len(seen) == 200 and not fits(story.blank())


def test_their_own_events_read_well_and_always_have_a_free_choice():
    for e in _theirs():
        key = next(c[11:] for c in e['conditions'] if c.startswith('partner_is:'))
        d = _with(key)
        says = [s['say'] for c in e['choices'] for s in walk(c['effects']) if 'say' in s]
        for text in [e['title'], e['description'], *says, *(c['label'] for c in e['choices']), *(c['outcome'] for c in e['choices'])]:
            out = story.fill(text, d)
            assert '{' not in out and '\u2014' not in out, out
        wrong = ('she', 'her', 'herself') if partners.PEOPLE[key]['gender'] == 'guy' else ()
        assert not wrong or '{partner_mum}' in e['description'] or not any(w in e['description'].lower().replace('.', ' ').replace(',', ' ').split() for w in wrong), e['title']
        assert len(story.fill(e['title'], d)) <= 45 and all(len(story.fill(c['label'], d)) <= 48 for c in e['choices']), e['title']
        assert any(c['cost'] == 0 for c in e['choices']), e['title']
        assert all(any(s.get('m') == 'partner' for s in walk(c['effects'])) for c in e['choices']), e['title']


def _catalog(monkeypatch):
    from app.game import week_service
    ev = lambda i, conds: {'id': i, 'title': i, 'description': 'x', 'event_type': 'neutral', 'icon_name': 'Zap', 'conditions': conds}
    events = [ev(f'{k}-{s}', [f'stage:{s}', f'partner_is:{k}', '!flag:separated']) for k in ('amani', 'zuri') for s in ('dating', 'committed')] \
        + [ev(f'any{i}', None) for i in range(60)] + [ev(f'love{i}', ['stage:dating']) for i in range(6)]
    choices = {e['id']: [{'id': f"{e['id']}-{n}", 'life_event_id': e['id'], 'choice_label': str(n), 'outcome_description': 'y', 'cost': 0, 'benefit': 0,
                          'choice_order': n, 'impact_sanity': 0, 'impact_income': 0, 'effects': None} for n in (1, 2)] for e in events}
    monkeypatch.setattr(week_service, '_event_catalog', lambda: (events, choices))


def _weeks(uid, weeks, want=1):
    """{week: the partner's own events dealt}, dealing each week twice as a retry would."""
    from app.game import moments, week_service
    out = {}
    for week in weeks:
        for _ in range(2):
            ctx = {'week': week, 'balance': 800, 'credit_score': 650, 'work': None, 'job': False, 'story': story.load(uid)[0], 'rel': {}}
            moments.notice(uid, ctx, week)
            got = [c['life_event_id'] for c in week_service._life_event_cards(uid, random.Random(week), ctx, want) if '-' in c['life_event_id']]
            assert out.get(week, got) == got   # the same week is the same deck
            out[week] = got
    return {w: v for w, v in out.items() if v}


def test_their_own_event_comes_soon_after_each_new_stage_and_once_a_life(app, fake_supabase, user_id, monkeypatch):
    _catalog(monkeypatch)
    with app.app_context():
        go = _life(user_id, partner=_story(stage='dating')['partner'])
        got = _weeks(user_id, range(10, 20))
        assert list(got.values()) == [['amani-dating']] and min(got) <= 12
        go([{'act': 'stage', 'to': 'committed'}], 19)
        got = _weeks(user_id, range(20, 30))
        assert list(got.values()) == [['amani-committed']] and min(got) <= 22
        # Someone new has their own. Back with Amani in the same life: you've had hers.
        go([{'act': 'breakup'}], 29)
        story.mutate(user_id, lambda d: d.update(partner=_story(key='zuri', name='Zuri')['partner']))
        assert list(_weeks(user_id, range(30, 36)).values()) == [['zuri-dating']]
        story.mutate(user_id, lambda d: d.update(partner=_story(stage='dating')['partner']))
        assert _weeks(user_id, range(36, 44)) == {}
        # A new life starts again, even though the event is in your history.
        fake_supabase.rows('user_life_events').append({'id': 'h', 'user_id': user_id, 'life_event_id': 'amani-dating', 'choice_id': 'x', 'created_at': '2026-01-01'})
        story.reset(user_id)
        _life(user_id, partner=_story(stage='dating')['partner'])
        assert list(_weeks(user_id, range(5, 12)).values()) == [['amani-dating']]


def test_their_own_event_waits_out_a_separation(app, fake_supabase, user_id, monkeypatch):
    _catalog(monkeypatch)
    with app.app_context():
        _life(user_id, partner=_story(stage='committed')['partner'], flags={'separated': None})
        assert _weeks(user_id, range(10, 16)) == {}
        story.mutate(user_id, lambda d: d['flags'].pop('separated') and None)
        assert _weeks(user_id, range(16, 20)) == {16: ['amani-committed']}


def test_the_builder_knows_everyone_by_key():
    from app.game.story_text import condition_ok
    assert all(condition_ok(f'partner_is:{k}') for k in partners.PEOPLE) and not condition_ok('partner_is:')
