"""
The money-knowledge quiz Founding Testers take twice: on day one ('pre') and again after a month of
play ('post'). The change in score is the program's main result.

The questions: the three widely used financial-literacy questions (compound interest, inflation,
diversification), four on loans, credit, emergency savings and the true cost of credit, and a 1-5
confidence rating. Every question has "I don't know", so guesses don't pass for knowledge.

The answers are never shown after the first quiz (it would teach the second one). After the second
quiz the player sees both scores and every answer with a short explanation.

Jordan (the cast's best friend) asks by text: the first time the player opens the app after signing
up, and again once the second quiz is due (30 days after the first, or 70 game weeks, whichever
comes first). Replying "let's do it" opens the quiz.
"""
from datetime import datetime, timedelta, timezone

from app import supabase

POST_AFTER_DAYS = 30
POST_AFTER_WEEKS = 70
# Build with us picks people after 31 January, so on 24 January the second quiz opens for everyone
# who took the first at least a week earlier: every candidate's before-and-after counts.
POST_OPEN_FOR_ALL = datetime(2027, 1, 24, tzinfo=timezone(timedelta(hours=3)))
POST_MIN_DAYS = 7
REWARD = {'pre': 500, 'post': 1000}   # play money, a thank-you

DONT_KNOW = "I don't know"

QUESTIONS = [
    {
        'id': 'compound',
        'topic': 'Saving',
        'text': 'You put KES 10,000 in a savings account that pays 2% interest a year. You leave it there for 5 years. How much is in the account?',
        'options': ['More than KES 10,200', 'Exactly KES 10,200', 'Less than KES 10,200', DONT_KNOW],
        'answer': 0,
        'why': 'You earn 2% (KES 200) in the first year, then interest on that interest every year after. After 5 years it is about KES 11,041.',
    },
    {
        'id': 'inflation',
        'topic': 'Inflation',
        'text': 'Your savings earn 1% a year and prices rise by 5% a year. After one year, what can you buy with that money?',
        'options': ['More than today', 'The same as today', 'Less than today', DONT_KNOW],
        'answer': 2,
        'why': 'Prices grew faster than your money, so it buys less. Saving at less than inflation loses value.',
    },
    {
        'id': 'diversify',
        'topic': 'Investing',
        'text': 'Buying shares in one company is usually safer than buying a fund that holds many companies.',
        'options': ['True', 'False', DONT_KNOW],
        'answer': 1,
        'why': 'A fund spreads your money over many companies, so one bad company hurts much less. That is diversification.',
    },
    {
        'id': 'loan_rate',
        'topic': 'Borrowing',
        'text': 'You need KES 20,000 for one year. Loan A charges 5% a month. Loan B charges 20% a year. Which costs less?',
        'options': ['Loan A', 'Loan B', 'They cost the same', DONT_KNOW],
        'answer': 1,
        'why': '5% a month is 60% a year before compounding, three times Loan B. Many app loans quote a monthly or weekly rate, which hides how expensive they are.',
    },
    {
        'id': 'credit',
        'topic': 'Credit',
        'text': 'What usually happens when you miss loan repayments?',
        'options': [
            'Future loans get harder to get and more expensive',
            'Nothing, as long as you pay it back eventually',
            'Only that one loan is affected',
            DONT_KNOW,
        ],
        'answer': 0,
        'why': 'Missed payments are reported to credit bureaus (CRB in Kenya). Lenders then refuse you or charge more.',
    },
    {
        'id': 'emergency',
        'topic': 'Planning',
        'text': 'How much is usually recommended for an emergency fund?',
        'options': [
            "3 to 6 months of essential expenses",
            "One week's pay",
            'Nothing until all debts are paid',
            DONT_KNOW,
        ],
        'answer': 0,
        'why': '3 to 6 months of rent, food, transport and bills covers a job loss or emergency without borrowing.',
    },
    {
        'id': 'true_cost',
        'topic': 'Spending',
        'text': 'A phone costs KES 50,000 cash, or KES 3,000 a month for 24 months. How much extra does paying monthly cost?',
        'options': ['KES 3,000', 'KES 22,000', 'KES 72,000', DONT_KNOW],
        'answer': 1,
        'why': '24 payments of KES 3,000 is KES 72,000: KES 22,000 more than the cash price.',
    },
]

CONFIDENCE = {
    'text': 'How confident do you feel managing your money?',
    'labels': ['Not at all', 'A little', 'Somewhat', 'Quite', 'Very'],
}


class QuizError(Exception):
    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def _time(value):
    t = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def attempts(uid):
    rows = supabase.table('money_quiz_attempts').select('*').eq('user_id', str(uid)).execute().data or []
    return {r['phase']: r for r in rows}


def _game_week(uid):
    rows = supabase.table('player_game_clock').select('week').eq('user_id', str(uid)).limit(1).execute().data
    return int(rows[0]['week']) if rows else None


def post_due_at(pre):
    """When the second quiz opens: 30 days after the first (or 24 January, if that's sooner and at
    least a week after the first), or 70 game weeks later if that comes first."""
    taken = _time(pre['created_at'])
    due = taken + timedelta(days=POST_AFTER_DAYS)
    return min(due, max(POST_OPEN_FOR_ALL, taken + timedelta(days=POST_MIN_DAYS)))


def post_open(uid, pre, now=None, week=None):
    now = now or datetime.now(timezone.utc)
    if now >= post_due_at(pre):
        return True
    week = _game_week(uid) if week is None else week
    # A new life starts the week count again; then only the days count.
    return pre.get('game_week') is not None and week is not None and week - int(pre['game_week']) >= POST_AFTER_WEEKS


def due_phase(uid, done=None, now=None):
    """'pre', 'post', or None: the quiz this player should take now."""
    done = attempts(uid) if done is None else done
    if 'pre' not in done:
        return 'pre'
    if 'post' not in done and post_open(uid, done['pre'], now):
        return 'post'
    return None


def public_questions():
    return [{k: q[k] for k in ('id', 'topic', 'text', 'options')} for q in QUESTIONS]


def _review(answers):
    return [{
        'id': q['id'], 'text': q['text'], 'options': q['options'], 'answer': q['answer'],
        'chosen': answers.get(q['id']), 'correct': answers.get(q['id']) == q['answer'], 'why': q['why'],
    } for q in QUESTIONS]


def state(uid):
    done = attempts(uid)
    phase = due_phase(uid, done)
    pre, post = done.get('pre'), done.get('post')
    out = {
        'due': phase,
        'pre_done': pre is not None,
        'post_done': post is not None,
        'post_opens_at': post_due_at(pre).isoformat() if pre and not post else None,
        'reward': REWARD.get(phase) if phase else None,
        'questions': public_questions() if phase else None,
        'confidence': CONFIDENCE if phase else None,
    }
    if pre and post:
        out['result'] = _result(pre, post)
    return out


def _result(pre, post):
    return {
        'before': {'score': pre['score'], 'out_of': pre['out_of'], 'confidence': pre.get('confidence')},
        'after': {'score': post['score'], 'out_of': post['out_of'], 'confidence': post.get('confidence')},
        'review': _review(post.get('answers') or {}),
    }


def submit(uid, phase, answers, confidence):
    uid = str(uid)
    if phase not in ('pre', 'post'):
        raise QuizError('VALIDATION_ERROR', 'Unknown quiz.')
    if not isinstance(answers, dict):
        raise QuizError('VALIDATION_ERROR', 'Send your answers.')
    clean = {}
    for q in QUESTIONS:
        a = answers.get(q['id'])
        if not isinstance(a, int) or isinstance(a, bool) or not 0 <= a < len(q['options']):
            raise QuizError('VALIDATION_ERROR', 'Answer every question.')
        clean[q['id']] = a
    if not isinstance(confidence, int) or isinstance(confidence, bool) or not 1 <= confidence <= 5:
        raise QuizError('VALIDATION_ERROR', 'Pick how confident you feel, from 1 to 5.')

    done = attempts(uid)
    if phase in done:
        raise QuizError('ALREADY_DONE', "You've already taken this quiz.", 409)
    if due_phase(uid, done) != phase:
        raise QuizError('NOT_YET', 'Your second quiz opens a month after your first.', 409)

    score = sum(1 for q in QUESTIONS if clean[q['id']] == q['answer'])
    row = {'user_id': uid, 'phase': phase, 'answers': clean, 'score': score, 'out_of': len(QUESTIONS),
           'confidence': confidence, 'game_week': _game_week(uid), 'created_at': datetime.now(timezone.utc).isoformat()}
    try:
        saved = supabase.table('money_quiz_attempts').insert(row).execute().data[0]
    except Exception as e:   # two taps at once: the first one counts
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            raise QuizError('ALREADY_DONE', "You've already taken this quiz.", 409)
        raise

    from app.services.balance_service import BalanceService
    reward = REWARD[phase]
    BalanceService.add_balance(uid, reward, 'Money quiz: thanks from Jordan', category='cast')

    out = {'phase': phase, 'score': score, 'out_of': len(QUESTIONS), 'reward': reward}
    if phase == 'pre':
        out['post_opens_at'] = post_due_at(saved).isoformat()
    else:
        out['result'] = _result(done['pre'], saved)
    return out


# --- Jordan's invitation ------------------------------------------------------------------------

INVITE = {
    'pre': ("ok quick one before you dive in 👀 I made a 2 minute money quiz. no pressure, no wrong vibes. "
            "I'll ask the same again in a month to see how much you've levelled up. + $500 if you do it"),
    'post': ("it's been a month 👀 remember my money quiz? same questions, let's see how much you've learned. "
             "+ $1,000 if you do it, and I'll show you all the answers after"),
}


def invite(uid, phase, push=False):
    """Jordan asks, once per quiz. Returns True when the text went out."""
    from app.game import cast
    uid = str(uid)
    try:
        supabase.table('money_quiz_invites').insert({'user_id': uid, 'phase': phase}).execute()
    except Exception as e:
        if '23505' in str(e) or 'duplicate' in str(e).lower():
            return False          # already asked
        raise
    cast.send(uid, 'bestie', INVITE[phase], keep=True,
              push_due_at=datetime.now(timezone.utc) if push else None,
              replies=[
                  {**cast._opt('a', "Let's do it", 'yesss. go go go 🧠', rel=2), 'action': 'open:/quiz'},
                  cast._opt('b', 'Later', "ok but don't forget. it's on your home screen 👀"),
              ])
    return True


def ensure_invited(uid):
    """Called when the app asks for the quiz state: Jordan asks if the quiz is due and he hasn't yet."""
    phase = due_phase(uid)
    if not phase:
        return None
    asked = supabase.table('money_quiz_invites').select('phase').eq('user_id', str(uid)).eq('phase', phase).limit(1).execute().data
    if asked:
        return None
    return phase if invite(uid, phase) else None
