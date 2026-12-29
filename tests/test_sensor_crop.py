"""Full-resolution proof crops must match the developed frame down to grain."""
import unittest

import numpy as np

from pupilforge import sensor


class SensorCropTests(unittest.TestCase):
    def test_first_pass_and_replay_at_export_height(self):
        rng=np.random.default_rng(19)
        rgb=rng.random((1280,720,3),dtype='f')
        lights=(None,rng.random(rgb.shape,dtype='f')*.15,None)
        grade=dict(ev=.12,density=.96)
        first=sensor.develop(rgb,lights,178,grade)
        np.testing.assert_array_equal(sensor.develop(rgb,lights,178,grade),first)

    def test_regrade_and_edge_pixels(self):
        rng=np.random.default_rng(42)
        rgb=rng.random((1920,1080,3),dtype='f')**4
        lights=(None,rng.random(rgb.shape,dtype='f')*.08,None)
        crops=([113,411,610,396],[0,0,1,1],[1079,1919,1,1],[0,1737,1080,183])
        for grade in (dict(ev=-.6,density=1.14),dict(ev=.45,density=.65)):
            # Ask for the crop first, then check the same frame after a regrade.
            proof=sensor.develop_crop(rgb,lights,101,grade,crops[0])
            full=sensor.develop(rgb,lights,101,grade)
            self.assertEqual(proof.dtype,np.uint8)
            for crop in crops:
                x,y,w,h=crop
                result=proof if crop==crops[0] else sensor.develop_crop(rgb,lights,101,grade,crop)
                np.testing.assert_array_equal(result,full[y:y+h,x:x+w])
