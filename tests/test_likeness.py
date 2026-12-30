"""Reference-based triage should separate framing, texture, light and timing."""
import json
import unittest

import cv2 as cv
import numpy as np

from pupilforge.likeness import measure, motion


class LikenessTests(unittest.TestCase):
    def setUp(self):
        frame = np.full((96,128,3),40,"u1")
        frame[10:76,8:49] = (201,152,114)
        frame[15:71:2,15:44:2] = (74,80,32)
        self.frame = frame

    def test_matching_and_reframing(self):
        a = self.frame
        a.setflags(write=False)
        for aligned in (False,True):
            report,heat = measure(a,a.copy(),aligned=aligned)
            self.assertEqual(report["loss"],0.)
            self.assertFalse(heat.any())
        flipped = a[:,::-1]
        unaligned,_ = measure(flipped,a)
        local,_ = measure(flipped,a,aligned=True)
        self.assertAlmostEqual(unaligned["loss"],0.,places=5)
        self.assertGreater(local["loss"],.04)
        self.assertGreater(local["structure"],0.)

    def test_separate_appearance_signals(self):
        a = self.frame
        dark,_ = measure(a//2,a)
        soft,_ = measure(cv.blur(a,(7,7)),a)
        cast,_ = measure(cv.add(a,(38,0,0,0)),a)
        white,_ = measure(np.full_like(a,255),a)
        self.assertGreater(dark["tone"],soft["tone"])
        self.assertGreater(soft["detail"],cast["detail"])
        self.assertGreater(cast["color"],soft["color"])
        self.assertGreater(white["highlights"],.9)

    def test_local_damage_in_full_size_heat(self):
        pristine = np.full((512,640,3),70,"u1")
        damaged = pristine.copy()
        damaged[320:448,400:560] = 255
        for aligned in (True,False):
            meta,heat = measure(damaged,pristine,aligned=aligned)
            json.dumps(meta,allow_nan=False)
            self.assertEqual((heat.shape,heat.dtype),((512,640),np.float32))
            self.assertTrue(np.all((0<=heat)&(heat<=1)))
            self.assertGreater(heat[384,480],heat[64,64])
            np.testing.assert_allclose(meta["worst_region"],[.625,.625,.25,.25],atol=.02)
            self.assertAlmostEqual(meta["loss"],measure(pristine,damaged,aligned=aligned)[0]["loss"],6)

    def test_motion_detects_freeze_and_timing(self):
        a,b = self.frame,self.frame[:,::-1]
        self.assertEqual(motion([a],[b]),0.)
        self.assertEqual(motion([a,b,b],[a,b,b]),0.)
        self.assertGreater(motion([a,b,b],[a,a,a]),0.)
        self.assertGreater(motion([a,b,b],[a,a,b]),0.)

    def test_incompatible_inputs(self):
        a = self.frame
        for bad in (a.astype("f"), a[:0], a[...,0], a[:2]):
            with self.assertRaises(ValueError):
                measure(a,bad)
            with self.assertRaises(ValueError):
                motion([a,a],[a,bad])
        with self.assertRaises(ValueError):
            motion([a],[a,a])
