"""
The Daily Money Question: one question a day, the same for every player (like Wordle), answered in
about 30 seconds. Players see the answer, a short explanation and how everyone else answered, keep a
daily streak, and can share their result.

The day turns over at the player's own midnight, like Wordle: the app sends its UTC offset (`tz`,
minutes east of UTC) and the question is the one for the player's local date. Everyone on the same
calendar date gets the same question, so "how everyone answered" (grouped by date) still compares
like with like; each date just collects answers for about two days as it moves round the world.
Without an offset (older app versions), Nairobi time. Day 1 was START; question #N is the Nth in
the schedule.

The schedule (app/game/daily_bank): one list per topic, all the same length. Day N takes the next
topic in TOPIC_ORDER and the next unused question in it, so topics rotate (no topic two days running)
and there are len(TOPIC_ORDER) * per-topic days without a repeat. After that the schedule starts
again from the top. To add questions without changing any day already played, add one question to
EVERY topic (tests/test_daily_question.py checks the lists stay the same length).

Rewards are play money: ANSWER_REWARD for answering, CORRECT_BONUS more for getting it right, and a
one-off bonus the first time a streak reaches each of STREAK_BONUS's lengths.

No push of its own: the game promises at most one push a day, and the week-ready push already
brings players back. The question waits on the Life tab.
"""
import logging
import uuid
from datetime import date, datetime, time, timedelta, timezone

from app import supabase
from app.game.daily_bank import BANK, schedule_length
from app.utils.background_task import run_in_background
from app.utils.perf import parallel

logger = logging.getLogger(__name__)

NAIROBI = timezone(timedelta(hours=3))
START = date(2026, 12, 11)          # question #1

ANSWER_REWARD = 50
CORRECT_BONUS = 50
STREAK_BONUS = {7: 250, 30: 1000, 100: 5000, 365: 20000}
MIN_FOR_STATS = 5                   # fewer answers than this: no percentages yet (one person = "100%")
STREAK_LOOKBACK = 400               # days of history read to work out streaks


class DailyError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def zone(offset_minutes=None):
    """The player's time zone from the app's UTC offset in minutes (UTC-12 to UTC+14), else Nairobi."""
    try:
        m = int(offset_minutes)
    except (TypeError, ValueError):
        return NAIROBI
    return timezone(timedelta(minutes=m)) if -12 * 60 <= m <= 14 * 60 else NAIROBI


def today(now=None, tz=NAIROBI):
    return (now or datetime.now(timezone.utc)).astimezone(tz).date()


def number_for(day):
    """Question number for a date: #1 on START. Before START (clock skew, tests): #1."""
    return max(1, (day - START).days + 1)


def question_for(day):
    n = number_for(day)
    return BANK[(n - 1) % schedule_length()]


def next_at(day, tz=NAIROBI):
    """When the next question comes out: the player's midnight after `day`."""
    return datetime.combine(day + timedelta(days=1), time.min, tzinfo=tz).isoformat()


def _public(q):
    return {'id': q['id'], 'topic': q['topic'], 'concept': q['concept'], 'text': q['text'], 'options': q['options']}


def _days(uid):
    rows = (supabase.table('daily_question_answers').select('day, correct')
            .eq('user_id', str(uid)).order('day', desc=True).limit(STREAK_LOOKBACK).execute().data) or []
    return rows


def streaks(rows, day):
    """(current, best, answered_today, right_total) from a player's answers, newest first.
    The current streak stays alive until the end of the day after the last answer."""
    days = sorted({date.fromisoformat(str(r['day'])[:10]) for r in rows}, reverse=True)
    answered_today = bool(days) and days[0] == day
    current = 0
    if days and (day - days[0]).days <= 1:
        current, expect = 0, days[0]
        for d in days:
            if d != expect:
                break
            current += 1
            expect = d - timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev is not None and (d - prev).days == 1 else 1
        best = max(best, run)
        prev = d
    right = sum(1 for r in rows if r.get('correct'))
    return current, best, answered_today, right


def stats(day):
    """How everyone answered: {'answered', 'pct_correct', 'picks': [% per option]} or None if too few."""
    try:
        res = supabase.rpc('daily_question_stats', {'p_day': day.isoformat()}).execute().data or {}
    except Exception:
        return None
    answered = int(res.get('answered') or 0)
    if answered < MIN_FOR_STATS:
        return {'answered': answered, 'pct_correct': None, 'picks': None}
    picks_raw = res.get('picks') or {}
    q = question_for(day)
    picks = [round(100 * int(picks_raw.get(str(i), 0)) / answered) for i in range(len(q['options']))]
    return {'answered': answered, 'pct_correct': round(100 * int(res.get('correct') or 0) / answered), 'picks': picks}


def _mine(uid, day):
    rows = (supabase.table('daily_question_answers').select('*')
            .eq('user_id', str(uid)).eq('day', day.isoformat()).limit(1).execute().data) or []
    return rows[0] if rows else None


def _reveal(q, row):
    return {'choice': row['choice'], 'correct': bool(row['correct']), 'answer': q['answer'], 'why': q['why']}


def state(uid, now=None, tz=NAIROBI):
    day = today(now, tz)
    mine, rows = parallel(lambda: _mine(uid, day), lambda: _days(uid))
    return _view(day, tz, mine, rows)


def _reward(before, day, correct):
    """What answering pays: {'total', 'streak_bonus'}. `before`: the player's answers without this day's, newest first."""
    _, best_before, _, _ = streaks(before, day)
    current, _, _, _ = streaks([{'day': day.isoformat(), 'correct': correct}] + before, day)
    milestone = STREAK_BONUS.get(current) if current > best_before else None
    return {'total': ANSWER_REWARD + (CORRECT_BONUS if correct else 0) + (milestone or 0), 'streak_bonus': milestone}


def _view(day, tz, mine, rows):
    """What the screen shows: `mine` is today's answer (or None), `rows` every answer, newest first."""
    # The question they answered, even if the schedule has changed since (a deploy mid-day).
    q = next((b for b in BANK if mine and b['id'] == mine['question_id']), None) or question_for(day)
    current, best, done, right = streaks(rows, day)
    return {
        'number': number_for(day),
        'day': day.isoformat(),
        'question': _public(q),
        'answered': _reveal(q, mine) if mine else None,
        'stats': stats(day) if mine else None,
        'streak': {'current': current, 'best': best, 'today_done': done, 'total_right': right},
        'reward': {'answer': ANSWER_REWARD, 'correct': CORRECT_BONUS},
        'next_at': next_at(day, tz),
        # What today's answer paid: also here, for an app whose own reply got lost.
        'earned': _reward([r for r in rows if str(r['day'])[:10] != day.isoformat()], day, bool(mine['correct'])) if mine else None,
    }


def _save_and_pay(uid, day, q, choice, correct, earned):
    """
    The answer and its reward in one database step: both happen or neither does, so nobody is left answered and
    unpaid. It's tried twice. If both fail nothing was saved, and the player can tap their answer again.
    """
    number = number_for(day)
    reason = f'Daily Money Question #{number}'
    for last_try in (False, True):
        try:
            supabase.rpc('daily_question_answer', {
                'p_user': uid, 'p_day': day.isoformat(), 'p_number': number, 'p_question': q['id'], 'p_choice': choice,
                'p_correct': correct, 'p_amount': earned, 'p_reason': reason}).execute()
            break
        except Exception as e:
            if '23505' in str(e) or 'duplicate' in str(e).lower():
                # On the second try it's usually our own first one: it went through, but its reply got lost.
                mine = _mine(uid, day) if last_try else None
                if mine and mine['choice'] == choice:
                    break
                raise DailyError('ALREADY_ANSWERED', "You've answered today's question. A new one comes out at midnight.", 409)
            if last_try:
                raise
            logger.warning('Daily question answer for %s failed, trying again: %s', uid, e)


def _update_net_worth(uid):
    """The saved net worth (the leaderboard's). The app adds up its own from the balance, so nobody waits for this."""
    try:
        from app.services.profile_service import ProfileService
        ProfileService.recalculate_net_worth(uuid.UUID(uid))
    except Exception as e:      # the leaderboard catches up with the next change
        logger.warning('Net worth of %s not updated after the daily question: %s', uid, e)


def answer(uid, question_id, choice, now=None, tz=NAIROBI):
    uid = str(uid)
    day = today(now, tz)
    q = question_for(day)
    if question_id != q['id']:
        raise DailyError('NEW_QUESTION', "There's a new question out. Pull down to see it.", 409)
    if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < len(q['options']):
        raise DailyError('VALIDATION_ERROR', 'Pick one of the answers.')

    before_rows = _days(uid)
    _, _, done, _ = streaks(before_rows, day)
    if done:
        raise DailyError('ALREADY_ANSWERED', "You've answered today's question. A new one comes out at midnight.", 409)

    correct = choice == q['answer']
    _save_and_pay(uid, day, q, choice, correct, _reward(before_rows, day, correct)['total'])

    run_in_background(_update_net_worth, uid)

    # Everything but how the others did is already known: no need to read it back.
    return _view(day, tz, {'question_id': q['id'], 'choice': choice, 'correct': correct},
                 [{'day': day.isoformat(), 'correct': correct}] + before_rows)
