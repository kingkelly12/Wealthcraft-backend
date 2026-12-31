"""
Build with us: the volunteer programme, run inside the game.

Everyone who signs up is a volunteer tester: there is no separate sign-up. Players help shape Adulting
into a financial education course for college and university students by playing and sending feedback.
Nothing is paid: there are no roles, no pay and no hiring decision. (The weekly Builder Challenges
ended in December 2026; entries already sent are kept in tester_feedback.)

The `volunteer_contributors` view (supabase/migrations/20261231998000_volunteer_program.sql) ranks
players by what they've contributed, for credits and thank-yous.

`role` is left over from the paid-roles version (December 2026). A profile that still has one gets a
one-time notice that paid roles have ended; acknowledging it clears the role.
"""
from datetime import datetime, timezone

from app import supabase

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


def state(uid):
    me = profile(uid)
    return {
        # For app versions from before the volunteer change (December 2026), which read these: `open`
        # false hides their hiring card, and the empty fields stop them crashing. Remove once every
        # tester has the update. No challenges and no current one hides their Builder Challenge card.
        'open': False, 'roles': [], 'max_roles': 0, 'contract_note': '', 'deadline': '2027-01-31T23:59:59+03:00',
        'heard_from_options': HEARD_FROM,
        'profile': me,
        # Picked a paid role before they were removed, and hasn't seen the notice yet.
        'role_ended': bool(me and me.get('role')),
        'challenges': [], 'current': None,
        'contributions': {'feedback_sent': 0, 'challenges_done': [], 'days_played': 0, 'weeks_played': 0,
                          'quiz_before': None, 'quiz_after': None, 'quiz_out_of': 0},
    }
