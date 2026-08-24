import math
import unittest

from lunar_trade.lifecycle import (
    LifecycleAssumptions,
    compare_lunar_tether_to_landers,
    screen_earth_launch_burden,
    screen_earth_tether,
    screen_earth_tether_throughput,
    screen_end_to_end_architectures,
    screen_lunar_delivery_alternatives,
    screen_lunar_oxygen,
    screen_lunar_oxygen_depot_delivery,
    screen_tether_mismatch_energy,
    screen_tether_taper_ratio,
)
from lunar_trade.network import evaluate_reusable_network, lunar_node_options
from lunar_trade.network_models import NetworkScenario, ReusableNetworkDesign


class LifecycleEarthBurdenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = NetworkScenario()
        cls.node = lunar_node_options()["rgt_seed_n144_hp100"]
        cls.architecture = evaluate_reusable_network(
            ReusableNetworkDesign(
                node_id="rgt_seed_n144_hp100",
                shuttle_payload_t=500.0,
                shuttle_dry_fraction_of_payload=0.08,
                fleet_size=12,
                aerobrake_days=3.0,
                earth_tether_energy_efficiency=0.95,
                earth_tether_angular_efficiency=0.95,
                earth_tether_mass_ratio=10.0,
                earth_return_mode="depot_propulsive",
            ),
            cls.node,
            cls.scenario,
        )

    def test_lunar_oxygen_payback_improves_with_cadence(self) -> None:
        low = screen_lunar_oxygen(self.architecture, 5.0)
        high = screen_lunar_oxygen(self.architecture, 100.0)
        self.assertGreater(
            low.conditional_lunar_side_payback_years,
            high.conditional_lunar_side_payback_years,
        )
        self.assertLess(
            high.conditional_extended_payback_years,
            high.conditional_lunar_side_payback_years,
        )
        self.assertNotEqual(high.production_capacity_status, "unverified")
        if high.production_capacity_status == "closed":
            self.assertEqual(
                high.qualified_lunar_side_payback_years,
                high.conditional_lunar_side_payback_years,
            )
        else:
            self.assertTrue(math.isinf(high.qualified_lunar_side_payback_years))

    def test_lunar_oxygen_requires_a_supplied_production_rating(self) -> None:
        assumptions = LifecycleAssumptions(
            lunar_oxygen_specific_output_t_per_t_system_year=30.0
        )
        result = screen_lunar_oxygen(self.architecture, 100.0, assumptions)
        self.assertEqual(result.production_capacity_status, "closed")
        self.assertEqual(
            result.qualified_lunar_side_payback_years,
            result.conditional_lunar_side_payback_years,
        )

    def test_lunar_tether_requires_counterflow_and_has_finite_buildout_payback(
        self,
    ) -> None:
        low = compare_lunar_tether_to_landers(100.0, "surface_lox")[1]
        high = compare_lunar_tether_to_landers(5_000.0, "surface_lox")[1]
        alternatives = screen_lunar_delivery_alternatives(5_000.0, "surface_lox")
        tether = alternatives[2]
        self.assertGreater(
            tether.required_outbound_counterflow_t_per_year,
            tether.inbound_hardware_t_per_year,
        )
        self.assertTrue(math.isfinite(high.conditional_payback_years))
        self.assertTrue(math.isfinite(high.payback_years))
        self.assertGreater(
            low.conditional_payback_years,
            high.conditional_payback_years,
        )

    def test_lunar_tether_tracks_isru_counterbalance_outside_earth_mass(self) -> None:
        assumptions = LifecycleAssumptions()
        rows = screen_end_to_end_architectures(
            self.architecture, NetworkScenario(), 500.0, assumptions
        )
        lander = next(row for row in rows if row.architecture == "reusable lander + orbital LOX")
        tether = next(row for row in rows if row.architecture == "lunar tether + orbital LOX")
        self.assertEqual(lander.initial_lunar_isru_counterbalance_t, 0.0)
        self.assertEqual(
            tether.initial_lunar_isru_counterbalance_t,
            assumptions.lunar_tether_isru_counterbalance_t,
        )

    def test_reusable_lander_includes_ascent_and_dry_replacement(self) -> None:
        alternatives = screen_lunar_delivery_alternatives(500.0, "surface_lox")
        reusable = alternatives[1]
        self.assertGreater(reusable.installed_earth_hardware_t, 0.0)
        self.assertGreater(reusable.earth_dry_hardware_flow_t_per_year, 0.0)
        self.assertGreater(reusable.earth_propellant_t_per_year, 0.0)
        self.assertGreater(
            reusable.total_propellant_t_per_year,
            reusable.earth_propellant_t_per_year,
        )
        self.assertGreaterEqual(reusable.installed_vehicle_count, 1)

    def test_lunar_delivery_capital_scales_with_required_event_capacity(self) -> None:
        low = screen_lunar_delivery_alternatives(500.0, "surface_lox")
        high = screen_lunar_delivery_alternatives(20_000.0, "surface_lox")
        self.assertGreater(
            high[1].installed_vehicle_count,
            low[1].installed_vehicle_count,
        )
        self.assertGreater(
            high[2].installed_vehicle_count,
            low[2].installed_vehicle_count,
        )
        self.assertGreater(
            high[1].installed_earth_hardware_t,
            low[1].installed_earth_hardware_t,
        )

    def test_expendable_lander_consumes_dry_hardware_each_delivery(self) -> None:
        alternatives = screen_lunar_delivery_alternatives(500.0, "all_earth")
        expendable = alternatives[0]
        self.assertEqual(expendable.installed_earth_hardware_t, 0.0)
        self.assertGreater(expendable.earth_dry_hardware_flow_t_per_year, 0.0)

    def test_orbital_lox_reduces_but_does_not_erase_earth_propellant(self) -> None:
        surface = screen_lunar_delivery_alternatives(500.0, "surface_lox")
        orbital = screen_lunar_delivery_alternatives(500.0, "surface_and_orbit_lox")
        for surface_row, orbital_row in zip(surface, orbital):
            self.assertLess(
                orbital_row.earth_propellant_t_per_year,
                surface_row.earth_propellant_t_per_year,
            )

    def test_reusable_lander_closes_orbital_lox_self_supply(self) -> None:
        free_orbit_lox = screen_lunar_delivery_alternatives(
            500.0, "surface_and_orbit_lox"
        )[1]
        self.assertTrue(free_orbit_lox.orbital_lox_delivery_closed)
        self.assertEqual(
            free_orbit_lox.orbital_lox_delivery_mode,
            "reusable_lander_self_supply",
        )
        self.assertAlmostEqual(
            free_orbit_lox.orbital_lox_demand_t_per_year,
            free_orbit_lox.lunar_lox_delivered_to_orbit_t_per_year,
        )
        self.assertGreater(free_orbit_lox.total_propellant_capacity_t, 24.6)
        self.assertGreater(free_orbit_lox.vehicle_dry_mass_t, 9.8)
        self.assertGreater(free_orbit_lox.incremental_tank_system_dry_mass_t, 0.0)
        self.assertAlmostEqual(
            free_orbit_lox.incremental_tank_system_dry_mass_t,
            (free_orbit_lox.total_propellant_capacity_t - 24.6) * (9.8 / 24.6),
        )
        self.assertLessEqual(
            1.05 * free_orbit_lox.maximum_lox_loaded_t,
            free_orbit_lox.lox_tank_capacity_t + 1e-9,
        )
        self.assertLessEqual(
            1.05 * free_orbit_lox.maximum_fuel_loaded_t,
            free_orbit_lox.fuel_tank_capacity_t + 1e-9,
        )
        self.assertTrue(free_orbit_lox.tank_reserve_closed)
        self.assertTrue(free_orbit_lox.execution_closed)

    def test_unmodeled_expendable_tanker_is_not_a_closed_comparison(self) -> None:
        expendable = screen_lunar_delivery_alternatives(500.0, "surface_and_orbit_lox")[
            0
        ]
        comparison = compare_lunar_tether_to_landers(500.0, "surface_and_orbit_lox")[0]
        self.assertFalse(expendable.orbital_lox_delivery_closed)
        self.assertFalse(comparison.comparison_mass_flow_closed)
        self.assertTrue(math.isinf(comparison.payback_years))

    def test_lunar_tether_allocates_counterflow_to_orbital_lox(self) -> None:
        default_ballast = screen_lunar_delivery_alternatives(
            500.0, "surface_and_orbit_lox"
        )[2]
        self.assertTrue(default_ballast.orbital_lox_delivery_closed)
        self.assertEqual(
            default_ballast.counterflow_capacity_status,
            "lunar_ballast_available",
        )
        tether = screen_lunar_delivery_alternatives(
            500.0,
            "surface_and_orbit_lox",
            LifecycleAssumptions(available_lunar_tether_counterflow_t_per_year=600.0),
        )[2]
        self.assertTrue(tether.orbital_lox_delivery_closed)
        self.assertGreater(tether.lunar_lox_delivered_to_orbit_t_per_year, 0.0)
        self.assertLess(
            tether.lunar_lox_delivered_to_orbit_t_per_year,
            tether.required_outbound_counterflow_t_per_year,
        )

    def test_earth_tether_is_incremental_to_earth_orbit_lox(self) -> None:
        result = screen_earth_tether(self.architecture, self.scenario, 219.0)
        self.assertGreater(
            result.earth_mass_saved_per_t_thrown_before_earth_orbit_lox,
            result.earth_mass_saved_per_t_thrown_after_earth_orbit_lox,
        )
        self.assertGreater(result.recharge_surface_launch_t_per_event, 0.0)
        self.assertLess(
            result.conditional_lifecycle_payback_years_after_earth_orbit_lox,
            3.0,
        )

    def test_earth_tether_uses_generic_equipment_throughput(self) -> None:
        result = screen_earth_tether_throughput(
            self.scenario,
            useful_inbound_cargo_t_per_year=500.0,
            useful_cargo_t_per_event=50.0,
            assumptions=LifecycleAssumptions(
                available_earth_tether_recharge_launch_t_per_year=700.0
            ),
        )
        self.assertEqual(result.cargo_class, "inbound_equipment")
        self.assertAlmostEqual(result.tli_throw_mass_t_per_year, 550.0)
        self.assertAlmostEqual(result.throw_events_per_year, 10.0)
        self.assertTrue(result.throughput_feasible)
        self.assertEqual(
            result.qualified_payback_years_before_earth_orbit_lox,
            result.conditional_lifecycle_payback_years_before_earth_orbit_lox,
        )

    def test_earth_tether_throughput_limit_is_separate_from_payback(self) -> None:
        result = screen_earth_tether_throughput(
            self.scenario,
            useful_inbound_cargo_t_per_year=20_000.0,
            useful_cargo_t_per_event=50.0,
        )
        self.assertLess(
            result.conditional_lifecycle_payback_years_after_earth_orbit_lox,
            3.0,
        )
        self.assertFalse(result.throughput_feasible)
        self.assertFalse(result.reset_feasible)

    def test_earth_tether_recharge_efficiency_can_fail_capacity_without_changing_boundary_payback(
        self,
    ) -> None:
        available = 1_000.0
        high = screen_earth_tether_throughput(
            self.scenario,
            500.0,
            assumptions=LifecycleAssumptions(
                available_earth_tether_recharge_launch_t_per_year=available,
            ),
        )
        low = screen_earth_tether_throughput(
            self.scenario,
            500.0,
            assumptions=LifecycleAssumptions(
                earth_tether_energy_efficiency=0.10,
                earth_tether_angular_efficiency=0.10,
                available_earth_tether_recharge_launch_t_per_year=available,
            ),
        )
        self.assertAlmostEqual(
            high.simple_payback_years_before_earth_orbit_lox,
            low.simple_payback_years_before_earth_orbit_lox,
        )
        self.assertTrue(high.throughput_feasible)
        self.assertFalse(low.throughput_feasible)
        self.assertEqual(low.recharge_capacity_status, "insufficient")

    def test_earth_tether_service_replacement_can_erase_long_payback(self) -> None:
        result = screen_earth_tether_throughput(self.scenario, 500.0)
        self.assertTrue(
            math.isfinite(result.simple_payback_years_after_earth_orbit_lox)
        )
        self.assertTrue(
            math.isinf(result.conditional_lifecycle_payback_years_after_earth_orbit_lox)
        )

    def test_earth_tether_payback_worsens_with_structural_mass(self) -> None:
        light = screen_earth_tether_throughput(
            self.scenario,
            5_000.0,
            assumptions=LifecycleAssumptions(earth_tether_mass_ratio=5.0),
        )
        heavy = screen_earth_tether_throughput(
            self.scenario,
            5_000.0,
            assumptions=LifecycleAssumptions(earth_tether_mass_ratio=20.0),
        )
        self.assertLess(light.installed_earth_mass_t, heavy.installed_earth_mass_t)
        self.assertLess(
            light.conditional_lifecycle_payback_years_after_earth_orbit_lox,
            heavy.conditional_lifecycle_payback_years_after_earth_orbit_lox,
        )

    def test_earth_launch_ledger_recurses_capture_then_tli_then_ascent(self) -> None:
        conventional = screen_earth_launch_burden(
            100.0, self.architecture, self.scenario
        )
        no_capture = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            avoids_lunar_capture_burn=True,
        )
        no_transfer_burns = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            avoids_lunar_capture_burn=True,
            avoids_tli_burn=True,
        )
        self.assertGreater(
            conventional.earth_surface_wet_mass_t,
            no_capture.earth_surface_wet_mass_t,
        )
        self.assertGreater(
            no_capture.earth_surface_wet_mass_t,
            no_transfer_burns.earth_surface_wet_mass_t,
        )
        self.assertAlmostEqual(no_transfer_burns.leo_stack_t, 100.0)
        self.assertAlmostEqual(
            conventional.leo_stack_t,
            100.0
            + conventional.lunar_capture_stage_dry_t
            + conventional.lunar_capture_propellant_t
            + conventional.tli_stage_dry_t
            + conventional.tli_propellant_t,
        )
        self.assertAlmostEqual(
            conventional.earth_origin_mass_to_leo_t,
            conventional.earth_dry_hardware_to_leo_t
            + conventional.earth_oxidizer_to_leo_t
            + conventional.earth_fuel_to_leo_t,
        )

    def test_explicit_capture_delta_v_replaces_but_does_not_erase_capture(self) -> None:
        conventional = screen_earth_launch_burden(
            100.0, self.architecture, self.scenario
        )
        reduced = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            lunar_capture_dv_m_s=300.0,
        )
        direct_catch = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            lunar_capture_dv_m_s=0.0,
        )
        self.assertGreater(reduced.lunar_capture_propellant_t, 0.0)
        self.assertLess(
            reduced.lunar_capture_propellant_t,
            conventional.lunar_capture_propellant_t,
        )
        self.assertEqual(direct_catch.lunar_capture_propellant_t, 0.0)

    def test_lunar_tether_capture_credit_requires_explicit_interface(self) -> None:
        ordinary = screen_end_to_end_architectures(
            self.architecture, self.scenario, 500.0
        )[4]
        assisted = screen_end_to_end_architectures(
            self.architecture,
            self.scenario,
            500.0,
            LifecycleAssumptions(lunar_tether_capture_dv_m_s=300.0),
        )[4]
        self.assertGreater(ordinary.annual_lunar_capture_propellant_t, 0.0)
        self.assertGreater(assisted.annual_lunar_capture_propellant_t, 0.0)
        self.assertLess(
            assisted.annual_lunar_capture_propellant_t,
            ordinary.annual_lunar_capture_propellant_t,
        )

    def test_lunar_lox_at_leo_displaces_oxidizer_but_not_earth_fuel(self) -> None:
        earth = screen_earth_launch_burden(100.0, self.architecture, self.scenario)
        lunar_lox = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            earth_orbit_oxidizer_source="lunar",
        )
        self.assertEqual(lunar_lox.earth_oxidizer_to_leo_t, 0.0)
        self.assertGreater(lunar_lox.earth_fuel_to_leo_t, 0.0)
        self.assertAlmostEqual(lunar_lox.earth_fuel_to_leo_t, earth.earth_fuel_to_leo_t)
        self.assertLess(
            lunar_lox.earth_origin_mass_to_leo_t,
            earth.earth_origin_mass_to_leo_t,
        )

    def test_earth_tether_handoff_is_raised_from_reference_leo(self) -> None:
        at_reference_leo = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            avoids_tli_burn=True,
            avoids_lunar_capture_burn=True,
        )
        at_tether_handoff = screen_earth_launch_burden(
            100.0,
            self.architecture,
            self.scenario,
            avoids_tli_burn=True,
            avoids_lunar_capture_burn=True,
            requires_earth_tether_handoff_raise=True,
        )
        self.assertEqual(at_reference_leo.earth_origin_mass_to_leo_t, 100.0)
        self.assertGreater(at_tether_handoff.earth_handoff_propellant_t, 0.0)
        self.assertGreater(
            at_tether_handoff.earth_origin_mass_to_leo_t,
            at_reference_leo.earth_origin_mass_to_leo_t,
        )

    def test_end_to_end_tethers_reduce_equivalent_mass_to_leo(self) -> None:
        rows = screen_end_to_end_architectures(self.architecture, self.scenario, 500.0)
        baseline = rows[0]
        both_tethers = rows[-1]
        self.assertGreater(baseline.annual_earth_origin_mass_to_leo_t, 0.0)
        self.assertLess(
            both_tethers.annual_earth_origin_mass_to_leo_t,
            baseline.annual_earth_origin_mass_to_leo_t,
        )
        self.assertGreater(
            both_tethers.annual_earth_surface_wet_mass_saved_vs_expendable_t,
            0.0,
        )
        self.assertLess(
            both_tethers.earth_tether_recharge_fraction_of_lunar_exports,
            0.01,
        )
        self.assertEqual(both_tethers.lunar_transport_cadence_status, "closed")
        self.assertEqual(both_tethers.earth_tether_cadence_status, "closed")
        self.assertEqual(both_tethers.oxygen_capacity_status, "closed")
        for row in rows:
            self.assertAlmostEqual(
                row.annual_earth_origin_mass_to_leo_t,
                row.annual_earth_dry_hardware_to_leo_t
                + row.annual_earth_oxidizer_to_leo_t
                + row.annual_earth_fuel_to_leo_t,
            )
            self.assertAlmostEqual(
                row.annual_earth_surface_wet_mass_t,
                row.annual_earth_origin_mass_to_leo_t
                + row.annual_earth_to_leo_propellant_t,
            )

    def test_end_to_end_oxygen_capacity_is_an_explicit_gate(self) -> None:
        rows = screen_end_to_end_architectures(
            self.architecture, self.scenario, 5_000.0
        )
        reusable_orbital_lox = rows[2]
        lunar_tether = rows[4]
        self.assertEqual(reusable_orbital_lox.oxygen_capacity_status, "insufficient")
        self.assertEqual(lunar_tether.oxygen_capacity_status, "closed")
        high_flow_rows = screen_end_to_end_architectures(
            self.architecture, self.scenario, 20_000.0
        )
        self.assertEqual(
            high_flow_rows[3].oxygen_shuttle_cadence_status,
            "insufficient",
        )

    def test_aerocapture_oxygen_shuttle_closes_net_delivery_and_keeps_fuel_earth(
        self,
    ) -> None:
        lunar_return_lox = screen_lunar_oxygen_depot_delivery(
            self.architecture,
            self.scenario,
            1_000.0,
            "LEO",
            lunar_lox_supplies_return_oxidizer=True,
        )
        earth_return_lox = screen_lunar_oxygen_depot_delivery(
            self.architecture,
            self.scenario,
            1_000.0,
            "LEO",
            lunar_lox_supplies_return_oxidizer=False,
        )
        self.assertAlmostEqual(
            lunar_return_lox.net_lunar_lox_delivered_t_per_year, 1_000.0
        )
        self.assertTrue(lunar_return_lox.oxygen_mass_closed)
        self.assertEqual(lunar_return_lox.reference_leo_altitude_km, 400.0)
        self.assertEqual(lunar_return_lox.reference_leo_inclination_deg, 28.5)
        self.assertGreater(lunar_return_lox.earth_fuel_to_leo_t_per_year, 0.0)
        self.assertEqual(lunar_return_lox.earth_oxidizer_to_leo_t_per_year, 0.0)
        self.assertGreater(earth_return_lox.earth_oxidizer_to_leo_t_per_year, 0.0)
        self.assertEqual(lunar_return_lox.initial_shuttle_mass_to_leo_t, 40.0)
        self.assertEqual(lunar_return_lox.initial_depot_mass_to_leo_t, 500.0)
        self.assertEqual(lunar_return_lox.initial_total_mass_to_leo_t, 540.0)

    def test_tether_mismatch_energy_scales_linearly(self) -> None:
        one = screen_tether_mismatch_energy(20.0, 10.0, 0.01)
        five = screen_tether_mismatch_energy(20.0, 10.0, 0.05)
        self.assertAlmostEqual(
            five.recovery_energy_kwh_per_event,
            5.0 * one.recovery_energy_kwh_per_event,
        )

    def test_tether_taper_worsens_with_safety_factor(self) -> None:
        nominal = screen_tether_taper_ratio(2.0, 1.0)
        conservative = screen_tether_taper_ratio(2.0, 2.0)
        self.assertGreater(
            conservative.ideal_root_to_tip_area_ratio,
            nominal.ideal_root_to_tip_area_ratio,
        )


if __name__ == "__main__":
    unittest.main()
