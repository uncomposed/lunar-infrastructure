"""Numerical lunar-orbit validation under GRAIL gravity and DE440 geometry.

This module is intentionally separate from the analytic trade screen.  The
screen can run with the Python standard library; importing this module requires
the scientific dependencies declared in ``pyproject.toml``.

Frames
------
Integration is Moon-centred in the inertial J2000/ICRF frame.  GRGM1200B is
evaluated in the DE440 lunar principal-axes frame (MOON_PA).  Site coordinates
are supplied in the DE440 mean-Earth frame (MOON_ME).  SPICE performs every
time-dependent frame transformation and supplies Earth and Sun positions.
"""

from __future__ import annotations

import math
import os
import urllib.request
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares, minimize_scalar

from . import config
from .models import OrbitCandidate
from .physics import orbital_period_seconds, vis_viva_speed_km_s


NAIF_ROOT = "https://naif.jpl.nasa.gov/pub/naif/generic_kernels"
KERNEL_URLS = {
    "naif0012.tls": f"{NAIF_ROOT}/lsk/naif0012.tls",
    "de440s.bsp": f"{NAIF_ROOT}/spk/planets/de440s.bsp",
    "pck00011.tpc": f"{NAIF_ROOT}/pck/pck00011.tpc",
    "gm_de440.tpc": f"{NAIF_ROOT}/pck/gm_de440.tpc",
    "moon_pa_de440_200625.bpc": f"{NAIF_ROOT}/pck/moon_pa_de440_200625.bpc",
    "moon_de440_250416.tf": (
        f"{NAIF_ROOT}/fk/satellites/moon_de440_250416.tf"
    ),
}
KERNEL_SHA256 = {
    "naif0012.tls": "678e32bdb5a744117a467cd9601cd6b373f0e9bc9bbde1371d5eee39600a039b",
    "de440s.bsp": "c1c7feeab882263fc493a9d5a5b2ddd71b54826cdf65d8d17a76126b260a49f2",
    "pck00011.tpc": "3dff7b1dbeceaa01f25467767d3fa25816051c85d162d1edf04acb310ee28bb1",
    "gm_de440.tpc": "924ddf4fb9ead9fe8a1aa55780bcabde40b09d00065d58226e24b68d8092f140",
    "moon_pa_de440_200625.bpc": "60cd55aa401ea2ea97360636f567554bfe4e37bb829f901b4460a455dfaf783f",
    "moon_de440_250416.tf": "a47c71e9c9f33796bdafb2c9d69a7ee447b6016ecad80f71cd6f3e479f9cf768",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class DynamicsSettings:
    gravity_degree: int = 50
    include_earth: bool = True
    include_sun: bool = True
    relative_tolerance: float = 2e-10
    absolute_position_tolerance_km: float = 2e-9
    absolute_velocity_tolerance_km_s: float = 2e-12
    sample_step_s: float = 600.0
    max_step_fraction_of_period: float = 1.0 / 50.0


@dataclass(frozen=True)
class PropagationResult:
    times_s: np.ndarray
    states_km_km_s: np.ndarray
    pericenter_times_s: np.ndarray
    pericenter_states_km_km_s: np.ndarray
    minimum_altitude_km: float
    maximum_altitude_km: float
    impacted: bool
    integration_success: bool
    function_evaluations: int


@dataclass(frozen=True)
class ClosureMetrics:
    position_error_km: float
    velocity_error_m_s: float
    latitude_error_deg: float
    longitude_error_deg: float
    altitude_error_km: float


@dataclass(frozen=True)
class CorrectionResult:
    corrected_state_km_km_s: np.ndarray
    correction_delta_v_m_s: float
    iterations: int
    initial_position_error_km: float
    final_position_error_km: float
    converged: bool


@dataclass(frozen=True)
class SitePassage:
    time_s: float
    latitude_deg: float
    longitude_deg: float
    altitude_km: float
    surface_distance_km: float


@dataclass(frozen=True)
class MaintenanceResult:
    strategy: str
    total_delta_v_m_s: float
    equivalent_delta_v_per_year_m_s: float
    burn_count: int
    maximum_target_miss_km: float
    final_target_miss_km: float
    impacted: bool


@dataclass(frozen=True)
class PeriluneMaintenanceResult:
    trigger_altitude_km: float
    target_altitude_km: float
    total_delta_v_m_s: float
    equivalent_delta_v_per_year_m_s: float
    burn_count: int
    maximum_burn_m_s: float
    minimum_perilune_altitude_km: float
    maximum_apolune_altitude_km: float
    final_osculating_perilune_altitude_km: float
    propellant_fraction_by_isp_s: dict[float, float]
    impacted: bool
    controllable: bool


def default_kernel_directory() -> Path:
    override = os.environ.get("LUNAR_TRADE_KERNEL_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[1] / "data" / "kernels"


def ensure_spice_kernels(directory: Path | None = None) -> list[Path]:
    """Download the small, version-pinned NAIF kernel set if needed."""

    kernel_dir = default_kernel_directory() if directory is None else directory
    kernel_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for filename, url in KERNEL_URLS.items():
        destination = kernel_dir / filename
        if not destination.exists() or destination.stat().st_size == 0:
            temporary = destination.with_suffix(destination.suffix + ".part")
            urllib.request.urlretrieve(url, temporary)
            actual = _sha256(temporary)
            if actual != KERNEL_SHA256[filename]:
                temporary.unlink(missing_ok=True)
                raise RuntimeError(
                    f"Checksum mismatch for downloaded kernel {filename}: {actual}"
                )
            temporary.replace(destination)
        actual = _sha256(destination)
        if actual != KERNEL_SHA256[filename]:
            raise RuntimeError(
                f"Checksum mismatch for cached kernel {filename}: {actual}"
            )
        paths.append(destination)
    return paths


class SpiceGeometry:
    """DE440 ephemerides and lunar PA/ME frame transformations."""

    def __init__(self, kernel_directory: Path | None = None) -> None:
        import spiceypy as spice

        self.spice = spice
        self.kernel_paths = ensure_spice_kernels(kernel_directory)
        spice.kclear()
        for path in self.kernel_paths:
            spice.furnsh(str(path))
        self.earth_mu_km3_s2 = float(spice.bodvrd("EARTH", "GM", 1)[1][0])
        self.sun_mu_km3_s2 = float(spice.bodvrd("SUN", "GM", 1)[1][0])

    def ephemeris_time(self, epoch_utc: str) -> float:
        return float(self.spice.str2et(epoch_utc))

    def rotation(self, from_frame: str, to_frame: str, et: float) -> np.ndarray:
        return np.asarray(self.spice.pxform(from_frame, to_frame, et), dtype=float)

    def state_transform(
        self, from_frame: str, to_frame: str, et: float
    ) -> np.ndarray:
        return np.asarray(self.spice.sxform(from_frame, to_frame, et), dtype=float)

    def body_position_from_moon(self, body: str, et: float) -> np.ndarray:
        position, _ = self.spice.spkpos(body, et, "J2000", "NONE", "MOON")
        return np.asarray(position, dtype=float)


class GRGM1200BGravity:
    """GRGM1200B spherical-harmonic acceleration in the lunar PA frame."""

    def __init__(self, degree: int) -> None:
        if not 2 <= degree <= 1200:
            raise ValueError("GRGM1200B degree must be in [2, 1200]")
        import pyshtools

        self.degree = degree
        self.coefficients = pyshtools.datasets.Moon.GRGM1200B(lmax=degree)
        self.gm_km3_s2 = self.coefficients.gm / 1.0e9
        self.reference_radius_km = self.coefficients.r0 / 1000.0

    def acceleration_pa_km_s2(self, position_pa_km: np.ndarray) -> np.ndarray:
        x, y, z = np.asarray(position_pa_km, dtype=float)
        radius_km = float(np.linalg.norm(position_pa_km))
        if radius_km <= 0.0:
            raise ValueError("Gravity is undefined at the lunar centre")
        longitude = math.atan2(y, x)
        latitude = math.asin(max(-1.0, min(1.0, z / radius_km)))
        # SHTOOLS cannot evaluate the derivative exactly at a pole.
        latitude = max(-math.pi / 2.0 + 1e-12, min(math.pi / 2.0 - 1e-12, latitude))
        radial, south, east = self.coefficients.expand(
            lat=latitude,
            lon=longitude,
            r=radius_km * 1000.0,
            degrees=False,
            lmax_calc=self.degree,
            omega=0.0,
            normal_gravity=False,
        )
        cos_lat = math.cos(latitude)
        sin_lat = math.sin(latitude)
        cos_lon = math.cos(longitude)
        sin_lon = math.sin(longitude)
        e_r = np.array([cos_lat * cos_lon, cos_lat * sin_lon, sin_lat])
        e_south = np.array([sin_lat * cos_lon, sin_lat * sin_lon, -cos_lat])
        e_east = np.array([-sin_lon, cos_lon, 0.0])
        return (radial * e_r + south * e_south + east * e_east) / 1000.0


class LunarDynamics:
    def __init__(
        self,
        geometry: SpiceGeometry,
        epoch_et: float,
        settings: DynamicsSettings,
        gravity: GRGM1200BGravity | None = None,
    ) -> None:
        self.geometry = geometry
        self.epoch_et = epoch_et
        self.settings = settings
        self.gravity = gravity or GRGM1200BGravity(settings.gravity_degree)

    @staticmethod
    def third_body_acceleration_km_s2(
        spacecraft_position_km: np.ndarray,
        body_position_km: np.ndarray,
        body_mu_km3_s2: float,
    ) -> np.ndarray:
        relative = body_position_km - spacecraft_position_km
        relative_norm = float(np.linalg.norm(relative))
        body_norm = float(np.linalg.norm(body_position_km))
        return body_mu_km3_s2 * (
            relative / relative_norm**3 - body_position_km / body_norm**3
        )

    def acceleration_j2000_km_s2(
        self, elapsed_s: float, position_j2000_km: np.ndarray
    ) -> np.ndarray:
        et = self.epoch_et + elapsed_s
        j2000_to_pa = self.geometry.rotation("J2000", "MOON_PA", et)
        position_pa = j2000_to_pa @ position_j2000_km
        acceleration = j2000_to_pa.T @ self.gravity.acceleration_pa_km_s2(position_pa)
        if self.settings.include_earth:
            earth_position = self.geometry.body_position_from_moon("EARTH", et)
            acceleration += self.third_body_acceleration_km_s2(
                position_j2000_km,
                earth_position,
                self.geometry.earth_mu_km3_s2,
            )
        if self.settings.include_sun:
            sun_position = self.geometry.body_position_from_moon("SUN", et)
            acceleration += self.third_body_acceleration_km_s2(
                position_j2000_km,
                sun_position,
                self.geometry.sun_mu_km3_s2,
            )
        return acceleration

    def derivative(self, elapsed_s: float, state: np.ndarray) -> np.ndarray:
        return np.concatenate(
            (state[3:], self.acceleration_j2000_km_s2(elapsed_s, state[:3]))
        )


def _site_basis_me(latitude_deg: float, longitude_deg: float) -> tuple[np.ndarray, ...]:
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
    return radial, east, north


def kat_perilune_seed_j2000(
    candidate: OrbitCandidate,
    geometry: SpiceGeometry,
    epoch_et: float,
    *,
    latitude_deg: float = config.KAT_LAT_DEG,
    longitude_deg: float = config.KAT_LON_DEG,
) -> np.ndarray:
    """Orient an element-only candidate to pass KAT at initial perilune.

    The published catalog currently contains orbital elements rather than the
    papers' full Cartesian states.  This function therefore constructs a new
    KAT-phased seed; it must not be described as reproduction of a published
    trajectory.
    """

    radial, east, north = _site_basis_me(latitude_deg, longitude_deg)
    radius_km = candidate.semi_major_axis_km * (1.0 - candidate.eccentricity)
    speed_km_s = vis_viva_speed_km_s(radius_km, candidate.semi_major_axis_km)
    cos_heading = math.cos(math.radians(candidate.inclination_deg)) / math.cos(
        math.radians(latitude_deg)
    )
    if abs(cos_heading) > 1.0 + 1e-12:
        raise ValueError("Candidate inclination cannot pass through the KAT latitude")
    cos_heading = max(-1.0, min(1.0, cos_heading))
    north_fraction = math.sqrt(max(0.0, 1.0 - cos_heading**2))
    velocity_direction = cos_heading * east + north_fraction * north
    me_to_j2000 = geometry.rotation("MOON_ME", "J2000", epoch_et)
    return np.concatenate(
        (
            me_to_j2000 @ (radius_km * radial),
            me_to_j2000 @ (speed_km_s * velocity_direction),
        )
    )


def propagate(
    dynamics: LunarDynamics,
    initial_state_km_km_s: np.ndarray,
    duration_s: float,
    characteristic_period_s: float,
    *,
    sample_step_s: float | None = None,
) -> PropagationResult:
    settings = dynamics.settings
    output_step = settings.sample_step_s if sample_step_s is None else sample_step_s
    sample_count = max(2, math.ceil(duration_s / output_step) + 1)
    sample_times = np.linspace(0.0, duration_s, sample_count)

    def pericenter_event(_time: float, state: np.ndarray) -> float:
        return float(np.dot(state[:3], state[3:]) / np.linalg.norm(state[:3]))

    pericenter_event.direction = 1.0  # type: ignore[attr-defined]
    pericenter_event.terminal = False  # type: ignore[attr-defined]
    absolute_tolerance = np.array(
        [settings.absolute_position_tolerance_km] * 3
        + [settings.absolute_velocity_tolerance_km_s] * 3
    )
    solution = solve_ivp(
        dynamics.derivative,
        (0.0, duration_s),
        np.asarray(initial_state_km_km_s, dtype=float),
        method="DOP853",
        t_eval=sample_times,
        events=pericenter_event,
        rtol=settings.relative_tolerance,
        atol=absolute_tolerance,
        max_step=min(900.0, characteristic_period_s * settings.max_step_fraction_of_period),
    )
    radii = np.linalg.norm(solution.y[:3, :], axis=0)
    pericenters = solution.t_events[0]
    pericenter_states = solution.y_events[0]
    keep = pericenters > 1.0
    pericenters = pericenters[keep]
    pericenter_states = pericenter_states[keep]
    return PropagationResult(
        times_s=solution.t,
        states_km_km_s=solution.y.T,
        pericenter_times_s=pericenters,
        pericenter_states_km_km_s=pericenter_states,
        minimum_altitude_km=float(np.min(radii) - config.MOON_RADIUS_KM),
        maximum_altitude_km=float(np.max(radii) - config.MOON_RADIUS_KM),
        impacted=bool(np.any(radii <= config.MOON_RADIUS_KM)),
        integration_success=bool(solution.success),
        function_evaluations=int(solution.nfev),
    )


def state_in_frame(
    geometry: SpiceGeometry,
    epoch_et: float,
    elapsed_s: float,
    state_j2000: np.ndarray,
    frame: str,
) -> np.ndarray:
    transform = geometry.state_transform("J2000", frame, epoch_et + elapsed_s)
    return transform @ state_j2000


def closure_metrics(
    geometry: SpiceGeometry,
    epoch_et: float,
    elapsed_s: float,
    initial_state_j2000: np.ndarray,
    final_state_j2000: np.ndarray,
) -> ClosureMetrics:
    initial_me = state_in_frame(geometry, epoch_et, 0.0, initial_state_j2000, "MOON_ME")
    final_me = state_in_frame(geometry, epoch_et, elapsed_s, final_state_j2000, "MOON_ME")
    initial_radius = float(np.linalg.norm(initial_me[:3]))
    final_radius = float(np.linalg.norm(final_me[:3]))
    initial_lat = math.asin(initial_me[2] / initial_radius)
    final_lat = math.asin(final_me[2] / final_radius)
    initial_lon = math.atan2(initial_me[1], initial_me[0])
    final_lon = math.atan2(final_me[1], final_me[0])
    longitude_error = math.atan2(
        math.sin(final_lon - initial_lon), math.cos(final_lon - initial_lon)
    )
    return ClosureMetrics(
        position_error_km=float(np.linalg.norm(final_me[:3] - initial_me[:3])),
        velocity_error_m_s=1000.0 * float(np.linalg.norm(final_me[3:] - initial_me[3:])),
        latitude_error_deg=math.degrees(final_lat - initial_lat),
        longitude_error_deg=math.degrees(longitude_error),
        altitude_error_km=final_radius - initial_radius,
    )


def target_site_position_j2000(
    geometry: SpiceGeometry,
    et: float,
    radius_km: float,
    latitude_deg: float = config.KAT_LAT_DEG,
    longitude_deg: float = config.KAT_LON_DEG,
) -> np.ndarray:
    radial, _, _ = _site_basis_me(latitude_deg, longitude_deg)
    return geometry.rotation("MOON_ME", "J2000", et) @ (radius_km * radial)


def _final_state(
    dynamics: LunarDynamics,
    state: np.ndarray,
    duration_s: float,
    characteristic_period_s: float,
) -> np.ndarray:
    settings = dynamics.settings
    solution = solve_ivp(
        dynamics.derivative,
        (0.0, duration_s),
        state,
        method="DOP853",
        rtol=settings.relative_tolerance,
        atol=np.array(
            [settings.absolute_position_tolerance_km] * 3
            + [settings.absolute_velocity_tolerance_km_s] * 3
        ),
        max_step=min(900.0, characteristic_period_s * settings.max_step_fraction_of_period),
    )
    if not solution.success:
        raise RuntimeError(solution.message)
    return solution.y[:, -1]


def correct_velocity_for_site_return(
    dynamics: LunarDynamics,
    initial_state: np.ndarray,
    return_time_s: float,
    characteristic_period_s: float,
    *,
    maximum_function_evaluations: int = 24,
    convergence_km: float = config.SITE_CORRIDOR_RADIUS_KM,
    maximum_component_correction_m_s: float = 20.0,
) -> CorrectionResult:
    """Single-shoot an initial velocity so the orbit returns to KAT's radius.

    This corrects the three inertial velocity components while keeping the
    initial KAT position fixed.  It targets position closure after one lunar
    rotation; velocity closure is evaluated separately and is not guaranteed.
    """

    original = np.asarray(initial_state, dtype=float).copy()
    radius = float(np.linalg.norm(original[:3]))
    target = target_site_position_j2000(
        dynamics.geometry, dynamics.epoch_et + return_time_s, radius
    )
    nominal_final = _final_state(dynamics, original, return_time_s, characteristic_period_s)
    initial_error = float(np.linalg.norm(nominal_final[:3] - target))
    best_error = initial_error
    best_delta_v_m_s = np.zeros(3)

    def residual(delta_v_m_s: np.ndarray) -> np.ndarray:
        nonlocal best_error, best_delta_v_m_s
        proposal = original.copy()
        proposal[3:] += delta_v_m_s / 1000.0
        final = _final_state(
            dynamics, proposal, return_time_s, characteristic_period_s
        )
        error_vector = final[:3] - target
        error_norm = float(np.linalg.norm(error_vector))
        if error_norm < best_error:
            best_error = error_norm
            best_delta_v_m_s = np.asarray(delta_v_m_s).copy()
        # Scaling keeps the trust-region cost near unity without changing the
        # physical optimum.
        return error_vector / 1000.0

    solution = least_squares(
        residual,
        np.zeros(3),
        method="trf",
        bounds=(-maximum_component_correction_m_s, maximum_component_correction_m_s),
        diff_step=0.1,
        x_scale=2.0,
        max_nfev=maximum_function_evaluations,
        ftol=1e-10,
        xtol=1e-10,
        gtol=1e-10,
    )
    corrected = original.copy()
    corrected[3:] += best_delta_v_m_s / 1000.0
    total_delta_v = float(np.linalg.norm(best_delta_v_m_s))
    return CorrectionResult(
        corrected_state_km_km_s=corrected,
        correction_delta_v_m_s=total_delta_v,
        iterations=int(solution.nfev),
        initial_position_error_km=initial_error,
        final_position_error_km=best_error,
        converged=best_error <= convergence_km,
    )


def site_passages_at_pericenters(
    dynamics: LunarDynamics,
    initial_state: np.ndarray,
    propagation: PropagationResult,
    characteristic_period_s: float,
    *,
    latitude_deg: float = config.KAT_LAT_DEG,
    longitude_deg: float = config.KAT_LON_DEG,
) -> list[SitePassage]:
    """Find all local minima of KAT ground distance in the ephemeris.

    The legacy name is retained for compatibility, but passages are no longer
    restricted to perilune.  Coarse minima in the saved trajectory are refined
    with a cubic state interpolation and a bounded scalar minimization.
    """

    site_radial, _, _ = _site_basis_me(latitude_deg, longitude_deg)
    times = propagation.times_s
    states = propagation.states_km_km_s

    def passage_at(time_s: float, state: np.ndarray) -> SitePassage:
        state_me = state_in_frame(
            dynamics.geometry, dynamics.epoch_et, float(time_s), state, "MOON_ME"
        )
        position = state_me[:3]
        radius = float(np.linalg.norm(position))
        unit = position / radius
        angular_distance = math.acos(
            max(-1.0, min(1.0, float(np.dot(unit, site_radial))))
        )
        return SitePassage(
            time_s=float(time_s),
            latitude_deg=math.degrees(math.asin(unit[2])),
            longitude_deg=math.degrees(math.atan2(unit[1], unit[0])),
            altitude_km=radius - config.MOON_RADIUS_KM,
            surface_distance_km=config.MOON_RADIUS_KM * angular_distance,
        )

    coarse_passages = [passage_at(t, state) for t, state in zip(times, states)]
    coarse_distances = np.array(
        [passage.surface_distance_km for passage in coarse_passages]
    )
    state_spline = CubicSpline(times, states, axis=0)
    local_minimum_indices = [
        index
        for index in range(1, len(times) - 1)
        if coarse_distances[index] <= coarse_distances[index - 1]
        and coarse_distances[index] <= coarse_distances[index + 1]
    ]
    passages: list[SitePassage] = [coarse_passages[0]]
    for index in local_minimum_indices:
        lower = float(times[index - 1])
        upper = float(times[index + 1])

        def objective(time_s: float) -> float:
            return passage_at(time_s, state_spline(time_s)).surface_distance_km

        optimum = minimize_scalar(
            objective,
            bounds=(lower, upper),
            method="bounded",
            options={"xatol": 0.05},
        )
        refined = passage_at(float(optimum.x), state_spline(float(optimum.x)))
        if refined.time_s - passages[-1].time_s > 1.0:
            passages.append(refined)
    return passages


def run_monthly_targeting_controller(
    dynamics_factory: Callable[[float], LunarDynamics],
    initial_state: np.ndarray,
    start_et: float,
    interval_s: float,
    interval_count: int,
    characteristic_period_s: float,
    *,
    strategy: str,
    event_threshold_km: float = config.SITE_CORRIDOR_RADIUS_KM,
    maximum_burn_m_s: float = 50.0,
) -> MaintenanceResult:
    """Compare uncontrolled, fixed-cadence, and event-triggered targeting.

    A burn is applied at the start of an interval and is solved from a finite-
    difference position state-transition matrix to target the KAT position one
    lunar rotation later.  This is a real velocity-only controller; it does not
    teleport the orbit back onto a reference state.
    """

    if strategy not in {"uncontrolled", "fixed_cadence", "event_triggered"}:
        raise ValueError(f"Unknown maintenance strategy: {strategy}")
    state = np.asarray(initial_state, dtype=float).copy()
    current_et = start_et
    total_delta_v = 0.0
    burn_count = 0
    misses: list[float] = []
    impacted = False
    for _ in range(interval_count):
        dynamics = dynamics_factory(current_et)
        radius = float(np.linalg.norm(initial_state[:3]))
        target = target_site_position_j2000(
            dynamics.geometry, current_et + interval_s, radius
        )
        nominal_final = _final_state(
            dynamics, state, interval_s, characteristic_period_s
        )
        nominal_miss = float(np.linalg.norm(nominal_final[:3] - target))
        should_burn = strategy == "fixed_cadence" or (
            strategy == "event_triggered" and nominal_miss > event_threshold_km
        )
        if should_burn:
            perturbation = 0.00005
            jacobian = np.empty((3, 3))
            for axis in range(3):
                perturbed = state.copy()
                perturbed[3 + axis] += perturbation
                perturbed_final = _final_state(
                    dynamics, perturbed, interval_s, characteristic_period_s
                )
                jacobian[:, axis] = (
                    perturbed_final[:3] - nominal_final[:3]
                ) / perturbation
            burn, *_ = np.linalg.lstsq(
                jacobian, target - nominal_final[:3], rcond=1e-8
            )
            burn_norm = float(np.linalg.norm(burn))
            burn_limit = maximum_burn_m_s / 1000.0
            if burn_norm > burn_limit and burn_norm > 0.0:
                burn *= burn_limit / burn_norm
                burn_norm = burn_limit
            state[3:] += burn
            total_delta_v += burn_norm * 1000.0
            burn_count += 1
        propagation = propagate(
            dynamics,
            state,
            interval_s,
            characteristic_period_s,
            sample_step_s=1800.0,
        )
        state = propagation.states_km_km_s[-1].copy()
        miss = float(np.linalg.norm(state[:3] - target))
        misses.append(miss)
        impacted = impacted or propagation.impacted
        current_et += interval_s
    elapsed_years = interval_count * interval_s / (365.25 * 86400.0)
    return MaintenanceResult(
        strategy=strategy,
        total_delta_v_m_s=total_delta_v,
        equivalent_delta_v_per_year_m_s=(
            total_delta_v / elapsed_years if elapsed_years > 0.0 else math.inf
        ),
        burn_count=burn_count,
        maximum_target_miss_km=max(misses, default=math.inf),
        final_target_miss_km=misses[-1] if misses else math.inf,
        impacted=impacted,
    )


def osculating_apsides_km(state_km_km_s: np.ndarray) -> tuple[float, float]:
    """Return two-body osculating periapsis and apoapsis radii."""

    position = np.asarray(state_km_km_s[:3], dtype=float)
    velocity = np.asarray(state_km_km_s[3:], dtype=float)
    radius = float(np.linalg.norm(position))
    speed_squared = float(np.dot(velocity, velocity))
    angular_momentum = np.cross(position, velocity)
    energy = 0.5 * speed_squared - config.MOON_MU_KM3_S2 / radius
    if energy >= 0.0:
        return math.nan, math.inf
    semi_major_axis = -config.MOON_MU_KM3_S2 / (2.0 * energy)
    eccentricity_squared = 1.0 + (
        2.0
        * energy
        * float(np.dot(angular_momentum, angular_momentum))
        / config.MOON_MU_KM3_S2**2
    )
    eccentricity = math.sqrt(max(0.0, eccentricity_squared))
    return (
        semi_major_axis * (1.0 - eccentricity),
        semi_major_axis * (1.0 + eccentricity),
    )


def run_perilune_maintenance_controller(
    dynamics: LunarDynamics,
    initial_state: np.ndarray,
    duration_s: float,
    characteristic_period_s: float,
    *,
    trigger_altitude_km: float,
    target_altitude_km: float,
    hard_floor_altitude_km: float = 75.0,
    maximum_burn_m_s: float = 10.0,
    isp_cases_s: tuple[float, ...] = (230.0, 450.0, 2000.0),
) -> PeriluneMaintenanceResult:
    """Maintain a minimum perilune with minimal tangential apolune burns.

    At every propagated apolune, the next two-body osculating perilune is
    evaluated.  If it is below ``trigger_altitude_km``, a prograde tangential
    impulse raises it to ``target_altitude_km`` while holding the current
    apolune radius fixed.  Full-potential propagation then determines the
    actual next perilune.  No position or velocity reset is used.
    """

    if target_altitude_km <= trigger_altitude_km:
        raise ValueError("Target perilune must exceed the controller trigger")
    settings = dynamics.settings
    state = np.asarray(initial_state, dtype=float).copy()
    current_time = 0.0
    total_delta_v_m_s = 0.0
    burns_m_s: list[float] = []
    pericenter_altitudes = [float(np.linalg.norm(state[:3])) - config.MOON_RADIUS_KM]
    apocenter_altitudes: list[float] = []
    controllable = True

    def radial_velocity(_time: float, event_state: np.ndarray) -> float:
        return float(
            np.dot(event_state[:3], event_state[3:])
            / np.linalg.norm(event_state[:3])
        )

    def apocenter_event(time_s: float, event_state: np.ndarray) -> float:
        return radial_velocity(time_s, event_state)

    def pericenter_event(time_s: float, event_state: np.ndarray) -> float:
        return radial_velocity(time_s, event_state)

    apocenter_event.direction = -1.0  # type: ignore[attr-defined]
    apocenter_event.terminal = True  # type: ignore[attr-defined]
    pericenter_event.direction = 1.0  # type: ignore[attr-defined]
    pericenter_event.terminal = False  # type: ignore[attr-defined]
    absolute_tolerance = np.array(
        [settings.absolute_position_tolerance_km] * 3
        + [settings.absolute_velocity_tolerance_km_s] * 3
    )
    max_step = min(
        900.0, characteristic_period_s * settings.max_step_fraction_of_period
    )

    while current_time < duration_s - 1e-6:
        solution = solve_ivp(
            dynamics.derivative,
            (current_time, duration_s),
            state,
            method="DOP853",
            events=(apocenter_event, pericenter_event),
            rtol=settings.relative_tolerance,
            atol=absolute_tolerance,
            max_step=max_step,
        )
        if not solution.success:
            controllable = False
            break
        if solution.y_events[1].size:
            pericenter_altitudes.extend(
                float(np.linalg.norm(event_state[:3])) - config.MOON_RADIUS_KM
                for event_state in solution.y_events[1]
            )
        state = solution.y[:, -1].copy()
        current_time = float(solution.t[-1])
        if not solution.t_events[0].size or current_time >= duration_s - 1e-6:
            break
        apocenter_altitudes.append(
            float(np.linalg.norm(state[:3])) - config.MOON_RADIUS_KM
        )
        predicted_perilune, _ = osculating_apsides_km(state)
        predicted_altitude = predicted_perilune - config.MOON_RADIUS_KM
        if predicted_altitude < trigger_altitude_km:
            radius = float(np.linalg.norm(state[:3]))
            radial_unit = state[:3] / radius
            radial_speed = float(np.dot(state[3:], radial_unit))
            tangential_velocity = state[3:] - radial_speed * radial_unit
            tangential_speed = float(np.linalg.norm(tangential_velocity))
            target_radius = config.MOON_RADIUS_KM + target_altitude_km
            target_semi_major_axis = 0.5 * (radius + target_radius)
            desired_speed = math.sqrt(
                config.MOON_MU_KM3_S2
                * (2.0 / radius - 1.0 / target_semi_major_axis)
            )
            delta_v_km_s = max(0.0, desired_speed - tangential_speed)
            if delta_v_km_s * 1000.0 > maximum_burn_m_s:
                delta_v_km_s = maximum_burn_m_s / 1000.0
                controllable = False
            if delta_v_km_s > 0.0:
                state[3:] += (
                    delta_v_km_s * tangential_velocity / tangential_speed
                )
                burn_m_s = delta_v_km_s * 1000.0
                burns_m_s.append(burn_m_s)
                total_delta_v_m_s += burn_m_s

        # Advance away from the terminal root before searching for the next
        # apolune.  This coast is integrated, not approximated or discarded.
        coast_end = min(duration_s, current_time + min(30.0, 0.005 * characteristic_period_s))
        if coast_end > current_time:
            coast = solve_ivp(
                dynamics.derivative,
                (current_time, coast_end),
                state,
                method="DOP853",
                rtol=settings.relative_tolerance,
                atol=absolute_tolerance,
                max_step=max_step,
            )
            if not coast.success:
                controllable = False
                break
            state = coast.y[:, -1].copy()
            current_time = coast_end

    final_perilune, final_apolune = osculating_apsides_km(state)
    if math.isfinite(final_apolune):
        apocenter_altitudes.append(final_apolune - config.MOON_RADIUS_KM)
    minimum_altitude = min(pericenter_altitudes, default=math.inf)
    elapsed_years = duration_s / (365.25 * 86400.0)
    propellant_fractions = {
        isp: 1.0
        - math.exp(
            -total_delta_v_m_s / (config.STANDARD_GRAVITY_M_S2 * isp)
        )
        for isp in isp_cases_s
    }
    return PeriluneMaintenanceResult(
        trigger_altitude_km=trigger_altitude_km,
        target_altitude_km=target_altitude_km,
        total_delta_v_m_s=total_delta_v_m_s,
        equivalent_delta_v_per_year_m_s=(
            total_delta_v_m_s / elapsed_years if elapsed_years > 0.0 else math.inf
        ),
        burn_count=len(burns_m_s),
        maximum_burn_m_s=max(burns_m_s, default=0.0),
        minimum_perilune_altitude_km=minimum_altitude,
        maximum_apolune_altitude_km=max(apocenter_altitudes, default=-math.inf),
        final_osculating_perilune_altitude_km=(
            final_perilune - config.MOON_RADIUS_KM
        ),
        propellant_fraction_by_isp_s=propellant_fractions,
        impacted=minimum_altitude <= 0.0,
        controllable=(
            controllable and minimum_altitude >= hard_floor_altitude_km
        ),
    )


def promoted_candidates(candidates: Iterable[OrbitCandidate]) -> list[OrbitCandidate]:
    promoted_ids = {
        "rgt_seed_n95_hp75",
        "rgt_seed_n95_hp100",
        "rgt_seed_n95_hp150",
        "rgt_seed_n95_hp250",
        "rgt_seed_n144_hp75",
        "rgt_seed_n144_hp100",
        "rgt_seed_n144_hp150",
        "rgt_seed_n144_hp250",
        "russell_lara_b_73",
        "russell_lara_c_328",
        "meng_change6_high_ellipse",
        "circular_near_polar_100km",
    }
    return [candidate for candidate in candidates if candidate.candidate_id in promoted_ids]
