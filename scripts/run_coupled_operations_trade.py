#!/usr/bin/env python3
"""Couple full-state lunar-hub control to fixed-rail packet rendezvous."""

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
from lunar_trade.high_fidelity import (
    DynamicsSettings,
    GRGM1200BGravity,
    LunarDynamics,
    SpiceGeometry,
    correct_full_state_periodic_initial_condition,
    kat_perilune_seed_j2000,
    run_full_state_repeat_controller,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.packet_targeting import FixedRail, search_fixed_rail_packet_rendezvous
from lunar_trade.physics import (
    orbital_period_seconds,
    packet_interface,
    resonant_semi_major_axis_km,
    tli_interface,
)
from lunar_trade.reproducibility import reproducibility_metadata


DEFAULT_IDS = (
    "rgt_n73_hp300_i9.378_tip120",
    "rgt_n95_hp300_i9.378_tip120",
    "rgt_n240_hp550_i9.378_tip60",
    "rgt_n300_hp200_i9.378_tip30",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append")
    parser.add_argument("--control-months", type=int, default=4)
    parser.add_argument("--gravity-degree", type=int, default=20)
    parser.add_argument("--correction-evaluations", type=int, default=10)
    parser.add_argument("--periodic-correction-evaluations", type=int, default=8)
    parser.add_argument("--maximum-start-burn-component-m-s", type=float, default=50.0)
    parser.add_argument("--maximum-terminal-burn-m-s", type=float, default=100.0)
    parser.add_argument("--epoch", default="2039 JAN 01 00:00:00 TDB")
    parser.add_argument("--epoch-phase-lunar-month", type=float, default=0.0)
    parser.add_argument("--packet-launch-step-hours", type=float, default=12.0)
    parser.add_argument("--output-name", default="coupled_operations_trade.csv")
    return parser.parse_args()


def read_designs(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["candidate_id"]: row for row in csv.DictReader(handle)}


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
    azimuth_deg = math.degrees(math.atan2(cosine_heading, north_fraction))
    return FixedRail(azimuth_deg=azimuth_deg, elevation_deg=0.0)


def main() -> None:
    args = parse_args()
    results_dir = REPO_ROOT / "results"
    designs = read_designs(results_dir / "tether_access_detailed_candidates.csv")
    wanted = tuple(args.candidate or DEFAULT_IDS)
    missing = set(wanted) - set(designs)
    if missing:
        raise SystemExit(f"Candidates not in detailed search output: {sorted(missing)}")

    geometry = SpiceGeometry()
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    epoch_et = (
        geometry.ephemeris_time(args.epoch)
        + args.epoch_phase_lunar_month * rotation_s
    )
    settings = DynamicsSettings(
        gravity_degree=args.gravity_degree,
        sample_step_s=900.0,
    )
    gravity = GRGM1200BGravity(args.gravity_degree)
    rows: list[dict[str, object]] = []
    burn_rows: list[dict[str, object]] = []

    for candidate_id in wanted:
        design = designs[candidate_id]
        cycles = int(design["cycles_per_lunar_month"])
        perilune_altitude = float(design["perilune_altitude_km"])
        apolune_altitude = float(design["apolune_altitude_km"])
        inclination = float(design["inclination_deg"])
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + perilune_altitude
        apolune_radius = config.MOON_RADIUS_KM + apolune_altitude
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        candidate = OrbitCandidate(
            candidate_id=candidate_id,
            family="generated_two_body_rgt_tether_seed",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=inclination,
            orbits_per_lunar_rotation=float(cycles),
            repeat_ground_track_claim="Controlled full-state return evaluated in this run",
            stability_evidence="GRGM1200B/DE440 controlled propagation",
        )
        period_s = orbital_period_seconds(semi_major_axis)
        seed = kat_perilune_seed_j2000(candidate, geometry, epoch_et)

        def dynamics_factory(et: float) -> LunarDynamics:
            return LunarDynamics(geometry, et, settings, gravity)

        print(f"[{candidate_id}] full-state periodic initial-condition correction", flush=True)
        periodic_correction = correct_full_state_periodic_initial_condition(
            dynamics_factory(epoch_et),
            seed,
            rotation_s,
            period_s,
            maximum_function_evaluations=args.periodic_correction_evaluations,
        )
        print(
            f"[{candidate_id}] {args.control_months}-month full-state control",
            flush=True,
        )
        controlled = run_full_state_repeat_controller(
            dynamics_factory,
            periodic_correction.corrected_state_km_km_s,
            epoch_et,
            rotation_s,
            args.control_months,
            period_s,
            maximum_function_evaluations=args.correction_evaluations,
            maximum_start_burn_component_m_s=(
                args.maximum_start_burn_component_m_s
            ),
            maximum_terminal_burn_m_s=args.maximum_terminal_burn_m_s,
            sample_step_s=900.0,
        )
        ephemeris_path = results_dir / f"hub_ephemeris_{candidate_id}.csv"
        write_csv(
            ephemeris_path,
            [
                {
                    "time_s": time_s,
                    "x_j2000_km": state[0],
                    "y_j2000_km": state[1],
                    "z_j2000_km": state[2],
                    "vx_j2000_km_s": state[3],
                    "vy_j2000_km_s": state[4],
                    "vz_j2000_km_s": state[5],
                }
                for time_s, state in zip(
                    controlled.times_s, controlled.states_km_km_s
                )
            ],
        )
        for burn in controlled.burns:
            burn_rows.append(
                {
                    "candidate_id": candidate_id,
                    "time_s": burn.time_s,
                    "burn_type": burn.burn_type,
                    "dv_x_j2000_m_s": burn.delta_v_j2000_m_s[0],
                    "dv_y_j2000_m_s": burn.delta_v_j2000_m_s[1],
                    "dv_z_j2000_m_s": burn.delta_v_j2000_m_s[2],
                    "magnitude_m_s": burn.magnitude_m_s,
                }
            )

        analytic_packet = packet_interface(perilune_radius, apolune_radius)
        half_packet_period_s = math.pi * math.sqrt(
            (0.5 * (config.MOON_RADIUS_KM + apolune_radius)) ** 3
            / config.MOON_MU_KM3_S2
        )
        maximum_launch_time = min(
            rotation_s,
            controlled.times_s[-1] - 1.5 * half_packet_period_s,
        )
        launch_step_s = args.packet_launch_step_hours * 3600.0
        launch_times = np.arange(0.0, max(launch_step_s, maximum_launch_time), launch_step_s)
        muzzle_speeds = analytic_packet.muzzle_speed_km_s * np.array(
            [0.97, 0.985, 1.0, 1.015, 1.03]
        )
        flight_times = half_packet_period_s * np.array([0.75, 1.0, 1.25, 1.5])
        rail = rail_for_inclination(inclination)
        print(
            f"[{candidate_id}] fixed rail {rail.azimuth_deg:.2f} deg azimuth, "
            f"{len(launch_times)} launch phases",
            flush=True,
        )
        packet = search_fixed_rail_packet_rendezvous(
            geometry,
            epoch_et,
            controlled.times_s,
            controlled.states_km_km_s,
            rail,
            launch_times_s=launch_times,
            muzzle_speeds_km_s=muzzle_speeds,
            flight_times_s=flight_times,
            minimum_altitude_km=0.0,
        )
        lunar_interface = tli_interface(perilune_radius, apolune_radius)
        control_years = args.control_months * config.MOON_SIDEREAL_PERIOD_DAYS / 365.25
        rows.append(
            {
                "candidate_id": candidate_id,
                "cycles_per_lunar_month": cycles,
                "perilune_altitude_km": perilune_altitude,
                "apolune_altitude_km": apolune_altitude,
                "inclination_deg": inclination,
                "tether_length_km": float(design["tether_length_km"]),
                "capture_or_departure_dv_m_s_vinf_0_8": (
                    lunar_interface.one_way_dv_m_s_by_vinf[0.8]
                ),
                "terminal_exchange_under500_p50_m_s": float(
                    design["solved_service_p50_m_s"]
                ),
                "terminal_exchange_under500_p95_m_s": float(
                    design["solved_service_p95_m_s"]
                ),
                "terminal_exchange_under750_p50_m_s": float(
                    design["solved_sub750_p50_m_s"]
                ),
                "terminal_exchange_under750_p95_m_s": float(
                    design["solved_sub750_p95_m_s"]
                ),
                "solved_exchanges_under_500_per_lunar_month": int(
                    design["solved_exchanges_under_500_m_s"]
                ),
                "solved_exchanges_under_750_per_lunar_month": int(
                    design["solved_exchanges_under_750_m_s"]
                ),
                "full_state_control_months": args.control_months,
                "periodic_correction_converged": periodic_correction.converged,
                "periodic_seed_position_change_km": periodic_correction.initial_position_change_km,
                "periodic_seed_velocity_change_m_s": periodic_correction.initial_velocity_change_m_s,
                "periodic_initial_position_closure_km": periodic_correction.initial_position_closure_km,
                "periodic_initial_velocity_closure_m_s": periodic_correction.initial_velocity_closure_m_s,
                "periodic_final_position_closure_km": periodic_correction.final_position_closure_km,
                "periodic_final_velocity_closure_m_s": periodic_correction.final_velocity_closure_m_s,
                "full_state_control_total_dv_m_s": controlled.total_delta_v_m_s,
                "full_state_control_equivalent_dv_m_s_year": (
                    controlled.total_delta_v_m_s / control_years
                ),
                "full_state_control_burn_count": controlled.burn_count,
                "full_state_max_position_miss_km": max(
                    controlled.interval_position_misses_km, default=math.inf
                ),
                "full_state_max_preburn_velocity_miss_m_s": max(
                    controlled.interval_preburn_velocity_misses_m_s,
                    default=math.inf,
                ),
                "full_state_controllable_with_burn_caps": controlled.controllable,
                "controlled_minimum_hub_altitude_km": controlled.minimum_altitude_km,
                "controlled_hub_impacted": controlled.impacted,
                "rail_azimuth_deg_clockwise_from_north": rail.azimuth_deg,
                "rail_elevation_deg": rail.elevation_deg,
                "analytic_packet_muzzle_speed_km_s": analytic_packet.muzzle_speed_km_s,
                "analytic_packet_cleanup_dv_p95_m_s": analytic_packet.continuous_dv_p95_m_s,
                "fixed_rail_solution_feasible": packet.feasible,
                "fixed_rail_muzzle_speed_km_s": packet.muzzle_speed_km_s,
                "fixed_rail_launch_time_days": packet.launch_time_s / 86400.0,
                "fixed_rail_flight_time_hours": packet.flight_time_s / 3600.0,
                "fixed_rail_correction_dv_m_s": packet.correction_delta_v_m_s,
                "fixed_rail_terminal_dv_m_s": packet.terminal_delta_v_m_s,
                "fixed_rail_total_onboard_dv_m_s": packet.total_onboard_delta_v_m_s,
                "fixed_rail_minimum_altitude_km": min(
                    packet.minimum_ballistic_altitude_km,
                    packet.minimum_transfer_altitude_km,
                ),
                "fixed_rail_rendezvous_position_error_km": packet.rendezvous_position_error_km,
                "missed_shot_disposition_verified": packet.missed_shot_disposition_verified,
                "operations_promotion_gate": (
                    periodic_correction.converged
                    and controlled.controllable
                    and packet.feasible
                    and packet.missed_shot_disposition_verified
                ),
            }
        )
        write_csv(results_dir / args.output_name, rows)
        burn_name = Path(args.output_name).with_suffix("").name + "_burns.csv"
        write_csv(results_dir / burn_name, burn_rows)
        print(
            f"[{candidate_id}] control {controlled.total_delta_v_m_s:.1f} m/s; "
            f"packet {packet.total_onboard_delta_v_m_s:.1f} m/s",
            flush=True,
        )

    manifest = {
        "reproducibility": reproducibility_metadata(
            REPO_ROOT, external_data_files=geometry.kernel_paths
        ),
        "epoch_tdb": args.epoch,
        "epoch_phase_lunar_month": args.epoch_phase_lunar_month,
        "gravity_model": "GRGM1200B",
        "gravity_degree": args.gravity_degree,
        "control_lunar_months": args.control_months,
        "candidate_ids": list(wanted),
        "packet_model": (
            "fixed MOON_ME rail; point-mass ballistic coast; one Lambert correction "
            "and terminal velocity match to controlled numerical hub ephemeris"
        ),
        "promotion_withheld_because": [
            "packet arcs do not yet use the full force model",
            "finite burns and navigation dispersions are not modeled",
            "missed-shot terrain impact footprints are not verified",
            "tether capture/release momentum recovery and flexible reeling are not in the control ledger",
        ],
    }
    manifest_name = Path(args.output_name).with_suffix("").name + "_manifest.json"
    (results_dir / manifest_name).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
