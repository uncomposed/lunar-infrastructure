#!/usr/bin/env python3
"""Scan fixed-rail packet rendezvous cost over controlled hub launch phases."""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.high_fidelity import SpiceGeometry
from lunar_trade.packet_targeting import scan_fixed_rail_packet_launch_phases
from lunar_trade.physics import packet_interface

# Reuse the exact fixed-rail heading convention from the coupled runner.
from run_coupled_operations_trade import rail_for_inclination


CANDIDATES = (
    "rgt_n73_hp300_i9.378_tip120",
    "rgt_n95_hp300_i9.378_tip120",
    "rgt_n240_hp550_i9.378_tip60",
    "rgt_n300_hp200_i9.378_tip30",
)


def read_designs(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["candidate_id"]: row for row in csv.DictReader(handle)}


def read_ephemeris(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    times = np.array([float(row["time_s"]) for row in rows])
    states = np.array(
        [
            [
                float(row["x_j2000_km"]),
                float(row["y_j2000_km"]),
                float(row["z_j2000_km"]),
                float(row["vx_j2000_km_s"]),
                float(row["vy_j2000_km_s"]),
                float(row["vz_j2000_km_s"]),
            ]
            for row in rows
        ]
    )
    return times, states


def upper(values: list[float], probability: float) -> float:
    if not values:
        return math.inf
    return float(np.quantile(values, probability, method="higher"))


def maximum_cyclic_gap_days(times_s: list[float], cycle_s: float) -> float:
    if not times_s:
        return math.inf
    ordered = sorted(times_s)
    gaps = [later - earlier for earlier, later in zip(ordered, ordered[1:])]
    gaps.append(ordered[0] + cycle_s - ordered[-1])
    return max(gaps) / 86400.0


def main() -> None:
    results = REPO_ROOT / "results"
    designs = read_designs(results / "tether_access_detailed_candidates.csv")
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time("2039 JAN 01 00:00:00 TDB")
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    summary_rows: list[dict[str, object]] = []
    phase_rows: list[dict[str, object]] = []

    for candidate_id in CANDIDATES:
        design = designs[candidate_id]
        times, states = read_ephemeris(
            results / f"hub_ephemeris_{candidate_id}.csv"
        )
        perilune_radius = config.MOON_RADIUS_KM + float(
            design["perilune_altitude_km"]
        )
        apolune_radius = config.MOON_RADIUS_KM + float(
            design["apolune_altitude_km"]
        )
        analytic = packet_interface(perilune_radius, apolune_radius)
        half_packet_period_s = math.pi * math.sqrt(
            (0.5 * (config.MOON_RADIUS_KM + apolune_radius)) ** 3
            / config.MOON_MU_KM3_S2
        )
        maximum_launch = min(rotation_s, times[-1] - 1.5 * half_packet_period_s)
        launches = np.arange(0.0, maximum_launch, 6.0 * 3600.0)
        solutions = scan_fixed_rail_packet_launch_phases(
            geometry,
            epoch_et,
            times,
            states,
            rail_for_inclination(float(design["inclination_deg"])),
            launch_times_s=launches,
            muzzle_speeds_km_s=analytic.muzzle_speed_km_s
            * np.array([0.97, 0.985, 1.0, 1.015, 1.03]),
            flight_times_s=half_packet_period_s
            * np.array([0.75, 1.0, 1.25, 1.5]),
            minimum_altitude_km=0.0,
        )
        feasible = [solution for solution in solutions if solution.feasible]
        delta_vs = [solution.total_onboard_delta_v_m_s for solution in feasible]
        summary: dict[str, object] = {
            "candidate_id": candidate_id,
            "sampled_launch_phases": len(solutions),
            "feasible_launch_phases": len(feasible),
            "feasible_fraction": len(feasible) / len(solutions),
            "onboard_delta_v_min_m_s": min(delta_vs, default=math.inf),
            "onboard_delta_v_p50_m_s": upper(delta_vs, 0.50),
            "onboard_delta_v_p95_m_s": upper(delta_vs, 0.95),
            "onboard_delta_v_max_m_s": max(delta_vs, default=math.inf),
            "missed_shot_disposition_verified": False,
            "phase_scan_promotion_gate": False,
        }
        for cap in (100, 250, 500, 750, 1000):
            qualified_times = [
                solution.launch_time_s
                for solution in feasible
                if solution.total_onboard_delta_v_m_s <= cap
            ]
            summary[f"launch_phases_under_{cap}_m_s"] = len(qualified_times)
            summary[f"fraction_under_{cap}_m_s"] = len(qualified_times) / len(solutions)
            summary[f"maximum_window_gap_days_under_{cap}_m_s"] = (
                maximum_cyclic_gap_days(qualified_times, rotation_s)
            )
        summary_rows.append(summary)
        for requested_launch, solution in zip(launches, solutions):
            phase_rows.append(
                {
                    "candidate_id": candidate_id,
                    "requested_launch_time_days": requested_launch / 86400.0,
                    "feasible": solution.feasible,
                    "muzzle_speed_km_s": solution.muzzle_speed_km_s,
                    "flight_time_hours": solution.flight_time_s / 3600.0,
                    "correction_delta_v_m_s": solution.correction_delta_v_m_s,
                    "terminal_delta_v_m_s": solution.terminal_delta_v_m_s,
                    "total_onboard_delta_v_m_s": solution.total_onboard_delta_v_m_s,
                }
            )

    for path, rows in (
        (results / "packet_phase_scan_summary.csv", summary_rows),
        (results / "packet_phase_scan_detail.csv", phase_rows),
    ):
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
