#!/usr/bin/env python3
"""Screen the n73 eccentric family across literature/diagnostic inclinations."""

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
    _site_basis_me,
    closure_metrics,
    kat_site_crossing_seed_j2000,
    propagate,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds, resonant_semi_major_axis_km
from lunar_trade.tether_access import TwoBodyPassage, evaluate_exchange_window


INCLINATIONS = (
    24.4,  # repository legacy diagnostic
    52.20698531621,  # Russell-Lara eccentric 73-cycle example
)
TRUE_ANOMALIES = (-45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0)


def main() -> None:
    results = REPO_ROOT / "results"
    base_id = "rgt_n73_hp300_i9.378_tip120"
    with (results / "tether_access_detailed_candidates.csv").open(
        encoding="utf-8"
    ) as handle:
        design = {
            row["candidate_id"]: row for row in csv.DictReader(handle)
        }[base_id]
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time("2039 JAN 01 00:00:00 TDB")
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    gravity = GRGM1200BGravity(10)
    settings = DynamicsSettings(gravity_degree=10, sample_step_s=1800.0)
    dynamics = LunarDynamics(geometry, epoch_et, settings, gravity)
    cycles = 73
    semi_major_axis = resonant_semi_major_axis_km(cycles)
    perilune_radius = config.MOON_RADIUS_KM + float(design["perilune_altitude_km"])
    apolune_radius = config.MOON_RADIUS_KM + float(design["apolune_altitude_km"])
    eccentricity = (apolune_radius - perilune_radius) / (
        apolune_radius + perilune_radius
    )
    period_s = orbital_period_seconds(semi_major_axis)
    tether_length = float(design["tether_length_km"])
    tip_speed = float(design["tip_rotation_speed_km_s"])
    site_radial, _, _ = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
    target_radius = config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM

    def target_state(time_s: float) -> tuple[np.ndarray, np.ndarray]:
        state_me = np.concatenate((target_radius * site_radial, np.zeros(3)))
        inertial = geometry.state_transform(
            "MOON_ME", "J2000", epoch_et + time_s
        ) @ state_me
        return inertial[:3], inertial[3:]

    rows: list[dict[str, object]] = []
    for inclination in INCLINATIONS:
        candidate = OrbitCandidate(
            candidate_id=f"rgt_n73_hp300_i{inclination:.3f}_tip120",
            family="inclination_orientation_search",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=inclination,
            orbits_per_lunar_rotation=73.0,
            repeat_ground_track_claim="orientation-screen seed",
            stability_evidence="degree-10 one-month return map",
        )
        for ascending in (True, False):
            for true_anomaly in TRUE_ANOMALIES:
                branch = "ascending" if ascending else "descending"
                print(
                    f"[i={inclination:.3f}] {branch} nu={true_anomaly:+.0f}",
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
                    dynamics, seed, rotation_s, period_s, sample_step_s=1800.0
                )
                closure = closure_metrics(
                    geometry,
                    epoch_et,
                    rotation_s,
                    seed,
                    trajectory.states_km_km_s[-1],
                )
                exchange = evaluate_exchange_window(
                    TwoBodyPassage(0.0, seed, 0.0),
                    tether_length,
                    tip_speed,
                    flight_times_s=np.array(
                        [100.0, 140.0, 180.0, 220.0, 280.0, 360.0, 480.0, 650.0, 850.0]
                    ),
                    target_state=target_state,
                )
                scaled = math.hypot(
                    closure.position_error_km / 25.0,
                    closure.velocity_error_m_s / 5.0,
                )
                rows.append(
                    {
                        "candidate_id": candidate.candidate_id,
                        "inclination_deg": inclination,
                        "crossing_branch": branch,
                        "true_anomaly_deg": true_anomaly,
                        "minimum_month_altitude_km": trajectory.minimum_altitude_km,
                        "impacted": trajectory.impacted,
                        "position_closure_km": closure.position_error_km,
                        "velocity_closure_m_s": closure.velocity_error_m_s,
                        "scaled_full_state_score": scaled,
                        "initial_bidirectional_terminal_dv_m_s": exchange.bidirectional_delta_v_m_s,
                        "terminal_under_750_m_s": exchange.meets_delta_v_cap(750.0),
                        "screen_gate": (
                            not trajectory.impacted
                            and exchange.meets_delta_v_cap(750.0)
                        ),
                    }
                )
    rows.sort(
        key=lambda row: (
            not bool(row["screen_gate"]),
            float(row["scaled_full_state_score"]),
        )
    )
    with (results / "rgt_inclination_orientation_search.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
