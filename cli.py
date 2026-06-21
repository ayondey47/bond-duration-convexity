#!/usr/bin/env python3
"""Compute bond duration, convexity, DV01 and a price-change estimate.

Examples:
    python cli.py --face 1000 --coupon 0.05 --years 10 --ytm 0.06
    python cli.py --face 1000 --coupon 0.05 --years 10 --ytm 0.06 --shift 0.01 --json
"""
import argparse
import json

from bondrisk import Bond, estimate_price_change


def main(argv=None):
    p = argparse.ArgumentParser(description="Bond duration / convexity / DV01.")
    p.add_argument("--face", type=float, default=1000.0, help="face value")
    p.add_argument("--coupon", type=float, required=True,
                   help="annual coupon rate, e.g. 0.05")
    p.add_argument("--years", type=float, required=True, help="years to maturity")
    p.add_argument("--ytm", type=float, required=True,
                   help="annual yield to maturity, e.g. 0.06")
    p.add_argument("--freq", type=int, default=2, help="coupons per year (default 2)")
    p.add_argument("--shift", type=float, default=None,
                   help="yield shift to estimate price change for, e.g. 0.01")
    p.add_argument("--json", action="store_true", help="emit JSON")
    args = p.parse_args(argv)

    bond = Bond(args.face, args.coupon, args.years, args.freq)
    rep = bond.report(args.ytm)

    if args.shift is not None:
        rep["yield_shift"] = args.shift
        rep["estimated_price_change"] = round(estimate_price_change(
            rep["price"], rep["modified_duration"], rep["convexity"],
            args.shift), 6)
        rep["repriced"] = round(bond.price(args.ytm + args.shift), 6)

    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        for k, v in rep.items():
            print(f"{k:>24}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
