"""Typed interfaces for the end-to-end cislunar logistics network.

The orbit screen answers questions about a single edge of the network.  These
types keep the system-level accounting separate: bulk customer cargo, fragile
reusable hardware, and Earth-tether recharge cargo are never silently merged.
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

    outbound_transit_days: float = 5.0
    earth_distribution_days: float = 3.0
    earth_tether_wait_days: float = 2.0
    return_transit_days: float = 5.0
    lunar_turnaround_days: float = 2.0
    earth_tether_reset_days: float = 1.0

    earth_handoff_altitude_km: float = 1_200.0
    recharge_mass_driver_speed_km_s: float = 2.40
    recharge_targeting_dv_m_s: float = 200.0
    recharge_packet_hardware_fraction: float = 0.03
    recharge_delivery_credit: float = 0.90

    node_base_mass_t: float = 500.0
    lunar_tether_hub_mass_t: float = 100.0
    lunar_tether_mass_ratio: float = 10.0
    fragile_hardware_up_fraction_of_payload: float = 0.005
    fragile_hardware_down_fraction_of_payload: float = 0.005
    lunar_tether_spin_recovery_efficiency: float = 0.80
    earth_tether_hub_mass_t: float = 500.0
    tps_replacement_fraction_per_cycle: float = 0.001

    direct_packet_initial_mass_t: float = 100.0
    direct_max_launches_per_day: float = 24.0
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
    design_parameters: Mapping[str, float | int | str] = field(default_factory=dict)
    assumptions: tuple[str, ...] = field(default_factory=tuple)
    rejection_reasons: tuple[str, ...] = field(default_factory=tuple)
