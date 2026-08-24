#!/usr/bin/env python3
"""Apply multi-arc six-state correction to the best orientation branches."""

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
    correct_repeat_ground_track_multiple_shooting,
    kat_site_crossing_seed_j2000,
    propagate,
    state_in_frame,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds, resonant_semi_major_axis_km
from lunar_trade.reproducibility import reproducibility_metadata
from lunar_trade.tether_access import TwoBodyPassage, evaluate_exchange_window


DEFAULT_IDS = (
    "rgt_n73_hp300_i9.378_tip120",
    "rgt_n95_hp300_i9.378_tip120",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append")
    parser.add_argument("--segments", type=int, default=4)
    parser.add_argument("--evaluations", type=int, default=6)
    parser.add_argument("--gravity-degree", type=int, default=10)
    parser.add_argument("--validation-months", type=float, default=4.0)
    parser.add_argument("--epoch", default="2039 JAN 01 00:00:00 TDB")
    parser.add_argument("--epoch-phase-lunar-month", type=float, default=0.0)
    parser.add_argument("--true-anomaly-deg", type=float)
    parser.add_argument(
        "--crossing-branch", choices=("ascending", "descending"), default="ascending"
    )
    parser.add_argument("--output-name", default="rgt_multiple_shooting.csv")
    return parser.parse_args()


def read_index(path: Path, key: str) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row[key]: row for row in csv.DictReader(handle)}


def best_orientations(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    best: dict[str, dict[str, str]] = {}
    for row in rows:
        if row["screen_gate"].lower() != "true":
            continue
        current = best.get(row["candidate_id"])
        if current is None or float(row["scaled_full_state_score"]) < float(
            current["scaled_full_state_score"]
        ):
            best[row["candidate_id"]] = row
    return best


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    results = REPO_ROOT / "results"
    designs = read_index(results / "tether_access_detailed_candidates.csv", "candidate_id")
    orientations = best_orientations(results / "rgt_orientation_search.csv")
    wanted = tuple(args.candidate or DEFAULT_IDS)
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
    node_rows: list[dict[str, object]] = []

    def dynamics_factory(et: float) -> LunarDynamics:
        return LunarDynamics(geometry, et, settings, gravity)

    site_radial, _, _ = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
    target_radius = config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM

    for candidate_id in wanted:
        design = designs[candidate_id]
        orientation = orientations[candidate_id]
        if args.true_anomaly_deg is not None:
            orientation = dict(orientation)
            orientation["true_anomaly_deg"] = str(args.true_anomaly_deg)
            orientation["crossing_branch"] = args.crossing_branch
        cycles = int(design["cycles_per_lunar_month"])
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + float(design["perilune_altitude_km"])
        apolune_radius = config.MOON_RADIUS_KM + float(design["apolune_altitude_km"])
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        candidate = OrbitCandidate(
            candidate_id=candidate_id,
            family="orientation_multiple_shooting",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=float(design["inclination_deg"]),
            orbits_per_lunar_rotation=float(cycles),
            repeat_ground_track_claim="multi-arc correction attempted",
            stability_evidence="continuous validation in this run",
        )
        true_anomaly = float(orientation["true_anomaly_deg"])
        ascending = orientation["crossing_branch"] == "ascending"
        seed = kat_site_crossing_seed_j2000(
            candidate,
            geometry,
            epoch_et,
            true_anomaly_deg=true_anomaly,
            ascending=ascending,
        )
        period_s = orbital_period_seconds(semi_major_axis)
        print(
            f"[{candidate_id}] {args.segments}-arc correction, "
            f"{orientation['crossing_branch']} nu={true_anomaly:+.0f}",
            flush=True,
        )
        correction = correct_repeat_ground_track_multiple_shooting(
            dynamics_factory,
            seed,
            epoch_et,
            rotation_s,
            period_s,
            segment_count=args.segments,
            maximum_function_evaluations=args.evaluations,
        )
        validation = propagate(
            dynamics_factory(epoch_et),
            correction.corrected_initial_state_km_km_s,
            args.validation_months * rotation_s,
            period_s,
            sample_step_s=900.0,
        )
        corrected_me = state_in_frame(
            geometry,
            epoch_et,
            0.0,
            correction.corrected_initial_state_km_km_s,
            "MOON_ME",
        )
        unit = corrected_me[:3] / np.linalg.norm(corrected_me[:3])
        site_distance = config.MOON_RADIUS_KM * math.acos(
            float(np.clip(np.dot(unit, site_radial), -1.0, 1.0))
        )

        def target_state(time_s: float) -> tuple[np.ndarray, np.ndarray]:
            body_fixed = np.concatenate((target_radius * site_radial, np.zeros(3)))
            inertial = geometry.state_transform(
                "MOON_ME", "J2000", epoch_et + time_s
            ) @ body_fixed
            return inertial[:3], inertial[3:]

        exchange = evaluate_exchange_window(
            TwoBodyPassage(
                0.0,
                correction.corrected_initial_state_km_km_s,
                site_distance,
            ),
            float(design["tether_length_km"]),
            float(design["tip_rotation_speed_km_s"]),
            flight_times_s=np.array(
                [100.0, 140.0, 180.0, 220.0, 280.0, 360.0, 480.0, 650.0, 850.0]
            ),
            target_state=target_state,
        )
        rows.append(
            {
                "candidate_id": candidate_id,
                "crossing_branch": orientation["crossing_branch"],
                "true_anomaly_deg": true_anomaly,
                "segment_count": args.segments,
                "function_evaluations": correction.function_evaluations,
                "initial_site_displacement_km": correction.initial_site_displacement_km,
                "maximum_node_position_discontinuity_km": correction.maximum_node_position_discontinuity_km,
                "maximum_node_velocity_discontinuity_m_s": correction.maximum_node_velocity_discontinuity_m_s,
                "continuous_one_month_position_closure_km": correction.continuous_position_closure_km,
                "continuous_one_month_velocity_closure_m_s": correction.continuous_velocity_closure_m_s,
                "continuous_one_month_minimum_altitude_km": correction.minimum_continuous_altitude_km,
                "multiple_shooting_converged": correction.converged,
                "validation_lunar_months": args.validation_months,
                "validation_minimum_altitude_km": validation.minimum_altitude_km,
                "validation_maximum_altitude_km": validation.maximum_altitude_km,
                "validation_impacted": validation.impacted,
                "initial_site_distance_km": site_distance,
                "initial_bidirectional_terminal_dv_m_s": exchange.bidirectional_delta_v_m_s,
                "initial_terminal_under_500_m_s": exchange.meets_delta_v_cap(500.0),
                "initial_terminal_under_750_m_s": exchange.meets_delta_v_cap(750.0),
                "promotion_gate": (
                    correction.converged
                    and not validation.impacted
                    and exchange.meets_delta_v_cap(750.0)
                ),
            }
        )
        for node_time, node_state in zip(
            correction.node_times_s, correction.node_states_km_km_s
        ):
            node_rows.append(
                {
                    "candidate_id": candidate_id,
                    "node_time_s": node_time,
                    "x_j2000_km": node_state[0],
                    "y_j2000_km": node_state[1],
                    "z_j2000_km": node_state[2],
                    "vx_j2000_km_s": node_state[3],
                    "vy_j2000_km_s": node_state[4],
                    "vz_j2000_km_s": node_state[5],
                }
            )
        write_csv(results / args.output_name, rows)
        write_csv(
            results / (Path(args.output_name).with_suffix("").name + "_nodes.csv"),
            node_rows,
        )
        print(
            f"[{candidate_id}] continuous closure "
            f"{correction.continuous_position_closure_km:.1f} km / "
            f"{correction.continuous_velocity_closure_m_s:.1f} m/s; "
            f"converged={correction.converged}",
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
        "segments": args.segments,
        "maximum_function_evaluations": args.evaluations,
        "candidate_ids": list(wanted),
        "limitations": [
            "Degree-10 orientation/correction search requires degree-50 promotion validation.",
            "Local multi-arc solve does not yet vary epoch or inclination.",
            "Terminal exchange is evaluated only at the corrected initial crossing.",
        ],
    }
    manifest_name = Path(args.output_name).with_suffix("").name + "_manifest.json"
    (results / manifest_name).write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
