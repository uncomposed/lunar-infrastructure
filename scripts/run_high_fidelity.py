#!/usr/bin/env python3
"""Validate promoted lunar-orbit families under GRGM1200B and DE440."""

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
    CorrectionResult,
    SpiceGeometry,
    closure_metrics,
    correct_velocity_for_site_return,
    kat_perilune_seed_j2000,
    propagate,
    promoted_candidates,
    run_monthly_targeting_controller,
    site_passages_at_pericenters,
    target_site_position_j2000,
)
from lunar_trade.physics import orbital_period_seconds
from lunar_trade.reproducibility import reproducibility_metadata
from lunar_trade.search import build_candidate_catalog


EPOCH_UTC = "2039 JAN 01 00:00:00 TDB"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate",
        action="append",
        help="Candidate ID to run; repeat for several. Defaults to all promoted cases.",
    )
    parser.add_argument("--months", type=float, default=1.0)
    parser.add_argument("--maintenance-months", type=int, default=0)
    parser.add_argument("--gravity-degree", type=int, default=50)
    parser.add_argument("--correction-degree", type=int, default=20)
    parser.add_argument("--correction-evaluations", type=int, default=8)
    parser.add_argument(
        "--correct-all",
        action="store_true",
        help="Also correct element-only published/control cases (expensive and not reproductions).",
    )
    parser.add_argument("--convergence-days", type=float, default=3.0)
    parser.add_argument(
        "--convergence-degrees", default="20,50,100", help="Comma-separated degrees"
    )
    parser.add_argument("--epoch", default=EPOCH_UTC)
    return parser.parse_args()


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    degrees = sorted({int(value) for value in args.convergence_degrees.split(",")})
    if args.gravity_degree not in degrees:
        degrees.append(args.gravity_degree)
        degrees.sort()

    all_candidates = build_candidate_catalog()
    candidates = promoted_candidates(all_candidates)
    if args.candidate:
        wanted = set(args.candidate)
        candidates = [item for item in all_candidates if item.candidate_id in wanted]
        missing = wanted - {item.candidate_id for item in candidates}
        if missing:
            raise SystemExit(f"Unknown candidate IDs: {sorted(missing)}")

    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(exist_ok=True)
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    lunar_rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    duration_s = args.months * lunar_rotation_s
    convergence_duration_s = args.convergence_days * 86400.0
    gravity_models = {degree: GRGM1200BGravity(degree) for degree in degrees}

    orbit_rows: list[dict[str, object]] = []
    passage_rows: list[dict[str, object]] = []
    convergence_rows: list[dict[str, object]] = []
    maintenance_rows: list[dict[str, object]] = []

    for candidate in candidates:
        print(f"[{candidate.candidate_id}] constructing KAT-perilune seed", flush=True)
        period_s = orbital_period_seconds(candidate.semi_major_axis_km)
        seed = kat_perilune_seed_j2000(candidate, geometry, epoch_et)
        correction_settings = DynamicsSettings(
            gravity_degree=args.correction_degree,
            sample_step_s=1800.0,
        )
        correction_gravity = gravity_models.get(args.correction_degree)
        if correction_gravity is None:
            correction_gravity = GRGM1200BGravity(args.correction_degree)
        correction_dynamics = LunarDynamics(
            geometry, epoch_et, correction_settings, correction_gravity
        )
        if candidate.source_class == "generated_seed" or args.correct_all:
            print(
                f"[{candidate.candidate_id}] correcting one-month KAT return at degree "
                f"{args.correction_degree}",
                flush=True,
            )
            correction = correct_velocity_for_site_return(
                correction_dynamics,
                seed,
                lunar_rotation_s,
                period_s,
                maximum_function_evaluations=args.correction_evaluations,
            )
        else:
            print(
                f"[{candidate.candidate_id}] propagation-only element control; correction skipped",
                flush=True,
            )
            check = propagate(
                correction_dynamics,
                seed,
                lunar_rotation_s,
                period_s,
                sample_step_s=3600.0,
            )
            target = target_site_position_j2000(
                geometry,
                epoch_et + lunar_rotation_s,
                float(np.linalg.norm(seed[:3])),
            )
            miss = float(np.linalg.norm(check.states_km_km_s[-1, :3] - target))
            correction = CorrectionResult(
                corrected_state_km_km_s=seed,
                correction_delta_v_m_s=0.0,
                iterations=0,
                initial_position_error_km=miss,
                final_position_error_km=miss,
                converged=False,
            )
        corrected_state = correction.corrected_state_km_km_s
        validation_settings = DynamicsSettings(gravity_degree=args.gravity_degree)
        validation_dynamics = LunarDynamics(
            geometry,
            epoch_et,
            validation_settings,
            gravity_models[args.gravity_degree],
        )
        print(
            f"[{candidate.candidate_id}] propagating {args.months:.2f} lunar months "
            f"at degree {args.gravity_degree}",
            flush=True,
        )
        trajectory = propagate(
            validation_dynamics,
            corrected_state,
            duration_s,
            period_s,
        )
        closure = closure_metrics(
            geometry,
            epoch_et,
            duration_s,
            corrected_state,
            trajectory.states_km_km_s[-1],
        )
        passages = site_passages_at_pericenters(
            validation_dynamics,
            corrected_state,
            trajectory,
            period_s,
        )
        near_passages = [
            passage
            for passage in passages
            if passage.surface_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
        ]
        expected_month_bins = max(1, math.ceil(args.months - 1e-12))
        covered_month_bins = {
            min(expected_month_bins - 1, int(passage.time_s // lunar_rotation_s))
            for passage in near_passages
            if passage.time_s < duration_s - 1e-6
        }
        corridor_month_coverage = len(covered_month_bins) / expected_month_bins
        pass_distances = [passage.surface_distance_km for passage in passages]
        orbit_rows.append(
            {
                "candidate_id": candidate.candidate_id,
                "epoch_tdb": args.epoch,
                "gravity_model": "GRGM1200B",
                "gravity_degree": args.gravity_degree,
                "earth_third_body": True,
                "sun_third_body": True,
                "propagation_lunar_months": args.months,
                "seed_perilune_altitude_km": (
                    candidate.semi_major_axis_km * (1.0 - candidate.eccentricity)
                    - config.MOON_RADIUS_KM
                ),
                "seed_apolune_altitude_km": (
                    candidate.semi_major_axis_km * (1.0 + candidate.eccentricity)
                    - config.MOON_RADIUS_KM
                ),
                "seed_inclination_deg": candidate.inclination_deg,
                "correction_degree": args.correction_degree,
                "initial_return_miss_km": correction.initial_position_error_km,
                "corrected_return_miss_km": correction.final_position_error_km,
                "seed_correction_dv_m_s": correction.correction_delta_v_m_s,
                "correction_converged": correction.converged,
                "correction_function_evaluations": correction.iterations,
                "minimum_altitude_km": trajectory.minimum_altitude_km,
                "maximum_altitude_km": trajectory.maximum_altitude_km,
                "impacted": trajectory.impacted,
                "integration_success": trajectory.integration_success,
                "pericenter_count": len(passages),
                "near_kat_access_count": len(near_passages),
                "months_with_kat_corridor_passage": len(covered_month_bins),
                "kat_corridor_month_coverage_fraction": corridor_month_coverage,
                "last_kat_corridor_passage_days": max(
                    (passage.time_s / 86400.0 for passage in near_passages),
                    default=-math.inf,
                ),
                "minimum_kat_distance_km": min(pass_distances, default=math.inf),
                "median_kat_distance_km": float(
                    np.median(pass_distances) if pass_distances else math.inf
                ),
                "end_position_closure_km": closure.position_error_km,
                "end_velocity_closure_m_s": closure.velocity_error_m_s,
                "end_latitude_error_deg": closure.latitude_error_deg,
                "end_longitude_error_deg": closure.longitude_error_deg,
                "end_altitude_error_km": closure.altitude_error_km,
                "function_evaluations": trajectory.function_evaluations,
                "safety_gate_pass": (
                    trajectory.integration_success
                    and not trajectory.impacted
                    and trajectory.minimum_altitude_km >= 75.0
                ),
                "site_access_gate_pass": corridor_month_coverage >= 1.0 - 1e-12,
                "full_state_repeat_gate_pass": (
                    correction.converged
                    and closure.position_error_km <= config.SITE_CORRIDOR_RADIUS_KM
                    and closure.velocity_error_m_s <= 10.0
                ),
                "promotion_gate_pass": (
                    trajectory.integration_success
                    and not trajectory.impacted
                    and trajectory.minimum_altitude_km >= 75.0
                    and corridor_month_coverage >= 1.0 - 1e-12
                    and correction.converged
                    and closure.position_error_km <= config.SITE_CORRIDOR_RADIUS_KM
                    and closure.velocity_error_m_s <= 10.0
                ),
                "seed_provenance": "element-only candidate reoriented to KAT at perilune",
            }
        )
        for passage in passages:
            passage_rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "time_days": passage.time_s / 86400.0,
                    "latitude_deg": passage.latitude_deg,
                    "longitude_deg": passage.longitude_deg,
                    "altitude_km": passage.altitude_km,
                    "kat_surface_distance_km": passage.surface_distance_km,
                    "inside_250km_corridor": (
                        passage.surface_distance_km <= config.SITE_CORRIDOR_RADIUS_KM
                    ),
                }
            )

        print(
            f"[{candidate.candidate_id}] gravity-degree convergence for "
            f"{args.convergence_days:.1f} days",
            flush=True,
        )
        convergence_finals: dict[int, np.ndarray] = {}
        convergence_trajectories = {}
        for degree in degrees:
            settings = DynamicsSettings(gravity_degree=degree, sample_step_s=1800.0)
            dynamics = LunarDynamics(geometry, epoch_et, settings, gravity_models[degree])
            result = propagate(
                dynamics,
                corrected_state,
                convergence_duration_s,
                period_s,
                sample_step_s=1800.0,
            )
            convergence_finals[degree] = result.states_km_km_s[-1]
            convergence_trajectories[degree] = result
        reference_degree = max(degrees)
        reference_final = convergence_finals[reference_degree]
        for degree in degrees:
            result = convergence_trajectories[degree]
            convergence_rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "duration_days": args.convergence_days,
                    "gravity_degree": degree,
                    "reference_degree": reference_degree,
                    "final_position_difference_km": float(
                        np.linalg.norm(
                            convergence_finals[degree][:3] - reference_final[:3]
                        )
                    ),
                    "final_velocity_difference_m_s": 1000.0
                    * float(
                        np.linalg.norm(
                            convergence_finals[degree][3:] - reference_final[3:]
                        )
                    ),
                    "minimum_altitude_km": result.minimum_altitude_km,
                    "maximum_altitude_km": result.maximum_altitude_km,
                    "impacted": result.impacted,
                }
            )

        if args.maintenance_months > 0:
            print(
                f"[{candidate.candidate_id}] comparing maintenance controllers for "
                f"{args.maintenance_months} months",
                flush=True,
            )

            def dynamics_factory(et: float) -> LunarDynamics:
                return LunarDynamics(
                    geometry,
                    et,
                    validation_settings,
                    gravity_models[args.gravity_degree],
                )

            for strategy in ("uncontrolled", "fixed_cadence", "event_triggered"):
                maintenance = run_monthly_targeting_controller(
                    dynamics_factory,
                    corrected_state,
                    epoch_et,
                    lunar_rotation_s,
                    args.maintenance_months,
                    period_s,
                    strategy=strategy,
                )
                maintenance_rows.append(
                    {
                        "candidate_id": candidate.candidate_id,
                        "strategy": maintenance.strategy,
                        "simulated_months": args.maintenance_months,
                        "total_delta_v_m_s": maintenance.total_delta_v_m_s,
                        "equivalent_delta_v_per_year_m_s": (
                            maintenance.equivalent_delta_v_per_year_m_s
                        ),
                        "burn_count": maintenance.burn_count,
                        "maximum_target_miss_km": maintenance.maximum_target_miss_km,
                        "final_target_miss_km": maintenance.final_target_miss_km,
                        "impacted": maintenance.impacted,
                    }
                )

        # Preserve completed candidates if a later, more expensive case is
        # interrupted.  These are deterministic rewrites, not partial rows.
        write_csv(results_dir / "high_fidelity_orbits.csv", orbit_rows)
        write_csv(results_dir / "high_fidelity_site_passages.csv", passage_rows)
        write_csv(results_dir / "gravity_degree_convergence.csv", convergence_rows)
        if maintenance_rows:
            write_csv(results_dir / "stationkeeping_comparison.csv", maintenance_rows)

    write_csv(results_dir / "high_fidelity_orbits.csv", orbit_rows)
    write_csv(results_dir / "high_fidelity_site_passages.csv", passage_rows)
    write_csv(results_dir / "gravity_degree_convergence.csv", convergence_rows)
    if maintenance_rows:
        write_csv(results_dir / "stationkeeping_comparison.csv", maintenance_rows)
    run_manifest = {
        "reproducibility": reproducibility_metadata(
            REPO_ROOT, external_data_files=geometry.kernel_paths
        ),
        "epoch_tdb": args.epoch,
        "gravity_model": "GRGM1200B",
        "gravity_degree": args.gravity_degree,
        "correction_degree": args.correction_degree,
        "correction_function_evaluation_limit": args.correction_evaluations,
        "convergence_degrees": degrees,
        "convergence_days": args.convergence_days,
        "propagation_lunar_months": args.months,
        "maintenance_months": args.maintenance_months,
        "third_bodies": ["Earth", "Sun"],
        "ephemeris": "DE440s",
        "lunar_orientation": "moon_pa_de440_200625",
        "site_frame": "MOON_ME_DE440_ME421 alias MOON_ME",
        "gravity_frame": "MOON_PA_DE440 alias MOON_PA",
        "candidate_ids": [item.candidate_id for item in candidates],
        "limitations": [
            "Catalog entries provide elements, not published Cartesian states.",
            "Every candidate is newly oriented to KAT at initial perilune.",
            "Velocity single-shooting targets position, not full-state periodicity.",
            "No terrain model, solar radiation pressure, relativity, or spacecraft area/mass.",
            "Maintenance burns target monthly KAT position only and are not operationally optimized.",
        ],
    }
    (results_dir / "high_fidelity_run_manifest.json").write_text(
        json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(orbit_rows)} orbit rows to {results_dir}")


if __name__ == "__main__":
    main()
