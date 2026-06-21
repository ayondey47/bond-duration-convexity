import math

import pytest

from bondrisk import (
    Bond,
    price_from_cashflows,
    macaulay_duration,
    modified_duration,
    convexity,
    dv01,
    effective_duration,
    effective_convexity,
    estimate_price_change,
)
from bondrisk.metrics import coupon_cashflows


def test_par_bond_prices_at_face():
    # coupon == ytm  =>  price == face
    b = Bond(face=1000, coupon_rate=0.05, years=10, freq=2)
    assert b.price(0.05) == pytest.approx(1000.0, abs=1e-6)


def test_zero_coupon_duration_equals_maturity():
    # a zero-coupon bond's Macaulay duration equals its maturity
    cfs = [(10, 1000.0)]  # single payment at period 10, semiannual => 5 years
    mac = macaulay_duration(cfs, ytm=0.04, freq=2)
    assert mac == pytest.approx(5.0, abs=1e-9)


def test_modified_less_than_macaulay():
    b = Bond(1000, 0.05, 10, 2)
    mac = b.macaulay_duration(0.06)
    mod = b.modified_duration(0.06)
    assert mod < mac
    assert mod == pytest.approx(mac / (1 + 0.06 / 2), rel=1e-12)


def test_premium_when_coupon_above_yield():
    b = Bond(1000, 0.08, 10, 2)
    assert b.price(0.05) > 1000


def test_discount_when_coupon_below_yield():
    b = Bond(1000, 0.03, 10, 2)
    assert b.price(0.06) < 1000


def test_dv01_positive_and_consistent():
    b = Bond(1000, 0.05, 10, 2)
    cfs = b.cashflows
    expected = modified_duration(cfs, 0.06, 2) * b.price(0.06) * 1e-4
    assert dv01(cfs, 0.06, 2) == pytest.approx(expected, rel=1e-12)
    assert dv01(cfs, 0.06, 2) > 0


def test_convexity_positive_for_vanilla_bond():
    b = Bond(1000, 0.05, 10, 2)
    assert b.convexity(0.06) > 0


def test_effective_matches_closed_form_duration():
    cfs = Bond(1000, 0.05, 10, 2).cashflows
    eff = effective_duration(cfs, 0.06, 2, shock=1e-5)
    closed = modified_duration(cfs, 0.06, 2)
    assert eff == pytest.approx(closed, rel=1e-4)


def test_effective_matches_closed_form_convexity():
    cfs = Bond(1000, 0.05, 10, 2).cashflows
    eff = effective_convexity(cfs, 0.06, 2, shock=1e-4)
    closed = convexity(cfs, 0.06, 2)
    assert eff == pytest.approx(closed, rel=1e-2)


def test_taylor_estimate_close_to_full_reprice():
    b = Bond(1000, 0.05, 10, 2)
    cfs = b.cashflows
    p0 = b.price(0.06)
    dy = 0.005
    est = estimate_price_change(p0, modified_duration(cfs, 0.06, 2),
                                convexity(cfs, 0.06, 2), dy)
    actual = b.price(0.06 + dy) - p0
    # duration+convexity should track the true change within ~1% of the move
    assert est == pytest.approx(actual, abs=abs(actual) * 0.02 + 0.05)


def test_longer_maturity_has_higher_duration():
    short = Bond(1000, 0.05, 2, 2).modified_duration(0.05)
    long = Bond(1000, 0.05, 20, 2).modified_duration(0.05)
    assert long > short


def test_invalid_periods_rejected():
    with pytest.raises(ValueError):
        coupon_cashflows(1000, 0.05, 10.3, freq=2)


def test_invalid_yield_rejected():
    with pytest.raises(ValueError):
        price_from_cashflows([(1, 1000)], ytm=-2.5, freq=1)


def test_report_keys():
    rep = Bond(1000, 0.05, 5, 2).report(0.05)
    assert set(rep) == {"price", "macaulay_duration", "modified_duration",
                        "convexity", "dv01"}
