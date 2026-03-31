# Journal Rules

## Retrieval Order (Temporal Weighting)
- Always read INDEX.md first. It is sorted most-recent first.
- Recency matters: trades from the last 90 days carry more weight than older ones.
  A setup from last month is more relevant than one from 18 months ago because
  market regime, macro context, and skill have all evolved.
- Older entries are still valid signal — do not ignore them. State the date gap
  explicitly when referencing them: "Similar setup on 2025-09-10 — 192 days ago."
- Among equally similar setups, prefer more recent entries.
- For any analysis: identify 3 most similar entries from INDEX (same setup type
  preferred, same instrument, similar regime). Read only those 3 full entries.

## Logging Rules
- When logging a trade: use template.md exactly. All fields are required.
  MAE and MFE are required — if TJ doesn't provide them, ask before saving.
- File naming: YYYY-MM-DD-SYMBOL-TIMEFRAME.md (e.g., 2026-03-21-NQ-Daily.md)
- After saving: add the new row at the top of INDEX.md, then run build-index.py
  to rebuild the full sorted index.
- Journal entries are permanent historical signal. Never overwrite — only add.

## Date Awareness
- When TJ references "last week" or "recently": cross-reference INDEX.md dates.
- If context/macro-outlook.md "Last updated" is >7 days old: flag it before analysis.
- When referencing past trades: always state the date AND days-elapsed.
  "Similar setup on 2026-01-15 — 65 days ago" — never just "a similar setup."
