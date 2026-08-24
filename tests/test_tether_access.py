from __future__ import annotations

import math
import unittest

import numpy as np

from lunar_trade import config
from lunar_trade.tether_access import (
    evaluate_tether_safety_case,
    lambert_zero_revolution,
    optimize_terminal_transfer,
    passive_tip_clearance_km,
    retrieval_abort_margin_s,
    retracted_system_clearance_km,
    tether_tip_state,
)


class TetherAccessTests(unittest.TestCase):
    def test_passive_clearance_uses_full_length_and_global_terrain(self) -> None:
        minimum_hub_radius = config.MOON_RADIUS_KM + 106.4
        clearance = passive_tip_clearance_km(minimum_hub_radius, 122.0)
        self.assertAlmostEqual(clearance, -31.38, places=2)

    def test_retracted_clearance_uses_stowed_extent_not_deployed_length(self) -> None:
        minimum_hub_radius = config.MOON_RADIUS_KM + 100.0
        clearance = retracted_system_clearance_km(
            minimum_hub_radius, 10.0, navigation_and_model_uncertainty_km=2.0
        )
        self.assertAlmostEqual(clearance, 72.22, places=2)

    def test_retrieval_abort_keeps_response_time_and_reserve_explicit(self) -> None:
        required, margin = retrieval_abort_margin_s(
            100.0,
            10.0,
            0.5,
            300.0,
            detection_latency_s=5.0,
            decision_latency_s=10.0,
            settling_time_s=15.0,
            time_reserve_s=60.0,
        )
        self.assertAlmostEqual(required, 210.0)
        self.assertAlmostEqual(margin, 30.0)

    def test_reduced_clearance_needs_all_safety_layers(self) -> None:
        partial = evaluate_tether_safety_case(
            minimum_hub_radius_km=config.MOON_RADIUS_KM + 100.0,
            deployed_length_km=90.0,
            stowed_radial_extent_km=10.0,
        )
        self.assertTrue(partial.retracted_four_month_pass)
        self.assertIsNone(partial.retrieval_abort_pass)
        self.assertFalse(partial.reduced_clearance_promotion_pass)

        complete = evaluate_tether_safety_case(
            minimum_hub_radius_km=config.MOON_RADIUS_KM + 100.0,
            deployed_length_km=80.0,
            stowed_radial_extent_km=10.0,
            minimum_deployed_tip_radius_km=config.MOON_RADIUS_KM + 30.0,
            reel_rate_km_s=1.0,
            time_to_clearance_violation_s=300.0,
            detection_latency_s=5.0,
            decision_latency_s=5.0,
            settling_time_s=5.0,
            distal_severance_trajectory_safe=True,
            proximal_severance_trajectory_safe=True,
        )
        self.assertTrue(complete.reduced_clearance_promotion_pass)

    def test_tip_state_includes_retrograde_rotational_velocity(self) -> None:
        hub = np.array([2000.0, 0.0, 0.0, 0.0, 1.8, 0.1])
        tip = tether_tip_state(hub, 100.0, 1.5)
        np.testing.assert_allclose(tip.position_km, [1900.0, 0.0, 0.0])
        transverse = hub[3:] / np.linalg.norm(hub[3:])
        np.testing.assert_allclose(tip.velocity_km_s, hub[3:] - 1.5 * transverse)

    def test_lambert_solution_hits_requested_endpoint(self) -> None:
        r1 = np.array([config.MOON_RADIUS_KM + 27.0, 0.0, 0.0])
        angle = 2.0 * math.pi * 200.0 / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)
        r2 = (config.MOON_RADIUS_KM + 1.0) * np.array(
            [math.cos(angle), math.sin(angle), 0.0]
        )
        v1, _ = lambert_zero_revolution(r1, r2, 200.0)

        def derivative(_time: float, state: np.ndarray) -> np.ndarray:
            radius = state[:3]
            return np.concatenate(
                (
                    state[3:],
                    -config.MOON_MU_KM3_S2 * radius / np.linalg.norm(radius) ** 3,
                )
            )

        from scipy.integrate import solve_ivp

        propagated = solve_ivp(
            derivative, (0.0, 200.0), np.concatenate((r1, v1)), t_eval=[200.0],
            rtol=1e-11, atol=1e-13, method="DOP853"
        )
        self.assertLess(np.linalg.norm(propagated.y[:3, -1] - r2), 1e-5)

    def test_overhead_release_reproduces_expected_first_order_scale(self) -> None:
        rotation = 2.0 * math.pi / (config.MOON_SIDEREAL_PERIOD_DAYS * 86400.0)
        radius = config.MOON_RADIUS_KM + config.TERMINAL_TARGET_ALTITUDE_KM

        def target(time_s: float) -> tuple[np.ndarray, np.ndarray]:
            angle = rotation * time_s
            radial = np.array([math.cos(angle), math.sin(angle), 0.0])
            tangent = np.array([-math.sin(angle), math.cos(angle), 0.0])
            return radius * radial, radius * rotation * tangent

        tip = type("Tip", (), {
            "position_km": np.array([config.MOON_RADIUS_KM + 27.0, 0.0, 0.0]),
            "velocity_km_s": np.array([0.0, 0.060, 0.0]),
        })()
        transfer = optimize_terminal_transfer(
            "release", tip, 0.0, target, flight_times_s=np.array([200.0])
        )
        self.assertTrue(transfer.feasible)
        self.assertGreater(transfer.total_delta_v_m_s, 330.0)
        self.assertLess(transfer.total_delta_v_m_s, 370.0)


if __name__ == "__main__":
    unittest.main()
