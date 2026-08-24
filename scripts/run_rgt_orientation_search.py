#!/usr/bin/env python3
"""Screen KAT crossing direction and periapsis orientation for RGT closure."""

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
from lunar_trade.high_fidelity import (
    DynamicsSettings,
    GRGM1200BGravity,
    LunarDynamics,
    SpiceGeometry,
    closure_metrics,
    kat_site_crossing_seed_j2000,
    propagate,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds, resonant_semi_major_axis_km


CANDIDATES = (
    "rgt_n73_hp300_i9.378_tip120",
    "rgt_n95_hp300_i9.378_tip120",
    "rgt_n240_hp550_i9.378_tip60",
    "rgt_n300_hp200_i9.378_tip30",
)


def read_designs(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return {row["candidate_id"]: row for row in csv.DictReader(handle)}


def anomalies_for(eccentricity: float) -> tuple[float, ...]:
    # Near-circular candidates are invariant to this first-order phase label.
    return (-45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0) if eccentricity > 0.05 else (0.0,)


def main() -> None:
    results = REPO_ROOT / "results"
    designs = read_designs(results / "tether_access_detailed_candidates.csv")
    geometry = SpiceGeometry()
    epoch_text = "2039 JAN 01 00:00:00 TDB"
    epoch_et = geometry.ephemeris_time(epoch_text)
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    degree = 10
    gravity = GRGM1200BGravity(degree)
    settings = DynamicsSettings(gravity_degree=degree, sample_step_s=1800.0)
    dynamics = LunarDynamics(geometry, epoch_et, settings, gravity)
    rows: list[dict[str, object]] = []

    for candidate_id in CANDIDATES:
        design = designs[candidate_id]
        cycles = int(design["cycles_per_lunar_month"])
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + float(
            design["perilune_altitude_km"]
        )
        apolune_radius = config.MOON_RADIUS_KM + float(
            design["apolune_altitude_km"]
        )
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        candidate = OrbitCandidate(
            candidate_id=candidate_id,
            family="orientation_search",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=float(design["inclination_deg"]),
            orbits_per_lunar_rotation=float(cycles),
            repeat_ground_track_claim="orientation-screen seed",
            stability_evidence="one-month degree-10 return map",
        )
        period_s = orbital_period_seconds(semi_major_axis)
        tether_length = float(design["tether_length_km"])
        for ascending in (True, False):
            for true_anomaly in anomalies_for(eccentricity):
                branch = "ascending" if ascending else "descending"
                print(
                    f"[{candidate_id}] {branch} nu={true_anomaly:+.0f} deg",
                    flush=True,
                )
                seed = kat_site_crossing_seed_j2000(
                    candidate,
                    geometry,
                    epoch_et,
                    true_anomaly_deg=true_anomaly,
                    ascending=ascending,
                )
                trajectory = propagate(
                    dynamics,
                    seed,
                    rotation_s,
                    period_s,
                    sample_step_s=1800.0,
                )
                closure = closure_metrics(
                    geometry,
                    epoch_et,
                    rotation_s,
                    seed,
                    trajectory.states_km_km_s[-1],
                )
                initial_altitude = float(np.linalg.norm(seed[:3])) - config.MOON_RADIUS_KM
                radial_speed = 1000.0 * float(
                    np.dot(seed[:3], seed[3:]) / np.linalg.norm(seed[:3])
                )
                scaled_score = math.hypot(
                    closure.position_error_km / 25.0,
                    closure.velocity_error_m_s / 5.0,
                )
                rows.append(
                    {
                        "candidate_id": candidate_id,
                        "crossing_branch": branch,
                        "true_anomaly_deg": true_anomaly,
                        "initial_hub_altitude_km": initial_altitude,
                        "initial_nadir_tip_altitude_km": initial_altitude - tether_length,
                        "initial_radial_velocity_m_s": radial_speed,
                        "minimum_month_altitude_km": trajectory.minimum_altitude_km,
                        "maximum_month_altitude_km": trajectory.maximum_altitude_km,
                        "impacted": trajectory.impacted,
                        "position_closure_km": closure.position_error_km,
                        "velocity_closure_m_s": closure.velocity_error_m_s,
                        "latitude_closure_deg": closure.latitude_error_deg,
                        "longitude_closure_deg": closure.longitude_error_deg,
                        "altitude_closure_km": closure.altitude_error_km,
                        "scaled_full_state_score": scaled_score,
                        "initial_crossing_tip_reachable": (
                            initial_altitude - tether_length
                            > config.TERMINAL_TARGET_ALTITUDE_KM
                        ),
                        "screen_gate": (
                            trajectory.integration_success
                            and not trajectory.impacted
                            and initial_altitude - tether_length
                            > config.TERMINAL_TARGET_ALTITUDE_KM
                        ),
                    }
                )
                with (results / "rgt_orientation_search.csv").open(
                    "w", newline="", encoding="utf-8"
                ) as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)

    rows.sort(
        key=lambda row: (
            not bool(row["screen_gate"]),
            float(row["scaled_full_state_score"]),
        )
    )
    with (results / "rgt_orientation_search.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
