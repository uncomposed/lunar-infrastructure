from __future__ import annotations

import math
import unittest
from dataclasses import replace

import numpy as np

from lunar_trade.dare_shuttle import evaluate_dare_ports
from lunar_trade.serviceability import (
    MATCHED_40T_TEN_EVENT_SEQUENCE,
    UNILATERAL_THREE_EVENT_SEQUENCE,
    EventSequence,
    ServiceWindow,
    SurfaceSite,
    TetherFixture,
    build_service_windows,
    enumerate_endpoint_opportunities,
    local_endpoint_dispersion,
    plane_control_screen,
    rotor_inertia_proxy_kg_m2,
    schedule_repeating_sequence,
    screen_lower_transfers,
    screen_upper_approaches,
    tether_endpoint_pair,
)
from tests.fixtures.orbit_serviceability import (
    UniformMoonGeometry,
    equatorial_site,
    synthetic_event_ephemeris,
)


def dare_tether_fixture() -> TetherFixture:
    geometry = evaluate_dare_ports(0.8)
    return TetherFixture(
        fixture_id="test_dare_geometry",
        lower_arm_km=geometry.lower_arm_km,
        upper_arm_km=geometry.upper_capture_arm_km,
        spin_rate_rad_s=2.0 * math.pi / geometry.spin_period_seconds,
        rotor_moment_of_inertia_kg_m2=1.0e14,
    )


class ServiceabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.geometry = UniformMoonGeometry()
        self.dare = evaluate_dare_ports(0.8)
        self.tether = dare_tether_fixture()

    def ephemeris(
        self,
        *,
        orbit_id: str = "orbit_a",
        longitudes: tuple[float, ...] = (180.0, 180.0, 180.0),
        latitudes: tuple[float, ...] | None = None,
    ):
        return synthetic_event_ephemeris(
            self.geometry,
            orbit_id=orbit_id,
            event_longitudes_deg=longitudes,
            event_latitudes_deg=latitudes,
            hub_altitude_km=50.0,
            moon_fixed_tangential_speed_km_s=(
                self.dare.hub_perilune_speed_km_s
                - 2.0
                * math.pi
                * (1737.4 + 50.0)
                / (27.321661 * 86400.0)
            ),
            event_period_s=self.dare.orbit_period_minutes * 60.0,
        )

    def test_orbit_and_surface_location_are_independent_fixtures(self) -> None:
        far_orbit = self.ephemeris(longitudes=(180.0, 180.0))
        near_orbit = self.ephemeris(
            orbit_id="orbit_b", longitudes=(0.0, 0.0)
        )
        far_site = equatorial_site("far", 180.0)
        near_site = equatorial_site("near", 0.0)

        far_match = enumerate_endpoint_opportunities(
            self.geometry, far_orbit, far_site, self.tether
        )
        far_mismatch = enumerate_endpoint_opportunities(
            self.geometry, far_orbit, near_site, self.tether
        )
        near_match = enumerate_endpoint_opportunities(
            self.geometry, near_orbit, near_site, self.tether
        )

        self.assertLess(far_match[0].lower_tip_site_distance_km, 1e-6)
        self.assertGreater(far_mismatch[0].lower_tip_site_distance_km, 5000.0)
        self.assertLess(near_match[0].lower_tip_site_distance_km, 1e-6)

    def test_endpoint_pair_recovers_dare_nadir_and_upper_speeds(self) -> None:
        orbit = self.ephemeris(longitudes=(180.0,))
        hub = orbit.event_states_km_km_s[0]
        pair = tether_endpoint_pair(hub, self.tether)
        self.assertAlmostEqual(
            np.linalg.norm(pair.lower.position_km) - 1737.4, 5.0, places=8
        )
        self.assertAlmostEqual(
            np.linalg.norm(pair.upper.position_km) - 1737.4,
            50.0 + self.dare.upper_capture_arm_km,
            places=8,
        )
        self.assertAlmostEqual(
            np.linalg.norm(pair.lower.velocity_km_s),
            self.dare.lower_tip_inertial_speed_km_s,
            places=6,
        )

    def test_lower_transfer_and_upper_asymptote_screens_remain_typed(self) -> None:
        orbit = self.ephemeris(longitudes=(180.0, 180.0))
        site = equatorial_site("far", 180.0)
        opportunities = enumerate_endpoint_opportunities(
            self.geometry, orbit, site, self.tether
        )
        lower = screen_lower_transfers(
            self.geometry,
            orbit,
            site,
            opportunities,
            flight_times_s=np.array([90.0, 180.0, 300.0, 600.0]),
        )
        upper = screen_upper_approaches(self.geometry, orbit, opportunities)

        self.assertEqual(len(lower), 2)
        self.assertTrue(all(row.release.feasible for row in lower))
        self.assertTrue(all(row.capture.feasible for row in lower))
        self.assertTrue(all(row.unbound_tip_state for row in upper))
        self.assertAlmostEqual(upper[0].lunar_v_infinity_km_s, 0.8, places=5)
        self.assertFalse(upper[0].transfer_verified)
        self.assertFalse(upper[0].clean_miss_verified)

    def test_plane_control_reorients_angular_momentum_without_spin_down(self) -> None:
        orbit = self.ephemeris(
            longitudes=(180.0, 180.0, 180.0),
            latitudes=(0.0, 1.0, 2.0),
        )
        site = SurfaceSite("inclined", 1.0, 180.0)
        opportunities = list(
            enumerate_endpoint_opportunities(
                self.geometry, orbit, site, self.tether
            )
        )
        # The synthetic east-heading states have nearly parallel normals; make
        # the expected one-degree control step exact and independent of fixture
        # coordinate conventions.
        first = opportunities[0]
        second_normal = np.array(
            [0.0, math.sin(math.radians(1.0)), math.cos(math.radians(1.0))]
        )
        opportunities[1] = replace(
            opportunities[1], orbit_normal_j2000=second_normal
        )
        opportunities[2] = replace(
            opportunities[2], orbit_normal_j2000=second_normal
        )
        summary = plane_control_screen(opportunities, self.tether)

        self.assertAlmostEqual(summary.maximum_plane_step_deg, 1.0, places=8)
        self.assertGreater(summary.maximum_average_torque_n_m, 0.0)
        self.assertEqual(summary.ideal_spin_energy_change_gj, 0.0)

    def test_local_dispersion_is_reproducible_and_not_propagation_credit(self) -> None:
        orbit = self.ephemeris(longitudes=(180.0, 180.0))
        site = equatorial_site("far", 180.0)
        opportunity = enumerate_endpoint_opportunities(
            self.geometry, orbit, site, self.tether
        )[0]
        first = local_endpoint_dispersion(
            self.geometry,
            orbit,
            site,
            self.tether,
            opportunity,
            samples=100,
            position_sigma_km=0.1,
            velocity_sigma_m_s=0.1,
            spin_phase_sigma_deg=0.01,
            random_seed=42,
        )
        second = local_endpoint_dispersion(
            self.geometry,
            orbit,
            site,
            self.tether,
            opportunity,
            samples=100,
            position_sigma_km=0.1,
            velocity_sigma_m_s=0.1,
            spin_phase_sigma_deg=0.01,
            random_seed=42,
        )
        self.assertEqual(first, second)
        self.assertGreater(first.lower_site_distance_p95_km, 0.0)
        self.assertFalse(first.propagation_dispersion_verified)

    def test_scheduler_enforces_one_event_per_window_and_evidence_boundary(self) -> None:
        windows = tuple(
            ServiceWindow(
                opportunity_id=f"window_{index}",
                time_s=index * 1000.0,
                supported_event_types=frozenset(
                    {
                        "upper_capture",
                        "upper_throw",
                        "lower_delivery",
                        "lower_pickup",
                    }
                ),
                conditional_event_types=frozenset(
                    {"upper_capture", "upper_throw"}
                ),
            )
            for index in range(20)
        )
        schedule = schedule_repeating_sequence(
            windows,
            MATCHED_40T_TEN_EVENT_SEQUENCE,
            horizon_s=20_000.0,
        )
        unilateral = schedule_repeating_sequence(
            windows,
            UNILATERAL_THREE_EVENT_SEQUENCE,
            horizon_s=20_000.0,
        )

        self.assertEqual(schedule.complete_cycles, 2)
        self.assertEqual(len({row.opportunity_id for row in schedule.scheduled_events}), 20)
        self.assertTrue(schedule.uses_conditional_upper_evidence)
        self.assertFalse(schedule.promotion_pass)
        self.assertEqual(unilateral.complete_cycles, 6)

    def test_service_window_merge_does_not_promote_upper_geometry(self) -> None:
        orbit = self.ephemeris(longitudes=(180.0, 180.0))
        site = equatorial_site("far", 180.0)
        opportunities = enumerate_endpoint_opportunities(
            self.geometry, orbit, site, self.tether
        )
        lower = screen_lower_transfers(
            self.geometry,
            orbit,
            site,
            opportunities,
            flight_times_s=np.array([90.0, 180.0, 300.0, 600.0]),
        )
        upper = screen_upper_approaches(self.geometry, orbit, opportunities)
        windows = build_service_windows(
            opportunities,
            lower,
            upper,
            lower_delta_v_cap_m_s=5000.0,
        )
        self.assertIn("lower_pickup", windows[0].supported_event_types)
        self.assertNotIn("lower_pickup", windows[0].conditional_event_types)
        self.assertIn("upper_capture", windows[0].conditional_event_types)

    def test_rotor_inertia_proxy_scales_with_location_independent_hardware(self) -> None:
        first = rotor_inertia_proxy_kg_m2(
            upper_end_mass_t=50.0,
            lower_end_mass_t=25.0,
            upper_fiber_mass_t=20.0,
            lower_fiber_mass_t=40.0,
            upper_arm_km=20.0,
            lower_arm_km=40.0,
        )
        second = rotor_inertia_proxy_kg_m2(
            upper_end_mass_t=100.0,
            lower_end_mass_t=50.0,
            upper_fiber_mass_t=40.0,
            lower_fiber_mass_t=80.0,
            upper_arm_km=20.0,
            lower_arm_km=40.0,
        )
        self.assertAlmostEqual(second, 2.0 * first)

    def test_custom_event_sequence_is_not_dare_specific(self) -> None:
        custom = EventSequence("other_orbit_two_port", ("lower_pickup", "upper_throw"))
        windows = (
            ServiceWindow("a", 0.0, frozenset({"lower_pickup"})),
            ServiceWindow("b", 10.0, frozenset({"upper_throw"})),
        )
        result = schedule_repeating_sequence(windows, custom, horizon_s=20.0)
        self.assertEqual(result.complete_cycles, 1)


if __name__ == "__main__":
    unittest.main()
