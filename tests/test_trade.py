from __future__ import annotations

import math
import unittest

from lunar_trade import config
from lunar_trade.catalog import published_candidates
from lunar_trade.physics import (
    evaluate_candidate,
    packet_interface,
    resonant_semi_major_axis_km,
)
from lunar_trade.search import build_candidate_catalog, evaluate_catalog, pareto_front


class ReferencePhysicsTests(unittest.TestCase):
    def test_328_cycle_resonance_matches_published_scale(self) -> None:
        generated_a = resonant_semi_major_axis_km(328)
        published_a = 1861.791339407
        self.assertLess(abs(generated_a - published_a) / published_a, 0.01)

    def test_73_cycle_resonance_matches_published_scale(self) -> None:
        generated_a = resonant_semi_major_axis_km(73)
        published_a = 4996.647749602
        self.assertLess(abs(generated_a - published_a) / published_a, 0.03)

    def test_russell_lara_c_packet_reference(self) -> None:
        result = evaluate_candidate(published_candidates()[1])
        self.assertAlmostEqual(result.packet.muzzle_speed_km_s, 1.71723, places=4)
        self.assertAlmostEqual(result.packet.aligned_one_burn_dv_m_s, 19.50, delta=0.1)
        self.assertEqual(result.packet.planned_burn_count, 2)
        self.assertEqual(result.packet.phase_feasible_fraction, 1.0)
        self.assertGreaterEqual(
            result.packet.continuous_dv_p95_m_s,
            result.packet.aligned_one_burn_dv_m_s,
        )

    def test_meng_packet_and_tli_reference(self) -> None:
        result = evaluate_candidate(published_candidates()[2])
        self.assertAlmostEqual(result.packet.aligned_one_burn_dv_m_s, 23.66, delta=0.1)
        self.assertAlmostEqual(result.tli.ranking_one_way_dv_m_s, 264.57, delta=0.2)

    def test_propellant_fraction_is_rocket_equation(self) -> None:
        interface = packet_interface(
            config.MOON_RADIUS_KM + 100.0,
            config.MOON_RADIUS_KM + 10000.0,
        )
        expected = 1.0 - math.exp(
            -interface.continuous_dv_p95_m_s
            / (config.STANDARD_GRAVITY_M_S2 * config.PACKET_ISP_S)
        )
        self.assertAlmostEqual(interface.propellant_fraction_p95, expected, places=12)

    def test_continuous_launch_model_uses_two_burns(self) -> None:
        interface = packet_interface(
            config.MOON_RADIUS_KM + 100.0,
            config.MOON_RADIUS_KM + 5000.0,
        )
        self.assertEqual(interface.planned_burn_count, 2)
        self.assertEqual(interface.phase_feasible_fraction, 1.0)
        self.assertGreater(interface.rendezvous_wait_p95_days, 0.0)


class SearchTests(unittest.TestCase):
    def test_catalog_and_pareto_are_nonempty(self) -> None:
        results = evaluate_catalog(build_candidate_catalog())
        front = pareto_front(results)
        self.assertGreater(len(results), 100)
        self.assertGreater(sum(result.feasible for result in results), 0)
        self.assertGreater(len(front), 0)

    def test_every_pareto_result_is_feasible(self) -> None:
        results = evaluate_catalog(build_candidate_catalog())
        self.assertTrue(all(result.feasible for result in pareto_front(results)))


if __name__ == "__main__":
    unittest.main()
