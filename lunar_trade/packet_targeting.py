"""Fixed-rail mass-driver packet targeting to a numerical hub ephemeris.

This is the first operational packet layer beyond the architecture's analytic
continuous-phase proxy.  A rail fixed in the lunar body frame launches a
packet at a selectable time and muzzle speed.  The packet coasts ballistically,
then uses one correction impulse and one terminal velocity-match impulse to
rendezvous with the interpolated hub state.

The packet arcs currently use point-mass lunar gravity while the hub ephemeris
comes from GRGM1200B/DE440 propagation.  This makes the fixed geometry and
moving target real, but remains a screening solver pending full-force packet
multiple shooting, finite burns, navigation dispersions, and missed-shot
impact-footprint verification.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline

from . import config
from .high_fidelity import SpiceGeometry, _site_basis_me
from .tether_access import _minimum_arc_altitude_km, lambert_zero_revolution


@dataclass(frozen=True)
class FixedRail:
    """A rail orientation fixed in MOON_ME at the launch site.

    Azimuth is clockwise from local north (90 degrees is east).  Elevation is
    above the local horizontal.  A horizontal, along-track rail is the
    literature-grounded baseline for a surface-perilune ballistic launch.
    """

    latitude_deg: float = config.KAT_LAT_DEG
    longitude_deg: float = config.KAT_LON_DEG
    azimuth_deg: float = 90.0
    elevation_deg: float = 0.0


@dataclass(frozen=True)
class PacketRendezvousSolution:
    feasible: bool
    launch_time_s: float
    arrival_time_s: float
    flight_time_s: float
    correction_time_s: float
    muzzle_speed_km_s: float
    correction_delta_v_m_s: float
    terminal_delta_v_m_s: float
    total_onboard_delta_v_m_s: float
    minimum_ballistic_altitude_km: float
    minimum_transfer_altitude_km: float
    rendezvous_position_error_km: float
    rail: FixedRail
    missed_shot_disposition_verified: bool = False
    reason: str = ""


def fixed_rail_launch_state_j2000(
    geometry: SpiceGeometry,
    epoch_et: float,
    launch_time_s: float,
    rail: FixedRail,
    muzzle_speed_km_s: float,
) -> np.ndarray:
    """Construct a launch state from a body-fixed site and rail direction."""

    if muzzle_speed_km_s <= 0.0:
        raise ValueError("Muzzle speed must be positive")
    radial, east, north = _site_basis_me(rail.latitude_deg, rail.longitude_deg)
    azimuth = math.radians(rail.azimuth_deg)
    elevation = math.radians(rail.elevation_deg)
    horizontal = math.cos(azimuth) * north + math.sin(azimuth) * east
    relative_velocity_me = muzzle_speed_km_s * (
        math.cos(elevation) * horizontal + math.sin(elevation) * radial
    )
    state_me = np.concatenate(
        (config.MOON_RADIUS_KM * radial, relative_velocity_me)
    )
    return (
        geometry.state_transform(
            "MOON_ME", "J2000", epoch_et + launch_time_s
        )
        @ state_me
    )


def _two_body_derivative(_time_s: float, state: np.ndarray) -> np.ndarray:
    position = state[:3]
    return np.concatenate(
        (
            state[3:],
            -config.MOON_MU_KM3_S2 * position / np.linalg.norm(position) ** 3,
        )
    )


def _coast(
    state: np.ndarray, duration_s: float, *, samples: int = 41
) -> tuple[np.ndarray, float, bool]:
    if duration_s <= 0.0:
        raise ValueError("Coast duration must be positive")
    solution = solve_ivp(
        _two_body_derivative,
        (0.0, duration_s),
        np.asarray(state, dtype=float),
        method="DOP853",
        t_eval=np.linspace(0.0, duration_s, samples),
        rtol=2e-10,
        atol=1e-12,
    )
    if not solution.success:
        return np.full(6, math.nan), -math.inf, False
    altitudes = np.linalg.norm(solution.y[:3].T, axis=1) - config.MOON_RADIUS_KM
    return solution.y[:, -1], float(np.min(altitudes)), True


def search_fixed_rail_packet_rendezvous(
    geometry: SpiceGeometry,
    epoch_et: float,
    hub_times_s: np.ndarray,
    hub_states_km_km_s: np.ndarray,
    rail: FixedRail,
    *,
    launch_times_s: Iterable[float],
    muzzle_speeds_km_s: Iterable[float],
    flight_times_s: Iterable[float],
    correction_fractions: Iterable[float] = (0.25, 0.5, 0.75),
    minimum_altitude_km: float = 0.0,
) -> PacketRendezvousSolution:
    """Search launch phase, speed, flight time, and correction timing.

    The returned solution is ranked by onboard delta-v and then flight time.
    Rail azimuth/elevation are fixed for the complete search and therefore do
    not become an unreported shot-by-shot control authority.
    """

    hub_times = np.asarray(hub_times_s, dtype=float)
    hub_states = np.asarray(hub_states_km_km_s, dtype=float)
    if hub_times.ndim != 1 or hub_states.shape != (len(hub_times), 6):
        raise ValueError("Hub ephemeris must have shapes (n,) and (n, 6)")
    if len(hub_times) < 2 or np.any(np.diff(hub_times) <= 0.0):
        raise ValueError("Hub times must be strictly increasing")
    hub_spline = CubicSpline(hub_times, hub_states, axis=0)
    best: PacketRendezvousSolution | None = None
    attempted = 0

    for launch_time in launch_times_s:
        launch_time = float(launch_time)
        if launch_time < hub_times[0] or launch_time >= hub_times[-1]:
            continue
        for muzzle_speed in muzzle_speeds_km_s:
            launch_state = fixed_rail_launch_state_j2000(
                geometry, epoch_et, launch_time, rail, float(muzzle_speed)
            )
            for flight_time in flight_times_s:
                flight_time = float(flight_time)
                arrival_time = launch_time + flight_time
                if flight_time <= 0.0 or arrival_time > hub_times[-1]:
                    continue
                hub_arrival = np.asarray(hub_spline(arrival_time), dtype=float)
                for fraction in correction_fractions:
                    fraction = float(fraction)
                    if not 0.0 < fraction < 1.0:
                        raise ValueError("Correction fractions must be in (0, 1)")
                    attempted += 1
                    correction_elapsed = fraction * flight_time
                    ballistic_state, ballistic_minimum, coast_ok = _coast(
                        launch_state, correction_elapsed
                    )
                    # The launch point itself is at zero reference-sphere
                    # altitude, so a small numerical tolerance is necessary.
                    if not coast_ok or ballistic_minimum < minimum_altitude_km - 0.02:
                        continue
                    transfer_time = flight_time - correction_elapsed
                    try:
                        transfer_departure, transfer_arrival = (
                            lambert_zero_revolution(
                                ballistic_state[:3],
                                hub_arrival[:3],
                                transfer_time,
                            )
                        )
                    except ValueError:
                        continue
                    transfer_minimum = _minimum_arc_altitude_km(
                        ballistic_state[:3], transfer_departure, transfer_time
                    )
                    if transfer_minimum < minimum_altitude_km - 0.02:
                        continue
                    correction_delta_v = 1000.0 * float(
                        np.linalg.norm(transfer_departure - ballistic_state[3:])
                    )
                    terminal_delta_v = 1000.0 * float(
                        np.linalg.norm(hub_arrival[3:] - transfer_arrival)
                    )
                    # Independently propagate the Lambert arc for an endpoint
                    # residual rather than accepting algebraic closure alone.
                    final_state, _minimum, final_ok = _coast(
                        np.concatenate((ballistic_state[:3], transfer_departure)),
                        transfer_time,
                    )
                    position_error = (
                        float(np.linalg.norm(final_state[:3] - hub_arrival[:3]))
                        if final_ok
                        else math.inf
                    )
                    proposal = PacketRendezvousSolution(
                        feasible=final_ok and position_error <= 0.01,
                        launch_time_s=launch_time,
                        arrival_time_s=arrival_time,
                        flight_time_s=flight_time,
                        correction_time_s=launch_time + correction_elapsed,
                        muzzle_speed_km_s=float(muzzle_speed),
                        correction_delta_v_m_s=correction_delta_v,
                        terminal_delta_v_m_s=terminal_delta_v,
                        total_onboard_delta_v_m_s=(
                            correction_delta_v + terminal_delta_v
                        ),
                        minimum_ballistic_altitude_km=ballistic_minimum,
                        minimum_transfer_altitude_km=transfer_minimum,
                        rendezvous_position_error_km=position_error,
                        rail=rail,
                    )
                    if proposal.feasible and (
                        best is None
                        or (
                            proposal.total_onboard_delta_v_m_s,
                            proposal.flight_time_s,
                        )
                        < (best.total_onboard_delta_v_m_s, best.flight_time_s)
                    ):
                        best = proposal

    if best is not None:
        return best
    return PacketRendezvousSolution(
        feasible=False,
        launch_time_s=math.nan,
        arrival_time_s=math.nan,
        flight_time_s=math.nan,
        correction_time_s=math.nan,
        muzzle_speed_km_s=math.nan,
        correction_delta_v_m_s=math.inf,
        terminal_delta_v_m_s=math.inf,
        total_onboard_delta_v_m_s=math.inf,
        minimum_ballistic_altitude_km=-math.inf,
        minimum_transfer_altitude_km=-math.inf,
        rendezvous_position_error_km=math.inf,
        rail=rail,
        reason=f"No terrain-clearing solution in {attempted} fixed-rail trials",
    )


def scan_fixed_rail_packet_launch_phases(
    geometry: SpiceGeometry,
    epoch_et: float,
    hub_times_s: np.ndarray,
    hub_states_km_km_s: np.ndarray,
    rail: FixedRail,
    *,
    launch_times_s: Iterable[float],
    muzzle_speeds_km_s: Iterable[float],
    flight_times_s: Iterable[float],
    correction_fractions: Iterable[float] = (0.25, 0.5, 0.75),
    minimum_altitude_km: float = 0.0,
) -> tuple[PacketRendezvousSolution, ...]:
    """Return the best solution at every sampled fixed-rail launch epoch."""

    muzzle_speeds = tuple(float(value) for value in muzzle_speeds_km_s)
    flight_times = tuple(float(value) for value in flight_times_s)
    fractions = tuple(float(value) for value in correction_fractions)
    return tuple(
        search_fixed_rail_packet_rendezvous(
            geometry,
            epoch_et,
            hub_times_s,
            hub_states_km_km_s,
            rail,
            launch_times_s=(float(launch_time),),
            muzzle_speeds_km_s=muzzle_speeds,
            flight_times_s=flight_times,
            correction_fractions=fractions,
            minimum_altitude_km=minimum_altitude_km,
        )
        for launch_time in launch_times_s
    )
