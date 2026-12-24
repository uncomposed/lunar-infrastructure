.PHONY: sync test review-dare reproduce-fast reproduce-emleo reproduce-l1-loop reproduce-l1-industry reproduce-bootstrap reproduce-electric-tugs reproduce-nearside-tether reproduce-dare-shuttle reproduce-dare-buildout reproduce-dare-serviceability reproduce-orbits reproduce-tether-access reproduce-operations reproduce-literature-rgt reproduce-all

sync:
	uv sync --locked

test:
	uv run python -m unittest discover -s tests -v

review-dare:
	uv run python scripts/run_dare_shuttle_trade.py
	uv run python scripts/run_dare_buildout.py
	uv run python -m unittest tests.test_dare_shuttle tests.test_dare_review_artifacts tests.test_dare_buildout tests.test_serviceability tests.test_serviceability_artifacts -v
	git diff --check

reproduce-fast:
	uv run python scripts/run_trade.py
	uv run python scripts/run_network_trade.py
	uv run python scripts/run_lifecycle_trade.py
	uv run python scripts/run_emleo_tether_trade.py
	uv run python scripts/run_dare_shuttle_trade.py
	uv run python scripts/run_dare_buildout.py
	uv run python scripts/run_l1_loop.py

reproduce-l1-loop:
	uv run python scripts/run_l1_loop.py

reproduce-l1-industry:
	uv run python scripts/run_l1_industry.py

reproduce-bootstrap:
	uv run python scripts/run_bootstrap_sequence.py

reproduce-electric-tugs:
	uv run python scripts/run_electric_tugs.py

reproduce-nearside-tether:
	PYTHONNOUSERSITE=1 uv run python scripts/run_nearside_tether_orbits.py

reproduce-emleo:
	uv run python scripts/run_emleo_tether_trade.py

reproduce-dare-shuttle:
	uv run python scripts/run_dare_shuttle_trade.py

reproduce-dare-buildout:
	uv run python scripts/run_dare_buildout.py

reproduce-dare-serviceability:
	PYTHONNOUSERSITE=1 uv run python scripts/run_dare_serviceability.py

reproduce-orbits:
	PYTHONNOUSERSITE=1 uv run python scripts/run_high_fidelity.py
	PYTHONNOUSERSITE=1 uv run python scripts/run_perilune_maintenance.py

reproduce-tether-access:
	PYTHONNOUSERSITE=1 uv run python scripts/run_tether_access_search.py
	uv run python scripts/build_emleo_tether_access_frontier.py
	PYTHONNOUSERSITE=1 uv run python scripts/run_tether_safety_validation.py

reproduce-operations:
	PYTHONNOUSERSITE=1 uv run python scripts/run_coupled_operations_trade.py
	PYTHONNOUSERSITE=1 uv run python scripts/run_packet_phase_scan.py
	uv run python scripts/build_coupled_operations_frontier.py

reproduce-literature-rgt:
	PYTHONNOUSERSITE=1 uv run python scripts/run_published_rgt_reproduction.py --orbit b --months 4 --gravity-degree 50 --sample-step-s 900
	PYTHONNOUSERSITE=1 uv run python scripts/run_published_rgt_reproduction.py --orbit c --months 4 --gravity-degree 50 --sample-step-s 600 --tether-length-km 70 --tip-speed-km-s 1.5 --optimize-tether-grid --grid-lengths-km 70 --grid-tip-speeds-km-s 1.5 --grid-flight-times-s 90,180,300,450,600,750,900

reproduce-all: reproduce-fast reproduce-orbits test
