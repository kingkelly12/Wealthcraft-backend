"""Shared loading of big catalogs, and reads of more than 1,000 rows (app/utils/perf.py)."""
import threading
import time

import pytest

from app.utils import perf
from app.utils.perf import cached, every_row, parallel


@pytest.fixture
def cache(monkeypatch):
    monkeypatch.setenv('CATALOG_CACHE_SECONDS', '300')
    perf.clear_cache()
    yield
    perf.clear_cache()


def _expire(name, ago=1):
    client, _, value = perf._cache[name]
    perf._cache[name] = (client, time.monotonic() - ago, value)


def _until(check, seconds=5):
    end = time.monotonic() + seconds
    while not check() and time.monotonic() < end:
        time.sleep(.01)
    assert check()


def test_many_at_once_load_a_catalog_once(cache):
    # More of them than either pool has workers, all waiting inside a pool: the load still gets through.
    loads = []

    def load():
        loads.append(1)
        return parallel(*[lambda: time.sleep(.05) or 'x' for _ in range(4)])

    def ask():
        return cached('t', load)
    out, crowd = [], [threading.Thread(target=lambda: out.extend(parallel(*[lambda: parallel(ask, ask, ask)] * 4)), daemon=True) for _ in range(12)]
    for t in crowd:
        t.start()
    for t in crowd:
        t.join(10)
    assert len(out) == 48 and all(o == [['x'] * 4] * 3 for o in out) and len(loads) == 1


def test_a_catalog_loads_side_by_side_however_deep_it_was_asked_for(cache):
    def load():
        return parallel(*[lambda: time.sleep(.2) for _ in range(5)])

    def deep():
        return parallel(lambda: cached('t', load), lambda: None)
    t = time.perf_counter()
    parallel(deep, lambda: None)
    assert time.perf_counter() - t < .6   # one after another: 1 second


def test_the_old_copy_is_used_while_a_new_one_loads(cache):
    go, loads = threading.Event(), []

    def load():
        loads.append(1)
        assert len(loads) == 1 or go.wait(5)
        return len(loads)

    def ask():
        return cached('t', load, stale=60)
    assert ask() == 1
    _expire('t')
    assert [ask() for _ in range(5)] == [1] * 5   # nobody waits, and one refresh is under way
    _until(lambda: len(loads) == 2)
    go.set()
    _until(lambda: ask() == 2)
    assert len(loads) == 2
    _expire('t', ago=61)                          # too old to use: this one waits for the new copy
    assert ask() == 3


def test_a_refresh_that_fails_keeps_the_old_copy_and_is_tried_again(cache):
    loads = []

    def load():
        loads.append(1)
        if len(loads) == 2:
            raise RuntimeError('db blip')
        return len(loads)

    def ask():
        return cached('t', load, stale=60)
    assert ask() == 1
    _expire('t')
    assert ask() == 1
    _until(lambda: ask() == 3)


def test_a_first_load_that_fails_does_not_block_the_next(cache):
    def broken():
        raise RuntimeError('db blip')
    with pytest.raises(RuntimeError):
        cached('t', broken)
    assert cached('t', lambda: 'ok') == 'ok'


@pytest.mark.parametrize('n', [0, 1, 999, 1000, 1001, 4000, 4300])
def test_every_row_reads_past_a_thousand(fake_supabase, n):
    fake_supabase.rows('big').extend({'id': f'{i:05}'} for i in range(n))
    fake_supabase.rows('small').append({'id': 'a'})
    big, small = every_row(lambda: fake_supabase.table('big').select('*').order('id'),
                           lambda: fake_supabase.table('small').select('*').order('id'))
    assert [r['id'] for r in big] == [f'{i:05}' for i in range(n)] and small == [{'id': 'a'}]
    assert len(every_row(lambda: fake_supabase.table('big').select('*').order('id'), pages=3)) == n
