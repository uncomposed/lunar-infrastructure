"""Candidate generation, feasibility filtering, and Pareto selection."""

from __future__ import annotations

from collections.abc import Iterable

from . import config
from .catalog import maintained_circular_controls, nrho_like_control, published_candidates
from .models import OrbitCandidate, ScreenResult
from .physics import evaluate_candidate, resonant_semi_major_axis_km


def generated_rgt_seeds() -> list[OrbitCandidate]:
    seeds: list[OrbitCandidate] = []
    for n in config.RGT_ORBITS_PER_LUNAR_ROTATION:
        a = resonant_semi_major_axis_km(n)
        for perilune_altitude in config.RGT_PERILUNE_ALTITUDES_KM:
            rp = config.MOON_RADIUS_KM + perilune_altitude
            if rp > a:
                continue
            ra = 2.0 * a - rp
            apolune_altitude = ra - config.MOON_RADIUS_KM
            if apolune_altitude > config.MAX_APOLUNE_ALTITUDE_KM:
                continue
            e = (ra - rp) / (ra + rp)
            seeds.append(
                OrbitCandidate(
                    candidate_id=f"rgt_seed_n{n}_hp{int(perilune_altitude)}",
                    family="generated_two_body_rgt_seed",
                    source_class="generated_seed",
                    semi_major_axis_km=a,
                    eccentricity=e,
                    inclination_deg=config.RGT_SEED_INCLINATION_DEG,
                    orbits_per_lunar_rotation=float(n),
                    repeat_ground_track_claim="Exact two-body resonance only",
                    stability_evidence="Unvalidated: requires full-potential differential correction",
                    notes="Do not interpret stationkeeping or exact KAT closure from this row.",
                )
            )
    return seeds


def build_candidate_catalog() -> list[OrbitCandidate]:
    return [
        *published_candidates(),
        *maintained_circular_controls(),
        nrho_like_control(),
        *generated_rgt_seeds(),
    ]


def evaluate_catalog(candidates: Iterable[OrbitCandidate]) -> list[ScreenResult]:
    return [evaluate_candidate(candidate) for candidate in candidates]


def _dominates(a: ScreenResult, b: ScreenResult) -> bool:
    """Return true when a is no worse in every coarse physical objective."""

    a_values = (
        -a.normalized_useful_packets_per_month,
        a.packet.continuous_dv_p95_m_s,
        a.packet.driver_energy_kwh_per_useful_kg,
        a.tli.ranking_one_way_dv_m_s,
        a.tether_return.tether_length_km or float("inf"),
        a.tether_return.tip_speed_km_s or float("inf"),
    )
    b_values = (
        -b.normalized_useful_packets_per_month,
        b.packet.continuous_dv_p95_m_s,
        b.packet.driver_energy_kwh_per_useful_kg,
        b.tli.ranking_one_way_dv_m_s,
        b.tether_return.tether_length_km or float("inf"),
        b.tether_return.tip_speed_km_s or float("inf"),
    )
    no_worse = all(x <= y + 1e-12 for x, y in zip(a_values, b_values))
    strictly_better = any(x < y - 1e-12 for x, y in zip(a_values, b_values))
    return no_worse and strictly_better


def pareto_front(results: Iterable[ScreenResult]) -> list[ScreenResult]:
    feasible = [result for result in results if result.feasible]
    front: list[ScreenResult] = []
    for candidate in feasible:
        if any(_dominates(other, candidate) for other in feasible if other is not candidate):
            continue
        front.append(candidate)
    return sorted(
        front,
        key=lambda result: (
            -result.normalized_useful_packets_per_month,
            result.tli.ranking_one_way_dv_m_s,
        ),
    )


def select_architectural_solutions(results: Iterable[ScreenResult]) -> dict[str, ScreenResult]:
    feasible = [result for result in results if result.feasible]
    if not feasible:
        return {}

    solutions: dict[str, ScreenResult] = {}
    solutions["cadence_first"] = min(
        feasible,
        key=lambda r: (
            -r.normalized_useful_packets_per_month,
            r.packet.driver_energy_kwh_per_useful_kg,
        ),
    )
    solutions["tli_first"] = min(
        feasible,
        key=lambda r: (
            r.tli.ranking_one_way_dv_m_s,
            -r.normalized_useful_packets_per_month,
        ),
    )
    solutions["packet_first"] = min(
        feasible,
        key=lambda r: (
            r.packet.planned_burn_count,
            r.packet.continuous_dv_p95_m_s,
            -r.normalized_useful_packets_per_month,
        ),
    )
    solutions["short_tether"] = min(
        feasible,
        key=lambda r: (
            r.tether_return.tether_length_km or float("inf"),
            r.tether_return.tip_speed_km_s or float("inf"),
            -r.normalized_useful_packets_per_month,
        ),
    )

    # An explicit constraint-defined compromise avoids pretending that an
    # arbitrary weighted score is a physical objective.
    compromise_pool = [
        r
        for r in feasible
        if r.packet.continuous_dv_p95_m_s <= 50.0
        and r.tli.ranking_one_way_dv_m_s <= 400.0
        and r.near_track_passes_per_month >= 4
    ]
    if compromise_pool:
        solutions["constrained_compromise"] = min(
            compromise_pool,
            key=lambda r: (
                r.packet.driver_energy_kwh_per_useful_kg,
                -r.normalized_useful_packets_per_month,
                r.tli.ranking_one_way_dv_m_s,
            ),
        )
    return solutions
