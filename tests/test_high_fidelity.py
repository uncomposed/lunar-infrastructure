from __future__ import annotations

import math
import unittest

try:
    import numpy as np

    from lunar_trade import config
    from lunar_trade.high_fidelity import (
        GRGM1200BGravity,
        KERNEL_SHA256,
        KERNEL_URLS,
        LunarDynamics,
        _site_basis_me,
        kat_perilune_seed_j2000,
        osculating_apsides_km,
        run_perilune_maintenance_controller,
    )
    from lunar_trade.models import OrbitCandidate
except ImportError:  # The analytic screen deliberately has no required dependencies.
    np = None


@unittest.skipIf(np is None, "high-fidelity optional dependencies are not installed")
class HighFidelityUnitTests(unittest.TestCase):
    def test_every_kernel_has_a_pinned_sha256(self) -> None:
        self.assertEqual(set(KERNEL_URLS), set(KERNEL_SHA256))
        for checksum in KERNEL_SHA256.values():
            self.assertEqual(len(checksum), 64)
            self.assertTrue(all(character in "0123456789abcdef" for character in checksum))

    def test_site_basis_is_orthonormal(self) -> None:
        radial, east, north = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
        basis = np.column_stack((radial, east, north))
        np.testing.assert_allclose(basis.T @ basis, np.eye(3), atol=1e-14)
        self.assertGreater(np.linalg.det(basis), 0.999999999999)

    def test_third_body_acceleration_is_zero_at_moon_center(self) -> None:
        body = np.array([384400.0, 100.0, -50.0])
        acceleration = LunarDynamics.third_body_acceleration_km_s2(
            np.zeros(3), body, 398600.435507
        )
        np.testing.assert_allclose(acceleration, np.zeros(3), atol=1e-20)

    def test_spherical_gravity_components_are_rotated_to_cartesian(self) -> None:
        class RadialField:
            def expand(self, **_kwargs):
                return np.array([-1.5, 0.0, 0.0])

        gravity = GRGM1200BGravity.__new__(GRGM1200BGravity)
        gravity.degree = 2
        gravity.coefficients = RadialField()
        result = gravity.acceleration_pa_km_s2(np.array([0.0, 2000.0, 0.0]))
        np.testing.assert_allclose(result, np.array([0.0, -0.0015, 0.0]), atol=1e-15)

    def test_kat_seed_has_requested_perilune_and_speed(self) -> None:
        class IdentityGeometry:
            @staticmethod
            def rotation(_from_frame, _to_frame, _et):
                return np.eye(3)

        candidate = OrbitCandidate(
            candidate_id="test",
            family="test",
            source_class="test",
            semi_major_axis_km=5000.0,
            eccentricity=0.5,
            inclination_deg=24.4,
            orbits_per_lunar_rotation=1.0,
            repeat_ground_track_claim="test",
            stability_evidence="test",
        )
        state = kat_perilune_seed_j2000(candidate, IdentityGeometry(), 0.0)
        self.assertAlmostEqual(np.linalg.norm(state[:3]), 2500.0, places=10)
        expected_speed = math.sqrt(
            config.MOON_MU_KM3_S2 * (2.0 / 2500.0 - 1.0 / 5000.0)
        )
        self.assertAlmostEqual(np.linalg.norm(state[3:]), expected_speed, places=12)
        self.assertAlmostEqual(np.dot(state[:3], state[3:]), 0.0, places=10)

    def test_osculating_apsides_recover_known_ellipse(self) -> None:
        rp = config.MOON_RADIUS_KM + 100.0
        ra = config.MOON_RADIUS_KM + 5000.0
        semi_major_axis = 0.5 * (rp + ra)
        speed = math.sqrt(
            config.MOON_MU_KM3_S2 * (2.0 / rp - 1.0 / semi_major_axis)
        )
        state = np.array([rp, 0.0, 0.0, 0.0, speed, 0.0])
        calculated_rp, calculated_ra = osculating_apsides_km(state)
        self.assertAlmostEqual(calculated_rp, rp, places=9)
        self.assertAlmostEqual(calculated_ra, ra, places=9)

    def test_perilune_controller_does_not_burn_safe_two_body_orbit(self) -> None:
        class Settings:
            relative_tolerance = 1e-10
            absolute_position_tolerance_km = 1e-9
            absolute_velocity_tolerance_km_s = 1e-12
            max_step_fraction_of_period = 1.0 / 50.0

        class CentralDynamics:
            settings = Settings()

            @staticmethod
            def derivative(_time, state):
                radius = np.linalg.norm(state[:3])
                acceleration = -config.MOON_MU_KM3_S2 * state[:3] / radius**3
                return np.concatenate((state[3:], acceleration))

        rp = config.MOON_RADIUS_KM + 150.0
        ra = config.MOON_RADIUS_KM + 5000.0
        semi_major_axis = 0.5 * (rp + ra)
        speed = math.sqrt(
            config.MOON_MU_KM3_S2 * (2.0 / rp - 1.0 / semi_major_axis)
        )
        state = np.array([rp, 0.0, 0.0, 0.0, speed, 0.0])
        period = 2.0 * math.pi * math.sqrt(
            semi_major_axis**3 / config.MOON_MU_KM3_S2
        )
        result = run_perilune_maintenance_controller(
            CentralDynamics(),
            state,
            2.0 * period,
            period,
            trigger_altitude_km=100.0,
            target_altitude_km=125.0,
        )
        self.assertEqual(result.burn_count, 0)
        self.assertAlmostEqual(result.total_delta_v_m_s, 0.0)
        self.assertGreater(result.minimum_perilune_altitude_km, 149.99)
        self.assertTrue(result.controllable)


if __name__ == "__main__":
    unittest.main()
