"""Object masks should come from the image, including after abrupt motion."""
import unittest

import cv2 as cv
import numpy as np

from pupilforge.tracking import track


class TrackingTests(unittest.TestCase):
    def test_small_accelerating_target_and_reversal(self):
        rng = np.random.default_rng(9)
        background = rng.integers(20,175,(128,240,3),dtype="u1")
        centres = [(40+i*4,y) for i,y in enumerate((12,14,20,30,44,62,84,110,92,78,68,62))]
        for colour in ((225,31,19),(246,246,246),(0,0,0)):
            images,expected = [],[]
            for centre in centres:
                im = background.copy()
                mask = np.zeros(im.shape[:2],"u1")
                cv.circle(mask,centre,5,1,-1)
                im[mask==1] = colour
                im.setflags(write=False)
                images.append(im)
                expected.append(mask.astype(bool))
            rows = track(images,[33/240,5/128,15/240,15/128])
            self.assertEqual(len(rows),len(images))
            for (mask,confidence),truth in zip(rows,expected):
                self.assertEqual(mask.dtype,bool)
                self.assertEqual(mask.shape,truth.shape)
                self.assertTrue(0.<confidence<=1.)
                self.assertGreater((mask&truth).sum()/(mask|truth).sum(),.86)

    def test_disappearance_does_not_select_static_lookalike(self):
        images = []
        for x in [35,40,45,50,None,None,None,None]:
            frame = np.full((96,128,3),55,"u1")
            for centre in ((65,45),(x,45)):
                if centre[0] is not None:
                    cv.circle(frame,centre,5,(220,25,20),-1)
            images.append(frame)
        rows = track(images,[28/128,38/96,15/128,15/96])
        self.assertTrue(all(mask[45,x] for (mask,_),x in zip(rows,[35,40,45,50])))
        for mask,confidence in rows[4:]:
            self.assertFalse(mask.any())
            self.assertEqual(confidence,0.)

    def test_stationary_start_then_takeoff_and_one_frame_occlusion(self):
        frames = []
        points = [30]*4+[40,50,None,70,80,90,100]
        for x in points:
            frame = np.full((80,160,3),45,"u1")
            if x is not None:
                cv.ellipse(frame,(x,36),(8,5),0,0,360,(42,215,70),cv.FILLED)
            frames.append(frame)
        rows = track(frames,[19/160,28/80,23/160,17/80])
        for x,(mask,confidence) in zip(points,rows):
            if x is None:
                self.assertEqual(confidence,0.)
                self.assertFalse(mask.any())
            else:
                self.assertTrue(mask[36,x])
                self.assertLess(mask.sum(),190)

    def test_open_interior(self):
        images = []
        for x in (30,50,70,90):
            frame = np.full((80,120,3),70,"u1")
            cv.circle(frame,(x,40),12,(230,230,230),4)
            images.append(frame)
        rows = track(images,[14/120,24/80,33/120,33/80])
        for (mask,confidence),x in zip(rows,(30,50,70,90)):
            self.assertTrue(mask[40,x+12])
            self.assertFalse(mask[40,x])

    def test_uniform_frames_and_invalid_roi(self):
        scene = np.full((90,170,3),(70,150,50),dtype="u1")
        for mask,confidence in track([scene]*5,[0.,.4,.2,.15]):
            self.assertEqual(confidence,0.)
            self.assertFalse(mask.any())
        for roi in ([.3,.8,.4,.4],[0,0,0,1],[0,0,1,float("nan")]):
            with self.assertRaises(ValueError):
                track([scene],roi)
        with self.assertRaises(ValueError):
            track([scene,scene[:60]],[.25,.25,.5,.5])

    def test_fast_reversal_hidden_for_one_frame(self):
        points = (15,45,95,155,None,158,90,35)
        images = []
        for x in points:
            frame = np.full((72,310,3),35,"u1")
            if x is not None:
                cv.circle(frame,(x,36),5,(240,240,240),-1)
            images.append(frame)
        rows = track(images,[8/310,29/72,15/310,15/72])
        for x,(mask,confidence) in zip(points,rows):
            if x is None:
                self.assertFalse(mask.any())
            else:
                self.assertTrue(mask[36,x])
                self.assertGreater(confidence,.21)

    def test_disoccluded_background_streak_does_not_stretch_subject(self):
        images = []
        points = range(365,10,-44)
        for i,x in enumerate(points):
            frame = np.full((128,520,3),40,"u1")
            # Neither half matches the mean appearance. The tracker has
            # to use motion, where a thin trailing streak is connected.
            frame[32:96,x:x+48] = 255
            frame[32:96,x+48:x+95] = 65
            if i:
                frame[91:94,x+95:x+150] = 78
            images.append(frame)
        rows = track(images,[363/520,30/128,99/520,68/128])
        for x,(mask,_) in zip(points,rows):
            self.assertGreater(mask[32:96,x:x+95].mean(),.98)
            self.assertFalse(mask[:,x+100:].any())
