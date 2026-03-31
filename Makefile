# Edge Lab — Trading Analyst System
# Run from the edge_lab/ directory.

.PHONY: help refresh log weekly push test lookup sync

help:
	@echo ""
	@echo "Edge Lab Commands"
	@echo "-----------------"
	@echo "  make refresh              Pull market data + rebuild journal index"
	@echo "  make check                Check pending watchlist setups against current prices"
	@echo "  make log                  Log a new trade"
	@echo "  make weekly WEEK=YYYY-MM-DD   Weekly stats (provide Monday's date)"
	@echo "  make lookup TICKER=QQQ PERIOD=2026-Q1  Look up a historical open"
	@echo "  make test                 Run all tests"
	@echo "  make push                 Commit any changes and push to GitHub"
	@echo ""

# Check pending watchlist setups against current prices
check:
	python3 scripts/check_alerts.py

# Pull fresh market data and rebuild journal index
refresh:
	@echo "Fetching market data..."
	python3 scripts/fetch_market_state.py
	@echo "Rebuilding journal index..."
	python3 scripts/build-index.py
	@echo "Done. Context is current."

# Interactive trade logger
log:
	python3 scripts/log-trade.py

# Weekly stats — usage: make weekly WEEK=2026-03-18
weekly:
ifndef WEEK
	@echo "Provide week start date: make weekly WEEK=2026-03-18"
else
	python3 scripts/weekly-summary.py --week $(WEEK)
endif

# Historical price lookup — usage: make lookup TICKER=QQQ PERIOD=2026-Q1
# PERIOD formats: 2026 (yearly), 2026-Q1 (quarterly), 2026-03 (monthly)
lookup:
ifndef TICKER
	@echo "Provide ticker and period: make lookup TICKER=QQQ PERIOD=2026-Q1"
else ifdef PERIOD
	python3 scripts/lookup_price.py --ticker $(TICKER) --$(shell echo $(PERIOD) | grep -qE '^[0-9]{4}$$' && echo yearly-open || echo $(shell echo $(PERIOD) | grep -qE '^[0-9]{4}-Q[1-4]$$' && echo quarterly-open || echo monthly-open)) $(PERIOD)
else
	python3 scripts/lookup_price.py --ticker $(TICKER) --help
endif

# Run full test suite
test:
	python3 -m pytest scripts/ -v

# Push all changes to GitHub
push:
	@if [ -n "$$(git status --porcelain)" ]; then \
		git add -A; \
		git commit -m "chore: update $$(date +%Y-%m-%d)"; \
	fi
	git push origin main
	@echo "Pushed to GitHub."

# Sync with Notion
sync:
	@echo "Syncing Edge Lab data with Notion Command Center..."
	@if [ -d ".venv" ]; then \
		./.venv/bin/python3 scripts/sync-to-notion.py; \
	else \
		python3 scripts/sync-to-notion.py; \
	fi

pull-insights:
	@echo "Pulling Trading Insights from Notion..."
	@if [ -d ".venv" ]; then \
		./.venv/bin/python3 scripts/pull-notion-insights.py; \
	else \
		python3 scripts/pull-notion-insights.py; \
	fi
