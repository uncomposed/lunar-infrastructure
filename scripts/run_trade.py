#!/usr/bin/env python3
"""Run the coarse lunar architecture screen and write auditable outputs."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lunar_trade import config
from lunar_trade.models import ScreenResult
from lunar_trade.physics import packet_interface
from lunar_trade.search import (
    build_candidate_catalog,
    evaluate_catalog,
    pareto_front,
    select_architectural_solutions,
)


CSV_FIELDS = (
    "candidate_id",
    "family",
    "source_class",
    "semi_major_axis_km",
    "eccentricity",
    "inclination_deg",
    "perilune_altitude_km",
    "apolune_altitude_km",
    "period_hours",
    "orbits_per_lunar_rotation",
    "near_track_passes_per_month",
    "normalized_useful_packets_per_month",
    "muzzle_speed_km_s",
    "packet_aligned_one_burn_dv_m_s",
    "packet_continuous_dv_p50_m_s",
    "packet_continuous_dv_p95_m_s",
    "packet_planned_burn_count",
    "packet_phase_feasible_fraction",
    "packet_wait_p50_days",
    "packet_wait_p95_days",
    "packet_propellant_fraction_p50",
    "packet_propellant_fraction_p95",
    "packet_useful_fraction",
    "driver_energy_kwh_per_useful_kg",
    "tli_one_way_dv_m_s_vinf_0_6",
    "tli_one_way_dv_m_s_vinf_0_8",
    "tli_one_way_dv_m_s_vinf_1_0",
    "tether_return_feasible",
    "tether_length_km",
    "tether_tip_speed_km_s",
    "tether_tip_acceleration_m_s2",
    "terminal_speed_m_s",
    "feasible",
    "rejection_reasons",
    "repeat_ground_track_claim",
    "stability_evidence",
    "source_url",
    "notes",
)


def result_row(result: ScreenResult) -> dict[str, object]:
    tether = result.tether_return
    return {
        "candidate_id": result.orbit.candidate_id,
        "family": result.orbit.family,
        "source_class": result.orbit.source_class,
        "semi_major_axis_km": result.orbit.semi_major_axis_km,
        "eccentricity": result.orbit.eccentricity,
        "inclination_deg": result.orbit.inclination_deg,
        "perilune_altitude_km": result.perilune_altitude_km,
        "apolune_altitude_km": result.apolune_altitude_km,
        "period_hours": result.orbital_period_hours,
        "orbits_per_lunar_rotation": result.orbit.orbits_per_lunar_rotation,
        "near_track_passes_per_month": result.near_track_passes_per_month,
        "normalized_useful_packets_per_month": result.normalized_useful_packets_per_month,
        "muzzle_speed_km_s": result.packet.muzzle_speed_km_s,
        "packet_aligned_one_burn_dv_m_s": result.packet.aligned_one_burn_dv_m_s,
        "packet_continuous_dv_p50_m_s": result.packet.continuous_dv_p50_m_s,
        "packet_continuous_dv_p95_m_s": result.packet.continuous_dv_p95_m_s,
        "packet_planned_burn_count": result.packet.planned_burn_count,
        "packet_phase_feasible_fraction": result.packet.phase_feasible_fraction,
        "packet_wait_p50_days": result.packet.rendezvous_wait_p50_days,
        "packet_wait_p95_days": result.packet.rendezvous_wait_p95_days,
        "packet_propellant_fraction_p50": result.packet.propellant_fraction_p50,
        "packet_propellant_fraction_p95": result.packet.propellant_fraction_p95,
        "packet_useful_fraction": result.packet.useful_fraction,
        "driver_energy_kwh_per_useful_kg": result.packet.driver_energy_kwh_per_useful_kg,
        "tli_one_way_dv_m_s_vinf_0_6": result.tli.one_way_dv_m_s_by_vinf[0.6],
        "tli_one_way_dv_m_s_vinf_0_8": result.tli.one_way_dv_m_s_by_vinf[0.8],
        "tli_one_way_dv_m_s_vinf_1_0": result.tli.one_way_dv_m_s_by_vinf[1.0],
        "tether_return_feasible": tether.feasible,
        "tether_length_km": tether.tether_length_km,
        "tether_tip_speed_km_s": tether.tip_speed_km_s,
        "tether_tip_acceleration_m_s2": tether.tip_acceleration_m_s2,
        "terminal_speed_m_s": tether.terminal_speed_m_s,
        "feasible": result.feasible,
        "rejection_reasons": "; ".join(result.rejection_reasons),
        "repeat_ground_track_claim": result.orbit.repeat_ground_track_claim,
        "stability_evidence": result.orbit.stability_evidence,
        "source_url": result.orbit.source_url,
        "notes": result.orbit.notes,
    }


def write_csv(path: Path, results: list[ScreenResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=CSV_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        for result in results:
            writer.writerow(result_row(result))


def write_packet_wait_sensitivity(
    path: Path,
    all_results: list[ScreenResult],
    solutions: dict[str, ScreenResult],
) -> None:
    by_id = {result.orbit.candidate_id: result for result in all_results}
    selected_ids = {
        result.orbit.candidate_id for result in solutions.values()
    }
    selected_ids.update(
        result.orbit.candidate_id
        for result in all_results
        if result.orbit.source_class == "published"
    )
    fields = (
        "candidate_id",
        "max_wait_days",
        "phase_feasible_fraction",
        "planned_burn_count",
        "dv_p50_m_s",
        "dv_p95_m_s",
        "propellant_fraction_p95",
        "selected_wait_p50_days",
        "selected_wait_p95_days",
    )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for candidate_id in sorted(selected_ids):
            result = by_id[candidate_id]
            rp = config.MOON_RADIUS_KM + result.perilune_altitude_km
            ra = config.MOON_RADIUS_KM + result.apolune_altitude_km
            for wait_limit in (1.0, 3.0, 7.0, 14.0, 30.0):
                packet = packet_interface(
                    rp, ra, max_wait_days=wait_limit
                )
                writer.writerow(
                    {
                        "candidate_id": candidate_id,
                        "max_wait_days": wait_limit,
                        "phase_feasible_fraction": packet.phase_feasible_fraction,
                        "planned_burn_count": packet.planned_burn_count,
                        "dv_p50_m_s": packet.continuous_dv_p50_m_s,
                        "dv_p95_m_s": packet.continuous_dv_p95_m_s,
                        "propellant_fraction_p95": packet.propellant_fraction_p95,
                        "selected_wait_p50_days": packet.rendezvous_wait_p50_days,
                        "selected_wait_p95_days": packet.rendezvous_wait_p95_days,
                    }
                )


def solution_table_row(label: str, result: ScreenResult) -> str:
    tether = result.tether_return
    return (
        f"| {label.replace('_', ' ').title()} | `{result.orbit.candidate_id}` | "
        f"{result.perilune_altitude_km:.0f} × {result.apolune_altitude_km:.0f} | "
        f"{result.orbit.orbits_per_lunar_rotation:.1f} | "
        f"{result.near_track_passes_per_month} | "
        f"{result.packet.continuous_dv_p95_m_s:.1f} | "
        f"{100.0 * result.packet.propellant_fraction_p95:.2f}% | "
        f"{result.packet.rendezvous_wait_p95_days:.1f} | "
        f"{result.tli.ranking_one_way_dv_m_s:.0f} | "
        f"{tether.tether_length_km:.0f} / {tether.tip_speed_km_s:.2f} |"
    )


def write_summary(
    path: Path,
    all_results: list[ScreenResult],
    pareto: list[ScreenResult],
    solutions: dict[str, ScreenResult],
) -> None:
    source_counts: dict[str, int] = {}
    feasible_counts: dict[str, int] = {}
    for result in all_results:
        source_counts[result.orbit.source_class] = source_counts.get(result.orbit.source_class, 0) + 1
        if result.feasible:
            feasible_counts[result.orbit.source_class] = feasible_counts.get(result.orbit.source_class, 0) + 1

    lines = [
        "# Coarse lunar architecture solutions",
        "",
        "This is an analytic screening result, not a high-fidelity trajectory solution.",
        "Generated RGT rows are exact two-body resonances only and require full-potential",
        "differential correction before their repeat behavior or stationkeeping can be claimed.",
        "",
        "## Run accounting",
        "",
        f"- Evaluated candidates: {len(all_results)}",
        f"- Feasible under coarse gates: {sum(r.feasible for r in all_results)}",
        f"- Nondominated feasible candidates: {len(pareto)}",
        f"- Source counts: {source_counts}",
        f"- Feasible source counts: {feasible_counts}",
        "",
        "## Representative solutions",
        "",
        r"| Selection rule | Candidate | Perilune × apolune (km) | Orbits/month | Near-track passes/month* | Packet P95 Δv (m/s), 2 burns | P95 propellant | P95 wait (days) | One-way TLI Δv at 0.8 km/s \(v_\infty\) (m/s) | Tether length (km) / tip speed (km/s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, result in solutions.items():
        lines.append(solution_table_row(label, result))
    lines.extend(
        [
            "",
            "*Near-track passes are an optimistic geometric upper bound inside a "
            f"{config.SITE_CORRIDOR_RADIUS_KM:.0f} km surface corridor. They are not solved mass-driver-to-hub rendezvous windows.",
            "",
            "## Published anchors",
            "",
            "These rows keep the generated-seed optimizer tied to states that have actually appeared in the literature.",
            "",
            "| Candidate | Evidence | Perilune × apolune (km) | Near-track passes/month* | Aligned one-burn Δv | Continuous P95 Δv, 2 burns | P95 propellant | P95 wait | One-way TLI Δv | Tether length / tip speed |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for result in all_results:
        if result.orbit.source_class != "published":
            continue
        tether = result.tether_return
        lines.append(
            f"| `{result.orbit.candidate_id}` | {result.orbit.stability_evidence} | "
            f"{result.perilune_altitude_km:.0f} × {result.apolune_altitude_km:.0f} | "
            f"{result.near_track_passes_per_month} | {result.packet.aligned_one_burn_dv_m_s:.1f} m/s | "
            f"{result.packet.continuous_dv_p95_m_s:.1f} m/s | "
            f"{100.0 * result.packet.propellant_fraction_p95:.2f}% | "
            f"{result.packet.rendezvous_wait_p95_days:.1f} d | "
            f"{result.tli.ranking_one_way_dv_m_s:.0f} | "
            f"{tether.tether_length_km:.0f} km / {tether.tip_speed_km_s:.2f} km/s |"
        )
    lines.extend(
        [
            "",
            "## First architectural reading",
            "",
            r"1. The low-orbit region buys cadence but leaves a roughly 0.8 km/s one-way TLI burn in the illustrative 0.8 km/s \(v_\infty\) case.",
            "2. Continuous production changes the operational answer from one burn to two: phasing-orbit insertion at the first apolune, followed by facility-orbit matching at a later apolune conjunction.",
            "3. The published 73-cycle orbit remains a useful compromise anchor: 8 near-track passes/month, 57.7 m/s P95 two-burn phasing Δv, a 4.4-day P95 wait, and 403 m/s TLI Δv.",
            "4. The generated 95-cycle, 100 × 4,922 km seed retains its compromise position: 10 near-track passes, 18.8 m/s P95 two-burn Δv, 0.83% P95 propellant, and 400 m/s TLI Δv—but its minimum-Δv solutions use nearly the full 30-day wait allowance.",
            "5. A new packet-first region appears near 144 cycles and 100 × 2,864 km: 14 near-track passes, 15.7 m/s P95 packet Δv, and 492 m/s TLI Δv.",
            "6. Continuous phasing removes the apparent advantage of the extreme 8-cycle orbit. The TLI-first feasible boundary moves to 12 cycles, where packet P95 Δv has risen to 96.5 m/s despite an aligned lower bound of only 3.4 m/s.",
            "7. Low perilune remains valuable twice: it keeps the return tether short and preserves packet cleanup performance while apolune is raised. The new finite optimum comes from phasing authority and wait time, not from the aligned burn alone.",
            "8. The phasing optimizer is Δv-first, so many P95 waits sit on the 30-day ceiling. Steady-state mass throughput can continue, but in-flight packet inventory, navigation load, and conjunction management scale approximately with launch rate × wait time.",
            "",
            "The 1/3/7/14/30-day trade for every promoted and published case is written to `packet_wait_sensitivity.csv`.",
            "",
            "## Interpretation rules",
            "",
            "- Published candidates are evidence anchors, not automatically KAT-targeted solutions.",
            "- Maintained circular controls require measured stationkeeping.",
            "- Generated RGT rows in this table remain analytic seeds. Numerical results for promoted 95/144-cycle cases are reported separately in `high_fidelity_summary.md`.",
            "- The NRHO-like row is a two-body comparison placeholder and must not be treated as a physical NRHO.",
            "- Packet transfer samples all facility phases and uses two planned apolune burns: phasing-orbit insertion and facility-orbit match.",
            "- The aligned one-burn value is retained only as a lower bound; continuous launching makes exact alignment a measure-zero event.",
            "- Tether return assumes a vertical tip at hub perilune with a retrograde release; no tether taper, libration, fatigue, or hub momentum restoration is yet modeled.",
            "",
            "## High-fidelity promotion gate",
            "",
            "Current status of the promotion gate:",
            "",
            "1. **Partial:** KAT position-return single shooting exists; no full-state periodic correction yet.",
            "2. **Partial:** GRGM1200B degree 50 plus DE440 Earth/Sun and 12-month propagation exist; terrain is not included.",
            "3. **Partial:** event-triggered perilune maintenance produces Δv/year; apsidal and ground-track phase control remain unsolved.",
            "4. **Open:** fixed-rail packet launch and rendezvous with the orbital hub/staging node must be solved against the numerical station ephemeris; packets do not catch the tether tip.",
            "5. **Open:** six-degree-of-freedom tether release and momentum-cycle closure.",
            "6. **Open:** dispersion, missed-burn, navigation, and gravity-field-clone robustness tests.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(exist_ok=True)
    results = evaluate_catalog(build_candidate_catalog())
    pareto = pareto_front(results)
    solutions = select_architectural_solutions(results)
    write_csv(results_dir / "all_candidates.csv", results)
    write_csv(results_dir / "pareto_candidates.csv", pareto)
    write_packet_wait_sensitivity(
        results_dir / "packet_wait_sensitivity.csv", results, solutions
    )
    write_summary(
        results_dir / "architectural_solutions.md", results, pareto, solutions
    )
    print(f"evaluated={len(results)} feasible={sum(r.feasible for r in results)} pareto={len(pareto)}")
    for label, result in solutions.items():
        print(
            f"{label}: {result.orbit.candidate_id} "
            f"hp={result.perilune_altitude_km:.0f}km "
            f"ha={result.apolune_altitude_km:.0f}km "
            f"passes={result.near_track_passes_per_month} "
            f"packet_p95_dv={result.packet.continuous_dv_p95_m_s:.1f}m/s "
            f"tli={result.tli.ranking_one_way_dv_m_s:.0f}m/s"
        )


if __name__ == "__main__":
    main()
