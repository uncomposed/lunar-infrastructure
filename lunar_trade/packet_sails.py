"""Steering a passive packet by laser: a spinning packet, a flat sail, no thrusters.

Three-dimensional circular restricted three-body motion, linearized around a
nominal shot. A flat mirror is pushed along its own normal, so tilting it
gives some sideways force. Lasers sit on the Moon under the early path, at L1,
or both. No Sun, no sunlight pressure, no navigation or pointing error.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import linprog

from . import beam_safety as beam, config
from .l1_launch import (
    LENGTH_KM, MOON_X, MU, SPEED_KM_S, TIME_DAYS, L1_X, L1Transfer, surface_state,
)

HOURS = np.array([0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 9.0, 12.0, 18.0, 24.0, 36.0,
                  48.0, 60.0, 72.0, 84.0, 96.0, 108.0, 120.0, 132.0, 144.0, 156.0])
STATIONS_DEG = (20.0, 60.0, 120.0)     # east of the driver
MOON = np.array([MOON_X, 0.0, 0.0])
L1 = np.array([L1_X, 0.0, 0.0])
UP = np.array([0.0, 0.0, 1.0])


def _motion(_t, s):
    x, y, z, u, v, w = s
    earth = ((x + MU) ** 2 + y * y + z * z) ** 1.5
    moon = ((x - MOON_X) ** 2 + y * y + z * z) ** 1.5
    pull = (1.0 - MU) / earth + MU / moon
    return [u, v, w, 2.0 * v + x - (1.0 - MU) * (x + MU) / earth - MU * (x - MOON_X) / moon,
            -2.0 * u + y - pull * y, -pull * z]


@dataclass(frozen=True)
class Shot:
    states: np.ndarray        # nominal state at each entry of HOURS
    effect: np.ndarray        # km missed at L1 per m/s of push, (time, 2, 3)
    launch_effect: np.ndarray
    start: np.ndarray


def prepare(transfer: L1Transfer) -> Shot:
    flat = surface_state(transfer.site_longitude_deg, transfer.launch_speed_km_s, transfer.direction)
    start = np.array([flat[0], flat[1], 0.0, flat[2], flat[3], 0.0])
    end_time = transfer.flight_days / TIME_DAYS

    def fly(begin, state):
        return solve_ivp(_motion, (begin, end_time), state, rtol=1e-10, atol=1e-12).y[:, -1]

    path = solve_ivp(_motion, (0.0, end_time), start, rtol=1e-11, atol=1e-13, dense_output=True)
    arrival = path.y[3:, -1] / np.linalg.norm(path.y[3:, -1])
    # Arriving early or late is free: a tug meets it. Only sideways misses count.
    axes = np.array([[-arrival[1], arrival[0], 0.0], UP])
    push = 0.01 / 1e3 / SPEED_KM_S

    def effect(time):
        state, out = path.sol(time), np.empty((2, 3))
        for k in range(3):
            d = np.zeros(6)
            d[3 + k] = push
            out[:, k] = axes @ (fly(time, state + d) - fly(time, state - d))[:3] * LENGTH_KM / 0.02
        return out

    times = HOURS / 24.0 / TIME_DAYS
    return Shot(path.sol(times).T, np.array([effect(t) for t in times]), effect(0.0), start)


def sight(shot: Shot, source: str) -> list[tuple[float, np.ndarray] | None]:
    """Range in km and beam direction from a laser at each time, or None if hidden."""
    out = []
    if source != "L1":
        angle = math.radians(float(source)) + math.atan2(shot.start[1], shot.start[0] - MOON_X)
        up = np.array([math.cos(angle), math.sin(angle), 0.0])
        place = MOON + up * config.MOON_RADIUS_KM / LENGTH_KM
    for state in shot.states:
        ray = state[:3] - (L1 if source == "L1" else place)
        distance = np.linalg.norm(ray)
        line = ray / distance
        if source == "L1":
            along = (MOON - L1) @ line
            hidden = 0.0 < along < distance and np.linalg.norm(MOON - L1 - along * line) * LENGTH_KM < config.MOON_RADIUS_KM
        else:
            hidden = line @ up < 0.05
        out.append(None if hidden else (distance * LENGTH_KM, line))
    return out


def steer(shot: Shot, sources: tuple[str, ...], *, sail_m: float, laser_w: float, wavelength_m: float,
          error: float, steerable: bool, lens_m: float = 1.0, packet_kg: float = 1_000.0,
          tilt_deg: float = 35.0, samples: int = 60, seed: int = 3) -> dict[str, float]:
    """Share of shots corrected, and mean laser-hours each.

    ``error`` is the launch error in m/s and mrad (one sigma). A sail that is not
    steerable is built tilted up or down, chosen per packet after launch.
    """
    edges = np.concatenate(([0.1], (HOURS[1:] + HOURS[:-1]) / 2.0, [160.0]))
    open_hours = np.diff(edges)
    tilt = math.radians(tilt_deg)
    columns, slots, choices = [], [], []
    for number, source in enumerate(sources):
        for k, seen in enumerate(sight(shot, source)):
            if seen is None:
                continue
            distance, line = seen
            side = np.array([-line[1], line[0], 0.0])
            caught = min(1.0, (sail_m / beam.spot_m(wavelength_m, distance * 1e3, lens_m)) ** 2)
            for choice, lean in enumerate((UP, -UP, side, -side, None) if steerable else (UP, -UP)):
                normal = line if lean is None else math.cos(tilt) * line + math.sin(tilt) * lean
                shade = 1.0 if lean is None else math.cos(tilt) ** 2
                rate = 2.0 * laser_w * caught * shade / beam.SPEED_OF_LIGHT_M_S / packet_kg * 3_600.0
                columns.append(shot.effect[k] @ normal * rate)
                slots.append(number * len(HOURS) + k)
                choices.append(choice)
    matrix = np.array(columns).T
    slots, choices = np.array(slots), np.array(choices)
    used = np.unique(slots)
    limits = np.array([(slots == s).astype(float) for s in used])
    room = open_hours[used % len(HOURS)]
    along = shot.start[3:] / np.linalg.norm(shot.start[3:])
    up = (shot.start[:3] - MOON) / np.linalg.norm(shot.start[:3] - MOON)
    lean = error * np.linalg.norm(shot.start[3:]) * SPEED_KM_S       # mrad x km/s = m/s
    draws = np.random.default_rng(seed).standard_normal((samples, 3))
    kicks = draws[:, :1] * along * error + draws[:, 1:2] * up * lean + draws[:, 2:] * UP * lean
    missed = kicks @ shot.launch_effect.T
    groups = [np.ones(len(slots), bool)] if steerable else [choices == 0, choices == 1]
    best = (-1.0, 0.0)
    # Light only pushes, so aim off on purpose and let the laser bring it back.
    for bias in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        aim = 2.0 * np.array(bias) * missed.std(axis=0)
        hours = []
        for miss in missed:
            tries = [linprog(np.ones(g.sum()), A_eq=matrix[:, g], b_eq=-(miss + aim),
                             A_ub=limits[:, g], b_ub=room, method="highs") for g in groups]
            solved = [t.fun for t in tries if t.status == 0]
            if solved:
                hours.append(min(solved))
        score = (len(hours) / samples, -float(np.mean(hours)) if hours else -math.inf)
        best = max(best, score)
    return {"share_steered": best[0], "laser_hours": -best[1] if best[0] > 0 else math.inf}
