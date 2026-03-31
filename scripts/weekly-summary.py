#!/usr/bin/env python3
"""Generates weekly trading statistics from journal entries. Outputs to stdout only."""
import re, argparse
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict


def extract_field(text, pattern, default=None):
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else default


def parse_r(r_str):
    if not r_str:
        return None
    match = re.search(r'([+-]?\d+\.?\d*)', r_str)
    return float(match.group(1)) if match else None


def get_week_files(journal_dir, week_start):
    """Return journal files for the 7 days starting from week_start."""
    start = datetime.strptime(week_start, "%Y-%m-%d")
    end = start + timedelta(days=6)
    files = []
    for f in journal_dir.glob("*.md"):
        if f.name in ("INDEX.md", "template.md", "CLAUDE.md"):
            continue
        parts = f.stem.split("-")
        try:
            file_date = datetime.strptime("-".join(parts[:3]), "%Y-%m-%d")
            if start <= file_date <= end:
                files.append(f)
        except (ValueError, IndexError):
            continue
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description="Weekly trading stats")
    parser.add_argument("--journal-dir", default="journal")
    parser.add_argument("--week", required=True, help="Week start date YYYY-MM-DD")
    args = parser.parse_args()

    journal_dir = Path(args.journal_dir)
    files = get_week_files(journal_dir, args.week)

    if not files:
        print(f"No journal entries found for week of {args.week}")
        return

    wins, losses, scratches = 0, 0, 0
    r_values = []
    by_setup = defaultdict(lambda: {"wins": 0, "losses": 0, "r": []})
    grades = []

    for f in files:
        text = f.read_text()
        result = extract_field(text, r"\*\*Result:\*\* ([^\n]+)")
        r_str = extract_field(text, r"\*\*R multiple:\*\* ([^\n]+)")
        setup = extract_field(text, r"\*\*Setup type:\*\* (SETUP-\d+)", "Unknown")
        grade = extract_field(text, r"\*\*Execution grade:\*\* ([A-D])")

        r_val = parse_r(r_str)
        if r_val is not None:
            r_values.append(r_val)

        if result and "win" in result.lower():
            wins += 1
            by_setup[setup]["wins"] += 1
        elif result and "loss" in result.lower():
            losses += 1
            by_setup[setup]["losses"] += 1
        else:
            scratches += 1

        if r_val is not None:
            by_setup[setup]["r"].append(r_val)
        if grade:
            grades.append(grade)

    total = wins + losses + scratches
    win_rate = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0
    net_r = sum(r_values)
    avg_r = net_r / len(r_values) if r_values else 0

    print(f"\n=== Weekly Summary — Week of {args.week} ===")
    print(f"\nTotal trades: {total}  |  Wins: {wins}  |  Losses: {losses}  |  Scratches: {scratches}")
    print(f"Win rate: {win_rate:.0f}%  |  Net R: {net_r:+.1f}R  |  Avg R per trade: {avg_r:+.2f}R")
    print(f"\nExecution grades: {', '.join(grades) if grades else 'None recorded'}")

    print("\nSetup type breakdown:")
    for setup, data in by_setup.items():
        t = data['wins'] + data['losses']
        wr = data['wins'] / t * 100 if t > 0 else 0
        avg = sum(data['r']) / len(data['r']) if data['r'] else 0
        print(f"  {setup}: {t} trades | {wr:.0f}% WR | {avg:+.2f}R avg")

    print()


if __name__ == "__main__":
    main()
