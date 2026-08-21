"""Analytic physics used by the coarse architecture screen."""

from __future__ import annotations

import math

from . import config
from .models import (
    OrbitCandidate,
    PacketInterface,
    ScreenResult,
    TetherReturnInterface,
    TLIInterface,
)


def orbital_period_seconds(semi_major_axis_km: float) -> float:
    return 2.0 * math.pi * math.sqrt(
        semi_major_axis_km**3 / config.MOON_MU_KM3_S2
    )


def resonant_semi_major_axis_km(orbits_per_lunar_rotation: int) -> float:
    period_s = (
        config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0 / orbits_per_lunar_rotation
    )
    return (
        config.MOON_MU_KM3_S2 * (period_s / (2.0 * math.pi)) ** 2
    ) ** (1.0 / 3.0)


def vis_viva_speed_km_s(radius_km: float, semi_major_axis_km: float) -> float:
    value = config.MOON_MU_KM3_S2 * (
        2.0 / radius_km - 1.0 / semi_major_axis_km
    )
    if value < 0.0:
        raise ValueError("Requested radius is outside the conic's real domain")
    return math.sqrt(value)


def _upper_quantile(values: list[float], probability: float) -> float:
    if not values:
        return math.inf
    ordered = sorted(values)
    index = min(len(ordered) - 1, math.ceil(probability * len(ordered)) - 1)
    return ordered[index]


def _continuous_launch_phasing(
    packet_apolune_speed_km_s: float,
    facility_apolune_speed_km_s: float,
    facility_period_s: float,
    apolune_radius_km: float,
    max_wait_days: float,
) -> tuple[list[float], list[float]]:
    """Solve two-impulse apolune phasing over the full launch-phase cycle.

    Burn one enters a safe phasing ellipse sharing the facility apolune. After
    an integer number of phasing revolutions, burn two matches the facility at
    an apolune conjunction. Facility phase at the packet's first apolune is
    sampled uniformly. The perfect one-burn alignment is a measure-zero special
    case and is reported separately by :func:`packet_interface`.
    """

    safe_rp = config.MOON_RADIUS_KM + config.MIN_PACKET_PHASING_ALTITUDE_KM
    if safe_rp > apolune_radius_km:
        return [], []
    safe_period_s = orbital_period_seconds(0.5 * (safe_rp + apolune_radius_km))
    circular_period_s = orbital_period_seconds(apolune_radius_km)
    max_wait_s = max_wait_days * 86400.0
    mean_motion = 2.0 * math.pi / facility_period_s

    delta_vs: list[float] = []
    waits_days: list[float] = []
    for phase_index in range(config.PACKET_LAUNCH_PHASE_SAMPLES):
        phase_fraction = (phase_index + 0.5) / config.PACKET_LAUNCH_PHASE_SAMPLES
        phase_rad = 2.0 * math.pi * phase_fraction
        best: tuple[float, float] | None = None
        max_k = min(
            config.MAX_PACKET_PHASING_REVOLUTIONS,
            max(1, math.floor(max_wait_s / safe_period_s)),
        )
        candidate_k = {1, 2, max_k - 1, max_k}
        period_margin = 1.0 - safe_period_s / facility_period_s
        if period_margin > 1e-14:
            fast_ideal_k = math.ceil(phase_fraction / period_margin - 1e-12)
            candidate_k.update(
                {fast_ideal_k - 1, fast_ideal_k, fast_ideal_k + 1}
            )
        slow_wait_k = math.floor(
            max_wait_s / facility_period_s - 1.0 + phase_fraction
        )
        candidate_k.update({slow_wait_k - 1, slow_wait_k, slow_wait_k + 1})
        circular_margin = circular_period_s / facility_period_s - 1.0
        if circular_margin > 1e-14:
            slow_min_k = math.ceil(
                (1.0 - phase_fraction) / circular_margin - 1e-12
            )
            candidate_k.update({slow_min_k - 1, slow_min_k, slow_min_k + 1})

        for phasing_revolutions in sorted(
            k for k in candidate_k if 1 <= k <= max_k
        ):
            j_min = math.ceil(
                phasing_revolutions * safe_period_s / facility_period_s
                + phase_fraction
                - 1e-12
            )
            j_max = math.floor(
                min(phasing_revolutions * circular_period_s, max_wait_s)
                / facility_period_s
                + phase_fraction
                + 1e-12
            )
            candidate_integers = {
                j_min,
                j_min + 1,
                j_max - 1,
                j_max,
                phasing_revolutions - 1,
                phasing_revolutions,
                phasing_revolutions + 1,
            }
            for facility_revolutions in candidate_integers:
                if facility_revolutions < j_min or facility_revolutions > j_max:
                    continue
                wait_s = (
                    2.0 * math.pi * facility_revolutions - phase_rad
                ) / mean_motion
                if wait_s <= 0.0 or wait_s > max_wait_s:
                    continue
                phasing_period_s = wait_s / phasing_revolutions
                if not (
                    safe_period_s - 1e-8
                    <= phasing_period_s
                    <= circular_period_s + 1e-8
                ):
                    continue
                phasing_a = (
                    config.MOON_MU_KM3_S2
                    * (phasing_period_s / (2.0 * math.pi)) ** 2
                ) ** (1.0 / 3.0)
                phasing_rp = 2.0 * phasing_a - apolune_radius_km
                if phasing_rp < safe_rp - 1e-7:
                    continue
                phasing_apolune_speed = vis_viva_speed_km_s(
                    apolune_radius_km, phasing_a
                )
                total_dv_m_s = 1000.0 * (
                    abs(phasing_apolune_speed - packet_apolune_speed_km_s)
                    + abs(
                        facility_apolune_speed_km_s - phasing_apolune_speed
                    )
                )
                proposal = (total_dv_m_s, wait_s)
                if best is None or proposal < best:
                    best = proposal
        if best is not None:
            delta_vs.append(best[0])
            waits_days.append(best[1] / 86400.0)
    return delta_vs, waits_days


def packet_interface(
    perilune_radius_km: float,
    apolune_radius_km: float,
    *,
    max_wait_days: float | None = None,
) -> PacketInterface:
    """Surface injection followed by continuous-phase two-burn rendezvous."""

    surface_radius = config.MOON_RADIUS_KM
    packet_a = 0.5 * (surface_radius + apolune_radius_km)
    facility_a = 0.5 * (perilune_radius_km + apolune_radius_km)

    muzzle_speed = vis_viva_speed_km_s(surface_radius, packet_a)
    packet_apolune_speed = vis_viva_speed_km_s(apolune_radius_km, packet_a)
    facility_apolune_speed = vis_viva_speed_km_s(apolune_radius_km, facility_a)
    aligned_dv_m_s = max(
        0.0, (facility_apolune_speed - packet_apolune_speed) * 1000.0
    )
    wait_limit_days = (
        config.MAX_PACKET_WAIT_DAYS if max_wait_days is None else max_wait_days
    )
    continuous_delta_vs, waits_days = _continuous_launch_phasing(
        packet_apolune_speed,
        facility_apolune_speed,
        orbital_period_seconds(facility_a),
        apolune_radius_km,
        wait_limit_days,
    )
    dv_p50 = _upper_quantile(continuous_delta_vs, 0.50)
    dv_p95 = _upper_quantile(continuous_delta_vs, 0.95)
    wait_p50 = _upper_quantile(waits_days, 0.50)
    wait_p95 = _upper_quantile(waits_days, 0.95)
    phase_feasible_fraction = (
        len(continuous_delta_vs) / config.PACKET_LAUNCH_PHASE_SAMPLES
    )
    propellant_fraction_p50 = 1.0 - math.exp(
        -dv_p50 / (config.STANDARD_GRAVITY_M_S2 * config.PACKET_ISP_S)
    )
    propellant_fraction_p95 = 1.0 - math.exp(
        -dv_p95 / (config.STANDARD_GRAVITY_M_S2 * config.PACKET_ISP_S)
    )
    useful_fraction = max(
        0.0,
        1.0
        - propellant_fraction_p95
        - config.PACKET_FIXED_HARDWARE_FRACTION,
    )
    energy_kwh_per_launched_kg = (
        0.5 * muzzle_speed**2 / 3.6 / config.MASS_DRIVER_EFFICIENCY
    )
    energy_kwh_per_useful_kg = (
        energy_kwh_per_launched_kg / useful_fraction
        if useful_fraction > 0.0
        else math.inf
    )
    return PacketInterface(
        muzzle_speed_km_s=muzzle_speed,
        aligned_one_burn_dv_m_s=aligned_dv_m_s,
        continuous_dv_p50_m_s=dv_p50,
        continuous_dv_p95_m_s=dv_p95,
        planned_burn_count=2,
        phase_feasible_fraction=phase_feasible_fraction,
        rendezvous_wait_p50_days=wait_p50,
        rendezvous_wait_p95_days=wait_p95,
        propellant_fraction_p50=propellant_fraction_p50,
        propellant_fraction_p95=propellant_fraction_p95,
        useful_fraction=useful_fraction,
        driver_energy_kwh_per_launched_kg=energy_kwh_per_launched_kg,
        driver_energy_kwh_per_useful_kg=energy_kwh_per_useful_kg,
    )


def tli_interface(perilune_radius_km: float, apolune_radius_km: float) -> TLIInterface:
    facility_a = 0.5 * (perilune_radius_km + apolune_radius_km)
    facility_perilune_speed = vis_viva_speed_km_s(perilune_radius_km, facility_a)
    cases: dict[float, float] = {}
    for vinf in config.TLI_VINF_CASES_KM_S:
        incoming_speed = math.sqrt(
            vinf**2 + 2.0 * config.MOON_MU_KM3_S2 / perilune_radius_km
        )
        cases[vinf] = max(0.0, (incoming_speed - facility_perilune_speed) * 1000.0)
    return TLIInterface(
        one_way_dv_m_s_by_vinf=cases,
        ranking_one_way_dv_m_s=cases[config.TLI_RANKING_VINF_KM_S],
    )


def near_track_passes_per_month(orbits_per_month: float, inclination_deg: float) -> int:
    """Optimistic count of body-fixed latitude crossings near KAT.

    Each ascending/descending crossing sequence is modeled as evenly spaced in
    longitude. Longitude phase is chosen to maximize the number falling inside
    a 250 km surface corridor. This is an upper-bound geometry proxy, not a
    launch or tether-release solution.
    """

    if abs(inclination_deg) + 1e-12 < abs(config.KAT_LAT_DEG):
        return 0
    n = max(1, int(round(orbits_per_month)))
    angular_radius = config.SITE_CORRIDOR_RADIUS_KM / config.MOON_RADIUS_KM
    longitude_half_width = min(
        math.pi,
        angular_radius / max(0.1, math.cos(math.radians(config.KAT_LAT_DEG))),
    )
    track_spacing = 2.0 * math.pi / n
    per_crossing_sequence = min(
        n, int(math.floor(2.0 * longitude_half_width / track_spacing)) + 1
    )
    crossing_sequences = 1 if abs(inclination_deg - abs(config.KAT_LAT_DEG)) < 0.5 else 2
    return crossing_sequences * per_crossing_sequence


def tether_return_interface(
    perilune_radius_km: float, apolune_radius_km: float
) -> TetherReturnInterface:
    """Find the shortest simplified tether that meets the terminal-speed gate."""

    perilune_altitude = perilune_radius_km - config.MOON_RADIUS_KM
    max_length = min(
        config.MAX_TETHER_LENGTH_KM,
        perilune_altitude - config.MIN_RELEASE_ALTITUDE_KM,
    )
    if max_length <= 0.0:
        return TetherReturnInterface(
            False, None, None, None, None, "No release altitude clearance"
        )

    facility_a = 0.5 * (perilune_radius_km + apolune_radius_km)
    hub_speed = vis_viva_speed_km_s(perilune_radius_km, facility_a)
    terminal_limit_km_s = config.RETURN_TERMINAL_DV_LIMIT_M_S / 1000.0

    step = config.TETHER_LENGTH_STEP_KM
    length_km = step
    while length_km <= max_length + 1e-9:
        release_radius = perilune_radius_km - length_km
        fall_speed_sq = 2.0 * config.MOON_MU_KM3_S2 * (
            1.0 / config.MOON_RADIUS_KM - 1.0 / release_radius
        )
        fall_speed_sq = max(0.0, fall_speed_sq)
        if fall_speed_sq <= terminal_limit_km_s**2:
            allowed_horizontal_speed = math.sqrt(
                terminal_limit_km_s**2 - fall_speed_sq
            )
            tip_speed = max(0.0, hub_speed - allowed_horizontal_speed)
            tip_acceleration = (
                tip_speed**2 / length_km * 1000.0 if length_km > 0.0 else math.inf
            )
            if (
                tip_speed <= config.MAX_TETHER_TIP_SPEED_KM_S
                and tip_acceleration <= config.MAX_TETHER_TIP_ACCEL_M_S2
            ):
                terminal_speed = math.sqrt(
                    (hub_speed - tip_speed) ** 2 + fall_speed_sq
                )
                return TetherReturnInterface(
                    True,
                    length_km,
                    tip_speed,
                    tip_acceleration,
                    terminal_speed * 1000.0,
                    "Simplified vertical-tip release meets terminal gate",
                )
        length_km += step

    return TetherReturnInterface(
        False,
        None,
        None,
        None,
        None,
        "No tether configuration meets length, tip-speed, acceleration, and terminal gates",
    )


def evaluate_candidate(candidate: OrbitCandidate) -> ScreenResult:
    a = candidate.semi_major_axis_km
    e = candidate.eccentricity
    perilune_radius = a * (1.0 - e)
    apolune_radius = a * (1.0 + e)
    perilune_altitude = perilune_radius - config.MOON_RADIUS_KM
    apolune_altitude = apolune_radius - config.MOON_RADIUS_KM

    rejection_reasons: list[str] = []
    if perilune_altitude < 0.0:
        rejection_reasons.append("Orbit intersects the lunar reference surface")
    if apolune_altitude > config.MAX_APOLUNE_ALTITUDE_KM:
        rejection_reasons.append("Apolune exceeds coarse lunar-bound screen")

    packet = packet_interface(perilune_radius, apolune_radius)
    tether_return = tether_return_interface(perilune_radius, apolune_radius)
    tli = tli_interface(perilune_radius, apolune_radius)
    passes = near_track_passes_per_month(
        candidate.orbits_per_lunar_rotation, candidate.inclination_deg
    )
    if passes == 0:
        rejection_reasons.append("Orbit inclination cannot cross KAT latitude")
    if packet.phase_feasible_fraction < 1.0 - 1e-12:
        rejection_reasons.append("Not all continuous launch phases find a phasing solution")
    if packet.continuous_dv_p95_m_s > config.PREFERRED_PACKET_DV_LIMIT_M_S:
        rejection_reasons.append("Packet P95 phasing Δv exceeds preferred 100 m/s limit")
    if not tether_return.feasible:
        rejection_reasons.append("Simplified tether return misses terminal gate")

    return ScreenResult(
        orbit=candidate,
        perilune_altitude_km=perilune_altitude,
        apolune_altitude_km=apolune_altitude,
        orbital_period_hours=orbital_period_seconds(a) / 3600.0,
        near_track_passes_per_month=passes,
        packet=packet,
        tether_return=tether_return,
        tli=tli,
        feasible=not rejection_reasons,
        rejection_reasons=tuple(rejection_reasons),
    )
