"""The Daily Money Question: the bank's rules, the schedule, answering, streaks, rewards and stats."""
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

from app.game import daily_question as dq
from app.game import money_quiz
from app.game.daily_bank import BANK, CONCEPT_NAMES, CONCEPTS, TOPIC_ORDER

NAIROBI = dq.NAIROBI


def at(day, hour=9):
    """A moment on a Nairobi date."""
    return datetime(day.year, day.month, day.day, hour, tzinfo=NAIROBI)


# --- the bank -------------------------------------------------------------------------------------

def test_every_topic_is_the_same_length_so_adding_questions_never_moves_a_played_day():
    assert len({len(m.QUESTIONS) for m, _ in TOPIC_ORDER}) == 1
    assert len(BANK) == len(TOPIC_ORDER) * len(TOPIC_ORDER[0][0].QUESTIONS)


def test_a_year_without_repeats():
    assert len(BANK) >= 365


def test_all_six_website_concepts_are_covered_evenly_enough():
    per = Counter(q['concept'] for q in BANK)
    assert set(per) == set(CONCEPT_NAMES)
    assert min(per.values()) >= 24          # at least one topic's worth each
    assert set(CONCEPTS.values()) == set(CONCEPT_NAMES)


def test_ids_and_texts_are_unique():
    ids = [q['id'] for q in BANK]
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r'[a-z0-9_]{3,40}', i) for i in ids)
    texts = [q['text'].lower() for q in BANK]
    assert len(texts) == len(set(texts))


@pytest.mark.parametrize('q', BANK, ids=lambda q: q['id'])
def test_each_question_is_well_formed(q):
    assert 2 <= len(q['options']) <= 4
    assert len(set(o.lower() for o in q['options'])) == len(q['options'])
    assert 0 <= q['answer'] < len(q['options'])
    assert 10 <= len(q["text"]) <= 200, 'questions must fit a phone screen'
    assert all(1 <= len(o) <= 110 for o in q['options'])
    assert 20 <= len(q['why']) <= 260
    assert not any("don't know" in o.lower() for o in q['options'])


LOCAL_TERMS = re.compile(
    r'\b(KES|Ksh|shillings?|Kenyan?|Nairobi|M-?Pesa|Fuliza|M-?Shwari|Safaricom|KRA|iTax|PAYE|P9|CRBs?|SACCOs?|'
    r'SASRA|CMA|CBK|KDIC|NSSF|NHIF|SHA|SHIF|HELB|NSE|DhowCSD|chama|harambee|ruracio|upcountry|Ardhisasa|'
    r'matatu|boda|Wanjiru|Achieng|Otieno|Kamau|Amina)\b', re.I)


@pytest.mark.parametrize('q', BANK, ids=lambda q: q['id'])
def test_questions_are_universal_not_kenyan(q):
    """Players anywhere must be able to answer. (The savings-group question may name local names for it.)"""
    text = ' '.join([q['text'], q['why'], *q['options']])
    if q['id'] == 'save_rosca':
        text = text.replace('chama', '')
    assert not LOCAL_TERMS.search(text), LOCAL_TERMS.search(text).group(0)


def test_no_topic_two_days_running():
    for a, b in zip(BANK, BANK[1:]):
        assert a['topic'] != b['topic']


def test_the_answer_is_not_always_in_the_same_place():
    spread = Counter(q['answer'] for q in BANK)
    assert max(spread.values()) / len(BANK) < 0.45


def test_the_daily_questions_dont_copy_the_pilot_quiz():
    def words(s):
        return set(re.findall(r'[a-z0-9]+', s.lower()))
    for quiz_q in money_quiz.QUESTIONS:
        qw = words(quiz_q['text'])
        for q in BANK:
            overlap = len(qw & words(q['text'])) / len(qw)
            assert overlap < 0.6, f"{q['id']} is too close to the quiz's {quiz_q['id']}"


def test_the_first_days_stay_where_they_are():
    """Pinned: these dates are seasonal, and players may already have answered them."""
    assert BANK[0]['id'] == 'spend_xmas_plan'                 # 11 December 2026
    assert BANK[13]['id'] == 'fam_christmas_family'        # 24 December
    assert BANK[27]['id'] == 'house_january_rent'             # 7 January 2027
    assert BANK[29]['id'] == 'fam_sibling_fees'               # 9 January


# --- the schedule ---------------------------------------------------------------------------------

def test_question_numbers_and_the_day_turning_over_in_nairobi():
    assert dq.number_for(dq.START) == 1
    assert dq.number_for(date(2026, 12, 24)) == 14
    # 21:30 UTC on the 11th is 00:30 on the 12th in Nairobi
    assert dq.today(datetime(2026, 12, 11, 21, 30, tzinfo=timezone.utc)) == date(2026, 12, 12)
    assert dq.question_for(date(2026, 12, 24))['id'] == 'fam_christmas_family'
    assert dq.next_at(date(2026, 12, 11)) == '2026-12-12T00:00:00+03:00'


def test_the_schedule_starts_again_after_the_last_question():
    last = dq.START + timedelta(days=len(BANK) - 1)
    assert dq.question_for(last)['id'] == BANK[-1]['id']
    assert dq.question_for(last + timedelta(days=1))['id'] == BANK[0]['id']


# --- streaks --------------------------------------------------------------------------------------

def rows(*days):
    return [{'day': d.isoformat(), 'correct': True} for d in sorted(days, reverse=True)]


def test_streaks():
    d = date(2027, 1, 10)
    y = d - timedelta(days=1)
    assert dq.streaks([], d) == (0, 0, False, 0)
    # answered yesterday and the two days before: the streak is alive until tonight
    assert dq.streaks(rows(y, y - timedelta(1), y - timedelta(2)), d)[:3] == (3, 3, False)
    assert dq.streaks(rows(d, y, y - timedelta(1)), d)[:3] == (3, 3, True)
    # missed yesterday: streak gone, best remembered
    assert dq.streaks(rows(d - timedelta(2), d - timedelta(3)), d)[:2] == (0, 2)
    # a gap inside the history
    assert dq.streaks(rows(d, y, d - timedelta(5), d - timedelta(6), d - timedelta(7)), d)[:2] == (2, 3)


# --- answering ------------------------------------------------------------------------------------

@pytest.fixture
def env(fake_supabase, balance, monkeypatch):
    monkeypatch.setattr(dq, 'run_in_background', lambda fn, *a: fn(*a))     # done before the test looks
    def stats(fake, p_day):
        day = [r for r in fake.rows('daily_question_answers') if r['day'] == p_day]
        picks = Counter(str(r['choice']) for r in day)
        return {'answered': len(day), 'correct': sum(1 for r in day if r['correct']), 'picks': dict(picks)}
    fake_supabase.rpc_handlers['daily_question_stats'] = stats

    def save_and_pay(fake, p_user, p_day, p_number, p_question, p_choice, p_correct, p_amount, p_reason):
        """supabase/migrations/20270110000000_daily_answer_paid.sql"""
        rows = fake.rows('daily_question_answers')
        if any(r['user_id'] == p_user and r['day'] == p_day for r in rows):
            raise Exception('23505 duplicate key value')
        rows.append({'user_id': p_user, 'day': p_day, 'number': p_number, 'question_id': p_question, 'choice': p_choice, 'correct': p_correct})
        balance['amount'] += p_amount
        balance['log'].append(('add', p_amount, p_reason))
    fake_supabase.rpc_handlers['daily_question_answer'] = save_and_pay
    return fake_supabase


DAY = date(2026, 12, 20)


def right(day=DAY):
    return dq.question_for(day)['answer']


def wrong(day=DAY):
    return (right(day) + 1) % len(dq.question_for(day)['options'])


def test_state_before_answering_hides_the_answer(env, user_id):
    s = dq.state(user_id, at(DAY))
    assert s['number'] == 10 and s['day'] == '2026-12-20'
    assert set(s['question']) == {'id', 'topic', 'concept', 'text', 'options'}
    assert s['answered'] is None and s['stats'] is None and s['earned'] is None
    assert s['streak'] == {'current': 0, 'best': 0, 'today_done': False, 'total_right': 0}


def test_a_right_answer_pays_both_rewards_and_reveals_the_why(env, balance, user_id):
    qid = dq.question_for(DAY)['id']
    out = dq.answer(user_id, qid, right(), at(DAY))
    assert out['answered']['correct'] is True and out['answered']['why']
    assert out['earned'] == {'total': dq.ANSWER_REWARD + dq.CORRECT_BONUS, 'streak_bonus': None}
    assert balance['amount'] == dq.ANSWER_REWARD + dq.CORRECT_BONUS
    assert out['streak']['current'] == 1 and out['streak']['today_done']
    row = env.rows('daily_question_answers')[0]
    assert row['day'] == '2026-12-20' and row['number'] == 10 and row['question_id'] == qid


def test_a_wrong_answer_still_pays_for_playing(env, balance, user_id):
    out = dq.answer(user_id, dq.question_for(DAY)['id'], wrong(), at(DAY))
    assert out['answered']['correct'] is False
    assert out['answered']['answer'] == right()
    assert balance['amount'] == dq.ANSWER_REWARD


def test_one_answer_a_day(env, user_id):
    qid = dq.question_for(DAY)['id']
    dq.answer(user_id, qid, right(), at(DAY))
    with pytest.raises(dq.DailyError) as e:
        dq.answer(user_id, qid, wrong(), at(DAY, 20))
    assert e.value.status == 409 and e.value.code == 'ALREADY_ANSWERED'
    assert len(env.rows('daily_question_answers')) == 1


def test_yesterdays_question_cannot_be_answered_after_midnight(env, user_id):
    with pytest.raises(dq.DailyError) as e:
        dq.answer(user_id, dq.question_for(DAY)['id'], 0, at(DAY + timedelta(days=1), 0))
    assert e.value.code == 'NEW_QUESTION' and e.value.status == 409


@pytest.mark.parametrize('choice', [None, -1, 4, 9, True, '1'])
def test_bad_choices_are_refused(env, user_id, choice):
    with pytest.raises(dq.DailyError) as e:
        dq.answer(user_id, dq.question_for(DAY)['id'], choice, at(DAY))
    assert e.value.status == 400
    assert not env.rows('daily_question_answers')


def test_a_seven_day_streak_pays_its_bonus_once(env, balance, user_id):
    first = DAY
    for i in range(7):
        d = first + timedelta(days=i)
        out = dq.answer(user_id, dq.question_for(d)['id'], wrong(d), at(d))
    assert out['streak']['current'] == 7
    assert out['earned']['streak_bonus'] == dq.STREAK_BONUS[7]
    assert dq.state(user_id, at(d))['earned'] == out['earned']      # an app that lost the reply finds it here
    # break the streak, then build 7 again: no second bonus
    restart = first + timedelta(days=9)
    for i in range(7):
        d = restart + timedelta(days=i)
        out = dq.answer(user_id, dq.question_for(d)['id'], wrong(d), at(d))
    assert out['streak']['current'] == 7 and out['earned']['streak_bonus'] is None
    assert balance['amount'] == 14 * dq.ANSWER_REWARD + dq.STREAK_BONUS[7]


def test_stats_wait_for_enough_players_then_show_percentages(env, user_id):
    q = dq.question_for(DAY)
    out = dq.answer(user_id, q['id'], right(), at(DAY))
    assert out['stats'] == {'answered': 1, 'pct_correct': None, 'picks': None}
    for n in range(4):
        env.rows('daily_question_answers').append({'user_id': f'other{n}', 'day': DAY.isoformat(),
                                                   'choice': wrong(), 'correct': False})
    s = dq.state(user_id, at(DAY))['stats']
    assert s['answered'] == 5 and s['pct_correct'] == 20
    assert s['picks'][right()] == 20 and s['picks'][wrong()] == 80 and len(s['picks']) == len(q['options'])


def test_stats_failing_does_not_break_the_screen(env, user_id):
    env.rpc_handlers.pop('daily_question_stats')
    out = dq.answer(user_id, dq.question_for(DAY)['id'], right(), at(DAY))
    assert out['stats'] is None and out['answered']['correct']


def test_an_answer_makes_three_trips_and_leaves_net_worth_for_later(env, user_id, monkeypatch):
    """Check, save, how the others did. Net worth is worked out after the reply, once the reward is in."""
    later = []
    monkeypatch.setattr(dq, 'run_in_background', lambda fn, *a: later.append((fn, a, len(env.rows('daily_question_answers')))))
    reads = []
    for name in ('_mine', '_days', 'stats'):
        real = getattr(dq, name)
        monkeypatch.setattr(dq, name, lambda *a, _real=real, _name=name: reads.append(_name) or _real(*a))
    out = dq.answer(user_id, dq.question_for(DAY)['id'], right(), at(DAY))
    assert reads == ['_days', 'stats']
    assert later == [(dq._update_net_worth, (user_id,), 1)]
    assert out['earned']['total'] == 100 and out == dq.state(user_id, at(DAY))     # the same as opening the screen again


# --- routes ---------------------------------------------------------------------------------------

def test_routes(client, env, auth_headers):
    res = client.get('/api/daily/', headers=auth_headers)
    assert res.status_code == 200
    q = res.get_json()['data']['question']
    res = client.post('/api/daily/', headers=auth_headers, json={'question_id': q['id'], 'choice': 0})
    assert res.status_code == 201 and res.get_json()['data']['answered'] is not None
    again = client.post('/api/daily/', headers=auth_headers, json={'question_id': q['id'], 'choice': 0})
    assert again.status_code == 409 and again.get_json()['error'] == 'ALREADY_ANSWERED'


def test_routes_need_sign_in(client, env):
    assert client.get('/api/daily/').status_code == 401


# --- the player's own midnight ----------------------------------------------------------------------

def test_the_day_turns_over_at_the_players_midnight():
    moment = datetime(2026, 12, 11, 22, 0, tzinfo=timezone.utc)   # 01:00 on the 12th in Nairobi
    new_york, auckland = dq.zone(-5 * 60), dq.zone(13 * 60)
    assert dq.today(moment, new_york) == date(2026, 12, 11)        # 17:00 on the 11th
    assert dq.today(moment, dq.NAIROBI) == date(2026, 12, 12)
    assert dq.today(moment, auckland) == date(2026, 12, 12)         # 11:00 on the 12th
    assert dq.next_at(date(2026, 12, 11), new_york) == '2026-12-12T00:00:00-05:00'


@pytest.mark.parametrize('raw', [None, '', 'abc', 15 * 60, -13 * 60, '99999'])
def test_a_missing_or_impossible_offset_falls_back_to_nairobi(raw):
    assert dq.zone(raw) is dq.NAIROBI


def test_the_same_date_means_the_same_question_everywhere(env, user_id):
    """New York's 20 December and Nairobi's 20 December share one question and one set of stats."""
    nairobi_player, ny_player = user_id, 'ny-player'
    ny = dq.zone(-5 * 60)
    q = dq.question_for(DAY)
    dq.answer(nairobi_player, q['id'], right(), at(DAY, 9))
    # 05:00 on the 21st in Nairobi is still 21:00 on the 20th in New York
    out = dq.answer(ny_player, q['id'], wrong(), at(DAY + timedelta(days=1), 5), tz=ny)
    assert out['day'] == DAY.isoformat() and out['number'] == dq.number_for(DAY)
    assert {r['day'] for r in env.rows('daily_question_answers')} == {DAY.isoformat()}


def test_routes_use_the_offset_the_app_sends(client, env, auth_headers):
    for offset in (-11 * 60, 14 * 60):
        res = client.get(f'/api/daily/?tz={offset}', headers=auth_headers).get_json()['data']
        assert res['day'] == dq.today(tz=dq.zone(offset)).isoformat()
        assert res['next_at'].endswith('-11:00' if offset < 0 else '+14:00')
    q = client.get('/api/daily/?tz=-660', headers=auth_headers).get_json()['data']['question']
    res = client.post('/api/daily/', headers=auth_headers, json={'question_id': q['id'], 'choice': 0, 'tz': -660})
    assert res.status_code == 201


# --- lessons: every question is lived through a life event ----------------------------------------

def _event_titles():
    """Every event title in the game: the text-file events and the seeded ones."""
    import glob
    import os
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    titles = set()
    for path in glob.glob(os.path.join(root, 'scripts', 'events', '*', '*.txt')):
        for line in open(path, encoding='utf-8'):
            if line.startswith(('# ', '@ ')):
                titles.add(line[2:].split('|')[0].strip())
    seed = open(os.path.join(root, 'supabase', 'seed_life_events.sql'), encoding='utf-8').read()
    titles |= {t.replace("''", "'") for t in re.findall(r"WHERE title = '((?:[^']|'')*)'\)", seed)}
    return titles


def test_every_question_belongs_to_exactly_one_lesson():
    from app.game.daily_bank.lessons import LESSONS
    placed = Counter(q for lesson in LESSONS.values() for q in lesson['questions'])
    assert set(placed) == {q['id'] for q in BANK}
    assert [q for q, n in placed.items() if n > 1] == []


def test_every_lesson_is_taught_by_a_life_event_that_exists():
    from app.game.daily_bank.lessons import LESSONS
    titles = _event_titles()
    assert [k for k, lesson in LESSONS.items() if not lesson['events']] == []
    assert [(k, t) for k, lesson in LESSONS.items() for t in lesson['events'] if t not in titles] == []


# --- the answer and its reward go together ----------------------------------------------------------------------

def _flaky(env, fails, after=False):
    """The database step fails `fails` times: before anything is saved, or `after` it went through (the reply is lost)."""
    real, calls = env.rpc_handlers['daily_question_answer'], []

    def step(fake, **kw):
        calls.append(1)
        if after:
            real(fake, **kw)
        if len(calls) <= fails:
            raise Exception('timed out')
        if not after:
            real(fake, **kw)
    env.rpc_handlers['daily_question_answer'] = step
    return calls


@pytest.mark.parametrize('after', [False, True])
def test_a_hiccup_is_tried_again_and_paid_once(env, balance, user_id, after):
    calls = _flaky(env, 1, after)
    out = dq.answer(user_id, dq.question_for(DAY)['id'], right(), at(DAY))
    assert len(calls) == 2 and out['earned']['total'] == 100 and balance['amount'] == 100
    assert len(env.rows('daily_question_answers')) == 1


def test_if_it_keeps_failing_nothing_is_saved_and_you_can_answer_again(env, balance, user_id):
    _flaky(env, 2)
    qid = dq.question_for(DAY)['id']
    with pytest.raises(Exception, match='timed out'):
        dq.answer(user_id, qid, right(), at(DAY))
    assert not env.rows('daily_question_answers') and balance['amount'] == 0
    assert dq.state(user_id, at(DAY))['answered'] is None
    assert dq.answer(user_id, qid, right(), at(DAY))['earned']['total'] == 100 and balance['amount'] == 100


def test_two_taps_at_once_pay_once(env, balance, user_id, monkeypatch):
    qid = dq.question_for(DAY)['id']
    dq.answer(user_id, qid, right(), at(DAY))
    monkeypatch.setattr(dq, '_days', lambda uid: [])        # the second tap looked before the first was saved
    with pytest.raises(dq.DailyError) as e:
        dq.answer(user_id, qid, right(), at(DAY))
    assert e.value.code == 'ALREADY_ANSWERED' and balance['amount'] == 100
