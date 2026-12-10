"""Mentor chat must answer what the player said, or say plainly that the mentor can't reply."""
import re
import uuid

from app.services.ai_service import AIService
from app.services.mentor_service import MentorService


def _chat(**kw):
    return AIService.chat_with_mentor(
        player_id=str(uuid.uuid4()), mentor_id=str(uuid.uuid4()), user_message="I didn't buy a fancy car",
        mentor_role='strategic', mentor_name='Coach Chen', username='tester',
        metrics={'net_worth': 11937}, conversation_history=[], **kw)


def test_no_canned_reply_when_the_ai_is_unavailable(app, monkeypatch):
    """A template can't answer the player, so the route gets None and says the mentor can't reply."""
    monkeypatch.setattr('app.services.ai_service._call_qwen_api', lambda *a, **k: None)
    with app.app_context():
        assert _chat() is None


def test_no_canned_reply_when_the_ai_answers_garbage(app, monkeypatch):
    monkeypatch.setattr('app.services.ai_service._call_qwen_api', lambda *a, **k: 'not json at all')
    with app.app_context():
        assert _chat() is None


def test_overextension_names_the_players_real_debt(app, monkeypatch):
    metrics = {'cash': 2000, 'total_assets': 0, 'lifestyle_value': 0, 'total_liabilities': 24000,
               'biggest_debt_name': 'student loan', 'net_worth': -22000, 'monthly_income': 0}
    with app.app_context():
        triggers = MentorService.check_triggers(uuid.uuid4(), metrics)
    over = next(t for t in triggers if t['type'] == 'overextension')
    assert over['data']['biggest_debt'] == 'student loan'


def test_the_overextension_template_fills_and_mentions_no_car():
    sql = open('../supabase/migrations/20261231997000_mentor_overextension_wording.sql', encoding='utf-8').read()
    template = re.search(r"message_template = '(.*?)',\n    cta_text", sql, re.S).group(1).replace("''", "'")
    text = template.format(username='Broke_ElonMusk', liability_percentage=92, biggest_debt='student loan')
    assert 'student loan' in text and not re.search(r'\bcar\b', text, re.I)
