from dataclasses import replace
import math
import unittest

import numpy as np

from lunar_trade.bootstrap_sequence import (
    GOODS, MADE, SWING, BootstrapAssumptions, best_sequence, solve_sequence,
)


class BootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = BootstrapAssumptions(years=8.0)
        cls.plan = solve_sequence(cls.a, 3)

    def test_starts_from_nothing_within_budget(self):
        self.assertEqual(self.plan.oxygen[0], 0.0)
        spent = sum(self.plan.launched[g] for g in GOODS)
        for t, tonnes in enumerate(spent):
            self.assertLessEqual(tonnes, self.a.budget(t * 0.5) * 0.5 + 1e-4)

    def test_cargo_only_comes_from_earth(self):
        self.assertLessEqual(self.plan.landed_cargo[-1], self.plan.launched["cargo"].sum() + 1e-3)

    def test_oxygen_is_conserved(self):
        made = self.plan.oxygen.sum() + self.plan.launched["lox"].sum()
        self.assertLessEqual(sum(self.plan.burned_oxygen.values()), made + 1e-2)

    def test_tether_momentum_balances_every_step(self):
        for t in range(len(self.plan.oxygen)):
            net = sum((w if q == "MOON" else -w) * sum(self.plan.flows["tether", p, q, g][t] for g in GOODS)
                      for (p, q), (_, _, w) in SWING.items())
            self.assertAlmostEqual(net, 0.0, delta=1e-3)

    def test_tether_waits_for_hardware(self):
        moved = sum(self.plan.flows["tether", p, q, g] for p, q in SWING for g in GOODS)
        self.assertLess(moved[:3].sum(), 1e-6)
        self.assertGreater(moved.sum(), 1_000.0)
        self.assertIsNone(solve_sequence(self.a, 1))

    def test_landers_alone_match_hand_burns(self):
        # Every tonne on the Moon needs at least the single-stage propellant chain.
        bare = solve_sequence(replace(self.a, allow_plant=False, allow_aero=False), None)
        share = bare.landed_cargo[-1] / sum(v.sum() for v in bare.launched.values())
        self.assertLess(share, math.exp(-(4_040 + 1_870) / (450 * 9.80665)))
        self.assertGreater(share, 0.15)

    def test_oxygen_value_from_earth_rises_with_distance(self):
        bare = solve_sequence(replace(self.a, allow_plant=False), None)
        value = [np.mean(bare.oxygen_value[n][4:8]) for n in ("LEO", "GTO", "HEO", "LLO")]
        self.assertAlmostEqual(value[0], 1.0, places=6)
        self.assertEqual(value, sorted(value))

    def test_more_tools_never_hurt(self):
        a = replace(self.a, years=5.0)
        full = best_sequence(a).cargo_years
        for change in ({"allow_plant": False}, {"allow_aero": False}, {"allow_tether": False}):
            self.assertGreaterEqual(full * (1 + 1e-6), best_sequence(replace(a, **change)).cargo_years)

    def test_hybrid_factories_balance_metal_and_earth_parts(self):
        a = replace(self.a, allow_factories=True, slowdown=2.5)
        plan = solve_sequence(a, 2, 14)
        made = {m: v.sum() for m, v in plan.built.items() if m != "infra_l1"}
        needed = sum(made[m] * MADE[m] for m in made)
        self.assertGreater(made["infra"], 1_000.0)
        self.assertLessEqual(needed, plan.launched["chips"].sum() + 1e-2)
        self.assertGreaterEqual(plan.stocks["driver", "MOON"][13], a.driver_t - 1e-3)
        self.assertLess(sum(v[:14].sum() for v in plan.thrown.values()), 1e-6)

    def test_rejects_bad_inputs(self):
        for change in ({"isp_s": 0.0}, {"shield_fraction": 1.0}, {"moon_sun": 1.5}):
            with self.assertRaises(ValueError):
                replace(self.a, **change)


if __name__ == "__main__":
    unittest.main()
