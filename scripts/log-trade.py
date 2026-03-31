#!/usr/bin/env python3
"""CLI trade logger — prompts for all journal fields and writes a formatted entry."""
import argparse, subprocess, sys
from pathlib import Path

FIELDS = [
    ("date", "Date (YYYY-MM-DD)", str),
    ("symbol", "Symbol (NQ/ES/etc)", str),
    ("timeframe", "Timeframe (Daily/4H/etc)", str),
    ("direction", "Direction (Long/Short)", str),
    ("setup_type", "Setup type (SETUP-1 through SETUP-5)", str),
    ("regime", "Regime (Trending/Ranging/Volatile/Low volume)", str),
    ("tj_confidence", "Your confidence score (1-10)", str),
    ("entry", "Entry price", str),
    ("stop", "Stop price", str),
    ("target1", "Target 1 price", str),
    ("rr", "R:R ratio (e.g. 1:2.5)", str),
    ("actual_entry", "Actual entry price", str),
    ("entry_trigger", "Entry trigger (specific price action)", str),
    ("management", "Trade management notes", str),
    ("htf_bias", "HTF bias at entry (Bullish/Bearish/Neutral)", str),
    ("confluence_count", "Number of confluence signals present (1-5)", str),
    ("result", "Result (Win/Loss/Scratch/Stopped out/Still open)", str),
    ("exit_price", "Exit price", str),
    ("exit_date", "Exit date (YYYY-MM-DD)", str),
    ("r_multiple", "R multiple (e.g. +2.1R or -1R)", str),
    ("mae", "MAE — max adverse excursion price", str),
    ("mfe", "MFE — max favorable excursion price", str),
    ("did_expected", "Did price do what expected? (Yes/No/Partially)", str),
    ("what_right", "What was right about the read?", str),
    ("what_wrong", "What was wrong? (or 'N/A')", str),
    ("grade", "Execution grade (A/B/C/D)", str),
]

TEMPLATE = """# {date} | {symbol} | {timeframe} | {direction}

## Setup
- **Setup type:** {setup_type}
- **HTF bias:** {htf_bias}
- **Regime:** {regime}
- **Trader confidence score:** {tj_confidence}/10
- **AI analyst confidence score:** [fill from analysis]
- **Confluence signals present:** {confluence_count}

## Levels
- **Entry:** {entry}
- **Stop / Invalidation:** {stop}
- **Target 1:** {target1}
- **R:R ratio:** {rr}

## Entry
- **Actual entry price:** {actual_entry}
- **Entry trigger:** {entry_trigger}

## Management
{management}

## Outcome
- **Result:** {result}
- **Exit price:** {exit_price}
- **Exit date:** {exit_date}
- **R multiple:** {r_multiple}

## MAE / MFE
- **MAE:** {mae}
- **MFE:** {mfe}

## Review
- **Did price do what I expected?** {did_expected}
- **What was right:** {what_right}
- **What was wrong:** {what_wrong}
- **Execution grade:** {grade}

## AI Analyst Notes
[Paste pre-trade analysis here after the fact]
"""


def prompt_fields():
    """Prompt for each field. Works interactively and when stdin is piped."""
    data = {}
    interactive = sys.stdin.isatty()
    for key, label, cast in FIELDS:
        if interactive:
            val = input(f"{label}: ").strip()
        else:
            val = sys.stdin.readline().rstrip("\n")
        data[key] = cast(val)
    return data


def main():
    parser = argparse.ArgumentParser(description="Log a trade to the journal")
    parser.add_argument("--journal-dir", default="journal", help="Journal directory")
    parser.add_argument("--dry-run", action="store_true", help="Print entry without saving")
    args = parser.parse_args()

    print("=== Trade Logger ===")
    print("Fill in each field. Press Enter to skip optional fields.\n")

    data = prompt_fields()
    entry = TEMPLATE.format(**data)

    filename = f"{data['date']}-{data['symbol']}-{data['timeframe']}.md"
    filepath = Path(args.journal_dir) / filename

    if args.dry_run:
        print("\n--- DRY RUN OUTPUT ---")
        print(f"Journal entry would be saved to: {filepath}")
        print(entry)
    else:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(entry)
        print(f"\nJournal entry saved to: {filepath}")

        # Auto-rebuild index
        result = subprocess.run(
            [sys.executable, "scripts/build-index.py", "--journal-dir", args.journal_dir],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            print(result.stdout.strip())
        else:
            print(f"Warning: could not rebuild index: {result.stderr.strip()}")

        if data.get("result", "").lower() not in ("still open", ""):
            print("Reminder: update context/portfolio-state.md — tell Claude 'I closed my [symbol] position'")


if __name__ == "__main__":
    main()
