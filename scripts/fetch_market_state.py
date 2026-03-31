#!/usr/bin/env python3
"""Fetches OHLCV data from Polygon.io and writes context/market-snapshot.md.

Tracks two macro reference instruments (NQ/ES via QQQ/SPY by default) plus
any additional tickers configured in EXTRA_TICKERS (comma-separated).

Examples:
    python3 scripts/fetch_market_state.py
    python3 scripts/fetch_market_state.py --nq QQQ --es SPY --days 120
    python3 scripts/fetch_market_state.py --extra CORN,XLE
"""
import os, sys, argparse, requests
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from scripts.market_state import compute_indicators

import pandas as pd


def fetch_ohlcv(ticker: str, days: int = 120, _mock_response=None) -> pd.DataFrame:
    """Fetch daily OHLCV from Polygon.io REST API.

    Args:
        ticker: Polygon ticker symbol (e.g. QQQ, SPY, NQ, ES)
        days: Number of calendar days of history to fetch
        _mock_response: Inject mock response dict for testing

    Returns:
        DataFrame with columns: open, high, low, close, volume
    """
    api_key = os.environ.get("POLYGON_API_KEY")
    if not api_key:
        raise ValueError(
            "POLYGON_API_KEY not set.\n"
            "  1. Copy .env.example to .env\n"
            "  2. Add your key: POLYGON_API_KEY=your_key_here\n"
            "  3. Run: source .env  (or use direnv)"
        )

    end = datetime.now().strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=days + 30)).strftime("%Y-%m-%d")
    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/{start}/{end}"
    params = {"adjusted": "true", "sort": "asc", "limit": 300, "apiKey": api_key}

    if _mock_response is not None:
        data = _mock_response
    else:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

    if data.get("status") not in ("OK", "DELAYED"):
        raise ValueError(f"Polygon API error: {data.get('error', data.get('status', 'Unknown'))}")

    results = data.get("results", [])
    if len(results) < 60:
        raise ValueError(
            f"Only {len(results)} candles returned for {ticker}. "
            "Need at least 60 for reliable indicators."
        )

    df = pd.DataFrame([{
        "open": r["o"], "high": r["h"], "low": r["l"],
        "close": r["c"], "volume": r["v"]
    } for r in results])

    return df.tail(days)


def format_snapshot(nq_state: dict, es_state: dict, nq_ticker: str, es_ticker: str,
                    extra_states: dict | None = None) -> str:
    """Format computed indicators into a markdown snapshot."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    proxy_note = ""
    if nq_ticker in ("QQQ", "NQQ") or es_ticker in ("SPY", "VOO"):
        proxy_note = (
            "\n> **Proxy note:** QQQ/SPY prices differ from NQ/ES futures. "
            "Use indicator direction (RSI, EMA alignment, regime) — not absolute price values.\n"
        )

    def fmt_state(label, state):
        return f"""## {label}

| Indicator | Value | Signal |
|-----------|-------|--------|
| EMA 9 | {state['ema9']:,.2f} | — |
| EMA 21 | {state['ema21']:,.2f} | — |
| EMA 50 | {state['ema50']:,.2f} | — |
| RSI 14 | {state['rsi14']:.1f} | {'Overbought' if state['rsi14'] > 70 else 'Oversold' if state['rsi14'] < 30 else 'Neutral'} |
| ATR 14 | {state['atr14']:,.2f} | — |
| VWAP | {state['vwap']:,.2f} | — |
| Volume vs 20d avg | {state['volume_vs_avg']:.2f}x | {'High' if state['volume_vs_avg'] > 1.5 else 'Low' if state['volume_vs_avg'] < 0.7 else 'Normal'} |
| Regime | {state['regime']} | — |
"""

    extra_src = f" + {', '.join(extra_states.keys())}" if extra_states else ""
    extra_sections = ""
    if extra_states:
        extra_sections = "\n".join(
            fmt_state(ticker, state) + "\n---\n"
            for ticker, state in extra_states.items()
        )

    return f"""# Market Snapshot

**Generated:** {now}
**Source:** Polygon.io | {nq_ticker} (NQ ref), {es_ticker} (ES ref){extra_src}
{proxy_note}
---

{fmt_state(f'NQ (via {nq_ticker})', nq_state)}
---

{fmt_state(f'ES (via {es_ticker})', es_state)}
---

{extra_sections}*EMA alignment: 9 > 21 > 50 = Bullish | 9 < 21 < 50 = Bearish | Mixed = Ranging*
*RSI: >70 Overbought | <30 Oversold | 40-60 Neutral*
"""


def generate_snapshot(nq_ticker: str, es_ticker: str, days: int = 120,
                       _nq_mock=None, _es_mock=None,
                       extra_tickers: list[str] | None = None,
                       _extra_mocks: dict | None = None) -> str:
    """Fetch data for macro reference instruments + any extra tickers."""
    nq_df = fetch_ohlcv(nq_ticker, days, _mock_response=_nq_mock)
    es_df = fetch_ohlcv(es_ticker, days, _mock_response=_es_mock)
    nq_state = compute_indicators(nq_df)
    es_state = compute_indicators(es_df)

    extra_states = None
    if extra_tickers:
        extra_states = {}
        for ticker in extra_tickers:
            mock = _extra_mocks.get(ticker) if _extra_mocks else None
            df = fetch_ohlcv(ticker, days, _mock_response=mock)
            extra_states[ticker] = compute_indicators(df)

    return format_snapshot(nq_state, es_state, nq_ticker, es_ticker, extra_states)


def main():
    parser = argparse.ArgumentParser(description="Fetch market state and write snapshot")
    parser.add_argument("--nq", default=os.environ.get("NQ_TICKER", "QQQ"),
                        help="NQ macro reference ticker (default: QQQ)")
    parser.add_argument("--es", default=os.environ.get("ES_TICKER", "SPY"),
                        help="ES macro reference ticker (default: SPY)")
    parser.add_argument("--extra", default=os.environ.get("EXTRA_TICKERS", ""),
                        help="Comma-separated extra tickers to include (e.g. CORN,XLE)")
    parser.add_argument("--days", type=int, default=120, help="Days of history to fetch")
    parser.add_argument("--output", default="context/market-snapshot.md",
                        help="Output file path")
    args = parser.parse_args()

    extra_tickers = [t.strip() for t in args.extra.split(",") if t.strip()] if args.extra else None
    all_tickers = f"{args.nq}, {args.es}" + (f", {args.extra}" if extra_tickers else "")
    print(f"Fetching {all_tickers} from Polygon.io...")
    snapshot = generate_snapshot(args.nq, args.es, args.days, extra_tickers=extra_tickers)

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(snapshot)
    print(f"Market snapshot written to {args.output}")


if __name__ == "__main__":
    main()
