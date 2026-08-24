from __future__ import annotations

import math
import unittest

try:
    import numpy as np

    from lunar_trade import config
    from lunar_trade.catalog import RUSSELL_LARA_ROTATING_STATES
    from lunar_trade.high_fidelity import (
        GRGM1200BGravity,
        KERNEL_SHA256,
        KERNEL_URLS,
        LunarDynamics,
        _site_basis_me,
        correct_full_state_periodic_initial_condition,
        correct_repeat_ground_track_multiple_shooting,
        kat_perilune_seed_j2000,
        kat_site_crossing_seed_j2000,
        osculating_apsides_km,
        published_rotating_state_j2000,
        repeat_state_target_j2000,
        run_full_state_repeat_controller,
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

    def test_general_site_seed_preserves_ellipse_and_crossing_branch(self) -> None:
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
        ascending = kat_site_crossing_seed_j2000(
            candidate, IdentityGeometry(), 0.0, true_anomaly_deg=60.0
        )
        descending = kat_site_crossing_seed_j2000(
            candidate,
            IdentityGeometry(),
            0.0,
            true_anomaly_deg=60.0,
            ascending=False,
        )
        rp, ra = osculating_apsides_km(ascending)
        self.assertAlmostEqual(rp, 2500.0, places=8)
        self.assertAlmostEqual(ra, 7500.0, places=8)
        _, _, north = _site_basis_me(config.KAT_LAT_DEG, config.KAT_LON_DEG)
        self.assertGreater(np.dot(ascending[3:], north), 0.0)
        self.assertLess(np.dot(descending[3:], north), 0.0)
        self.assertGreater(np.dot(ascending[:3], ascending[3:]), 0.0)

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

    def test_repeat_state_target_transforms_complete_state(self) -> None:
        class Geometry:
            @staticmethod
            def state_transform(from_frame, to_frame, et):
                scale = 1.0 if from_frame == "J2000" else 1.0
                transform = np.eye(6) * scale
                transform[0, 3] = et if to_frame == "J2000" else -et
                return transform

        state = np.arange(6.0)
        target = repeat_state_target_j2000(Geometry(), 2.0, state, 5.0)
        reference_me = Geometry.state_transform("J2000", "MOON_ME", 2.0) @ state
        expected = Geometry.state_transform("MOON_ME", "J2000", 5.0) @ reference_me
        np.testing.assert_allclose(target, expected)

    def test_published_rotating_state_uses_six_state_frame_transform(self) -> None:
        class Geometry:
            @staticmethod
            def state_transform(from_frame, to_frame, _et):
                self = np.eye(6)
                self[3, 1] = 0.125
                self[4, 0] = -0.125
                self[0, 0] = 2.0
                self[3, 3] = 2.0
                self[1, 1] = 2.0
                self[4, 4] = 2.0
                self[2, 2] = 2.0
                self[5, 5] = 2.0
                if (from_frame, to_frame) != ("MOON_ME", "J2000"):
                    raise AssertionError("unexpected frame conversion")
                return self

        published = RUSSELL_LARA_ROTATING_STATES["russell_lara_b_73"]
        state = published_rotating_state_j2000(published, Geometry(), 0.0)
        raw_position = np.asarray(published.position_lu) * 384_400.0
        raw_velocity = (
            np.asarray(published.velocity_lu_tu)
            * 384_400.0
            / 375_190.258663027
        )
        self.assertAlmostEqual(state[3], 2.0 * raw_velocity[0] + 0.125 * raw_position[1])
        self.assertAlmostEqual(state[4], 2.0 * raw_velocity[1] - 0.125 * raw_position[0])

    def test_full_state_controller_has_near_zero_cost_for_two_body_period(self) -> None:
        class Settings:
            relative_tolerance = 1e-11
            absolute_position_tolerance_km = 1e-10
            absolute_velocity_tolerance_km_s = 1e-13
            max_step_fraction_of_period = 1.0 / 80.0
            sample_step_s = 60.0

        class Geometry:
            @staticmethod
            def state_transform(_from_frame, _to_frame, _et):
                return np.eye(6)

        class CentralDynamics:
            settings = Settings()
            geometry = Geometry()
            epoch_et = 0.0

            @staticmethod
            def derivative(_time, state):
                radius = np.linalg.norm(state[:3])
                acceleration = -config.MOON_MU_KM3_S2 * state[:3] / radius**3
                return np.concatenate((state[3:], acceleration))

        radius = config.MOON_RADIUS_KM + 500.0
        speed = math.sqrt(config.MOON_MU_KM3_S2 / radius)
        state = np.array([radius, 0.0, 0.0, 0.0, speed, 0.0])
        period = 2.0 * math.pi * math.sqrt(
            radius**3 / config.MOON_MU_KM3_S2
        )
        result = run_full_state_repeat_controller(
            lambda _et: CentralDynamics(),
            state,
            0.0,
            period,
            1,
            period,
            maximum_function_evaluations=4,
            position_tolerance_km=0.01,
            velocity_tolerance_m_s=0.01,
            sample_step_s=120.0,
        )
        self.assertTrue(result.controllable)
        self.assertLess(result.total_delta_v_m_s, 0.01)
        self.assertLess(result.interval_position_misses_km[0], 0.01)

    def test_periodic_corrector_leaves_exact_two_body_circle_unchanged(self) -> None:
        class Settings:
            relative_tolerance = 1e-11
            absolute_position_tolerance_km = 1e-10
            absolute_velocity_tolerance_km_s = 1e-13
            max_step_fraction_of_period = 1.0 / 80.0

        class Geometry:
            @staticmethod
            def state_transform(_from_frame, _to_frame, _et):
                return np.eye(6)

        class CentralDynamics:
            settings = Settings()
            geometry = Geometry()
            epoch_et = 0.0

            @staticmethod
            def derivative(_time, state):
                radius = np.linalg.norm(state[:3])
                return np.concatenate(
                    (
                        state[3:],
                        -config.MOON_MU_KM3_S2 * state[:3] / radius**3,
                    )
                )

        radius = config.MOON_RADIUS_KM + 500.0
        speed = math.sqrt(config.MOON_MU_KM3_S2 / radius)
        state = np.array([radius, 0.0, 0.0, 0.0, speed, 0.0])
        period = 2.0 * math.pi * math.sqrt(radius**3 / config.MOON_MU_KM3_S2)
        result = correct_full_state_periodic_initial_condition(
            CentralDynamics(),
            state,
            period,
            period,
            maximum_function_evaluations=3,
            position_convergence_km=0.01,
            velocity_convergence_m_s=0.01,
        )
        self.assertTrue(result.converged)
        self.assertLess(result.initial_position_change_km, 1e-5)
        self.assertLess(result.initial_velocity_change_m_s, 1e-5)

    def test_multiple_shooting_accepts_exact_two_body_circle(self) -> None:
        class Settings:
            relative_tolerance = 1e-11
            absolute_position_tolerance_km = 1e-10
            absolute_velocity_tolerance_km_s = 1e-13
            max_step_fraction_of_period = 1.0 / 80.0
            sample_step_s = 60.0

        class Geometry:
            @staticmethod
            def state_transform(_from_frame, _to_frame, _et):
                return np.eye(6)

        class CentralDynamics:
            settings = Settings()
            geometry = Geometry()
            epoch_et = 0.0

            @staticmethod
            def derivative(_time, state):
                radius = np.linalg.norm(state[:3])
                return np.concatenate(
                    (
                        state[3:],
                        -config.MOON_MU_KM3_S2 * state[:3] / radius**3,
                    )
                )

        radius = config.MOON_RADIUS_KM + 500.0
        speed = math.sqrt(config.MOON_MU_KM3_S2 / radius)
        state = np.array([radius, 0.0, 0.0, 0.0, speed, 0.0])
        period = 2.0 * math.pi * math.sqrt(radius**3 / config.MOON_MU_KM3_S2)
        result = correct_repeat_ground_track_multiple_shooting(
            lambda _et: CentralDynamics(),
            state,
            0.0,
            period,
            period,
            segment_count=4,
            maximum_function_evaluations=2,
            position_convergence_km=0.01,
            velocity_convergence_m_s=0.01,
        )
        self.assertTrue(result.converged)
        self.assertLess(result.continuous_position_closure_km, 0.01)
        self.assertLess(result.continuous_velocity_closure_m_s, 0.01)
        self.assertLess(result.maximum_node_position_discontinuity_km, 0.01)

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
