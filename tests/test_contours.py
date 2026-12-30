"""Image-space shape, trajectory and contact diagnostics."""
import json
import unittest

import numpy as np

from pupilforge.contours import evaluate


def box(x=48, w=12, h=12):
    mask = np.zeros((64,96), bool)
    mask[32-h//2:32+h//2, x-w//2:x+w//2] = True
    return mask


class ContourTests(unittest.TestCase):
    def test_identical_and_stationary(self):
        for im in (box(), np.zeros((1,1),bool), np.ones((1,1),bool)):
            frames = [im]*3
            result = evaluate([1,5,7], frames, frames)
            self.assertEqual(result["loss"],0.)
            self.assertEqual(result["iou"],1.)
            json.dumps(result,allow_nan=False)

    def test_translation_is_separate_from_shape(self):
        target = [box()]*3
        r = evaluate([1,2,3], [box(54)]*3, target)
        self.assertAlmostEqual(r["iou"],1./3.)
        self.assertGreater(r["position"],0.)
        for k in ("shape","velocity","acceleration","timing"):
            self.assertEqual(r[k],0.)
        r = evaluate([1,2,3], [box(w=24,h=6)]*3, target)
        self.assertEqual(r["position"],0.)
        self.assertGreater(r["shape"],0.)
        self.assertEqual(r["per_frame"][0]["area"],0.)
        self.assertGreater(r["per_frame"][0]["aspect"],0.)

    def test_different_contours_with_equal_area_bounds_and_center(self):
        a = np.eye(320,dtype=bool)
        b = a[:,::-1]
        r = evaluate([1,2,3], [a]*3, [b]*3)
        self.assertGreater(r["shape"],.1)
        self.assertEqual(r["position"],0.)
        self.assertEqual(r["per_frame"][0]["aspect"],0.)
        self.assertEqual(r["per_frame"][0]["area"],0.)

    def test_sparse_constant_velocity_in_opposite_directions(self):
        frames = [1,3,9,12]
        a = [box(20+3*f) for f in frames]
        b = [box(80-3*f) for f in frames]
        r = evaluate(frames, a, b)
        self.assertGreater(r["velocity"],.6)
        self.assertAlmostEqual(r["acceleration"],0.)
        self.assertAlmostEqual(r["timing"],0.)

    def test_delayed_reversal_and_squash(self):
        frames = [1,4,7,10,13]
        a = [box(i) for i in (12,24,36,48,36)]
        b = [box(i) for i in (12,24,36,24,12)]
        r = evaluate(frames,a,b)
        self.assertEqual(r["worst_frame"],10)
        self.assertGreater(r["acceleration"],.4)
        self.assertGreater(r["timing"],.4)
        self.assertGreater(r["per_frame"][2]["timing"],.8)
        self.assertGreater(r["per_frame"][3]["timing"],.8)
        a = [box()]*5
        b = a.copy()
        b[2] = box(w=24,h=6)
        r = evaluate(frames,a,b)
        self.assertEqual(r["velocity"],0.)
        self.assertGreater(r["timing"],.1)
        self.assertEqual(r["worst_frame"],7)

    def test_no_motion_across_invisible_span(self):
        empty = np.zeros_like(box())
        a = [box(),empty,box(80)]
        b = [box(),empty,box(12)]
        r = evaluate([1,4,8],a,b)
        self.assertEqual(r["velocity"],0.)
        self.assertEqual(r["acceleration"],0.)
        r = evaluate([1,4,8],[box()]*3,b)
        self.assertEqual(r["worst_frame"],4)
        self.assertEqual(r["per_frame"][1]["iou"],0.)
        json.dumps(r,allow_nan=False)

    def test_invalid_masks_and_frames(self):
        a = [box()]*3
        for frames in ([0,1,2], [1,2], [1,1,2], [1,3,2], [1,2.,3]):
            with self.assertRaises(ValueError):
                evaluate(frames,a,a)
        for other in (a[:2], [box().astype("u1")]*3, [box()[0]]*3, [box()[:10]]*3):
            with self.assertRaises(ValueError):
                evaluate([1,2,3], a, other)
