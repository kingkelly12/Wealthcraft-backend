"""
Build with us: the Founding Team recruitment, run inside the game.

Playing is the interview. A player picks the role they want, plays, and sends feedback and weekly
Builder Challenges through the Feedback screen until DEADLINE. After that the team picks up to 100
people from the `builder_shortlist` view (supabase/migrations/20261231996000_builder_program.sql),
which adds up each player's feedback scores (given by the team, 0-3), challenges done, days played
and money-quiz improvement.

There is no CV, no form and no interview: the role, student or graduate, and course are the whole
application.
"""
from datetime import date, datetime, timedelta, timezone

from app import supabase

NAIROBI = timezone(timedelta(hours=3))
DEADLINE = datetime(2027, 1, 31, 23, 59, 59, tzinfo=NAIROBI)
FIRST_WEEK = date(2026, 12, 7)          # a Monday: challenge 1 opens; one more each Monday
MAX_ROLES = 100
CONTRACT_NOTE = ('3-month contracts. Paid roles start when our pilot funding lands in February 2027; '
                 'selected testers get first offers.')

ROLES = [
    {'id': 'qa_playtester', 'title': 'QA Playtester', 'pay': 21000, 'track': 'Testing'},
    {'id': 'eng_intern', 'title': 'Software Engineering Intern', 'pay': 25000, 'track': 'Engineering'},
    {'id': 'eng_junior', 'title': 'Junior Software Engineer', 'pay': 50000, 'track': 'Engineering'},
    {'id': 'design_intern', 'title': 'UI/UX Design Intern', 'pay': 25000, 'track': 'Design'},
    {'id': 'design_junior', 'title': 'Junior UI/UX Designer', 'pay': 45000, 'track': 'Design'},
    {'id': 'finance', 'title': 'Finance & Learning Associate', 'pay': 30000, 'track': 'Finance'},
]
ROLE_IDS = {r['id'] for r in ROLES}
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

# One a week. `for` is who it suits best; everyone can do every challenge.
CHALLENGES = [
    {'id': 'first_10', 'title': 'Your first 10 minutes', 'for': 'Everyone',
     'ask': 'Start fresh and tell us what confused you, what hooked you, and where you nearly quit.'},
    {'id': 'bug_hunt', 'title': 'Bug hunt', 'for': 'Engineering · Testing',
     'ask': 'Find something broken. Tell us exactly how to make it happen again, and attach a screenshot.'},
    {'id': 'money_maths', 'title': 'Check the money maths', 'for': 'Finance · Engineering',
     'ask': 'Pick a loan, a repayment or an investment return in the game. Is the maths right? Show your working.'},
    {'id': 'make_it_kenyan', 'title': 'Make it Kenyan', 'for': 'Finance · Everyone',
     'ask': 'Rent, salaries, prices, SACCOs, chamas, money market funds, T-bills, mobile loans: what should the game get closer to real life, and with what numbers?'},
    {'id': 'redesign', 'title': 'Redesign one screen', 'for': 'Design · Engineering',
     'ask': 'Pick one screen. What would you change and why? Attach a sketch or mock-up, or describe it well enough for an engineer to build it.'},
    {'id': 'game_loop', 'title': 'Fix the game loop', 'for': 'Everyone',
     'ask': 'Where does the game get boring or repetitive? What would bring you back every day?'},
    {'id': 'life_event', 'title': 'Write a life event', 'for': 'Everyone',
     'ask': 'A real situation from your life or a friend\'s: what happens, two choices, and what each one costs.'},
    {'id': 'your_pitch', 'title': 'Your pitch', 'for': 'Everyone',
     'ask': 'If you joined the team, what is the first thing you would build or fix, and how?'},
]
CHALLENGE_IDS = {c['id'] for c in CHALLENGES}


def _now(now=None):
    return now or datetime.now(timezone.utc)


def opens_at(index):
    d = FIRST_WEEK + timedelta(weeks=index)
    return datetime(d.year, d.month, d.day, tzinfo=NAIROBI)


def is_open(now=None):
    return _now(now) <= DEADLINE


def challenge_open(challenge_id, now=None):
    """A challenge takes entries from the Monday it opens until the deadline."""
    now = _now(now)
    for i, c in enumerate(CHALLENGES):
        if c['id'] == challenge_id:
            return opens_at(i) <= now <= DEADLINE
    return False


def profile(uid):
    rows = supabase.table('tester_profiles').select('*').eq('user_id', str(uid)).limit(1).execute().data
    return rows[0] if rows else None


class ProgramError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def save_profile(uid, body):
    """Saves only the fields sent. heard_from is asked once, after sign-up; the rest is the application."""
    uid = str(uid)
    row = {}
    if 'heard_from' in body:
        if body['heard_from'] not in HEARD_IDS:
            raise ProgramError('Pick where you heard about Adulting.')
        row['heard_from'] = body['heard_from']
    if 'role' in body:
        if body['role'] is not None and body['role'] not in ROLE_IDS:
            raise ProgramError('Pick a role.')
        if body['role'] and not is_open():
            raise ProgramError('Applications closed on 31 January.', 409)
        row['role'] = body['role']
    if 'status' in body:
        if body['status'] not in STATUSES:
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
    sent = supabase.table('tester_feedback').select('challenge').eq('user_id', uid).execute().data or []
    weeks = (supabase.table('player_weeks').select('completed_at').eq('user_id', uid)
             .eq('status', 'completed').execute().data or [])
    days = {datetime.fromisoformat(str(w['completed_at']).replace('Z', '+00:00')).astimezone(NAIROBI).date()
            for w in weeks if w.get('completed_at')}
    from app.game import money_quiz
    quiz = money_quiz.attempts(uid)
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
    mine = contributions(uid)
    done = set(mine['challenges_done'])
    challenges, current = [], None
    for i, c in enumerate(CHALLENGES):
        start = opens_at(i)
        open_ = start <= now <= DEADLINE
        if start <= now:
            current = c['id']
        challenges.append({**c, 'week': i + 1, 'opens_at': start.isoformat(), 'open': open_, 'done': c['id'] in done})
    return {
        'open': now <= DEADLINE,
        'deadline': DEADLINE.isoformat(),
        'max_roles': MAX_ROLES,
        'contract_note': CONTRACT_NOTE,
        'roles': ROLES,
        'heard_from_options': HEARD_FROM,
        'profile': profile(uid),
        'challenges': challenges,
        'current': current if now <= DEADLINE else None,
        'contributions': mine,
    }
