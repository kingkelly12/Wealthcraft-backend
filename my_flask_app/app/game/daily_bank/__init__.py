"""
The Daily Money Question bank: one module per topic, every topic the same length.

Each topic belongs to one of the six concepts the website says Adulting teaches (CONCEPTS below),
so the daily questions cover the whole course. Within a topic, the questions cover its sub-topics
(see each module's docstring).

A question is (id, text, options, answer index, why). Rules (tests/test_daily_question.py checks):
  * ids are unique for ever: the database stores them, so never rename or reuse one;
  * 2 to 4 options, short enough for a phone; no "I don't know" (that's the pilot quiz's job);
  * `why` explains the answer in a sentence or two;
  * universal: a player in any country can answer. Amounts in $ (the game's currency); no
    country's institutions, brands, tax rates or deadlines (tests ban the Kenyan ones by name);
    say "in many countries" where practice varies;
  * nothing that copies the pilot money quiz (app/game/money_quiz.py), so it can't teach that quiz.

Schedule: day N takes the next topic in TOPIC_ORDER, and that topic's next question. Adding a
question to EVERY topic keeps every day already played the same.
"""
import random
import re

from app.game.daily_bank import (
    banking, borrowing, budgeting, credit, family, housing, hustle, insurance, interest,
    investing, mind, planning, saving, scams, spending, tax,
)

# The six concepts on the website (Adulting-web/src/content.ts, `curriculum`).
BUDGETING = 'Budgeting & cash flow'
CREDIT = 'Credit & debt'
INVESTING = 'Investing'
HOUSING = 'Housing'
SPENDING = 'Spending & lifestyle'
LIFE = 'Life & money'
CONCEPT_NAMES = (BUDGETING, CREDIT, INVESTING, HOUSING, SPENDING, LIFE)

# The order topics come round. The first questions fall on 11 to 26 December 2026, the second
# round on 27 December to 11 January, so each topic's first two questions are seasonal.
TOPIC_ORDER = (
    (spending, SPENDING),
    (saving, BUDGETING),
    (borrowing, CREDIT),
    (scams, LIFE),
    (budgeting, BUDGETING),
    (interest, CREDIT),
    (credit, CREDIT),
    (investing, INVESTING),
    (hustle, BUDGETING),
    (banking, BUDGETING),
    (insurance, LIFE),
    (housing, HOUSING),
    (tax, BUDGETING),
    (family, LIFE),
    (mind, SPENDING),
    (planning, INVESTING),
)

CONCEPTS = {m.TOPIC: c for m, c in TOPIC_ORDER}


_ORDERED = re.compile(r'^(About )?\$?[\d.,]+%?|^(True|False|Yes|No)\b|\b[AB]$|^Loan [AB]$')


def keeps_order(options):
    """Numbers, True/False, Yes/No and 'A or B' comparisons read best in the order they were written."""
    return all(_ORDERED.search(o) for o in options if not o.lower().startswith(('the same', 'they ', 'about the same')))


def _question(module, concept, q):
    """Options are written with the answer wherever it fell; unless their order matters, they are
    shuffled the same way every time (seeded by the id), so the answer isn't always B. Never change
    this shuffle: saved answers are option positions."""
    qid, text, options, answer, why = q
    options = list(options)
    if not keeps_order(options):
        order = list(range(len(options)))
        random.Random(qid).shuffle(order)
        options, answer = [options[i] for i in order], order.index(answer)
    return {'id': qid, 'topic': module.TOPIC, 'concept': concept, 'text': text,
            'options': options, 'answer': answer, 'why': why}


def _schedule():
    per_topic = min(len(m.QUESTIONS) for m, _ in TOPIC_ORDER)
    out = []
    for i in range(per_topic):
        for m, c in TOPIC_ORDER:
            out.append(_question(m, c, m.QUESTIONS[i]))
    return out


BANK = _schedule()


def schedule_length():
    return len(BANK)
