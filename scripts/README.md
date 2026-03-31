# edge_lab Scripts

Quick reference for all scripts. Run everything from the **`edge_lab/` root**.

---

## Quick Invocation Reference

| Script | When Called | Trigger |
|--------|-------------|---------|
| `calc.py` | Any trading math | Agent calls instead of computing in-context |
| `live-prices.py` | Price check for any ticker | Agent auto-runs on any symbol mention |
| `position-sizer.py --calc` | Sizing a trade | Agent runs inline when entry + stop given |
| `build-index.py` | After adding a journal entry | Agent runs automatically; session close protocol |
| `check_alerts.py` | Watchlist price check | `make check` or session start |
| `fetch_market_state.py` | Refresh market snapshot | `make refresh` — run manually before sessions |
| `log-trade.py` | Interactive trade logging | Run manually; agent uses journal template directly |
| `weekly-summary.py` | Weekly stats from journal | `make weekly-summary WEEK=YYYY-MM-DD` |
| `lookup_price.py` | Verify historical levels | Run manually to confirm yearly/quarterly opens |
| `market_state.py` | — | **Internal module only.** Not invoked directly. |

---

## Data Sources

| Source | What it provides | Script |
|--------|-----------------|--------|
| **yfinance** | Real-time / intraday prices | `live-prices.py` (and inline one-liners in CLAUDE.md) |
| **Polygon.io** (`$POLYGON_API_KEY`) | EOD historical OHLCV | `check_alerts.py`, `fetch_market_state.py`, `lookup_price.py` |

Polygon free tier = EOD only. Never use it for intraday prices.
Gold/silver spot: use GLD (÷0.0963) and SLV (÷0.9315) as proxies via yfinance.

---

## Scripts

### `calc.py`
Offloads all trading math from the LLM to Python. 12 commands covering every calculation type encountered in swing trading. Call this instead of computing in-context, especially in long sessions.

```bash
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
```

| Command | What it computes |
|---------|-----------------|
| `rr` | R:R ratio — stop distance vs reward, flags weak setups |
| `r-mult` | R multiple from actual exit — win/loss/scratch |
| `week-r` | Reads journal files for a week, sums R, win rate, avg R |
| `pct-dist` | % and $ distance from price to a level, approaching flag |
| `move` | % and $ move from price A to price B |
| `pnl` | Unrealized P&L — shares × (current − avg cost) |
| `exposure` | Portfolio % allocation per position, total exposure, margin flag |
| `drawdown` | % and $ drawdown from peak, recovery % needed |
| `avg-cost` | Weighted avg after adding — new avg, delta, averaging down/up flag |
| `risk` | $ at risk for shares × stop distance, % of portfolio |
| `spot` | ETF → underlying spot (GLD→gold, SLV→silver, others flagged) |
| `levels` | Price vs multiple named levels — above/below, %, approaching flags |

---

### `live-prices.py`
Real-time prices via yfinance. Three sections: active positions (with P&L), watchlist (with zone status), macro reads.

```bash
python3 scripts/live-prices.py              # full output: positions + watchlist + macro
python3 scripts/live-prices.py LAC GDX QQQ  # specific tickers only
```

Positions section shows P&L vs avg cost and stop/warn level distance. Watchlist shows zone entry status (★ IN ZONE / ⚠ APPROACHING / % from zone). Stop triggered shows ⛔.

**Note:** POSITIONS, WATCHLIST, and MACRO are hardcoded in the file. Update them when your portfolio changes.

---

### `position-sizer.py`
Fixed Fractional position sizing against three Robinhood margin constraints simultaneously.

**Three constraints — takes the most conservative:**
1. Risk-based: `(portfolio_value × risk%) / stop_distance`
2. Margin available: can't exceed what Robinhood shows
3. Buffer floor: keeps buffer above minimum % after entry

```bash
# Non-interactive (agent calls this):
python3 scripts/position-sizer.py --calc \
  --portfolio 35000 --maint-req 16000 --margin-avail 4000 \
  --entry 19.50 --stop 18.80 --target 22.00

# Interactive (you run this manually):
python3 scripts/position-sizer.py
```

**All --calc flags:**

| Flag | Required | Default | Source |
|------|----------|---------|--------|
| `--portfolio` | yes | 35357 | Robinhood → Margin Buffer screen |
| `--maint-req` | yes | 16103 | Robinhood → Margin Buffer screen |
| `--margin-avail` | yes | 4137 | Robinhood → Margin Buffer screen |
| `--entry` | yes | — | Your trade setup |
| `--stop` | yes* | — | Your invalidation level |
| `--target` | no | — | For R:R output |
| `--risk` | no | 1.0 | Risk % of portfolio |
| `--maint-rate` | no | 0.25 | Maintenance rate (Robinhood standard) |
| `--buffer-min` | no | 30 | Minimum buffer % to maintain |
| `--atr` | no | — | ATR value (derives stop: entry − 1.5×ATR) |

*`--stop` or `--atr` required; not both.

Output: shares recommended, position value, $ at risk, % of portfolio, buffer after, binding constraint, warnings if buffer/margin/concentration thresholds hit.

---

### `build-index.py`
Rebuilds `journal/INDEX.md` from scratch by parsing all journal entry files. Parses filename (date/symbol/TF) and extracts setup type, direction, HTF bias, regime, confluence count, result, R multiple, execution grade.

```bash
python3 scripts/build-index.py                           # default: journal/ → journal/INDEX.md
python3 scripts/build-index.py --journal-dir journal     # explicit path
python3 scripts/build-index.py --output path/to/out.md   # custom output
```

Run after every new journal entry. Agent does this automatically on "log a trade" and at session close.

---

### `check_alerts.py`
Reads `context/pending-setups.md`, fetches EOD price for each `monitor_ticker` via Polygon.io, compares against target levels.

```bash
python3 scripts/check_alerts.py                              # default: context/pending-setups.md
python3 scripts/check_alerts.py --setups path/to/setups.md  # custom path
make check                                                   # Makefile shortcut
```

Requires `$POLYGON_API_KEY`. Returns price vs target, distance, H/L of last session.

---

### `fetch_market_state.py`
Fetches 120 days of OHLCV from Polygon.io for macro reference instruments, computes indicators, writes to `context/market-snapshot.md`. This is what `make refresh` calls.

**Computed indicators:** EMA 9/21/50, RSI 14, ATR 14, VWAP, volume vs 20d avg, regime classification.

```bash
python3 scripts/fetch_market_state.py                        # QQQ + SPY (defaults)
python3 scripts/fetch_market_state.py --nq QQQ --es SPY      # explicit proxies
python3 scripts/fetch_market_state.py --extra CORN,XLE       # add extra tickers
python3 scripts/fetch_market_state.py --days 60              # shorter lookback
make refresh                                                  # Makefile shortcut (runs this)
```

QQQ/SPY are NQ/ES proxies — indicator direction is valid, absolute price values are not.
Requires `$POLYGON_API_KEY`.

---

### `log-trade.py`
Interactive CLI trade logger. Prompts for all 30 journal fields, formats using the journal template, saves to `journal/YYYY-MM-DD-[SYMBOL]-[TF].md`, then auto-rebuilds INDEX.md.

```bash
python3 scripts/log-trade.py             # interactive
python3 scripts/log-trade.py --dry-run  # print entry without saving
```

Prompts for: date, symbol, TF, direction, setup type, regime, confidence, entry/stop/target, R:R, actual entry, entry trigger, management notes, HTF bias, confluence count, result, exit price/date, R multiple, MAE, MFE, what went right/wrong, execution grade.

**Note:** Agent typically uses the journal template directly rather than this script. This is useful for manual offline logging.

---

### `weekly-summary.py`
Generates weekly stats from journal entries for a given week. Outputs to stdout only — no files written.

```bash
python3 scripts/weekly-summary.py --week 2026-03-17         # week starting Mar 17
make weekly-summary WEEK=2026-03-17                          # Makefile shortcut
```

Output: total trades, win/loss/scratch, win rate, net R, avg R per trade, execution grade breakdown, per-setup-type stats (trade count, win rate, avg R).

---

### `lookup_price.py`
Historical price lookup via Polygon.io. Used to verify yearly/quarterly/monthly opens and specific price levels on third-party charts.

```bash
python3 scripts/lookup_price.py --ticker QQQ --yearly-open 2026
python3 scripts/lookup_price.py --ticker SPY --quarterly-open 2026-Q1
python3 scripts/lookup_price.py --ticker QQQ --monthly-open 2026-03
python3 scripts/lookup_price.py --ticker QQQ --date 2026-01-02
python3 scripts/lookup_price.py --ticker SPY --from 2026-01-01 --to 2026-01-10
```

Returns OHLCV table. Requires `$POLYGON_API_KEY`.

---

### `market_state.py`
**Internal module — not invoked directly.** Called by `fetch_market_state.py`.

Contains `compute_indicators(df)` — pure function that takes an OHLCV DataFrame and returns EMA 9/21/50, RSI 14, ATR 14, VWAP, volume vs avg, and regime classification. Tested directly by `test_market_state.py`.

---

## Tests

Every script has a corresponding test file. Run from `edge_lab/` root:

```bash
pytest scripts/                      # all tests
pytest scripts/test_position-sizer.py  # single script
pytest scripts/ -v                   # verbose
```

Test files: `test_build_index.py`, `test_check_alerts.py`, `test_fetch_market_state.py`, `test_log_trade.py`, `test_lookup_price.py`, `test_market_state.py`, `test_weekly_summary.py`
