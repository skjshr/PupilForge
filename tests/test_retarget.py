"""Sparse silhouette fitting, including a fresh trace on unseen frames."""

from copy import deepcopy
import json
import os
from types import SimpleNamespace
import unittest

import cv2 as cv
import numpy as np

from pupilforge import tracks
from pupilforge.retarget import proposals
from pupilforge.stage import Stage, merged


def _shot(subject, *, parent=None, camera=None):
    objects = {"item": subject}
    if parent is not None:
        objects["rig"] = parent
    document = dict(frames=13, objects=objects,
                    camera=camera or dict(eye=[0, -4, 0], target=[0, 0, 0], fov=90))
    poses, _, cameras = tracks.motion(document)
    return SimpleNamespace(document=document, frames=13, poses=poses, cameras=cameras)


def _ellipse(dx=0, dy=0, width=14, height=14, angle=0):
    image = np.zeros((128, 172), "u1")
    cv.ellipse(image, (86 + dx, 64 + dy), (width, height), angle, 0, 360, 1, -1)
    return image.view(bool)


class RetargetTests(unittest.TestCase):
    def test_moving_camera_and_scaled_parent(self):
        subject = dict(parent="rig", shape="box", size=[.5, .3, .25], keys=[
            dict(frame=7, scale=1.2), dict(frame=13, rotation=[0, 0, 725])])
        parent = dict(rotation=[0, 0, 90], scale=2., keys=[dict(frame=13, scale=1.4)])
        camera = dict(eye=[0, -4, 0], target=[0, 0, 0], fov=60,
                      keys=[dict(frame=13, eye=[-3, -2, 2], fov=48)])
        s = _shot(subject, parent=parent, camera=camera)
        before = deepcopy(s.document)
        frames = [1, 7, 13]
        pixels = [[0, 0], [10, -3], [15, 6]]
        choices = proposals(s, "item", frames, [_ellipse()] * 3,
                            [_ellipse(*p) for p in pixels], 0)
        json.dumps(choices, allow_nan=False)
        self.assertLessEqual(len(choices), 6)
        result = merged(s.document, choices[0][1])
        self.assertEqual(s.document, before)
        self.assertEqual(result["camera"], camera)
        self.assertEqual(result["objects"]["rig"], parent)
        keys = result["objects"]["item"]["keys"]
        self.assertEqual(keys[0]["scale"], 1.2)
        self.assertEqual(keys[-1]["rotation"], [0, 0, 725])
        poses, _, _ = tracks.motion(result)
        for f, expected in zip(frames, pixels):
            cam = s.cameras[f-1]
            p = poses[f-1, 0, 3:6] - cam[3:6]
            depth = p @ cam[12:15]
            self.assertAlmostEqual(float(depth), float(-cam[3:6] @ cam[12:15]), places=5)
            uv = np.array([p @ cam[6:9], -p @ cam[9:12]]) * cam[15] * 128 / depth
            np.testing.assert_allclose(uv, expected, atol=.01)

    def test_sphere_to_rotated_ellipsoid(self):
        s = _shot(dict(shape="sphere", radius=.3))
        choices = proposals(s, "item", [1], [_ellipse()], [_ellipse(3, 5, 22, 9, 30)], 0)
        item = merged(s.document, choices[0][1])["objects"]["item"]
        self.assertNotIn("radius", item)
        self.assertGreater(item["radii"][0], .42)
        self.assertLess(item["radii"][2], .22)
        self.assertAlmostEqual(item["rotation"][1], 30., delta=1.5)
        self.assertNotIn("keys", item)
        uniform = [patch["objects"]["item"].get("radius") for _, patch in
                   proposals(s, "item", [1], [_ellipse()], [_ellipse(width=20, height=20)], 0)]
        self.assertTrue(any(r and r > .4 for r in uniform))

    def test_other_geometry_retains_animated_scale_and_sparse_path(self):
        s = _shot(dict(shape="cylinder", radius=.3, height=.8,
                       keys=[dict(frame=7, scale=1.25), dict(frame=13, scale=.75)]))
        target = [_ellipse(f-1, 0, 21, 21) for f in range(1, 14)]
        target[6] = _ellipse(-45, -32, 24, 20)  # Lost tracking for one frame.
        target[3][0, 0] = True
        choices = proposals(s, "item", list(range(1,14)), [_ellipse()] * 13, target, 0)
        obj = merged(s.document, choices[0][1])["objects"]["item"]
        self.assertEqual(len(obj["keys"]), 2)
        self.assertNotIn("position", obj["keys"][0])
        self.assertGreater(obj["scale"], 1.4)
        self.assertAlmostEqual(obj["keys"][0]["scale"] / obj["scale"], 1.25)
        self.assertAlmostEqual(obj["keys"][1]["scale"] / obj["scale"], .75)
        self.assertAlmostEqual(obj["keys"][1]["position"][0], 12. / 16., delta=.02)

    def test_no_evidence_or_no_change(self):
        s = _shot(dict(shape="sphere", radius=.3))
        a = _ellipse()
        for target in (a, ~np.zeros_like(a), np.zeros_like(a), a[1:], a.astype("f")):
            self.assertEqual(proposals(s, "item", [1], [a], [target], 0), [])
        self.assertEqual(proposals(s, "item", [0], [a], [a], 0), [])
        self.assertEqual(proposals(s, "item", [1, 1], [a, a], [a, a], 0), [])
        s = _shot(dict(shape="box", size=[1, 1, 1], position=[0, -5, 0]))
        self.assertEqual(proposals(s, "item", [1], [a], [_ellipse(5)], 1), [])

    def test_principal_axis_crossing_vertical_does_not_reverse(self):
        s = _shot(dict(shape="box", size=[1.25, .4, .3]))
        a = _ellipse(width=22, height=6)
        targets = [_ellipse(width=22, height=6, angle=angle) for angle in (30, 84, 96)]
        patch = proposals(s, "item", [1, 7, 13], [a] * 3, targets, 0)[0][1]
        candidate = merged(s.document, patch)["objects"]["item"]
        self.assertGreater(candidate["rotation"][1], 25.)
        self.assertGreater(candidate["keys"][-1]["rotation"][1], 40.)

    def test_clipped_observation_and_abrupt_endpoint(self):
        s = _shot(dict(shape="box", size=[.5, .4, .2]))
        a = _ellipse()
        cropped = _ellipse(dx=82)
        options = proposals(s, "item", [1, 7, 13], [a] * 3, [a, a, cropped], 0)
        edit = options[0][1]["objects"]["item"]
        self.assertNotIn("size", edit)
        self.assertNotIn("rotation", edit)
        self.assertEqual(edit["keys"][-1]["frame"], 13)
        self.assertGreater(edit["keys"][-1]["position"][0], 4.)

    @unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"), "Needs a matching native tracer")
    def test_fresh_box_trace_generalizes_between_training_frames(self):
        from pupilforge.tracer import Tracer
        tracer = Tracer("cpu")
        self.addCleanup(tracer.close)
        doc = dict(aspect=[1, 1], frames=13, materials={"m": {}},
                   camera=dict(eye=[0, -4, 0], target=[0, 0, 0], fov=55),
                   objects={"item": dict(shape="box", material="m", size=[1.5, .5, .6])})
        goal = dict(size=[1.2, .5, .8], rotation=[0, 25, 0], position=[-.42, 0, .2],
                    keys=[dict(frame=13, position=[.3, 0, -.23])])
        base = Stage(tracer, doc, b"test")
        target = Stage(tracer, merged(doc, {"objects": {"item": goal}}), b"test")

        def draw(shot, f):
            return shot.trace(tracer, f, 144, 1, "id")[:, :, 3] == 1

        frames = [1, 7, 13]
        choices = proposals(base, "item", frames, [draw(base, f) for f in frames],
                            [draw(target, f) for f in frames], 0)
        candidate = Stage(tracer, merged(doc, choices[0][1]), b"test")
        for f in (4, 10):
            a, b = draw(candidate, f), draw(target, f)
            self.assertGreater((a & b).sum() / (a | b).sum(), .9)
