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
    evaluate_dare_ports,
    evaluate_tether_structure,
    far_field_redirect_dv_m_s,
    four_port_specific_ledger,
    rescue_orbit_trade,
    shuttle_utilization_trade,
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
        "The corrected structural reference assumes a 40 t all-up upper capture object, a 10 t lower terminal/hopper before its tether-side interface, grapple-and-carriage mass equal to 10% of handled mass at each end, and optimally tapered Spectra 2000. The former 100 t lower terminal was an unsupported conservative placeholder and is retained only as a sensitivity. The literature material anchor is 4.0 GPa ultimate strength, 970 kg/m3 density, and a 3.5 engineering safety factor. Lunar point ballast is added to the lighter arm until the full tapered-arm first moments balance.",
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
            "The modular reference needs about 14 t of lunar balance mass on the upper side in addition to the 40 t object and its tether-side interface. When no packet or empty shuttle is present, a replaceable lunar dummy mass should occupy that load station so the rotor does not undergo a large center-of-mass step. The lower terminal should remain attached and use make-before-break packet transfer.",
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
            "1. An integrated reusable shuttle, or a shuttle separated from an Earth-departure kick stage, leaves an Earth-orbit depot and performs TLI. The architecture must state which dry engines, tanks, capture adapter, and abort propellant arrive at the lunar tether; they cannot disappear at staging.",
            "2. Midcourse navigation targets a fail-open lunar flyby whose perilune state intersects the upper transfer port. The hub depot performs no fast docking: only the grapple/carriage participates in the several-second capture event.",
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
            "The table below separates two effects. `Cycle utilization` is a conservative unscheduled-fleet sensitivity: Earth-departure readiness is random relative to the next usable lunar capture state, so the one window-constrained endpoint waits half an opportunity interval. Loaded lunar departure is propulsive and receives no second port wait. `Port limit` is a hard event-capacity ceiling. The modular reference charges one upper-port capture per shuttle cycle; cargo-module catches or throws consume additional events and must share the same queue. Scheduled depot work can absorb much of the random wait, but it cannot exceed the event ceiling.",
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
            "The current lifecycle proxy already assigns 19 days to transit, aerobraking, distribution, refueling, and lunar turnaround. If every DARE passage is usable, random port phasing adds about one hour to the full round trip and leaves 99.8% of that cycle-time utilization. Even a daily usable state retains 97.4%. Weekly geometry would be material: 84.4% utilization and an upper-port handled-mass ceiling near 2,086 t/y at 40 t per event before any competing module throws are charged. The launch-window solve should therefore report opportunity interval and a common event queue, not merely minimum delta-v.",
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
            "## Missed-capture recovery is a secondary reserve",
            "",
            f"An unbound shuttle reaches lunar perilune only once, so frequent DARE passes do not provide retries to that same arrival. This is a safety and fleet-recovery issue, not the nominal utilization driver. A reusable shuttle should still have a predeclared contingency ladder:",
            "",
            "1. **Nominal direct catch:** retain the approximately 25 m/s historical targeting result only as a literature anchor. Recompute DARE-specific TLI injection, B-plane correction, plane match, terminal maneuver, and reserves in a full ephemeris model.",
            "2. **Earth-Moon resonant/free-return retry:** target the failed catch onto a safe geocentric trajectory that returns for another lunar flyby with comparable excess speed. Earth-Moon cycler and variable free-return families establish the trajectory class, but no such trajectory has yet been solved against the DARE port, lunar terrain, or a useful retry interval.",
            "3. **Bound lunar rescue orbit:** before the final capture commit, burn into a high-apolune lunar orbit and rendezvous propulsively or wait for a reconfigured low-tension grapple. This creates safe staging, not a free identical retry, because the bound shuttle returns to perilune slower than the hyperbolic-matched port.",
            f"4. **Full chemical backup:** retain approximately {_f(reference.chemical_capture_or_departure_dv_m_s, 0)} m/s plus finite-burn, plane, navigation, and reserve allowance to enter a DARE-adjacent orbit if neither tether capture nor free return remains available.",
            "5. **Earth return:** a fail-open free-return or aerocapture path can recover the shuttle at Earth, but it counts as a failed lunar delivery and consumes fleet time even if the vehicle survives.",
            "",
            "## Bound rescue-orbit screen",
            "",
            "These two-body rows hold first-pass perilune at the nominal 71.28 km capture altitude and set the rescue period to an integer number of DARE periods. They quantify the burn needed to become safely bound. They do not prove repeated tether access: lunar rotation moves the Moon-fixed apsis, high-order gravity changes the orbit, and the returning bound speed misses the nominal transfer-port speed by the same amount as the rescue burn.",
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
            "The ideal reversible cycle closes only with all four signed flows: Earth-arrival capture, surface delivery, surface pickup, and Earth/cislunar departure throw. A motor-generator, movable lunar ballast, hub orbit, and spin inertia may buffer events, but they do not create a sink. Every schedule must publish the maximum accumulated energy, angular momentum, COM offset, and reset time before the reverse flow occurs.",
            "",
            "## Staging and cleanup ledger",
            "",
            "Keep these burns and masses separate for each shuttle cycle:",
            "",
            "- Earth-depot departure and TLI, including the dry mass and disposition of any kick stage;",
            "- deterministic midcourse correction and statistical injection cleanup;",
            "- lunar B-plane, plane, arrival-time, and transfer-port state targeting;",
            "- terminal capture maneuver, lanyard deployment, and miss divert;",
            "- bound-rescue, free-return targeting, or full chemical insertion reserve;",
            "- post-capture carriage-to-hub transfer and depot docking;",
            "- departure-port targeting and release dispersions; and",
            "- Earth-arrival targeting, capture, aerocapture, or disposal.",
            "",
            "The historical 25 m/s targeting number may be used as a falsification comparator, not as the DARE shuttle budget. Promotion requires P50/P95 values from a common Earth-depot boundary with finite burns and navigation covariance.",
            "",
            "## Failure containment and stopping rules",
            "",
            "- The upper approach is fail-open only while every no-capture dispersion clears the Moon, tether, and facility and reaches a declared rescue or Earth-return corridor.",
            "- The system must survive upper capture with no lower release, lower release with no upper capture, and neither event. Nominal simultaneity cannot be a safety dependency.",
            "- A partial latch, lanyard/tether collision, captured-shuttle propulsion fault, and carriage jam are distinct from a clean miss.",
            "- Dumb lunar counterweight receives no reliability credit until its attachment, inspection, redistribution, and severed trajectory are modeled.",
            "- Stop the direct-catch branch if no Earth-Moon transfer meets the port state with acceptable correction and a safe miss corridor, or if required chemical contingency reserve erases the delivered-mass advantage over ordinary DARE insertion.",
            "- Stop a retry branch if its second opportunity requires restoring essentially the full avoided insertion energy without a compensating tether reconfiguration or return-flow service.",
            "",
            "## Next numerical solves",
            "",
            "1. Run a calendar-aware transfer search between separate phased-LEO, MEO-transfer, and GTO interfaces and the DARE port. Report usable empty-shuttle/module capture states per day, P50/P95 wait, finite correction, fail-open corridor, and optional <=40 t outbound-module sensitivity at 0/25/50/100/200 m/s cleanup.",
            "2. Feed those opportunity intervals into the network fleet model, including hub service overlap, scheduled versus random readiness, shuttle count, queue length, and tonnes per shuttle-year.",
            "3. Couple tapered asymmetric-arm structure, lunar counterweight, movable carriages, and unilateral event dynamics to the signed ledger; publish the reset time that limits upper-port event cadence.",
            "4. Run flexible-grapple capture Monte Carlo with a several-hundred-metre low-tension payout branch, using the Hoyt and NASA MXER work as reproduction anchors rather than proof.",
            "5. Treat free-return, bound rescue, and Earth return as availability and loss-of-mission sensitivities after the nominal cadence model closes.",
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
    )

    manifest = {
        "model": "modular DARE port geometry, structure, cadence, and contingency screen",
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
            "window_constrained_endpoints": WINDOW_CONSTRAINED_ENDPOINTS,
        },
        "model_limits": [
            "two-body coplanar tangent port geometry",
            "utilization rows parameterize usable windows rather than solving them",
            "no solved Earth-Moon free-return or cycler trajectory",
            "ideal continuous structural taper only; no stepwise manufacture, flexible tether, capture covariance, creep-fatigue, or MMOD sizing",
            "bound rescue periods are analytic targets, not high-fidelity repeats",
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
