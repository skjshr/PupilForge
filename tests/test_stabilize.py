"""Check that background compensation never moves the returned reference."""
import json
import unittest

import cv2 as cv
import numpy as np

from pupilforge.stabilize import track_stabilized


class StabilizationTests(unittest.TestCase):
    roi = [39/300,82/180,23/300,23/180]

    def _frames(self):
        rng = np.random.default_rng(29)
        base = rng.integers(40,200,(180,300,3),dtype="u1")
        base = cv.GaussianBlur(base,(5,5),.9)
        frames,expected = [],[]
        for n,dx in enumerate([0,7,-4,11,5,8,13,9,5,10,15]):
            mask = np.zeros(base.shape[:2],"u1")
            cv.circle(mask,(50+13*n,93-3*n),9,1,-1)
            image = base.copy()
            image[mask==1] = (11,38,244)
            matrix = cv.getRotationMatrix2D((150,90),.13*n,1.-.001*n)
            matrix[:,2] += [dx,-dx*.4]
            frame = cv.warpAffine(image,matrix,(300,180),borderMode=cv.BORDER_REFLECT)
            frame.setflags(write=False)
            frames.append(frame)
            expected.append(cv.warpAffine(mask,matrix,(300,180),flags=cv.INTER_NEAREST).view(bool))
        return frames,expected

    def test_jitter_restores_observations_to_original_pixels(self):
        frames,expected = self._frames()
        results,stats = track_stabilized(frames,self.roi)
        json.dumps(stats,allow_nan=False)
        self.assertEqual(stats["failed"],0)
        self.assertEqual(stats["aligned"],len(frames)-1)
        self.assertAlmostEqual(stats["max_shift_px"],np.hypot(15,6),delta=.5)
        self.assertEqual(len(results),len(frames))
        for (mask,conf),target in zip(results,expected):
            self.assertEqual(mask.dtype,bool)
            self.assertTrue(.21<=conf<=1.)
            self.assertGreater((mask&target).sum()/(mask|target).sum(),.8)

    def test_uncertain_alignment_is_not_evidence(self):
        frames,_ = self._frames()
        frames[3] = np.zeros_like(frames[0])
        results,stats = track_stabilized(frames,self.roi)
        self.assertEqual(stats["failed"],1)
        self.assertEqual(results[3][1],0.)
        self.assertFalse(results[3][0].any())
        self.assertTrue(results[4][0].any())
        frames = [frames[3]]*5
        results,stats = track_stabilized(frames,self.roi)
        self.assertEqual(stats["failed"],4)
        self.assertTrue(all(not mask.any() and conf==0. for mask,conf in results))

    def test_bad_inputs(self):
        frames,_ = self._frames()
        for bad in ([],[frames[0],frames[1][:120]],["pixels"]):
            with self.assertRaises(ValueError):
                track_stabilized(bad,self.roi)
        with self.assertRaises(ValueError):
            track_stabilized(frames,[0.,0.,1.,float("nan")])
