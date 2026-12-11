"""
Cohorts: a group of students from one institution, so a pilot can report what that group learned.

The team creates a cohort (a row in `cohorts`, e.g. code STRATH-BCOM-27, Strathmore University, BCom
Year 2). Students pick it from the list of open classes in the app (Settings -> Your class), so the
lecturer only has to tell them to; there is nothing to hand out. The code is the internal id. Each
player belongs to at most one cohort at a time; picking another moves them.

Results are read from two views (supabase/migrations/20261231999000_cohorts.sql):
  cohort_report            one row per cohort: members, play, quiz before and after, confidence
  cohort_question_report   one row per cohort and question: % right and % "I don't know", before and after
Both count only students whose first quiz was a true baseline (taken no earlier than a week before
they joined), so students who'd already played for months don't inflate the gain.
"""
import re
from datetime import date, datetime, timezone

from app import supabase

CODE = re.compile(r'^[A-Z0-9][A-Z0-9-]{2,23}$')


class CohortError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status


def normalise(code):
    return re.sub(r'\s+', '', str(code or '')).upper()


def _cohort(code):
    rows = supabase.table('cohorts').select('*').eq('code', code).limit(1).execute().data
    return rows[0] if rows else None


def _public(c, joined_at=None):
    return {'code': c['code'], 'name': c['name'], 'institution': c['institution'], 'joined_at': joined_at}


def options(today=None):
    """Classes a student can pick now: active and not past their end date, by institution."""
    rows = supabase.table('cohorts').select('*').eq('active', True).execute().data or []
    return sorted((_public(c) for c in rows if _open(c, today)), key=lambda c: (c['institution'], c['name']))


def mine(uid):
    rows = (supabase.table('tester_profiles').select('cohort_code, cohort_joined_at')
            .eq('user_id', str(uid)).limit(1).execute().data)
    row = rows[0] if rows else None
    if not row or not row.get('cohort_code'):
        return None
    c = _cohort(row['cohort_code'])
    return _public(c, row.get('cohort_joined_at')) if c else None


def _open(c, today=None):
    today = today or datetime.now(timezone.utc).date()
    ends = c.get('ends_on')
    if ends and date.fromisoformat(str(ends)[:10]) < today:
        return False
    return bool(c.get('active', True))


def join(uid, code, today=None):
    code = normalise(code)
    if not CODE.match(code):
        raise CohortError('Pick your class from the list.')
    c = _cohort(code)
    if not c:
        raise CohortError("We couldn't find that class. Pull down to refresh the list.", 404)
    if not _open(c, today):
        raise CohortError('That class has closed.', 409)
    current = mine(uid)
    if current and current['code'] == code:
        return current
    now = datetime.now(timezone.utc).isoformat()
    supabase.table('tester_profiles').upsert(
        {'user_id': str(uid), 'cohort_code': code, 'cohort_joined_at': now, 'updated_at': now},
        on_conflict='user_id').execute()
    return _public(c, now)


def leave(uid):
    supabase.table('tester_profiles').upsert(
        {'user_id': str(uid), 'cohort_code': None, 'cohort_joined_at': None,
         'updated_at': datetime.now(timezone.utc).isoformat()},
        on_conflict='user_id').execute()
