#!/usr/bin/env python3
"""Checks pending-setups.md against current prices from Polygon.io.

Fetches the latest close for each monitored ticker and displays
current price alongside target levels so you can see what's developing.

Usage:
    python3 scripts/check_alerts.py
    make check
"""
import os, re, sys, requests, argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path


def fetch_latest_price(ticker: str, _mock_response=None) -> dict | None:
    """Fetch latest daily close from Polygon.io."""
    api_key = os.environ.get("POLYGON_API_KEY")
    if not api_key:
        return None

    today = datetime.now().strftime("%Y-%m-%d")
    lookback = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{lookback}/{today}"
    params = {"adjusted": "true", "sort": "desc", "limit": 1, "apiKey": api_key}

    if _mock_response is not None:
        data = _mock_response
    else:
        try:
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
        except Exception as e:
            return {"error": str(e)}

    if data.get("status") not in ("OK", "DELAYED"):
        return {"error": data.get("error", data.get("status", "API error"))}

    results = data.get("results", [])
    if not results:
        return {"error": "No price data returned"}

    r = results[0]
    ts = r.get("t", 0)
    date_str = datetime.fromtimestamp(ts / 1000, tz=timezone.utc).strftime("%Y-%m-%d") if ts else "—"
    return {"price": r["c"], "high": r["h"], "low": r["l"], "date": date_str}


def parse_pending_setups(path: Path) -> list[dict]:
    """Parse the pending-setups.md table into a list of setup dicts."""
    text = path.read_text()
    setups = []

    # Find the table rows (skip header and separator)
    in_table = False
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("| Symbol") or line.startswith("|--------"):
            in_table = True
            continue
        if in_table and line.startswith("|") and "No pending" not in line:
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) >= 9 and cols[0] not in ("Symbol", "---"):
                setups.append({
                    "symbol":   cols[0],
                    "tf":       cols[1],
                    "dir":      cols[2],
                    "target":   cols[3],
                    "condition": cols[4],
                    "setup_type": cols[5],
                    "monitor_ticker": cols[6],
                    "added":    cols[7],
                    "thesis":   cols[8],
                })

    return setups


def run_check(setups_path: Path, verbose: bool = False,
              _mock_prices: dict | None = None) -> list[dict]:
    """
    Check each pending setup against current prices.
    Returns list of result dicts for testing/display.
    """
    setups = parse_pending_setups(setups_path)
    results = []

    for s in setups:
        ticker = s["monitor_ticker"].strip()
        if not ticker or ticker == "—":
            continue

        if _mock_prices is not None:
            price_data = _mock_prices.get(ticker)
        else:
            price_data = fetch_latest_price(ticker)

        results.append({**s, "price_data": price_data})

    return results


def format_output(results: list[dict]) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"\n=== Pending Setups Check — {now} ===\n"]

    if not results:
        lines.append("No pending setups on watch.")
        return "\n".join(lines)

    lines.append(f"{len(results)} setup(s) on watch:\n")

    for r in results:
        pd = r.get("price_data")
        symbol = r["symbol"]
        direction = r["dir"]
        target = r["target"]
        condition = r["condition"]
        setup_type = r["setup_type"]
        ticker = r["monitor_ticker"]
        added = r["added"]
        thesis = r["thesis"]

        lines.append(f"{'─'*60}")
        lines.append(f"{symbol} {r['tf']} {direction} | {setup_type} | Target: {target}")
        lines.append(f"  Condition : {condition}")
        lines.append(f"  Thesis    : {thesis}")
        lines.append(f"  Added     : {added}")

        if pd is None:
            lines.append(f"  Price     : {ticker} — no API key set (run: source .env)")
        elif "error" in pd:
            lines.append(f"  Price     : {ticker} — error: {pd['error']}")
        else:
            price = pd["price"]
            date = pd["date"]
            lines.append(
                f"  Monitor   : {ticker} @ {price:,.2f} (close {date}) "
                f"| H:{pd['high']:,.2f} L:{pd['low']:,.2f}"
            )

        lines.append("")

    lines.append("Run `make refresh` to update market snapshot, then open Claude Code")
    lines.append("for assessment of which setups are developing against your levels.")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Check pending setups against current prices")
    parser.add_argument("--setups", default="context/pending-setups.md")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    path = Path(args.setups)
    if not path.exists():
        print(f"No pending setups file found at {path}")
        return

    results = run_check(path, verbose=args.verbose)
    print(format_output(results))


if __name__ == "__main__":
    main()
