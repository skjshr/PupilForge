"""Evaluate the baked patch through real object tracks and mesh skinning."""
import json
from pathlib import Path
import unittest

import numpy as np

from pupilforge import deform, ik, stage, tracks


def example():
    source = Path(__file__).resolve().parents[1] / "docs" / "ik.md"
    blocks = source.read_text(encoding="utf8").split("```json")[1:3]
    return [json.loads(block.split("```")[0]) for block in blocks]


def solve(scene, **options):
    patch, stats = ik.bake(scene, **options)
    json.dumps([patch, stats], allow_nan=False)
    return tracks.motion(stage.merged(scene, patch))[0], stats


class IKTests(unittest.TestCase):
    def test_documented_step_rejects_tracking_noise_during_contact(self):
        scene, opts = example()
        opts["targets"].insert(1, {"frame": 5, "position": [.01, -.03, .06]})
        scene["objects"]["foot"]["keys"] = [{"frame": 24, "rotation": [0, 0, 30]}]
        original = json.dumps(scene)
        pose, stats = solve(scene, **opts)
        self.assertEqual(json.dumps(scene), original)
        self.assertEqual(stats["contact_frames"], 14)
        self.assertEqual(stats["clamped_frames"], 0)
        self.assertLess(stats["max_slip_m"], 1.e-6)
        hip, knee, foot = pose[:, 0, 3:6], pose[:, 1, 3:6], pose[:, 2, 3:6]
        np.testing.assert_allclose(np.linalg.norm(knee-hip, axis=1), .43, atol=1.e-6)
        np.testing.assert_allclose(np.linalg.norm(foot-knee, axis=1), .43, atol=1.e-6)
        self.assertTrue(np.all(knee[:, 1] < hip[:, 1]))
        np.testing.assert_allclose(foot[11], [0, -.19, .18], atol=1.e-6)
        for start, end in opts["contacts"]:
            contact = pose[start-1:end, 2, 3:15]
            np.testing.assert_allclose(contact - contact[0], 0, atol=1.e-6)
            self.assertAlmostEqual(foot[start-1, 2], .05, places=6)

    def test_transformed_skinned_mesh_with_nonzero_pivots(self):
        _, opts = example()
        joints = {
            "pelvis": {"pivot": [.2, .1, .72], "rotation": [12, 0, -8]},
            "hip": {"pivot": [.2, .1, .76], "parent": "pelvis"},
            "knee": {"pivot": [.2, .1, .33], "parent": "hip"},
            "foot": {"pivot": [.2, .1, -.1], "parent": "knee"},
        }
        rig = dict(shape="mesh", vertices=[[.2,.1,-.1],[.23,.1,-.1],[.2,.1,-.07]],
                   triangles=[[0,1,2]], deform=dict(joints=joints, weights=[{"foot": 1}]*3))
        scene = dict(frames=24, objects={
            "rig": dict(rig, parent="actor", position=[-.16,-.12,.1]),
            "actor": dict(scale=1.27, rotation=[0,0,30], keys=[dict(frame=24, rotation=[0,0,40])]),
        })
        opts.update(mesh="rig", targets=[{"frame":1, "position":[0,0,.27]}])
        patch, _ = ik.bake(scene, **opts)
        take = stage.merged(scene, patch)
        clip = deform.compile_mesh(dict(rig, deform=take["objects"]["rig"]["deform"]), 24)
        world = tracks.motion(take)[0][:, 0]
        for frame in (24, 4, 1, 12):
            p = world[frame - 1]
            local = clip.sample(frame)["vertices"][0]
            position = p[3:6] + p[18] * (p[6:15].reshape(3,3) @ local)
            np.testing.assert_allclose(position, [0,0,.27], atol=1.e-6)

    def test_unreachable_plant_pins_first_reachable_mark(self):
        scene, opts = example()
        scene["objects"]["hip"].update(position=[0,0,1], keys=[dict(frame=24, position=[0,0,.9])])
        opts.update(targets=[dict(frame=1, position=[0,0,0])], contacts=[[1,24]], flexion=[0,180])
        pose, stats = solve(scene, **opts)
        np.testing.assert_allclose(pose[:,2,5], .14, atol=1.e-6)
        self.assertEqual(stats["clamped_frames"], 24)
        self.assertAlmostEqual(stats["max_error_m"], .14)
        self.assertLess(stats["max_slip_m"], 1.e-6)

    def test_flexion_limits_and_pole_crossing(self):
        scene, opts = example()
        scene["objects"]["hip"].update(position=[0,0,0], keys=[])
        opts.update(pole=[0,0,-1], flexion=[20,140], contacts=[],
                    targets=[dict(frame=f, position=p) for f,p in [
                        (1, [0,0,0]), (4, [.02,0,-.5]), (8, [0,0,-.5]),
                        (12, [-.02,0,-.5]), (24, [0,0,-2])]])
        pose, stats = solve(scene, **opts)
        radius = np.linalg.norm(pose[:,2,3:6], axis=1)
        np.testing.assert_allclose(radius[[0,-1]], .86*np.cos(np.radians([70,10])), atol=1.e-6)
        self.assertGreater(stats["clamped_frames"], 0)
        self.assertLess(np.linalg.norm(np.diff(pose[3:12,1,3:6], axis=0), axis=1).max(), .05)
        opts.update(flexion=[0,180], targets=[dict(frame=1, position=[0,0,0])])
        pose, _ = solve(scene, **opts)
        np.testing.assert_allclose(pose[:,2,3:6], 0, atol=1.e-6)

    def test_world_knee_markers_guide_the_bend_without_stretching(self):
        scene, opts = example()
        scene["objects"]["hip"].update(position=[0,0,.85], keys=[])
        opts.update(targets=[dict(frame=1, position=[0,0,.05])], contacts=[[1,24]],
                    pole=[dict(frame=1, position=[0,-.16,.44]),
                          dict(frame=24, position=[.16,0,.44])])
        pose, _ = solve(scene, **opts)
        self.assertLess(pose[0,1,4], -.15)
        self.assertGreater(pose[-1,1,3], .15)
        np.testing.assert_allclose(pose[:,2,3:6] - [0,0,.05], 0, atol=1.e-6)
        np.testing.assert_allclose(np.linalg.norm(pose[:,1,3:6] - pose[:,0,3:6], axis=1),
                                   .43, atol=1.e-6)

    def test_invalid_inputs_are_rejected(self):
        scene, opts = example()
        for bad in (dict(pole=[0,0,0]), dict(joint="unknown"), dict(mesh="foot"),
                    dict(flexion=[91,30]), dict(contacts=[[1,7],[7,8]]),
                    dict(targets=[dict(frame=2, position=[0,0,0])]),
                    dict(targets=[dict(frame=1, position=[0, np.nan, 0])])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                ik.bake(scene, **dict(opts, **bad))
        scene["objects"]["knee"]["position"] = [0,0,0]
        with self.assertRaises(ValueError):
            ik.bake(scene, **opts)
