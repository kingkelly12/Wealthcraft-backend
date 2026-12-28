"""Life events with consequences: the effects language, conditions, and what choices do to your life."""
import random
from decimal import Decimal

import pytest

from app.game import story, week_service
from app.game.story_text import EffectError, compile_effects, condition_ok


# --- the effects language -------------------------------------------------------------

def test_compile_effects():
    assert compile_effects('> partner +10; flag refused 12w; then "The Wedding Argument" in 2w') == [
        {'m': 'partner', 'd': 10}, {'flag': 'refused', 'w': 12}, {'then': 'The Wedding Argument', 'w': 2}]
    assert compile_effects('> if flag:warn_landlord: evict, say "Out." | else: warn landlord') == [
        {'if': ['flag:warn_landlord'], 'do': [{'act': 'evict'}, {'say': 'Out.'}], 'else': [{'flag': 'warn_landlord', 'w': 26}]}]
    assert compile_effects('> 30%+boss: raise 150 | else: boss -5') == [
        {'chance': 0.3, 'odds': 'boss', 'do': [{'act': 'raise', 'n': 150}], 'else': [{'m': 'boss', 'd': -5}]}]
    assert compile_effects('> debt 15000 18% 36m "Wedding loan"; credit -10') == [
        {'act': 'debt', 'n': 15000, 'rate': 18, 'months': 36, 'name': 'Wedding loan'}, {'m': 'credit', 'd': -10}]
    assert compile_effects('> say "Yes; really, no." ; child_support -250') == [
        {'say': 'Yes; really, no.'}, {'act': 'child_support', 'n': -250}]


@pytest.mark.parametrize('bad', ['> partner 10', '> evict now', '> 40% evict', '> if nope: evict', '> flag x 3 weeks',
                                 '> stage friends', '> 40%: evict | breakup'])
def test_bad_effects_are_refused(bad):
    with pytest.raises(EffectError):
        compile_effects(bad)


def test_conditions():
    for ok in ('stage:dating+', '!flag:warn_boss', 'partner<45', 'kid_age:6-13', 'player:girl', 'followup', 'boss>=60'):
        assert condition_ok(ok), ok
    for bad in ('stage:friends', 'partner<<4', 'mood>3', 'player:other'):
        assert not condition_ok(bad), bad


# --- reading the story ----------------------------------------------------------------------

CTX = {'job': True, 'rental': True, 'rel': {'mom': 50, 'bestie': 50, 'roommate': 50, 'ex': 50}, 'credit_score': 650, 'age': 24}


def _with(**kw):
    d = story.blank()
    d.update(kw)
    return d


def test_romance_waits_for_who_youre_into():
    assert not story.fits(['single'], CTX, story.blank(), 10)
    d = _with(identity={'gender': 'guy', 'into': 'girls'})
    assert story.fits(['single'], CTX, d, 10)
    d['partner'] = {'name': 'Amani', 'gender': 'girl', 'stage': 'committed', 'score': 40}
    assert story.fits(['stage:dating+', 'partner<45', 'opposite_sex', 'job'], CTX, d, 10)
    assert not story.fits(['stage:engaged+'], CTX, d, 10)
    assert not story.fits(['same_sex'], CTX, d, 10)
    assert story.fits(['!flag:warn_boss'], CTX, d, 10)
    d['flags']['warn_boss'] = 12
    assert story.fits(['flag:warn_boss'], CTX, d, 12) and not story.fits(['flag:warn_boss'], CTX, d, 13)


def test_text_uses_the_partners_pronouns():
    d = _with(identity={'gender': 'guy', 'into': 'girls'}, partner={'name': 'Amani', 'gender': 'girl'})
    assert story.fill('{partner} says {he} loves {his} job. {He} told {him}self.', d) == \
        'Amani says she loves her job. She told herself.'
    d['partner'] = {'name': 'Brian', 'gender': 'guy'}
    assert story.fill('{He} brought {his} mum.', d) == 'He brought his mum.'


def test_preview_shows_areas_and_risk():
    assert story.preview(compile_effects('> 40%: warn landlord | else: landlord +5')) == {'areas': ['home'], 'risky': True}
    assert story.preview(compile_effects('> partner +5; mom +3')) == {'areas': ['love', 'family'], 'risky': False}


# --- choices change your life ------------------------------------------------------------------

@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'tester', 'sanity': 60, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 650})
    balance['amount'] = Decimal('1000')
    return user_id


def _apply(uid, line, week=10, seed=1):
    ctx = week_service._player_context(uid, week)
    return story.apply_choice(uid, compile_effects(line), week, ctx, rng=random.Random(seed))


def test_two_strikes_and_youre_evicted(player, fake_supabase):
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True, 'monthly_rent': 600})
    noise = '> if flag:warn_landlord: evict | else: warn landlord'
    first = _apply(player, noise)
    assert first['chips'][0]['text'] == '⚠️ Warning from your landlord'
    assert fake_supabase.rows('player_rentals')[0]['is_active']
    second = _apply(player, noise, week=14)
    assert not fake_supabase.rows('player_rentals')[0]['is_active']
    assert any('Evicted' in c['text'] for c in second['chips'])


def test_a_follow_up_comes_back_first_and_only_once(player, fake_supabase):
    fake_supabase.rows('life_events').extend([
        {'id': 'arg', 'title': 'The Wedding Argument', 'description': '{partner} brings it up again.', 'event_type': 'emergency',
         'is_active': True, 'conditions': ['followup']},
        {'id': 'other', 'title': 'Something Else', 'description': '...', 'event_type': 'neutral', 'is_active': True},
    ])
    for eid in ('arg', 'other'):
        fake_supabase.rows('life_event_choices').extend([
            {'id': f'{eid}-a', 'life_event_id': eid, 'choice_label': 'A', 'outcome_description': 'a', 'cost': 0, 'benefit': 0, 'choice_order': 1, 'impact_sanity': 0, 'impact_income': 0},
            {'id': f'{eid}-b', 'life_event_id': eid, 'choice_label': 'B', 'outcome_description': 'b', 'cost': 0, 'benefit': 0, 'choice_order': 2, 'impact_sanity': 0, 'impact_income': 0},
        ])
    story.set_identity(player, 'girl', 'guys')
    _apply(player, '> meet; then "The Wedding Argument" in 2w')
    rng = random.Random(0)
    # Never dealt at random...
    early = week_service._life_event_cards(player, rng, week_service._player_context(player, 11), 2)
    assert [c['title'] for c in early] == ['Something Else']
    # ...and first when it comes due, with the partner's name filled in.
    due = week_service._life_event_cards(player, rng, week_service._player_context(player, 12), 1)
    assert due[0]['title'] == 'The Wedding Argument' and due[0]['body'].endswith('brings it up again.')
    assert '{partner}' not in due[0]['body']
    assert story.load(player)[0]['followups'] == []


def test_one_life_changing_event_a_week(player, fake_supabase):
    for eid in ('m1', 'm2'):
        fake_supabase.rows('life_events').append({'id': eid, 'title': eid, 'description': '...', 'event_type': 'emergency',
                                                  'is_active': True, 'major': True})
        fake_supabase.rows('life_event_choices').extend([
            {'id': f'{eid}-a', 'life_event_id': eid, 'choice_label': 'A', 'outcome_description': 'a', 'cost': 0, 'benefit': 0, 'choice_order': 1, 'impact_sanity': 0, 'impact_income': 0},
            {'id': f'{eid}-b', 'life_event_id': eid, 'choice_label': 'B', 'outcome_description': 'b', 'cost': 0, 'benefit': 0, 'choice_order': 2, 'impact_sanity': 0, 'impact_income': 0},
        ])
    cards = week_service._life_event_cards(player, random.Random(0), week_service._player_context(player, 3), 2)
    assert len(cards) == 1


def test_pregnancy_birth_and_the_cost_of_a_child(player):
    story.set_identity(player, 'guy', 'girls')
    chips = _apply(player, '> meet; pregnant')['chips']
    assert any('A baby is on the way' in c['text'] for c in chips)
    d = story.load(player)[0]
    assert d['pregnancy']['who'] == 'partner' and d['followups'][-1]['title'] == story.BIRTH_EVENT
    _apply(player, '> birth', week=48)
    d = story.load(player)[0]
    assert d['pregnancy'] is None and d['kids'][0]['other_parent'] == d['partner']['name']
    lines = story.month_lines(player, 52, 1.0)
    assert lines[0][0] == f"Raising {d['kids'][0]['name']}" and lines[0][1] > 0


def test_ending_a_pregnancy_cancels_the_birth(player):
    story.set_identity(player, 'girl', 'guys')
    _apply(player, '> meet; pregnant')
    assert story.load(player)[0]['pregnancy']['who'] == 'you'
    _apply(player, '> end_pregnancy', week=14)
    d = story.load(player)[0]
    assert d['pregnancy'] is None and not [f for f in d['followups'] if f['title'] == story.BIRTH_EVENT]


def test_same_sex_couples_dont_conceive(player):
    story.set_identity(player, 'guy', 'guys')
    _apply(player, '> meet; pregnant')
    assert story.load(player)[0]['pregnancy'] is None
    _apply(player, '> adopt')
    assert len(story.load(player)[0]['kids']) == 1


def test_divorce_with_child_support_and_alimony(player):
    story.set_identity(player, 'girl', 'guys')
    _apply(player, '> meet; stage committed; marry; birth')
    _apply(player, '> divorce; custody ex; child_support 250; alimony -100', week=60)
    d = story.load(player)[0]
    assert d['partner'] is None and d['exes'][0]['divorced'] and d['kids'][0]['lives_with'] == 'ex'
    lines = {label: amount for label, amount, _ in story.month_lines(player, 64, 1.2)}
    assert lines == {'Child support': Decimal('250.00'), 'Alimony received': Decimal('-100.00')}


def test_living_together_splits_the_rent(player):
    story.set_identity(player, 'guy', 'girls')
    _apply(player, '> meet; move_in')
    lines = story.month_lines(player, 20, 0.4, rent=800)
    assert lines == [(f"{story.load(player)[0]['partner']['name']}'s half of the rent", Decimal('-400.00'), 'Living together')]


def test_borrowing_adds_a_real_debt(player, fake_supabase, balance):
    _apply(player, '> borrow 50 30% 1m "Loan app"')
    debt = fake_supabase.rows('liabilities')[0]
    assert debt['liability_type'] == 'personal_loan' and debt['remaining_balance'] == pytest.approx(51.25)
    assert balance['amount'] == Decimal('1050')


def test_chance_follows_standing(player):
    # A boss who likes you (standing 95) makes a 30% chance 75%; one who doesn't (5) makes it the 5% floor.
    steps = compile_effects('> 30%+boss: say "yes" | else: say "no"')
    liked = story.resolve(steps, CTX, _with(standing={'boss': 95}), 10, random.Random(3))
    disliked = story.resolve(steps, CTX, _with(standing={'boss': 5}), 10, random.Random(3))
    assert liked == [{'say': 'yes'}] and disliked == [{'say': 'no'}]


def test_a_card_that_no_longer_fits_resolves_harmlessly(client, auth_headers, player, fake_supabase, balance):
    story.set_identity(player, 'guy', 'girls')
    _apply(player, '> meet')
    fake_supabase.rows('life_events').append({'id': 'date', 'title': 'Date Night', 'description': '{partner} picks the place.',
                                              'event_type': 'neutral', 'is_active': True, 'conditions': ['partner']})
    fake_supabase.rows('life_event_choices').extend([
        {'id': 'date-a', 'life_event_id': 'date', 'choice_label': 'Pay', 'outcome_description': 'a', 'cost': 50, 'benefit': 0,
         'choice_order': 1, 'impact_sanity': 0, 'impact_income': 0, 'effects': [{'m': 'partner', 'd': 5}]},
        {'id': 'date-b', 'life_event_id': 'date', 'choice_label': 'Split', 'outcome_description': 'b', 'cost': 25, 'benefit': 0,
         'choice_order': 2, 'impact_sanity': 0, 'impact_income': 0, 'effects': [{'m': 'partner', 'd': 2}]},
    ])
    cards = client.get('/api/week/', headers=auth_headers).get_json()['data']['deck']['cards']
    card = next(c for c in cards if c['kind'] == 'life_event')
    assert 'effects' not in card['choices'][0] and card['choices'][0]['areas'] == ['love'] and 'conditions' not in card
    _apply(player, '> breakup')
    r = client.post(f"/api/week/cards/{card['id']}/choose/", json={'choice_id': 'left'}, headers=auth_headers)
    assert r.status_code == 200 and 'no longer applies' in r.get_json()['data']['result']['outcome']
    assert balance['amount'] == Decimal('1000')


def test_choosing_shows_the_consequences(client, auth_headers, player, fake_supabase):
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True, 'monthly_rent': 600})
    fake_supabase.rows('life_events').append({'id': 'noise', 'title': 'Music Too Loud', 'description': 'Your landlord knocks.',
                                              'event_type': 'challenge', 'is_active': True, 'conditions': ['rental']})
    fake_supabase.rows('life_event_choices').extend([
        {'id': 'n-a', 'life_event_id': 'noise', 'choice_label': 'Turn it up', 'outcome_description': 'Louder.', 'cost': 0, 'benefit': 0,
         'choice_order': 1, 'impact_sanity': 2, 'impact_income': 0, 'effects': compile_effects('> warn landlord; landlord -20')},
        {'id': 'n-b', 'life_event_id': 'noise', 'choice_label': 'Apologise', 'outcome_description': 'Sorry.', 'cost': 0, 'benefit': 0,
         'choice_order': 2, 'impact_sanity': 0, 'impact_income': 0, 'effects': compile_effects('> landlord +5')},
    ])
    cards = client.get('/api/week/', headers=auth_headers).get_json()['data']['deck']['cards']
    card = next(c for c in cards if c['kind'] == 'life_event')
    res = client.post(f"/api/week/cards/{card['id']}/choose/", json={'choice_id': 'left'}, headers=auth_headers).get_json()['data']
    assert [c['text'] for c in res['result']['consequences']] == ['⚠️ Warning from your landlord', 'Landlord -20']
    view = client.get('/api/life/story/', headers=auth_headers).get_json()['data']
    assert view['warnings'] == ['⚠️ Warning from your landlord']
    assert next(s for s in view['standing'] if s['key'] == 'landlord')['score'] == 30


def test_identity_route(client, auth_headers, player):
    assert client.put('/api/life/identity/', json={'gender': 'other', 'into': 'guys'}, headers=auth_headers).status_code == 400
    r = client.put('/api/life/identity/', json={'gender': 'girl', 'into': 'guys'}, headers=auth_headers)
    assert r.status_code == 200 and r.get_json()['data']['identity'] == {'gender': 'girl', 'into': 'guys'}


# --- children grow up ------------------------------------------------------------------------

def test_the_event_names_the_child_its_about():
    d = _with(kids=[{'name': 'Amara', 'gender': 'girl', 'born': 0}, {'name': 'Leo', 'gender': 'guy', 'born': 780}])
    week = 17 * 52 + 10                       # Amara is 17, Leo is 2
    assert story.fill('{kid} has exams', d, ['kid_age:16-17'], week) == 'Amara has exams'
    assert story.fill('{kid} needs jabs', d, ['kid_age:0-2'], week) == 'Leo needs jabs'
    assert story.fill('{Kid_he} is asleep', d) == 'He is asleep'          # no age: the youngest


def test_grown_children_cost_nothing_unless_at_university_and_support_ends(player):
    story.set_identity(player, 'girl', 'guys')
    story.mutate(player, lambda d: d.update(kids=[{'name': 'Amara', 'gender': 'girl', 'born': 0, 'lives_with': 'you'}],
                                             payments={'child_support': -250}))
    assert [l[0] for l in story.month_lines(player, 17 * 52, 17)] == ['Raising Amara', 'Child support received']
    assert story.month_lines(player, 19 * 52, 19) == []                    # an adult, and no more support
    story.mutate(player, lambda d: d['flags'].update(kid_university=None))
    assert [l[0] for l in story.month_lines(player, 19 * 52, 19)] == ["Amara's university"]


def test_lives_run_to_fifty():
    from app.game import life
    assert life.MAX_AGE == 50 and life.chapter_for(41) == 'The big 4-0'


# --- moving in with your partner, and your roommate ---------------------------------------------

def _friend(fake, name):
    import uuid as _u
    uid = str(_u.uuid4())
    fake.rows('profiles').append({'user_id': uid, 'username': name, 'sanity': 60, 'monthly_income': 0, 'base_monthly_income': 0})
    return uid


def test_a_roommate_in_someone_elses_place_moves_out(player, fake_supabase):
    host = _friend(fake_supabase, 'alex')
    fake_supabase.rows('player_rentals').append({'id': 'r-host', 'player_id': host, 'is_active': True, 'monthly_rent': 800})
    fake_supabase.rows('roommates').append({'id': 'arr', 'leaseholder_id': host, 'roommate_id': player, 'status': 'active', 'rent_share': 0.5})
    story.set_identity(player, 'guy', 'girls')
    chips = _apply(player, '> meet; move_in')['chips']
    assert fake_supabase.rows('roommates')[0]['status'] == 'ended'
    assert any("moved out of alex's place" in c['text'] for c in chips)
    assert any(n['user_id'] == host and 'moved out' in n['title'] for n in fake_supabase.rows('notifications'))


def test_your_roommate_stays_on_a_third_until_asked_to_leave(player, fake_supabase):
    from app.game import cast, roommates
    mate = _friend(fake_supabase, 'sam_real')
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True, 'monthly_rent': 900})
    fake_supabase.rows('roommates').append({'id': 'arr', 'leaseholder_id': player, 'roommate_id': mate, 'status': 'active', 'rent_share': 0.5})
    story.set_identity(player, 'girl', 'guys')
    chips = _apply(player, '> meet; move_in')['chips']
    assert fake_supabase.rows('roommates')[0]['rent_share'] == 0.333   # you, your partner and your roommate
    assert any('three ways' in c['text'] for c in chips)
    assert story.load(player)[0]['followups'][-1]['title'] == "Three's a Crowd"
    partner = story.load(player)[0]['partner']['name']
    assert story.month_lines(player, 20, 0.4, rent=900, partner_share=1 / 3) == [
        (f"{partner}'s third of the rent", Decimal('-300.00'), 'Living together, with your roommate')]
    # Asking them to leave: four weeks' notice, then the move-out event ends it.
    _apply(player, '> roommate_notice', week=13)
    assert story.load(player)[0]['followups'][-1] == {'title': 'Your Roommate Moves Out', 'week': 17}
    _apply(player, '> roommate_out', week=17)
    assert fake_supabase.rows('roommates')[0]['status'] == 'ended'


def test_a_breakup_puts_the_roommate_back_on_half(player, fake_supabase):
    mate = _friend(fake_supabase, 'kim')
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True, 'monthly_rent': 900})
    fake_supabase.rows('roommates').append({'id': 'arr', 'leaseholder_id': player, 'roommate_id': mate, 'status': 'active', 'rent_share': 0.5})
    story.set_identity(player, 'guy', 'guys')
    _apply(player, '> meet; move_in')
    _apply(player, '> breakup', week=20)
    assert fake_supabase.rows('roommates')[0]['rent_share'] == 0.5


def test_sam_moves_out_when_your_partner_moves_in(player, fake_supabase):
    from app.game import cast
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True, 'monthly_rent': 900})
    story.set_identity(player, 'guy', 'girls')
    assert 'roommate' in cast.present_cast(player)
    chips = _apply(player, '> meet; move_in')['chips']
    assert any('Sam moved out' in c['text'] for c in chips)
    assert 'roommate' not in cast.present_cast(player)
    ctx = week_service._player_context(player, 12)
    assert not week_service._eligible({'character': 'roommate'}, ctx)


def test_relationship_status_text():
    assert story.love_status(story.blank()) == {'emoji': '💘', 'text': 'Single', 'stage': 'single'}
    d = _with(partner={'name': 'Amani', 'gender': 'girl', 'stage': 'committed', 'cohabiting': True})
    assert story.love_status(d)['text'] == 'In a relationship with Amani, living together'
    d['partner']['stage'] = 'married'
    assert story.love_status(d) == {'emoji': '💒', 'text': 'Married to Amani', 'stage': 'married'}
    d['flags']['separated'] = None
    assert story.love_status(d)['text'] == 'Separated from Amani'
    assert story.love_status(_with(exes=[{'name': 'Amani', 'divorced': True}]))['text'] == 'Divorced'



def test_children_on_the_profile():
    d = _with(kids=[{'name': 'Leo', 'gender': 'guy', 'born': 4 * 52}, {'name': 'Neema', 'gender': 'girl', 'born': 0}])
    assert story.family_status(d, 6 * 52) == '👧 Neema (6) · 👦 Leo (2)'
    d['pregnancy'] = {'due': 400, 'who': 'you'}
    assert story.family_status(d, 6 * 52).endswith('· 🍼 Baby on the way')
    assert story.family_status(story.blank(), 10) is None



def test_partner_card_on_the_profile(app):
    with app.app_context():
        assert story.partner_card(story.blank(), 10) is None
        d = _with(partner={'name': 'Amani', 'gender': 'girl', 'avatar': {'skin': 2}, 'stage': 'married', 'since': 10, 'cohabiting': True, 'score': 12})
        card = story.partner_card(d, 10 + 2 * 52 + 5)
        details = card.pop('details')
        assert card == {'name': 'Amani', 'gender': 'girl', 'avatar': {'skin': 3}, 'stage': 'married', 'stage_label': 'Married',
                        'together': '2 years together', 'together_short': '2 yrs', 'living_together': True}
        assert details['job'] == 'Registered Nurse' and len(details['parents']) == 2   # from before the list: matched by name
        assert 'score' not in details
        for week, together, short in ((19, '2 months together', '2 mo'), (12, 'Just started', '2 wks'), (11, 'Just started', '1 wk'), (10, 'Just started', 'New')):
            card = story.partner_card(d, week)
            assert (card['together'], card['together_short']) == (together, short)
        d['partner']['name'] = 'Nobody'   # not on the list: the card still works
        assert story.partner_card(d, 20)['details'] is None


# --- Your life card: only the people (and car) in your life ---------------------------------

def test_standing_tiles_follow_your_life():
    renter = {'rental': True, 'job': True, 'vehicle': False, 'owner': False}
    assert story.standing_keys({}, renter) == ['landlord', 'boss', 'friends', 'neighbours']
    owner_with_car = {'rental': False, 'job': False, 'vehicle': True, 'owner': True}
    assert story.standing_keys({}, owner_with_car) == ['friends', 'car', 'neighbours']
    nothing_yet = {'rental': False, 'job': False, 'vehicle': False, 'owner': False}
    assert story.standing_keys({'kids': [{'name': 'Ava'}]}, nothing_yet) == ['friends', 'kids']
    assert story.standing_keys({}, {}) == ['landlord', 'boss', 'friends', 'car', 'neighbours']


def test_cars_and_motorbikes_count_as_vehicles():
    from app.game import economy
    for cat in ('cars', 'motorbikes', 'vehicle', 'Cars'):
        assert economy.is_vehicle({'category': cat})
    for cat in ('boats', 'aircraft', 'gadgets', None):
        assert not economy.is_vehicle({'category': cat})
