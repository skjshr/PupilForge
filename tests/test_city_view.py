"""Camera-space checks that do not need a GPU or native library."""
from pathlib import Path
import runpy
import unittest

import numpy as np

from pupilforge.metropolis import CityView, camera


class CityViewTests(unittest.TestCase):
    def test_moving_view_aims_at_target_and_keeps_shot_clock(self):
        # CI runs against an installed wheel, outside the example's checkout.
        script = Path(__file__).resolve().parents[1] / "inspect_boulevard.py"
        path = runpy.run_path(str(script))["path"]
        for t in np.linspace(0, 1, 17):
            x, y, z, tx, ty, tz, f = path(t)
            view = CityView((x,y,z), (tx,ty,tz), float(f), exterior=bool(y>2.18))
            cam = view._camera(98, 720)
            self.assertEqual(cam[2], camera(98,720,True)[2])
            axes = cam[6:15].reshape(3,3)
            np.testing.assert_allclose(axes @ axes.T, np.eye(3), atol=2e-7)
            u, v, depth = axes @ (np.array([tx,ty,tz]) - cam[3:6])
            self.assertGreater(depth, 0.)
            self.assertLess(np.hypot(u,v) * cam[15] / depth, .001)
            self.assertGreater(axes[1,2], 0.)

    def test_tracking_camera_follows_taxi_and_advances_clock(self):
        script = Path(__file__).resolve().parents[1] / "inspect_boulevard.py"
        example = runpy.run_path(str(script))
        view = example["TaxiView"]
        from pupilforge import boulevard
        from pupilforge.metropolis import curve, ego, shot_time
        for frame in (44, 91, 139):
            rig = view(frame)
            cam = rig._camera(frame,624)
            self.assertEqual(cam[2],camera(frame,624,True)[2])
            t = shot_time(frame, True)
            _,_,lane,station,*_ = next(v for v in boulevard.traffic(t) if v[0]=="taxi")
            distance,velocity = ego(t)
            # The aim point stays within centimetres of the cabin centre.
            target = (*curve(lane,station-distance+2.14,boulevard.RADIUS),.863)
            screen = cam[6:15].reshape(3,3) @ (target-cam[3:6])
            self.assertGreater(screen[2],0.)
            self.assertLess(np.linalg.norm(screen[:2]),.05)
            self.assertTrue(np.isfinite(rig._motion(velocity,boulevard.RADIUS)).all())

    def test_invalid_directions_and_focal_lengths(self):
        for target in ((0,0,0), (0,0,1), (1,0), (1,np.nan,1)):
            with self.assertRaises(ValueError):
                CityView((0,0,0), target)
        for f in (0., np.inf, True):
            with self.assertRaises(ValueError):
                CityView((0,0,0), (1,2,3), f)

    def test_rig_follows_car_around_corner(self):
        view = CityView((1,10,1), (3,7,1), exterior=True)
        spin, delta = view._motion(20,-250).reshape(2,3)
        self.assertGreater(spin[2], 0)
        # On a left bend the point ahead of the driver travels to the left.
        np.testing.assert_allclose(delta, (-.80,.08,0.), atol=1e-6)
