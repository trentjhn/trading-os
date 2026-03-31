#!/usr/bin/env python3
"""Rebuilds journal/INDEX.md from all journal entry files."""
import re, argparse
from pathlib import Path

HEADER = """# Journal Index

*One row per trade. Read this first — open full entries only for matching setups.*
*Sorted most-recent first. Run scripts from edge_lab/ root.*

| Date | Symbol | TF | Setup | Direction | HTF Bias | Regime | Signals | Outcome | R | Grade |
|------|--------|----|-------|-----------|----------|--------|---------|---------|---|-------|
"""


def extract_field(text, pattern, default="—"):
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip() if match else default


def extract_confluence_count(text):
    """Count confluence signals: prefer explicit field, fall back to checked boxes."""
    match = re.search(r"\*\*Confluence signals present:\*\* (\d+)", text)
    if match:
        return match.group(1)
    section_match = re.search(r"## Setup.*?(?=## Levels|\Z)", text, re.DOTALL)
    if section_match:
        checked = len(re.findall(r"- \[x\]", section_match.group(0), re.IGNORECASE))
        return str(checked) if checked > 0 else "—"
    return "—"


def parse_entry(filepath):
    text = filepath.read_text()
    # Parse filename: YYYY-MM-DD-SYMBOL-TF.md
    stem = filepath.stem
    date_match = re.match(r"(\d{4}-\d{2}-\d{2})-(.+)-([^-]+)$", stem)
    if date_match:
        date, symbol, tf = date_match.group(1), date_match.group(2), date_match.group(3)
    else:
        date, symbol, tf = "—", "—", "—"

    heading_match = re.search(r"^# .+\| (Long|Short)", text, re.MULTILINE)
    direction = heading_match.group(1) if heading_match else "—"

    setup = extract_field(text, r"\*\*Setup type:\*\* (SETUP-\d+)")
    htf_bias = extract_field(text, r"\*\*HTF bias:\*\* ([^\n]+)")
    regime = extract_field(text, r"\*\*Regime:\*\* ([^\n]+)")
    confluence = extract_confluence_count(text)
    result = extract_field(text, r"\*\*Result:\*\* ([^\n]+)")
    r_mult = extract_field(text, r"\*\*R multiple:\*\* ([^\n]+)")
    grade = extract_field(text, r"\*\*Execution grade:\*\* ([A-D])")

    return date, symbol, tf, setup, direction, htf_bias, regime, confluence, result, r_mult, grade


def main():
    parser = argparse.ArgumentParser(description="Rebuild journal INDEX.md")
    parser.add_argument("--journal-dir", default="journal")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    journal_dir = Path(args.journal_dir)
    output = Path(args.output) if args.output else journal_dir / "INDEX.md"

    entries_dir = journal_dir / "entries"
    search_dir = entries_dir if entries_dir.exists() else journal_dir
    entries = sorted(
        [f for f in search_dir.glob("*.md")
         if f.name not in ("INDEX.md", "template.md", "CLAUDE.md")],
        reverse=True
    )

    rows = []
    for filepath in entries:
        try:
            row = parse_entry(filepath)
            rows.append("| " + " | ".join(row) + " |")
        except Exception as e:
            print(f"Warning: could not parse {filepath.name}: {e}")

    index_content = HEADER + "\n".join(rows) + "\n"
    output.write_text(index_content)
    print(f"INDEX.md updated — {len(rows)} entries.")


if __name__ == "__main__":
    main()
