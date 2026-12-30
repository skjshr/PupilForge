"""End-to-end studio edits with two independent, noise-free light sources."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge.relight import optimize
from pupilforge.studio import Studio


class TwoAreas:
    backend = device = "test"
    calls = 0
    black_final = False

    @staticmethod
    def resident(array):
        return array

    def render(self, nodes, faces, objects, materials, lights, textures, camera, samples):
        self.calls += 1
        w, h = map(int, camera[:2])
        frame = np.zeros((h,w,4), "f")
        if not (self.black_final and h>=200):
            frame[:, :w//2, :3] = lights[0,4:7]
            frame[:, w//2:, :3] = lights[1,4:7]
        return frame

    def close(self):
        pass


class RelightTests(unittest.TestCase):
    def setUp(self):
        scene = dict(frames=9, aspect=[1,1], materials={"gray":{}},
                     objects={"subject":{"shape":"sphere","radius":1,"material":"gray"}},
                     lights={"left":{"power":.07,"color":[1,1,1]},
                             "right":{"power":.55,"color":[1,1,1]},
                             "flash":{"keys":[{"frame":7,"power":30}]}})
        with patch("pupilforge.studio.Tracer", return_value=TwoAreas()):
            self.studio = Studio(scene)
        self.addCleanup(self.studio.close)
        self.targets = [dict(rect=[0,0,.5,1],rgb=[.60]*3),dict(rect=[.5,0,.5,1],rgb=[.34]*3)]

    def test_batched_search_then_replay(self):
        s = self.studio
        old = s.revision
        meta, sheet = optimize(s, targets=self.targets, count=96, rounds=2, revision=old)
        json.dumps(meta, allow_nan=False)
        self.assertEqual((old,old), (s.revision,meta["revision"]))
        self.assertEqual(sheet.shape, (512,768,3))
        self.assertEqual(meta["selected_lights"], ["left","right"])
        self.assertEqual(meta["trials"], 192)
        self.assertTrue(meta["needs_review"])
        self.assertLess(meta["after"]["loss"], .25*meta["before"]["loss"])
        self.assertEqual(s.tracer.calls, 3*(1+2+2))
        self.assertNotIn("flash", meta["patch"]["lights"])
        s.edit(old,patch=meta["patch"])
        self.assertEqual(s.revision, meta["candidate_revision"])
        _, actual = s.preview(height=256,samples=8)
        np.testing.assert_array_equal(sheet[256:], actual)

    def test_failed_confirmation_keeps_original(self):
        self.studio.tracer.black_final = True
        meta,sheet = optimize(self.studio, frames=[1], targets=self.targets)
        self.assertEqual(meta["revision"],meta["candidate_revision"])
        self.assertEqual(meta["patch"],{})
        self.assertEqual(self.studio.tracer.calls,5)
        np.testing.assert_array_equal(sheet[:256], sheet[256:])

    def test_exposure_only(self):
        meta,_ = optimize(self.studio, frames=[1], lights=[], targets=[self.targets[0]])
        self.assertEqual(set(meta["patch"]),{"exposure"})
        # One scout and one verification render. EV reuses the linear comparison.
        self.assertEqual(self.studio.tracer.calls,2)

    def test_invalid_inputs_before_tracing(self):
        for args in (dict(frames=[]),dict(frames=[1]*4),dict(lights=["flash"]),
                     dict(lights=["left"]*2),dict(count=1025),dict(rounds=0),
                     dict(revision="stale"),dict(targets=[dict(rect=[.5,0,.6,1],rgb=[0]*3)])):
            with self.subTest(args=args),self.assertRaises(ValueError):
                optimize(self.studio, **args)
        self.assertEqual(self.studio.tracer.calls, 0)
