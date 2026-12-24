#!/usr/bin/env python3
"""Generate the near-side launch and building-type reports for the L1 loop."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
import math
import os
from pathlib import Path
import sys

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import beam_safety as beam
from lunar_trade.l1_industry import (
    BUILDINGS, FABS, GOODS, IndustryAssumptions, best_plan, blockade, build_items, buildings,
    earth_built_rival_mw, packets, payload_fraction, tug_service,
)
from lunar_trade.lifecycle import LifecycleAssumptions, screen_end_to_end_architectures
from lunar_trade.l1_launch import find_transfers, stray_fates, trim_dv_m_s
from lunar_trade.network import search_architectures, select_network_representatives
from lunar_trade.network_models import NetworkScenario
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file

RESULTS = REPO_ROOT / "results"
FLIGHTS = ((2.335, "east"), (2.340, "east"), (2.345, "east"), (2.350, "east"),
           (2.340, "west"), (2.350, "west"))
MACHINE_FAB_YEAR, COMPUTE_FAB_YEAR = 10.0, 15.0
CUT_YEAR = 20.0
TETHER_CASE = "circular_150_incl0"
LABELS = {
    "mine": "Mine", "refinery": "Refinery", "parts_shop": "Parts shop",
    "solar_works": "Solar works", "robot_yard": "Robot yard",
    "machine_fab": "Machine-chip fab", "compute_fab": "Compute-chip fab",
}
LENS_M = 1.0
EARTH_RANGE_M = 319.9e6       # L1 to Earth's near surface at mean distance
GEO_RANGE_M = 284.2e6
MOON_RANGE_M = 56.28e6


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: (f"{v:.7g}" if isinstance(v, float) else v) for k, v in r.items()}
                         for r in rows)


def _tether_gain(hop_dv_m_s: float) -> float:
    """Cargo per EMLEO, tether over reusable lander, both with lunar oxygen at LEO."""
    scenario = NetworkScenario()
    network = select_network_representatives(search_architectures(scenario))["network_constrained_compromise"]
    rows = {r.architecture: r.annual_earth_origin_mass_to_leo_t
            for r in screen_end_to_end_architectures(network, scenario, 500.0, replace(
                LifecycleAssumptions(), tether_residual_descent_dv_m_s=hop_dv_m_s))}
    return rows["reusable lander + lunar LOX at LEO"] / rows["lunar tether + lunar LOX at LEO"]


def _transfers(job):
    return find_transfers(*job)


def _case(job) -> dict:
    group, label, a = job
    plan = best_plan(a)
    rival = sum(earth_built_rival_mw(a)[1:]) * 0.5
    row = {"group": group, "case": label, "feasible": plan.feasible}
    if not plan.feasible:
        return {**row, **dict.fromkeys(CASE_FIELDS, 0.0), "survives_import_cut_at_20": False}
    dark = best_plan(replace(a, laser_cap_mw=0.0))
    cut = blockade(a, plan, cut_year=CUT_YEAR)
    launched = packets(a, plan)
    bills = build_items(a)
    late = [t for t in range(len(launched)) if t * plan.step_years >= 25.0]
    machine = sum(plan.surface_imports["machine_chips"]) + sum(plan.l1_imports["machine_chips"])
    compute = sum(plan.surface_imports["compute_chips"]) + sum(plan.l1_imports["compute_chips"])
    return {
        **row,
        "compute_gw_years": plan.compute_mw_years / 1e3,
        "loop_over_rival": plan.compute_mw_years / rival,
        "compute_year_30_gw": plan.compute_mw / 1e3,
        "gain_from_beam": plan.compute_mw_years / dark.compute_mw_years - 1.0,
        "driver_year": plan.driver_year,
        "machine_fab_year_30_t": plan.stocks["machine_fab"][-1],
        "compute_fab_year_30_t": plan.stocks["compute_fab"][-1],
        "l1_yard_year_30_t": plan.stocks["l1_yard"][-1],
        "tugs_year_30_t": plan.stocks["tugs"][-1],
        "peak_laser_gw": max(plan.stocks["beam_sats"]) * a.laser_efficiency / 1e3,
        "machine_chip_imports_t": machine,
        "compute_chip_imports_t": compute,
        "compute_chips_landed_t": sum(plan.surface_imports["compute_chips"]),
        "other_imports_t": sum(sum(v) for d in (plan.surface_imports, plan.l1_imports)
                               for g, v in d.items() if not g.endswith("chips")),
        "tug_caught_share": sum(map(sum, plan.tug_caught.values()))
        / (sum(map(sum, plan.tug_caught.values())) + sum(map(sum, plan.self_stopped.values()))),
        "launched_t_per_year_late": sum(launched[t] for t in late) / (len(late) * plan.step_years),
        "missed_t_per_year_late": a.miss_rate * sum(launched[t] for t in late) / (len(late) * plan.step_years),
        "compute_at_cut_gw": plan.stocks["compute"][round(CUT_YEAR / plan.step_years)] / 1e3,
        "compute_10y_after_cut_gw": cut.compute_mw / 1e3,
        "survives_import_cut_at_20": cut.feasible,
        "satellite_chip_share_of_mass": bills["compute"][1]["compute_chips"] / a.compute_t_per_mw,
    }


CASE_FIELDS = (
    "compute_gw_years", "loop_over_rival", "compute_year_30_gw", "gain_from_beam", "driver_year",
    "machine_fab_year_30_t", "compute_fab_year_30_t", "l1_yard_year_30_t", "tugs_year_30_t",
    "peak_laser_gw", "machine_chip_imports_t", "compute_chip_imports_t", "compute_chips_landed_t",
    "other_imports_t", "tug_caught_share", "launched_t_per_year_late", "missed_t_per_year_late",
    "compute_at_cut_gw", "compute_10y_after_cut_gw", "survives_import_cut_at_20",
    "satellite_chip_share_of_mass",
)


def _colour(gas: str) -> dict:
    """Best-blocked colour in a gas's band, and what still gets through."""
    lines = beam.load_lines(gas)
    _, low, high, _, _ = beam.GASES[gas]
    wide = np.arange(low + 25.0, high - 25.0, 0.1 if gas == "co2" else 0.02)
    # Dry air is the hard case for water vapor.
    options = {"water_column_mm": 1.0, "layers": 40}
    depth = beam.optical_depth(gas, lines, wide, **options)
    centre = wide[int(np.argmax(depth))]
    if gas == "co2":
        slot = beam.safe_slot(wide, depth)
        aim = 0.5 * (slot.low + slot.high)       # middle of the band, not its deepest line
        slot = beam.SafeSlot(aim, slot.low, slot.high)
    else:
        near = np.arange(centre - 1.0, centre + 1.0, 0.002)
        slot = beam.safe_slot(near, beam.optical_depth(gas, lines, near, **options))
    at = np.array([slot.wavenumber])
    row = {"gas": gas, "wavelength_um": slot.wavelength_um, "wavenumber_per_cm": slot.wavenumber,
           "tolerance_nm": slot.tolerance_nm,
           "earth_doppler_nm": beam.doppler_shift_per_cm(slot.wavenumber, 0.6)
           / slot.wavenumber * slot.wavelength_um * 1e3,
           "share_of_band_blocked": float(np.mean(depth >= math.log(1e6)))}
    for height in (0, 12, 20, 40):
        row[f"optical_depth_from_{height}_km"] = float(
            beam.optical_depth(gas, lines, at, from_km=float(height), **options)[0])
    row["moon_spot_m"] = beam.spot_m(slot.wavelength_um * 1e-6, MOON_RANGE_M, LENS_M)
    return row


def main() -> None:
    a = IndustryAssumptions()
    machine = replace(a, machine_fab_year=MACHINE_FAB_YEAR)
    both = replace(machine, compute_fab_year=COMPUTE_FAB_YEAR)
    jobs = [("reference", "no fab", a), ("reference", "machine-chip fab from year 10", machine),
            ("reference", "both fabs, from years 10 and 15", both)]
    jobs += [("machine fab output (t/t-y)", f"{x:g}", replace(machine, machine_fab_output_t_per_t_year=x))
             for x in (0.02, 0.05, 0.2)]
    jobs += [("compute fab output (t/t-y)", f"{x:g}", replace(both, compute_fab_output_t_per_t_year=x))
             for x in (0.01, 0.06, 0.1)]
    jobs += [("packet miss rate", f"{x:g}", replace(a, miss_rate=x)) for x in (0.0, 1e-2, 1e-1)]
    jobs += [("tugs", "chase only, packets stop themselves", replace(a, tugs_catch_packets=False)),
             ("tugs", "twice as heavy", replace(a, tug_t_per_mw=40.0))]
    jobs += [("laser cap (GW of light)", f"{x:g}", replace(both, laser_cap_mw=x * 1e3)) for x in (0.0, 0.3, 4.0)]
    jobs += [("L1 yard protection", f"{x:g}x robot-yard mass", replace(a, yard_protection_multiple=x)) for x in (1, 5)]
    jobs += [("machine slowdown", f"{x:g}", replace(a, slowdown=x)) for x in (1, 5, 10, 25)]
    jobs += [("robot slowdown", f"{x:g}", replace(a, robot_slowdown=x)) for x in (10, 30)]
    jobs += [("satellite chip share", f"{x:.0%}", replace(a, compute_chip_share=x)) for x in (0.02, 0.1, 0.3, 0.5)]
    jobs += [("machine chip share", f"x{x:g}", replace(a, chip_multiplier=x)) for x in (2, 4)]
    with (RESULTS / "nearside_tether_orbits.csv").open(encoding="utf-8") as stream:
        orbits = list(csv.DictReader(stream))
    best_orbit = next(r for r in orbits if r["case_id"] == TETHER_CASE)
    gain = _tether_gain(float(best_orbit["adjusted_hop_dv_p50_m_s"]))
    jobs += [("tether", f"{gain - 1:.0%} more cargo landed per EMLEO",
              replace(a, emleo_per_surface_t=a.emleo_per_surface_t / gain))]
    for gas in beam.GASES:      # fetch once, before the workers start
        beam.load_lines(gas)
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        flights = pool.map(_transfers, FLIGHTS)
        colours = pool.map(_colour, beam.GASES)
        cases = list(pool.map(_case, jobs))
        transfers = [t for group in flights for t in group]
        colours = {row["gas"]: row for row in colours}

    launch_rows = []
    for t in transfers:
        long = t.flight_days > 4.0
        trim = trim_dv_m_s(t, correction_hours=(6.0, 48.0, 120.0) if long else (6.0, 18.0),
                           speed_sigma_m_s=0.1, position_sigma_km=0.01, angle_sigma_mrad=0.1,
                           navigation_sigma_m_s=0.01)
        launch_rows.append({**asdict(t), "near_side": t.near_side,
                            "l1_elevation_deg": t.l1_elevation_deg, **trim})
    chosen = min((r for r in launch_rows if r["near_side"] and r["direction"] == "east"
                  and r["launch_speed_km_s"] == 2.340), key=lambda r: abs(r["miss_km_per_m_s"]))
    aimed = next(t for t in transfers if t.site_longitude_deg == chosen["site_longitude_deg"])
    fate = stray_fates(aimed)
    direct = next(r for r in launch_rows if r["lunar_flybys"] == 0 and r["direction"] == "east"
                  and r["launch_speed_km_s"] == 2.340)
    base, mid, full = cases[:3]
    rich = [r for r in cases if r["group"].startswith("compute fab")][-1]
    oxygen, carbon, water = (colours[g] for g in ("o2", "co2", "h2o"))
    wave = oxygen["wavelength_um"] * 1e-6
    cap_w = a.laser_cap_mw * 1e6

    def suns(range_m: float, *, watts: float = cap_w, lens: float = LENS_M, linked: int = 1) -> float:
        return beam.suns(watts, wave, range_m, lens, linked_lenses=linked)

    safety = [
        {"case": label, "suns_at_moon": suns(MOON_RANGE_M, **k), "suns_at_geostationary": suns(GEO_RANGE_M, **k),
         "suns_above_earths_air": suns(EARTH_RANGE_M, **k)}
        for label, k in (("at the cap: 1 GW, unlinked 1 m lenses, one target", {}),
                         ("cheat: 1 GW, 100 linked 1 m lenses", {"linked": 100}),
                         ("cheat: 1 GW, one 10 m lens", {"lens": 10.0}))]
    tug = tug_service(a)
    # Range where a 1 MW beam gives a tug's panels no more electricity than sunlight does.
    edge = 1e6 * 0.50 / (0.30 * beam.SUNLIGHT_W_M2)
    tug_laser_km = math.sqrt(edge * 4 / math.pi) * LENS_M / (2.44 * wave) / 1e3

    plan = best_plan(both)
    history = [{"year": i * plan.step_years, **{n: v[i] for n, v in plan.stocks.items()}}
               for i in range(0, len(plan.stocks["mine"]), round(1 / plan.step_years))]
    catalog = buildings(a)

    def sun(value: float) -> str:
        return f"{value:,.1f}" if value < 100 else f"{value:,.0f}"

    def yes(row: dict) -> str:
        return "yes" if row["survives_import_cut_at_20"] else "no"

    out = [
        "# Near-side lunar industry by building type",
        "",
        "A near-side site mines, refines and makes parts. A mass driver sends them to Earth-Moon L1, where a protected yard assembles satellites. Chips for satellites ship from Earth straight to L1. A linear program chooses what to build, run and import every half-year, to deliver the most compute over 30 years. **It has perfect foresight and most plant sizes come from one 2013 design study, so read results as upper bounds, not forecasts.**",
        "",
        "**Superseded for the early years.** This plan starts with 5,000 t already on the Moon and lunar oxygen flowing, so its verdict on the tether is wrong for a bootstrap. Use [bootstrap_sequence.md](bootstrap_sequence.md) for that. The oxygen laser colour below also needs replacing: no high-power laser has been shown to hold it.",
        "",
        "## Result",
        "",
        f"- **Two kinds of chip, two kinds of independence.** If Earth supply stops at year {CUT_YEAR:.0f}, industry with no fab cannot maintain itself. With a machine-chip fab it can, but compute falls from {mid['compute_at_cut_gw']:.0f} to {mid['compute_10y_after_cut_gw']:.0f} GW in ten years as satellites wear out.",
        f"- **A compute-chip fab pays only if it is productive.** At the authored {both.compute_fab_output_t_per_t_year:g} t of chips per tonne of plant a year, the plan barely builds one ({full['compute_fab_year_30_t']:,.0f} t). At {rich['case']} it reaches {rich['compute_year_30_gw']:.0f} GW at year 30 and still has {rich['compute_10y_after_cut_gw']:.0f} GW ten years after the cutoff. No source was found for either fab's mass.",
        f"- **Oxygen in the air can make the laser harmless at the ground.** At {oxygen['wavelength_um']:.4f} microns it is blocked at every altitude aircraft use. The colour must hold to {oxygen['tolerance_nm']:.3f} nm. The carbon-dioxide band near {carbon['wavelength_um']:.2f} microns allows about {carbon['tolerance_nm']:.0f} nm, but makes a wider spot and needs unusual cells.",
        f"- **Packets must almost never miss.** At a miss rate of 1 in 1,000 the plan loses {base['missed_t_per_year_late']:.0f} t of packets a year by year 25 to 30. Output barely changes, so the limit is safety, not production: {fate['hits_moon']:.0%} of packets that die at launch hit the Moon within a year. {fate['crosses_geostationary_distance']:.0%} came within geostationary distance of Earth.",
        f"- **Beamed night power** changes compute delivered by {base['gain_from_beam']:+.0%} with no fab and {full['gain_from_beam']:+.0%} with both.",
        "",
        "## What changes the answer", "",
        "| Changed | Value | Compute delivered (GW-years) | Year 30 (GW) | Against Earth-built rival | Gain from beam | Industry survives import cutoff | Compute at cutoff, and 10 years on (GW) |",
        "|---|---|---:|---:|---:|---:|---|---:|",
    ]
    out += [
        f"| {r['group']} | {r['case']} | {r['compute_gw_years']:.0f} | {r['compute_year_30_gw']:.1f} | {r['loop_over_rival']:.1f}x | {r['gain_from_beam']:+.0%} | {yes(r)} | {r['compute_at_cut_gw']:.1f}, {format(r['compute_10y_after_cut_gw'], '.1f') if r['survives_import_cut_at_20'] else '-'} |"
        if r["feasible"] else f"| {r['group']} | {r['case']} | no feasible plan | | | | | |"
        for r in cases
    ]
    out += [
        "",
        f"The rival spends the same Earth-launched mass on finished satellites in low Earth orbit. `Survives` tests the plan that delivers most compute; a `no` with a fab allowed can mean building one did not pay. Laser caps are tested on the plan with both fabs.",
        "",
        "## Where chips go",
        "",
        "| Over 30 years, after the seed | No fab | Machine-chip fab | Both fabs |",
        "|---|---:|---:|---:|",
    ]
    for label, key in (("Compute chips from Earth (t)", "compute_chip_imports_t"),
                       ("of which landed on the Moon (t)", "compute_chips_landed_t"),
                       ("Machine chips and precision parts from Earth (t)", "machine_chip_imports_t"),
                       ("Other goods from Earth (t)", "other_imports_t"),
                       ("Machine-chip fab at year 30 (t)", "machine_fab_year_30_t"),
                       ("Compute-chip fab at year 30 (t)", "compute_fab_year_30_t"),
                       ("L1 yard at year 30 (t)", "l1_yard_year_30_t"),
                       ("Tugs at year 30 (t)", "tugs_year_30_t"),
                       ("Peak laser light (GW)", "peak_laser_gw"),
                       ("Packets launched, years 25-30 (t/y)", "launched_t_per_year_late")):
        out.append(f"| {label} | " + " | ".join(
            f"{r[key]:,.1f}" if "GW" in label else f"{r[key]:,.0f}" for r in (base, mid, full)) + " |")
    out += [
        "",
        "## Laser rules",
        "",
        "Clear-air absorption straight down, line by line from HITRAN. Optical depth 14 means about a millionth gets through; every extra 2.3 is another factor of ten. Water uses very dry air (1 mm).",
        "",
        "| Blocked by | Wavelength (microns) | Depth to ground | To 12 km | To 20 km | To 40 km | Allowed colour error (nm) | Share of band blocked | Spot on Moon, 1 m lens (m) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, r in (("Oxygen", oxygen), ("Carbon dioxide", carbon), ("Water vapor", water)):
        out.append(f"| {label} | {r['wavelength_um']:.4f} | " + " | ".join(
            f"{r[f'optical_depth_from_{h}_km']:,.3g}" if r[f"optical_depth_from_{h}_km"] < 1000 else f"{r[f'optical_depth_from_{h}_km']:,.0f}"
            for h in (0, 12, 20, 40)) + f" | {r['tolerance_nm']:.3f} | {r['share_of_band_blocked']:.0%} | {r['moon_spot_m']:.0f} |")
    out += [
        "",
        f"Motion between L1 and a point on Earth (up to about 0.6 km/s allowed here) shifts the oxygen colour by {oxygen['earth_doppler_nm']:.4f} nm, inside the allowed error but using part of it.",
        "",
        "Air protects nothing above it. Average brightness in the beam, in multiples of sunlight, at the oxygen wavelength:",
        "",
        "| Laser station | At the Moon | Geostationary orbit | Above Earth's air |",
        "|---|---:|---:|---:|",
    ]
    out += [f"| {r['case']} | {sun(r['suns_at_moon'])} | {sun(r['suns_at_geostationary'])} | {sun(r['suns_above_earths_air'])} |"
            for r in safety]
    out += [
        "",
        "| Rule | Setting | Check |",
        "|---|---|---|",
        f"| Colour | {oxygen['wavelength_um']:.4f} microns, held to {oxygen['tolerance_nm']:.3f} nm | Any ground telescope that sees the beam has caught a violation |",
        f"| Lens | {LENS_M:g} m at most | Radar or camera satellite nearby |",
        f"| Light leaving L1 | {a.laser_cap_mw / 1e3:g} GW at most | Radiator heat, solar panel area |",
        "| Linking lenses | Not allowed | In-beam sensors during tests; radar cannot see this |",
        "",
        "## Tugs and lost packets",
        "",
        f"- **Sunlight, not lasers, should power the tugs.** Under the 1 m lens rule, a 1 MW beam gives a tug's panels less power than sunlight beyond about {tug_laser_km:,.0f} km. A tug covers about {tug.reach_km:,.0f} km while matching speed with a packet, so a beam helps only by spending megawatts on a tug that needs {1e3 * a.tug_mass_per_packet_mass / a.tug_t_per_mw:.0f} kW.",
        f"- A tug as heavy as its packet takes {tug.cycle_days:.1f} days per catch and burns {tug.propellant_t_per_t:.1%} of the packet's mass in lunar oxygen. Packets that stop themselves deliver {payload_fraction(a, caught=False):.0%} of launched mass; caught ones {payload_fraction(a, caught=True):.0%}. The best no-fab plan catches {base['tug_caught_share']:.0%} by tug.",
        f"- Every missed packet is charged {a.chase_multiple:g} normal catches of tug time, and its cargo is lost.",
        "",
        "Fate over one year of 200 packets that die at launch, with no steering or arrival burn (planar, no Sun):",
        "",
        "| Outcome | Share |",
        "|---|---:|",
        f"| Hits the Moon | {fate['hits_moon']:.0%} |",
        f"| Leaves Earth-Moon space | {fate['leaves_earth_moon_space']:.0%} |",
        f"| Still loose after a year | {fate['still_loose']:.0%} |",
        f"| Passes within 1,000 km of L1 at least once | {fate['passes_within_1000_km_of_l1']:.0%} |",
        f"| Comes within geostationary distance of Earth | {fate['crosses_geostationary_distance']:.0%} |",
        "",
        "## Launch site",
        "",
        f"The site is about {abs(chosen['site_longitude_deg']):.0f} degrees west on the equator, in Oceanus Procellarum. A flat track there reaches L1 in {chosen['flight_days']:.1f} days after one distant lunar flyby. The quick {direct['flight_days']:.1f}-day shot needs a far-side track near {abs(direct['site_longitude_deg']):.0f} degrees west. Speeds are relative to the ground; L1 stays fixed over the site, so a window is always open in this model.",
        "",
        "| Track | Speed (km/s) | Site longitude | Days | Lunar flybys | Lowest flyby (km) | Arrival speed (m/s) | L1 elevation | Unsteered miss (km per m/s) | Steering p95 (m/s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    out += [
        f"| {r['direction']} | {r['launch_speed_km_s']:.3f} | {abs(r['site_longitude_deg']):.1f} {'E' if r['site_longitude_deg'] > 0 else 'W'}{'' if r['near_side'] else ' (far side)'} | {r['flight_days']:.1f} | {r['lunar_flybys']} | {'none' if math.isinf(r['lowest_flyby_km']) else format(r['lowest_flyby_km'], ',.0f')} | {r['arrival_speed_m_s']:.0f} | {r['l1_elevation_deg']:.0f} deg | {abs(r['miss_km_per_m_s']):,.0f} | {r['trim_p95_m_s']:.1f} |"
        for r in launch_rows
    ]
    out += [
        "",
        f"Near-side packets must steer: a 1 m/s launch error grows to hundreds or thousands of kilometres. Tracked from launch and trimmed three times, steering costs about {chosen['trim_p95_m_s']:.1f} m/s for launch errors of 0.1 m/s, 0.1 mrad and 10 m.",
        "",
        "## Building types",
        "",
        "| Building | Makes | Output (t per t of building a year) | Electricity (kWh/kg) | Machine-chip share |",
        "|---|---|---:|---:|---:|",
    ]
    makes = {"mine": "regolith feed", "refinery": "metals, silicon, oxygen", "parts_shop": "structures, machine parts",
             "solar_works": "solar panels", "robot_yard": "assembled machines",
             "machine_fab": "simple chips, motors, sensors", "compute_fab": "satellite processors"}
    out += [f"| {LABELS[n]} | {makes[n]} | {b.output_t_per_t_year:.3g} | {b.kwh_per_kg:,g} | {b.chip_share:.0%} |"
            for n, b in catalog.items()]
    out += [
        f"| L1 yard | assembled satellites | {catalog['robot_yard'].output_t_per_t_year / a.yard_protection_multiple:.3g} | own panels | {catalog['robot_yard'].chip_share:.0%} |",
        "",
        f"The first five come from Metzger et al.'s asset table, slowed {a.slowdown:g} times for crude lunar-made plant. The L1 yard is a robot yard made {a.yard_protection_multiple:g} times heavier for shielding, tracking radar and a small debris laser. The solar field is {a.surface_solar_t_per_mw:g} t/MW and the mass driver {a.driver_mass_t:,.0f} t.",
        "",
        "Tonnes of each building, with both fabs allowed:",
        "",
        "| Year | " + " | ".join([*(LABELS[n] for n in BUILDINGS), "L1 yard", "Tugs", "Solar (MW)", "Beam (MW)", "Compute (GW)"]) + " |",
        "|---:|" + "---:|" * (len(BUILDINGS) + 5),
    ]
    out += [
        f"| {r['year']:.0f} | " + " | ".join(f"{r[n]:,.0f}" for n in (*BUILDINGS, "l1_yard", "tugs", "solar_field", "beam_sats"))
        + f" | {r['compute'] / 1e3:.1f} |" for r in history if r["year"] in (0, 1, 2, 3, 5, 10, 15, 20, 25, 30)
    ]
    tether = cases[-1]
    out += ["", "## Tether", "",
            "Hubs flown for four months without maintenance, passing over 50 degrees west. `Fixed arm` never needs retracting; `adjusted arm` changes length and spin for each pass.",
            "",
            "| Orbit | Start (km) | Inclination | Altitude over 4 months (km) | Hits Moon | Passes per day | Fixed arm (km) | Tip load (m/s2) | Fixed-arm hop, median / p95 (m/s) | Adjusted-arm hop, median / p95 (m/s) |",
            "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|"]
    for r in orbits:
        def num(key, places=0):
            return f"{float(r[key]):.{places}f}" if r[key] else "-"
        out.append(
            f"| {r['case_id']} | {r['perilune_km']} x {r['apolune_km']} | {r['inclination_deg']} | {max(0.0, float(r['minimum_hub_altitude_km'])):.0f}-{num('maximum_hub_altitude_km')} | {'day ' + num('impact_day') if r['impact_day'] else 'no'} | {num('passes_per_day', 1)} | {num('always_clear_arm_km')} | {num('tip_acceleration_m_s2')} | {num('hop_dv_p50_m_s')} / {num('hop_dv_p95_m_s')} | {num('adjusted_hop_dv_p50_m_s')} / {num('adjusted_hop_dv_p95_m_s')} |")
    out += [
        "",
        f"The tether matters less now that satellite chips skip the Moon. It lands {gain - 1:.0%} more cargo per tonne of EMLEO, which moves compute delivered from {base['compute_gw_years']:.0f} to {tether['compute_gw_years']:.0f} GW-years.",
        "",
        "## Open gates",
        "",
        "- The launch screen is planar and circular with a smooth Moon. The Sun, the Moon's eccentric orbit, terrain and a rail survey near 50 degrees west are not checked.",
        "- No high-power laser was found that is shown to hold the oxygen colour. Laser and receiver efficiency are carried over from the earlier 1.07 micron case.",
        "- The absorption model is clear air, straight down. It leaves out scattering and very high-altitude heating, and uses one pressure-shift value per line.",
        "- Tugs ignore gravity and waiting time, and oxygen thrusters at 15 km/s exhaust speed are not flight-proven.",
        "- Miss rate, chase effort and L1 yard protection are authored. The stray-packet trace omits the Sun, covers one failure type, and 200 samples cannot rule out rare Earth approaches.",
        "- One study supplies five building types. It calls its own printing rate a high estimate, and it is a paper design.",
        "- Fab plant mass, energy and their own chip needs are authored. `Machine chips` still lumps electronics, motors, optics and rare chemicals.",
        "- The plan knows the future and splits buildings into fractions. Goods cannot be stockpiled, and buildings work half a year after they are built.",
        f"- Delivery to L1 is charged {a.emleo_per_l1_t:g} t of EMLEO per tonne, from the lifecycle row that lands cargo for {a.emleo_per_surface_t:g}, stopped before its lander. No separate L1 transfer was solved.",
        "- The average-industry model in [l1_loop.md](l1_loop.md) is kept as a cross-check, not updated; it still uses 1.07 microns.",
        "",
        "## Stopping rules",
        "",
        "- Do not claim lunar independence without a plant-mass estimate for both fabs.",
        "- Fall back from oxygen to the carbon-dioxide band if no laser can be shown to hold the colour, with an automatic cutoff.",
        "- Do not launch at scale until stray packets are shown, with the Sun included, to stay clear of Earth orbit, the Moon base and L1.",
        "- Drop the near-side track if a full-ephemeris solution near 50 degrees west needs more than 700 m/s in total, or if no 11 km alignment exists there.",
        "- Treat the tether as an import upgrade only.",
        "",
        "Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-industry`, which downloads HITRAN lines once; the tether orbits need `make reproduce-nearside-tether` first.",
    ]
    report = RESULTS / "l1_industry.md"
    report.write_text("\n".join(out) + "\n", encoding="utf-8")
    tables = {"l1_industry_cases.csv": cases, "l1_industry_history.csv": history,
              "l1_launch_transfers.csv": launch_rows, "l1_beam_wavelengths.csv": list(colours.values()),
              "l1_beam_brightness.csv": safety}
    for name, rows in tables.items():
        _write(RESULTS / name, rows)
    (RESULTS / "l1_industry_manifest.json").write_text(json.dumps({
        "model": "near-side building-type growth plan, flat-track L1 launch and laser safety screens",
        "assumptions": {k: (str(v) if v == math.inf else v) for k, v in asdict(a).items()},
        "fab_years": dict(zip(FABS, (MACHINE_FAB_YEAR, COMPUTE_FAB_YEAR))),
        "import_cut_year": CUT_YEAR, "stray_packets": fate, "goods": GOODS,
        "hitran_sha256": {g: sha256_file(REPO_ROOT / "data" / "hitran" / f"{g}.par") for g in beam.GASES},
        "artifacts": {f"results/{n}": sha256_file(RESULTS / n) for n in ("l1_industry.md", *tables)},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(report.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
