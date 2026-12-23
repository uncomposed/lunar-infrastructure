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

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade.l1_industry import (
    BUILDINGS, GOODS, IndustryAssumptions, best_plan, blockade, build_items, buildings,
    earth_built_rival_mw, payload_fraction,
)
from lunar_trade.lifecycle import LifecycleAssumptions, screen_end_to_end_architectures
from lunar_trade.l1_launch import find_transfers, trim_dv_m_s
from lunar_trade.network import search_architectures, select_network_representatives
from lunar_trade.network_models import NetworkScenario
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file

RESULTS = REPO_ROOT / "results"
FLIGHTS = ((2.335, "east"), (2.340, "east"), (2.345, "east"), (2.350, "east"),
           (2.340, "west"), (2.350, "west"))
FAB_YEAR = 10.0
CUT_YEAR = 20.0
TETHER_CASE = "circular_150_incl0"
LABELS = {
    "mine": "Mine", "refinery": "Refinery", "parts_shop": "Parts shop",
    "solar_works": "Solar works", "robot_yard": "Robot yard", "chip_fab": "Chip fab",
}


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
    final = {n: v[-1] for n, v in plan.stocks.items()} if plan.feasible else {}
    fab = math.isfinite(a.fab_available_year)
    cut = blockade(a, plan, cut_year=CUT_YEAR) if plan.feasible else None
    idle = best_plan(replace(a, beam_available=False))
    rival = earth_built_rival_mw(a)[-1]
    years = sum(earth_built_rival_mw(a)[1:]) * 0.5
    before = plan.stocks["compute"][round(CUT_YEAR / plan.step_years)] if plan.feasible else 0.0
    return {
        "group": group, "case": label, "feasible": plan.feasible,
        "compute_gw_years": plan.compute_mw_years / 1e3,
        "earth_built_rival_gw_years": years / 1e3,
        "compute_year_30_gw": plan.compute_mw / 1e3, "earth_built_rival_gw": rival / 1e3,
        "loop_over_rival": plan.compute_mw_years / years,
        "gain_from_beam": plan.compute_mw_years / idle.compute_mw_years - 1.0 if idle.feasible else math.nan,
        "driver_year": plan.driver_year,
        "industry_year_30_t": sum(final.get(n, 0.0) for n in BUILDINGS),
        "chip_fab_year_30_t": final.get("chip_fab", 0.0),
        "beam_year_30_mw": final.get("beam_sats", 0.0),
        "fab_allowed": fab,
        "survives_import_cut_at_20": bool(cut and cut.feasible),
        "compute_at_cut_gw": before / 1e3,
        "compute_10y_after_cut_gw": cut.compute_mw / 1e3 if cut else 0.0,
    }


def main() -> None:
    a = IndustryAssumptions()
    fab = replace(a, fab_available_year=FAB_YEAR)
    jobs = [("reference", "no chip fab", a), ("reference", "chip fab from year 10", fab)]
    jobs += [("fab output (t/t-y)", f"{x:g}", replace(fab, fab_output_t_per_t_year=x))
             for x in (0.01, 0.02, 0.03, 0.05, 0.1, 0.2)]
    jobs += [("machine slowdown", f"{x:g}", replace(a, slowdown=x)) for x in (1, 5, 10, 25, 50)]
    jobs += [("robot slowdown", f"{x:g}", replace(a, robot_slowdown=x)) for x in (3, 10, 30, 100)]
    jobs += [("satellite vitamins", f"{x:.0%}", replace(a, compute_vitamin_share=x))
             for x in (0.02, 0.1, 0.3, 0.5)]
    jobs += [("building vitamins", f"x{x:g}", replace(a, vitamin_multiplier=x)) for x in (2, 4)]
    jobs += [("refining energy (kWh/kg)", f"{x:g}", replace(a, refined_kwh_per_kg=x)) for x in (50, 100)]
    jobs += [("beam satellite (t/MW)", f"{x:g}", replace(a, beam_t_per_mw=x, beam_panel_t_per_mw=x / 2))
             for x in (10, 40)]
    jobs += [("seed (t)", f"{x:,}", replace(a, seed_t=x)) for x in (500, 1_000, 20_000)]
    jobs += [("L1 arrival burn (m/s)", f"{x:g}", replace(a, l1_insertion_and_correction_dv_m_s=x))
             for x in (100, 700)]
    with (RESULTS / "nearside_tether_orbits.csv").open(encoding="utf-8") as stream:
        orbits = list(csv.DictReader(stream))
    best_orbit = next(r for r in orbits if r["case_id"] == TETHER_CASE)
    hops = {"assumed": LifecycleAssumptions().tether_residual_descent_dv_m_s,
            "adjusted arm": float(best_orbit["adjusted_hop_dv_p50_m_s"]),
            "fixed arm": float(best_orbit["hop_dv_p50_m_s"])}
    gains = {k: _tether_gain(v) for k, v in hops.items()}
    jobs += [("tether hop (m/s)", f"{hops[k]:.0f}, {k}",
              replace(a, earth_imports_t_per_year=a.earth_imports_t_per_year * g,
                      emleo_per_import_t=a.emleo_per_import_t / g)) for k, g in gains.items()]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        flights = pool.map(_transfers, FLIGHTS)
        cases = list(pool.map(_case, jobs))
        transfers = [t for group in flights for t in group]

    launch_rows = []
    for t in transfers:
        long = t.flight_days > 4.0
        trim = trim_dv_m_s(t, correction_hours=(6.0, 48.0, 120.0) if long else (6.0, 18.0),
                           speed_sigma_m_s=0.1, position_sigma_km=0.01, angle_sigma_mrad=0.1,
                           navigation_sigma_m_s=0.01)
        launch_rows.append({**asdict(t), "near_side": t.near_side,
                            "l1_elevation_deg": t.l1_elevation_deg, **trim})
    # One near-side family is flat in longitude and never comes close to the Moon again.
    chosen = min((r for r in launch_rows if r["near_side"] and r["direction"] == "east"
                  and r["launch_speed_km_s"] == 2.340), key=lambda r: abs(r["miss_km_per_m_s"]))
    direct = next(r for r in launch_rows if r["lunar_flybys"] == 0 and r["direction"] == "east"
                  and r["launch_speed_km_s"] == 2.340)

    plans = {"no chip fab": best_plan(a), "chip fab": best_plan(fab)}
    history = []
    for label, plan in plans.items():
        for i in range(0, len(plan.stocks["mine"]), round(1 / plan.step_years)):
            history.append({"plan": label, "year": i * plan.step_years,
                            **{n: v[i] for n, v in plan.stocks.items()}})
    base = cases[0]
    withfab = cases[1]
    slow = next(r for r in cases if r["group"] == "machine slowdown" and r["case"] == "10")
    robots = next(r for r in cases if r["group"] == "robot slowdown" and r["case"] == "30")
    seed = {n: plans["no chip fab"].stocks[n][0] for n in (*BUILDINGS, "solar_field")}
    catalog, items = buildings(a), build_items(a)
    imports = {g: sum(v) for g, v in plans["no chip fab"].imports.items()}
    peak = max((plans["no chip fab"].built["compute"][i] * a.compute_t_per_mw
                + plans["no chip fab"].built["beam_sats"][i] * a.beam_t_per_mw)
               for i in range(len(plans["no chip fab"].built["compute"]))) / 0.5 / payload_fraction(a)

    out = [
        "# Near-side lunar industry by building type",
        "",
        "One near-side site mines, refines, builds and launches compute satellites to Earth-Moon L1. A linear program chooses what to build, run and import every half-year, to deliver the most compute over 30 years. **It has perfect foresight and most plant sizes come from one 2013 design study, so read results as upper bounds, not forecasts.**",
        "",
        "## Result",
        "",
        f"- **The chip fab decides independence.** Without one, the plan reaches {base['compute_year_30_gw']:.1f} GW by year 30 and stalls on imported electronics and precision parts. If Earth imports stop at year {CUT_YEAR:.0f}, it cannot even replace its worn-out buildings.",
        f"- **With a fab from year {FAB_YEAR:.0f}, it survives that cutoff** ({withfab['compute_at_cut_gw']:.0f} GW at the cutoff, {withfab['compute_10y_after_cut_gw']:.0f} GW ten years later), *if* the fab makes {fab.fab_output_t_per_t_year:g} t of parts per tonne of plant a year. That number is authored; no source was found for fab plant mass.",
        f"- **The site moves to about {abs(chosen['site_longitude_deg']):.0f} degrees west on the equator (Oceanus Procellarum).** A flat track there reaches L1 in {chosen['flight_days']:.1f} days after one distant lunar flyby. The quick {direct['flight_days']:.1f}-day shot needs a far-side track near {abs(direct['site_longitude_deg']):.0f} degrees west.",
        f"- **Beamed night power is worth a little:** {base['gain_from_beam']:+.0%} compute without a fab, {withfab['gain_from_beam']:+.0%} with one. It roughly doubles output if all machines run ten times slower than Metzger's, or if robots alone run a further thirty times slower than the reference ({slow['gain_from_beam']:+.0%} and {robots['gain_from_beam']:+.0%}), because then machinery is too scarce to idle.",
        "",
        "## Launch site",
        "",
        "Every flat, equatorial, single-site shot found that arrives at L1. Speeds are relative to the ground; L1 stays fixed over the site, so a window is always open in this model.",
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
        f"Near-side packets must steer: a 1 m/s launch error grows to hundreds or thousands of kilometres. Tracked from launch and trimmed three times, the steering costs about {chosen['trim_p95_m_s']:.1f} m/s for launch errors of 0.1 m/s, 0.1 mrad and 10 m. The arrival burn dominates; the plan budgets {a.l1_insertion_and_correction_dv_m_s:.0f} m/s in total.",
        "",
        "## Building types",
        "",
        "| Building | Makes | Output (t per t of building a year) | Electricity (kWh/kg) | Imported parts share |",
        "|---|---|---:|---:|---:|",
    ]
    makes = {"mine": "regolith feed", "refinery": "metals, silicon", "parts_shop": "structures, machine parts",
             "solar_works": "solar panels", "robot_yard": "assembled machines", "chip_fab": "electronics, precision parts"}
    out += [f"| {LABELS[n]} | {makes[n]} | {b.output_t_per_t_year:.3g} | {b.kwh_per_kg:,g} | {b.vitamin_share:.0%} |"
            for n, b in catalog.items()]
    out += [
        "",
        f"The first five come from Metzger et al.'s asset table, slowed {a.slowdown:g} times for crude lunar-made plant. The solar field is {a.surface_solar_t_per_mw:g} t/MW. The mass driver is {a.driver_mass_t:,.0f} t.",
        "",
        "Best starting kit (chosen by the program): " + ", ".join(
            f"{LABELS.get(n, 'Solar field')} {v * items[n][0]:,.0f} t" for n, v in seed.items() if v * items[n][0] >= 1.0) + ".",
        "",
        "What the no-fab plan imports over 30 years after the seed: " + ", ".join(
            f"{g} {v:,.0f} t" for g, v in imports.items() if v >= 1.0) + f". Driver ready in year {base['driver_year']:.1f}. Peak launch about {peak:,.0f} t/y.",
        "",
        "| Year | " + " | ".join([*(LABELS[n] for n in BUILDINGS), "Solar (MW)", "Beam (MW)", "Compute (GW)"]) + " |",
        "|---:|" + "---:|" * (len(BUILDINGS) + 3),
    ]
    out += [
        f"| {r['year']:.0f} | " + " | ".join(f"{r[n]:,.0f}" for n in (*BUILDINGS, "solar_field", "beam_sats"))
        + f" | {r['compute'] / 1e3:.1f} |"
        for r in history if r["plan"] == "chip fab" and r["year"] in (0, 1, 2, 3, 5, 10, 15, 20, 25, 30)
    ]
    out += [
        "", f"Tonnes of each building, for the plan with a fab allowed from year {FAB_YEAR:.0f}.", "",
        "## What changes the answer", "",
        "| Changed | Value | Compute delivered (GW-years) | Year 30 (GW) | Delivered, against Earth-built rival | Gain from beam | Survives import cutoff |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    out += [
        f"| {r['group']} | {r['case']} | {r['compute_gw_years']:.0f} | {r['compute_year_30_gw']:.1f} | {r['loop_over_rival']:.1f}x | {r['gain_from_beam']:+.0%} | {'yes' if r['survives_import_cut_at_20'] else 'no'} |"
        if r["feasible"] else f"| {r['group']} | {r['case']} | no feasible plan | | | | |"
        for r in cases
    ]
    tether = {r["case"].split(", ")[1]: r for r in cases if r["group"] == "tether hop (m/s)"}
    out += ["", "`Survives` tests the plan that delivers the most compute in 30 years. A `no` with a fab allowed means building one did not pay by then, not that independence is impossible."]
    out += ["", "## Tether", ""]
    out += [
        "Hubs flown for four months without maintenance, passing over 50 degrees west. `Fixed arm` never needs retracting; `adjusted arm` changes length and spin for each pass.",
        "",
        "| Orbit | Start (km) | Inclination | Altitude over 4 months (km) | Hits Moon | Passes per day | Fixed arm (km) | Tip load (m/s2) | Fixed-arm hop, median / p95 (m/s) | Adjusted-arm hop, median / p95 (m/s) |",
        "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for r in orbits:
        def num(key, places=0):
            return f"{float(r[key]):.{places}f}" if r[key] else "-"
        low = max(0.0, float(r["minimum_hub_altitude_km"]))
        out.append(
            f"| {r['case_id']} | {r['perilune_km']} x {r['apolune_km']} | {r['inclination_deg']} | {low:.0f}-{num('maximum_hub_altitude_km')} | {'day ' + num('impact_day') if r['impact_day'] else 'no'} | {num('passes_per_day', 1)} | {num('always_clear_arm_km')} | {num('tip_acceleration_m_s2')} | {num('hop_dv_p50_m_s')} / {num('hop_dv_p95_m_s')} | {num('adjusted_hop_dv_p50_m_s')} / {num('adjusted_hop_dv_p95_m_s')} |")
    out.append("")
    out += [
        f"The loop does not need the tether. In this repository's lifecycle ledger a lunar tether moves {gains['assumed'] - 1:+.0%} cargo per tonne of EMLEO against a reusable lander at its assumed {hops['assumed']:.0f} m/s hop. At the hops measured above it is {gains['adjusted arm'] - 1:+.0%} with an adjusted arm and {gains['fixed arm'] - 1:+.0%} with a fixed one. That moves compute delivered from {base['compute_gw_years']:.0f} GW-years to {tether['adjusted arm']['compute_gw_years']:.0f} and {tether['fixed arm']['compute_gw_years']:.0f}. Lunar oxygen use, spin recovery and capture losses at the longer hops follow that ledger and are not re-derived.",
        "",
        "## Open gates",
        "",
        "- The launch screen is planar and circular with a smooth Moon. The Sun, the Moon's eccentric orbit, terrain and a rail survey near 50 degrees west are not checked.",
        "- Nothing catches the packets. The arrival burn is carried by each packet; a catcher at L1 is not designed.",
        "- One study supplies five building types. It calls its own printing rate a high estimate, and it is a paper design.",
        "- `Imported parts` lumps chips, motors, optics and rare chemicals. A real fab would make some and not others, so independence is harder than one fab.",
        "- The plan knows the future and splits buildings into fractions. Goods cannot be stockpiled, and buildings work half a year after they are built.",
        "- All imports are charged the higher L1 delivery factor. Costs, crew, spares logistics and construction sites are not modeled.",
        "- The average-industry model in [l1_loop.md](l1_loop.md) is kept as a cross-check, not updated.",
        "",
        "## Stopping rules",
        "",
        "- Do not claim lunar independence without a plant-mass estimate for the chip fab.",
        "- Drop the near-side track if a full-ephemeris solution near 50 degrees west needs more than 700 m/s in total, or if no 11 km alignment exists there.",
        "- Treat the tether as an import upgrade only. Do not let the loop depend on it unless plane control, capture and momentum recovery close at this site.",
        "",
        "Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-industry`; the tether orbits need `make reproduce-nearside-tether` first.",
    ]
    report = RESULTS / "l1_industry.md"
    report.write_text("\n".join(out) + "\n", encoding="utf-8")
    tables = {"l1_industry_cases.csv": cases, "l1_industry_history.csv": history,
              "l1_launch_transfers.csv": launch_rows}
    for name, rows in tables.items():
        _write(RESULTS / name, rows)
    (RESULTS / "l1_industry_manifest.json").write_text(json.dumps({
        "model": "near-side building-type growth plan and flat-track L1 launch screen",
        "assumptions": {k: (str(v) if v == math.inf else v) for k, v in asdict(a).items()},
        "fab_year": FAB_YEAR, "import_cut_year": CUT_YEAR, "goods": GOODS,
        "artifacts": {f"results/{n}": sha256_file(RESULTS / n) for n in ("l1_industry.md", *tables)},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(report.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
