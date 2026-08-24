#!/usr/bin/env python3
"""Generate the modular DARE tether architecture review artifacts."""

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

from lunar_trade.dare_shuttle import (
    CoupledTradeAssumptions,
    balance_state_envelopes,
    capture_load_envelope,
    coupled_architecture_trade,
    default_balance_strategies,
    evaluate_dare_ports,
    evaluate_tether_structure,
    far_field_redirect_dv_m_s,
    four_port_specific_ledger,
    modular_cycle_surface_reset,
    modular_operational_states,
    partial_retraction_requirement,
    rescue_orbit_trade,
    shuttle_utilization_trade,
    upper_balance_transition,
)
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file


RESULTS = REPO_ROOT / "results"
VINF_CASES_KM_S = (0.0, 0.4, 0.6, 0.8, 1.0, 1.2)
RESCUE_PERIOD_MULTIPLES = (1, 2, 3, 4, 6, 8, 12)
REDIRECT_ANGLES_DEG = (1.0, 2.0, 5.0, 10.0, 15.0)
STRUCTURAL_SAFETY_FACTORS = (2.0, 3.5, 5.25)
STRUCTURAL_UPPER_ARMS_KM = (5.0, 10.0, 15.0, 18.0)
PACKETIZED_LOWER_TERMINAL_MASSES_T = (7.55, 10.0, 20.0, 40.0, 100.0)
MODULAR_UPPER_EVENT_MASS_T = 40.0
MODULAR_LOWER_TERMINAL_MASS_T = 10.0
LOADED_SHUTTLE_POSTBURN_MASS_T = 540.0
COUNTERFACTUAL_HEAVY_LOWER_TERMINAL_MASS_T = 100.0
GRAPPLE_AND_CARRIAGE_FRACTION = 0.10
SHUTTLE_ISP_S = 450.0
BASE_ROUND_TRIP_DAYS = 19.0
UPPER_PORT_EVENTS_PER_SHUTTLE_CYCLE = 1
WINDOW_CONSTRAINED_ENDPOINTS = 1
UNCREWED_CLEAN_MISS_POLICY = "accepted_loss_no_chemical_capture_contingency"
COUPLED_TRADE_CADENCES = (
    ("one_orbit", None),
    ("daily", 1.0),
    ("weekly", 7.0),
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
    geometries = [evaluate_dare_ports(value) for value in VINF_CASES_KM_S]
    reference = next(row for row in geometries if row.incoming_vinf_km_s == 0.8)
    rescue_rows = list(
        rescue_orbit_trade(reference, period_multiples=RESCUE_PERIOD_MULTIPLES)
    )
    utilization_rows = list(
        shuttle_utilization_trade(
            reference,
            base_round_trip_days=BASE_ROUND_TRIP_DAYS,
            maximum_upper_event_mass_t=MODULAR_UPPER_EVENT_MASS_T,
            upper_port_events_per_cycle=UPPER_PORT_EVENTS_PER_SHUTTLE_CYCLE,
            window_constrained_endpoints=WINDOW_CONSTRAINED_ENDPOINTS,
        )
    )
    structural_safety_rows = [
        evaluate_tether_structure(
            reference,
            shuttle_postburn_mass_t=MODULAR_UPPER_EVENT_MASS_T,
            lower_terminal_handled_mass_t=MODULAR_LOWER_TERMINAL_MASS_T,
            grapple_fraction=GRAPPLE_AND_CARRIAGE_FRACTION,
            shuttle_isp_s=SHUTTLE_ISP_S,
            material_safety_factor=value,
        )
        for value in STRUCTURAL_SAFETY_FACTORS
    ]
    structural_reference = next(
        row for row in structural_safety_rows if row.material_safety_factor == 3.5
    )
    heavy_structure_reference = evaluate_tether_structure(
        reference,
        shuttle_postburn_mass_t=LOADED_SHUTTLE_POSTBURN_MASS_T,
        lower_terminal_handled_mass_t=(
            COUNTERFACTUAL_HEAVY_LOWER_TERMINAL_MASS_T
        ),
        grapple_fraction=GRAPPLE_AND_CARRIAGE_FRACTION,
        shuttle_isp_s=SHUTTLE_ISP_S,
    )
    structural_arm_rows = [
        evaluate_tether_structure(
            reference,
            upper_arm_km=value,
            shuttle_postburn_mass_t=LOADED_SHUTTLE_POSTBURN_MASS_T,
            lower_terminal_handled_mass_t=(
                COUNTERFACTUAL_HEAVY_LOWER_TERMINAL_MASS_T
            ),
            grapple_fraction=GRAPPLE_AND_CARRIAGE_FRACTION,
            shuttle_isp_s=SHUTTLE_ISP_S,
        )
        for value in STRUCTURAL_UPPER_ARMS_KM
    ] + [heavy_structure_reference]
    packetized_structural_rows = [
        evaluate_tether_structure(
            reference,
            shuttle_postburn_mass_t=MODULAR_UPPER_EVENT_MASS_T,
            lower_terminal_handled_mass_t=value,
            grapple_fraction=GRAPPLE_AND_CARRIAGE_FRACTION,
            shuttle_isp_s=SHUTTLE_ISP_S,
        )
        for value in PACKETIZED_LOWER_TERMINAL_MASSES_T
    ]
    ledger = four_port_specific_ledger(reference)
    modular_closure = modular_cycle_surface_reset(
        reference,
        upper_capture_mass_t=MODULAR_UPPER_EVENT_MASS_T,
        lower_event_handled_mass_limit_t=MODULAR_LOWER_TERMINAL_MASS_T,
    )
    operational_states = modular_operational_states(modular_closure)
    balance_transition = upper_balance_transition(
        structural_reference,
        reference,
        exchange_mass_t=MODULAR_UPPER_EVENT_MASS_T,
    )
    partial_retraction = partial_retraction_requirement(reference)
    balance_strategies = default_balance_strategies()
    coupled_assumptions = CoupledTradeAssumptions()
    cadence_cases = tuple(
        (
            label,
            reference.orbit_period_minutes / (24.0 * 60.0)
            if interval is None
            else interval,
        )
        for label, interval in COUPLED_TRADE_CADENCES
    )
    coupled_trade_rows = list(
        coupled_architecture_trade(
            reference,
            closure=modular_closure,
            structure=structural_reference,
            strategies=balance_strategies,
            cadence_cases=cadence_cases,
            assumptions=coupled_assumptions,
        )
    )
    balance_state_rows = list(
        balance_state_envelopes(
            reference,
            closure=modular_closure,
            structure=structural_reference,
            strategies=balance_strategies,
            assumptions=coupled_assumptions,
        )
    )
    capture_load_rows = list(
        capture_load_envelope(
            reference,
            structure=structural_reference,
            capture_object_mass_t=MODULAR_UPPER_EVENT_MASS_T,
            assumptions=coupled_assumptions,
        )
    )
    balance_strategy_by_id = {
        row.strategy_id: row for row in balance_strategies
    }
    daily_balance_rows = [
        row for row in coupled_trade_rows if row.cadence_label == "daily"
    ]
    cadence_summary_rows = [
        row
        for row in coupled_trade_rows
        if row.balance_strategy == "reel_dominant"
    ]
    maximum_balance_moment = max(
        abs(row.raw_first_moment_t_km) for row in balance_state_rows
    )

    _write_csv(
        RESULTS / "dare_shuttle_port_geometry.csv",
        [asdict(row) for row in geometries],
    )
    _write_csv(
        RESULTS / "dare_shuttle_rescue_orbits.csv",
        [asdict(row) for row in rescue_rows],
    )
    _write_csv(
        RESULTS / "dare_shuttle_utilization.csv",
        [asdict(row) for row in utilization_rows],
    )
    _write_csv(
        RESULTS / "dare_tether_structural_safety.csv",
        [asdict(row) for row in structural_safety_rows],
    )
    _write_csv(
        RESULTS / "dare_tether_arm_propellant_trade.csv",
        [asdict(row) for row in structural_arm_rows],
    )
    _write_csv(
        RESULTS / "dare_tether_packetized_structure.csv",
        [asdict(row) for row in packetized_structural_rows],
    )
    _write_csv(
        RESULTS / "dare_modular_cycle_closure.csv",
        [asdict(modular_closure)],
    )
    _write_csv(
        RESULTS / "dare_operational_state_machine.csv",
        [asdict(row) for row in operational_states],
    )
    _write_csv(
        RESULTS / "dare_upper_balance_transition.csv",
        [asdict(balance_transition)],
    )
    _write_csv(
        RESULTS / "dare_tether_partial_retraction.csv",
        [asdict(partial_retraction)],
    )
    _write_csv(
        RESULTS / "dare_coupled_balance_power_trade.csv",
        [asdict(row) for row in coupled_trade_rows],
    )
    _write_csv(
        RESULTS / "dare_balance_state_envelope.csv",
        [asdict(row) for row in balance_state_rows],
    )
    _write_csv(
        RESULTS / "dare_capture_load_envelope.csv",
        [asdict(row) for row in capture_load_rows],
    )

    report = [
        "# DARE asymmetric-port reusable-shuttle architecture",
        "",
        "> **Review boundary:** This is a generated analytic artifact, not a trajectory, flexible-structure, capture, or safety proof. Begin with [`DARE_REVIEW_GUIDE.md`](../DARE_REVIEW_GUIDE.md).",
        "",
        "## Decision result",
        "",
        "The 45 km surface arm and a shorter transfer arm are a physically coherent first-order geometry. At the 0.8 km/s reference arrival, the upper transfer port is 21.28 km from the hub, 71.28 km above the reference surface, moving at 2.462 km/s, and accelerating at 2.98 g. The same spin state places the 45 km lower tip at 5 km altitude with essentially zero Moon-relative horizontal speed and 6.31 g centripetal acceleration.",
        "",
        f"The working span is {_f(reference.total_working_span_km, 2)} km, {_f(100.0 * reference.cable_length_reduction_vs_symmetric_fraction, 1)}% shorter than two 45 km arms. Geometric asymmetry is allowed, but center-of-mass balance is mandatory. Point end masses alone require the short-side effective end mass to be {_f(reference.point_endmass_counterweight_ratio_short_to_long, 2)} times the long-side end mass; tapered cable moments, facilities, carriages, and payloads must be added before sizing lunar dumb ballast.",
        "",
        "This is not a new transport principle. Hoyt's NIAC Cislunar Tether Transport System explicitly caught an Earth-arriving payload with a lunar tether, delivered it to the surface, and picked up lunar return mass. Its separate 200 km Lunavator design reported about 25 m/s average targeting corrections and identified rotating-tip rendezvous/capture as the key feasibility issue. The DARE orbit, 45/21 km geometry, fault hierarchy, and depot-fed reusable shuttle are new adaptations that require independent validation.",
        "",
        "## First-order structural and mass requirement",
        "",
        "The corrected structural reference assumes a 40 t all-up upper capture object, a 10 t lower exchanged packet/terminal before its tether-side interface, grapple-and-carriage mass equal to 10% of handled mass at each end, and optimally tapered Spectra 2000. The former 100 t lower terminal was an unsupported conservative placeholder and is retained only as a sensitivity. The literature material anchor is 4.0 GPa ultimate strength, 970 kg/m3 density, and a 3.5 engineering safety factor. Lunar point ballast is added to the lighter arm until the full tapered-arm first moments balance.",
        "",
        f"Under those assumptions, the two arms require {_f(structural_reference.total_tapered_fiber_mass_t, 0)} t of ideal tapered load-bearing fiber and the complete rotating assembly excluding the hub/depot is {_f(structural_reference.total_rotating_mass_excluding_hub_t, 0)} t. Each arm transmits {_f(structural_reference.upper_nominal_root_tension_mn, 1)} MN nominal steady root tension. At the derated fiber stress, that is equivalent to a {_f(structural_reference.upper_equivalent_solid_root_diameter_m, 3)} m solid circular fiber bundle at each root; a flight tether would instead be a much wider multiline, independently terminated damage-tolerant structure.",
        "",
        "| Material/design factor on 4 GPa Spectra | Characteristic velocity | Upper fiber | Lower fiber | Total ideal fiber | Lunar balance addition | Rotating mass excluding hub | Nominal root tension | Equivalent solid root diameter |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in structural_safety_rows:
        report.append(
            f"| {_f(row.material_safety_factor, 2)} | {_f(row.characteristic_velocity_km_s, 3)} km/s | {_f(row.upper_tapered_fiber_mass_t, 0)} t | {_f(row.lower_tapered_fiber_mass_t, 0)} t | {_f(row.total_tapered_fiber_mass_t, 0)} t | {_f(row.upper_lunar_balance_mass_t + row.lower_lunar_balance_mass_t, 0)} t | {_f(row.total_rotating_mass_excluding_hub_t, 0)} t | {_f(row.upper_nominal_root_tension_mn, 1)} MN | {_f(row.upper_equivalent_solid_root_diameter_m, 3)} m |"
        )
    report.extend(
        [
            "",
            "The factor-2 row is a sensitivity, not a recommendation for a repeatedly captured 66 km structure. The factor-5.25 row illustrates the exponential penalty if a 1.5 dynamic-load allowance is stacked on the 3.5 material factor. The credible flight mass therefore cannot be quoted as 97 t: stepwise taper, splices, coatings, distributed sensing, independent load paths, terminations, carriage rails, thermal design, and capture fatigue all remain additions, while the nonrotating hub/depot is excluded entirely.",
            "",
            "The resulting rotor mass happens to be close to the lifecycle model's existing 161 t lunar-tether proxy, but the agreement is coincidental: that proxy came from a different event architecture and excludes this branch's hub, ballast handling, terminations, and replacement requirements. It receives no structural validation credit. The 100 t hub proxy also remains unsupported until its 2-4 MN root interfaces and rotating/nonrotating machinery are designed.",
            "",
            "The modular structural reference is the loaded 40 t state and needs about 14 t of lunar balance mass on the upper side. The pre-capture rotor is a distinct unloaded state. The leading transition follows Hoyt's moving-facility logic: a climbing hub and differential arm reel establish an unloaded catch geometry from the actual system center of mass, then contain the capture-induced COM/orbit step and reconfigure while the shuttle carriage moves inward. A movable ballast carriage is an alternate actuator. A same-mass dummy is not the baseline because it either creates a full double-load overlap or must be released on a separately certified trajectory.",
            "",
            f"Applying the loaded geometry while removing only the upper object and retaining the 10 t lower design object would shift the reported rotor-only center of mass about {_f(balance_transition.missing_exchange_mass_com_offset_km, 2)} km toward the lower side. Adding a second 40 t mass to a dummy-loaded station would shift it about {_f(balance_transition.double_supported_exchange_mass_com_offset_km, 2)} km toward the upper side. Those one-variable sensitivities exclude the unsized hub. The coupled sequential envelope below instead removes both exchange objects in the ready state, so its offsets are different; none of these values are predicted climbing-hub strokes or flight excursions.",
            "",
            "## Modular operational closure",
            "",
            f"One {_f(modular_closure.upper_capture_mass_t, 0)} t upper capture adds {_f(modular_closure.upper_capture_energy_gj, 2)} GJ and {_f(modular_closure.upper_capture_angular_momentum_t_km2_s, 1)} t km2/s to the tether system. The baseline now closes that angular momentum with {_f(modular_closure.net_surface_pickup_mass_t, 2)} t of net lunar cargo lifted from the surface to the hub. With a {_f(modular_closure.lower_event_handled_mass_limit_t, 0)} t lower handled-mass limit, that requires {modular_closure.lower_pickup_events_per_upper_capture} lower pickups of {_f(modular_closure.surface_pickup_mass_per_event_t, 2)} t per upper capture.",
            "",
            f"The pickup removes {_f(-modular_closure.surface_pickup_energy_change_gj, 2)} GJ while cancelling angular momentum exactly in the analytic ledger. It leaves {_f(modular_closure.residual_energy_to_remove_gj, 2)} GJ to convert, store, use, or reject. Resetting that energy within one {_f(reference.orbit_period_minutes, 1)} minute hub orbit is an ideal {_f(modular_closure.one_orbit_reset_power_mw, 2)} MW average mechanical-power requirement before conversion loss and thermal sizing.",
            "",
            "This credit exists only for net surface-to-hub flow. An equal downbound lower-port exchange cancels the pickup contribution. The picked-up mass remains at the hub boundary and may become cargo or propellant in the independently propulsive loaded shuttle departure.",
            "",
            "The reference event state machine is: (1) establish the unloaded catch geometry with the climbing hub/differential reel; (2) keep the clean-miss corridor open until contact; (3) acquire the shuttle through the compliant capture path; (4) contain the capture-induced COM/orbit step and reconfigure as the carriage moves the shuttle to the hub; (5) perform two net lower pickups while the mobile-balance system contains each lower-only state; and (6) close the residual energy before the next upper event. Clean miss, partial latch, lower pickup without upper capture, and carriage jam are separate branches and may not assume nominal simultaneity.",
            "",
            "### Event-state contract",
            "",
            "| Seq. | State | Branch | Upper object / dummy retained | Maximum upper exchange mass supported | Lower event | Surface cargo accumulated at hub | Tether ledger energy / angular momentum |",
            "|---:|---|---|---:|---:|---:|---:|---|",
            *[
                f"| {row.sequence} | `{row.state_id}` | {row.branch} | {_f(row.upper_object_retained_t, 1)} / {_f(row.upper_dummy_retained_t, 1)} t | {_f(row.maximum_upper_exchange_mass_supported_t, 1)} t | {_f(row.lower_event_mass_t, 2)} t | {_f(row.cumulative_surface_cargo_at_hub_t, 2)} t | {('dynamic solve' if row.cumulative_energy_in_tether_gj is None else f'{_f(row.cumulative_energy_in_tether_gj, 2)} GJ / {_f(row.cumulative_angular_momentum_t_km2_s or 0.0, 1)} t km2/s')} |"
                for row in operational_states
            ],
            "",
            "## Coupled balance, power, and phasing closure",
            "",
            f"The new preliminary closure treats the 40 t upper object and 10 t lower design packet as exchanged mass rather than permanent capital. The 10% tether-side interfaces and {_f(structural_reference.upper_lunar_balance_mass_t + structural_reference.lower_lunar_balance_mass_t, 2)} t loaded-state static trim remain resident. Across ready, capture, carriage-jam, unload, and lower-pickup states, the largest uncorrected exchange-object first moment is {_f(maximum_balance_moment, 1)} t km. Each balance strategy cancels that moment algebraically; the result is a quasi-static actuator envelope, not a time-domain stability proof.",
            "",
            "The component-mass closure uses declared reference assumptions: 15% ballast-carrier mass, 0.05 t/km carriage-track mass, reel/brake mass proportional to two screened root loads and stored line, a 15% rotating installation allowance, 5 kg/kW power conversion, 500 W/m2 net radiator rejection, 5 kg/m2 radiators, and a 5% event-energy buffer at 0.10 kWh/kg. These coefficients are sensitivity inputs, not vendor performance claims.",
            "",
            "### Balance strategy result",
            "",
            "| Strategy | Reel moment share | Incremental mobile ballast | Maximum rotor-only equivalent balance-node shift | Differential line travel | Resident rotating capital | Loaded reference rotor | Root-load screen |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
            *[
                f"| `{row.balance_strategy}` | {_f(100.0 * balance_strategy_by_id[row.balance_strategy].reel_moment_share_fraction, 0)}% | {_f(row.incremental_mobile_ballast_t, 2)} t | {_f(row.equivalent_balance_node_shift_km, 2)} km | {_f(row.differential_line_travel_km, 2)} km | {_f(row.resident_rotating_capital_mass_t, 1)} t | {_f(row.loaded_reference_rotating_mass_t, 1)} t | {_f(row.design_root_load_screen_mn, 2)} MN |"
                for row in daily_balance_rows
            ],
            "",
            "`Resident rotating capital` excludes the transient 40 t upper object and 10 t lower design packet. `Loaded reference rotor` adds both objects back for comparison with the earlier 166 t loaded structural lower bound. Equivalent balance-node shifts use rotating mass only and exclude the unsized hub/depot. The mobile ballast is incremental to the static loaded-state trim; a later mechanism optimization may consolidate them, but this screen does not take that credit.",
            "",
            "### Power and conservative event phasing",
            "",
            f"Each capture cycle requires one upper event and {modular_closure.lower_pickup_events_per_upper_capture} lower events. The scheduler conservatively allows one certified event per usable DARE pass and permits energy conversion to overlap the event sequence. Consequently, the one-orbit reset plant cannot support one upper capture every orbit: three distinct event slots impose a minimum upper-capture spacing of {_f(3.0 * reference.orbit_period_minutes / 60.0, 2)} hours until multiple safe events per passage are demonstrated.",
            "",
            "| Selected reset cadence | Installed mechanical power | Scheduled capture interval | Limiter | Captures/year | Surface pickup/year | Rejected heat while active | Radiator area | Central power-system proxy |",
            "|---|---:|---:|---|---:|---:|---:|---:|---:|",
            *[
                f"| `{row.cadence_label}` | {_f(row.installed_mechanical_reset_power_mw, 3)} MW | {_f(row.scheduled_capture_interval_days, 3)} d | `{row.schedule_limiter}` | {_f(row.annual_capture_cycles, 1)} | {_f(row.annual_surface_pickup_mass_t, 0)} t/y | {_f(row.rejected_heat_mw, 3)} MW | {_f(row.radiator_area_m2, 0)} m2 | {_f(row.central_power_system_mass_t, 1)} t |"
                for row in cadence_summary_rows
            ],
            "",
            f"Under the declared coefficients, the reel-dominant/daily cell has a {_f(next(row for row in daily_balance_rows if row.balance_strategy == 'reel_dominant').capital_mass_proxy_excluding_depot_t, 1)} t capital-mass proxy excluding the still-unsized depot, versus {_f(next(row for row in daily_balance_rows if row.balance_strategy == 'hybrid_reel_ballast').capital_mass_proxy_excluding_depot_t, 1)} t for the hybrid and {_f(next(row for row in daily_balance_rows if row.balance_strategy == 'ballast_dominant').capital_mass_proxy_excluding_depot_t, 1)} t for ballast-dominant. The daily power plant is {_f(next(row for row in cadence_summary_rows if row.cadence_label == 'daily').central_power_system_mass_t, 1)} t in this proxy; slowing to weekly saves only {_f(next(row for row in cadence_summary_rows if row.cadence_label == 'daily').central_power_system_mass_t - next(row for row in cadence_summary_rows if row.cadence_label == 'weekly').central_power_system_mass_t, 1)} t because fixed equipment and the event buffer remain. This makes reel-dominant/daily the provisional reference for the next dynamic solve, not a selected flight design.",
            "",
            "### Capture payout load screen",
            "",
            "The capture screen arrests a relative-speed error by work over a compliant payout and assumes a triangular force-displacement history. The peak arrest force is aligned with the root load as a conservative bound; transverse modes, Coriolis coupling, control delay, and latch rebound remain unsolved.",
            "",
            "| Relative-speed error | Payout | Average arrest acceleration | Assumed peak arrest force | Root-load factor | Conservative globally scaled fiber |",
            "|---:|---:|---:|---:|---:|---:|",
            *[
                f"| {_f(row.relative_speed_error_m_s, 0)} m/s | {_f(row.compliant_payout_stroke_m, 0)} m | {_f(row.average_arrest_acceleration_m_s2, 3)} m/s2 | {_f(row.assumed_peak_arrest_force_kn, 0)} kN | {_f(row.equivalent_global_root_load_factor, 3)} | {_f(row.conservative_global_fiber_mass_t, 0)} t |"
                for row in capture_load_rows
            ],
            "",
            "The screen exposes payout as an architectural control: 50 m/s arrested over 100 m raises the root-load factor to about 1.45 and the deliberately global fiber bound to about 220 t, while 500 m reduces that factor to about 1.09 and the bound to about 116 t. This is a falsification envelope, not permission to use either case without a flexible capture solve.",
            "",
            "## Forty-tonne modular capture branch",
            "",
            "The 500 t event is not required if the tether only captures empty approximately 40 t shuttles and modular Earth cargo, while loaded 540 t shuttles depart from the hub propulsively or through a separate hybrid stage. Fixed-geometry tapered-tether mass is linear in balanced end mass, so packetization helps greatly only if the lower terminal is reduced at the same time. The table treats 40 t as the complete captured flight object before a 10% tether-side grapple/carriage allocation; a 40 t payload plus carrier must use its larger all-up mass.",
            "",
            "| Lower handled object | Lower object plus 10% interface | Upper lunar balance | Ideal fiber | Rotating mass excluding hub | Nominal root tension |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in packetized_structural_rows:
        report.append(
            f"| {_f(row.lower_handled_mass_with_grapple_t / 1.10, 2)} t | {_f(row.lower_handled_mass_with_grapple_t, 2)} t | {_f(row.upper_lunar_balance_mass_t, 1)} t | {_f(row.total_tapered_fiber_mass_t, 0)} t | {_f(row.total_rotating_mass_excluding_hub_t, 0)} t | {_f(row.upper_nominal_root_tension_mn, 2)} MN |"
        )
    report.extend(
        [
            "",
            "For this geometry and taper, a 40 t upper object naturally balances only about 8.3 t of total lower end mass. A lower terminal near 8-11 t reduces the ideal fiber estimate to roughly 74-97 t and the rotor excluding the hub to roughly 126-166 t. Retaining the previous 100 t lower hopper erases almost all of the gain: balance ballast drives the fiber back to 973 t and the rotor to 1,665 t.",
            "",
            "Packetization changes peak loads and hardware scale, not total transport work. Twelve-and-a-half 40 t events replace one 500 t event; cumulative energy and angular momentum per 500 t remain approximately unchanged, while grapple cycles, fatigue, navigation operations, and port occupancy increase by the same factor. At the theoretical 12.35 DARE passages/day, 500 t can be accumulated in about one day if every passage is usable; a one-event-per-day reset stretches that to 12.5 days.",
            "",
            f"A full 540 t shuttle departing directly from the DARE hub needs about {_f(LOADED_SHUTTLE_POSTBURN_MASS_T * (math.exp(reference.chemical_capture_or_departure_dv_m_s / (9.80665 * SHUTTLE_ISP_S)) - 1.0), 1)} t of ideal 450 s propellant for the {_f(reference.chemical_capture_or_departure_dv_m_s, 0)} m/s burn, before reserves, finite-burn losses, and destination cleanup. That is a substantial recurring propellant cost, but it removes the 540 t vehicle from the rotating tether load and eliminates the large empty-in/full-out tether-energy deficit. A small departure-assist arm or dedicated tug should remain in the trade between the two extremes.",
            "",
            "## Counterfactual full-shuttle departure sensitivity",
            "",
            "The architecture no longer requires the tether to throw a full shuttle; this table is retained only to quantify why. A shorter upper arm reduces imported high-strength fiber and the energy taken from the tether per outbound kilogram, but it requires more lunar balance mass and shuttle propellant. The shuttle propellant below is for a 540 t postburn vehicle at 450 s specific impulse; it is carried at the tether tip and included in the handled load.",
            "",
            "| Upper arm | Tether share of departure energy | Shuttle cleanup | Shuttle propellant | Ideal fiber | Lunar balance addition | Rotating mass excluding hub |",
            "|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in structural_arm_rows:
        report.append(
            f"| {_f(row.upper_arm_km, 1)} km | {_f(row.upper_tether_energy_share_mj_per_kg, 3)} MJ/kg | {_f(row.residual_shuttle_departure_dv_m_s, 0)} m/s | {_f(row.shuttle_departure_propellant_t, 1)} t | {_f(row.total_tapered_fiber_mass_t, 0)} t | {_f(row.upper_lunar_balance_mass_t + row.lower_lunar_balance_mass_t, 0)} t | {_f(row.total_rotating_mass_excluding_hub_t, 0)} t |"
        )
    report.extend(
        [
            "",
            "The full 21.3 km arm minimizes total rotating mass in this balanced reference. A 15 km arm saves only about 117 t of ideal fiber, adds about 316 t of lunar end ballast and 30 t of shuttle propellant per departure, and increases rotating mass by about 230 t. Its real advantage is operational: it cuts the tether's energy contribution from 1.663 to 1.108 MJ/kg. With a 40 t empty shuttle inbound and a 540 t full shuttle outbound, the upper-port mass asymmetry drains about 832 GJ per full-length cycle before lower-port flows; the 15 km hybrid cuts that upper-port drain to about 554 GJ and makes the shuttle supply the rest chemically.",
            "",
            "This directly supports a hybrid operating regime. Use phased LEO depots, a MEO-transfer depot, and GTO as distinct Earth-side interfaces; do not force one release state to serve all of them. The tether can provide the common large lunar-departure energy increment, while each shuttle carries enough propellant for destination-specific vector, plane, timing, and—when the mass-flow ledger requires it—some departure energy. The optimizer should minimize imported fiber plus propellant supply and fleet dwell, not tether delta-v alone.",
            "",
            "### Structural items still outside the mass estimate",
            "",
            "- a dual-load-path or Hoytether-class multiline layout sized to four-month safe operation after the credited failures, including MMOD cut statistics and inspection intervals;",
            "- root fittings, load-spreading terminations, rotating/nonrotating hub bearings, motor-generators, brakes, and a safe rotor containment/severance geometry;",
            "- upper low-tension capture lanyard and carriage stroke sized from relative-state covariance rather than the 2.2 MN modular-reference steady arm load;",
            "- lower make-before-break hopper interface, docking compliance, and proof that packet exchange does not impose a damaging 6 g step load;",
            "- creep-rupture, UV, radiation, thermal-cycle, abrasion, knot/splice efficiency, and contamination derating for the selected fiber system;",
            "- modal separation, transverse vibration, libration damping, Coriolis loads during carriage motion, and unbalanced-event survival; and",
            "- the hub/depot pressure vessels, cryogenic storage, radiators, power, avionics, shielding, docking ports, spares, and stationkeeping propulsion.",
            "",
            "## Partial safety retraction",
            "",
            f"The safe configuration does not reel the complete tether to the hub. At the nominal {_f(partial_retraction.certified_minimum_hub_altitude_km, 0)} km hub-altitude floor, the {_f(partial_retraction.global_terrain_envelope_km, 2)} km global terrain envelope plus {_f(partial_retraction.engineering_margin_km, 0)} km engineering margin permits an orientation-independent radial extension of {_f(partial_retraction.maximum_orientation_independent_extension_km, 2)} km. The 45 km lower arm therefore needs a minimum geometry-only partial stroke of {_f(partial_retraction.lower_retraction_stroke_km, 2)} km; the {_f(partial_retraction.deployed_upper_arm_km, 2)} km upper arm already fits inside that envelope and needs no clearance-driven stroke at this nominal floor.",
            "",
            "The four-month proof must replace the nominal 50 km floor with the dispersed propagated minimum. Reel dynamics, changing first moments, spin/brake energy, power, thermal rejection, and unilateral jam states remain open; this row is a clearance requirement, not retraction-system validation.",
            "",
            "## Port geometry versus transfer energy",
            "",
            "| Moon-relative arrival v-infinity | Upper working radius | Capture altitude | Port speed | Port acceleration | Chemical DARE capture/departure control |",
            "|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in geometries:
        report.append(
            f"| {_f(row.incoming_vinf_km_s, 1)} km/s | {_f(row.upper_capture_arm_km, 2)} km | {_f(row.hub_perilune_altitude_km + row.upper_capture_arm_km, 2)} km | {_f(row.upper_capture_inertial_speed_km_s, 3)} km/s | {_f(row.upper_capture_acceleration_m_s2 / 9.80665, 2)} g | {_f(row.chemical_capture_or_departure_dv_m_s, 0)} m/s |"
        )

    report.extend(
        [
            "",
            "The adjustable transfer radius is operationally valuable: slow transfers catch closer to the hub and fast transfers farther out. A permanently asymmetric arm can terminate near the reference radius, while a longer arm with a movable grapple carriage can support several transfer-energy classes. The latter adds cable but provides more destination flexibility.",
            "",
            "## Reusable shuttle and depot flow",
            "",
            "1. An integrated reusable shuttle, or a shuttle separated from an Earth-departure kick stage, leaves an Earth-orbit depot and performs TLI. The architecture must state which dry engines, tanks, capture adapter, and targeting propellant arrive at the lunar tether; they cannot disappear at staging. No full chemical lunar-capture contingency is required in the uncrewed baseline.",
            "2. Midcourse navigation targets a collision-safe clean-miss lunar flyby whose perilune state intersects the upper transfer port. The hub depot performs no fast docking: only the grapple/carriage participates in the several-second capture event. Failure to capture may be accepted as loss of the uncrewed object, but no-capture dispersions must still clear the Moon, tether, facility, and protected lunar assets.",
            "3. After hard capture, a carriage moves the shuttle inward and transfers it to the DARE hub/depot for unloading, inspection, propellant transfer, and schedule-independent processing.",
            "4. For Earth return or another cislunar destination, the loaded shuttle departs from the hub propulsively or through a separately modeled tug/assist. It is not moved onto the rotating arm in the modular baseline. A <=40 t outbound cargo module may use the port, but consumes a separately charged queue event.",
            "5. Earth arrival remains a separate interface: aerocapture, propulsive capture at an Earth depot, an eventual Earth tether, or disposal. Lunar tether performance may not silently claim an Earth-side capture solution.",
            "",
            "Large processing facilities belong at the hub, not at the accelerated transfer port. The short arm should carry lunar-derived dumb counterweight, a high-authority grapple, local navigation, and a carriage; putting a depot at the 3 g port increases cable tension, capture collision consequence, and Earth-origin replacement mass.",
            "",
            "## Shuttle utilization, not repeat attempts",
            "",
            f"The operational question is not how many times one arriving shuttle can retry. It is how often a serviced shuttle can leave the hub for a useful destination without wasting fleet time. The DARE hub reaches perilune every {_f(reference.orbit_period_minutes, 1)} minutes, or about {_f(24.0 * 60.0 / reference.orbit_period_minutes, 2)} times per day. Because the reference orbit is near-equatorial with far-side perilune, recurrent Earth-transfer geometry is plausible; the full ephemeris solve must determine how many passages meet the destination state and correction limit.",
            "",
            f"The table below separates two effects. `Cycle utilization` is a conservative unscheduled-fleet sensitivity: Earth-departure readiness is random relative to the next usable lunar capture state, so the one window-constrained endpoint waits half an opportunity interval. Loaded lunar departure is propulsive and receives no second upper-port wait. `Port limit` is only a kinematic upper-bound sensitivity. The modular reference charges one upper-port capture plus {modular_closure.lower_pickup_events_per_upper_capture} lower reset pickups per shuttle cycle; inspection, carriage transfer, balance motion, and energy reset can reduce the realizable rate.",
            "",
            "| Usable upper-port state | Constrained endpoints | Mean wait at constrained endpoint | Window-adjusted cycle | Cycle utilization | Cycles/shuttle-year | Port-limited cycles/year | 40 t/event handled-mass ceiling | Fleet to saturate port |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in utilization_rows:
        report.append(
            f"| {row.opportunity_label} | {row.window_constrained_endpoints} | {_f(24.0 * row.mean_wait_per_endpoint_days, 2)} h | {_f(row.window_adjusted_cycle_days, 2)} d | {_f(100.0 * row.cycle_time_utilization_fraction, 1)}% | {_f(row.annual_cycles_per_shuttle, 1)} | {_f(row.annual_port_limited_cycles, 1)} | {_f(row.port_limited_handled_mass_t_per_year, 0)} t/y | {row.shuttles_to_saturate_port} |"
        )
    report.extend(
        [
            "",
            f"The current lifecycle proxy already assigns 19 days to transit, aerobraking, distribution, refueling, and lunar turnaround. If every DARE passage is usable, random upper-port phasing adds about one hour to the full round trip and leaves 99.8% of that cycle-time utilization. Even a daily usable state retains 97.4%. These are not throughput claims: each cycle also needs {modular_closure.lower_pickup_events_per_upper_capture} lower pickups, counter-mass motion, inspection, and {_f(modular_closure.residual_energy_to_remove_gj, 1)} GJ of energy reset. The solved schedule must report all rotor events and reset occupancy, not merely upper-port opportunity interval.",
            "",
            "For an optional outbound cargo module or hybrid-assist event, a small correction after the tether has supplied lunar-escape energy can trade propellant for more frequent destination states. The loaded-shuttle baseline remains propulsive from the hub. The ideal far-field lower bound for rotating a 0.8 km/s excess-velocity vector is:",
            "",
            "| Direction change | Ideal far-field correction |",
            "|---:|---:|",
        ]
    )
    for angle in REDIRECT_ANGLES_DEG:
        report.append(
            f"| {_f(angle, 0)} deg | {_f(far_field_redirect_dv_m_s(reference.incoming_vinf_km_s, angle), 0)} m/s |"
        )
    report.extend(
        [
            "",
            "Thus 50-100 m/s could ideally buy roughly 3.6-7.2 degrees of asymptote steering. This is not a transfer solution: finite burn timing, plane, lunar escape dynamics, Earth arrival, and navigation reserve will increase the cost. It does show the right operational branch—let the tether provide energy, then use modest propulsion primarily for vector and schedule cleanup.",
            "",
            "## Accepted-loss missed-capture policy",
            "",
            "An unbound object reaches lunar perilune only once, so frequent DARE passes do not provide another attempt to that arrival. The cargo-only baseline accepts loss of an object after a clean miss and does not carry the approximately 802 m/s full chemical lunar-capture contingency. This is an explicit availability and replacement-cost choice, not safety credit.",
            "",
            "The mandatory outcomes are therefore: (1) nominal hard capture; (2) clean miss with no contact and a certified collision-free trajectory; and (3) contained partial-capture failures such as rebound, lanyard contact, or single-point latch. Optional free-return, bound rescue, or Earth recovery can improve asset availability, but receives no baseline mass or reliability credit.",
            "",
            "## Counterfactual bound rescue-orbit screen",
            "",
            "These optional two-body rows are retained only to price future asset-recovery trades. They hold first-pass perilune at the nominal 71.28 km capture altitude and set the rescue period to an integer number of DARE periods. They are not required capabilities and do not prove repeated tether access: lunar rotation moves the Moon-fixed apsis, high-order gravity changes the orbit, and the returning bound speed misses the nominal transfer-port speed by the same amount as the rescue burn.",
            "",
            "| DARE periods | Rescue period | Apolune altitude | First-pass rescue burn | 450 s propellant fraction | Nominal-port speed deficit on return | Two-body Moon-fixed apsis drift |",
            "|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in rescue_rows:
        report.append(
            f"| {row.dare_period_multiple} | {_f(row.period_hours, 2)} h | {_f(row.apolune_altitude_km, 0)} km | {_f(row.first_pass_rescue_burn_m_s, 0)} m/s | {_f(100.0 * row.propellant_fraction_at_450_s, 1)}% | {_f(row.nominal_port_speed_mismatch_on_retry_m_s, 0)} m/s | {_f(row.two_body_moon_fixed_apsis_drift_deg, 1)} deg / {_f(row.two_body_moon_fixed_apsis_drift_km, 0)} km |"
        )

    half_cycle_energy = (
        ledger.earth_arrival_capture_mj_per_kg + ledger.surface_delivery_mj_per_kg
    )
    half_cycle_angular = (
        ledger.earth_arrival_capture_km2_s + ledger.surface_delivery_km2_s
    )
    report.extend(
        [
            "",
            "## Signed four-port cycle",
            "",
            f"Capturing one kilogram from the 0.8 km/s Earth-arrival hyperbola adds {_f(ledger.earth_arrival_capture_mj_per_kg, 3)} MJ/kg and {_f(ledger.earth_arrival_capture_km2_s, 1)} km2/s of specific angular momentum to the tether. Delivering one kilogram from DARE toward the surface adds another {_f(ledger.surface_delivery_mj_per_kg, 3)} MJ/kg and {_f(ledger.surface_delivery_km2_s, 1)} km2/s. The two-operation inbound half-cycle therefore leaves {_f(half_cycle_energy, 3)} MJ/kg and {_f(half_cycle_angular, 1)} km2/s in the facility; equal mass alone does not reset it.",
            "",
            f"The ideal reversible four-port cycle remains a useful identity, but it is not the modular baseline. The selected modular closure uses {_f(modular_closure.net_surface_pickup_mass_t, 2)} t of net surface pickup per 40 t upper capture to cancel angular momentum, then removes the remaining {_f(modular_closure.residual_energy_to_remove_gj, 2)} GJ through a sized motor-generator/use/storage/rejection path. Movable ballast, a climbing hub, and differential reeling contain intermediate first moments; they do not receive energy-sink credit.",
            "",
            "## Staging and cleanup ledger",
            "",
            "Keep these burns and masses separate for each shuttle cycle:",
            "",
            "- Earth-depot departure and TLI, including the dry mass and disposition of any kick stage;",
            "- deterministic midcourse correction and statistical injection cleanup;",
            "- lunar B-plane, plane, arrival-time, and transfer-port state targeting;",
            "- terminal capture maneuver, lanyard deployment, and miss divert;",
            "- clean-miss B-plane targeting and protected-asset clearance, with no full lunar-capture contingency credited;",
            "- post-capture carriage-to-hub transfer and depot docking;",
            "- departure-port targeting and release dispersions; and",
            "- Earth-arrival targeting, capture, aerocapture, or disposal.",
            "",
            "The historical 25 m/s targeting number may be used as a falsification comparator, not as the DARE shuttle budget. Promotion requires P50/P95 values from a common Earth-depot boundary with finite burns and navigation covariance.",
            "",
            "## Failure containment and stopping rules",
            "",
            "- The upper approach is clean-miss safe only while every no-capture dispersion clears the Moon, tether, facility, and protected lunar assets. Survival of the uncrewed arriving object is not required.",
            "- The system must survive upper capture with no lower release, lower release with no upper capture, and neither event. Nominal simultaneity cannot be a safety dependency.",
            "- A partial latch, lanyard/tether collision, captured-shuttle propulsion fault, and carriage jam are distinct from a clean miss.",
            "- Dumb lunar counterweight receives no reliability credit until its attachment, inspection, redistribution, and severed trajectory are modeled.",
            "- Stop the direct-catch branch if no Earth-Moon transfer meets the port state with acceptable correction and a collision-safe clean-miss corridor, or if the accepted-loss rate and replacement burden erase the delivered-mass advantage over ordinary DARE insertion.",
            "- Optional retry or rescue branches receive no baseline credit and must carry their own mass, trajectory, and reliability boundary.",
            "",
            "## Next numerical solves",
            "",
            "1. Replace the quasi-static state allocation with a time-domain hub/reel/ballast model that propagates COM, moment of inertia, spin, tension, motor torque, and the hub orbit through nominal and unilateral-jam transitions.",
            "2. Replace every provisional component-specific-mass coefficient with a sourced mechanism design or a bounded vendor/flight-heritage range, then repeat the iterative mass closure and the all-propulsive falsification control.",
            "3. Run a calendar-aware discrete-event schedule using actual upper and lower port opportunities, inspection and carriage durations, energy-sink availability, and failure recovery. Test whether more than one independently safe event can occur in a DARE passage.",
            "4. Run flexible-grapple capture Monte Carlo over relative state, payout, damping, and latch behavior. Use the work-energy rows only as regression and falsification checks.",
            "5. Run a calendar-aware transfer search between separate phased-LEO, MEO-transfer, and GTO interfaces and the DARE port. Report usable capture states, P50/P95 wait and correction, and collision-safe clean-miss corridors.",
            "6. After the mechanism and event state machine close, propagate the distributed, partially retracted and periodically deployed tether from the reproduced DARE state. This remains a promotion gate but is not the immediate sizing task.",
            "",
            "## Literature anchors",
            "",
            "- [Hoyt, Cislunar Tether Transport System, NIAC Phase I](https://www.niac.usra.edu/files/studies/final_report/7Hoyt.pdf).",
            "- [Canfield, Developing Capture Mechanisms and High-Fidelity Dynamic Models for MXER](https://ntrs.nasa.gov/citations/20080002099).",
            "- [Levin, Pearson, and Oldson, Dynamics Simulation Model for Space Tethers](https://ntrs.nasa.gov/citations/20060051891).",
            "- [Jesick and Ocampo, Optimal Lunar Orbit Insertion from a Variable Symmetric Free-Return Trajectory](https://doi.org/10.2514/1.53826).",
            "- [Casoliva et al., Two Classes of Cycler Trajectories in the Earth-Moon System](https://doi.org/10.2514/1.46856).",
            "",
            "All numeric port and rescue-orbit results above are repository two-body calculations, not values published by those sources.",
        ]
    )
    (RESULTS / "dare_shuttle_architecture.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )

    generated_artifacts = (
        RESULTS / "dare_shuttle_architecture.md",
        RESULTS / "dare_shuttle_port_geometry.csv",
        RESULTS / "dare_shuttle_rescue_orbits.csv",
        RESULTS / "dare_shuttle_utilization.csv",
        RESULTS / "dare_tether_arm_propellant_trade.csv",
        RESULTS / "dare_tether_packetized_structure.csv",
        RESULTS / "dare_tether_structural_safety.csv",
        RESULTS / "dare_modular_cycle_closure.csv",
        RESULTS / "dare_operational_state_machine.csv",
        RESULTS / "dare_upper_balance_transition.csv",
        RESULTS / "dare_tether_partial_retraction.csv",
        RESULTS / "dare_coupled_balance_power_trade.csv",
        RESULTS / "dare_balance_state_envelope.csv",
        RESULTS / "dare_capture_load_envelope.csv",
    )

    manifest = {
        "model": "modular DARE port geometry, structure, operational closure, and accepted-loss screen",
        "architecture_boundary": {
            "modular_upper_event_all_up_mass_t": MODULAR_UPPER_EVENT_MASS_T,
            "modular_lower_terminal_handled_mass_t": (
                MODULAR_LOWER_TERMINAL_MASS_T
            ),
            "loaded_shuttle_postburn_mass_t": LOADED_SHUTTLE_POSTBURN_MASS_T,
            "loaded_shuttle_departure_mode": "propulsive_or_separate_hybrid",
            "counterfactual_heavy_lower_terminal_mass_t": (
                COUNTERFACTUAL_HEAVY_LOWER_TERMINAL_MASS_T
            ),
            "grapple_and_carriage_fraction": GRAPPLE_AND_CARRIAGE_FRACTION,
            "shuttle_isp_s": SHUTTLE_ISP_S,
            "base_round_trip_days": BASE_ROUND_TRIP_DAYS,
            "upper_port_events_per_shuttle_cycle": (
                UPPER_PORT_EVENTS_PER_SHUTTLE_CYCLE
            ),
            "lower_pickup_events_per_shuttle_cycle": (
                modular_closure.lower_pickup_events_per_upper_capture
            ),
            "window_constrained_endpoints": WINDOW_CONSTRAINED_ENDPOINTS,
            "uncrewed_clean_miss_policy": UNCREWED_CLEAN_MISS_POLICY,
            "full_chemical_capture_contingency_required": False,
            "safety_retraction_mode": "partial_clearance_reel_only",
            "balance_actuator_trade": (
                "climbing hub plus differential reel baseline; movable ballast "
                "alternative; dummy requires certified release or double load"
            ),
            "coupled_trade_provisional_reference": "reel_dominant_daily",
            "coupled_trade_event_slot_rule": (
                "one independently certified upper or lower event per usable DARE pass"
            ),
        },
        "model_limits": [
            "two-body coplanar tangent port geometry",
            "utilization and coupled-schedule rows parameterize usable windows rather than solving an ephemeris calendar",
            "no solved Earth-Moon free-return or cycler trajectory",
            "ideal continuous structural taper only; no stepwise manufacture, flexible tether, capture covariance, creep-fatigue, or MMOD sizing",
            "bound rescue periods are analytic targets, not high-fidelity repeats",
            "coupled balance rows are quasi-static first-moment allocations; no time-domain hub, reel, ballast, or jam dynamics",
            "power, thermal, buffer, rail, reel, and installation masses use declared parametric coefficients rather than qualified component designs",
            "capture load rows are axis-aligned work-energy screens rather than flexible grapple simulations",
            "partial-retraction row is geometry only; no changing-inertia, brake, or four-month dynamics proof",
        ],
        "vinf_cases_km_s": VINF_CASES_KM_S,
        "rescue_period_multiples": RESCUE_PERIOD_MULTIPLES,
        "redirect_angles_deg": REDIRECT_ANGLES_DEG,
        "structural_safety_factors": STRUCTURAL_SAFETY_FACTORS,
        "structural_upper_arms_km": STRUCTURAL_UPPER_ARMS_KM,
        "packetized_lower_terminal_masses_t": PACKETIZED_LOWER_TERMINAL_MASSES_T,
        "reference_geometry": asdict(reference),
        "reference_structure": asdict(structural_reference),
        "four_port_specific_ledger": asdict(ledger),
        "modular_cycle_closure": asdict(modular_closure),
        "operational_state_machine": [asdict(row) for row in operational_states],
        "upper_balance_transition": asdict(balance_transition),
        "partial_retraction_requirement": asdict(partial_retraction),
        "coupled_trade_assumptions": asdict(coupled_assumptions),
        "balance_strategies": [asdict(row) for row in balance_strategies],
        "coupled_balance_power_trade": [
            asdict(row) for row in coupled_trade_rows
        ],
        "balance_state_envelope": [asdict(row) for row in balance_state_rows],
        "capture_load_envelope": [asdict(row) for row in capture_load_rows],
        "shuttle_utilization": [asdict(row) for row in utilization_rows],
        "generated_artifact_sha256": {
            str(path.relative_to(REPO_ROOT)): sha256_file(path)
            for path in generated_artifacts
        },
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }
    (RESULTS / "dare_shuttle_trade_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
