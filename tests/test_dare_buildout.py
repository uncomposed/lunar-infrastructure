import csv
import math
from pathlib import Path
import unittest

from lunar_trade.dare_buildout import (
    DareBuildoutAssumptions,
    buildout_cadence_screen,
    buildout_phases,
    initial_tether_capital,
    lander_lox_tanker_ledger,
    lower_terminal_trade,
    oxygen_plant_screen,
    same_pass_phasing_screen,
    shuttle_exchange_ledger,
    shuttle_return_sensitivity,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS = REPO_ROOT / "results"


class DareBuildoutTests(unittest.TestCase):
    def test_40t_shuttle_and_four_port_mass_ledgers_close(self) -> None:
        row = shuttle_exchange_ledger()
        self.assertAlmostEqual(
            row.shuttle_dry_t + row.earth_fuel_t + row.lunar_lox_loaded_at_moon_t,
            row.upper_outbound_mass_t,
            places=12,
        )
        self.assertEqual(row.upper_inbound_mass_t, row.lower_down_exchange_mass_t)
        self.assertEqual(row.lower_up_exchange_mass_t, row.upper_outbound_mass_t)
        self.assertAlmostEqual(row.ideal_tether_energy_residual_gj, 0.0)
        self.assertAlmostEqual(row.ideal_tether_angular_residual_t_km2_s, 0.0)
        self.assertEqual(row.distinct_port_events_per_cycle, 10)
        self.assertAlmostEqual(row.inbound_useful_cargo_t, 31.8719683, delta=1e-6)
        self.assertAlmostEqual(row.net_lox_delivered_to_leo_t, 30.4817027, delta=1e-6)

    def test_reusable_lander_lox_tanker_closes_reference_tanks(self) -> None:
        row = lander_lox_tanker_ledger()
        self.assertTrue(row.reference_tank_capacity_closed)
        self.assertLess(row.maximum_propellant_load_t, row.reference_propellant_capacity_t)
        self.assertAlmostEqual(
            row.total_lunar_lox_production_t,
            row.useful_lox_delivered_to_orbit_t
            + row.lunar_lox_consumed_as_propellant_t,
            places=12,
        )
        self.assertAlmostEqual(row.production_t_per_orbital_lox_t, 2.20633, delta=1e-5)

    def test_earth_arrival_mode_controls_useful_oxygen_delivery(self) -> None:
        rows = {row.return_mode: row for row in shuttle_return_sensitivity()}
        aerocapture = rows["aerocapture_cleanup"]
        full = rows["full_propulsive_leo_capture_sensitivity"]
        self.assertGreater(aerocapture.net_lox_delivered_to_leo_t, 30.0)
        self.assertLess(full.net_lox_delivered_to_leo_t, 12.0)
        self.assertGreater(full.earth_fuel_t, aerocapture.earth_fuel_t)

    def test_nasa_oxygen_train_point_is_reproduced(self) -> None:
        row = oxygen_plant_screen(10.5)
        self.assertEqual(row.train_count, 1)
        self.assertEqual(row.installed_output_t_per_year, 10.5)
        self.assertEqual(row.installed_plant_mass_t, 4.142)
        self.assertEqual(row.plant_operating_power_kw, 21.510)

    def test_cadence_ladder_is_monotonic_and_monthly_reference_closes(self) -> None:
        rows = buildout_cadence_screen()
        by_id = {row.cadence_label: row for row in rows}
        monthly = by_id["monthly"]
        self.assertEqual(monthly.cycles_per_year, 12.0)
        self.assertEqual(monthly.oxygen_train_count, 37)
        self.assertAlmostEqual(monthly.oxygen_plant_power_mw, 0.79587)
        self.assertLess(
            monthly.matched_cycle_tether_power_mw,
            monthly.net_import_tether_power_mw,
        )
        self.assertTrue(math.isnan(monthly.ideal_build_years_from_prior_cadence))
        installed = [row.total_installed_mass_proxy_t for row in rows]
        self.assertEqual(installed, sorted(installed))
        self.assertGreater(by_id["every_orbit"].oxygen_plant_power_mw, 290.0)

    def test_initial_tether_uses_500m_capture_reference_and_hub_bracket(self) -> None:
        row = initial_tether_capital()
        self.assertEqual(row.reference_compliant_payout_m, 500.0)
        self.assertAlmostEqual(row.conservative_fiber_mass_t, 115.795, delta=0.001)
        self.assertAlmostEqual(row.installed_lunar_orbit_reference_t, 294.037, delta=0.001)
        self.assertAlmostEqual(
            row.installed_lunar_orbit_reference_t - row.installed_lunar_orbit_low_t,
            50.0,
        )
        self.assertAlmostEqual(
            row.installed_lunar_orbit_high_t - row.installed_lunar_orbit_reference_t,
            100.0,
        )

    def test_one_spin_later_pickup_is_not_the_same_surface_interface(self) -> None:
        rows = {row.case_id: row for row in same_pass_phasing_screen()}
        combined = rows["coincident_upper_plus_single_20t_lower_pickup"]
        reset = rows["upper_capture_plus_two_10t_lunar_pickups"]
        full = rows["steady_state_40t_four_port_exchange"]
        self.assertEqual(
            combined.conditional_same_pass_status,
            "conditional_with_20t_lower_terminal",
        )
        self.assertAlmostEqual(combined.final_screened_lower_tip_altitude_km, 5.0)
        self.assertEqual(
            reset.conditional_same_pass_status,
            "not_same_site_reference_pickup",
        )
        self.assertAlmostEqual(reset.elapsed_seconds, 169.461, delta=0.001)
        self.assertGreater(reset.final_moon_fixed_groundtrack_shift_km, 280.0)
        self.assertGreater(reset.final_lower_tip_relative_speed_m_s, 250.0)
        self.assertEqual(full.conditional_same_pass_status, "not_closed_with_current_single_terminal")
        self.assertGreater(full.final_screened_lower_tip_altitude_km, 45.0)

    def test_larger_lower_terminal_buys_events_with_large_rotor_penalty(self) -> None:
        rows = {row.handled_mass_t: row for row in lower_terminal_trade()}
        self.assertEqual(rows[10.0].lower_events_full_exchange_cycle, 8)
        self.assertEqual(rows[20.0].lower_events_full_exchange_cycle, 4)
        self.assertGreater(
            rows[20.0].conservative_loaded_rotor_mass_t,
            1.8 * rows[10.0].conservative_loaded_rotor_mass_t,
        )

    def test_staged_destination_mass_retains_20t_and_100t_boundaries(self) -> None:
        rows = {row.phase_id: row for row in buildout_phases()}
        self.assertEqual(rows["prospecting"].cumulative_destination_payload_t, 20.0)
        self.assertEqual(rows["risk_reduction_100t"].cumulative_destination_payload_t, 100.0)
        self.assertEqual(rows["risk_reduction_100t"].oxygen_capacity_t_per_year, 21.0)
        self.assertAlmostEqual(
            rows["initial_tether_monthly"].cumulative_destination_payload_t,
            612.8004,
            delta=0.001,
        )


class DareBuildoutArtifactTests(unittest.TestCase):
    def test_generated_artifacts_exist_and_risk_allocation_sums_to_100t(self) -> None:
        expected = (
            "dare_buildout_architecture.md",
            "dare_buildout_manifest.json",
            "dare_buildout_phases.csv",
            "dare_buildout_cadence.csv",
            "dare_shuttle_40t_exchange.csv",
            "dare_lox_lander_tanker.csv",
            "dare_same_pass_phasing.csv",
            "dare_lower_terminal_trade.csv",
            "dare_initial_tether_capital.csv",
            "dare_risk_reduction_allocation.csv",
            "dare_shuttle_return_sensitivity.csv",
        )
        for name in expected:
            self.assertTrue((RESULTS / name).is_file(), name)
        with (RESULTS / "dare_risk_reduction_allocation.csv").open(
            newline="", encoding="utf-8"
        ) as handle:
            rows = list(csv.DictReader(handle))
        self.assertAlmostEqual(sum(float(row["payload_t"]) for row in rows), 100.0)

    def test_report_keeps_assumptions_and_stopping_rules_explicit(self) -> None:
        report = (RESULTS / "dare_buildout_architecture.md").read_text(
            encoding="utf-8"
        )
        for required in (
            "5% loss",
            "50/100/200 t hub bracket",
            "Can two lunar pickups",
            "Audit, falsification tests, and stopping rules",
            "not a measured efficiency",
        ):
            self.assertIn(required, report)


if __name__ == "__main__":
    unittest.main()
