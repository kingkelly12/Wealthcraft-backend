"""Startups (app/game/startup.py, app/game/startup_engine.py, app/game/startup_lines.py)."""
import random
import string
from decimal import Decimal

import pytest

from app.game import cast, startup as S, startup_engine as E, startup_lines as L, week_service


@pytest.fixture
def player(fake_supabase, user_id, balance, monkeypatch):
    monkeypatch.delenv('GAME_CLOCK_UNLIMITED', raising=False)
    fake_supabase.rows('profiles').append({'user_id': user_id, 'username': 'me', 'sanity': 60, 'monthly_income': 0,
                                           'base_monthly_income': 0, 'credit_score': 700})
    fake_supabase.rows('player_game_clock').append({'user_id': user_id, 'week': 10, 'banked_weeks': 50,
                                                    'bank_updated_on': week_service._today().isoformat()})
    balance['amount'] = Decimal('20000')
    return user_id


def _week(fake, uid, w):
    next(c for c in fake.rows('player_game_clock') if c['user_id'] == uid)['week'] = w


def _found(uid, sector='software', money=5000, mode='side', cofounder=None, name='Ledgerly'):
    return S.found(uid, sector, 0, name, money, mode, cofounder)


def _row(fake, uid):
    return next(r for r in fake.rows('startups') if r['founder_id'] == uid and r['status'] == 'running')


def _sanity(fake, uid):
    return next(p for p in fake.rows('profiles') if p['user_id'] == uid)['sanity']


# --- the words -------------------------------------------------------------------------------------

def test_texts_have_two_replies_valid_effects_and_known_names():
    fx_keys = {'quality', 'learning', 'brand', 'morale', 'conf', 'customers', 'burn', 'speed', 'demand', 'churn', 'sanity', 'chance'}
    names = {'name', 'co', 'unit', 'unit_one'}
    keys = [t[0] for t in L.TEXTS]
    assert len(keys) == len(set(keys)) and len(L.TEXTS) >= 120
    for key, sectors, stages, who, body, replies in L.TEXTS:
        assert sectors == 'any' or set(sectors) <= set(E.SECTORS), key
        assert set(stages) <= set(E.STAGES), key
        assert len(replies) == 2, key
        for text in [body] + [r.get('response') or '' for r in replies]:
            used = {f for _, f, _, _ in string.Formatter().parse(text) if f}
            assert used <= names, (key, used)
        for r in replies:
            assert 0 < len(r['label']) <= 40, (key, r['label'])
            assert set(r['fx']) <= fx_keys, key
            ch = r['fx'].get('chance')
            if ch:
                assert 0 < ch['p'] < 1 and ch['yes'].get('say') and ch['no'].get('say'), key
                assert set(ch['yes']) | set(ch['no']) <= fx_keys | {'say'}, key


def test_proven_ideas_have_a_history_a_trap_and_their_own_texts():
    fx_keys = {'quality', 'learning', 'brand', 'morale', 'conf', 'customers', 'burn', 'speed', 'demand', 'churn', 'sanity', 'chance'}
    names = {'name', 'co', 'unit', 'unit_one'}
    all_keys = {i[0] for v in L.IDEAS.values() for i in v}
    for sector, ideas in L.PROVEN_IDEAS_BY_SECTOR.items():
        assert len(ideas) == 5 and all(i in L.IDEAS[sector] for i in ideas), sector
    assert set(L.PROVEN_IDEAS) == set(L.IDEA_TEXTS) and set(L.PROVEN_IDEAS) <= all_keys
    text_keys = [t[0] for t in L.TEXTS] + [t[0] for v in L.IDEA_TEXTS.values() for t in v]
    assert len(text_keys) == len(set(text_keys))
    for idea, (history, trap) in L.PROVEN_IDEAS.items():
        assert history and trap, idea
        for key, stages, who, body, replies in L.IDEA_TEXTS[idea]:
            assert set(stages) <= set(E.STAGES) and len(replies) == 2, key
            for text in [body] + [r.get('response') or '' for r in replies]:
                assert {f for _, f, _, _ in string.Formatter().parse(text) if f} <= names, key
            for r in replies:
                assert 0 < len(r['label']) <= 40 and '{' not in r['label'], (key, r['label'])
                assert set(r['fx']) <= fx_keys, key
                ch = r['fx'].get('chance')
                if ch:
                    assert 0 < ch['p'] < 1 and ch['yes'].get('say') and ch['no'].get('say'), key


def test_proven_ideas_are_wanted_more_but_rivals_take_customers_until_the_product_is_clearly_better():
    rng = random.Random(1)
    plain = sum(E.roll_pmf(rng) for _ in range(4000)) / 4000
    proven = sum(E.roll_pmf(rng, proven=True) for _ in range(4000)) / 4000
    assert proven > plain + .07
    s = {'crowd': E.PROVEN['crowd'], 'quality': 40.0}
    assert E.rivals(s) > 0 and E.rivals({**s, 'quality': 85.0}) == 0 and E.rivals({'quality': 10.0}) == 0


def test_every_sector_has_enough_ideas_and_a_pitch():
    for k in E.SECTORS:
        assert len(L.IDEAS[k]) >= 6 and k in L.SECTOR_PITCH
        assert len({i[0] for i in L.IDEAS[k]}) == len(L.IDEAS[k])


# --- the engine ------------------------------------------------------------------------------------

def test_the_waterfall_pays_preferences_first_the_spec_example():
    """A $40M sale after raising $35M on 1x preferences: the founder's 30% is worth about $3M, not $12M."""
    holders = [{'key': 'founder', 'kind': 'common', 'share': .30}, {'key': 'pool', 'kind': 'common', 'share': .20},
               {'key': 'inv:A', 'kind': 'preferred', 'share': .30, 'pref': 20e6},
               {'key': 'inv:B', 'kind': 'preferred', 'share': .20, 'pref': 15e6}]
    pay = E.waterfall(40e6, holders)
    assert pay['inv:A'] == 20e6 and pay['inv:B'] == 15e6
    assert pay['founder'] == pytest.approx(3e6, rel=.01)
    assert sum(pay.values()) == pytest.approx(40e6)


def test_investors_convert_when_their_share_is_worth_more_than_the_preference():
    holders = [{'key': 'founder', 'kind': 'common', 'share': .6}, {'key': 'inv:seed', 'kind': 'preferred', 'share': .4, 'pref': 1e6}]
    pay = E.waterfall(100e6, holders)
    assert pay['inv:seed'] == pytest.approx(40e6) and pay['founder'] == pytest.approx(60e6)


def test_signing_a_seed_round_dilutes_everyone_and_tops_up_the_pool():
    s = {'cash': 1000.0, 'week': 30}
    holders = [{'key': 'founder', 'kind': 'common', 'share': 1.0}]
    E.sign_round(s, holders, 'seed', {'post': 10e6, 'dil': .2, 'amount': 2e6, 'pref_multiple': 1}, 'Baobab Capital', 30)
    shares = {h['key']: h['share'] for h in holders}
    assert shares['inv:seed'] == pytest.approx(.2)
    assert shares['pool'] == pytest.approx(.12 * .8)
    assert sum(shares.values()) == pytest.approx(1.0)
    assert s['cash'] == 2_001_000 and s['rounds_done'] == ['seed'] and s['last_round_week'] == 30


def test_switching_focus_costs_momentum_but_talking_to_customers_doesnt():
    def build_gain(prev, now):
        s = {'sector': 'software', 'stage': 'build', 'pmf': .3, 'market': 3000, 'quality': 10.0, 'customers': 0.0, 'cash': 5000.0,
             'last_focus': prev}
        E.week(s, [], {'focus': now}, {'mode': 'full'}, random.Random(1))
        return s['quality'] - 10
    assert build_gain('sell', 'build') == pytest.approx(build_gain('build', 'build') * E.SWITCH_SPEED, rel=.01)
    s = {'sector': 'software', 'stage': 'build', 'pmf': .3, 'market': 3000, 'quality': 10.0, 'customers': 0.0, 'cash': 5000.0,
         'last_focus': 'build', 'learning': 0}
    r = E.week(s, [], {'focus': 'talk'}, {'mode': 'full'}, random.Random(1))
    assert not r['switched'] and s['learning'] == pytest.approx(8)


def test_the_signal_is_noisy_with_few_customers():
    power = E.team_power([])
    few = {'sector': 'software', 'pmf': .5, 'quality': 50, 'customers': 5, 'learning': 0}
    many = dict(few, customers=500)
    rng = random.Random(3)
    spread = lambda s: max(E.signal(s, power, rng)[0] for _ in range(200)) - min(E.signal(s, power, rng)[0] for _ in range(200))
    assert spread(few) > 4 * spread(many)
    assert E.confidence_note(E.signal(few, power, rng)[1], 5, 'customers').startswith('5 customers: too few')


# --- founding --------------------------------------------------------------------------------------

def test_founding_moves_your_money_into_the_company(fake_supabase, player, balance):
    view = S.view(player)
    assert view['startup'] is None and len(view['founding']['sectors']) == 5
    assert all(len(sec['ideas']) == 3 for sec in view['founding']['sectors'])
    ideas = [i for sec in view['founding']['sectors'] for i in sec['ideas']]
    assert not any({'pmf', 'market'} & set(i) for i in ideas)          # the hidden numbers stay hidden
    _found(player)
    assert balance['amount'] == Decimal('20000') - 5000 - S.FOUNDING_FEE
    row = _row(fake_supabase, player)
    assert row['state']['cash'] == 5000 and row['holders'][0]['share'] == 1.0 and row['founded_week'] == 10
    with pytest.raises(S.StartupError) as e:
        _found(player)
    assert e.value.code == 'ALREADY_FOUNDED'


def test_followers_see_a_new_startup_in_their_notifications_without_a_push(fake_supabase, player, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    told = []
    monkeypatch.setattr(ExpoPushService, 'notify_followers_of_financial_move', classmethod(lambda cls, **kw: told.append(kw)))
    _found(player)
    row = _row(fake_supabase, player)
    assert [(t['move_type'], t['item_name'], t['asset_id'], t['push']) for t in told] == [('start_startup', row['name'], row['id'], False)]
    assert ExpoPushService.follower_destination('start_startup', 'u1', 's1') == ('discover_startup', '/company?id=s1')


def test_a_failed_follower_update_never_undoes_the_founding(fake_supabase, player, monkeypatch):
    from app.services.push_notification_service import ExpoPushService

    def boom(cls, **kw):
        raise RuntimeError('down')
    monkeypatch.setattr(ExpoPushService, 'notify_followers_of_financial_move', classmethod(boom))
    _found(player)
    assert _row(fake_supabase, player)['status'] == 'running'


def test_in_app_only_follower_updates_skip_the_push(fake_supabase, monkeypatch):
    from app.services.push_notification_service import ExpoPushService
    from app.utils import background_task
    monkeypatch.setattr(background_task, 'run_in_background', lambda fn, *a, **k: fn())
    pushed = []
    monkeypatch.setattr(ExpoPushService, 'send_notifications_to_users', classmethod(lambda cls, **kw: pushed.append(kw)))
    fake_supabase.rows('profiles').append({'user_id': 'f-1', 'username': 'ada'})
    fake_supabase.rows('user_follows').append({'id': 'x', 'follower_id': 'fan', 'following_id': 'f-1'})
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'f-1', 'start_startup', 'Loop', asset_id='s1', push=False)
    note = [n for n in fake_supabase.rows('notifications') if n['user_id'] == 'fan']
    assert len(note) == 1 and note[0]['type'] == 'discover_startup' and 'ada just founded Loop' in note[0]['message']
    assert note[0]['asset_id'] == 's1' and note[0]['title'] == ExpoPushService.FOUNDED_TITLE
    assert not pushed
    ExpoPushService.notify_followers_of_financial_move(fake_supabase, 'f-1', 'buy_asset', 'Gold')
    assert len(pushed) == 1   # everything else still pushes


def test_the_ideas_dont_change_when_you_look_again(fake_supabase, player):
    a = S.founding_view(player)['sectors']
    b = S.founding_view(player)['sectors']
    assert a == b


def test_full_time_needs_you_to_quit_your_job(fake_supabase, player):
    fake_supabase.rows('jobs').append({'id': 'j1', 'user_id': player, 'is_current': True, 'kind': 'job'})
    with pytest.raises(S.StartupError) as e:
        _found(player, mode='full')
    assert e.value.code == 'HAS_JOB'
    _found(player, mode='side')
    with pytest.raises(S.StartupError):
        S.set_mode(player, 'full')


def test_a_cofounder_takes_their_share(fake_supabase, player):
    _found(player, cofounder=1)
    row = _row(fake_supabase, player)
    ask = row['cofounder']['ask']
    assert {h['key']: h['share'] for h in row['holders']} == {'founder': pytest.approx(1 - ask), 'cofounder': ask}


def test_names_are_checked(fake_supabase, player):
    with pytest.raises(S.StartupError):
        _found(player, name='x')


# --- the weekly card and the week --------------------------------------------------------------------

def test_the_card_comes_the_week_after_founding_and_a_side_project_sets_only_its_focus(fake_supabase, player):
    _found(player)
    assert S.run_card(player, 10) is None
    card = S.run_card(player, 11)
    assert card['kind'] == 'startup' and [s['key'] for s in card['startup']['settings']] == ['focus']
    S.apply_plan(player, {'focus': 'build', 'pace': 'blitz'})
    assert _row(fake_supabase, player)['plan'] == {**E.DEFAULT_PLAN, 'focus': 'build'}


def test_the_week_settles_company_cash_apart_from_yours(fake_supabase, player, balance):
    _found(player)
    before = balance['amount']
    sanity = _sanity(fake_supabase, player)
    line = S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    assert line['label'].endswith('Ledgerly') and line['amount'] == 0 and line['sanity'] == -1
    assert balance['amount'] == before                        # the company paid its own costs
    assert row['state']['cash'] == pytest.approx(5000 - 100)  # tools, nothing else yet
    assert _sanity(fake_supabase, player) == sanity - 1
    assert S.settle_week(player, 11)['detail'] == line['detail']        # a retried request changes nothing
    assert len([w for w in fake_supabase.rows('startup_weeks') if w['week'] == 11]) == 1


def test_a_whole_week_puts_the_startup_on_the_receipt(app, fake_supabase, player):
    _found(player)
    _week(fake_supabase, player, 11)
    deck = week_service.get_week(player, 11)
    assert deck['cards'][0]['kind'] == 'startup'
    for c in deck['cards']:
        week_service.choose(player, c['id'], 'left')
    receipt = week_service.complete_week(player)['receipt']
    assert receipt['startup']['label'] == '💼 Ledgerly'
    assert receipt['startup']['sanity'] == -1 and receipt['startup']['amount'] == 0


def test_salary_is_paid_from_company_cash(fake_supabase, player, balance):
    _found(player, money=8000)
    S.set_salary(player, 433)
    before = balance['amount']
    line = S.settle_week(player, 11)
    assert line['amount'] == pytest.approx(100) and balance['amount'] == before + Decimal('100')


def test_a_topup_moves_money_in_every_week(fake_supabase, player, balance):
    _found(player)
    S.set_topup(player, 433)
    before = balance['amount']
    line = S.settle_week(player, 11)
    assert line['amount'] == pytest.approx(-100) and balance['amount'] == before - Decimal('100')
    assert _row(fake_supabase, player)['state']['put_in'] == pytest.approx(5100)


def test_launching_starts_find_fit(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state']['quality'] = 29.5
    S.apply_plan(player, {'focus': 'build'})
    S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    assert row['stage'] == 'fit' and row['state']['customers'] >= E.LAUNCH_CUSTOMERS
    assert any(c['key'] == 'launch' for c in row['state']['celebrate'])
    assert any('is live' in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_four_weeks_without_customers_brings_a_founder_tip(fake_supabase, player):
    _found(player)
    S.apply_plan(player, {'focus': 'build'})
    for w in range(11, 16):
        S.settle_week(player, w)
    tips = [m for m in fake_supabase.rows('cast_messages') if m['body'].startswith('💡 Founder tip')]
    assert len(tips) == 1
    assert S.run_card(player, 16)['startup']['notes'][-1].startswith('💡')


# --- money, raising and offers ---------------------------------------------------------------------

def test_raising_a_pre_seed_brings_term_sheets_and_signing_dilutes_you(fake_supabase, player, monkeypatch):
    _found(player)
    monkeypatch.setattr(E, 'term_sheet_chance', lambda *a, **k: 1.0)
    S.start_raise(player)
    S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    sheet = next(o for o in row['offers'] if o['kind'] == 'term_sheet')
    assert sheet['round'] == 'pre-seed' and sheet['expires_week'] == 13
    out = S.respond(player, sheet['id'], 'sign')
    row = _row(fake_supabase, player)
    assert row['state']['cash'] > 5000 + sheet['terms']['amount'] * .99 - 200
    assert out['startup']['you_own'] == pytest.approx(1 - sheet['terms']['dil'], rel=1e-3)
    assert out['startup']['investor_confidence'] == 60 and row['rounds'][0]['investor'] == sheet['investor']


def test_side_projects_only_raise_a_pre_seed(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state'].update(stage='fit', rounds_done=['pre-seed'])
    with pytest.raises(S.StartupError) as e:
        S.start_raise(player)
    assert 'full-time' in e.value.message


def test_an_acquisition_pays_you_through_the_waterfall(fake_supabase, player, balance):
    _found(player)
    row = _row(fake_supabase, player)
    row['holders'] = [{'key': 'founder', 'name': 'You', 'kind': 'common', 'share': .5},
                      {'key': 'inv:seed', 'name': 'Baobab', 'kind': 'preferred', 'share': .5, 'pref': 4e6, 'invested': 4e6}]
    row['state']['cash'] = 0
    row['offers'] = [{'id': 'o1', 'kind': 'retrade', 'was_kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 6e6,
                      'expires_week': 13, 'countered': True}]      # (past diligence: it sells at once)
    view = S.view(player)
    assert view['startup']['offers'][0]['you_get'] == pytest.approx(2e6)
    before = balance['amount']
    out = S.respond(player, 'o1', 'accept')
    assert balance['amount'] == before + Decimal('2000000')
    assert out['outcome']['tax'] == pytest.approx(300_000) and out['startup'] is None
    assert next(f for f in fake_supabase.rows('player_founder') if f['user_id'] == player)['best_exit'] == 6e6


def test_badges_are_kept_once_and_the_profile_shows_the_biggest(fake_supabase, player):
    _found(player)
    S._badge(player, 'scale', 'Ledgerly', 20)
    S._badge(player, 'scale', 'Ledgerly', 24)          # once only
    assert [b['key'] for b in S.founder_badges(player)] == ['scale']
    S._badge(player, 'lead', 'Ledgerly', 90)
    S._badge(player, 'unicorn', 'Ledgerly', 120)
    S._badge(player, 'exit', 'Ledgerly', 150)
    S._badge(player, 'exit', 'Ledgerly', 151)          # the same company again: no
    S._badge(player, 'exit', 'Kibanda', 300)           # a second company: yes
    shown = S.founder_badges(player)
    assert [b['key'] for b in shown] == ['unicorn', 'exit', 'lead']          # $10M hides $1M
    assert next(b for b in shown if b['key'] == 'exit')['title'] == 'Sold a startup ×2'


def test_selling_gives_the_exit_badge(fake_supabase, player, balance):
    _found(player)
    row = _row(fake_supabase, player)
    row['offers'] = [{'id': 'o1', 'kind': 'retrade', 'was_kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 1e6,
                      'expires_week': 13, 'countered': True}]
    S.respond(player, 'o1', 'accept')
    assert [b['key'] for b in S.founder_badges(player)] == ['exit']


def test_a_small_profitable_company_can_sell_to_its_team_from_year_five(fake_supabase, player, balance):
    _found(player)
    row = _row(fake_supabase, player)
    with pytest.raises(S.StartupError):
        S.sell_to_team(player)
    row['state'].update(stage='grow', age_weeks=5 * 52, profit_hist=[1000.0] * 13, customers=100)
    price = E.team_buyout_price(row['state'])
    assert price == max(52_000 * 2.5, 100 * 35 * 52)
    S.sell_to_team(player)
    assert next(r for r in fake_supabase.rows('startups') if r['founder_id'] == player)['status'] == 'sold'


# --- the crunch and endings ------------------------------------------------------------------------

def _hire(fake, uid, n):
    row = _row(fake, uid)
    row['team'] = [{'id': f'p{i}', 'name': f'P{i}', 'role': 'engineer', 'level': 'mid', 'trait': 'loyal', 'equity': 0, 'hired_week': 10}
                   for i in range(n)]


def test_running_out_of_cash_brings_a_crunch_and_an_undecided_one_cuts_the_team(fake_supabase, player):
    _found(player, money=1000)
    _hire(fake_supabase, player, 5)
    S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    assert row['state']['crunch'] and row['state']['crunch']['short'] > 0
    assert 'payroll' in S.run_card(player, 12)['teaser'].lower()
    S.settle_week(player, 12)
    row = _row(fake_supabase, player)
    assert len(row['team']) == 2


def test_shutting_down_gives_a_post_mortem_and_founder_experience(fake_supabase, player):
    _found(player)
    _hire(fake_supabase, player, 4)
    _row(fake_supabase, player)['state']['age_weeks'] = 40
    out = S.close(player, 'shutdown')
    assert out['startup'] is None and out['outcome']['lessons']
    assert any('hired 4 people' in x for x in out['outcome']['lessons'])
    f = next(f for f in fake_supabase.rows('player_founder') if f['user_id'] == player)
    assert f['experience'] == 1 and f['history'][-1]['outcome'] == 'shutdown'
    assert len(S.founding_view(player)['sectors'][0]['ideas']) == 4        # one more idea to pick from


def _found_proven(monkeypatch, uid):
    monkeypatch.setitem(L.IDEAS, 'software', list(L.PROVEN_IDEAS_BY_SECTOR['software']))
    _found(uid)


def test_a_proven_idea_is_crowded_and_its_post_mortem_names_the_trap(fake_supabase, player, monkeypatch):
    monkeypatch.setitem(L.IDEAS, 'software', list(L.PROVEN_IDEAS_BY_SECTOR['software']))
    idea = S.founding_view(player)['sectors'][0]['ideas'][0]
    assert idea['proven'] and idea['history'] == L.PROVEN_IDEAS[idea['key']][0]
    _found(player)
    row = _row(fake_supabase, player)
    assert row['state']['crowd'] == E.PROVEN['crowd']
    row['state'].update(stage='fit', quality=40.0)
    lessons = S.close(player, 'shutdown')['outcome']['lessons']
    assert lessons[0].startswith('The idea was proven') and 'Rivals were already there' in lessons[1]
    assert lessons[-1].endswith(L.PROVEN_IDEAS[row['idea']['key']][1])


def test_a_proven_idea_brings_its_own_texts(fake_supabase, player, monkeypatch):
    _found_proven(monkeypatch, player)
    _hire(fake_supabase, player, 2)            # (an idea's team texts need someone on the team)
    row = _row(fake_supabase, player)
    row['state']['stage'] = 'fit'
    for w in range(11, 41):
        S.after_week(player, w)
        fake_supabase.rows('cast_messages').clear()
    own = {t[0] for t in L.IDEA_TEXTS[row['idea']['key']]}
    assert own & set(_row(fake_supabase, player)['state']['texts_used'])


def test_an_ordinary_idea_has_no_rivals(fake_supabase, player, monkeypatch):
    monkeypatch.setitem(L.IDEAS, 'software', [i for i in L.IDEAS['software'] if i[0] not in L.PROVEN_IDEAS])
    _found(player)
    row = _row(fake_supabase, player)
    assert row['state']['crowd'] == 0 and not row['idea']['proven']


def test_a_new_life_closes_the_company_without_a_payout(fake_supabase, player, balance):
    _found(player)
    before = balance['amount']
    S.reset_for_new_life(player)
    assert S.current(player) is None and balance['amount'] == before


def test_paper_value_counts_half_the_last_round(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state']['post'] = 10e6
    row['holders'][0]['share'] = .6
    assert S.paper_value_of(player) == pytest.approx(3e6)


# --- texts -----------------------------------------------------------------------------------------

def test_startup_texts_come_one_at_a_time_and_replies_change_the_company(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state']['stage'] = 'fit'
    for w in range(11, 18):
        S.after_week(player, w)
    asks = [m for m in fake_supabase.rows('cast_messages') if m['character'] == 'startup' and m.get('replies')]
    assert asks and sum(1 for m in asks if not m.get('held')) == 1
    m = next(m for m in asks if not m.get('held'))
    assert all(o['fx']['startup'] == row['id'] and 'sanity' not in o['fx'] for o in m['replies'])
    learning, morale = row['state'].get('learning', 0), row['state']['morale']
    S.apply_reply(player, {'id': 'x', 'week': 12}, {'id': 'a', 'fx': {'startup': row['id'], 'learning': 7, 'morale': -3,
                                                                     'speed': [-.25, -.25], 'lesson': 'Ask why.'}})
    row = _row(fake_supabase, player)
    assert row['state']['learning'] == learning + 7 and row['state']['morale'] == morale - 3
    assert row['state']['next_fx']['speed'] == [-.25, -.25]
    assert fake_supabase.rows('cast_messages')[-1]['body'] == '💡 Founder tip: Ask why.'


def test_the_monthly_update_rewards_honesty_and_catches_spin(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['holders'].append({'key': 'inv:pre-seed', 'name': 'Savanna Seed', 'kind': 'preferred', 'share': .1, 'pref': 1e5})
    sid = row['id']
    S.apply_reply(player, {'id': 'm1', 'week': 12}, {'id': 'b', 'fx': {'startup': sid, 'update': 'spin', 'growth': .1}})
    assert _row(fake_supabase, player)['state']['conf'] == 64
    S.apply_reply(player, {'id': 'm2', 'week': 16}, {'id': 'b', 'fx': {'startup': sid, 'update': 'spin', 'growth': -.2}})
    assert _row(fake_supabase, player)['state']['conf'] == 56


# --- the review's fixes ------------------------------------------------------------------------------

def test_accepting_twice_pays_once(fake_supabase, player, balance):
    _found(player)
    row = _row(fake_supabase, player)
    row['offers'] = [{'id': 'o1', 'kind': 'retrade', 'was_kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 1e6,
                      'expires_week': 13, 'countered': True}]
    stale = {**row, 'state': dict(row['state']), 'offers': list(row['offers'])}     # a second request that read it first
    before = balance['amount']
    S.respond(player, 'o1', 'accept')
    paid = balance['amount'] - before
    with pytest.raises(S.StartupError) as e:
        S._exit(player, stale, 'acquisition', 1e6, 'Halverson Group', 12)
    assert e.value.code == 'NOT_RUNNING' and balance['amount'] - before == paid


def test_a_pivot_goes_to_the_idea_that_was_tapped(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state']['stage'] = 'fit'
    dealt = S._deal(player, S._life_number(player), f"{row['id']}:p0", row['sector'], 0)
    row['idea'] = {**row['idea'], 'key': dealt[0]['key']}          # the current idea is the first one dealt...
    shown, _ = S.pivot_ideas(player)
    assert shown[0]['index'] == 1                                   # ...so the list shown starts at index 1
    pick = shown[-1]
    S.pivot(player, pick['index'])
    assert _row(fake_supabase, player)['idea']['key'] == pick['key']


def test_a_company_that_grew_without_money_raises_from_where_it_is():
    s = {'sector': 'software', 'stage': 'scale', 'customers': 0, 'rounds_done': []}
    assert E.next_round(s) == 'A'
    assert E.next_round({**s, 'stage': 'lead', 'rounds_done': ['A']}) == 'B'      # B comes before C
    assert E.next_round({**s, 'stage': 'fit', 'rounds_done': ['seed']}) is None


def test_the_post_mortem_shows_straight_after_a_shutdown_but_not_after_a_new_life(fake_supabase, player):
    _found(player)
    out = S.close(player, 'shutdown')
    assert out['last']['outcome']['lessons'] == out['outcome']['lessons']
    _found(player, name='Second Go')
    S.reset_for_new_life(player)
    assert S.view(player)['last'] is None


def test_no_hiring_in_a_crunch_and_hired_people_are_not_offered_again(fake_supabase, player):
    _found(player)
    first = S.candidates(player, 'engineer')['candidates'][0]
    S.hire(player, 'engineer', first['index'])
    assert first['name'] not in [c['name'] for c in S.candidates(player, 'engineer')['candidates']]
    _row(fake_supabase, player)['state']['crunch'] = {'short': 100}
    with pytest.raises(S.StartupError) as e:
        S.hire(player, 'engineer', 1)
    assert e.value.code == 'IN_CRUNCH'


def test_bad_amounts_are_refused_not_crashed(fake_supabase, player):
    _found(player)
    for call in (lambda: S.money_in(player, 0), lambda: S.set_salary(player, 'lots'), lambda: S.set_topup(player, -5)):
        with pytest.raises(S.StartupError) as e:
            call()
        assert e.value.code == 'BAD_AMOUNT'


def test_no_new_term_sheets_once_the_round_is_over(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s['raising'] = {'round': 'pre-seed', 'weeks_left': 0, 'size': 'standard'}
    monkeypatch.setattr(E, 'term_sheet_chance', lambda *a: 1.0)
    offers = [{'id': 't0', 'kind': 'term_sheet', 'investor': 'Baobab'}]
    S._raise_week(player, row, s, E.team_power([]), {}, random.Random(1), offers, 12)
    assert len(offers) == 1


@pytest.mark.parametrize('round_, size, stage, says, small_tip', [
    ('pre-seed', 'big', 'fit', 'a better product', True), ('pre-seed', 'small', 'build', 'a better product', False),
    ('seed', 'standard', 'fit', 'customers who stay', True)])
def test_a_failed_round_says_what_investors_really_look_at(fake_supabase, player, monkeypatch, round_, size, stage, says, small_tip):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s.update(stage=stage, raising={'round': round_, 'weeks_left': 1, 'size': size})
    monkeypatch.setattr(E, 'term_sheet_chance', lambda *a: 0.0)
    S._raise_week(player, row, s, E.team_power([]), {}, random.Random(1), [], 12)
    body = next(m['body'] for m in fake_supabase.rows('cast_messages') if m['body'].startswith('❌'))
    assert says in body and 'try again any time' in body and ('small round' in body) is small_tip
    assert s['raising'] is None and E.can_raise(s, 'full')[0]       # it's true: a new round can open at once


# --- years later --------------------------------------------------------------------------------------

def test_the_two_year_question_comes_once_a_year_not_every_week(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s.update(stage='fit', weeks_in_stage=104)
    assert E.fit_years_used(s) >= E.give_up_weeks(s)
    s['two_year'] = {'week': 10, 'years': 2}
    S.keep_going(player)
    assert E.give_up_weeks(_row(fake_supabase, player)['state']) == 156
    s = _row(fake_supabase, player)['state']
    s.update(weeks_in_stage=156, two_year={'week': 60, 'years': 3})
    S.keep_going(player)
    s = _row(fake_supabase, player)['state']
    assert E.give_up_weeks(s) == 208 and E.fit_years_used({**s, 'weeks_in_stage': 157}) < E.give_up_weeks(s)
    assert E.give_up_weeks({'kept_going': True}) == 156          # companies saved before this change


def test_a_company_stuck_in_build_is_asked_too():
    assert E.fit_years_used({'stage': 'build', 'weeks_in_stage': 110}) == 110


def test_an_old_valuation_fades_but_not_below_three_years_revenue():
    s = {'sector': 'software', 'customers': 0, 'post': 100e6, 'last_round_week': 0, 'week': 100}
    assert E.marked_post(s) == 100e6
    assert E.marked_post({**s, 'week': 208}) == pytest.approx(50e6)
    rich = {**s, 'week': 1000, 'customers': 100_000}           # $182M a year in revenue
    assert E.marked_post(rich) == 100e6                         # capped at the round's price


def test_badges_never_push_each_other_out(fake_supabase, player):
    _found(player)
    S._badge(player, 'unicorn', 'Ledgerly', 1)
    for i in range(30):
        S._badge(player, 'exit', f'Co{i}', i)
    keys = [b['key'] for b in S.founder_badges(player)]
    assert 'unicorn' in keys


def test_a_full_time_founder_is_named_for_the_jobs_screen(fake_supabase, player):
    _found(player, mode='full')
    assert S.full_time_company(player) == 'Ledgerly'


def test_founding_needs_no_gigs(fake_supabase, player):
    fake_supabase.rows('jobs').append({'id': 'g1', 'user_id': player, 'kind': 'gig', 'is_current': True})
    assert S.founding_view(player)['gigs'] == 1
    with pytest.raises(S.StartupError) as e:
        _found(player)
    assert e.value.code == 'HAS_GIGS'


def test_a_founder_is_named_so_the_jobs_screen_can_refuse_gigs(fake_supabase, player):
    assert S.runs_startup(player) is None
    _found(player)
    assert S.runs_startup(player) == 'Ledgerly' and S.full_time_company(player) is None     # a side project


# --- section 27: diligence, earn-outs, default alive, one big customer ---------------------------------

class _Dice(random.Random):
    """A seeded die whose random() always rolls x."""
    def __init__(self, x):
        super().__init__(0)
        self.x = x

    def random(self):
        return self.x


_REAL_RNG = S._rng


def _fix(monkeypatch, x, tags=('closing', 'earnout', 'why', 'renew')):
    """Fix the roll of the dice tagged with one of tags; the rest roll as usual."""
    monkeypatch.setattr(S, '_rng', lambda *p: _Dice(x) if any(str(q) in tags for q in p) else _REAL_RNG(*p))


def _closing(fake, uid, price=1e6, earnout=None, ends=12):
    row = _row(fake, uid)
    row['state']['closing'] = {'id': 'c1', 'kind': 'acquisition', 'buyer': 'Halverson Group', 'price': price, 'earnout': earnout,
                               'started': 10, 'ends': ends, 'customers_at': float(row['state']['customers']), 'crunch_seen': False}
    row['state']['week'] = ends
    return row


def test_accepting_an_offer_starts_diligence_and_pays_nothing_yet(fake_supabase, player, balance):
    _found(player)
    row = _row(fake_supabase, player)
    row['offers'] = [{'id': 'o1', 'kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 1e6, 'expires_week': 13},
                     {'id': 't1', 'kind': 'term_sheet', 'investor': 'Baobab', 'expires_week': 13}]
    row['state']['raising'] = {'round': 'seed', 'weeks_left': 5}
    before = balance['amount']
    out = S.respond(player, 'o1', 'accept')
    assert balance['amount'] == before and row['status'] == 'running'
    c = out['startup']['closing']
    assert c['buyer'] == 'Halverson Group' and c['weeks_left'] == 4 and len(c['checks']) == 5
    assert out['startup']['offers'] == [] and row['state']['raising'] is None          # no-shop
    assert any('due diligence' in m['body'] for m in fake_supabase.rows('cast_messages'))
    for call in (lambda: S.start_raise(player), lambda: S.pivot(player, 0)):
        with pytest.raises(S.StartupError) as e:
            call()
        assert e.value.code == 'CLOSING'


def test_a_clean_company_usually_closes_at_the_agreed_price(fake_supabase, player, balance, monkeypatch):
    _found(player)
    row = _closing(fake_supabase, player)
    checks, risk = S._diligence(row, row['state'])
    assert all(c['ok'] for c in checks) and risk == pytest.approx(.06)
    _fix(monkeypatch, .5)
    before = balance['amount']
    out = S._closing_week(player, row, row['state'], 12)
    assert out['kind'] == 'sold' and row['status'] == 'sold' and balance['amount'] > before
    assert row['state']['celebrate'][0]['key'] == 'exit'                 # its moment waits on the sold company
    assert S.view(player)['last']['celebrate'] and S.seen(player) and not S.view(player)['last']['celebrate']


def test_diligence_finds_spin_loose_ends_falling_customers_one_big_customer_and_a_crunch(fake_supabase, player):
    _found(player)
    row = _closing(fake_supabase, player)
    s = row['state']
    row['holders'] = list(row['holders']) + [{'key': 'inv:seed', 'name': 'Baobab', 'kind': 'preferred', 'share': .2}]
    s['spin_debt'] = 1
    s['ignored'] = [5]
    s['customers'] = float(s['closing']['customers_at']) * .5 + 0.0
    s['closing']['customers_at'] = max(10.0, float(s['closing']['customers_at']))
    s['customers'] = s['closing']['customers_at'] * .5
    s['big'] = {'name': 'An airline', 'week_rev': 1e6}
    s['crunch'] = {'short': 10}
    checks, risk = S._diligence(row, s)
    assert not any(c['ok'] for c in checks) and risk == pytest.approx(.58)   # .06 + .12 + 4 × .10, capped at .6
    s['ignored'] = [-20]                                     # long ago: forgotten
    assert next(c for c in S._diligence(row, s)[0] if c['key'] == 'loose')['ok']


def test_after_diligence_the_buyer_can_cut_the_price_or_walk(fake_supabase, player, balance, monkeypatch):
    _found(player)
    row = _closing(fake_supabase, player, price=1e6, earnout={'now': 750e3, 'later': 650e3, 'weeks': 104})
    row['state']['spin_debt'] = 1
    row['holders'] = list(row['holders']) + [{'key': 'inv:seed', 'name': 'Baobab', 'kind': 'preferred', 'share': .2}]
    _fix(monkeypatch, .15)          # risk .18: under it, over its walk-away share
    assert S._closing_week(player, row, row['state'], 12) is None
    o = row['offers'][0]
    assert o['kind'] == 'retrade' and o['price'] == 850e3 and o['earnout']['now'] == pytest.approx(637e3, abs=1e3)
    assert any("don't match" in m['body'] for m in fake_supabase.rows('cast_messages'))
    with pytest.raises(S.StartupError):
        S.respond(player, o['id'], 'counter')
    S.respond(player, o['id'], 'decline')
    assert row['status'] == 'running' and row['offers'] == []

    row = _closing(fake_supabase, player)
    _fix(monkeypatch, .01)
    morale = row['state']['morale']
    assert S._closing_week(player, row, row['state'], 12) is None
    assert row['state']['closing'] is None and row['status'] == 'running' and row['state']['morale'] == morale - 10


def test_only_full_time_founders_get_earn_out_offers(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s['stage'], s['customers'] = 'grow', 5000
    monkeypatch.setattr(E, 'offer_chance', lambda s, ctx: 1)
    for mode, want in (('side', False), ('full', True)):
        row['mode'] = mode
        offers = []
        for w in range(40):
            S._offers_week(player, row, s, [], {'climate': 'normal'}, random.Random(w), offers, 20 + w)
            if offers:
                break
        got = any(o.get('earnout') for o in offers)
        if want:
            offers = []
            for w in range(40):
                S._offers_week(player, row, s, [], {'climate': 'normal'}, random.Random(w), offers, 20 + w)
                if any(o.get('earnout') for o in offers):
                    break
                offers.clear()
            got = any(o.get('earnout') for o in offers)
        assert got == want


def test_an_earn_out_pays_investors_first_then_pays_only_if_you_stay_and_targets_are_hit(fake_supabase, player, balance, monkeypatch):
    _found(player, mode='full', money=5000)
    row = _row(fake_supabase, player)
    row['holders'] = [{'key': 'founder', 'name': 'You', 'kind': 'common', 'share': .5},
                      {'key': 'inv:seed', 'name': 'Baobab', 'kind': 'preferred', 'share': .5, 'pref': 1e6, 'invested': 1e6}]
    row['state']['cash'] = 0
    e = {'now': 1.5e6, 'later': 1.3e6, 'weeks': 104}
    now, later = S._earnout_split(row, e)
    # Paid now ($1.5M), the investor's $1M preference beats half: you get $500k. On $2.8M, half ($1.4M) each: $900k more later.
    assert now == pytest.approx(500e3) and later == pytest.approx(900e3)
    row = _closing(fake_supabase, player, price=2e6, earnout=e)
    _fix(monkeypatch, .5)
    before = balance['amount']
    out = S._closing_week(player, row, row['state'], 12)
    assert balance['amount'] - before == Decimal('500000') and out['earnout']['you_get_later'] == pytest.approx(900e3)
    job = next(j for j in fake_supabase.rows('jobs') if j['user_id'] == player)
    assert job['company'] == 'Halverson Group' and job['title'] == 'General Manager'
    eo = S._earnout_view(player)
    assert eo['still_to_come'] == pytest.approx(900e3) and [p['week'] for p in eo['parts']] == [64, 116]

    # year 1: hit (the chance is at least 25%; a 0 roll always hits)
    _fix(monkeypatch, 0)
    paid, said = S._earnout_week(player, 64)
    assert paid == pytest.approx(450e3) and 'hit' in said[0]
    assert S.settle_week(player, 65) is None                    # nothing due: no line
    # you leave the buyer: the rest is gone
    job['is_current'] = False
    paid, said = S._earnout_week(player, 80)
    assert paid == 0 and 'gone' in said[0] and S._earnout_view(player) is None


def test_a_missed_earn_out_target_says_why_and_tips_once(fake_supabase, player, balance, monkeypatch):
    _found(player, mode='full')
    row = _closing(fake_supabase, player, earnout={'now': 500e3, 'later': 400e3, 'weeks': 104})
    _fix(monkeypatch, .5)
    S._closing_week(player, row, row['state'], 12)
    _fix(monkeypatch, .99)
    line = S.settle_week(player, 64)
    assert line['label'] == '🤝 Earn-out' and 'missed' in line['detail'] and line['amount'] == 0
    S._earnout_week(player, 116)
    tips = [m for m in fake_supabase.rows('cast_messages') if L.EARNOUT_TIP in m['body']]
    assert len(tips) == 1 and S._earnout_view(player) is None


def test_a_new_life_walks_away_from_the_earn_out(fake_supabase, player, monkeypatch):
    _found(player, mode='full')
    row = _closing(fake_supabase, player, earnout={'now': 500e3, 'later': 400e3, 'weeks': 104})
    _fix(monkeypatch, .5)
    S._closing_week(player, row, row['state'], 12)
    S.reset_for_new_life(player)
    assert S._earnout_view(player) is None


def test_default_alive_or_dead():
    team = []
    power = E.team_power(team)
    s = {'sector': 'software', 'stage': 'build', 'customers': 0, 'cash': 10000, 'history': []}
    assert E.default_alive(s, team, power) is None
    s.update(stage='grow', customers=10000)
    assert E.default_alive(s, team, power) == {'alive': True, 'months_to_profit': 0.0, 'months_short': None}
    s.update(customers=20, founder_salary=20000, cash=50000, history=[20] * 14)       # flat and losing money
    d = E.default_alive(s, team, power)
    assert d['alive'] is False and d['months_to_profit'] is None
    s.update(history=[20 / 1.9] + [20] * 13, cash=5e6)                               # growing fast, plenty of cash
    assert E.default_alive(s, team, power)['alive'] is True
    s.update(cash=1000)                                                                # same growth, no money
    d = E.default_alive(s, team, power)
    assert d['alive'] is False and d['months_short'] > 0


def test_going_from_alive_to_dead_sends_one_tip(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state'].update(stage='fit', customers=40, alive=True, founder_salary=30000, launched_week=5)
    S.settle_week(player, 12)
    tips = [m for m in fake_supabase.rows('cast_messages') if 'default dead' in m['body']]
    assert len(tips) == 1 and row['state']['alive'] is False
    assert S.view(player)['startup']['default_alive']['line'].startswith('🔴 Default dead')


def test_a_big_customer_signs_counts_in_revenue_and_can_leave(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s.update(stage='grow', customers=1000)
    S._big_after(player, row, s, _Dice(0), 30)
    ask = fake_supabase.rows('cast_messages')[-1]
    assert ask['body'].startswith('🏢') and s['big_asked'] == 30
    take = next(o for o in ask['replies'] if o['fx']['big'] == 'take')
    rev = E.revenue_week(s)
    S.apply_reply(player, {'id': 'm1', 'week': 30}, take)
    assert s['big']['week_rev'] == pytest.approx(rev * .6) and E.big_share(s) == pytest.approx(.375)
    assert S.view(player)['startup']['big_customer']['warning'] is True
    S._big_after(player, row, s, _Dice(0), 31)                     # one ask a year
    assert fake_supabase.rows('cast_messages')[-1] is ask or 'wants a deal' not in fake_supabase.rows('cast_messages')[-1]['body']
    facts = []
    S._big_before(player, row, s, _Dice(0), 32, facts)             # they leave
    assert s['big'] is None and facts[0]['key'] == 'big' and E.revenue_week(s) == pytest.approx(rev)


def test_a_big_customer_renewal(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s.update(stage='grow', customers=1000)
    s['big'] = {'name': 'An airline', 'week_rev': 1000.0, 'since': 10, 'renewal': 62}
    S._big_after(player, row, s, _Dice(.99), 62)
    ask = fake_supabase.rows('cast_messages')[-1]
    assert 'renewal' in ask['body'] and s['big']['renew_asked'] == 62
    S.apply_reply(player, {'id': 'm1', 'week': 62}, next(o for o in ask['replies'] if o['fx']['big_renew'] == 'discount'))
    assert s['big']['week_rev'] == 800 and s['big']['renewal'] == 114 and s['big']['renew_asked'] is None
    # unanswered: they go with a rival
    S._big_after(player, row, s, _Dice(.99), 114)
    facts = []
    S._big_before(player, row, s, _Dice(.99), 118, facts)
    assert s['big'] is None and 'renewal' in fake_supabase.rows('cast_messages')[-2]['body']


def test_lapsed_texts_are_remembered_for_diligence(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    fake_supabase.rows('cast_messages').append({'id': 'm9', 'user_id': player, 'character': 'startup', 'from_player': False,
                                                'replies': [{'id': 'a'}], 'replied_with': None, 'held': False, 'week': 3, 'body': 'x'})
    S._expire_texts(player, 12)
    assert row['state']['ignored'] == [3]


# --- section 27 review: what could go wrong years later -------------------------------------------------

def _sold_with_earnout(fake, uid, monkeypatch, later=400e3):
    _found(uid, mode='full')
    row = _closing(fake, uid, earnout={'now': 500e3, 'later': later, 'weeks': 104})
    _fix(monkeypatch, .5)
    S._closing_week(uid, row, row['state'], 12)
    return next(j for j in fake.rows('jobs') if j['user_id'] == uid)


def test_a_promotion_at_the_buyer_keeps_the_earn_out(fake_supabase, player, monkeypatch):
    job = _sold_with_earnout(fake_supabase, player, monkeypatch)
    job['title'] = 'Vice President'                   # careers.py renames the job on a promotion
    _fix(monkeypatch, 0)
    paid, said = S._earnout_week(player, 64)
    assert paid > 0 and 'hit' in said[0]


def test_an_earn_out_part_is_never_paid_twice(fake_supabase, player, balance, monkeypatch):
    _sold_with_earnout(fake_supabase, player, monkeypatch)
    _fix(monkeypatch, 0)
    real = S._update_founder

    def broken(uid, **f):
        if 'earnout' in f:
            raise RuntimeError('db down')
        return real(uid, **f)
    monkeypatch.setattr(S, '_update_founder', broken)
    before = balance['amount']
    with pytest.raises(RuntimeError):
        S._earnout_week(player, 64)
    assert balance['amount'] == before                # not recorded, so not paid
    monkeypatch.setattr(S, '_update_founder', real)
    S._earnout_week(player, 64)
    S._earnout_week(player, 65)
    assert balance['amount'] - before == Decimal('200000')     # paid once


def test_an_earn_out_with_nothing_later_for_you_isnt_started(fake_supabase, player, monkeypatch):
    _found(player, mode='full')
    row = _closing(fake_supabase, player, earnout={'now': 500e3, 'later': 400e3, 'weeks': 104})
    row['holders'] = [{'key': 'founder', 'name': 'You', 'kind': 'common', 'share': .1},
                      {'key': 'inv:seed', 'name': 'Baobab', 'kind': 'preferred', 'share': .9, 'pref': 5e6, 'invested': 5e6}]
    _fix(monkeypatch, .5)
    S._closing_week(player, row, row['state'], 12)
    assert S._earnout_view(player) is None
    assert any("nothing more to come" in m['body'] for m in fake_supabase.rows('cast_messages'))


def test_no_second_earn_out_while_one_runs(fake_supabase, player, monkeypatch):
    _sold_with_earnout(fake_supabase, player, monkeypatch)
    fake_supabase.rows('jobs').clear()
    _found(player, mode='full', name='Second Co')
    row = _row(fake_supabase, player)
    row['offers'] = [{'id': 'o2', 'kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 1e6, 'expires_week': 99,
                      'earnout': {'now': 750e3, 'later': 650e3, 'weeks': 104}}]
    with pytest.raises(S.StartupError) as e:
        S.respond(player, 'o2', 'accept_earnout')
    assert e.value.code == 'NO_EARNOUT'


def test_while_a_sale_closes_the_screen_offers_nothing_the_server_refuses(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['offers'] = [{'id': 'o1', 'kind': 'acquisition', 'buyer': 'Halverson Group', 'price': 1e6, 'expires_week': 13}]
    v = S.respond(player, 'o1', 'accept')['startup']
    assert v['funding']['next'] is None and 'sale closes' in v['funding']['why_not']
    assert v['can_pivot'] is False and v['team_buyout'] is None
    with pytest.raises(S.StartupError) as e:
        S.set_mode(player, 'full')
    assert e.value.code == 'CLOSING'


def test_a_failed_close_keeps_the_week_and_tries_again(fake_supabase, player, balance, monkeypatch):
    _found(player)
    row = _closing(fake_supabase, player, ends=12)
    _fix(monkeypatch, .5)
    monkeypatch.setattr(S, '_claim', lambda *a: (_ for _ in ()).throw(RuntimeError('db down')))
    line = S.settle_week(player, 12)
    assert line and 'sold' not in line['events'] and row['state']['closing']      # saved week; still closing


def test_a_late_renewal_answer_says_they_have_gone(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    S.apply_reply(player, {'id': 'm1', 'week': 70}, {'id': 'a', 'fx': {'startup': row['id'], 'big_renew': 'discount', 'client': 'An airline'}})
    assert fake_supabase.rows('cast_messages')[-1]['body'] == '🏢 Too late: an airline already went with a rival.'
    assert s.get('big') is None


# --- the first review: what could go wrong before anyone had played it ------------------------------------

def _in_crunch(fake, uid, short, team):
    _found(uid, money=1000)
    _hire(fake, uid, team)
    row = _row(fake, uid)
    row['state'].update(cash=-float(short), crunch={'week': 11, 'short': short, 'bridge': None, 'acquihire': None, 'team_was': team})
    return row


def _last(fake, uid):
    return [r for r in fake.rows('startups') if r['founder_id'] == uid][-1]


@pytest.mark.parametrize('team', [0, 5])
def test_a_round_signed_in_a_crunch_ends_it(fake_supabase, player, team):
    row = _in_crunch(fake_supabase, player, 3000, team)
    row['offers'] = [{'id': 'o1', 'kind': 'term_sheet', 'round': 'pre-seed', 'round_label': 'Pre-seed', 'investor': 'X', 'expires_week': 14,
                      'terms': {'post': 1.5e6, 'pre': 1.35e6, 'dil': .1, 'amount': 150000, 'pref_multiple': 1}, 'perk': 'n', 'perk_fx': [None, 0]}]
    assert S.respond(player, 'o1', 'sign')['startup']['crunch'] is None
    S.settle_week(player, 12)
    assert _last(fake_supabase, player)['status'] == 'running' and len(_last(fake_supabase, player)['team']) == team


def test_money_that_arrived_any_other_way_ends_the_crunch_at_the_weeks_end(fake_supabase, player):
    _in_crunch(fake_supabase, player, 500, 0)['state']['cash'] = 9000.0
    S.settle_week(player, 12)
    assert _last(fake_supabase, player)['status'] == 'running'


def test_cutting_the_team_yourself_is_never_worse_than_ignoring_the_crunch(fake_supabase, player):
    _in_crunch(fake_supabase, player, 900, 5)
    assert S.view(player)['startup']['crunch']['cut_needed'] == 3 and S.view(player)['startup']['crunch']['if_ignored'] == 'cut'
    out = S.crunch_action(player, 'cut', people=['p0'])
    assert out['startup']['crunch']['cut_needed'] == 2 and '2 more' in out['said']         # one isn't enough
    S.fire(player, 'p1')                                                                  # "Let go" on the team list counts too
    out = S.crunch_action(player, 'cut', people=['p2'])
    assert out['startup']['crunch'] is None and len(out['startup']['team']) == 2
    S.settle_week(player, 12)
    assert _last(fake_supabase, player)['status'] == 'running' and len(_last(fake_supabase, player)['team']) == 2


def test_letting_the_whole_team_go_keeps_the_company(fake_supabase, player):
    _in_crunch(fake_supabase, player, 900, 2)
    S.crunch_action(player, 'cut', people=['p0', 'p1'])
    S.settle_week(player, 12)
    assert _last(fake_supabase, player)['status'] == 'running'


def test_a_hole_too_deep_for_a_cut_says_the_company_will_close(fake_supabase, player):
    _in_crunch(fake_supabase, player, 50000, 2)
    c = S.view(player)['startup']['crunch']
    assert c['if_ignored'] == 'close' and c['cut_needed'] is None
    assert 'too much for a cut' in S.crunch_action(player, 'cut', people=['p0'])['said']


def test_a_sale_that_cannot_be_paid_is_tried_again(fake_supabase, player, balance, monkeypatch):
    _found(player)
    _closing(fake_supabase, player, ends=12)
    _fix(monkeypatch, .99)
    real, before = S._pay_founder, balance['amount']
    monkeypatch.setattr(S, '_pay_founder', lambda *a: (_ for _ in ()).throw(RuntimeError('db blip')))
    S.settle_week(player, 12)
    assert _row(fake_supabase, player)['state']['closing'] and balance['amount'] == before
    monkeypatch.setattr(S, '_pay_founder', real)
    assert 'sold' in S.settle_week(player, 13)['events']
    assert balance['amount'] > before and _last(fake_supabase, player)['outcome']['you_got'] > 0


def test_two_requests_at_once_never_lose_money(fake_supabase, player, balance, monkeypatch):
    import copy
    balance['amount'] = Decimal('50000')
    _found(player)
    mine, theirs = balance['amount'], _row(fake_supabase, player)['state']['cash']
    current, take, hit = S.current, S._take_from_founder, []
    monkeypatch.setattr(S, 'current', lambda u: copy.deepcopy(current(u)))

    def slow(*a):
        if not hit:
            hit.append(1)
            S.money_in(player, 5000)            # the other request lands in between
        return take(*a)
    monkeypatch.setattr(S, '_take_from_founder', slow)
    with pytest.raises(S.StartupError) as e:
        S.money_in(player, 5000)
    assert e.value.code == 'BUSY'
    assert mine - balance['amount'] == 5000 and _row(fake_supabase, player)['state']['cash'] - theirs == 5000


def test_a_renewal_waiting_behind_another_text_doesnt_run_out(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    s = row['state']
    s.update(stage='grow', customers=1000, big={'name': 'An airline', 'week_rev': 1000.0, 'since': 10, 'renewal': 60})
    S._text(player, 'an older question', 59, replies=[{'id': 'a', 'label': 'x'}])
    S._big_after(player, row, s, _Dice(.99), 60)
    ask = fake_supabase.rows('cast_messages')[-1]
    assert ask['held'] and s['big']['renew_asked'] == 60
    S._big_before(player, row, s, _Dice(.99), 70, [])
    assert s['big']                                                  # they can't leave over a question you never got
    ask.update(held=False, week=70)
    S._big_before(player, row, s, _Dice(.99), 73, [])
    assert s['big']
    S._big_before(player, row, s, _Dice(.99), 74, [])
    assert s['big'] is None


def test_a_renewal_that_could_not_be_sent_is_asked_again(fake_supabase, player, monkeypatch):
    _found(player)
    row = _row(fake_supabase, player)
    row['state'].update(stage='grow', customers=1000, big={'name': 'An airline', 'week_rev': 1000.0, 'since': 10, 'renewal': 60})
    monkeypatch.setattr(S, '_text', lambda *a, **k: None)
    S._big_after(player, row, row['state'], _Dice(.99), 60)
    assert not row['state']['big'].get('renew_asked')


def test_hardware_short_of_its_production_run_is_told(fake_supabase, player, balance):
    balance['amount'] = Decimal('100000')
    _found(player, sector='hardware', money=30000)
    _row(fake_supabase, player)['state']['quality'] = 60.0
    for w in range(11, 24):
        S.settle_week(player, w)
    told = [m for m in fake_supabase.rows('cast_messages') if 'production run' in m['body']]
    assert len(told) == 1 and '$72,000' in told[0]['body']
    v = S.view(player)['startup']
    assert '$72,000 in the bank' in v['gate'] and v['progress'] < 1
    S.money_in(player, 60000)
    S.settle_week(player, 24)
    assert _row(fake_supabase, player)['state']['stage'] == 'fit'


def test_the_two_year_question_goes_once_its_answered_by_the_company(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s.update(two_year={'week': 100, 'years': 2, 'stage': 'fit'}, stage='grow', customers=500.0)
    assert S.view(player)['startup']['two_year'] is None
    assert not [n for n in S.run_card(player, 200)['startup']['notes'] if 'years without' in n]
    s.update(stage='fit')
    assert S.view(player)['startup']['two_year']
    S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    assert S.view(player)['startup']['two_year'] is None


def test_zero_morale_is_zero_not_a_fresh_start(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s.update(morale=0, conf=0, brand=0)
    v = S.view(player)['startup']
    assert v['morale'] == 0 and v['brand'] == 0
    S.settle_week(player, 11)
    s = _row(fake_supabase, player)['state']
    assert s['morale'] == pytest.approx(3.5) and s['conf'] == 0


def test_founder_experience_takes_a_quarter_of_running_a_company(fake_supabase, player, balance):
    out = (_found(player), S.close(player, 'shutdown'))[1]
    assert 'in its first week' in out['said'] and fake_supabase.rows('player_founder')[0]['experience'] == 0
    assert 'too soon' in fake_supabase.rows('cast_messages')[-1]['body']
    _found(player, name='Second')
    _row(fake_supabase, player)['state']['age_weeks'] = 13
    assert 'after 13 weeks' in S.close(player, 'shutdown')['said'] and fake_supabase.rows('player_founder')[0]['experience'] == 1


def test_the_licence_shows_its_own_progress_and_fee():
    s = dict(sector='fintech', stage='fit', fit_weeks=15, customers=80, quality=70, licence=False, licence_weeks=7)
    share, line = E.stage_progress(s, E.team_power([]))
    assert 'week 7 of 13' in line and '$40,000' in line and share < 1
    assert '$40,000' in L.STAGE_SAY['licence_applied'] and '$40,000' in L.STAGE_SAY['licence_failed']


def test_the_round_being_raised_has_a_name_and_series_c_says_what_it_needs(fake_supabase, player):
    _found(player)
    assert S.start_raise(player)['startup']['funding']['raising']['label'] == 'Pre-seed'
    s = {'sector': 'software', 'stage': 'lead', 'customers': 10000.0, 'rounds_done': ['A', 'B'], 'week': 300}
    assert '$50M' in E.can_raise(s, 'full')[1]


def test_an_old_companys_texts_dont_count_against_the_next_one(fake_supabase, player):
    _found(player)
    old = _row(fake_supabase, player)['id']
    S._text(player, 'Q', 10, replies=[{'id': 'a', 'label': 'x', 'fx': {'startup': old}}])
    S.close(player, 'shutdown')
    q = next(m for m in fake_supabase.rows('cast_messages') if m['body'] == 'Q')
    assert q['replied_with'] == '_none'
    q.update(replied_with=None, read_at='x')          # one left over from before this was cleaned up
    _found(player, name='Second')
    S._expire_texts(player, 20)
    assert not _row(fake_supabase, player)['state'].get('ignored') and q['replied_with'] == '_none'


# --- the road to launch and customer interviews (section 28) ----------------------------------------------

def _weeks_until(uid, fake, stage='fit', focus=None, limit=60):
    """Play weeks until the company reaches a stage. Returns how many, and the receipts' events in order."""
    seen = []
    for w in range(11, 11 + limit):
        _week(fake, uid, w)
        if focus:
            S.apply_plan(uid, {'focus': focus})
        seen += S.settle_week(uid, w)['events']
        if _row(fake, uid)['state']['stage'] == stage:
            return w - 10, seen
    return None, seen


@pytest.mark.parametrize('focus, most', [('build', 13), ('talk', 18)])
def test_a_solo_side_project_launches_within_days_with_steps_on_the_way(fake_supabase, player, focus, most):
    _found(player)
    weeks, events = _weeks_until(player, fake_supabase, focus=focus)
    assert 6 <= weeks <= most
    assert events == ['prototype', 'tester', 'launch']


def test_the_first_paying_customer_comes_after_launch_and_once(fake_supabase, player):
    _found(player)
    weeks, _ = _weeks_until(player, fake_supabase, focus='build')
    events = [e for w in range(11 + weeks, 17 + weeks) for e in S.settle_week(player, w)['events']]
    assert events.count('paying') == 1
    assert 'paying' in [c['key'] for c in S.view(player)['startup']['celebrate']]


def test_the_card_and_screen_say_how_far_launch_is(fake_supabase, player):
    _found(player)
    S.apply_plan(player, {'focus': 'build'})
    v = S.view(player)['startup']
    assert [r['key'] for r in v['road'] if r['done']] == ['idea']
    weeks, _ = _weeks_until(player, fake_supabase)
    assert abs(weeks - v['launch_weeks']) <= 1
    v = S.view(player)['startup']
    assert v['road'] is None and v['launch_weeks'] is None
    assert S.run_card(player, 60)['startup']['interviews_left'] == 1


def _ask(uid, grade):
    """Ask this week's question of one kind. Returns the reply."""
    iv = S.view(uid)['startup']['interview']
    bank = {'good': L.ASK_GOOD, 'ok': L.ASK_OK, 'bad': L.ASK_BAD}[grade]
    q = next(q for q in iv['questions'] if q['text'] in [b[1] for b in bank])
    return S.interview(uid, iv['token'], q['id'])


def test_every_interview_question_has_its_answers_and_a_why():
    keys = [q[0] for q in L.ASK_GOOD + L.ASK_OK + L.ASK_BAD]
    assert len(keys) == len(set(keys))
    for q in L.ASK_GOOD:
        assert all(set(by) == {'any', 'biz', 'solo', 'home'} for by in q[2].values())
        assert set(q[2]) == {'yes', 'maybe', 'no'} and q[3]
        assert all(len(L.answers_for(q[2][h], k)) >= 3 for h in q[2] for k in ('biz', 'solo', 'home'))
    every = [a for q in L.ASK_GOOD for by in q[2].values() for lines in by.values() for a in lines] + [a for q in L.ASK_OK + L.ASK_BAD for a in q[2]]
    assert len(every) == len(set(every))
    ideas = {i[0] for bank in (L.IDEAS, L.PROVEN_IDEAS_BY_SECTOR) for deal in bank.values() for i in deal}
    assert L.HOME_IDEAS | L.SOLO_IDEAS <= ideas and not L.HOME_IDEAS & L.SOLO_IDEAS
    assert all(len(q[2]) >= 2 and q[3] for q in L.ASK_OK + L.ASK_BAD)


def _card(fake, uid, week, chosen='left'):
    fake.rows('player_weeks').append({'id': f'w{week}', 'user_id': uid, 'week': week, 'version': 1, 'status': 'open',
                                      'cards': [{'id': 'c1', 'kind': 'startup', 'chosen': chosen, 'startup': {}}]})


def test_the_questions_dont_give_away_which_is_good(fake_supabase, player):
    _found(player)
    iv = S.view(player)['startup']['interview']
    assert iv['left'] == 2 and len(iv['questions']) == 3 and iv['person']        # a new company starts on Talk to customers
    assert all(set(q) == {'id', 'text'} for q in iv['questions'])
    assert S.view(player)['startup']['interview'] == iv                          # looking again changes nothing


def test_a_good_question_teaches_more_and_a_bad_one_gets_a_polite_yes(fake_supabase, player):
    _found(player)
    good = _ask(player, 'good')['interview_result']
    bad = _ask(player, 'bad')['interview_result']
    assert good['learned'] > 5 * bad['learned'] and good['heard'] in ('yes', 'maybe', 'no') and bad['heard'] is None and bad['why']
    iv = S.view(player)['startup']['interview']
    assert iv['left'] == 0 and iv['questions'] == [] and sum(iv['heard'].values()) == 1 and len(iv['notes']) == 2
    with pytest.raises(S.StartupError) as e:
        S.interview(player, '10:2', 'a')
    assert e.value.code == 'NO_INTERVIEW'
    _week(fake_supabase, player, 11)
    assert S.view(player)['startup']['interview']['left'] == 1                   # last week's focus doesn't count
    _card(fake_supabase, player, 11)
    assert S.view(player)['startup']['interview']['left'] == 2


def test_a_double_tap_asks_one_question(fake_supabase, player):
    _found(player)
    token = S.view(player)['startup']['interview']['token']
    S.interview(player, token, 'a')
    with pytest.raises(S.StartupError) as e:
        S.interview(player, token, 'a')
    assert e.value.code == 'MOVED_ON' and len(_row(fake_supabase, player)['state']['interview']['notes']) == 1


@pytest.mark.parametrize('pmf, truth', [(.95, 'yes'), (.02, 'no')])
def test_good_questions_mostly_tell_the_truth_about_the_idea(fake_supabase, player, pmf, truth):
    _found(player)
    _row(fake_supabase, player)['state']['pmf'] = pmf
    for w in range(11, 41):
        _week(fake_supabase, player, w)
        _ask(player, 'good')
    heard = S.view(player)['startup']['interview']['heard']
    assert heard[truth] >= 18 and heard[{'yes': 'no', 'no': 'yes'}[truth]] == 0
    assert _row(fake_supabase, player)['state']['learning'] <= E.INTERVIEW_CAP      # chatting only goes so far


def test_interviews_count_as_talking_and_stop_after_fit(fake_supabase, player):
    _found(player)
    S.apply_plan(player, {'focus': 'build'})
    _week(fake_supabase, player, 11)
    _ask(player, 'good')
    S.settle_week(player, 11)
    s = _row(fake_supabase, player)['state']
    assert s['talk_weeks'] == 1 and s['last_talk'] == 11
    s.update(stage='grow', customers=100.0)
    assert S.view(player)['startup']['interview'] is None and S.run_card(player, 12)['startup']['interviews_left'] == 0


def test_a_pivot_forgets_what_people_said_about_the_old_idea(fake_supabase, player):
    _found(player)
    _ask(player, 'good')
    S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    iv = S.view(player)['startup']['interview']
    assert sum(iv['heard'].values()) == 0 and iv['notes'] == [] and iv['left'] == 1


def test_the_interview_route(client, auth_headers, fake_supabase, player):
    _found(player)
    iv = client.get('/api/startup/', headers=auth_headers).get_json()['data']['startup']['interview']
    res = client.post('/api/startup/interview/', json={'token': iv['token'], 'choice': 'b'}, headers=auth_headers)
    assert res.status_code == 200 and res.get_json()['data']['interview_result']['answer']
    assert client.post('/api/startup/interview/', json={}, headers=auth_headers).status_code == 409


def test_a_later_round_ends_when_you_go_part_time(fake_supabase, player):
    _found(player, mode='full')
    row = _row(fake_supabase, player)
    row['state'].update(stage='fit', customers=50.0, raising={'round': 'seed', 'weeks_left': 8, 'size': 'standard'})
    row['offers'] = [{'id': 'o1', 'kind': 'term_sheet', 'round': 'seed', 'round_label': 'Seed', 'investor': 'X', 'expires_week': 14,
                      'terms': {'post': 9e6, 'pre': 7.5e6, 'dil': .17, 'amount': 1.5e6, 'pref_multiple': 1}, 'perk': 'n', 'perk_fx': [None, 0]}]
    sheet = dict(row['offers'][0])
    out = S.set_mode(player, 'side')
    assert 'Seed round is off' in out['said'] and out['startup']['offers'] == [] and out['startup']['funding']['raising'] is None
    row = _row(fake_supabase, player)
    row['offers'] = [sheet]                          # one that was already there from before
    with pytest.raises(S.StartupError) as e:
        S.respond(player, 'o1', 'sign')
    assert e.value.code == 'FULL_TIME_ONLY'
    row['state']['raising'], row['mode'] = {'round': 'pre-seed', 'weeks_left': 8, 'size': 'standard'}, 'full'
    assert S.set_mode(player, 'side')['startup']['funding']['raising']['round'] == 'pre-seed'     # a pre-seed goes on


def test_a_hardware_company_gets_no_launch_date_until_it_can_pay_for_production(fake_supabase, player):
    _found(player, sector='hardware')
    assert S.view(player)['startup']['launch_weeks'] is None
    _row(fake_supabase, player)['state']['cash'] = E.production_need('hardware')
    assert S.view(player)['startup']['launch_weeks'] > 0


# --- what the second look found -------------------------------------------------------------------------

@pytest.mark.parametrize('sector', ['software', 'consumer', 'fintech', 'logistics'])
def test_a_pivot_right_after_launch_only_delays_the_first_paying_customer(fake_supabase, player, sector):
    _found(player, sector=sector)
    weeks, _ = _weeks_until(player, fake_supabase, focus='build')
    S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    s = _row(fake_supabase, player)['state']
    s.update(cash=50000.0, customers=.01)
    first = S.settle_week(player, 11 + weeks)['events']
    assert ('paying' in first) == (_row(fake_supabase, player)['state']['customers'] >= 1)      # (a lucky week can bring one)
    _row(fake_supabase, player)['state']['customers'] = 6.0
    events = first + [e for w in range(12 + weeks, 16 + weeks) for e in S.settle_week(player, w)['events']]
    assert events.count('paying') == 1


def test_a_company_from_before_milestones_gets_no_late_first_customer(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s.pop('milestones', None)
    s.update(stage='fit', customers=30.0, weeks_in_stage=20)
    assert S.settle_week(player, 11)['events'] == []


def test_a_pivot_before_launch_takes_back_the_steps_the_product_no_longer_reaches(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s.update(quality=22.0, milestones=['prototype', 'tester'])
    S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    assert [r['key'] for r in S.view(player)['startup']['road'] if r['done']] == ['idea', 'prototype']


def test_the_card_has_a_countdown_for_every_focus(fake_supabase, player):
    _found(player)
    c = S.run_card(player, 11)['startup']
    assert set(c['launch_by_focus']) == set(E.FOCUS) and c['launch_by_focus']['build'] < c['launch_by_focus']['talk'] < c['launch_by_focus']['sell']
    assert c['launch_by_focus']['talk'] == c['launch_weeks']
    _row(fake_supabase, player)['state']['stage'] = 'fit'
    assert S.run_card(player, 11)['startup']['launch_by_focus'] is None


def test_interviews_repeat_an_answer_only_after_the_others(fake_supabase, player):
    _found(player)
    _row(fake_supabase, player)['state'].update(stage='fit', pmf=.02)
    said = []
    for w in range(11, 63):
        _week(fake_supabase, player, w)
        said.append(_ask(player, 'good')['interview_result']['answer'])
    assert max(said.count(a) for a in said) <= 4 and len(set(said)) >= 20
    assert all(a not in said[max(0, i - 6):i] for i, a in enumerate(said))


def test_answers_suit_the_customer():
    assert L.customer_kind('consumer', 'voice_notes') == 'home' and L.customer_kind('logistics', 'food_delivery') == 'home'
    assert L.customer_kind('software', 'salon_book') == 'biz'
    assert L.customer_kind('fintech', 'boda_loans') == 'solo' and L.customer_kind('logistics', 'milk_route') == 'solo'
    solo = ' '.join(a for q in L.ASK_GOOD for by in q[2].values() for a in L.answers_for(by, 'solo')).lower()
    assert not any(w in solo for w in ('accountant', 'assistant', 'my team', 'invoice', 'electricity', 'spreadsheet'))
    cost = next(q for q in L.ASK_GOOD if q[0] == 'cost')[2]['yes']
    assert not any('customer' in a for a in L.answers_for(cost, 'home')) and any('customer' in a for a in L.answers_for(cost, 'biz'))


def test_talk_weeks_count_the_founding_week_once_and_never_a_pivot(fake_supabase, player):
    _found(player)                                      # founded in week 10
    _ask(player, 'good')
    _ask(player, 'ok')
    state = lambda: _row(fake_supabase, player)['state']
    assert state()['talk_weeks'] == 1
    _week(fake_supabase, player, 11)
    S.apply_plan(player, {'focus': 'build'})
    S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    S.settle_week(player, 11)
    assert state()['talk_weeks'] == 1
    _week(fake_supabase, player, 12)
    S.apply_plan(player, {'focus': 'talk'})
    _ask(player, 'good')
    S.settle_week(player, 12)
    assert state()['talk_weeks'] == 2                   # the interview and the focus are the same week


def test_a_second_person_talks_only_once_this_weeks_card_says_talk(fake_supabase, player):
    _found(player)
    _week(fake_supabase, player, 11)
    _ask(player, 'good')
    iv = S.view(player)['startup']['interview']
    assert iv['left'] == 0 and "this week's card" in iv['more']
    _card(fake_supabase, player, 11)
    assert S.view(player)['startup']['interview']['left'] == 1
    S.apply_plan(player, {'focus': 'build'})
    iv = S.view(player)['startup']['interview']
    assert iv['left'] == 0 and iv['more'] == 'More people will talk to you next week.'


# --- nothing changes the company while its week is worked out -------------------------------------------

SHEET = {'id': 'o1', 'kind': 'term_sheet', 'round': 'seed', 'round_label': 'Seed', 'investor': 'X', 'expires_week': 14,
         'terms': {'post': 9e6, 'pre': 7.5e6, 'dil': .17, 'amount': 1.5e6, 'pref_multiple': 1}, 'perk': 'n', 'perk_fx': [None, 0]}


def _meanwhile(monkeypatch, act):
    """Run `act` in the middle of the settlement, each request with its own copy of the company, as in Postgres."""
    import copy
    now, real, got = S.current, E.week, []

    def week(*a):
        if not got:
            try:
                got.append(act())
            except S.StartupError as e:
                got.append(e.code)
        return real(*a)
    monkeypatch.setattr(S, 'current', lambda uid: copy.deepcopy(now(uid)))
    monkeypatch.setattr(E, 'week', week)
    return got


@pytest.mark.parametrize('name, act', [
    ('sign', lambda u: S.respond(u, 'o1', 'sign')), ('pivot', lambda u: S.pivot(u, S.pivot_ideas(u)[0][0]['index'])),
    ('money', lambda u: S.money_in(u, 1000)), ('interview', lambda u: _ask(u, 'good')), ('shutdown', lambda u: S.close(u)),
    ('mode', lambda u: S.set_mode(u, 'side')), ('raise', lambda u: S.start_raise(u))])
def test_anything_done_during_the_settlement_is_refused_and_works_once_after(fake_supabase, player, balance, monkeypatch, name, act):
    _found(player, mode='full')
    _week(fake_supabase, player, 11)
    row = _row(fake_supabase, player)
    row['state'].update(stage='fit', customers=50.0)
    if name == 'sign':
        row['state']['raising'] = {'round': 'seed', 'weeks_left': 8, 'size': 'standard'}
        row['offers'] = [dict(SHEET, terms=dict(SHEET['terms']))]
    before, log = balance['amount'], len(balance['log'])
    got = _meanwhile(monkeypatch, lambda: act(player))
    assert S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    assert got == ['BUSY'] and balance['amount'] == before and len(balance['log']) == log        # no money moved, not even back
    assert row['state']['week'] == 11 and 'settling' not in row['state'] and not row['state'].get('pivots')
    act(player)
    if name == 'sign':
        with pytest.raises(S.StartupError):
            act(player)
        row = _row(fake_supabase, player)
        assert len(row['rounds']) == 1 and 1.4e6 < row['state']['cash'] < 1.6e6


def test_a_week_that_fails_lets_go_of_the_company(fake_supabase, player, monkeypatch):
    _found(player)
    _week(fake_supabase, player, 11)
    with monkeypatch.context() as m:
        m.setattr(E, 'week', lambda *a: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            S.settle_week(player, 11)
    assert 'settling' not in _row(fake_supabase, player)['state']
    assert _ask(player, 'good')['interview_result']


def test_a_hold_left_by_a_crash_runs_out_and_never_blocks_the_next_week_or_a_new_life(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s['settling'] = S._now()
    with pytest.raises(S.StartupError) as e:
        S.money_in(player, 1000)
    assert e.value.code == 'BUSY' and 'worked out' in e.value.message
    assert S.settle_week(player, 11) and 'settling' not in _row(fake_supabase, player)['state']
    _row(fake_supabase, player)['state']['settling'] = '2020-01-01T00:00:00+00:00'
    assert S.money_in(player, 1000)['said']
    _row(fake_supabase, player)['state']['settling'] = S._now()
    S.reset_for_new_life(player)
    assert S.current(player) is None


def test_a_change_just_before_the_settlement_is_in_it(fake_supabase, player, monkeypatch):
    """The settlement holds the newest company, even when something was saved between its read and its hold."""
    import copy
    _found(player)
    _week(fake_supabase, player, 11)
    now, real, hit = S.current, S._start_settling, []
    monkeypatch.setattr(S, 'current', lambda uid: copy.deepcopy(now(uid)))

    def late(uid, row):
        if not hit:
            hit.append(1)
            S.money_in(uid, 1000)
        return real(uid, row)
    monkeypatch.setattr(S, '_start_settling', late)
    before = float(now(player)['state']['put_in'])
    S.settle_week(player, 11)
    assert _row(fake_supabase, player)['state']['put_in'] == before + 1000


def test_a_text_answered_during_the_settlement_waits_and_counts(fake_supabase, player, monkeypatch):
    import copy
    _found(player)
    now = S.current
    monkeypatch.setattr(S, 'current', lambda uid: copy.deepcopy(now(uid)))
    s = _row(fake_supabase, player)['state']
    s['settling'], waits = S._now(), []

    def sleep(t):
        waits.append(t)
        _row(fake_supabase, player)['state'].pop('settling', None)
    monkeypatch.setattr(S.time, 'sleep', sleep)
    S.apply_reply(player, {'id': 'm', 'week': 10}, {'id': 'a', 'fx': {'startup': _row(fake_supabase, player)['id'], 'brand': 5}})
    assert len(waits) == 1 and _row(fake_supabase, player)['state']['brand'] == 55


@pytest.mark.parametrize('case', ['plain', 'pivot', 'raising', 'tired', 'switch'])
@pytest.mark.parametrize('focus', ['build', 'talk'])
def test_the_countdown_counts_what_slows_the_team(fake_supabase, player, case, focus):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s['cash'] = 200000.0
    if case == 'pivot':
        s['quality'] = 22.0
        S.pivot(player, S.pivot_ideas(player)[0][0]['index'])
    s = _row(fake_supabase, player)['state']
    s.update({'raising': {'raising': {'round': 'pre-seed', 'weeks_left': 3, 'size': 'standard'}}, 'tired': {'morale': 20},
              'switch': {'last_focus': 'sell'}}.get(case, {}))
    said = S.run_card(player, 11)['startup']['launch_by_focus'][focus]
    weeks, _ = _weeks_until(player, fake_supabase, focus=focus)
    assert abs(weeks - said) <= 1


def test_the_card_counts_the_interviews_you_did(fake_supabase, player, monkeypatch):
    _found(player)
    assert S.run_card(player, 11)['startup']['interviews_done'] == 0
    _week(fake_supabase, player, 11)
    _card(fake_supabase, player, 11)
    reads, real = [], S._Deck.row.fget
    monkeypatch.setattr(S._Deck, 'row', property(lambda d: (reads.append(1) if d._row is None else None, real(d))[1]))
    card = lambda: fake_supabase.rows('player_weeks')[-1]['cards'][0]
    iv = S.view(player)['startup']['interview']
    assert len(reads) == 1
    S.interview(player, iv['token'], 'a')
    assert len(reads) == 2 and card()['startup']['interviews_done'] == 1 and card()['chosen'] == 'left'
    _ask(player, 'ok')
    assert card()['startup']['interviews_done'] == 2


def test_playing_the_card_says_a_customer_will_talk(fake_supabase, player):
    _found(player)
    assert 'A customer is ready' in S.run_card(player, 11)['choices'][0]['outcome']
    assert 'A customer is ready' not in S.apply_plan(player, {'focus': 'build'})
    assert 'A customer is ready' in S.apply_plan(player, {'focus': 'talk'})
    _row(fake_supabase, player)['state']['stage'] = 'grow'
    assert 'A customer is ready' not in S.run_card(player, 11)['choices'][0]['outcome']


# --- the simpler card: one goal, useful choices, what last week did ------------------------------------

def _opts(card, key='focus'):
    return [o['key'] for x in card['startup']['settings'] if x['key'] == key for o in x['options']]


def test_before_launch_the_card_offers_only_what_helps(fake_supabase, player):
    _found(player, mode='full')
    row = _row(fake_supabase, player)
    card = S.run_card(player, 11)
    assert _opts(card) == ['build', 'talk'] and [x['key'] for x in card['startup']['settings']] == ['focus']
    assert all(o['title'] and o['emoji'] and o['does'] for o in card['startup']['settings'][0]['options'])
    row['state']['stage'] = 'fit'
    card = S.run_card(player, 11)
    assert _opts(card) == ['build', 'sell', 'fix', 'talk'] and _opts(card, 'pace') and _opts(card, 'price')


def test_an_old_sell_or_blitz_plan_before_launch_builds_at_a_normal_pace(fake_supabase, player):
    _found(player, mode='full')
    row = _row(fake_supabase, player)
    row['plan'] = {'focus': 'sell', 'pace': 'blitz', 'price': 'high'}
    assert S.run_card(player, 11)['startup']['settings'][0]['value'] == 'build'
    S.settle_week(player, 11)
    assert fake_supabase.rows('startup_weeks')[-1]['plan'] == {'focus': 'build', 'pace': 'normal', 'price': 'usual'}
    assert 'build the product' in S.apply_plan(player, {'focus': 'fix'})        # an older app's Fix
    assert _row(fake_supabase, player)['plan'] == {'focus': 'build', 'pace': 'normal', 'price': 'usual'}


def test_the_goal_is_the_next_step_and_its_countdown_is_right(fake_supabase, player):
    _found(player)
    S.apply_plan(player, {'focus': 'build'})
    goal = S.run_card(player, 11)['startup']['goal']
    assert goal['key'] == 'prototype' and goal['weeks']['build'] <= goal['weeks']['talk']
    seen, w = [], 10
    while 'prototype' not in seen:
        w += 1
        seen += S.settle_week(player, w)['events']
    assert abs(w - 10 - goal['weeks']['build']) <= 1
    after = S.view(player)['startup']
    assert after['goal']['key'] == 'tester' and after['goal']['progress'] < .6
    assert [p['key'] for p in after['path'] if p['done']] == ['idea', 'prototype']


@pytest.mark.parametrize('change, key, says', [
    ({'stage': 'fit', 'customers': 12}, 'stay', 'You have 12 of the 50 teams'),
    ({'stage': 'fit', 'customers': 80, 'fit_weeks': 3}, 'stay', '3 of 8 good weeks'),
    ({'stage': 'fit', 'customers': 80, 'fit_weeks': 0}, 'stay', '85%'),
    ({'stage': 'grow', 'customers': 200}, 'grow', 'a year now'),
])
def test_the_goal_after_launch_says_what_is_missing(fake_supabase, player, change, key, says):
    _found(player)
    _row(fake_supabase, player)['state'].update(change)
    goal = S.run_card(player, 11)['startup']['goal']
    says = says.replace('teams', S.unit('software'))
    assert goal['key'] == key and says in goal['line'] and 0 <= goal['progress'] <= 1


def test_hardware_waiting_for_money_has_money_as_its_goal(fake_supabase, player):
    _found(player, sector='hardware')
    s = _row(fake_supabase, player)['state']
    s.update(quality=45.0, milestones=['prototype', 'tester'])
    goal = S.run_card(player, 11)['startup']['goal']
    assert goal['key'] == 'production' and goal['weeks'] is None and '$72k' in goal['line']


def test_the_card_opens_with_what_last_weeks_choice_did(fake_supabase, player):
    _found(player)
    assert S.run_card(player, 11)['startup']['happened'] is None
    S.apply_plan(player, {'focus': 'build'})
    S.settle_week(player, 11)
    h = S.run_card(player, 12)['startup']['happened']
    assert h['focus'] == 'build' and h['line'] == 'Last week you built: the product got better' and h['also'] is None
    last = {'plan': {'focus': 'fix'}, 'new': 3, 'churned': 1, 'events': [], 'causes': [{'key': 'switch', 'label': 'changing plans slowed the team down', 'fact': True}]}
    h = S._what_happened(_row(fake_supabase, player), last)
    assert h['line'].endswith('you lost 1') and h['also'] == 'Changing plans slowed the team down'
    assert S._what_happened(_row(fake_supabase, player), {**last, 'events': ['launch']})['line'] == 'Last week you looked after customers and you launched 🚀'


def test_the_most_urgent_warning_comes_first(fake_supabase, player):
    _found(player)
    row = _row(fake_supabase, player)
    row['state'].update(cash=-900.0, crunch={'week': 10, 'short': 900}, raising={'round': 'pre-seed', 'weeks_left': 3, 'size': 'standard'})
    c = S.run_card(player, 11)['startup']
    assert [a['key'] for a in c['alerts']] == ['crunch', 'raising'] and c['alerts'][0]['act'] and len(c['notes']) == 2


def test_keeping_customers_also_makes_the_product_a_bit_better():
    base = {'stage': 'fit', 'quality': 40.0, 'learning': 0}
    power = E.team_power([])
    step = {f: E.build_step(base, power, f, 1) for f in E.FOCUS}
    assert step['sell'] == step['talk'] < step['fix'] < step['build'] * .6
    early = {f: E.build_step({**base, 'stage': 'build'}, power, f, 1) for f in E.FOCUS}
    assert early['fix'] == early['sell'] < early['talk'] < early['build']


def test_learn_from_customers_says_when_its_been_a_while(fake_supabase, player):
    _found(player)
    s = _row(fake_supabase, player)['state']
    s.update(stage='fit', week=20, last_talk=14)
    c = S.run_card(player, 21)['startup']
    learn = next(o for o in c['settings'][0]['options'] if o['key'] == 'talk')
    assert learn['does'].startswith("It's been 6 weeks") and c['alerts'] == []


def test_an_old_blitz_plan_doesnt_wake_up_at_launch(fake_supabase, player):
    _found(player, mode='full')
    row = _row(fake_supabase, player)
    row['plan'] = {'focus': 'sell', 'pace': 'blitz', 'price': 'high'}
    row['state']['quality'] = 29.5
    S.settle_week(player, 11)
    row = _row(fake_supabase, player)
    assert row['stage'] == 'fit'
    assert [x['value'] for x in S.run_card(player, 12)['startup']['settings']] == ['build', 'normal', 'usual']


def test_a_plan_after_launch_is_left_alone(fake_supabase, player):
    _found(player, mode='full')
    row = _row(fake_supabase, player)
    row['plan'] = {'focus': 'sell', 'pace': 'blitz', 'price': 'high'}
    row['state'].update(stage='fit', customers=60, cash=90000)
    S.settle_week(player, 11)
    assert _row(fake_supabase, player)['plan'] == {'focus': 'sell', 'pace': 'blitz', 'price': 'high'}


def test_the_live_company_drops_a_warning_once_its_dealt_with(fake_supabase, player):
    _found(player)
    _week(fake_supabase, player, 11)
    _row(fake_supabase, player)['state'].update(cash=-900.0, crunch={'week': 10, 'short': 900})
    card, live = S.run_card(player, 11)['startup'], S.view(player)['startup']
    assert card['alerts'] == live['alerts'] and live['alerts'][0]['key'] == 'crunch' and card['week'] == live['week'] == 11
    assert S.crunch_action(player, 'money', amount=2000)['startup']['alerts'] == []


def test_serious_news_beats_rivals_and_every_reason_is_kept(fake_supabase, player):
    _found(player)
    fact = lambda k, l: {'key': k, 'label': l, 'fact': True}
    last = {'plan': {'focus': 'sell'}, 'new': 4, 'churned': 2, 'events': [], 'causes': [
        fact('new', '+4'), fact('rivals', 'rivals took some'), fact('salary', 'you skipped your salary'), fact('crunch', '3 people were let go')]}
    h = S._what_happened(_row(fake_supabase, player), last)
    assert h['also'] == '3 people were let go' and h['reasons'] == ['Rivals took some', 'You skipped your salary', '3 people were let go']


def test_the_card_names_what_you_chose(fake_supabase, player):
    _found(player)
    card = S.run_card(player, 11)
    assert card['choices'][0]['outcome'].startswith('This week you learn from customers.')
    for o in card['startup']['settings'][0]['options']:
        assert o['say'].split('.')[0] in S.apply_plan(player, {'focus': o['key']})
    row = _row(fake_supabase, player)
    row['mode'], row['state']['stage'] = 'full', 'fit'
    assert 'at a blitz pace, with prices up 20%.' in S.apply_plan(player, {'pace': 'blitz', 'price': 'high'})


def test_the_result_and_the_receipt_name_the_choice(fake_supabase, player, balance):
    _found(player)
    _week(fake_supabase, player, 11)
    cards = week_service.state(player)['deck']['cards']
    for c in cards:
        out = week_service.choose(player, c['id'], 'left')['result']
        if c['kind'] == 'startup':
            assert out['label'] == 'Learn from customers' and out['focus'] == 'talk'
    receipt = week_service.complete_week(player)['receipt']
    assert 'Learn from customers' in [c['choice'] for c in receipt['cards']]
