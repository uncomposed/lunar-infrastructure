"""Reusable lunar-tether orbit, site, access, attitude, and schedule screens.

The architecture-specific DARE calculations live in :mod:`dare_shuttle`.
This module instead accepts a numerical hub ephemeris and a surface site as
typed inputs.  That separation lets the same endpoint, transfer, plane-control,
and event-scheduling tests be applied to another lunar orbit or industrial
location without rewriting the simulation.

Evidence boundaries
-------------------
* Endpoint states are rigid, instantaneous states.  Phase zero places the
  lower arm on the local nadir and the upper arm on the local zenith.
* Lower-port transfers are spherical-Moon, impulsive Lambert screens.
* Upper-port results reconstruct the lunar two-body incoming asymptote.  They
  are a three-dimensional geometry diagnostic, not an Earth-to-Moon transfer.
* Plane-control results are the angular impulse needed to make a rigid rotor
  follow the sampled osculating orbit normals before crediting natural torque.
* A scheduled upper event remains conditional until a transfer and clean-miss
  corridor have been independently verified.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol, Sequence

import numpy as np

from . import config
from .tether_access import (
    TerminalTransfer,
    TetherTipState,
    optimize_terminal_transfer,
    percentile,
)


class FrameGeometry(Protocol):
    """Minimum geometry interface required by the reusable serviceability model."""

    def state_transform(
        self, from_frame: str, to_frame: str, et: float
    ) -> np.ndarray: ...

    def body_position_from_moon(self, body: str, et: float) -> np.ndarray: ...


@dataclass(frozen=True)
class SurfaceSite:
    site_id: str
    latitude_deg: float
    longitude_deg: float
    terminal_altitude_km: float = config.TERMINAL_TARGET_ALTITUDE_KM

    def __post_init__(self) -> None:
        if not self.site_id:
            raise ValueError("Surface site requires a non-empty identifier")
        if not -90.0 <= self.latitude_deg <= 90.0:
            raise ValueError("Surface-site latitude must be in [-90, 90] degrees")
        if not -180.0 <= self.longitude_deg <= 180.0:
            raise ValueError("Surface-site longitude must be in [-180, 180] degrees")
        if self.terminal_altitude_km < 0.0:
            raise ValueError("Surface-site terminal altitude cannot be negative")


@dataclass(frozen=True)
class OrbitEphemeris:
    """A propagated hub trajectory plus discrete candidate event states."""

    orbit_id: str
    epoch_et: float
    characteristic_period_s: float
    times_s: np.ndarray
    states_km_km_s: np.ndarray
    event_times_s: np.ndarray
    event_states_km_km_s: np.ndarray
    source: str = "unspecified"

    def __post_init__(self) -> None:
        times = np.asarray(self.times_s, dtype=float)
        states = np.asarray(self.states_km_km_s, dtype=float)
        event_times = np.asarray(self.event_times_s, dtype=float)
        event_states = np.asarray(self.event_states_km_km_s, dtype=float)
        if not self.orbit_id:
            raise ValueError("Orbit ephemeris requires a non-empty identifier")
        if self.characteristic_period_s <= 0.0:
            raise ValueError("Characteristic period must be positive")
        if times.ndim != 1 or states.shape != (len(times), 6):
            raise ValueError("Ephemeris times/states must have shapes (n,) and (n, 6)")
        if event_times.ndim != 1 or event_states.shape != (len(event_times), 6):
            raise ValueError("Event times/states must have shapes (m,) and (m, 6)")
        if len(times) < 2 or np.any(np.diff(times) <= 0.0):
            raise ValueError("Ephemeris times must be strictly increasing")
        if len(event_times) and np.any(np.diff(event_times) <= 0.0):
            raise ValueError("Event times must be strictly increasing")
        if len(event_times) and (
            event_times[0] < times[0] - 1e-9
            or event_times[-1] > times[-1] + 1e-9
        ):
            raise ValueError("Event times must lie inside the ephemeris interval")


@dataclass(frozen=True)
class TetherFixture:
    fixture_id: str
    lower_arm_km: float
    upper_arm_km: float
    spin_rate_rad_s: float
    rotor_moment_of_inertia_kg_m2: float

    def __post_init__(self) -> None:
        if not self.fixture_id:
            raise ValueError("Tether fixture requires a non-empty identifier")
        if min(
            self.lower_arm_km,
            self.upper_arm_km,
            self.spin_rate_rad_s,
            self.rotor_moment_of_inertia_kg_m2,
        ) <= 0.0:
            raise ValueError("Tether arms, spin rate, and inertia must be positive")


@dataclass(frozen=True)
class EndpointPair:
    lower: TetherTipState
    upper: TetherTipState
    spin_axis_j2000: np.ndarray


@dataclass(frozen=True)
class EndpointOpportunity:
    opportunity_id: str
    orbit_id: str
    site_id: str
    event_index: int
    time_s: float
    hub_altitude_km: float
    hub_latitude_deg: float
    hub_longitude_deg: float
    hub_site_distance_km: float
    lower_tip_altitude_km: float
    lower_tip_latitude_deg: float
    lower_tip_longitude_deg: float
    lower_tip_site_distance_km: float
    lower_tip_relative_speed_m_s: float
    lower_tip: TetherTipState
    upper_tip: TetherTipState
    orbit_normal_j2000: np.ndarray
    orbit_normal_moon_fixed: np.ndarray


@dataclass(frozen=True)
class LowerTransferScreen:
    opportunity_id: str
    time_s: float
    site_distance_km: float
    release: TerminalTransfer
    capture: TerminalTransfer

    @property
    def bidirectional_delta_v_m_s(self) -> float:
        return max(self.release.total_delta_v_m_s, self.capture.total_delta_v_m_s)

    def qualifies(self, delta_v_cap_m_s: float) -> bool:
        return (
            self.release.feasible
            and self.capture.feasible
            and self.bidirectional_delta_v_m_s <= delta_v_cap_m_s
        )


@dataclass(frozen=True)
class UpperApproachScreen:
    opportunity_id: str
    time_s: float
    unbound_tip_state: bool
    lunar_v_infinity_km_s: float
    incoming_asymptote_j2000: np.ndarray | None
    earth_arrival_line_angle_deg: float
    transfer_verified: bool = False
    clean_miss_verified: bool = False


@dataclass(frozen=True)
class PlaneControlStep:
    start_opportunity_id: str
    end_opportunity_id: str
    duration_s: float
    plane_change_deg: float
    angular_impulse_n_m_s: float
    average_torque_n_m: float


@dataclass(frozen=True)
class PlaneControlSummary:
    sample_count: int
    rotor_angular_momentum_n_m_s: float
    rotor_spin_energy_gj: float
    maximum_plane_step_deg: float
    p95_plane_step_deg: float
    maximum_average_torque_n_m: float
    p95_average_torque_n_m: float
    accumulated_scalar_angular_impulse_n_m_s: float
    ideal_spin_energy_change_gj: float
    steps: tuple[PlaneControlStep, ...]


@dataclass(frozen=True)
class LocalDispersionSummary:
    opportunity_id: str
    samples: int
    lower_site_distance_p50_km: float
    lower_site_distance_p95_km: float
    lower_relative_speed_p50_m_s: float
    lower_relative_speed_p95_m_s: float
    upper_v_infinity_p50_km_s: float
    upper_v_infinity_p95_km_s: float
    propagation_dispersion_verified: bool = False


@dataclass(frozen=True)
class ServiceWindow:
    opportunity_id: str
    time_s: float
    supported_event_types: frozenset[str]
    conditional_event_types: frozenset[str] = frozenset()


@dataclass(frozen=True)
class EventSequence:
    sequence_id: str
    event_types: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.sequence_id or not self.event_types or any(
            not event for event in self.event_types
        ):
            raise ValueError("Event sequence requires an identifier and event types")


@dataclass(frozen=True)
class ScheduledEvent:
    cycle_index: int
    sequence_index: int
    event_type: str
    opportunity_id: str
    time_s: float
    conditional: bool


@dataclass(frozen=True)
class ScheduleResult:
    sequence_id: str
    requested_horizon_s: float
    complete_cycles: int
    scheduled_events: tuple[ScheduledEvent, ...]
    incomplete_cycle_events: int
    maximum_interevent_gap_s: float
    uses_conditional_upper_evidence: bool

    @property
    def promotion_pass(self) -> bool:
        return self.complete_cycles > 0 and not self.uses_conditional_upper_evidence


MATCHED_40T_TEN_EVENT_SEQUENCE = EventSequence(
    sequence_id="matched_40t_10t_lower_terminal",
    event_types=(
        "upper_capture",
        "lower_delivery",
        "lower_delivery",
        "lower_delivery",
        "lower_delivery",
        "lower_pickup",
        "lower_pickup",
        "lower_pickup",
        "lower_pickup",
        "upper_throw",
    ),
)

UNILATERAL_THREE_EVENT_SEQUENCE = EventSequence(
    sequence_id="unilateral_40t_import_two_lower_pickups",
    event_types=("upper_capture", "lower_pickup", "lower_pickup"),
)


def _unit(vector: np.ndarray, *, label: str) -> np.ndarray:
    value = np.asarray(vector, dtype=float)
    magnitude = float(np.linalg.norm(value))
    if magnitude <= 1e-15:
        raise ValueError(f"{label} has zero magnitude")
    return value / magnitude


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


def _great_circle_distance_km(
    first_unit: np.ndarray, second_unit: np.ndarray
) -> float:
    angle = math.acos(
        float(np.clip(np.dot(_unit(first_unit, label="first position"), _unit(second_unit, label="second position")), -1.0, 1.0))
    )
    return config.MOON_RADIUS_KM * angle


def surface_site_state_j2000(
    geometry: FrameGeometry,
    epoch_et: float,
    elapsed_s: float,
    site: SurfaceSite,
) -> tuple[np.ndarray, np.ndarray]:
    """Return the inertial state of a site-fixed terminal.

    A six-state transform is used so the lunar orientation/libration model,
    rather than a uniform-rotation approximation, supplies terminal velocity.
    """

    radius_km = config.MOON_RADIUS_KM + site.terminal_altitude_km
    state_me = np.concatenate(
        (radius_km * _surface_unit(site.latitude_deg, site.longitude_deg), np.zeros(3))
    )
    transformed = (
        geometry.state_transform("MOON_ME", "J2000", epoch_et + elapsed_s)
        @ state_me
    )
    return transformed[:3], transformed[3:]


def tether_endpoint_pair(
    hub_state_km_km_s: np.ndarray,
    tether: TetherFixture,
    *,
    phase_rad: float = 0.0,
) -> EndpointPair:
    """Return rigid lower/upper endpoint states at an instantaneous spin phase.

    ``phase_rad=0`` is the exchange phase: the lower arm points nadir and its
    rotational velocity opposes the hub's local transverse velocity.  The
    phase-generalized state is a local rigid-rotor screen; it does not include
    flexible modes or the derivative of a commanded orbital frame.
    """

    hub = np.asarray(hub_state_km_km_s, dtype=float)
    if hub.shape != (6,):
        raise ValueError("Hub state must have shape (6,)")
    radial = _unit(hub[:3], label="hub radius")
    normal = _unit(np.cross(hub[:3], hub[3:]), label="hub angular momentum")
    transverse = _unit(np.cross(normal, radial), label="hub transverse")
    line = math.cos(phase_rad) * radial + math.sin(phase_rad) * transverse
    phase_tangent = (
        -math.sin(phase_rad) * radial + math.cos(phase_rad) * transverse
    )
    lower = TetherTipState(
        position_km=hub[:3] - tether.lower_arm_km * line,
        velocity_km_s=(
            hub[3:]
            - tether.spin_rate_rad_s * tether.lower_arm_km * phase_tangent
        ),
    )
    upper = TetherTipState(
        position_km=hub[:3] + tether.upper_arm_km * line,
        velocity_km_s=(
            hub[3:]
            + tether.spin_rate_rad_s * tether.upper_arm_km * phase_tangent
        ),
    )
    return EndpointPair(lower=lower, upper=upper, spin_axis_j2000=normal)


def rotor_inertia_proxy_kg_m2(
    *,
    upper_end_mass_t: float,
    lower_end_mass_t: float,
    upper_fiber_mass_t: float,
    lower_fiber_mass_t: float,
    upper_arm_km: float,
    lower_arm_km: float,
) -> float:
    """Return a transparent point-end/uniform-arm moment-of-inertia proxy."""

    values = (
        upper_end_mass_t,
        lower_end_mass_t,
        upper_fiber_mass_t,
        lower_fiber_mass_t,
        upper_arm_km,
        lower_arm_km,
    )
    if min(values) < 0.0 or min(upper_arm_km, lower_arm_km) <= 0.0:
        raise ValueError("Rotor inertia inputs must be non-negative with positive arms")
    upper_m = upper_arm_km * 1000.0
    lower_m = lower_arm_km * 1000.0
    return 1000.0 * (
        upper_end_mass_t * upper_m**2
        + lower_end_mass_t * lower_m**2
        + upper_fiber_mass_t * upper_m**2 / 3.0
        + lower_fiber_mass_t * lower_m**2 / 3.0
    )


def enumerate_endpoint_opportunities(
    geometry: FrameGeometry,
    orbit: OrbitEphemeris,
    site: SurfaceSite,
    tether: TetherFixture,
    *,
    maximum_time_s: float | None = None,
) -> tuple[EndpointOpportunity, ...]:
    """Evaluate complete rigid endpoint states at every supplied orbit event."""

    site_unit = _surface_unit(site.latitude_deg, site.longitude_deg)
    rows: list[EndpointOpportunity] = []
    for index, (time_s, hub_state) in enumerate(
        zip(orbit.event_times_s, orbit.event_states_km_km_s)
    ):
        time_s = float(time_s)
        if maximum_time_s is not None and time_s > maximum_time_s + 1e-9:
            continue
        pair = tether_endpoint_pair(hub_state, tether)
        transform = geometry.state_transform(
            "J2000", "MOON_ME", orbit.epoch_et + time_s
        )
        hub_me = transform @ hub_state
        lower_me = transform @ np.concatenate(
            (pair.lower.position_km, pair.lower.velocity_km_s)
        )
        normal_me = _unit(
            np.cross(hub_me[:3], hub_me[3:]), label="Moon-fixed orbit normal"
        )
        hub_unit = _unit(hub_me[:3], label="Moon-fixed hub position")
        lower_unit = _unit(lower_me[:3], label="Moon-fixed lower-tip position")
        terminal_position, terminal_velocity = surface_site_state_j2000(
            geometry, orbit.epoch_et, time_s, site
        )
        rows.append(
            EndpointOpportunity(
                opportunity_id=f"{orbit.orbit_id}:{site.site_id}:{index:05d}",
                orbit_id=orbit.orbit_id,
                site_id=site.site_id,
                event_index=index,
                time_s=time_s,
                hub_altitude_km=float(np.linalg.norm(hub_state[:3]))
                - config.MOON_RADIUS_KM,
                hub_latitude_deg=math.degrees(math.asin(hub_unit[2])),
                hub_longitude_deg=math.degrees(math.atan2(hub_unit[1], hub_unit[0])),
                hub_site_distance_km=_great_circle_distance_km(hub_unit, site_unit),
                lower_tip_altitude_km=float(np.linalg.norm(pair.lower.position_km))
                - config.MOON_RADIUS_KM,
                lower_tip_latitude_deg=math.degrees(math.asin(lower_unit[2])),
                lower_tip_longitude_deg=math.degrees(
                    math.atan2(lower_unit[1], lower_unit[0])
                ),
                lower_tip_site_distance_km=_great_circle_distance_km(
                    lower_unit, site_unit
                ),
                lower_tip_relative_speed_m_s=1000.0
                * float(np.linalg.norm(pair.lower.velocity_km_s - terminal_velocity)),
                lower_tip=pair.lower,
                upper_tip=pair.upper,
                orbit_normal_j2000=pair.spin_axis_j2000,
                orbit_normal_moon_fixed=normal_me,
            )
        )
    return tuple(rows)


def screen_lower_transfers(
    geometry: FrameGeometry,
    orbit: OrbitEphemeris,
    site: SurfaceSite,
    opportunities: Sequence[EndpointOpportunity],
    *,
    maximum_site_distance_km: float = config.SITE_CORRIDOR_RADIUS_KM,
    flight_times_s: np.ndarray | None = None,
) -> tuple[LowerTransferScreen, ...]:
    """Solve bidirectional terminal arcs for the geometrically nearby events."""

    def target_state(time_s: float) -> tuple[np.ndarray, np.ndarray]:
        return surface_site_state_j2000(geometry, orbit.epoch_et, time_s, site)

    rows: list[LowerTransferScreen] = []
    for opportunity in opportunities:
        if opportunity.lower_tip_site_distance_km > maximum_site_distance_km:
            continue
        release = optimize_terminal_transfer(
            "release",
            opportunity.lower_tip,
            opportunity.time_s,
            target_state,
            flight_times_s=flight_times_s,
        )
        capture = optimize_terminal_transfer(
            "capture",
            opportunity.lower_tip,
            opportunity.time_s,
            target_state,
            flight_times_s=flight_times_s,
        )
        rows.append(
            LowerTransferScreen(
                opportunity_id=opportunity.opportunity_id,
                time_s=opportunity.time_s,
                site_distance_km=opportunity.lower_tip_site_distance_km,
                release=release,
                capture=capture,
            )
        )
    return tuple(rows)


def _incoming_hyperbolic_asymptote(
    state_km_km_s: np.ndarray,
) -> tuple[float, np.ndarray | None]:
    position = np.asarray(state_km_km_s[:3], dtype=float)
    velocity = np.asarray(state_km_km_s[3:], dtype=float)
    radius = float(np.linalg.norm(position))
    energy = 0.5 * float(np.dot(velocity, velocity)) - config.MOON_MU_KM3_S2 / radius
    if energy <= 0.0:
        return 0.0, None
    angular_momentum = np.cross(position, velocity)
    eccentricity_vector = (
        np.cross(velocity, angular_momentum) / config.MOON_MU_KM3_S2
        - position / radius
    )
    eccentricity = float(np.linalg.norm(eccentricity_vector))
    if eccentricity <= 1.0:
        return math.sqrt(2.0 * energy), None
    periapsis_axis = eccentricity_vector / eccentricity
    normal = _unit(angular_momentum, label="hyperbolic angular momentum")
    transverse_axis = _unit(
        np.cross(normal, periapsis_axis), label="hyperbolic transverse axis"
    )
    anomaly_at_infinity = math.acos(-1.0 / eccentricity)
    incoming_position_direction = (
        math.cos(-anomaly_at_infinity) * periapsis_axis
        + math.sin(-anomaly_at_infinity) * transverse_axis
    )
    incoming_velocity_direction = -_unit(
        incoming_position_direction, label="incoming asymptote"
    )
    return math.sqrt(2.0 * energy), incoming_velocity_direction


def screen_upper_approaches(
    geometry: FrameGeometry,
    orbit: OrbitEphemeris,
    opportunities: Sequence[EndpointOpportunity],
    *,
    reference_body: str = "EARTH",
) -> tuple[UpperApproachScreen, ...]:
    """Reconstruct each upper tip's incoming lunar two-body asymptote.

    The angle is measured against motion from the reference body toward the
    Moon.  It exposes three-dimensional geometry variation but is deliberately
    not used as proof of a finite Earth-to-Moon transfer.
    """

    rows: list[UpperApproachScreen] = []
    for opportunity in opportunities:
        state = np.concatenate(
            (opportunity.upper_tip.position_km, opportunity.upper_tip.velocity_km_s)
        )
        vinf, direction = _incoming_hyperbolic_asymptote(state)
        if direction is None:
            angle = math.inf
        else:
            body_position = geometry.body_position_from_moon(
                reference_body, orbit.epoch_et + opportunity.time_s
            )
            arrival_line = -_unit(body_position, label=f"Moon-to-{reference_body}")
            angle = math.degrees(
                math.acos(float(np.clip(np.dot(direction, arrival_line), -1.0, 1.0)))
            )
        rows.append(
            UpperApproachScreen(
                opportunity_id=opportunity.opportunity_id,
                time_s=opportunity.time_s,
                unbound_tip_state=direction is not None,
                lunar_v_infinity_km_s=vinf,
                incoming_asymptote_j2000=direction,
                earth_arrival_line_angle_deg=angle,
            )
        )
    return tuple(rows)


def plane_control_screen(
    opportunities: Sequence[EndpointOpportunity],
    tether: TetherFixture,
    *,
    use_moon_fixed_normals: bool = False,
) -> PlaneControlSummary:
    """Compute rigid-rotor plane-following impulse without a spin-down fiction."""

    angular_momentum = (
        tether.rotor_moment_of_inertia_kg_m2 * tether.spin_rate_rad_s
    )
    spin_energy_gj = (
        0.5
        * tether.rotor_moment_of_inertia_kg_m2
        * tether.spin_rate_rad_s**2
        / 1e9
    )
    steps: list[PlaneControlStep] = []
    for first, second in zip(opportunities, opportunities[1:]):
        duration = second.time_s - first.time_s
        if duration <= 0.0:
            raise ValueError("Opportunities must be strictly time ordered")
        first_normal = (
            first.orbit_normal_moon_fixed
            if use_moon_fixed_normals
            else first.orbit_normal_j2000
        )
        second_normal = (
            second.orbit_normal_moon_fixed
            if use_moon_fixed_normals
            else second.orbit_normal_j2000
        )
        dot = float(np.clip(np.dot(first_normal, second_normal), -1.0, 1.0))
        angle = math.acos(dot)
        delta_h = angular_momentum * math.sqrt(max(0.0, 2.0 - 2.0 * dot))
        steps.append(
            PlaneControlStep(
                start_opportunity_id=first.opportunity_id,
                end_opportunity_id=second.opportunity_id,
                duration_s=duration,
                plane_change_deg=math.degrees(angle),
                angular_impulse_n_m_s=delta_h,
                average_torque_n_m=delta_h / duration,
            )
        )
    plane_steps = [row.plane_change_deg for row in steps]
    torques = [row.average_torque_n_m for row in steps]
    return PlaneControlSummary(
        sample_count=len(opportunities),
        rotor_angular_momentum_n_m_s=angular_momentum,
        rotor_spin_energy_gj=spin_energy_gj,
        maximum_plane_step_deg=max(plane_steps, default=0.0),
        p95_plane_step_deg=percentile(plane_steps, 0.95) if plane_steps else 0.0,
        maximum_average_torque_n_m=max(torques, default=0.0),
        p95_average_torque_n_m=percentile(torques, 0.95) if torques else 0.0,
        accumulated_scalar_angular_impulse_n_m_s=sum(
            row.angular_impulse_n_m_s for row in steps
        ),
        ideal_spin_energy_change_gj=0.0,
        steps=tuple(steps),
    )


def local_endpoint_dispersion(
    geometry: FrameGeometry,
    orbit: OrbitEphemeris,
    site: SurfaceSite,
    tether: TetherFixture,
    opportunity: EndpointOpportunity,
    *,
    samples: int,
    position_sigma_km: float,
    velocity_sigma_m_s: float,
    spin_phase_sigma_deg: float,
    random_seed: int = 0,
) -> LocalDispersionSummary:
    """Disperse one event state without claiming long-horizon propagation evidence."""

    if samples <= 0 or min(position_sigma_km, velocity_sigma_m_s, spin_phase_sigma_deg) < 0.0:
        raise ValueError("Dispersion samples must be positive and sigmas non-negative")
    event_state = np.asarray(
        orbit.event_states_km_km_s[opportunity.event_index], dtype=float
    )
    terminal_position, terminal_velocity = surface_site_state_j2000(
        geometry, orbit.epoch_et, opportunity.time_s, site
    )
    site_unit = _surface_unit(site.latitude_deg, site.longitude_deg)
    transform = geometry.state_transform(
        "J2000", "MOON_ME", orbit.epoch_et + opportunity.time_s
    )
    rng = np.random.default_rng(random_seed)
    distances: list[float] = []
    speeds: list[float] = []
    vinfs: list[float] = []
    for _ in range(samples):
        perturbed = event_state.copy()
        perturbed[:3] += rng.normal(0.0, position_sigma_km, 3)
        perturbed[3:] += rng.normal(0.0, velocity_sigma_m_s / 1000.0, 3)
        phase = math.radians(rng.normal(0.0, spin_phase_sigma_deg))
        pair = tether_endpoint_pair(perturbed, tether, phase_rad=phase)
        lower_me = transform @ np.concatenate(
            (pair.lower.position_km, pair.lower.velocity_km_s)
        )
        distances.append(_great_circle_distance_km(lower_me[:3], site_unit))
        speeds.append(
            1000.0 * float(np.linalg.norm(pair.lower.velocity_km_s - terminal_velocity))
        )
        vinf, _direction = _incoming_hyperbolic_asymptote(
            np.concatenate((pair.upper.position_km, pair.upper.velocity_km_s))
        )
        vinfs.append(vinf)
    return LocalDispersionSummary(
        opportunity_id=opportunity.opportunity_id,
        samples=samples,
        lower_site_distance_p50_km=percentile(distances, 0.50),
        lower_site_distance_p95_km=percentile(distances, 0.95),
        lower_relative_speed_p50_m_s=percentile(speeds, 0.50),
        lower_relative_speed_p95_m_s=percentile(speeds, 0.95),
        upper_v_infinity_p50_km_s=percentile(vinfs, 0.50),
        upper_v_infinity_p95_km_s=percentile(vinfs, 0.95),
    )


def build_service_windows(
    opportunities: Sequence[EndpointOpportunity],
    lower_screens: Sequence[LowerTransferScreen],
    upper_screens: Sequence[UpperApproachScreen],
    *,
    lower_delta_v_cap_m_s: float,
) -> tuple[ServiceWindow, ...]:
    """Merge lower solved events and conditional upper geometry by opportunity."""

    if lower_delta_v_cap_m_s < 0.0:
        raise ValueError("Lower delta-v cap cannot be negative")
    lower_by_id = {row.opportunity_id: row for row in lower_screens}
    upper_by_id = {row.opportunity_id: row for row in upper_screens}
    windows: list[ServiceWindow] = []
    for opportunity in opportunities:
        supported: set[str] = set()
        conditional: set[str] = set()
        lower = lower_by_id.get(opportunity.opportunity_id)
        if lower is not None and lower.qualifies(lower_delta_v_cap_m_s):
            supported.update(("lower_delivery", "lower_pickup"))
        upper = upper_by_id.get(opportunity.opportunity_id)
        if upper is not None and upper.unbound_tip_state:
            supported.update(("upper_capture", "upper_throw"))
            if not upper.transfer_verified or not upper.clean_miss_verified:
                conditional.update(("upper_capture", "upper_throw"))
        if supported:
            windows.append(
                ServiceWindow(
                    opportunity_id=opportunity.opportunity_id,
                    time_s=opportunity.time_s,
                    supported_event_types=frozenset(supported),
                    conditional_event_types=frozenset(conditional),
                )
            )
    return tuple(sorted(windows, key=lambda row: row.time_s))


def schedule_repeating_sequence(
    windows: Sequence[ServiceWindow],
    sequence: EventSequence,
    *,
    horizon_s: float,
    minimum_event_separation_s: float = 0.0,
) -> ScheduleResult:
    """Greedily schedule ordered cycles with at most one event per opportunity.

    For a fixed ordered sequence, earliest-feasible assignment maximizes the
    number of completed cycles.  The scheduler does not grant simultaneous
    upper/lower success even when a window supports both event types.
    """

    if horizon_s <= 0.0 or minimum_event_separation_s < 0.0:
        raise ValueError("Scheduling horizon must be positive and separation non-negative")
    available = [
        row for row in sorted(windows, key=lambda item: item.time_s)
        if 0.0 <= row.time_s <= horizon_s + 1e-9
    ]
    used: set[str] = set()
    scheduled: list[ScheduledEvent] = []
    cycle_index = 0
    sequence_index = 0
    cursor = -math.inf
    search_start = 0
    while search_start < len(available):
        event_type = sequence.event_types[sequence_index]
        selected_index: int | None = None
        for index in range(search_start, len(available)):
            window = available[index]
            if window.opportunity_id in used:
                continue
            if window.time_s < cursor + minimum_event_separation_s - 1e-9:
                continue
            if event_type in window.supported_event_types:
                selected_index = index
                break
        if selected_index is None:
            break
        selected = available[selected_index]
        scheduled.append(
            ScheduledEvent(
                cycle_index=cycle_index,
                sequence_index=sequence_index,
                event_type=event_type,
                opportunity_id=selected.opportunity_id,
                time_s=selected.time_s,
                conditional=event_type in selected.conditional_event_types,
            )
        )
        used.add(selected.opportunity_id)
        cursor = selected.time_s
        search_start = selected_index + 1
        sequence_index += 1
        if sequence_index == len(sequence.event_types):
            cycle_index += 1
            sequence_index = 0
    gaps = [
        later.time_s - earlier.time_s
        for earlier, later in zip(scheduled, scheduled[1:])
    ]
    return ScheduleResult(
        sequence_id=sequence.sequence_id,
        requested_horizon_s=horizon_s,
        complete_cycles=cycle_index,
        scheduled_events=tuple(scheduled),
        incomplete_cycle_events=sequence_index,
        maximum_interevent_gap_s=max(gaps, default=0.0),
        uses_conditional_upper_evidence=any(row.conditional for row in scheduled),
    )
