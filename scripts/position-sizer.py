#!/usr/bin/env python3
"""
Position Sizer — Trading OS (Robinhood Margin)
Calculates position size using Fixed Fractional sizing with three constraints:
  1. Risk-based:      (portfolio_value × risk%) / stop_distance
  2. Margin-available: can't borrow more than Robinhood shows as available
  3. Buffer-based:    keep buffer above minimum floor after entry

Robinhood's definitions (confirmed from screenshots):
  Portfolio value   = total equity (your number to use for risk %)
  Total maint req   = sum of maintenance requirements across all positions
  Buffer $          = Portfolio value − Total maint req
  Buffer %          = Buffer $ / Portfolio value
  Margin available  = additional margin you can borrow right now

When you buy a new position on margin:
  - Portfolio value stays roughly flat (stock bought = debt added)
  - Maintenance req increases by: position_value × maint_rate (typically 25%)
  - Buffer decreases by that same maint req increase
  - Margin available decreases by position_value

Usage:
  python3 scripts/position-sizer.py                  (interactive)
  python3 scripts/position-sizer.py --calc ...        (non-interactive, for Claude)

Non-interactive flags (--calc mode):
  --portfolio     Portfolio value from Robinhood
  --maint-req     Total maint req from Robinhood margin buffer screen
  --margin-avail  Margin available from Robinhood usage section
  --risk          Risk % per trade of portfolio value (default 1.0)
  --entry         Entry price
  --stop          Stop price
  --target        Target price (optional, for R:R)
  --maint-rate    Maintenance rate for new position (default 0.25 = 25%)
  --buffer-min    Minimum buffer % to maintain (default 30)
"""

import sys
import argparse

BUFFER_MIN_DEFAULT = 30.0
MAINT_RATE_DEFAULT = 0.25  # Robinhood standard stock maintenance requirement


def fixed_fractional(portfolio, risk_pct, entry, stop):
    risk_dollars = portfolio * (risk_pct / 100)
    stop_distance = abs(entry - stop)
    if stop_distance == 0:
        return None
    shares = risk_dollars / stop_distance
    position_value = shares * entry
    return {
        "shares": shares,
        "position_value": position_value,
        "risk_dollars": risk_dollars,
        "stop_distance": stop_distance,
        "pct_of_portfolio": (position_value / portfolio) * 100,
    }


def margin_available_shares(margin_avail, entry):
    """Hard ceiling: can't borrow more than Robinhood allows."""
    return margin_avail / entry


def buffer_constrained_shares(portfolio, buffer_dollars, entry,
                               maint_rate, buffer_min_pct):
    """
    Max position size that keeps buffer above floor.
    Buying X of stock increases maint req by X * maint_rate.
    Buffer decreases by X * maint_rate.
    Solve: buffer - (X * maint_rate) / portfolio >= buffer_min_pct / 100
    => X * maint_rate <= buffer - portfolio * (buffer_min_pct / 100)
    => X <= (buffer - portfolio * buffer_min_pct/100) / maint_rate
    """
    target_buffer = portfolio * (buffer_min_pct / 100)
    available_maint_headroom = buffer_dollars - target_buffer
    if available_maint_headroom <= 0:
        return 0, 0
    max_position_value = available_maint_headroom / maint_rate
    return max_position_value / entry, max_position_value


def size_and_print(portfolio, maint_req, margin_avail, risk_pct,
                   entry, stop, target=None,
                   maint_rate=MAINT_RATE_DEFAULT,
                   buffer_min=BUFFER_MIN_DEFAULT,
                   label="Fixed Fractional"):

    buffer_dollars = portfolio - maint_req
    buffer_pct = (buffer_dollars / portfolio) * 100

    result = fixed_fractional(portfolio, risk_pct, entry, stop)
    if result is None:
        print("  Error: entry and stop are the same price.")
        return

    risk_shares = result["shares"]
    stop_distance = result["stop_distance"]

    avail_shares = margin_available_shares(margin_avail, entry)
    buf_shares, buf_max_value = buffer_constrained_shares(
        portfolio, buffer_dollars, entry, maint_rate, buffer_min
    )

    # Three constraints — take the most conservative
    constraints = {
        "risk-based":       risk_shares,
        "margin available": avail_shares,
        "buffer floor":     buf_shares,
    }
    final_shares = min(constraints.values())
    binding = min(constraints, key=constraints.get)
    final_value = final_shares * entry
    final_risk = final_shares * stop_distance

    # Project new buffer after entry
    new_maint_req = maint_req + (final_value * maint_rate)
    new_buffer_dollars = portfolio - new_maint_req
    new_buffer_pct = (new_buffer_dollars / portfolio) * 100
    new_margin_avail = margin_avail - final_value

    print(f"\n  {'─' * 50}")
    print(f"  {label}")
    print(f"  {'─' * 50}")
    print(f"  Portfolio value:      ${portfolio:>10,.2f}")
    print(f"  Total maint req:      ${maint_req:>10,.2f}")
    print(f"  Buffer now:           ${buffer_dollars:>10,.2f}  ({buffer_pct:.1f}%)")
    print(f"  Margin available:     ${margin_avail:>10,.2f}")
    print(f"  {'─' * 50}")
    print(f"  Entry:                ${entry:.2f}  |  Stop: ${stop:.2f}  (dist: ${stop_distance:.2f})")
    print(f"  {'─' * 50}")
    print(f"  Constraint 1 — Risk:         {risk_shares:>6.0f} shares")
    print(f"  Constraint 2 — Margin avail: {avail_shares:>6.0f} shares  (${margin_avail:,.0f} / ${entry:.2f})")
    print(f"  Constraint 3 — Buffer floor: {buf_shares:>6.0f} shares  (keep buffer ≥{buffer_min:.0f}%)")
    print(f"  {'─' * 50}")
    print(f"  ► RECOMMENDED: {final_shares:.0f} shares  (binding: {binding})")
    print(f"    Position value:   ${final_value:>8,.0f}")
    print(f"    $ at risk:        ${final_risk:>8,.0f}  ({final_risk/portfolio*100:.2f}% of portfolio)")
    print(f"    Buffer after:      {new_buffer_pct:.1f}%  (was {buffer_pct:.1f}%)")
    print(f"    Margin avail after: ${new_margin_avail:>7,.2f}")

    # Warnings
    if new_buffer_pct < buffer_min:
        print(f"\n  ⚠ BUFFER WARNING: Drops to {new_buffer_pct:.1f}% — below {buffer_min:.0f}% floor.")
    if new_margin_avail < 0:
        print(f"\n  ⚠ MARGIN WARNING: Exceeds available margin by ${abs(new_margin_avail):,.0f}.")
    if final_value / portfolio > 0.25:
        print(f"\n  ⚠ CONCENTRATION: {final_value/portfolio*100:.1f}% of portfolio in one position.")

    if target:
        reward = abs(target - entry)
        rr = reward / stop_distance if stop_distance > 0 else 0
        target_pnl = final_shares * reward
        print(f"\n  R:R ratio:          1:{rr:.2f}")
        print(f"  $ at target ({target:.2f}): ${target_pnl:,.0f}")

    print()
    return final_shares


def get_float(prompt, default=None):
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        try:
            return float(raw)
        except ValueError:
            print("  Please enter a number.")


def interactive():
    print("\n╔══════════════════════════════════════════════════╗")
    print("║          Position Sizer (Robinhood)         ║")
    print("╚══════════════════════════════════════════════════╝")
    print("  Pull these from Robinhood → Margin Buffer screen\n")

    portfolio   = get_float("Portfolio value ($) [35357]: ", default=35357)
    maint_req   = get_float("Total maint req ($) [16103]: ", default=16103)
    margin_avail = get_float("Margin available ($) [4137]: ", default=4137)
    buffer_pct  = (portfolio - maint_req) / portfolio * 100
    print(f"  → Current buffer: {buffer_pct:.1f}%")

    buffer_min  = get_float(f"Min buffer to maintain (%) [{BUFFER_MIN_DEFAULT}]: ", default=BUFFER_MIN_DEFAULT)
    risk_pct    = get_float("Risk per trade (% of portfolio) [1.0]: ", default=1.0)
    maint_rate  = get_float("Maintenance rate for new position (%) [25]: ", default=25) / 100

    print("\n  --- Trade Setup ---")
    entry = get_float("Entry price: ")

    print("\n  Choose sizing method:")
    print("  1 — Fixed Fractional (you know your stop level)")
    print("  2 — ATR-Based (derive stop from volatility)")
    method_choice = input("  Method [1]: ").strip() or "1"

    stop = None
    label = "Fixed Fractional"

    if method_choice == "1":
        stop = get_float("Stop price (daily close invalidation): ")
    elif method_choice == "2":
        atr = get_float("ATR value (from your chart): ")
        mult = get_float("ATR multiplier [1.5]: ", default=1.5)
        stop = entry - (atr * mult)
        label = f"ATR-Based ({mult}× ATR = ${atr*mult:.2f} stop dist)"
        print(f"  Derived stop: ${stop:.2f}")
        print("  ⚠ Confirm this is at a structurally valid level.")

    target = None
    if input("\n  Calculate R:R to a target? (y/n) [n]: ").strip().lower() == "y":
        target = get_float("Target price: ")

    size_and_print(portfolio, maint_req, margin_avail, risk_pct,
                   entry, stop, target, maint_rate, buffer_min, label)


def non_interactive(args):
    stop = args.stop
    label = "Fixed Fractional"
    if args.atr:
        stop = args.entry - (args.atr * 1.5)
        label = "ATR-Based (1.5× ATR)"

    size_and_print(
        portfolio=args.portfolio,
        maint_req=args.maint_req,
        margin_avail=args.margin_avail,
        risk_pct=args.risk,
        entry=args.entry,
        stop=stop,
        target=args.target,
        maint_rate=args.maint_rate,
        buffer_min=args.buffer_min,
        label=label,
    )


def main():
    if "--calc" in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument("--calc", action="store_true")
        parser.add_argument("--portfolio",    type=float, default=35357)
        parser.add_argument("--maint-req",    type=float, default=16103, dest="maint_req")
        parser.add_argument("--margin-avail", type=float, default=4137,  dest="margin_avail")
        parser.add_argument("--risk",         type=float, default=1.0)
        parser.add_argument("--entry",        type=float, required=True)
        parser.add_argument("--stop",         type=float)
        parser.add_argument("--target",       type=float)
        parser.add_argument("--atr",          type=float)
        parser.add_argument("--maint-rate",   type=float, default=0.25,  dest="maint_rate")
        parser.add_argument("--buffer-min",   type=float, default=BUFFER_MIN_DEFAULT, dest="buffer_min")
        args = parser.parse_args()
        non_interactive(args)
    else:
        interactive()


if __name__ == "__main__":
    main()
