import math
import unittest

from lunar_trade.emleo_tether import (
    IMPORTED_XENON_EP,
    LUNAR_OXYGEN_EP,
    TetherEMLEOAssumptions,
    conditional_pareto_frontier,
    emleo_per_tonne_to_hub,
    evaluate_tether_emleo_candidate,
)


class TetherEMLEOTradeTests(unittest.TestCase):
    def test_capture_delivery_multiplier_improves_with_lower_capture_dv(self) -> None:
        self.assertLess(emleo_per_tonne_to_hub(300.0), emleo_per_tonne_to_hub(800.0))

    def test_higher_apolune_reduces_ideal_capture_for_same_arm_and_tip(self) -> None:
        low = evaluate_tether_emleo_candidate(150.0, 5.0, 1_000.0, 100.0)
        high = evaluate_tether_emleo_candidate(150.0, 5.0, 10_000.0, 100.0)
        self.assertLess(high.capture_dv_m_s, low.capture_dv_m_s)
        self.assertGreater(high.orbit_period_hours, low.orbit_period_hours)

    def test_five_kilometer_tip_reduces_terminal_delta_v(self) -> None:
        low = evaluate_tether_emleo_candidate(150.0, 5.0, 5_000.0, 100.0)
        high = evaluate_tether_emleo_candidate(150.0, 30.0, 5_000.0, 100.0)
        self.assertLess(low.terminal_dv_m_s, high.terminal_dv_m_s)

    def test_solved_terminal_and_cadence_override_analytic_proxies(self) -> None:
        analytic = evaluate_tether_emleo_candidate(
            95.0, 5.0, 14_748.0, 100.0
        )
        solved = evaluate_tether_emleo_candidate(
            95.0,
            5.0,
            14_748.0,
            100.0,
            terminal_dv_m_s_override=398.0,
            solved_exchanges_under_500_per_lunar_month=3,
        )
        insufficient = evaluate_tether_emleo_candidate(
            95.0,
            5.0,
            20_000.0,
            100.0,
            terminal_dv_m_s_override=400.0,
            solved_exchanges_under_500_per_lunar_month=1,
        )
        self.assertEqual(solved.terminal_dv_basis, "solved_same_site_service_p95")
        self.assertGreater(solved.annual_terminal_emleo_t, analytic.annual_terminal_emleo_t)
        self.assertTrue(solved.service_cadence_pass)
        self.assertEqual(
            solved.service_cadence_basis,
            "solved_same_site_sub500_exchange_count",
        )
        self.assertFalse(insufficient.service_cadence_pass)
        self.assertEqual(insufficient.promotion_status, "rejected_service_cadence")

    def test_shorter_arm_is_a_design_variable_and_200_km_is_only_a_cap(self) -> None:
        short = evaluate_tether_emleo_candidate(100.0, 5.0, 2_000.0, 100.0)
        too_long = evaluate_tether_emleo_candidate(225.0, 5.0, 2_000.0, 100.0)
        self.assertLess(short.tether_arm_km, 200.0)
        self.assertTrue(short.analytic_geometry_pass)
        self.assertFalse(too_long.analytic_geometry_pass)

    def test_lunar_oxygen_moves_stationkeeping_feed_out_of_emleo(self) -> None:
        xenon = evaluate_tether_emleo_candidate(
            150.0, 5.0, 5_000.0, 300.0, IMPORTED_XENON_EP
        )
        oxygen = evaluate_tether_emleo_candidate(
            150.0, 5.0, 5_000.0, 300.0, LUNAR_OXYGEN_EP
        )
        self.assertGreater(xenon.annual_stationkeeping_emleo_t, 0.0)
        self.assertEqual(oxygen.annual_stationkeeping_emleo_t, 0.0)
        self.assertGreater(oxygen.lunar_stationkeeping_propellant_t_per_year, 0.0)
        self.assertEqual(
            oxygen.oxygen_capacity_status, "shared_capacity_required_unverified"
        )

    def test_lifecycle_mass_closes_and_keeps_initial_and_recurring_separate(self) -> None:
        assumptions = TetherEMLEOAssumptions(lifecycle_years=20.0)
        row = evaluate_tether_emleo_candidate(
            150.0, 5.0, 5_000.0, 100.0, IMPORTED_XENON_EP, assumptions
        )
        self.assertAlmostEqual(
            row.lifecycle_emleo_t,
            row.initial_emleo_t
            + assumptions.lifecycle_years * row.recurring_emleo_t_per_year,
        )
        self.assertAlmostEqual(
            row.recurring_emleo_t_per_year,
            row.annual_inbound_delivery_emleo_t
            + row.annual_terminal_emleo_t
            + row.annual_stationkeeping_emleo_t
            + row.annual_replacement_emleo_t,
        )
        self.assertTrue(math.isfinite(row.lifecycle_emleo_per_surface_t))

    def test_frontier_is_conditional_and_does_not_promote_open_gates(self) -> None:
        rows = [
            evaluate_tether_emleo_candidate(arm, 5.0, apolune, 100.0)
            for arm in (100.0, 150.0, 200.0)
            for apolune in (2_000.0, 5_000.0)
        ]
        marked = conditional_pareto_frontier(rows)
        self.assertTrue(any(row.conditional_pareto for row in marked))
        self.assertTrue(
            all(
                row.promotion_status == "conditional_only_high_fidelity_gates_open"
                for row in marked
                if row.conditional_pareto
            )
        )
        self.assertTrue(
            all(row.same_site_access_status.startswith("unverified") for row in marked)
        )


if __name__ == "__main__":
    unittest.main()
