import math
import unittest
from dataclasses import replace

import numpy as np

from lunar_trade.beam_safety import (
    Lines, optical_depth, safe_slot, spot_m, standard_atmosphere, suns,
)
from lunar_trade.l1_industry import (
    BUILDINGS, GOODS, SATELLITES, TRADED, IndustryAssumptions, best_plan, blockade, build_items,
    buildings, packets, payload_fraction, recipes, solve_plan, tug_service,
)
from lunar_trade.l1_launch import (
    KM_PER_DEGREE, LENGTH_KM, find_transfers, fly, jacobi, stray_fates, surface_state, trim_dv_m_s,
)
from lunar_trade.l1_loop import minimum_l1_launch_speed_km_s


class IndustryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = IndustryAssumptions()
        cls.fab = replace(cls.a, machine_fab_year=10.0, compute_fab_year=15.0,
                          compute_fab_output_t_per_t_year=0.1)
        cls.plan = best_plan(cls.a)
        cls.fab_plan = best_plan(cls.fab)

    def test_metzger_set_mass_and_electronics(self):
        # Table 2: about 7.7 t per set; electronics sum to 390 kg.
        shares = buildings(self.a)
        rates = {"mine": 20.0, "refinery": 4.15, "parts_shop": 4.0, "solar_works": 0.3, "robot_yard": 4.0}
        mass = {n: rates[n] * 8.76 / shares[n].output_t_per_t_year / 2.5 for n in rates}
        self.assertAlmostEqual(sum(mass.values()), 7.675, places=3)
        self.assertAlmostEqual(sum(mass[n] * shares[n].chip_share for n in mass), 0.390, places=3)

    def test_goods_balance_on_the_moon_and_at_l1(self):
        a, plan = self.fab, self.fab_plan
        items, recipe, tug = build_items(a), recipes(a), tug_service(a)
        burn, catch = payload_fraction(a, caught=False), payload_fraction(a, caught=True)
        for t in range(len(plan.built["mine"])):
            run = {n: plan.day_output[n][t] + plan.night_output[n][t] for n in BUILDINGS}
            own = sum(v[t] for v in plan.self_stopped.values())
            towed = sum(v[t] for v in plan.tug_caught.values())
            for good in GOODS:
                sent = plan.self_stopped[good][t] + plan.tug_caught[good][t] if good in TRADED else 0.0
                made = sum(run[n] for n in BUILDINGS if recipe[n][0] == good)
                made += plan.surface_imports[good][t] if good in TRADED else 0.0
                used = sent + sum(run[n] * recipe[n][1].get(good, 0.0) for n in BUILDINGS)
                used += sum(plan.built[n][t] * bill.get(good, 0.0)
                            for n, (_, bill, _) in items.items() if n not in SATELLITES)
                if good == "refined":
                    used += own * (1 / burn - 1) + towed * (1 / catch - 1)
                self.assertLessEqual(used, made + 1e-5 * max(1.0, made))
                if good not in TRADED:
                    continue
                here = sent * (1 - a.miss_rate) + plan.l1_imports[good][t]
                need = sum(plan.built[n][t] * items[n][1].get(good, 0.0) for n in SATELLITES)
                if good == "refined":
                    need += tug.propellant_t_per_t * (
                        towed / catch * (1 - a.miss_rate) + (own / burn + towed / catch) * a.miss_rate * a.chase_multiple)
                self.assertLessEqual(need, here + 1e-5 * max(1.0, here))

    def test_earth_budget_energy_and_laser_cap(self):
        a, plan, catalog = self.fab, self.fab_plan, buildings(self.fab)
        for t in range(len(plan.built["mine"])):
            emleo = sum(v[t] for v in plan.surface_imports.values()) * a.emleo_per_surface_t
            emleo += sum(v[t] for v in plan.l1_imports.values()) * a.emleo_per_l1_t
            self.assertLessEqual(emleo, a.earth_emleo_t_per_year * plan.step_years + 1e-3)
            night = sum(plan.night_output[n][t] * catalog[n].kwh_per_kg for n in BUILDINGS)
            beamed = plan.stocks["beam_sats"][t] * a.beam_efficiency * 0.5 * 8760 * plan.step_years
            self.assertLessEqual(night, beamed * (1 + 1e-6) + 1e-2)
            self.assertLessEqual(plan.stocks["beam_sats"][t] * a.laser_efficiency, a.laser_cap_mw * (1 + 1e-6))

    def test_satellite_chips_skip_the_moon(self):
        self.assertLess(sum(self.plan.surface_imports["compute_chips"]), 1.0)
        self.assertGreater(sum(self.plan.l1_imports["compute_chips"]), 100_000.0)

    def test_nothing_leaves_before_the_driver(self):
        before = round(self.plan.driver_year / self.plan.step_years)
        self.assertEqual(sum(packets(self.a, self.plan)[:before]), 0.0)
        self.assertGreaterEqual(self.plan.stocks["driver"][before], 4_999.9)

    def test_import_ceiling_without_fab(self):
        # Every EMLEO tonne as chips at L1, 2 t/MW, 7-year satellites.
        self.assertLess(self.plan.compute_mw, 9_480 / 1.5 / 2.0 * 7.0)

    def test_machine_chips_save_industry_and_compute_chips_save_compute(self):
        machine = replace(self.a, machine_fab_year=10.0)
        part = blockade(machine, best_plan(machine), cut_year=20.0)
        both = blockade(self.fab, self.fab_plan, cut_year=20.0)
        self.assertFalse(blockade(self.a, self.plan, cut_year=20.0).feasible)
        self.assertTrue(part.feasible)
        self.assertLess(part.compute_mw, 0.4 * part.stocks["compute"][0])
        self.assertGreater(both.compute_mw, 2.0 * part.compute_mw)

    def test_extra_options_never_hurt(self):
        year = self.plan.driver_year
        for change in ({"laser_cap_mw": 0.0}, {"tugs_catch_packets": False}, {"miss_rate": 0.01}):
            worse = solve_plan(replace(self.a, **change), driver_year=year)
            self.assertGreaterEqual(self.plan.compute_mw_years, worse.compute_mw_years * (1 - 1e-6))

    def test_tug_service_by_hand(self):
        # 1 t tug, 50 kW, 50% efficient, 15 km/s: 3.33 N. Three tug-loads of 283 m/s.
        service = tug_service(self.a)
        seconds = 3 * 1_000 * 283 / (2 * 0.5 * 50_000 / 15_000)
        self.assertAlmostEqual(service.cycle_days, seconds / 86_400, places=6)
        self.assertAlmostEqual(service.propellant_t_per_t, 3 * 0.283 / 15, places=9)

    def test_finer_steps_agree(self):
        fine = solve_plan(self.a, driver_year=self.plan.driver_year, step_years=0.25)
        self.assertLess(abs(fine.compute_mw_years / self.plan.compute_mw_years - 1.0), 0.05)

    def test_rejects_bad_inputs(self):
        for change in ({"slowdown": 0.0}, {"chip_multiplier": 10.0}, {"sunlit_fraction": 1.0},
                       {"miss_rate": 1.0}):
            with self.assertRaises(ValueError):
                replace(self.a, **change)


class BeamSafetyTests(unittest.TestCase):
    def test_standard_atmosphere(self):
        for height, kelvin, pascal in ((0, 288.15, 101_325), (11, 216.77, 22_700), (20, 216.65, 5_529),
                                       (50, 270.65, 79.78)):
            warm, pressure = standard_atmosphere(height)
            self.assertAlmostEqual(warm, kelvin, delta=0.1)
            self.assertAlmostEqual(pressure * 101_325 / pascal, 1.0, delta=0.005)

    def test_line_area_matches_the_gas_column(self):
        # Integrated over wavenumber, absorption is line strength times molecules.
        line = Lines(*(np.array([x]) for x in (13_142.58, 8.9e-24, 0.05, 0.0, 0.0, 0.0)), 0.03199)
        grid = np.arange(13_122.6, 13_162.6, 0.002)
        area = optical_depth("o2", line, grid, layers=40).sum() * 0.002
        molecules = 0.2095 * 101_325 / 9.80665 / 0.0289644 * 6.02214e23 * 1e-4
        # Colder air strengthens this zero-energy line by up to 296/217.
        self.assertGreater(area, 1.0 * 8.9e-24 * molecules)
        self.assertLess(area, 1.37 * 8.9e-24 * molecules)

    def test_safe_slot_edges(self):
        grid = np.linspace(0.0, 10.0, 1_001) + 10_000.0
        slot = safe_slot(grid, 50.0 * np.exp(-((grid - 10_005.0) ** 2)))
        self.assertAlmostEqual(slot.high - slot.wavenumber, math.sqrt(math.log(50 / math.log(1e6))), delta=0.02)
        with self.assertRaises(ValueError):
            safe_slot(grid, np.ones_like(grid))

    def test_lens_rule(self):
        self.assertAlmostEqual(spot_m(1.07e-6, 3.26e8, 1.0), 851.1, places=1)
        one = suns(1e9, 0.761e-6, 3.2e8, 1.0)
        self.assertAlmostEqual(suns(1e9, 0.761e-6, 3.2e8, 10.0) / one, 100.0, places=6)
        self.assertAlmostEqual(suns(1e9, 0.761e-6, 3.2e8, 1.0, linked_lenses=100) / one, 100.0, places=6)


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

    def test_stray_shares_add_up(self):
        fate = stray_fates(self.near, samples=12, days=60.0)
        self.assertGreater(fate["passes_within_1000_km_of_l1"], 0.0)
        self.assertAlmostEqual(
            fate["hits_moon"] + fate["leaves_earth_moon_space"] + fate["still_loose"], 1.0)


if __name__ == "__main__":
    unittest.main()
