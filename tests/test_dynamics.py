"""End-to-end motion checks independent of a CPU or GPU ray backend."""
import unittest

import numpy as np

from pupilforge import BOULEVARD_FRAMES
from pupilforge.dynamics import simulate
from pupilforge.metropolis import ego, shot_time


class DynamicsTests(unittest.TestCase):
    def test_steering_drives_the_path_and_preserves_the_entry(self):
        motion = simulate(steer=[0., 1., 1.], speed=[24.93, 24.93, 31.])
        for values in motion.values():
            self.assertEqual(values.shape, (3, BOULEVARD_FRAMES))
            self.assertTrue(np.isfinite(values).all())
        ref = np.array([ego(shot_time(f, True)) for f in range(1, BOULEVARD_FRAMES+1)])
        np.testing.assert_allclose(motion['distance'][:,0], ref[0,0])
        np.testing.assert_allclose(motion['speed'][1], ref[:,1])
        np.testing.assert_allclose(motion['distance'][1], ref[:,0], atol=.04)
        np.testing.assert_allclose(motion['steering'], 14.5*motion['wheel'])
        # Left correction on the mirror check, leftward travel after it.
        self.assertLess(motion['wheel'][1,24], motion['wheel'][0,24])
        self.assertLess(motion['lateral'][1,55], motion['lateral'][0,55]-.10)
        self.assertLess(motion['demand'][1].max(), 1.)

    def test_paint_limits_combined_braking_and_turning_only_on_contact(self):
        # The second pair straddles the left divider. Change only the
        # paint's friction coefficient within each pair.
        r = simulate(speed=29., brake=5.2, offset=[0., 0., -.587, -.587],
                     paint=[.79, .10, .79, .10])
        self.assertFalse(r['on_paint'][0].any())
        np.testing.assert_array_equal(r['speed'][0], r['speed'][1])
        self.assertGreater(r['on_paint'][3].max(), .2)
        self.assertLess(r['demand'][2].max(), 1.)
        self.assertGreater(r['demand'][3].max(), 1.)
        self.assertGreater(r['speed'][3,-1], r['speed'][2,-1]+.1)
        self.assertGreater(abs(r['lateral'][3,-1]-r['lateral'][2,-1]), .1)

    def test_entry_speed_can_exceed_cornering_grip(self):
        r = simulate(speed=[24., 32.], brake=5., grip=.61)
        self.assertLess(r['demand'][0].max(), 1.)
        self.assertGreater(r['demand'][1].max(), 1.)
        self.assertLess(abs(r['slip'][0]).max(), .04)
        self.assertGreater(abs(r['slip'][1]).max(), .1)
        self.assertGreater(abs(r['lateral'][1]).max(), .5)

    def test_contact_delay_and_brake_dive(self):
        r = simulate(roughness=[0., 1., 0.], steer=0., brake=[0., 0., 4.27])
        self.assertFalse(r['pitch'][0].any())
        self.assertGreater(np.ptp(r['lift'][1]), .003)
        # At 24.93 m/s it takes 2.6 frames to cover one wheelbase.
        lag = np.correlate(r['rear'][1], r['front'][1], 'full').argmax()-(BOULEVARD_FRAMES-1)
        self.assertIn(lag, (2, 3))
        self.assertGreater(r['front'][2,-1], .01)
        self.assertLess(r['rear'][2,-1], -.01)
        self.assertLess(r['pitch'][2,-1], -.01)

    def test_incompatible_or_nonfinite_batches_fail_before_the_solve(self):
        for params in (dict(grip=[.6, np.nan]), dict(speed=[24., 26.], offset=[0., .1, .2]),
                       dict(steer=True), dict(brakes=1.), dict(speed=0.)):
            with self.assertRaises(ValueError):
                simulate(**params)
