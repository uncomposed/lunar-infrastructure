#!/usr/bin/env python3
"""Optimize event-triggered lunar perilune maintenance policies."""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.high_fidelity import (
    DynamicsSettings,
    GRGM1200BGravity,
    LunarDynamics,
    SpiceGeometry,
    correct_velocity_for_site_return,
    kat_perilune_seed_j2000,
    run_perilune_maintenance_controller,
)
from lunar_trade.physics import orbital_period_seconds
from lunar_trade.search import build_candidate_catalog


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append")
    parser.add_argument("--months", type=float, default=6.0)
    parser.add_argument("--gravity-degree", type=int, default=50)
    parser.add_argument("--correction-degree", type=int, default=20)
    parser.add_argument("--correction-evaluations", type=int, default=8)
    parser.add_argument(
        "--policies",
        default="75:100,100:125,125:150",
        help="Comma-separated trigger:target perilune altitudes in km",
    )
    parser.add_argument("--maximum-burn-m-s", type=float, default=10.0)
    parser.add_argument("--epoch", default="2039 JAN 01 00:00:00 TDB")
    parser.add_argument(
        "--output", default="results/perilune_maintenance_trade.csv"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    policies = [
        tuple(float(part) for part in policy.split(":"))
        for policy in args.policies.split(",")
    ]
    default_ids = {
        "rgt_seed_n95_hp150",
        "rgt_seed_n95_hp250",
        "rgt_seed_n144_hp100",
        "rgt_seed_n144_hp150",
    }
    wanted = set(args.candidate) if args.candidate else default_ids
    candidates = [
        candidate
        for candidate in build_candidate_catalog()
        if candidate.candidate_id in wanted
    ]
    missing = wanted - {candidate.candidate_id for candidate in candidates}
    if missing:
        raise SystemExit(f"Unknown candidates: {sorted(missing)}")

    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    correction_gravity = GRGM1200BGravity(args.correction_degree)
    validation_gravity = GRGM1200BGravity(args.gravity_degree)
    duration_s = args.months * config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    return_time_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    rows: list[dict[str, object]] = []

    for candidate in candidates:
        print(f"[{candidate.candidate_id}] correcting KAT-phased seed", flush=True)
        period_s = orbital_period_seconds(candidate.semi_major_axis_km)
        seed = kat_perilune_seed_j2000(candidate, geometry, epoch_et)
        correction_dynamics = LunarDynamics(
            geometry,
            epoch_et,
            DynamicsSettings(gravity_degree=args.correction_degree),
            correction_gravity,
        )
        correction = correct_velocity_for_site_return(
            correction_dynamics,
            seed,
            return_time_s,
            period_s,
            maximum_function_evaluations=args.correction_evaluations,
        )
        dynamics = LunarDynamics(
            geometry,
            epoch_et,
            DynamicsSettings(gravity_degree=args.gravity_degree),
            validation_gravity,
        )
        for trigger, target in policies:
            print(
                f"[{candidate.candidate_id}] {trigger:.0f}->{target:.0f} km "
                f"for {args.months:.1f} months",
                flush=True,
            )
            result = run_perilune_maintenance_controller(
                dynamics,
                correction.corrected_state_km_km_s,
                duration_s,
                period_s,
                trigger_altitude_km=trigger,
                target_altitude_km=target,
                maximum_burn_m_s=args.maximum_burn_m_s,
            )
            rows.append(
                {
                    "candidate_id": candidate.candidate_id,
                    "simulated_lunar_months": args.months,
                    "gravity_model": "GRGM1200B",
                    "gravity_degree": args.gravity_degree,
                    "trigger_altitude_km": trigger,
                    "target_altitude_km": target,
                    "maximum_allowed_burn_m_s": args.maximum_burn_m_s,
                    "burn_count": result.burn_count,
                    "maximum_burn_m_s": result.maximum_burn_m_s,
                    "total_delta_v_m_s": result.total_delta_v_m_s,
                    "equivalent_delta_v_per_year_m_s": (
                        result.equivalent_delta_v_per_year_m_s
                    ),
                    "minimum_perilune_altitude_km": (
                        result.minimum_perilune_altitude_km
                    ),
                    "maximum_apolune_altitude_km": (
                        result.maximum_apolune_altitude_km
                    ),
                    "final_osculating_perilune_altitude_km": (
                        result.final_osculating_perilune_altitude_km
                    ),
                    "propellant_fraction_isp230": (
                        result.propellant_fraction_by_isp_s[230.0]
                    ),
                    "propellant_fraction_isp450": (
                        result.propellant_fraction_by_isp_s[450.0]
                    ),
                    "propellant_fraction_isp2000": (
                        result.propellant_fraction_by_isp_s[2000.0]
                    ),
                    "annual_propellant_fraction_isp230": 1.0
                    - math.exp(
                        -result.equivalent_delta_v_per_year_m_s
                        / (config.STANDARD_GRAVITY_M_S2 * 230.0)
                    ),
                    "annual_propellant_fraction_isp450": 1.0
                    - math.exp(
                        -result.equivalent_delta_v_per_year_m_s
                        / (config.STANDARD_GRAVITY_M_S2 * 450.0)
                    ),
                    "annual_propellant_fraction_isp2000": 1.0
                    - math.exp(
                        -result.equivalent_delta_v_per_year_m_s
                        / (config.STANDARD_GRAVITY_M_S2 * 2000.0)
                    ),
                    "impacted": result.impacted,
                    "controllable_above_75km": result.controllable,
                    "seed_correction_dv_m_s": correction.correction_delta_v_m_s,
                    "seed_return_miss_km": correction.final_position_error_km,
                }
            )
            output = REPO_ROOT / args.output
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
    print(f"wrote {len(rows)} maintenance policies")


if __name__ == "__main__":
    main()
