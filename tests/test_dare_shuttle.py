import unittest

from lunar_trade.dare_shuttle import (
    evaluate_dare_ports,
    evaluate_tether_structure,
    far_field_redirect_dv_m_s,
    four_port_specific_ledger,
    rescue_orbit_trade,
    shuttle_utilization_trade,
)


class DareShuttleTradeTests(unittest.TestCase):
    def test_reference_asymmetric_ports_match_both_interfaces(self) -> None:
        row = evaluate_dare_ports(0.8)
        self.assertAlmostEqual(row.lower_arm_km, 45.0, places=9)
        self.assertAlmostEqual(row.upper_capture_arm_km, 21.276, delta=0.002)
        self.assertAlmostEqual(row.upper_capture_inertial_speed_km_s, 2.462, delta=0.001)
        self.assertAlmostEqual(row.lower_tip_acceleration_m_s2, 61.86, delta=0.1)
        self.assertAlmostEqual(row.upper_capture_acceleration_m_s2, 29.24, delta=0.1)

    def test_counterweight_and_direct_capture_reference(self) -> None:
        row = evaluate_dare_ports(0.8)
        self.assertAlmostEqual(
            row.point_endmass_counterweight_ratio_short_to_long, 2.115, delta=0.005
        )
        self.assertAlmostEqual(row.chemical_capture_or_departure_dv_m_s, 802.0, delta=0.2)
        self.assertGreater(row.cable_length_reduction_vs_symmetric_fraction, 0.25)

    def test_equal_mass_four_port_cycle_closes_but_half_cycle_does_not(self) -> None:
        row = evaluate_dare_ports(0.8)
        ledger = four_port_specific_ledger(row)
        self.assertAlmostEqual(ledger.energy_residual_mj_per_kg, 0.0)
        self.assertAlmostEqual(ledger.angular_momentum_residual_km2_s, 0.0)
        self.assertGreater(
            ledger.earth_arrival_capture_mj_per_kg + ledger.surface_delivery_mj_per_kg,
            3.0,
        )

    def test_bound_rescue_is_staging_not_a_free_identical_retry(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        rows = rescue_orbit_trade(geometry)
        by_multiple = {row.dare_period_multiple: row for row in rows}
        self.assertLess(
            by_multiple[3].first_pass_rescue_burn_m_s,
            geometry.chemical_capture_or_departure_dv_m_s,
        )
        self.assertAlmostEqual(
            by_multiple[3].first_pass_rescue_burn_m_s,
            by_multiple[3].nominal_port_speed_mismatch_on_retry_m_s,
        )
        self.assertGreater(by_multiple[3].two_body_moon_fixed_apsis_drift_km, 0.0)

    def test_frequent_port_states_do_not_materially_reduce_shuttle_utilization(self) -> None:
        rows = shuttle_utilization_trade(evaluate_dare_ports(0.8))
        by_label = {row.opportunity_label: row for row in rows}
        every_pass = by_label["every DARE pass"]
        daily = by_label["approximately daily"]
        self.assertGreater(every_pass.cycle_time_utilization_fraction, 0.99)
        self.assertAlmostEqual(
            daily.cycle_time_utilization_fraction,
            19.0 / 19.5,
            delta=0.001,
        )
        self.assertEqual(every_pass.shuttles_to_saturate_port, 236)
        self.assertGreater(
            every_pass.port_limited_handled_mass_t_per_year,
            180_000.0,
        )

    def test_far_field_redirect_is_small_relative_to_insertion(self) -> None:
        self.assertAlmostEqual(far_field_redirect_dv_m_s(0.8, 5.0), 69.8, delta=0.1)
        with self.assertRaises(ValueError):
            far_field_redirect_dv_m_s(0.8, 181.0)

    def test_modular_reference_tapered_structure_balances_arm_moments(self) -> None:
        row = evaluate_tether_structure(evaluate_dare_ports(0.8))
        self.assertAlmostEqual(row.total_tapered_fiber_mass_t, 97.3, delta=0.2)
        self.assertAlmostEqual(
            row.upper_nominal_root_tension_mn,
            row.lower_nominal_root_tension_mn,
            places=9,
        )
        self.assertAlmostEqual(row.total_rotating_mass_excluding_hub_t, 166.5, delta=0.2)
        self.assertAlmostEqual(row.upper_lunar_balance_mass_t, 14.2, delta=0.2)

    def test_shorter_upper_arm_trades_fiber_for_propellant_and_ballast(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        full = evaluate_tether_structure(
            geometry,
            shuttle_postburn_mass_t=540.0,
            lower_terminal_handled_mass_t=100.0,
        )
        partial = evaluate_tether_structure(
            geometry,
            upper_arm_km=15.0,
            shuttle_postburn_mass_t=540.0,
            lower_terminal_handled_mass_t=100.0,
        )
        self.assertGreater(partial.residual_shuttle_departure_dv_m_s, 200.0)
        self.assertLess(partial.total_tapered_fiber_mass_t, full.total_tapered_fiber_mass_t)
        self.assertGreater(
            partial.total_rotating_mass_excluding_hub_t,
            full.total_rotating_mass_excluding_hub_t,
        )

    def test_invalid_geometry_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_dare_ports(-0.1)
        with self.assertRaises(ValueError):
            evaluate_dare_ports(0.8, lower_tip_altitude_km=60.0)


if __name__ == "__main__":
    unittest.main()
