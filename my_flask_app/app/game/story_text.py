"""
The text form of event consequences, as written in scripts/events/*.txt, compiled to the JSON that
app/game/story.py runs (life_event_choices.effects). Used by scripts/events/build_new_events.py.

An effects line follows a choice and starts with ">". Steps are separated by ";":

    > partner +10; flag dream_wedding_refused 12w; then "The Wedding Argument" in 2w

A step with a chance or a condition branches. Inside a branch, steps are separated by ",":

    > 40%: warn landlord, say "She opens the wardrobe." | else: say "She never checks the wardrobe."
    > 30%+boss: raise 150 | else: boss -5           (odds rise one point per point of boss standing above 50)
    > if flag:warn_landlord: evict | else: warn landlord
    > if partner<45 & !kids: breakup | else: partner -15

Steps:
    <meter> +N / -N     partner landlord boss friends car neighbours kids mom bestie roommate ex credit
    warn landlord|boss  a warning that lasts 26 weeks (flag warn_landlord)
    flag NAME [Nw]      a flag, for N weeks or until unflagged;  unflag NAME
    then "Title" in Nw  deal that event to this player in N weeks
    say "text"          added to the outcome (for the branch that happened)
    cash ±N, sanity ±N, income ±N   extra money, sanity, monthly income
    debt N R% Mm "Name"   a debt you now owe (no cash);  borrow N R% Mm "Name"  the same, with the cash
    raise N, laid_off N (redundancy pay), move_in N (your rent share at their place), alimony ±N, child_support ±N
    stage dating|committed|engaged|married, custody you|ex, crb [Nw]
    evict move_home fired quit hired meet engage marry breakup divorce separate reconcile move_out
    (hired: the best-paid main job you have the experience for, if you have none)
    pregnant end_pregnancy birth adopt car_writeoff car_sold
    roommate_notice (four weeks' notice to your real roommate) roommate_out (they move out)
    Your business (the biggest one you run, app/game/business.py):
    biz rep ±N            its reputation (0-100)
    biz demand ±P% Nw     more or fewer customers for the next N weeks
    biz cap ±P% Nw        more or less you can serve (a broken oven, a new hire) for N weeks
    biz cash ±W           money in weeks of its usual profit (scales with the business; may be 0.5)
    biz cost ±P% Nw       a cost of P% of its usual weekly profit, every week for N weeks (a rent rise)
    biz share +P% Nw      a partner takes P% of each week's profit for N weeks (an investor's cut)
    staybnb boost Nw      your Staybnb listing gets more bookings for N weeks (app/game/staybnb.py)
    promote               your main job moves up a rung: the next title in its field, 12%+ more (app/game/careers.py)
    raise -N              a pay cut of N a month
    gig_pay ±N            your side gig pays N more (or less) a week;  gig_end  the gig ends
    pay_debt N            pay N (or what you have, or what's owed) off your costliest debt, from your cash
                          (in the JSON, "name" picks a debt by name: {"act": "pay_debt", "n": 130, "name": "loan app"})

Conditions (the event header's 4th field, comma separated; also after "if"):
    job no_job (a main job or not: a gig alone is no_job)  rental no_rental vehicle student_loan payday owner
    single stage:X stage:X+ partner cohabiting opposite_sex same_sex player:guy|girl
    partner_known (they have a page: app/game/partners.json)  partner_working (and they're not between jobs)
    partner_from:africa   partner_is:KEY (one particular person, e.g. partner_is:kiptoo; comes through its own slot: moments.py)
    Text, with partner_known, partner_working or partner_is: {partner_job} {partner_gig} {partner_mum} {partner_dad} {partner_sister}
    {partner_brother} (younger) {partner_likes} (a list) {partner_dislike}; a or an won't fit every job, so avoid them
    flag:NAME kids kids_home kid_age:A-B pregnant ex divorced pays_support age:A-B
    has_roommate (a real roommate shares your rented place)
    business (you run one)  business:food|shop|beauty|service|venue|farm|online (your biggest is that kind)
    staybnb (your room is listed or paused on Staybnb)   mortgage (you're paying one off)
    employed (a main job, not only a gig)  gig (a side gig)  field:X (your main job's field: finance retail tech
    marketing energy logistics health hospitality creative education construction public manufacturing telecoms
    aviation automotive)  level:entry|junior|mid|senior|executive (+ for that rung or higher)
    tenure:A-B (months in your main job)
    How long you've had it (A-B, or A for A or more; months are paydays, 13 a year):
    home_owned:A-B (months in the home you own and live in)  biz_owned:A-B (months you've run your biggest business)
    hosted:A-B (months your room has been on Staybnb)  mortgage_paid:A-B (percent of your mortgage paid off)
    Text: {job} (your main job's title) and {company} (its employer).
    debt (you owe money; a mortgage doesn't count)  loan_app_debt (you owe a loan app)  invests (you hold stocks)  balance<N, balance>=N (cash in hand)
    crypto (you hold some)  debts:A-B (how many debts, a mortgage not counted)  jobless:A-B (weeks without a main job)
    startup (you run one: app/game/startup.py)  startup:build|fit|grow|scale|lead (its stage)   Text: {startup} (its name)
    just:NAME (it happened in the last few weeks: app/game/moments.py, MOMENTS plus laid_off, fired, quit)
    dream:KEY (the player picked that dream: app/game/dreams.py)
    <meter><op>N (e.g. partner<45, boss>=60)   followup (only as a follow-up)   urgent (dealt first)
    !<condition> negates.
"""
import re

METERS = {'partner', 'landlord', 'boss', 'friends', 'car', 'neighbours', 'kids', 'mom', 'bestie', 'roommate', 'ex', 'credit'}
BARE = {'evict', 'move_home', 'fired', 'quit', 'hired', 'meet', 'engage', 'marry', 'breakup', 'divorce', 'separate', 'reconcile',
        'move_out', 'pregnant', 'end_pregnancy', 'birth', 'adopt', 'car_writeoff', 'car_sold',
        'roommate_notice', 'roommate_out', 'mom_dream', 'promote', 'gig_end'}
NUMBERED = {'raise', 'laid_off', 'move_in', 'alimony', 'child_support', 'mom_fund'}   # mom_fund: +/- dollars in Mum's fund
STAGES = {'dating', 'committed', 'engaged', 'married'}
WARN_WEEKS = 26
# Changes that can upend a life: an event with any of these is "major" (one a week at most).
MAJOR = {'evict', 'move_home', 'fired', 'laid_off', 'breakup', 'divorce', 'separate', 'car_writeoff',
         'pregnant', 'crb', 'birth', 'marry'}
# The text tokens events may use (filled in by story.fill).
TOKENS = {'partner', 'Partner', 'he', 'He', 'him', 'Him', 'his', 'His', 'himself', 'Himself', 'ex', 'Ex',
          'ex_he', 'Ex_he', 'ex_him', 'ex_his', 'Ex_his', 'ex_himself', 'kid', 'Kid', 'kid_he', 'Kid_he',
          'kid_him', 'kid_his', 'Kid_his', 'kid_himself', 'roommate', 'business', 'Business', 'job', 'Job', 'company', 'Company', 'startup', 'Startup'}
# ...and what's on a partner's page (partners.words). They need the condition partner_known or partner_working.
PARTNER_TOKENS = {'partner_job', 'partner_gig', 'partner_mum', 'partner_dad', 'partner_sister', 'partner_brother',
                  'partner_likes', 'partner_dislike'}
TOKENS |= PARTNER_TOKENS


def walk(steps):
    for s in steps or []:
        yield s
        for key in ('do', 'else'):
            yield from walk(s.get(key))


def kind(s):
    if 'm' in s:
        return s['m']
    return s.get('act') or next((k for k in ('flag', 'unflag', 'then', 'say', 'cash', 'sanity', 'income') if k in s), None)


def is_major(all_steps) -> bool:
    """all_steps: one list of steps per choice."""
    return any(kind(s) in MAJOR for steps in all_steps for s in walk(steps))

_COND_WORDS = {'job', 'no_job', 'rental', 'no_rental', 'vehicle', 'student_loan', 'payday', 'owner', 'single',
               'partner', 'partner_known', 'partner_working', 'cohabiting', 'opposite_sex', 'same_sex', 'kids', 'kids_home', 'pregnant', 'ex', 'divorced',
               'pays_support', 'followup', 'urgent', 'has_roommate', 'mom_goal', 'business', 'staybnb', 'mortgage',
               'employed', 'gig', 'debt', 'loan_app_debt', 'invests', 'crypto', 'startup'}
# Things that just happened (app/game/moments.py keeps them; a test checks this list matches).
JUST = ('job_lost', 'laid_off', 'fired', 'quit', 'breakup', 'startup_ended', 'crunch', 'new_baby', 'married', 'engaged', 'bought_home',
        'mortgage_free', 'founded', 'new_business', 'lost_business', 'new_job', 'promoted', 'moved_back', 'moved', 'moved_in', 'new_love',
        'committed', 'debt_free', 'went_broke', 'market_down', 'market_up', 'startup_stage', 'lost_car', 'new_car', 'first_invest',
        'loan_cleared', 'new_debt', 'cash_milestone', 'credit_down', 'credit_up')
FIELD_WORDS = ('finance', 'retail', 'tech', 'marketing', 'energy', 'logistics', 'health', 'hospitality', 'creative',
               'education', 'construction', 'public', 'manufacturing', 'telecoms', 'aviation', 'automotive')
_COND_RE = re.compile(r'^!?(?:(?:stage:(?:single|dating|committed|engaged|married)\+?)|(?:player:(?:guy|girl))|'
                      r'(?:flag:\w+)|(?:partner_from:africa)|(?:partner_is:[a-z]+)|(?:kid_age:\d+(?:-\d+)?)|(?:age:\d+(?:-\d+)?)|'
                      r'(?:business:(?:food|shop|beauty|service|venue|farm|online))|'
                      r'(?:field:(?:' + '|'.join(FIELD_WORDS) + r'))|'
                      r'(?:level:(?:entry|junior|mid|senior|executive)\+?)|(?:tenure:\d+(?:-\d+)?)|'
                      r'(?:just:(?:' + '|'.join(JUST) + r'))|(?:startup:(?:build|fit|grow|scale|lead))|'
                      r'(?:(?:home_owned|biz_owned|hosted|mortgage_paid|jobless|debts):\d+(?:-\d+)?)|'
                      r'(?:balance(?:<=|>=|<|>)\d+)|'
                      r'(?:mom_stage:(?:working|no_nights|part_time|retired)\+?)|'
                      r'(?:dream:(?:retire_mom|find_love|first_car|own_home|family|owe_nobody|business|millionaire))|'
                      r'(?:(?:' + '|'.join(sorted(METERS)) + r')(?:<=|>=|<|>|=)-?\d+))$')


class EffectError(ValueError):
    pass


def condition_ok(token) -> bool:
    t = token.strip()
    return t.lstrip('!') in _COND_WORDS or bool(_COND_RE.match(t))


def _split(text, sep):
    """Split on sep outside double quotes."""
    out, cur, quoted = [], '', False
    for ch in text:
        if ch == '"':
            quoted = not quoted
        if ch == sep and not quoted:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    out.append(cur)
    return [p.strip() for p in out if p.strip()]


def _num(s):
    try:
        return float(s) if '.' in s else int(s)
    except ValueError:
        raise EffectError(f'a number was expected: "{s}"')


def _weeks(s):
    m = re.fullmatch(r'(\d+)w', s)
    if not m:
        raise EffectError(f'weeks look like "8w": "{s}"')
    return int(m.group(1))


def atom(text):
    t = text.strip()
    m = re.fullmatch(r'(\w+)\s+([+-]\d+)', t)
    if m and m.group(1) in METERS:
        return {'m': m.group(1), 'd': int(m.group(2))}
    m = re.fullmatch(r'say\s+"(.+)"', t)
    if m:
        return {'say': m.group(1)}
    m = re.fullmatch(r'then\s+"(.+)"\s+in\s+(\d+)w', t)
    if m:
        return {'then': m.group(1), 'w': int(m.group(2))}
    m = re.fullmatch(r'(debt|borrow)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)%\s+(\d+)m(?:\s+"(.+)")?', t)
    if m:
        return {'act': m.group(1), 'n': _num(m.group(2)), 'rate': _num(m.group(3)), 'months': int(m.group(4)),
                **({'name': m.group(5)} if m.group(5) else {})}
    m = re.fullmatch(r'gig_pay\s+([+-]\d+)', t)
    if m:
        return {'act': 'gig_pay', 'n': int(m.group(1))}
    m = re.fullmatch(r'staybnb\s+boost\s+(\d+)w', t)
    if m:
        return {'act': 'staybnb_boost', 'w': int(m.group(1))}
    m = re.fullmatch(r'biz\s+rep\s+([+-]\d+)', t)
    if m:
        return {'act': 'biz', 'rep': int(m.group(1))}
    m = re.fullmatch(r'biz\s+(demand|cap|cost)\s+([+-]\d+)%\s+(\d+)w', t)
    if m:
        return {'act': 'biz', m.group(1): int(m.group(2)) / 100, 'w': int(m.group(3))}
    m = re.fullmatch(r'biz\s+share\s+\+(\d+)%\s+(\d+)w', t)
    if m and 0 < int(m.group(1)) < 100:
        return {'act': 'biz', 'share': int(m.group(1)) / 100, 'w': int(m.group(2))}
    m = re.fullmatch(r'biz\s+cash\s+([+-]\d+(?:\.\d+)?)', t)
    if m:
        return {'act': 'biz', 'cash': float(m.group(1))}
    words = t.split()
    head, rest = words[0], words[1:]
    if head == 'warn' and len(rest) == 1 and rest[0] in ('landlord', 'boss'):
        return {'flag': f'warn_{rest[0]}', 'w': WARN_WEEKS}
    if head == 'flag' and len(rest) in (1, 2) and re.fullmatch(r'\w+', rest[0]):
        return {'flag': rest[0], 'w': _weeks(rest[1]) if len(rest) == 2 else None}
    if head == 'unflag' and len(rest) == 1:
        return {'unflag': rest[0]}
    if head in ('cash', 'sanity', 'income') and len(rest) == 1:
        return {head: _num(rest[0])}
    if head == 'pay_debt' and len(rest) == 1:
        return {'act': 'pay_debt', 'n': _num(rest[0])}
    if head in NUMBERED and len(rest) == 1:
        return {'act': head, 'n': _num(rest[0])}
    if head in ('move_in', 'laid_off') and not rest:   # the number is optional for these
        return {'act': head}
    if head == 'stage' and len(rest) == 1 and rest[0] in STAGES:
        return {'act': 'stage', 'to': rest[0]}
    if head == 'custody' and len(rest) == 1 and rest[0] in ('you', 'ex'):
        return {'act': 'custody', 'to': rest[0]}
    if head == 'crb' and len(rest) <= 1:
        return {'act': 'crb', **({'w': _weeks(rest[0])} if rest else {})}
    if head in BARE and not rest:
        return {'act': head}
    raise EffectError(f'not a step: "{t}"')


def _branch(clause):
    # "if flag:x: ..." - conditions contain colons too: the body starts at the first colon followed by a space.
    m = re.match(r'^(if\s+.+?|\d+%(?:\+\w+)?)\s*:\s(.*)$', clause)
    if not m:
        raise EffectError(f'a branch needs "40%:" or "if ...:" then the steps: "{clause}"')
    test, body = m.group(1), m.group(2)
    if re.match(r'^(if\s|\d+%)', body):
        # "35%: if A: x | else: y" - the else belongs to the inner branch; the chance has no else.
        do, other = [_branch(body)], []
        return _test_step(test, clause, do, other)
    parts = _split(body, '|')
    do = [atom(a) for a in _split(parts[0], ',')]
    other = []
    if len(parts) >= 2:
        if not parts[1].startswith('else:'):
            raise EffectError(f'the second branch starts with "else:": "{clause}"')
        # A chain: "if A: x | else: 40%: y | else: z" - the else is itself a branch.
        tail = ' | '.join([parts[1][5:].strip()] + parts[2:])
        if re.match(r'^(if\s|\d+%)', tail):
            other = [_branch(tail)]
        elif len(parts) > 2:
            raise EffectError(f'one "| else:" at most, unless the else is another "40%:" or "if ...:": "{clause}"')
        else:
            other = [atom(a) for a in _split(tail, ',')]
    return _test_step(test, clause, do, other)


def _test_step(test, clause, do, other):
    if test.startswith('if '):
        conds = [c.strip() for c in test[3:].split('&')]
        bad = [c for c in conds if not condition_ok(c)]
        if bad:
            raise EffectError(f'unknown condition {bad[0]}')
        return {'if': conds, 'do': do, 'else': other}
    pct = re.fullmatch(r'(\d+)%(?:\+(\w+))?', test)
    if pct.group(2) and pct.group(2) not in METERS:
        raise EffectError(f'odds follow a standing: "{pct.group(2)}"')
    return {'chance': int(pct.group(1)) / 100, **({'odds': pct.group(2)} if pct.group(2) else {}), 'do': do, 'else': other}


def compile_effects(line):
    """'> partner +10; 40%: ... | else: ...' -> [steps]."""
    body = line.strip()
    if body.startswith('>'):
        body = body[1:]
    steps = []
    for clause in _split(body, ';'):
        if re.match(r'^(if\s|\d+%)', clause):
            steps.append(_branch(clause))
        else:
            steps.append(atom(clause))
    return steps


def followup_titles(steps):
    for s in steps or []:
        if 'then' in s:
            yield s['then']
        yield from followup_titles(s.get('do'))
        yield from followup_titles(s.get('else'))
