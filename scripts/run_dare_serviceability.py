#!/usr/bin/env python3
"""Run reusable 3-D orbit/site/tether serviceability screens for DARE controls."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.dare_shuttle import (
    evaluate_dare_ports,
    evaluate_tether_structure,
    partial_retraction_requirement,
)
from lunar_trade.high_fidelity import (
    DynamicsSettings,
    GRGM1200BGravity,
    LunarDynamics,
    SpiceGeometry,
    kat_perilune_seed_j2000,
    propagate,
)
from lunar_trade.models import OrbitCandidate
from lunar_trade.physics import orbital_period_seconds
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file
from lunar_trade.serviceability import (
    MATCHED_40T_TEN_EVENT_SEQUENCE,
    UNILATERAL_THREE_EVENT_SEQUENCE,
    LocalDispersionSummary,
    OrbitEphemeris,
    PlaneControlSummary,
    ScheduleResult,
    SurfaceSite,
    TetherFixture,
    build_service_windows,
    enumerate_endpoint_opportunities,
    local_endpoint_dispersion,
    plane_control_screen,
    rotor_inertia_proxy_kg_m2,
    schedule_repeating_sequence,
    screen_lower_transfers,
    screen_upper_approaches,
)
from lunar_trade.tether_access import percentile


EPOCH = "2039 JAN 01 00:00:00 TDB"
DARE_SOURCE = "https://ntrs.nasa.gov/citations/20170010155"
CAPTURE_ADJUSTED_ROTOR_MASS_T = 190.038
LOWER_DV_CAPS_M_S = (100.0, 250.0, 500.0, 750.0)
FLIGHT_TIMES_S = np.array([90.0, 140.0, 180.0, 220.0, 300.0, 450.0, 600.0, 750.0, 900.0])


@dataclass(frozen=True)
class CaseSpec:
    orbit_id: str
    seed_longitude_deg: float
    site: SurfaceSite
    role: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epoch", default=EPOCH)
    parser.add_argument("--operations-days", type=float, default=30.0)
    parser.add_argument("--safety-months", type=float, default=4.0)
    parser.add_argument("--gravity-degree", type=int, default=50)
    parser.add_argument("--sample-step-s", type=float, default=600.0)
    parser.add_argument("--dispersion-samples", type=int, default=1000)
    parser.add_argument(
        "--skip-nearside-control",
        action="store_true",
        help="Run only the far-side DARE-oriented seed and its two site locations.",
    )
    return parser.parse_args()


def candidate(orbit_id: str) -> OrbitCandidate:
    perilune_radius = config.MOON_RADIUS_KM + 50.0
    apolune_radius = config.MOON_RADIUS_KM + 125.0
    semi_major_axis = 0.5 * (perilune_radius + apolune_radius)
    eccentricity = (apolune_radius - perilune_radius) / (
        apolune_radius + perilune_radius
    )
    return OrbitCandidate(
        candidate_id=orbit_id,
        family="DARE-like low equatorial constructed seed",
        source_class="constructed from published scalar geometry",
        semi_major_axis_km=semi_major_axis,
        eccentricity=eccentricity,
        inclination_deg=1.5,
        orbits_per_lunar_rotation=(
            config.MOON_SIDEREAL_PERIOD_DAYS
            * 86400.0
            / orbital_period_seconds(semi_major_axis)
        ),
        repeat_ground_track_claim="none; serviceability is measured from propagation",
        stability_evidence="DARE literature family only; this state is not a paper state",
        source_url=DARE_SOURCE,
    )


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _finite(value: float) -> float | str:
    return value if math.isfinite(value) else "unavailable"


def _statistics(values: list[float]) -> tuple[float, float, float, float]:
    if not values:
        return math.inf, math.inf, math.inf, math.inf
    return min(values), percentile(values, 0.50), percentile(values, 0.95), max(values)


def build_tether_fixture() -> tuple[TetherFixture, dict[str, float]]:
    geometry = evaluate_dare_ports(0.8)
    structure = evaluate_tether_structure(geometry)
    base_inertia = rotor_inertia_proxy_kg_m2(
        upper_end_mass_t=structure.upper_total_end_mass_t,
        lower_end_mass_t=structure.lower_total_end_mass_t,
        upper_fiber_mass_t=structure.upper_tapered_fiber_mass_t,
        lower_fiber_mass_t=structure.lower_tapered_fiber_mass_t,
        upper_arm_km=structure.upper_arm_km,
        lower_arm_km=structure.lower_arm_km,
    )
    capture_scale = (
        CAPTURE_ADJUSTED_ROTOR_MASS_T
        / structure.total_rotating_mass_excluding_hub_t
    )
    inertia = base_inertia * capture_scale
    fixture = TetherFixture(
        fixture_id="dare_45km_21km_capture_adjusted_inertia_proxy",
        lower_arm_km=geometry.lower_arm_km,
        upper_arm_km=geometry.upper_capture_arm_km,
        spin_rate_rad_s=2.0 * math.pi / geometry.spin_period_seconds,
        rotor_moment_of_inertia_kg_m2=inertia,
    )
    return fixture, {
        "base_rotor_mass_t": structure.total_rotating_mass_excluding_hub_t,
        "capture_adjusted_rotor_mass_t": CAPTURE_ADJUSTED_ROTOR_MASS_T,
        "inertia_scale": capture_scale,
        "moment_of_inertia_kg_m2": inertia,
    }


def orbit_fixture(
    geometry: SpiceGeometry,
    epoch_et: float,
    gravity: GRGM1200BGravity,
    settings: DynamicsSettings,
    spec: CaseSpec,
    duration_s: float,
) -> tuple[OrbitEphemeris, object, np.ndarray, float]:
    orbit_candidate = candidate(spec.orbit_id)
    period_s = orbital_period_seconds(orbit_candidate.semi_major_axis_km)
    seed = kat_perilune_seed_j2000(
        orbit_candidate,
        geometry,
        epoch_et,
        latitude_deg=0.0,
        longitude_deg=spec.seed_longitude_deg,
    )
    dynamics = LunarDynamics(geometry, epoch_et, settings, gravity)
    trajectory = propagate(
        dynamics,
        seed,
        duration_s,
        period_s,
        sample_step_s=settings.sample_step_s,
    )
    event_times = np.concatenate(([0.0], trajectory.pericenter_times_s))
    event_states = np.vstack((seed, trajectory.pericenter_states_km_km_s))
    radii = np.linalg.norm(trajectory.states_km_km_s[:, :3], axis=1)
    impact_indices = np.flatnonzero(radii <= config.MOON_RADIUS_KM)
    first_sampled_impact_time_s = (
        float(trajectory.times_s[int(impact_indices[0])])
        if len(impact_indices)
        else math.inf
    )
    return (
        OrbitEphemeris(
            orbit_id=spec.orbit_id,
            epoch_et=epoch_et,
            characteristic_period_s=period_s,
            times_s=trajectory.times_s,
            states_km_km_s=trajectory.states_km_km_s,
            event_times_s=event_times,
            event_states_km_km_s=event_states,
            source=(
                "constructed 50 x 125 km, 1.5 deg seed; GRGM1200B/DE440 propagation"
            ),
        ),
        trajectory,
        seed,
        first_sampled_impact_time_s,
    )


def main() -> None:
    args = parse_args()
    if min(args.operations_days, args.safety_months, args.sample_step_s) <= 0.0:
        raise SystemExit("Durations and sample step must be positive")
    if args.dispersion_samples <= 0:
        raise SystemExit("Dispersion samples must be positive")

    results = REPO_ROOT / "results"
    results.mkdir(exist_ok=True)
    geometry = SpiceGeometry()
    epoch_et = geometry.ephemeris_time(args.epoch)
    gravity = GRGM1200BGravity(args.gravity_degree)
    settings = DynamicsSettings(
        gravity_degree=args.gravity_degree,
        sample_step_s=args.sample_step_s,
    )
    operation_horizon_s = args.operations_days * 86400.0
    safety_horizon_s = (
        args.safety_months * config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0
    )
    propagation_horizon_s = max(operation_horizon_s, safety_horizon_s)
    tether, inertia_assumptions = build_tether_fixture()

    far_site = SurfaceSite("farside_180", 0.0, 180.0)
    offset_site = SurfaceSite("farside_160_offset", 0.0, 160.0)
    cases = [
        CaseSpec(
            orbit_id="dare_constructed_farside",
            seed_longitude_deg=180.0,
            site=far_site,
            role="architecture anchor",
        )
    ]
    if not args.skip_nearside_control:
        cases.append(
            CaseSpec(
                orbit_id="same_geometry_nearside_control",
                seed_longitude_deg=0.0,
                site=SurfaceSite("nearside_0_control", 0.0, 0.0),
                role="same-energy longitude control",
            )
        )

    orbit_rows: list[dict[str, object]] = []
    opportunity_rows: list[dict[str, object]] = []
    lower_rows: list[dict[str, object]] = []
    upper_rows: list[dict[str, object]] = []
    attitude_rows: list[dict[str, object]] = []
    schedule_rows: list[dict[str, object]] = []
    scheduled_event_rows: list[dict[str, object]] = []
    dispersion_rows: list[dict[str, object]] = []
    report_cases: list[dict[str, object]] = []

    for spec in cases:
        print(
            f"[{spec.orbit_id}] propagating {propagation_horizon_s / 86400.0:.1f} days "
            f"at GRGM1200B degree {args.gravity_degree}",
            flush=True,
        )
        orbit, trajectory, _seed, first_sampled_impact_time_s = orbit_fixture(
            geometry,
            epoch_et,
            gravity,
            settings,
            spec,
            propagation_horizon_s,
        )
        service_horizon_s = min(operation_horizon_s, first_sampled_impact_time_s)
        site_cases = [spec.site]
        if spec.orbit_id == "dare_constructed_farside":
            site_cases.append(offset_site)
        try:
            partial = partial_retraction_requirement(
                evaluate_dare_ports(0.8),
                certified_minimum_hub_altitude_km=trajectory.minimum_altitude_km,
            )
            safe_extension_km = partial.maximum_orientation_independent_extension_km
            retraction_stroke_km = partial.lower_retraction_stroke_km
            retraction_geometry_pass = not trajectory.impacted
        except ValueError:
            safe_extension_km = 0.0
            retraction_stroke_km = evaluate_dare_ports(0.8).lower_arm_km
            retraction_geometry_pass = False
        orbit_rows.append(
            {
                "orbit_id": spec.orbit_id,
                "role": spec.role,
                "epoch_tdb": args.epoch,
                "seed_longitude_deg": spec.seed_longitude_deg,
                "seed_perilune_altitude_km": 50.0,
                "seed_apolune_altitude_km": 125.0,
                "seed_inclination_deg": 1.5,
                "propagation_days": propagation_horizon_s / 86400.0,
                "gravity_model": "GRGM1200B",
                "gravity_degree": args.gravity_degree,
                "earth_third_body": True,
                "sun_third_body": True,
                "integration_success": trajectory.integration_success,
                "impacted": trajectory.impacted,
                "first_sampled_impact_time_days": (
                    first_sampled_impact_time_s / 86400.0
                    if math.isfinite(first_sampled_impact_time_s)
                    else "no_sampled_impact"
                ),
                "minimum_hub_altitude_km": trajectory.minimum_altitude_km,
                "maximum_hub_altitude_km": trajectory.maximum_altitude_km,
                "detected_pericenters": len(trajectory.pericenter_times_s),
                "safe_radial_extension_km": safe_extension_km,
                "required_lower_retraction_stroke_km": retraction_stroke_km,
                "partial_retraction_global_clearance_pass": retraction_geometry_pass,
                "exact_published_dare_state": False,
            }
        )

        for site in site_cases:
            print(f"[{spec.orbit_id}/{site.site_id}] evaluating endpoint windows", flush=True)
            opportunities = enumerate_endpoint_opportunities(
                geometry,
                orbit,
                site,
                tether,
                maximum_time_s=service_horizon_s,
            )
            lower = screen_lower_transfers(
                geometry,
                orbit,
                site,
                opportunities,
                maximum_site_distance_km=config.SITE_CORRIDOR_RADIUS_KM,
                flight_times_s=FLIGHT_TIMES_S,
            )
            upper = screen_upper_approaches(geometry, orbit, opportunities)
            inertial_control = plane_control_screen(opportunities, tether)
            moon_fixed_control = plane_control_screen(
                opportunities, tether, use_moon_fixed_normals=True
            )
            best = min(opportunities, key=lambda row: row.lower_tip_site_distance_km)
            dispersion = local_endpoint_dispersion(
                geometry,
                orbit,
                site,
                tether,
                best,
                samples=args.dispersion_samples,
                position_sigma_km=0.1,
                velocity_sigma_m_s=0.1,
                spin_phase_sigma_deg=0.05,
                random_seed=42,
            )
            dispersion_rows.append(
                {
                    "orbit_id": spec.orbit_id,
                    "site_id": site.site_id,
                    **asdict(dispersion),
                    "position_sigma_km": 0.1,
                    "velocity_sigma_m_s": 0.1,
                    "spin_phase_sigma_deg": 0.05,
                }
            )

            lower_by_id = {row.opportunity_id: row for row in lower}
            upper_by_id = {row.opportunity_id: row for row in upper}
            for opportunity in opportunities:
                lower_screen = lower_by_id.get(opportunity.opportunity_id)
                upper_screen = upper_by_id[opportunity.opportunity_id]
                opportunity_rows.append(
                    {
                        "orbit_id": spec.orbit_id,
                        "site_id": site.site_id,
                        "opportunity_id": opportunity.opportunity_id,
                        "time_days": opportunity.time_s / 86400.0,
                        "hub_altitude_km": opportunity.hub_altitude_km,
                        "hub_latitude_deg": opportunity.hub_latitude_deg,
                        "hub_longitude_deg": opportunity.hub_longitude_deg,
                        "hub_site_distance_km": opportunity.hub_site_distance_km,
                        "lower_tip_altitude_km": opportunity.lower_tip_altitude_km,
                        "lower_tip_latitude_deg": opportunity.lower_tip_latitude_deg,
                        "lower_tip_longitude_deg": opportunity.lower_tip_longitude_deg,
                        "lower_tip_site_distance_km": opportunity.lower_tip_site_distance_km,
                        "lower_tip_relative_speed_m_s": opportunity.lower_tip_relative_speed_m_s,
                        "lower_transfer_evaluated": lower_screen is not None,
                        "lower_bidirectional_delta_v_m_s": (
                            lower_screen.bidirectional_delta_v_m_s
                            if lower_screen is not None
                            else "not_evaluated_outside_250km"
                        ),
                        "upper_unbound_tip_state": upper_screen.unbound_tip_state,
                        "upper_lunar_v_infinity_km_s": upper_screen.lunar_v_infinity_km_s,
                        "upper_earth_arrival_line_angle_deg": upper_screen.earth_arrival_line_angle_deg,
                        "upper_transfer_verified": upper_screen.transfer_verified,
                        "clean_miss_verified": upper_screen.clean_miss_verified,
                    }
                )
            for row in lower:
                lower_rows.append(
                    {
                        "orbit_id": spec.orbit_id,
                        "site_id": site.site_id,
                        "opportunity_id": row.opportunity_id,
                        "time_days": row.time_s / 86400.0,
                        "site_distance_km": row.site_distance_km,
                        "release_feasible": row.release.feasible,
                        "release_flight_time_s": row.release.flight_time_s,
                        "release_delta_v_m_s": row.release.total_delta_v_m_s,
                        "release_minimum_altitude_km": row.release.minimum_altitude_km,
                        "capture_feasible": row.capture.feasible,
                        "capture_flight_time_s": row.capture.flight_time_s,
                        "capture_delta_v_m_s": row.capture.total_delta_v_m_s,
                        "capture_minimum_altitude_km": row.capture.minimum_altitude_km,
                        "bidirectional_delta_v_m_s": row.bidirectional_delta_v_m_s,
                        **{
                            f"qualifies_{int(cap)}m_s": row.qualifies(cap)
                            for cap in LOWER_DV_CAPS_M_S
                        },
                    }
                )
            for row in upper:
                direction = row.incoming_asymptote_j2000
                upper_rows.append(
                    {
                        "orbit_id": spec.orbit_id,
                        "site_id": site.site_id,
                        "opportunity_id": row.opportunity_id,
                        "time_days": row.time_s / 86400.0,
                        "unbound_tip_state": row.unbound_tip_state,
                        "lunar_v_infinity_km_s": row.lunar_v_infinity_km_s,
                        "incoming_asymptote_x": direction[0] if direction is not None else "",
                        "incoming_asymptote_y": direction[1] if direction is not None else "",
                        "incoming_asymptote_z": direction[2] if direction is not None else "",
                        "earth_arrival_line_angle_deg": row.earth_arrival_line_angle_deg,
                        "transfer_verified": row.transfer_verified,
                        "clean_miss_verified": row.clean_miss_verified,
                    }
                )
            for frame, summary in (
                ("J2000_inertial", inertial_control),
                ("MOON_ME_body_fixed", moon_fixed_control),
            ):
                attitude_rows.append(
                    {
                        "orbit_id": spec.orbit_id,
                        "site_id": site.site_id,
                        "normal_frame": frame,
                        "sample_count": summary.sample_count,
                        "rotor_angular_momentum_n_m_s": summary.rotor_angular_momentum_n_m_s,
                        "rotor_spin_energy_gj": summary.rotor_spin_energy_gj,
                        "maximum_plane_step_deg": summary.maximum_plane_step_deg,
                        "p95_plane_step_deg": summary.p95_plane_step_deg,
                        "maximum_average_torque_n_m": summary.maximum_average_torque_n_m,
                        "p95_average_torque_n_m": summary.p95_average_torque_n_m,
                        "accumulated_scalar_angular_impulse_n_m_s": summary.accumulated_scalar_angular_impulse_n_m_s,
                        "ideal_spin_energy_change_gj": summary.ideal_spin_energy_change_gj,
                        "natural_torque_credited": False,
                        "actuator_sized": False,
                    }
                )

            schedules_for_report: list[dict[str, object]] = []
            for cap in LOWER_DV_CAPS_M_S:
                windows = build_service_windows(
                    opportunities,
                    lower,
                    upper,
                    lower_delta_v_cap_m_s=cap,
                )
                for sequence in (
                    UNILATERAL_THREE_EVENT_SEQUENCE,
                    MATCHED_40T_TEN_EVENT_SEQUENCE,
                ):
                    schedule = schedule_repeating_sequence(
                        windows,
                        sequence,
                        horizon_s=service_horizon_s,
                        minimum_event_separation_s=0.0,
                    )
                    schedule_row = {
                        "orbit_id": spec.orbit_id,
                        "site_id": site.site_id,
                        "lower_delta_v_cap_m_s": cap,
                        "sequence_id": sequence.sequence_id,
                        "event_count_per_cycle": len(sequence.event_types),
                        "operations_days": args.operations_days,
                        "valid_service_horizon_days": service_horizon_s / 86400.0,
                        "complete_cycles": schedule.complete_cycles,
                        "incomplete_cycle_events": schedule.incomplete_cycle_events,
                        "scheduled_events": len(schedule.scheduled_events),
                        "maximum_interevent_gap_days": schedule.maximum_interevent_gap_s / 86400.0,
                        "uses_conditional_upper_evidence": schedule.uses_conditional_upper_evidence,
                        "promotion_pass": schedule.promotion_pass,
                    }
                    schedule_rows.append(schedule_row)
                    schedules_for_report.append(schedule_row)
                    for event in schedule.scheduled_events:
                        scheduled_event_rows.append(
                            {
                                "orbit_id": spec.orbit_id,
                                "site_id": site.site_id,
                                "lower_delta_v_cap_m_s": cap,
                                "sequence_id": sequence.sequence_id,
                                "cycle_index": event.cycle_index,
                                "sequence_index": event.sequence_index,
                                "event_type": event.event_type,
                                "opportunity_id": event.opportunity_id,
                                "time_days": event.time_s / 86400.0,
                                "conditional": event.conditional,
                            }
                        )

            distances = [row.lower_tip_site_distance_km for row in opportunities]
            lower_dvs = [
                row.bidirectional_delta_v_m_s
                for row in lower
                if row.release.feasible and row.capture.feasible
            ]
            vinfs = [row.lunar_v_infinity_km_s for row in upper if row.unbound_tip_state]
            angles = [
                row.earth_arrival_line_angle_deg
                for row in upper
                if math.isfinite(row.earth_arrival_line_angle_deg)
            ]
            report_cases.append(
                {
                    "orbit_id": spec.orbit_id,
                    "site_id": site.site_id,
                    "role": spec.role,
                    "opportunities": len(opportunities),
                    "distance_stats": _statistics(distances),
                    "within_25_km": sum(value <= 25.0 for value in distances),
                    "within_50_km": sum(value <= 50.0 for value in distances),
                    "within_100_km": sum(value <= 100.0 for value in distances),
                    "within_250_km": sum(value <= 250.0 for value in distances),
                    "lower_dv_stats": _statistics(lower_dvs),
                    "lower_counts": {
                        int(cap): sum(row.qualifies(cap) for row in lower)
                        for cap in LOWER_DV_CAPS_M_S
                    },
                    "vinf_stats": _statistics(vinfs),
                    "earth_angle_stats": _statistics(angles),
                    "inertial_control": inertial_control,
                    "moon_fixed_control": moon_fixed_control,
                    "dispersion": dispersion,
                    "schedules": schedules_for_report,
                }
            )

    outputs = {
        "orbit": results / "dare_serviceability_orbits.csv",
        "opportunities": results / "dare_serviceability_opportunities.csv",
        "lower": results / "dare_serviceability_lower_transfers.csv",
        "upper": results / "dare_serviceability_upper_approaches.csv",
        "attitude": results / "dare_serviceability_attitude_control.csv",
        "schedule": results / "dare_serviceability_schedules.csv",
        "events": results / "dare_serviceability_scheduled_events.csv",
        "dispersion": results / "dare_serviceability_local_dispersion.csv",
    }
    for key, rows in (
        ("orbit", orbit_rows),
        ("opportunities", opportunity_rows),
        ("lower", lower_rows),
        ("upper", upper_rows),
        ("attitude", attitude_rows),
        ("schedule", schedule_rows),
        ("events", scheduled_event_rows),
        ("dispersion", dispersion_rows),
    ):
        write_csv(outputs[key], rows)

    report_lines = [
        "# DARE-like 3-D orbit/site/tether serviceability screen",
        "",
        "> **Decision boundary:** The hub propagation uses GRGM1200B/DE440, lower-port rows use rigid-tip impulsive Lambert transfers, upper-port rows are lunar incoming-asymptote diagnostics, and plane-control rows are kinematic rigid-rotor bounds. No row is a flexible capture, Earth-to-Moon transfer, terrain, or clean-miss proof.",
        "",
        "## Outcome",
        "",
        "This run replaces the every-perilune availability assumption with an explicit calendar of rigid upper/lower endpoint states. Lower events receive solved screening credit only when both directions clear the spherical terminal-altitude floor and meet the selected delta-v cap. Upper events remain conditional because an unbound lunar tip state and Earth-line angle do not close a finite Earth-to-Moon transfer or collision-safe miss corridor.",
        "",
        "The DARE publication describes a 50 x 125 km, 0-3 degree frozen family with far-side perilune bounded near 180 +/- 20 degrees, but it does not provide a complete epoch-tagged Cartesian state for direct reproduction. This run therefore tests an explicitly constructed 1.5 degree, 180 degree seed rather than claiming exact reproduction.",
        "",
        "## Force model and reusable fixtures",
        "",
        f"- Epoch: `{args.epoch}`.",
        f"- Propagation: {propagation_horizon_s / 86400.0:.2f} days, GRGM1200B degree/order {args.gravity_degree}, DE440 Earth/Sun and lunar orientation.",
        f"- Operational calendar: first {args.operations_days:.2f} days.",
        f"- Safety interval: {args.safety_months:.2f} lunar months using the partially retracted radial extent recomputed from propagated minimum hub altitude.",
        "- Orbit ephemerides and surface sites are independent fixtures. The same runner includes a 20-degree-offset far-side site and, unless disabled, an equal-energy near-side longitude control.",
        f"- Rotor inertia: {inertia_assumptions['moment_of_inertia_kg_m2']:.3e} kg m2, obtained by scaling the point-end/uniform-arm 166.49 t structural proxy to the 190.04 t capture-adjusted rotor. This is not a flexible structural model.",
        "",
        "## Orbit safety",
        "",
        "| Orbit | Role | Min/max hub altitude | First sampled impact | Pericenters | Partial-retraction stroke | Configured safety-interval geometry gate |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in orbit_rows:
        report_lines.append(
            f"| {row['orbit_id']} | {row['role']} | {row['minimum_hub_altitude_km']:.2f} / {row['maximum_hub_altitude_km']:.2f} km | {row['first_sampled_impact_time_days']} d | {row['detected_pericenters']} | {row['required_lower_retraction_stroke_km']:.2f} km | {row['partial_retraction_global_clearance_pass']} |"
        )
    report_lines.extend(
        [
            "",
            "This is a global reference-sphere/terrain-envelope gate. It does not include a local DEM, flexible tether excursion, reel jam, or initial-state propagation dispersion.",
            "",
            "## Site access and terminal transfers",
            "",
            "| Orbit / site | Events | within 25/50/100/250 km | Lower bidirectional delta-v min/P50/P95 | Qualified at 100/250/500/750 m/s | Upper vinf P50/P95 | Earth-line angle P50/P95 |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in report_cases:
        _dmin, dp50, dp95, _dmax = row["distance_stats"]
        dvmin, dvp50, dvp95, _dvmax = row["lower_dv_stats"]
        _vmin, vp50, vp95, _vmax = row["vinf_stats"]
        _amin, ap50, ap95, _amax = row["earth_angle_stats"]
        counts = row["lower_counts"]
        report_lines.append(
            f"| {row['orbit_id']} / {row['site_id']} | {row['opportunities']} | {row['within_25_km']} / {row['within_50_km']} / {row['within_100_km']} / {row['within_250_km']} | {_finite(dvmin)} / {_finite(dvp50)} / {_finite(dvp95)} m/s | {counts[100]} / {counts[250]} / {counts[500]} / {counts[750]} | {_finite(vp50)} / {_finite(vp95)} km/s | {_finite(ap50)} / {_finite(ap95)} deg |"
        )
    report_lines.extend(
        [
            "",
            "The Earth-line angle is diagnostic only. A large angle is not an automatic rejection and a small angle is not a transfer solution; the arrival B-plane, finite corrections, navigation covariance, and clean-miss corridor remain open.",
            "",
            "## Plane-following control bound",
            "",
            "| Orbit / site | Frame | Max/P95 plane step | Max/P95 average torque | Ideal spin-energy change |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for row in attitude_rows:
        report_lines.append(
            f"| {row['orbit_id']} / {row['site_id']} | {row['normal_frame']} | {row['maximum_plane_step_deg']:.6f} / {row['p95_plane_step_deg']:.6f} deg | {row['maximum_average_torque_n_m']:.3e} / {row['p95_average_torque_n_m']:.3e} N m | {row['ideal_spin_energy_change_gj']:.1f} GJ |"
        )
    report_lines.extend(
        [
            "",
            "The zero ideal spin-energy change is the important conceptual result: changing the angular-momentum direction does not require spinning the rotor down and back up. The reported torque is the full sampled normal-following requirement before natural gravity-gradient torque is credited, and it is not yet an actuator mass or power design.",
            "",
            "## Calendar-aware schedules",
            "",
            "| Orbit / site | Valid horizon | Lower cap | Sequence | Complete cycles | Events/cycle | Max event gap | Conditional upper evidence | Promoted |",
            "|---|---:|---:|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in schedule_rows:
        report_lines.append(
            f"| {row['orbit_id']} / {row['site_id']} | {row['valid_service_horizon_days']:.2f} d | {row['lower_delta_v_cap_m_s']:.0f} m/s | {row['sequence_id']} | {row['complete_cycles']} | {row['event_count_per_cycle']} | {row['maximum_interevent_gap_days']:.2f} d | {row['uses_conditional_upper_evidence']} | {row['promotion_pass']} |"
        )
    report_lines.extend(
        [
            "",
            "Every scheduled event occupies a distinct propagated perilune opportunity before any sampled impact. The matched 40 t exchange uses one upper capture, four 10 t lower deliveries, four 10 t lower pickups, and one upper throw. The unilateral case uses one upper capture and two lower pickups. No schedule receives simultaneous-event credit.",
            "",
            "## Local event dispersion",
            "",
            f"The best geometric opportunity for each orbit/site pair was dispersed {args.dispersion_samples} times using 0.1 km one-sigma position, 0.1 m/s one-sigma velocity, and 0.05 degree one-sigma spin phase. These rows test endpoint sensitivity and random-seed reproducibility only; they do not receive long-horizon initial-state propagation credit.",
            "",
            "## Falsification and next gates",
            "",
            "- Stop treating the constructed seed as the DARE orbit if a recovered paper/design state fails GRGM1200B/DE440 degree and epoch sweeps, or if no locally corrected state reproduces the reported bounded far-side perilune family.",
            "- Reject a fixed surface site at a chosen vehicle budget when the propagated calendar cannot supply the required independent lower events with charged P95 correction propellant.",
            "- Do not promote matched cycles until a common Earth-interface multiple-shooting solve verifies the upper arrival/throw states and collision-safe clean misses.",
            "- Replace the rigid plane-following torque bound with a distributed flexible model including natural gravity-gradient torque, capture impulse, reel motion, actuator saturation, and momentum dumping.",
            "- Replace the local event dispersion with propagated initial-state, navigation, launch, and capture Monte Carlo plus missed-shot terrain footprints.",
            "- Compare the far-side seed, near-side equal-energy control, offset sites, and future orbit fixtures on identical event, propellant, safety, and evidence boundaries.",
        ]
    )
    report_path = results / "dare_serviceability_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    manifest_path = results / "dare_serviceability_manifest.json"
    metadata = reproducibility_metadata(
        REPO_ROOT,
        external_data_files=geometry.kernel_paths,
    )
    manifest = {
        "model": "reusable lunar orbit/site/tether serviceability screen",
        "evidence_boundary": {
            "hub_orbit": "GRGM1200B/DE440 propagation of constructed seeds",
            "lower_port": "rigid endpoint plus spherical-Moon impulsive Lambert screen",
            "upper_port": "lunar two-body incoming-asymptote diagnostic only",
            "attitude": "rigid-rotor plane-following angular-impulse bound",
            "schedule": "one event per propagated opportunity; upper events conditional",
            "dispersion": "local event state only; not propagated covariance",
        },
        "assumptions": {
            "epoch": args.epoch,
            "operations_days": args.operations_days,
            "safety_months": args.safety_months,
            "gravity_degree": args.gravity_degree,
            "sample_step_s": args.sample_step_s,
            "lower_delta_v_caps_m_s": LOWER_DV_CAPS_M_S,
            "lower_transfer_flight_times_s": FLIGHT_TIMES_S.tolist(),
            "dispersion_samples": args.dispersion_samples,
            "dispersion_position_sigma_km": 0.1,
            "dispersion_velocity_sigma_m_s": 0.1,
            "dispersion_spin_phase_sigma_deg": 0.05,
            "tether": asdict(tether),
            "rotor_inertia_proxy": inertia_assumptions,
        },
        "orbit_cases": [asdict(row) for row in cases],
        "files": {
            str(path.relative_to(REPO_ROOT)): sha256_file(path)
            for path in (*outputs.values(), report_path)
        },
        "reproducibility": metadata,
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(report_path.relative_to(REPO_ROOT))
    print(manifest_path.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
