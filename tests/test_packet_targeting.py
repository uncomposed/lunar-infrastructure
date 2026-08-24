from __future__ import annotations

import math
import unittest

import numpy as np
from scipy.integrate import solve_ivp

from lunar_trade import config
from lunar_trade.packet_targeting import (
    FixedRail,
    fixed_rail_launch_state_j2000,
    search_fixed_rail_packet_rendezvous,
)


class IdentityGeometry:
    @staticmethod
    def state_transform(_from_frame, _to_frame, _et):
        return np.eye(6)


class PacketTargetingTests(unittest.TestCase):
    def test_fixed_rail_state_has_requested_relative_speed(self) -> None:
        rail = FixedRail(0.0, 0.0, azimuth_deg=90.0, elevation_deg=0.0)
        state = fixed_rail_launch_state_j2000(
            IdentityGeometry(), 0.0, 0.0, rail, 1.7
        )
        np.testing.assert_allclose(state[:3], [config.MOON_RADIUS_KM, 0.0, 0.0])
        np.testing.assert_allclose(state[3:], [0.0, 1.7, 0.0], atol=1e-14)

    def test_solver_recovers_same_ballistic_trajectory(self) -> None:
        rail = FixedRail(0.0, 0.0, azimuth_deg=90.0, elevation_deg=0.0)
        circular_speed = math.sqrt(config.MOON_MU_KM3_S2 / config.MOON_RADIUS_KM)
        initial = fixed_rail_launch_state_j2000(
            IdentityGeometry(), 0.0, 0.0, rail, circular_speed
        )

        def derivative(_time, state):
            radius = np.linalg.norm(state[:3])
            return np.concatenate(
                (
                    state[3:],
                    -config.MOON_MU_KM3_S2 * state[:3] / radius**3,
                )
            )

        times = np.linspace(0.0, 1200.0, 25)
        propagation = solve_ivp(
            derivative,
            (0.0, 1200.0),
            initial,
            t_eval=times,
            method="DOP853",
            rtol=1e-11,
            atol=1e-13,
        )
        solution = search_fixed_rail_packet_rendezvous(
            IdentityGeometry(),
            0.0,
            times,
            propagation.y.T,
            rail,
            launch_times_s=[0.0],
            muzzle_speeds_km_s=[circular_speed],
            flight_times_s=[600.0],
            correction_fractions=[0.5],
            minimum_altitude_km=-0.05,
        )
        self.assertTrue(solution.feasible, solution.reason)
        self.assertLess(solution.total_onboard_delta_v_m_s, 0.01)
        self.assertLess(solution.rendezvous_position_error_km, 1e-4)
        self.assertFalse(solution.missed_shot_disposition_verified)


if __name__ == "__main__":
    unittest.main()
