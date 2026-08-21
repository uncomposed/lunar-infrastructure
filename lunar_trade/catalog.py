"""Published seeds and deliberately simple comparison controls."""

from __future__ import annotations

from . import config
from .models import OrbitCandidate
from .physics import orbital_period_seconds


RUSSELL_LARA_URL = (
    "https://www.researchgate.net/publication/245433699_"
    "Long-Lifetime_Lunar_Repeat_Ground_Track_Orbits"
)
MENG_URL = "https://hkxb.buaa.edu.cn/EN/10.7527/S1000-6893.2023.29926"
JPL_PERIODIC_URL = "https://ssd-api.jpl.nasa.gov/doc/periodic_orbits.html"


def published_candidates() -> list[OrbitCandidate]:
    return [
        OrbitCandidate(
            candidate_id="russell_lara_b_73",
            family="published_eccentric_rgt",
            source_class="published",
            semi_major_axis_km=4996.647749602,
            eccentricity=0.5384086098625,
            inclination_deg=52.20698531621,
            orbits_per_lunar_rotation=73.0,
            repeat_ground_track_claim="Exact in 50x50+RTBP model; lost exact closure in ephemeris",
            stability_evidence="Bounded for 10 years in full ephemeris but no longer exact RGT",
            source_url=RUSSELL_LARA_URL,
        ),
        OrbitCandidate(
            candidate_id="russell_lara_c_328",
            family="published_low_rgt",
            source_class="published",
            semi_major_axis_km=1861.791339407,
            eccentricity=0.02110475283361,
            inclination_deg=92.98309204740,
            orbits_per_lunar_rotation=328.0,
            repeat_ground_track_claim="328-cycle full-potential+third-body periodic seed",
            stability_evidence="Near-RGT bounded behavior for at least 10 years in ephemeris",
            source_url=RUSSELL_LARA_URL,
        ),
        OrbitCandidate(
            candidate_id="meng_change6_high_ellipse",
            family="published_high_ellipse",
            source_class="published",
            semi_major_axis_km=10004.059,
            eccentricity=0.782359,
            inclination_deg=119.202,
            orbits_per_lunar_rotation=(
                config.MOON_SIDEREAL_PERIOD_DAYS
                * 86400.0
                / orbital_period_seconds(10004.059)
            ),
            repeat_ground_track_claim="Repeating Earth-tracking condition, not a KAT RGT",
            stability_evidence="High-fidelity frozen-orbit verification reported",
            source_url=MENG_URL,
        ),
    ]


def maintained_circular_controls() -> list[OrbitCandidate]:
    controls: list[OrbitCandidate] = []
    for altitude in (100.0, 500.0, 1000.0):
        a = config.MOON_RADIUS_KM + altitude
        n = config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0 / orbital_period_seconds(a)
        for label, inclination in (
            ("site_inclination", config.KAT_LAT_DEG),
            ("near_polar", 84.5),
        ):
            controls.append(
                OrbitCandidate(
                    candidate_id=f"circular_{label}_{int(altitude)}km",
                    family="maintained_circular_control",
                    source_class="control",
                    semi_major_axis_km=a,
                    eccentricity=0.0,
                    inclination_deg=inclination,
                    orbits_per_lunar_rotation=n,
                    repeat_ground_track_claim="No exact RGT claim; maintained circular control",
                    stability_evidence="Stationkeeping must be measured in high-fidelity run",
                )
            )
    return controls


def nrho_like_control() -> OrbitCandidate:
    rp = config.MOON_RADIUS_KM + 1500.0
    ra = config.MOON_RADIUS_KM + 70000.0
    return OrbitCandidate(
        candidate_id="nrho_like_control",
        family="three_body_control",
        source_class="control",
        semi_major_axis_km=0.5 * (rp + ra),
        eccentricity=(ra - rp) / (ra + rp),
        inclination_deg=90.0,
        orbits_per_lunar_rotation=config.MOON_SIDEREAL_PERIOD_DAYS / 6.5,
        repeat_ground_track_claim="Not represented as a physical NRHO in this two-body screen",
        stability_evidence="Comparison placeholder only; must use a JPL CR3BP state",
        source_url=JPL_PERIODIC_URL,
        notes="Excluded from physical conclusions; included to expose model boundary.",
    )

