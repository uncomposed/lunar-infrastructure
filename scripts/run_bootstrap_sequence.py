#!/usr/bin/env python3
"""Ask what should come first on the Moon: oxygen plant, shuttle or tether."""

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
sys.path.insert(0, str(REPO_ROOT))
RESULTS = REPO_ROOT / "results"

from lunar_trade.bootstrap_sequence import NODES, BootstrapAssumptions, best_sequence, solve_sequence
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file

PLACES = {"LEO": "Low Earth orbit", "GTO": "Transfer ellipse (GTO)", "HEO": "High Earth ellipse",
          "L1": "L1", "LLO": "Low lunar orbit", "MOON": "Lunar surface"}
DRIVER_KWH_PER_KG = 0.5 * 2.34 ** 2 / 0.7 / 3.6     # 2.34 km/s at 70% efficiency
OXYGEN_KWH_PER_KG = 79.5 * 200 * 24 / 10_000        # published plant: 79.5 kW, 200 days, 10 t


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: (f"{v:.7g}" if isinstance(v, float) else v) for k, v in r.items()} for r in rows)


def _start(series: np.ndarray, step: float, share: float = 0.05) -> float:
    """First year a flow passes a twentieth of its peak."""
    return next((i * step for i, v in enumerate(series) if v > max(1.0, share * series.max())), math.inf)


def _case(job):
    group, label, a, tether_from = job
    plan = best_sequence(a, tether_from=tether_from)
    dt, n = a.step_years, len(plan.landed_cargo)
    at = lambda year: round(year / dt) - 1
    air = sum((v for k, v in plan.flows.items() if k[0] == "aero"), np.zeros(n))
    up = lambda kind, good: sum(float(v.sum()) for k, v in plan.flows.items()
                                if k[0] == kind and k[1] == "MOON" and k[3] == good)
    row = {
        "group": group, "case": label, "cargo_years": plan.cargo_years,
        "landed_by_5_t": plan.landed_cargo[at(5)], "landed_by_10_t": plan.landed_cargo[at(10)],
        "landed_by_15_t": plan.landed_cargo[at(15)],
        "launched_t": float(sum(v.sum() for v in plan.launched.values())),
        "plant_year": _start(plan.plant, dt), "tether_year": plan.tether_year, "aero_year": _start(air, dt),
        "plant_max_t": plan.plant.max(), "plant_l1_max_t": plan.plant_l1.max(), "tether_max_t": plan.tether.max(),
        "ballast_max_t": plan.ballast.max(), "moon_oxygen_t": float(plan.oxygen.sum()),
        "l1_oxygen_t": float(plan.oxygen_l1.sum()), "oxygen_up_tether_t": up("tether", "lox"),
        "oxygen_up_lander_t": up("rocket", "lox"), "soil_up_t": up("tether", "soil"),
        "earth_oxygen_t": float(plan.launched["lox"].sum()),
    }
    row = {k: float(v) if isinstance(v, np.floating) else v for k, v in row.items()}
    years = slice(at(5), at(10))
    value = {n: float(plan.oxygen_value[n][years].mean()) for n in NODES}
    history = [{"year": y, "cargo_t": float(plan.landed_cargo[at(y)]), "plant_t": float(plan.plant[at(y)]),
                "tether_t": float(plan.tether[at(y)]), "ballast_t": float(plan.ballast[at(y)]),
                "oxygen_made_t": float(plan.oxygen[at(y) - 1:at(y) + 1].sum()),
                "earth_oxygen_t": float(plan.launched["lox"][at(y) - 1:at(y) + 1].sum()),
                "through_air_t": float(air[at(y) - 1:at(y) + 1].sum())} for y in (1, 2, 3, 4, 5, 7, 10, 15)]
    return row, value, plan.burned_oxygen, history


def _hybrid(job) -> dict:
    """Lunar metal plus Earth-made parts, with fixed tether and driver dates."""
    group, label, a, tether, driver_year = job
    plan = solve_sequence(a, 2 if tether else None, None if driver_year is None else round(driver_year / a.step_years))
    row = {"group": group, "case": label, "slowdown": a.slowdown, "earth_share_scale": a.earth_share,
           "tether": tether, "driver_t": a.driver_t if driver_year else 0.0,
           "l1_demand_t_per_year": a.l1_demand_t_per_year, "feasible": plan is not None}
    keys = ("cargo_years", "standing_by_5_t", "standing_by_10_t", "standing_by_15_t", "smelter_year", "panel_year",
            "panels_made_t", "panels_shipped_t", "earth_parts_t", "tether_up_t", "tether_down_t", "driver_thrown_t")
    if plan is None:
        return {**row, **dict.fromkeys(keys, 0.0)}
    dt = a.step_years
    standing = plan.stocks["cargo", "MOON"] + plan.stocks["infra", "MOON"]
    way = lambda moon_end: float(sum(v.sum() for k, v in plan.flows.items() if k[0] == "tether" and k[moon_end] == "MOON"))
    return {**row, **dict(zip(keys, (
        plan.cargo_years, *(float(standing[round(y / dt) - 1]) for y in (5, 10, 15)),
        _start(plan.stocks["smelter", "MOON"], dt), _start(plan.built["panel"], dt),
        float(plan.built["panel"].sum()), float(plan.launched["panel"].sum()), float(plan.launched["chips"].sum()),
        way(1), way(2), float(sum(v.sum() for v in plan.thrown.values())))))}


def main() -> None:
    b = BootstrapAssumptions()
    f = replace(b, allow_factories=True, allow_l1_refining=True)
    hybrids = [("hybrid", label, replace(f, slowdown=slow, earth_share=share), tether, None)
               for label, slow, share in (("study pace / 2.5", 2.5, 1.0), ("study pace / 10", 10.0, 1.0),
                                          ("study pace / 25", 25.0, 1.0), ("study pace / 10, 1.5x Earth share", 10.0, 1.5),
                                          ("study pace / 10, a third of Earth share", 10.0, 0.33))
               for tether in (True, False)]
    hybrids += [("panels", "panels only from Earth", replace(f, slowdown=slow, allow_panel_making=False), True, None)
                for slow in (2.5, 10.0)]
    hybrids += [("export", f"{demand:,.0f} t/y to L1", replace(f, slowdown=2.5, l1_demand_t_per_year=demand, driver_t=mass),
                 True, start) for demand in (500.0, 2_000.0, 5_000.0, 20_000.0)
                for mass, start in ((5_000.0, None), (1_000.0, 9.5), (5_000.0, 9.5))]
    toggles = [(p, s, t) for p in (False, True) for s in (False, True) for t in (False, True)]
    name = lambda p, s, t: " + ".join(x for x, on in (("plant", p), ("shuttle", s), ("tether", t)) if on) or "landers only"
    jobs = [("tools", name(*k), replace(b, allow_plant=k[0], allow_aero=k[1], allow_tether=k[2]), 0.0) for k in toggles]
    jobs += [("wait", "plant waits to year 3", replace(b, plant_from=3.0), 0.0),
             ("wait", "shuttle waits to year 3", replace(b, aero_from=3.0), 0.0),
             ("wait", "tether waits to year 3", b, 3.0), ("wait", "tether waits to year 6", b, 6.0)]
    for budget in (50.0, 100.0, 300.0, 1_000.0, 3_000.0):
        flat = replace(b, budget_start_t=budget, budget_end_t=budget)
        jobs += [("budget", f"{budget:g}", flat, 0.0), ("budget, no tether", f"{budget:g}", replace(flat, allow_tether=False), 0.0)]
    for label, change in (
        ("oxygen plant 4x heavier", {"plant_yield": 1.0}), ("oxygen plant runs all night", {"moon_sun": 1.0}),
        ("heat shield 30% of mass", {"shield_fraction": 0.30}),
        ("tether 3x heavier", {"tether_hardware": 36.0, "tether_total": 90.0, "tether_minimum_t": 180.0}),
        ("tether hop 900 m/s", {"hop_m_s": 900.0}), ("tether cannot reach L1", {"allow_tether_l1": False}),
        ("tether catches 1 day in 5", {"tether_days_per_year": 70.0}),
    ):
        harder = replace(b, **change)
        jobs += [("harder", label, harder, 0.0), ("harder, no tether", label, replace(harder, allow_tether=False), 0.0)]
    jobs += [("refining", "refinery allowed at L1", replace(b, allow_l1_refining=True), 0.0)]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        hybrids = pool.map(_hybrid, hybrids)
        answers = list(pool.map(_case, jobs))
        hybrids = list(hybrids)
    rows = [r for r, *_ in answers]
    find = lambda group, label: next(r for r in rows if r["group"] == group and r["case"] == label)
    none, full = find("tools", "landers only"), find("tools", "plant + shuttle + tether")
    index = rows.index(full)
    _, value, burned, history = answers[index]
    earth_value = answers[rows.index(none)][1]
    alone = {x: find("tools", x)["cargo_years"] / none["cargo_years"] - 1 for x in ("plant", "shuttle", "tether")}
    last = {x: full["cargo_years"] / find("tools", rest)["cargo_years"] - 1
            for x, rest in (("plant", "shuttle + tether"), ("shuttle", "plant + tether"), ("tether", "plant + shuttle"))}
    l1 = find("refining", "refinery allowed at L1")
    pick = lambda group, label, tether=True: next(r for r in hybrids if r["group"] == group and r["case"] == label and r["tether"] == tether)
    fast, slow = pick("hybrid", "study pace / 2.5"), pick("hybrid", "study pace / 10")
    year = lambda v: "never" if math.isinf(v) else f"{v:g}"
    gain = lambda r, group: r["cargo_years"] / find(group, r["case"])["cargo_years"] - 1

    out = [
        "# What to build first on the Moon", "",
        "Starts with nothing on the Moon. An oxygen plant, aerobraking shuttle and lunar tether compete with plain cargo for the same launches. Oxygen earns nothing unless an engine burns it. **This replaces the early build-out in [l1_industry.md](l1_industry.md), which began with 5,000 t already landed and gave the tether no role.**", "",
        "## Result", "",
        f"- **The three work best together.** They land {full['landed_by_15_t']:,.0f} t of infrastructure in 15 years, against {none['landed_by_15_t']:,.0f} t with landers alone, from the same {full['launched_t']:,.0f} t launched.",
        f"- **Order:** landers bring the first oxygen plant right away. The tether starts work after year {year(full['tether_year'])}. The shuttle carries real traffic after year {year(full['aero_year'])}. Nearly everything landed in the first three years is oxygen plant, not cargo.",
        f"- **The oxygen plant matters most, then the tether.** Added last, the plant raises the total {last['plant']:.0%}, the tether {last['tether']:.0%} and the shuttle {last['shuttle']:.0%}.",
        "- **The shuttle needs the other two.** Alone it does little, because it has no lunar oxygen to bring back.",
        f"- **Lunar metal is the next big step.** Combined with Earth-made parts, it raises the year-15 total from {full['landed_by_15_t']:,.0f} t to between {slow['standing_by_15_t']:,.0f} and {fast['standing_by_15_t']:,.0f} t, if lunar machines run at between a tenth and two fifths of the design pace. At a 25th it does not pay.",
        f"- **Refine on the Moon at first.** Allowed to refine at L1, the plan gains only {l1['cargo_years'] / full['cargo_years'] - 1:.1%}. A mass driver changes that; see below.", "",
        "Percentages compare cargo-years: tonnes landed times the years they have to work.", "",
        "## What each tool is worth", "",
        "| Tools | Landed by year 5 (t) | By year 10 (t) | By year 15 (t) | Cargo-years against landers only |", "|---|---:|---:|---:|---:|",
    ]
    out += [f"| {r['case']} | {r['landed_by_5_t']:,.0f} | {r['landed_by_10_t']:,.0f} | {r['landed_by_15_t']:,.0f} | {r['cargo_years'] / none['cargo_years']:.2f}x |"
            for r in rows if r["group"] == "tools"]
    out += ["", "| Tool | Gain used alone | Gain added last |", "|---|---:|---:|"]
    out += [f"| {x} | {alone[x]:+.0%} | {last[x]:+.0%} |" for x in alone]
    out += ["", "## What waiting costs", "", "| Delay | Loss in cargo-years |", "|---|---:|"]
    out += [f"| {r['case']} | {1 - r['cargo_years'] / full['cargo_years']:.1%} |" for r in rows if r["group"] == "wait"]
    out += ["", "## The plan over time", "",
            "| Year | Cargo landed (t) | Oxygen plant (t) | Oxygen made (t/y) | Oxygen from Earth (t/y) | Tether hardware (t) | Soil ballast (t) | Through Earth's air (t/y) |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    out += [f"| {h['year']} | {h['cargo_t']:,.0f} | {h['plant_t']:,.0f} | {h['oxygen_made_t']:,.0f} | {h['earth_oxygen_t']:,.0f} | {h['tether_t']:,.0f} | {h['ballast_t']:,.0f} | {h['through_air_t']:,.0f} |" for h in history]
    out += ["", "## Why oxygen is exported", "",
            "`Worth` is how many tonnes of Earth launch one more tonne of oxygen would save there, averaged over years 5 to 10. Where it is low, oxygen is already plentiful.", "",
            "| Place | Worth with landers only | Worth in the full plan | Oxygen burned there over 15 years (t) |", "|---|---:|---:|---:|"]
    out += [f"| {PLACES[n]} | {earth_value[n]:.2f} | {value[n]:.2f} | {burned[n]:,.0f} |" for n in NODES]
    out += ["",
            f"The Moon makes {full['moon_oxygen_t']:,.0f} t in 15 years. The tether lifts {full['oxygen_up_tether_t']:,.0f} t of it, with {full['soil_up_t']:,.0f} t of plain soil to balance the rest and add ballast. Landers lift {full['oxygen_up_lander_t']:,.0f} t. Earth still launches {full['earth_oxygen_t']:,.0f} t of oxygen, and all the hydrogen.", "",
            "## When the tether pays", "",
            "| Case | Tether starts (year) | Gain from having a tether |", "|---|---:|---:|"]
    out += [f"| Flat budget of {float(r['case']):,.0f} t/y to low orbit | {year(r['tether_year'])} | {gain(r, 'budget, no tether'):+.0%} |" for r in rows if r["group"] == "budget"]
    out += [f"| {r['case']} | {year(r['tether_year'])} | {gain(r, 'harder, no tether'):+.0%} |" for r in rows if r["group"] == "harder"]
    moved = b.soil_per_oxygen
    panels = [r for r in hybrids if r["group"] == "panels"]
    out += ["", "## Lunar metal with Earth-made parts", "",
            "Nothing here is fully lunar or fully imported. The Moon supplies bulk metal for structure and conductors; Earth supplies electronics and precision parts: 30% of solar panels and general infrastructure, 40% of smelters and mass drivers, 50% of oxygen plants and workshops. Those shares are chosen, so they are varied. `Pace` slows lunar machines against the one design study behind them.", "",
            "| Case | Smelter starts (year) | Panel-making starts (year) | Standing by year 5 (t) | By year 10 (t) | By year 15 (t) | Earth-made parts used (t) | Gain from having a tether |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
            f"| Everything from Earth | - | - | {full['landed_by_5_t']:,.0f} | {full['landed_by_10_t']:,.0f} | {full['landed_by_15_t']:,.0f} | - | {last['tether']:+.0%} |"]
    out += [f"| {r['case']} | {year(r['smelter_year']) if r['earth_parts_t'] > 1 else 'never'} | {year(r['panel_year']) if r['panels_made_t'] > 1 else 'never'} | {r['standing_by_5_t']:,.0f} | {r['standing_by_10_t']:,.0f} | {r['standing_by_15_t']:,.0f} | {r['earth_parts_t']:,.0f} | {r['cargo_years'] / pick('hybrid', r['case'], False)['cargo_years'] - 1:+.0%} |"
            for r in hybrids if r["group"] == "hybrid" and r["tether"]]
    out += ["",
            f"**Solar:** first panels come from Earth ({fast['panels_shipped_t']:,.0f} to {slow['panels_shipped_t']:,.0f} t), then most are assembled on the Moon ({fast['panels_made_t']:,.0f} to {slow['panels_made_t']:,.0f} t). Banning lunar panel-making costs {1 - panels[0]['cargo_years'] / fast['cargo_years']:.0%} at the fast pace and {1 - panels[1]['cargo_years'] / slow['cargo_years']:.0%} at the slower one, so it helps but is not the bottleneck.", "",
            "## When a mass driver pays", "",
            "Lunar metal that must reach L1 every year from year 10, at the fast pace. The driver is 60% lunar metal and starts in year 9.5. Numbers are infrastructure standing on the Moon, in cargo-years; the best in each row is what to build.", "",
            "| Export demand | Tether and landers only | With 1,000 t driver | With 5,000 t driver |", "|---|---:|---:|---:|"]
    for demand in dict.fromkeys(r["case"] for r in hybrids if r["group"] == "export"):
        trio = [r for r in hybrids if r["group"] == "export" and r["case"] == demand]
        out.append(f"| {demand} | " + " | ".join(f"{r['cargo_years']:,.0f}" if r["feasible"] else "cannot" for r in trio) + " |")
    out += ["", f"Driver capacity is set at {f.driver_flow:g} t a year per tonne of driver, so the small one tops out at {1_000 * f.driver_flow:,.0f} t/y. Mass and capacity are both assumptions.", "",
            "## Where to refine", "",
            f"- **Before a mass driver: on the Moon.** Shipping soil means lifting {moved:g} t for every tonne of oxygen, which uses up tether traffic and hop propellant. The plan puts at most {l1['plant_l1_max_t']:,.0f} t of plant at L1, against {l1['plant_max_t']:,.0f} t on the Moon.",
            f"- **After a mass driver: at L1, for things used in space.** Throwing {moved:g} t of soil takes about {moved * DRIVER_KWH_PER_KG:.1f} kWh per kg of oxygen, and extracting it about {OXYGEN_KWH_PER_KG:.0f}. Constant sunlight at L1 also halves the plant needed. The price is {moved:g} times the driver traffic, unless the leftover metal and slag are used too.",
            "- **Always on the Moon:** oxygen and metal that will be used there.", "",
            "This second step is energy arithmetic, not a growth plan. Weightless refining would need spinning plants, which is not costed.", "",
            "## Assumptions", "", "| Assumption | Value | Basis |", "|---|---|---|",
            f"| Launches to low orbit | {b.budget_start_t:,.0f} t/y rising to {b.budget_end_t:,.0f} by year {b.ramp_years:g} | Chosen |",
            f"| Oxygen plant | {b.plant_yield * b.moon_sun:g} t/y per tonne of plant | Published 10 t/y design, 4.27 t of plant; panels counted separately at 10 t/MW |",
            f"| Heat shield | {b.shield_fraction:.0%} of mass entering the air | NASA lunar vehicle studies: 15 to 20% |",
            f"| Tether | {b.tether_hardware:g} t of hardware per tonne of daily payload, {b.tether_total:g} t with ballast | Hoyt: 161 t plus receiver for 15 t; patent: under 30 times payload |",
            f"| Smallest tether | {b.tether_minimum_t:g} t | Chosen |",
            f"| Hop to meet the tether | {b.hop_m_s:g} m/s | This project's orbit screen, median pass |",
            "| Traffic | One lift and one landing a day, 350 days a year | Assumed; no lunar tether has flown |",
            "| Engines | Hydrogen and oxygen at 450 s; hydrogen always from Earth | Standard |", "",
            "## Limits", "",
            "- Every tool is assumed ready when wanted. Development time, crew, spares and failed catches are not counted.",
            "- Flows are fractions of vehicles. Oxygen can be made and used within the same half-year, and hydrogen does not boil off.",
            "- The hybrid cases use one factory study and chosen Earth shares. They ignore labor, maintenance crews and learning. Electric tugs are left out here; [electric_tugs.md](electric_tugs.md) shows they take over most of the shuttle's work.",
            "- Lunar factories multiply without limit except Earth-made parts and time, so later totals are upper bounds.",
            "- The plan knows the future. The tether's reach to L1 is an assumed 150 m/s, not a solved trajectory.", "",
            "Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-bootstrap`."]
    report = RESULTS / "bootstrap_sequence.md"
    report.write_text("\n".join(out) + "\n", encoding="utf-8")
    tables = {"bootstrap_sequence_cases.csv": rows, "bootstrap_sequence_history.csv": history, "bootstrap_hybrid_cases.csv": hybrids,
              "bootstrap_oxygen_value.csv": [{"place": n, "worth_landers_only": earth_value[n], "worth_full_plan": value[n],
                                              "burned_t": burned[n]} for n in NODES]}
    for file, table in tables.items():
        _write(RESULTS / file, table)
    (RESULTS / "bootstrap_sequence_manifest.json").write_text(json.dumps({
        "model": "bootstrap sequencing by linear program over six places", "assumptions": asdict(b),
        "artifacts": {f"results/{n}": sha256_file(RESULTS / n) for n in ("bootstrap_sequence.md", *tables)},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(report.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
