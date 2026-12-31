"""Back-and-forth chats, people who remember, and "Because you chose..." on cards that come from an earlier choice."""
import random
from collections import Counter
from decimal import Decimal

import pytest

from app.game import cast, memories, story, week_service
from app.game.cast_chats import CARD_TOPICS, CHATS, MOMENT_TOPICS, RECALLS
from app.game.cast_lines import LINES
from app.game.moments import MOMENTS
from app.game.story_text import compile_effects
from app.game.weekly_cards import CARDS, CARDS_BY_KEY
from app.game.weekly_cards_sequels import SEQUELS, STARTERS


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'tester', 'sanity': 60, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 650})
    balance['amount'] = Decimal('1000')
    return user_id


def _walk(options):
    for o in options:
        yield o
        yield from _walk(o[5].get('then') or [])


def _lines():
    return [(k[0], line) for k, lines in CHATS.items() for line in lines] + \
           [(who, line) for by in RECALLS.values() for who, lines in by.items() for line in lines]


def _receipt(week, **kw):
    return {'week': week, 'totals': {'cash': 5, 'sanity': 1}, 'cards': [], **kw}


def _texts(fake, who=None):
    return [m for m in fake.rows('cast_messages') if not m['from_player'] and (who is None or m['character'] == who)]


# --- the words ----------------------------------------------------------------------------------------

def test_every_chat_is_well_formed():
    said = [b for lines in LINES.values() for b, _ in lines]
    for who, (body, options) in _lines():
        assert who in cast.CAST
        said.append(body)
        assert len(options) == 2
        for o in _walk(options):
            assert o[0] and len(o[0]) <= 30 and o[1], o
            then, topic = o[5].get('then'), o[5].get('remember')
            if then:
                assert len(then) == 2
                said.append(o[1])
            assert not topic or who in RECALLS[topic], topic
    assert not [b for b, n in Counter(said).items() if n > 1]


def test_every_chat_goes_back_and_forth():
    assert sum(map(len, CHATS.values())) == 36
    for (_, situation), lines in CHATS.items():
        assert len(lines) >= (2 if situation == 'chat_home' else 4)
        assert all(o[5].get('then') for _, options in lines for o in options)


def test_topics_point_at_real_cards_and_moments():
    from_chats = {o[5]['remember'] for _, (_, options) in _lines() for o in _walk(options) if o[5].get('remember')}
    assert from_chats | set(CARD_TOPICS.values()) | set(MOMENT_TOPICS.values()) == set(RECALLS)
    assert all(key in CARDS_BY_KEY and side in ('left', 'right') for key, side in CARD_TOPICS)
    assert set(MOMENT_TOPICS) <= set(MOMENTS)


@pytest.mark.parametrize('card', SEQUELS, ids=lambda c: c['key'])
def test_every_sequel_follows_a_real_card(card):
    key, side = card['after']
    assert key in CARDS_BY_KEY and side in ('left', 'right') and card['key'] not in CARDS_BY_KEY
    assert CARDS_BY_KEY[key].get('requires') in (None, card.get('requires'))
    assert min(card['left']['cash'], card['right']['cash']) >= -150 and max(card['left']['cash'], card['right']['cash']) >= 0
    for s in ('left', 'right'):
        assert len(card[s]['label']) <= 30 and card[s]['outcome'] and -8 <= card[s]['sanity'] <= 8


# --- chats ---------------------------------------------------------------------------------------------

def test_a_chat_goes_on_and_other_questions_wait_for_the_end(player, fake_supabase):
    body, options = CHATS[('mom', 'chat')][0]
    first = cast.send(player, 'mom', body, week=5, replies=cast._replies(options, {}))
    held = cast.send(player, 'mom', 'something else?', week=5, replies=[cast._opt('a', 'Yes', 'ok')])
    cast.reply(player, first['id'], 'b')
    second = _texts(fake_supabase, 'mom')[-1]
    assert second['body'] == options[1][1] and len(second['replies']) == 2 and not second.get('held')
    assert next(m for m in _texts(fake_supabase) if m['id'] == held['id'])['held'] is True
    cast.reply(player, second['id'], 'a')
    last = _texts(fake_supabase, 'mom')[-1]
    assert last['body'] == options[1][5]['then'][0][1] and not last.get('replies')
    assert next(m for m in _texts(fake_supabase) if m['id'] == held['id'])['held'] is False
    assert story.load(player)[0]['memories'][0]['t'] == 'doctor_yes'


def test_the_first_texts_are_chats(player, fake_supabase):
    cast.ensure_intros(player)
    for who in ('mom', 'bestie'):
        first = _texts(fake_supabase, who)[0]
        cast.reply(player, first['id'], 'b')
        assert _texts(fake_supabase, who)[-1]['replies']


def test_chats_come_out_of_the_blue(player, fake_supabase):
    openers = {b for lines in CHATS.values() for b, _ in lines}
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True})
    for week in range(1, 61):
        cast.react_to_week(player, _receipt(week))
        for m in list(_texts(fake_supabase)):
            if m.get('replies') and not m.get('replied_with') and not m.get('held') and len(m['replies']) == 2:
                try:
                    cast.reply(player, m['id'], random.Random(m['id']).choice('ab'))
                except cast.CastError:
                    pass
    sent = [m['body'] for m in _texts(fake_supabase)]
    assert 8 <= sum(b in openers for b in sent) <= 40 and len([b for b in sent if b in openers]) == len({b for b in sent if b in openers})


# --- people who remember --------------------------------------------------------------------------------

def test_a_card_is_brought_up_once_some_weeks_later(player, fake_supabase):
    lines = {b for lines in RECALLS['loan_no'].values() for b, _ in lines}
    cast.react_to_week(player, _receipt(10, cards=[{'kind': 'everyday', 'key': 'friend_loan', 'side': 'left', 'title': 'x'}]))
    assert story.load(player)[0]['memories'][0]['t'] == 'loan_no'
    for week in range(11, 40):
        cast.react_to_week(player, _receipt(week))
        for m in _texts(fake_supabase):       # answered, so nothing is held back
            m['replied_with'] = m.get('replied_with') or 'a'
    told = [m for m in _texts(fake_supabase) if m['body'] in lines]
    assert len(told) == 1 and 13 <= told[0]['week'] <= 20
    assert not story.load(player)[0].get('memories')


def test_the_other_side_of_a_card_is_not_remembered(player):
    cast.react_to_week(player, _receipt(10, cards=[{'key': 'friend_loan', 'side': 'right'}, {'key': None}]))
    assert not story.load(player)[0].get('memories')


def test_the_latest_answer_wins():
    d, rng = story.blank(), random.Random(1)
    memories.add(d, 'visit_yes', 5, rng)
    memories.add(d, 'visit_no', 6, rng)
    assert [m['t'] for m in d['memories']] == ['visit_no']


def test_a_new_partner_never_brings_up_what_you_told_the_last_one():
    d = {**story.blank(), 'partner': {'name': 'Amani', 'score': 60}}
    memories.add(d, 'pot_yes', 5, random.Random(1))
    assert memories.due(d, 12) == [('pot_yes', None)]
    d['partner'] = {'name': 'Brian', 'score': 60}
    assert memories.due(d, 12) == []


def test_only_people_in_your_life_bring_things_up():
    d = story.blank()
    memories.add(d, 'gig_yes', 5, random.Random(1))
    assert cast._recall(d, 12, ['mom', 'bestie', 'ex'], random.Random(1), []) is None
    assert cast._recall(d, 12, ['mom', 'roommate'], random.Random(1), [])[1] == 'roommate'


def test_a_big_change_is_asked_about_once_and_not_when_you_quit(player, fake_supabase):
    def put(d, **m):
        d['moments'] = {'job_lost': {'week': 10, 'due': 11, 'left': 2, 'last': None, **m}}
    story.mutate(player, lambda d: put(d, how='quit'))
    assert memories.due(story.load(player)[0], 11) == []
    story.mutate(player, lambda d: put(d, how='laid_off'))
    d = story.load(player)[0]
    assert memories.due(d, 10) == [] and memories.due(d, 11) == [('m_job_lost', 'job_lost')] and memories.due(d, 17) == []
    cast.react_to_week(player, _receipt(11))
    assert story.load(player)[0]['recalled'] == {'job_lost': 10}
    assert memories.due(story.load(player)[0], 12) == []


def test_a_new_life_forgets(player):
    story.mutate(player, lambda d: (memories.add(d, 'plants', 3, random.Random(1)), d.update(why={'x': {}})) and None)
    story.reset(player)
    d = story.load(player)[0]
    assert not d.get('memories') and not d.get('why')


def test_old_stories_and_receipts_still_work(player):
    assert memories.due({}, 5) == [] and memories.from_cards({'cards': [{'title': 'old'}]}) == []
    assert story.because(None, 5) is None and story.flag_source({'flags': {'x': None}}, ['flag:x'], 5) is None


# --- because you... --------------------------------------------------------------------------------------

def _event(fake, eid, title, conditions):
    fake.rows('life_events').append({'id': eid, 'title': title, 'description': '...', 'event_type': 'neutral', 'is_active': True, 'conditions': conditions})
    fake.rows('life_event_choices').extend([
        {'id': f'{eid}-{i}', 'life_event_id': eid, 'choice_label': label, 'outcome_description': 'ok', 'cost': 0, 'benefit': 0,
         'choice_order': i, 'impact_sanity': 0, 'impact_income': 0} for i, label in enumerate(('A', 'B'), 1)])


def _apply(uid, line, week, source):
    return story.apply_choice(uid, compile_effects(line), week, week_service._player_context(uid, week), rng=random.Random(1), source=source)


SOURCE = {'choice': 'Help them hide it', 'title': 'The Dent', 'week': 10}


def test_a_follow_up_says_which_choice_led_to_it(player, fake_supabase):
    _event(fake_supabase, 'f', 'The Dent, Again', ['followup'])
    _apply(player, '> then "The Dent, Again" in 3w', 10, SOURCE)
    cards = week_service._life_event_cards(player, random.Random(0), week_service._player_context(player, 13), 1)
    assert cards[0]['because'] == {'choice': 'Help them hide it', 'title': 'The Dent', 'ago': '3 weeks ago'}
    assert week_service.public_card(cards[0])['because']['ago'] == '3 weeks ago'


def test_an_event_about_a_flag_says_so_too_until_something_else_sets_it(player, fake_supabase):
    _event(fake_supabase, 'w', 'The Landlord Again', ['flag:warn_landlord'])
    _apply(player, '> warn landlord', 10, SOURCE)
    ctx = week_service._player_context(player, 11)
    assert week_service._life_event_cards(player, random.Random(0), ctx, 1)[0]['because']['ago'] == 'last week'
    story.mutate(player, lambda d: d['flags'].update(warn_landlord=99))
    assert story.flag_source(story.load(player)[0], ['flag:warn_landlord'], 11) is None


def test_follow_ups_from_before_this_have_no_reason(player, fake_supabase):
    _event(fake_supabase, 'f', 'The Dent, Again', ['followup'])
    story.mutate(player, lambda d: d['followups'].append({'title': 'The Dent, Again', 'week': 5}))
    cards = week_service._life_event_cards(player, random.Random(0), week_service._player_context(player, 6), 1)
    assert cards[0]['title'] == 'The Dent, Again' and 'because' not in cards[0]


@pytest.mark.parametrize('weeks,ago', [(0, 'earlier this week'), (1, 'last week'), (8, '8 weeks ago'), (12, '3 months ago'), (60, 'a year ago'), (110, '2 years ago')])
def test_how_long_ago(weeks, ago):
    assert story.because({**SOURCE, 'week': 5}, 5 + weeks)['ago'] == ago


def test_a_sequel_card_comes_once_and_only_after_that_choice(player, fake_supabase):
    choices = [{'id': 'left', 'label': 'Sorry, tight month'}, {'id': 'right', 'label': 'Send it'}]
    row = {'user_id': player, 'week': 10, 'cards': [{'kind': 'everyday', 'key': 'friend_loan', 'title': 'Can I borrow $50?', 'chosen': 'left', 'choices': choices}]}
    fake_supabase.rows('player_weeks').append(row)

    def picks(week, slots=3):
        return week_service._everyday_picks(player, week, week_service._player_context(player, week), random.Random(week), slots)
    assert not any(c['key'] == 'friend_loan_2' for w in range(11, 26) for c in picks(w))
    row['cards'][0]['chosen'] = 'right'
    came = [w for w in range(11, 27) if any(c['key'] == 'friend_loan_2' for c in picks(w))]
    assert came and 13 <= came[0] <= 16 and came == list(range(came[0], 23))      # waits for a slot, then it's too late
    cards = picks(came[0])
    assert len(cards) == 3 and cards[0]['because']['choice'] == 'Send it' and len(picks(came[0], 1)) == 1
    dealt = week_service._everyday_card(cards[0], week_service._player_context(player, came[0]))
    assert dealt['because']['title'] == 'Can I borrow $50?'
    fake_supabase.rows('player_weeks').append({'user_id': player, 'week': came[0], 'cards': [dealt]})
    assert not any(c['key'] == 'friend_loan_2' for w in range(came[0] + 1, 27) for c in picks(w))


def test_finished_weeks_say_which_side_was_played(client, auth_headers, player, fake_supabase):
    deck = client.get('/api/week/', headers=auth_headers).get_json()['data']['deck']['cards']
    for card in deck:
        side = next(c['id'] for c in card['choices'] if c['cash'] >= 0)
        assert client.post(f"/api/week/cards/{card['id']}/choose/", json={'choice_id': side}, headers=auth_headers).status_code == 200
    assert client.post('/api/week/complete/', headers=auth_headers).status_code == 200
    lines = fake_supabase.rows('player_weeks')[0]['receipt']['cards']
    assert lines and all(l['key'] in CARDS_BY_KEY and l['side'] in ('left', 'right') for l in lines)
    assert len(CARDS) == 420      # the sequels are extra: never dealt out of the blue


def test_both_answers_to_a_story_card_lead_somewhere():
    assert len(SEQUELS) == 72 == len({c['key'] for c in SEQUELS}) and len(STARTERS) == 36
    assert {c['after'] for c in SEQUELS} == {(k, side) for k in STARTERS for side in ('left', 'right')}


def test_sequels_are_a_regular_thing(player, fake_supabase):
    """Two years of weeks, answering at random: something comes back about every two weeks, and it doesn't dry up."""
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True})
    rng, came = random.Random(2), [0, 0]
    for week in range(1, 105):
        ctx = week_service._player_context(player, week)
        cards = [week_service._everyday_card(c, ctx) for c in week_service._everyday_picks(player, week, ctx, random.Random(week), 3)]
        assert len(cards) == 3 == len({c['key'] for c in cards})
        for c in cards:
            c['chosen'] = rng.choice(['left', 'right'])
        came[week > 52] += sum('because' in c for c in cards)
        fake_supabase.rows('player_weeks').append({'user_id': player, 'week': week, 'cards': cards})
    assert all(18 <= n <= 40 for n in came), came


def test_a_sequel_about_your_home_stays_behind_when_you_move(player, fake_supabase):
    fake_supabase.rows('player_rentals').append({'id': 'r1', 'player_id': player, 'is_active': True})
    fake_supabase.rows('player_weeks').append({'user_id': player, 'week': 10, 'cards': [
        {'kind': 'everyday', 'key': 'leaky_tap', 'title': 'Drip', 'chosen': 'left', 'choices': [{'id': 'left', 'label': 'Text the landlord'}]}]})

    def comes():
        return any(c['key'] == 'leaky_tap_2' for c in week_service._everyday_picks(player, 17, week_service._player_context(player, 17), random.Random(1), 3))
    assert comes()
    story.mutate(player, lambda d: d.update(moments={'moved': {'week': 12, 'due': 12, 'left': 1, 'last': None}}))
    assert not comes()


def test_sequels_about_a_job_or_partner_stay_behind_too(player, fake_supabase):
    choices = [{'id': 'left', 'label': 'x'}]
    fake_supabase.rows('player_weeks').append({'user_id': player, 'week': 10, 'cards': [
        {'kind': 'everyday', 'key': k, 'title': 't', 'chosen': 'left', 'choices': choices} for k in ('inbox_zero', 'hoodie_thief')]})
    ctx = {**week_service._player_context(player, 17), 'job': True}

    def comes(moments, **d):
        c = {**ctx, 'story': {**story.blank(), 'moments': {m: {'week': 13} for m in moments}, **d}}
        last, played = {}, {}
        last = week_service._everyday_last_dealt(player, 17, played)
        card = week_service._sequel(player, 17, c, last, played)
        return card and card['key']
    partner = {'partner': {'name': 'Amani', 'score': 60}}
    assert comes([]) == 'inbox_zero_2' and comes(['new_job']) is None
    assert comes(['new_job'], **partner) == 'hoodie_thief_2' and comes(['new_job', 'new_love'], **partner) is None


def test_partner_sequels_use_the_name_not_pronouns():
    import re
    for card in SEQUELS:
        if card.get('character') == 'partner':
            text = ' '.join([card['title'], card['body'], card['teaser']] + [card[s][f] for s in ('left', 'right') for f in ('label', 'outcome')])
            assert not re.search(r"\b(he|she|him|her|his|hers)\b", text, re.I), card['key']


def test_some_cards_never_name_a_choice(player, fake_supabase):
    from tests.test_event_batches import _events
    titles = {e['title'] for e in _events()} | {story.BIRTH_EVENT}
    assert story.NO_BECAUSE <= titles, story.NO_BECAUSE - titles
    _event(fake_supabase, 'a', '{His} Affair', ['followup'])
    story.mutate(player, lambda d: d['followups'].append({'title': '{His} Affair', 'week': 5, 'because': SOURCE}))
    cards = week_service._life_event_cards(player, random.Random(0), week_service._player_context(player, 6), 1)
    assert cards and 'because' not in cards[0]


def test_a_late_answer_counts_from_when_you_answer(player, fake_supabase):
    fake_supabase.rows('player_game_clock').append({'user_id': player, 'week': 40})
    cast._remember(player, 'doctor_yes', 'mom', 5)
    assert 43 <= story.load(player)[0]['memories'][0]['due'] <= 46


def test_a_memory_waits_while_their_texts_are_piled_up(player, fake_supabase):
    for i in range(3):
        cast.send(player, 'mom', f'q{i}?', week=5, replies=[cast._opt('a', 'x', 'y')])
    story.mutate(player, lambda d: d.update(memories=[{'t': 'plants', 'due': 8}]))
    cast.react_to_week(player, _receipt(9))
    assert story.load(player)[0]['memories'] == [{'t': 'plants', 'due': 8}]


def test_a_breakup_ends_the_chat(player, fake_supabase):
    body, options = CHATS[('partner', 'chat_together')][0]
    asked = cast.send(player, 'partner', body, replies=cast._replies(options, {}))
    cast.send(player, 'partner', 'dinner?', replies=[cast._opt('a', 'x', 'y')])
    cast.partner_became_ex(player, 60)
    [left] = _texts(fake_supabase, 'ex')
    assert left['id'] == asked['id'] and left['replied_with'] == '_none' and not cast._waiting(player, 'ex')
    with pytest.raises(cast.CastError):
        cast.reply(player, asked['id'], 'a')


def test_chats_fit_where_people_live():
    def said(character, d):
        return {cast._chat(character, random.Random(i), [], d, 10)[0] for i in range(80)}
    home = {b for b, _ in CHATS[('partner', 'chat_home')]}
    p = {'name': 'Amani', 'stage': 'committed', 'cohabiting': False}
    assert not said('partner', {**story.blank(), 'partner': p}) & home
    assert home <= said('partner', {**story.blank(), 'partner': {**p, 'cohabiting': True}})
    for flag in ('long_distance', 'separated'):
        assert cast._chat('partner', random.Random(1), [], {**story.blank(), 'partner': p, 'flags': {flag: None}}, 10) is None
    invite = next(b for b, _ in CHATS[('mom', 'chat')] if 'sunday' in b)
    assert invite in said('mom', story.blank()) and invite in said('mom', {**story.blank(), 'snap': {'rental': 'r1'}})
    assert invite not in said('mom', {**story.blank(), 'snap': {'rental': None, 'home': None, 'cohabiting': False}})
    d = {**story.blank(), 'memories': [{'t': 'visit_yes', 'due': 8}], 'snap': {'rental': None}}
    assert cast._recall(d, 10, ['mom'], random.Random(1), []) is None


def test_a_whole_chat_is_worth_about_one_text():
    def best(o):
        return max(o[2], 0) + max([best(t) for t in o[5].get('then') or []], default=0)
    chats = [best(o) for lines in CHATS.values() for _, options in lines for o in options]
    lines = [max(o[2], 0) for (_, s), ls in LINES.items() if s.startswith('casual') for _, options in ls for o in options]
    assert sum(chats) / len(chats) <= sum(lines) / len(lines) + 1
