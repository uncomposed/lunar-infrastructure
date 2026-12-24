#!/usr/bin/env python3
"""Do electric tugs change the bootstrap, and what should they burn?"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
RESULTS = REPO_ROOT / "results"

from lunar_trade.bootstrap_sequence import (
    TUG_PROPELLANTS, BootstrapAssumptions, TugPropellant, solve_sequence,
)
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file

OXYGEN_SWEEP = [(isp, eta) for isp in (2_000.0, 2_900.0) for eta in (0.2, 0.3, 0.4, 0.5)]


def _case(job) -> dict:
    group, label, a, tether = job
    plan = solve_sequence(a, 2 if tether else None)
    if plan is None:
        raise RuntimeError(f"no plan for {label}")
    standing = plan.stocks["cargo", "MOON"] + plan.stocks["infra", "MOON"]
    moved = lambda kind: float(sum(v.sum() for k, v in plan.flows.items() if k[0] == kind))
    out = lambda good: float(plan.launched[good].sum())
    return {"group": group, "case": label, "cargo_years": plan.cargo_years,
            **{f"standing_by_{y}_t": float(standing[2 * y - 1]) for y in (5, 10, 15)},
            "tug_isp_s": a.tug.isp_s if a.tug else 0.0, "tug_efficiency": a.tug.efficiency if a.tug else 0.0,
            "tugs_launched_t": out("tug"), "argon_t": out("argon"), "hydrogen_t": out("lh2"), "earth_oxygen_t": out("lox"),
            "moon_oxygen_t": float(plan.oxygen.sum()), "by_tug_t": moved("tug"), "through_air_t": moved("aero"),
            "by_tether_t": moved("tether")}


def main() -> None:
    b = BootstrapAssumptions()
    f = replace(b, allow_factories=True, allow_l1_refining=True)
    argon = TUG_PROPELLANTS["argon, tested"]
    jobs = [("imports", "no tug", b, True), ("factories", "no tug", f, True)]
    jobs += [("imports", k, replace(b, tug=t), True) for k, t in TUG_PROPELLANTS.items() if t.good != "metal"]
    jobs += [("factories", k, replace(f, tug=t), True) for k, t in TUG_PROPELLANTS.items()]
    oxygen = TUG_PROPELLANTS["oxygen, tested"]
    for tug, name in ((None, "no tug"), (argon, "argon tug"), (oxygen, "oxygen tug")):
        with_tug = replace(b, tug=tug)
        jobs += [("role " + name, "tether", with_tug, False),
                 ("role " + name, "shuttle", replace(with_tug, allow_aero=False), True),
                 ("role " + name, "oxygen plant", replace(with_tug, allow_plant=False), True)]
    stress = {"Tug weighs 10 t/MW": {"tug_t_per_mw": 10.0}, "Tug weighs 40 t/MW (reference 20)": {"tug_t_per_mw": 40.0},
              "Tug weighs 80 t/MW": {"tug_t_per_mw": 80.0},
              "Tug loses 15% per leg (reference 3%)": {"tug_wear_per_leg": 0.15},
              "Tug loses 30% per year (reference 10%)": {"tug_wear_per_year": 0.30}}
    jobs += [("stress " + tug.good, label, replace(b, tug=tug, **change), True)
             for tug in (argon, oxygen) for label, change in stress.items()]
    jobs.append(("stress lox", "gas", replace(b, tug=replace(oxygen, earth_gas=0.10)), True))
    jobs += [("oxygen sweep", f"{isp:g} s, {eta:.0%}", replace(b, tug=TugPropellant("lox", isp, eta)), True) for isp, eta in OXYGEN_SWEEP]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        rows = list(pool.map(_case, jobs))
    find = lambda group, label: next(r for r in rows if r["group"] == group and r["case"] == label)
    none, metal = find("imports", "no tug"), find("factories", "no tug")
    argon_row, argon_metal = find("imports", "argon, tested"), find("factories", "argon, tested")
    totals = {"no tug": none, "argon tug": argon_row, "oxygen tug": find("imports", "oxygen, tested")}
    loss = lambda name, tool: totals[name]["cargo_years"] / find("role " + name, tool)["cargo_years"] - 1
    sweep = lambda isp, eta: find("oxygen sweep", f"{isp:g} s, {eta:.0%}")
    oxygen_row, oxygen_metal = totals["oxygen tug"], find("factories", "oxygen, tested")
    gain = lambda r, base: f"{round(r['cargo_years'] / base['cargo_years'] - 1, 2) + 0.0:+.0%}"
    out = [
        "# Electric tugs and what they should burn", "",
        "Adds slow solar-electric tugs to the [bootstrap plan](bootstrap_sequence.md). They run between low Earth orbit, L1 and low lunar orbit, and a trip from low orbit to L1 takes half a year, a year or two years, depending on how much power the tugs have. The plan still chooses freely between tugs, rockets, the shuttle and the tether.", "",
        "## Result", "",
        f"- **Argon from Earth and oxygen from the Moon are close to a tie today.** At measured thruster performance, argon raises cargo-years {gain(argon_row, none)} and oxygen {gain(oxygen_row, none)}. With lunar metal it is {gain(argon_metal, metal)} and {gain(oxygen_metal, metal)}.",
        f"- **Oxygen needs light tugs.** Its thrusters are only 17% efficient, so they need about three times the power per tonne moved. At 40 t/MW oxygen gains {gain(find('stress lox', 'Tug weighs 40 t/MW (reference 20)'), none)} and argon still {gain(find('stress argon', 'Tug weighs 40 t/MW (reference 20)'), none)}.",
        f"- **Better oxygen thrusters are the prize.** At 40% efficiency the gain is {gain(find('imports', 'oxygen, hoped'), none)}, about three times argon's.",
        f"- **Magnesium and aluminum are weaker.** As tested they gain {gain(find('factories', 'magnesium, tested'), metal)} and {gain(find('factories', 'aluminum arc, tested small'), metal)}, and need a smelter first.",
        f"- **Tugs take over most of the shuttle's work.** Adding the shuttle is worth {loss('argon tug', 'shuttle'):+.0%} with argon tugs and {loss('oxygen tug', 'shuttle'):+.0%} with oxygen tugs, against {loss('no tug', 'shuttle'):+.0%} without tugs.",
        f"- **The tether still matters:** {loss('argon tug', 'tether'):+.0%} with argon tugs and {loss('oxygen tug', 'tether'):+.0%} with oxygen tugs, against {loss('no tug', 'tether'):+.0%} without.", "",
        "## Propellants compared", "",
        "| Propellant | From | Exhaust speed (s) | Efficiency | Gain, imported infrastructure | Gain, with lunar metal | Tugs launched (t) | Basis |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    basis = {"argon, tested": "Starlink thruster, maker's figures", "oxygen, tested": "2.2 kW laboratory test, 2023", "oxygen, 2003 test": "Older laboratory test",
             "oxygen, hoped": "Target, not demonstrated", "magnesium, tested": "2 kW-class laboratory test",
             "magnesium, hoped": "Target, not demonstrated", "aluminum arc, tested small": "Few-watt arc thrusters; scaling unproven"}
    for name, tug in TUG_PROPELLANTS.items():
        home = "Earth" if tug.good == "argon" else "Moon"
        first = gain(find("imports", name), none) if tug.good != "metal" else "needs a smelter"
        row = find("factories", name)
        out.append(f"| {name.capitalize()} | {home} | {tug.isp_s:,.0f} | {tug.efficiency:.0%} | {first} | {gain(row, metal)} | {row['tugs_launched_t']:,.0f} | {basis[name]} |")
    out += ["", "## How good must an oxygen thruster be?", "",
            f"Gain over having no tug. Argon gives {gain(argon_row, none)}. A second Imperial College test, on oxygen with some krypton, reached 3,118 s and 24%.", "",
            "| Exhaust speed (s) | " + " | ".join(f"{eta:.0%} efficient" for eta in (0.2, 0.3, 0.4, 0.5)) + " |", "|---:|" + "---:|" * 4]
    out += [f"| {isp:,.0f} | " + " | ".join(gain(sweep(isp, eta), none) for eta in (0.2, 0.3, 0.4, 0.5)) + " |" for isp in (2_000.0, 2_900.0)]
    out += ["", "## What each tool adds", "",
            "Gain from adding each tool last, imported infrastructure only.", "", "| Tool | No tug | Argon tug | Oxygen tug, as tested |", "|---|---:|---:|---:|"]
    out += [f"| {tool.capitalize()} | " + " | ".join(f"{loss(n, tool):+.0%}" for n in ("no tug", "argon tug", "oxygen tug")) + " |"
            for tool in ("tether", "oxygen plant", "shuttle")]
    out += ["", "## What gets launched over 15 years", "",
            "| Case | Infrastructure standing by year 15 (t) | Argon (t) | Hydrogen (t) | Oxygen from Earth (t) | Oxygen made on the Moon (t) |", "|---|---:|---:|---:|---:|---:|"]
    out += [f"| {label} | {r['standing_by_15_t']:,.0f} | {r['argon_t']:,.0f} | {r['hydrogen_t']:,.0f} | {r['earth_oxygen_t']:,.0f} | {r['moon_oxygen_t']:,.0f} |"
            for label, r in (("No tug", none), ("Argon tug", argon_row), ("Oxygen tug, as tested", oxygen_row))]
    out += ["", "## Do the gains hold?", "", "Gain over no tug.", "", "| Change | Argon tug | Oxygen tug, as tested |", "|---|---:|---:|",
            f"| Reference | {gain(argon_row, none)} | {gain(oxygen_row, none)} |",
            *(f"| {label} | {gain(find('stress argon', label), none)} | {gain(find('stress lox', label), none)} |" for label in stress),
            f"| A tenth of the gas must come from Earth, for the cathode | - | {gain(find('stress lox', 'gas'), none)} |",
            "", "## Other lunar options", "",
            "- **Aluminum and oxygen in a chemical rocket** has been fired at small scale and could replace some Earth hydrogen near the Moon. It is not in this model.",
            "- **Throwing pellets with a tug-mounted mass driver** can use any soil, or frozen oxygen, which would not leave debris. NASA studied the idea in 1977. No efficiency figure was found, so it is not modeled.",
            "- **The tether itself** is an electric tug of sorts: it trades momentum with cargo and needs no propellant beyond the hop.", "",
            "## Limits", "",
            "- The tether starts at year 1 in every case, the best date without tugs.",
            f"- Tug mass of {b.tug_t_per_mw:g} t/MW, thrusting {b.tug_sun:.0%} of the time, and speed changes of 7.0 km/s to L1 and 1.2 km/s from there to low lunar orbit are assumptions.",
            "- The 20 t/MW figure is not sourced, and the oxygen result depends on it. Trips on one route share power, so trip times are averages.",
            "- Each plan uses one tug propellant. Mixed fleets could do slightly better.",
            "- Usable magnesium is set at 10% of smelter output and aluminum at 25%. Separating either to propellant purity is not costed.",
            "- Quoted oxygen efficiency is at the anode, so it may leave out cathode gas and magnet power. Oxygen also attacks hot cathodes. Long life at high power has not been shown in any source found.",
            "- Lab tests were at 2 to 3 kW. A tug needs hundreds of kilowatts, in clusters or larger thrusters.",
            "- Performance figures come from search excerpts of the cited papers and need checking against the full text.", "",
            "Provenance is in [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-electric-tugs`."]
    report = RESULTS / "electric_tugs.md"
    report.write_text("\n".join(out) + "\n", encoding="utf-8")
    with (RESULTS / "electric_tugs.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: (f"{v:.7g}" if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    (RESULTS / "electric_tugs_manifest.json").write_text(json.dumps({
        "model": "bootstrap plan with solar-electric tugs", "assumptions": asdict(b),
        "propellants": {k: asdict(t) for k, t in TUG_PROPELLANTS.items()},
        "artifacts": {f"results/{n}": sha256_file(RESULTS / n) for n in ("electric_tugs.md", "electric_tugs.csv")},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(report.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
