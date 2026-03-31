# Trading OS

A file-based operating system for swing trading, powered by AI agents (Claude + Gemini).

No dashboard. No frontend. The AI *is* the interface.

---

## The Core Idea

Most "AI trading tools" are chatbots with a prompt. This is different.

This is an **operating system** — a persistent, stateful environment where AI agents act as compute, files act as memory, and git acts as the audit trail. The AI doesn't remember anything between sessions. All state lives in files. Swap Claude for Gemini, same OS runs.

| OS Component | Trading OS Equivalent |
|---|---|
| Kernel | `CLAUDE.md` + `GEMINI.md` — behavioral contracts |
| RAM | `context/` — live portfolio state, macro outlook, pending setups |
| Hard drive | `journal/` + `framework/` + `playbook/` — persistent memory |
| CPU | Claude Code + Gemini CLI — stateless compute |
| Shell | Conversation interface |
| System calls | `scripts/` — deterministic math (no AI hallucination on numbers) |
| Package manager | `git` — version control, delta sync, audit trail |
| Multi-processing | Claude + Gemini running in parallel on shared state |

The key architectural decision: **AI agents are stateless. State lives in files.**

This means:
- Any session picks up exactly where the last left off — just read the files
- Multiple AI models can run simultaneously without diverging
- Every decision is git-tracked and reversible
- The system is fully portable: no vendor lock-in, no proprietary database

---

## Directory Structure

```
trading-os/
├── CLAUDE.md              # Behavioral contract for Claude Code
├── GEMINI.md              # Behavioral contract for Gemini CLI
│
├── context/               # Live state — updated every session
│   ├── portfolio-state.md     # Open positions, P&L, risk snapshot
│   ├── pending-setups.md      # Watchlist with conviction scores
│   ├── macro-outlook.md       # Current HTF bias and thesis
│   ├── news-snapshot.md       # Rolling news brief (auto-populated)
│   └── market-snapshot.md     # Key indicator levels
│
├── framework/             # The rules engine
│   ├── risk-management.md     # Position sizing, loss limits, stops
│   ├── technical-analysis.md  # S/R weighting, bar mechanics
│   ├── timeframe-rules.md     # HTF→LTF hierarchy
│   ├── philosophy.md          # Core trading principles
│   ├── setup-criteria.md      # What qualifies as a valid setup
│   └── ...
│
├── playbook/              # Setup templates (SETUP-1 through SETUP-7)
│   ├── README.md              # Index and matching guide
│   ├── setup-htf-retracement.md
│   ├── setup-multiyear-range-break.md
│   └── ...
│
├── journal/               # Trade history — permanent signal
│   ├── template.md            # Required fields for every trade
│   ├── INDEX.md               # Sorted index, rebuilt by script
│   └── entries/               # Individual trade logs
│
├── curriculum/            # Learning incubator
│   └── unit-01-foundations/   # Notes-in-progress (not active rules)
│
├── library/               # Book notes
│   └── elder-new-trading-for-a-living/
│
└── scripts/               # Deterministic compute layer
    ├── calc.py                # R:R, P&L, risk, position math
    ├── position-sizer.py      # Fixed-fractional sizing with margin
    ├── live-prices.py         # yfinance price fetcher
    ├── build-index.py         # Rebuilds journal INDEX.md
    ├── log-trade.py           # Structured trade entry
    └── README.md              # Full script documentation
```

---

## Key Design Decisions

### 1. Deterministic scripts for all math
AI models hallucinate on numerical calculations. Every position size, R:R ratio, P&L, and risk percentage is computed by `scripts/calc.py` or `scripts/position-sizer.py` — never in-context. The AI calls the script and reads the output.

```bash
python3 scripts/calc.py risk --entry 52.40 --stop 49.87 --shares 500 --portfolio 50000
python3 scripts/position-sizer.py --calc --portfolio 50000 --entry 52.40 --stop 49.87
```

### 2. Dual-AI portability
`CLAUDE.md` and `GEMINI.md` are parallel behavioral contracts — same protocols, different tool names. Both agents read the same `context/` files. This prevents vendor lock-in and allows parallel analysis on the same state.

### 3. Context-as-files pattern
The AI has no persistent memory. Instead of relying on model memory (which degrades and halluccinates), every piece of state is a markdown file. Session start = file reads. Session end = file writes + git commit.

```bash
# Start of every session: AI reads these automatically
context/portfolio-state.md   # What positions are open?
context/macro-outlook.md     # What's the HTF bias?
context/pending-setups.md    # What's on the watchlist?
```

### 4. Git as audit trail
Every state change is committed. The git history is the trade journal's backbone — you can reconstruct any session from the diff.

```bash
git log --oneline
# 199be38 session: 2026-03-27 updates
# 7dceb3c session: 2026-03-26 updates
```

### 5. The Learning Incubator
`curriculum/` and `library/` hold notes-in-progress. Raw notes are **not** treated as active rules until explicitly "graduated" into `framework/` or `playbook/` via a structured extraction process. This prevents half-formed ideas from contaminating the rules engine.

---

## How It Works in Practice

**Morning:**
```
you: morning brief
AI:  [fetches last 24h from trusted X accounts, populates news-snapshot.md]
     [checks pending-setups.md — flags anything within 3% of target]
     [reads macro-outlook.md — grounds all analysis in current HTF bias]
```

**During the session:**
```
you: [uploads chart]
AI:  [reads portfolio-state.md for correlation risk]
     [reads journal/INDEX.md for similar past setups]
     [matches playbook/ entry]
     [runs position-sizer.py for exact share count]
     [delivers Standard Analysis Output]
```

**End of session:**
```
you: good night
AI:  [lists files changed]
     [rebuilds journal index]
     [commits with structured message]
     [pushes to GitHub]
```

---

## Setup

```bash
# Clone
git clone https://github.com/Trentjhn/trading-os.git
cd trading-os

# Environment
cp .env.example .env
# Add your POLYGON_API_KEY to .env

# Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Verify scripts work
python3 scripts/calc.py rr --entry 50 --stop 47 --target 62
```

**AI setup:**
- Claude Code: `claude` in this directory — reads `CLAUDE.md` automatically
- Gemini CLI: `gemini` in this directory — reads `GEMINI.MD` automatically

Fill in `context/macro-outlook.md` with your current HTF bias before your first session.

---

## The Framework

The `framework/` directory is the rules engine. Key rules:

- **1R = 1% of account** — standard risk unit
- **2% hard cap** — maximum risk on any single trade
- **R:R minimum 1:2** — no trade below this threshold
- **Never widen a stop after entry**
- **Binary Event Rule** — check event calendar before entry; three valid responses: Wait, Size down, or Hold through
- **Override Test** — "Am I trading the system or trading my feelings?"

See `framework/risk-management.md` for the full ruleset.

---

## Playbook Setups

| Setup | Description |
|---|---|
| SETUP-1 | HTF Retracement to Structural Demand |
| SETUP-2 | Multi-Year Range Breakout |
| SETUP-3 | Q/Y Open Test |
| SETUP-4 | Divergence at S/R |
| SETUP-5 | Kangaroo Tail (Liquidity Sweep) |
| SETUP-6 | SR Confluence Bounce |
| SETUP-7 | Relief Rally / Corrective Phase |

---

## Why No Frontend?

The conversation interface **is** the frontend. Natural language interaction with a stateful file system gives richer capability than any dashboard. A dropdown can't ask you "is this a thesis change or just noise?" A chart widget can't cross-reference your journal for similar setups. The AI can.

---

## License

MIT — use it, fork it, adapt it.

If you build something with this pattern, consider sharing the architecture back.
