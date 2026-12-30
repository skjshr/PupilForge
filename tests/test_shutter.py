"""A real animated object moves within the shutter, without rotating the camera."""
import os
import unittest

import numpy as np

from pupilforge.studio import Studio
from pupilforge.studio_api import action


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"),"Needs a matching native tracer")
class ShutterTests(unittest.TestCase):
    def test_spin_and_short_shutter(self):
        doc = dict(aspect=[1,1],frames=3,shutter=1,
                   camera=dict(eye=[0,0,4],target=[0,0,0],up=[0,1,0],fov=42),
                   materials={"white":{"color":[1,1,1]}},
                   objects={"bar":dict(shape="box",size=[2.5,.12,.12],material="white",
                                       rotation=[0,0,-60],keys=[dict(frame=3,rotation=[0,0,60])])})
        with Studio(doc,"native") as s:
            np.testing.assert_allclose(s.active.spin[1,0],[0,0,8*np.pi],rtol=1.e-5)
            def draw():
                return s.preview([2],height=80,samples=32,layer="albedo")[1][:,:,0]
            moving = draw()
            s.edit(s.revision,patch={"shutter":0})
            sharp = draw()
            self.assertGreater((moving>30).sum(),2*(sharp>30).sum())
            self.assertGreater(sharp[40,64],moving[40,64])
            self.assertGreater(moving[40,40],235)

    def test_entry_water_switch_preserves_body_tracks(self):
        doc = dict(frames=9,materials={"m":{}},objects={
            "ball":dict(shape="sphere",radius=.12,material="m",position=[0,0,.6]),
            "pool":dict(shape="water",size=[2,2],resolution=[10,10],material="m")})
        args = dict(bodies={"ball":{"velocity":[0,0,-2]}},floor=-1,frames=[1,6,9])
        with Studio(doc,"native") as s:
            a,_ = action(s,"simulate",args)
            b,_ = action(s,"simulate",dict(args,water=True))
            self.assertEqual(a["patch"]["objects"]["ball"],b["patch"]["objects"]["ball"])
            self.assertNotIn("pool",a["patch"]["objects"])
            self.assertEqual(len(b["stats"]["ripples"]),1)
            s.edit(s.revision,patch=b["patch"])
            self.assertEqual(b["candidate_revision"],s.revision)
