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


# --- out of AI quota: mentors are "getting an upgrade" ---------------------------------------------

class _Resp:
    def __init__(self, status, text):
        self.status_code, self.text = status, text


def _qwen(app, monkeypatch, status, body):
    """Call Qwen with requests.post faked; returns how many HTTP calls were made."""
    from app.services import ai_service
    calls = []
    monkeypatch.setattr(ai_service, '_quota_out_until', 0.0)
    monkeypatch.setattr(ai_service.requests, 'post', lambda *a, **k: calls.append(1) or _Resp(status, body))
    app.config['QWEN_API_KEY'] = 'test-key'
    with app.app_context():
        assert ai_service._call_qwen_api('hi') is None
        assert ai_service._call_qwen_api('hi again') is None
    return len(calls)


FREE_TIER_GONE = '{"error":{"message":"The free quota has been exhausted. To continue accessing the model on a paid basis, please complete your payment information"}}'


def test_an_exhausted_free_tier_pauses_the_ai_and_skips_further_calls(app, monkeypatch):
    assert _qwen(app, monkeypatch, 403, FREE_TIER_GONE) == 1
    assert AIService.mentors_upgrading()


def test_other_errors_dont_pause_the_ai(app, monkeypatch):
    assert _qwen(app, monkeypatch, 500, 'internal error') == 2
    assert not AIService.mentors_upgrading()


def test_the_pause_clears_itself(app, monkeypatch):
    from app.services import ai_service
    _qwen(app, monkeypatch, 403, FREE_TIER_GONE)
    monkeypatch.setattr(ai_service.time, 'monotonic', lambda: 10 ** 9)
    assert not AIService.mentors_upgrading()
