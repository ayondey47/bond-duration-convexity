"""Fixed-income price-sensitivity metrics for option-free coupon bonds.

All formulas use a per-period yield ``y = ytm / freq`` and period indices
``t = 1..n``. Durations and convexity are returned in *years*.

    Price        = sum_t  CF_t / (1 + y)^t
    Macaulay D   = (1/P) * sum_t  (t/freq) * CF_t / (1 + y)^t
    Modified D   = Macaulay D / (1 + y)
    Convexity    = (1/P) * sum_t  t(t+1) * CF_t / (1 + y)^(t+2) / freq^2
    DV01         = Modified D * P * 1e-4
    dP/P         ~= -ModD * dy + 0.5 * Convexity * dy^2

Effective duration/convexity reprice the bond under symmetric yield shocks and
work for any cashflow stream. Pure standard library.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Sequence, Tuple

# A cashflow is (period_index, amount) with period_index starting at 1.
CashFlow = Tuple[int, float]


def coupon_cashflows(face: float, coupon_rate: float, years: float,
                     freq: int = 2) -> List[CashFlow]:
    """Build (period, amount) cashflows for a level-coupon bond.

    Coupon per period = face * coupon_rate / freq; face is repaid with the final
    coupon. ``years * freq`` must be a whole number of periods.
    """
    if freq <= 0:
        raise ValueError("freq must be positive")
    n_float = years * freq
    n = round(n_float)
    if abs(n_float - n) > 1e-9 or n <= 0:
        raise ValueError("years * freq must be a positive whole number of periods")
    coupon = face * coupon_rate / freq
    flows = [(t, coupon) for t in range(1, n + 1)]
    flows[-1] = (n, coupon + face)
    return flows


def price_from_cashflows(cashflows: Sequence[CashFlow], ytm: float,
                         freq: int = 2) -> float:
    """Present value of cashflows at annual yield ``ytm`` compounded ``freq``/yr."""
    y = ytm / freq
    if y <= -1:
        raise ValueError("per-period yield must exceed -100%")
    return sum(cf / (1 + y) ** t for t, cf in cashflows)


def macaulay_duration(cashflows: Sequence[CashFlow], ytm: float,
                      freq: int = 2) -> float:
    y = ytm / freq
    price = price_from_cashflows(cashflows, ytm, freq)
    weighted = sum((t / freq) * cf / (1 + y) ** t for t, cf in cashflows)
    return weighted / price


def modified_duration(cashflows: Sequence[CashFlow], ytm: float,
                      freq: int = 2) -> float:
    y = ytm / freq
    return macaulay_duration(cashflows, ytm, freq) / (1 + y)


def convexity(cashflows: Sequence[CashFlow], ytm: float, freq: int = 2) -> float:
    y = ytm / freq
    price = price_from_cashflows(cashflows, ytm, freq)
    acc = sum(t * (t + 1) * cf / (1 + y) ** (t + 2) for t, cf in cashflows)
    return acc / (price * freq ** 2)


def dv01(cashflows: Sequence[CashFlow], ytm: float, freq: int = 2) -> float:
    """Dollar value of a 1 basis-point yield move (always reported positive)."""
    price = price_from_cashflows(cashflows, ytm, freq)
    return modified_duration(cashflows, ytm, freq) * price * 1e-4


def effective_duration(cashflows: Sequence[CashFlow], ytm: float,
                       freq: int = 2, shock: float = 1e-4) -> float:
    """(P- - P+) / (2 * P0 * shock) using symmetric repricing."""
    p0 = price_from_cashflows(cashflows, ytm, freq)
    p_up = price_from_cashflows(cashflows, ytm + shock, freq)
    p_dn = price_from_cashflows(cashflows, ytm - shock, freq)
    return (p_dn - p_up) / (2 * p0 * shock)


def effective_convexity(cashflows: Sequence[CashFlow], ytm: float,
                        freq: int = 2, shock: float = 1e-4) -> float:
    """(P- + P+ - 2 P0) / (P0 * shock^2) using symmetric repricing."""
    p0 = price_from_cashflows(cashflows, ytm, freq)
    p_up = price_from_cashflows(cashflows, ytm + shock, freq)
    p_dn = price_from_cashflows(cashflows, ytm - shock, freq)
    return (p_dn + p_up - 2 * p0) / (p0 * shock ** 2)


def estimate_price_change(price: float, mod_dur: float, conv: float,
                          dy: float) -> float:
    """Second-order Taylor estimate of the dollar price change for a yield move."""
    return price * (-mod_dur * dy + 0.5 * conv * dy ** 2)


@dataclass(frozen=True)
class Bond:
    """A level-coupon, option-free bond priced off a flat yield."""

    face: float
    coupon_rate: float
    years: float
    freq: int = 2

    @property
    def cashflows(self) -> List[CashFlow]:
        return coupon_cashflows(self.face, self.coupon_rate, self.years, self.freq)

    def price(self, ytm: float) -> float:
        return price_from_cashflows(self.cashflows, ytm, self.freq)

    def macaulay_duration(self, ytm: float) -> float:
        return macaulay_duration(self.cashflows, ytm, self.freq)

    def modified_duration(self, ytm: float) -> float:
        return modified_duration(self.cashflows, ytm, self.freq)

    def convexity(self, ytm: float) -> float:
        return convexity(self.cashflows, ytm, self.freq)

    def dv01(self, ytm: float) -> float:
        return dv01(self.cashflows, ytm, self.freq)

    def report(self, ytm: float) -> dict:
        return {
            "price": round(self.price(ytm), 6),
            "macaulay_duration": round(self.macaulay_duration(ytm), 6),
            "modified_duration": round(self.modified_duration(ytm), 6),
            "convexity": round(self.convexity(ytm), 6),
            "dv01": round(self.dv01(ytm), 6),
        }
