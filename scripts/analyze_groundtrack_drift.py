#!/usr/bin/env python3
"""Measure near-repeat drift and its conservative packet plane-change cost."""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import math
import statistics
from pathlib import Path

MOON_RADIUS_KM = 1737.4
MOON_MU_KM3_S2 = 4902.800066


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--passages",
        type=Path,
        default=Path("results/published_rgt_c_reproduction_passages.csv"),
    )
    parser.add_argument("--site-latitude-deg", type=float, default=9.378)
    parser.add_argument("--site-longitude-deg", type=float, default=-34.775)
    parser.add_argument("--repeat-period-days", type=float, default=27.35409767795)
    parser.add_argument("--origin-corridor-km", type=float, default=250.0)
    parser.add_argument("--maximum-repeat-cycles", type=int, default=3)
    return parser.parse_args()


def great_circle_km(
    latitude_1_deg: float,
    longitude_1_deg: float,
    latitude_2_deg: float,
    longitude_2_deg: float,
) -> float:
    latitude_1, longitude_1, latitude_2, longitude_2 = map(
        math.radians,
        (latitude_1_deg, longitude_1_deg, latitude_2_deg, longitude_2_deg),
    )
    cosine = (
        math.sin(latitude_1) * math.sin(latitude_2)
        + math.cos(latitude_1)
        * math.cos(latitude_2)
        * math.cos(longitude_1 - longitude_2)
    )
    return MOON_RADIUS_KM * math.acos(max(-1.0, min(1.0, cosine)))


def percentile_higher(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    index = math.ceil(probability * (len(ordered) - 1))
    return ordered[index]


def read_passages(path: Path) -> list[dict[str, float]]:
    with path.open(encoding="utf-8") as handle:
        return [
            {
                "time_days": float(row["time_days"]),
                "latitude_deg": float(row["latitude_deg"]),
                "longitude_deg": float(row["longitude_deg"]),
                "hub_altitude_km": float(row["hub_altitude_km"]),
            }
            for row in csv.DictReader(handle)
        ]


def main() -> None:
    args = parse_args()
    rows = read_passages(args.passages)
    times = [row["time_days"] for row in rows]
    campaign_end_days = rows[-1]["time_days"]

    def site_distance(row: dict[str, float]) -> float:
        return great_circle_km(
            row["latitude_deg"],
            row["longitude_deg"],
            args.site_latitude_deg,
            args.site_longitude_deg,
        )

    origins = [
        row
        for row in rows
        if row["time_days"] < args.repeat_period_days
        and site_distance(row) <= args.origin_corridor_km
    ]
    recurrence: list[dict[str, float]] = []
    for cycles in range(1, args.maximum_repeat_cycles + 1):
        total_offsets: list[float] = []
        east_offsets: list[float] = []
        north_offsets: list[float] = []
        equivalent_delta_vs: list[float] = []
        for origin in origins:
            target_time = origin["time_days"] + cycles * args.repeat_period_days
            if target_time > campaign_end_days:
                continue
            index = bisect.bisect_left(times, target_time)
            candidates = [
                candidate
                for candidate in (index - 1, index, index + 1)
                if 0 <= candidate < len(rows)
            ]
            match = rows[
                min(
                    candidates,
                    key=lambda candidate: abs(times[candidate] - target_time),
                )
            ]
            total_offset = great_circle_km(
                origin["latitude_deg"],
                origin["longitude_deg"],
                match["latitude_deg"],
                match["longitude_deg"],
            )
            longitude_delta_deg = (
                (match["longitude_deg"] - origin["longitude_deg"] + 180.0)
                % 360.0
                - 180.0
            )
            mean_latitude_rad = math.radians(
                0.5 * (origin["latitude_deg"] + match["latitude_deg"])
            )
            east_offset = (
                MOON_RADIUS_KM
                * math.cos(mean_latitude_rad)
                * math.radians(longitude_delta_deg)
            )
            north_offset = MOON_RADIUS_KM * math.radians(
                match["latitude_deg"] - origin["latitude_deg"]
            )
            reference_altitude = 0.5 * (
                origin["hub_altitude_km"] + match["hub_altitude_km"]
            )
            circular_speed = math.sqrt(
                MOON_MU_KM3_S2 / (MOON_RADIUS_KM + reference_altitude)
            )
            total_offsets.append(total_offset)
            east_offsets.append(east_offset)
            north_offsets.append(north_offset)
            equivalent_delta_vs.append(
                1000.0 * circular_speed * total_offset / MOON_RADIUS_KM
            )
        recurrence.append(
            {
                "repeat_cycles": cycles,
                "pairs": len(total_offsets),
                "median_total_offset_km": statistics.median(total_offsets),
                "p95_total_offset_km": percentile_higher(total_offsets, 0.95),
                "median_east_offset_km": statistics.median(east_offsets),
                "median_north_offset_km": statistics.median(north_offsets),
                "median_conservative_delta_v_m_s": statistics.median(
                    equivalent_delta_vs
                ),
            }
        )

    access = []
    for radius_km in (10.0, 25.0, 50.0, 75.0, 100.0, 150.0, 250.0):
        hits = [row["time_days"] for row in rows if site_distance(row) <= radius_km]
        gaps = (
            [hits[0]]
            + [later - earlier for earlier, later in zip(hits, hits[1:])]
            + [campaign_end_days - hits[-1]]
            if hits
            else [campaign_end_days]
        )
        access.append(
            {
                "corridor_radius_km": radius_km,
                "passages": len(hits),
                "maximum_campaign_gap_days": max(gaps),
            }
        )

    reference_altitude_km = 125.0
    reference_speed = math.sqrt(
        MOON_MU_KM3_S2 / (MOON_RADIUS_KM + reference_altitude_km)
    )
    rule = {
        "reference_altitude_km": reference_altitude_km,
        "reference_speed_km_s": reference_speed,
        "delta_v_m_s_per_cross_track_km": (
            1000.0 * reference_speed / MOON_RADIUS_KM
        ),
        "cross_track_km_per_delta_v_m_s": (
            MOON_RADIUS_KM / (1000.0 * reference_speed)
        ),
        "scope": (
            "Small-angle plane-change upper bound. Along-track displacement can "
            "instead be absorbed largely by timing and must be separated in the "
            "full packet solve."
        ),
    }
    print(
        json.dumps(
            {
                "input": str(args.passages),
                "site": {
                    "latitude_deg": args.site_latitude_deg,
                    "longitude_deg": args.site_longitude_deg,
                },
                "repeat_period_days": args.repeat_period_days,
                "recurrence": recurrence,
                "access": access,
                "rule_of_thumb": rule,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
