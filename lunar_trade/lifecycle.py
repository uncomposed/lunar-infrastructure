"""Lifecycle equivalent-mass-to-LEO screens for staged lunar infrastructure.

This module does not claim a launch-cost or trajectory solution.  It converts
the mature network's burn ledger into auditable capability payback screens and
keeps three different mechanisms separate:

* lunar oxygen displaces imported oxidizer and every upstream tonne required
  to move that oxidizer;
* a lunar tether displaces propulsive descent for inbound hardware and only
  receives lunar-capture credit when a solved capture-assist interface is
  supplied explicitly;
* an Earth-orbit tether displaces the chemical TLI stage.

The primary boundary is Earth-origin mass delivered to a 400 km reference LEO.
Earth-ascent propellant is retained only as a secondary launcher sensitivity.
Lunar rock is available ballast and is never counted as Earth-origin mass.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math

from .network import (
    EARTH_MU_KM3_S2,
    EARTH_RADIUS_KM,
    earth_tether_closure,
    earth_transfer_departure_dv_m_s,
)
from .network_models import ArchitectureResult, NetworkScenario


@dataclass(frozen=True)
class LifecycleAssumptions:
    """Exposed first-pass assumptions for lifecycle capability payback."""

    oxidizer_mass_fraction: float = 0.78
    lunar_oxygen_system_earth_mass_t: float = 200.0
    lunar_oxygen_replacement_fraction_per_year: float = 0.05
    lunar_oxygen_specific_output_t_per_t_system_year: float | None = 10.0
    reference_leo_altitude_km: float = 400.0
    reference_leo_inclination_deg: float = 28.5
    earth_fuel_reserve_and_loss_fraction: float = 0.05
    lunar_lox_delivery_loss_fraction: float = 0.02
    oxygen_shuttle_payload_t: float = 500.0
    oxygen_shuttle_dry_fraction_of_payload: float = 0.08
    oxygen_shuttle_service_life_cycles: float = 100.0
    oxygen_shuttle_turnaround_days: float = 19.0

    # Hoyt's 1999 first-order 2.5 t Lunavator scales to about 160.6 t for a
    # 15 t event when the tether and central facility are Earth supplied and
    # the counterbalance is acquired from lunar material.  Rounded to 161 t.
    lunar_tether_earth_mass_t: float = 161.0
    # Hoyt's separate 15 t counterbalance scales by the same 15/2.5 event-mass
    # ratio to 90 t.  This is a lunar production/allocation requirement, not
    # an Earth-origin burden.
    lunar_tether_isru_counterbalance_t: float = 90.0
    lunar_tether_receiver_earth_mass_t: float = 20.0
    lunar_tether_replacement_fraction_per_year: float = 0.02
    tether_terminal_kit_fraction_of_payload: float = 0.05
    lander_payload_t: float = 15.0
    reusable_lander_dry_fraction_of_payload: float = 9.8 / 15.0
    reusable_lander_service_life_cycles: float = 100.0
    reusable_lander_turnaround_days: float = 2.0
    reusable_lander_propellant_capacity_t: float = 24.6
    # Until a tank-level mass model exists, added capacity conservatively
    # inherits the reference vehicle's 9.8/24.6 dry-mass/capacity ratio.  This
    # charges associated tank, insulation, feed, and support structure rather
    # than adding propellant volume for free.
    reusable_lander_incremental_dry_mass_per_added_capacity: float = 9.8 / 24.6
    minimum_lander_propellant_reserve_fraction: float = 0.05
    expendable_lander_dry_fraction_of_payload: float = 5.2 / 31.0
    lander_oxidizer_mass_fraction: float = 6.0 / 7.0
    propulsive_descent_dv_m_s: float = 1_800.0
    propulsive_ascent_dv_m_s: float = 1_800.0
    tether_residual_descent_dv_m_s: float = 300.0
    lander_isp_s: float = 450.0
    lunar_tether_reset_days: float = 1.0
    lunar_delivery_operating_days_per_year: float = 350.0
    available_lunar_tether_counterflow_t_per_year: float | None = None

    earth_tether_energy_efficiency: float = 0.95
    earth_tether_angular_efficiency: float = 0.95
    earth_tether_mass_ratio: float = 10.0
    earth_tether_replacement_fraction_per_year: float = 0.02
    earth_tether_tli_stack_mass_per_useful_cargo: float = 1.10
    earth_tether_reference_event_useful_cargo_t: float = 50.0
    earth_tether_service_life_years: float = 10.0
    available_earth_tether_recharge_launch_t_per_year: float | None = None
    earth_to_leo_effective_dv_m_s: float = 9_400.0
    earth_to_leo_effective_isp_s: float = 360.0
    tli_stage_dry_mass_per_propellant_mass: float = 0.08
    lunar_capture_stage_dry_mass_per_propellant_mass: float = 0.10
    earth_handoff_stage_dry_mass_per_propellant_mass: float = 0.08
    # None charges the network architecture's ordinary lunar-insertion burn.
    # A candidate tether orbit may override that burn with its solved capture
    # requirement; zero is reserved for an explicitly solved direct catch.
    lunar_tether_capture_dv_m_s: float | None = None
    lunar_tether_tip_speed_km_s: float = 1.8926272233901218
    lunar_tether_spin_recovery_efficiency: float = 0.80
    target_payback_years: float = 3.0

    def validate(self) -> None:
        if not 0.0 < self.oxidizer_mass_fraction < 1.0:
            raise ValueError("Oxidizer mass fraction must be between zero and one")
        if any(
            value < 0.0 or value > 1.0
            for value in (
                self.lunar_oxygen_replacement_fraction_per_year,
                self.lunar_tether_replacement_fraction_per_year,
                self.tether_terminal_kit_fraction_of_payload,
                self.earth_tether_replacement_fraction_per_year,
                self.minimum_lander_propellant_reserve_fraction,
                self.lunar_tether_spin_recovery_efficiency,
                self.earth_fuel_reserve_and_loss_fraction,
                self.lunar_lox_delivery_loss_fraction,
            )
        ):
            raise ValueError("Replacement fractions must be between zero and one")
        if not 0.0 < self.lander_oxidizer_mass_fraction < 1.0:
            raise ValueError(
                "Lander oxidizer mass fraction must be between zero and one"
            )
        if not 0.0 < self.earth_tether_energy_efficiency <= 1.0:
            raise ValueError("Earth-tether energy efficiency must be in (0, 1]")
        if not 0.0 < self.earth_tether_angular_efficiency <= 1.0:
            raise ValueError("Earth-tether angular efficiency must be in (0, 1]")
        positive = (
            self.lunar_oxygen_system_earth_mass_t,
            self.lunar_tether_earth_mass_t,
            self.lunar_tether_isru_counterbalance_t,
            self.lunar_tether_receiver_earth_mass_t,
            self.lander_payload_t,
            self.reusable_lander_dry_fraction_of_payload,
            self.reusable_lander_service_life_cycles,
            self.reusable_lander_turnaround_days,
            self.reusable_lander_propellant_capacity_t,
            self.reusable_lander_incremental_dry_mass_per_added_capacity,
            self.expendable_lander_dry_fraction_of_payload,
            self.propulsive_descent_dv_m_s,
            self.propulsive_ascent_dv_m_s,
            self.lander_isp_s,
            self.lunar_tether_reset_days,
            self.lunar_delivery_operating_days_per_year,
            self.earth_tether_mass_ratio,
            self.earth_tether_tli_stack_mass_per_useful_cargo,
            self.earth_tether_reference_event_useful_cargo_t,
            self.earth_tether_service_life_years,
            self.earth_to_leo_effective_dv_m_s,
            self.earth_to_leo_effective_isp_s,
            self.lunar_tether_tip_speed_km_s,
            self.target_payback_years,
            self.reference_leo_altitude_km,
            self.oxygen_shuttle_payload_t,
            self.oxygen_shuttle_dry_fraction_of_payload,
            self.oxygen_shuttle_service_life_cycles,
            self.oxygen_shuttle_turnaround_days,
        )
        if any(value <= 0.0 for value in positive):
            raise ValueError(
                "Lifecycle masses, performance, and payback horizon must be positive"
            )
        if self.tether_residual_descent_dv_m_s < 0.0:
            raise ValueError("Residual tether descent delta-v cannot be negative")
        if self.tether_residual_descent_dv_m_s >= self.propulsive_descent_dv_m_s:
            raise ValueError(
                "Tether residual delta-v must improve on propulsive descent"
            )
        if self.earth_tether_tli_stack_mass_per_useful_cargo < 1.0:
            raise ValueError("TLI stack mass cannot be less than useful cargo mass")
        if any(
            value < 0.0
            for value in (
                self.tli_stage_dry_mass_per_propellant_mass,
                self.lunar_capture_stage_dry_mass_per_propellant_mass,
                self.earth_handoff_stage_dry_mass_per_propellant_mass,
            )
        ):
            raise ValueError("Transfer-stage dry-mass ratios cannot be negative")
        if not 0.0 <= self.reference_leo_inclination_deg <= 180.0:
            raise ValueError("Reference LEO inclination must be in [0, 180] degrees")
        optional_nonnegative = (
            self.lunar_oxygen_specific_output_t_per_t_system_year,
            self.available_lunar_tether_counterflow_t_per_year,
            self.available_earth_tether_recharge_launch_t_per_year,
            self.lunar_tether_capture_dv_m_s,
        )
        if any(value is not None and value < 0.0 for value in optional_nonnegative):
            raise ValueError("Optional lifecycle capacities cannot be negative")


@dataclass(frozen=True)
class OxygenCadenceScreen:
    cycles_per_year: float
    earth_oxidizer_avoided_lunar_side_t_per_year: float
    earth_oxidizer_avoided_with_earth_depots_t_per_year: float
    annual_replacement_t: float
    lunar_side_net_earth_mass_savings_t_per_year: float
    extended_net_earth_mass_savings_t_per_year: float
    conditional_lunar_side_payback_years: float
    conditional_extended_payback_years: float
    required_lunar_oxygen_output_t_per_year: float
    required_lunar_oxygen_output_with_earth_depots_t_per_year: float
    minimum_specific_output_t_per_t_system_year: float
    minimum_specific_output_with_earth_depots_t_per_t_system_year: float
    modeled_production_capacity_t_per_year: float | None
    production_capacity_status: str
    extended_production_capacity_status: str
    qualified_lunar_side_payback_years: float
    qualified_extended_payback_years: float


@dataclass(frozen=True)
class LunarDeliveryAlternativeScreen:
    alternative: str
    propellant_supply_mode: str
    inbound_hardware_t_per_year: float
    payload_t_per_delivery: float
    deliveries_per_year: float
    installed_earth_hardware_t: float
    initial_earth_propellant_stock_t: float
    earth_dry_hardware_flow_t_per_year: float
    earth_propellant_t_per_year: float
    earth_oxidizer_t_per_year: float
    earth_fuel_t_per_year: float
    lunar_propellant_t_per_year: float
    total_propellant_t_per_year: float
    recurring_earth_burden_t_per_year: float
    required_outbound_counterflow_t_per_year: float
    orbital_lox_demand_t_per_year: float
    lunar_lox_delivered_to_orbit_t_per_year: float
    orbital_lox_delivery_mode: str
    orbital_lox_delivery_closed: bool
    installed_vehicle_count: int
    vehicle_dry_mass_t: float
    incremental_tank_system_dry_mass_t: float
    total_propellant_capacity_t: float
    maximum_events_per_year: float
    cadence_feasible: bool
    maximum_lox_loaded_t: float
    maximum_fuel_loaded_t: float
    lox_tank_capacity_t: float
    fuel_tank_capacity_t: float
    tank_reserve_closed: bool
    counterflow_capacity_status: str
    execution_closed: bool


@dataclass(frozen=True)
class LunarTetherComparisonScreen:
    comparison_lander: str
    propellant_supply_mode: str
    inbound_hardware_t_per_year: float
    tether_incremental_installed_earth_mass_t: float
    tether_incremental_initial_earth_mass_t: float
    recurring_earth_mass_savings_t_per_year: float
    conditional_payback_years: float
    payback_years: float
    lander_cumulative_earth_burden_at_horizon_t: float
    tether_cumulative_earth_burden_at_horizon_t: float
    comparison_mass_flow_closed: bool


@dataclass(frozen=True)
class EarthTetherThroughputScreen:
    cargo_class: str
    useful_inbound_cargo_t_per_year: float
    useful_cargo_t_per_event: float
    tli_stack_mass_per_useful_cargo: float
    tli_throw_mass_t_per_year: float
    tli_throw_mass_t_per_event: float
    throw_events_per_year: float
    installed_earth_mass_t: float
    annual_replacement_t: float
    recharge_catch_t_per_event: float
    recharge_catch_t_per_year: float
    recharge_surface_launch_t_per_event: float
    recharge_surface_launch_t_per_year: float
    tli_propellant_avoided_per_t_thrown: float
    earth_mass_saved_per_t_thrown_before_earth_orbit_lox: float
    earth_mass_saved_per_t_thrown_after_earth_orbit_lox: float
    net_earth_mass_savings_before_earth_orbit_lox_t_per_year: float
    net_earth_mass_savings_after_earth_orbit_lox_t_per_year: float
    simple_payback_years_before_earth_orbit_lox: float
    simple_payback_years_after_earth_orbit_lox: float
    conditional_lifecycle_payback_years_before_earth_orbit_lox: float
    conditional_lifecycle_payback_years_after_earth_orbit_lox: float
    qualified_payback_years_before_earth_orbit_lox: float
    qualified_payback_years_after_earth_orbit_lox: float
    conditional_target_payback_useful_cargo_t_per_year_before_earth_orbit_lox: float
    conditional_target_payback_useful_cargo_t_per_year_after_earth_orbit_lox: float
    maximum_throw_events_per_year: float
    maximum_useful_cargo_t_per_year: float
    reset_feasible: bool
    recharge_capacity_status: str
    throughput_feasible: bool


@dataclass(frozen=True)
class EarthLaunchBurden:
    lunar_interface_payload_t: float
    lunar_capture_stage_dry_t: float
    lunar_capture_propellant_t: float
    tli_stage_dry_t: float
    tli_propellant_t: float
    earth_handoff_stage_dry_t: float
    earth_handoff_propellant_t: float
    leo_stack_t: float
    earth_dry_hardware_to_leo_t: float
    earth_oxidizer_to_leo_t: float
    earth_fuel_to_leo_t: float
    lunar_oxidizer_loaded_in_earth_orbit_t: float
    earth_origin_mass_to_leo_t: float
    earth_to_leo_propellant_t: float
    earth_surface_wet_mass_t: float


@dataclass(frozen=True)
class EndToEndArchitectureScreen:
    architecture: str
    inbound_equipment_t_per_year: float
    uses_lunar_oxygen: bool
    uses_lunar_tether: bool
    uses_earth_tether: bool
    uses_lunar_lox_at_earth_orbit: bool
    annual_earth_mass_at_lunar_interface_t: float
    annual_earth_tether_carrier_t: float
    annual_earth_tether_replacement_t: float
    annual_lunar_oxygen_t: float
    lunar_oxygen_capacity_t_per_year: float
    oxygen_capacity_status: str
    initial_lunar_isru_counterbalance_t: float
    annual_lunar_ballast_counterflow_t: float
    annual_earth_origin_mass_to_leo_t: float
    annual_earth_dry_hardware_to_leo_t: float
    annual_earth_oxidizer_to_leo_t: float
    annual_earth_fuel_to_leo_t: float
    annual_lunar_oxidizer_loaded_in_earth_orbit_t: float
    initial_earth_origin_mass_to_leo_t: float
    annual_earth_origin_mass_to_leo_saved_vs_expendable_t: float
    leo_mass_payback_vs_expendable_years: float
    annual_earth_surface_wet_mass_t: float
    annual_earth_to_leo_propellant_t: float
    annual_tli_stage_dry_t: float
    annual_tli_propellant_t: float
    annual_lunar_capture_stage_dry_t: float
    annual_lunar_capture_propellant_t: float
    initial_earth_surface_wet_mass_t: float
    annual_earth_surface_wet_mass_saved_vs_expendable_t: float
    conditional_payback_vs_expendable_years: float
    earth_tether_recharge_launch_t_per_year: float
    earth_tether_recharge_fraction_of_lunar_exports: float
    lunar_transport_cadence_status: str
    earth_tether_cadence_status: str
    oxygen_shuttle_cadence_status: str
    notes: tuple[str, ...]


@dataclass(frozen=True)
class TetherMismatchPerturbation:
    mismatch_fraction: float
    imbalance_mass_t_per_event: float
    recovery_energy_kwh_per_event: float
    recovery_energy_mwh_per_year: float


@dataclass(frozen=True)
class TetherTaperPerturbation:
    material_specific_strength_mj_per_kg: float
    safety_factor: float
    ideal_root_to_tip_area_ratio: float


@dataclass(frozen=True)
class LunarOxygenDepotDeliveryScreen:
    destination: str
    reference_leo_altitude_km: float
    reference_leo_inclination_deg: float
    lunar_lox_supplies_return_oxidizer: bool
    shuttle_payload_lox_t_per_cycle: float
    shuttle_dry_t: float
    cycles_per_year: float
    gross_lunar_lox_departure_t_per_year: float
    lunar_departure_lox_consumed_t_per_year: float
    lunar_lox_used_as_return_oxidizer_t_per_year: float
    net_lunar_lox_delivered_t_per_year: float
    earth_fuel_to_leo_t_per_year: float
    earth_oxidizer_to_leo_t_per_year: float
    earth_hardware_to_leo_t_per_year: float
    total_earth_origin_mass_to_leo_t_per_year: float
    earth_origin_mass_to_leo_per_net_lox_t: float
    initial_shuttle_mass_to_leo_t: float
    initial_depot_mass_to_leo_t: float
    initial_total_mass_to_leo_t: float
    cadence_status: str
    oxygen_mass_closed: bool


def _payback_years(installed_mass_t: float, net_savings_t_per_year: float) -> float:
    if net_savings_t_per_year <= 0.0:
        return math.inf
    return installed_mass_t / net_savings_t_per_year


def _service_life_payback_years(
    installed_mass_t: float,
    net_savings_t_per_year: float,
    service_life_years: float,
) -> float:
    """Pay back capital while charging complete replacements at end of life."""

    simple = _payback_years(installed_mass_t, net_savings_t_per_year)
    if simple <= service_life_years:
        return simple
    # If one asset cannot repay itself during its own life, identical periodic
    # replacements repeat the same deficit and cumulative payback never occurs.
    return math.inf


def _burns(architecture: ArchitectureResult):
    if architecture.shuttle_burns is None:
        raise ValueError(
            "Lifecycle screens require a reusable architecture burn ledger"
        )
    return architecture.shuttle_burns


def screen_lunar_oxygen(
    architecture: ArchitectureResult,
    cycles_per_year: float,
    assumptions: LifecycleAssumptions | None = None,
) -> OxygenCadenceScreen:
    """Screen local oxygen first at the Moon, then extended to Earth depots.

    The lunar-side screen credits only oxidizer in the loaded lunar-departure
    burn.  The extended screen additionally credits oxidizer in the current
    Earth-depot load.  It does not credit launch staging or tanker leverage, so
    this is a conservative mass-at-depot comparison rather than launch mass.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if cycles_per_year < 0.0:
        raise ValueError("Cadence cannot be negative")
    burns = _burns(architecture)
    lunar_avoided = (
        cycles_per_year
        * assumptions.oxidizer_mass_fraction
        * burns.lunar_depot_propellant_t_per_cycle
    )
    earth_depot_avoided = (
        cycles_per_year
        * assumptions.oxidizer_mass_fraction
        * burns.earth_depot_propellant_t_per_cycle
    )
    replacement = (
        assumptions.lunar_oxygen_system_earth_mass_t
        * assumptions.lunar_oxygen_replacement_fraction_per_year
    )
    lunar_net = lunar_avoided - replacement
    extended_net = lunar_avoided + earth_depot_avoided - replacement
    required_output = lunar_avoided
    extended_required_output = lunar_avoided + earth_depot_avoided
    specific_output = required_output / assumptions.lunar_oxygen_system_earth_mass_t
    extended_specific_output = (
        extended_required_output / assumptions.lunar_oxygen_system_earth_mass_t
    )
    capacity = (
        None
        if assumptions.lunar_oxygen_specific_output_t_per_t_system_year is None
        else assumptions.lunar_oxygen_system_earth_mass_t
        * assumptions.lunar_oxygen_specific_output_t_per_t_system_year
    )
    if capacity is None:
        capacity_status = "unverified"
    elif capacity + 1e-12 >= required_output:
        capacity_status = "closed"
    else:
        capacity_status = "insufficient"
    if capacity is None:
        extended_capacity_status = "unverified"
    elif capacity + 1e-12 >= extended_required_output:
        extended_capacity_status = "closed"
    else:
        extended_capacity_status = "insufficient"
    lunar_payback = _payback_years(
        assumptions.lunar_oxygen_system_earth_mass_t, lunar_net
    )
    extended_payback = _payback_years(
        assumptions.lunar_oxygen_system_earth_mass_t, extended_net
    )
    return OxygenCadenceScreen(
        cycles_per_year=cycles_per_year,
        earth_oxidizer_avoided_lunar_side_t_per_year=lunar_avoided,
        earth_oxidizer_avoided_with_earth_depots_t_per_year=(
            lunar_avoided + earth_depot_avoided
        ),
        annual_replacement_t=replacement,
        lunar_side_net_earth_mass_savings_t_per_year=lunar_net,
        extended_net_earth_mass_savings_t_per_year=extended_net,
        conditional_lunar_side_payback_years=lunar_payback,
        conditional_extended_payback_years=extended_payback,
        required_lunar_oxygen_output_t_per_year=required_output,
        required_lunar_oxygen_output_with_earth_depots_t_per_year=(
            extended_required_output
        ),
        minimum_specific_output_t_per_t_system_year=specific_output,
        minimum_specific_output_with_earth_depots_t_per_t_system_year=(
            extended_specific_output
        ),
        modeled_production_capacity_t_per_year=capacity,
        production_capacity_status=capacity_status,
        extended_production_capacity_status=extended_capacity_status,
        qualified_lunar_side_payback_years=(
            lunar_payback if capacity_status == "closed" else math.inf
        ),
        qualified_extended_payback_years=(
            extended_payback if extended_capacity_status == "closed" else math.inf
        ),
    )


def _propellant_per_postburn_mass(delta_v_m_s: float, isp_s: float) -> float:
    return math.exp(delta_v_m_s / (isp_s * 9.80665)) - 1.0


def _chemical_stage(
    delivered_mass_t: float,
    delta_v_m_s: float,
    isp_s: float,
    dry_mass_per_propellant_mass: float,
) -> tuple[float, float, float]:
    """Return stage dry, propellant, and preburn mass for one idealized leg.

    Stage dry mass is proportional to loaded propellant. Solving the dry-mass
    feedback explicitly keeps tank/engine mass from becoming a free input.
    """

    if delivered_mass_t < 0.0:
        raise ValueError("Delivered mass cannot be negative")
    ratio = _propellant_per_postburn_mass(delta_v_m_s, isp_s)
    denominator = 1.0 - ratio * dry_mass_per_propellant_mass
    if denominator <= 0.0:
        raise ValueError("Chemical-stage dry-mass feedback does not converge")
    propellant_t = ratio * delivered_mass_t / denominator
    dry_t = dry_mass_per_propellant_mass * propellant_t
    return dry_t, propellant_t, delivered_mass_t + dry_t + propellant_t


def _circular_orbit_raise_dv_m_s(
    initial_altitude_km: float, final_altitude_km: float
) -> float:
    """Two-impulse Hohmann delta-v between circular Earth orbits."""

    if initial_altitude_km < 0.0 or final_altitude_km < initial_altitude_km:
        raise ValueError("Orbit-raise altitudes are invalid")
    if final_altitude_km == initial_altitude_km:
        return 0.0
    r1 = EARTH_RADIUS_KM + initial_altitude_km
    r2 = EARTH_RADIUS_KM + final_altitude_km
    transfer_a = 0.5 * (r1 + r2)
    v1 = math.sqrt(EARTH_MU_KM3_S2 / r1)
    v2 = math.sqrt(EARTH_MU_KM3_S2 / r2)
    transfer_perigee = math.sqrt(EARTH_MU_KM3_S2 * (2.0 / r1 - 1.0 / transfer_a))
    transfer_apogee = math.sqrt(EARTH_MU_KM3_S2 * (2.0 / r2 - 1.0 / transfer_a))
    return 1_000.0 * ((transfer_perigee - v1) + (v2 - transfer_apogee))


def screen_earth_launch_burden(
    lunar_interface_payload_t: float,
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    *,
    avoids_tli_burn: bool = False,
    avoids_lunar_capture_burn: bool = False,
    lunar_capture_dv_m_s: float | None = None,
    lunar_interface_earth_oxidizer_t: float = 0.0,
    lunar_interface_earth_fuel_t: float = 0.0,
    earth_orbit_oxidizer_source: str = "earth",
    requires_earth_tether_handoff_raise: bool = False,
    assumptions: LifecycleAssumptions | None = None,
) -> EarthLaunchBurden:
    """Propagate Earth-origin mass backward from the lunar interface.

    The primary result is Earth-origin mass injected into reference LEO.  Fuel
    is always Earth-derived in this LOX-only model.  Transfer oxidizer can be
    Earth-derived or lunar LOX already delivered to Earth orbit.  The effective
    Earth-ascent result is retained as a secondary sensitivity only.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    burns = _burns(architecture)
    if lunar_interface_payload_t < 0.0:
        raise ValueError("Lunar-interface payload cannot be negative")
    if lunar_capture_dv_m_s is not None and lunar_capture_dv_m_s < 0.0:
        raise ValueError("Lunar capture delta-v cannot be negative")
    if avoids_lunar_capture_burn and lunar_capture_dv_m_s is not None:
        raise ValueError(
            "Specify either an avoided capture burn or an explicit capture delta-v"
        )
    if earth_orbit_oxidizer_source not in {"earth", "lunar"}:
        raise ValueError("Earth-orbit oxidizer source must be earth or lunar")
    if (
        lunar_interface_earth_oxidizer_t < 0.0
        or lunar_interface_earth_fuel_t < 0.0
        or lunar_interface_earth_oxidizer_t + lunar_interface_earth_fuel_t
        > lunar_interface_payload_t + 1e-12
    ):
        raise ValueError("Invalid lunar-interface propellant provenance")

    if avoids_lunar_capture_burn:
        capture_dry_t = 0.0
        capture_propellant_t = 0.0
        tli_delivered_t = lunar_interface_payload_t
    else:
        capture_dry_t, capture_propellant_t, tli_delivered_t = _chemical_stage(
            lunar_interface_payload_t,
            (
                burns.lunar_insertion_dv_m_s
                if lunar_capture_dv_m_s is None
                else lunar_capture_dv_m_s
            ),
            scenario.shuttle_isp_s,
            assumptions.lunar_capture_stage_dry_mass_per_propellant_mass,
        )

    if avoids_tli_burn:
        tli_dry_t = 0.0
        tli_propellant_t = 0.0
        leo_stack_t = tli_delivered_t
    else:
        tli_dry_t, tli_propellant_t, earth_departure_stack_t = _chemical_stage(
            tli_delivered_t,
            earth_transfer_departure_dv_m_s(
                replace(
                    scenario,
                    earth_handoff_altitude_km=assumptions.reference_leo_altitude_km,
                )
            ),
            scenario.shuttle_isp_s,
            assumptions.tli_stage_dry_mass_per_propellant_mass,
        )

    if avoids_tli_burn:
        earth_departure_stack_t = tli_delivered_t

    if requires_earth_tether_handoff_raise:
        handoff_dry_t, handoff_propellant_t, leo_stack_t = _chemical_stage(
            earth_departure_stack_t,
            _circular_orbit_raise_dv_m_s(
                assumptions.reference_leo_altitude_km,
                scenario.earth_handoff_altitude_km,
            ),
            scenario.shuttle_isp_s,
            assumptions.earth_handoff_stage_dry_mass_per_propellant_mass,
        )
    else:
        handoff_dry_t = 0.0
        handoff_propellant_t = 0.0
        leo_stack_t = earth_departure_stack_t

    transfer_propellant_t = (
        capture_propellant_t + tli_propellant_t + handoff_propellant_t
    )
    transfer_oxidizer_t = assumptions.oxidizer_mass_fraction * transfer_propellant_t
    transfer_fuel_t = transfer_propellant_t - transfer_oxidizer_t
    fuel_multiplier = 1.0 / (1.0 - assumptions.earth_fuel_reserve_and_loss_fraction)
    earth_fuel_to_leo_t = fuel_multiplier * (
        lunar_interface_earth_fuel_t + transfer_fuel_t
    )
    earth_oxidizer_to_leo_t = lunar_interface_earth_oxidizer_t + (
        transfer_oxidizer_t if earth_orbit_oxidizer_source == "earth" else 0.0
    )
    lunar_oxidizer_at_earth_t = (
        transfer_oxidizer_t if earth_orbit_oxidizer_source == "lunar" else 0.0
    )
    interface_dry_t = (
        lunar_interface_payload_t
        - lunar_interface_earth_oxidizer_t
        - lunar_interface_earth_fuel_t
    )
    earth_dry_to_leo_t = interface_dry_t + capture_dry_t + tli_dry_t + handoff_dry_t
    earth_origin_to_leo_t = (
        earth_dry_to_leo_t + earth_oxidizer_to_leo_t + earth_fuel_to_leo_t
    )
    earth_to_leo_propellant_t = earth_origin_to_leo_t * _propellant_per_postburn_mass(
        assumptions.earth_to_leo_effective_dv_m_s,
        assumptions.earth_to_leo_effective_isp_s,
    )
    return EarthLaunchBurden(
        lunar_interface_payload_t=lunar_interface_payload_t,
        lunar_capture_stage_dry_t=capture_dry_t,
        lunar_capture_propellant_t=capture_propellant_t,
        tli_stage_dry_t=tli_dry_t,
        tli_propellant_t=tli_propellant_t,
        earth_handoff_stage_dry_t=handoff_dry_t,
        earth_handoff_propellant_t=handoff_propellant_t,
        leo_stack_t=leo_stack_t,
        earth_dry_hardware_to_leo_t=earth_dry_to_leo_t,
        earth_oxidizer_to_leo_t=earth_oxidizer_to_leo_t,
        earth_fuel_to_leo_t=earth_fuel_to_leo_t,
        lunar_oxidizer_loaded_in_earth_orbit_t=lunar_oxidizer_at_earth_t,
        earth_origin_mass_to_leo_t=earth_origin_to_leo_t,
        earth_to_leo_propellant_t=earth_to_leo_propellant_t,
        earth_surface_wet_mass_t=earth_origin_to_leo_t + earth_to_leo_propellant_t,
    )


def _earth_to_leo_only_burden(
    leo_payload_t: float,
    assumptions: LifecycleAssumptions,
) -> float:
    return leo_payload_t * (
        1.0
        + _propellant_per_postburn_mass(
            assumptions.earth_to_leo_effective_dv_m_s,
            assumptions.earth_to_leo_effective_isp_s,
        )
    )


def screen_tether_mismatch_energy(
    exchange_mass_t_per_event: float,
    events_per_year: float,
    mismatch_fraction: float,
    assumptions: LifecycleAssumptions | None = None,
) -> TetherMismatchPerturbation:
    """Energy needed to restore spin after a fractional exchange-mass mismatch."""

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if exchange_mass_t_per_event < 0.0 or events_per_year < 0.0:
        raise ValueError("Tether exchange mass and event count cannot be negative")
    if not 0.0 <= mismatch_fraction <= 1.0:
        raise ValueError("Mismatch fraction must be between zero and one")
    imbalance_t = exchange_mass_t_per_event * mismatch_fraction
    energy_kwh = (
        0.5
        * imbalance_t
        * 1_000.0
        * (assumptions.lunar_tether_tip_speed_km_s * 1_000.0) ** 2
        / 3_600_000.0
        / assumptions.lunar_tether_spin_recovery_efficiency
    )
    return TetherMismatchPerturbation(
        mismatch_fraction=mismatch_fraction,
        imbalance_mass_t_per_event=imbalance_t,
        recovery_energy_kwh_per_event=energy_kwh,
        recovery_energy_mwh_per_year=energy_kwh * events_per_year / 1_000.0,
    )


def screen_tether_taper_ratio(
    material_specific_strength_mj_per_kg: float,
    safety_factor: float,
    assumptions: LifecycleAssumptions | None = None,
) -> TetherTaperPerturbation:
    """Ideal constant-stress rotating-tether root/tip area ratio.

    ``A_root / A_tip = exp(SF * v_tip^2 / (2 * sigma/rho))``.  This is the
    analytical no-payload, no-defect taper term; it does not determine absolute
    area or mass, which also require the catch load and material allowables.
    MJ/kg and km^2/s^2 are numerically identical.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if material_specific_strength_mj_per_kg <= 0.0 or safety_factor <= 0.0:
        raise ValueError("Specific strength and safety factor must be positive")
    ratio = math.exp(
        safety_factor
        * assumptions.lunar_tether_tip_speed_km_s**2
        / (2.0 * material_specific_strength_mj_per_kg)
    )
    return TetherTaperPerturbation(
        material_specific_strength_mj_per_kg=material_specific_strength_mj_per_kg,
        safety_factor=safety_factor,
        ideal_root_to_tip_area_ratio=ratio,
    )


def _earth_propellant_fraction(
    propellant_supply_mode: str, origin: str, assumptions: LifecycleAssumptions
) -> float:
    if propellant_supply_mode == "all_earth":
        return 1.0
    if propellant_supply_mode == "surface_lox":
        return (
            1.0 - assumptions.lander_oxidizer_mass_fraction
            if origin == "surface"
            else 1.0
        )
    if propellant_supply_mode == "surface_and_orbit_lox":
        return 1.0 - assumptions.lander_oxidizer_mass_fraction
    raise ValueError(f"Unknown propellant supply mode: {propellant_supply_mode}")


def _closed_reusable_lander_orbital_lox_cycle(
    payload_t: float,
    dry_t: float,
    descent_ratio: float,
    ascent_ratio: float,
    assumptions: LifecycleAssumptions,
) -> tuple[float, float, float, float]:
    """Close the reusable lander's self-supplied orbital-LOX loop.

    The ascent carries the oxygen needed for the following descent.  Lifting
    that oxygen increases ascent propellant; the Earth-derived ascent fuel in
    turn has to descend with the next inbound payload.  Solving the resulting
    fixed point prevents orbital LOX from appearing as a free boundary input.

    Returns ``(ascent_propellant, descent_propellant, earth_propellant,
    orbital_lox_delivered)`` per delivery.
    """

    oxidizer_fraction = assumptions.lander_oxidizer_mass_fraction
    fuel_fraction = 1.0 - oxidizer_fraction
    feedback = oxidizer_fraction * descent_ratio * fuel_fraction * ascent_ratio
    if feedback >= 1.0:
        raise ValueError("Reusable lander orbital-LOX fixed point does not converge")
    orbital_lox_t = (
        oxidizer_fraction
        * descent_ratio
        * (payload_t + dry_t + fuel_fraction * ascent_ratio * dry_t)
        / (1.0 - feedback)
    )
    ascent_propellant_t = (dry_t + orbital_lox_t) * ascent_ratio
    earth_ascent_fuel_t = fuel_fraction * ascent_propellant_t
    descent_postburn_t = payload_t + dry_t + earth_ascent_fuel_t
    descent_propellant_t = descent_postburn_t * descent_ratio
    earth_propellant_t = fuel_fraction * (ascent_propellant_t + descent_propellant_t)
    closure_error_t = oxidizer_fraction * descent_propellant_t - orbital_lox_t
    if abs(closure_error_t) > 1e-9:
        raise RuntimeError("Reusable lander orbital-LOX mass balance failed")
    return (
        ascent_propellant_t,
        descent_propellant_t,
        earth_propellant_t,
        orbital_lox_t,
    )


def screen_lunar_delivery_alternatives(
    inbound_hardware_t_per_year: float,
    propellant_supply_mode: str,
    assumptions: LifecycleAssumptions | None = None,
) -> tuple[LunarDeliveryAlternativeScreen, ...]:
    """Compare expendable lander, reusable lander, and lunar tether delivery.

    The reusable lander descends useful payload plus its dry mass and any
    Earth-origin ascent propellant that must be prepositioned at the surface.
    It then returns dry to lunar orbit.  The expendable lander consumes one dry
    vehicle per delivery.  The tether consumes a terminal guidance/landing kit
    and retains its installed orbital and receiver hardware.

    ``surface_lox`` credits lunar oxygen only to the ascent burn; descent and
    tether-terminal propellant still originate in lunar orbit and remain Earth
    sourced.  ``surface_and_orbit_lox`` closes orbital oxygen explicitly for a
    reusable lander by carrying the following descent's LOX on the preceding
    ascent.  The lunar tether allocates part of its required outbound
    counterflow to LOX.  An expendable lander cannot close this loop without a
    separate tanker, so that row is retained but marked unclosed.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if inbound_hardware_t_per_year < 0.0:
        raise ValueError("Inbound hardware flow cannot be negative")
    payload_t = assumptions.lander_payload_t
    deliveries = inbound_hardware_t_per_year / payload_t
    descent_ratio = _propellant_per_postburn_mass(
        assumptions.propulsive_descent_dv_m_s, assumptions.lander_isp_s
    )
    ascent_ratio = _propellant_per_postburn_mass(
        assumptions.propulsive_ascent_dv_m_s, assumptions.lander_isp_s
    )
    terminal_ratio = _propellant_per_postburn_mass(
        assumptions.tether_residual_descent_dv_m_s, assumptions.lander_isp_s
    )
    orbit_earth_fraction = _earth_propellant_fraction(
        propellant_supply_mode, "orbit", assumptions
    )
    surface_earth_fraction = _earth_propellant_fraction(
        propellant_supply_mode, "surface", assumptions
    )

    expendable_dry_t = payload_t * assumptions.expendable_lander_dry_fraction_of_payload
    expendable_descent_prop_t = (payload_t + expendable_dry_t) * descent_ratio
    expendable_earth_prop_t = expendable_descent_prop_t * orbit_earth_fraction
    expendable_earth_oxidizer_t = (
        0.0
        if propellant_supply_mode == "surface_and_orbit_lox"
        else expendable_descent_prop_t * assumptions.lander_oxidizer_mass_fraction
    )
    expendable_earth_fuel_t = expendable_descent_prop_t * (
        1.0 - assumptions.lander_oxidizer_mass_fraction
    )
    expendable_orbital_lox_demand_t = (
        expendable_descent_prop_t * assumptions.lander_oxidizer_mass_fraction
        if propellant_supply_mode == "surface_and_orbit_lox"
        else 0.0
    )
    expendable_orbital_lox_closed = expendable_orbital_lox_demand_t == 0.0
    expendable = LunarDeliveryAlternativeScreen(
        alternative="expendable_lander",
        propellant_supply_mode=propellant_supply_mode,
        inbound_hardware_t_per_year=inbound_hardware_t_per_year,
        payload_t_per_delivery=payload_t,
        deliveries_per_year=deliveries,
        installed_earth_hardware_t=0.0,
        initial_earth_propellant_stock_t=0.0,
        earth_dry_hardware_flow_t_per_year=expendable_dry_t * deliveries,
        earth_propellant_t_per_year=expendable_earth_prop_t * deliveries,
        earth_oxidizer_t_per_year=expendable_earth_oxidizer_t * deliveries,
        earth_fuel_t_per_year=expendable_earth_fuel_t * deliveries,
        lunar_propellant_t_per_year=(
            expendable_descent_prop_t - expendable_earth_prop_t
        )
        * deliveries,
        total_propellant_t_per_year=expendable_descent_prop_t * deliveries,
        recurring_earth_burden_t_per_year=(expendable_dry_t + expendable_earth_prop_t)
        * deliveries,
        required_outbound_counterflow_t_per_year=0.0,
        orbital_lox_demand_t_per_year=(expendable_orbital_lox_demand_t * deliveries),
        lunar_lox_delivered_to_orbit_t_per_year=0.0,
        orbital_lox_delivery_mode=(
            "not_used"
            if expendable_orbital_lox_closed
            else "external_tanker_not_modeled"
        ),
        orbital_lox_delivery_closed=expendable_orbital_lox_closed,
        installed_vehicle_count=0,
        vehicle_dry_mass_t=expendable_dry_t,
        incremental_tank_system_dry_mass_t=0.0,
        total_propellant_capacity_t=math.inf,
        maximum_events_per_year=math.inf,
        cadence_feasible=True,
        maximum_lox_loaded_t=(
            expendable_descent_prop_t * assumptions.lander_oxidizer_mass_fraction
        ),
        maximum_fuel_loaded_t=(
            expendable_descent_prop_t
            * (1.0 - assumptions.lander_oxidizer_mass_fraction)
        ),
        lox_tank_capacity_t=math.inf,
        fuel_tank_capacity_t=math.inf,
        tank_reserve_closed=True,
        counterflow_capacity_status="not_required",
        execution_closed=expendable_orbital_lox_closed,
    )

    reusable_reference_dry_t = (
        payload_t * assumptions.reusable_lander_dry_fraction_of_payload
    )

    def reusable_cycle(dry_t: float) -> tuple[float, float, float, float, str]:
        if propellant_supply_mode == "surface_and_orbit_lox":
            ascent, descent, earth, orbital_lox = (
                _closed_reusable_lander_orbital_lox_cycle(
                    payload_t,
                    dry_t,
                    descent_ratio,
                    ascent_ratio,
                    assumptions,
                )
            )
            return ascent, descent, earth, orbital_lox, "reusable_lander_self_supply"
        ascent = dry_t * ascent_ratio
        earth_ascent = ascent * surface_earth_fraction
        descent_postburn = payload_t + dry_t + earth_ascent
        descent = descent_postburn * descent_ratio
        earth_descent = descent * orbit_earth_fraction
        return ascent, descent, earth_ascent + earth_descent, 0.0, "not_used"

    # Close the small feedback between extra tank capacity and the dry mass of
    # the resized tank/insulation/feed/support system.  Capacity is split using
    # the reference mixture ratio, so the controlling LOX or fuel tank sets the
    # total capacity requirement.
    reusable_dry_t = reusable_reference_dry_t
    reusable_capacity_t = assumptions.reusable_lander_propellant_capacity_t
    reserve_multiplier = 1.0 + assumptions.minimum_lander_propellant_reserve_fraction
    oxidizer_fraction = assumptions.lander_oxidizer_mass_fraction
    fuel_fraction = 1.0 - oxidizer_fraction
    for _ in range(100):
        (
            reusable_ascent_prop_t,
            reusable_descent_prop_t,
            reusable_earth_prop_t,
            reusable_orbital_lox_t,
            reusable_orbital_lox_mode,
        ) = reusable_cycle(reusable_dry_t)
        ascent_lox_t = reusable_ascent_prop_t * oxidizer_fraction
        ascent_fuel_t = reusable_ascent_prop_t * fuel_fraction
        descent_lox_t = reusable_descent_prop_t * oxidizer_fraction
        descent_fuel_t = reusable_descent_prop_t * fuel_fraction
        carried_ascent_lox_t = (
            ascent_lox_t if propellant_supply_mode == "all_earth" else 0.0
        )
        carried_ascent_fuel_t = ascent_fuel_t
        reusable_max_lox_loaded_t = max(
            descent_lox_t + carried_ascent_lox_t,
            ascent_lox_t + reusable_orbital_lox_t,
        )
        reusable_max_fuel_loaded_t = max(
            descent_fuel_t + carried_ascent_fuel_t,
            ascent_fuel_t,
        )
        required_capacity_t = max(
            reserve_multiplier * reusable_max_lox_loaded_t / oxidizer_fraction,
            reserve_multiplier * reusable_max_fuel_loaded_t / fuel_fraction,
        )
        next_capacity_t = max(
            assumptions.reusable_lander_propellant_capacity_t,
            required_capacity_t,
        )
        next_dry_t = reusable_reference_dry_t + (
            next_capacity_t - assumptions.reusable_lander_propellant_capacity_t
        ) * assumptions.reusable_lander_incremental_dry_mass_per_added_capacity
        if (
            abs(next_capacity_t - reusable_capacity_t) < 1e-13
            and abs(next_dry_t - reusable_dry_t) < 1e-13
        ):
            reusable_capacity_t = next_capacity_t
            reusable_dry_t = next_dry_t
            break
        reusable_capacity_t = next_capacity_t
        reusable_dry_t = next_dry_t
    else:
        raise RuntimeError("Reusable lander tank-sizing fixed point did not converge")

    # Recompute the final cycle at the converged dry mass.
    (
        reusable_ascent_prop_t,
        reusable_descent_prop_t,
        reusable_earth_prop_t,
        reusable_orbital_lox_t,
        reusable_orbital_lox_mode,
    ) = reusable_cycle(reusable_dry_t)
    reusable_vehicle_count = (
        max(
            1,
            math.ceil(
                deliveries
                * assumptions.reusable_lander_turnaround_days
                / assumptions.lunar_delivery_operating_days_per_year
                - 1e-12
            ),
        )
        if deliveries > 0.0
        else 0
    )
    reusable_total_prop_t = reusable_ascent_prop_t + reusable_descent_prop_t
    ascent_lox_t = reusable_ascent_prop_t * oxidizer_fraction
    ascent_fuel_t = reusable_ascent_prop_t * fuel_fraction
    descent_lox_t = reusable_descent_prop_t * oxidizer_fraction
    descent_fuel_t = reusable_descent_prop_t * fuel_fraction
    reusable_earth_oxidizer_t = (
        reusable_total_prop_t * oxidizer_fraction
        if propellant_supply_mode == "all_earth"
        else (
            reusable_descent_prop_t * oxidizer_fraction
            if propellant_supply_mode == "surface_lox"
            else 0.0
        )
    )
    reusable_earth_fuel_t = reusable_total_prop_t * fuel_fraction
    carried_ascent_lox_t = (
        ascent_lox_t if propellant_supply_mode == "all_earth" else 0.0
    )
    carried_ascent_fuel_t = ascent_fuel_t
    reusable_max_lox_loaded_t = max(
        descent_lox_t + carried_ascent_lox_t,
        ascent_lox_t + reusable_orbital_lox_t,
    )
    reusable_max_fuel_loaded_t = max(
        descent_fuel_t + carried_ascent_fuel_t,
        ascent_fuel_t,
    )
    reusable_lox_capacity_t = reusable_capacity_t * oxidizer_fraction
    reusable_fuel_capacity_t = reusable_capacity_t * fuel_fraction
    reusable_tank_reserve_closed = (
        reserve_multiplier * reusable_max_lox_loaded_t
        <= reusable_lox_capacity_t + 1e-9
        and reserve_multiplier * reusable_max_fuel_loaded_t
        <= reusable_fuel_capacity_t + 1e-9
    )
    reusable_dry_replacement_t = (
        reusable_dry_t / assumptions.reusable_lander_service_life_cycles
    )
    reusable = LunarDeliveryAlternativeScreen(
        alternative="reusable_lander",
        propellant_supply_mode=propellant_supply_mode,
        inbound_hardware_t_per_year=inbound_hardware_t_per_year,
        payload_t_per_delivery=payload_t,
        deliveries_per_year=deliveries,
        installed_earth_hardware_t=reusable_dry_t * reusable_vehicle_count,
        initial_earth_propellant_stock_t=(
            reusable_orbital_lox_t * reusable_vehicle_count
        ),
        earth_dry_hardware_flow_t_per_year=(reusable_dry_replacement_t * deliveries),
        earth_propellant_t_per_year=reusable_earth_prop_t * deliveries,
        earth_oxidizer_t_per_year=reusable_earth_oxidizer_t * deliveries,
        earth_fuel_t_per_year=reusable_earth_fuel_t * deliveries,
        lunar_propellant_t_per_year=(reusable_total_prop_t - reusable_earth_prop_t)
        * deliveries,
        total_propellant_t_per_year=reusable_total_prop_t * deliveries,
        recurring_earth_burden_t_per_year=(
            reusable_dry_replacement_t + reusable_earth_prop_t
        )
        * deliveries,
        required_outbound_counterflow_t_per_year=0.0,
        orbital_lox_demand_t_per_year=reusable_orbital_lox_t * deliveries,
        lunar_lox_delivered_to_orbit_t_per_year=(reusable_orbital_lox_t * deliveries),
        orbital_lox_delivery_mode=reusable_orbital_lox_mode,
        orbital_lox_delivery_closed=True,
        installed_vehicle_count=reusable_vehicle_count,
        vehicle_dry_mass_t=reusable_dry_t,
        incremental_tank_system_dry_mass_t=(
            reusable_dry_t - reusable_reference_dry_t
        ),
        total_propellant_capacity_t=reusable_capacity_t,
        maximum_events_per_year=(
            reusable_vehicle_count
            * assumptions.lunar_delivery_operating_days_per_year
            / assumptions.reusable_lander_turnaround_days
        ),
        cadence_feasible=True,
        maximum_lox_loaded_t=reusable_max_lox_loaded_t,
        maximum_fuel_loaded_t=reusable_max_fuel_loaded_t,
        lox_tank_capacity_t=reusable_lox_capacity_t,
        fuel_tank_capacity_t=reusable_fuel_capacity_t,
        tank_reserve_closed=reusable_tank_reserve_closed,
        counterflow_capacity_status="not_required",
        execution_closed=reusable_tank_reserve_closed,
    )

    terminal_kit_t = payload_t * assumptions.tether_terminal_kit_fraction_of_payload
    tether_terminal_prop_t = (payload_t + terminal_kit_t) * terminal_ratio
    tether_exchange_mass_t = payload_t + terminal_kit_t + tether_terminal_prop_t
    tether_earth_prop_t = tether_terminal_prop_t * orbit_earth_fraction
    tether_earth_oxidizer_t = (
        0.0
        if propellant_supply_mode == "surface_and_orbit_lox"
        else tether_terminal_prop_t * assumptions.lander_oxidizer_mass_fraction
    )
    tether_earth_fuel_t = tether_terminal_prop_t * fuel_fraction
    tether_orbital_lox_demand_t = (
        tether_terminal_prop_t * assumptions.lander_oxidizer_mass_fraction
        if propellant_supply_mode == "surface_and_orbit_lox"
        else 0.0
    )
    tether_vehicle_count = (
        max(
            1,
            math.ceil(
                deliveries
                * assumptions.lunar_tether_reset_days
                / assumptions.lunar_delivery_operating_days_per_year
                - 1e-12
            ),
        )
        if deliveries > 0.0
        else 0
    )
    tether_installed_t = tether_vehicle_count * (
        assumptions.lunar_tether_earth_mass_t
        + assumptions.lunar_tether_receiver_earth_mass_t
    )
    tether_replacement_t = (
        tether_vehicle_count
        * assumptions.lunar_tether_earth_mass_t
        * assumptions.lunar_tether_replacement_fraction_per_year
    )
    required_counterflow_t_per_year = tether_exchange_mass_t * deliveries
    available_counterflow = assumptions.available_lunar_tether_counterflow_t_per_year
    if available_counterflow is None:
        # The Moon supplies unconstrained raw ballast in this mass screen.
        # A numeric value can still impose a mining/handling/export-rate cap.
        counterflow_status = "lunar_ballast_available"
    elif available_counterflow + 1e-12 >= required_counterflow_t_per_year:
        counterflow_status = "closed"
    else:
        counterflow_status = "insufficient"
    tether = LunarDeliveryAlternativeScreen(
        alternative="lunar_tether",
        propellant_supply_mode=propellant_supply_mode,
        inbound_hardware_t_per_year=inbound_hardware_t_per_year,
        payload_t_per_delivery=payload_t,
        deliveries_per_year=deliveries,
        installed_earth_hardware_t=tether_installed_t,
        initial_earth_propellant_stock_t=(
            tether_orbital_lox_demand_t * tether_vehicle_count
        ),
        earth_dry_hardware_flow_t_per_year=(
            terminal_kit_t * deliveries + tether_replacement_t
        ),
        earth_propellant_t_per_year=tether_earth_prop_t * deliveries,
        earth_oxidizer_t_per_year=tether_earth_oxidizer_t * deliveries,
        earth_fuel_t_per_year=tether_earth_fuel_t * deliveries,
        lunar_propellant_t_per_year=(tether_terminal_prop_t - tether_earth_prop_t)
        * deliveries,
        total_propellant_t_per_year=tether_terminal_prop_t * deliveries,
        recurring_earth_burden_t_per_year=(terminal_kit_t + tether_earth_prop_t)
        * deliveries
        + tether_replacement_t,
        required_outbound_counterflow_t_per_year=required_counterflow_t_per_year,
        orbital_lox_demand_t_per_year=tether_orbital_lox_demand_t * deliveries,
        lunar_lox_delivered_to_orbit_t_per_year=(
            tether_orbital_lox_demand_t * deliveries
        ),
        orbital_lox_delivery_mode=(
            "lunar_tether_counterflow"
            if tether_orbital_lox_demand_t > 0.0
            else "not_used"
        ),
        orbital_lox_delivery_closed=(counterflow_status != "insufficient"),
        installed_vehicle_count=tether_vehicle_count,
        vehicle_dry_mass_t=0.0,
        incremental_tank_system_dry_mass_t=0.0,
        total_propellant_capacity_t=math.inf,
        maximum_events_per_year=(
            tether_vehicle_count
            * assumptions.lunar_delivery_operating_days_per_year
            / assumptions.lunar_tether_reset_days
        ),
        cadence_feasible=True,
        maximum_lox_loaded_t=(tether_terminal_prop_t * oxidizer_fraction),
        maximum_fuel_loaded_t=(tether_terminal_prop_t * fuel_fraction),
        lox_tank_capacity_t=math.inf,
        fuel_tank_capacity_t=math.inf,
        tank_reserve_closed=True,
        counterflow_capacity_status=counterflow_status,
        execution_closed=(counterflow_status != "insufficient"),
    )
    return expendable, reusable, tether


def _delivery_row(
    inbound_hardware_t: float,
    propellant_supply_mode: str,
    alternative: str,
    assumptions: LifecycleAssumptions,
) -> LunarDeliveryAlternativeScreen:
    return next(
        row
        for row in screen_lunar_delivery_alternatives(
            inbound_hardware_t, propellant_supply_mode, assumptions
        )
        if row.alternative == alternative
    )


def _initial_surface_plant_interface_mass(
    alternative: str,
    assumptions: LifecycleAssumptions,
) -> tuple[float, bool]:
    """Earth mass at the lunar handoff to emplace the first oxygen plant.

    A lander architecture bootstraps with expendable all-Earth deliveries to
    avoid assuming oxygen before the plant exists.  A lunar tether is deployed
    first and then lowers the plant with all-Earth terminal propellant.
    """

    plant_t = assumptions.lunar_oxygen_system_earth_mass_t
    if alternative != "lunar_tether":
        row = _delivery_row(plant_t, "all_earth", "expendable_lander", assumptions)
        return (
            plant_t
            + row.earth_dry_hardware_flow_t_per_year
            + row.earth_propellant_t_per_year,
            False,
        )

    row = _delivery_row(plant_t, "all_earth", "lunar_tether", assumptions)
    annual_tether_replacement_t = (
        row.installed_vehicle_count
        * assumptions.lunar_tether_earth_mass_t
        * assumptions.lunar_tether_replacement_fraction_per_year
    )
    delivery_hardware_t = max(
        0.0, row.earth_dry_hardware_flow_t_per_year - annual_tether_replacement_t
    )
    return plant_t + delivery_hardware_t + row.earth_propellant_t_per_year, False


def screen_lunar_oxygen_depot_delivery(
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    net_lox_demand_t_per_year: float,
    destination: str = "LEO",
    *,
    lunar_lox_supplies_return_oxidizer: bool = True,
    assumptions: LifecycleAssumptions | None = None,
) -> LunarOxygenDepotDeliveryScreen:
    """Screen a reusable aerocapture shuttle delivering lunar LOX to Earth.

    The shuttle departs lunar orbit loaded, aerocaptures at Earth, transfers LOX
    to a LEO or GTO depot, and returns empty to the Moon.  Only oxygen is lunar:
    every kilogram of hydrogen fuel for lunar departure, TLI, and lunar capture
    remains Earth-origin and is charged at the reference-LEO boundary.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if net_lox_demand_t_per_year < 0.0:
        raise ValueError("Net depot LOX demand cannot be negative")
    if destination not in {"LEO", "GTO"}:
        raise ValueError("LOX depot destination must be LEO or GTO")
    burns = _burns(architecture)
    payload_t = assumptions.oxygen_shuttle_payload_t
    dry_t = payload_t * assumptions.oxygen_shuttle_dry_fraction_of_payload
    oxidizer_fraction = assumptions.lander_oxidizer_mass_fraction
    fuel_fraction = 1.0 - oxidizer_fraction
    fuel_multiplier = 1.0 / (1.0 - assumptions.earth_fuel_reserve_and_loss_fraction)

    lunar_departure_propellant_t = _propellant_per_postburn_mass(
        burns.lunar_departure_dv_m_s, scenario.shuttle_isp_s
    ) * (dry_t + payload_t)
    lunar_departure_lox_t = oxidizer_fraction * lunar_departure_propellant_t
    lunar_departure_fuel_at_moon_t = fuel_fraction * lunar_departure_propellant_t
    earth_fuel_cargo_loaded_in_leo_t = lunar_departure_fuel_at_moon_t * fuel_multiplier
    distribution_hardware_t = payload_t * scenario.distribution_hardware_fraction
    tps_replacement_t = dry_t * scenario.tps_replacement_fraction_per_cycle
    return_payload_t = (
        earth_fuel_cargo_loaded_in_leo_t + distribution_hardware_t + tps_replacement_t
    )
    capture_propellant_t = _propellant_per_postburn_mass(
        burns.lunar_insertion_dv_m_s, scenario.shuttle_isp_s
    ) * (dry_t + return_payload_t)
    tli_propellant_t = _propellant_per_postburn_mass(
        earth_transfer_departure_dv_m_s(
            replace(
                scenario,
                earth_handoff_altitude_km=assumptions.reference_leo_altitude_km,
            )
        ),
        scenario.shuttle_isp_s,
    ) * (dry_t + return_payload_t + capture_propellant_t)
    return_propellant_t = capture_propellant_t + tli_propellant_t
    return_fuel_loaded_in_leo_t = fuel_fraction * return_propellant_t * fuel_multiplier
    return_oxidizer_t = oxidizer_fraction * return_propellant_t

    destination_loss = assumptions.lunar_lox_delivery_loss_fraction + (
        0.02 if destination == "GTO" else 0.0
    )
    depot_lox_before_return_refuel_t = payload_t * (1.0 - destination_loss)
    lunar_return_oxidizer_t = (
        return_oxidizer_t if lunar_lox_supplies_return_oxidizer else 0.0
    )
    net_lox_per_cycle_t = depot_lox_before_return_refuel_t - lunar_return_oxidizer_t
    if net_lox_per_cycle_t <= 0.0:
        raise ValueError("Oxygen shuttle has no net depot LOX delivery")
    cycles = net_lox_demand_t_per_year / net_lox_per_cycle_t
    maximum_cycles = (
        scenario.operating_days_per_year / assumptions.oxygen_shuttle_turnaround_days
    )

    earth_fuel_t_per_cycle = (
        earth_fuel_cargo_loaded_in_leo_t + return_fuel_loaded_in_leo_t
    )
    earth_oxidizer_t_per_cycle = (
        0.0 if lunar_lox_supplies_return_oxidizer else return_oxidizer_t
    )
    shuttle_replacement_t_per_cycle = (
        dry_t / assumptions.oxygen_shuttle_service_life_cycles
    )
    earth_hardware_t_per_cycle = (
        distribution_hardware_t + tps_replacement_t + shuttle_replacement_t_per_cycle
    )
    earth_origin_t_per_cycle = (
        earth_fuel_t_per_cycle + earth_oxidizer_t_per_cycle + earth_hardware_t_per_cycle
    )
    total_earth_t = earth_origin_t_per_cycle * cycles
    net_annual_lox_t = net_lox_per_cycle_t * cycles
    return LunarOxygenDepotDeliveryScreen(
        destination=destination,
        reference_leo_altitude_km=assumptions.reference_leo_altitude_km,
        reference_leo_inclination_deg=assumptions.reference_leo_inclination_deg,
        lunar_lox_supplies_return_oxidizer=lunar_lox_supplies_return_oxidizer,
        shuttle_payload_lox_t_per_cycle=payload_t,
        shuttle_dry_t=dry_t,
        cycles_per_year=cycles,
        gross_lunar_lox_departure_t_per_year=payload_t * cycles,
        lunar_departure_lox_consumed_t_per_year=(lunar_departure_lox_t * cycles),
        lunar_lox_used_as_return_oxidizer_t_per_year=(lunar_return_oxidizer_t * cycles),
        net_lunar_lox_delivered_t_per_year=net_annual_lox_t,
        earth_fuel_to_leo_t_per_year=earth_fuel_t_per_cycle * cycles,
        earth_oxidizer_to_leo_t_per_year=earth_oxidizer_t_per_cycle * cycles,
        earth_hardware_to_leo_t_per_year=earth_hardware_t_per_cycle * cycles,
        total_earth_origin_mass_to_leo_t_per_year=total_earth_t,
        earth_origin_mass_to_leo_per_net_lox_t=(
            total_earth_t / net_annual_lox_t if net_annual_lox_t > 0.0 else math.inf
        ),
        initial_shuttle_mass_to_leo_t=dry_t,
        initial_depot_mass_to_leo_t=scenario.earth_depot_dry_mass_t,
        initial_total_mass_to_leo_t=dry_t + scenario.earth_depot_dry_mass_t,
        cadence_status="closed" if cycles <= maximum_cycles + 1e-12 else "insufficient",
        oxygen_mass_closed=abs(net_annual_lox_t - net_lox_demand_t_per_year) < 1e-9,
    )


def screen_end_to_end_architectures(
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    inbound_equipment_t_per_year: float,
    assumptions: LifecycleAssumptions | None = None,
) -> tuple[EndToEndArchitectureScreen, ...]:
    """Compare transport choices on a common reference-LEO mass boundary.

    The backward ledger stops at 400 km, 28.5-degree LEO.  Earth-ascent wet mass
    remains a secondary sensitivity. Lunar oxygen plant replacement receives
    the selected surface-delivery chain. Lunar ballast and tether recharge are
    charged to lunar output, never to Earth-origin mass.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if inbound_equipment_t_per_year < 0.0:
        raise ValueError("Annual inbound equipment cannot be negative")

    specifications = (
        (
            "expendable, all-Earth propellant",
            "expendable_lander",
            "all_earth",
            False,
            False,
            False,
        ),
        (
            "reusable lander + surface LOX",
            "reusable_lander",
            "surface_lox",
            False,
            False,
            False,
        ),
        (
            "reusable lander + orbital LOX",
            "reusable_lander",
            "surface_and_orbit_lox",
            False,
            False,
            False,
        ),
        (
            "reusable lander + lunar LOX at LEO",
            "reusable_lander",
            "surface_and_orbit_lox",
            False,
            False,
            True,
        ),
        (
            "lunar tether + orbital LOX",
            "lunar_tether",
            "surface_and_orbit_lox",
            True,
            False,
            False,
        ),
        (
            "lunar tether + lunar LOX at LEO",
            "lunar_tether",
            "surface_and_orbit_lox",
            True,
            False,
            True,
        ),
        (
            "Earth tether + reusable lander + orbital LOX",
            "reusable_lander",
            "surface_and_orbit_lox",
            False,
            True,
            False,
        ),
        (
            "Earth tether + reusable lander + lunar LOX at LEO",
            "reusable_lander",
            "surface_and_orbit_lox",
            False,
            True,
            True,
        ),
        (
            "Earth + lunar tethers + orbital LOX",
            "lunar_tether",
            "surface_and_orbit_lox",
            True,
            True,
            False,
        ),
        (
            "Earth + lunar tethers + lunar LOX at LEO",
            "lunar_tether",
            "surface_and_orbit_lox",
            True,
            True,
            True,
        ),
    )
    provisional: list[EndToEndArchitectureScreen] = []
    oxygen_replacement_t_per_year = (
        assumptions.lunar_oxygen_system_earth_mass_t
        * assumptions.lunar_oxygen_replacement_fraction_per_year
    )

    for (
        name,
        alternative,
        supply_mode,
        uses_lunar_tether,
        uses_earth_tether,
        uses_lunar_lox_at_earth_orbit,
    ) in specifications:
        uses_lunar_oxygen = supply_mode != "all_earth"
        delivered_equipment_t = inbound_equipment_t_per_year + (
            oxygen_replacement_t_per_year if uses_lunar_oxygen else 0.0
        )
        row = _delivery_row(
            delivered_equipment_t, supply_mode, alternative, assumptions
        )
        lunar_interface_t = (
            delivered_equipment_t
            + row.earth_dry_hardware_flow_t_per_year
            + row.earth_propellant_t_per_year
        )

        event_interface_t = (
            lunar_interface_t
            * assumptions.earth_tether_reference_event_useful_cargo_t
            / inbound_equipment_t_per_year
            if inbound_equipment_t_per_year > 0.0
            else assumptions.earth_tether_reference_event_useful_cargo_t
        )
        earth_tether_row: EarthTetherThroughputScreen | None = None
        carrier_ratio = 1.0
        if uses_earth_tether:
            export_assumptions = replace(
                assumptions,
                available_earth_tether_recharge_launch_t_per_year=(
                    architecture.primary_delivered_t_per_year
                ),
            )
            earth_tether_row = screen_earth_tether_throughput(
                scenario,
                useful_inbound_cargo_t_per_year=lunar_interface_t,
                useful_cargo_t_per_event=event_interface_t,
                cargo_class="complete_lunar_delivery_input",
                assumptions=export_assumptions,
            )
            carrier_ratio = assumptions.earth_tether_tli_stack_mass_per_useful_cargo

        tether_capture_dv_m_s = (
            assumptions.lunar_tether_capture_dv_m_s
            if uses_lunar_tether
            else None
        )

        annual = screen_earth_launch_burden(
            lunar_interface_t * carrier_ratio,
            architecture,
            scenario,
            avoids_tli_burn=uses_earth_tether,
            lunar_capture_dv_m_s=tether_capture_dv_m_s,
            lunar_interface_earth_oxidizer_t=row.earth_oxidizer_t_per_year,
            lunar_interface_earth_fuel_t=row.earth_fuel_t_per_year,
            earth_orbit_oxidizer_source=(
                "lunar" if uses_lunar_lox_at_earth_orbit else "earth"
            ),
            requires_earth_tether_handoff_raise=uses_earth_tether,
            assumptions=assumptions,
        )
        oxygen_shuttle_row = (
            screen_lunar_oxygen_depot_delivery(
                architecture,
                scenario,
                annual.lunar_oxidizer_loaded_in_earth_orbit_t,
                "LEO",
                assumptions=assumptions,
            )
            if uses_lunar_lox_at_earth_orbit
            else None
        )
        earth_tether_replacement_t = (
            earth_tether_row.annual_replacement_t if earth_tether_row else 0.0
        )
        earth_tether_replacement_burden = screen_earth_launch_burden(
            earth_tether_replacement_t,
            architecture,
            scenario,
            avoids_tli_burn=True,
            avoids_lunar_capture_burn=True,
            requires_earth_tether_handoff_raise=uses_earth_tether,
            assumptions=assumptions,
        )
        earth_tether_replacement_wet_t = (
            earth_tether_replacement_burden.earth_surface_wet_mass_t
        )
        shuttle_recurring_leo_t = (
            oxygen_shuttle_row.total_earth_origin_mass_to_leo_t_per_year
            if oxygen_shuttle_row
            else 0.0
        )
        shuttle_recurring_surface_wet_t = _earth_to_leo_only_burden(
            shuttle_recurring_leo_t, assumptions
        )

        initial_wet_t = 0.0
        initial_leo_t = 0.0
        if alternative == "reusable_lander":
            initial_interface_t = (
                row.installed_earth_hardware_t + row.initial_earth_propellant_stock_t
            )
            initial_burden = screen_earth_launch_burden(
                initial_interface_t,
                architecture,
                scenario,
                assumptions=assumptions,
            )
            initial_wet_t += initial_burden.earth_surface_wet_mass_t
            initial_leo_t += initial_burden.earth_origin_mass_to_leo_t
        elif alternative == "lunar_tether":
            unit_count = row.installed_vehicle_count
            orbital_tether_t = unit_count * assumptions.lunar_tether_earth_mass_t
            initial_burden = screen_earth_launch_burden(
                orbital_tether_t,
                architecture,
                scenario,
                lunar_capture_dv_m_s=tether_capture_dv_m_s,
                assumptions=assumptions,
            )
            initial_wet_t += initial_burden.earth_surface_wet_mass_t
            initial_leo_t += initial_burden.earth_origin_mass_to_leo_t
            receiver_delivery = _delivery_row(
                unit_count * assumptions.lunar_tether_receiver_earth_mass_t,
                "all_earth",
                "expendable_lander",
                assumptions,
            )
            receiver_interface_t = (
                receiver_delivery.inbound_hardware_t_per_year
                + receiver_delivery.earth_dry_hardware_flow_t_per_year
                + receiver_delivery.earth_propellant_t_per_year
            )
            receiver_burden = screen_earth_launch_burden(
                receiver_interface_t,
                architecture,
                scenario,
                lunar_capture_dv_m_s=tether_capture_dv_m_s,
                assumptions=assumptions,
            )
            initial_wet_t += receiver_burden.earth_surface_wet_mass_t
            initial_leo_t += receiver_burden.earth_origin_mass_to_leo_t

        if uses_lunar_oxygen:
            plant_interface_t, plant_avoids_capture = (
                _initial_surface_plant_interface_mass(alternative, assumptions)
            )
            plant_burden = screen_earth_launch_burden(
                plant_interface_t,
                architecture,
                scenario,
                avoids_lunar_capture_burn=plant_avoids_capture,
                lunar_capture_dv_m_s=(
                    tether_capture_dv_m_s
                    if uses_lunar_tether and not plant_avoids_capture
                    else None
                ),
                assumptions=assumptions,
            )
            initial_wet_t += plant_burden.earth_surface_wet_mass_t
            initial_leo_t += plant_burden.earth_origin_mass_to_leo_t

        if earth_tether_row:
            earth_tether_initial_burden = screen_earth_launch_burden(
                earth_tether_row.installed_earth_mass_t,
                architecture,
                scenario,
                avoids_tli_burn=True,
                avoids_lunar_capture_burn=True,
                requires_earth_tether_handoff_raise=True,
                assumptions=assumptions,
            )
            initial_wet_t += earth_tether_initial_burden.earth_surface_wet_mass_t
            initial_leo_t += earth_tether_initial_burden.earth_origin_mass_to_leo_t
        if oxygen_shuttle_row:
            initial_leo_t += oxygen_shuttle_row.initial_total_mass_to_leo_t
            initial_wet_t += _earth_to_leo_only_burden(
                oxygen_shuttle_row.initial_total_mass_to_leo_t, assumptions
            )

        annual_lunar_oxygen_t = row.lunar_propellant_t_per_year + (
            oxygen_shuttle_row.gross_lunar_lox_departure_t_per_year
            + oxygen_shuttle_row.lunar_departure_lox_consumed_t_per_year
            if oxygen_shuttle_row
            else 0.0
        )

        oxygen_capacity_t = (
            assumptions.lunar_oxygen_system_earth_mass_t
            * assumptions.lunar_oxygen_specific_output_t_per_t_system_year
            if assumptions.lunar_oxygen_specific_output_t_per_t_system_year is not None
            else math.inf
        )
        oxygen_closed = not uses_lunar_oxygen or (
            annual_lunar_oxygen_t <= oxygen_capacity_t + 1e-12
        )
        notes = [
            f"{row.deliveries_per_year:.1f} lunar deliveries/y",
            f"{row.installed_vehicle_count} lunar transport unit(s)",
        ]
        if uses_lunar_tether:
            notes.append(
                "lunar capture charged at "
                + (
                    f"{tether_capture_dv_m_s:.1f} m/s candidate interface"
                    if tether_capture_dv_m_s is not None
                    else "the network insertion burn"
                )
            )
        if earth_tether_row:
            notes.append(
                f"{earth_tether_row.throw_events_per_year:.1f}/{earth_tether_row.maximum_throw_events_per_year:.1f} Earth-tether throws/y"
            )
        if oxygen_shuttle_row:
            notes.append(
                f"{oxygen_shuttle_row.cycles_per_year:.2f} lunar-LOX shuttle cycles/y"
            )

        annual_leo_t = (
            annual.earth_origin_mass_to_leo_t
            + earth_tether_replacement_burden.earth_origin_mass_to_leo_t
            + shuttle_recurring_leo_t
        )

        provisional.append(
            EndToEndArchitectureScreen(
                architecture=name,
                inbound_equipment_t_per_year=inbound_equipment_t_per_year,
                uses_lunar_oxygen=uses_lunar_oxygen,
                uses_lunar_tether=uses_lunar_tether,
                uses_earth_tether=uses_earth_tether,
                uses_lunar_lox_at_earth_orbit=uses_lunar_lox_at_earth_orbit,
                annual_earth_mass_at_lunar_interface_t=lunar_interface_t,
                annual_earth_tether_carrier_t=(
                    lunar_interface_t * (carrier_ratio - 1.0)
                ),
                annual_earth_tether_replacement_t=earth_tether_replacement_t,
                annual_lunar_oxygen_t=annual_lunar_oxygen_t,
                lunar_oxygen_capacity_t_per_year=(
                    oxygen_capacity_t if uses_lunar_oxygen else 0.0
                ),
                oxygen_capacity_status=(
                    "not_required"
                    if not uses_lunar_oxygen
                    else "closed" if oxygen_closed else "insufficient"
                ),
                initial_lunar_isru_counterbalance_t=(
                    row.installed_vehicle_count
                    * assumptions.lunar_tether_isru_counterbalance_t
                    if uses_lunar_tether
                    else 0.0
                ),
                annual_lunar_ballast_counterflow_t=max(
                    0.0,
                    row.required_outbound_counterflow_t_per_year
                    - row.lunar_lox_delivered_to_orbit_t_per_year,
                ),
                annual_earth_origin_mass_to_leo_t=annual_leo_t,
                annual_earth_dry_hardware_to_leo_t=(
                    annual.earth_dry_hardware_to_leo_t
                    + earth_tether_replacement_burden.earth_dry_hardware_to_leo_t
                    + (
                        oxygen_shuttle_row.earth_hardware_to_leo_t_per_year
                        if oxygen_shuttle_row
                        else 0.0
                    )
                ),
                annual_earth_oxidizer_to_leo_t=(
                    annual.earth_oxidizer_to_leo_t
                    + earth_tether_replacement_burden.earth_oxidizer_to_leo_t
                    + (
                        oxygen_shuttle_row.earth_oxidizer_to_leo_t_per_year
                        if oxygen_shuttle_row
                        else 0.0
                    )
                ),
                annual_earth_fuel_to_leo_t=(
                    annual.earth_fuel_to_leo_t
                    + earth_tether_replacement_burden.earth_fuel_to_leo_t
                    + (
                        oxygen_shuttle_row.earth_fuel_to_leo_t_per_year
                        if oxygen_shuttle_row
                        else 0.0
                    )
                ),
                annual_lunar_oxidizer_loaded_in_earth_orbit_t=(
                    annual.lunar_oxidizer_loaded_in_earth_orbit_t
                ),
                initial_earth_origin_mass_to_leo_t=initial_leo_t,
                annual_earth_origin_mass_to_leo_saved_vs_expendable_t=0.0,
                leo_mass_payback_vs_expendable_years=math.inf,
                annual_earth_surface_wet_mass_t=(
                    annual.earth_surface_wet_mass_t
                    + earth_tether_replacement_wet_t
                    + shuttle_recurring_surface_wet_t
                ),
                annual_earth_to_leo_propellant_t=(
                    annual.earth_to_leo_propellant_t
                    + earth_tether_replacement_wet_t
                    - earth_tether_replacement_burden.earth_origin_mass_to_leo_t
                    + shuttle_recurring_surface_wet_t
                    - shuttle_recurring_leo_t
                ),
                annual_tli_stage_dry_t=annual.tli_stage_dry_t,
                annual_tli_propellant_t=annual.tli_propellant_t,
                annual_lunar_capture_stage_dry_t=(annual.lunar_capture_stage_dry_t),
                annual_lunar_capture_propellant_t=annual.lunar_capture_propellant_t,
                initial_earth_surface_wet_mass_t=initial_wet_t,
                annual_earth_surface_wet_mass_saved_vs_expendable_t=0.0,
                conditional_payback_vs_expendable_years=math.inf,
                earth_tether_recharge_launch_t_per_year=(
                    earth_tether_row.recharge_surface_launch_t_per_year
                    if earth_tether_row
                    else 0.0
                ),
                earth_tether_recharge_fraction_of_lunar_exports=(
                    earth_tether_row.recharge_surface_launch_t_per_year
                    / architecture.primary_delivered_t_per_year
                    if earth_tether_row
                    and architecture.primary_delivered_t_per_year > 0.0
                    else 0.0
                ),
                lunar_transport_cadence_status=(
                    "closed" if row.cadence_feasible else "insufficient"
                ),
                earth_tether_cadence_status=(
                    "not_required"
                    if earth_tether_row is None
                    else (
                        "closed"
                        if earth_tether_row.throughput_feasible
                        else "insufficient"
                    )
                ),
                oxygen_shuttle_cadence_status=(
                    "not_required"
                    if oxygen_shuttle_row is None
                    else oxygen_shuttle_row.cadence_status
                ),
                notes=tuple(notes),
            )
        )

    baseline_annual_t = provisional[0].annual_earth_surface_wet_mass_t
    baseline_leo_t = provisional[0].annual_earth_origin_mass_to_leo_t
    return tuple(
        replace(
            row,
            annual_earth_origin_mass_to_leo_saved_vs_expendable_t=(
                baseline_leo_t - row.annual_earth_origin_mass_to_leo_t
            ),
            leo_mass_payback_vs_expendable_years=_payback_years(
                row.initial_earth_origin_mass_to_leo_t,
                baseline_leo_t - row.annual_earth_origin_mass_to_leo_t,
            ),
            annual_earth_surface_wet_mass_saved_vs_expendable_t=(
                baseline_annual_t - row.annual_earth_surface_wet_mass_t
            ),
            conditional_payback_vs_expendable_years=_payback_years(
                row.initial_earth_surface_wet_mass_t,
                baseline_annual_t - row.annual_earth_surface_wet_mass_t,
            ),
        )
        for row in provisional
    )


def compare_lunar_tether_to_landers(
    inbound_hardware_t_per_year: float,
    propellant_supply_mode: str,
    assumptions: LifecycleAssumptions | None = None,
) -> tuple[LunarTetherComparisonScreen, ...]:
    assumptions = assumptions or LifecycleAssumptions()
    alternatives = screen_lunar_delivery_alternatives(
        inbound_hardware_t_per_year, propellant_supply_mode, assumptions
    )
    tether = next(row for row in alternatives if row.alternative == "lunar_tether")
    rows = []
    for lander in alternatives[:2]:
        incremental_capital = (
            tether.installed_earth_hardware_t - lander.installed_earth_hardware_t
        )
        incremental_initial_mass = (
            tether.installed_earth_hardware_t
            + tether.initial_earth_propellant_stock_t
            - lander.installed_earth_hardware_t
            - lander.initial_earth_propellant_stock_t
        )
        annual_savings = (
            lander.recurring_earth_burden_t_per_year
            - tether.recurring_earth_burden_t_per_year
        )
        comparison_closed = lander.execution_closed and tether.execution_closed
        payback_mass = max(0.0, incremental_initial_mass)
        conditional_payback = _payback_years(payback_mass, annual_savings)
        rows.append(
            LunarTetherComparisonScreen(
                comparison_lander=lander.alternative,
                propellant_supply_mode=propellant_supply_mode,
                inbound_hardware_t_per_year=inbound_hardware_t_per_year,
                tether_incremental_installed_earth_mass_t=incremental_capital,
                tether_incremental_initial_earth_mass_t=incremental_initial_mass,
                recurring_earth_mass_savings_t_per_year=annual_savings,
                conditional_payback_years=conditional_payback,
                payback_years=(conditional_payback if comparison_closed else math.inf),
                lander_cumulative_earth_burden_at_horizon_t=(
                    lander.installed_earth_hardware_t
                    + lander.initial_earth_propellant_stock_t
                    + assumptions.target_payback_years
                    * lander.recurring_earth_burden_t_per_year
                ),
                tether_cumulative_earth_burden_at_horizon_t=(
                    tether.installed_earth_hardware_t
                    + tether.initial_earth_propellant_stock_t
                    + assumptions.target_payback_years
                    * tether.recurring_earth_burden_t_per_year
                ),
                comparison_mass_flow_closed=comparison_closed,
            )
        )
    return tuple(rows)


def screen_earth_tether_throughput(
    scenario: NetworkScenario,
    useful_inbound_cargo_t_per_year: float,
    useful_cargo_t_per_event: float | None = None,
    cargo_class: str = "inbound_equipment",
    assumptions: LifecycleAssumptions | None = None,
) -> EarthTetherThroughputScreen:
    """Screen a generic Earth-orbit tether against annual TLI cargo throughput.

    Useful cargo is converted to post-throw TLI stack mass with an exposed
    carrier/capture-hardware ratio.  Tether installed mass scales with maximum
    event mass, while payback scales with annual throughput.  The symmetric
    lunar counterflow surrogate remains an independent capacity requirement.

    Two Earth-burden cases are reported.  Before an Earth-orbit LOX supply is
    available, the tether avoids all propellant otherwise used for TLI.  After
    lunar LOX reaches Earth orbit, it avoids only the Earth-derived fuel share.
    Cargo, lunar capture, descent hardware, reserves, and launch-to-handoff
    mass are outside this interface-level comparison.
    """

    assumptions = assumptions or LifecycleAssumptions()
    assumptions.validate()
    if useful_inbound_cargo_t_per_year < 0.0:
        raise ValueError("Annual useful cargo cannot be negative")
    if not cargo_class:
        raise ValueError("Cargo class cannot be empty")
    useful_cargo_t_per_event = (
        assumptions.earth_tether_reference_event_useful_cargo_t
        if useful_cargo_t_per_event is None
        else useful_cargo_t_per_event
    )
    if useful_cargo_t_per_event <= 0.0:
        raise ValueError("Useful cargo per tether event must be positive")
    stack_ratio = assumptions.earth_tether_tli_stack_mass_per_useful_cargo
    throw_mass_t_per_event = useful_cargo_t_per_event * stack_ratio
    throw_mass_t_per_year = useful_inbound_cargo_t_per_year * stack_ratio
    events_per_year = useful_inbound_cargo_t_per_year / useful_cargo_t_per_event
    closure = earth_tether_closure(
        throw_mass_t_per_event,
        assumptions.earth_tether_energy_efficiency,
        assumptions.earth_tether_angular_efficiency,
        scenario,
    )
    installed_mass_t = (
        scenario.earth_tether_hub_mass_t
        + assumptions.earth_tether_mass_ratio * throw_mass_t_per_event
    )
    replacement = (
        installed_mass_t * assumptions.earth_tether_replacement_fraction_per_year
    )
    tli_dv_m_s = earth_transfer_departure_dv_m_s(scenario)
    propellant_per_t_thrown = _propellant_per_postburn_mass(
        tli_dv_m_s, scenario.shuttle_isp_s
    )
    pre_lox_saving_per_t = propellant_per_t_thrown
    fuel_fraction = 1.0 - assumptions.oxidizer_mass_fraction
    post_lox_saving_per_t = propellant_per_t_thrown * fuel_fraction
    pre_lox_net_savings = throw_mass_t_per_year * pre_lox_saving_per_t - replacement
    post_lox_net_savings = throw_mass_t_per_year * post_lox_saving_per_t - replacement
    target_throw_mass_pre_lox = (
        installed_mass_t / assumptions.target_payback_years + replacement
    ) / pre_lox_saving_per_t
    target_throw_mass_post_lox = (
        installed_mass_t / assumptions.target_payback_years + replacement
    ) / post_lox_saving_per_t
    maximum_events_per_year = (
        scenario.operating_days_per_year / scenario.earth_tether_reset_days
    )
    maximum_useful_cargo_t_per_year = maximum_events_per_year * useful_cargo_t_per_event
    reset_feasible = events_per_year <= maximum_events_per_year + 1e-12
    recharge_launch_t_per_year = (
        closure.recharge_surface_launch_mass_t * events_per_year
    )
    available_recharge = assumptions.available_earth_tether_recharge_launch_t_per_year
    if available_recharge is None:
        recharge_capacity_status = "unverified"
    elif available_recharge + 1e-12 >= recharge_launch_t_per_year:
        recharge_capacity_status = "closed"
    else:
        recharge_capacity_status = "insufficient"
    simple_pre_lox_payback = _payback_years(installed_mass_t, pre_lox_net_savings)
    simple_post_lox_payback = _payback_years(installed_mass_t, post_lox_net_savings)
    lifecycle_pre_lox_payback = _service_life_payback_years(
        installed_mass_t,
        pre_lox_net_savings,
        assumptions.earth_tether_service_life_years,
    )
    lifecycle_post_lox_payback = _service_life_payback_years(
        installed_mass_t,
        post_lox_net_savings,
        assumptions.earth_tether_service_life_years,
    )
    throughput_closed = reset_feasible and recharge_capacity_status == "closed"
    return EarthTetherThroughputScreen(
        cargo_class=cargo_class,
        useful_inbound_cargo_t_per_year=useful_inbound_cargo_t_per_year,
        useful_cargo_t_per_event=useful_cargo_t_per_event,
        tli_stack_mass_per_useful_cargo=stack_ratio,
        tli_throw_mass_t_per_year=throw_mass_t_per_year,
        tli_throw_mass_t_per_event=throw_mass_t_per_event,
        throw_events_per_year=events_per_year,
        installed_earth_mass_t=installed_mass_t,
        annual_replacement_t=replacement,
        recharge_catch_t_per_event=closure.recharge_catch_mass_t,
        recharge_catch_t_per_year=(closure.recharge_catch_mass_t * events_per_year),
        recharge_surface_launch_t_per_event=(closure.recharge_surface_launch_mass_t),
        recharge_surface_launch_t_per_year=(recharge_launch_t_per_year),
        tli_propellant_avoided_per_t_thrown=propellant_per_t_thrown,
        earth_mass_saved_per_t_thrown_before_earth_orbit_lox=(pre_lox_saving_per_t),
        earth_mass_saved_per_t_thrown_after_earth_orbit_lox=(post_lox_saving_per_t),
        net_earth_mass_savings_before_earth_orbit_lox_t_per_year=(pre_lox_net_savings),
        net_earth_mass_savings_after_earth_orbit_lox_t_per_year=(post_lox_net_savings),
        simple_payback_years_before_earth_orbit_lox=simple_pre_lox_payback,
        simple_payback_years_after_earth_orbit_lox=simple_post_lox_payback,
        conditional_lifecycle_payback_years_before_earth_orbit_lox=(
            lifecycle_pre_lox_payback
        ),
        conditional_lifecycle_payback_years_after_earth_orbit_lox=(
            lifecycle_post_lox_payback
        ),
        qualified_payback_years_before_earth_orbit_lox=(
            lifecycle_pre_lox_payback if throughput_closed else math.inf
        ),
        qualified_payback_years_after_earth_orbit_lox=(
            lifecycle_post_lox_payback if throughput_closed else math.inf
        ),
        conditional_target_payback_useful_cargo_t_per_year_before_earth_orbit_lox=(
            target_throw_mass_pre_lox / stack_ratio
        ),
        conditional_target_payback_useful_cargo_t_per_year_after_earth_orbit_lox=(
            target_throw_mass_post_lox / stack_ratio
        ),
        maximum_throw_events_per_year=maximum_events_per_year,
        maximum_useful_cargo_t_per_year=maximum_useful_cargo_t_per_year,
        reset_feasible=reset_feasible,
        recharge_capacity_status=recharge_capacity_status,
        throughput_feasible=throughput_closed,
    )


def screen_earth_tether(
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    cycles_per_year: float,
    assumptions: LifecycleAssumptions | None = None,
) -> EarthTetherThroughputScreen:
    """Compatibility wrapper treating an empty shuttle as one cargo class.

    New architecture trades should call :func:`screen_earth_tether_throughput`
    with useful inbound equipment.  This wrapper preserves the former shuttle
    case for comparison without making shuttle cycles the primary metric.
    """

    if cycles_per_year < 0.0:
        raise ValueError("Cadence cannot be negative")
    burns = _burns(architecture)
    shuttle_dry_t = float(architecture.design_parameters.get("shuttle_dry_mass_t", 0.0))
    if shuttle_dry_t <= 0.0:
        raise ValueError("Lifecycle screens require shuttle dry mass")
    shuttle_throw_mass_t = shuttle_dry_t + burns.lunar_insertion_propellant_t_per_cycle
    shuttle_assumptions = assumptions or LifecycleAssumptions()
    shuttle_assumptions = replace(
        shuttle_assumptions,
        earth_tether_tli_stack_mass_per_useful_cargo=1.0,
    )
    return screen_earth_tether_throughput(
        scenario=scenario,
        useful_inbound_cargo_t_per_year=cycles_per_year * shuttle_throw_mass_t,
        useful_cargo_t_per_event=shuttle_throw_mass_t,
        cargo_class="empty_aerocapture_shuttle_stack",
        assumptions=shuttle_assumptions,
    )
