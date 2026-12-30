"""Known projections are generated separately, without modifying image data."""
from copy import deepcopy
from types import SimpleNamespace
import json
import unittest

import cv2 as cv
import numpy as np

from pupilforge import tracks
from pupilforge.registration import proposals
from pupilforge.stage import merged


def frame(dx=0,dy=0,scale=1.,seed=35):
    rng = np.random.default_rng(seed)
    canvas = np.full((160,200,3),26,"u1")
    for x,y in rng.uniform([10,10],[190,150],size=(68,2)):
        centre = (round((x-100)*scale+100+dx),round((y-80)*scale+80+dy))
        cv.circle(canvas,centre,int(rng.integers(2,6)),(205,116,74),-1,cv.LINE_AA)
    return canvas


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        camera = dict(eye=[0,-3,1],target=[0,0,1],fov=60,keys=[
            dict(frame=5,target=[0,.1,1],fov=56,focus=3.1),
            dict(frame=9,eye=[0,-2.8,1],focus=3.0)])
        self.shot = SimpleNamespace(frames=9,document={"camera":camera},
                                    cameras=tracks._camera(camera,9))
        self.image = frame()

    def test_pan_sign_without_changing_motion(self):
        shot = self.shot
        original = deepcopy(shot.document)
        options = proposals(shot,[1],[self.image],[frame(4,-3)])
        self.assertTrue(1<=len(options)<=3)
        json.dumps(options,allow_nan=False)
        label,patch = options[0]
        self.assertEqual(set(patch),{"camera"})
        self.assertEqual(shot.document,original)
        new = merged(original,patch)["camera"]
        self.assertLess(new["target"][0],0.)
        self.assertLess(new["target"][2],1.)
        track = tracks._camera(new,9)
        np.testing.assert_allclose(track[:,3:6],shot.cameras[:,3:6])
        old = original["camera"]
        np.testing.assert_allclose(np.subtract(new["target"],old["target"]),
                                   np.subtract(new["keys"][0]["target"],old["keys"][0]["target"]))
        self.assertEqual(new["keys"][1],old["keys"][1])

    def test_focal_change_preserves_keys(self):
        shot = self.shot
        options = proposals(shot,[1,5],[self.image]*2,[frame(scale=1.04)]*2)
        camera = merged(shot.document,options[0][1])["camera"]
        self.assertLess(camera["fov"],60)
        self.assertLess(camera["keys"][0]["fov"],56)
        self.assertEqual(camera["keys"][0]["focus"],3.1)
        self.assertNotIn("fov",camera["keys"][1])

    def test_no_evidence_or_conflicting_frames(self):
        a = self.image
        for ref in (a,np.zeros_like(a),frame(seed=107)):
            self.assertEqual(proposals(self.shot,[1],[a],[ref]),[])
        self.assertEqual(proposals(self.shot,[1,5],[a,a],[frame(-4),frame(4)]),[])
