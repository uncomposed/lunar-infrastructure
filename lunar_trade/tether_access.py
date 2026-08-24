"""State-based screening for lunar rotating-tether exchange windows.

The analytic architecture screen counts ground-track crossings.  This module
instead evaluates the state that matters operationally: the position and
velocity of a nadir-pointing tether tip, and a powered terminal carrier that
must transfer between that state and a rotating lunar site.

The terminal arc is a spherical-Moon, zero-revolution Lambert solution.  It is
appropriate for search and ranking, not finite-burn landing or capture design.
Hub safety is evaluated separately with the repository's GRGM1200B/DE440
propagator.  A global LOLA terrain envelope makes the passive tip-clearance
test independent of tether attitude and local topography.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar

from . import config


@dataclass(frozen=True)
class TetherTipState:
    position_km: np.ndarray
    velocity_km_s: np.ndarray


@dataclass(frozen=True)
class TerminalTransfer:
    feasible: bool
    direction: str
    flight_time_s: float
    departure_delta_v_m_s: float
    arrival_delta_v_m_s: float
    total_delta_v_m_s: float
    minimum_altitude_km: float
    reason: str = ""


@dataclass(frozen=True)
class ExchangeWindow:
    time_s: float
    hub_altitude_km: float
    tip_altitude_km: float
    site_distance_km: float
    release: TerminalTransfer
    capture: TerminalTransfer

    @property
    def bidirectional_delta_v_m_s(self) -> float:
        """The worse terminal-carrier budget for a paired exchange."""

        return max(self.release.total_delta_v_m_s, self.capture.total_delta_v_m_s)

    def meets_delta_v_cap(self, cap_m_s: float) -> bool:
        return (
            self.release.feasible
            and self.capture.feasible
            and self.bidirectional_delta_v_m_s <= cap_m_s
        )


@dataclass(frozen=True)
class TetherSafetyCase:
    """Typed safety result for a retractable lunar momentum-exchange tether.

    Passive survival, active retrieval, and severance are deliberately kept as
    separate gates.  A redundant maneuvering system cannot turn an unverified
    abort or debris trajectory into a passive-clearance pass.
    """

    retracted_clearance_km: float
    retracted_four_month_pass: bool
    deployed_clearance_km: float | None
    deployed_window_pass: bool | None
    retrieval_time_required_s: float | None
    retrieval_time_available_s: float | None
    retrieval_abort_pass: bool | None
    distal_severance_trajectory_safe: bool | None
    proximal_severance_trajectory_safe: bool | None

    @property
    def severance_verified(self) -> bool:
        return (
            self.distal_severance_trajectory_safe is True
            and self.proximal_severance_trajectory_safe is True
        )

    @property
    def reduced_clearance_promotion_pass(self) -> bool:
        """True only when every safety layer has affirmative evidence."""

        return (
            self.retracted_four_month_pass
            and self.deployed_window_pass is True
            and self.retrieval_abort_pass is True
            and self.severance_verified
        )


def passive_tip_clearance_km(
    minimum_hub_radius_km: float, tether_length_km: float
) -> float:
    """Worst-attitude clearance above the global terrain-plus-margin envelope."""

    return (
        minimum_hub_radius_km
        - tether_length_km
        - config.PASSIVE_TIP_CLEARANCE_RADIUS_KM
    )


def retracted_system_clearance_km(
    minimum_hub_radius_km: float,
    stowed_radial_extent_km: float,
    *,
    terrain_elevation_km: float = config.LOLA_GLOBAL_MAX_ELEVATION_KM,
    navigation_and_model_uncertainty_km: float = 0.0,
    engineering_margin_km: float = config.PASSIVE_TIP_TERRAIN_MARGIN_KM,
) -> float:
    """Passive safe-haven clearance for a stowed tether system.

    The default terrain term is the global LOLA high-point envelope.  A later
    local-terrain implementation may replace it only when the complete
    four-month ground-track corridor has been evaluated.
    """

    if stowed_radial_extent_km < 0.0:
        raise ValueError("Stowed radial extent must be non-negative")
    if navigation_and_model_uncertainty_km < 0.0:
        raise ValueError("Navigation/model uncertainty must be non-negative")
    return (
        minimum_hub_radius_km
        - config.MOON_RADIUS_KM
        - stowed_radial_extent_km
        - terrain_elevation_km
        - navigation_and_model_uncertainty_km
        - engineering_margin_km
    )


def retrieval_abort_margin_s(
    deployed_length_km: float,
    stowed_length_km: float,
    reel_rate_km_s: float,
    time_to_clearance_violation_s: float,
    *,
    detection_latency_s: float,
    decision_latency_s: float,
    settling_time_s: float,
    time_reserve_s: float = config.DEFAULT_ABORT_TIME_RESERVE_S,
) -> tuple[float, float]:
    """Return required retrieval time and remaining abort margin.

    This is a kinematic lower-order gate.  The supplied reel rate must already
    reflect acceleration, tension, motor-power, thermal, and flexible-response
    limits; otherwise a positive result is not promotion evidence.
    """

    if reel_rate_km_s <= 0.0:
        raise ValueError("Reel rate must be positive")
    if stowed_length_km < 0.0 or deployed_length_km < stowed_length_km:
        raise ValueError("Lengths must satisfy deployed >= stowed >= 0")
    latencies = detection_latency_s + decision_latency_s + settling_time_s
    if min(detection_latency_s, decision_latency_s, settling_time_s) < 0.0:
        raise ValueError("Abort latencies must be non-negative")
    required = latencies + (deployed_length_km - stowed_length_km) / reel_rate_km_s
    available = time_to_clearance_violation_s - time_reserve_s
    return required, available - required


def evaluate_tether_safety_case(
    *,
    minimum_hub_radius_km: float,
    deployed_length_km: float,
    stowed_radial_extent_km: float,
    minimum_deployed_tip_radius_km: float | None = None,
    deployed_terrain_elevation_km: float = config.LOLA_GLOBAL_MAX_ELEVATION_KM,
    uncertainty_km: float = 0.0,
    reel_rate_km_s: float | None = None,
    stowed_length_km: float = 0.0,
    time_to_clearance_violation_s: float | None = None,
    detection_latency_s: float | None = None,
    decision_latency_s: float | None = None,
    settling_time_s: float | None = None,
    distal_severance_trajectory_safe: bool | None = None,
    proximal_severance_trajectory_safe: bool | None = None,
) -> TetherSafetyCase:
    """Evaluate safety modes without substituting one evidence type for another."""

    retracted_clearance = retracted_system_clearance_km(
        minimum_hub_radius_km,
        stowed_radial_extent_km,
        navigation_and_model_uncertainty_km=uncertainty_km,
    )
    deployed_clearance: float | None = None
    deployed_pass: bool | None = None
    if minimum_deployed_tip_radius_km is not None:
        deployed_clearance = (
            minimum_deployed_tip_radius_km
            - config.MOON_RADIUS_KM
            - deployed_terrain_elevation_km
            - uncertainty_km
            - config.PASSIVE_TIP_TERRAIN_MARGIN_KM
        )
        deployed_pass = deployed_clearance >= 0.0

    abort_inputs = (
        reel_rate_km_s,
        time_to_clearance_violation_s,
        detection_latency_s,
        decision_latency_s,
        settling_time_s,
    )
    required: float | None = None
    available: float | None = None
    abort_pass: bool | None = None
    if all(value is not None for value in abort_inputs):
        required, margin = retrieval_abort_margin_s(
            deployed_length_km,
            stowed_length_km,
            float(reel_rate_km_s),
            float(time_to_clearance_violation_s),
            detection_latency_s=float(detection_latency_s),
            decision_latency_s=float(decision_latency_s),
            settling_time_s=float(settling_time_s),
        )
        available = required + margin
        abort_pass = margin >= 0.0

    return TetherSafetyCase(
        retracted_clearance_km=retracted_clearance,
        retracted_four_month_pass=retracted_clearance >= 0.0,
        deployed_clearance_km=deployed_clearance,
        deployed_window_pass=deployed_pass,
        retrieval_time_required_s=required,
        retrieval_time_available_s=available,
        retrieval_abort_pass=abort_pass,
        distal_severance_trajectory_safe=distal_severance_trajectory_safe,
        proximal_severance_trajectory_safe=proximal_severance_trajectory_safe,
    )


def tether_tip_state(
    hub_state_km_km_s: np.ndarray,
    tether_length_km: float,
    retrograde_tip_speed_km_s: float,
) -> TetherTipState:
    """Return the full nadir-tip state for an in-plane retrograde rotation.

    ``retrograde_tip_speed_km_s`` is the tether tip's rotational speed relative
    to the hub, not its inertial speed.  The local transverse direction is
    obtained from the hub state, so radial velocity and inclined geometry are
    retained.
    """

    state = np.asarray(hub_state_km_km_s, dtype=float)
    radial = state[:3] / np.linalg.norm(state[:3])
    transverse_velocity = state[3:] - np.dot(state[3:], radial) * radial
    transverse_norm = float(np.linalg.norm(transverse_velocity))
    if transverse_norm <= 1e-12:
        raise ValueError("Hub state has no defined transverse direction")
    transverse = transverse_velocity / transverse_norm
    return TetherTipState(
        position_km=state[:3] - tether_length_km * radial,
        velocity_km_s=state[3:] - retrograde_tip_speed_km_s * transverse,
    )


def _stumpff(z: float) -> tuple[float, float]:
    if z > 1e-7:
        root = math.sqrt(z)
        return (1.0 - math.cos(root)) / z, (root - math.sin(root)) / root**3
    if z < -1e-7:
        root = math.sqrt(-z)
        return (math.cosh(root) - 1.0) / (-z), (
            math.sinh(root) - root
        ) / root**3
    # Series avoid cancellation in the nearly radial terminal transfers.
    return (
        0.5 - z / 24.0 + z**2 / 720.0 - z**3 / 40320.0,
        1.0 / 6.0 - z / 120.0 + z**2 / 5040.0 - z**3 / 362880.0,
    )


def lambert_zero_revolution(
    initial_position_km: np.ndarray,
    final_position_km: np.ndarray,
    flight_time_s: float,
    *,
    mu_km3_s2: float = config.MOON_MU_KM3_S2,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve the short-way, zero-revolution universal-variable Lambert arc."""

    r1_vec = np.asarray(initial_position_km, dtype=float)
    r2_vec = np.asarray(final_position_km, dtype=float)
    r1 = float(np.linalg.norm(r1_vec))
    r2 = float(np.linalg.norm(r2_vec))
    if flight_time_s <= 0.0 or r1 <= 0.0 or r2 <= 0.0:
        raise ValueError("Lambert endpoints and flight time must be positive")
    cosine = float(np.clip(np.dot(r1_vec, r2_vec) / (r1 * r2), -1.0, 1.0))
    sine = math.sqrt(max(0.0, 1.0 - cosine**2))
    if 1.0 - cosine <= 1e-14 or sine <= 1e-12:
        # The exact collinear problem is singular.  A physically negligible
        # angular perturbation gives a stable limiting solution.
        reference = np.array([0.0, 0.0, 1.0])
        if abs(float(np.dot(reference, r2_vec / r2))) > 0.9:
            reference = np.array([0.0, 1.0, 0.0])
        tangent = np.cross(reference, r2_vec)
        tangent /= np.linalg.norm(tangent)
        r2_vec = r2_vec + 1e-8 * r2 * tangent
        r2 = float(np.linalg.norm(r2_vec))
        cosine = float(np.clip(np.dot(r1_vec, r2_vec) / (r1 * r2), -1.0, 1.0))
        sine = math.sqrt(max(0.0, 1.0 - cosine**2))
    a_parameter = sine * math.sqrt(r1 * r2 / (1.0 - cosine))
    if abs(a_parameter) <= 1e-14:
        raise ValueError("Lambert geometry is singular")

    def time_equation(z: float) -> float:
        c_value, s_value = _stumpff(z)
        if c_value <= 0.0:
            return math.nan
        y_value = r1 + r2 + a_parameter * (
            z * s_value - 1.0
        ) / math.sqrt(c_value)
        if y_value <= 0.0:
            return math.nan
        return (
            (y_value / c_value) ** 1.5 * s_value
            + a_parameter * math.sqrt(y_value)
            - math.sqrt(mu_km3_s2) * flight_time_s
        )

    # The zero-revolution time equation is monotonic over the principal
    # branch.  Bracket outward from z=0 (normally only a few evaluations), then
    # retain a dense fallback for the rare near-minimum-time geometry.
    zero_residual = time_equation(0.0)
    root: float | None = 0.0 if abs(zero_residual) <= 1e-10 else None
    if root is None and math.isfinite(zero_residual) and zero_residual < 0.0:
        lower, lower_value = 0.0, zero_residual
        upper = 0.05
        while upper < 4.0 * math.pi**2 - 1e-6:
            upper_value = time_equation(upper)
            if math.isfinite(upper_value) and lower_value * upper_value < 0.0:
                root = brentq(time_equation, lower, upper, xtol=1e-12)
                break
            if math.isfinite(upper_value):
                lower, lower_value = upper, upper_value
            upper *= 2.0
    elif root is None and math.isfinite(zero_residual):
        upper, upper_value = 0.0, zero_residual
        lower = -0.01
        while lower > -4.0 * math.pi**2 + 1e-6:
            lower_value = time_equation(lower)
            if math.isfinite(lower_value) and lower_value * upper_value < 0.0:
                root = brentq(time_equation, lower, upper, xtol=1e-12)
                break
            if math.isfinite(lower_value):
                upper, upper_value = lower, lower_value
            lower *= 1.8
    if root is None:
        samples = np.unique(
            np.concatenate(
                (
                    np.linspace(-4.0 * math.pi**2 + 1e-6, 0.0, 400),
                    np.linspace(0.0, 4.0 * math.pi**2 - 1e-6, 400),
                )
            )
        )
        previous: tuple[float, float] | None = None
        for z_value in samples:
            residual = time_equation(float(z_value))
            if not math.isfinite(residual):
                continue
            if previous is not None and residual * previous[1] < 0.0:
                root = brentq(time_equation, previous[0], float(z_value), xtol=1e-12)
                break
            previous = (float(z_value), residual)
    if root is None:
        raise ValueError("No zero-revolution Lambert solution found")

    c_value, s_value = _stumpff(root)
    y_value = r1 + r2 + a_parameter * (
        root * s_value - 1.0
    ) / math.sqrt(c_value)
    f_value = 1.0 - y_value / r1
    g_value = a_parameter * math.sqrt(y_value / mu_km3_s2)
    g_dot = 1.0 - y_value / r2
    if abs(g_value) <= 1e-14:
        raise ValueError("Lambert solution has singular Lagrange coefficient")
    initial_velocity = (r2_vec - f_value * r1_vec) / g_value
    final_velocity = (g_dot * r2_vec - r1_vec) / g_value
    return initial_velocity, final_velocity


def _minimum_arc_altitude_km(
    initial_position_km: np.ndarray,
    initial_velocity_km_s: np.ndarray,
    flight_time_s: float,
) -> float:
    def derivative(_time_s: float, state: np.ndarray) -> np.ndarray:
        radius = state[:3]
        acceleration = (
            -config.MOON_MU_KM3_S2 * radius / np.linalg.norm(radius) ** 3
        )
        return np.concatenate((state[3:], acceleration))

    sample_times = np.linspace(0.0, flight_time_s, 41)
    solution = solve_ivp(
        derivative,
        (0.0, flight_time_s),
        np.concatenate((initial_position_km, initial_velocity_km_s)),
        t_eval=sample_times,
        method="DOP853",
        rtol=2e-10,
        atol=1e-12,
    )
    if not solution.success:
        return -math.inf
    return float(np.min(np.linalg.norm(solution.y[:3].T, axis=1))) - config.MOON_RADIUS_KM


def _transfer(
    direction: str,
    departure_position_km: np.ndarray,
    departure_velocity_km_s: np.ndarray,
    arrival_position_km: np.ndarray,
    arrival_velocity_km_s: np.ndarray,
    flight_time_s: float,
) -> TerminalTransfer:
    try:
        transfer_departure, transfer_arrival = lambert_zero_revolution(
            departure_position_km, arrival_position_km, flight_time_s
        )
    except ValueError as exc:
        return TerminalTransfer(
            False, direction, flight_time_s, math.inf, math.inf, math.inf, -math.inf, str(exc)
        )
    minimum_altitude = _minimum_arc_altitude_km(
        departure_position_km, transfer_departure, flight_time_s
    )
    departure_dv = 1000.0 * float(
        np.linalg.norm(transfer_departure - departure_velocity_km_s)
    )
    arrival_dv = 1000.0 * float(
        np.linalg.norm(arrival_velocity_km_s - transfer_arrival)
    )
    clearance_ok = minimum_altitude >= config.TERMINAL_TARGET_ALTITUDE_KM - 0.02
    return TerminalTransfer(
        feasible=clearance_ok,
        direction=direction,
        flight_time_s=flight_time_s,
        departure_delta_v_m_s=departure_dv,
        arrival_delta_v_m_s=arrival_dv,
        total_delta_v_m_s=departure_dv + arrival_dv,
        minimum_altitude_km=minimum_altitude,
        reason="" if clearance_ok else "Lambert arc intersects the terminal-altitude floor",
    )


def optimize_terminal_transfer(
    direction: str,
    tip: TetherTipState,
    tip_time_s: float,
    target_state: Callable[[float], tuple[np.ndarray, np.ndarray]],
    *,
    flight_times_s: np.ndarray | None = None,
) -> TerminalTransfer:
    """Minimize two-impulse terminal-carrier delta-v over flight time."""

    if direction not in {"release", "capture"}:
        raise ValueError("direction must be 'release' or 'capture'")
    times = (
        np.linspace(
            config.TERMINAL_TRANSFER_MIN_TIME_S,
            config.TERMINAL_TRANSFER_MAX_TIME_S,
            config.TERMINAL_TRANSFER_TIME_SAMPLES,
        )
        if flight_times_s is None
        else np.asarray(flight_times_s, dtype=float)
    )
    trials: list[TerminalTransfer] = []
    for flight_time in times:
        if direction == "release":
            target_position, target_velocity = target_state(tip_time_s + flight_time)
            trial = _transfer(
                direction,
                tip.position_km,
                tip.velocity_km_s,
                target_position,
                target_velocity,
                float(flight_time),
            )
        else:
            target_position, target_velocity = target_state(tip_time_s - flight_time)
            trial = _transfer(
                direction,
                target_position,
                target_velocity,
                tip.position_km,
                tip.velocity_km_s,
                float(flight_time),
            )
        if trial.feasible:
            trials.append(trial)
    if not trials:
        return TerminalTransfer(
            False,
            direction,
            math.nan,
            math.inf,
            math.inf,
            math.inf,
            -math.inf,
            "No terrain-clearing terminal transfer in the flight-time grid",
        )
    return min(trials, key=lambda trial: trial.total_delta_v_m_s)


def percentile(values: list[float], probability: float) -> float:
    if not values:
        return math.inf
    return float(np.quantile(np.asarray(values), probability, method="higher"))


@dataclass(frozen=True)
class TwoBodyPassage:
    time_s: float
    hub_state_km_km_s: np.ndarray
    site_distance_km: float


def rotating_site_state(
    time_s: float,
    *,
    altitude_km: float = config.TERMINAL_TARGET_ALTITUDE_KM,
    latitude_deg: float = config.KAT_LAT_DEG,
    longitude_deg: float = config.KAT_LON_DEG,
) -> tuple[np.ndarray, np.ndarray]:
    """Spherical site state in the inertial frame used by the two-body screen."""

    latitude = math.radians(latitude_deg)
    longitude = math.radians(longitude_deg)
    initial_radial = np.array(
        [
            math.cos(latitude) * math.cos(longitude),
            math.cos(latitude) * math.sin(longitude),
            math.sin(latitude),
        ]
    )
    angle = 2.0 * math.pi * time_s / (
        config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    )
    rotation = np.array(
        [
            [math.cos(angle), -math.sin(angle), 0.0],
            [math.sin(angle), math.cos(angle), 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    position = (config.MOON_RADIUS_KM + altitude_km) * rotation @ initial_radial
    angular_velocity = np.array(
        [0.0, 0.0, 2.0 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)]
    )
    return position, np.cross(angular_velocity, position)


def two_body_site_passages(
    semi_major_axis_km: float,
    eccentricity: float,
    inclination_deg: float,
    *,
    duration_s: float | None = None,
    sample_step_s: float = 300.0,
    latitude_deg: float = config.KAT_LAT_DEG,
    longitude_deg: float = config.KAT_LON_DEG,
) -> list[TwoBodyPassage]:
    """Find body-fixed site-distance minima for a KAT-perilune two-body seed."""

    if abs(inclination_deg) + 1e-10 < abs(latitude_deg):
        return []
    latitude = math.radians(latitude_deg)
    longitude = math.radians(longitude_deg)
    radial = np.array(
        [
            math.cos(latitude) * math.cos(longitude),
            math.cos(latitude) * math.sin(longitude),
            math.sin(latitude),
        ]
    )
    east = np.array([-math.sin(longitude), math.cos(longitude), 0.0])
    north = np.array(
        [
            -math.sin(latitude) * math.cos(longitude),
            -math.sin(latitude) * math.sin(longitude),
            math.cos(latitude),
        ]
    )
    cosine_heading = math.cos(math.radians(inclination_deg)) / math.cos(latitude)
    cosine_heading = float(np.clip(cosine_heading, -1.0, 1.0))
    velocity_direction = (
        cosine_heading * east
        + math.sqrt(max(0.0, 1.0 - cosine_heading**2)) * north
    )
    p_axis = radial
    orbit_normal = np.cross(p_axis, velocity_direction)
    orbit_normal /= np.linalg.norm(orbit_normal)
    q_axis = np.cross(orbit_normal, p_axis)
    mean_motion = math.sqrt(config.MOON_MU_KM3_S2 / semi_major_axis_km**3)
    total_duration = (
        config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
        if duration_s is None
        else duration_s
    )

    def state_at(time_s: float) -> np.ndarray:
        mean_anomaly = math.fmod(mean_motion * time_s, 2.0 * math.pi)
        eccentric_anomaly = mean_anomaly
        for _ in range(12):
            correction = (
                eccentric_anomaly
                - eccentricity * math.sin(eccentric_anomaly)
                - mean_anomaly
            ) / (1.0 - eccentricity * math.cos(eccentric_anomaly))
            eccentric_anomaly -= correction
            if abs(correction) < 1e-13:
                break
        cosine = math.cos(eccentric_anomaly)
        sine = math.sin(eccentric_anomaly)
        root = math.sqrt(max(0.0, 1.0 - eccentricity**2))
        position = semi_major_axis_km * (
            (cosine - eccentricity) * p_axis + root * sine * q_axis
        )
        radius = semi_major_axis_km * (1.0 - eccentricity * cosine)
        velocity = math.sqrt(config.MOON_MU_KM3_S2 * semi_major_axis_km) / radius * (
            -sine * p_axis + root * cosine * q_axis
        )
        return np.concatenate((position, velocity))

    def distance_at(time_s: float) -> float:
        state = state_at(time_s)
        target_position, _ = rotating_site_state(
            time_s,
            altitude_km=0.0,
            latitude_deg=latitude_deg,
            longitude_deg=longitude_deg,
        )
        cosine = float(
            np.clip(
                np.dot(state[:3], target_position)
                / (np.linalg.norm(state[:3]) * np.linalg.norm(target_position)),
                -1.0,
                1.0,
            )
        )
        return config.MOON_RADIUS_KM * math.acos(cosine)

    times = np.arange(0.0, total_duration + sample_step_s, sample_step_s)
    times[-1] = total_duration
    distances = np.array([distance_at(float(time_s)) for time_s in times])
    indices = [
        index
        for index in range(1, len(times) - 1)
        if distances[index] <= distances[index - 1]
        and distances[index] <= distances[index + 1]
    ]
    passages: list[TwoBodyPassage] = [
        TwoBodyPassage(0.0, state_at(0.0), distance_at(0.0))
    ]
    for index in indices:
        optimum = minimize_scalar(
            distance_at,
            bounds=(float(times[index - 1]), float(times[index + 1])),
            method="bounded",
            options={"xatol": 0.05},
        )
        time_s = float(optimum.x)
        if time_s - passages[-1].time_s > 1.0:
            passages.append(
                TwoBodyPassage(time_s, state_at(time_s), float(optimum.fun))
            )
    return passages


def evaluate_exchange_window(
    passage: TwoBodyPassage,
    tether_length_km: float,
    retrograde_tip_speed_km_s: float,
    *,
    flight_times_s: np.ndarray | None = None,
    target_state: Callable[[float], tuple[np.ndarray, np.ndarray]] = rotating_site_state,
) -> ExchangeWindow:
    tip = tether_tip_state(
        passage.hub_state_km_km_s, tether_length_km, retrograde_tip_speed_km_s
    )
    release = optimize_terminal_transfer(
        "release", tip, passage.time_s, target_state, flight_times_s=flight_times_s
    )
    capture = optimize_terminal_transfer(
        "capture", tip, passage.time_s, target_state, flight_times_s=flight_times_s
    )
    return ExchangeWindow(
        time_s=passage.time_s,
        hub_altitude_km=float(np.linalg.norm(passage.hub_state_km_km_s[:3]))
        - config.MOON_RADIUS_KM,
        tip_altitude_km=float(np.linalg.norm(tip.position_km)) - config.MOON_RADIUS_KM,
        site_distance_km=passage.site_distance_km,
        release=release,
        capture=capture,
    )
