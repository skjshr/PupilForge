import json
import unittest

import numpy as np

from pupilforge import physics, tracks
from pupilforge.stage import merged


def scene(**objects):
    return {"frames": 25, "objects": objects}


BALL = {"shape": "sphere", "radius": .1, "position": [0, 0, 1]}
ZERO = [0, 0, 0]


class PhysicsTests(unittest.TestCase):
    def test_launch_keeps_authored_prefix_and_full_turn(self):
        doc = scene(stone=dict(BALL, shape="rock", keys=[
            {"frame": 7, "position": [1, 2, 10], "scale": 2},
        ]))
        before = json.dumps(doc)
        options = dict(bodies={"stone": {"angular_velocity": [0, 480, 0]}}, start_frame=7)
        patch, stats = physics.bake(doc, **options)
        self.assertEqual(before, json.dumps(doc))
        self.assertEqual(patch, physics.bake(doc, **options)[0])
        json.dumps([patch, stats], allow_nan=False)
        result = merged(doc, patch)
        # Centre poses agree through the launch. Shutter velocity at launch
        # includes the first subsequent sample via a central difference.
        before, after = tracks.motion(doc)[0][:7], tracks.motion(result)[0][:7]
        np.testing.assert_allclose(after[:, :, 3:15], before[:, :, 3:15])
        np.testing.assert_allclose(after[:, :, 18], before[:, :, 18])
        keys = result["objects"]["stone"]["keys"]
        np.testing.assert_allclose(keys[-1]["position"], [1, 2, 10 - 4.905*.75**2])
        np.testing.assert_allclose([k["rotation"][1] for k in keys[6:]],
                                   np.arange(19)*20, atol=1.e-5)

    def test_exchange_momentum(self):
        doc = scene(a=BALL, b=dict(BALL, position=[1, 0, 1]))
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, bodies={
            "a": {"velocity": [2, 0, 0], "restitution": 1}, "b": {"restitution": 1},
        })
        self.assertEqual(stats["contacts"], 1)
        self.assertEqual(stats["events"][0]["speed"], 2)
        xa, xb = [patch["objects"][name]["keys"][-1]["position"][0] for name in "ab"]
        self.assertAlmostEqual(xa, .8, delta=.01)
        self.assertAlmostEqual(xa+xb, 3.)

    def test_glancing_collision_with_rotated_static_wall(self):
        doc = scene(ball=BALL, wall=dict(shape="box", position=[1, 0, 1],
                                        size=[.1, 4, 4], rotation=[0, 0, 45]))
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, bodies={
            "ball": {"velocity": [2, 0, 0], "restitution": 1, "friction": 0},
            "wall": {"mass": 0, "restitution": 1},
        })
        self.assertEqual(set(patch["objects"]), {"ball"})
        self.assertEqual(stats["events"][0]["b"], "wall")
        keys = patch["objects"]["ball"]["keys"]
        velocity = np.diff([k["position"] for k in keys[-2:]], axis=0)[0]*24
        np.testing.assert_allclose(velocity, [0, -2, 0], atol=1.e-8)

    def test_slide_to_rolling(self):
        doc = scene(ball=dict(BALL, position=[0, 0, .1]))
        patch, _ = physics.bake(doc, bodies={"ball": {"velocity": [1, 0, 0]}})
        keys = patch["objects"]["ball"]["keys"]
        speed = (keys[-1]["position"][0]-keys[-2]["position"][0])*24
        spin = np.radians(keys[-1]["rotation"][1]-keys[-2]["rotation"][1])*24
        self.assertAlmostEqual(speed, 5/7)
        self.assertAlmostEqual(speed, spin*.1)

    def test_box_on_box_and_shard_on_plane(self):
        doc = scene(block=dict(shape="box", size=[.4, .4, .4], position=[0, 0, 1]),
                    table=dict(shape="box", size=[2, 2, .4]))
        patch, _ = physics.bake(doc, floor=None, bodies={"block": {"restitution": 0},
                                                        "table": {"mass": 0}})
        self.assertAlmostEqual(patch["objects"]["block"]["keys"][-1]["position"][2], .4)
        vertices = [[-.1, -.1, -.5], [.1, -.1, .1], [0, .1, .1], [0, 0, .3]]
        shard = dict(shape="mesh", scale=1.5, vertices=vertices,
                     triangles=[[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]],
                     position=[0, 0, 1])
        patch, stats = physics.bake(scene(shard=shard), bodies={"shard": {"radius": .1}})
        self.assertGreater(stats["contacts"], 0)
        for key in patch["objects"]["shard"]["keys"]:
            rotation = tracks._rotate(np.array([key["rotation"]]))[0]
            bottom = (vertices @ rotation[2]).min()*1.5 + key["position"][2]
            self.assertGreaterEqual(bottom, -1.e-8)

    def test_invalid_or_ambiguous_bodies(self):
        for body in ({"mass": 0}, {"mass": -1}, {"friction": float("nan")},
                     {"radius": .3, "size": [1]*3}, {"speed": 2}, {"velocity": [True]*3}):
            with self.subTest(body=body), self.assertRaises(ValueError):
                physics.bake(scene(ball=BALL), bodies={"ball": body})
        with self.assertRaises(ValueError):
            physics.bake(scene(ball=BALL), bodies={"ball": {}}, substeps=True)
        with self.assertRaises(ValueError):
            physics.bake(scene(ball=dict(BALL, keys=[{"frame": 5, "scale": 2}])),
                         bodies={"ball": {}})
