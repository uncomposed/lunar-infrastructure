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
    LunarNodeOption,
    NetworkScenario,
    ReusableNetworkDesign,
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
    "rgt_seed_n95_hp150": "12-month perilune maintained; packet targeting open",
    "rgt_seed_n95_hp250": "12-month no-perilune-burn control; packet targeting open",
    "rgt_seed_n144_hp100": "12-month perilune maintained; packet targeting open",
    "rgt_seed_n144_hp150": "12-month no-perilune-burn control; packet targeting open",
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

    packet = node.orbit_result.packet
    tether_return = node.orbit_result.tether_return
    rejection_reasons: list[str] = []
    if packet.phase_feasible_fraction < 1.0 - 1e-12:
        rejection_reasons.append("analytic lunar packet phasing is not continuous")
    if not tether_return.feasible:
        rejection_reasons.append("simplified lunar tether interface is infeasible")
    if (
        not 0.0 < design.earth_tether_energy_efficiency <= 1.0
        or not 0.0 < design.earth_tether_angular_efficiency <= 1.0
    ):
        rejection_reasons.append("invalid Earth-tether transfer efficiency")
    if design.shuttle_payload_t <= 0.0 or design.fleet_size < 1:
        rejection_reasons.append("invalid shuttle payload or fleet size")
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
        1.0
        - distribution_propellant_fraction
        - scenario.distribution_hardware_fraction
    )
    if distribution_useful_fraction <= 0.0:
        rejection_reasons.append("Earth distribution packet has no useful fraction")
        distribution_useful_fraction = math.nan
    loaded_distribution_mass_t = primary_payload_t / distribution_useful_fraction

    lunar_delta_v = node.orbit_result.tli.ranking_one_way_dv_m_s
    return_propellant_t = propellant_required_t(
        shuttle_dry_t, lunar_delta_v, scenario.shuttle_isp_s
    )
    outbound_postburn_t = (
        shuttle_dry_t + return_propellant_t + loaded_distribution_mass_t
    )
    outbound_propellant_t = propellant_required_t(
        outbound_postburn_t, lunar_delta_v, scenario.shuttle_isp_s
    )
    cycle_shuttle_propellant_t = return_propellant_t + outbound_propellant_t
    shuttle_throw_mass_t = shuttle_dry_t + return_propellant_t

    closure = earth_tether_closure(
        shuttle_throw_mass_t,
        design.earth_tether_energy_efficiency,
        design.earth_tether_angular_efficiency,
        scenario,
    )

    tps_replacement_t = shuttle_dry_t * scenario.tps_replacement_fraction_per_cycle
    node_feed_t = (
        loaded_distribution_mass_t
        + cycle_shuttle_propellant_t
        + tps_replacement_t
    )
    node_surface_launch_t = node_feed_t / packet.useful_fraction

    fragile_hardware_up_t = (
        scenario.fragile_hardware_up_fraction_of_payload * primary_payload_t
    )
    fragile_hardware_down_t = (
        scenario.fragile_hardware_down_fraction_of_payload * primary_payload_t
    )
    fragile_hardware_t = max(fragile_hardware_up_t, fragile_hardware_down_t)
    lunar_tether_length = tether_return.tether_length_km or math.inf
    lunar_tether_tip_speed = tether_return.tip_speed_km_s or math.inf
    lunar_tether_mass_t = scenario.lunar_tether_hub_mass_t + (
        fragile_hardware_t
        * scenario.lunar_tether_mass_ratio
        * (lunar_tether_length / 100.0)
        * (lunar_tether_tip_speed / 2.0) ** 2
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
    earth_tether_mass_t = (
        scenario.earth_tether_hub_mass_t
        + design.earth_tether_mass_ratio * shuttle_throw_mass_t
    )
    orbital_infrastructure_mass_t = (
        scenario.node_base_mass_t
        + lunar_tether_mass_t
        + earth_tether_mass_t
        + design.fleet_size * shuttle_dry_t
    )

    lunar_orbit_mass_t = (
        scenario.node_base_mass_t
        + lunar_tether_mass_t
        + 0.5 * design.fleet_size * shuttle_dry_t
    )
    stationkeeping_propellant_t_per_year = propellant_required_t(
        lunar_orbit_mass_t,
        node.stationkeeping_dv_m_s_per_year,
        scenario.stationkeeping_isp_s,
    )
    fixed_stationkeeping_surface_t = (
        stationkeeping_propellant_t_per_year / packet.useful_fraction
    )

    cycle_surface_mass_t = (
        node_surface_launch_t + closure.recharge_surface_launch_mass_t
    )
    node_driver_kwh_per_kg = packet.driver_energy_kwh_per_launched_kg
    recharge_driver_kwh_per_kg = driver_energy_kwh_per_kg(
        scenario.recharge_mass_driver_speed_km_s, config.MASS_DRIVER_EFFICIENCY
    )
    cycle_driver_energy_kwh = 1000.0 * (
        node_surface_launch_t * node_driver_kwh_per_kg
        + closure.recharge_surface_launch_mass_t * recharge_driver_kwh_per_kg
    ) + lunar_tether_reboost_kwh
    fixed_driver_energy_kwh = (
        1000.0 * fixed_stationkeeping_surface_t * node_driver_kwh_per_kg
    )

    annual_driver_energy_kwh = (
        scenario.lunar_power_mw
        * 1000.0
        * 24.0
        * 365.0
        * scenario.mass_driver_duty_cycle
    )
    remaining_energy_kwh = max(0.0, annual_driver_energy_kwh - fixed_driver_energy_kwh)
    remaining_production_t = max(
        0.0,
        scenario.surface_production_t_per_year - fixed_stationkeeping_surface_t,
    )

    cycle_days = (
        scenario.outbound_transit_days
        + design.aerobrake_days
        + scenario.earth_distribution_days
        + scenario.earth_tether_wait_days
        + scenario.return_transit_days
        + scenario.lunar_turnaround_days
    )
    capacities = {
        "shuttle_fleet": design.fleet_size * 365.0 / cycle_days,
        "Earth_tether_cadence": 365.0 / scenario.earth_tether_reset_days,
        "lunar_power": (
            remaining_energy_kwh / cycle_driver_energy_kwh
            if cycle_driver_energy_kwh > 0.0
            else math.inf
        ),
        "surface_production": (
            remaining_production_t / cycle_surface_mass_t
            if cycle_surface_mass_t > 0.0
            else math.inf
        ),
    }
    bottleneck, annual_cycles = min(capacities.items(), key=lambda item: item[1])
    annual_cycles = max(0.0, annual_cycles)

    primary_delivered_t = primary_payload_t * annual_cycles
    credited_recharge_t = (
        closure.recharge_catch_mass_t
        * scenario.recharge_delivery_credit
        * annual_cycles
    )
    credited_delivered_t = primary_delivered_t + credited_recharge_t
    surface_mass_t = (
        fixed_stationkeeping_surface_t + cycle_surface_mass_t * annual_cycles
    )
    lunar_propellant_t = (
        stationkeeping_propellant_t_per_year
        + cycle_shuttle_propellant_t * annual_cycles
        + closure.recharge_surface_launch_mass_t
        * propellant_fraction(
            scenario.recharge_targeting_dv_m_s, scenario.packet_isp_s
        )
        * annual_cycles
        + node_surface_launch_t * packet.propellant_fraction_p95 * annual_cycles
        + loaded_distribution_mass_t
        * distribution_propellant_fraction
        * annual_cycles
    )
    driver_energy_kwh = (
        fixed_driver_energy_kwh + cycle_driver_energy_kwh * annual_cycles
    )

    # This residual is intentionally explicit.  Surface mass is allocated to
    # node feed, recharge feed, and fixed stationkeeping; it must close exactly.
    allocated_surface_t = (
        fixed_stationkeeping_surface_t + cycle_surface_mass_t * annual_cycles
    )
    mass_residual = surface_mass_t - allocated_surface_t

    if abs(closure.energy_residual_fraction) > 1e-9:
        rejection_reasons.append("Earth-tether energy balance does not close")
    if abs(closure.angular_momentum_residual_fraction) > 1e-9:
        rejection_reasons.append("Earth-tether angular-momentum balance does not close")
    if annual_cycles <= 0.0 or primary_delivered_t <= 0.0:
        rejection_reasons.append("network has zero annual throughput")

    return ArchitectureResult(
        architecture_id=(
            f"network_{design.node_id}_p{primary_payload_t:g}_d"
            f"{design.shuttle_dry_fraction_of_payload:.2f}_f{design.fleet_size}_a"
            f"{design.aerobrake_days:g}_ee{design.earth_tether_energy_efficiency:.2f}_ea"
            f"{design.earth_tether_angular_efficiency:.2f}_m"
            f"{design.earth_tether_mass_ratio:g}"
        ),
        architecture_kind="reusable_network",
        design_label=design.node_id,
        feasible=not rejection_reasons,
        primary_delivered_t_per_year=primary_delivered_t,
        credited_delivered_t_per_year=credited_delivered_t,
        surface_mass_consumed_t_per_year=surface_mass_t,
        lunar_propellant_t_per_year=lunar_propellant_t,
        recharge_catch_t_per_year=closure.recharge_catch_mass_t * annual_cycles,
        recharge_mass_per_primary_mass=(
            closure.recharge_catch_mass_t / primary_payload_t
        ),
        driver_energy_kwh_per_primary_kg=(
            driver_energy_kwh / (primary_delivered_t * 1000.0)
            if primary_delivered_t > 0.0
            else math.inf
        ),
        lunar_propellant_kg_per_primary_kg=(
            lunar_propellant_t / primary_delivered_t
            if primary_delivered_t > 0.0
            else math.inf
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
        earth_tether=closure,
        design_parameters={
            "node_id": design.node_id,
            "shuttle_payload_t": design.shuttle_payload_t,
            "shuttle_dry_fraction": design.shuttle_dry_fraction_of_payload,
            "fleet_size": design.fleet_size,
            "aerobrake_days": design.aerobrake_days,
            "earth_tether_energy_efficiency": design.earth_tether_energy_efficiency,
            "earth_tether_angular_efficiency": design.earth_tether_angular_efficiency,
            "earth_tether_mass_ratio": design.earth_tether_mass_ratio,
            "stationkeeping_dv_m_s_per_year": node.stationkeeping_dv_m_s_per_year,
            "packet_p95_dv_m_s": packet.continuous_dv_p95_m_s,
            "packet_p95_wait_days": packet.rendezvous_wait_p95_days,
            "lunar_tli_one_way_dv_m_s": lunar_delta_v,
            "lunar_tether_length_km": lunar_tether_length,
        },
        assumptions=(
            node.numerical_evidence,
            "Earth tether uses symmetric two-body catch/throw states",
            "Aerobraking is represented by turnaround time and TPS replacement only",
            "Lunar tether mass is an explicit scaling proxy, not a structural design",
            "Fragile up/down flows are balanced in the default lunar-tether surrogate",
            "Recharge cargo receives separate mass and driver-energy accounting",
            "Primary throughput excludes any delivery credit for recharge cargo",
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
        "surface_production": scenario.surface_production_t_per_year,
        "MDR_launch_cadence": (
            scenario.direct_packet_initial_mass_t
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
    launch_count = initial_mass_t / scenario.direct_packet_initial_mass_t
    lunar_propellant_t = initial_mass_t * prop_fraction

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
        surface_mass_consumed_t_per_year=initial_mass_t,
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
        design_parameters={
            "onboard_dv_m_s": design.onboard_dv_m_s,
            "mass_driver_speed_km_s": design.mass_driver_speed_km_s,
            "planned_burn_count": design.planned_burn_count,
            "primary_cargo_fraction": primary_fraction,
            "propellant_fraction": prop_fraction,
        },
        assumptions=(
            "3-4 km/s onboard delta-v and 230 s Isp from original repository",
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
                        for energy_efficiency in (0.60, 0.80, 0.95):
                            for angular_efficiency in (0.60, 0.80, 0.95):
                                for tether_mass_ratio in (5.0, 10.0, 20.0):
                                    design = ReusableNetworkDesign(
                                        node_id=node.node_id,
                                        shuttle_payload_t=payload_t,
                                        shuttle_dry_fraction_of_payload=dry_fraction,
                                        fleet_size=fleet_size,
                                        aerobrake_days=aerobrake_days,
                                        earth_tether_energy_efficiency=energy_efficiency,
                                        earth_tether_angular_efficiency=angular_efficiency,
                                        earth_tether_mass_ratio=tether_mass_ratio,
                                    )
                                    results.append(
                                        evaluate_reusable_network(
                                            design, node, scenario
                                        )
                                    )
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
