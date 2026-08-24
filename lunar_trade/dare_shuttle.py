"""Two-body screen for asymmetric DARE tether ports and shuttle contingencies.

This module is deliberately a kinematic and signed-ledger model.  It does not
claim that the published DARE orbit has been reproduced, that an Earth-Moon
transfer asymptote can meet the port in three dimensions, or that a flexible
tether can capture the shuttle.  Those remain promotion gates.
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
