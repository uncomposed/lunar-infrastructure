"""Staged buildout screens for the modular DARE lunar-tether architecture.

The model keeps five typed layers separate: destination hardware buildout,
circulating shuttle hardware, lunar oxygen production, reusable-lander oxygen
transport, and signed tether traffic.  Results are planning screens rather
than schedules or qualified vehicle designs.  In particular, linear
replication of the NASA 10.5 t/y oxygen-plant point is deliberately auditable
but should not be extrapolated into an industrial plant design.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math

from .dare_shuttle import (
    CoupledTradeAssumptions,
    capture_load_envelope,
    coupled_architecture_trade,
    evaluate_dare_ports,
    evaluate_tether_structure,
    four_port_specific_ledger,
    modular_cycle_surface_reset,
)


G0_M_S2 = 9.80665


@dataclass(frozen=True)
class DareBuildoutAssumptions:
    """Exposed reference assumptions for the staged buildout screen."""

    shuttle_all_up_t: float = 40.0
    shuttle_dry_t: float = 8.0
    earth_arrival_cleanup_dv_m_s: float = 100.0
    shuttle_isp_s: float = 450.0
    oxidizer_mass_fraction: float = 6.0 / 7.0
    leo_transfer_loss_fraction: float = 0.02
    shuttle_round_trip_days: float = 19.0
    lower_event_handled_mass_t: float = 10.0
    matched_cycle_loss_fraction: float = 0.05

    # NASA 10.5 t/y oxygen-production plant point (Sanders, 2022).  Replication
    # above one train is a conservative modular planning rule, not a scale law.
    oxygen_train_output_t_per_year: float = 10.5
    oxygen_train_mass_t: float = 4.142
    oxygen_train_operating_power_kw: float = 21.510

    # Imported surface-power hardware bracket.  It excludes long-duration
    # darkness storage, local distribution, ISRU spares, and non-plant loads.
    surface_power_low_kg_per_kw: float = 20.0
    surface_power_reference_kg_per_kw: float = 50.0
    surface_power_high_kg_per_kw: float = 100.0

    prospecting_payload_t: float = 20.0
    risk_reduction_payload_t: float = 100.0
    prospecting_lander_payload_t: float = 2.0
    risk_reduction_increment_lander_payload_t: float = 10.0
    risk_oxygen_train_count: int = 2
    risk_surface_power_hardware_t: float = 16.0
    risk_orbital_depot_hardware_t: float = 10.0

    tether_hub_depot_reference_t: float = 100.0
    tether_hub_depot_low_t: float = 50.0
    tether_hub_depot_high_t: float = 200.0
    tether_surface_receiver_t: float = 20.0

    # The existing lifecycle model reports this conventional chemical
    # TLI-plus-lunar-capture burden at its current reference boundary.
    conventional_leo_mass_per_lunar_interface_t: float = 2.49

    def validate(self) -> None:
        positive = (
            self.shuttle_all_up_t,
            self.shuttle_dry_t,
            self.shuttle_isp_s,
            self.shuttle_round_trip_days,
            self.lower_event_handled_mass_t,
            self.oxygen_train_output_t_per_year,
            self.oxygen_train_mass_t,
            self.oxygen_train_operating_power_kw,
            self.surface_power_low_kg_per_kw,
            self.surface_power_reference_kg_per_kw,
            self.surface_power_high_kg_per_kw,
            self.prospecting_payload_t,
            self.risk_reduction_payload_t,
            self.prospecting_lander_payload_t,
            self.risk_reduction_increment_lander_payload_t,
            self.tether_hub_depot_reference_t,
            self.tether_surface_receiver_t,
            self.conventional_leo_mass_per_lunar_interface_t,
        )
        if any(value <= 0.0 for value in positive):
            raise ValueError("Buildout masses, rates, and performance must be positive")
        if self.shuttle_dry_t >= self.shuttle_all_up_t:
            raise ValueError("Shuttle dry mass must be below all-up exchange mass")
        if not 0.0 < self.oxidizer_mass_fraction < 1.0:
            raise ValueError("Oxidizer mass fraction must be in (0, 1)")
        fractions = (
            self.leo_transfer_loss_fraction,
            self.matched_cycle_loss_fraction,
        )
        if any(value < 0.0 or value >= 1.0 for value in fractions):
            raise ValueError("Loss fractions must be in [0, 1)")
        if self.risk_reduction_payload_t < self.prospecting_payload_t:
            raise ValueError("Risk-reduction payload must include prospecting")
        if self.risk_oxygen_train_count < 1:
            raise ValueError("Risk-reduction phase needs at least one oxygen train")


@dataclass(frozen=True)
class ShuttleExchangeLedger:
    upper_inbound_mass_t: float
    upper_outbound_mass_t: float
    shuttle_dry_t: float
    return_propellant_t: float
    earth_fuel_t: float
    lunar_lox_consumed_at_earth_t: float
    inbound_useful_cargo_t: float
    lunar_lox_loaded_at_moon_t: float
    net_lox_delivered_to_leo_t: float
    lower_down_exchange_mass_t: float
    lower_up_exchange_mass_t: float
    circulating_lower_balance_mass_t: float
    lower_events_each_direction: int
    upper_events_per_cycle: int
    lower_events_per_cycle: int
    distinct_port_events_per_cycle: int
    ideal_tether_energy_residual_gj: float
    ideal_tether_angular_residual_t_km2_s: float
    absolute_tether_energy_processed_gj: float
    planning_loss_energy_gj: float
    energy_mismatch_gj_per_t: float
    angular_mismatch_t_km2_s_per_t: float
    closure_rule: str


@dataclass(frozen=True)
class ShuttleReturnSensitivity:
    return_mode: str
    earth_arrival_cleanup_dv_m_s: float
    return_propellant_t: float
    earth_fuel_t: float
    lunar_lox_loaded_at_moon_t: float
    lunar_lox_consumed_at_earth_t: float
    inbound_useful_cargo_t: float
    net_lox_delivered_to_leo_t: float
    circulating_lower_balance_mass_t: float
    interpretation: str


@dataclass(frozen=True)
class LanderLoxTankerLedger:
    useful_lox_delivered_to_orbit_t: float
    vehicle_dry_t: float
    ascent_propellant_t: float
    descent_propellant_t: float
    lunar_lox_consumed_as_propellant_t: float
    total_lunar_lox_production_t: float
    earth_hydrogen_t: float
    production_t_per_orbital_lox_t: float
    maximum_propellant_load_t: float
    reference_propellant_capacity_t: float
    reference_tank_capacity_closed: bool
    interpretation: str


@dataclass(frozen=True)
class OxygenPlantScreen:
    required_output_t_per_year: float
    train_count: int
    installed_output_t_per_year: float
    installed_plant_mass_t: float
    plant_operating_power_kw: float
    surface_power_mass_low_t: float
    surface_power_mass_reference_t: float
    surface_power_mass_high_t: float
    scale_rule: str


@dataclass(frozen=True)
class TetherPowerScreen:
    cycle_energy_gj: float
    reset_interval_days: float
    installed_mechanical_power_mw: float
    rejected_heat_mw: float
    radiator_area_m2: float
    event_buffer_mwh: float
    central_power_system_mass_t: float
    interpretation: str


@dataclass(frozen=True)
class BuildoutCadenceScreen:
    cadence_label: str
    selected_interval_days: float
    cycles_per_year: float
    shuttle_fleet_count: int
    circulating_shuttle_mass_t: float
    inbound_useful_cargo_t_per_year: float
    lunar_lox_loaded_t_per_year: float
    net_lox_delivered_to_leo_t_per_year: float
    earth_hydrogen_t_per_year: float
    upper_events_per_year: float
    lower_events_per_year: float
    conservative_independent_event_passes_per_cycle: int
    matched_cycle_tether_power_mw: float
    net_import_tether_power_mw: float
    matched_cycle_power_system_mass_t: float
    oxygen_train_count: int
    oxygen_plant_mass_t: float
    oxygen_plant_power_mw: float
    surface_power_mass_reference_t: float
    total_installed_mass_proxy_t: float
    ideal_build_years_from_prior_cadence: float
    binding_gate: str


@dataclass(frozen=True)
class BuildoutPhase:
    phase_id: str
    cumulative_destination_payload_t: float
    incremental_destination_payload_t: float
    equivalent_delivery_count: int
    oxygen_capacity_t_per_year: float
    oxygen_plant_power_kw: float
    tether_capture_cycles_per_year: float
    net_leo_lox_t_per_year: float
    role: str
    gate: str


@dataclass(frozen=True)
class InitialTetherCapital:
    reference_capture_speed_error_m_s: float
    reference_compliant_payout_m: float
    conservative_fiber_mass_t: float
    conservative_loaded_rotor_mass_t: float
    reel_dominant_resident_rotating_capital_t: float
    matched_monthly_power_system_t: float
    hub_depot_low_t: float
    hub_depot_reference_t: float
    hub_depot_high_t: float
    installed_lunar_orbit_low_t: float
    installed_lunar_orbit_reference_t: float
    installed_lunar_orbit_high_t: float
    conventional_leo_burden_reference_t: float
    surface_receiver_t: float
    interpretation: str


@dataclass(frozen=True)
class SamePassPhasingScreen:
    case_id: str
    upper_events: int
    lower_events: int
    minimum_rotor_phases_with_paired_ends: int
    elapsed_spin_periods: int
    elapsed_seconds: float
    final_screened_hub_altitude_km: float
    final_screened_lower_tip_altitude_km: float
    final_moon_fixed_groundtrack_shift_deg: float
    final_moon_fixed_groundtrack_shift_km: float
    final_lower_tip_relative_speed_m_s: float
    conditional_same_pass_status: str
    required_architecture: str


@dataclass(frozen=True)
class LowerTerminalTrade:
    handled_mass_t: float
    lower_events_each_direction_for_40_t: int
    lower_events_full_exchange_cycle: int
    compliant_capture_design_factor: float
    conservative_fiber_mass_t: float
    conservative_loaded_rotor_mass_t: float
    screened_steady_root_load_mn: float
    interpretation: str


def _propellant_fraction(delta_v_m_s: float, isp_s: float) -> float:
    return 1.0 - math.exp(-delta_v_m_s / (isp_s * G0_M_S2))


def shuttle_exchange_ledger(
    assumptions: DareBuildoutAssumptions | None = None,
) -> ShuttleExchangeLedger:
    """Close a 40 t inbound/outbound shuttle and equal-mass four-port cycle."""

    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    propellant_t = assumptions.shuttle_all_up_t * _propellant_fraction(
        assumptions.earth_arrival_cleanup_dv_m_s, assumptions.shuttle_isp_s
    )
    earth_fuel_t = propellant_t * (1.0 - assumptions.oxidizer_mass_fraction)
    lunar_lox_consumed_t = propellant_t * assumptions.oxidizer_mass_fraction
    lunar_lox_loaded_t = (
        assumptions.shuttle_all_up_t - assumptions.shuttle_dry_t - earth_fuel_t
    )
    inbound_useful_t = lunar_lox_loaded_t
    net_lox_t = (
        lunar_lox_loaded_t - lunar_lox_consumed_t
    ) * (1.0 - assumptions.leo_transfer_loss_fraction)
    circulating_lower_t = assumptions.shuttle_all_up_t - inbound_useful_t
    lower_events_each_direction = math.ceil(
        assumptions.shuttle_all_up_t / assumptions.lower_event_handled_mass_t
    )

    ledger = four_port_specific_ledger(evaluate_dare_ports(0.8))
    absolute_energy_gj = (
        assumptions.shuttle_all_up_t
        * (
            abs(ledger.earth_arrival_capture_mj_per_kg)
            + abs(ledger.surface_delivery_mj_per_kg)
            + abs(ledger.surface_pickup_mj_per_kg)
            + abs(ledger.earth_departure_throw_mj_per_kg)
        )
    )
    planning_loss_gj = assumptions.matched_cycle_loss_fraction * absolute_energy_gj
    return ShuttleExchangeLedger(
        upper_inbound_mass_t=assumptions.shuttle_all_up_t,
        upper_outbound_mass_t=assumptions.shuttle_all_up_t,
        shuttle_dry_t=assumptions.shuttle_dry_t,
        return_propellant_t=propellant_t,
        earth_fuel_t=earth_fuel_t,
        lunar_lox_consumed_at_earth_t=lunar_lox_consumed_t,
        inbound_useful_cargo_t=inbound_useful_t,
        lunar_lox_loaded_at_moon_t=lunar_lox_loaded_t,
        net_lox_delivered_to_leo_t=net_lox_t,
        lower_down_exchange_mass_t=assumptions.shuttle_all_up_t,
        lower_up_exchange_mass_t=assumptions.shuttle_all_up_t,
        circulating_lower_balance_mass_t=circulating_lower_t,
        lower_events_each_direction=lower_events_each_direction,
        upper_events_per_cycle=2,
        lower_events_per_cycle=2 * lower_events_each_direction,
        distinct_port_events_per_cycle=2 + 2 * lower_events_each_direction,
        ideal_tether_energy_residual_gj=0.0,
        ideal_tether_angular_residual_t_km2_s=0.0,
        absolute_tether_energy_processed_gj=absolute_energy_gj,
        planning_loss_energy_gj=planning_loss_gj,
        energy_mismatch_gj_per_t=ledger.earth_arrival_capture_mj_per_kg,
        angular_mismatch_t_km2_s_per_t=ledger.earth_arrival_capture_km2_s,
        closure_rule=(
            "40 t upper capture + 40 t lower delivery + 40 t lower pickup + "
            "40 t upper throw; circulating lower ballast fills the difference "
            "between useful cargo/LOX and the 40 t lower exchange"
        ),
    )


def shuttle_return_sensitivity(
    assumptions: DareBuildoutAssumptions | None = None,
) -> tuple[ShuttleReturnSensitivity, ...]:
    """Expose the 40 t shuttle's dependence on the Earth-arrival interface."""

    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    cases = (
        ("aerocapture_cleanup", 100.0),
        ("partial_propulsive_capture", 500.0),
        ("full_propulsive_leo_capture_sensitivity", 3_200.0),
    )
    rows: list[ShuttleReturnSensitivity] = []
    for mode, delta_v_m_s in cases:
        ledger = shuttle_exchange_ledger(
            replace(assumptions, earth_arrival_cleanup_dv_m_s=delta_v_m_s)
        )
        rows.append(
            ShuttleReturnSensitivity(
                return_mode=mode,
                earth_arrival_cleanup_dv_m_s=delta_v_m_s,
                return_propellant_t=ledger.return_propellant_t,
                earth_fuel_t=ledger.earth_fuel_t,
                lunar_lox_loaded_at_moon_t=ledger.lunar_lox_loaded_at_moon_t,
                lunar_lox_consumed_at_earth_t=(
                    ledger.lunar_lox_consumed_at_earth_t
                ),
                inbound_useful_cargo_t=ledger.inbound_useful_cargo_t,
                net_lox_delivered_to_leo_t=ledger.net_lox_delivered_to_leo_t,
                circulating_lower_balance_mass_t=(
                    ledger.circulating_lower_balance_mass_t
                ),
                interpretation=(
                    "40 t all-up and 8 t dry; Earth hydrogen and lunar oxidizer "
                    "close the selected impulsive Earth-arrival delta-v"
                ),
            )
        )
    return tuple(rows)


def lander_lox_tanker_ledger(
    useful_lox_delivered_to_orbit_t: float = 15.0,
    *,
    vehicle_dry_t: float = 9.8,
    delta_v_each_way_m_s: float = 1_800.0,
    reference_propellant_capacity_t: float = 24.6,
    assumptions: DareBuildoutAssumptions | None = None,
) -> LanderLoxTankerLedger:
    """Close a reusable lander carrying lunar LOX from surface to orbit.

    Earth hydrogen for the next ascent rides down with the vehicle.  The
    ascent also carries the oxidizer needed for the following descent.  The
    delivered LOX is net of both propulsive loads.
    """

    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    if useful_lox_delivered_to_orbit_t <= 0.0 or vehicle_dry_t <= 0.0:
        raise ValueError("Lander tanker payload and dry mass must be positive")
    ratio = math.exp(delta_v_each_way_m_s / (assumptions.shuttle_isp_s * G0_M_S2)) - 1.0
    oxidizer = assumptions.oxidizer_mass_fraction
    fuel = 1.0 - oxidizer
    feedback = ratio * oxidizer * ratio * fuel
    if feedback >= 1.0:
        raise ValueError("Lander tanker fixed point does not converge")
    ascent_propellant_t = (
        ratio
        * (
            vehicle_dry_t
            + useful_lox_delivered_to_orbit_t
            + oxidizer * ratio * vehicle_dry_t
        )
        / (1.0 - feedback)
    )
    descent_propellant_t = ratio * (
        vehicle_dry_t + fuel * ascent_propellant_t
    )
    propellant_lox_t = oxidizer * (
        ascent_propellant_t + descent_propellant_t
    )
    earth_hydrogen_t = fuel * (
        ascent_propellant_t + descent_propellant_t
    )
    total_production_t = useful_lox_delivered_to_orbit_t + propellant_lox_t
    maximum_propellant_load_t = max(ascent_propellant_t, descent_propellant_t)
    return LanderLoxTankerLedger(
        useful_lox_delivered_to_orbit_t=useful_lox_delivered_to_orbit_t,
        vehicle_dry_t=vehicle_dry_t,
        ascent_propellant_t=ascent_propellant_t,
        descent_propellant_t=descent_propellant_t,
        lunar_lox_consumed_as_propellant_t=propellant_lox_t,
        total_lunar_lox_production_t=total_production_t,
        earth_hydrogen_t=earth_hydrogen_t,
        production_t_per_orbital_lox_t=(
            total_production_t / useful_lox_delivered_to_orbit_t
        ),
        maximum_propellant_load_t=maximum_propellant_load_t,
        reference_propellant_capacity_t=reference_propellant_capacity_t,
        reference_tank_capacity_closed=(
            maximum_propellant_load_t <= reference_propellant_capacity_t
        ),
        interpretation=(
            "ideal reusable LOX tanker fixed point; excludes reserve, boiloff, "
            "finite-burn gravity loss, maintenance, and depot dry mass"
        ),
    )


def oxygen_plant_screen(
    required_output_t_per_year: float,
    assumptions: DareBuildoutAssumptions | None = None,
) -> OxygenPlantScreen:
    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    if required_output_t_per_year < 0.0:
        raise ValueError("Oxygen output cannot be negative")
    trains = (
        math.ceil(
            required_output_t_per_year / assumptions.oxygen_train_output_t_per_year
            - 1e-12
        )
        if required_output_t_per_year > 0.0
        else 0
    )
    power_kw = trains * assumptions.oxygen_train_operating_power_kw
    return OxygenPlantScreen(
        required_output_t_per_year=required_output_t_per_year,
        train_count=trains,
        installed_output_t_per_year=trains * assumptions.oxygen_train_output_t_per_year,
        installed_plant_mass_t=trains * assumptions.oxygen_train_mass_t,
        plant_operating_power_kw=power_kw,
        surface_power_mass_low_t=(
            power_kw * assumptions.surface_power_low_kg_per_kw / 1000.0
        ),
        surface_power_mass_reference_t=(
            power_kw * assumptions.surface_power_reference_kg_per_kw / 1000.0
        ),
        surface_power_mass_high_t=(
            power_kw * assumptions.surface_power_high_kg_per_kw / 1000.0
        ),
        scale_rule=(
            "integer replication of NASA 10.5 t/y, 4.142 t, 21.510 kW trains; "
            "no scale economy, redundancy, storage, or non-plant loads"
        ),
    )


def tether_power_screen(
    cycle_energy_gj: float,
    reset_interval_days: float,
    assumptions: CoupledTradeAssumptions | None = None,
) -> TetherPowerScreen:
    assumptions = assumptions or CoupledTradeAssumptions()
    if cycle_energy_gj < 0.0 or reset_interval_days <= 0.0:
        raise ValueError("Tether energy must be nonnegative and interval positive")
    power_mw = 1000.0 * cycle_energy_gj / (reset_interval_days * 86400.0)
    rejected_heat_mw = power_mw * (
        1.0
        - assumptions.energy_conversion_efficiency
        * assumptions.useful_electric_fraction
    )
    radiator_area_m2 = (
        rejected_heat_mw * 1e6 / assumptions.net_radiator_rejection_w_per_m2
    )
    event_buffer_mwh = assumptions.event_energy_buffer_fraction * cycle_energy_gj / 3.6
    central_mass_t = (
        assumptions.fixed_power_system_mass_t
        + power_mw * assumptions.power_conversion_specific_mass_kg_per_kw
        + radiator_area_m2 * assumptions.radiator_areal_density_kg_per_m2 / 1000.0
        + event_buffer_mwh / assumptions.event_buffer_specific_energy_kwh_per_kg
    )
    return TetherPowerScreen(
        cycle_energy_gj=cycle_energy_gj,
        reset_interval_days=reset_interval_days,
        installed_mechanical_power_mw=power_mw,
        rejected_heat_mw=rejected_heat_mw,
        radiator_area_m2=radiator_area_m2,
        event_buffer_mwh=event_buffer_mwh,
        central_power_system_mass_t=central_mass_t,
        interpretation=(
            "average reset/makeup power and the same provisional conversion, "
            "radiator, and event-buffer coefficients as the coupled DARE trade"
        ),
    )


def lower_terminal_trade(
    assumptions: DareBuildoutAssumptions | None = None,
    handled_masses_t: tuple[float, ...] = (10.0, 20.0, 40.0),
) -> tuple[LowerTerminalTrade, ...]:
    """Price fewer lower events against steady tether structure."""

    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    geometry = evaluate_dare_ports(0.8)
    rows: list[LowerTerminalTrade] = []
    for handled_t in handled_masses_t:
        nominal = evaluate_tether_structure(
            geometry,
            shuttle_postburn_mass_t=assumptions.shuttle_all_up_t,
            lower_terminal_handled_mass_t=handled_t,
        )
        capture = capture_load_envelope(
            geometry,
            structure=nominal,
            relative_speed_errors_m_s=(50.0,),
            compliant_payout_strokes_m=(500.0,),
            capture_object_mass_t=assumptions.shuttle_all_up_t,
        )[0]
        conservative = evaluate_tether_structure(
            geometry,
            shuttle_postburn_mass_t=assumptions.shuttle_all_up_t,
            lower_terminal_handled_mass_t=handled_t,
            material_safety_factor=capture.conservative_global_design_factor,
        )
        each_direction = math.ceil(assumptions.shuttle_all_up_t / handled_t)
        rows.append(
            LowerTerminalTrade(
                handled_mass_t=handled_t,
                lower_events_each_direction_for_40_t=each_direction,
                lower_events_full_exchange_cycle=2 * each_direction,
                compliant_capture_design_factor=(
                    capture.conservative_global_design_factor
                ),
                conservative_fiber_mass_t=conservative.total_tapered_fiber_mass_t,
                conservative_loaded_rotor_mass_t=(
                    conservative.total_rotating_mass_excluding_hub_t
                ),
                screened_steady_root_load_mn=(
                    conservative.upper_nominal_root_tension_mn
                ),
                interpretation=(
                    "500 m upper compliant-payout falsification bound; steady "
                    "lower handled mass is included, flexible dynamics are not"
                ),
            )
        )
    return tuple(rows)


def initial_tether_capital(
    assumptions: DareBuildoutAssumptions | None = None,
) -> InitialTetherCapital:
    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    geometry = evaluate_dare_ports(0.8)
    terminal_reference = lower_terminal_trade(assumptions, (10.0,))[0]
    capture_adjusted_structure = evaluate_tether_structure(
        geometry,
        shuttle_postburn_mass_t=assumptions.shuttle_all_up_t,
        lower_terminal_handled_mass_t=assumptions.lower_event_handled_mass_t,
        material_safety_factor=terminal_reference.compliant_capture_design_factor,
    )
    interval_days = 365.0 / 12.0
    coupled = next(
        row
        for row in coupled_architecture_trade(
            geometry,
            structure=capture_adjusted_structure,
            cadence_cases=(("monthly", interval_days),),
        )
        if row.balance_strategy == "reel_dominant"
    )
    exchange = shuttle_exchange_ledger(assumptions)
    matched_power = tether_power_screen(exchange.planning_loss_energy_gj, interval_days)
    non_hub_t = (
        coupled.resident_rotating_capital_mass_t
        + matched_power.central_power_system_mass_t
    )
    orbit_low_t = non_hub_t + assumptions.tether_hub_depot_low_t
    orbit_reference_t = non_hub_t + assumptions.tether_hub_depot_reference_t
    orbit_high_t = non_hub_t + assumptions.tether_hub_depot_high_t
    return InitialTetherCapital(
        reference_capture_speed_error_m_s=50.0,
        reference_compliant_payout_m=500.0,
        conservative_fiber_mass_t=terminal_reference.conservative_fiber_mass_t,
        conservative_loaded_rotor_mass_t=(
            terminal_reference.conservative_loaded_rotor_mass_t
        ),
        reel_dominant_resident_rotating_capital_t=(
            coupled.resident_rotating_capital_mass_t
        ),
        matched_monthly_power_system_t=matched_power.central_power_system_mass_t,
        hub_depot_low_t=assumptions.tether_hub_depot_low_t,
        hub_depot_reference_t=assumptions.tether_hub_depot_reference_t,
        hub_depot_high_t=assumptions.tether_hub_depot_high_t,
        installed_lunar_orbit_low_t=orbit_low_t,
        installed_lunar_orbit_reference_t=orbit_reference_t,
        installed_lunar_orbit_high_t=orbit_high_t,
        conventional_leo_burden_reference_t=(
            orbit_reference_t * assumptions.conventional_leo_mass_per_lunar_interface_t
        ),
        surface_receiver_t=assumptions.tether_surface_receiver_t,
        interpretation=(
            "500 m compliant-capture, reel-dominant rotor plus matched-cycle "
            "monthly power and an explicitly bracketed but unsupported hub/depot"
        ),
    )


def buildout_cadence_screen(
    assumptions: DareBuildoutAssumptions | None = None,
) -> tuple[BuildoutCadenceScreen, ...]:
    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    geometry = evaluate_dare_ports(0.8)
    exchange = shuttle_exchange_ledger(assumptions)
    closure = modular_cycle_surface_reset(geometry)
    tether_capital = initial_tether_capital(assumptions)
    cadence_cases = (
        ("monthly", 365.0 / 12.0),
        ("weekly", 7.0),
        ("daily", 1.0),
        ("every_orbit", geometry.orbit_period_minutes / (24.0 * 60.0)),
    )
    rows: list[BuildoutCadenceScreen] = []
    prior_installed_t: float | None = None
    prior_inbound_t_per_year: float | None = None
    for label, interval_days in cadence_cases:
        cycles = 365.0 / interval_days
        fleet = max(
            1,
            math.ceil(
                cycles * assumptions.shuttle_round_trip_days / 365.0 - 1e-12
            ),
        )
        plant = oxygen_plant_screen(
            exchange.lunar_lox_loaded_at_moon_t * cycles, assumptions
        )
        matched_power = tether_power_screen(
            exchange.planning_loss_energy_gj, interval_days
        )
        net_import_power = tether_power_screen(
            closure.residual_energy_to_remove_gj, interval_days
        )
        total_installed_t = (
            tether_capital.reel_dominant_resident_rotating_capital_t
            + assumptions.tether_hub_depot_reference_t
            + matched_power.central_power_system_mass_t
            + assumptions.tether_surface_receiver_t
            + plant.installed_plant_mass_t
            + plant.surface_power_mass_reference_t
            + fleet * assumptions.shuttle_all_up_t
        )
        if prior_installed_t is None or prior_inbound_t_per_year is None:
            build_years = math.nan
        else:
            build_years = max(0.0, total_installed_t - prior_installed_t) / prior_inbound_t_per_year
        if label == "monthly":
            gate = "bootstrap imported tether capital and scale oxygen plant beyond 100 t risk set"
        elif label == "weekly":
            gate = "oxygen trains and surface generation dominate added mass"
        elif label == "daily":
            gate = "industrial plant replication, cryogenic handling, and fleet turnaround"
        else:
            gate = "10 independent port events per cycle; current 10 t lower terminal cannot close every orbit"
        rows.append(
            BuildoutCadenceScreen(
                cadence_label=label,
                selected_interval_days=interval_days,
                cycles_per_year=cycles,
                shuttle_fleet_count=fleet,
                circulating_shuttle_mass_t=fleet * assumptions.shuttle_all_up_t,
                inbound_useful_cargo_t_per_year=(
                    exchange.inbound_useful_cargo_t * cycles
                ),
                lunar_lox_loaded_t_per_year=(
                    exchange.lunar_lox_loaded_at_moon_t * cycles
                ),
                net_lox_delivered_to_leo_t_per_year=(
                    exchange.net_lox_delivered_to_leo_t * cycles
                ),
                earth_hydrogen_t_per_year=exchange.earth_fuel_t * cycles,
                upper_events_per_year=exchange.upper_events_per_cycle * cycles,
                lower_events_per_year=exchange.lower_events_per_cycle * cycles,
                conservative_independent_event_passes_per_cycle=(
                    exchange.distinct_port_events_per_cycle
                ),
                matched_cycle_tether_power_mw=(
                    matched_power.installed_mechanical_power_mw
                ),
                net_import_tether_power_mw=(
                    net_import_power.installed_mechanical_power_mw
                ),
                matched_cycle_power_system_mass_t=(
                    matched_power.central_power_system_mass_t
                ),
                oxygen_train_count=plant.train_count,
                oxygen_plant_mass_t=plant.installed_plant_mass_t,
                oxygen_plant_power_mw=plant.plant_operating_power_kw / 1000.0,
                surface_power_mass_reference_t=(
                    plant.surface_power_mass_reference_t
                ),
                total_installed_mass_proxy_t=total_installed_t,
                ideal_build_years_from_prior_cadence=build_years,
                binding_gate=gate,
            )
        )
        prior_installed_t = total_installed_t
        prior_inbound_t_per_year = exchange.inbound_useful_cargo_t * cycles
    return tuple(rows)


def _two_body_endpoint_state_after_integer_spins(
    elapsed_s: float,
    spin_period_s: float,
    lower_arm_km: float,
    *,
    perilune_altitude_km: float = 50.0,
    apolune_altitude_km: float = 125.0,
) -> tuple[float, float, float, float]:
    """Screen the lower endpoint after an integer number of inertial spins.

    Returns hub altitude, lower-tip altitude, Moon-fixed surface arc, and
    lower-tip speed relative to the rotating lunar surface.  Treating a later
    endpoint as radial and stationary would incorrectly make sequential
    same-passage pickups look equivalent to the perilune pickup.
    """

    lunar_radius_km = 1737.4
    lunar_mu_km3_s2 = 4902.800118
    rp_km = lunar_radius_km + perilune_altitude_km
    ra_km = lunar_radius_km + apolune_altitude_km
    semimajor_km = 0.5 * (rp_km + ra_km)
    eccentricity = (ra_km - rp_km) / (ra_km + rp_km)
    period_s = 2.0 * math.pi * math.sqrt(semimajor_km**3 / lunar_mu_km3_s2)
    mean_anomaly = 2.0 * math.pi * elapsed_s / period_s
    eccentric_anomaly = mean_anomaly
    for _ in range(30):
        eccentric_anomaly -= (
            eccentric_anomaly
            - eccentricity * math.sin(eccentric_anomaly)
            - mean_anomaly
        ) / (1.0 - eccentricity * math.cos(eccentric_anomaly))
    radius_km = semimajor_km * (
        1.0 - eccentricity * math.cos(eccentric_anomaly)
    )
    true_anomaly = 2.0 * math.atan2(
        math.sqrt(1.0 + eccentricity) * math.sin(eccentric_anomaly / 2.0),
        math.sqrt(1.0 - eccentricity) * math.cos(eccentric_anomaly / 2.0),
    )
    # At an integer number of spin periods the tether returns to its initial
    # inertial orientation.  The hub has moved in true anomaly, so the lower
    # arm is no longer radial except at perilune.
    endpoint_x_km = radius_km * math.cos(true_anomaly) - lower_arm_km
    endpoint_y_km = radius_km * math.sin(true_anomaly)
    endpoint_radius_km = math.hypot(endpoint_x_km, endpoint_y_km)

    lunar_rotation_period_s = 27.321661 * 86400.0
    lunar_rotation_rad_s = 2.0 * math.pi / lunar_rotation_period_s
    endpoint_inertial_angle = math.atan2(endpoint_y_km, endpoint_x_km)
    moon_fixed_angle = endpoint_inertial_angle - lunar_rotation_rad_s * elapsed_s
    groundtrack_arc_km = lunar_radius_km * moon_fixed_angle

    semilatus_km = semimajor_km * (1.0 - eccentricity**2)
    specific_angular_momentum_km2_s = math.sqrt(
        lunar_mu_km3_s2 * semilatus_km
    )
    hub_radial_speed_km_s = (
        lunar_mu_km3_s2
        / specific_angular_momentum_km2_s
        * eccentricity
        * math.sin(true_anomaly)
    )
    hub_tangential_speed_km_s = specific_angular_momentum_km2_s / radius_km
    hub_vx_km_s = (
        hub_radial_speed_km_s * math.cos(true_anomaly)
        - hub_tangential_speed_km_s * math.sin(true_anomaly)
    )
    hub_vy_km_s = (
        hub_radial_speed_km_s * math.sin(true_anomaly)
        + hub_tangential_speed_km_s * math.cos(true_anomaly)
    )
    tether_spin_rad_s = 2.0 * math.pi / spin_period_s
    endpoint_vx_km_s = hub_vx_km_s
    endpoint_vy_km_s = hub_vy_km_s - tether_spin_rad_s * lower_arm_km
    surface_vx_km_s = -lunar_rotation_rad_s * endpoint_y_km
    surface_vy_km_s = lunar_rotation_rad_s * endpoint_x_km
    relative_speed_m_s = 1000.0 * math.hypot(
        endpoint_vx_km_s - surface_vx_km_s,
        endpoint_vy_km_s - surface_vy_km_s,
    )
    return (
        radius_km - lunar_radius_km,
        endpoint_radius_km - lunar_radius_km,
        groundtrack_arc_km,
        relative_speed_m_s,
    )


def same_pass_phasing_screen(
    assumptions: DareBuildoutAssumptions | None = None,
) -> tuple[SamePassPhasingScreen, ...]:
    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    geometry = evaluate_dare_ports(0.8)
    exchange = shuttle_exchange_ledger(assumptions)

    cases = (
        (
            "coincident_upper_plus_single_20t_lower_pickup",
            1,
            1,
            1,
            "conditional_with_20t_lower_terminal",
            (
                "combine the 19.61 t reset mass into one lower event exactly "
                "opposite the upper capture; this invokes the 20 t lower-terminal "
                "structural branch and cannot rely on simultaneous success"
            ),
        ),
        (
            "upper_capture_plus_two_10t_lunar_pickups",
            1,
            2,
            2,
            "not_same_site_reference_pickup",
            (
                "the second packet would need a geographically staged site or a "
                "high-velocity ballistic intercept; one spin later is not the "
                "same near-stationary surface interface"
            ),
        ),
        (
            "steady_state_40t_four_port_exchange",
            exchange.upper_events_per_cycle,
            exchange.lower_events_per_cycle,
            max(exchange.upper_events_per_cycle, exchange.lower_events_per_cycle),
            "not_closed_with_current_single_terminal",
            (
                "pipeline different shuttles and packets; requires parallel lower "
                "terminals, more handled mass, or multiple passages because the "
                "reference lower-tip geometry degrades across eight phases"
            ),
        ),
    )
    rows: list[SamePassPhasingScreen] = []
    for case_id, upper_events, lower_events, phases, status, architecture in cases:
        elapsed_periods = phases - 1
        elapsed_s = elapsed_periods * geometry.spin_period_seconds
        (
            hub_altitude_km,
            lower_tip_altitude_km,
            groundtrack_arc_km,
            lower_tip_relative_speed_m_s,
        ) = _two_body_endpoint_state_after_integer_spins(
            elapsed_s,
            geometry.spin_period_seconds,
            geometry.lower_arm_km,
        )
        rows.append(
            SamePassPhasingScreen(
                case_id=case_id,
                upper_events=upper_events,
                lower_events=lower_events,
                minimum_rotor_phases_with_paired_ends=phases,
                elapsed_spin_periods=elapsed_periods,
                elapsed_seconds=elapsed_s,
                final_screened_hub_altitude_km=hub_altitude_km,
                final_screened_lower_tip_altitude_km=lower_tip_altitude_km,
                final_moon_fixed_groundtrack_shift_deg=math.degrees(
                    groundtrack_arc_km / 1737.4
                ),
                final_moon_fixed_groundtrack_shift_km=groundtrack_arc_km,
                final_lower_tip_relative_speed_m_s=lower_tip_relative_speed_m_s,
                conditional_same_pass_status=status,
                required_architecture=architecture,
            )
        )
    return tuple(rows)


def buildout_phases(
    assumptions: DareBuildoutAssumptions | None = None,
) -> tuple[BuildoutPhase, ...]:
    assumptions = assumptions or DareBuildoutAssumptions()
    assumptions.validate()
    cadences = {row.cadence_label: row for row in buildout_cadence_screen(assumptions)}
    risk_output = (
        assumptions.risk_oxygen_train_count
        * assumptions.oxygen_train_output_t_per_year
    )
    risk_power = (
        assumptions.risk_oxygen_train_count
        * assumptions.oxygen_train_operating_power_kw
    )
    monthly = cadences["monthly"]
    risk_plant_mass_t = (
        assumptions.risk_oxygen_train_count * assumptions.oxygen_train_mass_t
    )
    tether_capital = initial_tether_capital(assumptions)
    monthly_cumulative_t = (
        assumptions.risk_reduction_payload_t
        + max(0.0, monthly.oxygen_plant_mass_t - risk_plant_mass_t)
        + max(
            0.0,
            monthly.surface_power_mass_reference_t
            - assumptions.risk_surface_power_hardware_t,
        )
        + max(
            0.0,
            tether_capital.installed_lunar_orbit_reference_t
            - assumptions.risk_orbital_depot_hardware_t,
        )
        + assumptions.tether_surface_receiver_t
        + assumptions.shuttle_all_up_t
    )
    system_offset_t = monthly_cumulative_t - monthly.total_installed_mass_proxy_t
    phases = [
        BuildoutPhase(
            phase_id="prospecting",
            cumulative_destination_payload_t=assumptions.prospecting_payload_t,
            incremental_destination_payload_t=assumptions.prospecting_payload_t,
            equivalent_delivery_count=math.ceil(
                assumptions.prospecting_payload_t
                / assumptions.prospecting_lander_payload_t
            ),
            oxygen_capacity_t_per_year=0.0,
            oxygen_plant_power_kw=0.0,
            tether_capture_cycles_per_year=0.0,
            net_leo_lox_t_per_year=0.0,
            role="map volatiles, geotechnics, illumination, traffic corridors, and landing dispersion",
            gate="select a site only after volatile yield and surface-power availability agree",
        ),
        BuildoutPhase(
            phase_id="risk_reduction_100t",
            cumulative_destination_payload_t=assumptions.risk_reduction_payload_t,
            incremental_destination_payload_t=(
                assumptions.risk_reduction_payload_t
                - assumptions.prospecting_payload_t
            ),
            equivalent_delivery_count=math.ceil(
                (assumptions.risk_reduction_payload_t - assumptions.prospecting_payload_t)
                / assumptions.risk_reduction_increment_lander_payload_t
            ),
            oxygen_capacity_t_per_year=risk_output,
            oxygen_plant_power_kw=risk_power,
            tether_capture_cycles_per_year=0.0,
            net_leo_lox_t_per_year=0.0,
            role="two oxygen trains, reusable-lander article, surface/orbit depot prototypes, power, excavation, and autonomy",
            gate="21 t/y plant is demonstration scale; it cannot sustain monthly shuttle export",
        ),
        BuildoutPhase(
            phase_id="initial_tether_monthly",
            cumulative_destination_payload_t=monthly_cumulative_t,
            incremental_destination_payload_t=(
                monthly_cumulative_t - assumptions.risk_reduction_payload_t
            ),
            equivalent_delivery_count=math.ceil(
                (
                    monthly_cumulative_t
                    - assumptions.risk_reduction_payload_t
                )
                / assumptions.shuttle_all_up_t
            ),
            oxygen_capacity_t_per_year=(
                monthly.oxygen_train_count
                * assumptions.oxygen_train_output_t_per_year
            ),
            oxygen_plant_power_kw=monthly.oxygen_plant_power_mw * 1000.0,
            tether_capture_cycles_per_year=monthly.cycles_per_year,
            net_leo_lox_t_per_year=monthly.net_lox_delivered_to_leo_t_per_year,
            role="import expansion hardware while exporting lunar LOX through a matched 40 t four-port exchange",
            gate="tether must be conventionally emplaced before it can reduce surface logistics",
        ),
    ]
    prior_cumulative_t = monthly_cumulative_t
    for label in ("weekly", "daily", "every_orbit"):
        row = cadences[label]
        cumulative_t = row.total_installed_mass_proxy_t + system_offset_t
        incremental_t = cumulative_t - prior_cumulative_t
        phases.append(
            BuildoutPhase(
                phase_id=f"scale_{label}",
                cumulative_destination_payload_t=cumulative_t,
                incremental_destination_payload_t=incremental_t,
                equivalent_delivery_count=math.ceil(
                    incremental_t / shuttle_exchange_ledger(assumptions).inbound_useful_cargo_t
                    - 1e-12
                ),
                oxygen_capacity_t_per_year=(
                    row.oxygen_train_count
                    * assumptions.oxygen_train_output_t_per_year
                ),
                oxygen_plant_power_kw=row.oxygen_plant_power_mw * 1000.0,
                tether_capture_cycles_per_year=row.cycles_per_year,
                net_leo_lox_t_per_year=row.net_lox_delivered_to_leo_t_per_year,
                role=f"scale matched exchange to {label.replace('_', ' ')} cadence",
                gate=row.binding_gate,
            )
        )
        prior_cumulative_t = cumulative_t
    return tuple(phases)
