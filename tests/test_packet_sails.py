import unittest

import numpy as np

from lunar_trade.l1_launch import find_transfers
from lunar_trade.packet_sails import HOURS, prepare, sight, steer


class PacketSailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shot = prepare(find_transfers(2.34, "east", longitudes=(-51, -47))[0])

    def test_flat_shot_leaves_its_own_horizon(self):
        self.assertTrue(all(seen is None for seen in sight(self.shot, "0")[:8]))
        self.assertTrue(any(sight(self.shot, "60")[:8]))

    def test_planar_motion_keeps_axes_apart(self):
        self.assertLess(np.abs(self.shot.effect[:, 1, :2]).max(), 1.0)
        self.assertLess(np.abs(self.shot.effect[:, 0, 2]).max(), 1.0)
        self.assertEqual(len(self.shot.effect), len(HOURS))

    def test_moon_lasers_beat_l1_at_equal_power(self):
        options = dict(sail_m=20.0, laser_w=1e8, wavelength_m=1.90685e-6, error=0.1, steerable=True, samples=12)
        moon, far = steer(self.shot, ("20", "60", "120"), **options), steer(self.shot, ("L1",), **options)
        self.assertGreater(moon["share_steered"], 0.9)
        self.assertGreater(moon["share_steered"], far["share_steered"])


if __name__ == "__main__":
    unittest.main()
