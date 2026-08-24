#!/usr/bin/env python3
"""Couple solved tether-access rows back into the lifecycle EMLEO ledger."""

from __future__ import annotations

from dataclasses import asdict
import csv
import json
import math
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade.emleo_tether import (
    IMPORTED_XENON_EP,
    LUNAR_OXYGEN_EP,
    TetherEMLEOAssumptions,
    conditional_pareto_frontier,
    evaluate_tether_emleo_candidate,
)
from lunar_trade.reproducibility import reproducibility_metadata


RESULTS = REPO_ROOT / "results"
ACCESS_CSV = RESULTS / "tether_access_detailed_candidates.csv"


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    assumptions = TetherEMLEOAssumptions()
    access_rows = list(csv.DictReader(ACCESS_CSV.open(encoding="utf-8")))
    rows = []
    for access in access_rows:
        service_p95_m_s = float(access["solved_service_p95_m_s"])
        solved_exchanges = int(access["solved_exchanges_under_500_m_s"])
        if not math.isfinite(service_p95_m_s) or solved_exchanges <= 0:
            continue
        for stationkeeping in (IMPORTED_XENON_EP, LUNAR_OXYGEN_EP):
            rows.append(
                evaluate_tether_emleo_candidate(
                    float(access["tether_length_km"]),
                    float(access["nominal_tip_altitude_km"]),
                    float(access["apolune_altitude_km"]),
                    100.0,
                    stationkeeping,
                    assumptions,
                    terminal_dv_m_s_override=service_p95_m_s,
                    solved_exchanges_under_500_per_lunar_month=solved_exchanges,
                    source_candidate_id=access["candidate_id"],
                )
            )
    rows = list(conditional_pareto_frontier(rows))
    rows.sort(
        key=lambda row: (
            not row.service_cadence_pass,
            row.lifecycle_emleo_t,
            -(
                row.solved_exchanges_under_500_per_lunar_month
                if row.solved_exchanges_under_500_per_lunar_month is not None
                else 0
            ),
        )
    )
    _write_csv(
        RESULTS / "emleo_tether_access_frontier.csv", [asdict(row) for row in rows]
    )

    passing = [
        row
        for row in rows
        if row.service_cadence_pass
        and row.promotion_status == "conditional_only_high_fidelity_gates_open"
    ]
    best_by_mode = []
    for stationkeeping in (IMPORTED_XENON_EP, LUNAR_OXYGEN_EP):
        eligible = [
            row for row in passing if row.stationkeeping_case == stationkeeping.name
        ]
        if eligible:
            best_by_mode.append(min(eligible, key=lambda row: row.lifecycle_emleo_t))

    imported = [
        row for row in passing if row.stationkeeping_case == IMPORTED_XENON_EP.name
    ]
    cadence_ladder = []
    for minimum_events in (3, 4, 5, 7):
        eligible = [
            row
            for row in imported
            if (row.solved_exchanges_under_500_per_lunar_month or 0)
            >= minimum_events
        ]
        if eligible:
            cadence_ladder.append(
                (minimum_events, min(eligible, key=lambda row: row.lifecycle_emleo_t))
            )
    acceleration_ladder = []
    for maximum_acceleration in (20.0, 30.0, 40.0, 50.0):
        eligible = [
            row
            for row in imported
            if row.tip_acceleration_m_s2 <= maximum_acceleration
        ]
        if eligible:
            acceleration_ladder.append(
                (
                    maximum_acceleration,
                    min(eligible, key=lambda row: row.lifecycle_emleo_t),
                )
            )

    report = [
        "# Integrated solved-access and lifecycle-EMLEO frontier",
        "",
        "## Result",
        "",
        f"This report couples the detailed same-site rigid-tip Lambert screen to the ten-year EMLEO ledger at {assumptions.useful_surface_throughput_t_per_year:.0f} t/y and {assumptions.payload_t_per_event:.0f} t/event. It uses solved P95 terminal Δv and solved paired exchanges under 500 m/s; theoretical periapsis count cannot close cadence here.",
        "",
        "The access input is the repository's fixed KAT comparison-site two-body screen. These rows diagnose the orbit/arm/cadence trade but are not solutions for the governing far-side site branch; the same coupled method must be rerun at the selected industrial location.",
        "",
        "No row is flight-promoted. Perturbed-orbit repeatability/control, local terrain and flex clearance, finite-thrust momentum reset, capture loads, and severance disposal remain open hard gates.",
        "",
        "### High-fidelity falsification update",
        "",
        "Subsequent four-lunar-month GRGM1200B/DE440 propagation rejects the apparent `n30`, `n36`, and `n48` two-body leaders because their hubs impact the Moon. The retracted `n66`, `n72`, and `n73` families survive, but applying the 5 km local deployment-clearance filter leaves only 6, 7, and 7 sub-500 m/s exchanges per four months. At 15 t/event these correspond to about 301, 351, and 351 t/y, so none closes the 500 t/y requirement.",
        "",
        "The explicit shorter-arm check uses a 140 km arm on the `n72/n73` 200 km-perilune family. Both hubs remain retracted-safe and the selected exchange windows keep the rigid tip about 35 km above the reference sphere, but each supplies only four sub-500 m/s exchanges per four months (about 200 t/y at 15 t/event). The same rows have 25 sub-750 m/s exchanges. A 195 km `n72` arm is therefore the current sub-500 m/s carry-forward: it would need roughly 21.4 t per successful exchange, multiple tethers, or more cadence to reach 500 t/y. It must remain retracted outside certified windows; retrieval and severance are still unverified.",
        "",
        "The tables below preserve the two-body conditional frontier to show what the higher-fidelity test falsified. They are not current winners.",
        "",
        "## Two-body conditional lifecycle EMLEO with nominal cadence closed",
        "",
        "| Stationkeeping | Candidate | Arm / tip | Hub orbit | Capture / solved terminal P95 | Solved events/month | Capacity | Initial / recurring EMLEO | 10-y EMLEO / surface tonne |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in best_by_mode:
        report.append(
            f"| {row.stationkeeping_case} | {row.candidate_id.split('_' + row.stationkeeping_case)[0]} | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} km | {row.hub_perilune_altitude_km:.0f} × {row.hub_apolune_altitude_km:.0f} km | {row.capture_dv_m_s:.0f} / {row.terminal_dv_m_s:.0f} m/s | {row.solved_exchanges_under_500_per_lunar_month} | {row.solved_annual_capacity_t:.0f} t/y | {row.initial_emleo_t:.0f} t / {row.recurring_emleo_t_per_year:.0f} t/y | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "## Cadence-margin ladder",
            "",
            "Imported-xenon, 100 m/s-y stationkeeping case. Each row is the lowest lifecycle EMLEO candidate at or above the stated solved event count.",
            "",
            "| Minimum solved events/month | Candidate | Arm / tip / apolune | Capture Δv | Terminal P95 | Tip acceleration | Solved capacity | 10-y EMLEO / surface tonne |",
            "|---:|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for minimum_events, row in cadence_ladder:
        report.append(
            f"| {minimum_events} | {row.candidate_id.split('_' + row.stationkeeping_case)[0]} | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} / {row.hub_apolune_altitude_km:.0f} km | {row.capture_dv_m_s:.0f} m/s | {row.terminal_dv_m_s:.0f} m/s | {row.tip_acceleration_m_s2:.1f} m/s² | {row.solved_annual_capacity_t:.0f} t/y | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "The three-event/month boundary provides only about 602 t/y of ideal event capacity before downtime and failed exchanges. It is a frontier edge, not a robust baseline. Four or five solved events/month should be carried into higher fidelity unless event mass, tether count, or required throughput changes.",
            "",
            "## Tip-load sensitivity",
            "",
            "The conditional EMLEO minimum again lies close to the 50 m/s² screening cap. The 30 m/s² branch is a particularly important robustness alternative because it gives up little lifecycle EMLEO while lowering endpoint acceleration substantially.",
            "",
            "| Tip-acceleration cap | Lowest-EMLEO candidate | Arm / tip / apolune | Capture / terminal P95 | Solved events/month | Actual acceleration | 10-y EMLEO / surface tonne |",
            "|---:|---|---:|---:|---:|---:|---:|",
        ]
    )
    for maximum_acceleration, row in acceleration_ladder:
        report.append(
            f"| {maximum_acceleration:.0f} m/s² | {row.candidate_id.split('_' + row.stationkeeping_case)[0]} | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} / {row.hub_apolune_altitude_km:.0f} km | {row.capture_dv_m_s:.0f} / {row.terminal_dv_m_s:.0f} m/s | {row.solved_exchanges_under_500_per_lunar_month} | {row.tip_acceleration_m_s2:.1f} m/s² | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "",
            "Lunar-oxygen EP changes the stationkeeping-feed provenance but has modest leverage in this sensitivity because capture/TLI mass for 500 t/y of Earth equipment dominates the EMLEO ledger. Its main value would grow with solved stationkeeping Δv, longer life, or higher imported-propellant penalties; oxygen production and thruster life still must close.",
            "",
            "## Falsification path",
            "",
            "- Repeat the coupled access search at the governing industrial site and optimize orbit orientation/epoch without borrowing events from multiple locations.",
            "- Propagate the cadence-ladder rows for at least four lunar months with GRGM1200B/DE440 and solve finite-thrust return to the same site corridor.",
            "- Recompute solved exchanges after local terrain, navigation, flex, capture-error, reel, and abort envelopes are applied; reject any row below required annual capacity plus downtime reserve.",
            "- Replace the cable mass proxy and 15 t event anchor with a structural design. Larger events may rescue slower high-apolune orbits but increase tether, hub, capture, and failure loads.",
            "- Couple imported stationkeeping feed, lunar oxygen production, and propellant delivery to the hub with actual tankage, power, life, and replacement mass.",
            "",
            "Machine-readable two-body rows: `emleo_tether_access_frontier.csv`. Higher-fidelity evidence: `tether_four_month_emleo_frontier.csv`, `tether_four_month_emleo_cadence_ladder.csv`, `tether_four_month_emleo_clearance_filtered.csv`, and `tether_four_month_emleo_short_arm.csv`.",
        ]
    )
    (RESULTS / "emleo_tether_access_frontier.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )
    manifest = {
        **reproducibility_metadata(REPO_ROOT, external_data_files=(ACCESS_CSV,)),
        "model_status": "conditional solved-access/lifecycle coupling",
        "assumptions": asdict(assumptions),
        "stationkeeping_cases": [
            asdict(IMPORTED_XENON_EP),
            asdict(LUNAR_OXYGEN_EP),
        ],
        "input_row_count": len(access_rows),
        "coupled_row_count": len(rows),
        "nominal_cadence_closed_row_count": len(passing),
    }
    (RESULTS / "emleo_tether_access_frontier_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(rows)} coupled rows; {len(passing)} close nominal cadence")


if __name__ == "__main__":
    main()
