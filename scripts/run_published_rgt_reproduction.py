#!/usr/bin/env python3
"""Propagate Russell-Lara Table 2 RGT states in GRGM1200B/DE440."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.catalog import RUSSELL_LARA_ROTATING_STATES, published_candidates
from lunar_trade.high_fidelity import (
    DynamicsSettings,
    GRGM1200BGravity,
    LunarDynamics,
    SpiceGeometry,
    closure_metrics,
    osculating_apsides_km,
    propagate,
    published_rotating_state_j2000,
    site_passages_at_pericenters,
    _site_basis_me,
)
from lunar_trade.physics import tli_interface
from lunar_trade.physics import packet_interface
from lunar_trade.packet_targeting import FixedRail, search_fixed_rail_packet_rendezvous
from lunar_trade.reproducibility import reproducibility_metadata
from lunar_trade.tether_access import (
    evaluate_tether_safety_case,
    optimize_terminal_transfer,
    percentile,
    tether_tip_state,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orbit", choices=("a", "b", "c"), default="b")
    parser.add_argument("--months", type=float, default=4.0)
    parser.add_argument("--gravity-degree", type=int, default=50)
    parser.add_argument("--sample-step-s", type=float, default=900.0)
    parser.add_argument("--tether-length-km", type=float, default=180.0)
    parser.add_argument(
        "--stowed-radial-extent-km",
        type=float,
        default=config.DEFAULT_STOWED_RADIAL_EXTENT_KM,
    )
    parser.add_argument("--tip-speed-km-s", type=float, default=1.9012082430391024)
    parser.add_argument("--optimize-tether-grid", action="store_true")
    parser.add_argument("--grid-lengths-km", default="1000,1100,1200,1300,1400,1500")
    parser.add_argument("--grid-tip-speeds-km-s", default="1.0,1.25,1.5,1.75,2.0,2.25,2.5")
    parser.add_argument("--grid-flight-times-s", default="90,300,600,900")
    parser.add_argument("--grid-passage-radius-km", type=float, default=125.0)
    parser.add_argument("--epoch", default="2010 JAN 01 12:00:00 TDB")
    parser.add_argument("--evaluate-packet", action="store_true")
    parser.add_argument("--packet-launch-step-hours", type=float, default=6.0)
    parser.add_argument("--packet-speed-factors", default="0.9,0.95,1.0,1.05,1.1")
    parser.add_argument("--packet-flight-factors", default="0.6,0.75,0.9,1.05,1.2,1.4,1.6")
    parser.add_argument("--output-suffix", default="")
    return parser.parse_args()


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def rail_for_inclination(inclination_deg: float) -> FixedRail:
    cosine_heading = math.cos(math.radians(inclination_deg)) / math.cos(
        math.radians(config.KAT_LAT_DEG)
    )
    cosine_heading = float(np.clip(cosine_heading, -1.0, 1.0))
    north_fraction = math.sqrt(max(0.0, 1.0 - cosine_heading**2))
    return FixedRail(
        azimuth_deg=math.degrees(math.atan2(cosine_heading, north_fraction)),
        elevation_deg=0.0,
    )


def main() -> None:
    args = parse_args()
    candidate_id = {
        "a": "russell_lara_a_73",
        "b": "russell_lara_b_73",
        "c": "russell_lara_c_328",
    }[args.orbit]
    published = RUSSELL_LARA_ROTATING_STATES[candidate_id]
    candidates = {candidate.candidate_id: candidate for candidate in published_candidates()}
    candidate = candidates.get(candidate_id)
    if candidate is None:
        # Orbit A is included as a state reproduction control but is not part
        # of the existing architecture catalog.
        semi_major_axis_km = 5046.738218681
    else:
        semi_major_axis_km = candidate.semi_major_axis_km

    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    state = published_rotating_state_j2000(published, geometry, epoch_et)
    period_s = published.period_days * 86400.0 / published.cycles
    duration_s = args.months * config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    settings = DynamicsSettings(
        gravity_degree=args.gravity_degree,
        sample_step_s=args.sample_step_s,
    )
    dynamics = LunarDynamics(
        geometry,
        epoch_et,
        settings,
        GRGM1200BGravity(args.gravity_degree),
    )
    print(
        f"[{candidate_id}] published Table 2 state; {args.months:.2f} months, "
        f"degree {args.gravity_degree}",
        flush=True,
    )
    trajectory = propagate(
        dynamics,
        state,
        duration_s,
        period_s,
        sample_step_s=args.sample_step_s,
    )
    published_period_s = published.period_days * 86400.0
    period_trajectory = propagate(
        dynamics,
        state,
        published_period_s,
        period_s,
        sample_step_s=args.sample_step_s,
    )
    closure = closure_metrics(
        geometry,
        epoch_et,
        published_period_s,
        state,
        period_trajectory.states_km_km_s[-1],
    )
    passages = site_passages_at_pericenters(dynamics, state, trajectory, period_s)
    near = [
        passage
        for passage in passages
        if passage.surface_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
    ]
    site_radial, _, _ = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
    fixed_site_state = np.concatenate(
        (
            (config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM)
            * site_radial,
            np.zeros(3),
        )
    )

    def target_site_state(elapsed_s: float) -> tuple[np.ndarray, np.ndarray]:
        target = (
            geometry.state_transform("MOON_ME", "J2000", epoch_et + elapsed_s)
            @ fixed_site_state
        )
        return target[:3], target[3:]

    transfers: list[tuple[object, object]] = []
    transfer_by_time: dict[float, tuple[object, object]] = {}
    for passage in near:
        if passage.hub_state_km_km_s is None:
            continue
        tip = tether_tip_state(
            passage.hub_state_km_km_s,
            args.tether_length_km,
            args.tip_speed_km_s,
        )
        pair = (
                optimize_terminal_transfer(
                    "release", tip, passage.time_s, target_site_state
                ),
                optimize_terminal_transfer(
                    "capture", tip, passage.time_s, target_site_state
                ),
            )
        transfers.append(pair)
        transfer_by_time[passage.time_s] = pair
    service_delta_vs = [
        max(release.total_delta_v_m_s, capture.total_delta_v_m_s)
        for release, capture in transfers
        if release.feasible and capture.feasible
    ]
    safety = evaluate_tether_safety_case(
        minimum_hub_radius_km=config.MOON_RADIUS_KM + trajectory.minimum_altitude_km,
        deployed_length_km=args.tether_length_km,
        stowed_radial_extent_km=args.stowed_radial_extent_km,
        minimum_deployed_tip_radius_km=(
            config.MOON_RADIUS_KM
            + trajectory.minimum_altitude_km
            - args.tether_length_km
        ),
    )
    rp, ra = osculating_apsides_km(state)
    lunar_interface = tli_interface(rp, ra)
    month_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    month_count = max(1, math.ceil(args.months - 1e-12))
    near_months = {
        min(month_count - 1, int(passage.time_s // month_s))
        for passage in near
        if passage.time_s < duration_s - 1e-6
    }
    summary = {
        "candidate_id": candidate_id,
        "seed_provenance": "Russell-Lara 2007 Table 2 full rotating Cartesian state",
        "epoch_tdb": args.epoch,
        "gravity_model": "GRGM1200B+DE440 Earth/Sun",
        "gravity_degree": args.gravity_degree,
        "propagation_lunar_months": args.months,
        "published_period_days": published.period_days,
        "initial_osculating_perilune_altitude_km": rp - config.MOON_RADIUS_KM,
        "initial_osculating_apolune_altitude_km": ra - config.MOON_RADIUS_KM,
        "minimum_hub_altitude_km": trajectory.minimum_altitude_km,
        "maximum_hub_altitude_km": trajectory.maximum_altitude_km,
        "impacted": trajectory.impacted,
        "integration_success": trajectory.integration_success,
        "published_period_position_closure_km": closure.position_error_km,
        "published_period_velocity_closure_m_s": closure.velocity_error_m_s,
        "kat_local_minimum_count": len(passages),
        "kat_corridor_passage_count": len(near),
        "months_with_kat_corridor_passage": len(near_months),
        "minimum_kat_surface_distance_km": min(
            (passage.surface_distance_km for passage in passages), default=math.inf
        ),
        "bidirectional_terminal_windows": len(service_delta_vs),
        "bidirectional_terminal_windows_under_500_m_s": sum(
            value <= 500.0 for value in service_delta_vs
        ),
        "bidirectional_terminal_windows_under_750_m_s": sum(
            value <= 750.0 for value in service_delta_vs
        ),
        "bidirectional_terminal_delta_v_p50_m_s": percentile(
            service_delta_vs, 0.50
        ),
        "bidirectional_terminal_delta_v_p95_m_s": percentile(
            service_delta_vs, 0.95
        ),
        "tether_length_km": args.tether_length_km,
        "tip_speed_km_s": args.tip_speed_km_s,
        "deployed_tip_clearance_km": safety.deployed_clearance_km,
        "deployed_tip_clearance_pass": safety.deployed_window_pass,
        "stowed_radial_extent_km": args.stowed_radial_extent_km,
        "retracted_clearance_km": safety.retracted_clearance_km,
        "four_month_retracted_safety_pass": (
            safety.retracted_four_month_pass and args.months >= 4.0
        ),
        "lunar_capture_or_departure_dv_m_s_vinf_0_8": (
            lunar_interface.one_way_dv_m_s_by_vinf[0.8]
        ),
        "lunar_interface_round_trip_dv_m_s_vinf_0_8": (
            2.0 * lunar_interface.one_way_dv_m_s_by_vinf[0.8]
        ),
    }
    if args.evaluate_packet:
        if candidate is None:
            inclination_deg = 70.63797094157
        else:
            inclination_deg = candidate.inclination_deg
        packet_analytic = packet_interface(rp, ra)
        half_packet_period_s = math.pi * math.sqrt(
            (0.5 * (config.MOON_RADIUS_KM + ra)) ** 3
            / config.MOON_MU_KM3_S2
        )
        launch_step_s = args.packet_launch_step_hours * 3600.0
        maximum_launch_s = max(
            launch_step_s, trajectory.times_s[-1] - 1.5 * half_packet_period_s
        )
        launch_times = np.arange(0.0, maximum_launch_s, launch_step_s)
        speed_factors = np.array(
            [float(value) for value in args.packet_speed_factors.split(",")]
        )
        flight_factors = np.array(
            [float(value) for value in args.packet_flight_factors.split(",")]
        )
        packet = search_fixed_rail_packet_rendezvous(
            geometry,
            epoch_et,
            trajectory.times_s,
            trajectory.states_km_km_s,
            rail_for_inclination(inclination_deg),
            launch_times_s=launch_times,
            muzzle_speeds_km_s=packet_analytic.muzzle_speed_km_s * speed_factors,
            flight_times_s=half_packet_period_s * flight_factors,
            minimum_altitude_km=0.0,
        )
        summary.update(
            {
                "fixed_rail_packet_feasible": packet.feasible,
                "fixed_rail_packet_launch_time_days": packet.launch_time_s / 86400.0,
                "fixed_rail_packet_flight_time_hours": packet.flight_time_s / 3600.0,
                "fixed_rail_packet_muzzle_speed_km_s": packet.muzzle_speed_km_s,
                "fixed_rail_packet_correction_dv_m_s": packet.correction_delta_v_m_s,
                "fixed_rail_packet_terminal_dv_m_s": packet.terminal_delta_v_m_s,
                "fixed_rail_packet_total_onboard_dv_m_s": packet.total_onboard_delta_v_m_s,
                "fixed_rail_packet_minimum_altitude_km": min(
                    packet.minimum_ballistic_altitude_km,
                    packet.minimum_transfer_altitude_km,
                ),
                "fixed_rail_packet_rendezvous_position_error_km": (
                    packet.rendezvous_position_error_km
                ),
                "fixed_rail_packet_missed_shot_disposition_verified": (
                    packet.missed_shot_disposition_verified
                ),
            }
        )
    results = REPO_ROOT / "results"
    suffix = f"_{args.output_suffix}" if args.output_suffix else ""
    stem = f"published_rgt_{args.orbit}_reproduction{suffix}"
    write_csv(results / f"{stem}.csv", [summary])
    write_csv(
        results / f"{stem}_passages.csv",
        [
            {
                "time_days": passage.time_s / 86400.0,
                "latitude_deg": passage.latitude_deg,
                "longitude_deg": passage.longitude_deg,
                "hub_altitude_km": passage.altitude_km,
                "kat_surface_distance_km": passage.surface_distance_km,
                "inside_250km_corridor": (
                    passage.surface_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
                ),
                "release_terminal_dv_m_s": (
                    transfer_by_time[passage.time_s][0].total_delta_v_m_s
                    if passage.time_s in transfer_by_time
                    else math.inf
                ),
                "capture_terminal_dv_m_s": (
                    transfer_by_time[passage.time_s][1].total_delta_v_m_s
                    if passage.time_s in transfer_by_time
                    else math.inf
                ),
            }
            for passage in passages
        ],
    )
    if args.optimize_tether_grid:
        lengths = [float(value) for value in args.grid_lengths_km.split(",")]
        tip_speeds = [float(value) for value in args.grid_tip_speeds_km_s.split(",")]
        flight_times = np.array(
            [float(value) for value in args.grid_flight_times_s.split(",")]
        )
        grid_passages = [
            passage
            for passage in passages
            if passage.surface_distance_km <= args.grid_passage_radius_km
            and passage.hub_state_km_km_s is not None
        ]
        grid_rows: list[dict[str, object]] = []
        direct_one_way = lunar_interface.one_way_dv_m_s_by_vinf[0.8]
        for tether_length in lengths:
            print(
                f"[{candidate_id}] tether grid length {tether_length:.0f} km "
                f"({len(grid_passages)} passages)",
                flush=True,
            )
            for tip_speed in tip_speeds:
                values: list[float] = []
                release_values: list[float] = []
                capture_values: list[float] = []
                deployed_clearances: list[float] = []
                for passage in grid_passages:
                    tip = tether_tip_state(
                        passage.hub_state_km_km_s,
                        tether_length,
                        tip_speed,
                    )
                    tip_clearance = (
                        float(np.linalg.norm(tip.position_km))
                        - config.PASSIVE_TIP_CLEARANCE_RADIUS_KM
                    )
                    if tip_clearance < 0.0:
                        continue
                    release = optimize_terminal_transfer(
                        "release",
                        tip,
                        passage.time_s,
                        target_site_state,
                        flight_times_s=flight_times,
                    )
                    capture = optimize_terminal_transfer(
                        "capture",
                        tip,
                        passage.time_s,
                        target_site_state,
                        flight_times_s=flight_times,
                    )
                    if release.feasible and capture.feasible:
                        release_values.append(release.total_delta_v_m_s)
                        capture_values.append(capture.total_delta_v_m_s)
                        values.append(
                            max(release.total_delta_v_m_s, capture.total_delta_v_m_s)
                        )
                        deployed_clearances.append(tip_clearance)
                p50 = percentile(values, 0.50)
                p95 = percentile(values, 0.95)
                grid_rows.append(
                    {
                        "candidate_id": candidate_id,
                        "tether_length_km": tether_length,
                        "tip_speed_km_s": tip_speed,
                        "tip_acceleration_m_s2": 1000.0 * tip_speed**2 / tether_length,
                        "evaluated_kat_passages": len(grid_passages),
                        "bidirectional_windows": len(values),
                        "bidirectional_windows_under_500_m_s": sum(
                            value <= 500.0 for value in values
                        ),
                        "bidirectional_windows_under_750_m_s": sum(
                            value <= 750.0 for value in values
                        ),
                        "release_windows_under_500_m_s": sum(
                            value <= 500.0 for value in release_values
                        ),
                        "release_windows_under_750_m_s": sum(
                            value <= 750.0 for value in release_values
                        ),
                        "capture_windows_under_500_m_s": sum(
                            value <= 500.0 for value in capture_values
                        ),
                        "capture_windows_under_750_m_s": sum(
                            value <= 750.0 for value in capture_values
                        ),
                        "total_directional_windows_under_500_m_s": sum(
                            value <= 500.0 for value in release_values + capture_values
                        ),
                        "total_directional_windows_under_750_m_s": sum(
                            value <= 750.0 for value in release_values + capture_values
                        ),
                        "release_terminal_dv_p50_m_s": percentile(
                            release_values, 0.50
                        ),
                        "capture_terminal_dv_p50_m_s": percentile(
                            capture_values, 0.50
                        ),
                        "bidirectional_terminal_dv_p50_m_s": p50,
                        "bidirectional_terminal_dv_p95_m_s": p95,
                        "minimum_deployed_window_clearance_km": min(
                            deployed_clearances, default=math.inf
                        ),
                        "four_month_retracted_clearance_km": safety.retracted_clearance_km,
                        "four_month_retracted_safety_pass": (
                            safety.retracted_four_month_pass and args.months >= 4.0
                        ),
                        "direct_lunar_one_way_dv_m_s_vinf_0_8": direct_one_way,
                        "terminal_p50_minus_direct_one_way_m_s": p50 - direct_one_way,
                        "terminal_p95_minus_direct_one_way_m_s": p95 - direct_one_way,
                    }
                )
        grid_rows.sort(
            key=lambda row: (
                -int(row["bidirectional_windows_under_500_m_s"]),
                -int(row["bidirectional_windows_under_750_m_s"]),
                -int(row["total_directional_windows_under_500_m_s"]),
                -int(row["total_directional_windows_under_750_m_s"]),
                float(row["bidirectional_terminal_dv_p50_m_s"]),
                float(row["bidirectional_terminal_dv_p95_m_s"]),
            )
        )
        write_csv(
            results / f"published_rgt_{args.orbit}_tether_grid{suffix}.csv",
            grid_rows,
        )
        print("best tether-grid row:", json.dumps(grid_rows[0], indent=2), flush=True)
    manifest = {
        "reproducibility": reproducibility_metadata(
            REPO_ROOT, external_data_files=geometry.kernel_paths
        ),
        "source_model": "LP150Q 50x50 + circular Earth-Moon RTBP",
        "validation_model": "GRGM1200B + DE440 Earth/Sun and lunar orientation",
        "frame_mapping": "published idealized IAU Moon-fixed axes mapped to DE440 MOON_ME",
        "limitations": [
            "No differential correction is applied; this is a seed-reproduction and transfer test.",
            "A KAT corridor passage is geometry, not a solved flexible-tip capture.",
            "Retrieval and both severance trajectories remain unverified.",
        ],
    }
    (results / f"{stem}_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
