# Temporal Price Levels

Temporal opens are the backbone of TJ's price map. Every price is always
contextualized relative to where key periods opened. They act as dynamic
S/R that resets on a defined schedule and never moves — price either
respects them or it doesn't.

---

## Weight Hierarchy

| Level | Weight | Resets | Primary Role |
|-------|--------|--------|--------------|
| Yearly Open | ★★★★★ | Jan 1 | Annual bias determinant — the most important level of the year |
| Quarterly Open | ★★★★☆ | Jan/Apr/Jul/Oct 1 | 3-month directional bias |
| Monthly Open | ★★★☆☆ | First trading day of month | Intra-quarter bias, active every month |
| Weekly Open | ★★☆☆☆ | Sunday/Monday | Short-term context, entry timing |
| Daily Open | ★☆☆☆☆ | Each session | Entry refinement only, never thesis |

**Rule:** Higher timeframe always overrides lower. A bearish weekly open
does not override a bullish yearly open — it's noise within the trend.

---

## How Each Level Works

### Yearly Open (Highest Priority)
- Price above YO = bullish annual bias. Trade longs, fade shorts.
- Price below YO = bearish annual bias. Trade shorts, fade bounces.
- YO acts as a magnet — price often returns to test it before resuming.
- Reclaim of YO after extended time below = potential trend change. High conviction.
- Loss of YO after extended time above = warning. Don't fight it.
- When price is sitting directly on the YO = highest-significance decision point.

### Quarterly Open
- Resets four times a year: Jan 1, Apr 1, Jul 1, Oct 1.
- Price above QO + above YO = maximum bullish alignment for that quarter.
- Price below QO but above YO = quarterly pullback within annual uptrend.
  → QO becomes resistance to watch. Don't chase longs until QO is reclaimed.
- QO near multi-year S/R or Fibonacci = elevated significance.

### Monthly Open
- Resets on the first trading day of each month.
- Most useful for timing within a quarter.
- A clean test of the monthly open in the direction of the quarterly bias
  is a high-probability entry zone.
- Don't fade the monthly open unless quarterly or yearly bias is against it.

### Weekly Open
- Resets Sunday/Monday.
- Price above WO = bullish for the week. Below = bearish.
- Useful for entry timing on swing setups, not for thesis generation.
- If price opens the week below a key temporal level (monthly or quarterly),
  the WO itself is often resistance.

### Daily Open
- Lowest weight for swing traders.
- Useful for pinpointing intraday entry when a swing setup has already triggered.
- Never generates a thesis on its own.

---

## Stacking — Conviction Multipliers

**Maximum bullish conviction:**
```
Price above Yearly Open ✓
+ above Quarterly Open ✓
+ above Monthly Open ✓
= All temporal levels aligned — trade longs with full conviction
```

**Declining alignment (caution):**
```
Price above Yearly Open ✓
+ below Quarterly Open ✗
= Annual bias intact but quarterly pullback. QO is resistance.
  Wait for QO reclaim or target it as a short setup.
```

**Maximum bearish conviction:**
```
Price below Yearly Open ✗
+ below Quarterly Open ✗
+ below Monthly Open ✗
= All temporal levels aligned bearish — trade shorts, fade bounces to these levels
```

**Level clustering (highest significance):**
When two or more temporal levels fall within a tight range (e.g., YO and QO
within 20-30 points of each other), that zone is a major decision point.
Price is unlikely to move through it without a strong catalyst.

---

## Setup Application

Any SETUP-1 through SETUP-5 gains a conviction tier when the entry zone
coincides with a temporal level:

- Entry at/near Yearly Open → +1 conviction tier
- Entry at/near Quarterly Open → +1 conviction tier
- Multiple temporal levels clustered at entry zone → highest conviction version of that setup
- Temporal level acting as the specific invalidation level → stop placement is clean

---

## Invalidation Rules

A temporal level is broken when price **closes** beyond it on the relevant
timeframe. Intraday wicks do not count.

| Level | Break Confirmed By |
|-------|-------------------|
| Yearly Open | Daily close beyond it |
| Quarterly Open | Daily close beyond it |
| Monthly Open | Daily close beyond it |
| Weekly Open | Daily close beyond it |

When a temporal level breaks: log it in `levels/macro-levels.md` invalidation log.
Record the date, which level, and what the new reference level becomes.

---

## Tracking These Levels

- **Yearly + Quarterly opens** → `levels/macro-levels.md` (update 4x/year)
- **Monthly open** → `levels/watchlist.md` (update monthly)
- **Weekly open** → `levels/watchlist.md` (update weekly)

---

## Memory Logic (Institutional Core)
Yearly and Quarterly opens are more than just price levels; they are **structural anchors of institutional memory.**

- **Consensus Points:** These levels represent the consensus of value at the start of a major period. Institutional positioning often clusters here.
- **Pain/Regret Zones:** If price moves 2-3% away from an open and then returns, traders who missed the move (regret) or are offsides (pain) provide liquidity to fuel a bounce or a break.
- **Weighting Rule:** Use `technical-analysis.md` to weight these levels based on Time, Hits, Height, and Volume.
