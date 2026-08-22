"""Staged bootstrap scaffold for the depot-fed lunar logistics architecture.

The phase model is deliberately parametric.  It allocates the terrestrial seed
hardware already declared by ``NetworkScenario`` and exposes the handoff from
tether-led early export to mass-driver packet-module return operations.
"""

from __future__ import annotations

from dataclasses import dataclass

from .network_models import ArchitectureResult, NetworkScenario


@dataclass(frozen=True)
class BootstrapAssumptions:
    precursor_years: float = 2.0
    tether_commissioning_years: float = 2.0
    industrial_expansion_years: float = 3.0
    mass_driver_construction_years: float = 3.0
    operations_ramp_years: float = 2.0
    early_tether_export_capacity_t_per_year: float = 5_000.0


@dataclass(frozen=True)
class BootstrapPhase:
    phase_index: int
    name: str
    start_year: float
    end_year: float
    earth_sourced_import_t: float
    lunar_orbit_export_capacity_t_per_year: float
    cumulative_isru_ballast_t: float
    power_online_mw: float
    mining_capacity_t_per_year: float
    mass_driver_capacity_fraction: float
    packet_module_return_t_per_year: float
    tether_primary_role: str
    exit_criterion: str


@dataclass(frozen=True)
class BootstrapPlan:
    phases: tuple[BootstrapPhase, ...]
    earth_sourced_seed_total_p50_t: float
    mature_lunar_output_t_per_year: float
    mature_packet_module_return_t_per_year: float
    total_duration_years: float
    assumptions: tuple[str, ...]


def build_bootstrap_plan(
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    assumptions: BootstrapAssumptions | None = None,
) -> BootstrapPlan:
    """Allocate the mature architecture's stocks into auditable bootstrap phases."""

    assumptions = assumptions or BootstrapAssumptions()
    if architecture.mass_provenance is None or architecture.lunar_tether_buffer is None:
        raise ValueError("Bootstrap planning requires provenance and lunar-tether ledgers")

    provenance = architecture.mass_provenance
    buffer = architecture.lunar_tether_buffer
    design = architecture.design_parameters
    power_mass_t = scenario.lunar_power_mw * scenario.power_system_earth_sourced_t_per_mw
    mining_mass_t = scenario.mining_refining_earth_sourced_mass_t
    support_mass_t = scenario.surface_support_earth_sourced_mass_t
    driver_mass_t = scenario.mass_driver_earth_sourced_mass_t
    tether_node_mass_t = (
        buffer.node_base_mass_t
        + buffer.structural_hub_mass_t
        + buffer.tether_proxy_mass_t
    )
    fleet_mass_t = float(design.get("shuttle_dry_mass_t", 0.0)) * int(
        design.get("fleet_size", 0)
    )
    depot_mass_t = scenario.earth_depot_count * scenario.earth_depot_dry_mass_t
    module_inventory_t = provenance.earth_sourced_packet_module_inventory_p50_t

    imports = (
        0.15 * mining_mass_t + 0.10 * power_mass_t + 0.25 * support_mass_t,
        tether_node_mass_t
        + 0.20 * mining_mass_t
        + 0.15 * power_mass_t
        + 0.25 * support_mass_t,
        0.65 * mining_mass_t + 0.35 * power_mass_t + 0.50 * support_mass_t,
        driver_mass_t + 0.40 * power_mass_t,
        fleet_mass_t + depot_mass_t + module_inventory_t,
    )
    durations = (
        assumptions.precursor_years,
        assumptions.tether_commissioning_years,
        assumptions.industrial_expansion_years,
        assumptions.mass_driver_construction_years,
        assumptions.operations_ramp_years,
    )
    names = (
        "Robotic precursor",
        "Lunar tether commissioning",
        "Industrial expansion",
        "Mass driver + power build",
        "Packet logistics ramp",
    )
    power_fractions = (0.10, 0.25, 0.60, 1.00, 1.00)
    mining_fractions = (0.01, 0.03, 0.25, 0.75, 1.00)
    driver_fractions = (0.0, 0.0, 0.0, 0.20, 1.00)
    ballast_fractions = (0.0, 0.30, 1.00, 1.00, 1.00)
    export_capacities = (
        0.0,
        0.10 * assumptions.early_tether_export_capacity_t_per_year,
        assumptions.early_tether_export_capacity_t_per_year,
        min(
            4.0 * assumptions.early_tether_export_capacity_t_per_year,
            0.20 * architecture.primary_delivered_t_per_year,
        ),
        architecture.primary_delivered_t_per_year,
    )
    module_return_fractions = (0.0, 0.0, 0.0, 0.20, 1.00)
    roles = (
        "No tether; surface emplacement",
        "Deposit Earth equipment; lift ballast and commissioning products",
        "Export early ISRU products and grow orbital ballast",
        "Export construction products; commission driver catches",
        "Return reusable packet GNC/OMS modules to the lunar surface",
    )
    exits = (
        "Demonstrate excavation, beneficiation, and autonomous power survival",
        "Close repeated catches/deposits and establish the target ballast mass",
        "Sustain mining, refining, spares, and early lunar-orbit export",
        "Pass full-length shot, peak-power, targeting, and receiver acceptance tests",
        "Sustain mature cadence with packet-module recovery and replacement closure",
    )

    phases: list[BootstrapPhase] = []
    start_year = 0.0
    for index, duration in enumerate(durations):
        end_year = start_year + duration
        phases.append(
            BootstrapPhase(
                phase_index=index,
                name=names[index],
                start_year=start_year,
                end_year=end_year,
                earth_sourced_import_t=imports[index],
                lunar_orbit_export_capacity_t_per_year=export_capacities[index],
                cumulative_isru_ballast_t=(
                    scenario.lunar_tether_isru_ballast_t * ballast_fractions[index]
                ),
                power_online_mw=scenario.lunar_power_mw * power_fractions[index],
                mining_capacity_t_per_year=(
                    scenario.surface_production_t_per_year * mining_fractions[index]
                ),
                mass_driver_capacity_fraction=driver_fractions[index],
                packet_module_return_t_per_year=(
                    provenance.circulating_earth_packet_modules_t_per_year
                    * module_return_fractions[index]
                ),
                tether_primary_role=roles[index],
                exit_criterion=exits[index],
            )
        )
        start_year = end_year

    allocated_imports_t = sum(imports)
    if abs(allocated_imports_t - provenance.earth_sourced_initial_architecture_p50_t) > 1e-6:
        raise ValueError("Bootstrap Earth-sourced seed allocation does not close")

    return BootstrapPlan(
        phases=tuple(phases),
        earth_sourced_seed_total_p50_t=allocated_imports_t,
        mature_lunar_output_t_per_year=architecture.primary_delivered_t_per_year,
        mature_packet_module_return_t_per_year=(
            provenance.circulating_earth_packet_modules_t_per_year
        ),
        total_duration_years=start_year,
        assumptions=(
            "Phase durations and intermediate capacity fractions are planning assumptions",
            "All mass-driver, power, mining/refining, shuttle, depot, and tether structural hardware is Earth-sourced",
            "Packet propellant plus casing/payload are lunar-derived; reusable GNC/OMS modules are Earth-sourced",
            "The lunar tether leads early export and later returns packet modules",
            "No launch-cost, learning-curve, failure, spare, or detailed construction schedule is included",
        ),
    )
