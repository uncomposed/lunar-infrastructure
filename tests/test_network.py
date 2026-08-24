from __future__ import annotations

import math
import unittest

from lunar_trade.network import (
    architecture_pareto_front,
    earth_tether_closure,
    evaluate_direct_mdr,
    evaluate_reusable_network,
    lunar_node_options,
    propellant_fraction,
)
from lunar_trade.network_models import (
    DirectMDRDesign,
    NetworkScenario,
    ReusableNetworkDesign,
)
from lunar_trade.bootstrap import build_bootstrap_plan


class NetworkAccountingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenario = NetworkScenario()
        cls.node = lunar_node_options()["rgt_seed_n95_hp150"]

    def network_design(
        self,
        *,
        dry_fraction: float = 0.15,
        fleet_size: int = 6,
        efficiency: float = 0.80,
    ) -> ReusableNetworkDesign:
        return ReusableNetworkDesign(
            node_id=self.node.node_id,
            shuttle_payload_t=2_000.0,
            shuttle_dry_fraction_of_payload=dry_fraction,
            fleet_size=fleet_size,
            aerobrake_days=10.0,
            earth_tether_energy_efficiency=efficiency,
            earth_tether_angular_efficiency=efficiency,
            earth_tether_mass_ratio=10.0,
            earth_return_mode="depot_propulsive",
        )

    def test_rocket_equation_reference(self) -> None:
        expected = 1.0 - math.exp(-3_000.0 / (9.80665 * 230.0))
        self.assertAlmostEqual(propellant_fraction(3_000.0, 230.0), expected)

    def test_earth_tether_closes_energy_and_angular_momentum_separately(self) -> None:
        closure = earth_tether_closure(100.0, 0.8, 0.8, self.scenario)
        self.assertAlmostEqual(closure.recharge_catch_mass_t, 125.0)
        self.assertAlmostEqual(closure.energy_residual_fraction, 0.0, places=12)
        self.assertAlmostEqual(
            closure.angular_momentum_residual_fraction, 0.0, places=12
        )
        self.assertGreater(closure.throw_delta_v_m_s, 2_500.0)

    def test_earth_tether_uses_the_controlling_independent_balance(self) -> None:
        closure = earth_tether_closure(100.0, 0.9, 0.6, self.scenario)
        self.assertEqual(closure.controlling_balance, "angular_momentum")
        self.assertAlmostEqual(closure.recharge_catch_mass_t, 100.0 / 0.6)
        self.assertGreater(closure.energy_residual_fraction, 0.0)
        self.assertAlmostEqual(
            closure.angular_momentum_residual_fraction, 0.0, places=12
        )

    def test_reusable_network_closes_mass_and_uses_depots(self) -> None:
        result = evaluate_reusable_network(
            self.network_design(), self.node, self.scenario
        )
        self.assertTrue(result.feasible, result.rejection_reasons)
        self.assertAlmostEqual(result.mass_closure_residual_t_per_year, 0.0)
        self.assertGreater(result.primary_delivered_t_per_year, 0.0)
        self.assertEqual(result.recharge_catch_t_per_year, 0.0)
        self.assertEqual(result.credited_delivered_t_per_year, result.primary_delivered_t_per_year)
        self.assertIsNone(result.earth_tether)
        self.assertIsNotNone(result.shuttle_burns)
        self.assertGreater(result.earth_propellant_t_per_year, 0.0)

    def test_lower_dry_mass_reduces_empty_leg_propellant(self) -> None:
        light = evaluate_reusable_network(
            self.network_design(dry_fraction=0.08), self.node, self.scenario
        )
        heavy = evaluate_reusable_network(
            self.network_design(dry_fraction=0.25), self.node, self.scenario
        )
        assert light.shuttle_burns is not None and heavy.shuttle_burns is not None
        self.assertLess(light.shuttle_burns.earth_depot_propellant_t_per_cycle,
                        heavy.shuttle_burns.earth_depot_propellant_t_per_cycle)

    def test_packet_partition_and_driver_metrics_are_explicit(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        assert result.packet_cycle is not None and result.mass_driver is not None
        packet = result.packet_cycle
        self.assertAlmostEqual(
            packet.propellant_fraction + packet.reusable_hardware_fraction + packet.casing_payload_fraction,
            1.0,
        )
        self.assertAlmostEqual(result.mass_driver.packet_mass_t, 1.0)
        self.assertAlmostEqual(result.mass_driver.track_length_km, 10.0)
        self.assertLess(result.mass_driver.peak_electrical_power_mw, 1_000.0)
        self.assertGreater(packet.reusable_inventory_p95_t, packet.reusable_inventory_p50_t)
        self.assertGreater(packet.reusable_return_t_per_year, packet.reusable_replacement_t_per_year)

    def test_shuttle_tank_is_sized_by_a_single_depot_loading_event(self) -> None:
        result = evaluate_reusable_network(self.network_design(dry_fraction=0.08), self.node, self.scenario)
        assert result.shuttle_burns is not None
        burns = result.shuttle_burns
        self.assertAlmostEqual(
            burns.tank_capacity_t,
            max(burns.earth_depot_propellant_t_per_cycle, burns.lunar_depot_propellant_t_per_cycle),
        )
        self.assertEqual(burns.tank_driver, "lunar_departure_loaded")

    def test_isru_ballast_is_not_counted_as_earth_origin_mass(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        assert result.lunar_tether_buffer is not None
        self.assertAlmostEqual(result.lunar_tether_buffer.isru_ballast_t, 500.0)
        self.assertAlmostEqual(
            result.orbital_infrastructure_mass_t - result.earth_origin_permanent_infrastructure_mass_t,
            500.0,
        )

    def test_isru_ballast_reduces_reference_orbital_kick(self) -> None:
        no_ballast = evaluate_reusable_network(
            self.network_design(),
            self.node,
            NetworkScenario(lunar_tether_isru_ballast_t=0.0),
        )
        ballasted = evaluate_reusable_network(
            self.network_design(), self.node, self.scenario
        )
        assert no_ballast.lunar_tether_buffer is not None
        assert ballasted.lunar_tether_buffer is not None
        self.assertLess(
            ballasted.lunar_tether_buffer.reference_orbital_kick_m_s,
            no_ballast.lunar_tether_buffer.reference_orbital_kick_m_s,
        )

    def test_mass_provenance_separates_seed_stock_and_annual_flows(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        assert result.mass_provenance is not None
        source = result.mass_provenance
        self.assertAlmostEqual(
            source.earth_sourced_initial_architecture_p50_t,
            source.earth_sourced_orbital_permanent_t
            + source.earth_sourced_surface_industrial_seed_t
            + source.earth_sourced_packet_module_inventory_p50_t,
        )
        self.assertAlmostEqual(
            source.earth_sourced_lunar_resupply_t_per_year,
            source.earth_sourced_packet_module_replacements_t_per_year
            + source.earth_sourced_tps_replacements_t_per_year
            + source.earth_sourced_distribution_hardware_t_per_year,
        )
        self.assertGreater(source.lunar_isru_surface_consumed_t_per_year, 0.0)

    def test_bootstrap_closes_reference_import_and_switches_tether_role(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        plan = build_bootstrap_plan(result, self.scenario)
        self.assertAlmostEqual(
            sum(phase.earth_sourced_import_t for phase in plan.phases),
            plan.development_import_reference_t,
        )
        self.assertIn("Deploy", plan.phases[1].tether_primary_role)
        self.assertIn("Return reusable packet", plan.phases[-1].tether_primary_role)
        self.assertEqual(
            plan.phases[-1].packet_module_return_t_per_year,
            plan.mature_packet_module_return_t_per_year,
        )

    def test_precursor_is_small_and_independent_of_mature_mining_plant(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        reference = build_bootstrap_plan(result, self.scenario)
        self.assertAlmostEqual(reference.phases[0].earth_sourced_import_t, 8.0)
        self.assertEqual(reference.phases[0].mining_capacity_t_per_year, 0.0)

        light_seed_scenario = NetworkScenario(
            mining_refining_earth_sourced_mass_t=3_000.0
        )
        light_seed_result = evaluate_reusable_network(
            self.network_design(), self.node, light_seed_scenario
        )
        light_seed = build_bootstrap_plan(light_seed_result, light_seed_scenario)
        self.assertAlmostEqual(light_seed.phases[0].earth_sourced_import_t, 8.0)

    def test_no_industrial_mining_precedes_tether_acceptance(self) -> None:
        result = evaluate_reusable_network(self.network_design(), self.node, self.scenario)
        plan = build_bootstrap_plan(result, self.scenario)
        for phase in plan.phases[:3]:
            self.assertFalse(phase.industrial_mining_enabled)
            self.assertEqual(phase.mining_capacity_t_per_year, 0.0)
        self.assertTrue(plan.phases[3].industrial_mining_enabled)
        self.assertIn("after tether acceptance", plan.phases[3].import_scope)

    def test_more_shuttles_do_not_reduce_capacity(self) -> None:
        small_fleet = evaluate_reusable_network(
            self.network_design(fleet_size=2), self.node, self.scenario
        )
        large_fleet = evaluate_reusable_network(
            self.network_design(fleet_size=12), self.node, self.scenario
        )
        self.assertGreaterEqual(
            large_fleet.primary_delivered_t_per_year,
            small_fleet.primary_delivered_t_per_year,
        )

    def test_direct_mdr_keeps_recovered_hardware_out_of_primary_cargo(self) -> None:
        result = evaluate_direct_mdr(
            DirectMDRDesign(3_000.0, 2.33, 4), self.scenario
        )
        self.assertTrue(result.feasible)
        self.assertEqual(result.recharge_catch_t_per_year, 0.0)
        self.assertGreater(
            result.credited_delivered_t_per_year,
            result.primary_delivered_t_per_year,
        )
        self.assertAlmostEqual(result.mass_closure_residual_t_per_year, 0.0)

    def test_pareto_keeps_distinct_architecture_trades(self) -> None:
        direct = evaluate_direct_mdr(
            DirectMDRDesign(3_000.0, 2.33, 4), self.scenario
        )
        network = evaluate_reusable_network(
            self.network_design(), self.node, self.scenario
        )
        front = architecture_pareto_front([direct, network])
        self.assertTrue(front)
        self.assertTrue(all(result.feasible for result in front))


if __name__ == "__main__":
    unittest.main()
