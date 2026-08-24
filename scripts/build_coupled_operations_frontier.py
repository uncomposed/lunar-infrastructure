#!/usr/bin/env python3
"""Consolidate safety, access, control, packet, and lunar-interface evidence."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.reproducibility import reproducibility_metadata
from lunar_trade.tether_access import retracted_system_clearance_km


OPERATION_FILES = (
    "coupled_operations_n73.csv",
    "coupled_operations_n95.csv",
    "coupled_operations_n240.csv",
    "coupled_operations_trade.csv",  # n300 low-clearance diagnostic
)
SAFETY_FILES = (
    "tether_four_month_validation.csv",
    "tether_four_month_eccentric_validation.csv",
    "tether_retracted_safety_validation.csv",
)


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def as_bool(value: str | None) -> bool:
    return str(value).lower() == "true"


def as_float(value: str | None, default: float = math.inf) -> float:
    try:
        return float(value) if value not in (None, "") else default
    except ValueError:
        return default


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    results = REPO_ROOT / "results"
    operations: dict[str, dict[str, str]] = {}
    for filename in OPERATION_FILES:
        for row in read_rows(results / filename):
            operations[row["candidate_id"]] = row
    safety: dict[str, dict[str, str]] = {}
    for filename in SAFETY_FILES:
        for row in read_rows(results / filename):
            safety[row["candidate_id"]] = row
    packet_phases = {
        row["candidate_id"]: row
        for row in read_rows(results / "packet_phase_scan_summary.csv")
    }

    rows: list[dict[str, object]] = []
    for candidate_id, operation in operations.items():
        evidence = safety.get(candidate_id, {})
        packet_phase = packet_phases.get(candidate_id, {})
        minimum_hub_altitude = as_float(evidence.get("minimum_hub_altitude_km"))
        retracted_clearance = as_float(
            evidence.get("retracted_clearance_above_global_terrain_margin_km"),
            default=retracted_system_clearance_km(
                config.MOON_RADIUS_KM + minimum_hub_altitude,
                config.DEFAULT_STOWED_RADIAL_EXTENT_KM,
            )
            if math.isfinite(minimum_hub_altitude)
            else -math.inf,
        )
        legacy_deployed_pass = as_bool(evidence.get("four_month_passive_safety_gate"))
        retracted_pass = as_bool(evidence.get("four_month_retracted_safety_gate"))
        if "four_month_retracted_safety_gate" not in evidence:
            retracted_pass = (
                not as_bool(evidence.get("hub_impacted")) and retracted_clearance >= 0.0
            )
        periodic_pass = as_bool(operation.get("periodic_correction_converged"))
        control_pass = as_bool(
            operation.get("full_state_controllable_with_burn_caps")
        )
        packet_pass = as_bool(operation.get("fixed_rail_solution_feasible"))
        missed_shot_pass = as_bool(
            operation.get("missed_shot_disposition_verified")
        )
        abort_pass = as_bool(evidence.get("retrieval_abort_gate"))
        severance_pass = as_bool(evidence.get("severance_gate"))
        rows.append(
            {
                "candidate_id": candidate_id,
                "orbit_km": (
                    f"{as_float(operation.get('perilune_altitude_km')):.0f} x "
                    f"{as_float(operation.get('apolune_altitude_km')):.0f}"
                ),
                "tether_length_km": as_float(operation.get("tether_length_km")),
                "four_month_events_under_500_m_s": int(
                    as_float(evidence.get("bidirectional_exchanges_under_500_m_s"), 0.0)
                ),
                "four_month_events_under_750_m_s": int(
                    as_float(evidence.get("bidirectional_exchanges_under_750_m_s"), 0.0)
                ),
                "capture_or_departure_dv_m_s_vinf_0_8": as_float(
                    operation.get("capture_or_departure_dv_m_s_vinf_0_8")
                ),
                "terminal_under500_p95_m_s": as_float(
                    evidence.get("service_delta_v_p95_m_s"),
                    as_float(operation.get("terminal_exchange_under500_p95_m_s")),
                ),
                "terminal_under750_p95_m_s": as_float(
                    evidence.get("sub750_terminal_delta_v_p95_m_s"),
                    as_float(operation.get("terminal_exchange_under750_p95_m_s")),
                ),
                "fixed_rail_packet_best_dv_m_s": as_float(
                    packet_phase.get("onboard_delta_v_min_m_s"),
                    as_float(operation.get("fixed_rail_total_onboard_dv_m_s")),
                ),
                "fixed_rail_packet_p50_dv_m_s": as_float(
                    packet_phase.get("onboard_delta_v_p50_m_s")
                ),
                "fixed_rail_packet_p95_dv_m_s": as_float(
                    packet_phase.get("onboard_delta_v_p95_m_s")
                ),
                "six_hour_launch_phases_under_500_m_s": int(
                    as_float(packet_phase.get("launch_phases_under_500_m_s"), 0.0)
                ),
                "maximum_packet_window_gap_days_under_500_m_s": as_float(
                    packet_phase.get("maximum_window_gap_days_under_500_m_s")
                ),
                "fixed_rail_packet_flight_time_h": as_float(
                    operation.get("fixed_rail_flight_time_hours")
                ),
                "periodic_position_closure_km": as_float(
                    operation.get("periodic_final_position_closure_km")
                ),
                "periodic_velocity_closure_m_s": as_float(
                    operation.get("periodic_final_velocity_closure_m_s")
                ),
                "nonperiodic_control_diagnostic_dv_m_s_month": as_float(
                    operation.get("full_state_control_total_dv_m_s")
                ),
                "minimum_hub_altitude_km": minimum_hub_altitude,
                "fully_deployed_four_month_pass": legacy_deployed_pass,
                "retracted_clearance_km_10_km_stowed_extent": retracted_clearance,
                "retracted_four_month_pass": retracted_pass,
                "retrieval_abort_verified": abort_pass,
                "both_severance_trajectories_verified": severance_pass,
                "periodic_initial_condition_pass": periodic_pass,
                "full_state_control_cap_pass": control_pass,
                "fixed_rail_geometry_pass": packet_pass,
                "missed_shot_disposition_pass": missed_shot_pass,
                "promotion_gate": (
                    retracted_pass
                    and abort_pass
                    and severance_pass
                    and periodic_pass
                    and control_pass
                    and packet_pass
                    and missed_shot_pass
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            not bool(row["promotion_gate"]),
            row["capture_or_departure_dv_m_s_vinf_0_8"]
            + row["fixed_rail_packet_best_dv_m_s"],
        )
    )
    write_csv(results / "coupled_operations_frontier.csv", rows)

    lines = [
        "# Coupled lunar-tether operations trade",
        "",
        "No candidate is promoted. The table separates resource advantages from the",
        "failed or unverified gates that prevent a plausible proxy from becoming an",
        "operational orbit recommendation.",
        "",
        "| Candidate | Orbit km | Tether events in 4 months <=500/750 | Capture or departure | Packet best / P50 | Packet phases <=500; max gap | Full-state closure km / m/s | Stowed clearance | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        status: list[str] = []
        if not row["periodic_initial_condition_pass"]:
            status.append("not periodic")
        if not row["retrieval_abort_verified"]:
            status.append("abort open")
        if not row["both_severance_trajectories_verified"]:
            status.append("severance open")
        if not row["missed_shot_disposition_pass"]:
            status.append("missed-shot open")
        lines.append(
            "| {candidate_id} | {orbit_km} | {four_month_events_under_500_m_s}/{four_month_events_under_750_m_s} | "
            "{capture_or_departure_dv_m_s_vinf_0_8:.0f} m/s | {fixed_rail_packet_best_dv_m_s:.0f} / {fixed_rail_packet_p50_dv_m_s:.0f} m/s | "
            "{six_hour_launch_phases_under_500_m_s}; {maximum_packet_window_gap_days_under_500_m_s:.1f} d | "
            "{periodic_position_closure_km:.1f} / {periodic_velocity_closure_m_s:.1f} | "
            "{retracted_clearance_km_10_km_stowed_extent:.1f} km | {status} |".format(
                **row, status=", ".join(status)
            )
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- n73/n95 lead lunar-interface and packet delta-v, but require a 750 m/s terminal-carrier class and fail the local full-state periodic solve.",
            "- n300 is newly admissible to the retracted-safe-haven screen and leads low-terminal-delta-v cadence, but it fails the fully deployed passive gate and has the largest full-state residual of the tested anchors.",
            "- n240 retains much more stowed clearance than n300 and a denser sub-500 m/s packet-window pattern than the eccentric cases, but it also fails periodic velocity closure.",
            "- Best-shot packet delta-v is not representative: all four six-hour phase-scan P50 values exceed 1 km/s. Waiting for sub-500 m/s windows creates maximum gaps of roughly 9.5 to 19.8 days.",
            "- The monthly control-delta-v values are diagnostics for nonperiodic seeds, not stationkeeping budgets. They must not be annualized into architecture mass until a periodic reference is found.",
            "",
            "## Falsification and next solve",
            "",
            "Search orbit orientation, ascending/descending site crossing, argument of perilune, and multiple-shooting states rather than correcting only the local KAT-perilune seed. A row may enter maintenance optimization only after six-state closure passes. Separately, solve reel dynamics, both severance fragments, and missed-packet impact footprints before reduced-clearance promotion.",
        ]
    )
    (results / "coupled_operations_trade.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    input_names = list(OPERATION_FILES) + list(SAFETY_FILES) + [
        "packet_phase_scan_summary.csv"
    ]
    manifest = {
        "reproducibility": reproducibility_metadata(REPO_ROOT),
        "input_sha256": {
            name: sha256(results / name)
            for name in input_names
            if (results / name).exists()
        },
        "promotion_rule": (
            "retracted four-month safety AND retrieval abort AND both severance "
            "fragments AND periodic initial condition AND full-state control cap "
            "AND fixed-rail geometry AND missed-shot disposition"
        ),
        "known_open_evidence": [
            "multiple-shooting orbit-orientation family search",
            "full-force packet propagation and finite burns",
            "missed-packet terrain footprint",
            "flexible reel dynamics and response timing",
            "proximal and distal post-severance propagation",
        ],
    }
    (results / "coupled_operations_frontier_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
