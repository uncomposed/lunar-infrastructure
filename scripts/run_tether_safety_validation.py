#!/usr/bin/env python3
"""Four-lunar-month correctionless safety and tether-access validation."""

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
    _site_basis_me,
    closure_metrics,
    correct_velocity_for_site_return,
    kat_perilune_seed_j2000,
    propagate,
    site_passages_at_pericenters,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import (
    orbital_period_seconds,
    resonant_semi_major_axis_km,
    tli_interface,
)
from lunar_trade.reproducibility import reproducibility_metadata
from lunar_trade.tether_access import (
    TwoBodyPassage,
    evaluate_tether_safety_case,
    evaluate_exchange_window,
    passive_tip_clearance_km,
    percentile,
)


DEFAULT_IDS = (
    "rgt_n300_hp200_i9.378_tip30",
    "rgt_n264_hp400_i9.378_tip60",
    "rgt_n240_hp550_i9.378_tip60",
    "rgt_n228_hp600_i9.378_tip60",
    "rgt_n240_hp550_i24.400_tip30",
    "rgt_n240_hp550_i52.207_tip30",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append")
    parser.add_argument("--months", type=float, default=4.0)
    parser.add_argument("--gravity-degree", type=int, default=50)
    parser.add_argument("--correction-degree", type=int, default=20)
    parser.add_argument("--correction-evaluations", type=int, default=8)
    parser.add_argument("--epoch", default="2039 JAN 01 00:00:00 TDB")
    parser.add_argument(
        "--stowed-radial-extent-km",
        type=float,
        default=config.DEFAULT_STOWED_RADIAL_EXTENT_KM,
    )
    parser.add_argument("--navigation-uncertainty-km", type=float, default=0.0)
    parser.add_argument("--reel-rate-km-s", type=float)
    parser.add_argument("--stowed-length-km", type=float, default=0.0)
    parser.add_argument("--time-to-clearance-violation-s", type=float)
    parser.add_argument("--detection-latency-s", type=float)
    parser.add_argument("--decision-latency-s", type=float)
    parser.add_argument("--settling-time-s", type=float)
    parser.add_argument("--distal-severance-verified", action="store_true")
    parser.add_argument("--proximal-severance-verified", action="store_true")
    parser.add_argument(
        "--output-name",
        default="tether_four_month_validation.csv",
        help="Result filename under results/; useful for separate frontier audits.",
    )
    return parser.parse_args()


def read_designs(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["candidate_id"]: row for row in csv.DictReader(handle)}


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    results_dir = REPO_ROOT / "results"
    # Explicit validation may request a coarse-grid row that was not selected
    # by the detailed shortlist. The design state is complete in the coarse
    # CSV; detailed access is recomputed below in the perturbed propagation.
    designs = read_designs(results_dir / "tether_access_all_candidates.csv")
    designs.update(
        read_designs(results_dir / "tether_access_detailed_candidates.csv")
    )
    wanted = tuple(args.candidate or DEFAULT_IDS)
    missing = set(wanted) - set(designs)
    if missing:
        raise SystemExit(f"Candidates not in detailed search output: {sorted(missing)}")

    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    duration_s = args.months * rotation_s
    correction_gravity = GRGM1200BGravity(args.correction_degree)
    validation_gravity = GRGM1200BGravity(args.gravity_degree)
    site_radial, _, _ = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
    target_radius = config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM
    rows: list[dict[str, object]] = []

    for candidate_id in wanted:
        design = designs[candidate_id]
        cycles = int(design["cycles_per_lunar_month"])
        perilune_altitude = float(design["perilune_altitude_km"])
        apolune_altitude = float(design["apolune_altitude_km"])
        inclination = float(design["inclination_deg"])
        tether_length = float(design["tether_length_km"])
        tip_speed = float(design["tip_rotation_speed_km_s"])
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + perilune_altitude
        apolune_radius = config.MOON_RADIUS_KM + apolune_altitude
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        lunar_interface = tli_interface(perilune_radius, apolune_radius)
        capture_dv_0_8 = lunar_interface.one_way_dv_m_s_by_vinf[0.8]
        candidate = OrbitCandidate(
            candidate_id=candidate_id,
            family="generated_two_body_rgt_tether_seed",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=inclination,
            orbits_per_lunar_rotation=float(cycles),
            repeat_ground_track_claim="Exact two-body resonance only before correction",
            stability_evidence="Four-month correctionless numerical test in this run",
        )
        period_s = orbital_period_seconds(semi_major_axis)
        seed = kat_perilune_seed_j2000(candidate, geometry, epoch_et)
        correction_settings = DynamicsSettings(
            gravity_degree=args.correction_degree, sample_step_s=1800.0
        )
        correction_dynamics = LunarDynamics(
            geometry, epoch_et, correction_settings, correction_gravity
        )
        print(f"[{candidate_id}] one-month injection correction", flush=True)
        correction = correct_velocity_for_site_return(
            correction_dynamics,
            seed,
            rotation_s,
            period_s,
            maximum_function_evaluations=args.correction_evaluations,
        )
        settings = DynamicsSettings(
            gravity_degree=args.gravity_degree, sample_step_s=600.0
        )
        dynamics = LunarDynamics(geometry, epoch_et, settings, validation_gravity)
        print(
            f"[{candidate_id}] {args.months:g} correctionless lunar months at degree "
            f"{args.gravity_degree}",
            flush=True,
        )
        trajectory = propagate(
            dynamics,
            correction.corrected_state_km_km_s,
            duration_s,
            period_s,
        )
        closure = closure_metrics(
            geometry,
            epoch_et,
            duration_s,
            correction.corrected_state_km_km_s,
            trajectory.states_km_km_s[-1],
        )
        passive_clearance = passive_tip_clearance_km(
            config.MOON_RADIUS_KM + trajectory.minimum_altitude_km,
            tether_length,
        )
        passages = site_passages_at_pericenters(
            dynamics,
            correction.corrected_state_km_km_s,
            trajectory,
            period_s,
        )
        near = [
            passage
            for passage in passages
            if passage.surface_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
            and passage.hub_state_km_km_s is not None
        ]

        def target_state(time_s: float) -> tuple[np.ndarray, np.ndarray]:
            body_fixed = np.concatenate((target_radius * site_radial, np.zeros(3)))
            inertial = geometry.state_transform(
                "MOON_ME", "J2000", epoch_et + time_s
            ) @ body_fixed
            return inertial[:3], inertial[3:]

        # Unsafe rows still receive access diagnostics; safety is never traded
        # against event count in the promotion gate.
        flight_times = np.array([100.0, 140.0, 180.0, 220.0, 280.0, 360.0, 480.0, 650.0, 850.0])
        windows = [
            evaluate_exchange_window(
                TwoBodyPassage(
                    passage.time_s,
                    np.asarray(passage.hub_state_km_km_s),
                    passage.surface_distance_km,
                ),
                tether_length,
                tip_speed,
                flight_times_s=flight_times,
                target_state=target_state,
            )
            for passage in near
        ]
        paired = [
            window.bidirectional_delta_v_m_s
            for window in windows
            if window.release.feasible and window.capture.feasible
        ]
        service = [value for value in paired if value <= 500.0]
        sub750 = [value for value in paired if value <= 750.0]
        locally_clear_windows = [
            window
            for window in windows
            if window.tip_altitude_km >= config.MIN_RELEASE_ALTITUDE_KM
        ]
        locally_clear_paired = [
            window.bidirectional_delta_v_m_s
            for window in locally_clear_windows
            if window.release.feasible and window.capture.feasible
        ]
        locally_clear_service = [
            value for value in locally_clear_paired if value <= 500.0
        ]
        locally_clear_sub750 = [
            value for value in locally_clear_paired if value <= 750.0
        ]
        legacy_deployed_safety_pass = (
            trajectory.integration_success
            and not trajectory.impacted
            and passive_clearance >= 0.0
        )
        minimum_operational_tip_radius = (
            config.MOON_RADIUS_KM
            + min((window.tip_altitude_km for window in windows), default=-math.inf)
        )
        safety_case = evaluate_tether_safety_case(
            minimum_hub_radius_km=(
                config.MOON_RADIUS_KM + trajectory.minimum_altitude_km
            ),
            deployed_length_km=tether_length,
            stowed_radial_extent_km=args.stowed_radial_extent_km,
            minimum_deployed_tip_radius_km=(
                minimum_operational_tip_radius if windows else None
            ),
            uncertainty_km=args.navigation_uncertainty_km,
            reel_rate_km_s=args.reel_rate_km_s,
            stowed_length_km=args.stowed_length_km,
            time_to_clearance_violation_s=args.time_to_clearance_violation_s,
            detection_latency_s=args.detection_latency_s,
            decision_latency_s=args.decision_latency_s,
            settling_time_s=args.settling_time_s,
            distal_severance_trajectory_safe=(
                True if args.distal_severance_verified else None
            ),
            proximal_severance_trajectory_safe=(
                True if args.proximal_severance_verified else None
            ),
        )
        retracted_safety_pass = (
            trajectory.integration_success
            and not trajectory.impacted
            and safety_case.retracted_four_month_pass
        )
        rows.append(
            {
                "candidate_id": candidate_id,
                "epoch_tdb": args.epoch,
                "gravity_degree": args.gravity_degree,
                "correctionless_lunar_months": args.months,
                "cycles_per_lunar_month": cycles,
                "seed_perilune_altitude_km": perilune_altitude,
                "seed_apolune_altitude_km": apolune_altitude,
                "seed_inclination_deg": inclination,
                "tether_length_km": tether_length,
                "tip_rotation_speed_km_s": tip_speed,
                "lunar_capture_dv_m_s_vinf_0_6": lunar_interface.one_way_dv_m_s_by_vinf[0.6],
                "lunar_capture_dv_m_s_vinf_0_8": capture_dv_0_8,
                "lunar_capture_dv_m_s_vinf_1_0": lunar_interface.one_way_dv_m_s_by_vinf[1.0],
                "lunar_departure_dv_m_s_vinf_0_8": capture_dv_0_8,
                "lunar_interface_round_trip_dv_m_s_vinf_0_8": 2.0 * capture_dv_0_8,
                "injection_correction_dv_m_s": correction.correction_delta_v_m_s,
                "one_month_position_correction_converged": correction.converged,
                "one_month_position_return_miss_km": correction.final_position_error_km,
                "minimum_hub_altitude_km": trajectory.minimum_altitude_km,
                "maximum_hub_altitude_km": trajectory.maximum_altitude_km,
                "passive_tip_clearance_above_global_terrain_margin_km": passive_clearance,
                "stowed_radial_extent_km": args.stowed_radial_extent_km,
                "navigation_and_model_uncertainty_km": args.navigation_uncertainty_km,
                "retracted_clearance_above_global_terrain_margin_km": safety_case.retracted_clearance_km,
                "minimum_operational_nadir_tip_clearance_km": safety_case.deployed_clearance_km,
                "deployed_window_rigid_geometry_gate": safety_case.deployed_window_pass,
                "retrieval_time_required_s": safety_case.retrieval_time_required_s,
                "retrieval_time_available_s": safety_case.retrieval_time_available_s,
                "retrieval_abort_gate": safety_case.retrieval_abort_pass,
                "distal_severance_trajectory_verified": safety_case.distal_severance_trajectory_safe,
                "proximal_severance_trajectory_verified": safety_case.proximal_severance_trajectory_safe,
                "severance_gate": safety_case.severance_verified,
                "hub_impacted": trajectory.impacted,
                "integration_success": trajectory.integration_success,
                "end_position_closure_km": closure.position_error_km,
                "end_velocity_closure_m_s": closure.velocity_error_m_s,
                "near_kat_passages": len(near),
                "bidirectional_exchanges_under_300_m_s": sum(value <= 300.0 for value in paired),
                "bidirectional_exchanges_under_500_m_s": len(service),
                "bidirectional_exchanges_under_750_m_s": sum(value <= 750.0 for value in paired),
                "minimum_selected_tip_altitude_km": config.MIN_RELEASE_ALTITUDE_KM,
                "locally_clear_bidirectional_exchanges_under_500_m_s": len(locally_clear_service),
                "locally_clear_bidirectional_exchanges_under_750_m_s": len(locally_clear_sub750),
                "locally_clear_service_delta_v_p50_m_s": percentile(locally_clear_service, 0.50),
                "locally_clear_service_delta_v_p95_m_s": percentile(locally_clear_service, 0.95),
                "service_delta_v_p50_m_s": percentile(service, 0.50),
                "service_delta_v_p95_m_s": percentile(service, 0.95),
                "sub750_terminal_delta_v_p50_m_s": percentile(sub750, 0.50),
                "sub750_terminal_delta_v_p95_m_s": percentile(sub750, 0.95),
                "combined_one_way_delta_v_p50_m_s_vinf_0_8": (
                    capture_dv_0_8 + percentile(service, 0.50)
                ),
                "combined_one_way_delta_v_p95_m_s_vinf_0_8": (
                    capture_dv_0_8 + percentile(service, 0.95)
                ),
                "combined_one_way_sub750_delta_v_p50_m_s_vinf_0_8": (
                    capture_dv_0_8 + percentile(sub750, 0.50)
                ),
                "combined_one_way_sub750_delta_v_p95_m_s_vinf_0_8": (
                    capture_dv_0_8 + percentile(sub750, 0.95)
                ),
                "four_month_passive_safety_gate": legacy_deployed_safety_pass,
                "four_month_retracted_safety_gate": retracted_safety_pass,
                "retracted_access_screen_500_m_s": (
                    retracted_safety_pass and correction.converged and bool(service)
                ),
                "retracted_access_screen_750_m_s": (
                    retracted_safety_pass and correction.converged and bool(sub750)
                ),
                "reduced_clearance_safety_promotion_gate": (
                    retracted_safety_pass
                    and safety_case.reduced_clearance_promotion_pass
                ),
                "reduced_clearance_promotion_gate_500_m_s": (
                    retracted_safety_pass
                    and safety_case.reduced_clearance_promotion_pass
                    and correction.converged
                    and bool(service)
                ),
                "reduced_clearance_promotion_gate_750_m_s": (
                    retracted_safety_pass
                    and safety_case.reduced_clearance_promotion_pass
                    and correction.converged
                    and bool(sub750)
                ),
                "promotion_gate_500_m_s": (
                    legacy_deployed_safety_pass and correction.converged and bool(service)
                ),
                "promotion_gate_750_m_s": (
                    legacy_deployed_safety_pass and correction.converged and bool(sub750)
                ),
                "promotion_gate": (
                    legacy_deployed_safety_pass and correction.converged and bool(service)
                ),
            }
        )
        write_csv(results_dir / args.output_name, rows)
        print(
            f"[{candidate_id}] deployed/retracted clearance "
            f"{passive_clearance:.1f}/{safety_case.retracted_clearance_km:.1f} km; "
            f"events <=500/750 m/s {len(service)}/{len(sub750)}",
            flush=True,
        )

    write_csv(results_dir / args.output_name, rows)
    manifest = {
        "reproducibility": reproducibility_metadata(
            REPO_ROOT, external_data_files=geometry.kernel_paths
        ),
        "epoch_tdb": args.epoch,
        "gravity_model": "GRGM1200B",
        "gravity_degree": args.gravity_degree,
        "third_bodies": ["Earth", "Sun"],
        "correctionless_lunar_months": args.months,
        "candidate_ids": list(wanted),
        "passive_tip_terrain_envelope_km": config.LOLA_GLOBAL_MAX_ELEVATION_KM,
        "passive_tip_engineering_margin_km": config.PASSIVE_TIP_TERRAIN_MARGIN_KM,
        "retracted_safe_haven": {
            "stowed_radial_extent_km": args.stowed_radial_extent_km,
            "navigation_and_model_uncertainty_km": args.navigation_uncertainty_km,
        },
        "active_abort_inputs": {
            "reel_rate_km_s": args.reel_rate_km_s,
            "stowed_length_km": args.stowed_length_km,
            "time_to_clearance_violation_s": args.time_to_clearance_violation_s,
            "detection_latency_s": args.detection_latency_s,
            "decision_latency_s": args.decision_latency_s,
            "settling_time_s": args.settling_time_s,
        },
        "severance_evidence": {
            "distal_trajectory_verified": args.distal_severance_verified,
            "proximal_trajectory_verified": args.proximal_severance_verified,
        },
        "limitations": [
            "Initial velocity correction targets one-month position, not six-state periodicity.",
            "Rigid nadir-event tip kinematics; no flexible tether or libration dynamics.",
            "Each opportunity assumes tether phase can place the tip at nadir; reset and phase-control feasibility are not solved.",
            "Terminal arcs use spherical-Moon impulsive Lambert transfers.",
            "No finite burns, navigation dispersions, capture loads, or reset-time constraints.",
            "A retracted-clearance pass is not reduced-clearance promotion; retrieval and both severance trajectories require separate affirmative evidence.",
        ],
    }
    manifest_name = Path(args.output_name).with_suffix("").name + "_manifest.json"
    (results_dir / manifest_name).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
