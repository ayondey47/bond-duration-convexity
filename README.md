# bond-duration-convexity

![tests](https://github.com/ayondey47/bond-duration-convexity/actions/workflows/tests.yml/badge.svg)

Fixed-income price-sensitivity metrics for option-free coupon bonds: **Macaulay
duration, modified duration, convexity, DV01**, and a second-order Taylor
estimate of the price change for a yield move. Pure Python standard library.

## Formulas

With per-period yield `y = ytm / freq` and periods `t = 1..n`:

```
Price       = Σ  CF_t / (1 + y)^t
Macaulay D  = (1/P) · Σ (t/freq) · CF_t / (1 + y)^t
Modified D  = Macaulay D / (1 + y)
Convexity   = (1/P) · Σ t(t+1) · CF_t / (1 + y)^(t+2) / freq²
DV01        = Modified D · P · 1e-4
ΔP/P       ≈ −ModD · Δy + ½ · Convexity · Δy²
```

`effective_duration` and `effective_convexity` reprice the bond under symmetric
yield shocks, so they work for any cashflow stream — not just level coupons.

## Usage

```bash
python cli.py --face 1000 --coupon 0.05 --years 10 --ytm 0.06 --shift 0.01
```

```python
from bondrisk import Bond

b = Bond(face=1000, coupon_rate=0.05, years=10, freq=2)
b.price(0.06)               # full price at a 6% yield
b.modified_duration(0.06)   # % price change per 1.0 change in yield
b.convexity(0.06)
b.dv01(0.06)                # dollar change per 1bp
```

## Sanity checks baked into the tests

- A par bond (coupon = yield) prices at face.
- A zero-coupon bond's Macaulay duration equals its maturity.
- Modified duration < Macaulay duration.
- Effective (repriced) duration/convexity match the closed-form values.
- The duration+convexity Taylor estimate tracks a full reprice within ~2%.

## Tests

```bash
python -m pytest -q
```

## License

MIT © Ayon Dey
