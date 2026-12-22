"""The public website's endpoints: the Founding Tester count and the contact form."""
import pytest

from app.routes import public_routes


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(public_routes, '_count_cache', {'at': 0.0, 'value': None})
    from app.utils import throttle
    throttle._fails.clear()


def test_founding_tester_count(client, fake_supabase):
    fake_supabase.tables['profiles'] = [{'id': '1', 'founding_tester_no': 1}, {'id': '2', 'founding_tester_no': 2},
                                        {'id': '3', 'founding_tester_no': None}]
    res = client.get('/api/public/founding-testers/')
    assert res.status_code == 200
    assert res.get_json()['data'] == {'claimed': 2, 'limit': 1000, 'left': 998}


def test_founding_tester_count_never_goes_past_the_limit(client, fake_supabase):
    fake_supabase.tables['profiles'] = [{'id': str(i), 'founding_tester_no': i} for i in range(1, 1001)] + [{'id': 'x', 'founding_tester_no': 5000}]
    assert client.get('/api/public/founding-testers/').get_json()['data']['left'] == 0


GOOD = {'kind': 'pilot', 'name': 'Grace W', 'email': 'grace@uni.ac.ke', 'organisation': 'A University', 'role': 'Lecturer', 'message': 'Pilot next term?'}


def test_enquiry_is_saved(client, fake_supabase):
    res = client.post('/api/public/enquiries/', json=GOOD)
    assert res.status_code == 201
    [row] = fake_supabase.rows('partner_enquiries')
    assert row['email'] == 'grace@uni.ac.ke' and row['kind'] == 'pilot' and row['organisation'] == 'A University'


@pytest.mark.parametrize('bad', [{'name': ''}, {'email': 'not-an-email'}, {'kind': 'spam'}, {'message': 'x' * 4001}])
def test_bad_enquiries_are_refused(client, fake_supabase, bad):
    res = client.post('/api/public/enquiries/', json={**GOOD, **bad})
    assert res.status_code == 400
    assert not fake_supabase.rows('partner_enquiries')


def test_bots_filling_the_hidden_field_are_ignored(client, fake_supabase):
    res = client.post('/api/public/enquiries/', json={**GOOD, 'website': 'http://spam'})
    assert res.status_code == 201
    assert not fake_supabase.rows('partner_enquiries')


def test_one_address_is_limited_to_five_an_hour(client, fake_supabase):
    codes = [client.post('/api/public/enquiries/', json=GOOD).status_code for _ in range(6)]
    assert codes == [201] * 5 + [429]
    assert len(fake_supabase.rows('partner_enquiries')) == 5
