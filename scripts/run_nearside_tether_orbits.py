#!/usr/bin/env python3
"""Can a cargo tether serve a near-side equatorial driver site at all?

Propagates near-circular equatorial hubs for four lunar months without
maintenance, sizes the arm so it clears all terrain even if never retracted,
and solves the lower-tip hops at passes over the site.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.high_fidelity import (
    DynamicsSettings, GRGM1200BGravity, LunarDynamics, SpiceGeometry,
    kat_perilune_seed_j2000, propagate,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file
from lunar_trade.serviceability import (
    OrbitEphemeris, SurfaceSite, TetherFixture, enumerate_endpoint_opportunities,
    screen_lower_transfers,
)
from lunar_trade.tether_access import percentile

RESULTS = REPO_ROOT / "results"
SITE = SurfaceSite("procellarum_50W", 0.0, -50.0)
TERRAIN_KM = config.LOLA_GLOBAL_MAX_ELEVATION_KM + config.PASSIVE_TIP_TERRAIN_MARGIN_KM
FLIGHT_TIMES_S = np.array([90.0, 140.0, 180.0, 220.0, 300.0, 450.0, 600.0, 750.0, 900.0])
ARRIVAL_VINF_KM_S = 0.8
EVALUATED_PASSES = 150


@dataclass(frozen=True)
class Case:
    case_id: str
    perilune_km: float
    apolune_km: float
    inclination_deg: float = 1.5
    gravity_degree: int = 50
    epoch: str = "2039 JAN 01 00:00:00 TDB"


CASES = (
    Case("low_50x125", 50, 125),
    Case("circular_100", 100, 120),
    Case("circular_150", 150, 170),
    Case("circular_200", 200, 220),
    Case("circular_150_incl5", 150, 170, 5.0),
    Case("circular_150_incl0", 150, 170, 0.1),
    Case("circular_150_degree80", 150, 170, 1.5, 80),
    Case("circular_150_other_epoch", 150, 170, 1.5, 50, "2041 JUL 10 00:00:00 TDB"),
)


def site_passes(geometry, epoch_et, times, states, site):
    """Times and states where the hub crosses the site's meridian (cubic Hermite)."""
    lon = []
    for t, s in zip(times, states):
        p = geometry.rotation("J2000", "MOON_ME", epoch_et + t) @ s[:3]
        lon.append(math.degrees(math.atan2(p[1], p[0])) - site.longitude_deg)
    lon = (np.array(lon) + 180.0) % 360.0 - 180.0
    when, where = [], []
    for i in np.flatnonzero((lon[:-1] < 0.0) & (lon[1:] >= 0.0) & (lon[1:] - lon[:-1] < 90.0)):
        f, h = -lon[i] / (lon[i + 1] - lon[i]), times[i + 1] - times[i]
        a, b = states[i], states[i + 1]
        r = ((1 + 2 * f) * (1 - f) ** 2 * a[:3] + f * (1 - f) ** 2 * h * a[3:]
             + f * f * (3 - 2 * f) * b[:3] + f * f * (f - 1) * h * b[3:])
        v = ((6 * f * f - 6 * f) * (a[:3] - b[:3]) / h + (3 * f * f - 4 * f + 1) * a[3:]
             + (3 * f * f - 2 * f) * b[3:])
        when.append(times[i] + f * h)
        where.append(np.concatenate((r, v)))
    return np.array(when), np.array(where).reshape(-1, 6)


def import_arm_km(hub_radius_km: float, hub_speed_km_s: float, spin_rad_s: float) -> float:
    """Upper arm whose tip matches an arrival at 0.8 km/s excess, by bisection."""
    def gap(arm: float) -> float:
        arrival = math.sqrt(ARRIVAL_VINF_KM_S**2 + 2 * config.MOON_MU_KM3_S2 / (hub_radius_km + arm))
        return hub_speed_km_s + spin_rad_s * arm - arrival
    low, high = 0.0, 500.0
    for _ in range(60):
        mid = 0.5 * (low + high)
        low, high = (mid, high) if gap(mid) < 0.0 else (low, mid)
    return 0.5 * (low + high)


def run_case(case: Case) -> dict[str, object]:
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(case.epoch)
    rp, ra = (config.MOON_RADIUS_KM + h for h in (case.perilune_km, case.apolune_km))
    axis = 0.5 * (rp + ra)
    period = orbital_period_seconds(axis)
    orbit = OrbitCandidate(
        case.case_id, "near-circular equatorial", "constructed", axis, (ra - rp) / (ra + rp),
        case.inclination_deg, config.MOON_SIDEREAL_PERIOD_DAYS * 86_400.0 / period,
        "none", "this propagation only", "")
    seed = kat_perilune_seed_j2000(orbit, geometry, epoch_et, latitude_deg=0.0,
                                   longitude_deg=SITE.longitude_deg)
    settings = DynamicsSettings(gravity_degree=case.gravity_degree, sample_step_s=300.0)
    path = propagate(
        LunarDynamics(geometry, epoch_et, settings, GRGM1200BGravity(case.gravity_degree)),
        seed, 4.0 * config.MOON_SIDEREAL_PERIOD_DAYS * 86_400.0, period, sample_step_s=300.0)
    altitude = np.linalg.norm(path.states_km_km_s[:, :3], axis=1) - config.MOON_RADIUS_KM
    row: dict[str, object] = {
        **asdict(case), "site_longitude_deg": SITE.longitude_deg,
        "minimum_hub_altitude_km": float(altitude.min()),
        "maximum_hub_altitude_km": float(altitude.max()),
    }
    struck = np.flatnonzero(altitude <= 0.0)
    row["impact_day"] = float(path.times_s[struck[0]] / 86_400.0) if len(struck) else ""
    arm = float(altitude.min()) - TERRAIN_KM
    fields = ("always_clear_arm_km", "tip_acceleration_m_s2", "import_arm_km", "passes_per_day",
              "passes_evaluated", "share_under_250_m_s", "share_under_500_m_s",
              "hop_dv_p50_m_s", "hop_dv_p95_m_s", "worst_pass_offset_km",
              "adjusted_arm_max_km", "adjusted_share_under_500_m_s", "adjusted_hop_dv_p50_m_s",
              "adjusted_hop_dv_p95_m_s")
    if len(struck) or arm < 20.0:
        return {**row, **dict.fromkeys(fields, "")}
    when, where = site_passes(geometry, epoch_et, path.times_s, path.states_km_km_s, SITE)
    radius = config.MOON_RADIUS_KM + float(altitude.mean())
    speed = math.sqrt(config.MOON_MU_KM3_S2 / radius)
    ground = 2 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86_400.0) * (radius - arm)
    spin = (speed - ground) / arm
    keep = np.unique(np.linspace(0, len(when) - 1, EVALUATED_PASSES).astype(int))
    upper = import_arm_km(radius, speed, spin)

    def hop(index: int, length: float, rate: float):
        hub = OrbitEphemeris(case.case_id, epoch_et, period, path.times_s, path.states_km_km_s,
                             when[index:index + 1], where[index:index + 1])
        events = enumerate_endpoint_opportunities(
            geometry, hub, SITE, TetherFixture(case.case_id, length, upper, rate, 1.0))
        hops = screen_lower_transfers(geometry, hub, SITE, events, flight_times_s=FLIGHT_TIMES_S)
        cost = hops[0].bidirectional_delta_v_m_s if hops else math.inf
        return cost, events[0].lower_tip_site_distance_km

    fixed = [hop(i, arm, spin) for i in keep]
    dv = [cost for cost, _ in fixed]
    # Variant: arm length and spin set for each pass so the tip dips to the
    # terrain-clearance height with no speed over the ground.
    adjusted, lengths = [], []
    for i in keep:
        r, v = where[i][:3], where[i][3:]
        reach = float(np.linalg.norm(r)) - config.MOON_RADIUS_KM - TERRAIN_KM
        along = float(np.linalg.norm(np.cross(r, v)) / np.linalg.norm(r))
        floor = 2 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86_400.0) * (
            config.MOON_RADIUS_KM + TERRAIN_KM)
        adjusted.append(hop(i, reach, (along - floor) / reach)[0])
        lengths.append(reach)
    middle, high = percentile(dv, 0.50), percentile(dv, 0.95)
    return {
        **row, "always_clear_arm_km": arm, "tip_acceleration_m_s2": spin * spin * arm * 1_000.0,
        "import_arm_km": upper, "passes_per_day": len(when) / (path.times_s[-1] / 86_400.0),
        "passes_evaluated": len(fixed),
        "share_under_250_m_s": sum(x <= 250.0 for x in dv) / len(dv),
        "share_under_500_m_s": sum(x <= 500.0 for x in dv) / len(dv),
        "hop_dv_p50_m_s": middle, "hop_dv_p95_m_s": high,
        "worst_pass_offset_km": max(offset for _, offset in fixed),
        "adjusted_arm_max_km": max(lengths),
        "adjusted_share_under_500_m_s": sum(x <= 500.0 for x in adjusted) / len(adjusted),
        "adjusted_hop_dv_p50_m_s": percentile(adjusted, 0.50),
        "adjusted_hop_dv_p95_m_s": percentile(adjusted, 0.95),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    args = parser.parse_args()
    SpiceGeometry()          # fetch kernels once, before the workers start
    GRGM1200BGravity(2)
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(run_case, CASES))
    path = RESULTS / "nearside_tether_orbits.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: f"{v:.8g}" if isinstance(v, float) else v for k, v in r.items()}
                         for r in rows)
    (RESULTS / "nearside_tether_orbits_manifest.json").write_text(json.dumps({
        "model": "near-side equatorial tether hub screen",
        "evidence_boundary": "Uncontrolled GRGM1200B/DE440 hubs, rigid tether, two-impulse hops. "
                             "No flexible tether, capture, plane control, momentum or import trajectory.",
        "terrain_clearance_km": TERRAIN_KM,
        "artifacts": {"results/nearside_tether_orbits.csv": sha256_file(path)},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for row in rows:
        print({k: round(v, 2) if isinstance(v, float) else v for k, v in row.items()})


if __name__ == "__main__":
    main()
