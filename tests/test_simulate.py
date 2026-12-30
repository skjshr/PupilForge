"""Review and apply simulated proposals through the scene API."""
import json
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge.simulate import simulate
from pupilforge.studio import Studio
from pupilforge.studio_api import action


class PoseProbe:
    """Expose motion and instance counts in pixels without a native library."""
    backend = device = "probe"
    calls = 0

    @staticmethod
    def resident(array):
        return array

    def render(self, nodes, faces, objects, materials, lights, textures, camera, samples):
        self.calls += 1
        w, h = map(int, camera[:2])
        image = np.zeros((h,w,4), "f")
        image[:,:,:3] = [len(objects)/20, abs(objects[0,5])*.12, np.abs(objects[:,5]).mean()*.2]
        return image

    def close(self):
        pass


class SimulationTests(unittest.TestCase):
    def setUp(self):
        scene = dict(frames=24, materials={"oak":{}}, objects={
            "ball":dict(shape="sphere", radius=.2, position=[0,0,1.2], material="oak"),
            "pane":dict(shape="box", size=[1.4,.12,1.25], position=[0,1,1.2], material="oak")})
        with patch("pupilforge.studio.Tracer",return_value=PoseProbe()):
            self.studio = Studio(scene)
        self.addCleanup(self.studio.close)

    def take(self, **options):
        active = self.studio.active
        before = json.dumps(active.document)
        report, image = action(self.studio,"simulate",dict(revision=active.revision,**options))
        self.assertIs(active, self.studio.active)
        self.assertEqual(before, json.dumps(active.document))
        self.assertTrue(report["needs_review"])
        self.assertEqual(report["revision"], active.revision)
        self.assertNotEqual(report["candidate_revision"], active.revision)
        self.assertEqual(image.shape[0], 2*report["height"])
        self.assertGreater(max(report["rows"][1]["rgb_change"]), 0)
        # Replay the JSON, including null deletions on the fracture path.
        receipt = json.loads(json.dumps(report,allow_nan=False))
        adopted = self.studio.edit(receipt["revision"],patch=receipt["patch"])
        self.assertEqual(adopted["revision"], report["candidate_revision"])
        with self.assertRaisesRegex(ValueError,"Scene changed"):
            simulate(self.studio, revision=report["revision"], **options)
        return report

    def test_fall_and_replay(self):
        report = self.take(bodies={"ball":{"velocity":[0,0,.1]}}, start_frame=3)
        self.assertEqual(report["frames"][0],3)
        self.assertEqual(report["frames"][-1],24)
        self.assertIn(report["frames"][1],[x["frame"] for x in report["stats"]["events"]])
        self.assertEqual(report["rows"][1]["rgb_change"][0],0.)

    def test_fracture_and_replay(self):
        report = self.take(fracture={"subject":"pane","frame":8,"pieces":4,"seed":3},
                           frames=[7,9,18])
        self.assertEqual(report["frames"],[7,9,18])
        self.assertEqual(report["stats"]["pieces"],4)

    def test_water_entry_and_replay(self):
        self.studio.edit(self.studio.revision,patch={"objects":{
            "pond":dict(shape="water",size=[4,3],resolution=[24,18],depth=1.,material="oak")}})
        report = self.take(buoyancy={"subject":"ball","water":"pond","mass":8.},substeps=12)
        self.assertEqual(report["mode"],"buoyancy")
        self.assertEqual(report["stats"]["substeps"],12)
        self.assertEqual(report["frames"][1],round(report["stats"]["first_contact"]))
        self.assertGreater(report["stats"]["max_submerged_fraction"],0.)

    def test_planted_foot_and_replay(self):
        parts = {"hip":dict(position=[0,.1,.85]),
                 "knee":dict(position=[0,0,-.43],parent="hip"),
                 "foot":dict(position=[0,0,-.43],parent="knee")}
        for obj in parts.values():
            obj.update(shape="sphere",radius=.04,material="oak")
        self.studio.edit(self.studio.revision,patch={"objects":parts})
        report = self.take(ik=dict(root="hip",joint="knee",tip="foot",pole=[0,-1,0],
                                   contacts=[[1,6]],targets=[
                                       dict(frame=1,position=[0,0,.05]),
                                       dict(frame=12,position=[0,-.19,.18])]),
                           frames=[1,6,12])
        self.assertEqual(report["mode"],"ik")
        self.assertLess(report["stats"]["max_slip_m"],1.e-5)
        self.assertIn("knee",report["patch"]["objects"])

    def test_invalid_or_unreplayable_request_never_renders(self):
        body = {"ball":{}}
        for args in ({},dict(bodies=body,fracture={}),dict(fracture={"frame":1}),
                     dict(ik={},buoyancy={}),dict(ik=[]),dict(buoyancy={}),
                     dict(bodies=body,buoyancy={}),dict(ik={},water=True),
                     dict(ik={"root":"foot"}),dict(buoyancy={},floor=-1),
                     dict(fracture=dict(subject="pane",frame=3),start_frame=2),
                     dict(bodies=body,frames=[1,2,3,4]),dict(bodies=body,frames=[0])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                simulate(self.studio,**args)
        self.studio.edit(self.studio.revision,patch={"frames":2400})
        with patch("pupilforge.fracture.bake") as expensive:
            with self.assertRaisesRegex(ValueError,"budget"):
                simulate(self.studio,fracture=dict(subject="pane",frame=8,pieces=64))
            expensive.assert_not_called()
        with patch("pupilforge.physics.bake",return_value=({"large":"x"*(1024**2)},{})):
            with self.assertRaisesRegex(ValueError,"budget"):
                simulate(self.studio,bodies=body)
        self.assertEqual(self.studio.tracer.calls,0)
