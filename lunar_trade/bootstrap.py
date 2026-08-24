"""Bottom-up staging model for the lunar logistics bootstrap.

Small precursor experiments are kept separate from the mature industrial plant.
The seed-tether mass is a planning bracket, not a validated estimate: it cannot
close until material, taper, tip speed, catch mass, safety factor, and deployment
system are selected.
"""

from __future__ import annotations

from dataclasses import dataclass

from .network_models import ArchitectureResult, NetworkScenario


@dataclass(frozen=True)
class BootstrapAssumptions:
    survey_test_years: float = 1.5
    seed_tether_deployment_years: float = 1.0
    tether_commissioning_years: float = 0.5
    pilot_industry_years: float = 2.0
    industrial_buildout_years: float = 4.0
    operations_ramp_years: float = 2.0

    # Useful delivered hardware only; launch vehicles, transfer stages, and
    # lander/descent propellant are outside this ledger.
    survey_test_payload_low_t: float = 3.0
    survey_test_payload_reference_t: float = 8.0
    survey_test_payload_high_t: float = 20.0

    # Exposed design bracket, not a structural estimate.
    seed_tether_hardware_low_t: float = 71.0
    seed_tether_hardware_reference_t: float = 161.0
    seed_tether_hardware_high_t: float = 251.0

    commissioning_payload_low_t: float = 1.0
    commissioning_payload_reference_t: float = 5.0
    commissioning_payload_high_t: float = 20.0

    # Pilot plant arrives only after the tether passes commissioning.
    pilot_industry_hardware_low_t: float = 50.0
    pilot_industry_hardware_reference_t: float = 200.0
    pilot_industry_hardware_high_t: float = 750.0
    pilot_power_mw: float = 5.0
    pilot_mining_capacity_t_per_year: float = 10_000.0
    early_tether_export_capacity_t_per_year: float = 5_000.0


@dataclass(frozen=True)
class BootstrapPhase:
    phase_index: int
    name: str
    start_year: float
    end_year: float
    earth_import_low_t: float
    earth_sourced_import_t: float
    earth_import_high_t: float
    import_scope: str
    lunar_orbit_export_capacity_t_per_year: float
    cumulative_isru_ballast_t: float
    power_online_mw: float
    mining_capacity_t_per_year: float
    industrial_mining_enabled: bool
    mass_driver_capacity_fraction: float
    packet_module_return_t_per_year: float
    tether_primary_role: str
    exit_criterion: str


@dataclass(frozen=True)
class BootstrapPlan:
    phases: tuple[BootstrapPhase, ...]
    development_import_reference_t: float
    mature_installed_earth_stock_p50_t: float
    mature_lunar_output_t_per_year: float
    mature_packet_module_return_t_per_year: float
    total_duration_years: float
    assumptions: tuple[str, ...]


def _check_bracket(low: float, reference: float, high: float, name: str) -> None:
    if not 0.0 <= low <= reference <= high:
        raise ValueError(f"Invalid {name} low/reference/high bracket")


def build_bootstrap_plan(
    architecture: ArchitectureResult,
    scenario: NetworkScenario,
    assumptions: BootstrapAssumptions | None = None,
) -> BootstrapPlan:
    """Build the corrected test-first, tether-first bootstrap sequence."""

    assumptions = assumptions or BootstrapAssumptions()
    if architecture.mass_provenance is None or architecture.lunar_tether_buffer is None:
        raise ValueError("Bootstrap planning requires provenance and lunar-tether ledgers")

    for values in (
        (assumptions.survey_test_payload_low_t, assumptions.survey_test_payload_reference_t,
         assumptions.survey_test_payload_high_t, "survey/test payload"),
        (assumptions.seed_tether_hardware_low_t, assumptions.seed_tether_hardware_reference_t,
         assumptions.seed_tether_hardware_high_t, "seed-tether hardware"),
        (assumptions.commissioning_payload_low_t, assumptions.commissioning_payload_reference_t,
         assumptions.commissioning_payload_high_t, "commissioning payload"),
        (assumptions.pilot_industry_hardware_low_t, assumptions.pilot_industry_hardware_reference_t,
         assumptions.pilot_industry_hardware_high_t, "pilot-industry hardware"),
    ):
        _check_bracket(*values)

    provenance = architecture.mass_provenance
    buffer = architecture.lunar_tether_buffer
    design = architecture.design_parameters
    mature_surface_seed_t = provenance.earth_sourced_surface_industrial_seed_t
    mature_tether_node_t = buffer.node_base_mass_t + buffer.structural_hub_mass_t + buffer.tether_proxy_mass_t

    # These are correlated staging envelopes: more hardware in the pilot/seed
    # stages means less remains for the mature buildout stage.
    industrial_build_low_t = max(
        0.0, mature_surface_seed_t - assumptions.pilot_industry_hardware_high_t
        + mature_tether_node_t - assumptions.seed_tether_hardware_high_t)
    industrial_build_reference_t = max(
        0.0, mature_surface_seed_t - assumptions.pilot_industry_hardware_reference_t
        + mature_tether_node_t - assumptions.seed_tether_hardware_reference_t)
    industrial_build_high_t = max(
        0.0, mature_surface_seed_t - assumptions.pilot_industry_hardware_low_t
        + mature_tether_node_t - assumptions.seed_tether_hardware_low_t)
    operations_inventory_t = max(
        0.0, provenance.earth_sourced_initial_architecture_p50_t
        - mature_surface_seed_t - mature_tether_node_t)

    phase_inputs = (
        (
            "Survey + interface tests", assumptions.survey_test_years,
            assumptions.survey_test_payload_low_t, assumptions.survey_test_payload_reference_t,
            assumptions.survey_test_payload_high_t,
            "Useful surface payload: prospecting/geotechnical instruments, mobility, dust and power tests, navigation beacons, and a small tether-receiver demonstrator",
            0.0, 0.0, 0.05, 0.0, False, 0.0, 0.0,
            "No tether; test sites and the surface capture interface only",
            "Map candidate sites and demonstrate autonomous survival, regolith handling, navigation, and receiver-interface tests; no production claim",
        ),
        (
            "Seed tether deployment", assumptions.seed_tether_deployment_years,
            assumptions.seed_tether_hardware_low_t, assumptions.seed_tether_hardware_reference_t,
            assumptions.seed_tether_hardware_high_t,
            "Seed tether, hub, deployment hardware, and controls delivered directly to lunar orbit; bracket is unclosed",
            0.0, 0.0, 0.05, 0.0, False, 0.0, 0.0,
            "Deploy and characterize the orbital tether without delivering industrial equipment",
            "Verify deployment, spin state, orbit knowledge, tip guidance, and unloaded momentum management",
        ),
        (
            "Tether commissioning", assumptions.tether_commissioning_years,
            assumptions.commissioning_payload_low_t, assumptions.commissioning_payload_reference_t,
            assumptions.commissioning_payload_high_t,
            "Reusable instrumented targets, surface handling fixtures, and spares; no industrial mining plant",
            100.0, 0.05 * scenario.lunar_tether_isru_ballast_t, 0.10, 0.0, False, 0.0, 0.0,
            "Exchange small inert/test masses; lower a test article and lift locally gathered raw regolith or a counterweight",
            "Close repeated pickup/deposit cycles and measure the signed orbital/spin momentum ledger before useful cargo",
        ),
        (
            "Pilot industry through tether", assumptions.pilot_industry_years,
            assumptions.pilot_industry_hardware_low_t, assumptions.pilot_industry_hardware_reference_t,
            assumptions.pilot_industry_hardware_high_t,
            "Pilot excavation, beneficiation/refining, power, maintenance, and spares delivered after tether acceptance",
            min(assumptions.early_tether_export_capacity_t_per_year, assumptions.pilot_mining_capacity_t_per_year),
            0.30 * scenario.lunar_tether_isru_ballast_t, assumptions.pilot_power_mw,
            assumptions.pilot_mining_capacity_t_per_year, True, 0.0, 0.0,
            "Lower pilot industrial hardware; lift raw regolith/ballast and early products to balance exchanges",
            "Sustain pilot production and balanced exchanges long enough to justify scaling",
        ),
        (
            "Industrial expansion + mass driver", assumptions.industrial_buildout_years,
            industrial_build_low_t, industrial_build_reference_t, industrial_build_high_t,
            "Remainder of the mature surface-industry and tether/node mass proxies; these proxies are not bottom-up designs",
            min(4.0 * assumptions.early_tether_export_capacity_t_per_year,
                0.20 * architecture.primary_delivered_t_per_year),
            scenario.lunar_tether_isru_ballast_t, scenario.lunar_power_mw,
            scenario.surface_production_t_per_year, True, 0.20,
            0.20 * provenance.circulating_earth_packet_modules_t_per_year,
            "Deposit construction equipment and export ballast/products while commissioning mass-driver-to-hub rendezvous",
            "Pass power, full-length shot, targeting, receiver, maintenance, and production-rate acceptance tests",
        ),
        (
            "Packet logistics ramp", assumptions.operations_ramp_years,
            operations_inventory_t, operations_inventory_t, operations_inventory_t,
            "Remaining mature orbital/depot/shuttle and reusable packet-module inventory in the current architecture proxy",
            architecture.primary_delivered_t_per_year, scenario.lunar_tether_isru_ballast_t,
            scenario.lunar_power_mw, scenario.surface_production_t_per_year, True, 1.0,
            provenance.circulating_earth_packet_modules_t_per_year,
            "Return reusable packet GNC/OMS modules to the lunar surface as the primary role",
            "Sustain mature cadence with packet-module recovery, replacement, and momentum closure",
        ),
    )

    phases: list[BootstrapPhase] = []
    start_year = 0.0
    for index, values in enumerate(phase_inputs):
        (name, duration, low, reference, high, import_scope, export, ballast, power,
         mining, industrial, driver, returned, role, exit_criterion) = values
        end_year = start_year + duration
        phases.append(BootstrapPhase(
            phase_index=index, name=name, start_year=start_year, end_year=end_year,
            earth_import_low_t=low, earth_sourced_import_t=reference,
            earth_import_high_t=high, import_scope=import_scope,
            lunar_orbit_export_capacity_t_per_year=export,
            cumulative_isru_ballast_t=ballast, power_online_mw=power,
            mining_capacity_t_per_year=mining, industrial_mining_enabled=industrial,
            mass_driver_capacity_fraction=driver,
            packet_module_return_t_per_year=returned, tether_primary_role=role,
            exit_criterion=exit_criterion))
        start_year = end_year

    development_import_reference_t = sum(p.earth_sourced_import_t for p in phases)
    expected_reference_t = (
        provenance.earth_sourced_initial_architecture_p50_t
        + assumptions.survey_test_payload_reference_t
        + assumptions.commissioning_payload_reference_t)
    if abs(development_import_reference_t - expected_reference_t) > 1e-6:
        raise ValueError("Bootstrap reference allocation does not close")
    if any(p.industrial_mining_enabled or p.mining_capacity_t_per_year > 0 for p in phases[:3]):
        raise ValueError("Industrial mining cannot precede tether commissioning")

    shuttle_payload_t = float(design.get("shuttle_payload_t", 0.0))
    return BootstrapPlan(
        phases=tuple(phases),
        development_import_reference_t=development_import_reference_t,
        mature_installed_earth_stock_p50_t=provenance.earth_sourced_initial_architecture_p50_t,
        mature_lunar_output_t_per_year=architecture.primary_delivered_t_per_year,
        mature_packet_module_return_t_per_year=provenance.circulating_earth_packet_modules_t_per_year,
        total_duration_years=start_year,
        assumptions=(
            "Survey/test payload is a bottom-up planning envelope for useful delivered hardware, not launch mass",
            "No industrial mining or refining occurs before tether commissioning; only small regolith-handling tests are allowed",
            "The seed-tether 71/161/251 t literature-scaled allocation bracket separates cable-only, Earth-supplied cable+facility, and all-mass-imported cases; lunar ISRU ballast is separate",
            "The current mature mass-driver, power, mining/refining, support, depot, node, and tether masses remain top-down architecture proxies",
            f"Transit stages, landers, descent propellant, launch packaging, reserves, and payload adapter mass are excluded; the modeled shuttle payload parameter is {shuttle_payload_t:,.0f} t",
            "ISRU ballast is accumulated only after successful small-mass tether exchanges",
            "The tether leads early delivery/export and later returns reusable packet modules",
        ),
    )
