#!/usr/bin/env python3
"""Bounded search for DARE-like, Moon-fixed periapsis descendants.

This is a falsification-oriented continuation screen, not a differential
corrector.  It searches the location-free equatorial DARE neighborhood at low
fidelity, promotes only multi-revolution-bounded seeds, and validates each
promoted apolune under GRGM1200B degree 50 plus DE440 Earth/Sun ephemerides.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from dataclasses import asdict, dataclass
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
    kat_perilune_seed_j2000,
    propagate,
    state_in_frame,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds, vis_viva_speed_km_s


DEFAULT_APOLUNES_KM = (125.0, 250.0, 500.0, 750.0, 1000.0, 1500.0, 2000.0)
COARSE_LONGITUDES_DEG = tuple(float(value) for value in range(-180, 180, 15))
COARSE_INCLINATIONS_DEG = (0.1, 0.75, 1.5, 2.5, 4.0)


@dataclass(frozen=True)
class SeedScore:
    apolune_altitude_km: float
    longitude_deg: float
    inclination_deg: float
    gravity_degree: int
    requested_revolutions: int
    observed_pericenters: int
    maximum_miss_km: float
    final_miss_km: float
    p95_miss_km: float
    minimum_periapsis_altitude_km: float
    maximum_periapsis_altitude_km: float
    minimum_trajectory_altitude_km: float
    maximum_trajectory_altitude_km: float
    impacted: bool
    integration_success: bool


def _candidate(apolune_altitude_km: float, inclination_deg: float) -> OrbitCandidate:
    periapsis_radius = config.MOON_RADIUS_KM + 50.0
    apoapsis_radius = config.MOON_RADIUS_KM + apolune_altitude_km
    semi_major_axis = 0.5 * (periapsis_radius + apoapsis_radius)
    eccentricity = (apoapsis_radius - periapsis_radius) / (
        apoapsis_radius + periapsis_radius
    )
    return OrbitCandidate(
        candidate_id=f"dare_continuation_ha{apolune_altitude_km:g}",
        family="DARE-like equatorial continuation",
        source_class="constructed numerical seed",
        semi_major_axis_km=semi_major_axis,
        eccentricity=eccentricity,
        inclination_deg=inclination_deg,
        orbits_per_lunar_rotation=(
            config.MOON_SIDEREAL_PERIOD_DAYS
            * 86400.0
            / orbital_period_seconds(semi_major_axis)
        ),
        repeat_ground_track_claim="numerically screened Moon-fixed periapsis",
        stability_evidence="none until multi-revolution validation",
    )


def _surface_unit(latitude_deg: float, longitude_deg: float) -> np.ndarray:
    latitude = math.radians(latitude_deg)
    longitude = math.radians(longitude_deg)
    return np.array(
        [
            math.cos(latitude) * math.cos(longitude),
            math.cos(latitude) * math.sin(longitude),
            math.sin(latitude),
        ]
    )


def _percentile95(values: list[float]) -> float:
    if not values:
        return math.inf
    return float(np.percentile(np.asarray(values), 95.0))


def score_seed(
    geometry: SpiceGeometry,
    epoch_et: float,
    dynamics: LunarDynamics,
    apolune_altitude_km: float,
    longitude_deg: float,
    inclination_deg: float,
    revolutions: int,
) -> SeedScore:
    candidate = _candidate(apolune_altitude_km, inclination_deg)
    period_s = orbital_period_seconds(candidate.semi_major_axis_km)
    seed = kat_perilune_seed_j2000(
        candidate,
        geometry,
        epoch_et,
        latitude_deg=0.0,
        longitude_deg=longitude_deg,
    )
    trajectory = propagate(
        dynamics,
        seed,
        duration_s=(revolutions + 0.35) * period_s,
        characteristic_period_s=period_s,
        sample_step_s=max(300.0, period_s / 8.0),
    )
    target_unit = _surface_unit(0.0, longitude_deg)
    misses_km: list[float] = []
    periapsis_altitudes_km: list[float] = []
    for elapsed_s, state in zip(
        trajectory.pericenter_times_s,
        trajectory.pericenter_states_km_km_s,
    ):
        moon_fixed = state_in_frame(
            geometry, epoch_et, float(elapsed_s), state, "MOON_ME"
        )
        radius = float(np.linalg.norm(moon_fixed[:3]))
        direction = moon_fixed[:3] / radius
        angle = math.acos(float(np.clip(np.dot(direction, target_unit), -1.0, 1.0)))
        misses_km.append(config.MOON_RADIUS_KM * angle)
        periapsis_altitudes_km.append(radius - config.MOON_RADIUS_KM)
    return SeedScore(
        apolune_altitude_km=apolune_altitude_km,
        longitude_deg=longitude_deg,
        inclination_deg=inclination_deg,
        gravity_degree=dynamics.settings.gravity_degree,
        requested_revolutions=revolutions,
        observed_pericenters=len(misses_km),
        maximum_miss_km=max(misses_km, default=math.inf),
        final_miss_km=misses_km[-1] if misses_km else math.inf,
        p95_miss_km=_percentile95(misses_km),
        minimum_periapsis_altitude_km=min(periapsis_altitudes_km, default=-math.inf),
        maximum_periapsis_altitude_km=max(periapsis_altitudes_km, default=math.inf),
        minimum_trajectory_altitude_km=trajectory.minimum_altitude_km,
        maximum_trajectory_altitude_km=trajectory.maximum_altitude_km,
        impacted=trajectory.impacted,
        integration_success=trajectory.integration_success,
    )


def _rank_key(score: SeedScore) -> tuple[bool, bool, float, float]:
    complete = score.observed_pericenters >= score.requested_revolutions
    return (
        score.impacted or not score.integration_success,
        not complete,
        score.maximum_miss_km,
        score.p95_miss_km,
    )


def direct_capture_delta_v_m_s(apolune_altitude_km: float, vinf_km_s: float) -> float:
    periapsis_radius = config.MOON_RADIUS_KM + 50.0
    apoapsis_radius = config.MOON_RADIUS_KM + apolune_altitude_km
    semi_major_axis = 0.5 * (periapsis_radius + apoapsis_radius)
    hyperbolic_speed = math.sqrt(
        vinf_km_s**2 + 2.0 * config.MOON_MU_KM3_S2 / periapsis_radius
    )
    orbit_speed = vis_viva_speed_km_s(periapsis_radius, semi_major_axis)
    return 1000.0 * (hyperbolic_speed - orbit_speed)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--epoch", default="2039 JAN 01 00:00:00 TDB")
    parser.add_argument("--screen-degree", type=int, default=10)
    parser.add_argument("--screen-revolutions", type=int, default=4)
    parser.add_argument("--shortlist-size", type=int, default=4)
    parser.add_argument("--shortlist-degree", type=int, default=20)
    parser.add_argument("--shortlist-revolutions", type=int, default=30)
    parser.add_argument("--validation-degree", type=int, default=50)
    parser.add_argument("--validation-days", type=float, default=30.0)
    parser.add_argument(
        "--apolunes-km",
        type=float,
        nargs="+",
        default=list(DEFAULT_APOLUNES_KM),
    )
    args = parser.parse_args()

    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    dynamics_by_degree: dict[int, LunarDynamics] = {}

    def dynamics(degree: int) -> LunarDynamics:
        if degree not in dynamics_by_degree:
            settings = DynamicsSettings(gravity_degree=degree, sample_step_s=600.0)
            dynamics_by_degree[degree] = LunarDynamics(
                geometry,
                epoch_et,
                settings,
                GRGM1200BGravity(degree),
            )
        return dynamics_by_degree[degree]

    screened: list[dict[str, object]] = []
    promoted: list[SeedScore] = []
    for apolune_altitude_km in args.apolunes_km:
        print(f"[screen] apolune={apolune_altitude_km:g} km", flush=True)
        coarse_scores = [
            score_seed(
                geometry,
                epoch_et,
                dynamics(args.screen_degree),
                apolune_altitude_km,
                longitude_deg,
                inclination_deg,
                args.screen_revolutions,
            )
            for inclination_deg in COARSE_INCLINATIONS_DEG
            for longitude_deg in COARSE_LONGITUDES_DEG
        ]
        coarse_scores.sort(key=_rank_key)
        shortlist = coarse_scores[: args.shortlist_size]
        medium_scores = [
            score_seed(
                geometry,
                epoch_et,
                dynamics(args.shortlist_degree),
                apolune_altitude_km,
                score.longitude_deg,
                score.inclination_deg,
                args.shortlist_revolutions,
            )
            for score in shortlist
        ]
        medium_scores.sort(key=_rank_key)
        winner = medium_scores[0]
        promoted.append(winner)
        shortlist_ids = {
            (score.longitude_deg, score.inclination_deg) for score in shortlist
        }
        winner_id = (winner.longitude_deg, winner.inclination_deg)
        for score in coarse_scores:
            row = asdict(score)
            row["shortlisted"] = (
                score.longitude_deg,
                score.inclination_deg,
            ) in shortlist_ids
            row["promoted"] = (
                score.longitude_deg,
                score.inclination_deg,
            ) == winner_id
            screened.append(row)

    screen_path = results_dir / "periapsis_continuation_screen.csv"
    _write_rows(screen_path, screened)

    baseline_capture = direct_capture_delta_v_m_s(args.apolunes_km[0], 0.8)
    validated_rows: list[dict[str, object]] = []
    for winner in promoted:
        validation_cases = (
            (
                "screen_promoted",
                winner.longitude_deg,
                winner.inclination_deg,
            ),
            (
                "dare_orientation_control",
                180.0,
                1.5,
            ),
        )
        for seed_role, longitude_deg, inclination_deg in validation_cases:
            print(
                "[validate] "
                f"role={seed_role} apolune={winner.apolune_altitude_km:g} km "
                f"lon={longitude_deg:g} deg i={inclination_deg:g} deg",
                flush=True,
            )
            candidate = _candidate(
                winner.apolune_altitude_km,
                inclination_deg,
            )
            period_s = orbital_period_seconds(candidate.semi_major_axis_km)
            validation_revolutions = max(
                2,
                int(math.floor(args.validation_days * 86400.0 / period_s)),
            )
            validation = score_seed(
                geometry,
                epoch_et,
                dynamics(args.validation_degree),
                winner.apolune_altitude_km,
                longitude_deg,
                inclination_deg,
                validation_revolutions,
            )
            capture_dv = direct_capture_delta_v_m_s(
                winner.apolune_altitude_km, 0.8
            )
            row = {"seed_role": seed_role, **asdict(validation)}
            row.update(
                {
                    "epoch": args.epoch,
                    "period_hours": period_s / 3600.0,
                    "validation_days": args.validation_days,
                    "direct_capture_or_departure_dv_at_vinf_0p8_m_s": capture_dv,
                    "saving_per_leg_vs_50x125_km_m_s": baseline_capture - capture_dv,
                    "uncontrolled_50_km_footprint_pass": (
                        validation.maximum_miss_km <= 50.0
                        and validation.minimum_trajectory_altitude_km > 0.0
                        and not validation.impacted
                    ),
                    "stationkeeping_status": "not estimated; no burn ledger",
                }
            )
            validated_rows.append(row)
            validation_path = results_dir / "periapsis_continuation_validation.csv"
            _write_rows(validation_path, validated_rows)

    validation_path = results_dir / "periapsis_continuation_validation.csv"
    script_path = Path(__file__).resolve()
    manifest = {
        "purpose": "bounded DARE-like high-apolune periapsis continuation falsification",
        "epoch": args.epoch,
        "apolunes_km": args.apolunes_km,
        "screen": {
            "degree": args.screen_degree,
            "revolutions": args.screen_revolutions,
            "longitudes_deg": COARSE_LONGITUDES_DEG,
            "inclinations_deg": COARSE_INCLINATIONS_DEG,
            "shortlist_size": args.shortlist_size,
        },
        "shortlist": {
            "degree": args.shortlist_degree,
            "revolutions": args.shortlist_revolutions,
        },
        "validation": {
            "degree": args.validation_degree,
            "days": args.validation_days,
            "include_earth": True,
            "include_sun": True,
        },
        "limitations": [
            "constructed element seeds, not published DARE Cartesian states",
            "equatorial-periapsis branch only",
            "coarse location and inclination grid",
            "uncontrolled propagation; stationkeeping requires a separate burn-ledger campaign",
        ],
        "files": {
            str(script_path.relative_to(REPO_ROOT)): _sha256(script_path),
            str(screen_path.relative_to(REPO_ROOT)): _sha256(screen_path),
            str(validation_path.relative_to(REPO_ROOT)): _sha256(validation_path),
        },
    }
    with (results_dir / "periapsis_continuation_manifest.json").open(
        "w", encoding="utf-8"
    ) as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
