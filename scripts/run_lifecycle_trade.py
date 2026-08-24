#!/usr/bin/env python3
"""Generate the auditable end-to-end lunar transport mass trade."""

from __future__ import annotations

import csv
from dataclasses import asdict, fields, replace
import json
import math
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade.lifecycle import (
    LifecycleAssumptions,
    compare_lunar_tether_to_landers,
    screen_earth_launch_burden,
    screen_earth_tether_throughput,
    screen_end_to_end_architectures,
    screen_lunar_delivery_alternatives,
    screen_lunar_oxygen,
    screen_lunar_oxygen_depot_delivery,
    screen_tether_mismatch_energy,
    screen_tether_taper_ratio,
)
from lunar_trade.network import (
    earth_transfer_departure_dv_m_s,
    search_architectures,
    select_network_representatives,
)
from lunar_trade.network_models import NetworkScenario
from lunar_trade.reproducibility import reproducibility_metadata


RESULTS = REPO_ROOT / "results"
INBOUND_FLOWS = (100.0, 500.0, 1_000.0, 5_000.0, 20_000.0)


def _write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _years(value: float) -> str:
    return "none" if not math.isfinite(value) else f"{value:.2f}"


def _number(value: object) -> str:
    if value is None:
        return "not capped"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:,.6g}"
    return str(value)


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    scenario = NetworkScenario()
    assumptions = LifecycleAssumptions()
    architecture = select_network_representatives(search_architectures(scenario))[
        "network_constrained_compromise"
    ]
    burns = architecture.shuttle_burns
    if burns is None:
        raise RuntimeError("Reference architecture has no burn ledger")
    reference_tli_dv_m_s = earth_transfer_departure_dv_m_s(
        replace(
            scenario,
            earth_handoff_altitude_km=assumptions.reference_leo_altitude_km,
        )
    )

    end_to_end_rows: list[dict[str, object]] = []
    for flow in INBOUND_FLOWS:
        end_to_end_rows.extend(
            asdict(row)
            for row in screen_end_to_end_architectures(
                architecture, scenario, flow, assumptions
            )
        )
    _write_rows(RESULTS / "lifecycle_end_to_end.csv", end_to_end_rows)

    oxygen_rows = [
        asdict(screen_lunar_oxygen(architecture, cadence, assumptions))
        for cadence in (5.0, 10.0, 25.0, 50.0, 100.0, 219.0, 365.0)
    ]
    _write_rows(RESULTS / "lifecycle_oxygen_cadence.csv", oxygen_rows)

    lunar_delivery_rows: list[dict[str, object]] = []
    lunar_comparison_rows: list[dict[str, object]] = []
    for tether_mass_t in (71.0, 161.0, 251.0):
        for dry_fraction in (9.8 / 15.0, 3030.0 / 1732.0, 3788.0 / 1732.0):
            for reserve in (0.0, 0.03, 0.05, 0.10):
                variant = replace(
                    assumptions,
                    lunar_tether_earth_mass_t=tether_mass_t,
                    reusable_lander_dry_fraction_of_payload=dry_fraction,
                    minimum_lander_propellant_reserve_fraction=reserve,
                )
                variant_fields = {
                    "lunar_tether_earth_mass_t": tether_mass_t,
                    "reusable_lander_dry_fraction_of_payload": dry_fraction,
                    "minimum_lander_propellant_reserve_fraction": reserve,
                }
                for mode in ("all_earth", "surface_lox", "surface_and_orbit_lox"):
                    for flow in INBOUND_FLOWS:
                        lunar_delivery_rows.extend(
                            {**variant_fields, **asdict(row)}
                            for row in screen_lunar_delivery_alternatives(
                                flow, mode, variant
                            )
                        )
                        lunar_comparison_rows.extend(
                            {**variant_fields, **asdict(row)}
                            for row in compare_lunar_tether_to_landers(
                                flow, mode, variant
                            )
                        )
    _write_rows(
        RESULTS / "lifecycle_lunar_delivery_sensitivity.csv", lunar_delivery_rows
    )
    _write_rows(
        RESULTS / "lifecycle_lunar_tether_comparison.csv", lunar_comparison_rows
    )

    earth_tether_rows: list[dict[str, object]] = []
    for mass_ratio in (5.0, 10.0, 20.0):
        for reset_days in (10.0, 30.0, 60.0):
            scenario_variant = replace(scenario, earth_tether_reset_days=reset_days)
            for event_t in (15.0, 50.0, 500.0):
                for flow in INBOUND_FLOWS:
                    variant = replace(
                        assumptions,
                        earth_tether_mass_ratio=mass_ratio,
                        available_earth_tether_recharge_launch_t_per_year=(
                            architecture.primary_delivered_t_per_year
                        ),
                    )
                    earth_tether_rows.append(
                        {
                            "earth_tether_reset_days": reset_days,
                            "earth_tether_mass_ratio": mass_ratio,
                            **asdict(
                                screen_earth_tether_throughput(
                                    scenario_variant,
                                    flow,
                                    event_t,
                                    assumptions=variant,
                                )
                            ),
                        }
                    )
    _write_rows(RESULTS / "lifecycle_earth_tether_throughput.csv", earth_tether_rows)

    depot_rows = [
        asdict(
            screen_lunar_oxygen_depot_delivery(
                architecture,
                scenario,
                demand,
                destination,
                lunar_lox_supplies_return_oxidizer=lunar_return_oxidizer,
                assumptions=assumptions,
            )
        )
        for destination in ("LEO", "GTO")
        for lunar_return_oxidizer in (False, True)
        for demand in (500.0, 1_000.0, 5_000.0)
    ]
    _write_rows(RESULTS / "lifecycle_lunar_oxygen_depots.csv", depot_rows)

    reference = screen_end_to_end_architectures(
        architecture, scenario, 500.0, assumptions
    )
    baseline = reference[0]
    both_tethers = reference[-2]
    both_tethers_with_leo_lox = reference[-1]
    per_tonne = screen_earth_launch_burden(1.0, architecture, scenario)
    per_tonne_no_capture = screen_earth_launch_burden(
        1.0, architecture, scenario, avoids_lunar_capture_burn=True
    )
    per_tonne_at_leo = screen_earth_launch_burden(
        1.0,
        architecture,
        scenario,
        avoids_tli_burn=True,
        avoids_lunar_capture_burn=True,
    )

    reusable = screen_lunar_delivery_alternatives(
        500.0, "surface_and_orbit_lox", assumptions
    )[1]
    tether = screen_lunar_delivery_alternatives(
        500.0, "surface_and_orbit_lox", assumptions
    )[2]
    reserve_rows = []
    for reserve in (0.0, 0.02, 0.03, 0.05, 0.10):
        row = screen_lunar_delivery_alternatives(
            500.0,
            "surface_and_orbit_lox",
            replace(assumptions, minimum_lander_propellant_reserve_fraction=reserve),
        )[1]
        reserve_rows.append((reserve, row))

    structure_rows = []
    for mass_t in (71.0, 161.0, 251.0):
        rows = screen_end_to_end_architectures(
            architecture,
            scenario,
            500.0,
            replace(assumptions, lunar_tether_earth_mass_t=mass_t),
        )
        structure_rows.append((mass_t, rows[4], rows[-2]))

    exchange_mass_t = (
        tether.required_outbound_counterflow_t_per_year / tether.deliveries_per_year
    )
    mismatch_rows = [
        screen_tether_mismatch_energy(
            exchange_mass_t, tether.deliveries_per_year, mismatch, assumptions
        )
        for mismatch in (0.0, 0.01, 0.05, 0.10)
    ]
    taper_rows = [
        screen_tether_taper_ratio(strength, safety, assumptions)
        for strength in (0.5, 1.0, 2.0, 5.0)
        for safety in (1.0, 2.0)
    ]

    eto_rows = []
    for label, variant in (
        (
            "lower effective dv",
            replace(assumptions, earth_to_leo_effective_dv_m_s=9_000.0),
        ),
        ("reference", assumptions),
        (
            "higher effective dv",
            replace(assumptions, earth_to_leo_effective_dv_m_s=9_700.0),
        ),
        (
            "lower effective Isp",
            replace(assumptions, earth_to_leo_effective_isp_s=330.0),
        ),
        (
            "higher effective Isp",
            replace(assumptions, earth_to_leo_effective_isp_s=380.0),
        ),
    ):
        rows = screen_end_to_end_architectures(architecture, scenario, 500.0, variant)
        eto_rows.append((label, variant, rows[0], rows[-2]))

    stage_rows = []
    for tli_dry, capture_dry in ((0.0, 0.0), (0.08, 0.10), (0.12, 0.15)):
        variant = replace(
            assumptions,
            tli_stage_dry_mass_per_propellant_mass=tli_dry,
            lunar_capture_stage_dry_mass_per_propellant_mass=capture_dry,
        )
        rows = screen_end_to_end_architectures(architecture, scenario, 500.0, variant)
        stage_rows.append((tli_dry, capture_dry, rows[0], rows[-2]))

    depot_reference_rows = [
        screen_lunar_oxygen_depot_delivery(
            architecture,
            scenario,
            1_000.0,
            destination,
            lunar_lox_supplies_return_oxidizer=lunar_return_oxidizer,
            assumptions=assumptions,
        )
        for destination in ("LEO", "GTO")
        for lunar_return_oxidizer in (False, True)
    ]

    assumption_labels = {
        "oxidizer_mass_fraction": "generic LOX fraction of imported propellant",
        "lunar_oxygen_system_earth_mass_t": "initial oxygen plant Earth mass (t)",
        "lunar_oxygen_replacement_fraction_per_year": "oxygen plant replacement (/y)",
        "lunar_oxygen_specific_output_t_per_t_system_year": "oxygen plant output cap (t/t-y)",
        "reference_leo_altitude_km": "reference circular LEO altitude (km)",
        "reference_leo_inclination_deg": "reference LEO inclination (deg)",
        "earth_fuel_reserve_and_loss_fraction": "Earth fuel reserve + logistics loss",
        "lunar_lox_delivery_loss_fraction": "LEO LOX transfer/loss fraction",
        "oxygen_shuttle_payload_t": "oxygen shuttle LOX payload (t)",
        "oxygen_shuttle_dry_fraction_of_payload": "oxygen shuttle dry/payload",
        "oxygen_shuttle_service_life_cycles": "oxygen shuttle service life (cycles)",
        "oxygen_shuttle_turnaround_days": "oxygen shuttle turnaround (days)",
        "lunar_tether_earth_mass_t": "Earth-supplied lunar tether + facility (t/unit)",
        "lunar_tether_isru_counterbalance_t": "initial lunar-ISRU counterbalance (t/unit)",
        "lunar_tether_receiver_earth_mass_t": "surface receiver Earth mass (t/unit)",
        "lunar_tether_replacement_fraction_per_year": "lunar tether replacement (/y)",
        "tether_terminal_kit_fraction_of_payload": "terminal kit/payload",
        "lander_payload_t": "lander delivery event payload (t)",
        "reusable_lander_dry_fraction_of_payload": "reusable lander dry/payload",
        "reusable_lander_service_life_cycles": "reusable lander life (cycles)",
        "reusable_lander_turnaround_days": "lander turnaround (days)",
        "reusable_lander_propellant_capacity_t": "lander propellant capacity (t)",
        "reusable_lander_incremental_dry_mass_per_added_capacity": "added tank-system dry / added capacity",
        "minimum_lander_propellant_reserve_fraction": "required lander tank reserve",
        "expendable_lander_dry_fraction_of_payload": "expendable lander dry/payload",
        "lander_oxidizer_mass_fraction": "lander LOX fraction",
        "propulsive_descent_dv_m_s": "lander descent dv (m/s)",
        "propulsive_ascent_dv_m_s": "lander ascent dv (m/s)",
        "tether_residual_descent_dv_m_s": "tether terminal dv (m/s)",
        "lander_isp_s": "lander/transfer Isp (s)",
        "lunar_tether_reset_days": "lunar tether reset (days)",
        "lunar_delivery_operating_days_per_year": "operating days/year",
        "available_lunar_tether_counterflow_t_per_year": "optional lunar handling cap (t/y)",
        "earth_tether_energy_efficiency": "Earth tether energy-transfer efficiency",
        "earth_tether_angular_efficiency": "Earth tether angular-momentum efficiency",
        "earth_tether_mass_ratio": "Earth tether mass/throw mass",
        "earth_tether_replacement_fraction_per_year": "Earth tether replacement (/y)",
        "earth_tether_tli_stack_mass_per_useful_cargo": "Earth tether carrier/useful mass",
        "earth_tether_reference_event_useful_cargo_t": "reference equipment/event (t)",
        "earth_tether_service_life_years": "Earth tether service life (y)",
        "available_earth_tether_recharge_launch_t_per_year": "optional recharge cap (t/y)",
        "earth_to_leo_effective_dv_m_s": "effective Earth-to-LEO dv (m/s)",
        "earth_to_leo_effective_isp_s": "effective Earth-to-LEO Isp (s)",
        "tli_stage_dry_mass_per_propellant_mass": "TLI stage dry/propellant",
        "lunar_capture_stage_dry_mass_per_propellant_mass": "capture stage dry/propellant",
        "earth_handoff_stage_dry_mass_per_propellant_mass": "400-to-handoff stage dry/propellant",
        "lunar_tether_capture_dv_m_s": "explicit tether-orbit capture dv (m/s; none uses network insertion)",
        "lunar_tether_tip_speed_km_s": "lunar tether tip speed (km/s)",
        "lunar_tether_spin_recovery_efficiency": "spin-recovery efficiency",
        "target_payback_years": "planning payback target (y)",
    }

    # The public report deliberately uses the reference-LEO boundary.  The
    # preceding builders retain the former launcher sensitivity calculations,
    # but those figures are demoted to a clearly labeled secondary appendix.
    report_lines = [
        "# Lunar transport trade — equivalent mass to reference LEO",
        "",
        "## Decision result",
        "",
        f"Primary boundary: **Earth-origin mass delivered to a {assumptions.reference_leo_altitude_km:.0f} km circular, {assumptions.reference_leo_inclination_deg:.1f}° LEO**. Earth launch propellant below LEO is not part of the architecture score.",
        "",
        f"At 500 t/y of inbound equipment, the expendable all-Earth reference requires **{baseline.annual_earth_origin_mass_to_leo_t:,.0f} t/y to LEO**. Reusable landers with lunar LOX at lunar orbit require {reference[2].annual_earth_origin_mass_to_leo_t:,.0f} t/y. Supplying lunar LOX to LEO with an aerocapture shuttle lowers that to {reference[3].annual_earth_origin_mass_to_leo_t:,.0f} t/y. A lunar tether without Earth-depot LOX requires {reference[4].annual_earth_origin_mass_to_leo_t:,.0f} t/y. Both momentum-exchange tethers require {both_tethers.annual_earth_origin_mass_to_leo_t:,.0f} t/y, or **{both_tethers_with_leo_lox.annual_earth_origin_mass_to_leo_t:,.0f} t/y** when shuttle-delivered lunar LOX also supplies their 400-to-1,200 km handoff stage.",
        "",
        "No row receives lunar fuel. Hydrogen fuel for lander ascent/descent, shuttle lunar departure, TLI, and lunar capture remains Earth-origin in every LOX-only case.",
        "",
        "The reference lunar-tether rows pay the network architecture's ordinary lunar-insertion burn. A tether receives capture credit only when `lunar_tether_capture_dv_m_s` is populated from a candidate orbit; zero is reserved for an explicitly solved direct catch.",
        "",
        "## What is counted",
        "",
        "`Equivalent mass to LEO = Earth dry hardware + Earth oxidizer + Earth fuel including reserve/loss allowance`.",
        "",
        "Lunar LOX loaded at an Earth-orbit depot is shown separately and is not Earth-launched mass. The Earth-origin shuttle hardware, hydrogen, TPS, distribution hardware, and replacements required to deliver it are included. Lunar ballast and Earth-tether recharge are lunar-capacity demands, not Earth mass.",
        "",
        "For every burn:",
        "",
        "1. `r(dv,Isp) = exp[dv/(g0 Isp)] - 1`.",
        "2. `stage propellant = r payload / (1 - r stage-dry/propellant)`.",
        "3. `Earth fuel loaded = Earth fuel burned / (1 - fuel reserve-and-loss fraction)`.",
        "4. `Earth-origin LEO mass = Earth dry + Earth oxidizer + Earth fuel loaded`.",
        "5. When lunar LOX is available at LEO, stage oxidizer remains in the physical wet stack but moves from the Earth-origin column to the lunar-origin column.",
        "6. `Cumulative EMLEO(T) = initial EMLEO + T × recurring EMLEO/year`; payback is the crossover against the expendable all-Earth row.",
        "",
        "Architecture-specific equations:",
        "",
        "7. Expendable descent: `D = f_d P`; `p_d = r_d(P + D)`. The vehicle dry mass is consumed once per delivery.",
        "8. Reusable orbital-LOX loop: `L = x r_d[P + D + f r_a D] / [1 - x r_d f r_a]`; `p_a = r_a(D + L)`; `p_d = r_d(P + D + f p_a)`. Here `P` is useful payload, `D` is lander dry mass, `x` and `f` are oxidizer and fuel fractions, and `L` is LOX lifted for the following descent.",
        "9. Tank sizing: `C = max[C_ref, (1+s)m_LOX/x, (1+s)m_fuel/f]`; `D = D_ref + k(C-C_ref)`, with `k = 9.8/24.6`. The cycle and tank equations are iterated together until dry mass and capacity converge.",
        "10. Lunar tether exchange: `upward lunar mass = downward wet exchange mass = payload + terminal kit + terminal propellant`. Useful oxygen is allocated first; ordinary lunar material can supply the remainder.",
        "11. Hoyt mass anchor: `Earth-supplied lunar tether+facility mass = (15/2.5)(11.765 + 15) = 160.6 t`, rounded to 161 t. The separate 15 t reference counterbalance scales to 90 t and is assigned to lunar ISRU rather than Earth imports.",
        "12. Earth-tether recharge proxy: `caught donor mass = thrown stack mass / min(energy efficiency, angular-momentum efficiency)`; its surface launch demand additionally includes targeting propellant and packet hardware.",
        "13. Oxygen shuttle: `net depot LOX = gross payload LOX(1-loss) - lunar LOX used for the return`; annual lunar production also includes lunar-departure oxidizer.",
        "14. Replacement flow: `annual replacement = installed Earth mass × replacement fraction`, or `dry mass × cycles/year / service-life cycles` for reusable vehicles.",
        "15. Spin-recovery energy: `E = 0.5 |mass mismatch| v_tip² / recovery efficiency`.",
        "16. Ideal taper screen: `A_root/A_tip = exp[safety factor × v_tip² / (2 specific strength)]`. This gives a ratio, not absolute tether mass.",
        "",
        f"One Earth-origin tonne at the lunar interface requires {per_tonne.earth_origin_mass_to_leo_t:.2f} Earth-origin tonnes in LEO with chemical TLI and capture, {per_tonne_no_capture.earth_origin_mass_to_leo_t:.2f} t when lunar capture is avoided, and {per_tonne_at_leo.earth_origin_mass_to_leo_t:.2f} t when both burns are avoided.",
        "",
        "## Architecture comparison at 500 t/year",
        "",
        "| Architecture | Earth dry to LEO t/y | Earth oxidizer t/y | Earth fuel t/y | Lunar oxidizer loaded at LEO t/y | Total EMLEO t/y | Saved vs baseline t/y | Initial EMLEO t | Payback y | Lunar LOX production t/y |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in reference:
        report_lines.append(
            f"| {row.architecture} | {row.annual_earth_dry_hardware_to_leo_t:,.0f} | {row.annual_earth_oxidizer_to_leo_t:,.0f} | {row.annual_earth_fuel_to_leo_t:,.0f} | {row.annual_lunar_oxidizer_loaded_in_earth_orbit_t:,.0f} | {row.annual_earth_origin_mass_to_leo_t:,.0f} | {row.annual_earth_origin_mass_to_leo_saved_vs_expendable_t:,.0f} | {row.initial_earth_origin_mass_to_leo_t:,.0f} | {_years(row.leo_mass_payback_vs_expendable_years)} | {row.annual_lunar_oxygen_t:,.0f} |"
        )
    report_lines += [
        "",
        f"The reference oxygen plant proxy supplies {assumptions.lunar_oxygen_system_earth_mass_t * assumptions.lunar_oxygen_specific_output_t_per_t_system_year:,.0f} t/y. Every 500 t/y row fits that proxy; the CSV exposes `oxygen_capacity_status` at higher demand. Surface-LOX-only reuse remains unfavorable because it imports descent oxidizer and carries the reusable lander down and back.",
        "",
        f"Each installed lunar tether also allocates {assumptions.lunar_tether_isru_counterbalance_t:,.0f} t of initial lunar-derived counterbalance. That stock is reported separately in the CSV and does not enter EMLEO; annual exchange ballast is a distinct throughput flow.",
        "",
        "## Fuel provenance audit",
        "",
        "| Burn or operation | Oxidizer in LOX-only architecture | Fuel in LOX-only architecture |",
        "|---|---|---|",
        "| Lander ascent | Lunar | Earth |",
        "| Lander descent with orbital LOX | Lunar | Earth |",
        "| Lunar-LOX shuttle departure | Lunar | Earth |",
        "| Empty shuttle TLI and lunar capture | Earth, or lunar only when explicitly supplied at LEO | Earth |",
        "| Generic inbound TLI and capture | Earth, or lunar only in the named `lunar LOX at LEO` rows | Earth |",
        "| Tether terminal burn | Lunar LOX at lunar orbit | Earth |",
        "",
        f"Earth fuel receives a {assumptions.earth_fuel_reserve_and_loss_fraction:.0%} reserve/logistics allowance at the LEO boundary. Full lunar water-derived LOX/LH2 is intentionally not modeled; none of these results may credit lunar hydrogen.",
        "",
        "## Aerocapture shuttle delivery to Earth depots",
        "",
        f"These rows deliver exactly 1,000 t/y net LOX. The reusable shuttle carries 500 t LOX with 40 t dry mass, aerocaptures at Earth, and returns empty. Architecture capital includes the shuttle plus one {scenario.earth_depot_dry_mass_t:,.0f} t depot proxy. GTO currently receives an explicit additional 2% delivery-loss proxy; deployment of the depot beyond reference LEO and the GTO aerocapture trajectory are not yet modeled.",
        "",
        "| Depot | Return oxidizer source | Cycles/y | Gross LOX leaving Moon t/y | Lunar departure LOX t/y | Return oxidizer t/y | Earth fuel to LEO t/y | Earth oxidizer t/y | Earth hardware t/y | Total EMLEO t/y | EMLEO/net LOX |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in depot_reference_rows:
        report_lines.append(
            f"| {row.destination} | {'lunar LOX' if row.lunar_lox_supplies_return_oxidizer else 'Earth LOX'} | {row.cycles_per_year:.2f} | {row.gross_lunar_lox_departure_t_per_year:,.0f} | {row.lunar_departure_lox_consumed_t_per_year:,.0f} | {row.lunar_lox_used_as_return_oxidizer_t_per_year:,.0f} | {row.earth_fuel_to_leo_t_per_year:,.1f} | {row.earth_oxidizer_to_leo_t_per_year:,.1f} | {row.earth_hardware_to_leo_t_per_year:,.1f} | {row.total_earth_origin_mass_to_leo_t_per_year:,.1f} | {row.earth_origin_mass_to_leo_per_net_lox_t:.3f} |"
        )
    report_lines += [
        "",
        "The oxygen delivery balance is `net depot LOX = payload LOX after destination loss - lunar LOX used for the shuttle return`. Lunar oxygen production additionally includes the shuttle's lunar-departure oxidizer. Earth hydrogen used for that departure is carried back to the Moon on the empty shuttle and is included in EMLEO.",
        "",
        "## Assumptions",
        "",
        "| Dial | Reference value |",
        "|---|---:|",
    ]
    assumption_values = asdict(assumptions)
    for field in fields(assumptions):
        report_lines.append(
            f"| {assumption_labels[field.name]} | {_number(assumption_values[field.name])} |"
        )
    report_lines += [
        f"| 400-km TLI / lunar-capture dv | {reference_tli_dv_m_s:,.1f} / {burns.lunar_insertion_dv_m_s:,.1f} m/s |",
        f"| Earth tether hub / reset | {scenario.earth_tether_hub_mass_t:,.0f} t / {scenario.earth_tether_reset_days:.0f} days |",
        f"| Oxygen depot dry-mass proxy | {scenario.earth_depot_dry_mass_t:,.0f} t |",
        f"| Mature lunar export capacity | {architecture.primary_delivered_t_per_year:,.0f} t/y |",
        "",
        "## Quantitative falsification checks",
        "",
        "### Lander tank reserve",
        "",
        "The 24.6 t reference capacity is resized when necessary, with added dry mass coupled to added capacity and the feedback iterated to closure.",
        "",
        "| Required reserve | Sized dry t | Added dry t | Total capacity t | LOX / fuel loaded t | LOX / fuel capacity t | Pass? |",
        "|---:|---:|---:|---:|---:|---:|:---:|",
    ]
    for reserve, row in reserve_rows:
        report_lines.append(
            f"| {reserve:.2%} | {row.vehicle_dry_mass_t:.2f} | {row.incremental_tank_system_dry_mass_t:.2f} | {row.total_propellant_capacity_t:.2f} | {row.maximum_lox_loaded_t:.2f} / {row.maximum_fuel_loaded_t:.2f} | {row.lox_tank_capacity_t:.2f} / {row.fuel_tank_capacity_t:.2f} | {'yes' if row.tank_reserve_closed else 'NO'} |"
        )
    report_lines += [
        "",
        "### Lunar tether structure and dynamics",
        "",
        "| Earth-supplied lunar tether + facility t | Lunar-tether EMLEO t/y / payback y | Both-tethers EMLEO t/y / payback y |",
        "|---:|---:|---:|",
    ]
    for mass_t, lunar_row, both_row in structure_rows:
        report_lines.append(
            f"| {mass_t:,.0f} | {lunar_row.annual_earth_origin_mass_to_leo_t:,.0f} / {_years(lunar_row.leo_mass_payback_vs_expendable_years)} | {both_row.annual_earth_origin_mass_to_leo_t:,.0f} / {_years(both_row.leo_mass_payback_vs_expendable_years)} |"
        )
    report_lines += [
        "",
        "| Specific strength MJ/kg | Safety factor | Ideal root/tip area ratio |",
        "|---:|---:|---:|",
    ]
    for row in taper_rows:
        report_lines.append(
            f"| {row.material_specific_strength_mj_per_kg:.1f} | {row.safety_factor:.0f} | {row.ideal_root_to_tip_area_ratio:,.2f} |"
        )
    report_lines += [
        "",
        f"Reference exchange: {exchange_mass_t:.2f} t/event at {tether.deliveries_per_year:.2f} events/y.",
        "",
        "| Exchange mismatch | Imbalance t/event | Recovery kWh/event | Recovery MWh/y |",
        "|---:|---:|---:|---:|",
    ]
    for row in mismatch_rows:
        report_lines.append(
            f"| {row.mismatch_fraction:.0%} | {row.imbalance_mass_t_per_event:.3f} | {row.recovery_energy_kwh_per_event:,.0f} | {row.recovery_energy_mwh_per_year:,.1f} |"
        )
    report_lines += [
        "",
        "### Earth-tether cadence and recharge",
        "",
        "| Reset | Maximum events/y | Maximum 50 t-event throughput | 500 / 1,000 / 5,000 t/y |",
        "|---:|---:|---:|:---:|",
    ]
    for reset_days in (10.0, 30.0, 60.0):
        max_events = scenario.operating_days_per_year / reset_days
        states = [
            "pass" if flow / 50.0 <= max_events + 1e-12 else "FAIL"
            for flow in (500.0, 1_000.0, 5_000.0)
        ]
        report_lines.append(
            f"| {reset_days:.0f} d | {max_events:.2f} | {50.0 * max_events:,.0f} t/y | {' / '.join(states)} |"
        )
    report_lines += [
        "",
        f"The combined-tether reference requires {both_tethers.earth_tether_recharge_launch_t_per_year:,.0f} t/y lunar launch mass: {both_tethers.earth_tether_recharge_fraction_of_lunar_exports:.2%} of mature export.",
        "",
        "### Transfer-stage dry-mass sensitivity",
        "",
        "| TLI dry/propellant | Capture dry/propellant | Baseline EMLEO t/y | Both-tethers EMLEO t/y | Both-tether payback y |",
        "|---:|---:|---:|---:|---:|",
    ]
    for tli_dry, capture_dry, base_row, both_row in stage_rows:
        report_lines.append(
            f"| {tli_dry:.2f} | {capture_dry:.2f} | {base_row.annual_earth_origin_mass_to_leo_t:,.0f} | {both_row.annual_earth_origin_mass_to_leo_t:,.0f} | {_years(both_row.leo_mass_payback_vs_expendable_years)} |"
        )
    report_lines += [
        "",
        "### Secondary Earth-ascent sensitivity — not the trade metric",
        "",
        "| Effective ascent case | dv m/s | Isp s | Baseline modeled Earth wet t/y | Both-tethers modeled Earth wet t/y |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, variant, base_row, both_row in eto_rows:
        report_lines.append(
            f"| {label} | {variant.earth_to_leo_effective_dv_m_s:,.0f} | {variant.earth_to_leo_effective_isp_s:,.0f} | {base_row.annual_earth_surface_wet_mass_t:,.0f} | {both_row.annual_earth_surface_wet_mass_t:,.0f} |"
        )
    report_lines += [
        "",
        "## Audit rules",
        "",
        "- For every row, `Earth dry + Earth oxidizer + Earth fuel = total EMLEO`.",
        "- Lunar LOX at Earth orbit must have a matching shuttle-delivery row; it is never a free boundary input.",
        "- Earth fuel is never replaced by lunar fuel in this model. A future water-derived LOX/LH2 mode must be a separate provenance state.",
        "- Depot LOX receipts, transfer loss, shuttle return oxidizer, and net delivered LOX must close exactly.",
        "- Circulating shuttle/lander dry mass is charged initially and through replacement, not once per trip.",
        "- Counterflow and recharge are checked against lunar handling/export capacity, not charged as Earth mass.",
        "- Earth-ascent wet mass may inform launch-system studies but cannot change the EMLEO architecture ranking.",
        "",
        "Reference anchors: [NASA-CR-192029 landers](https://ntrs.nasa.gov/api/citations/19930008974/downloads/19930008974.pdf?attachment=true), [Robertson et al. reusable-lander mass breakdown](https://ntrs.nasa.gov/api/citations/20210024335/downloads/scitech_robertson2022dyreqt.pdf), [Hoyt's NIAC Cislunar Tether Transport System](https://www.niac.usra.edu/files/studies/final_report/7Hoyt.pdf), and [NASA MXER study](https://ntrs.nasa.gov/api/citations/20060004772/downloads/20060004772.pdf).",
    ]
    (RESULTS / "lifecycle_architecture_trade.md").write_text(
        "\n".join(report_lines) + "\n", encoding="utf-8"
    )

    manifest = {
        "reproducibility": reproducibility_metadata(REPO_ROOT),
        "reference_architecture_id": architecture.architecture_id,
        "reference_inbound_equipment_t_per_year": 500.0,
        "reference_mature_lunar_export_t_per_year": architecture.primary_delivered_t_per_year,
        "assumptions": asdict(assumptions),
        "scenario_inputs_used": {
            "shuttle_isp_s": scenario.shuttle_isp_s,
            "operating_days_per_year": scenario.operating_days_per_year,
            "earth_tether_reset_days": scenario.earth_tether_reset_days,
            "earth_tether_hub_mass_t": scenario.earth_tether_hub_mass_t,
            "earth_handoff_altitude_km": scenario.earth_handoff_altitude_km,
            "recharge_targeting_dv_m_s": scenario.recharge_targeting_dv_m_s,
            "recharge_packet_hardware_fraction": scenario.recharge_packet_hardware_fraction,
            "packet_isp_s": scenario.packet_isp_s,
            "reference_400_km_tli_dv_m_s": reference_tli_dv_m_s,
            "lunar_capture_dv_m_s": burns.lunar_insertion_dv_m_s,
        },
        "primary_boundary": (
            f"Earth-origin mass delivered to {assumptions.reference_leo_altitude_km:g} km "
            f"circular LEO at {assumptions.reference_leo_inclination_deg:g} degrees inclination"
        ),
        "secondary_boundary": "Modeled Earth-surface wet mass; launcher sensitivity only",
        "known_omissions": [
            "Earth launch-vehicle dry hardware and multistage/recovery architecture",
            "Bottom-up depot tankage and time-resolved cryogenic thermal model; current reserve/loss fractions are exposed proxies",
            "fixed-rail mass-driver packet targeting to the lunar hub/staging node",
            "absolute tether area/mass from material allowable and peak catch load",
            "surface-tether tip catch/release navigation covariance, flex dynamics, and failure containment",
            "money, schedule risk, and learning curves",
        ],
    }
    (RESULTS / "lifecycle_trade_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
