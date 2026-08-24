import unittest

from lunar_trade.dare_shuttle import (
    CoupledTradeAssumptions,
    balance_state_envelopes,
    capture_load_envelope,
    coupled_architecture_trade,
    evaluate_dare_ports,
    evaluate_tether_structure,
    far_field_redirect_dv_m_s,
    four_port_specific_ledger,
    modular_cycle_surface_reset,
    modular_operational_states,
    partial_retraction_requirement,
    rescue_orbit_trade,
    shuttle_utilization_trade,
    upper_balance_transition,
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

    def test_surface_pickup_closes_modular_upper_capture_angular_momentum(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        row = modular_cycle_surface_reset(geometry)
        self.assertAlmostEqual(row.net_surface_pickup_mass_t, 19.6135, delta=0.001)
        self.assertEqual(row.lower_pickup_events_per_upper_capture, 2)
        self.assertLessEqual(row.surface_pickup_mass_per_event_t, 10.0)
        self.assertAlmostEqual(row.angular_momentum_residual_t_km2_s, 0.0, places=9)
        self.assertAlmostEqual(row.residual_energy_to_remove_gj, 37.6906, delta=0.001)
        self.assertAlmostEqual(row.one_orbit_reset_power_mw, 5.3879, delta=0.001)

    def test_surface_reset_scales_with_upper_capture_mass(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        full = modular_cycle_surface_reset(geometry, upper_capture_mass_t=40.0)
        half = modular_cycle_surface_reset(geometry, upper_capture_mass_t=20.0)
        self.assertAlmostEqual(
            half.net_surface_pickup_mass_t,
            0.5 * full.net_surface_pickup_mass_t,
            places=12,
        )
        self.assertAlmostEqual(
            half.residual_energy_to_remove_gj,
            0.5 * full.residual_energy_to_remove_gj,
            places=12,
        )

    def test_operational_state_machine_keeps_failure_and_dynamic_states_explicit(self) -> None:
        closure = modular_cycle_surface_reset(evaluate_dare_ports(0.8))
        rows = modular_operational_states(closure)
        by_id = {row.state_id: row for row in rows}
        self.assertIn("clean_miss", by_id)
        self.assertIn("partial_capture_containment", by_id)
        self.assertIsNone(
            by_id["soft_capture_load_acquisition"].cumulative_energy_in_tether_gj
        )
        self.assertLessEqual(
            by_id["soft_capture_load_acquisition"].maximum_upper_exchange_mass_supported_t,
            40.0,
        )
        self.assertAlmostEqual(
            by_id["lower_pickup_2_at_hub"].cumulative_angular_momentum_t_km2_s,
            0.0,
            places=9,
        )
        self.assertAlmostEqual(
            by_id["energy_reset_complete"].cumulative_energy_in_tether_gj,
            0.0,
        )

    def test_unloaded_and_optional_dummy_states_expose_uncorrected_com_excursions(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        structure = evaluate_tether_structure(geometry)
        row = upper_balance_transition(structure, geometry)
        self.assertAlmostEqual(row.missing_exchange_mass_com_offset_km, 6.728, delta=0.002)
        self.assertAlmostEqual(row.double_supported_exchange_mass_com_offset_km, 4.122, delta=0.002)
        self.assertIn("climbing hub", row.preferred_transition)
        self.assertIn("same-mass dummy", row.alternate_balance_actuators)

    def test_partial_retraction_uses_only_clearance_required_stroke(self) -> None:
        row = partial_retraction_requirement(evaluate_dare_ports(0.8))
        self.assertAlmostEqual(row.maximum_orientation_independent_extension_km, 34.22)
        self.assertAlmostEqual(row.lower_retraction_stroke_km, 10.78)
        self.assertAlmostEqual(row.upper_retraction_stroke_km, 0.0)

    def test_coupled_trade_separates_balance_mass_and_cadence(self) -> None:
        rows = coupled_architecture_trade(evaluate_dare_ports(0.8))
        self.assertEqual(len(rows), 9)
        by_key = {
            (row.balance_strategy, row.cadence_label): row for row in rows
        }
        reel_daily = by_key[("reel_dominant", "daily")]
        hybrid_daily = by_key[("hybrid_reel_ballast", "daily")]
        ballast_daily = by_key[("ballast_dominant", "daily")]
        self.assertAlmostEqual(
            reel_daily.incremental_mobile_ballast_t, 16.8471, delta=0.001
        )
        self.assertAlmostEqual(
            reel_daily.installed_mechanical_reset_power_mw, 0.43623, delta=1e-5
        )
        self.assertLess(
            reel_daily.capital_mass_proxy_excluding_depot_t,
            hybrid_daily.capital_mass_proxy_excluding_depot_t,
        )
        self.assertLess(
            hybrid_daily.capital_mass_proxy_excluding_depot_t,
            ballast_daily.capital_mass_proxy_excluding_depot_t,
        )
        self.assertAlmostEqual(
            reel_daily.loaded_reference_rotating_mass_t
            - reel_daily.resident_rotating_capital_mass_t,
            50.0,
        )

    def test_one_event_per_pass_limits_one_orbit_capture_cadence(self) -> None:
        geometry = evaluate_dare_ports(0.8)
        rows = coupled_architecture_trade(geometry)
        one_orbit = next(
            row
            for row in rows
            if row.balance_strategy == "reel_dominant"
            and row.cadence_label == "one_orbit"
        )
        orbit_days = geometry.orbit_period_minutes / (24.0 * 60.0)
        self.assertEqual(one_orbit.distinct_event_slots_per_cycle, 3)
        self.assertEqual(one_orbit.schedule_limiter, "distinct_event_slots")
        self.assertAlmostEqual(
            one_orbit.scheduled_capture_interval_days, 3.0 * orbit_days
        )
        self.assertAlmostEqual(one_orbit.event_slot_utilization_fraction, 1.0)

        packed = coupled_architecture_trade(
            geometry,
            assumptions=CoupledTradeAssumptions(events_per_usable_pass=3),
        )
        packed_orbit = next(
            row
            for row in packed
            if row.balance_strategy == "reel_dominant"
            and row.cadence_label == "one_orbit"
        )
        self.assertAlmostEqual(
            packed_orbit.scheduled_capture_interval_days, orbit_days
        )

    def test_balance_state_envelope_closes_first_moment_without_simultaneity(self) -> None:
        rows = balance_state_envelopes(evaluate_dare_ports(0.8))
        self.assertEqual(len(rows), 30)
        self.assertLess(
            max(abs(row.corrected_first_moment_residual_t_km) for row in rows),
            1e-9,
        )
        by_strategy: dict[str, list] = {}
        for row in rows:
            by_strategy.setdefault(row.strategy_id, []).append(row)
        expected_limits = {
            "reel_dominant": 10.0,
            "hybrid_reel_ballast": 15.0,
            "ballast_dominant": 20.0,
        }
        for strategy, strategy_rows in by_strategy.items():
            self.assertLessEqual(
                max(abs(row.commanded_ballast_position_km) for row in strategy_rows),
                expected_limits[strategy] + 1e-9,
            )
            maximum = max(strategy_rows, key=lambda row: abs(row.raw_first_moment_t_km))
            self.assertEqual(maximum.state_id, "lower_pickup_1_at_tip")

    def test_longer_capture_payout_reduces_the_load_falsification_bound(self) -> None:
        rows = capture_load_envelope(evaluate_dare_ports(0.8))
        self.assertEqual(len(rows), 6)
        by_case = {
            (row.relative_speed_error_m_s, row.compliant_payout_stroke_m): row
            for row in rows
        }
        short = by_case[(50.0, 100.0)]
        long = by_case[(50.0, 500.0)]
        self.assertGreater(short.equivalent_global_root_load_factor, 1.4)
        self.assertLess(long.equivalent_global_root_load_factor, 1.1)
        self.assertGreater(
            short.conservative_global_fiber_mass_t,
            long.conservative_global_fiber_mass_t,
        )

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
