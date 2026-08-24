#!/usr/bin/env python3
"""Generate staged DARE buildout, LOX, shuttle, and phasing artifacts."""

from __future__ import annotations

from dataclasses import asdict
import csv
import json
import math
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade.dare_buildout import (
    DareBuildoutAssumptions,
    buildout_cadence_screen,
    buildout_phases,
    initial_tether_capital,
    lander_lox_tanker_ledger,
    lower_terminal_trade,
    oxygen_plant_screen,
    same_pass_phasing_screen,
    shuttle_exchange_ledger,
    shuttle_return_sensitivity,
)
from lunar_trade.reproducibility import (
    reproducibility_metadata,
    sha256_file,
)


RESULTS = REPO_ROOT / "results"

RISK_REDUCTION_ALLOCATION = (
    ("prospecting payloads retained", "surface", 20.000, "site and resource evidence"),
    ("two 10.5 t/y oxygen trains", "surface", 8.284, "21 t/y oxygen demonstration"),
    ("surface power, thermal, and storage hardware", "surface", 16.000, "support pilot plant and field operations"),
    ("reusable lander flight article", "lunar vicinity", 10.247, "15 t-class descent/ascent risk reduction"),
    ("surface LOX depot and transfer prototype", "surface", 8.000, "liquefaction, storage, and loading tests"),
    ("lunar-orbit LOX depot and transfer prototype", "lunar orbit", 10.000, "orbital storage and propellant transfer"),
    ("excavation and material handling", "surface", 8.000, "feedstock acquisition and beneficiation"),
    ("landing, navigation, communications, and autonomy", "surface", 6.000, "repeatable uncrewed operations"),
    ("cryogenic and interface test hardware", "surface/orbit", 6.000, "cross-interface risk reduction"),
    ("spares and diagnostic instrumentation", "surface/orbit", 7.469, "close the 100 t planning allocation"),
)


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _f(value: float, digits: int = 1) -> str:
    return f"{value:,.{digits}f}"


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    assumptions = DareBuildoutAssumptions()
    exchange = shuttle_exchange_ledger(assumptions)
    return_rows = list(shuttle_return_sensitivity(assumptions))
    lander = lander_lox_tanker_ledger(assumptions=assumptions)
    capital = initial_tether_capital(assumptions)
    cadence_rows = list(buildout_cadence_screen(assumptions))
    phase_rows = list(buildout_phases(assumptions))
    phasing_rows = list(same_pass_phasing_screen(assumptions))
    terminal_rows = list(lower_terminal_trade(assumptions))
    by_cadence = {row.cadence_label: row for row in cadence_rows}
    by_phase = {row.phase_id: row for row in phase_rows}

    monthly = by_cadence["monthly"]
    monthly_lander_required_output_t = (
        monthly.lunar_lox_loaded_t_per_year
        * lander.production_t_per_orbital_lox_t
    )
    monthly_lander_plant = oxygen_plant_screen(
        monthly_lander_required_output_t, assumptions
    )
    risk_orbital_lox_capacity_t = (
        assumptions.risk_oxygen_train_count
        * assumptions.oxygen_train_output_t_per_year
        / lander.production_t_per_orbital_lox_t
    )

    output_paths = (
        RESULTS / "dare_buildout_phases.csv",
        RESULTS / "dare_buildout_cadence.csv",
        RESULTS / "dare_shuttle_40t_exchange.csv",
        RESULTS / "dare_lox_lander_tanker.csv",
        RESULTS / "dare_same_pass_phasing.csv",
        RESULTS / "dare_lower_terminal_trade.csv",
        RESULTS / "dare_initial_tether_capital.csv",
        RESULTS / "dare_risk_reduction_allocation.csv",
        RESULTS / "dare_shuttle_return_sensitivity.csv",
    )
    _write_csv(output_paths[0], [asdict(row) for row in phase_rows])
    _write_csv(output_paths[1], [asdict(row) for row in cadence_rows])
    _write_csv(output_paths[2], [asdict(exchange)])
    _write_csv(output_paths[3], [asdict(lander)])
    _write_csv(output_paths[4], [asdict(row) for row in phasing_rows])
    _write_csv(output_paths[5], [asdict(row) for row in terminal_rows])
    _write_csv(output_paths[6], [asdict(capital)])
    _write_csv(
        output_paths[7],
        [
            {
                "element": element,
                "destination": destination,
                "payload_t": payload_t,
                "purpose": purpose,
            }
            for element, destination, payload_t, purpose in RISK_REDUCTION_ALLOCATION
        ],
    )
    _write_csv(output_paths[8], [asdict(row) for row in return_rows])

    report: list[str] = [
        "# Staged DARE tether, lunar-LOX, and 40 t shuttle buildout",
        "",
        "> **Decision boundary:** This is a generated destination-mass and throughput screen. It is not a program schedule, cost estimate, qualified oxygen plant, reusable-lander design, depot design, flexible-tether capture proof, or solved ephemeris calendar.",
        "",
        "## Decision result",
        "",
        "Power and ballast remain the right coupled variables for the unilateral import cycle, but the proposed 40 t in / 40 t out shuttle changes the dominant constraint. If 40 t is exchanged at all four signed ports—upper capture, lower delivery, lower pickup, and upper throw—the ideal tether energy and angular-momentum ledgers cancel. A declared 5% loss on the absolute energy processed is retained as a planning power load. At monthly cadence that is only 4.77 kW of average tether makeup power; the oxygen plant needs 0.796 MW. The early export system is therefore constrained first by lunar oxygen production, surface power, lower-port event handling, and bootstrap capital—not by tether reset power alone.",
        "",
        f"The 100 t risk-reduction set supports two NASA-derived oxygen trains: {_f(2 * assumptions.oxygen_train_output_t_per_year, 1)} t/y at {_f(2 * assumptions.oxygen_train_operating_power_kw, 2)} kW. That is enough for component and low-rate lander demonstrations, but only {_f(risk_orbital_lox_capacity_t, 2)} t/y of net orbital LOX through the reference reusable tanker. It does not support a monthly 40 t shuttle exchange. Monthly operation requires 37 replicated trains, {_f(monthly.oxygen_plant_mass_t, 1)} t of oxygen-plant hardware and {_f(monthly.oxygen_plant_power_mw, 3)} MW of plant operating power before long-darkness storage or other surface loads.",
        "",
        "The reference initial tether uses the accepted 500 m compliant payout screen. It raises the ideal fiber proxy from 97 t to 116 t and gives a 190 t loaded rotor falsification bound. After reel-dominant balance hardware, the resident rotating-capital proxy is 187.3 t. Adding the matched-cycle monthly power proxy and an explicitly unsupported 100 t hub/depot gives 294.0 t installed in lunar orbit, with a 244-394 t hub bracket. This capital must be emplaced conventionally before the tether can bootstrap later imports.",
        "",
        "## Staged buildout summary",
        "",
        "| Phase | Cumulative destination payload/capital | Increment | Step delivery equivalents | O2 capacity | Tether cycles | Net LEO LOX | Decisive gate |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in phase_rows:
        report.append(
            f"| {row.phase_id} | {_f(row.cumulative_destination_payload_t, 0)} t | {_f(row.incremental_destination_payload_t, 0)} t | {row.equivalent_delivery_count} | {_f(row.oxygen_capacity_t_per_year, 0)} t/y | {_f(row.tether_capture_cycles_per_year, 1)}/y | {_f(row.net_leo_lox_t_per_year, 0)} t/y | {row.gate} |"
        )
    report.extend(
        [
            "",
            "The first two delivery counts are ten 2 t prospectors and eight 10 t-class risk-reduction deliveries. The monthly bootstrap count is thirteen 40 t-class conventional lunar-interface equivalents because the tether is not available to deliver itself. Later counts divide each expansion increment by the 31.872 t useful inbound payload of the operating shuttle. Cumulative figures retain the 100 t risk set and add the cadence system proxy; they exclude lander stages, launch stages, depot growth beyond the declared proxies, replacements, and contingency.",
            "",
        "## The 40 t shuttle ledger",
        "",
        "The reference shuttle is an exposed planning point: 40 t all-up at the lunar tether, 8 t dry, 450 s LOX/LH2 propulsion, 100 m/s Earth-arrival cleanup after aerocapture, and 2% LOX transfer/boiloff loss. The Earth-departure/TLI stage is outside the 40 t captured-object boundary and must be supplied, recovered, or replaced by an Earth tether in a separate ledger. No full chemical LEO insertion or missed-capture contingency is included.",
        "",
        "| Quantity per exchange | Reference |",
        "|---|---:|",
        f"| Upper inbound / outbound mass | {_f(exchange.upper_inbound_mass_t, 1)} / {_f(exchange.upper_outbound_mass_t, 1)} t |",
        f"| Shuttle dry mass | {_f(exchange.shuttle_dry_t, 1)} t |",
        f"| Earth-derived hydrogen carried inbound | {_f(exchange.earth_fuel_t, 3)} t |",
        f"| Lunar LOX loaded at the Moon | {_f(exchange.lunar_lox_loaded_at_moon_t, 3)} t |",
        f"| Lunar LOX consumed in 100 m/s cleanup | {_f(exchange.lunar_lox_consumed_at_earth_t, 3)} t |",
        f"| Net LOX delivered to LEO after 2% loss | {_f(exchange.net_lox_delivered_to_leo_t, 3)} t |",
        f"| Useful inbound cargo at the tether | {_f(exchange.inbound_useful_cargo_t, 3)} t |",
        f"| Circulating lunar lower-exchange ballast/carrier | {_f(exchange.circulating_lower_balance_mass_t, 3)} t |",
        f"| Lower events at 10 t/event | {exchange.lower_events_each_direction} down + {exchange.lower_events_each_direction} up |",
        f"| Ideal tether residual | {_f(exchange.ideal_tether_energy_residual_gj, 3)} GJ / {_f(exchange.ideal_tether_angular_residual_t_km2_s, 1)} t km2/s |",
        f"| Absolute tether energy processed | {_f(exchange.absolute_tether_energy_processed_gj, 2)} GJ |",
        f"| 5% planning loss | {_f(exchange.planning_loss_energy_gj, 2)} GJ |",
        "",
        f"The shuttle and its {_f(exchange.earth_fuel_t, 3)} t of Earth hydrogen remain at the hub. To make the lower transfers equal 40 t, {_f(exchange.inbound_useful_cargo_t, 3)} t of inbound cargo rides down with {_f(exchange.circulating_lower_balance_mass_t, 3)} t of lunar ballast/carrier, and the same carrier returns with {_f(exchange.lunar_lox_loaded_at_moon_t, 3)} t of LOX. This circulating mass is a real packet/handling requirement but not recurring lunar consumption.",
        "",
        f"Exact equality matters. Every 1 t unmatched upper event leaves {_f(exchange.energy_mismatch_gj_per_t, 3)} GJ and {_f(exchange.angular_mismatch_t_km2_s_per_t, 1)} t km2/s. A 1% shuttle-mass mismatch is 0.4 t and therefore leaves {_f(0.4 * exchange.energy_mismatch_gj_per_t, 3)} GJ before lower-flow mismatch is counted.",
        "",
        "The 100 m/s Earth interface is a major assumption. Keeping the shuttle at 40 t all-up gives this sensitivity:",
        "",
        "| Earth-arrival mode | Cleanup/capture delta-v | Earth H2 | Lunar LOX loaded | Lunar LOX consumed | Net LEO LOX | Useful inbound |",
        "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in return_rows:
        report.append(
            f"| {row.return_mode} | {_f(row.earth_arrival_cleanup_dv_m_s, 0)} m/s | {_f(row.earth_fuel_t, 3)} t | {_f(row.lunar_lox_loaded_at_moon_t, 3)} t | {_f(row.lunar_lox_consumed_at_earth_t, 3)} t | {_f(row.net_lox_delivered_to_leo_t, 3)} t | {_f(row.inbound_useful_cargo_t, 3)} t |"
        )
    report.extend(
        [
        "",
        "A 500 m/s partial propulsive capture lowers net LEO oxygen to 27.16 t per exchange. The 3.2 km/s full-propulsive sensitivity leaves only 11.14 t. The attractive monthly export result therefore depends on aerocapture or an Earth-side momentum/capture system; the lunar tether does not solve the Earth-arrival interface.",
        "",
        "## Prospecting and 100 t risk reduction",
        "",
        f"The prospecting phase is {_f(assumptions.prospecting_payload_t, 0)} t over ten 2 t-class small-lander deliveries. It should retire the coupled site decision: volatile grade and excavation behavior, geotechnics, illumination and darkness duration, landing dispersion, communications, traffic corridors, and cryogenic thermal environment. A high-ice site with poor continuous power can lose to a lower-grade site with much better power availability.",
        "",
        "The following is an exact 100 t planning allocation, not a proposed manifest:",
        "",
        "| Element | Destination | Payload | Purpose |",
        "|---|---|---:|---|",
        ]
    )
    for element, destination, payload_t, purpose in RISK_REDUCTION_ALLOCATION:
        report.append(
            f"| {element} | {destination} | {_f(payload_t, 3)} t | {purpose} |"
        )
    report.extend(
        [
            "",
            "The first 20 t is retained in the 100 t cumulative total; the incremental risk-reduction step is therefore 80 t, represented as eight 10 t-class delivery equivalents. The 10.247 t reusable lander is the current reference flight-article dry mass after its tank-capacity closure. Depot and surface-power allocations are explicit proxies and do not prove capacity or lunar-night survival.",
            "",
            "## Reusable lander versus lower-tether LOX lift",
            "",
            f"A 15 t net LOX tanker flight with the 9.8 t reference dry lander consumes {_f(lander.lunar_lox_consumed_as_propellant_t, 3)} t of lunar LOX and {_f(lander.earth_hydrogen_t, 3)} t of Earth hydrogen. Surface production must therefore make {_f(lander.total_lunar_lox_production_t, 3)} t per 15 t delivered to orbit, or {_f(lander.production_t_per_orbital_lox_t, 3)} t produced per net tonne delivered. The maximum propellant load is {_f(lander.maximum_propellant_load_t, 3)} t, below the 24.6 t reference capacity, but reserves, boiloff, gravity loss, and maintenance are excluded.",
            "",
            f"Supplying the monthly shuttle's {_f(monthly.lunar_lox_loaded_t_per_year, 1)} t/y through reusable landers would require {_f(monthly_lander_required_output_t, 1)} t/y of surface production, {monthly_lander_plant.train_count} oxygen trains, {_f(monthly_lander_plant.installed_plant_mass_t, 1)} t of plant, and {_f(monthly_lander_plant.plant_operating_power_kw / 1000.0, 3)} MW. Direct lower-tether pickup reduces that to {monthly.oxygen_train_count} trains, {_f(monthly.oxygen_plant_mass_t, 1)} t, and {_f(monthly.oxygen_plant_power_mw, 3)} MW. At this boundary the tether avoids about {_f(monthly_lander_plant.installed_plant_mass_t - monthly.oxygen_plant_mass_t, 1)} t of replicated plant and {_f((monthly_lander_plant.plant_operating_power_kw / 1000.0) - monthly.oxygen_plant_power_mw, 3)} MW of plant load, before counting lander wear.",
            "",
            "## Initial tether capital and bootstrap step",
            "",
            "| Capital item | Reference |",
            "|---|---:|",
            f"| 500 m compliant-capture fiber bound | {_f(capital.conservative_fiber_mass_t, 1)} t |",
            f"| 500 m compliant loaded-rotor bound | {_f(capital.conservative_loaded_rotor_mass_t, 1)} t |",
            f"| Reel-dominant resident rotating capital | {_f(capital.reel_dominant_resident_rotating_capital_t, 1)} t |",
            f"| Matched-cycle monthly power system | {_f(capital.matched_monthly_power_system_t, 2)} t |",
            f"| Hub/depot bracket | {_f(capital.hub_depot_low_t, 0)} / {_f(capital.hub_depot_reference_t, 0)} / {_f(capital.hub_depot_high_t, 0)} t |",
            f"| Installed lunar-orbit tether capital | {_f(capital.installed_lunar_orbit_low_t, 1)} / {_f(capital.installed_lunar_orbit_reference_t, 1)} / {_f(capital.installed_lunar_orbit_high_t, 1)} t |",
            f"| Conventional reference LEO burden for 294 t orbit capital | {_f(capital.conventional_leo_burden_reference_t, 0)} t |",
            f"| Surface receiver/tender proxy | {_f(capital.surface_receiver_t, 0)} t |",
            "",
            f"Crediting the two risk-phase oxygen trains, 16 t surface-power allocation, and 10 t orbit-depot prototype, the reference monthly bootstrap reaches about {_f(by_phase['initial_tether_monthly'].cumulative_destination_payload_t, 1)} t of cumulative destination payload. That is {_f(by_phase['initial_tether_monthly'].incremental_destination_payload_t, 1)} t beyond the 100 t risk set. The 100 t hub is still a proxy; the 50-200 t bracket moves the total by -50/+100 t.",
            "",
            "## Cadence ladder",
            "",
            "The plant rows replicate the NASA 10.5 t/y point in whole trains. Surface-power mass uses 50 kg/kW as the center of an explicit 20/50/100 kg/kW bracket and excludes long-darkness storage and all non-plant loads. The 5% matched-cycle tether loss is an assumption, not a measured efficiency.",
            "",
            "| Cadence | Cycles/y | Useful inbound | Net LEO LOX | Shuttle fleet | O2 trains / plant mass | Plant power | Surface-power proxy | Matched / unilateral tether power | Total installed proxy | Ideal build time from prior rung |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in cadence_rows:
        build_time = (
            "bootstrap"
            if math.isnan(row.ideal_build_years_from_prior_cadence)
            else f"{_f(row.ideal_build_years_from_prior_cadence, 2)} y"
        )
        report.append(
            f"| {row.cadence_label} | {_f(row.cycles_per_year, 1)} | {_f(row.inbound_useful_cargo_t_per_year, 0)} t/y | {_f(row.net_lox_delivered_to_leo_t_per_year, 0)} t/y | {row.shuttle_fleet_count} | {row.oxygen_train_count} / {_f(row.oxygen_plant_mass_t, 0)} t | {_f(row.oxygen_plant_power_mw, 3)} MW | {_f(row.surface_power_mass_reference_t, 0)} t | {_f(row.matched_cycle_tether_power_mw, 3)} / {_f(row.net_import_tether_power_mw, 3)} MW | {_f(row.total_installed_mass_proxy_t, 0)} t | {build_time} |"
        )
    report.extend(
        [
            "",
            "`Matched` power is the 5% loss proxy on the complete equal-mass four-port exchange. `Unilateral` power is the earlier one-upper-capture plus 19.61 t net-surface-pickup cycle, which leaves 37.69 GJ. The latter remains the correct failure/recovery and non-reciprocal-traffic sizing case; it is not the steady 40 t in / 40 t out ledger.",
            "",
            "The ideal build times assume every inbound useful tonne at the preceding rung is expansion hardware, exports continue in the opposite direction, every item fits the interface, and no failures, depot expansion, replacements, or construction delays occur. They are lower bounds: about 1.87 years from monthly to weekly, 3.37 years from weekly to daily, and 6.38 years from daily to every orbit. At daily and especially every-orbit scale, linear replication of Earth-made oxygen trains is a falsification comparator; lunar manufacture or a different industrial process must replace it.",
            "",
            "## Can two lunar pickups share the upper-capture passage?",
            "",
        ]
    )
    for row in phasing_rows:
        phase_word = "phase" if row.minimum_rotor_phases_with_paired_ends == 1 else "phases"
        architecture_sentence = (
            row.required_architecture[0].upper() + row.required_architecture[1:]
        )
        report.extend(
            [
                f"### `{row.case_id}`",
                "",
                f"Status: **{row.conditional_same_pass_status}**. It needs {row.upper_events} upper and {row.lower_events} lower events. Pairing opposite ends where possible takes at least {row.minimum_rotor_phases_with_paired_ends} rotor {phase_word} over {_f(row.elapsed_seconds, 1)} s. The two-body hub/tip altitudes are then {_f(row.final_screened_hub_altitude_km, 2)} / {_f(row.final_screened_lower_tip_altitude_km, 2)} km; the lower tip has shifted {_f(row.final_moon_fixed_groundtrack_shift_km, 0)} km in the Moon-fixed frame and is moving {_f(row.final_lower_tip_relative_speed_m_s, 0)} m/s relative to the local surface. {architecture_sentence}.",
                "",
            ]
        )
    report.extend(
        [
            "So the direct answer is **not as two ordinary pickups from one fixed surface site**. Co-timing the upper capture and first 9.81 t lower pickup at perilune works kinematically, but one 169.46 s spin later the lower tip is about 282 km downtrack and moving about 259 m/s relative to the local surface. That second event is no longer the reference near-stationary pickup. It needs a second geographically staged site, a separately modeled ballistic packet, or another orbital passage.",
            "",
            "A genuine single-phase alternative is to combine the 19.61 t reset mass into one approximately 20 t lower event exactly opposite the upper capture. That invokes the 20 t lower-terminal branch: the loaded-rotor proxy rises from 190 t to 356 t and the root load from 2.47 to 4.68 MN. Upper-only, lower-only, and jam states still have to survive; simultaneous nominal success receives no safety credit.",
            "",
            "The complete 40 t in / 40 t out exchange is harder. At 10 t lower-event mass it needs four down and four up lower events plus two upper events. Even pairing upper and lower events needs at least eight rotor phases; by the eighth phase the inertially rotating lower tip is near 50 km altitude, about 1,948 km downtrack, and moving about 1.71 km/s relative to the local surface. A same-passage every-orbit pipeline therefore needs parallel terminals, a higher lower handled mass, or a different surface interface.",
            "",
            "## Lower-event mass trade with the 500 m capture reference",
            "",
            "| Lower handled mass | Lower events per 40 t direction | Lower events/full cycle | Conservative fiber | Loaded rotor | Root load |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in terminal_rows:
        report.append(
            f"| {_f(row.handled_mass_t, 0)} t | {row.lower_events_each_direction_for_40_t} | {row.lower_events_full_exchange_cycle} | {_f(row.conservative_fiber_mass_t, 0)} t | {_f(row.conservative_loaded_rotor_mass_t, 0)} t | {_f(row.screened_steady_root_load_mn, 2)} MN |"
        )
    report.extend(
        [
            "",
            "Two 20 t lower pickups can move 40 t upward in two events, but this is not a free scheduling change: the loaded-rotor proxy rises from about 190 t to 356 t and root load from 2.47 to 4.68 MN. The 10 t terminal is therefore the reference through monthly/daily buildout; every-orbit service is an architectural fork, not merely a larger power module.",
            "",
            "## Audit, falsification tests, and stopping rules",
            "",
            "- Compare three alternatives at every rung: reusable-lander LOX lift before tether deployment, the unilateral net-import tether cycle, and the matched four-port shuttle cycle. Do not blend their energy credits.",
            "- Re-run the buildout at 0, 2, 5, and 10% matched-cycle loss; at 6, 8, and 10 t shuttle dry mass; and at 100, 500, and 3,200 m/s Earth-arrival cleanup. The 40 t shuttle closes only if dry mass, hydrogen, LOX, and delivered product remain explicit.",
            "- Charge the Earth-departure/TLI stage, targeting propellant, and its recovery or disposal outside the 40 t lunar-capture object. The inbound cargo number receives no free Earth-to-Moon transport credit.",
            "- Falsify the oxygen ladder if an integrated excavation-to-liquid-oxygen test cannot reproduce the NASA train's output and power at the selected site. The model gives no scale-economy credit.",
            "- Falsify monthly export if actual illumination/storage mass, depot boiloff, or lower-interface propellant pushes installed surface power or oxygen demand outside the bracket. The current 2% loss is not lunar-night storage.",
            "- Give no same-site credit to the second one-spin-later lower pickup unless a calendar-aware rotating-frame solve supplies its approximately 282 km ground-track displacement and 259 m/s local relative speed, or replaces it with a different certified interface.",
            "- Stop the 20 t lower-terminal branch if its roughly doubled rotor and root-load burden costs more imported capital than the event packing saves.",
            "- Do not promote the 294 t initial tether proxy until the 2-5 MN roots, hub/depot, reels, brakes, rails, 500 m payout, and partial-retraction dynamics close bottom-up.",
            "- Every-orbit demand is not assumed. It requires about 137,000 t/y of net LEO oxygen in this shuttle ledger, 294 MW of oxygen-plant load, roughly 9,400 t of circulating shuttles, and a new multi-terminal event architecture. Demand, not tether energy, is likely to be the stopping rule.",
            "",
            "## Source and assumption boundary",
            "",
            "- [Sanders, NASA ISRU Plans and oxygen plant mass/power estimates](https://ntrs.nasa.gov/api/citations/20220008799/downloads/NASA%20ISRU%20Plans_Sanders_COSPAR-Final.pdf): the 10.5 t/y, 4.142 t, 21.510 kW train point.",
            "- [Robertson et al., reusable lunar-lander dynamics and mass breakdown](https://ntrs.nasa.gov/api/citations/20210024335/downloads/scitech_robertson2022dyreqt.pdf): repository 15 t payload, 9.8 t dry, 24.6 t propellant-capacity anchor.",
            "- [DARE architecture review guide](../DARE_REVIEW_GUIDE.md): geometry, structural equations, balance, capture, failure policy, and promotion gates.",
            "",
            "The 8 t shuttle dry mass, 100 m/s Earth cleanup, 2% LOX loss, 5% tether loss, surface-power specific masses, 20 t receiver, and 50/100/200 t hub bracket are architecture assumptions. They are exposed in the manifest and must not be presented as sourced hardware performance.",
        ]
    )

    report_path = RESULTS / "dare_buildout_architecture.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    generated_artifacts = (report_path, *output_paths)
    manifest = {
        "model": "staged DARE buildout, matched 40 t exchange, oxygen, and event phasing screen",
        "assumptions": asdict(assumptions),
        "reference_exchange": asdict(exchange),
        "shuttle_return_sensitivity": [asdict(row) for row in return_rows],
        "reference_lander_lox_tanker": asdict(lander),
        "reference_initial_tether_capital": asdict(capital),
        "risk_reduction_allocation_t": sum(row[2] for row in RISK_REDUCTION_ALLOCATION),
        "monthly_pre_tether_lander_lox": {
            "required_surface_output_t_per_year": monthly_lander_required_output_t,
            "oxygen_plant": asdict(monthly_lander_plant),
        },
        "model_limits": [
            "no cost or program schedule",
            "oxygen trains are integer linear replications of one NASA point",
            "surface power mass excludes darkness storage, distribution, and non-plant loads",
            "depot dry mass and cryogenic capacity are allocation proxies",
            "lander tanker is an ideal fixed point without reserves, boiloff, gravity loss, or maintenance",
            "matched tether power uses a declared 5% loss on absolute signed energy",
            "same-pass phasing is two-body radial geometry, not a calendar-aware rotating-frame schedule",
            "500 m capture is a work-energy falsification bound, not flexible capture validation",
            "initial hub/depot and surface receiver are unsupported planning proxies",
            "Earth-departure/TLI stage and targeting propellant are outside the 40 t lunar-capture object",
            "no contingency capacity or uncrewed asset-recovery propellant is included",
        ],
        "artifacts": {
            str(path.relative_to(REPO_ROOT)): sha256_file(path)
            for path in generated_artifacts
        },
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }
    (RESULTS / "dare_buildout_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print(report_path.relative_to(REPO_ROOT))
    for path in output_paths:
        print(path.relative_to(REPO_ROOT))
    print((RESULTS / "dare_buildout_manifest.json").relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
