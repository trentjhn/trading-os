#!/usr/bin/env python3
"""Market state calculator — computes indicators from OHLCV DataFrame.

Stub for Phase 2. Full Polygon.io live data integration defined in Phase 3 sub-plan.
Requires: pip install pandas
"""
import pandas as pd


def compute_indicators(df: pd.DataFrame) -> dict:
    """Compute key swing trading indicators from an OHLCV DataFrame.

    Requires at least 60 rows for reliable EMA/ATR values.

    Args:
        df: DataFrame with columns: open, high, low, close, volume

    Returns:
        Dict with keys: ema9, ema21, ema50, vwap, rsi14, atr14,
                        volume_vs_avg, regime
    """
    close = df["close"]
    volume = df["volume"]

    ema9 = close.ewm(span=9, adjust=False).mean().iloc[-1]
    ema21 = close.ewm(span=21, adjust=False).mean().iloc[-1]
    ema50 = close.ewm(span=50, adjust=False).mean().iloc[-1]

    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    vwap = (typical_price * volume).sum() / volume.sum()

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, float("inf"))
    rsi14 = float((100 - 100 / (1 + rs)).iloc[-1])

    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)
    atr14 = float(tr.rolling(14).mean().iloc[-1])

    vol_avg20 = float(volume.rolling(20).mean().iloc[-1])
    volume_vs_avg = float(volume.iloc[-1] / vol_avg20) if vol_avg20 > 0 else 1.0

    # Regime: EMA alignment as proxy for HTF context
    if ema9 > ema21 > ema50:
        regime = "Trending (Bullish)"
    elif ema9 < ema21 < ema50:
        regime = "Trending (Bearish)"
    else:
        regime = "Ranging / Mixed"

    return {
        "ema9": round(float(ema9), 2),
        "ema21": round(float(ema21), 2),
        "ema50": round(float(ema50), 2),
        "vwap": round(float(vwap), 2),
        "rsi14": round(rsi14, 1),
        "atr14": round(atr14, 2),
        "volume_vs_avg": round(volume_vs_avg, 2),
        "regime": regime,
    }


if __name__ == "__main__":
    print("market_state.py: Full Polygon.io integration defined in Phase 3 sub-plan.")
    print("Stub is functional. Provide CSV via --csv flag for local testing.")
