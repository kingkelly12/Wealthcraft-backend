"""
Careers: climb a ladder, don't skip it.

Every industry has five rungs: entry -> junior -> mid -> senior -> executive.
Entry jobs need no experience. Higher rungs need months worked, and those
months must mostly come from the same industry: experience elsewhere counts
for a third (transferable skills). So a barista can't walk into Chief
Financial Officer, but can start as a bank teller and climb.

A month of experience is earned on every payday you hold a main job (each
game month for players on game time). Gigs don't count. Finished courses count
as months in their industry (courses.py). Experience belongs to the current
life: it resets when you start a new one.
"""
from app import supabase

LEVELS = ('entry', 'junior', 'mid', 'senior', 'executive')
LEVEL_LABEL = {'entry': 'Entry level', 'junior': 'Junior', 'mid': 'Mid-level', 'senior': 'Senior', 'executive': 'Executive'}
LEVEL_MONTHS = {'entry': 0, 'junior': 6, 'mid': 18, 'senior': 36, 'executive': 60}
TRANSFER = 1 / 3          # experience in other industries counts for a third
# Life events (field:X, app/game/story.py) name an industry by a short word.
FIELDS = {'Finance': 'finance', 'Retail': 'retail', 'Tech': 'tech', 'Marketing': 'marketing', 'Energy': 'energy',
          'Logistics': 'logistics', 'Healthcare': 'health', 'Hospitality': 'hospitality', 'Creative': 'creative',
          'Education': 'education', 'Construction': 'construction', 'Public Service': 'public',
          'Manufacturing': 'manufacturing', 'Telecoms': 'telecoms', 'Aviation': 'aviation', 'Automotive': 'automotive'}
PROMOTION = 0.12          # a promotion from a life event: at least 12% more, or the next rung's pay if that's more


def field_of(industry):
    return FIELDS.get(industry or '')


def promote(uid):
    """A promotion from a life event: the main job moves up a rung (the next rung's title in its industry, at least
    12% more pay). At the top rung, a 12% raise. Returns {'title', 'level', 'monthly'} (the monthly raise), or None."""
    from decimal import Decimal
    uid = str(uid)
    jobs = supabase.table('jobs').select('id, title, salary, level, industry, kind, company').eq('user_id', uid) \
        .eq('is_current', True).execute().data or []
    main = next((j for j in jobs if (j.get('kind') or 'job') != 'gig'), None)
    if not main:
        return None
    salary = Decimal(str(main.get('salary') or 0))
    level = (main.get('level') or 'entry').lower()
    i = LEVELS.index(level) if level in LEVELS else 0
    update = {}
    new_salary = salary * Decimal(str(1 + PROMOTION))
    if i + 1 < len(LEVELS):
        up = LEVELS[i + 1]
        update['level'] = up
        rungs = [r for r in supabase.table('job_market').select('title, company, salary, level, kind')
                 .eq('industry', main.get('industry')).eq('level', up).execute().data or [] if r.get('kind') != 'gig']
        if rungs:
            same = [r for r in rungs if r.get('company') == main.get('company')] or rungs
            rung = max(same, key=lambda r: float(r.get('salary') or 0))
            update['title'] = rung['title']
            new_salary = max(new_salary, Decimal(str(rung.get('salary') or 0)))
    new_salary = new_salary.quantize(Decimal('1'))
    update['salary'] = float(new_salary)
    supabase.table('jobs').update(update).eq('id', main['id']).execute()
    from app.services.profile_service import ProfileService
    import uuid as _uuid
    ProfileService.recalculate_monthly_income(_uuid.UUID(uid))
    return {'title': update.get('title') or main.get('title'), 'level': update.get('level') or level,
            'monthly': ((new_salary - salary) / 12).quantize(Decimal('0.01'))}


def experience(uid) -> dict:
    """{industry: months} for main jobs in this life (current and past), plus finished courses
    (courses.py: a course counts as months in its industry)."""
    rows = supabase.table('jobs').select('industry, months_worked, kind').eq('user_id', str(uid)).execute().data or []
    out = {}
    for r in rows:
        if (r.get('kind') or 'job') == 'gig':
            continue
        months = int(r.get('months_worked') or 0)
        if months > 0:
            key = r.get('industry') or 'Other'
            out[key] = out.get(key, 0) + months
    try:
        from app.game import courses
        for industry, months in courses.credit_months(uid).items():
            out[industry] = out.get(industry, 0) + months
    except Exception:  # a missing courses table never blocks a job
        pass
    return out


def effective_months(exp: dict, industry: str) -> int:
    """Months that count towards a job in `industry`."""
    same = exp.get(industry, 0)
    other = sum(exp.values()) - same
    return int(same + other * TRANSFER)


def required_months(listing) -> int:
    level = (listing.get('level') or 'entry').lower()
    return max(int(listing.get('experience_months') or 0), LEVEL_MONTHS.get(level, 0))


def check(listing, exp: dict) -> dict:
    """Can a player with this experience take this job?"""
    if (listing.get('kind') or 'job') == 'gig':
        return {'eligible': True, 'needed_months': 0, 'have_months': 0}
    need = required_months(listing)
    have = effective_months(exp, listing.get('industry') or 'Other')
    return {'eligible': have >= need, 'needed_months': need, 'have_months': have}


def describe_months(m: int) -> str:
    years, months = divmod(int(m), 12)
    parts = []
    if years:
        parts.append(f"{years} year{'s' if years > 1 else ''}")
    if months or not parts:
        parts.append(f"{months} month{'s' if months != 1 else ''}")
    return ' '.join(parts)


def blocked_message(listing, result) -> str:
    level = LEVEL_LABEL.get((listing.get('level') or 'entry').lower(), 'This')
    industry = listing.get('industry') or 'this industry'
    return (f"{level} roles in {industry} need {describe_months(result['needed_months'])} of experience. "
            f"You have {describe_months(result['have_months'])} that counts. "
            f"Start lower on the {industry} ladder and work your way up.")


def add_month(job_ids) -> None:
    """One more month on the job (called on payday)."""
    for jid in job_ids:
        row = supabase.table('jobs').select('months_worked').eq('id', jid).limit(1).execute().data
        if row:
            supabase.table('jobs').update({'months_worked': int(row[0].get('months_worked') or 0) + 1}).eq('id', jid).execute()

