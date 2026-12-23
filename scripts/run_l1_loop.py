#!/usr/bin/env python3
"""Generate the lunar-material -> L1 compute and power loop screen."""

from __future__ import annotations

from dataclasses import asdict
import csv
import json
import math
from pathlib import Path
import random
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.l1_loop import (
    NIGHT_OPTIONS,
    SENSITIVITY_RANGES,
    L1LoopAssumptions,
    beam_break_even_orbital_t_per_mw,
    best_loop,
    diffraction_spot_m,
    driver_check,
    earth_built_rival_mw,
    import_limited_compute_ceiling_mw,
    initial_doubling_time_years,
    l1_distance_from_moon_km,
    minimum_l1_launch_speed_km_s,
    night_power_options,
    overtake_year,
    packet_payload_fraction,
    with_value,
)
from lunar_trade.reproducibility import reproducibility_metadata, sha256_file

RESULTS = REPO_ROOT / "results"
DRAWS = 500
SEED = 20261223


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(
            {k: (f"{v:.10g}" if isinstance(v, float) else v) for k, v in row.items()}
            for row in rows
        )


def _case(a: L1LoopAssumptions, step: float = 0.1) -> dict:
    idle = best_loop(a, night_option="idle", step_years=step)
    beam = best_loop(a, night_option="beam", step_years=step)
    best = max((idle, beam), key=lambda r: r.final.compute_mw)
    rival = earth_built_rival_mw(a, best)[-1]
    return {
        "idle_gw": idle.final.compute_mw / 1000.0,
        "beam_gw": beam.final.compute_mw / 1000.0,
        "beam_over_idle": beam.final.compute_mw / idle.final.compute_mw,
        "earth_built_rival_gw": rival / 1000.0,
        "loop_over_rival": best.final.compute_mw / rival,
        "overtake_year": overtake_year(a, best),
        "limit_at_horizon": best.final.limit,
    }


def _year(value: float) -> str:
    return "never" if math.isinf(value) else f"{value:.1f}"


def main() -> None:
    a = L1LoopAssumptions()
    night = night_power_options(a)
    results = {option: best_loop(a, night_option=option) for option in NIGHT_OPTIONS}
    summary = []
    for option, result in results.items():
        f = result.final
        rival = earth_built_rival_mw(a, result)[-1]
        summary.append({
            "night_option": option,
            "best_growth_years": result.grow_years,
            "compute_year_30_gw": f.compute_mw / 1000.0,
            "earth_built_rival_gw": rival / 1000.0,
            "overtake_year": overtake_year(a, result),
            "industry_year_30_t": f.industry_t,
            "imports_t": f.cumulative_imports_t,
            "emleo_t": f.cumulative_emleo_t,
            "surplus_goods_t": f.cumulative_surplus_goods_t,
            "peak_l1_launch_t_per_year": result.peak_l1_launch_t_per_year,
            "limit_at_horizon": f.limit,
        })
    history = [
        {"night_option": option, **asdict(row), "earth_built_rival_mw": rival}
        for option, result in results.items()
        for row, rival in zip(result.history, earth_built_rival_mw(a, result))
        if abs(row.year - round(row.year)) < 1e-6
    ]
    sensitivity = [
        {"parameter": name, "value": float(value), **_case(with_value(a, name, value))}
        for name, bounds in SENSITIVITY_RANGES.items()
        for value in bounds
    ]
    chips = [
        {"compute_import_fraction": x, **_case(with_value(a, "compute_import_fraction", x))}
        for x in (0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.50, 1.0)
    ]
    outputs_sweep = [
        {"output_t_per_industry_t_year": x,
         "doubling_time_years": initial_doubling_time_years(with_value(a, "output_t_per_industry_t_year", x)),
         **_case(with_value(a, "output_t_per_industry_t_year", x))}
        for x in (0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0, 5.0)
    ]
    rng = random.Random(SEED)
    draws = []
    for index in range(DRAWS):
        trial = a
        values = {}
        for name, (low, high) in SENSITIVITY_RANGES.items():
            values[name] = math.exp(rng.uniform(math.log(low), math.log(high)))
            trial = with_value(trial, name, values[name])
        draws.append({"draw": index, **values, **_case(trial, 0.2)})
    beam_wins = sum(r["beam_over_idle"] > 1.0 for r in draws) / DRAWS
    beam_clear = sum(r["beam_over_idle"] > 1.1 for r in draws) / DRAWS
    idle_clear = sum(r["beam_over_idle"] < 1 / 1.1 for r in draws) / DRAWS
    loop_wins = sum(r["loop_over_rival"] > 1.0 for r in draws) / DRAWS

    idle = results["idle"]
    peak = max(r.peak_l1_launch_t_per_year for r in (results["idle"], results["beam"]))
    driver = driver_check(a, peak)
    launches = a.earth_imports_t_per_year * a.emleo_per_l1_t / a.earth_launch_payload_t
    range_m = (l1_distance_from_moon_km() - config.MOON_RADIUS_KM) * 1000.0
    spot = diffraction_spot_m(a.laser_wavelength_m, range_m, a.laser_aperture_m)
    s = {row["night_option"]: row for row in summary}
    breakeven = beam_break_even_orbital_t_per_mw(a)
    share = s["idle"]["compute_year_30_gw"] * 1000.0 / import_limited_compute_ceiling_mw(a)

    lines = [
        "# L1 compute and power loop screen",
        "",
        "Lunar industry makes satellites, a mass driver sends them to Earth-Moon L1, and L1 returns power for the lunar night. This is a stock-and-flow screen of that loop. **It is not a trajectory, factory, cost, or schedule result.** Most inputs are authored planning values.",
        "",
        "## Result",
        "",
        f"- **The loop beats Earth-built satellites on Earth-launched mass at the reference values:** {s['idle']['compute_year_30_gw']:.1f} GW alive at year 30, against {s['idle']['earth_built_rival_gw']:.1f} GW if the same mass on the same dates carried finished satellites to LEO. It takes until year {s['idle']['overtake_year']:.1f} to overtake.",
        f"- **Imported chips and parts set the ceiling.** With {a.compute_import_fraction:.0%} of each satellite imported, {a.earth_imports_t_per_year:,.0f} t/y cannot sustain more than {import_limited_compute_ceiling_mw(a) / 1000:.1f} GW. The reference reaches {share:.0%} of that.",
        f"- **It assumes an extremely productive robot factory.** The reference doubles itself in about {initial_doubling_time_years(a):.1f} years early on. That is close to Metzger et al.'s modeled growth and has never been demonstrated.",
        f"- **Beamed night power does not earn its place at the reference values.** It beats batteries and fission, but gives no gain over idling at night and building more daytime industry ({s['beam']['compute_year_30_gw']:.1f} against {s['idle']['compute_year_30_gw']:.1f} GW).",
        "",
        "| Night option | Compute, year 30 (GW) | Same-EMLEO Earth-built rival (GW) | Overtakes rival (year) | Best growth period (y) | Industry, year 30 (t) | EMLEO (t) | Limit at year 30 |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    lines += [
        f"| {r['night_option']} | {r['compute_year_30_gw']:.1f} | {r['earth_built_rival_gw']:.1f} | {_year(r['overtake_year'])} | {r['best_growth_years']:.1f} | {r['industry_year_30_t']:,.0f} | {r['emleo_t']:,.0f} | {r['limit_at_horizon']} |"
        for r in summary
    ]
    lines += [
        "",
        "`Best growth period` is the time, counted from the seed, spent on the driver and industry before exporting compute. It is chosen with perfect foresight for year 30.",
        "",
        "## Night power",
        "",
        "Mass needed to recover the output one MW of industry loses in the dark:",
        "",
        "| Option | Hardware (t/MW) | What it is |",
        "|---|---:|---|",
    ]
    lines += [f"| {o.name} | {o.hardware_t_per_mw:,.0f} | {o.note} |" for o in night]
    lines += [
        "",
        f"Beaming ties with idling on hardware mass at {breakeven:.1f} t per orbital electric MW; the reference is {a.beam_orbital_t_per_mw_electric:.0f}. End-to-end efficiency is {a.beam_efficiency:.0%}. Heavier, less energy-hungry machinery favors beaming. Two effects are not credited and also favor it: equipment that is damaged by going cold, and beam satellites that sell power to compute or other sites when a site is sunlit.",
        "",
        "## Chip and precision-part imports",
        "",
        "| Satellite mass imported | Loop, year 30 (GW) | Loop / rival | Overtakes (year) |",
        "|---:|---:|---:|---:|",
    ]
    lines += [
        f"| {r['compute_import_fraction']:.0%} | {max(r['idle_gw'], r['beam_gw']):.1f} | {r['loop_over_rival']:.1f} | {_year(r['overtake_year'])} |"
        for r in chips
    ]
    lines += [
        "",
        "## Factory productivity",
        "",
        "Finished goods per tonne of industry per year. No lunar factory has demonstrated any of these rows.",
        "",
        "| Output (t/t-y) | Early doubling time (y) | Loop, year 30 (GW) | Loop / rival | Overtakes (year) |",
        "|---:|---:|---:|---:|---:|",
    ]
    lines += [
        f"| {r['output_t_per_industry_t_year']:g} | {_year(r['doubling_time_years'])} | {max(r['idle_gw'], r['beam_gw']):.1f} | {r['loop_over_rival']:.2f} | {_year(r['overtake_year'])} |"
        for r in outputs_sweep
    ]
    lines += [
        "",
        "## One-at-a-time sensitivity",
        "",
        "| Parameter | Value | Idle (GW) | Beam (GW) | Beam / idle | Loop / rival |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    lines += [
        f"| `{r['parameter']}` | {r['value']:g} | {r['idle_gw']:.2f} | {r['beam_gw']:.2f} | {r['beam_over_idle']:.2f} | {r['loop_over_rival']:.1f} |"
        for r in sensitivity
    ]
    lines += [
        "",
        "## All parameters at once",
        "",
        f"{DRAWS} draws, log-uniform over the ranges above. These are shares of an authored box, **not probabilities**. The box holds no failing factory (output starts at 0.5 t/t-y, chip imports stop at 30%), so the first line shows the box is one-sided, not that the loop is safe.",
        "",
        f"- Loop holds more compute than the Earth-built rival at year 30: {loop_wins:.0%}.",
        f"- Beam ahead of idle by any margin: {beam_wins:.0%}; by more than 10%: {beam_clear:.0%}. Idle ahead by more than 10%: {idle_clear:.0%}.",
        "",
        "## Physical checks",
        "",
        "| Check | Value |",
        "|---|---:|",
        f"| L1 distance from Moon center | {l1_distance_from_moon_km():,.0f} km |",
        f"| Launch-speed energy floor to L1 | {minimum_l1_launch_speed_km_s():.3f} km/s |",
        f"| Packet payload after {a.l1_insertion_and_correction_dv_m_s:.0f} m/s and 5% hardware | {packet_payload_fraction(a):.1%} |",
        f"| Peak launch mass | {peak:,.0f} t/y ({peak / 365 / a.packet_mass_t:,.0f} one-tonne shots/day) |",
        f"| Driver average / peak power | {driver.average_electrical_power_mw:.0f} / {driver.peak_electrical_power_mw:.0f} MW |",
        f"| Industry running load at year 30 (idle case) | {idle.final.industry_t * a.load_mw_per_industry_t:,.0f} MW |",
        f"| Laser spot from L1 ({a.laser_aperture_m:g} m aperture, first null) | {spot:.0f} m |",
        f"| Earth launches implied by imports | about {launches:.0f} per year at {a.earth_launch_payload_t:.0f} t |",
        "",
        "Driver power is checked here but is not deducted from industry output; it is small beside the manufacturing load.",
        "",
        "## Open gates",
        "",
        "- **Site conflict.** L1 sees only the near side. The repository's baseline driver is on the far side, which would need an L2 station or a near-side site.",
        "- The launch speed is an energy floor. No fixed-rail trajectory to L1, insertion solution, or navigation dispersion has been solved; 150 m/s is a guess.",
        "- No factory exists. Output per tonne, energy per kilogram and import fractions are the core of the result and are all unproven.",
        "- Industry is one average tonne. Chips, solar cells, smelting and robots are not separated.",
        "- Compute is mass per MW only: no radiation, communications, demand, or chip-generation value.",
        "- The rival spends the same EMLEO. The screen says nothing about cost, and a cheap uncapped Earth launch market could still win.",
        "- Fleet capital scales linearly from a 500 t/y lifecycle row to 5,000 t/y.",
        "- Export energy, eclipse, station keeping, laser safety and dual-use risk are not modeled.",
        "",
        "## Stopping rules",
        "",
        f"- Give beamed power no credit unless a design beats {breakeven:.1f} t per orbital MW, or cold-night damage or multi-site use is shown to change the comparison.",
        "- Drop the lunar-manufacture case if the imported share of a satellite cannot fall below the break-even in the chip table.",
        "- Reject any run whose import ledger does not close.",
        "",
        "Inputs and provenance are in the manifest and [SOURCES.md](../SOURCES.md). Reproduce with `make reproduce-l1-loop`.",
    ]
    report = RESULTS / "l1_loop.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    outputs = {
        "l1_loop_summary.csv": summary, "l1_loop_history.csv": history,
        "l1_loop_sensitivity.csv": sensitivity, "l1_loop_import_share.csv": chips,
        "l1_loop_productivity.csv": outputs_sweep,
        "l1_loop_draws.csv": draws,
    }
    for name, rows in outputs.items():
        _write(RESULTS / name, rows)
    manifest = {
        "model": "lunar-material to L1 compute and power loop screen",
        "assumptions": asdict(a),
        "sensitivity_ranges": SENSITIVITY_RANGES,
        "draws": {"count": DRAWS, "seed": SEED, "beam_beats_idle": beam_wins,
                  "beam_beats_idle_by_10pct": beam_clear, "idle_beats_beam_by_10pct": idle_clear,
                  "loop_beats_earth_built": loop_wins},
        "artifacts": {f"results/{n}": sha256_file(RESULTS / n) for n in ("l1_loop.md", *outputs)},
        "reproducibility": reproducibility_metadata(REPO_ROOT),
    }
    (RESULTS / "l1_loop_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(report.relative_to(REPO_ROOT))


if __name__ == "__main__":
    main()
