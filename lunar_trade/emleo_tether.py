"""Conditional EMLEO trade screen for a lunar momentum-exchange tether.

The screen deliberately stops short of claiming an operational orbit.  It
couples two-body capture and terminal-interface mechanics to an auditable
Earth-origin-mass-to-LEO ledger.  Same-site repeat access, perturbed-orbit
control, flexible tether loads, and failure disposal remain hard promotion
gates supplied by the higher-fidelity tools in this repository.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable

from . import config
from .physics import orbital_period_seconds, tli_interface, vis_viva_speed_km_s


SECONDS_PER_YEAR = 365.25 * 86400.0


@dataclass(frozen=True)
class StationkeepingCase:
    """Propulsion provenance and planning-level performance assumptions."""

    name: str
    isp_s: float
    earth_propellant_fraction: float
    installed_earth_hardware_t: float
    hardware_replacement_fraction_per_year: float
    technology_status: str

    def validate(self) -> None:
        if not self.name:
            raise ValueError("Stationkeeping case requires a name")
        if self.isp_s <= 0.0 or self.installed_earth_hardware_t < 0.0:
            raise ValueError("Stationkeeping performance and hardware are invalid")
        if not 0.0 <= self.earth_propellant_fraction <= 1.0:
            raise ValueError("Earth propellant fraction must be in [0, 1]")
        if not 0.0 <= self.hardware_replacement_fraction_per_year <= 1.0:
            raise ValueError("Hardware replacement fraction must be in [0, 1]")


IMPORTED_XENON_EP = StationkeepingCase(
    name="imported_xenon_ep",
    isp_s=2_000.0,
    earth_propellant_fraction=1.0,
    installed_earth_hardware_t=15.0,
    hardware_replacement_fraction_per_year=0.05,
    technology_status="planning proxy; thrust-time and life unverified",
)

LUNAR_OXYGEN_EP = StationkeepingCase(
    name="lunar_oxygen_ep",
    isp_s=1_500.0,
    earth_propellant_fraction=0.0,
    installed_earth_hardware_t=20.0,
    hardware_replacement_fraction_per_year=0.05,
    technology_status=(
        "research branch; oxygen efficiency, erosion, cathode, and life unverified"
    ),
)


@dataclass(frozen=True)
class TetherEMLEOAssumptions:
    """Exposed assumptions for the conditional subsystem lifecycle ledger."""

    useful_surface_throughput_t_per_year: float = 500.0
    payload_t_per_event: float = 15.0
    lifecycle_years: float = 10.0
    incoming_vinf_km_s: float = 0.8
    tli_dv_m_s: float = 3_130.0
    transfer_isp_s: float = 450.0
    tli_stage_dry_mass_per_propellant_mass: float = 0.08
    capture_stage_dry_mass_per_propellant_mass: float = 0.10
    terminal_isp_s: float = 450.0
    terminal_earth_propellant_fraction: float = 1.0 / 7.0
    terminal_kit_fraction_of_payload: float = 0.05
    terminal_target_altitude_km: float = 1.0
    residual_horizontal_tip_speed_m_s: float = 55.0
    maximum_tether_arm_km: float = config.MAX_OPERATIONAL_TETHER_ARM_KM
    maximum_tip_speed_km_s: float = 3.0
    maximum_tip_acceleration_m_s2: float = 50.0
    stowed_radial_extent_km: float = config.DEFAULT_STOWED_RADIAL_EXTENT_KM

    # Hoyt's first-order 2.5 t/200 km Lunavator scales to 70.59 t of
    # Earth-supplied cable and 90 t of central facility at a 15 t event.  The
    # length*tip-speed^2 rule below is only a structural-mass planning proxy.
    reference_arm_km: float = 200.0
    reference_tip_speed_km_s: float = 1.645
    reference_cable_earth_mass_t: float = 70.59
    central_facility_earth_mass_t: float = 90.0
    lunar_counterbalance_t: float = 90.0
    surface_receiver_earth_mass_t: float = 20.0
    tether_hardware_replacement_fraction_per_year: float = 0.02

    def validate(self) -> None:
        positive = (
            self.useful_surface_throughput_t_per_year,
            self.payload_t_per_event,
            self.lifecycle_years,
            self.incoming_vinf_km_s,
            self.tli_dv_m_s,
            self.transfer_isp_s,
            self.terminal_isp_s,
            self.maximum_tether_arm_km,
            self.maximum_tip_speed_km_s,
            self.maximum_tip_acceleration_m_s2,
            self.reference_arm_km,
            self.reference_tip_speed_km_s,
            self.reference_cable_earth_mass_t,
            self.central_facility_earth_mass_t,
        )
        if any(value <= 0.0 for value in positive):
            raise ValueError("Positive EMLEO assumptions must exceed zero")
        fractions = (
            self.tli_stage_dry_mass_per_propellant_mass,
            self.capture_stage_dry_mass_per_propellant_mass,
            self.terminal_earth_propellant_fraction,
            self.terminal_kit_fraction_of_payload,
            self.tether_hardware_replacement_fraction_per_year,
        )
        if any(not 0.0 <= value <= 1.0 for value in fractions):
            raise ValueError("Mass and replacement fractions must be in [0, 1]")
        if self.terminal_target_altitude_km < 0.0:
            raise ValueError("Terminal target altitude cannot be negative")
        if self.residual_horizontal_tip_speed_m_s < 0.0:
            raise ValueError("Residual horizontal speed cannot be negative")
        if self.stowed_radial_extent_km < 0.0:
            raise ValueError("Stowed radial extent cannot be negative")
        if self.lunar_counterbalance_t < 0.0 or self.surface_receiver_earth_mass_t < 0.0:
            raise ValueError("Counterbalance and receiver masses cannot be negative")


@dataclass(frozen=True)
class TetherEMLEORow:
    candidate_id: str
    tether_arm_km: float
    nominal_tip_altitude_km: float
    hub_perilune_altitude_km: float
    hub_apolune_altitude_km: float
    orbit_period_hours: float
    theoretical_perilune_passes_per_year: float
    required_events_per_year: float
    theoretical_cadence_margin: float
    incoming_vinf_km_s: float
    capture_dv_m_s: float
    tip_spin_speed_km_s: float
    tip_acceleration_m_s2: float
    terminal_dv_m_s: float
    terminal_dv_basis: str
    stationkeeping_case: str
    stationkeeping_technology_status: str
    assumed_stationkeeping_dv_m_s_per_year: float
    stationkeeping_propellant_t_per_year: float
    earth_stationkeeping_propellant_t_per_year: float
    lunar_stationkeeping_propellant_t_per_year: float
    cable_earth_mass_t: float
    orbital_earth_hardware_t: float
    lunar_counterbalance_t: float
    emleo_per_t_delivered_to_hub: float
    initial_emleo_t: float
    annual_inbound_delivery_emleo_t: float
    annual_terminal_emleo_t: float
    annual_stationkeeping_emleo_t: float
    annual_replacement_emleo_t: float
    recurring_emleo_t_per_year: float
    lifecycle_emleo_t: float
    lifecycle_emleo_per_surface_t: float
    annual_lunar_terminal_propellant_t: float
    annual_lunar_propellant_demand_t: float
    analytic_geometry_pass: bool
    theoretical_cadence_pass: bool
    solved_exchanges_under_500_per_lunar_month: int | None
    solved_annual_capacity_t: float | None
    service_cadence_pass: bool
    service_cadence_basis: str
    retracted_global_clearance_pass: bool
    same_site_access_status: str
    orbit_control_status: str
    local_deployed_clearance_status: str
    flexible_tether_status: str
    oxygen_capacity_status: str
    promotion_status: str
    conditional_pareto: bool = False


def _stage_preburn_mass(
    delivered_mass_t: float,
    delta_v_m_s: float,
    isp_s: float,
    dry_mass_per_propellant_mass: float,
) -> float:
    """Return preburn mass including a dry-mass-coupled ideal stage."""

    if delivered_mass_t < 0.0 or delta_v_m_s < 0.0:
        raise ValueError("Stage mass and delta-v cannot be negative")
    ratio = math.exp(delta_v_m_s / (config.STANDARD_GRAVITY_M_S2 * isp_s)) - 1.0
    denominator = 1.0 - ratio * dry_mass_per_propellant_mass
    if denominator <= 0.0:
        raise ValueError("Stage dry-mass feedback does not converge")
    propellant_t = ratio * delivered_mass_t / denominator
    return delivered_mass_t + propellant_t * (1.0 + dry_mass_per_propellant_mass)


def emleo_per_tonne_to_hub(
    capture_dv_m_s: float,
    assumptions: TetherEMLEOAssumptions | None = None,
) -> float:
    """Earth-origin tonnes in reference LEO per tonne delivered to the hub."""

    assumptions = assumptions or TetherEMLEOAssumptions()
    assumptions.validate()
    captured_t = _stage_preburn_mass(
        1.0,
        capture_dv_m_s,
        assumptions.transfer_isp_s,
        assumptions.capture_stage_dry_mass_per_propellant_mass,
    )
    return _stage_preburn_mass(
        captured_t,
        assumptions.tli_dv_m_s,
        assumptions.transfer_isp_s,
        assumptions.tli_stage_dry_mass_per_propellant_mass,
    )


def _surface_rotation_speed_km_s(latitude_deg: float = config.KAT_LAT_DEG) -> float:
    angular_rate = 2.0 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)
    return angular_rate * config.MOON_RADIUS_KM * math.cos(math.radians(latitude_deg))


def _terminal_delta_v_m_s(
    tip_altitude_km: float, assumptions: TetherEMLEOAssumptions
) -> float:
    if tip_altitude_km <= assumptions.terminal_target_altitude_km:
        return math.inf
    tip_radius = config.MOON_RADIUS_KM + tip_altitude_km
    target_radius = config.MOON_RADIUS_KM + assumptions.terminal_target_altitude_km
    fall_speed_km_s = math.sqrt(
        2.0
        * config.MOON_MU_KM3_S2
        * (1.0 / target_radius - 1.0 / tip_radius)
    )
    return math.hypot(
        1_000.0 * fall_speed_km_s,
        assumptions.residual_horizontal_tip_speed_m_s,
    )


def evaluate_tether_emleo_candidate(
    tether_arm_km: float,
    nominal_tip_altitude_km: float,
    hub_apolune_altitude_km: float,
    stationkeeping_dv_m_s_per_year: float,
    stationkeeping: StationkeepingCase = IMPORTED_XENON_EP,
    assumptions: TetherEMLEOAssumptions | None = None,
    *,
    terminal_dv_m_s_override: float | None = None,
    solved_exchanges_under_500_per_lunar_month: int | None = None,
    source_candidate_id: str | None = None,
) -> TetherEMLEORow:
    """Evaluate one conditional orbit, arm, and stationkeeping combination."""

    assumptions = assumptions or TetherEMLEOAssumptions()
    assumptions.validate()
    stationkeeping.validate()
    if tether_arm_km <= 0.0 or nominal_tip_altitude_km < 0.0:
        raise ValueError("Tether arm must be positive and tip altitude nonnegative")
    if stationkeeping_dv_m_s_per_year < 0.0:
        raise ValueError("Stationkeeping delta-v cannot be negative")
    if terminal_dv_m_s_override is not None and terminal_dv_m_s_override < 0.0:
        raise ValueError("Terminal delta-v override cannot be negative")
    if (
        solved_exchanges_under_500_per_lunar_month is not None
        and solved_exchanges_under_500_per_lunar_month < 0
    ):
        raise ValueError("Solved exchange count cannot be negative")

    perilune_altitude_km = tether_arm_km + nominal_tip_altitude_km
    if hub_apolune_altitude_km <= perilune_altitude_km:
        raise ValueError("Apolune altitude must exceed perilune altitude")
    rp = config.MOON_RADIUS_KM + perilune_altitude_km
    ra = config.MOON_RADIUS_KM + hub_apolune_altitude_km
    semi_major_axis_km = 0.5 * (rp + ra)
    period_s = orbital_period_seconds(semi_major_axis_km)
    hub_perilune_speed_km_s = vis_viva_speed_km_s(rp, semi_major_axis_km)
    desired_tip_inertial_speed_km_s = (
        _surface_rotation_speed_km_s()
        + assumptions.residual_horizontal_tip_speed_m_s / 1_000.0
    )
    tip_spin_speed_km_s = max(
        0.0, hub_perilune_speed_km_s - desired_tip_inertial_speed_km_s
    )
    tip_acceleration_m_s2 = 1_000.0 * tip_spin_speed_km_s**2 / tether_arm_km
    analytic_terminal_dv_m_s = _terminal_delta_v_m_s(
        nominal_tip_altitude_km, assumptions
    )
    terminal_dv_m_s = (
        analytic_terminal_dv_m_s
        if terminal_dv_m_s_override is None
        else terminal_dv_m_s_override
    )
    terminal_dv_basis = (
        "analytic_vertical_fall"
        if terminal_dv_m_s_override is None
        else "solved_same_site_service_p95"
    )
    capture_dv_m_s = tli_interface(rp, ra).one_way_dv_m_s_by_vinf[
        assumptions.incoming_vinf_km_s
    ]
    delivery_multiplier = emleo_per_tonne_to_hub(capture_dv_m_s, assumptions)

    cable_mass_t = (
        assumptions.reference_cable_earth_mass_t
        * tether_arm_km
        / assumptions.reference_arm_km
        * (tip_spin_speed_km_s / assumptions.reference_tip_speed_km_s) ** 2
    )
    tether_hardware_t = assumptions.central_facility_earth_mass_t + cable_mass_t
    orbital_earth_hardware_t = (
        tether_hardware_t + stationkeeping.installed_earth_hardware_t
    )
    moving_orbital_mass_t = (
        orbital_earth_hardware_t + assumptions.lunar_counterbalance_t
    )
    stationkeeping_propellant_t = moving_orbital_mass_t * (
        math.exp(
            stationkeeping_dv_m_s_per_year
            / (config.STANDARD_GRAVITY_M_S2 * stationkeeping.isp_s)
        )
        - 1.0
    )
    earth_stationkeeping_t = (
        stationkeeping_propellant_t * stationkeeping.earth_propellant_fraction
    )
    lunar_stationkeeping_t = stationkeeping_propellant_t - earth_stationkeeping_t

    events_per_year = (
        assumptions.useful_surface_throughput_t_per_year
        / assumptions.payload_t_per_event
    )
    theoretical_passes_per_year = SECONDS_PER_YEAR / period_s
    terminal_propellant_t = assumptions.useful_surface_throughput_t_per_year * (
        math.exp(
            terminal_dv_m_s
            / (config.STANDARD_GRAVITY_M_S2 * assumptions.terminal_isp_s)
        )
        - 1.0
    )
    earth_terminal_propellant_t = (
        terminal_propellant_t * assumptions.terminal_earth_propellant_fraction
    )
    lunar_terminal_propellant_t = terminal_propellant_t - earth_terminal_propellant_t
    terminal_kit_t = (
        assumptions.useful_surface_throughput_t_per_year
        * assumptions.terminal_kit_fraction_of_payload
    )

    receiver_terminal_propellant_t = assumptions.surface_receiver_earth_mass_t * (
        math.exp(
            terminal_dv_m_s
            / (config.STANDARD_GRAVITY_M_S2 * assumptions.terminal_isp_s)
        )
        - 1.0
    )
    initial_emleo_t = delivery_multiplier * (
        orbital_earth_hardware_t
        + assumptions.surface_receiver_earth_mass_t
        + receiver_terminal_propellant_t
    )
    annual_inbound_emleo_t = (
        delivery_multiplier * assumptions.useful_surface_throughput_t_per_year
    )
    annual_terminal_emleo_t = delivery_multiplier * (
        terminal_kit_t + earth_terminal_propellant_t
    )
    annual_stationkeeping_emleo_t = (
        delivery_multiplier * earth_stationkeeping_t
    )
    annual_replacement_hardware_t = (
        tether_hardware_t * assumptions.tether_hardware_replacement_fraction_per_year
        + stationkeeping.installed_earth_hardware_t
        * stationkeeping.hardware_replacement_fraction_per_year
    )
    annual_replacement_emleo_t = (
        delivery_multiplier * annual_replacement_hardware_t
    )
    recurring_emleo_t = (
        annual_inbound_emleo_t
        + annual_terminal_emleo_t
        + annual_stationkeeping_emleo_t
        + annual_replacement_emleo_t
    )
    lifecycle_emleo_t = (
        initial_emleo_t + assumptions.lifecycle_years * recurring_emleo_t
    )

    retracted_clearance_pass = (
        perilune_altitude_km - assumptions.stowed_radial_extent_km
        >= config.LOLA_GLOBAL_MAX_ELEVATION_KM
        + config.PASSIVE_TIP_TERRAIN_MARGIN_KM
    )
    analytic_geometry_pass = (
        tether_arm_km <= assumptions.maximum_tether_arm_km
        and tip_spin_speed_km_s <= assumptions.maximum_tip_speed_km_s
        and tip_acceleration_m_s2 <= assumptions.maximum_tip_acceleration_m_s2
        and math.isfinite(terminal_dv_m_s)
        and hub_apolune_altitude_km <= config.MAX_APOLUNE_ALTITUDE_KM
    )
    cadence_pass = theoretical_passes_per_year + 1e-12 >= events_per_year
    solved_annual_capacity_t = (
        solved_exchanges_under_500_per_lunar_month
        * SECONDS_PER_YEAR
        / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)
        * assumptions.payload_t_per_event
        if solved_exchanges_under_500_per_lunar_month is not None
        else None
    )
    service_cadence_pass = (
        cadence_pass
        if solved_annual_capacity_t is None
        else solved_annual_capacity_t + 1e-12
        >= assumptions.useful_surface_throughput_t_per_year
    )
    service_cadence_basis = (
        "theoretical_perilune_count"
        if solved_annual_capacity_t is None
        else "solved_same_site_sub500_exchange_count"
    )
    oxygen_status = (
        "shared_capacity_required_unverified"
        if stationkeeping.name == LUNAR_OXYGEN_EP.name
        or assumptions.terminal_earth_propellant_fraction < 1.0
        else "not_required"
    )
    promotion_status = (
        "rejected_analytic_geometry"
        if not analytic_geometry_pass
        else "rejected_service_cadence"
        if not service_cadence_pass
        else "rejected_retracted_clearance"
        if not retracted_clearance_pass
        else "conditional_only_high_fidelity_gates_open"
    )
    candidate_id = source_candidate_id or (
        f"arm{tether_arm_km:g}_tip{nominal_tip_altitude_km:g}_"
        f"ha{hub_apolune_altitude_km:g}_{stationkeeping.name}_"
        f"sk{stationkeeping_dv_m_s_per_year:g}"
    )
    if source_candidate_id is not None:
        candidate_id = (
            f"{source_candidate_id}_{stationkeeping.name}_"
            f"sk{stationkeeping_dv_m_s_per_year:g}"
        )
    return TetherEMLEORow(
        candidate_id=candidate_id,
        tether_arm_km=tether_arm_km,
        nominal_tip_altitude_km=nominal_tip_altitude_km,
        hub_perilune_altitude_km=perilune_altitude_km,
        hub_apolune_altitude_km=hub_apolune_altitude_km,
        orbit_period_hours=period_s / 3600.0,
        theoretical_perilune_passes_per_year=theoretical_passes_per_year,
        required_events_per_year=events_per_year,
        theoretical_cadence_margin=(
            theoretical_passes_per_year / events_per_year
            if events_per_year > 0.0
            else math.inf
        ),
        incoming_vinf_km_s=assumptions.incoming_vinf_km_s,
        capture_dv_m_s=capture_dv_m_s,
        tip_spin_speed_km_s=tip_spin_speed_km_s,
        tip_acceleration_m_s2=tip_acceleration_m_s2,
        terminal_dv_m_s=terminal_dv_m_s,
        terminal_dv_basis=terminal_dv_basis,
        stationkeeping_case=stationkeeping.name,
        stationkeeping_technology_status=stationkeeping.technology_status,
        assumed_stationkeeping_dv_m_s_per_year=stationkeeping_dv_m_s_per_year,
        stationkeeping_propellant_t_per_year=stationkeeping_propellant_t,
        earth_stationkeeping_propellant_t_per_year=earth_stationkeeping_t,
        lunar_stationkeeping_propellant_t_per_year=lunar_stationkeeping_t,
        cable_earth_mass_t=cable_mass_t,
        orbital_earth_hardware_t=orbital_earth_hardware_t,
        lunar_counterbalance_t=assumptions.lunar_counterbalance_t,
        emleo_per_t_delivered_to_hub=delivery_multiplier,
        initial_emleo_t=initial_emleo_t,
        annual_inbound_delivery_emleo_t=annual_inbound_emleo_t,
        annual_terminal_emleo_t=annual_terminal_emleo_t,
        annual_stationkeeping_emleo_t=annual_stationkeeping_emleo_t,
        annual_replacement_emleo_t=annual_replacement_emleo_t,
        recurring_emleo_t_per_year=recurring_emleo_t,
        lifecycle_emleo_t=lifecycle_emleo_t,
        lifecycle_emleo_per_surface_t=(
            lifecycle_emleo_t
            / (
                assumptions.lifecycle_years
                * assumptions.useful_surface_throughput_t_per_year
            )
        ),
        annual_lunar_terminal_propellant_t=lunar_terminal_propellant_t,
        annual_lunar_propellant_demand_t=(
            lunar_terminal_propellant_t + lunar_stationkeeping_t
        ),
        analytic_geometry_pass=analytic_geometry_pass,
        theoretical_cadence_pass=cadence_pass,
        solved_exchanges_under_500_per_lunar_month=(
            solved_exchanges_under_500_per_lunar_month
        ),
        solved_annual_capacity_t=solved_annual_capacity_t,
        service_cadence_pass=service_cadence_pass,
        service_cadence_basis=service_cadence_basis,
        retracted_global_clearance_pass=retracted_clearance_pass,
        same_site_access_status="unverified_requires_perturbed_site_event_search",
        orbit_control_status="unverified_requires_solved_finite_thrust_control",
        local_deployed_clearance_status="unverified_requires_local_dem_and_flex_envelope",
        flexible_tether_status="unverified_requires_6dof_structural_solution",
        oxygen_capacity_status=oxygen_status,
        promotion_status=promotion_status,
    )


def conditional_pareto_frontier(
    rows: Iterable[TetherEMLEORow],
) -> tuple[TetherEMLEORow, ...]:
    """Mark a conditional frontier without overriding the open hard gates."""

    candidates = [
        row
        for row in rows
        if row.analytic_geometry_pass
        and row.service_cadence_pass
        and row.retracted_global_clearance_pass
    ]
    frontier: list[TetherEMLEORow] = []
    for row in candidates:
        row_metrics = (
            row.initial_emleo_t,
            row.recurring_emleo_t_per_year,
            row.terminal_dv_m_s,
            -row.theoretical_perilune_passes_per_year,
        )
        dominated = False
        for other in candidates:
            if other.candidate_id == row.candidate_id:
                continue
            other_metrics = (
                other.initial_emleo_t,
                other.recurring_emleo_t_per_year,
                other.terminal_dv_m_s,
                -other.theoretical_perilune_passes_per_year,
            )
            if all(a <= b + 1e-12 for a, b in zip(other_metrics, row_metrics)) and any(
                a < b - 1e-12 for a, b in zip(other_metrics, row_metrics)
            ):
                dominated = True
                break
        if not dominated:
            frontier.append(row)
    frontier_ids = {row.candidate_id for row in frontier}
    return tuple(
        TetherEMLEORow(
            **{
                **row.__dict__,
                "conditional_pareto": row.candidate_id in frontier_ids,
            }
        )
        for row in rows
    )
