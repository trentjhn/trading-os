#!/usr/bin/env python3
"""Historical price lookup via Polygon.io.

Fetches exact OHLCV for a ticker on a given date range.
Use this to verify claims on third-party charts — yearly opens,
quarterly opens, specific swing highs/lows.

Usage:
    python3 scripts/lookup_price.py --ticker QQQ --date 2026-01-02
    python3 scripts/lookup_price.py --ticker SPY --from 2026-01-01 --to 2026-01-10
    python3 scripts/lookup_price.py --ticker QQQ --yearly-open 2026
    python3 scripts/lookup_price.py --ticker QQQ --quarterly-open 2026-Q1
"""
import os, sys, argparse, requests
from datetime import datetime, timedelta, timezone
from pathlib import Path


def fetch_range(ticker: str, from_date: str, to_date: str,
                _mock_response=None) -> list[dict]:
    """Fetch OHLCV records for a date range from Polygon.io.

    Returns list of dicts: date, open, high, low, close, volume
    """
    api_key = os.environ.get("POLYGON_API_KEY")
    if not api_key:
        raise ValueError(
            "POLYGON_API_KEY not set. Copy .env.example to .env and add your key."
        )

    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{from_date}/{to_date}"
    params = {"adjusted": "true", "sort": "asc", "limit": 50, "apiKey": api_key}

    if _mock_response is not None:
        data = _mock_response
    else:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

    if data.get("status") not in ("OK", "DELAYED"):
        raise ValueError(f"Polygon API error: {data.get('error', data.get('status', 'Unknown'))}")

    results = data.get("results", [])
    records = []
    for r in results:
        ts = r.get("t", 0)
        date_str = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d") if ts else "—"
        records.append({
            "date": date_str,
            "open": r["o"], "high": r["h"],
            "low": r["l"], "close": r["c"],
            "volume": r["v"]
        })
    return records


def get_period_open(ticker: str, period: str, _mock_response=None) -> dict | None:
    """Get the opening price for a named period (yearly, quarterly, monthly).

    period: 'YYYY' for yearly, 'YYYY-QN' for quarterly, 'YYYY-MM' for monthly
    Returns the first trading day's OHLC for the period, or None if not found.
    """
    if len(period) == 4:  # yearly: 2026
        from_date = f"{period}-01-01"
        to_date = f"{period}-01-15"
    elif "-Q" in period:  # quarterly: 2026-Q1
        year, q = period.split("-Q")
        q_start = {"1": "01-01", "2": "04-01", "3": "07-01", "4": "10-01"}.get(q)
        if not q_start:
            raise ValueError(f"Invalid quarter: {q}. Use Q1, Q2, Q3, or Q4.")
        from_date = f"{year}-{q_start}"
        to_date = f"{year}-{q_start[:2]}-15"
    elif len(period) == 7 and period[4] == "-" and period[:4].isdigit() and period[5:].isdigit():  # monthly: 2026-03
        from_date = f"{period}-01"
        to_date = f"{period}-10"
    else:
        raise ValueError(f"Unrecognized period format: {period}. Use YYYY, YYYY-QN, or YYYY-MM.")

    records = fetch_range(ticker, from_date, to_date, _mock_response=_mock_response)
    return records[0] if records else None


def print_records(records: list[dict], ticker: str):
    if not records:
        print(f"No data found for {ticker} in this range.")
        return

    print(f"\n{ticker} — Historical OHLCV")
    print(f"{'Date':<12} {'Open':>10} {'High':>10} {'Low':>10} {'Close':>10} {'Volume':>12}")
    print("-" * 68)
    for r in records:
        print(f"{r['date']:<12} {r['open']:>10,.2f} {r['high']:>10,.2f} "
              f"{r['low']:>10,.2f} {r['close']:>10,.2f} {r['volume']:>12,.0f}")
    print()


def main():
    parser = argparse.ArgumentParser(description="Historical price lookup via Polygon.io")
    parser.add_argument("--ticker", required=True, help="Ticker symbol (e.g. QQQ, SPY)")
    parser.add_argument("--date", help="Single date YYYY-MM-DD")
    parser.add_argument("--from", dest="from_date", help="Start date YYYY-MM-DD")
    parser.add_argument("--to", dest="to_date", help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--yearly-open", help="Get yearly open: --yearly-open 2026")
    parser.add_argument("--quarterly-open", help="Get quarterly open: --quarterly-open 2026-Q1")
    parser.add_argument("--monthly-open", help="Get monthly open: --monthly-open 2026-03")
    args = parser.parse_args()

    if args.yearly_open:
        rec = get_period_open(args.ticker, args.yearly_open)
        if rec:
            print(f"\n{args.ticker} Yearly Open {args.yearly_open}: {rec['open']:,.2f}")
            print(f"  First trading day: {rec['date']} | O:{rec['open']:,.2f} H:{rec['high']:,.2f} "
                  f"L:{rec['low']:,.2f} C:{rec['close']:,.2f}")
        else:
            print(f"No data found for {args.ticker} yearly open {args.yearly_open}")

    elif args.quarterly_open:
        rec = get_period_open(args.ticker, args.quarterly_open)
        if rec:
            print(f"\n{args.ticker} Quarterly Open {args.quarterly_open}: {rec['open']:,.2f}")
            print(f"  First trading day: {rec['date']} | O:{rec['open']:,.2f} H:{rec['high']:,.2f} "
                  f"L:{rec['low']:,.2f} C:{rec['close']:,.2f}")
        else:
            print(f"No data found for {args.ticker} quarterly open {args.quarterly_open}")

    elif args.monthly_open:
        rec = get_period_open(args.ticker, args.monthly_open)
        if rec:
            print(f"\n{args.ticker} Monthly Open {args.monthly_open}: {rec['open']:,.2f}")
            print(f"  First trading day: {rec['date']} | O:{rec['open']:,.2f} H:{rec['high']:,.2f} "
                  f"L:{rec['low']:,.2f} C:{rec['close']:,.2f}")
        else:
            print(f"No data found for {args.ticker} monthly open {args.monthly_open}")

    elif args.date:
        records = fetch_range(args.ticker, args.date, args.date)
        print_records(records, args.ticker)

    elif args.from_date:
        to = args.to_date or datetime.now().strftime("%Y-%m-%d")
        records = fetch_range(args.ticker, args.from_date, to)
        print_records(records, args.ticker)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
