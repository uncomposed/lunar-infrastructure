#!/usr/bin/env python3
"""Search the cislunar logistics cycle and write auditable outputs."""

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
from lunar_trade.bootstrap import build_bootstrap_plan
from lunar_trade.reproducibility import reproducibility_metadata

BASE_FIELDS = (
    "architecture_id", "architecture_kind", "design_label", "feasible",
    "primary_delivered_t_per_year", "surface_mass_consumed_t_per_year",
    "lunar_propellant_t_per_year", "earth_propellant_t_per_year",
    "total_propellant_t_per_year", "driver_energy_kwh_per_primary_kg",
    "orbital_infrastructure_mass_t", "earth_origin_permanent_infrastructure_mass_t",
    "total_orbital_inventory_p50_t", "total_orbital_inventory_p95_t",
    "cycle_days", "annual_cycles_or_launches", "p95_latency_days", "bottleneck",
    "mass_closure_residual_t_per_year", "assumptions", "rejection_reasons",
)
DRIVER_FIELDS = tuple(f"driver_{x}" for x in (
    "packet_mass_t", "track_length_km", "muzzle_speed_km_s", "acceleration_g",
    "shot_duration_s", "electrical_energy_gj_per_shot", "peak_electrical_power_mw",
    "annual_launches", "average_electrical_power_mw",
))
PACKET_FIELDS = tuple(f"packet_{x}" for x in (
    "propellant_fraction", "reusable_hardware_fraction", "casing_payload_fraction",
    "propellant_t_per_packet", "reusable_hardware_t_per_packet", "casing_payload_t_per_packet",
    "gross_launched_t_per_year", "net_surface_consumed_t_per_year",
    "reusable_return_t_per_year", "reusable_replacement_t_per_year",
    "p50_in_flight_mass_t", "p95_in_flight_mass_t",
    "reusable_inventory_p50_t", "reusable_inventory_p95_t",
))
BURN_FIELDS = tuple(f"burn_{x}" for x in (
    "earth_departure_dv_m_s", "lunar_insertion_dv_m_s", "lunar_departure_dv_m_s",
    "earth_tli_propellant_t_per_cycle", "lunar_insertion_propellant_t_per_cycle",
    "lunar_departure_propellant_t_per_cycle", "earth_depot_propellant_t_per_cycle",
    "lunar_depot_propellant_t_per_cycle", "tank_capacity_t", "tank_driver",
))
TETHER_FIELDS = tuple(f"tether_{x}" for x in (
    "node_base_mass_t", "structural_hub_mass_t", "isru_ballast_t", "tether_proxy_mass_t", "coupled_mass_t",
    "reference_exchange_mass_t", "reference_orbital_kick_m_s",
))
PROVENANCE_FIELDS = tuple(f"source_{x}" for x in (
    "earth_sourced_orbital_permanent_t", "earth_sourced_surface_industrial_seed_t",
    "earth_sourced_packet_module_inventory_p50_t", "earth_sourced_initial_architecture_p50_t",
    "lunar_isru_orbital_ballast_t", "lunar_isru_surface_consumed_t_per_year",
    "lunar_isru_primary_payload_t_per_year", "lunar_isru_propellant_t_per_year",
    "lunar_isru_packet_propellant_t_per_year", "earth_sourced_lunar_resupply_t_per_year",
    "earth_sourced_packet_module_replacements_t_per_year",
    "earth_sourced_tps_replacements_t_per_year", "earth_sourced_distribution_hardware_t_per_year",
    "earth_sourced_earth_depot_propellant_t_per_year", "circulating_earth_packet_modules_t_per_year",
))
DESIGN_FIELDS = (
    "node_id", "shuttle_payload_t", "shuttle_dry_fraction", "shuttle_dry_mass_t",
    "fleet_size", "aerobrake_days", "earth_return_mode", "stationkeeping_dv_m_s_per_year",
    "packet_p95_dv_m_s", "packet_p95_wait_days", "lunar_tli_one_way_dv_m_s",
    "lunar_tether_length_km", "onboard_dv_m_s", "mass_driver_speed_km_s",
    "planned_burn_count", "primary_cargo_fraction", "propellant_fraction",
)
CSV_FIELDS = BASE_FIELDS + DRIVER_FIELDS + PACKET_FIELDS + BURN_FIELDS + TETHER_FIELDS + PROVENANCE_FIELDS + DESIGN_FIELDS


def result_row(result: ArchitectureResult) -> dict[str, object]:
    row = {name: getattr(result, name) for name in BASE_FIELDS if name not in {"assumptions", "rejection_reasons"}}
    row["assumptions"] = "; ".join(result.assumptions)
    row["rejection_reasons"] = "; ".join(result.rejection_reasons)
    for prefix, record in (("driver", result.mass_driver), ("packet", result.packet_cycle),
                           ("burn", result.shuttle_burns), ("tether", result.lunar_tether_buffer),
                           ("source", result.mass_provenance)):
        if record is not None:
            row.update({f"{prefix}_{key}": value for key, value in asdict(record).items()})
    row.update(result.design_parameters)
    return {field: row.get(field, "") for field in CSV_FIELDS}


def write_csv(path: Path, results: list[ArchitectureResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result_row(result) for result in results)


def reevaluate(result: ArchitectureResult, scenario: NetworkScenario) -> ArchitectureResult:
    p = result.design_parameters
    if result.architecture_kind == "direct_mdr":
        return evaluate_direct_mdr(
            DirectMDRDesign(float(p["onboard_dv_m_s"]), float(p["mass_driver_speed_km_s"]), int(p["planned_burn_count"])),
            scenario,
        )
    node = lunar_node_options()[str(p["node_id"])]
    return evaluate_reusable_network(
        ReusableNetworkDesign(
            str(p["node_id"]), float(p["shuttle_payload_t"]), float(p["shuttle_dry_fraction"]),
            int(p["fleet_size"]), float(p["aerobrake_days"]), 0.95, 0.95, 10.0,
            "depot_propulsive",
        ),
        node,
        scenario,
    )


def write_sensitivity(path: Path, baseline: NetworkScenario, representatives: dict[str, ArchitectureResult]) -> None:
    cases = {
        "lunar_power_mw": (100.0, 300.0, 1_000.0),
        "mass_driver_duty_cycle": (0.30, 0.60, 0.90),
        "surface_production_t_per_year": (100_000.0, 1_000_000.0, 10_000_000.0),
        "mass_driver_packet_mass_t": (0.5, 1.0, 2.0),
        "mass_driver_track_length_km": (5.0, 10.0, 20.0),
        "mass_driver_peak_power_limit_mw": (500.0, 1_000.0, 2_000.0),
        "packet_reusable_service_life_cycles": (10.0, 100.0, 1_000.0),
        "lunar_tether_isru_ballast_t": (0.0, 500.0, 2_000.0),
        "direct_max_launches_per_day": (500.0, 1_550.0, 3_000.0),
        "tps_replacement_fraction_per_cycle": (0.0001, 0.001, 0.01),
    }
    fields = (
        "selection", "architecture_kind", "varied_parameter", "parameter_value", "feasible",
        "primary_delivered_t_per_year", "driver_peak_power_mw", "driver_annual_launches",
        "lunar_propellant_t_per_year", "earth_propellant_t_per_year",
        "earth_origin_permanent_infrastructure_mass_t", "total_orbital_inventory_p50_t",
        "tether_reference_orbital_kick_m_s", "p95_latency_days", "bottleneck", "rejection_reasons",
    )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for label, representative in representatives.items():
            for parameter, values in cases.items():
                for value in values:
                    result = reevaluate(representative, replace(baseline, **{parameter: value}))
                    writer.writerow({
                        "selection": label, "architecture_kind": result.architecture_kind,
                        "varied_parameter": parameter, "parameter_value": value, "feasible": result.feasible,
                        "primary_delivered_t_per_year": result.primary_delivered_t_per_year,
                        "driver_peak_power_mw": result.mass_driver.peak_electrical_power_mw if result.mass_driver else "",
                        "driver_annual_launches": result.mass_driver.annual_launches if result.mass_driver else "",
                        "lunar_propellant_t_per_year": result.lunar_propellant_t_per_year,
                        "earth_propellant_t_per_year": result.earth_propellant_t_per_year,
                        "earth_origin_permanent_infrastructure_mass_t": result.earth_origin_permanent_infrastructure_mass_t,
                        "total_orbital_inventory_p50_t": result.total_orbital_inventory_p50_t,
                        "tether_reference_orbital_kick_m_s": result.lunar_tether_buffer.reference_orbital_kick_m_s if result.lunar_tether_buffer else "",
                        "p95_latency_days": result.p95_latency_days, "bottleneck": result.bottleneck,
                        "rejection_reasons": "; ".join(result.rejection_reasons),
                    })


def write_bootstrap(path: Path, architecture: ArchitectureResult, scenario: NetworkScenario) -> None:
    plan = build_bootstrap_plan(architecture, scenario)
    payload = asdict(plan)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_summary(path: Path, scenario: NetworkScenario, results: list[ArchitectureResult],
                  pareto: list[ArchitectureResult], representatives: dict[str, ArchitectureResult]) -> None:
    feasible = [r for r in results if r.feasible]
    network = [r for r in feasible if r.architecture_kind == "reusable_network"]
    direct = [r for r in feasible if r.architecture_kind == "direct_mdr"]
    rejection_counts = Counter(reason for r in results if not r.feasible for reason in r.rejection_reasons)
    lines = [
        "# Depot-fed cislunar logistics architecture trade", "", "## Outcome", "",
        "The reusable baseline now has **no Earth momentum-exchange tether**. Empty shuttles receive",
        "TLI and lunar-insertion propellant from Earth depots; loaded shuttles receive lunar-departure",
        "propellant from a lunar depot. Tank capacity is the larger depot load, not their sum.", "",
        "The original GitHub architecture specifies receiver/parking orbits, 2.33–3.0 km/s ejection,",
        "and 3–4 km/s onboard delta-v, but **does not specify packet mass or annual throughput**.",
        "The one-tonne packet and direct-case cadence are explicit comparison assumptions.", "",
        f"Feasible reusable throughput: {min(r.primary_delivered_t_per_year for r in network):,.0f}–{max(r.primary_delivered_t_per_year for r in network):,.0f} t/y.",
        f"Feasible direct-surrogate throughput: {min(r.primary_delivered_t_per_year for r in direct):,.0f}–{max(r.primary_delivered_t_per_year for r in direct):,.0f} t/y.", "",
        "## Common scenario", "",
        f"- Packet / track: {scenario.mass_driver_packet_mass_t:.1f} t / {scenario.mass_driver_track_length_km:.1f} km",
        f"- Peak-power gate: {scenario.mass_driver_peak_power_limit_mw:,.0f} MW",
        f"- Lunar power / duty: {scenario.lunar_power_mw:.0f} MW / {100 * scenario.mass_driver_duty_cycle:.0f}%",
        f"- Surface production: {scenario.surface_production_t_per_year:,.0f} t/y",
        f"- Reusable packet-module life: {scenario.packet_reusable_service_life_cycles:,.0f} flights",
        f"- Lunar-tether ISRU ballast: {scenario.lunar_tether_isru_ballast_t:,.0f} t",
        f"- Earth depot proxies: {scenario.earth_depot_count} × {scenario.earth_depot_dry_mass_t:,.0f} t",
        f"- Direct cadence assumption: {scenario.direct_max_launches_per_day:,.0f} one-tonne shots/day for {scenario.operating_days_per_year:.0f} days/y",
        "", "## Run accounting", "",
        f"- Evaluated {len(results):,}; feasible {len(feasible):,}; rejected {len(results)-len(feasible):,}; Pareto {len(pareto):,}",
        f"- Rejections: {dict(rejection_counts)}", "", "## Representative system metrics", "",
        "| Selection | Architecture | Primary t/y | Lunar prop t/y | Earth prop t/y | Earth-origin permanent t | Orbital inventory P50 t | P95 latency d | Bottleneck |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for label, r in representatives.items():
        lines.append(f"| {label.replace('_',' ').title()} | {r.architecture_kind} | {r.primary_delivered_t_per_year:,.0f} | {r.lunar_propellant_t_per_year:,.0f} | {r.earth_propellant_t_per_year:,.0f} | {r.earth_origin_permanent_infrastructure_mass_t:,.0f} | {r.total_orbital_inventory_p50_t:,.0f} | {r.p95_latency_days:.1f} | {r.bottleneck} |")
    lines += ["", "## Mass-driver and packet ledger", "",
              "| Selection | Packet t | Track km | Muzzle km/s | Peak MW | GJ/shot | Shots/y | Prop kg | Reusable kg | Casing+payload kg | Reusable returns t/y | Reusable inventory P50 t |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, r in representatives.items():
        d, p = r.mass_driver, r.packet_cycle
        if d and p:
            lines.append(f"| {label.replace('_',' ').title()} | {d.packet_mass_t:.2f} | {d.track_length_km:.1f} | {d.muzzle_speed_km_s:.3f} | {d.peak_electrical_power_mw:,.0f} | {d.electrical_energy_gj_per_shot:.3f} | {d.annual_launches:,.0f} | {1000*p.propellant_t_per_packet:,.1f} | {1000*p.reusable_hardware_t_per_packet:,.1f} | {1000*p.casing_payload_t_per_packet:,.1f} | {p.reusable_return_t_per_year:,.0f} | {p.reusable_inventory_p50_t:,.0f} |")
    lines += ["", "## Shuttle burn and tether-buffer ledger", "",
              "| Selection | Shuttle dry/payload t | Earth TLI prop t | Lunar insertion prop t | Loaded lunar departure prop t | Tank t | Tank driver | ISRU ballast t | Reference kick m/s |",
              "|---|---:|---:|---:|---:|---:|---|---:|---:|"]
    for label, r in representatives.items():
        b, t, p = r.shuttle_burns, r.lunar_tether_buffer, r.design_parameters
        if b and t:
            lines.append(f"| {label.replace('_',' ').title()} | {float(p['shuttle_dry_mass_t']):,.0f}/{float(p['shuttle_payload_t']):,.0f} | {b.earth_tli_propellant_t_per_cycle:,.1f} | {b.lunar_insertion_propellant_t_per_cycle:,.1f} | {b.lunar_departure_propellant_t_per_cycle:,.1f} | {b.tank_capacity_t:,.1f} | {b.tank_driver} | {t.isru_ballast_t:,.0f} | {t.reference_orbital_kick_m_s:.2f} |")
    compromise = representatives.get("network_constrained_compromise")
    if compromise and compromise.mass_provenance:
        source = compromise.mass_provenance
        lines += [
            "", "## Earth-sourced versus lunar-derived mass", "",
            "| Stock or annual flow | Earth-sourced t | Lunar-derived t |", "|---|---:|---:|",
            f"| Initial architecture at P50 packet inventory | {source.earth_sourced_initial_architecture_p50_t:,.0f} | {source.lunar_isru_orbital_ballast_t:,.0f} |",
            f"| Permanent orbital infrastructure | {source.earth_sourced_orbital_permanent_t:,.0f} | {source.lunar_isru_orbital_ballast_t:,.0f} |",
            f"| Surface industrial seed | {source.earth_sourced_surface_industrial_seed_t:,.0f} | — |",
            f"| Annual lunar-surface material consumption | {source.earth_sourced_lunar_resupply_t_per_year:,.0f} | {source.lunar_isru_surface_consumed_t_per_year:,.0f} |",
            f"| Annual propellant by source location | {source.earth_sourced_earth_depot_propellant_t_per_year:,.0f} | {source.lunar_isru_propellant_t_per_year:,.0f} |",
            f"| Packet-module circulation (not consumption) | {source.circulating_earth_packet_modules_t_per_year:,.0f} | — |",
            "", "Earth-sourced surface seed includes the mass driver, power system, mining/refining plant, and surface support equipment. Lunar material includes packet propellant, packet casing/payload, shuttle propellant supplied at the lunar depot, and ballast. Annual Earth resupply is packet-module replacement, TPS replacement, and distribution hardware; it is not counted as lunar production.",
        ]
        bootstrap = build_bootstrap_plan(compromise, scenario)
        lines += ["", "## Bootstrap sequence", "",
                  "Imports are useful Earth-sourced architecture hardware, excluding launch vehicles, transfer stages, landers, and descent propellant. Early-phase low/reference/high values are planning envelopes; the seed-tether bracket is not a structural estimate.", "",
                  "| Phase | Years | Earth imports low/ref/high t | Lunar-orbit export capacity t/y | Ballast t | Power MW | Mining t/y | Driver capacity | Packet modules returned t/y | Tether role |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for phase in bootstrap.phases:
            lines.append(
                f"| {phase.name} | {phase.start_year:g}–{phase.end_year:g} | {phase.earth_import_low_t:,.0f} / {phase.earth_sourced_import_t:,.0f} / {phase.earth_import_high_t:,.0f} | "
                f"{phase.lunar_orbit_export_capacity_t_per_year:,.0f} | {phase.cumulative_isru_ballast_t:,.0f} | "
                f"{phase.power_online_mw:g} | {phase.mining_capacity_t_per_year:,.0f} | "
                f"{100 * phase.mass_driver_capacity_fraction:.0f}% | {phase.packet_module_return_t_per_year:,.0f} | {phase.tether_primary_role} |"
            )
    lines += [
        "", "## Typed interface ledger", "",
        "| Layer | Accounted | Still open |", "|---|---|---|",
        "| Resources | lunar/Earth propellant, surface feed, electrical energy | mining and propellant-plant mass/power |",
        "| Permanent assets | node, shuttles, depot and tether proxies; ISRU ballast tagged | depot sizing, spares, shielding, tether taper |",
        "| Circulating assets | packet WIP and reusable-module inventory at P50/P95 | return routing, failure and inspection |",
        "| Shuttle execution | empty TLI, empty lunar insertion, loaded lunar departure | finite burns, boiloff, reserves, aerothermal path |",
        "| Lunar tether | exchange kick with ISRU ballast | signed orbital/spin momentum cycle and catch covariance |",
        "| Verification | mass closure, peak-power gate, Pareto and sensitivity tests | fixed-rail targeting and discrete-event reliability |",
        "", "## Findings and stopping rules", "",
        "1. Hub ballast reduces the immediate center-of-mass orbital kick. It does not add spin inertia at the hub, restore spin energy, or erase cumulative momentum restoration.",
        "2. One-tonne shots turn the launcher into a hundreds-of-megawatts peak-power problem. Packet mass, track length, and muzzle speed remain exposed for falsification.",
        "3. The recoverable 5% GNC/OMS module saves lunar material only if its return loop closes; both WIP and replacement mass are reported.",
        "4. Removing the Earth tether trades away tether/recharge mass for terrestrial depot propellant and depot hardware. Boiloff and Earth launch cost remain open.",
        "5. Reject a case if mass closure fails, peak power exceeds the gate, a depot load exceeds tank capacity, numerical packet targeting misses the hub rendezvous envelope, or a signed tether cycle accumulates unrecoverable momentum.",
        "", "## Audit notes", "",
        "- `network_architectures.csv` exposes packet, driver, burn, tether, and inventory fields.",
        "- `network_sensitivity.csv` varies packet mass, track/power, module life, ballast, production, power, cadence, and TPS loss.",
        "- Orbital inventory includes permanent assets plus gross packets in flight; it is not mislabeled as dry infrastructure.",
        "- Earth-origin permanent mass excludes lunar ISRU ballast but includes two depot proxies.",
        "- The prior error caught here was treating a 100 t local cadence surrogate as a GitHub packet-size claim.",
        "- The corrected bootstrap also removes the prior top-down precursor formula that assigned 15% of the mature mining plant, 10% of mature power, and 25% of support hardware before the tether existed.",
    ]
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
    write_sensitivity(results_dir / "network_sensitivity.csv", scenario, representatives)
    compromise = representatives["network_constrained_compromise"]
    write_bootstrap(results_dir / "bootstrap_architecture.json", compromise, scenario)
    write_summary(results_dir / "system_architecture_trade.md", scenario, results, pareto, representatives)
    manifest = {
        "reproducibility": reproducibility_metadata(REPO_ROOT),
        "model": "depot-fed cislunar logistics cycle screen", "scenario": asdict(scenario),
        "design_count": len(results), "feasible_count": sum(r.feasible for r in results),
        "pareto_count": len(pareto),
        "interfaces": ["Earth/lunar mass provenance", "staged industrial bootstrap", "one-tonne packets", "recoverable packet modules", "lunar tether with ISRU ballast",
                       "reusable shuttle", "Earth depots", "lunar depot", "Earth distribution"],
        "model_limits": ["GitHub does not specify packet mass or throughput", "constant-acceleration driver",
                         "no fixed-rail targeting", "no signed tether cycle", "no aerothermal trajectory",
                         "depot dry masses are proxies; no boiloff", "no discrete-event failures"],
    }
    (results_dir / "network_run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"evaluated={len(results)} feasible={sum(r.feasible for r in results)} pareto={len(pareto)}")
    for label, r in representatives.items():
        peak = r.mass_driver.peak_electrical_power_mw if r.mass_driver else float("nan")
        print(f"{label}: kind={r.architecture_kind} primary={r.primary_delivered_t_per_year:.0f}t/y lunar_prop={r.lunar_propellant_t_per_year:.0f}t/y earth_prop={r.earth_propellant_t_per_year:.0f}t/y peak={peak:.0f}MW earth_origin_infra={r.earth_origin_permanent_infrastructure_mass_t:.0f}t bottleneck={r.bottleneck}")


if __name__ == "__main__":
    main()
