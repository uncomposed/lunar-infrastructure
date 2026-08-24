"""Analytic screens for asymmetric DARE tether ports and shuttle operations.

The port geometry and signed traffic ledger are physics calculations.  The
coupled ballast, reel, power, thermal, and schedule closure below is a declared
parametric architecture screen: its component-specific masses are assumptions,
not qualified hardware estimates.  This module does not claim that the
published DARE orbit has been reproduced, that an Earth-Moon transfer asymptote
can meet the port in three dimensions, or that a flexible tether can capture
the shuttle.  Those remain promotion gates.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from . import config
from .physics import orbital_period_seconds, vis_viva_speed_km_s


@dataclass(frozen=True)
class DarePortGeometry:
    incoming_vinf_km_s: float
    hub_perilune_altitude_km: float
    hub_apolune_altitude_km: float
    lower_tip_altitude_km: float
    lower_arm_km: float
    upper_capture_arm_km: float
    total_working_span_km: float
    cable_length_reduction_vs_symmetric_fraction: float
    orbit_period_minutes: float
    spin_period_seconds: float
    hub_perilune_speed_km_s: float
    lower_tip_inertial_speed_km_s: float
    upper_capture_inertial_speed_km_s: float
    lower_tip_acceleration_m_s2: float
    upper_capture_acceleration_m_s2: float
    point_endmass_counterweight_ratio_short_to_long: float
    uniform_cable_balance_ballast_per_linear_density_km: float
    chemical_capture_or_departure_dv_m_s: float
    capture_energy_to_tether_mj_per_kg: float
    surface_delivery_energy_to_tether_mj_per_kg: float
    capture_angular_momentum_to_tether_km2_s: float
    surface_delivery_angular_momentum_to_tether_km2_s: float


@dataclass(frozen=True)
class RescueOrbit:
    dare_period_multiple: int
    period_hours: float
    periselene_altitude_km: float
    apolune_altitude_km: float
    first_pass_rescue_burn_m_s: float
    propellant_fraction_at_450_s: float
    nominal_port_speed_mismatch_on_retry_m_s: float
    two_body_moon_fixed_apsis_drift_deg: float
    two_body_moon_fixed_apsis_drift_km: float
    interpretation: str


@dataclass(frozen=True)
class FourPortSpecificLedger:
    earth_arrival_capture_mj_per_kg: float
    surface_delivery_mj_per_kg: float
    surface_pickup_mj_per_kg: float
    earth_departure_throw_mj_per_kg: float
    energy_residual_mj_per_kg: float
    earth_arrival_capture_km2_s: float
    surface_delivery_km2_s: float
    surface_pickup_km2_s: float
    earth_departure_throw_km2_s: float
    angular_momentum_residual_km2_s: float


@dataclass(frozen=True)
class ModularCycleClosure:
    """One upper capture closed by net lunar-surface pickup at the hub boundary."""

    upper_capture_mass_t: float
    lower_event_handled_mass_limit_t: float
    net_surface_pickup_mass_t: float
    lower_pickup_events_per_upper_capture: int
    surface_pickup_mass_per_event_t: float
    upper_capture_energy_gj: float
    surface_pickup_energy_change_gj: float
    residual_energy_to_remove_gj: float
    upper_capture_angular_momentum_t_km2_s: float
    surface_pickup_angular_momentum_change_t_km2_s: float
    angular_momentum_residual_t_km2_s: float
    one_orbit_reset_power_mw: float
    closure_boundary: str


@dataclass(frozen=True)
class ModularOperationalState:
    sequence: int
    state_id: str
    branch: str
    upper_object_retained_t: float
    upper_dummy_retained_t: float
    maximum_upper_exchange_mass_supported_t: float
    lower_event_mass_t: float
    cumulative_surface_cargo_at_hub_t: float
    cumulative_energy_in_tether_gj: float | None
    cumulative_angular_momentum_t_km2_s: float | None
    balance_action: str
    exit_condition: str


@dataclass(frozen=True)
class UpperBalanceTransition:
    """First-moment consequences of unloaded, loaded, and optional-dummy states."""

    exchange_mass_t: float
    nominal_rotating_mass_excluding_hub_t: float
    missing_exchange_mass_com_offset_km: float
    double_supported_exchange_mass_com_offset_km: float
    maximum_certified_supported_exchange_mass_t: float
    preferred_transition: str
    alternate_balance_actuators: str


@dataclass(frozen=True)
class PartialRetractionRequirement:
    """Geometry-only reel stroke needed for the passive-clearance target."""

    certified_minimum_hub_altitude_km: float
    global_terrain_envelope_km: float
    engineering_margin_km: float
    required_reference_clearance_km: float
    maximum_orientation_independent_extension_km: float
    deployed_lower_arm_km: float
    deployed_upper_arm_km: float
    lower_retraction_stroke_km: float
    upper_retraction_stroke_km: float
    interpretation: str


@dataclass(frozen=True)
class BalanceStrategy:
    """Allocation of quasi-static first-moment correction between two actuators."""

    strategy_id: str
    reel_moment_share_fraction: float
    ballast_travel_limit_km: float
    description: str


@dataclass(frozen=True)
class CoupledTradeAssumptions:
    """Explicit provisional coefficients used only by the architecture screen."""

    ballast_carrier_fraction: float = 0.15
    rail_linear_mass_t_per_km: float = 0.05
    reel_fixed_mass_t: float = 4.0
    reel_mass_per_root_load_t_per_mn: float = 1.25
    reel_mass_per_line_capacity_t_per_km: float = 0.20
    rotating_installation_allowance_fraction: float = 0.15
    energy_conversion_efficiency: float = 0.90
    useful_electric_fraction: float = 0.75
    net_radiator_rejection_w_per_m2: float = 500.0
    radiator_areal_density_kg_per_m2: float = 5.0
    power_conversion_specific_mass_kg_per_kw: float = 5.0
    event_energy_buffer_fraction: float = 0.05
    event_buffer_specific_energy_kwh_per_kg: float = 0.10
    fixed_power_system_mass_t: float = 5.0
    events_per_usable_pass: int = 1
    capture_peak_to_average_force: float = 2.0


@dataclass(frozen=True)
class BalanceMassClosure:
    """Converged preliminary rotating-mass closure for one balance strategy."""

    strategy_id: str
    reel_moment_share_fraction: float
    ballast_travel_limit_km: float
    maximum_raw_first_moment_t_km: float
    static_loaded_trim_ballast_t: float
    incremental_mobile_ballast_t: float
    ballast_carrier_mass_t: float
    ballast_support_fiber_mass_t: float
    carriage_rail_mass_t: float
    reel_and_brake_mass_t: float
    rotating_installation_allowance_t: float
    added_rotating_capital_mass_t: float
    equivalent_balance_node_shift_km: float
    differential_line_travel_km: float
    partial_safety_retraction_stroke_km: float
    design_root_load_screen_mn: float
    resident_rotating_capital_mass_t: float
    loaded_reference_rotating_mass_t: float
    convergence_iterations: int
    interpretation: str


@dataclass(frozen=True)
class BalanceStateEnvelope:
    """Quasi-static balance allocation for one operational or failure state."""

    strategy_id: str
    sequence: int
    state_id: str
    state_class: str
    upper_exchange_mass_t: float
    upper_exchange_position_km: float
    lower_exchange_mass_t: float
    lower_exchange_position_km: float
    raw_first_moment_t_km: float
    state_rotating_mass_t: float
    uncorrected_com_offset_km: float
    reel_correction_t_km: float
    equivalent_balance_node_shift_km: float
    ballast_correction_t_km: float
    commanded_ballast_position_km: float
    corrected_first_moment_residual_t_km: float
    dynamic_boundary: str


@dataclass(frozen=True)
class CoupledArchitectureTrade:
    """Balance, power, thermal, schedule, and mass result for one trade cell."""

    balance_strategy: str
    cadence_label: str
    selected_reset_interval_days: float
    scheduled_capture_interval_days: float
    schedule_limiter: str
    distinct_event_slots_per_cycle: int
    event_slot_utilization_fraction: float
    annual_capture_cycles: float
    annual_upper_capture_mass_t: float
    annual_surface_pickup_mass_t: float
    installed_mechanical_reset_power_mw: float
    actual_average_mechanical_throughput_mw: float
    recovered_electrical_power_mw: float
    useful_electrical_power_mw: float
    rejected_heat_mw: float
    radiator_area_m2: float
    event_energy_buffer_mwh: float
    power_conversion_mass_t: float
    radiator_mass_t: float
    energy_buffer_mass_t: float
    central_power_system_mass_t: float
    incremental_mobile_ballast_t: float
    equivalent_balance_node_shift_km: float
    differential_line_travel_km: float
    resident_rotating_capital_mass_t: float
    loaded_reference_rotating_mass_t: float
    capital_mass_proxy_excluding_depot_t: float
    design_root_load_screen_mn: float
    convergence_iterations: int
    interpretation: str


@dataclass(frozen=True)
class CaptureLoadEnvelope:
    """Energy-work arrest-load screen, not a flexible capture simulation."""

    relative_speed_error_m_s: float
    compliant_payout_stroke_m: float
    capture_object_mass_t: float
    average_arrest_acceleration_m_s2: float
    average_arrest_force_kn: float
    assumed_peak_arrest_force_kn: float
    steady_centripetal_payload_force_kn: float
    nominal_upper_root_load_mn: float
    screened_peak_upper_root_load_mn: float
    equivalent_global_root_load_factor: float
    conservative_global_design_factor: float
    conservative_global_fiber_mass_t: float
    conservative_loaded_rotor_mass_t: float
    interpretation: str


@dataclass(frozen=True)
class ShuttleUtilization:
    opportunity_label: str
    usable_upper_port_interval_days: float
    window_constrained_endpoints: int
    mean_wait_per_endpoint_days: float
    window_adjusted_cycle_days: float
    cycle_time_utilization_fraction: float
    annual_cycles_per_shuttle: float
    annual_upper_port_events: float
    annual_port_limited_cycles: float
    port_limited_handled_mass_t_per_year: float
    shuttles_to_saturate_port: int


@dataclass(frozen=True)
class TetherStructure:
    material_name: str
    material_ultimate_strength_gpa: float
    material_density_kg_m3: float
    material_safety_factor: float
    characteristic_velocity_km_s: float
    upper_arm_km: float
    lower_arm_km: float
    residual_shuttle_departure_dv_m_s: float
    shuttle_departure_propellant_t: float
    upper_handled_mass_with_grapple_t: float
    lower_handled_mass_with_grapple_t: float
    upper_lunar_balance_mass_t: float
    lower_lunar_balance_mass_t: float
    upper_total_end_mass_t: float
    lower_total_end_mass_t: float
    upper_tapered_fiber_mass_t: float
    lower_tapered_fiber_mass_t: float
    total_tapered_fiber_mass_t: float
    total_rotating_mass_excluding_hub_t: float
    upper_nominal_root_tension_mn: float
    lower_nominal_root_tension_mn: float
    upper_equivalent_solid_root_diameter_m: float
    lower_equivalent_solid_root_diameter_m: float
    upper_tether_energy_share_mj_per_kg: float


def _moon_rotation_rate_rad_s() -> float:
    return 2.0 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)


def _solve_upper_capture_arm_km(
    hub_radius_km: float,
    hub_speed_km_s: float,
    spin_rate_rad_s: float,
    incoming_vinf_km_s: float,
    maximum_arm_km: float,
) -> float:
    """Find the upper radius whose inertial speed matches a tangent hyperbola."""

    def residual(arm_km: float) -> float:
        port_speed = hub_speed_km_s + spin_rate_rad_s * arm_km
        arrival_speed = math.sqrt(
            incoming_vinf_km_s**2
            + 2.0 * config.MOON_MU_KM3_S2 / (hub_radius_km + arm_km)
        )
        return port_speed - arrival_speed

    lower = 0.0
    upper = maximum_arm_km
    if residual(lower) >= 0.0 or residual(upper) <= 0.0:
        raise ValueError("No upper capture-port root inside the allowed arm")
    for _ in range(100):
        midpoint = 0.5 * (lower + upper)
        if residual(midpoint) > 0.0:
            upper = midpoint
        else:
            lower = midpoint
    return 0.5 * (lower + upper)


def evaluate_dare_ports(
    incoming_vinf_km_s: float = 0.8,
    *,
    hub_perilune_altitude_km: float = 50.0,
    hub_apolune_altitude_km: float = 125.0,
    lower_tip_altitude_km: float = 5.0,
) -> DarePortGeometry:
    """Evaluate one coplanar, tangent, impulsive asymmetric-port geometry."""

    if incoming_vinf_km_s < 0.0:
        raise ValueError("Incoming v-infinity cannot be negative")
    if not 0.0 <= lower_tip_altitude_km < hub_perilune_altitude_km:
        raise ValueError("Lower tip must remain below the hub and above the surface")
    if hub_apolune_altitude_km < hub_perilune_altitude_km:
        raise ValueError("Hub apolune cannot be below perilune")

    moon_radius = config.MOON_RADIUS_KM
    hub_rp = moon_radius + hub_perilune_altitude_km
    hub_ra = moon_radius + hub_apolune_altitude_km
    hub_a = 0.5 * (hub_rp + hub_ra)
    hub_speed = vis_viva_speed_km_s(hub_rp, hub_a)
    orbit_period = orbital_period_seconds(hub_a)
    lower_arm = hub_perilune_altitude_km - lower_tip_altitude_km
    lower_radius = hub_rp - lower_arm
    lower_speed = _moon_rotation_rate_rad_s() * lower_radius
    spin_rate = (hub_speed - lower_speed) / lower_arm
    upper_arm = _solve_upper_capture_arm_km(
        hub_rp,
        hub_speed,
        spin_rate,
        incoming_vinf_km_s,
        lower_arm,
    )
    upper_radius = hub_rp + upper_arm
    upper_speed = hub_speed + spin_rate * upper_arm

    hub_energy = -config.MOON_MU_KM3_S2 / (2.0 * hub_a)
    arrival_energy = 0.5 * incoming_vinf_km_s**2
    surface_energy = (
        0.5 * lower_speed**2 - config.MOON_MU_KM3_S2 / lower_radius
    )
    hub_angular = hub_rp * hub_speed
    arrival_angular = upper_radius * upper_speed
    surface_angular = lower_radius * lower_speed

    hyperbolic_speed_at_hub_rp = math.sqrt(
        incoming_vinf_km_s**2
        + 2.0 * config.MOON_MU_KM3_S2 / hub_rp
    )
    direct_capture_dv = 1000.0 * (hyperbolic_speed_at_hub_rp - hub_speed)
    cable_balance_ballast = (
        (lower_arm**2 - upper_arm**2) / (2.0 * upper_arm)
    )

    return DarePortGeometry(
        incoming_vinf_km_s=incoming_vinf_km_s,
        hub_perilune_altitude_km=hub_perilune_altitude_km,
        hub_apolune_altitude_km=hub_apolune_altitude_km,
        lower_tip_altitude_km=lower_tip_altitude_km,
        lower_arm_km=lower_arm,
        upper_capture_arm_km=upper_arm,
        total_working_span_km=lower_arm + upper_arm,
        cable_length_reduction_vs_symmetric_fraction=(
            1.0 - (lower_arm + upper_arm) / (2.0 * lower_arm)
        ),
        orbit_period_minutes=orbit_period / 60.0,
        spin_period_seconds=2.0 * math.pi / spin_rate,
        hub_perilune_speed_km_s=hub_speed,
        lower_tip_inertial_speed_km_s=lower_speed,
        upper_capture_inertial_speed_km_s=upper_speed,
        lower_tip_acceleration_m_s2=1000.0 * spin_rate**2 * lower_arm,
        upper_capture_acceleration_m_s2=1000.0 * spin_rate**2 * upper_arm,
        point_endmass_counterweight_ratio_short_to_long=lower_arm / upper_arm,
        uniform_cable_balance_ballast_per_linear_density_km=(
            cable_balance_ballast
        ),
        chemical_capture_or_departure_dv_m_s=direct_capture_dv,
        capture_energy_to_tether_mj_per_kg=arrival_energy - hub_energy,
        surface_delivery_energy_to_tether_mj_per_kg=hub_energy - surface_energy,
        capture_angular_momentum_to_tether_km2_s=(
            arrival_angular - hub_angular
        ),
        surface_delivery_angular_momentum_to_tether_km2_s=(
            hub_angular - surface_angular
        ),
    )


def four_port_specific_ledger(
    geometry: DarePortGeometry | None = None,
) -> FourPortSpecificLedger:
    """Return the ideal equal-mass reversible four-port energy/momentum cycle."""

    geometry = geometry or evaluate_dare_ports()
    capture_energy = geometry.capture_energy_to_tether_mj_per_kg
    delivery_energy = geometry.surface_delivery_energy_to_tether_mj_per_kg
    capture_angular = geometry.capture_angular_momentum_to_tether_km2_s
    delivery_angular = geometry.surface_delivery_angular_momentum_to_tether_km2_s
    return FourPortSpecificLedger(
        earth_arrival_capture_mj_per_kg=capture_energy,
        surface_delivery_mj_per_kg=delivery_energy,
        surface_pickup_mj_per_kg=-delivery_energy,
        earth_departure_throw_mj_per_kg=-capture_energy,
        energy_residual_mj_per_kg=0.0,
        earth_arrival_capture_km2_s=capture_angular,
        surface_delivery_km2_s=delivery_angular,
        surface_pickup_km2_s=-delivery_angular,
        earth_departure_throw_km2_s=-capture_angular,
        angular_momentum_residual_km2_s=0.0,
    )


def modular_cycle_surface_reset(
    geometry: DarePortGeometry | None = None,
    *,
    upper_capture_mass_t: float = 40.0,
    lower_event_handled_mass_limit_t: float = 10.0,
) -> ModularCycleClosure:
    """Close upper-capture angular momentum with net surface-to-hub cargo.

    Surface pickup has a different energy-to-angular-momentum ratio than upper
    capture.  This function chooses the net pickup mass that cancels angular
    momentum exactly.  The remaining positive mechanical energy must be
    converted, stored, or rejected by a separately sized motor-generator and
    thermal system.  The picked-up lunar mass remains at the hub boundary and
    may subsequently leave in the propulsively departing loaded shuttle; an
    equal downbound lower-port exchange would cancel this reset credit.
    """

    geometry = geometry or evaluate_dare_ports()
    if upper_capture_mass_t <= 0.0 or lower_event_handled_mass_limit_t <= 0.0:
        raise ValueError("Cycle-closure masses must be positive")
    pickup_specific_angular = geometry.surface_delivery_angular_momentum_to_tether_km2_s
    if pickup_specific_angular <= 0.0:
        raise ValueError("Surface-pickup angular-momentum magnitude must be positive")

    pickup_mass = (
        upper_capture_mass_t
        * geometry.capture_angular_momentum_to_tether_km2_s
        / pickup_specific_angular
    )
    lower_events = math.ceil(pickup_mass / lower_event_handled_mass_limit_t)
    pickup_per_event = pickup_mass / lower_events
    capture_energy = (
        upper_capture_mass_t * geometry.capture_energy_to_tether_mj_per_kg
    )
    pickup_energy = -(
        pickup_mass * geometry.surface_delivery_energy_to_tether_mj_per_kg
    )
    capture_angular = (
        upper_capture_mass_t
        * geometry.capture_angular_momentum_to_tether_km2_s
    )
    pickup_angular = -(
        pickup_mass
        * geometry.surface_delivery_angular_momentum_to_tether_km2_s
    )
    residual_energy = capture_energy + pickup_energy
    orbit_seconds = geometry.orbit_period_minutes * 60.0

    return ModularCycleClosure(
        upper_capture_mass_t=upper_capture_mass_t,
        lower_event_handled_mass_limit_t=lower_event_handled_mass_limit_t,
        net_surface_pickup_mass_t=pickup_mass,
        lower_pickup_events_per_upper_capture=lower_events,
        surface_pickup_mass_per_event_t=pickup_per_event,
        upper_capture_energy_gj=capture_energy,
        surface_pickup_energy_change_gj=pickup_energy,
        residual_energy_to_remove_gj=residual_energy,
        upper_capture_angular_momentum_t_km2_s=capture_angular,
        surface_pickup_angular_momentum_change_t_km2_s=pickup_angular,
        angular_momentum_residual_t_km2_s=capture_angular + pickup_angular,
        one_orbit_reset_power_mw=1000.0 * residual_energy / orbit_seconds,
        closure_boundary=(
            "net lunar cargo delivered from surface to hub; no equal downbound "
            "lower-port mass credited; loaded shuttle departure is propulsive"
        ),
    )


def modular_operational_states(
    closure: ModularCycleClosure | None = None,
) -> tuple[ModularOperationalState, ...]:
    """Return the auditable nominal and failure-branch event-state contract.

    ``None`` ledger values identify flexible load-transfer states for which the
    hub-boundary two-body ledger is not a valid dynamic description.  Those
    states require the later coupled simulation; assigning them nominal
    simultaneity or interpolated ledger closure would hide the main risk.
    """

    closure = closure or modular_cycle_surface_reset()
    exchange_mass = closure.upper_capture_mass_t
    lower_mass = closure.surface_pickup_mass_per_event_t
    states: list[ModularOperationalState] = [
        ModularOperationalState(
            sequence=0,
            state_id="ready_unloaded_catch_geometry",
            branch="nominal_start",
            upper_object_retained_t=0.0,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=0.0,
            cumulative_angular_momentum_t_km2_s=0.0,
            balance_action=(
                "climb hub and differentially reel to the certified unloaded-catch "
                "geometry computed from the actual system COM"
            ),
            exit_condition="arrival committed or clean-miss branch selected",
        ),
        ModularOperationalState(
            sequence=1,
            state_id="clean_miss",
            branch="accepted_object_loss",
            upper_object_retained_t=0.0,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=0.0,
            cumulative_angular_momentum_t_km2_s=0.0,
            balance_action=(
                "hold unloaded catch geometry and inspect port; do not run reset pickups"
            ),
            exit_condition="dispersion clears protected assets and inspection resets port",
        ),
        ModularOperationalState(
            sequence=2,
            state_id="soft_capture_load_acquisition",
            branch="nominal_capture",
            upper_object_retained_t=exchange_mass,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=None,
            cumulative_angular_momentum_t_km2_s=None,
            balance_action=(
                "acquire object load through the compliant capture path while the "
                "climbing-hub/reel system follows the certified transient corridor"
            ),
            exit_condition="hard latch and bounded load fractions, or partial-capture branch",
        ),
        ModularOperationalState(
            sequence=3,
            state_id="partial_capture_containment",
            branch="failure",
            upper_object_retained_t=exchange_mass,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=None,
            cumulative_angular_momentum_t_km2_s=None,
            balance_action="isolate latch/lanyard loads; inhibit carriage and lower reset events",
            exit_condition="flexible-dynamics containment outcome must be certified",
        ),
        ModularOperationalState(
            sequence=4,
            state_id="hard_capture_loaded_geometry",
            branch="nominal_capture",
            upper_object_retained_t=exchange_mass,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=None,
            cumulative_angular_momentum_t_km2_s=None,
            balance_action=(
                "contain the capture-induced COM/orbit step and transition toward the "
                "loaded carriage geometry"
            ),
            exit_condition="capture loads settle and the hub/reel transition is released",
        ),
        ModularOperationalState(
            sequence=5,
            state_id="carriage_to_hub_reconfiguration",
            branch="nominal_capture",
            upper_object_retained_t=exchange_mass,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=None,
            cumulative_angular_momentum_t_km2_s=None,
            balance_action=(
                "move shuttle inward while hub climb, differential reel, or movable "
                "ballast keeps the trajectory inside the certified state corridor"
            ),
            exit_condition="shuttle reaches hub and unloaded rotor geometry is restored",
        ),
        ModularOperationalState(
            sequence=6,
            state_id="hub_unload_rotor_restored",
            branch="nominal_capture",
            upper_object_retained_t=0.0,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=0.0,
            cumulative_energy_in_tether_gj=closure.upper_capture_energy_gj,
            cumulative_angular_momentum_t_km2_s=(
                closure.upper_capture_angular_momentum_t_km2_s
            ),
            balance_action=(
                "verify unloaded rotor geometry and authorize the lower reset sequence"
            ),
            exit_condition="hub docking and ledger state independently confirmed",
        ),
    ]
    for event_index in range(1, closure.lower_pickup_events_per_upper_capture + 1):
        fraction = event_index / closure.lower_pickup_events_per_upper_capture
        states.append(
            ModularOperationalState(
                sequence=6 + event_index,
                state_id=f"lower_pickup_{event_index}_at_hub",
                branch="nominal_reset",
                upper_object_retained_t=0.0,
                upper_dummy_retained_t=0.0,
                maximum_upper_exchange_mass_supported_t=exchange_mass,
                lower_event_mass_t=lower_mass,
                cumulative_surface_cargo_at_hub_t=event_index * lower_mass,
                cumulative_energy_in_tether_gj=(
                    closure.upper_capture_energy_gj
                    + fraction * closure.surface_pickup_energy_change_gj
                ),
                cumulative_angular_momentum_t_km2_s=(
                    closure.upper_capture_angular_momentum_t_km2_s
                    + fraction
                    * closure.surface_pickup_angular_momentum_change_t_km2_s
                ),
                balance_action=(
                    "contain lower-only first-moment state with certified mobile balance; "
                    "no simultaneous upper event assumed"
                ),
                exit_condition="cargo latched at hub and signed ledger independently confirmed",
            )
        )
    states.append(
        ModularOperationalState(
            sequence=7 + closure.lower_pickup_events_per_upper_capture,
            state_id="energy_reset_complete",
            branch="nominal_complete",
            upper_object_retained_t=0.0,
            upper_dummy_retained_t=0.0,
            maximum_upper_exchange_mass_supported_t=exchange_mass,
            lower_event_mass_t=0.0,
            cumulative_surface_cargo_at_hub_t=closure.net_surface_pickup_mass_t,
            cumulative_energy_in_tether_gj=0.0,
            cumulative_angular_momentum_t_km2_s=(
                closure.angular_momentum_residual_t_km2_s
            ),
            balance_action=(
                "convert/use/store/reject residual mechanical energy and restore event box"
            ),
            exit_condition="energy, angular momentum, COM, spin, and hub orbit all inside limits",
        )
    )
    return tuple(states)


def partial_retraction_requirement(
    geometry: DarePortGeometry | None = None,
    *,
    certified_minimum_hub_altitude_km: float | None = None,
    global_terrain_envelope_km: float = 10.78,
    engineering_margin_km: float = 5.0,
) -> PartialRetractionRequirement:
    """Return the minimum geometric reel stroke for passive lunar clearance.

    This is not a reel-dynamics or four-month orbit proof.  The high-fidelity
    propagation must replace ``certified_minimum_hub_altitude_km`` with its
    dispersed minimum and must separately close the changing balance, spin,
    brake energy, power, and unilateral-jam states during the partial reel.
    """

    geometry = geometry or evaluate_dare_ports()
    minimum_hub_altitude = (
        geometry.hub_perilune_altitude_km
        if certified_minimum_hub_altitude_km is None
        else certified_minimum_hub_altitude_km
    )
    if (
        minimum_hub_altitude <= 0.0
        or global_terrain_envelope_km < 0.0
        or engineering_margin_km < 0.0
    ):
        raise ValueError("Partial-retraction inputs must be nonnegative")
    required_clearance = global_terrain_envelope_km + engineering_margin_km
    maximum_extension = minimum_hub_altitude - required_clearance
    if maximum_extension <= 0.0:
        raise ValueError("No positive orientation-independent extension remains")

    return PartialRetractionRequirement(
        certified_minimum_hub_altitude_km=minimum_hub_altitude,
        global_terrain_envelope_km=global_terrain_envelope_km,
        engineering_margin_km=engineering_margin_km,
        required_reference_clearance_km=required_clearance,
        maximum_orientation_independent_extension_km=maximum_extension,
        deployed_lower_arm_km=geometry.lower_arm_km,
        deployed_upper_arm_km=geometry.upper_capture_arm_km,
        lower_retraction_stroke_km=max(0.0, geometry.lower_arm_km - maximum_extension),
        upper_retraction_stroke_km=max(
            0.0, geometry.upper_capture_arm_km - maximum_extension
        ),
        interpretation=(
            "minimum geometry-only partial reel at the declared hub-altitude "
            "floor; dynamics, balance, power, braking, and four-month propagation open"
        ),
    )


def default_balance_strategies() -> tuple[BalanceStrategy, ...]:
    """Return the declared reel/ballast allocation points for the 3x3 trade."""

    return (
        BalanceStrategy(
            strategy_id="reel_dominant",
            reel_moment_share_fraction=0.80,
            ballast_travel_limit_km=10.0,
            description=(
                "allocate most quasi-static first-moment correction to differential "
                "reeling and retain shorter-travel mobile ballast for trim"
            ),
        ),
        BalanceStrategy(
            strategy_id="hybrid_reel_ballast",
            reel_moment_share_fraction=0.50,
            ballast_travel_limit_km=15.0,
            description=(
                "split quasi-static first-moment correction evenly between the "
                "balance node and a mobile ballast carriage"
            ),
        ),
        BalanceStrategy(
            strategy_id="ballast_dominant",
            reel_moment_share_fraction=0.20,
            ballast_travel_limit_km=20.0,
            description=(
                "minimize operational balance-node travel at the cost of a larger "
                "long-travel mobile ballast and its supporting tether capacity"
            ),
        ),
    )


def _coupled_balance_state_definitions(
    geometry: DarePortGeometry,
    closure: ModularCycleClosure,
) -> tuple[tuple[int, str, str, float, float, float, float, str], ...]:
    """Return quasi-static exchange-object states relative to the loaded reference.

    The structural reference contains a 40 t upper object and a 10 t lower
    exchanged packet.  The permanent 10% tether-side interfaces and the 14.22 t
    loaded-state trim remain in resident rotor mass.  This function removes or
    moves only the exchange objects, preventing transient cargo from being
    counted as capital mass.
    """

    upper_mass = closure.upper_capture_mass_t
    upper_radius = geometry.upper_capture_arm_km
    lower_mass = closure.surface_pickup_mass_per_event_t
    lower_radius = -geometry.lower_arm_km
    return (
        (0, "ready_unloaded_catch_geometry", "nominal", 0.0, 0.0, 0.0, 0.0,
         "both exchange objects absent; quasi-static balance solve"),
        (1, "clean_miss", "accepted_loss", 0.0, 0.0, 0.0, 0.0,
         "same balance state as ready; no reset events authorized"),
        (2, "soft_capture_half_load_screen", "capture_screen", 0.5 * upper_mass,
         upper_radius, 0.0, 0.0,
         "half-load state is a control envelope, not a compliant-lanyard solution"),
        (3, "partial_capture_full_load_screen", "failure", upper_mass,
         upper_radius, 0.0, 0.0,
         "quasi-static first moment only; flexible rebound and shock remain open"),
        (4, "hard_capture_loaded_geometry", "nominal", upper_mass,
         upper_radius, 0.0, 0.0,
         "upper object hard-latched while the lower exchange packet is absent"),
        (5, "carriage_midpoint_jam", "failure", upper_mass,
         0.5 * upper_radius, 0.0, 0.0,
         "full upper object stopped halfway to the hub"),
        (6, "hub_unload_rotor_restored", "nominal", 0.0, 0.0, 0.0, 0.0,
         "upper object transferred across the rotating-system boundary"),
        (7, "lower_pickup_1_at_tip", "nominal", 0.0, 0.0, lower_mass,
         lower_radius, "first lower packet at maximum radius"),
        (8, "lower_pickup_2_at_tip", "nominal", 0.0, 0.0, lower_mass,
         lower_radius, "second lower packet; first packet already at the hub"),
        (9, "energy_reset_complete", "nominal", 0.0, 0.0, 0.0, 0.0,
         "exchange objects absent and rotor restored for the next cycle"),
    )


def _exchange_first_moment_t_km(
    geometry: DarePortGeometry,
    closure: ModularCycleClosure,
    upper_mass_t: float,
    upper_position_km: float,
    lower_mass_t: float,
    lower_position_km: float,
) -> float:
    """Return first-moment change from the simultaneous loaded design reference."""

    reference_moment = (
        closure.upper_capture_mass_t * geometry.upper_capture_arm_km
        - closure.lower_event_handled_mass_limit_t * geometry.lower_arm_km
    )
    state_moment = (
        upper_mass_t * upper_position_km
        + lower_mass_t * lower_position_km
    )
    return state_moment - reference_moment


def _balance_mass_closure(
    strategy: BalanceStrategy,
    geometry: DarePortGeometry,
    closure: ModularCycleClosure,
    structure: TetherStructure,
    retraction: PartialRetractionRequirement,
    assumptions: CoupledTradeAssumptions,
) -> BalanceMassClosure:
    """Iterate reel mass and balance-node shift to a self-consistent mass proxy."""

    if not 0.0 <= strategy.reel_moment_share_fraction <= 1.0:
        raise ValueError("Reel moment share must lie between zero and one")
    if not 0.0 < strategy.ballast_travel_limit_km <= min(
        geometry.upper_capture_arm_km, geometry.lower_arm_km
    ):
        raise ValueError("Ballast travel must fit on both deployed arms")

    states = _coupled_balance_state_definitions(geometry, closure)
    raw_moments = [
        _exchange_first_moment_t_km(
            geometry, closure, upper_mass, upper_position,
            lower_mass, lower_position,
        )
        for (
            _, _, _, upper_mass, upper_position, lower_mass, lower_position, _
        ) in states
    ]
    maximum_moment = max(abs(value) for value in raw_moments)
    ballast_share = 1.0 - strategy.reel_moment_share_fraction
    mobile_ballast = (
        ballast_share * maximum_moment / strategy.ballast_travel_limit_km
    )
    carrier_mass = assumptions.ballast_carrier_fraction * mobile_ballast
    spin_rate = 2.0 * math.pi / geometry.spin_period_seconds
    characteristic_velocity_m_s = 1000.0 * structure.characteristic_velocity_km_s
    _, ballast_fiber_ratio, _, ballast_root_force_n = _moravec_arm_properties(
        strategy.ballast_travel_limit_km,
        spin_rate,
        mobile_ballast,
        characteristic_velocity_m_s,
    )
    ballast_support_fiber = 2.0 * ballast_fiber_ratio * mobile_ballast
    rail_mass = (
        assumptions.rail_linear_mass_t_per_km * geometry.total_working_span_km
    )
    rail_density_kg_per_m = assumptions.rail_linear_mass_t_per_km
    rail_root_force_n = (
        rail_density_kg_per_m
        * spin_rate**2
        * (1000.0 * geometry.lower_arm_km) ** 2
        / 2.0
    )
    design_root_load_mn = (
        max(
            structure.upper_nominal_root_tension_mn,
            structure.lower_nominal_root_tension_mn,
        )
        + ballast_root_force_n / 1e6
        + rail_root_force_n / 1e6
    )
    base_loaded_mass = structure.total_rotating_mass_excluding_hub_t
    exchange_design_mass = (
        closure.upper_capture_mass_t
        + closure.lower_event_handled_mass_limit_t
    )
    base_resident_mass = base_loaded_mass - exchange_design_mass
    reel_mass = assumptions.reel_fixed_mass_t
    loaded_mass = base_loaded_mass
    maximum_shift = 0.0
    differential_line_travel = 0.0
    installation_allowance = 0.0

    for iteration in range(1, 101):
        installation_allowance = assumptions.rotating_installation_allowance_fraction * (
            mobile_ballast + carrier_mass + rail_mass + reel_mass
        )
        added_rotating_mass = (
            mobile_ballast
            + carrier_mass
            + ballast_support_fiber
            + rail_mass
            + reel_mass
            + installation_allowance
        )
        new_loaded_mass = base_loaded_mass + added_rotating_mass
        resident_mass = base_resident_mass + added_rotating_mass
        maximum_shift = 0.0
        for (
            _, _, _, upper_mass, upper_position, lower_mass, lower_position, _
        ) in states:
            raw_moment = _exchange_first_moment_t_km(
                geometry,
                closure,
                upper_mass,
                upper_position,
                lower_mass,
                lower_position,
            )
            state_mass = resident_mass + upper_mass + lower_mass
            maximum_shift = max(
                maximum_shift,
                abs(strategy.reel_moment_share_fraction * raw_moment) / state_mass,
            )
        differential_line_travel = 2.0 * maximum_shift
        line_capacity = (
            differential_line_travel
            + retraction.lower_retraction_stroke_km
            + retraction.upper_retraction_stroke_km
        )
        new_reel_mass = (
            assumptions.reel_fixed_mass_t
            + assumptions.reel_mass_per_root_load_t_per_mn
            * 2.0
            * design_root_load_mn
            + assumptions.reel_mass_per_line_capacity_t_per_km
            * line_capacity
        )
        if (
            abs(new_loaded_mass - loaded_mass) < 1e-6
            and abs(new_reel_mass - reel_mass) < 1e-6
        ):
            reel_mass = new_reel_mass
            loaded_mass = new_loaded_mass
            break
        reel_mass = new_reel_mass
        loaded_mass = new_loaded_mass
    else:
        raise RuntimeError("Balance mass closure failed to converge")

    installation_allowance = assumptions.rotating_installation_allowance_fraction * (
        mobile_ballast + carrier_mass + rail_mass + reel_mass
    )
    added_rotating_mass = (
        mobile_ballast
        + carrier_mass
        + ballast_support_fiber
        + rail_mass
        + reel_mass
        + installation_allowance
    )
    loaded_mass = base_loaded_mass + added_rotating_mass
    resident_mass = base_resident_mass + added_rotating_mass
    return BalanceMassClosure(
        strategy_id=strategy.strategy_id,
        reel_moment_share_fraction=strategy.reel_moment_share_fraction,
        ballast_travel_limit_km=strategy.ballast_travel_limit_km,
        maximum_raw_first_moment_t_km=maximum_moment,
        static_loaded_trim_ballast_t=(
            structure.upper_lunar_balance_mass_t
            + structure.lower_lunar_balance_mass_t
        ),
        incremental_mobile_ballast_t=mobile_ballast,
        ballast_carrier_mass_t=carrier_mass,
        ballast_support_fiber_mass_t=ballast_support_fiber,
        carriage_rail_mass_t=rail_mass,
        reel_and_brake_mass_t=reel_mass,
        rotating_installation_allowance_t=installation_allowance,
        added_rotating_capital_mass_t=added_rotating_mass,
        equivalent_balance_node_shift_km=maximum_shift,
        differential_line_travel_km=differential_line_travel,
        partial_safety_retraction_stroke_km=(
            retraction.lower_retraction_stroke_km
            + retraction.upper_retraction_stroke_km
        ),
        design_root_load_screen_mn=design_root_load_mn,
        resident_rotating_capital_mass_t=resident_mass,
        loaded_reference_rotating_mass_t=loaded_mass,
        convergence_iterations=iteration,
        interpretation=(
            "parametric mass closure; exchanged 40 t upper and 10 t lower design "
            "objects are excluded from resident capital mass; reel and rail mass "
            "coefficients are declared assumptions, not vendor estimates"
        ),
    )


def balance_state_envelopes(
    geometry: DarePortGeometry | None = None,
    *,
    closure: ModularCycleClosure | None = None,
    structure: TetherStructure | None = None,
    strategies: tuple[BalanceStrategy, ...] | None = None,
    assumptions: CoupledTradeAssumptions | None = None,
) -> tuple[BalanceStateEnvelope, ...]:
    """Allocate quasi-static state corrections to reel motion and mobile ballast."""

    geometry = geometry or evaluate_dare_ports()
    closure = closure or modular_cycle_surface_reset(geometry)
    structure = structure or evaluate_tether_structure(geometry)
    strategies = strategies or default_balance_strategies()
    assumptions = assumptions or CoupledTradeAssumptions()
    retraction = partial_retraction_requirement(geometry)
    states = _coupled_balance_state_definitions(geometry, closure)
    rows: list[BalanceStateEnvelope] = []
    for strategy in strategies:
        mass_closure = _balance_mass_closure(
            strategy, geometry, closure, structure, retraction, assumptions
        )
        for (
            sequence,
            state_id,
            state_class,
            upper_mass,
            upper_position,
            lower_mass,
            lower_position,
            dynamic_boundary,
        ) in states:
            raw_moment = _exchange_first_moment_t_km(
                geometry,
                closure,
                upper_mass,
                upper_position,
                lower_mass,
                lower_position,
            )
            state_mass = (
                mass_closure.resident_rotating_capital_mass_t
                + upper_mass
                + lower_mass
            )
            needed_correction = -raw_moment
            reel_correction = (
                strategy.reel_moment_share_fraction * needed_correction
            )
            ballast_correction = needed_correction - reel_correction
            ballast_position = (
                ballast_correction / mass_closure.incremental_mobile_ballast_t
                if mass_closure.incremental_mobile_ballast_t > 0.0
                else 0.0
            )
            node_shift = reel_correction / state_mass
            residual = raw_moment + reel_correction + ballast_correction
            rows.append(
                BalanceStateEnvelope(
                    strategy_id=strategy.strategy_id,
                    sequence=sequence,
                    state_id=state_id,
                    state_class=state_class,
                    upper_exchange_mass_t=upper_mass,
                    upper_exchange_position_km=upper_position,
                    lower_exchange_mass_t=lower_mass,
                    lower_exchange_position_km=lower_position,
                    raw_first_moment_t_km=raw_moment,
                    state_rotating_mass_t=state_mass,
                    uncorrected_com_offset_km=raw_moment / state_mass,
                    reel_correction_t_km=reel_correction,
                    equivalent_balance_node_shift_km=node_shift,
                    ballast_correction_t_km=ballast_correction,
                    commanded_ballast_position_km=ballast_position,
                    corrected_first_moment_residual_t_km=residual,
                    dynamic_boundary=dynamic_boundary,
                )
            )
    return tuple(rows)


def coupled_architecture_trade(
    geometry: DarePortGeometry | None = None,
    *,
    closure: ModularCycleClosure | None = None,
    structure: TetherStructure | None = None,
    strategies: tuple[BalanceStrategy, ...] | None = None,
    cadence_cases: tuple[tuple[str, float], ...] | None = None,
    assumptions: CoupledTradeAssumptions | None = None,
) -> tuple[CoupledArchitectureTrade, ...]:
    """Run the declared 3x3 balance/cadence architecture trade.

    Event reset is allowed to overlap the conservative sequential event slots.
    Actual ephemeris windows, inspection time, and flexible capture settling are
    not solved; they can only reduce the reported throughput.
    """

    geometry = geometry or evaluate_dare_ports()
    closure = closure or modular_cycle_surface_reset(geometry)
    structure = structure or evaluate_tether_structure(geometry)
    strategies = strategies or default_balance_strategies()
    assumptions = assumptions or CoupledTradeAssumptions()
    if cadence_cases is None:
        cadence_cases = (
            ("one_orbit", geometry.orbit_period_minutes / (24.0 * 60.0)),
            ("daily", 1.0),
            ("weekly", 7.0),
        )
    if (
        assumptions.events_per_usable_pass < 1
        or assumptions.energy_conversion_efficiency <= 0.0
        or assumptions.energy_conversion_efficiency > 1.0
        or assumptions.useful_electric_fraction < 0.0
        or assumptions.useful_electric_fraction > 1.0
        or assumptions.net_radiator_rejection_w_per_m2 <= 0.0
        or assumptions.event_buffer_specific_energy_kwh_per_kg <= 0.0
        or any(interval <= 0.0 for _, interval in cadence_cases)
    ):
        raise ValueError("Invalid coupled-trade assumption")

    retraction = partial_retraction_requirement(geometry)
    balance_closures = [
        _balance_mass_closure(
            strategy, geometry, closure, structure, retraction, assumptions
        )
        for strategy in strategies
    ]
    orbit_days = geometry.orbit_period_minutes / (24.0 * 60.0)
    event_slots = 1 + closure.lower_pickup_events_per_upper_capture
    event_passes = math.ceil(event_slots / assumptions.events_per_usable_pass)
    minimum_event_interval_days = event_passes * orbit_days
    available_event_slots_per_year = (
        365.0 * assumptions.events_per_usable_pass / orbit_days
    )
    event_energy_mwh = closure.residual_energy_to_remove_gj / 3.6
    buffer_energy_mwh = (
        assumptions.event_energy_buffer_fraction * event_energy_mwh
    )
    buffer_mass_t = (
        buffer_energy_mwh
        / assumptions.event_buffer_specific_energy_kwh_per_kg
    )
    rows: list[CoupledArchitectureTrade] = []
    for balance in balance_closures:
        for cadence_label, selected_interval_days in cadence_cases:
            scheduled_interval = max(
                selected_interval_days, minimum_event_interval_days
            )
            schedule_limiter = (
                "distinct_event_slots"
                if minimum_event_interval_days > selected_interval_days
                else "selected_reset_cadence"
            )
            installed_power_mw = (
                1000.0
                * closure.residual_energy_to_remove_gj
                / (selected_interval_days * 86400.0)
            )
            actual_average_power_mw = (
                1000.0
                * closure.residual_energy_to_remove_gj
                / (scheduled_interval * 86400.0)
            )
            recovered_electrical_mw = (
                installed_power_mw * assumptions.energy_conversion_efficiency
            )
            useful_electrical_mw = (
                recovered_electrical_mw * assumptions.useful_electric_fraction
            )
            rejected_heat_mw = installed_power_mw - useful_electrical_mw
            radiator_area_m2 = (
                rejected_heat_mw
                * 1e6
                / assumptions.net_radiator_rejection_w_per_m2
            )
            conversion_mass_t = (
                installed_power_mw
                * assumptions.power_conversion_specific_mass_kg_per_kw
            )
            radiator_mass_t = (
                radiator_area_m2
                * assumptions.radiator_areal_density_kg_per_m2
                / 1000.0
            )
            central_power_mass = (
                assumptions.fixed_power_system_mass_t
                + conversion_mass_t
                + radiator_mass_t
                + buffer_mass_t
            )
            annual_cycles = 365.0 / scheduled_interval
            event_utilization = (
                annual_cycles * event_slots / available_event_slots_per_year
            )
            rows.append(
                CoupledArchitectureTrade(
                    balance_strategy=balance.strategy_id,
                    cadence_label=cadence_label,
                    selected_reset_interval_days=selected_interval_days,
                    scheduled_capture_interval_days=scheduled_interval,
                    schedule_limiter=schedule_limiter,
                    distinct_event_slots_per_cycle=event_slots,
                    event_slot_utilization_fraction=event_utilization,
                    annual_capture_cycles=annual_cycles,
                    annual_upper_capture_mass_t=(
                        annual_cycles * closure.upper_capture_mass_t
                    ),
                    annual_surface_pickup_mass_t=(
                        annual_cycles * closure.net_surface_pickup_mass_t
                    ),
                    installed_mechanical_reset_power_mw=installed_power_mw,
                    actual_average_mechanical_throughput_mw=actual_average_power_mw,
                    recovered_electrical_power_mw=recovered_electrical_mw,
                    useful_electrical_power_mw=useful_electrical_mw,
                    rejected_heat_mw=rejected_heat_mw,
                    radiator_area_m2=radiator_area_m2,
                    event_energy_buffer_mwh=buffer_energy_mwh,
                    power_conversion_mass_t=conversion_mass_t,
                    radiator_mass_t=radiator_mass_t,
                    energy_buffer_mass_t=buffer_mass_t,
                    central_power_system_mass_t=central_power_mass,
                    incremental_mobile_ballast_t=(
                        balance.incremental_mobile_ballast_t
                    ),
                    equivalent_balance_node_shift_km=(
                        balance.equivalent_balance_node_shift_km
                    ),
                    differential_line_travel_km=(
                        balance.differential_line_travel_km
                    ),
                    resident_rotating_capital_mass_t=(
                        balance.resident_rotating_capital_mass_t
                    ),
                    loaded_reference_rotating_mass_t=(
                        balance.loaded_reference_rotating_mass_t
                    ),
                    capital_mass_proxy_excluding_depot_t=(
                        balance.resident_rotating_capital_mass_t
                        + central_power_mass
                    ),
                    design_root_load_screen_mn=(
                        balance.design_root_load_screen_mn
                    ),
                    convergence_iterations=balance.convergence_iterations,
                    interpretation=(
                        "requirement-driven parametric screen; power, radiator, rail, "
                        "reel, and buffer specific masses are declared assumptions; "
                        "depot, flexible capture, ephemeris windows, and qualification "
                        "margins remain excluded"
                    ),
                )
            )
    return tuple(rows)


def capture_load_envelope(
    geometry: DarePortGeometry | None = None,
    *,
    structure: TetherStructure | None = None,
    relative_speed_errors_m_s: tuple[float, ...] = (5.0, 25.0, 50.0),
    compliant_payout_strokes_m: tuple[float, ...] = (100.0, 500.0),
    capture_object_mass_t: float = 40.0,
    assumptions: CoupledTradeAssumptions | None = None,
) -> tuple[CaptureLoadEnvelope, ...]:
    """Screen axial arrest force using work-energy over a compliant payout.

    The assumed triangular force-displacement history sets peak force to the
    declared multiple of average arrest force.  It excludes transverse modes,
    grapple geometry, Coriolis coupling, latch rebound, and control delay.  The
    globally scaled taper result is deliberately conservative and is used only
    as a falsification bound.
    """

    geometry = geometry or evaluate_dare_ports()
    structure = structure or evaluate_tether_structure(geometry)
    assumptions = assumptions or CoupledTradeAssumptions()
    if (
        capture_object_mass_t <= 0.0
        or assumptions.capture_peak_to_average_force < 1.0
        or any(value <= 0.0 for value in relative_speed_errors_m_s)
        or any(value <= 0.0 for value in compliant_payout_strokes_m)
    ):
        raise ValueError("Capture-load screen inputs must be positive")

    steady_payload_force_kn = (
        capture_object_mass_t * geometry.upper_capture_acceleration_m_s2
    )
    rows: list[CaptureLoadEnvelope] = []
    for relative_speed in relative_speed_errors_m_s:
        for payout in compliant_payout_strokes_m:
            average_acceleration = relative_speed**2 / (2.0 * payout)
            average_force_kn = capture_object_mass_t * average_acceleration
            peak_force_kn = (
                assumptions.capture_peak_to_average_force * average_force_kn
            )
            screened_root_load = (
                structure.upper_nominal_root_tension_mn
                + peak_force_kn / 1000.0
            )
            load_factor = (
                screened_root_load / structure.upper_nominal_root_tension_mn
            )
            global_design_factor = structure.material_safety_factor * load_factor
            conservative_structure = evaluate_tether_structure(
                geometry,
                shuttle_postburn_mass_t=capture_object_mass_t,
                lower_terminal_handled_mass_t=10.0,
                material_name=structure.material_name,
                material_ultimate_strength_gpa=(
                    structure.material_ultimate_strength_gpa
                ),
                material_density_kg_m3=structure.material_density_kg_m3,
                material_safety_factor=global_design_factor,
            )
            rows.append(
                CaptureLoadEnvelope(
                    relative_speed_error_m_s=relative_speed,
                    compliant_payout_stroke_m=payout,
                    capture_object_mass_t=capture_object_mass_t,
                    average_arrest_acceleration_m_s2=average_acceleration,
                    average_arrest_force_kn=average_force_kn,
                    assumed_peak_arrest_force_kn=peak_force_kn,
                    steady_centripetal_payload_force_kn=steady_payload_force_kn,
                    nominal_upper_root_load_mn=(
                        structure.upper_nominal_root_tension_mn
                    ),
                    screened_peak_upper_root_load_mn=screened_root_load,
                    equivalent_global_root_load_factor=load_factor,
                    conservative_global_design_factor=global_design_factor,
                    conservative_global_fiber_mass_t=(
                        conservative_structure.total_tapered_fiber_mass_t
                    ),
                    conservative_loaded_rotor_mass_t=(
                        conservative_structure.total_rotating_mass_excluding_hub_t
                    ),
                    interpretation=(
                        "axis-aligned work-energy screen with triangular force "
                        "history; global taper scaling is a conservative bound, "
                        "not a flexible capture prediction"
                    ),
                )
            )
    return tuple(rows)


def far_field_redirect_dv_m_s(
    vinf_km_s: float,
    redirect_angle_deg: float,
) -> float:
    """Ideal impulse to rotate a lunar excess-velocity vector at fixed speed.

    This is a vector-geometry lower bound, appropriate after the shuttle has
    climbed far enough from the Moon that its speed approaches ``vinf``.  It
    does not close transfer timing, Earth arrival, or a finite-burn maneuver.
    """

    if vinf_km_s < 0.0 or not 0.0 <= redirect_angle_deg <= 180.0:
        raise ValueError("Invalid excess speed or redirect angle")
    return (
        2_000.0
        * vinf_km_s
        * math.sin(0.5 * math.radians(redirect_angle_deg))
    )


def shuttle_utilization_trade(
    geometry: DarePortGeometry | None = None,
    *,
    usable_pass_spacings: tuple[tuple[str, float], ...] | None = None,
    base_round_trip_days: float = 19.0,
    maximum_upper_event_mass_t: float = 40.0,
    upper_port_events_per_cycle: int = 1,
    window_constrained_endpoints: int = 1,
) -> tuple[ShuttleUtilization, ...]:
    """Screen fleet dwell separately from hard upper-port event capacity.

    ``base_round_trip_days`` excludes waiting for a usable DARE upper-port
    state.  The conservative utilization column assumes readiness at each
    constrained endpoint is uncorrelated with the next usable port state and
    adds half an opportunity interval there.  A scheduled service can absorb
    some or all of that wait in planned depot work, so the result is a
    sensitivity rather than a trajectory claim.  The modular default has one
    constrained endpoint and charges one upper-port capture per shuttle cycle
    because a loaded shuttle departs propulsively; cargo-module throws or
    catches must be added as separate events in a later common port queue.
    """

    geometry = geometry or evaluate_dare_ports()
    if usable_pass_spacings is None:
        usable_pass_spacings = (
            ("every DARE pass", 1.0),
            ("every third DARE pass", 3.0),
            ("approximately daily", 24.0 * 60.0 / geometry.orbit_period_minutes),
            ("every 3.5 days", 3.5 * 24.0 * 60.0 / geometry.orbit_period_minutes),
            ("weekly", 7.0 * 24.0 * 60.0 / geometry.orbit_period_minutes),
            ("one synodic-month window", 29.5 * 24.0 * 60.0 / geometry.orbit_period_minutes),
        )
    if (
        base_round_trip_days <= 0.0
        or maximum_upper_event_mass_t <= 0.0
        or upper_port_events_per_cycle < 1
        or window_constrained_endpoints < 0
        or any(spacing <= 0.0 for _, spacing in usable_pass_spacings)
    ):
        raise ValueError("Utilization inputs must be positive")

    port_period_days = geometry.orbit_period_minutes / (24.0 * 60.0)
    rows: list[ShuttleUtilization] = []
    for label, pass_spacing in usable_pass_spacings:
        interval_days = pass_spacing * port_period_days
        mean_wait = 0.5 * interval_days
        cycle_days = (
            base_round_trip_days
            + window_constrained_endpoints * mean_wait
        )
        annual_cycles_per_shuttle = 365.0 / cycle_days
        annual_events = 365.0 / interval_days
        port_cycles = annual_events / upper_port_events_per_cycle
        rows.append(
            ShuttleUtilization(
                opportunity_label=label,
                usable_upper_port_interval_days=interval_days,
                window_constrained_endpoints=window_constrained_endpoints,
                mean_wait_per_endpoint_days=mean_wait,
                window_adjusted_cycle_days=cycle_days,
                cycle_time_utilization_fraction=base_round_trip_days / cycle_days,
                annual_cycles_per_shuttle=annual_cycles_per_shuttle,
                annual_upper_port_events=annual_events,
                annual_port_limited_cycles=port_cycles,
                port_limited_handled_mass_t_per_year=(
                    port_cycles * maximum_upper_event_mass_t
                ),
                shuttles_to_saturate_port=max(
                    1, math.ceil(port_cycles / annual_cycles_per_shuttle)
                ),
            )
        )
    return tuple(rows)


def _moravec_arm_properties(
    arm_km: float,
    spin_rate_rad_s: float,
    end_mass_t: float,
    characteristic_velocity_m_s: float,
) -> tuple[float, float, float, float]:
    """Return K, tapered fiber/end-mass ratio, moment coefficient, root force."""

    tip_speed_m_s = 1000.0 * spin_rate_rad_s * arm_km
    speed_ratio = tip_speed_m_s / characteristic_velocity_m_s
    k = speed_ratio**2
    fiber_ratio = (
        math.sqrt(math.pi)
        * speed_ratio
        * math.exp(k)
        * math.erf(speed_ratio)
    )
    moment_coefficient_km = arm_km * math.exp(k)
    root_tension_n = (
        end_mass_t * 1000.0 * spin_rate_rad_s**2 * arm_km * 1000.0 * math.exp(k)
    )
    return k, fiber_ratio, moment_coefficient_km, root_tension_n


def evaluate_tether_structure(
    geometry: DarePortGeometry | None = None,
    *,
    upper_arm_km: float | None = None,
    shuttle_postburn_mass_t: float = 40.0,
    lower_terminal_handled_mass_t: float = 10.0,
    grapple_fraction: float = 0.10,
    shuttle_isp_s: float = 450.0,
    material_name: str = "Spectra 2000 literature anchor",
    material_ultimate_strength_gpa: float = 4.0,
    material_density_kg_m3: float = 970.0,
    material_safety_factor: float = 3.5,
) -> TetherStructure:
    """First-order optimally tapered asymmetric-tether structural screen.

    At the full matched upper-arm radius, ``shuttle_postburn_mass_t`` is simply
    the all-up upper object mass because the residual departure burn is zero.
    In a shortened-arm departure sensitivity it is the mass remaining after
    the modeled burn, so the required propellant is added to the tip load.

    The Moravec/Hoyt taper includes steady centrifugal self-load.  It excludes
    stepwise manufacture, terminations, coatings, instrumentation, flexible
    capture shock, fatigue, creep, MMOD redundancy, and the hub/depot.  Lunar
    ballast is added at an arm end until the two first moments match.
    """

    geometry = geometry or evaluate_dare_ports()
    upper_arm = geometry.upper_capture_arm_km if upper_arm_km is None else upper_arm_km
    if (
        not 0.0 < upper_arm <= geometry.lower_arm_km
        or shuttle_postburn_mass_t <= 0.0
        or lower_terminal_handled_mass_t <= 0.0
        or grapple_fraction < 0.0
        or shuttle_isp_s <= 0.0
        or material_ultimate_strength_gpa <= 0.0
        or material_density_kg_m3 <= 0.0
        or material_safety_factor <= 1.0
    ):
        raise ValueError("Invalid tether structural input")

    lower_arm = geometry.lower_arm_km
    spin_rate = 2.0 * math.pi / geometry.spin_period_seconds
    hub_radius = config.MOON_RADIUS_KM + geometry.hub_perilune_altitude_km
    required_departure_speed = math.sqrt(
        geometry.incoming_vinf_km_s**2
        + 2.0 * config.MOON_MU_KM3_S2 / (hub_radius + upper_arm)
    )
    tether_release_speed = geometry.hub_perilune_speed_km_s + spin_rate * upper_arm
    residual_dv = 1000.0 * max(0.0, required_departure_speed - tether_release_speed)
    departure_propellant = shuttle_postburn_mass_t * (
        math.exp(residual_dv / (config.STANDARD_GRAVITY_M_S2 * shuttle_isp_s)) - 1.0
    )
    upper_handled = (shuttle_postburn_mass_t + departure_propellant) * (
        1.0 + grapple_fraction
    )
    lower_handled = lower_terminal_handled_mass_t * (1.0 + grapple_fraction)

    characteristic_velocity = math.sqrt(
        2.0
        * material_ultimate_strength_gpa
        * 1e9
        / (material_safety_factor * material_density_kg_m3)
    )
    _, upper_ratio, upper_moment_coefficient, _ = _moravec_arm_properties(
        upper_arm, spin_rate, upper_handled, characteristic_velocity
    )
    _, lower_ratio, lower_moment_coefficient, _ = _moravec_arm_properties(
        lower_arm, spin_rate, lower_handled, characteristic_velocity
    )

    upper_end = upper_handled
    lower_end = lower_handled
    upper_moment = upper_end * upper_moment_coefficient
    lower_moment = lower_end * lower_moment_coefficient
    if upper_moment < lower_moment:
        upper_end = lower_moment / upper_moment_coefficient
    elif lower_moment < upper_moment:
        lower_end = upper_moment / lower_moment_coefficient

    _, upper_ratio, _, upper_root_tension = _moravec_arm_properties(
        upper_arm, spin_rate, upper_end, characteristic_velocity
    )
    _, lower_ratio, _, lower_root_tension = _moravec_arm_properties(
        lower_arm, spin_rate, lower_end, characteristic_velocity
    )
    upper_fiber = upper_ratio * upper_end
    lower_fiber = lower_ratio * lower_end
    allowable_stress_pa = (
        material_ultimate_strength_gpa * 1e9 / material_safety_factor
    )

    hub_semi_major_axis_km = (
        config.MOON_RADIUS_KM
        + 0.5
        * (
            geometry.hub_perilune_altitude_km
            + geometry.hub_apolune_altitude_km
        )
    )
    hub_specific_energy = -config.MOON_MU_KM3_S2 / (
        2.0 * hub_semi_major_axis_km
    )
    release_specific_energy = (
        0.5 * tether_release_speed**2
        - config.MOON_MU_KM3_S2 / (hub_radius + upper_arm)
    )

    def equivalent_diameter(root_tension_n: float) -> float:
        area_m2 = root_tension_n / allowable_stress_pa
        return math.sqrt(4.0 * area_m2 / math.pi)

    return TetherStructure(
        material_name=material_name,
        material_ultimate_strength_gpa=material_ultimate_strength_gpa,
        material_density_kg_m3=material_density_kg_m3,
        material_safety_factor=material_safety_factor,
        characteristic_velocity_km_s=characteristic_velocity / 1000.0,
        upper_arm_km=upper_arm,
        lower_arm_km=lower_arm,
        residual_shuttle_departure_dv_m_s=residual_dv,
        shuttle_departure_propellant_t=departure_propellant,
        upper_handled_mass_with_grapple_t=upper_handled,
        lower_handled_mass_with_grapple_t=lower_handled,
        upper_lunar_balance_mass_t=upper_end - upper_handled,
        lower_lunar_balance_mass_t=lower_end - lower_handled,
        upper_total_end_mass_t=upper_end,
        lower_total_end_mass_t=lower_end,
        upper_tapered_fiber_mass_t=upper_fiber,
        lower_tapered_fiber_mass_t=lower_fiber,
        total_tapered_fiber_mass_t=upper_fiber + lower_fiber,
        total_rotating_mass_excluding_hub_t=(
            upper_end + lower_end + upper_fiber + lower_fiber
        ),
        upper_nominal_root_tension_mn=upper_root_tension / 1e6,
        lower_nominal_root_tension_mn=lower_root_tension / 1e6,
        upper_equivalent_solid_root_diameter_m=equivalent_diameter(
            upper_root_tension
        ),
        lower_equivalent_solid_root_diameter_m=equivalent_diameter(
            lower_root_tension
        ),
        upper_tether_energy_share_mj_per_kg=(
            release_specific_energy - hub_specific_energy
        ),
    )


def upper_balance_transition(
    structure: TetherStructure | None = None,
    geometry: DarePortGeometry | None = None,
    *,
    exchange_mass_t: float = 40.0,
) -> UpperBalanceTransition:
    """Screen the uncorrected COM excursion during an upper mass exchange.

    The nominal structural row is the loaded 40 t state.  The empty catch state
    is intentionally different: a climbing hub and differential reel retarget
    the port from the actual system COM, then contain the capture-induced
    translation/rotation step and return the object to the hub.  The offsets
    below expose the size of the uncorrected transition using the reported
    rotating mass and excluding the still-unsized hub/depot.  A same-mass dummy
    is only an alternative if its release or full double-load state is closed.
    """

    geometry = geometry or evaluate_dare_ports()
    structure = structure or evaluate_tether_structure(geometry)
    if exchange_mass_t <= 0.0:
        raise ValueError("Upper exchange mass must be positive")
    if exchange_mass_t >= structure.total_rotating_mass_excluding_hub_t:
        raise ValueError("Exchange mass must be smaller than the rotating system")

    exchange_moment = exchange_mass_t * geometry.upper_capture_arm_km
    missing_offset = exchange_moment / (
        structure.total_rotating_mass_excluding_hub_t - exchange_mass_t
    )
    double_offset = exchange_moment / (
        structure.total_rotating_mass_excluding_hub_t + exchange_mass_t
    )
    return UpperBalanceTransition(
        exchange_mass_t=exchange_mass_t,
        nominal_rotating_mass_excluding_hub_t=(
            structure.total_rotating_mass_excluding_hub_t
        ),
        missing_exchange_mass_com_offset_km=missing_offset,
        double_supported_exchange_mass_com_offset_km=double_offset,
        maximum_certified_supported_exchange_mass_t=exchange_mass_t,
        preferred_transition=(
            "climbing hub plus differential arm reeling between unloaded-catch and "
            "loaded-transfer geometries; propagate the capture-induced COM/orbit step"
        ),
        alternate_balance_actuators=(
            "movable ballast carriage; a same-mass dummy is allowed only with a "
            "certified simultaneous release or full double-load transition"
        ),
    )


def rescue_orbit_trade(
    geometry: DarePortGeometry | None = None,
    *,
    period_multiples: tuple[int, ...] = (1, 2, 3, 4, 6, 8, 12),
    isp_s: float = 450.0,
) -> tuple[RescueOrbit, ...]:
    """Screen bound first-pass rescue orbits at the nominal capture radius.

    These rows provide safe lunar staging and split the full insertion burn.
    They do *not* provide a free second nominal tether catch: the bound shuttle
    returns to periselene more slowly than the hyperbolic-matched capture port.
    """

    geometry = geometry or evaluate_dare_ports()
    if isp_s <= 0.0 or any(value < 1 for value in period_multiples):
        raise ValueError("Rescue-orbit periods and propulsion must be positive")

    hub_rp = config.MOON_RADIUS_KM + geometry.hub_perilune_altitude_km
    capture_radius = hub_rp + geometry.upper_capture_arm_km
    incoming_speed = geometry.upper_capture_inertial_speed_km_s
    dare_period_s = geometry.orbit_period_minutes * 60.0
    moon_rate = _moon_rotation_rate_rad_s()
    rows: list[RescueOrbit] = []
    for multiple in period_multiples:
        period_s = multiple * dare_period_s
        semi_major_axis = (
            config.MOON_MU_KM3_S2 * (period_s / (2.0 * math.pi)) ** 2
        ) ** (1.0 / 3.0)
        apolune_radius = 2.0 * semi_major_axis - capture_radius
        if apolune_radius <= capture_radius:
            continue
        rescue_speed = vis_viva_speed_km_s(capture_radius, semi_major_axis)
        rescue_burn = 1000.0 * (incoming_speed - rescue_speed)
        propellant_fraction = 1.0 - math.exp(
            -rescue_burn / (config.STANDARD_GRAVITY_M_S2 * isp_s)
        )
        drift_angle = moon_rate * period_s
        rows.append(
            RescueOrbit(
                dare_period_multiple=multiple,
                period_hours=period_s / 3600.0,
                periselene_altitude_km=capture_radius - config.MOON_RADIUS_KM,
                apolune_altitude_km=apolune_radius - config.MOON_RADIUS_KM,
                first_pass_rescue_burn_m_s=rescue_burn,
                propellant_fraction_at_450_s=propellant_fraction,
                nominal_port_speed_mismatch_on_retry_m_s=rescue_burn,
                two_body_moon_fixed_apsis_drift_deg=math.degrees(drift_angle),
                two_body_moon_fixed_apsis_drift_km=(
                    config.MOON_RADIUS_KM * drift_angle
                ),
                interpretation=(
                    "safe bound staging; identical-speed tether retry requires "
                    "spin/grapple reconfiguration or restoring the speed deficit"
                ),
            )
        )
    return tuple(rows)
