#!/usr/bin/env python3
"""Generate the conditional lunar-tether EMLEO orbit/arm trade."""

from __future__ import annotations

from dataclasses import asdict
import csv
import json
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
ARM_LENGTHS_KM = (25.0, 50.0, 75.0, 100.0, 125.0, 150.0, 175.0, 200.0)
TIP_ALTITUDES_KM = (5.0, 10.0, 20.0, 30.0)
APOLUNE_ALTITUDES_KM = (300.0, 1_000.0, 2_000.0, 5_000.0, 10_000.0, 20_000.0)
STATIONKEEPING_DV_CASES_M_S_YEAR = (25.0, 100.0, 300.0)
STATIONKEEPING_CASES = (IMPORTED_XENON_EP, LUNAR_OXYGEN_EP)


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    assumptions = TetherEMLEOAssumptions()
    rows = []
    for arm_km in ARM_LENGTHS_KM:
        for tip_altitude_km in TIP_ALTITUDES_KM:
            perilune_altitude_km = arm_km + tip_altitude_km
            for apolune_altitude_km in APOLUNE_ALTITUDES_KM:
                if apolune_altitude_km <= perilune_altitude_km:
                    continue
                for stationkeeping_case in STATIONKEEPING_CASES:
                    for stationkeeping_dv in STATIONKEEPING_DV_CASES_M_S_YEAR:
                        rows.append(
                            evaluate_tether_emleo_candidate(
                                arm_km,
                                tip_altitude_km,
                                apolune_altitude_km,
                                stationkeeping_dv,
                                stationkeeping_case,
                                assumptions,
                            )
                        )
    rows = list(conditional_pareto_frontier(rows))
    rows.sort(
        key=lambda row: (
            row.promotion_status != "conditional_only_high_fidelity_gates_open",
            row.lifecycle_emleo_t,
            row.initial_emleo_t,
        )
    )
    _write_csv(RESULTS / "emleo_tether_trade.csv", [asdict(row) for row in rows])

    conditional = [
        row
        for row in rows
        if row.promotion_status == "conditional_only_high_fidelity_gates_open"
    ]
    best_by_case = []
    for stationkeeping_case in STATIONKEEPING_CASES:
        for stationkeeping_dv in STATIONKEEPING_DV_CASES_M_S_YEAR:
            matching = [
                row
                for row in conditional
                if row.stationkeeping_case == stationkeeping_case.name
                and row.assumed_stationkeeping_dv_m_s_per_year == stationkeeping_dv
            ]
            if matching:
                best_by_case.append(min(matching, key=lambda row: row.lifecycle_emleo_t))

    reference_rows = [
        row
        for row in conditional
        if row.stationkeeping_case == IMPORTED_XENON_EP.name
        and row.assumed_stationkeeping_dv_m_s_per_year == 100.0
    ]
    acceleration_sensitivity = []
    for cap_m_s2 in (20.0, 30.0, 40.0, 50.0):
        eligible = [
            row for row in reference_rows if row.tip_acceleration_m_s2 <= cap_m_s2
        ]
        if eligible:
            acceleration_sensitivity.append(
                (cap_m_s2, min(eligible, key=lambda row: row.lifecycle_emleo_t))
            )
    apolune_sensitivity = []
    for cap_km in (2_000.0, 5_000.0, 10_000.0, 20_000.0):
        eligible = [
            row for row in reference_rows if row.hub_apolune_altitude_km <= cap_km
        ]
        if eligible:
            apolune_sensitivity.append(
                (cap_km, min(eligible, key=lambda row: row.lifecycle_emleo_t))
            )

    report = [
        "# Conditional lunar-tether EMLEO orbit/arm trade",
        "",
        "## Decision boundary",
        "",
        f"The objective is ten-year Earth-origin mass delivered through reference LEO for {assumptions.useful_surface_throughput_t_per_year:.0f} t/y of useful surface equipment. Initial and recurring EMLEO remain separate. The arm is a decision variable from {min(ARM_LENGTHS_KM):.0f} to {max(ARM_LENGTHS_KM):.0f} km; 200 km is a cap, not a requirement.",
        "",
        "No row is operationally promoted. `conditional_only_high_fidelity_gates_open` means only the analytic geometry, theoretical periapsis count, and retracted global-clearance proxy pass. Same-site access, finite-thrust orbit control, local terrain, flexible dynamics, momentum reset, and severance disposal remain open hard gates.",
        "",
        "## Lowest conditional lifecycle EMLEO in each propulsion sensitivity",
        "",
        "| Stationkeeping | Assumed control Δv/y | Arm / tip altitude | Hub orbit | Capture Δv | Terminal Δv | Initial EMLEO | Recurring EMLEO | 10-y EMLEO / surface tonne |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in best_by_case:
        report.append(
            f"| {row.stationkeeping_case} | {row.assumed_stationkeeping_dv_m_s_per_year:.0f} m/s | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} km | {row.hub_perilune_altitude_km:.0f} × {row.hub_apolune_altitude_km:.0f} km | {row.capture_dv_m_s:.0f} m/s | {row.terminal_dv_m_s:.0f} m/s | {row.initial_emleo_t:.0f} t | {row.recurring_emleo_t_per_year:.0f} t/y | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "These minima are conditional comparisons, not selected orbits. A high-apolune row can win the analytic EMLEO screen by lowering capture mass while failing the real same-site or control problem.",
            "",
            "## Active-constraint sensitivity",
            "",
            "The conditional minimum sits close to the 50 m/s² tip-acceleration cap and at the largest tested apolune. Tightening either assumption materially changes the preferred arm/orbit, so neither boundary may be treated as a settled optimum.",
            "",
            "| Tip-acceleration cap | Lowest-EMLEO arm / tip / apolune | Actual acceleration | Capture Δv | 10-y EMLEO / surface tonne |",
            "|---:|---:|---:|---:|---:|",
        ]
    )
    for cap_m_s2, row in acceleration_sensitivity:
        report.append(
            f"| {cap_m_s2:.0f} m/s² | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} / {row.hub_apolune_altitude_km:.0f} km | {row.tip_acceleration_m_s2:.1f} m/s² | {row.capture_dv_m_s:.0f} m/s | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "| Maximum tested apolune | Lowest-EMLEO arm / tip / apolune | Tip acceleration | Capture Δv | 10-y EMLEO / surface tonne |",
            "|---:|---:|---:|---:|---:|",
        ]
    )
    for cap_km, row in apolune_sensitivity:
        report.append(
            f"| {cap_km:.0f} km | {row.tether_arm_km:.0f} / {row.nominal_tip_altitude_km:.0f} / {row.hub_apolune_altitude_km:.0f} km | {row.tip_acceleration_m_s2:.1f} m/s² | {row.capture_dv_m_s:.0f} m/s | {row.lifecycle_emleo_per_surface_t:.3f} |"
        )
    report.extend(
        [
            "",
            "## Mass model",
            "",
            "`Lifecycle EMLEO = initial EMLEO + lifetime × recurring EMLEO`.",
            "",
            "Recurring EMLEO contains inbound equipment and its TLI/capture stages, Earth-origin terminal kits and terminal propellant, imported stationkeeping propellant, and Earth-origin hardware replacements. Lunar terminal and stationkeeping propellant demand is reported separately and is not silently counted as free production capacity.",
            "",
            "The cable-mass proxy is anchored to Hoyt's 200 km, 11.765 t cable for a 2.5 t event, scaled to the 15 t event. Cable mass then varies as `arm length × tip speed²`; the central facility remains fixed. This is an exposed ranking proxy, not a taper or flexible-structure solution.",
            "",
            "The terminal case assumes lunar LOX with Earth-origin fuel, so one seventh of ideal terminal propellant is charged to Earth and six sevenths becomes lunar oxygen demand. The oxygen-electric case charges no recurring Earth feed mass for stationkeeping, but requires shared lunar oxygen capacity and remains a research-technology branch.",
            "",
            "## Audit and falsification",
            "",
            "- Re-run every conditional Pareto row in the perturbed same-site event search; reject rows that cannot provide the required complete annual events.",
            "- Replace the assumed 25/100/300 m/s-y stationkeeping sensitivities with solved finite-thrust control, including thrust-time, power, momentum-reset, and attitude authority.",
            "- Replace the cable proxy with a tapered, flexible, fatigue- and capture-load-qualified tether mass. Reject the architecture if replacement EMLEO erases capture/terminal savings.",
            "- Close local five-kilometer clearance against surveyed terrain, navigation error, flex envelope, retrieval time, and safe severance trajectories.",
            "- Gate lunar-oxygen EP on measured efficiency and life; compare the same orbit against imported xenon rather than granting oxygen zero Earth-mass cost by assumption.",
            "",
            "Machine-readable rows: `emleo_tether_trade.csv`. Assumptions and run identity: `emleo_tether_trade_manifest.json`.",
        ]
    )
    (RESULTS / "emleo_tether_trade.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )

    manifest = {
        **reproducibility_metadata(REPO_ROOT),
        "model_status": "conditional analytic EMLEO screen",
        "assumptions": asdict(assumptions),
        "arm_lengths_km": ARM_LENGTHS_KM,
        "tip_altitudes_km": TIP_ALTITUDES_KM,
        "apolune_altitudes_km": APOLUNE_ALTITUDES_KM,
        "stationkeeping_dv_cases_m_s_per_year": STATIONKEEPING_DV_CASES_M_S_YEAR,
        "stationkeeping_cases": [asdict(case) for case in STATIONKEEPING_CASES],
        "row_count": len(rows),
        "conditional_row_count": len(conditional),
        "conditional_pareto_row_count": sum(row.conditional_pareto for row in rows),
    }
    (RESULTS / "emleo_tether_trade_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {len(rows)} rows; {len(conditional)} pass analytic conditional gates"
    )


if __name__ == "__main__":
    main()
