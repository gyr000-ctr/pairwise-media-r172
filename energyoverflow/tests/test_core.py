import math

import pytest

import energyoverflow


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


def _e():
    return energyoverflow.EnergyOverflow(10.0, 1.0, 0.5)

CASES = [
    ("spend_bool", lambda: isinstance(_e().spend(1.0), bool)),
    ("tick_value", lambda: (_e().tick(5.0), _e().value())[1] == 5.0),
    ("cap_holds", lambda: (_e().tick(1000.0), _e().value() <= 10.0)[1]),
    ("overflow_to_shield", lambda: (_e().tick(20.0), _e().shield())[1] > 0.0),
    ("overflow_ratio", lambda: (_e().tick(20.0), abs(_e().shield() - 5.0) < 1e-6)[1]),
    ("regen_total", lambda: (_e().tick(20.0), _e().regen_total())[1] == 20.0),
    ("insufficient", lambda: _e().spend(999.0) is False),
    ("spend_after_regen", lambda: (_e().tick(5.0), _e().spend(3.0))[1] is True),
    ("ledger_balance", lambda: (_e().tick(20.0), abs(_e().value() + _e().shield() / 0.5 - _e().regen_total()) < 1e-6)[2]),
    ("bad_n", lambda: (_e().tick(1.0), _raises(lambda: _e().spend(0.0)))[1]),
    ("bad_dt", lambda: (_e().tick(1.0), _raises(lambda: _e().tick(-1.0)))[1]),
    ("bad_cap", lambda: (_e().tick(1.0), _raises(lambda: energyoverflow.EnergyOverflow(0.0, 1.0, 0.5)))[1]),
    ("bad_ratio", lambda: (_e().tick(1.0), _raises(lambda: energyoverflow.EnergyOverflow(10.0, 1.0, 1.5)))[1]),
    ("nan_dt", lambda: (_e().tick(1.0), _raises(lambda: _e().tick(float('nan'))))[1]),
    ("perf_200k", lambda: _under(lambda: [(_e().tick(0.01), _e().spend(0.5) if _e().value() > 1.0 else True) for _ in range(200000)], 0.15)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
