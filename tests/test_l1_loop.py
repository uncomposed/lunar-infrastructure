import csv
import hashlib
import json
import math
from pathlib import Path
import unittest

from lunar_trade.l1_loop import (
    NIGHT_OPTIONS,
    L1LoopAssumptions,
    beam_break_even_orbital_t_per_mw,
    best_loop,
    diffraction_spot_m,
    earth_built_rival_mw,
    import_limited_compute_ceiling_mw,
    l1_distance_from_moon_km,
    minimum_l1_launch_speed_km_s,
    night_power_options,
    overtake_year,
    simulate_loop,
    with_value,
)
from lunar_trade.lifecycle import LifecycleAssumptions

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"


class L1LoopTests(unittest.TestCase):
    def setUp(self) -> None:
        self.a = L1LoopAssumptions()

    def test_l1_geometry_and_launch_energy(self) -> None:
        self.assertAlmostEqual(l1_distance_from_moon_km(), 58_019, delta=30)
        # Below two-body lunar escape (2.376 km/s), near Roesler's 2.34 km/s.
        self.assertGreater(minimum_l1_launch_speed_km_s(), 2.30)
        self.assertLess(minimum_l1_launch_speed_km_s(), 2.34)
        self.assertAlmostEqual(diffraction_spot_m(1e-6, 1e7, 1.0), 24.4)

    def test_import_ledger_closes_for_every_night_option(self) -> None:
        for option in NIGHT_OPTIONS:
            result = simulate_loop(self.a, night_option=option, grow_years=6.0)
            self.assertLess(result.max_import_balance_error_t, 1e-8)
            base = 1.0 + self.a.load_mw_per_industry_t * self.a.solar_t_per_mw
            expected = self.a.seed_industry_t * base + 30.0 * self.a.earth_imports_t_per_year
            self.assertAlmostEqual(result.final.cumulative_imports_t, expected, delta=1e-5)
            for row in result.history:
                self.assertGreaterEqual(row.compute_mw, 0.0)
                self.assertGreaterEqual(row.cumulative_surplus_goods_t, -1e-9)
                self.assertLessEqual(row.night_covered_industry_t, row.industry_t + 1e-9)

    def test_compute_never_exceeds_import_ceiling(self) -> None:
        for share in (0.01, 0.05, 0.3):
            a = with_value(self.a, "compute_import_fraction", share)
            result = best_loop(a, night_option="idle", step_years=0.2)
            self.assertLess(result.final.compute_mw, import_limited_compute_ceiling_mw(a))

    def test_fully_imported_satellites_lose_to_earth_built_rival(self) -> None:
        a = with_value(self.a, "compute_import_fraction", 1.0)
        result = best_loop(a, night_option="idle", step_years=0.2)
        self.assertLess(result.final.compute_mw, earth_built_rival_mw(a, result)[-1])
        self.assertTrue(math.isinf(overtake_year(a, result)))

    def test_rival_matches_constant_rate_closed_form(self) -> None:
        result = simulate_loop(self.a, grow_years=0.0, step_years=0.01)
        first, last = result.history[0], result.history[-1]
        rival = earth_built_rival_mw(self.a, result)
        life, per_mw = self.a.compute_life_years, self.a.compute_t_per_mw
        rate = (last.cumulative_emleo_t - first.cumulative_emleo_t) / 30.0 / per_mw
        decay = math.exp(-30.0 / life)
        closed = first.cumulative_emleo_t / per_mw * decay + rate * life * (1.0 - decay)
        self.assertAlmostEqual(rival[-1] / closed, 1.0, delta=0.02)

    def test_beam_break_even_is_a_tie(self) -> None:
        tied = with_value(
            self.a, "beam_orbital_t_per_mw_electric", beam_break_even_orbital_t_per_mw(self.a)
        )
        mass = {o.name: o.hardware_t_per_mw for o in night_power_options(tied)}
        self.assertAlmostEqual(mass["beam"], mass["idle"])
        reference = {o.name: o.hardware_t_per_mw for o in night_power_options(self.a)}
        self.assertLess(reference["beam"], reference["fission"])
        self.assertLess(reference["fission"], reference["battery"])

    def test_time_step_convergence(self) -> None:
        coarse = best_loop(self.a, night_option="idle", step_years=0.1).final.compute_mw
        fine = best_loop(self.a, night_option="idle", step_years=0.025).final.compute_mw
        self.assertAlmostEqual(coarse / fine, 1.0, delta=0.01)

    def test_transport_inputs_match_published_lifecycle_row(self) -> None:
        self.assertEqual(LifecycleAssumptions().oxygen_shuttle_payload_t, 500.0)
        with (RESULTS / "lifecycle_end_to_end.csv").open(encoding="utf-8") as stream:
            row = next(
                r for r in csv.DictReader(stream)
                if r["architecture"] == "reusable lander + lunar LOX at LEO"
                and float(r["inbound_equipment_t_per_year"]) == 500.0
            )
        self.assertAlmostEqual(
            float(row["annual_earth_origin_mass_to_leo_t"]) / 500.0,
            self.a.emleo_per_surface_t, delta=0.002,
        )
        self.assertAlmostEqual(
            float(row["initial_earth_origin_mass_to_leo_t"]) * 10.0,
            self.a.transport_capital_emleo_t, delta=10.0,
        )

    def test_invalid_inputs_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            L1LoopAssumptions(sunlit_fraction=0.0)
        with self.assertRaises(ValueError):
            L1LoopAssumptions(l1_insertion_and_correction_dv_m_s=10_000.0)
        with self.assertRaises(ValueError):
            simulate_loop(self.a, night_option="wishful")

    def test_published_artifacts_match_manifest(self) -> None:
        manifest = json.loads((RESULTS / "l1_loop_manifest.json").read_text(encoding="utf-8"))
        for name, digest in manifest["artifacts"].items():
            self.assertEqual(hashlib.sha256((REPO_ROOT / name).read_bytes()).hexdigest(), digest)


if __name__ == "__main__":
    unittest.main()
