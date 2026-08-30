"""Synthetic orbit and site fixtures for reusable serviceability tests.

These helpers deliberately take site coordinates, event longitudes, altitude,
speed, and period as inputs.  Future orbit families and lunar locations can
therefore exercise the common serviceability engine without importing a DARE
configuration or downloading SPICE kernels.
"""

from __future__ import annotations

import math

import numpy as np

from lunar_trade import config
from lunar_trade.serviceability import OrbitEphemeris, SurfaceSite


class UniformMoonGeometry:
    """Small SPICE-compatible test double with uniform lunar rotation."""

    def __init__(
        self,
        *,
        rotation_rate_rad_s: float = 2.0
        * math.pi
        / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0),
        earth_distance_km: float = 384_400.0,
    ) -> None:
        self.rotation_rate_rad_s = rotation_rate_rad_s
        self.earth_distance_km = earth_distance_km

    def _me_to_j2000(self, et: float) -> np.ndarray:
        angle = self.rotation_rate_rad_s * et
        cosine = math.cos(angle)
        sine = math.sin(angle)
        rotation = np.array(
            [
                [cosine, -sine, 0.0],
                [sine, cosine, 0.0],
                [0.0, 0.0, 1.0],
            ]
        )
        omega_cross = np.array(
            [
                [0.0, -self.rotation_rate_rad_s, 0.0],
                [self.rotation_rate_rad_s, 0.0, 0.0],
                [0.0, 0.0, 0.0],
            ]
        )
        transform = np.zeros((6, 6))
        transform[:3, :3] = rotation
        transform[3:, :3] = omega_cross @ rotation
        transform[3:, 3:] = rotation
        return transform

    def state_transform(
        self, from_frame: str, to_frame: str, et: float
    ) -> np.ndarray:
        if (from_frame, to_frame) == ("MOON_ME", "J2000"):
            return self._me_to_j2000(et)
        if (from_frame, to_frame) == ("J2000", "MOON_ME"):
            return np.linalg.inv(self._me_to_j2000(et))
        if from_frame == to_frame:
            return np.eye(6)
        raise ValueError(f"Unsupported synthetic frame transform: {from_frame}->{to_frame}")

    def body_position_from_moon(self, body: str, et: float) -> np.ndarray:
        if body != "EARTH":
            raise ValueError("Synthetic geometry only defines Earth")
        state_me = np.array([self.earth_distance_km, 0.0, 0.0, 0.0, 0.0, 0.0])
        return (self._me_to_j2000(et) @ state_me)[:3]


def surface_unit(latitude_deg: float, longitude_deg: float) -> np.ndarray:
    latitude = math.radians(latitude_deg)
    longitude = math.radians(longitude_deg)
    return np.array(
        [
            math.cos(latitude) * math.cos(longitude),
            math.cos(latitude) * math.sin(longitude),
            math.sin(latitude),
        ]
    )


def east_unit(longitude_deg: float) -> np.ndarray:
    longitude = math.radians(longitude_deg)
    return np.array([-math.sin(longitude), math.cos(longitude), 0.0])


def synthetic_event_ephemeris(
    geometry: UniformMoonGeometry,
    *,
    orbit_id: str,
    event_longitudes_deg: tuple[float, ...],
    event_latitudes_deg: tuple[float, ...] | None = None,
    hub_altitude_km: float,
    moon_fixed_tangential_speed_km_s: float,
    event_period_s: float,
    epoch_et: float = 0.0,
) -> OrbitEphemeris:
    """Build event states at requested Moon-fixed subpoints.

    The states are not asserted to be a dynamically closed orbit.  They are a
    deterministic geometry fixture for testing location, endpoint, control,
    and scheduling logic independently of the production propagator.
    """

    if not event_longitudes_deg:
        raise ValueError("At least one event longitude is required")
    latitudes = event_latitudes_deg or (0.0,) * len(event_longitudes_deg)
    if len(latitudes) != len(event_longitudes_deg):
        raise ValueError("Latitude and longitude fixture lengths must match")
    event_times = np.arange(len(event_longitudes_deg), dtype=float) * event_period_s
    event_states: list[np.ndarray] = []
    radius = config.MOON_RADIUS_KM + hub_altitude_km
    for time_s, latitude, longitude in zip(
        event_times, latitudes, event_longitudes_deg
    ):
        state_me = np.concatenate(
            (
                radius * surface_unit(latitude, longitude),
                moon_fixed_tangential_speed_km_s * east_unit(longitude),
            )
        )
        event_states.append(
            geometry.state_transform("MOON_ME", "J2000", epoch_et + time_s)
            @ state_me
        )
    # OrbitEphemeris requires at least two full-trajectory samples.  A one-event
    # fixture gets a harmless trailing duplicate state at one event period.
    if len(event_times) == 1:
        times = np.array([0.0, event_period_s])
        states = np.vstack((event_states[0], event_states[0]))
    else:
        times = event_times.copy()
        states = np.vstack(event_states)
    return OrbitEphemeris(
        orbit_id=orbit_id,
        epoch_et=epoch_et,
        characteristic_period_s=event_period_s,
        times_s=times,
        states_km_km_s=states,
        event_times_s=event_times,
        event_states_km_km_s=np.vstack(event_states),
        source="synthetic reusable test fixture",
    )


def equatorial_site(site_id: str, longitude_deg: float) -> SurfaceSite:
    return SurfaceSite(site_id, 0.0, longitude_deg)
