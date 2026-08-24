"""Typed interfaces for the end-to-end cislunar logistics network.

The orbit screen answers questions about a single edge of the network.  These
types keep permanent infrastructure, circulating hardware, consumables, and
customer cargo from being silently merged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from .models import ScreenResult


@dataclass(frozen=True)
class NetworkScenario:
    """Exogenous demand, resource, and common technology assumptions."""

    lunar_power_mw: float = 300.0
    mass_driver_duty_cycle: float = 0.60
    surface_production_t_per_year: float = 1_000_000.0
    operating_days_per_year: float = 350.0

    packet_isp_s: float = 230.0
    shuttle_isp_s: float = 450.0
    stationkeeping_isp_s: float = 2_000.0
    distribution_packet_dv_m_s: float = 50.0
    distribution_hardware_fraction: float = 0.01
    earth_distribution_leo_fraction: float = 0.50
    earth_distribution_meo_transfer_fraction: float = 0.20
    earth_distribution_gto_fraction: float = 0.30

    mass_driver_packet_mass_t: float = 1.0
    mass_driver_track_length_km: float = 10.0
    mass_driver_peak_power_limit_mw: float = 1_000.0
    packet_reusable_service_life_cycles: float = 100.0
    packet_return_turnaround_days: float = 2.0

    outbound_transit_days: float = 5.0
    earth_distribution_days: float = 3.0
    earth_tether_wait_days: float = 2.0
    earth_depot_refuel_days: float = 2.0
    return_transit_days: float = 5.0
    lunar_turnaround_days: float = 2.0
    # MXER literature uses roughly 30 days as a practical reboost limit and a
    # 60-day conservative point design. Counterflow-recharged designs need
    # independent evidence before assuming a shorter reset.
    earth_tether_reset_days: float = 30.0

    earth_handoff_altitude_km: float = 1_200.0
    recharge_mass_driver_speed_km_s: float = 2.40
    recharge_targeting_dv_m_s: float = 200.0
    recharge_packet_hardware_fraction: float = 0.03
    recharge_delivery_credit: float = 0.90

    node_base_mass_t: float = 500.0
    lunar_tether_hub_mass_t: float = 100.0
    lunar_tether_isru_ballast_t: float = 500.0
    lunar_tether_mass_ratio: float = 10.0
    fragile_hardware_up_fraction_of_payload: float = 0.005
    fragile_hardware_down_fraction_of_payload: float = 0.005
    lunar_tether_spin_recovery_efficiency: float = 0.80
    earth_tether_hub_mass_t: float = 500.0
    earth_depot_dry_mass_t: float = 500.0
    earth_depot_count: int = 2
    tps_replacement_fraction_per_cycle: float = 0.001

    mass_driver_earth_sourced_mass_t: float = 5_000.0
    power_system_earth_sourced_t_per_mw: float = 10.0
    mining_refining_earth_sourced_mass_t: float = 10_000.0
    surface_support_earth_sourced_mass_t: float = 2_000.0

    direct_max_launches_per_day: float = 1_550.0
    direct_vehicle_hardware_fraction: float = 0.08
    direct_hardware_recovery_fraction: float = 0.80
    direct_receiver_mass_t: float = 1_000.0
    direct_transit_days: float = 7.0
    direct_parking_wait_p95_days: float = 2.39


@dataclass(frozen=True)
class LunarNodeOption:
    """A maintained lunar staging-orbit interface supplied by the orbit model."""

    node_id: str
    orbit_result: ScreenResult
    stationkeeping_dv_m_s_per_year: float
    numerical_evidence: str


@dataclass(frozen=True)
class ReusableNetworkDesign:
    node_id: str
    shuttle_payload_t: float
    shuttle_dry_fraction_of_payload: float
    fleet_size: int
    aerobrake_days: float
    earth_tether_energy_efficiency: float
    earth_tether_angular_efficiency: float
    earth_tether_mass_ratio: float
    earth_return_mode: str = "depot_propulsive"


@dataclass(frozen=True)
class DirectMDRDesign:
    onboard_dv_m_s: float
    mass_driver_speed_km_s: float
    planned_burn_count: int


@dataclass(frozen=True)
class EarthTetherClosure:
    shuttle_throw_mass_t: float
    recharge_catch_mass_t: float
    recharge_surface_launch_mass_t: float
    throw_delta_v_m_s: float
    energy_gain_mj_per_kg: float
    specific_angular_momentum_gain_km2_s: float
    energy_sizing_mass_t: float
    angular_momentum_sizing_mass_t: float
    energy_residual_fraction: float
    angular_momentum_residual_fraction: float
    controlling_balance: str


@dataclass(frozen=True)
class MassDriverMetrics:
    """Shot-level launcher physics plus annual cadence."""

    packet_mass_t: float
    track_length_km: float
    muzzle_speed_km_s: float
    acceleration_g: float
    shot_duration_s: float
    electrical_energy_gj_per_shot: float
    peak_electrical_power_mw: float
    annual_launches: float
    average_electrical_power_mw: float


@dataclass(frozen=True)
class PacketCycle:
    """Partition of one packet and the resulting circulating inventory."""

    propellant_fraction: float
    reusable_hardware_fraction: float
    casing_payload_fraction: float
    propellant_t_per_packet: float
    reusable_hardware_t_per_packet: float
    casing_payload_t_per_packet: float
    gross_launched_t_per_year: float
    net_surface_consumed_t_per_year: float
    reusable_return_t_per_year: float
    reusable_replacement_t_per_year: float
    p50_in_flight_mass_t: float
    p95_in_flight_mass_t: float
    reusable_inventory_p50_t: float
    reusable_inventory_p95_t: float


@dataclass(frozen=True)
class ShuttleBurnLedger:
    """Propulsive burns separated by depot and tank-loading event."""

    earth_departure_dv_m_s: float
    lunar_insertion_dv_m_s: float
    lunar_departure_dv_m_s: float
    earth_tli_propellant_t_per_cycle: float
    lunar_insertion_propellant_t_per_cycle: float
    lunar_departure_propellant_t_per_cycle: float
    earth_depot_propellant_t_per_cycle: float
    lunar_depot_propellant_t_per_cycle: float
    tank_capacity_t: float
    tank_driver: str


@dataclass(frozen=True)
class LunarTetherBuffer:
    """Structural and ISRU mass coupled to the lunar tether's orbit."""

    node_base_mass_t: float
    structural_hub_mass_t: float
    isru_ballast_t: float
    tether_proxy_mass_t: float
    coupled_mass_t: float
    reference_exchange_mass_t: float
    reference_orbital_kick_m_s: float


@dataclass(frozen=True)
class MassProvenanceLedger:
    """Origin of installed stocks and annual material consumption."""

    earth_sourced_orbital_permanent_t: float
    earth_sourced_surface_industrial_seed_t: float
    earth_sourced_packet_module_inventory_p50_t: float
    earth_sourced_initial_architecture_p50_t: float
    lunar_isru_orbital_ballast_t: float
    lunar_isru_surface_consumed_t_per_year: float
    lunar_isru_primary_payload_t_per_year: float
    lunar_isru_propellant_t_per_year: float
    lunar_isru_packet_propellant_t_per_year: float
    earth_sourced_lunar_resupply_t_per_year: float
    earth_sourced_packet_module_replacements_t_per_year: float
    earth_sourced_tps_replacements_t_per_year: float
    earth_sourced_distribution_hardware_t_per_year: float
    earth_sourced_earth_depot_propellant_t_per_year: float
    circulating_earth_packet_modules_t_per_year: float


@dataclass(frozen=True)
class ArchitectureResult:
    architecture_id: str
    architecture_kind: str
    design_label: str
    feasible: bool
    primary_delivered_t_per_year: float
    credited_delivered_t_per_year: float
    surface_mass_consumed_t_per_year: float
    lunar_propellant_t_per_year: float
    recharge_catch_t_per_year: float
    recharge_mass_per_primary_mass: float
    driver_energy_kwh_per_primary_kg: float
    lunar_propellant_kg_per_primary_kg: float
    orbital_infrastructure_mass_t: float
    cycle_days: float
    annual_cycles_or_launches: float
    p95_latency_days: float
    bottleneck: str
    mass_closure_residual_t_per_year: float
    lunar_tether_mass_imbalance_t_per_cycle: float = 0.0
    lunar_tether_reboost_kwh_per_cycle: float = 0.0
    earth_tether: EarthTetherClosure | None = None
    mass_driver: MassDriverMetrics | None = None
    packet_cycle: PacketCycle | None = None
    shuttle_burns: ShuttleBurnLedger | None = None
    lunar_tether_buffer: LunarTetherBuffer | None = None
    mass_provenance: MassProvenanceLedger | None = None
    earth_propellant_t_per_year: float = 0.0
    total_propellant_t_per_year: float = 0.0
    earth_origin_permanent_infrastructure_mass_t: float = 0.0
    total_orbital_inventory_p50_t: float = 0.0
    total_orbital_inventory_p95_t: float = 0.0
    design_parameters: Mapping[str, float | int | str] = field(default_factory=dict)
    assumptions: tuple[str, ...] = field(default_factory=tuple)
    rejection_reasons: tuple[str, ...] = field(default_factory=tuple)
