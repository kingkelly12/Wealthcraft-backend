"""Cohorts: students join a class with a code, so a pilot can report what that group learned."""
import re
from datetime import date
from pathlib import Path

import pytest

from app.game import cohorts, money_quiz

MIGRATION = Path(__file__).resolve().parents[2] / 'supabase' / 'migrations' / '20261231999000_cohorts.sql'


@pytest.fixture
def env(fake_supabase):
    fake_supabase.tables['cohorts'] = [
        {'code': 'STRATH-BCOM-7K2', 'name': 'BCom Year 2', 'institution': 'Strathmore University', 'active': True, 'ends_on': None},
        {'code': 'KU-ECON-3P9', 'name': 'Economics', 'institution': 'Kenyatta University', 'active': True, 'ends_on': None},
        {'code': 'OLD-CLASS-1A', 'name': 'Old', 'institution': 'Somewhere', 'active': False, 'ends_on': None},
        {'code': 'ENDED-2B4', 'name': 'Ended', 'institution': 'Somewhere', 'active': True, 'ends_on': '2026-11-30'},
    ]
    return fake_supabase


def test_join_with_a_code_typed_loosely(client, env, auth_headers, user_id):
    res = client.post('/api/testers/cohort/', headers=auth_headers, json={'code': ' strath-bcom-7k2 '})
    assert res.status_code == 200
    c = res.get_json()['data']['cohort']
    assert c['code'] == 'STRATH-BCOM-7K2' and c['institution'] == 'Strathmore University' and c['joined_at']
    row = env.rows('tester_profiles')[0]
    assert row['user_id'] == user_id and row['cohort_code'] == 'STRATH-BCOM-7K2'
    assert client.get('/api/testers/cohort/', headers=auth_headers).get_json()['data']['cohort']['name'] == 'BCom Year 2'


def test_joining_keeps_the_rest_of_the_profile(client, env, auth_headers, user_id):
    env.tables['tester_profiles'] = [{'user_id': user_id, 'heard_from': 'campus'}]
    client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'KU-ECON-3P9'})
    row = env.rows('tester_profiles')[0]
    assert row['heard_from'] == 'campus' and row['cohort_code'] == 'KU-ECON-3P9'


def test_joining_the_same_class_again_keeps_the_first_date(client, env, auth_headers):
    first = client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'KU-ECON-3P9'}).get_json()['data']['cohort']
    again = client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'ku-econ-3p9'}).get_json()['data']['cohort']
    assert first['joined_at'] == again['joined_at']


def test_joining_another_class_moves_you(client, env, auth_headers):
    client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'KU-ECON-3P9'})
    client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'STRATH-BCOM-7K2'})
    assert [r['cohort_code'] for r in env.rows('tester_profiles')] == ['STRATH-BCOM-7K2']


@pytest.mark.parametrize('code, status', [
    ('', 400), ('a!', 400), ('NOPE-123', 404), ('OLD-CLASS-1A', 409), ('ENDED-2B4', 409),
])
def test_bad_or_closed_codes_are_refused(client, env, auth_headers, code, status):
    res = client.post('/api/testers/cohort/', headers=auth_headers, json={'code': code})
    assert res.status_code == status and res.get_json()['message']
    assert not any(r.get('cohort_code') for r in env.rows('tester_profiles'))


def test_a_class_is_open_until_its_end_date():
    c = {'active': True, 'ends_on': '2027-03-15'}
    assert cohorts._open(c, today=date(2027, 3, 15)) and not cohorts._open(c, today=date(2027, 3, 16))


def test_leave(client, env, auth_headers):
    client.post('/api/testers/cohort/', headers=auth_headers, json={'code': 'KU-ECON-3P9'})
    res = client.delete('/api/testers/cohort/', headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['cohort'] is None
    assert client.get('/api/testers/cohort/', headers=auth_headers).get_json()['data']['cohort'] is None


def test_no_class_yet_and_the_open_classes_to_pick(client, env, auth_headers):
    d = client.get('/api/testers/cohort/', headers=auth_headers).get_json()['data']
    assert d['cohort'] is None
    # inactive and ended classes aren't offered; the rest are sorted by institution
    assert [c['code'] for c in d['options']] == ['KU-ECON-3P9', 'STRATH-BCOM-7K2']
    assert d['options'][0] == {'code': 'KU-ECON-3P9', 'name': 'Economics', 'institution': 'Kenyatta University', 'joined_at': None}


def test_the_reports_answer_key_matches_the_quiz():
    """cohort_question_report marks answers with money_quiz_key, seeded by the migration."""
    rows = re.findall(r"\('(\w+)',\s*(\d+),\s*'([^']+)',\s*(\d+),\s*(\d+)\)", MIGRATION.read_text())
    key = {r[0]: (int(r[1]), r[2], int(r[3]), int(r[4])) for r in rows}
    expected = {q['id']: (i + 1, q['topic'], q['answer'], q['options'].index(money_quiz.DONT_KNOW))
                for i, q in enumerate(money_quiz.QUESTIONS)}
    assert key == expected
