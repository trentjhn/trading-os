#!/usr/bin/env python3
"""
Trading Calculator — Trading OS
Offloads all arithmetic from the LLM to Python.
Call this instead of letting the agent compute trading math in long-context sessions.

Usage:
  python3 scripts/calc.py <command> [flags]
  python3 scripts/calc.py --help
  python3 scripts/calc.py <command> --help

Commands:
  rr          R:R ratio from entry/stop/target
  r-mult      R multiple from actual outcome
  week-r      Sum R multiples from journal for a week
  pct-dist    % distance between price and level
  move        % move from price A to price B
  pnl         Unrealized P&L for a position
  exposure    Portfolio exposure across positions
  drawdown    Drawdown % and $ from peak equity
  avg-cost    Weighted average cost after adding to position
  risk        $ at risk for given shares/entry/stop
  spot        ETF to underlying spot price conversion
  levels      Price relative to multiple temporal levels
"""

import argparse
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

W = 52
SEP = "─" * W


def sep():
    print(f"\n  {SEP}")


def line():
    print(f"  {SEP}")


# ── rr ────────────────────────────────────────────────────────────────────────

def cmd_rr(args):
    entry, stop, target = args.entry, args.stop, args.target
    direction = "Long" if entry > stop else "Short"
    stop_dist = abs(entry - stop)
    reward = abs(target - entry)
    rr = reward / stop_dist if stop_dist else 0
    stop_pct = stop_dist / entry * 100
    reward_pct = reward / entry * 100

    sep()
    print(f"  R:R Calculator — {direction}")
    line()
    print(f"  Entry:        ${entry:.2f}")
    print(f"  Stop:         ${stop:.2f}   (${stop_dist:.2f} away / {stop_pct:.1f}%)")
    print(f"  Target:       ${target:.2f}   (${reward:.2f} away / {reward_pct:.1f}%)")
    line()
    print(f"  ► R:R         1:{rr:.2f}")
    if rr < 1.5:
        print(f"  ⚠ R:R below 1.5 — marginal setup")
    elif rr >= 3.0:
        print(f"  ★ Strong R:R")
    print()


# ── r-mult ────────────────────────────────────────────────────────────────────

def cmd_r_mult(args):
    entry, stop, exit_price = args.entry, args.stop, args.exit
    long = entry > stop
    stop_dist = abs(entry - stop)
    pnl_per_share = (exit_price - entry) if long else (entry - exit_price)
    r_mult = pnl_per_share / stop_dist if stop_dist else 0
    outcome = "Win" if r_mult > 0 else "Loss" if r_mult < 0 else "Scratch"

    sep()
    print(f"  R Multiple — {'Long' if long else 'Short'}")
    line()
    print(f"  Entry:        ${entry:.2f}")
    print(f"  Stop:         ${stop:.2f}   (1R = ${stop_dist:.2f})")
    print(f"  Exit:         ${exit_price:.2f}")
    line()
    print(f"  ► R multiple: {r_mult:+.2f}R   ({outcome})")
    print()


# ── week-r ────────────────────────────────────────────────────────────────────

def cmd_week_r(args):
    journal_dir = Path(args.journal_dir)
    week_start = datetime.strptime(args.week, "%Y-%m-%d")
    week_end = week_start + timedelta(days=6)

    files = []
    for f in journal_dir.glob("*.md"):
        if f.name in ("INDEX.md", "template.md"):
            continue
        parts = f.stem.split("-")
        try:
            file_date = datetime.strptime("-".join(parts[:3]), "%Y-%m-%d")
            if week_start <= file_date <= week_end:
                files.append((file_date, f))
        except (ValueError, IndexError):
            continue
    files.sort()

    sep()
    print(f"  Week R — {args.week}")
    line()

    if not files:
        print(f"  No journal entries found for week of {args.week}")
        print()
        return

    total_r = 0.0
    rows = []
    for date, f in files:
        text = f.read_text()
        m = re.search(r"\*\*R multiple:\*\*\s*([^\n]+)", text)
        r_str = m.group(1).strip() if m else None
        r_val = None
        if r_str and r_str not in ("—", ""):
            num = re.search(r"([+-]?\d+\.?\d*)", r_str)
            if num:
                r_val = float(num.group(1))
        sym_m = re.search(r"^# \d{4}-\d{2}-\d{2} \| ([A-Z/]+)", text, re.MULTILINE)
        symbol = sym_m.group(1) if sym_m else f.stem
        res_m = re.search(r"\*\*Result:\*\*\s*([^\n]+)", text)
        result = res_m.group(1).strip() if res_m else "?"
        if r_val is not None:
            total_r += r_val
        rows.append((date.strftime("%Y-%m-%d"), symbol, result, r_val))

    for d, sym, res, r in rows:
        r_disp = f"{r:+.2f}R" if r is not None else "(open/missing)"
        print(f"  {d}  {sym:<8}  {res:<22}  {r_disp}")

    line()
    closed = [r for _, _, _, r in rows if r is not None]
    wins = len([r for r in closed if r > 0])
    losses = len([r for r in closed if r < 0])
    print(f"  ► Week R total:  {total_r:+.2f}R")
    print(f"     {len(closed)} closed  |  {wins}W {losses}L  |  avg {total_r/len(closed):+.2f}R per trade" if closed else "")
    print()


# ── pct-dist ──────────────────────────────────────────────────────────────────

def cmd_pct_dist(args):
    price, level = args.price, args.level
    dist_dollar = price - level
    dist_pct = dist_dollar / level * 100
    direction = "above" if dist_dollar >= 0 else "below"
    label = args.label or "level"

    sep()
    print(f"  % Distance — price vs {label}")
    line()
    print(f"  Price:        ${price:.2f}")
    print(f"  Level:        ${level:.2f}   ({label})")
    line()
    print(f"  ► {abs(dist_pct):.2f}% {direction}   |   ${abs(dist_dollar):.2f}")
    if abs(dist_pct) < 1.0:
        print(f"  ⚠ Within 1% — effectively at level")
    elif abs(dist_pct) < 3.0:
        print(f"  ⚠ Within 3% — approaching")
    print()


# ── move ──────────────────────────────────────────────────────────────────────

def cmd_move(args):
    a, b = args.from_price, args.to_price
    change = b - a
    pct = change / a * 100
    arrow = "▲" if change >= 0 else "▼"

    sep()
    print(f"  Price Move")
    line()
    print(f"  From:         ${a:.2f}")
    print(f"  To:           ${b:.2f}")
    line()
    print(f"  ► {arrow} ${abs(change):.2f}   ({pct:+.2f}%)")
    print()


# ── pnl ───────────────────────────────────────────────────────────────────────

def cmd_pnl(args):
    shares, avg, current = args.shares, args.avg, args.current
    pnl = (current - avg) * shares
    pnl_pct = (current - avg) / avg * 100
    cost_basis = avg * shares
    position_value = current * shares

    sep()
    print(f"  Unrealized P&L")
    line()
    print(f"  Shares:       {shares:,.0f}")
    print(f"  Avg cost:     ${avg:.2f}   (basis: ${cost_basis:,.2f})")
    print(f"  Current:      ${current:.2f}   (value: ${position_value:,.2f})")
    line()
    sign = "+" if pnl >= 0 else ""
    print(f"  ► P&L:  {sign}${pnl:,.2f}   ({pnl_pct:+.2f}%)")
    print()


# ── exposure ──────────────────────────────────────────────────────────────────

def cmd_exposure(args):
    portfolio = args.portfolio
    positions = []
    for item in args.positions.split(","):
        item = item.strip()
        if ":" in item:
            sym, val = item.rsplit(":", 1)
            positions.append((sym.strip().upper(), float(val.strip())))

    sep()
    print(f"  Portfolio Exposure   (portfolio: ${portfolio:,.2f})")
    line()

    total_exposure = sum(v for _, v in positions)
    for sym, val in positions:
        pct = val / portfolio * 100
        bar = "█" * max(1, int(pct / 2))
        print(f"  {sym:<8}  ${val:>10,.2f}   {pct:>5.1f}%  {bar}")

    line()
    total_pct = total_exposure / portfolio * 100
    print(f"  {'TOTAL':<8}  ${total_exposure:>10,.2f}   {total_pct:>5.1f}%")
    if total_pct > 100:
        print(f"  ⚠ Fully margined ({total_pct:.1f}% of portfolio deployed)")
    print()


# ── drawdown ──────────────────────────────────────────────────────────────────

def cmd_drawdown(args):
    peak, current = args.peak, args.current
    dd_dollar = peak - current
    dd_pct = dd_dollar / peak * 100
    recovery_pct = (peak / current - 1) * 100 if current > 0 else float("inf")

    sep()
    print(f"  Drawdown from Peak")
    line()
    print(f"  Peak:         ${peak:,.2f}")
    print(f"  Current:      ${current:,.2f}")
    line()
    print(f"  ► Drawdown:   -${dd_dollar:,.2f}   (-{dd_pct:.2f}%)")
    print(f"  ► To recover: +{recovery_pct:.2f}% needed to reach new high")
    if dd_pct >= 10:
        print(f"  ⚠ >10% drawdown — review risk/position sizing")
    print()


# ── avg-cost ──────────────────────────────────────────────────────────────────

def cmd_avg_cost(args):
    """Weighted average cost after adding to an existing position."""
    s1, p1, s2, p2 = args.shares1, args.price1, args.shares2, args.price2
    total_shares = s1 + s2
    total_basis = (s1 * p1) + (s2 * p2)
    new_avg = total_basis / total_shares
    change = new_avg - p1
    change_pct = change / p1 * 100
    direction = "averaging DOWN" if p2 < p1 else "averaging UP" if p2 > p1 else "same price"

    sep()
    print(f"  Avg Cost — {direction}")
    line()
    print(f"  Existing:     {s1:,.0f} shares @ ${p1:.2f}   (basis: ${s1*p1:,.2f})")
    print(f"  Adding:       {s2:,.0f} shares @ ${p2:.2f}   (basis: ${s2*p2:,.2f})")
    line()
    print(f"  ► New avg:    ${new_avg:.2f}   ({change:+.2f} / {change_pct:+.2f}% vs old avg)")
    print(f"  ► Total:      {total_shares:,.0f} shares   value: ${total_basis:,.2f}")
    print()


# ── risk ──────────────────────────────────────────────────────────────────────

def cmd_risk(args):
    shares, entry, stop = args.shares, args.entry, args.stop
    stop_dist = abs(entry - stop)
    risk_dollar = shares * stop_dist
    risk_pct = (risk_dollar / args.portfolio * 100) if args.portfolio else None

    sep()
    print(f"  $ at Risk")
    line()
    print(f"  Shares:       {shares:,.0f}")
    print(f"  Entry:        ${entry:.2f}")
    print(f"  Stop:         ${stop:.2f}   (dist: ${stop_dist:.2f})")
    line()
    print(f"  ► $ at risk:  ${risk_dollar:,.2f}")
    if risk_pct is not None:
        print(f"  ► % of portfolio:  {risk_pct:.2f}%")
        if risk_pct > 2.0:
            print(f"  ⚠ Exceeds 2% risk threshold")
    print()


# ── spot ──────────────────────────────────────────────────────────────────────

def cmd_spot(args):
    CONVERSIONS = {
        "GLD":  ("Gold spot ($/oz)",    1 / 0.0963),
        "SLV":  ("Silver spot ($/oz)",  1 / 0.9315),
        "GDX":  ("Gold miners ETF — tracks miners, not spot gold", None),
        "USO":  ("WTI Oil ETF — no fixed conversion ratio",        None),
        "CORN": ("Corn ETF — tracks corn futures, not spot",       None),
        "SOYB": ("Soybean ETF — tracks soybean futures",           None),
        "WEAT": ("Wheat ETF — tracks wheat futures",               None),
    }
    ticker = args.ticker.upper()
    price = args.price

    sep()
    print(f"  Spot Conversion — {ticker}")
    line()
    print(f"  ETF price:    ${price:.2f}")

    if ticker in CONVERSIONS:
        label, factor = CONVERSIONS[ticker]
        if factor:
            spot = price * factor
            divisor = 1 / factor
            print(f"  ► {label}:  ${spot:.2f}")
            print(f"     (formula: ${price:.2f} ÷ {divisor:.4f})")
        else:
            print(f"  ► {label}")
            print(f"     No direct spot conversion available.")
    else:
        print(f"  ⚠ No conversion registered for {ticker}.")
        print(f"     Add to CONVERSIONS dict in scripts/calc.py if needed.")
    print()


# ── levels ────────────────────────────────────────────────────────────────────

def cmd_levels(args):
    price = args.price
    sep()
    print(f"  Price vs Temporal Levels   (current: ${price:.2f})")
    line()

    parsed = []
    for item in args.level:
        if ":" in item:
            name, val_str = item.rsplit(":", 1)
            try:
                level = float(val_str.strip())
                parsed.append((name.strip(), level))
            except ValueError:
                print(f"  ⚠ Could not parse level: {item}")

    # Sort by level value for easy reading
    parsed.sort(key=lambda x: x[1], reverse=True)

    for name, level in parsed:
        dist = price - level
        pct = dist / level * 100
        direction = "ABOVE" if dist >= 0 else "BELOW"
        flag = "⚠ " if abs(pct) < 1.5 else "  "
        acting = "resistance" if price < level else "support" if price > level else "at"
        print(f"  {flag}{name:<22} ${level:>8.2f}   {direction} by {abs(pct):.2f}%  (${abs(dist):.2f})")

    print()


# ── argument parser ───────────────────────────────────────────────────────────

def build_parser():
    parser = argparse.ArgumentParser(
        prog="calc.py",
        description="Trading calculator — offloads math from LLM to Python",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  python3 scripts/calc.py rr --entry 19.50 --stop 18.80 --target 22.00
  python3 scripts/calc.py r-mult --entry 19.50 --stop 18.80 --exit 21.20
  python3 scripts/calc.py week-r --week 2026-03-17
  python3 scripts/calc.py pct-dist --price 19.50 --level 20.00 --label "Y-Open"
  python3 scripts/calc.py move --from 19.50 --to 22.00
  python3 scripts/calc.py pnl --shares 3000 --avg 3.69 --current 4.20
  python3 scripts/calc.py exposure --portfolio 35000 --positions "LAC:57000,CORN:24090"
  python3 scripts/calc.py drawdown --peak 40000 --current 35000
  python3 scripts/calc.py avg-cost --shares1 1000 --price1 19.50 --shares2 500 --price2 18.80
  python3 scripts/calc.py risk --shares 3000 --entry 3.69 --stop 3.40 --portfolio 35000
  python3 scripts/calc.py spot --ticker GLD --price 185.50
  python3 scripts/calc.py levels --price 19.50 --level "Y-Open:18.20" --level "Q-Open:20.10" --level "W-Open:19.80"
        """
    )
    sub = parser.add_subparsers(dest="command")

    # rr
    p = sub.add_parser("rr", help="R:R ratio from entry/stop/target")
    p.add_argument("--entry",  type=float, required=True)
    p.add_argument("--stop",   type=float, required=True)
    p.add_argument("--target", type=float, required=True)

    # r-mult
    p = sub.add_parser("r-mult", help="R multiple from actual outcome")
    p.add_argument("--entry", type=float, required=True)
    p.add_argument("--stop",  type=float, required=True)
    p.add_argument("--exit",  type=float, required=True)

    # week-r
    p = sub.add_parser("week-r", help="Sum R multiples from journal for a week")
    p.add_argument("--week",        required=True, help="Week start YYYY-MM-DD")
    p.add_argument("--journal-dir", default="journal")

    # pct-dist
    p = sub.add_parser("pct-dist", help="% distance between price and level")
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--level", type=float, required=True)
    p.add_argument("--label", default=None, help="Level name (e.g. Y-Open)")

    # move
    p = sub.add_parser("move", help="% move from price A to price B")
    p.add_argument("--from", type=float, required=True, dest="from_price")
    p.add_argument("--to",   type=float, required=True, dest="to_price")

    # pnl
    p = sub.add_parser("pnl", help="Unrealized P&L for a position")
    p.add_argument("--shares",  type=float, required=True)
    p.add_argument("--avg",     type=float, required=True)
    p.add_argument("--current", type=float, required=True)

    # exposure
    p = sub.add_parser("exposure", help="Portfolio exposure across positions")
    p.add_argument("--portfolio", type=float, required=True)
    p.add_argument("--positions", required=True,
                   help="Comma-separated SYM:VALUE pairs e.g. LAC:57000,CORN:24090")

    # drawdown
    p = sub.add_parser("drawdown", help="Drawdown % and $ from peak equity")
    p.add_argument("--peak",    type=float, required=True)
    p.add_argument("--current", type=float, required=True)

    # avg-cost
    p = sub.add_parser("avg-cost", help="Weighted avg cost after adding to position")
    p.add_argument("--shares1", type=float, required=True, help="Existing shares held")
    p.add_argument("--price1",  type=float, required=True, help="Existing avg cost/share")
    p.add_argument("--shares2", type=float, required=True, help="Shares being added")
    p.add_argument("--price2",  type=float, required=True, help="Price of new lot")

    # risk
    p = sub.add_parser("risk", help="$ at risk for given shares/entry/stop")
    p.add_argument("--shares",    type=float, required=True)
    p.add_argument("--entry",     type=float, required=True)
    p.add_argument("--stop",      type=float, required=True)
    p.add_argument("--portfolio", type=float, default=None,
                   help="Portfolio value — enables % at risk output")

    # spot
    p = sub.add_parser("spot", help="ETF to underlying spot conversion")
    p.add_argument("--ticker", required=True, help="ETF ticker: GLD, SLV, GDX, USO, CORN, SOYB, WEAT")
    p.add_argument("--price",  type=float, required=True, help="ETF price")

    # levels
    p = sub.add_parser("levels", help="Price relative to multiple temporal levels")
    p.add_argument("--price", type=float, required=True, help="Current price")
    p.add_argument("--level", action="append", required=True, metavar="NAME:PRICE",
                   help="Repeat for each level: --level Y-Open:18.20 --level Q-Open:20.10")

    return parser


COMMANDS = {
    "rr":        cmd_rr,
    "r-mult":    cmd_r_mult,
    "week-r":    cmd_week_r,
    "pct-dist":  cmd_pct_dist,
    "move":      cmd_move,
    "pnl":       cmd_pnl,
    "exposure":  cmd_exposure,
    "drawdown":  cmd_drawdown,
    "avg-cost":  cmd_avg_cost,
    "risk":      cmd_risk,
    "spot":      cmd_spot,
    "levels":    cmd_levels,
}


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    fn = COMMANDS.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
