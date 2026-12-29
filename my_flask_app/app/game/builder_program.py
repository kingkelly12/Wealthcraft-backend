"""
Build with us: the volunteer programme, run inside the game.

Everyone who signs up is a volunteer tester: there is no separate sign-up. Players help shape Adulting
into a financial education course for college and university students by playing, sending feedback
and taking a weekly Builder Challenge through the Feedback screen. Nothing is paid: there are no
roles, no pay and no hiring decision.

The `volunteer_contributors` view (supabase/migrations/20261231998000_volunteer_program.sql) ranks
players by what they've contributed, for credits and thank-yous.

`role` is left over from the paid-roles version (December 2026). A profile that still has one gets a
one-time notice that paid roles have ended; acknowledging it clears the role.
"""
from datetime import date, datetime, timedelta, timezone

from app import supabase
from app.utils.perf import parallel

NAIROBI = timezone(timedelta(hours=3))
FIRST_WEEK = date(2026, 12, 7)          # a Monday: challenge 1 opens; one more each Monday
STATUSES = ('student', 'graduate')

HEARD_FROM = [
    {'id': 'tiktok', 'label': 'TikTok'},
    {'id': 'instagram', 'label': 'Instagram'},
    {'id': 'x', 'label': 'X (Twitter)'},
    {'id': 'linkedin', 'label': 'LinkedIn'},
    {'id': 'facebook', 'label': 'Facebook'},
    {'id': 'whatsapp', 'label': 'WhatsApp'},
    {'id': 'friend', 'label': 'A friend'},
    {'id': 'campus', 'label': 'Campus club or class'},
    {'id': 'job_site', 'label': 'A job site'},
    {'id': 'other', 'label': 'Somewhere else'},
]
HEARD_IDS = {h['id'] for h in HEARD_FROM}

# One a week, open from its Monday onwards. `for` is who it suits best; everyone can do every challenge.
CHALLENGES = [
    {'id': 'first_10', 'title': 'Your first 10 minutes', 'for': 'Everyone',
     'ask': 'Start fresh and tell us what confused you, what hooked you, and where you nearly quit.'},
    {'id': 'bug_hunt', 'title': 'Bug hunt', 'for': 'Testers · Coders',
     'ask': 'Find something broken. Tell us exactly how to make it happen again, and attach a screenshot.'},
    {'id': 'money_maths', 'title': 'Check the money maths', 'for': 'Finance & economics · Coders',
     'ask': 'Pick a loan, a repayment or an investment return in the game. Is the maths right? Show your working.'},
    {'id': 'make_it_kenyan', 'title': 'Make it Kenyan', 'for': 'Finance & economics · Everyone',
     'ask': 'Rent, salaries, prices, SACCOs, chamas, money market funds, T-bills, mobile loans: what should the game get closer to real life, and with what numbers?'},
    {'id': 'redesign', 'title': 'Redesign one screen', 'for': 'Designers · Everyone',
     'ask': 'Pick one screen. What would you change and why? Attach a sketch or mock-up, or describe it well enough for an engineer to build it.'},
    {'id': 'game_loop', 'title': 'Fix the game loop', 'for': 'Everyone',
     'ask': 'Where does the game get boring or repetitive? What would bring you back every day?'},
    {'id': 'life_event', 'title': 'Write a life event', 'for': 'Everyone',
     'ask': 'A real situation from your life or a friend\'s: what happens, two choices, and what each one costs.'},
    {'id': 'big_idea', 'title': 'The course you never got', 'for': 'Everyone',
     'ask': 'What should every college student learn about money before they graduate? Tell us the lesson you wish you had, and how the game could teach it.'},
]
CHALLENGE_IDS = {c['id'] for c in CHALLENGES}


def _now(now=None):
    return now or datetime.now(timezone.utc)


def opens_at(index):
    d = FIRST_WEEK + timedelta(weeks=index)
    return datetime(d.year, d.month, d.day, tzinfo=NAIROBI)


def challenge_open(challenge_id, now=None):
    """A challenge takes entries from the Monday it opens, and stays open."""
    now = _now(now)
    for i, c in enumerate(CHALLENGES):
        if c['id'] == challenge_id:
            return opens_at(i) <= now
    return False


def profile(uid):
    rows = supabase.table('tester_profiles').select('*').eq('user_id', str(uid)).limit(1).execute().data
    return rows[0] if rows else None


class ProgramError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def save_profile(uid, body):
    """
    Saves only the fields sent:
      heard_from          asked once, after sign-up
      status, course      optional, about you (not asked in the app at the moment)
      ack_role_change     the player has read that paid roles have ended
    """
    uid = str(uid)
    row = {}
    if 'heard_from' in body:
        if body['heard_from'] not in HEARD_IDS:
            raise ProgramError('Pick where you heard about Adulting.')
        row['heard_from'] = body['heard_from']
    if 'role' in body:
        # Older app versions still send a paid role. They've ended; say so plainly.
        raise ProgramError('Paid roles have ended. Adulting is now a volunteer project: update the app to see how to help.', 410)
    if body.get('ack_role_change') is True:
        row['role'] = None
    if 'status' in body:
        if body['status'] is not None and body['status'] not in STATUSES:
            raise ProgramError('Pick student or graduate.')
        row['status'] = body['status']
    if 'course' in body:
        course = str(body['course'] or '').strip()
        if len(course) > 120:
            raise ProgramError('Keep your course under 120 characters.')
        row['course'] = course or None
    if not row:
        raise ProgramError('Nothing to save.')
    row['updated_at'] = datetime.now(timezone.utc).isoformat()
    # One statement, so two quick taps can't both try to create the row. Fields not sent are kept.
    supabase.table('tester_profiles').upsert({'user_id': uid, **row}, on_conflict='user_id').execute()
    return profile(uid)


def contributions(uid):
    uid = str(uid)
    from app.game import money_quiz
    sent, weeks, quiz = parallel(
        lambda: supabase.table('tester_feedback').select('challenge').eq('user_id', uid).execute().data or [],
        lambda: supabase.table('player_weeks').select('completed_at').eq('user_id', uid).eq('status', 'completed').execute().data or [],
        lambda: money_quiz.attempts(uid))
    days = {datetime.fromisoformat(str(w['completed_at']).replace('Z', '+00:00')).astimezone(NAIROBI).date()
            for w in weeks if w.get('completed_at')}
    return {
        'feedback_sent': len(sent),
        'challenges_done': sorted({r['challenge'] for r in sent if r.get('challenge')}),
        'days_played': len(days),
        'weeks_played': len(weeks),
        'quiz_before': quiz['pre']['score'] if 'pre' in quiz else None,
        'quiz_after': quiz['post']['score'] if 'post' in quiz else None,
        'quiz_out_of': len(money_quiz.QUESTIONS),
    }


def state(uid, now=None):
    now = _now(now)
    mine, me = parallel(lambda: contributions(uid), lambda: profile(uid))
    done = set(mine['challenges_done'])
    challenges, current = [], None
    for i, c in enumerate(CHALLENGES):
        start = opens_at(i)
        if start <= now:
            current = c['id']
        challenges.append({**c, 'week': i + 1, 'opens_at': start.isoformat(), 'open': start <= now, 'done': c['id'] in done})
    return {
        # For app versions from before the volunteer change (December 2026), which read these: `open`
        # false hides their hiring card, and the empty fields stop them crashing. Remove once every
        # tester has the update.
        'open': False, 'roles': [], 'max_roles': 0, 'contract_note': '', 'deadline': '2027-01-31T23:59:59+03:00',
        'heard_from_options': HEARD_FROM,
        'profile': me,
        # Picked a paid role before they were removed, and hasn't seen the notice yet.
        'role_ended': bool(me and me.get('role')),
        'challenges': challenges,
        'current': current,
        'contributions': mine,
    }
