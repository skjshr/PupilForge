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

    def test_high_speed_opposing_balls_exchange_velocity_between_frames(self):
        doc = dict(scene(a=BALL, b=dict(BALL, position=[1, 0, 1])), frames=3)
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, substeps=1, bodies={
            "a": {"velocity": [96, 0, 0], "restitution": 1},
            "b": {"velocity": [-96, 0, 0], "restitution": 1},
        })
        self.assertEqual(stats["ccd_hits"], 1)
        self.assertEqual(stats["ccd_limited_steps"], 0)
        self.assertAlmostEqual(stats["events"][0]["time_s"], .8/192.)
        for name, x in [("a", -3.2), ("b", 4.2)]:
            self.assertAlmostEqual(patch["objects"][name]["keys"][1]["position"][0], x)

    def test_slight_overlap_is_resolved_before_launch(self):
        # The ball starts 10 micrometres inside the facing surface. An inward
        # launch reflects, while an outward launch keeps its original speed.
        ball = dict(BALL, position=[.89701, 0, 1])
        wall = dict(shape="box", size=[.006, 2, 2], position=[1, 0, 1])
        doc = dict(scene(a=ball, b=wall), frames=4)
        for vx, outgoing in [(96, -48), (-96, -96)]:
            patch, stats = physics.bake(doc, gravity=ZERO, floor=None, start_frame=2, bodies={
                "a": {"velocity": [vx, 0, 0], "restitution": .5},
                "b": {"mass": 0, "restitution": 1},
            })
            keys = patch["objects"]["a"]["keys"]
            self.assertEqual(keys[1]["position"], ball["position"])
            self.assertAlmostEqual(keys[2]["position"][0], .897+outgoing/24)
            self.assertAlmostEqual(stats["max_overlap_m"], .00001)
            self.assertEqual(stats["contacts"], 1)
            self.assertEqual(stats["events"][0]["frame"], 2)
            self.assertAlmostEqual(stats["events"][0]["time_s"], 1/24)

    def test_thin_rotated_plate_and_rounded_corner_miss(self):
        wall = dict(shape="box", size=[.006, 2, 2], position=[1, 0, 1])
        bodies = {"a": {"velocity": [96, 0, 0], "restitution": 1, "friction": 0},
                  "b": {"mass": 0, "restitution": 1}}
        doc = dict(scene(a=BALL, b=dict(wall, rotation=[0, 0, 45])), frames=3)
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, substeps=1, bodies=bodies)
        at_hit = 1-.103*np.sqrt(2)
        xyz = patch["objects"]["a"]["keys"][1]["position"]
        np.testing.assert_allclose(xyz, [at_hit, at_hit-4, 1], atol=1.e-9)
        self.assertEqual(stats["contacts"], 1)
        # Both coordinates enter the inflated AABB but miss the rounded tip.
        doc["objects"] = dict(a=dict(BALL, position=[0, 1.08, 2.08]), b=wall)
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, substeps=1, bodies=bodies)
        self.assertEqual(stats["contacts"], 0)
        self.assertEqual(patch["objects"]["a"]["keys"][1]["position"][0], 4)

    def test_translating_and_spinning_thin_plate(self):
        wall = dict(shape="box", size=[.006, 2, 2], position=[1, 0, 1])
        doc = dict(scene(a=BALL, b=wall), frames=3)
        bodies = {"a": {"velocity": [96, 0, 0], "restitution": 1, "friction": 0},
                  "b": {"velocity": [-24, 0, 0], "mass": 100, "restitution": 1,
                        "angular_velocity": [0, 0, 200]}}
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, substeps=1, bodies=bodies)
        self.assertEqual(stats["ccd_hits"], 1)
        # At contact the relative X separation projected on the rotating
        # plate normal must equal its half-thickness plus the ball radius.
        t = stats["events"][0]["time_s"]
        self.assertAlmostEqual((1-120*t)*np.cos(np.radians(200*t)), .103)
        self.assertLess(patch["objects"]["a"]["keys"][1]["position"][0], 0.)

    def test_millimetre_ball_returns_and_rests_on_thin_support(self):
        ball = dict(BALL, radius=.001, position=[0, 0, .002])
        doc = dict(scene(a=ball, b=dict(shape="box", size=[1, 1, .002])), frames=3)
        patch, stats = physics.bake(doc, floor=None, substeps=1, bodies={
            "a": {"velocity": [0, 0, .12], "restitution": 0}, "b": {"mass": 0},
        })
        self.assertAlmostEqual(stats["events"][0]["time_s"], .24/9.81)
        self.assertEqual(stats["ccd_limited_steps"], 0)
        for k in patch["objects"]["a"]["keys"]:
            self.assertAlmostEqual(k["position"][2], .002)

    def test_accelerated_plane_hit_and_remainder(self):
        doc = dict(scene(a=BALL), frames=7)
        patch, stats = physics.bake(doc, substeps=1, start_frame=5,
                                    bodies={"a": {"velocity": [0, 0, -96], "restitution": .6}})
        speed = np.sqrt(96**2+2*9.81*.9)
        t = 1.8/(96+speed)
        remaining = 1/24-t
        self.assertAlmostEqual(stats["events"][0]["time_s"], t+4/24)
        self.assertAlmostEqual(stats["events"][0]["speed"], speed)
        self.assertAlmostEqual(patch["objects"]["a"]["keys"][5]["position"][2],
                               .1+.6*speed*remaining-4.905*remaining**2)
        self.assertLess(stats["max_overlap_m"], 1.e-9)

    def test_ricochet_limit_reports_held_time(self):
        wall = dict(shape="box", size=[.006, 2, 2], position=[0, 0, 1])
        doc = dict(scene(a=dict(BALL, position=[.2, 0, 1]), b=wall,
                         c=dict(wall, position=[.4, 0, 1])), frames=3)
        bodies = {"a": {"velocity": [96, 0, 0], "restitution": 1},
                  "b": {"mass": 0, "restitution": 1}, "c": {"mass": 0, "restitution": 1}}
        patch, stats = physics.bake(doc, gravity=ZERO, floor=None, substeps=1, bodies=bodies)
        self.assertGreater(stats["ccd_limited_steps"], 0)
        self.assertGreater(stats["ccd_held_s"], 0.)
        for key in patch["objects"]["a"]["keys"]:
            self.assertTrue(.103-1.e-8 <= key["position"][0] <= .297+1.e-8)
        _, refined = physics.bake(doc, gravity=ZERO, floor=None, substeps=8, bodies=bodies)
        self.assertEqual(refined["ccd_limited_steps"], 0)
        self.assertEqual(refined["ccd_held_s"], 0.)

    def test_spinning_box_settles_on_its_face(self):
        block = dict(shape="box", size=[.3, .25, .2], position=[1, 0, 1], rotation=[10, 20, 30])
        patch, _ = physics.bake(dict(scene(a=block), frames=96),
                                bodies={"a": {"angular_velocity": [60, 0, 30]}})
        keys = patch["objects"]["a"]["keys"]
        self.assertAlmostEqual(keys[-1]["position"][2], .1)
        for field in ("position", "rotation"):
            np.testing.assert_allclose(keys[-12][field], keys[-1][field], atol=1.e-7)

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
