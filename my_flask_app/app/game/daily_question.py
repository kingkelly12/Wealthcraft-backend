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
from datetime import date, datetime, time, timedelta, timezone

from app import supabase
from app.game.daily_bank import BANK, schedule_length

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
    mine = _mine(uid, day)
    # The question they answered, even if the schedule has changed since (a deploy mid-day).
    q = next((b for b in BANK if mine and b['id'] == mine['question_id']), None) or question_for(day)
    current, best, done, right = streaks(_days(uid), day)
    return {
        'number': number_for(day),
        'day': day.isoformat(),
        'question': _public(q),
        'answered': _reveal(q, mine) if mine else None,
        'stats': stats(day) if mine else None,
        'streak': {'current': current, 'best': best, 'today_done': done, 'total_right': right},
        'reward': {'answer': ANSWER_REWARD, 'correct': CORRECT_BONUS},
        'next_at': next_at(day, tz),
    }


def answer(uid, question_id, choice, now=None, tz=NAIROBI):
    uid = str(uid)
    day = today(now, tz)
    q = question_for(day)
    if question_id != q['id']:
        raise DailyError('NEW_QUESTION', "There's a new question out. Pull down to see it.", 409)
    if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < len(q['options']):
        raise DailyError('VALIDATION_ERROR', 'Pick one of the answers.')

    before_rows = _days(uid)
    _, best_before, done, _ = streaks(before_rows, day)
    if done:
        raise DailyError('ALREADY_ANSWERED', "You've answered today's question. A new one comes out at midnight.", 409)

    correct = choice == q['answer']
    row = {'user_id': uid, 'day': day.isoformat(), 'number': number_for(day), 'question_id': q['id'],
           'choice': choice, 'correct': correct, 'created_at': datetime.now(timezone.utc).isoformat()}
    try:
        supabase.table('daily_question_answers').insert(row).execute()
    except Exception as e:      # two taps at once: the first one counts
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            raise DailyError('ALREADY_ANSWERED', "You've answered today's question. A new one comes out at midnight.", 409)
        raise

    current, _, _, _ = streaks([{'day': day.isoformat(), 'correct': correct}] + before_rows, day)
    milestone = STREAK_BONUS.get(current) if current > best_before else None
    earned = ANSWER_REWARD + (CORRECT_BONUS if correct else 0) + (milestone or 0)

    from app.services.balance_service import BalanceService
    try:
        BalanceService.add_balance(uid, earned, f'Daily Money Question #{number_for(day)}', category='daily_question')
    except Exception:
        import logging
        logging.getLogger(__name__).exception('Daily question reward failed for %s', uid)
        earned, milestone = 0, None

    out = state(uid, now, tz)
    out['earned'] = {'total': earned, 'streak_bonus': milestone}
    return out
