"""Non-destructive motion fitting, using in-memory footage and real ID traces."""
import json
import os
import unittest
from unittest.mock import Mock, patch

import cv2 as cv
import numpy as np

from pupilforge import silhouette
from pupilforge.studio import Studio
from pupilforge.studio_api import action


def video_frame(n,width,height):
    image = np.zeros((height,width,3),"u1")
    cv.circle(image,(36+4*(n-1),64),11,(210,60,30),-1)
    return image


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"), "Needs a matching native tracer")
class ConformTests(unittest.TestCase):
    def setUp(self):
        ball = dict(shape="sphere",radius=.35,position=[-.91,0,0],material="red")
        doc = dict(frames=12,aspect=[1,1],camera=dict(eye=[0,-4,0],target=[0,0,0]),
                   materials={"red":{}},objects={"ball":ball})
        self.s = s = Studio(doc,"native")
        self.addCleanup(s.close)
        s.reference = Mock()
        s.reference.info.return_value = dict(kind="video",width=128,height=128,frames=12,id="test")
        s.reference.frame.side_effect = video_frame
        self.original = s.revision

    def fit(self,**opts):
        return action(self.s,"conform",dict(subject="ball",**opts))

    def test_automatic_roi_review_and_replay(self):
        meta,sheet = self.fit()
        self.assertEqual(meta["status"],"review")
        self.assertEqual(self.s.revision,self.original)
        self.assertEqual(sheet.shape[0],4*128)
        check = meta["validation"]
        self.assertTrue(check["passed"])
        self.assertTrue(set(meta["train_frames"]).isdisjoint(check["frames"]))
        self.assertGreater(check["proposed"]["iou"],.8)
        self.assertLess(meta["after"]["velocity"],meta["before"]["velocity"])
        self.s.edit(self.original,patch=json.loads(json.dumps(meta,allow_nan=False))["patch"])
        self.assertEqual(self.s.revision,meta["candidate_revision"])
        measured,_ = self.fit(roi=meta["tracking"]["roi"],rounds=0)
        self.assertEqual(measured["after"],meta["after"])
        self.assertEqual(measured["trials"],0)
        with self.assertRaises(ValueError):
            self.fit(revision=self.original)

    def test_compact_tool_uses_revision_instead_of_echoing_a_mesh(self):
        meta,_ = self.fit(compact=True,full=True)
        self.assertNotIn("patch",meta)
        self.assertNotIn("per_frame",meta["after"])
        ids = dict(revision=self.original,candidate_revision=meta["candidate_revision"])
        preview,_ = action(self.s,"preview",dict(**ids,height=64,frames=[7]))
        self.assertEqual(preview["candidate_revision"],ids["candidate_revision"])
        self.assertEqual(self.s.revision,self.original)
        with self.assertRaises(ValueError):
            action(self.s,"edit",dict(ids,candidate_revision="stale"))
        saved,_ = action(self.s,"edit",ids)
        self.assertEqual(saved["revision"],ids["candidate_revision"])
        with self.assertRaises(ValueError):
            action(self.s,"edit",ids)

    def test_holdout_vetoes_a_perfect_training_fit(self):
        s = self.s
        move = {"objects":{"ball":{"position":[.75,0,0]}}}
        source,target = [silhouette.masks(s,shot,"ball",[1],128)[0]
                         for shot in (s.active,s._candidate(move))]
        # Alternate the two trajectories, keeping the last endpoint in training.
        obs = [(target if n%2 or n==12 else source,1.) for n in range(1,13)]
        with patch("pupilforge.tracking.track",return_value=obs):
            meta,_ = self.fit(patches=[move],rounds=1)
        check = meta["validation"]
        self.assertFalse(check["passed"])
        self.assertGreater(check["proposed"]["loss"],check["before"]["loss"])
        self.assertEqual(meta["before"],meta["after"])
        self.assertEqual(meta["patch"],{})
        self.assertEqual(meta["candidate_revision"],self.original)
        self.assertEqual(s.revision,self.original)

    def test_fractional_capture_samples_leave_animation_untouched(self):
        from pupilforge.conform import _at_capture
        shot = self.s._candidate({"objects":{"ball":{"keys":[dict(frame=12,position=[.19,0,0])]}}})
        original = shot.poses.copy()
        view = _at_capture(shot,"ball",{1:1.,2:1.8,3:2.6})
        np.testing.assert_array_equal(shot.poses,original)
        np.testing.assert_allclose(view.poses[:,0,3],[-.91,-.83,-.75],atol=1e-6)
        self.assertNotEqual(shot.radiance_key,view.radiance_key)

    def test_fractional_bounce_reaches_floor_between_two_visible_poses(self):
        from pupilforge.conform import _rebound_height
        # Impact at frame index 1.4. Different incoming and outgoing speeds.
        dt = np.arange(4)-1.4
        z = .1+np.where(dt<0,-.2,.14)*dt-.5*9.81*(dt/24)**2
        times = np.array([.3,.4,.6])
        actual = _rebound_height(z,np.ones(3,int),times,.1,9.81)
        shifted = times-.4
        expected = .1+np.where(shifted<0,-.2,.14)*shifted-.5*9.81*(shifted/24)**2
        np.testing.assert_allclose(actual,expected,atol=1.e-7)
        # An unrelated reversal away from the floor must not snap to it.
        original = _rebound_height(z+1,np.ones(3,int),times,.1,9.81)
        np.testing.assert_allclose(original,1+z[1]*(1-times)+z[2]*times)

    def test_short_reference_limits_default_window(self):
        meta,_ = self.fit(reference_start=2,rounds=0)
        self.assertEqual(meta["window"],[1,11])

    def test_no_track_no_trial(self):
        self.s.reference.frame.side_effect = lambda n,w,h: np.zeros((h,w,3),"u1")
        meta,_ = self.fit()
        self.assertEqual(meta["status"],"baseline retained")
        self.assertEqual(meta["trials"],0)
        self.assertEqual(meta["tracking"]["dropped"],list(range(1,13)))
        self.assertEqual(meta["patch"],{})
        self.assertIsNone(meta["validation"])

    def test_reject_non_subject_edits_and_bad_windows_before_decoding(self):
        for args in (dict(patches=[{"camera":{"fov":30}}]),
                     dict(patches=[{"objects":{"ball":None}}]),
                     dict(patches=[{"objects":{"ball":{},"other":{}}}]),
                     dict(reference_start=2,window=[1,12]),dict(window=[1,7])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.fit(**args)
        self.s.reference.frame.assert_not_called()
