"""
Jordan's quiz invitations, for players who haven't opened the app when their quiz came due.
Run DAILY (pg_cron, 15:00 UTC). The app also asks when it opens (GET /api/testers/quiz/), so this
only catches players who are away: their invitation arrives as a push (jobs/cast_pushes.py).

* 'pre': players who signed up at least a day ago and never got asked.
* 'post': players whose first quiz was 30+ days ago and who haven't taken the second.
Each player is asked at most once per quiz (money_quiz_invites).
"""
import logging
from datetime import datetime, timedelta, timezone

from app import supabase
from app.game import money_quiz
from app.utils.perf import every_row
from jobs.run_guard import claim_daily_run

logger = logging.getLogger(__name__)
BATCH = 500


def run_tester_quiz(now=None):
    if not claim_daily_run('tester_quiz'):
        return {'skipped': 'already ran today'}
    now = now or datetime.now(timezone.utc)
    sent = {'pre': 0, 'post': 0}

    invited = every_row(lambda: supabase.table('money_quiz_invites').select('user_id, phase').order('user_id').order('phase'))
    asked = {(str(r['user_id']), r['phase']) for r in invited}
    taken = every_row(lambda: supabase.table('money_quiz_attempts').select('user_id, phase, created_at, game_week').order('id'))
    done = {}
    for r in taken:
        done.setdefault(str(r['user_id']), {})[r['phase']] = r

    # Second quiz: due by date (game weeks are checked when the app opens).
    for uid, phases in done.items():
        if 'pre' in phases and 'post' not in phases and (uid, 'post') not in asked \
                and now >= money_quiz.post_due_at(phases['pre']) and sent['post'] < BATCH:
            try:
                sent['post'] += money_quiz.invite(uid, 'post', push=True)
            except Exception:
                logger.exception('Post-quiz invite failed for %s', uid)

    # First quiz: signed up a day or more ago, never asked, never taken.
    cutoff = (now - timedelta(days=1)).isoformat()
    players = every_row(lambda: supabase.table('profiles').select('user_id').lte('created_at', cutoff).order('user_id'))
    for p in players:
        uid = str(p['user_id'])
        if 'pre' in done.get(uid, {}) or (uid, 'pre') in asked or sent['pre'] >= BATCH:
            continue
        try:
            sent['pre'] += money_quiz.invite(uid, 'pre', push=True)
        except Exception:
            logger.exception('Pre-quiz invite failed for %s', uid)
    return sent
