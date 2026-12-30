"""End-to-end geometry checks for the tabletop example, without a GPU."""
from pathlib import Path
import unittest

import numpy as np

from pupilforge import physics, stage


class HostBuffers:
    def resident(self, array):
        return array


class DynamicsExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = Path(__file__).resolve().parents[1] / "examples" / "dynamics.json"
        doc, root = stage.load(src)
        cls.shot = stage.Stage(HostBuffers(), doc, b"", root=root)
        cls.objects = cls.shot.document["objects"]

    def poses(self, name):
        return self.shot.poses[:, list(self.objects).index(name)]

    def clip(self, name):
        face = self.poses(name)[0, 1]
        geometry = self.shot.geometry
        return next(block.clip for key, block in geometry.dynamic.items()
                    if geometry.offsets[key][1] == face)

    def test_hose_stays_attached_through_both_strokes(self):
        hose = self.clip("hose")
        coupler = self.poses("coupler")
        # The last octagonal ring is seated 22 mm along the socket's local Z.
        seat = coupler[:, 3:6] + .022 * coupler[:, 6:15].reshape(-1, 3, 3)[:, :, 2]
        rings = np.array([hose.sample(f)["vertices"] for f in range(1, self.shot.frames + 1)])
        np.testing.assert_allclose(rings[:, :8] - rings[0, :8], 0, atol=1e-6)
        end = rings[:, -8:].mean(axis=1) + self.poses("hose")[:, 3:6]
        np.testing.assert_allclose(end, seat, atol=1e-5)

    def test_authored_ripples_match_probe_entry(self):
        tip = self.poses("tip")[:, 3:6]
        surface = self.poses("water")[:, 3:6]
        wet = tip[:, 2] - self.objects["tip"]["height"] / 2 < surface[:, 2]
        entries = np.flatnonzero(wet[1:] & ~wet[:-1]) + 2
        events = self.objects["water"]["ripples"]
        self.assertEqual(entries.tolist(), [e["frame"] for e in events])
        self.assertEqual(len(events), 2)
        pool = self.clip("water")
        for f, event in zip(entries.tolist(), events):
            np.testing.assert_allclose(tip[f - 1, :2] - surface[f - 1, :2],
                                       event["position"], atol=.01)
            self.assertLess(pool.sample(f + 1)["vertices"][:, 2].min(), -.01)

    def test_launch_moves_only_the_two_bodies(self):
        bodies = {"ball": {"velocity": [1.7, 0, 2], "mass": 1},
                  "crate": {"mass": .95, "friction": .25}}
        patch, stats = physics.bake(self.shot.document, bodies=bodies)
        self.assertTrue(any({e["a"], e["b"]} == set(bodies) for e in stats["events"]))
        doc = stage.merged(self.shot.document, patch)
        take = stage.Stage(HostBuffers(), doc, b"", previous=self.shot)
        for i, name in enumerate(self.objects):
            if name not in bodies:
                np.testing.assert_array_equal(take.poses[:, i], self.poses(name))
        crate = take.poses[:, list(self.objects).index("crate"), 3]
        self.assertGreater(crate[-1] - crate[0], .15)
        edge = self.objects["deck"]["size"][0] / 2
        self.assertLess(crate.max() + self.objects["crate"]["size"][0] / 2, edge)
