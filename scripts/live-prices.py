#!/usr/bin/env python3
"""
Live Prices — Trading OS
Fetches real-time prices via yfinance for all active positions and watchlist.

Usage:
  python3 scripts/live-prices.py           # full output
  python3 scripts/live-prices.py LAC GDX   # specific tickers only
"""

import sys
import yfinance as yf
from datetime import datetime
import pytz

# ── Active positions ─────────────────────────────────────────────────────────
# (symbol, shares, avg_cost, stop_or_warn_price, stop_label)
# stop_label: "Stop" = hard stop, "Warn" = alert level, None = core hold
POSITIONS = [
    ("LAC",  3000,  3.69,  3.60,  "Stop"),
    ("CORN", 1354, 18.53, 17.63,  "Warn"),
    ("TAGS",  201, 24.97, 22.82,  "Warn"),
    ("XLE",   125, 50.86,  None,   None),
    ("XOP",    36,133.66,  None,   None),
    ("OXY",    70, 42.78,  None,   None),
    ("SOYB",  225, 24.65, 23.00,  "Warn"),
]

# ── Watchlist ─────────────────────────────────────────────────────────────────
# (symbol, target_low, target_high, condition_note)
WATCHLIST = [
    ("OVV",  52.73, 53.20, "Oil cycle low"),
    ("FANG",166.35,171.80, "Oil cycle low"),
    ("UROY",  2.39,  2.49, "0.618 fib"),
    ("PBR",  16.48, 16.69, "0.618/0.66 zone"),
    ("BKR",  56.74, 58.00, "Y open / primary"),
]

# ── Macro reads ───────────────────────────────────────────────────────────────
# (symbol, label)
# Note: GLD ≈ gold × 0.0963, SLV ≈ silver × 0.9315 (use for spot proxy)
#       GC=F / SI=F are futures — can lag or show wrong contract at roll
MACRO = [
    ("GLD",   "Gold ETF  (spot proxy: price / 0.0963)"),
    ("SLV",   "Silver ETF (spot proxy: price / 0.9315)"),
    ("GDX",   "Gold miners ETF"),
    ("USO",   "Oil ETF"),
]


def fetch(symbols):
    """Batch-download fast_info for a list of symbols. Returns dict."""
    data = {}
    tickers = yf.Tickers(" ".join(symbols))
    for sym in symbols:
        try:
            fi = tickers.tickers[sym].fast_info
            price = fi.last_price
            prev  = fi.previous_close
            chg_pct = (price - prev) / prev * 100 if prev else 0
            data[sym] = {"price": price, "prev": prev, "chg": chg_pct}
        except Exception:
            data[sym] = None
    return data


def fmt_price(sym, price, chg_pct):
    arrow = "▲" if chg_pct >= 0 else "▼"
    color = ""  # keep it plain for now
    return f"  {sym:<6} ${price:>9,.2f}  {arrow} {chg_pct:+.2f}%"


def flag(price, level, label):
    if level is None:
        return ""
    dist = price - level
    dist_pct = dist / level * 100
    if label == "Stop":
        if price <= level:
            return f"  ⛔ STOP TRIGGERED (${level:.2f})"
        elif abs(dist_pct) < 3:
            return f"  ⚠ {label}: ${level:.2f} — {abs(dist_pct):.1f}% away — CLOSE"
        else:
            return f"  {label}: ${level:.2f}  cushion ${dist:.2f} ({dist_pct:.1f}%)"
    elif label == "Warn":
        if price <= level:
            return f"  ⚠ BELOW WARN LEVEL ${level:.2f}"
        elif abs(dist_pct) < 5:
            return f"  ⚠ Warn: ${level:.2f} — {abs(dist_pct):.1f}% away"
        else:
            return f"  Warn: ${level:.2f}  cushion ${dist:.2f} ({dist_pct:.1f}%)"
    return ""


def zone_status(price, low, high):
    if price <= high and price >= low:
        return f"  ★ IN ZONE ${low:.2f}–{high:.2f} — ENTRY CONDITION MET"
    elif price <= low * 1.03:
        return f"  ⚠ APPROACHING zone (${low:.2f}–{high:.2f})"
    pct_from_zone = (price - high) / high * 100
    return f"  Zone: ${low:.2f}–{high:.2f}  ({pct_from_zone:+.1f}% from zone)"


def main():
    et = pytz.timezone("America/New_York")
    now = datetime.now(et).strftime("%Y-%m-%d %H:%M ET")

    # If specific tickers passed as args, just print those
    if len(sys.argv) > 1:
        syms = [s.upper() for s in sys.argv[1:]]
        data = fetch(syms)
        print(f"\n  Prices as of {now}\n")
        for sym in syms:
            d = data.get(sym)
            if d:
                print(fmt_price(sym, d["price"], d["chg"]))
            else:
                print(f"  {sym:<6} — no data")
        print()
        return

    # ── Full output ───────────────────────────────────────────────────────────
    all_syms = (
        [s for s, *_ in POSITIONS] +
        [s for s, *_ in WATCHLIST] +
        [s for s, _ in MACRO]
    )
    # dedupe while preserving order
    seen = set()
    unique = [s for s in all_syms if not (s in seen or seen.add(s))]
    data = fetch(unique)

    w = 60
    print(f"\n  {'─' * w}")
    print(f"  {'TJ\'s Live Prices':^{w}}")
    print(f"  {now:^{w}}")
    print(f"  {'─' * w}")

    # ── Positions ─────────────────────────────────────────────────────────────
    print(f"\n  ── ACTIVE POSITIONS {'─' * (w - 19)}")
    total_pnl = 0
    for sym, shares, avg, stop_level, stop_lbl in POSITIONS:
        d = data.get(sym)
        if not d:
            print(f"  {sym:<6} — data unavailable")
            continue
        price = d["price"]
        pnl   = (price - avg) * shares
        total_pnl += pnl
        line = fmt_price(sym, price, d["chg"])
        print(f"{line}   P&L: {'+'if pnl>=0 else ''}{pnl:,.0f}  (avg ${avg:.2f} × {shares:,})")
        fl = flag(price, stop_level, stop_lbl)
        if fl:
            print(fl)

    print(f"\n  Total open P&L: {'+'if total_pnl>=0 else ''}{total_pnl:,.0f}")

    # ── Watchlist ─────────────────────────────────────────────────────────────
    print(f"\n  ── WATCHLIST {'─' * (w - 12)}")
    for sym, low, high, note in WATCHLIST:
        d = data.get(sym)
        if not d:
            print(f"  {sym:<6} — data unavailable")
            continue
        price = d["price"]
        print(fmt_price(sym, price, d["chg"]) + f"   [{note}]")
        print(zone_status(price, low, high))

    # ── Macro ─────────────────────────────────────────────────────────────────
    print(f"\n  ── MACRO READS {'─' * (w - 14)}")
    for sym, label in MACRO:
        d = data.get(sym)
        if not d:
            print(f"  {sym:<8} — data unavailable")
            continue
        print(f"{fmt_price(sym, d['price'], d['chg'])}   {label}")

    print(f"\n  {'─' * w}\n")


if __name__ == "__main__":
    main()
