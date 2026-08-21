#!/usr/bin/env python3
"""Search the complete cislunar logistics cycle and write auditable outputs."""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade.network import (
    architecture_pareto_front,
    evaluate_direct_mdr,
    evaluate_reusable_network,
    lunar_node_options,
    search_architectures,
    select_network_representatives,
)
from lunar_trade.network_models import (
    ArchitectureResult,
    DirectMDRDesign,
    NetworkScenario,
    ReusableNetworkDesign,
)


CSV_FIELDS = (
    "architecture_id",
    "architecture_kind",
    "design_label",
    "feasible",
    "primary_delivered_t_per_year",
    "credited_delivered_t_per_year",
    "surface_mass_consumed_t_per_year",
    "lunar_propellant_t_per_year",
    "recharge_catch_t_per_year",
    "recharge_mass_per_primary_mass",
    "driver_energy_kwh_per_primary_kg",
    "lunar_propellant_kg_per_primary_kg",
    "orbital_infrastructure_mass_t",
    "cycle_days",
    "annual_cycles_or_launches",
    "p95_latency_days",
    "bottleneck",
    "mass_closure_residual_t_per_year",
    "lunar_tether_mass_imbalance_t_per_cycle",
    "lunar_tether_reboost_kwh_per_cycle",
    "earth_tether_throw_mass_t",
    "earth_tether_recharge_catch_mass_t",
    "earth_tether_recharge_surface_launch_mass_t",
    "earth_tether_throw_delta_v_m_s",
    "earth_tether_energy_gain_mj_per_kg",
    "earth_tether_specific_angular_gain_km2_s",
    "earth_tether_energy_residual_fraction",
    "earth_tether_angular_residual_fraction",
    "node_id",
    "shuttle_payload_t",
    "shuttle_dry_fraction",
    "fleet_size",
    "aerobrake_days",
    "earth_tether_energy_efficiency",
    "earth_tether_angular_efficiency",
    "earth_tether_mass_ratio",
    "stationkeeping_dv_m_s_per_year",
    "packet_p95_dv_m_s",
    "packet_p95_wait_days",
    "lunar_tli_one_way_dv_m_s",
    "lunar_tether_length_km",
    "onboard_dv_m_s",
    "mass_driver_speed_km_s",
    "planned_burn_count",
    "primary_cargo_fraction",
    "propellant_fraction",
    "assumptions",
    "rejection_reasons",
)


def result_row(result: ArchitectureResult) -> dict[str, object]:
    closure = result.earth_tether
    row: dict[str, object] = {
        "architecture_id": result.architecture_id,
        "architecture_kind": result.architecture_kind,
        "design_label": result.design_label,
        "feasible": result.feasible,
        "primary_delivered_t_per_year": result.primary_delivered_t_per_year,
        "credited_delivered_t_per_year": result.credited_delivered_t_per_year,
        "surface_mass_consumed_t_per_year": result.surface_mass_consumed_t_per_year,
        "lunar_propellant_t_per_year": result.lunar_propellant_t_per_year,
        "recharge_catch_t_per_year": result.recharge_catch_t_per_year,
        "recharge_mass_per_primary_mass": result.recharge_mass_per_primary_mass,
        "driver_energy_kwh_per_primary_kg": result.driver_energy_kwh_per_primary_kg,
        "lunar_propellant_kg_per_primary_kg": result.lunar_propellant_kg_per_primary_kg,
        "orbital_infrastructure_mass_t": result.orbital_infrastructure_mass_t,
        "cycle_days": result.cycle_days,
        "annual_cycles_or_launches": result.annual_cycles_or_launches,
        "p95_latency_days": result.p95_latency_days,
        "bottleneck": result.bottleneck,
        "mass_closure_residual_t_per_year": result.mass_closure_residual_t_per_year,
        "lunar_tether_mass_imbalance_t_per_cycle": result.lunar_tether_mass_imbalance_t_per_cycle,
        "lunar_tether_reboost_kwh_per_cycle": result.lunar_tether_reboost_kwh_per_cycle,
        "assumptions": "; ".join(result.assumptions),
        "rejection_reasons": "; ".join(result.rejection_reasons),
    }
    if closure is not None:
        row.update(
            {
                "earth_tether_throw_mass_t": closure.shuttle_throw_mass_t,
                "earth_tether_recharge_catch_mass_t": closure.recharge_catch_mass_t,
                "earth_tether_recharge_surface_launch_mass_t": closure.recharge_surface_launch_mass_t,
                "earth_tether_throw_delta_v_m_s": closure.throw_delta_v_m_s,
                "earth_tether_energy_gain_mj_per_kg": closure.energy_gain_mj_per_kg,
                "earth_tether_specific_angular_gain_km2_s": closure.specific_angular_momentum_gain_km2_s,
                "earth_tether_energy_residual_fraction": closure.energy_residual_fraction,
                "earth_tether_angular_residual_fraction": closure.angular_momentum_residual_fraction,
            }
        )
    row.update(result.design_parameters)
    return {field: row.get(field, "") for field in CSV_FIELDS}


def write_csv(path: Path, results: list[ArchitectureResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for result in results:
            writer.writerow(result_row(result))


def reevaluate_representative(
    result: ArchitectureResult,
    scenario: NetworkScenario,
) -> ArchitectureResult:
    parameters = result.design_parameters
    if result.architecture_kind == "direct_mdr":
        return evaluate_direct_mdr(
            DirectMDRDesign(
                onboard_dv_m_s=float(parameters["onboard_dv_m_s"]),
                mass_driver_speed_km_s=float(parameters["mass_driver_speed_km_s"]),
                planned_burn_count=int(parameters["planned_burn_count"]),
            ),
            scenario,
        )
    node = lunar_node_options()[str(parameters["node_id"])]
    return evaluate_reusable_network(
        ReusableNetworkDesign(
            node_id=str(parameters["node_id"]),
            shuttle_payload_t=float(parameters["shuttle_payload_t"]),
            shuttle_dry_fraction_of_payload=float(
                parameters["shuttle_dry_fraction"]
            ),
            fleet_size=int(parameters["fleet_size"]),
            aerobrake_days=float(parameters["aerobrake_days"]),
            earth_tether_energy_efficiency=float(
                parameters["earth_tether_energy_efficiency"]
            ),
            earth_tether_angular_efficiency=float(
                parameters["earth_tether_angular_efficiency"]
            ),
            earth_tether_mass_ratio=float(parameters["earth_tether_mass_ratio"]),
        ),
        node,
        scenario,
    )


def write_sensitivity(
    path: Path,
    baseline: NetworkScenario,
    representatives: dict[str, ArchitectureResult],
) -> None:
    cases: dict[str, tuple[float, ...]] = {
        "lunar_power_mw": (100.0, 300.0, 1_000.0),
        "mass_driver_duty_cycle": (0.30, 0.60, 0.90),
        "surface_production_t_per_year": (100_000.0, 1_000_000.0, 10_000_000.0),
        "direct_max_launches_per_day": (6.0, 24.0, 96.0),
        "recharge_targeting_dv_m_s": (50.0, 200.0, 500.0),
        "tps_replacement_fraction_per_cycle": (0.0001, 0.001, 0.01),
    }
    fields = (
        "selection",
        "architecture_kind",
        "varied_parameter",
        "parameter_value",
        "feasible",
        "primary_delivered_t_per_year",
        "driver_energy_kwh_per_primary_kg",
        "lunar_propellant_kg_per_primary_kg",
        "recharge_mass_per_primary_mass",
        "orbital_infrastructure_mass_t",
        "p95_latency_days",
        "bottleneck",
        "rejection_reasons",
    )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for label, representative in representatives.items():
            for parameter, values in cases.items():
                for value in values:
                    scenario = replace(baseline, **{parameter: value})
                    result = reevaluate_representative(representative, scenario)
                    writer.writerow(
                        {
                            "selection": label,
                            "architecture_kind": result.architecture_kind,
                            "varied_parameter": parameter,
                            "parameter_value": value,
                            "feasible": result.feasible,
                            "primary_delivered_t_per_year": result.primary_delivered_t_per_year,
                            "driver_energy_kwh_per_primary_kg": result.driver_energy_kwh_per_primary_kg,
                            "lunar_propellant_kg_per_primary_kg": result.lunar_propellant_kg_per_primary_kg,
                            "recharge_mass_per_primary_mass": result.recharge_mass_per_primary_mass,
                            "orbital_infrastructure_mass_t": result.orbital_infrastructure_mass_t,
                            "p95_latency_days": result.p95_latency_days,
                            "bottleneck": result.bottleneck,
                            "rejection_reasons": "; ".join(result.rejection_reasons),
                        }
                    )


def representative_row(label: str, result: ArchitectureResult) -> str:
    recharge = (
        f"{100.0 * result.recharge_mass_per_primary_mass:.1f}%"
        if result.architecture_kind == "reusable_network"
        else "—"
    )
    return (
        f"| {label.replace('_', ' ').title()} | {result.architecture_kind} | "
        f"{result.design_label} | {result.primary_delivered_t_per_year:,.0f} | "
        f"{result.driver_energy_kwh_per_primary_kg:.2f} | "
        f"{result.lunar_propellant_kg_per_primary_kg:.2f} | {recharge} | "
        f"{result.orbital_infrastructure_mass_t:,.0f} | "
        f"{result.p95_latency_days:.1f} | {result.bottleneck} |"
    )


def design_detail_row(label: str, result: ArchitectureResult) -> str:
    parameters = result.design_parameters
    if result.architecture_kind == "direct_mdr":
        return (
            f"| {label.replace('_', ' ').title()} | — | — | — | — | — | "
            f"— | — | {float(parameters['onboard_dv_m_s']):.0f} m/s onboard; "
            f"{float(parameters['mass_driver_speed_km_s']):.2f} km/s driver |"
        )
    return (
        f"| {label.replace('_', ' ').title()} | "
        f"{float(parameters['shuttle_payload_t']):,.0f} | "
        f"{100.0 * float(parameters['shuttle_dry_fraction']):.0f}% | "
        f"{int(parameters['fleet_size'])} | "
        f"{float(parameters['aerobrake_days']):.0f} | "
        f"{float(parameters['earth_tether_energy_efficiency']):.2f} | "
        f"{float(parameters['earth_tether_angular_efficiency']):.2f} | "
        f"{float(parameters['earth_tether_mass_ratio']):.0f} | — |"
    )


def write_summary(
    path: Path,
    scenario: NetworkScenario,
    results: list[ArchitectureResult],
    pareto: list[ArchitectureResult],
    representatives: dict[str, ArchitectureResult],
) -> None:
    feasible = [result for result in results if result.feasible]
    kind_counts = Counter(result.architecture_kind for result in results)
    bottleneck_counts = Counter(
        result.bottleneck
        for result in feasible
        if result.architecture_kind == "reusable_network"
    )
    rejection_counts = Counter(
        reason
        for result in results
        if not result.feasible
        for reason in result.rejection_reasons
    )
    pareto_kind_counts = Counter(result.architecture_kind for result in pareto)
    network = [
        result
        for result in feasible
        if result.architecture_kind == "reusable_network"
    ]
    direct = [
        result for result in feasible if result.architecture_kind == "direct_mdr"
    ]

    recharge_range = (
        min(result.recharge_mass_per_primary_mass for result in network),
        max(result.recharge_mass_per_primary_mass for result in network),
    )
    network_throughput_range = (
        min(result.primary_delivered_t_per_year for result in network),
        max(result.primary_delivered_t_per_year for result in network),
    )
    direct_throughput_range = (
        min(result.primary_delivered_t_per_year for result in direct),
        max(result.primary_delivered_t_per_year for result in direct),
    )

    lines = [
        "# End-to-end cislunar logistics network trade",
        "",
        "## Outcome",
        "",
        "This run closes mass accounting and sizes the Earth-tether recharge stream",
        "against separate orbital-energy and angular-momentum equations. It does **not**",
        "yet prove tether geometry, aerocapture, fixed-rail packet targeting, or reliable",
        "operations. Results are accounting-feasible architecture hypotheses.",
        "",
        f"The reusable designs deliver {network_throughput_range[0]:,.0f}–{network_throughput_range[1]:,.0f} primary t/year",
        f"in the searched grid; direct MDR cases deliver {direct_throughput_range[0]:,.0f}–{direct_throughput_range[1]:,.0f} primary t/year.",
        f"The Earth-tether surrogate requires recharge catch mass equal to {100.0 * recharge_range[0]:.1f}%–{100.0 * recharge_range[1]:.1f}%",
        "of primary shuttle cargo per cycle. This is a system driver, not a rounding term.",
        "",
        "## Common scenario",
        "",
        f"- Lunar electrical power: {scenario.lunar_power_mw:.0f} MW",
        f"- Mass-driver duty cycle: {100.0 * scenario.mass_driver_duty_cycle:.0f}%",
        f"- Surface production ceiling: {scenario.surface_production_t_per_year:,.0f} t/year",
        f"- Shuttle Isp: {scenario.shuttle_isp_s:.0f} s",
        f"- Packet/recharge Isp: {scenario.packet_isp_s:.0f} s",
        f"- Earth tether handoff altitude: {scenario.earth_handoff_altitude_km:.0f} km",
        f"- Recharge targeting allowance: {scenario.recharge_targeting_dv_m_s:.0f} m/s",
        f"- Direct-MDR cadence surrogate: {scenario.direct_packet_initial_mass_t:.0f} t packets × "
        f"{scenario.direct_max_launches_per_day:.0f}/day over {scenario.operating_days_per_year:.0f} days/year",
        "- Earth cargo allocation: "
        f"{100.0 * scenario.earth_distribution_leo_fraction:.0f}% LEO, "
        f"{100.0 * scenario.earth_distribution_meo_transfer_fraction:.0f}% MEO-transfer, "
        f"{100.0 * scenario.earth_distribution_gto_fraction:.0f}% GTO",
        "",
        "## Run accounting",
        "",
        f"- Evaluated: {len(results):,} designs ({dict(kind_counts)})",
        f"- Accounting-feasible: {len(feasible):,}",
        f"- Rejected by closure gates: {len(results) - len(feasible):,}",
        f"- Rejection reasons: {dict(rejection_counts)}",
        f"- Nondominated: {len(pareto):,} ({dict(pareto_kind_counts)})",
        f"- Reusable-network bottlenecks: {dict(bottleneck_counts)}",
        "",
        "## Representative solutions",
        "",
        "| Selection | Architecture | Lunar node / baseline | Primary t/year | Driver kWh/primary kg | Lunar propellant kg/primary kg | Recharge/primary | Orbital infrastructure t* | P95 latency d | Bottleneck |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for label, result in representatives.items():
        lines.append(representative_row(label, result))
    lines.extend(
        [
            "",
            "*Infrastructure mass is a sizing proxy. Tether taper, structural dynamics,",
            "shielding, docking hardware, TPS qualification, and spares are not closed.",
            "",
            "### Representative design variables",
            "",
            "| Selection | Shuttle payload t | Shuttle dry/payload | Fleet | Aerobrake d | Earth-tether energy efficiency | Angular efficiency | Tether/payload mass ratio | Direct case |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        ]
    )
    for label, result in representatives.items():
        lines.append(design_detail_row(label, result))
    lines.extend(
        [
            "",
            "## Interface ledger",
            "",
            "| Flow | Source | Sink | Accounted quantities | Remaining physical solve |",
            "|---|---|---|---|---|",
            "| Bulk cargo | Lunar surface | Lunar node | launched mass, packet propellant, driver energy, wait | fixed-rail numerical rendezvous and covariance |",
            "| Aggregated load | Lunar node | Earth-transfer shuttle | cargo packaging, shuttle departure propellant | docking, loading, finite burns |",
            "| Loaded shuttle | Lunar node | Earth distribution | transfer time, aerobrake time, TPS replacement | six-DOF aerocapture and thermal life |",
            "| Customer cargo | Shuttle | LEO/MEO/GTO interfaces | distribution packet propellant and hardware | release states and destination-specific transfers |",
            "| Empty shuttle | Earth orbit | Lunar transfer | tether energy and angular-momentum demand | tether dynamics, catch window, throw targeting |",
            "| Recharge cargo | Lunar surface | Earth tether | driver energy, targeting propellant, catch mass | Moon-to-catch trajectory and post-catch disposition |",
            "| Fragile hardware | Surface ↔ lunar node | Lunar tether | flow rate and tether mass proxy | bidirectional capture and momentum restoration |",
            "| Returning shuttle | Lunar transfer | Lunar node | lunar capture propellant | numerical lunar arrival and docking |",
            "",
            "## What the model falsifies already",
            "",
            "1. The Earth tether cannot be treated as free propulsion. In the symmetric",
            "   surrogate, recharge catch mass is approximately empty-shuttle throw mass",
            "   divided by transfer efficiency. Shuttle dry fraction and retained return",
            "   propellant therefore directly set the recharge stream.",
            "2. The lowest packet-cleanup Δv does not automatically maximize network",
            "   throughput. Fleet cycle time, shuttle dry fraction, Earth-tether efficiency,",
            "   surface production, and driver power can each become the active constraint.",
            "3. Aerobraking is propellant-light but not operations-free. Increasing the",
            "   aerobraking allowance increases fleet inventory and can move the bottleneck",
            "   from lunar production or power to shuttle cadence.",
            "4. Credited recharge cargo is reported separately. Primary throughput cannot",
            "   be inflated by calling momentum-balancing mass customer cargo.",
            "5. Of the searched reusable cases, mismatched energy and angular-momentum",
            "   transfer efficiencies fail the algebraic closure gate. Equal efficiencies",
            "   are not a physical claim; they identify the catch/throw coupling that the",
            "   next signed-trajectory solve has to reproduce or actively manage.",
            "",
            "## Audit and stopping rules",
            "",
            "- Mass closure residual must remain below numerical precision.",
            "- Earth-tether energy and angular-momentum residuals must each be below 1e-9",
            "  in this algebraic model; later trajectory models must use dimensional tolerances.",
            "- Direct MDR hardware is excluded from primary cargo and shown only in credited delivery.",
            "- A reusable design is not promoted on these results alone. It next needs a",
            "  signed Earth-tether catch/throw trajectory and thermal aerocapture feasibility.",
            "- If the numerical Earth-tether solver cannot close both balances with a",
            "  useful post-catch recharge trajectory, the Earth-tether return loop is rejected.",
            "- If fixed-rail packet targeting cannot achieve the lunar-node capture envelope",
            "  over the required powered windows, that node orbit is rejected regardless of",
            "  its analytic packet propellant result.",
            "- One-at-a-time scenario sensitivity for lunar power, driver duty cycle,",
            "  surface production, direct-MDR cadence, recharge targeting, and TPS",
            "  replacement is recorded in `network_sensitivity.csv`.",
            "",
            "## Next fidelity promotions",
            "",
            "1. Earth-tether signed catch/throw geometry and hub-state cycle closure.",
            "2. Loaded-shuttle aerocapture corridor, TPS mass, cooling, and release-orbit sequence.",
            "3. Fixed-rail numerical packet targeting against the maintained lunar ephemeris.",
            "4. Lunar arrival/capture for the empty shuttle.",
            "5. Discrete-event queues, failures, spares, missed catches, and disposal states.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    scenario = NetworkScenario()
    results = search_architectures(scenario)
    pareto = architecture_pareto_front(results)
    representatives = select_network_representatives(results)

    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(exist_ok=True)
    write_csv(results_dir / "network_architectures.csv", results)
    write_csv(results_dir / "network_pareto.csv", pareto)
    write_sensitivity(
        results_dir / "network_sensitivity.csv", scenario, representatives
    )
    write_summary(
        results_dir / "system_architecture_trade.md",
        scenario,
        results,
        pareto,
        representatives,
    )
    manifest = {
        "model": "end-to-end cislunar logistics cycle screen",
        "scenario": asdict(scenario),
        "design_count": len(results),
        "feasible_count": sum(result.feasible for result in results),
        "pareto_count": len(pareto),
        "interfaces": [
            "lunar mass driver to staging node",
            "lunar fragile-hardware tether",
            "reusable Earth-transfer shuttle",
            "atmospheric braking and Earth distribution",
            "Earth tether empty-shuttle throw",
            "dedicated lunar recharge-cargo catch",
            "empty-shuttle lunar return and capture",
        ],
        "model_limits": [
            "accounting and surrogate physics only",
            "no fixed-rail numerical packet targeting",
            "no finite tether dynamics or structural taper",
            "no aerothermal trajectory",
            "no discrete-event failure simulation",
        ],
    }
    (results_dir / "network_run_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"evaluated={len(results)} "
        f"feasible={sum(result.feasible for result in results)} "
        f"pareto={len(pareto)}"
    )
    for label, result in representatives.items():
        print(
            f"{label}: kind={result.architecture_kind} "
            f"primary={result.primary_delivered_t_per_year:.0f}t/y "
            f"energy={result.driver_energy_kwh_per_primary_kg:.2f}kWh/kg "
            f"prop={result.lunar_propellant_kg_per_primary_kg:.2f}kg/kg "
            f"infra={result.orbital_infrastructure_mass_t:.0f}t "
            f"bottleneck={result.bottleneck}"
        )


if __name__ == "__main__":
    main()
