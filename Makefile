.PHONY: sync test reproduce-fast reproduce-orbits reproduce-all

sync:
	uv sync --locked

test:
	uv run python -m unittest discover -s tests -v

reproduce-fast:
	uv run python scripts/run_trade.py
	uv run python scripts/run_network_trade.py
	uv run python scripts/run_lifecycle_trade.py

reproduce-orbits:
	PYTHONNOUSERSITE=1 uv run python scripts/run_high_fidelity.py
	PYTHONNOUSERSITE=1 uv run python scripts/run_perilune_maintenance.py

reproduce-all: reproduce-fast reproduce-orbits test
