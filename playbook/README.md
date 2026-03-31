Each setup is a blueprint for professional execution. Combine these with the core [Technical Analysis Manual](file:///Users/t-rawww/edge_lab/framework/technical-analysis.md) for bar-by-bar confluence and [Risk Management Rules](file:///Users/t-rawww/edge_lab/framework/risk-management.md) for sizing and execution.  

## The Playbook Index

## Setup Lookup Table

| # | File | Setup Name | When to Use | Instruments | Market Regime |
|---|------|-----------|-------------|-------------|---------------|
| 1 | [setup-multiyear-range-break.md] | Multi-Year Range Break | Price breaks out of a range held 1,000–10,000+ days. Generational setup. | Any — most common in commodities, energy, miners | Breakout / new regime |
| 2 | [setup-htf-retracement.md] | HTF Retracement to Structure | In a confirmed HTF uptrend, price pulls back to Fib or structural level. Trading WITH the trend. | Any | Trending (bull) |
| 3 | [setup-sr-confluence-bounce.md] | SR Confluence Bounce | Price approaches a level where multiple S/R types stack (Fib + temporal open + prior structure). | Any | Ranging or trending |
| 4 | [setup-divergence-at-sr.md] | Divergence at S/R | RSI or momentum diverges from price at a key S/R level — signals momentum exhaustion before reversal. | Any | Trend exhaustion |
| 5 | [setup-qy-open-test.md] | Quarterly/Yearly Open Test | Price tests a quarterly or yearly open level. These act as dynamic S/R across all timeframes. | Any — especially indices, ETFs | Any |
| 6 | [setup-relief-rally-corrective-phase.md] | Relief Rally in Corrective Phase | HTF trend is DOWN or in confirmed corrective cycle. Entering a counter-trend bounce from demand zone for a defined target. Exit into resistance before macro reasserts. | Stocks, ETFs, commodities in cycle correction | Corrective / bearish HTF |
| 7 | [setup-kangaroo-tail.md] | The Kangaroo Tail | Institutional reversal pattern. Failed breakout that traps the 'Amateur Open' and reclaims range. | Any | Ranging or Trend Exhaustion |

---

## Matching Guide

**"Price is in a confirmed downtrend but oversold at a major level"**
→ SETUP-6 (Relief Rally in Corrective Phase)

**"Price broke out of a multi-year consolidation range"**
→ SETUP-1 (Multi-Year Range Break)

**"Price is in an uptrend and pulling back to a Fib level"**
→ SETUP-2 (HTF Retracement)

**"Multiple levels stacking at the same price — Fib, prior S/R, temporal open"**
→ SETUP-3 (SR Confluence Bounce)

**"RSI making higher lows while price makes lower lows at support"**
→ SETUP-4 (Divergence at S/R)

**"Price approaching a quarterly or yearly open"**
→ SETUP-5 (Q/Y Open Test)

---

## Adding a New Setup

When a setup type recurs 2+ times and isn't in this table:
1. Create `setup-[name].md` using the format in existing entries
2. Add a row to the lookup table above — fill in all 5 columns
3. Add it to the Matching Guide with a plain-language trigger condition
4. Log the first example case in the new file's example table

---

## Format Per Entry
- **Summary** — what the setup is in plain language, and what makes it distinct
- **Exact Criteria** — required conditions before entry
- **Entry** — where, what increases/reduces confidence
- **Exit Strategy** — T1, T2, core hold — defined before entry
- **Early Exit Criteria** — discretionary cut triggers (price action, not emotion)
- **Known Failure Modes** — what causes this setup to fail
- **Example Cases** — filled in from journal as trades accumulate
- **Win Rate Table** — updated from weekly-summary.py output
