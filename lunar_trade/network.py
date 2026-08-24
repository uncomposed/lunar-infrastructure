"""Low-order mass, energy, momentum, and cadence model for the full network.

This is deliberately a cycle/accounting model rather than a trajectory proof.
Its job is to expose which interface controls the architecture and to prevent a
subsystem optimum from being mistaken for an end-to-end optimum.
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from functools import lru_cache

from . import config
from .network_models import (
    ArchitectureResult,
    DirectMDRDesign,
    EarthTetherClosure,
    LunarTetherBuffer,
    LunarNodeOption,
    MassProvenanceLedger,
    MassDriverMetrics,
    NetworkScenario,
    PacketCycle,
    ReusableNetworkDesign,
    ShuttleBurnLedger,
)
from .physics import evaluate_candidate
from .search import generated_rgt_seeds


EARTH_MU_KM3_S2 = 398_600.4418
EARTH_RADIUS_KM = 6_378.1363
MEAN_EARTH_MOON_DISTANCE_KM = 384_400.0

STATIONKEEPING_DV_BY_NODE_M_S_YR = {
    "rgt_seed_n95_hp150": 10.39,
    "rgt_seed_n95_hp250": 0.0,
    "rgt_seed_n144_hp100": 8.54,
    "rgt_seed_n144_hp150": 0.0,
}

NODE_EVIDENCE = {
    "rgt_seed_n95_hp150": "12-month perilune maintained; packet-to-hub targeting open",
    "rgt_seed_n95_hp250": "12-month no-perilune-burn control; packet-to-hub targeting open",
    "rgt_seed_n144_hp100": "12-month perilune maintained; packet-to-hub targeting open",
    "rgt_seed_n144_hp150": "12-month no-perilune-burn control; packet-to-hub targeting open",
}


def propellant_fraction(delta_v_m_s: float, isp_s: float) -> float:
    if delta_v_m_s < 0.0 or isp_s <= 0.0:
        raise ValueError("Delta-v must be nonnegative and Isp must be positive")
    return 1.0 - math.exp(-delta_v_m_s / (config.STANDARD_GRAVITY_M_S2 * isp_s))


def propellant_required_t(postburn_mass_t: float, delta_v_m_s: float, isp_s: float) -> float:
    """Propellant needed when ``postburn_mass_t`` remains after the burn."""

    ratio = math.exp(delta_v_m_s / (config.STANDARD_GRAVITY_M_S2 * isp_s))
    return postburn_mass_t * (ratio - 1.0)


def driver_energy_kwh_per_kg(speed_km_s: float, efficiency: float) -> float:
    if speed_km_s < 0.0 or not 0.0 < efficiency <= 1.0:
        raise ValueError("Invalid mass-driver speed or efficiency")
    return 0.5 * speed_km_s**2 / 3.6 / efficiency


def earth_transfer_departure_dv_m_s(scenario: NetworkScenario) -> float:
    """Circular-orbit departure impulse for the common two-body transfer."""

    radius = EARTH_RADIUS_KM + scenario.earth_handoff_altitude_km
    transfer_a = 0.5 * (radius + MEAN_EARTH_MOON_DISTANCE_KM)
    circular_speed = math.sqrt(EARTH_MU_KM3_S2 / radius)
    transfer_speed = math.sqrt(
        EARTH_MU_KM3_S2 * (2.0 / radius - 1.0 / transfer_a)
    )
    return 1000.0 * (transfer_speed - circular_speed)


def mass_driver_metrics(
    speed_km_s: float,
    annual_gross_launch_mass_t: float,
    packet_mass_t: float,
    scenario: NetworkScenario,
) -> MassDriverMetrics:
    """Constant-acceleration, no-drag launcher sizing surrogate."""

    if packet_mass_t <= 0.0 or scenario.mass_driver_track_length_km <= 0.0:
        raise ValueError("Packet mass and mass-driver length must be positive")
    speed_m_s = speed_km_s * 1000.0
    length_m = scenario.mass_driver_track_length_km * 1000.0
    packet_kg = packet_mass_t * 1000.0
    acceleration = speed_m_s**2 / (2.0 * length_m)
    peak_power_w = (
        packet_kg * acceleration * speed_m_s / config.MASS_DRIVER_EFFICIENCY
    )
    energy_gj = (
        0.5 * packet_kg * speed_m_s**2 / config.MASS_DRIVER_EFFICIENCY / 1e9
    )
    energy_kwh_per_kg = driver_energy_kwh_per_kg(
        speed_km_s, config.MASS_DRIVER_EFFICIENCY
    )
    return MassDriverMetrics(
        packet_mass_t=packet_mass_t,
        track_length_km=scenario.mass_driver_track_length_km,
        muzzle_speed_km_s=speed_km_s,
        acceleration_g=acceleration / config.STANDARD_GRAVITY_M_S2,
        shot_duration_s=2.0 * length_m / speed_m_s,
        electrical_energy_gj_per_shot=energy_gj,
        peak_electrical_power_mw=peak_power_w / 1e6,
        annual_launches=annual_gross_launch_mass_t / packet_mass_t,
        average_electrical_power_mw=(
            annual_gross_launch_mass_t * energy_kwh_per_kg / (365.0 * 24.0)
        ),
    )


@lru_cache(maxsize=1)
def lunar_node_options() -> dict[str, LunarNodeOption]:
    wanted = set(STATIONKEEPING_DV_BY_NODE_M_S_YR)
    candidates = {
        candidate.candidate_id: candidate
        for candidate in generated_rgt_seeds()
        if candidate.candidate_id in wanted
    }
    missing = wanted - candidates.keys()
    if missing:
        raise RuntimeError(f"Missing lunar-node candidates: {sorted(missing)}")
    return {
        candidate_id: LunarNodeOption(
            node_id=candidate_id,
            orbit_result=evaluate_candidate(candidate),
            stationkeeping_dv_m_s_per_year=STATIONKEEPING_DV_BY_NODE_M_S_YR[
                candidate_id
            ],
            numerical_evidence=NODE_EVIDENCE[candidate_id],
        )
        for candidate_id, candidate in candidates.items()
    }


def earth_tether_closure(
    shuttle_throw_mass_t: float,
    energy_efficiency: float,
    angular_efficiency: float,
    scenario: NetworkScenario,
) -> EarthTetherClosure:
    """Size recharge cargo against independent energy and momentum balances.

    The empty shuttle starts in a circular handoff orbit and is thrown onto a
    two-body Earth-Moon transfer ellipse.  Recharge cargo arrives on the reverse
    conic and is caught down to the circular tip state.  Geometry, finite tether
    dynamics, and catch covariance remain outside this algebraic closure.
    """

    if (
        shuttle_throw_mass_t <= 0.0
        or not 0.0 < energy_efficiency <= 1.0
        or not 0.0 < angular_efficiency <= 1.0
    ):
        raise ValueError("Invalid shuttle mass or tether transfer efficiencies")
    radius = EARTH_RADIUS_KM + scenario.earth_handoff_altitude_km
    transfer_a = 0.5 * (radius + MEAN_EARTH_MOON_DISTANCE_KM)
    circular_speed = math.sqrt(EARTH_MU_KM3_S2 / radius)
    transfer_speed = math.sqrt(
        EARTH_MU_KM3_S2 * (2.0 / radius - 1.0 / transfer_a)
    )
    throw_delta_v = transfer_speed - circular_speed
    energy_gain = 0.5 * (transfer_speed**2 - circular_speed**2)
    angular_gain = radius * throw_delta_v

    # With symmetric incoming and outgoing conics, donor specific energy and
    # angular momentum equal the receiver demand before transfer losses.  Keep
    # both equations explicit so later asymmetric catch states can replace the
    # surrogate without changing the network interface.
    energy_sizing_mass = shuttle_throw_mass_t / energy_efficiency
    angular_sizing_mass = shuttle_throw_mass_t / angular_efficiency
    recharge_catch_mass = max(energy_sizing_mass, angular_sizing_mass)

    recharge_propellant_fraction = propellant_fraction(
        scenario.recharge_targeting_dv_m_s, scenario.packet_isp_s
    )
    recharge_useful_fraction = (
        1.0
        - recharge_propellant_fraction
        - scenario.recharge_packet_hardware_fraction
    )
    if recharge_useful_fraction <= 0.0:
        raise ValueError("Recharge packet has no useful mass fraction")
    recharge_surface_launch_mass = recharge_catch_mass / recharge_useful_fraction

    supplied_energy = recharge_catch_mass * energy_efficiency * energy_gain
    required_energy = shuttle_throw_mass_t * energy_gain
    supplied_angular = recharge_catch_mass * angular_efficiency * angular_gain
    required_angular = shuttle_throw_mass_t * angular_gain
    energy_residual = (supplied_energy - required_energy) / required_energy
    angular_residual = (supplied_angular - required_angular) / required_angular

    return EarthTetherClosure(
        shuttle_throw_mass_t=shuttle_throw_mass_t,
        recharge_catch_mass_t=recharge_catch_mass,
        recharge_surface_launch_mass_t=recharge_surface_launch_mass,
        throw_delta_v_m_s=throw_delta_v * 1000.0,
        energy_gain_mj_per_kg=energy_gain,
        specific_angular_momentum_gain_km2_s=angular_gain,
        energy_sizing_mass_t=energy_sizing_mass,
        angular_momentum_sizing_mass_t=angular_sizing_mass,
        energy_residual_fraction=energy_residual,
        angular_momentum_residual_fraction=angular_residual,
        controlling_balance=(
            "energy"
            if energy_sizing_mass > angular_sizing_mass + 1e-12
            else "angular_momentum"
            if angular_sizing_mass > energy_sizing_mass + 1e-12
            else "coincident_in_symmetric_surrogate"
        ),
    )


def evaluate_reusable_network(
    design: ReusableNetworkDesign,
    node: LunarNodeOption,
    scenario: NetworkScenario,
) -> ArchitectureResult:
    if design.node_id != node.node_id:
        raise ValueError("Reusable design and lunar-node option do not match")
    if design.earth_return_mode != "depot_propulsive":
        raise ValueError("Reusable baseline supports depot_propulsive Earth return only")

    packet = node.orbit_result.packet
    tether_return = node.orbit_result.tether_return
    rejection_reasons: list[str] = []
    if packet.phase_feasible_fraction < 1.0 - 1e-12:
        rejection_reasons.append("analytic lunar packet phasing is not continuous")
    if not tether_return.feasible:
        rejection_reasons.append("simplified lunar tether interface is infeasible")
    if design.shuttle_payload_t <= 0.0 or design.fleet_size < 1:
        rejection_reasons.append("invalid shuttle payload or fleet size")
    if scenario.packet_reusable_service_life_cycles <= 0.0:
        rejection_reasons.append("packet reusable service life must be positive")
    distribution_sum = (
        scenario.earth_distribution_leo_fraction
        + scenario.earth_distribution_meo_transfer_fraction
        + scenario.earth_distribution_gto_fraction
    )
    if abs(distribution_sum - 1.0) > 1e-12:
        rejection_reasons.append("Earth distribution fractions do not sum to one")

    primary_payload_t = design.shuttle_payload_t
    shuttle_dry_t = primary_payload_t * design.shuttle_dry_fraction_of_payload
    distribution_propellant_fraction = propellant_fraction(
        scenario.distribution_packet_dv_m_s, scenario.packet_isp_s
    )
    distribution_useful_fraction = (
        1.0 - distribution_propellant_fraction - scenario.distribution_hardware_fraction
    )
    if distribution_useful_fraction <= 0.0:
        rejection_reasons.append("Earth distribution packet has no useful fraction")
        distribution_useful_fraction = math.nan
    loaded_distribution_mass_t = primary_payload_t / distribution_useful_fraction

    lunar_delta_v = node.orbit_result.tli.ranking_one_way_dv_m_s
    earth_delta_v = earth_transfer_departure_dv_m_s(scenario)
    lunar_insertion_propellant_t = propellant_required_t(
        shuttle_dry_t, lunar_delta_v, scenario.shuttle_isp_s
    )
    earth_tli_propellant_t = propellant_required_t(
        shuttle_dry_t + lunar_insertion_propellant_t,
        earth_delta_v,
        scenario.shuttle_isp_s,
    )
    lunar_departure_propellant_t = propellant_required_t(
        shuttle_dry_t + loaded_distribution_mass_t,
        lunar_delta_v,
        scenario.shuttle_isp_s,
    )
    earth_depot_load_t = earth_tli_propellant_t + lunar_insertion_propellant_t
    lunar_depot_load_t = lunar_departure_propellant_t
    tank_capacity_t = max(earth_depot_load_t, lunar_depot_load_t)
    tank_driver = (
        "lunar_departure_loaded"
        if lunar_depot_load_t >= earth_depot_load_t
        else "earth_TLI_plus_lunar_insertion_empty"
    )
    shuttle_burns = ShuttleBurnLedger(
        earth_departure_dv_m_s=earth_delta_v,
        lunar_insertion_dv_m_s=lunar_delta_v,
        lunar_departure_dv_m_s=lunar_delta_v,
        earth_tli_propellant_t_per_cycle=earth_tli_propellant_t,
        lunar_insertion_propellant_t_per_cycle=lunar_insertion_propellant_t,
        lunar_departure_propellant_t_per_cycle=lunar_departure_propellant_t,
        earth_depot_propellant_t_per_cycle=earth_depot_load_t,
        lunar_depot_propellant_t_per_cycle=lunar_depot_load_t,
        tank_capacity_t=tank_capacity_t,
        tank_driver=tank_driver,
    )

    reusable_fraction = 1.0 - packet.propellant_fraction_p95 - packet.useful_fraction
    casing_payload_fraction = packet.useful_fraction
    if reusable_fraction < -1e-12 or casing_payload_fraction <= 0.0:
        rejection_reasons.append("invalid lunar packet mass partition")
    reusable_fraction = max(0.0, reusable_fraction)
    replacement_factor = reusable_fraction / scenario.packet_reusable_service_life_cycles

    tps_replacement_t = shuttle_dry_t * scenario.tps_replacement_fraction_per_cycle
    distribution_hardware_t = loaded_distribution_mass_t * scenario.distribution_hardware_fraction
    earth_sourced_surface_cargo_t = tps_replacement_t + distribution_hardware_t
    node_feed_t = loaded_distribution_mass_t + lunar_departure_propellant_t + tps_replacement_t
    cycle_gross_launch_t = node_feed_t / casing_payload_fraction
    cycle_surface_mass_t = (
        cycle_gross_launch_t * (1.0 - reusable_fraction)
        - earth_sourced_surface_cargo_t
    )

    fragile_hardware_up_t = scenario.fragile_hardware_up_fraction_of_payload * primary_payload_t
    fragile_hardware_down_t = scenario.fragile_hardware_down_fraction_of_payload * primary_payload_t
    fragile_hardware_t = max(fragile_hardware_up_t, fragile_hardware_down_t)
    lunar_tether_length = tether_return.tether_length_km or math.inf
    lunar_tether_tip_speed = tether_return.tip_speed_km_s or math.inf
    tether_proxy_mass_t = (
        fragile_hardware_t
        * scenario.lunar_tether_mass_ratio
        * (lunar_tether_length / 100.0)
        * (lunar_tether_tip_speed / 2.0) ** 2
    )
    coupled_tether_mass_t = (
        scenario.node_base_mass_t
        + scenario.lunar_tether_hub_mass_t
        + scenario.lunar_tether_isru_ballast_t
        + tether_proxy_mass_t
    )
    reference_exchange_mass_t = max(
        fragile_hardware_t,
        scenario.mass_driver_packet_mass_t * reusable_fraction,
    )
    reference_orbital_kick_m_s = (
        1000.0
        * lunar_tether_tip_speed
        * reference_exchange_mass_t
        / (coupled_tether_mass_t + reference_exchange_mass_t)
    )
    tether_buffer = LunarTetherBuffer(
        node_base_mass_t=scenario.node_base_mass_t,
        structural_hub_mass_t=scenario.lunar_tether_hub_mass_t,
        isru_ballast_t=scenario.lunar_tether_isru_ballast_t,
        tether_proxy_mass_t=tether_proxy_mass_t,
        coupled_mass_t=coupled_tether_mass_t,
        reference_exchange_mass_t=reference_exchange_mass_t,
        reference_orbital_kick_m_s=reference_orbital_kick_m_s,
    )
    lunar_tether_mass_imbalance_t = fragile_hardware_up_t - fragile_hardware_down_t
    lunar_tether_reboost_kwh = (
        abs(lunar_tether_mass_imbalance_t)
        * 1000.0
        * 0.5
        * lunar_tether_tip_speed**2
        / 3.6
        / scenario.lunar_tether_spin_recovery_efficiency
    )

    earth_depot_mass_t = scenario.earth_depot_count * scenario.earth_depot_dry_mass_t
    earth_origin_permanent_mass_t = (
        scenario.node_base_mass_t
        + scenario.lunar_tether_hub_mass_t
        + tether_proxy_mass_t
        + design.fleet_size * shuttle_dry_t
        + earth_depot_mass_t
    )
    orbital_infrastructure_mass_t = (
        earth_origin_permanent_mass_t + scenario.lunar_tether_isru_ballast_t
    )
    lunar_orbit_mass_t = (
        coupled_tether_mass_t + 0.5 * design.fleet_size * shuttle_dry_t
    )
    stationkeeping_propellant_t_per_year = propellant_required_t(
        lunar_orbit_mass_t,
        node.stationkeeping_dv_m_s_per_year,
        scenario.stationkeeping_isp_s,
    )
    fixed_gross_launch_t = stationkeeping_propellant_t_per_year / casing_payload_fraction
    fixed_surface_mass_t = fixed_gross_launch_t * (1.0 - reusable_fraction)

    node_driver_kwh_per_kg = packet.driver_energy_kwh_per_launched_kg
    fixed_driver_energy_kwh = 1000.0 * fixed_gross_launch_t * node_driver_kwh_per_kg
    cycle_driver_energy_kwh = (
        1000.0 * cycle_gross_launch_t * node_driver_kwh_per_kg
        + lunar_tether_reboost_kwh
    )
    annual_driver_energy_kwh = (
        scenario.lunar_power_mw * 1000.0 * 24.0 * 365.0 * scenario.mass_driver_duty_cycle
    )
    remaining_energy_kwh = max(0.0, annual_driver_energy_kwh - fixed_driver_energy_kwh)
    remaining_production_t = max(
        0.0, scenario.surface_production_t_per_year - fixed_surface_mass_t
    )
    cycle_days = (
        scenario.outbound_transit_days
        + design.aerobrake_days
        + scenario.earth_distribution_days
        + scenario.earth_depot_refuel_days
        + scenario.return_transit_days
        + scenario.lunar_turnaround_days
    )
    capacities = {
        "shuttle_fleet": design.fleet_size * 365.0 / cycle_days,
        "lunar_power": remaining_energy_kwh / cycle_driver_energy_kwh,
        "surface_production": remaining_production_t / cycle_surface_mass_t,
    }
    bottleneck, annual_cycles = min(capacities.items(), key=lambda item: item[1])
    annual_cycles = max(0.0, annual_cycles)

    primary_delivered_t = primary_payload_t * annual_cycles
    annual_gross_launch_t = fixed_gross_launch_t + cycle_gross_launch_t * annual_cycles
    surface_mass_t = fixed_surface_mass_t + cycle_surface_mass_t * annual_cycles
    reusable_replacement_t = annual_gross_launch_t * replacement_factor
    annual_tps_replacement_t = tps_replacement_t * annual_cycles
    annual_distribution_hardware_t = distribution_hardware_t * annual_cycles
    earth_sourced_lunar_resupply_t = (
        reusable_replacement_t
        + annual_tps_replacement_t
        + annual_distribution_hardware_t
    )
    annual_driver_energy_used_kwh = (
        fixed_driver_energy_kwh + cycle_driver_energy_kwh * annual_cycles
    )
    packet_driver = mass_driver_metrics(
        packet.muzzle_speed_km_s,
        annual_gross_launch_t,
        scenario.mass_driver_packet_mass_t,
        scenario,
    )
    if packet_driver.peak_electrical_power_mw > scenario.mass_driver_peak_power_limit_mw:
        rejection_reasons.append("mass-driver peak electrical power exceeds limit")

    launch_rate_t_per_day = annual_gross_launch_t / 365.0
    p50_in_flight_t = launch_rate_t_per_day * packet.rendezvous_wait_p50_days
    p95_in_flight_t = launch_rate_t_per_day * packet.rendezvous_wait_p95_days
    reusable_inventory_p50_t = (
        launch_rate_t_per_day
        * (packet.rendezvous_wait_p50_days + scenario.packet_return_turnaround_days)
        * reusable_fraction
    )
    reusable_inventory_p95_t = (
        launch_rate_t_per_day
        * (packet.rendezvous_wait_p95_days + scenario.packet_return_turnaround_days)
        * reusable_fraction
    )
    packet_cycle = PacketCycle(
        propellant_fraction=packet.propellant_fraction_p95,
        reusable_hardware_fraction=reusable_fraction,
        casing_payload_fraction=casing_payload_fraction,
        propellant_t_per_packet=scenario.mass_driver_packet_mass_t * packet.propellant_fraction_p95,
        reusable_hardware_t_per_packet=scenario.mass_driver_packet_mass_t * reusable_fraction,
        casing_payload_t_per_packet=scenario.mass_driver_packet_mass_t * casing_payload_fraction,
        gross_launched_t_per_year=annual_gross_launch_t,
        net_surface_consumed_t_per_year=surface_mass_t,
        reusable_return_t_per_year=annual_gross_launch_t * reusable_fraction,
        reusable_replacement_t_per_year=reusable_replacement_t,
        p50_in_flight_mass_t=p50_in_flight_t,
        p95_in_flight_mass_t=p95_in_flight_t,
        reusable_inventory_p50_t=reusable_inventory_p50_t,
        reusable_inventory_p95_t=reusable_inventory_p95_t,
    )
    lunar_propellant_t = (
        stationkeeping_propellant_t_per_year
        + lunar_departure_propellant_t * annual_cycles
        + annual_gross_launch_t * packet.propellant_fraction_p95
        + loaded_distribution_mass_t * distribution_propellant_fraction * annual_cycles
    )
    earth_propellant_t = earth_depot_load_t * annual_cycles
    total_propellant_t = lunar_propellant_t + earth_propellant_t
    industrial_seed_mass_t = (
        scenario.mass_driver_earth_sourced_mass_t
        + scenario.lunar_power_mw * scenario.power_system_earth_sourced_t_per_mw
        + scenario.mining_refining_earth_sourced_mass_t
        + scenario.surface_support_earth_sourced_mass_t
    )
    mass_provenance = MassProvenanceLedger(
        earth_sourced_orbital_permanent_t=earth_origin_permanent_mass_t,
        earth_sourced_surface_industrial_seed_t=industrial_seed_mass_t,
        earth_sourced_packet_module_inventory_p50_t=reusable_inventory_p50_t,
        earth_sourced_initial_architecture_p50_t=(
            earth_origin_permanent_mass_t
            + industrial_seed_mass_t
            + reusable_inventory_p50_t
        ),
        lunar_isru_orbital_ballast_t=scenario.lunar_tether_isru_ballast_t,
        lunar_isru_surface_consumed_t_per_year=surface_mass_t,
        lunar_isru_primary_payload_t_per_year=primary_delivered_t,
        lunar_isru_propellant_t_per_year=lunar_propellant_t,
        lunar_isru_packet_propellant_t_per_year=(
            annual_gross_launch_t * packet.propellant_fraction_p95
        ),
        earth_sourced_lunar_resupply_t_per_year=earth_sourced_lunar_resupply_t,
        earth_sourced_packet_module_replacements_t_per_year=reusable_replacement_t,
        earth_sourced_tps_replacements_t_per_year=annual_tps_replacement_t,
        earth_sourced_distribution_hardware_t_per_year=annual_distribution_hardware_t,
        earth_sourced_earth_depot_propellant_t_per_year=earth_propellant_t,
        circulating_earth_packet_modules_t_per_year=(
            annual_gross_launch_t * reusable_fraction
        ),
    )
    allocated_surface_t = fixed_surface_mass_t + cycle_surface_mass_t * annual_cycles
    mass_residual = surface_mass_t - allocated_surface_t
    if annual_cycles <= 0.0 or primary_delivered_t <= 0.0:
        rejection_reasons.append("network has zero annual throughput")

    return ArchitectureResult(
        architecture_id=(
            f"network_{design.node_id}_p{primary_payload_t:g}_d"
            f"{design.shuttle_dry_fraction_of_payload:.2f}_f{design.fleet_size}_a"
            f"{design.aerobrake_days:g}_depot"
        ),
        architecture_kind="reusable_network",
        design_label=design.node_id,
        feasible=not rejection_reasons,
        primary_delivered_t_per_year=primary_delivered_t,
        credited_delivered_t_per_year=primary_delivered_t,
        surface_mass_consumed_t_per_year=surface_mass_t,
        lunar_propellant_t_per_year=lunar_propellant_t,
        recharge_catch_t_per_year=0.0,
        recharge_mass_per_primary_mass=0.0,
        driver_energy_kwh_per_primary_kg=(
            annual_driver_energy_used_kwh / (primary_delivered_t * 1000.0)
            if primary_delivered_t > 0.0 else math.inf
        ),
        lunar_propellant_kg_per_primary_kg=(
            lunar_propellant_t / primary_delivered_t if primary_delivered_t > 0.0 else math.inf
        ),
        orbital_infrastructure_mass_t=orbital_infrastructure_mass_t,
        cycle_days=cycle_days,
        annual_cycles_or_launches=annual_cycles,
        p95_latency_days=(
            packet.rendezvous_wait_p95_days
            + scenario.outbound_transit_days
            + design.aerobrake_days
            + scenario.earth_distribution_days
        ),
        bottleneck=bottleneck,
        mass_closure_residual_t_per_year=mass_residual,
        lunar_tether_mass_imbalance_t_per_cycle=lunar_tether_mass_imbalance_t,
        lunar_tether_reboost_kwh_per_cycle=lunar_tether_reboost_kwh,
        mass_driver=packet_driver,
        packet_cycle=packet_cycle,
        shuttle_burns=shuttle_burns,
        lunar_tether_buffer=tether_buffer,
        mass_provenance=mass_provenance,
        earth_propellant_t_per_year=earth_propellant_t,
        total_propellant_t_per_year=total_propellant_t,
        earth_origin_permanent_infrastructure_mass_t=earth_origin_permanent_mass_t,
        total_orbital_inventory_p50_t=(
            orbital_infrastructure_mass_t
            + p50_in_flight_t
            + launch_rate_t_per_day * scenario.packet_return_turnaround_days * reusable_fraction
        ),
        total_orbital_inventory_p95_t=(
            orbital_infrastructure_mass_t
            + p95_in_flight_t
            + launch_rate_t_per_day * scenario.packet_return_turnaround_days * reusable_fraction
        ),
        design_parameters={
            "node_id": design.node_id,
            "shuttle_payload_t": design.shuttle_payload_t,
            "shuttle_dry_fraction": design.shuttle_dry_fraction_of_payload,
            "shuttle_dry_mass_t": shuttle_dry_t,
            "fleet_size": design.fleet_size,
            "aerobrake_days": design.aerobrake_days,
            "earth_return_mode": design.earth_return_mode,
            "stationkeeping_dv_m_s_per_year": node.stationkeeping_dv_m_s_per_year,
            "packet_p95_dv_m_s": packet.continuous_dv_p95_m_s,
            "packet_p95_wait_days": packet.rendezvous_wait_p95_days,
            "lunar_tli_one_way_dv_m_s": lunar_delta_v,
            "lunar_tether_length_km": lunar_tether_length,
        },
        assumptions=(
            node.numerical_evidence,
            "No Earth momentum-exchange tether; empty TLI and lunar insertion are depot-fed",
            "The lunar depot supplies all loaded lunar-departure propellant (stronger than oxidizer-only ISRU)",
            "One-tonne packet mass and 10 km constant-acceleration driver are scenario assumptions, not GitHub inputs",
            "Packet GNC/OMS hardware is recovered; replacement is one service-life fraction per flight",
            "Packet casing and non-reusable structure count as onward payload",
            "Lunar tether ISRU ballast reduces event kick but does not erase cumulative momentum restoration",
            "Earth depot dry mass, tether structure, and TPS are scaling proxies rather than detailed designs",
            "Aerobraking is represented by turnaround time and TPS replacement only",
        ),
        rejection_reasons=tuple(rejection_reasons),
    )


def evaluate_direct_mdr(
    design: DirectMDRDesign,
    scenario: NetworkScenario,
) -> ArchitectureResult:
    prop_fraction = propellant_fraction(
        design.onboard_dv_m_s, scenario.packet_isp_s
    )
    primary_fraction = (
        1.0 - prop_fraction - scenario.direct_vehicle_hardware_fraction
    )
    rejection_reasons: list[str] = []
    if primary_fraction <= 0.0:
        rejection_reasons.append("direct MDR has no primary cargo fraction")
        primary_fraction = math.nan

    energy_per_initial_kg = driver_energy_kwh_per_kg(
        design.mass_driver_speed_km_s, config.MASS_DRIVER_EFFICIENCY
    )
    annual_energy_kwh = (
        scenario.lunar_power_mw
        * 1000.0
        * 24.0
        * 365.0
        * scenario.mass_driver_duty_cycle
    )
    initial_mass_capacities_t = {
        "lunar_power": annual_energy_kwh / (energy_per_initial_kg * 1000.0),
        "surface_production": (
            scenario.surface_production_t_per_year
            / (1.0 - scenario.direct_vehicle_hardware_fraction)
        ),
        "MDR_launch_cadence": (
            scenario.mass_driver_packet_mass_t
            * scenario.direct_max_launches_per_day
            * scenario.operating_days_per_year
        ),
    }
    bottleneck, initial_mass_t = min(
        initial_mass_capacities_t.items(), key=lambda item: item[1]
    )
    primary_delivered_t = initial_mass_t * primary_fraction
    recovered_hardware_t = (
        initial_mass_t
        * scenario.direct_vehicle_hardware_fraction
        * scenario.direct_hardware_recovery_fraction
    )
    credited_delivered_t = primary_delivered_t + recovered_hardware_t
    launch_count = initial_mass_t / scenario.mass_driver_packet_mass_t
    lunar_propellant_t = initial_mass_t * prop_fraction
    direct_driver = mass_driver_metrics(
        design.mass_driver_speed_km_s,
        initial_mass_t,
        scenario.mass_driver_packet_mass_t,
        scenario,
    )
    if direct_driver.peak_electrical_power_mw > scenario.mass_driver_peak_power_limit_mw:
        rejection_reasons.append("mass-driver peak electrical power exceeds limit")
    direct_p50_in_flight_t = initial_mass_t * scenario.direct_transit_days / 365.0
    direct_p95_in_flight_t = (
        initial_mass_t
        * (scenario.direct_transit_days + scenario.direct_parking_wait_p95_days)
        / 365.0
    )
    direct_packet_cycle = PacketCycle(
        propellant_fraction=prop_fraction,
        reusable_hardware_fraction=0.0,
        casing_payload_fraction=1.0 - prop_fraction,
        propellant_t_per_packet=scenario.mass_driver_packet_mass_t * prop_fraction,
        reusable_hardware_t_per_packet=0.0,
        casing_payload_t_per_packet=scenario.mass_driver_packet_mass_t * (1.0 - prop_fraction),
        gross_launched_t_per_year=initial_mass_t,
        net_surface_consumed_t_per_year=(
            initial_mass_t * (1.0 - scenario.direct_vehicle_hardware_fraction)
        ),
        reusable_return_t_per_year=0.0,
        reusable_replacement_t_per_year=0.0,
        p50_in_flight_mass_t=direct_p50_in_flight_t,
        p95_in_flight_mass_t=direct_p95_in_flight_t,
        reusable_inventory_p50_t=0.0,
        reusable_inventory_p95_t=0.0,
    )
    direct_industrial_seed_t = (
        scenario.mass_driver_earth_sourced_mass_t
        + scenario.lunar_power_mw * scenario.power_system_earth_sourced_t_per_mw
        + scenario.mining_refining_earth_sourced_mass_t
        + scenario.surface_support_earth_sourced_mass_t
    )
    direct_earth_hardware_t = (
        initial_mass_t * scenario.direct_vehicle_hardware_fraction
    )
    direct_hardware_wip_p50_t = (
        direct_p50_in_flight_t * scenario.direct_vehicle_hardware_fraction
    )
    direct_provenance = MassProvenanceLedger(
        earth_sourced_orbital_permanent_t=scenario.direct_receiver_mass_t,
        earth_sourced_surface_industrial_seed_t=direct_industrial_seed_t,
        earth_sourced_packet_module_inventory_p50_t=direct_hardware_wip_p50_t,
        earth_sourced_initial_architecture_p50_t=(
            scenario.direct_receiver_mass_t
            + direct_industrial_seed_t
            + direct_hardware_wip_p50_t
        ),
        lunar_isru_orbital_ballast_t=0.0,
        lunar_isru_surface_consumed_t_per_year=(
            initial_mass_t * (1.0 - scenario.direct_vehicle_hardware_fraction)
        ),
        lunar_isru_primary_payload_t_per_year=primary_delivered_t,
        lunar_isru_propellant_t_per_year=lunar_propellant_t,
        lunar_isru_packet_propellant_t_per_year=lunar_propellant_t,
        earth_sourced_lunar_resupply_t_per_year=direct_earth_hardware_t,
        earth_sourced_packet_module_replacements_t_per_year=direct_earth_hardware_t,
        earth_sourced_tps_replacements_t_per_year=0.0,
        earth_sourced_distribution_hardware_t_per_year=0.0,
        earth_sourced_earth_depot_propellant_t_per_year=0.0,
        circulating_earth_packet_modules_t_per_year=0.0,
    )

    if primary_delivered_t <= 0.0:
        rejection_reasons.append("direct MDR has zero annual primary throughput")

    return ArchitectureResult(
        architecture_id=(
            f"direct_dv{design.onboard_dv_m_s:.0f}_v"
            f"{design.mass_driver_speed_km_s:.2f}"
        ),
        architecture_kind="direct_mdr",
        design_label="original_GitHub_CAM_surrogate",
        feasible=not rejection_reasons,
        primary_delivered_t_per_year=primary_delivered_t,
        credited_delivered_t_per_year=credited_delivered_t,
        surface_mass_consumed_t_per_year=(
            initial_mass_t * (1.0 - scenario.direct_vehicle_hardware_fraction)
        ),
        lunar_propellant_t_per_year=lunar_propellant_t,
        recharge_catch_t_per_year=0.0,
        recharge_mass_per_primary_mass=0.0,
        driver_energy_kwh_per_primary_kg=(
            initial_mass_t * 1000.0 * energy_per_initial_kg
            / (primary_delivered_t * 1000.0)
        ),
        lunar_propellant_kg_per_primary_kg=lunar_propellant_t / primary_delivered_t,
        orbital_infrastructure_mass_t=scenario.direct_receiver_mass_t,
        cycle_days=scenario.direct_transit_days,
        annual_cycles_or_launches=launch_count,
        p95_latency_days=(
            scenario.direct_transit_days + scenario.direct_parking_wait_p95_days
        ),
        bottleneck=bottleneck,
        mass_closure_residual_t_per_year=(
            initial_mass_t
            - initial_mass_t
            * (prop_fraction + scenario.direct_vehicle_hardware_fraction + primary_fraction)
        ),
        lunar_tether_mass_imbalance_t_per_cycle=0.0,
        lunar_tether_reboost_kwh_per_cycle=0.0,
        mass_driver=direct_driver,
        packet_cycle=direct_packet_cycle,
        mass_provenance=direct_provenance,
        earth_propellant_t_per_year=0.0,
        total_propellant_t_per_year=lunar_propellant_t,
        earth_origin_permanent_infrastructure_mass_t=scenario.direct_receiver_mass_t,
        total_orbital_inventory_p50_t=scenario.direct_receiver_mass_t + direct_p50_in_flight_t,
        total_orbital_inventory_p95_t=scenario.direct_receiver_mass_t + direct_p95_in_flight_t,
        design_parameters={
            "onboard_dv_m_s": design.onboard_dv_m_s,
            "mass_driver_speed_km_s": design.mass_driver_speed_km_s,
            "planned_burn_count": design.planned_burn_count,
            "primary_cargo_fraction": primary_fraction,
            "propellant_fraction": prop_fraction,
            "packet_mass_t": scenario.mass_driver_packet_mass_t,
        },
        assumptions=(
            "3-4 km/s onboard delta-v and 230 s Isp from original repository",
            "The original GitHub architecture does not specify packet mass or throughput; one-tonne packets and cadence are explicit scenario assumptions",
            "Impulsive burns; no finite-burn or navigation dispersion model",
            "Primary cargo excludes rocket hardware; credited delivery reports recovered hardware separately",
            "Earth parking and receiver operations are represented only by a fixed infrastructure mass",
        ),
        rejection_reasons=tuple(rejection_reasons),
    )


def architecture_dominates(a: ArchitectureResult, b: ArchitectureResult) -> bool:
    """Pareto comparison without arbitrary weights."""

    a_values = (
        -a.primary_delivered_t_per_year,
        a.driver_energy_kwh_per_primary_kg,
        a.lunar_propellant_kg_per_primary_kg,
        a.recharge_mass_per_primary_mass,
        a.orbital_infrastructure_mass_t,
        a.p95_latency_days,
    )
    b_values = (
        -b.primary_delivered_t_per_year,
        b.driver_energy_kwh_per_primary_kg,
        b.lunar_propellant_kg_per_primary_kg,
        b.recharge_mass_per_primary_mass,
        b.orbital_infrastructure_mass_t,
        b.p95_latency_days,
    )
    no_worse = all(x <= y + 1e-12 for x, y in zip(a_values, b_values))
    better = any(x < y - 1e-12 for x, y in zip(a_values, b_values))
    return no_worse and better


def architecture_pareto_front(
    results: Iterable[ArchitectureResult],
) -> list[ArchitectureResult]:
    """Incremental nondominated set; efficient when the surviving front is small."""

    front: list[ArchitectureResult] = []
    for candidate in (result for result in results if result.feasible):
        if any(architecture_dominates(other, candidate) for other in front):
            continue
        front = [
            other
            for other in front
            if not architecture_dominates(candidate, other)
        ]
        front.append(candidate)
    return sorted(
        front,
        key=lambda result: (
            result.architecture_kind,
            -result.primary_delivered_t_per_year,
            result.driver_energy_kwh_per_primary_kg,
        ),
    )


def search_architectures(
    scenario: NetworkScenario | None = None,
) -> list[ArchitectureResult]:
    scenario = scenario or NetworkScenario()
    nodes = lunar_node_options()
    results: list[ArchitectureResult] = []

    for onboard_dv in (3_000.0, 3_500.0, 4_000.0):
        for driver_speed in (2.33, 2.60, 3.00):
            results.append(
                evaluate_direct_mdr(
                    DirectMDRDesign(onboard_dv, driver_speed, 4), scenario
                )
            )

    for node in nodes.values():
        for payload_t in (500.0, 2_000.0, 5_000.0):
            for dry_fraction in (0.08, 0.15, 0.25):
                for fleet_size in (2, 6, 12):
                    for aerobrake_days in (3.0, 10.0, 30.0):
                        design = ReusableNetworkDesign(
                            node_id=node.node_id,
                            shuttle_payload_t=payload_t,
                            shuttle_dry_fraction_of_payload=dry_fraction,
                            fleet_size=fleet_size,
                            aerobrake_days=aerobrake_days,
                            earth_tether_energy_efficiency=0.95,
                            earth_tether_angular_efficiency=0.95,
                            earth_tether_mass_ratio=10.0,
                            earth_return_mode="depot_propulsive",
                        )
                        results.append(evaluate_reusable_network(design, node, scenario))
    return results


def select_network_representatives(
    results: Iterable[ArchitectureResult],
) -> dict[str, ArchitectureResult]:
    feasible = [result for result in results if result.feasible]
    direct = [result for result in feasible if result.architecture_kind == "direct_mdr"]
    network = [
        result for result in feasible if result.architecture_kind == "reusable_network"
    ]
    selected: dict[str, ArchitectureResult] = {}
    if direct:
        direct_min = min(
            direct,
            key=lambda result: (
                result.lunar_propellant_kg_per_primary_kg,
                result.driver_energy_kwh_per_primary_kg,
            ),
        )
        selected["direct_min_propellant"] = direct_min
        direct_max = max(
            direct, key=lambda result: result.primary_delivered_t_per_year
        )
        if direct_max.architecture_id != direct_min.architecture_id:
            selected["direct_max_throughput"] = direct_max
    if network:
        selected["network_max_throughput"] = max(
            network, key=lambda result: result.primary_delivered_t_per_year
        )
        selected["network_min_energy"] = min(
            network,
            key=lambda result: (
                result.driver_energy_kwh_per_primary_kg,
                result.orbital_infrastructure_mass_t,
            ),
        )
        selected["network_min_infrastructure"] = min(
            network,
            key=lambda result: (
                result.orbital_infrastructure_mass_t,
                -result.primary_delivered_t_per_year,
            ),
        )
        constrained = [
            result
            for result in network
            if result.primary_delivered_t_per_year >= 100_000.0
            and result.driver_energy_kwh_per_primary_kg <= 3.0
            and result.recharge_mass_per_primary_mass <= 0.30
        ]
        if constrained:
            selected["network_constrained_compromise"] = min(
                constrained,
                key=lambda result: (
                    result.orbital_infrastructure_mass_t,
                    result.p95_latency_days,
                    result.driver_energy_kwh_per_primary_kg,
                ),
            )
    return selected
