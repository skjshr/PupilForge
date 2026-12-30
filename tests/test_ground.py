from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

import numpy as np

from pupilforge import ground, stage, tracks


def _shot(objects, count=12, eye=4.):
    doc = dict(frames=count, objects=objects, camera=dict(
        eye=[0, -6, eye], target=[0, 0, 1], keys=[dict(frame=count, eye=[1, -5, eye])]))
    poses, _, cameras = tracks.motion(doc)
    return SimpleNamespace(document=doc, frames=count, poses=poses, cameras=cameras)


def _correct(shot, frames, floor=0.):
    original = deepcopy(shot.document)
    patch = ground.project(shot, "body", frames, floor)
    json.dumps(patch, allow_nan=False)
    assert shot.document == original
    doc = stage.merged(shot.document, patch)
    poses, _, cams = tracks.motion(doc)
    updated = SimpleNamespace(document=doc, frames=shot.frames, poses=poses, cameras=cams)
    before = shot.poses[:, 0, 3:6] - cams[:, 3:6]
    after = poses[:, 0, 3:6] - cams[:, 3:6]
    np.testing.assert_allclose(before / np.linalg.norm(before, axis=1, keepdims=True),
                               after / np.linalg.norm(after, axis=1, keepdims=True), atol=2.e-7)
    np.testing.assert_array_equal(shot.poses[:, 0, 6:15], poses[:, 0, 6:15])
    np.testing.assert_array_equal(shot.poses[:, 0, 18], poses[:, 0, 18])
    assert ground.project(updated, "body", frames, floor) == {}
    return updated


class GroundTest(unittest.TestCase):
    def test_asymmetric_mesh_support_uses_the_lowest_transformed_vertex(self):
        obj = dict(shape="mesh",vertices=[[0,0,2],[1,0,1],[0,1,-.25]],
                   triangles=[[0,1,2]],scale=2,position=[0,0,2])
        shot = _correct(_shot({"body":obj}),[2,3,4])
        np.testing.assert_allclose(shot.poses[1:4,0,5],.5,atol=1e-6)

    def test_rounded_box_does_not_float_on_its_missing_corner(self):
        obj = dict(shape="box", size=[1, 2, 4], bevel=.25, rotation=[45, 0, 0],
                   position=[0, 0, 1], keys=[dict(frame=12, scale=1.5)])
        shot = _correct(_shot({"body": obj}, eye=6.), list(range(1, 13)), -.5)
        height = (2.5 / np.sqrt(2.) + .25) * shot.poses[:, 0, 18] - .5
        np.testing.assert_allclose(shot.poses[:, 0, 5], height, atol=5.e-7)

    def test_ellipsoid_in_rotating_parent_and_partial_curved_window(self):
        body = dict(shape="sphere", radii=[.5, .6, .2], parent="rig", position=[0, 0, .1],
                    keys=[dict(frame=4, rotation=[0, 0, 25], position=[0, .2, .1]),
                          dict(frame=8, scale=1.4), dict(frame=12, position=[0, .7, .7])])
        rig = dict(position=[.1, 0, .05], rotation=[0, 90, 0], scale=1.2,
                   keys=[dict(frame=12, rotation=[0, 90, 90])])
        source = _shot({"body": body, "rig": rig})
        result = _correct(source, [5, 6, 7, 8])
        pose = result.poses[:, 0]
        np.testing.assert_array_equal(source.poses[[0,1,2,3,8,9,10,11], 0, 3:6],
                                      pose[[0,1,2,3,8,9,10,11], 3:6])
        # Local X maps to world Z after accounting for the child's yaw.
        radius = np.hypot(.5 * np.cos(np.radians(25)), .6 * np.sin(np.radians(25)))
        np.testing.assert_allclose(pose[4:8, 5], radius * pose[4:8, 18], atol=2.e-7)

    def test_short_window_on_long_motion(self):
        obj = dict(shape="sphere", radius=.5, keys=[dict(frame=2400, position=[1, 0, 0])])
        shot = _correct(_shot({"body": obj}, 2400), list(range(100, 108)))
        self.assertLess(len(shot.document["objects"]["body"]["keys"]), 20)
        np.testing.assert_allclose(shot.poses[99:107, 0, 5], .5)

    def test_vertical_lock_preserves_xy_at_horizon(self):
        body = dict(shape="box", size=[2, 3, 1], position=[2, 1, 1],
                    keys=[dict(frame=12, position=[-1, 4, 1])])
        shot = _shot({"body": body}, eye=1.)
        frames = list(range(1, 13))
        with self.assertRaises(ValueError):
            ground.project(shot, "body", frames, 0.)
        patch = ground.project(shot, "body", frames, 0., vertical=True)
        poses, _, _ = tracks.motion(stage.merged(shot.document, patch))
        np.testing.assert_array_equal(poses[:, 0, 3:5], shot.poses[:, 0, 3:5])
        np.testing.assert_allclose(poses[:, 0, 5], .5)

    def test_impossible_constraints_fail_atomically(self):
        obj = dict(shape="sphere", radius=.5, position=[0, 0, 1])
        for eye, floor in ((1., 0.), (3., 4.), (3., 2.5)):
            with self.assertRaises(ValueError):
                ground.project(_shot({"body": obj}, eye=eye), "body", [1, 2], floor)
        with self.assertRaises(ValueError):
            ground.project(_shot({"body": dict(shape="mesh")}), "body", [1], 0.)
        with self.assertRaises(ValueError):
            ground.project(_shot({"body": obj}), "body", [1, 3], 0.)
        self.assertEqual(ground.project(_shot({"body": obj}, eye=1.), "body", [1,2], .5), {})
