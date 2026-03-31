# Market Regime Definitions

Identify regime before analyzing any setup. Regime determines which setup types
are valid and how aggressively to trade.

## Trending
**Indicators:**
- Weekly chart: clear HH+HL (bullish) or LH+LL (bearish) sequence in place
- Daily EMAs: 9 > 21 > 50 aligned in trend direction (or reverse for bearish)
- Price consistently making directional progress over 4-6 week periods

**Valid setups:** SETUP-1, SETUP-2, SETUP-3, SETUP-4, SETUP-5
**Invalid setups:** Counter-trend fades without strong divergence + S/R confluence
**Position sizing:** Full size (per risk-management.md)

---

## Ranging
**Indicators:**
- Weekly chart: oscillating between defined high and low, no new HHs or LLs
- Daily EMAs: flat or converging toward each other
- Price making repeated failed breakout attempts at range boundaries

**Valid setups:** SETUP-3 (at range boundaries only), SETUP-4, SETUP-5
**Invalid setups:** Directional breakout trades — wait for breakout with volume + close confirmation
**Position sizing:** Reduced (0.5R) until range breaks

---

## Volatile / News-Driven
**Indicators:**
- ATR significantly above 14-period average on Daily (visibly wider candles)
- Wide-range candles with large wicks in both directions
- Price moving erratically without following normal structural rules

**Valid setups:** Wait for range to establish after the initial move, then SETUP-3
**Invalid setups:** Chasing the initial impulse; any breakout entry during the spike
**Position sizing:** Minimal until structure returns

---

## Low Volume / Dead
**Indicators:**
- Volume well below 20-period average for multiple sessions
- Narrow daily ranges, tight candle bodies, no follow-through
- Price oscillating within 0.3-0.5% daily ranges

**Valid setups:** None — stand aside
**Action:** Update macro-outlook.md, mark key levels for next active session, do not force trades
**Position sizing:** Zero

---

## Regime Identification Sequence
Before every analysis session:
1. Look at the Weekly chart first — is this trending, ranging, or unclear?
2. Confirm or deny with Daily EMAs and ATR
3. State the regime explicitly before identifying any setup
4. If regime is unclear → treat as ranging until proven otherwise

---

## Secondary Confirmation Layer (Confluence)
Use these institutional filters to confirm the primary regime identification:

- **HH/HL vs. LH/LL:** Structural trend remains bullish as long as Higher Highs and Higher Lows persist. A break of a previous HL is the first signal of trend exhaustion.
- **EMA Slope (Value Filter):** 
    - Slope Up: Value is rising; favor long setups.
    - Slope Down: Value is falling; favor short setups.
    - Flat: Value consensus has been reached; trade range boundaries only.
- **The Professional Close:** A trending move is confirmed if the Daily/4H close is consistently in the top/bottom 25% of the bar's range.
