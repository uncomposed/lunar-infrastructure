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

    def test_reusable_network_closes_mass_and_keeps_streams_separate(self) -> None:
        result = evaluate_reusable_network(
            self.network_design(), self.node, self.scenario
        )
        self.assertTrue(result.feasible, result.rejection_reasons)
        self.assertAlmostEqual(result.mass_closure_residual_t_per_year, 0.0)
        self.assertGreater(result.primary_delivered_t_per_year, 0.0)
        self.assertGreater(result.recharge_catch_t_per_year, 0.0)
        self.assertGreater(
            result.credited_delivered_t_per_year,
            result.primary_delivered_t_per_year,
        )

    def test_lower_dry_mass_reduces_recharge_ratio(self) -> None:
        light = evaluate_reusable_network(
            self.network_design(dry_fraction=0.08), self.node, self.scenario
        )
        heavy = evaluate_reusable_network(
            self.network_design(dry_fraction=0.25), self.node, self.scenario
        )
        self.assertLess(
            light.recharge_mass_per_primary_mass,
            heavy.recharge_mass_per_primary_mass,
        )

    def test_mismatched_earth_tether_balances_fail_network_gate(self) -> None:
        design = ReusableNetworkDesign(
            node_id=self.node.node_id,
            shuttle_payload_t=2_000.0,
            shuttle_dry_fraction_of_payload=0.15,
            fleet_size=6,
            aerobrake_days=10.0,
            earth_tether_energy_efficiency=0.9,
            earth_tether_angular_efficiency=0.6,
            earth_tether_mass_ratio=10.0,
        )
        result = evaluate_reusable_network(design, self.node, self.scenario)
        self.assertFalse(result.feasible)
        self.assertIn(
            "Earth-tether energy balance does not close",
            result.rejection_reasons,
        )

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
