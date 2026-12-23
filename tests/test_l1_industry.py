import math
import unittest
from dataclasses import replace

from lunar_trade.l1_industry import (
    BUILDINGS, GOODS, IndustryAssumptions, best_plan, blockade, build_items, buildings,
    recipes, solve_plan,
)
from lunar_trade.l1_launch import (
    KM_PER_DEGREE, LENGTH_KM, find_transfers, fly, jacobi, surface_state, trim_dv_m_s,
)
from lunar_trade.l1_loop import minimum_l1_launch_speed_km_s


class IndustryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = IndustryAssumptions()
        cls.fab = replace(cls.a, fab_available_year=10.0)
        cls.plan = best_plan(cls.a)
        cls.fab_plan = best_plan(cls.fab)

    def test_metzger_set_mass_and_electronics(self):
        # Table 2: about 7.7 t per set; electronics sum to 390 kg.
        shares = buildings(self.a)
        rates = {"mine": 20.0, "refinery": 4.15, "parts_shop": 4.0, "solar_works": 0.3, "robot_yard": 4.0}
        mass = {n: rates[n] * 8.76 / shares[n].output_t_per_t_year / 2.5 for n in rates}
        self.assertAlmostEqual(sum(mass.values()), 7.675, places=3)
        self.assertAlmostEqual(sum(mass[n] * shares[n].vitamin_share for n in mass), 0.390, places=3)

    def test_every_good_and_joule_balances(self):
        a, plan = self.fab, self.fab_plan
        items, recipe, catalog, dt = build_items(a), recipes(a), buildings(a), plan.step_years
        for t in range(len(plan.built["mine"])):
            run = {n: plan.day_output[n][t] + plan.night_output[n][t] for n in BUILDINGS}
            for good in GOODS:
                made = sum(run[n] for n in BUILDINGS if recipe[n][0] == good)
                made += plan.imports.get(good, [0.0] * (t + 1))[t]
                used = sum(run[n] * recipe[n][1].get(good, 0.0) for n in BUILDINGS)
                used += sum(plan.built[n][t] * bill.get(good, 0.0) for n, (_, bill, _) in items.items())
                self.assertLessEqual(used, made + 1e-5 * max(1.0, made))
            self.assertLessEqual(sum(v[t] for v in plan.imports.values()), a.earth_imports_t_per_year * dt + 1e-4)
            night_mwh = sum(plan.night_output[n][t] * catalog[n].kwh_per_kg for n in BUILDINGS)
            beamed = plan.stocks["beam_sats"][t] * a.beam_efficiency * 0.5 * 8760 * dt
            self.assertLessEqual(night_mwh, beamed * (1 + 1e-6) + 1e-2)

    def test_nothing_reaches_l1_before_the_driver(self):
        before = round(self.plan.driver_year / self.plan.step_years)
        self.assertEqual(sum(self.plan.built["compute"][:before]), 0.0)
        self.assertGreaterEqual(self.plan.stocks["driver"][before], 4_999.9)

    def test_import_ceiling_without_fab(self):
        # 5,000 t/y of vitamins at 2 t/MW, 7-year satellites: 17.5 GW at most.
        self.assertLess(self.plan.compute_mw, 17_500.0)

    def test_only_a_fab_survives_an_import_cutoff(self):
        self.assertFalse(blockade(self.a, self.plan, cut_year=20.0).feasible)
        self.assertTrue(blockade(self.fab, self.fab_plan, cut_year=20.0).feasible)

    def test_extra_options_never_hurt(self):
        year = self.plan.driver_year
        no_beam = solve_plan(replace(self.a, beam_available=False), driver_year=year)
        self.assertGreaterEqual(self.plan.compute_mw_years, no_beam.compute_mw_years * (1 - 1e-6))
        self.assertGreaterEqual(self.fab_plan.compute_mw_years, self.plan.compute_mw_years * (1 - 1e-6))

    def test_finer_steps_agree(self):
        fine = solve_plan(self.a, driver_year=self.plan.driver_year, step_years=0.25)
        self.assertLess(abs(fine.compute_mw_years / self.plan.compute_mw_years - 1.0), 0.05)

    def test_rejects_bad_inputs(self):
        for change in ({"slowdown": 0.0}, {"vitamin_multiplier": 10.0}, {"sunlit_fraction": 1.0}):
            with self.assertRaises(ValueError):
                replace(self.a, **change)


class LaunchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.near = find_transfers(2.34, "east", longitudes=(-51.0, -47.0))[0]
        cls.far = find_transfers(2.34, "east", longitudes=(-152.0, -148.0))[0]

    def test_energy_is_conserved_and_sets_arrival_speed(self):
        start = surface_state(self.near.site_longitude_deg, 2.34, "east")
        _, end, _ = fly(self.near.site_longitude_deg, 2.34, "east")
        self.assertAlmostEqual(jacobi(start), jacobi(end), places=6)
        self.assertLess(abs(end[1]) * LENGTH_KM, 1.0)
        # The rotating-frame energy above the L1 floor is the arrival speed.
        expected = 1e3 * math.sqrt(2.34**2 - minimum_l1_launch_speed_km_s() ** 2)
        self.assertAlmostEqual(self.near.arrival_speed_m_s, expected, delta=5.0)

    def test_near_side_loops_and_far_side_goes_direct(self):
        self.assertTrue(self.near.near_side)
        self.assertGreater(self.near.l1_elevation_deg, 30.0)
        self.assertEqual(self.near.lunar_flybys, 1)
        self.assertFalse(self.far.near_side)
        self.assertLess(self.far.l1_elevation_deg, 0.0)
        self.assertEqual(self.far.lunar_flybys, 0)
        self.assertLess(self.far.flight_days, 2.0)

    def test_steering_is_small_when_tracked(self):
        trim = trim_dv_m_s(self.near, correction_hours=(6.0, 48.0, 120.0), speed_sigma_m_s=0.1,
                           position_sigma_km=0.01, angle_sigma_mrad=0.1, navigation_sigma_m_s=0.01)
        self.assertLess(trim["trim_p95_m_s"], 5.0)
        self.assertLess(trim["miss_p95_km"], 50.0)
        self.assertAlmostEqual(KM_PER_DEGREE, 30.32, places=2)


if __name__ == "__main__":
    unittest.main()
