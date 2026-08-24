#!/usr/bin/env python3
"""Screen lunar-month epoch phase for operational n73/n95 KAT crossings."""

from __future__ import annotations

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
    closure_metrics,
    kat_site_crossing_seed_j2000,
    propagate,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds, resonant_semi_major_axis_km


CANDIDATES = (
    "rgt_n73_hp300_i9.378_tip120",
    "rgt_n95_hp300_i9.378_tip120",
)
EPOCH_PHASES = tuple(index / 8.0 for index in range(8))


def main() -> None:
    results = REPO_ROOT / "results"
    with (results / "tether_access_detailed_candidates.csv").open(
        encoding="utf-8"
    ) as handle:
        designs = {row["candidate_id"]: row for row in csv.DictReader(handle)}
    geometry = SpiceGeometry()
    base_epoch_text = "2039 JAN 01 00:00:00 TDB"
    base_et = geometry.ephemeris_time(base_epoch_text)
    rotation_s = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    gravity = GRGM1200BGravity(10)
    settings = DynamicsSettings(gravity_degree=10, sample_step_s=1800.0)
    rows: list[dict[str, object]] = []

    for candidate_id in CANDIDATES:
        design = designs[candidate_id]
        cycles = int(design["cycles_per_lunar_month"])
        semi_major_axis = resonant_semi_major_axis_km(cycles)
        perilune_radius = config.MOON_RADIUS_KM + float(design["perilune_altitude_km"])
        apolune_radius = config.MOON_RADIUS_KM + float(design["apolune_altitude_km"])
        eccentricity = (apolune_radius - perilune_radius) / (
            apolune_radius + perilune_radius
        )
        candidate = OrbitCandidate(
            candidate_id=candidate_id,
            family="epoch_phase_search",
            source_class="generated_seed",
            semi_major_axis_km=semi_major_axis,
            eccentricity=eccentricity,
            inclination_deg=float(design["inclination_deg"]),
            orbits_per_lunar_rotation=float(cycles),
            repeat_ground_track_claim="epoch-phase screen",
            stability_evidence="degree-10 one-month return map",
        )
        period_s = orbital_period_seconds(semi_major_axis)
        for phase in EPOCH_PHASES:
            epoch_et = base_et + phase * rotation_s
            print(f"[{candidate_id}] epoch phase {phase:.3f}", flush=True)
            seed = kat_site_crossing_seed_j2000(
                candidate, geometry, epoch_et, true_anomaly_deg=0.0
            )
            dynamics = LunarDynamics(geometry, epoch_et, settings, gravity)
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
            rows.append(
                {
                    "candidate_id": candidate_id,
                    "epoch_phase_lunar_month": phase,
                    "epoch_et": epoch_et,
                    "minimum_month_altitude_km": trajectory.minimum_altitude_km,
                    "impacted": trajectory.impacted,
                    "position_closure_km": closure.position_error_km,
                    "velocity_closure_m_s": closure.velocity_error_m_s,
                    "scaled_full_state_score": math.hypot(
                        closure.position_error_km / 25.0,
                        closure.velocity_error_m_s / 5.0,
                    ),
                    "screen_gate": not trajectory.impacted,
                }
            )
    rows.sort(key=lambda row: float(row["scaled_full_state_score"]))
    with (results / "rgt_epoch_phase_search.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
