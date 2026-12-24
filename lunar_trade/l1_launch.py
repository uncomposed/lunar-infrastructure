"""Flat-track launches from one lunar site to the Earth-Moon L1 point.

Planar circular restricted three-body screen: spherical Moon, equatorial site,
no Sun, eccentricity or lunar gravity harmonics. It finds where a horizontal
track must sit, not a flight-ready trajectory.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from . import config
from .l1_loop import (
    EARTH_MOON_DISTANCE_KM as LENGTH_KM,
    EARTH_MOON_MASS_PARAMETER as MU,
    EARTH_MOON_MU_KM3_S2,
    l1_distance_from_moon_km,
)

SPEED_KM_S = math.sqrt(EARTH_MOON_MU_KM3_S2 / LENGTH_KM)
TIME_DAYS = LENGTH_KM / SPEED_KM_S / 86_400.0
MOON_X = 1.0 - MU
RADIUS = config.MOON_RADIUS_KM / LENGTH_KM
L1_X = MOON_X - l1_distance_from_moon_km() / LENGTH_KM
KM_PER_DEGREE = math.radians(1.0) * config.MOON_RADIUS_KM


@dataclass(frozen=True)
class L1Transfer:
    direction: str              # along the track: "east" or "west"
    launch_speed_km_s: float    # relative to the lunar surface
    site_longitude_deg: float   # east positive, 0 faces Earth
    flight_days: float
    lunar_flybys: int
    lowest_flyby_km: float      # infinity for a direct shot
    arrival_speed_m_s: float    # relative to L1
    miss_km_per_m_s: float      # no correction, per m/s of launch speed
    miss_km_per_km: float       # no correction, per km of site position

    @property
    def near_side(self) -> bool:
        return abs(self.site_longitude_deg) < 90.0

    @property
    def l1_elevation_deg(self) -> float:
        """Height of L1 above the site's horizon (negative: below it)."""
        lon = math.radians(self.site_longitude_deg)
        d = l1_distance_from_moon_km() / config.MOON_RADIUS_KM
        return math.degrees(math.atan2(d * math.cos(lon) - 1.0, d * abs(math.sin(lon))))


def _motion(_t: float, s: np.ndarray) -> list[float]:
    x, y, u, v = s
    earth = ((x + MU) ** 2 + y * y) ** 1.5
    moon = ((x - MOON_X) ** 2 + y * y) ** 1.5
    return [u, v,
            2.0 * v + x - (1.0 - MU) * (x + MU) / earth - MU * (x - MOON_X) / moon,
            -2.0 * u + y - (1.0 - MU) * y / earth - MU * y / moon]


def jacobi(s: np.ndarray) -> float:
    x, y, u, v = s
    return (x * x + y * y + 2.0 * (1.0 - MU) / math.hypot(x + MU, y)
            + 2.0 * MU / math.hypot(x - MOON_X, y) - u * u - v * v)


def _impact(_t, s):
    return math.hypot(s[0] - MOON_X, s[1]) - RADIUS * 0.99999


def _l1_plane(_t, s):
    return s[0] - L1_X


def _periapsis(_t, s):
    return (s[0] - MOON_X) * s[2] + s[1] * s[3]


_impact.terminal, _impact.direction = True, -1
_l1_plane.terminal, _l1_plane.direction = True, -1
_periapsis.direction = 1


def surface_state(longitude_deg: float, speed_km_s: float, direction: str) -> np.ndarray:
    angle = math.pi + math.radians(longitude_deg)
    speed = speed_km_s / SPEED_KM_S * (1.0 if direction == "east" else -1.0)
    return np.array([MOON_X + RADIUS * math.cos(angle), RADIUS * math.sin(angle),
                     -speed * math.sin(angle), speed * math.cos(angle)])


def fly(longitude_deg: float, speed_km_s: float, direction: str, *, max_days: float = 20.0):
    """First crossing of the plane through L1, or None after impact or timeout."""
    run = solve_ivp(_motion, (0.0, max_days / TIME_DAYS),
                    surface_state(longitude_deg, speed_km_s, direction),
                    events=(_impact, _l1_plane, _periapsis), rtol=1e-9, atol=1e-11)
    if not len(run.t_events[1]):
        return None
    low = [math.hypot(e[0] - MOON_X, e[1]) * LENGTH_KM - config.MOON_RADIUS_KM
           for t, e in zip(run.t_events[2], run.y_events[2]) if t > 1e-3]
    return run.t_events[1][0], run.y_events[1][0], low


def find_transfers(speed_km_s: float, direction: str, *, step_deg: float = 1.0,
                   longitudes: tuple[float, float] = (-180.0, 180.0)) -> list[L1Transfer]:
    """Every site longitude, to the search step, whose flat shot hits L1."""
    def miss(lon: float) -> float:
        flown = fly(lon, speed_km_s, direction)
        return math.nan if flown is None else flown[1][1] * LENGTH_KM

    grid = np.arange(longitudes[0], longitudes[1] + 0.5 * step_deg, step_deg)
    misses = [miss(lon) for lon in grid]
    found = []
    for a, b, ya, yb in zip(grid, grid[1:], misses, misses[1:]):
        if not (ya * yb < 0.0 and abs(ya - yb) < 40_000.0):
            continue  # nan, no crossing, or a jump between trajectory families
        try:
            lon = brentq(miss, a, b, xtol=1e-6)
        except ValueError:
            continue
        time, state, low = fly(lon, speed_km_s, direction)
        if abs(state[1] * LENGTH_KM) > 50.0:
            continue
        faster, moved = fly(lon, speed_km_s + 1e-6, direction), fly(lon + 1e-4, speed_km_s, direction)
        if faster is None or moved is None:
            continue
        found.append(L1Transfer(
            direction, speed_km_s, float(lon), time * TIME_DAYS, len(low), min(low, default=math.inf),
            math.hypot(state[2], state[3]) * SPEED_KM_S * 1_000.0,
            (faster[1][1] - state[1]) * LENGTH_KM * 1_000.0,
            (moved[1][1] - state[1]) * LENGTH_KM / (1e-4 * KM_PER_DEGREE),
        ))
    return found


def trim_dv_m_s(transfer: L1Transfer, *, correction_hours: tuple[float, ...],
                speed_sigma_m_s: float, position_sigma_km: float, angle_sigma_mrad: float,
                navigation_sigma_m_s: float, samples: int = 2_000, seed: int = 1) -> dict:
    """95th-percentile steering to still reach L1 at the planned time.

    Linear, two impulses or more: each trim aims at L1 and leaves behind the
    navigation error, which the next trim removes. Returns total trim and the
    miss left by the last navigation error.
    """
    times = np.array([0.0, *correction_hours, transfer.flight_days * 24.0]) / 24.0 / TIME_DAYS
    states = [surface_state(transfer.site_longitude_deg, transfer.launch_speed_km_s, transfer.direction)]
    maps = []
    scale = np.array([1e-8, 1e-8, 1e-8, 1e-8])
    for begin, end in zip(times, times[1:]):
        def end_state(s):
            return solve_ivp(_motion, (begin, end), s, rtol=1e-11, atol=1e-13).y[:, -1]
        base = states[-1]
        maps.append(np.column_stack([
            (end_state(base + d) - end_state(base - d)) / (2.0 * scale[k])
            for k, d in enumerate(np.diag(scale))]))
        states.append(end_state(base))
    rng = np.random.default_rng(seed)
    along = states[0][2:] / np.linalg.norm(states[0][2:])
    across = np.array([-along[1], along[0]])
    noise = rng.standard_normal((samples, 4))
    speed = transfer.launch_speed_km_s
    error = np.empty((samples, 4))
    error[:, :2] = (noise[:, :1] * along + noise[:, 1:2] * across) * position_sigma_km / LENGTH_KM
    error[:, 2:] = (noise[:, 2:3] * along * speed_sigma_m_s / 1_000.0
                    + noise[:, 3:4] * across * angle_sigma_mrad / 1_000.0 * speed) / SPEED_KM_S
    total = np.zeros(samples)
    error = error @ maps[0].T
    for index in range(1, len(maps)):
        rest = np.linalg.multi_dot(maps[index:][::-1]) if len(maps[index:]) > 1 else maps[index]
        fix = -np.linalg.solve(rest[:2, 2:], (error @ rest[:2].T).T).T
        total += np.linalg.norm(fix, axis=1) * SPEED_KM_S * 1_000.0
        left = rng.standard_normal((samples, 2)) * navigation_sigma_m_s / 1_000.0 / SPEED_KM_S
        error[:, 2:] += fix + left
        error = error @ maps[index].T
    return {"trim_p95_m_s": float(np.percentile(total, 95)),
            "miss_p95_km": float(np.percentile(np.linalg.norm(error[:, :2], axis=1), 95) * LENGTH_KM)}


def stray_fates(transfer: L1Transfer, *, samples: int = 200, days: float = 365.0,
                speed_sigma_m_s: float = 0.1, angle_sigma_mrad: float = 0.1, seed: int = 2) -> dict[str, float]:
    """Where packets go if they die at launch: no steering, no arrival burn, no tug.

    Shares over ``days``. Planar and without the Sun, so a guide to which
    hazards exist rather than their true frequency.
    """
    rng = np.random.default_rng(seed)
    geostationary = 42_164.0 / LENGTH_KM

    def near_earth(_t, s):
        return math.hypot(s[0] + MU, s[1]) - geostationary

    def yard(_t, s):
        return math.hypot(s[0] - L1_X, s[1]) - 1_000.0 / LENGTH_KM

    def gone(_t, s):
        return math.hypot(s[0], s[1]) - 3.0

    near_earth.direction = yard.direction = -1
    gone.terminal, gone.direction = True, 1
    tally = dict.fromkeys(("hits_moon", "crosses_geostationary_distance", "leaves_earth_moon_space",
                           "still_loose", "passes_within_1000_km_of_l1"), 0)
    for speed_error, angle_error in rng.standard_normal((samples, 2)):
        s = surface_state(transfer.site_longitude_deg,
                          transfer.launch_speed_km_s + speed_error * speed_sigma_m_s / 1e3,
                          transfer.direction)
        # A level track cannot launch below the horizon, so pitch errors count upward.
        pitch = abs(angle_error) * angle_sigma_mrad / 1e3
        up = np.array([s[0] - MOON_X, s[1]]) / RADIUS
        speed = np.linalg.norm(s[2:])
        s[2:] = s[2:] * math.cos(pitch) + up * speed * math.sin(pitch)
        run = solve_ivp(_motion, (0.0, days / TIME_DAYS), s, rtol=1e-8, atol=1e-10,
                        events=(_impact, near_earth, yard, gone))
        struck, close, passed, left = (len(t) > 0 for t in run.t_events)
        tally["hits_moon"] += struck
        tally["crosses_geostationary_distance"] += close
        tally["passes_within_1000_km_of_l1"] += passed
        tally["leaves_earth_moon_space"] += left
        tally["still_loose"] += not (struck or left)
    return {k: v / samples for k, v in tally.items()}
