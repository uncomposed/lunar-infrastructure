#!/usr/bin/env python3
"""Search repeat-orbit/tether designs for state-matched KAT exchanges.

This is a two-stage search.  A fast spherical-Moon pass ranks a broad grid,
then the leading rows receive explicit Lambert capture and release solves.
Final promotion still requires the separate four-lunar-month GRGM1200B/DE440
correctionless propagation performed by ``run_tether_safety_validation.py``.
"""

from __future__ import annotations

import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.physics import resonant_semi_major_axis_km, tli_interface
from lunar_trade.tether_access import (
    evaluate_exchange_window,
    percentile,
    rotating_site_state,
    tether_tip_state,
    two_body_site_passages,
)


@dataclass
class SearchRow:
    candidate_id: str
    cycles_per_lunar_month: int
    perilune_altitude_km: float
    apolune_altitude_km: float
    inclination_deg: float
    tether_length_km: float
    nominal_tip_altitude_km: float
    tip_rotation_speed_km_s: float
    tip_acceleration_m_s2: float
    lunar_capture_dv_m_s_vinf_0_6: float
    lunar_capture_dv_m_s_vinf_0_8: float
    lunar_capture_dv_m_s_vinf_1_0: float
    lunar_departure_dv_m_s_vinf_0_8: float
    lunar_interface_round_trip_dv_m_s_vinf_0_8: float
    geometric_passages: int
    estimated_exchanges_under_500_m_s: int
    estimated_exchanges_under_750_m_s: int
    estimated_p95_delta_v_m_s: float
    solved_exchanges_under_300_m_s: int = 0
    solved_exchanges_under_500_m_s: int = 0
    solved_exchanges_under_750_m_s: int = 0
    solved_release_p50_m_s: float = math.inf
    solved_release_p95_m_s: float = math.inf
    solved_capture_p50_m_s: float = math.inf
    solved_capture_p95_m_s: float = math.inf
    solved_bidirectional_p95_m_s: float = math.inf
    solved_service_p50_m_s: float = math.inf
    solved_service_p95_m_s: float = math.inf
    solved_sub750_p50_m_s: float = math.inf
    solved_sub750_p95_m_s: float = math.inf
    combined_one_way_p50_m_s_vinf_0_8: float = math.inf
    combined_one_way_p95_m_s_vinf_0_8: float = math.inf
    combined_one_way_sub750_p50_m_s_vinf_0_8: float = math.inf
    combined_one_way_sub750_p95_m_s_vinf_0_8: float = math.inf
    detailed_solution: bool = False
    four_month_safety_status: str = "not_run"


def _upper(values: list[float], probability: float) -> float:
    return percentile(values, probability)


def _write(path: Path, rows: list[SearchRow]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(vars(rows[0])), lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(vars(row))


def _candidate_grid() -> list[tuple[int, float, float]]:
    cycles = sorted(
        set(range(12, 281, 12))
        | {
            16,
            20,
            30,
            42,
            54,
            66,
            73,
            95,
            120,
            132,
            144,
            168,
            180,
            200,
            220,
            240,
            260,
            300,
            328,
        }
    )
    inclinations = (
        config.KAT_LAT_DEG,
        24.4,  # legacy seed: diagnostic only, not literature-derived
        52.20698531621,  # Russell-Lara eccentric 73-cycle example
        70.63797094157,  # Russell-Lara near-circular 73-cycle example
        92.98309204740,  # Russell-Lara 328-cycle example
    )
    rows: list[tuple[int, float, float]] = []
    for cycles_per_month in cycles:
        circular_altitude = (
            resonant_semi_major_axis_km(cycles_per_month) - config.MOON_RADIUS_KM
        )
        for perilune_altitude in np.arange(50.0, 651.0, 50.0):
            if perilune_altitude > circular_altitude + 1e-9:
                continue
            for inclination in inclinations:
                rows.append((cycles_per_month, float(perilune_altitude), inclination))
    return rows


def main() -> None:
    output_dir = REPO_ROOT / "results"
    output_dir.mkdir(exist_ok=True)
    all_rows: list[SearchRow] = []
    passage_cache: dict[tuple[int, float, float], list] = {}
    release_altitudes = (5.0, 10.0, 20.0, 30.0, 60.0, 90.0, 120.0, 160.0)

    for grid_index, (cycles, perilune_altitude, inclination) in enumerate(
        _candidate_grid(), start=1
    ):
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + perilune_altitude
        apolune_radius = 2.0 * semi_major_axis - perilune_radius
        apolune_altitude = apolune_radius - config.MOON_RADIUS_KM
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        lunar_interface = tli_interface(perilune_radius, apolune_radius)
        cache_key = (cycles, perilune_altitude, inclination)
        passages = two_body_site_passages(
            semi_major_axis,
            eccentricity,
            inclination,
            sample_step_s=300.0,
        )
        passage_cache[cache_key] = passages
        for release_altitude in release_altitudes:
            tether_length = perilune_altitude - release_altitude
            if (
                tether_length <= 0.0
                or tether_length > config.MAX_OPERATIONAL_TETHER_ARM_KM
            ):
                continue
            initial_hub = passages[0].hub_state_km_km_s
            radial = initial_hub[:3] / np.linalg.norm(initial_hub[:3])
            transverse = initial_hub[3:] - np.dot(initial_hub[3:], radial) * radial
            # The 60 m/s residual is near the first-order optimum for a 1 km
            # powered terminal target.  Detailed Lambert solves test it rather
            # than assuming it is operationally adequate.
            target_position, target_velocity = rotating_site_state(0.0)
            target_transverse = target_velocity - np.dot(target_velocity, radial) * radial
            desired_inertial_tip_speed = max(0.0, float(np.linalg.norm(target_transverse)) + 0.055)
            spin_speed = max(0.0, float(np.linalg.norm(transverse)) - desired_inertial_tip_speed)
            acceleration = spin_speed**2 / tether_length * 1000.0
            if (
                spin_speed > config.MAX_TETHER_TIP_SPEED_KM_S
                or acceleration > config.MAX_TETHER_TIP_ACCEL_M_S2
            ):
                continue
            estimates: list[float] = []
            geometric = 0
            for passage in passages:
                if passage.site_distance_km > config.SITE_CORRIDOR_RADIUS_KM:
                    continue
                geometric += 1
                tip = tether_tip_state(passage.hub_state_km_km_s, tether_length, spin_speed)
                tip_altitude = float(np.linalg.norm(tip.position_km)) - config.MOON_RADIUS_KM
                if tip_altitude <= config.TERMINAL_TARGET_ALTITUDE_KM:
                    continue
                target_position, target_velocity = rotating_site_state(passage.time_s)
                relative = tip.velocity_km_s - target_velocity
                radial_tip = tip.position_km / np.linalg.norm(tip.position_km)
                horizontal = relative - np.dot(relative, radial_tip) * radial_tip
                fall_speed = math.sqrt(
                    max(
                        0.0,
                        2.0
                        * config.MOON_MU_KM3_S2
                        * (
                            1.0
                            / (config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM)
                            - 1.0 / np.linalg.norm(tip.position_km)
                        ),
                    )
                )
                # Calibrated only as a shortlist estimator against the
                # state-based overhead solve; it is never reported as solved Δv.
                estimate = (
                    1.2 * 1000.0 * math.hypot(fall_speed, float(np.linalg.norm(horizontal)))
                    + 4.3 * passage.site_distance_km
                )
                estimates.append(estimate)
            identifier = (
                f"rgt_n{cycles}_hp{int(perilune_altitude)}_"
                f"i{inclination:.3f}_tip{int(release_altitude)}"
            )
            all_rows.append(
                SearchRow(
                    candidate_id=identifier,
                    cycles_per_lunar_month=cycles,
                    perilune_altitude_km=perilune_altitude,
                    apolune_altitude_km=apolune_altitude,
                    inclination_deg=inclination,
                    tether_length_km=tether_length,
                    nominal_tip_altitude_km=release_altitude,
                    tip_rotation_speed_km_s=spin_speed,
                    tip_acceleration_m_s2=acceleration,
                    lunar_capture_dv_m_s_vinf_0_6=(
                        lunar_interface.one_way_dv_m_s_by_vinf[0.6]
                    ),
                    lunar_capture_dv_m_s_vinf_0_8=(
                        lunar_interface.one_way_dv_m_s_by_vinf[0.8]
                    ),
                    lunar_capture_dv_m_s_vinf_1_0=(
                        lunar_interface.one_way_dv_m_s_by_vinf[1.0]
                    ),
                    lunar_departure_dv_m_s_vinf_0_8=(
                        lunar_interface.one_way_dv_m_s_by_vinf[0.8]
                    ),
                    lunar_interface_round_trip_dv_m_s_vinf_0_8=(
                        2.0 * lunar_interface.one_way_dv_m_s_by_vinf[0.8]
                    ),
                    geometric_passages=geometric,
                    estimated_exchanges_under_500_m_s=sum(v <= 500.0 for v in estimates),
                    estimated_exchanges_under_750_m_s=sum(v <= 750.0 for v in estimates),
                    estimated_p95_delta_v_m_s=_upper(estimates, 0.95),
                )
            )
        if grid_index % 100 == 0:
            print(f"screened {grid_index} orbit geometries", flush=True)

    # Preserve alternatives across the event-count frontier instead of using a
    # single opaque weighted score.  At each estimated event count retain the
    # lowest estimated P95, then include the globally best cadence rows.
    by_count: dict[int, list[SearchRow]] = {}
    for row in all_rows:
        by_count.setdefault(row.estimated_exchanges_under_500_m_s, []).append(row)
    shortlist: list[SearchRow] = []
    for count, rows in by_count.items():
        if count <= 0:
            continue
        shortlist.extend(
            sorted(
                rows,
                key=lambda row: (
                    row.estimated_p95_delta_v_m_s,
                    row.tether_length_km,
                    row.tip_acceleration_m_s2,
                ),
            )[:2]
        )
    shortlist.extend(
        sorted(
            all_rows,
            key=lambda row: (
                -row.estimated_exchanges_under_500_m_s,
                row.estimated_p95_delta_v_m_s,
            ),
        )[:20]
    )
    # Retain the capture/departure frontier explicitly.  This prevents the
    # terminal-access objective from discarding eccentric orbits that match an
    # incoming lunar hyperbola more closely.
    shortlist.extend(
        sorted(
            (row for row in all_rows if row.estimated_exchanges_under_750_m_s > 0),
            key=lambda row: (
                row.lunar_capture_dv_m_s_vinf_0_8,
                -row.estimated_exchanges_under_500_m_s,
                -row.estimated_exchanges_under_750_m_s,
                row.estimated_p95_delta_v_m_s,
            ),
        )[:30]
    )
    shortlist.extend(
        sorted(
            (row for row in all_rows if row.estimated_exchanges_under_750_m_s > 0),
            key=lambda row: (
                row.lunar_capture_dv_m_s_vinf_0_8 + row.estimated_p95_delta_v_m_s,
                -row.estimated_exchanges_under_500_m_s,
                -row.estimated_exchanges_under_750_m_s,
            ),
        )[:30]
    )
    # Safety margin and literature anchoring are typed design dimensions, not
    # objectives that may disappear merely because a 30 km nominal tip scores
    # better.  Retain leading rows for every tip-altitude/inclination layer.
    by_design_layer: dict[tuple[float, float], list[SearchRow]] = {}
    for row in all_rows:
        by_design_layer.setdefault(
            (row.nominal_tip_altitude_km, row.inclination_deg), []
        ).append(row)
    for rows in by_design_layer.values():
        shortlist.extend(
            sorted(
                rows,
                key=lambda row: (
                    -row.estimated_exchanges_under_500_m_s,
                    row.estimated_p95_delta_v_m_s,
                    row.tether_length_km,
                ),
            )[:3]
        )
        capture_eligible = [
            row for row in rows if row.estimated_exchanges_under_750_m_s > 0
        ]
        shortlist.extend(
            sorted(
                capture_eligible,
                key=lambda row: (
                    row.lunar_capture_dv_m_s_vinf_0_8,
                    -row.estimated_exchanges_under_750_m_s,
                    row.tether_length_km,
                ),
            )[:2]
        )
    # Explicit low-cycle safety-margin audit.  These higher-tip eccentric rows
    # would otherwise be hidden by their lower-tip siblings before the passive
    # propagation has a chance to test them.
    shortlist.extend(
        row
        for row in all_rows
        if row.cycles_per_lunar_month in {72, 73, 95, 120}
        and abs(row.inclination_deg - config.KAT_LAT_DEG) < 1e-9
        and row.nominal_tip_altitude_km in {90.0, 120.0}
        and 200.0 <= row.perilune_altitude_km <= 400.0
        and row.estimated_exchanges_under_750_m_s > 0
    )
    # Mandatory integrated frontier audit. The EMLEO objective favors the
    # 12--66 cycle high-apolune region while throughput favors faster repeat
    # families; solve the intermediate low-tip rows even when a coarse score
    # would retain only the two extremes.
    shortlist.extend(
        row
        for row in all_rows
        if row.cycles_per_lunar_month
        in {12, 16, 20, 24, 30, 36, 42, 48, 54, 60, 66, 72, 73}
        and abs(row.inclination_deg - config.KAT_LAT_DEG) < 1e-9
        and row.perilune_altitude_km in {100.0, 150.0, 200.0}
        and row.nominal_tip_altitude_km in {5.0, 10.0, 20.0, 30.0}
    )
    unique_shortlist = {row.candidate_id: row for row in shortlist}
    shortlist = list(unique_shortlist.values())
    shortlist = sorted(
        shortlist,
        key=lambda row: (
            -row.estimated_exchanges_under_500_m_s,
            row.estimated_p95_delta_v_m_s,
        ),
    )
    detailed_times = np.array([100.0, 140.0, 180.0, 220.0, 280.0, 360.0, 480.0, 650.0, 850.0])
    for index, row in enumerate(shortlist, start=1):
        passages = passage_cache[
            (row.cycles_per_lunar_month, row.perilune_altitude_km, row.inclination_deg)
        ]
        windows = [
            evaluate_exchange_window(
                passage,
                row.tether_length_km,
                row.tip_rotation_speed_km_s,
                flight_times_s=detailed_times,
            )
            for passage in passages
            if passage.site_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
            and float(np.linalg.norm(passage.hub_state_km_km_s[:3]))
            - config.MOON_RADIUS_KM
            - row.tether_length_km
            > config.TERMINAL_TARGET_ALTITUDE_KM
        ]
        release_values = [window.release.total_delta_v_m_s for window in windows if window.release.feasible]
        capture_values = [window.capture.total_delta_v_m_s for window in windows if window.capture.feasible]
        paired_values = [
            window.bidirectional_delta_v_m_s
            for window in windows
            if window.release.feasible and window.capture.feasible
        ]
        row.solved_exchanges_under_300_m_s = sum(value <= 300.0 for value in paired_values)
        row.solved_exchanges_under_500_m_s = sum(value <= 500.0 for value in paired_values)
        row.solved_exchanges_under_750_m_s = sum(value <= 750.0 for value in paired_values)
        row.solved_release_p50_m_s = _upper(release_values, 0.50)
        row.solved_release_p95_m_s = _upper(release_values, 0.95)
        row.solved_capture_p50_m_s = _upper(capture_values, 0.50)
        row.solved_capture_p95_m_s = _upper(capture_values, 0.95)
        row.solved_bidirectional_p95_m_s = _upper(paired_values, 0.95)
        service_values = [value for value in paired_values if value <= 500.0]
        sub750_values = [value for value in paired_values if value <= 750.0]
        row.solved_service_p50_m_s = _upper(service_values, 0.50)
        row.solved_service_p95_m_s = _upper(service_values, 0.95)
        row.solved_sub750_p50_m_s = _upper(sub750_values, 0.50)
        row.solved_sub750_p95_m_s = _upper(sub750_values, 0.95)
        row.combined_one_way_p50_m_s_vinf_0_8 = (
            row.lunar_capture_dv_m_s_vinf_0_8 + row.solved_service_p50_m_s
        )
        row.combined_one_way_p95_m_s_vinf_0_8 = (
            row.lunar_capture_dv_m_s_vinf_0_8 + row.solved_service_p95_m_s
        )
        row.combined_one_way_sub750_p50_m_s_vinf_0_8 = (
            row.lunar_capture_dv_m_s_vinf_0_8 + row.solved_sub750_p50_m_s
        )
        row.combined_one_way_sub750_p95_m_s_vinf_0_8 = (
            row.lunar_capture_dv_m_s_vinf_0_8 + row.solved_sub750_p95_m_s
        )
        row.detailed_solution = True
        print(
            f"detailed {index}/{len(shortlist)} {row.candidate_id}: "
            f"{row.solved_exchanges_under_500_m_s} exchanges <=500 m/s",
            flush=True,
        )

    _write(output_dir / "tether_access_all_candidates.csv", all_rows)
    _write(
        output_dir / "tether_access_detailed_candidates.csv",
        sorted(
            shortlist,
            key=lambda row: (
                -row.solved_exchanges_under_500_m_s,
                row.solved_bidirectional_p95_m_s,
                row.tether_length_km,
            ),
        ),
    )
    print(f"wrote {len(all_rows)} coarse rows and {len(shortlist)} detailed rows")


if __name__ == "__main__":
    main()
