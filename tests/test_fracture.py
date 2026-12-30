"""Tests for the topology, impulse and timing of baked fracture scenes."""
from collections import Counter
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

import numpy as np

from pupilforge import fracture, stage, tracks


def scene():
    return dict(frames=16, materials={"chalk": {}}, objects={
        "pane": dict(shape="box", size=[1.4,.12,1.25], position=[.1,.3,2.],
                     rotation=[19.,11.,-26.], scale=1.5, material="chalk"),
        "stand": dict(shape="sphere", radius=.14, material="chalk")})


class FractureTests(unittest.TestCase):
    def test_closed_rotated_fragments_and_scheduled_release(self):
        source = scene()
        saved = deepcopy(source)
        event = dict(subject="pane",frame=6,pieces=11,point=[.35,-.06,.15],
                     impulse=[.5,3.,1.],spread=1.5,mass=2.,gravity=[0,0,0],floor=None)
        patch, report = fracture.bake(source, **event)
        self.assertEqual(source, saved)
        self.assertIsNone(patch["objects"]["pane"])
        data = stage.merged(source, json.loads(json.dumps(patch, allow_nan=False)))
        self.assertNotIn("pane", data["objects"])
        self.assertEqual(data["objects"]["stand"], source["objects"]["stand"])
        self.assertEqual(len(data["objects"]), 12)
        # Stage performs the same mesh checks and animation sampling as a
        # real renderer. Keep its packed arrays on the host for this test.
        shot = stage.Stage(SimpleNamespace(resident=lambda x:x), data, b"test")
        box = source["objects"]["pane"]
        basis = tracks._rotate(np.array([box["rotation"]]))[0]
        volumes,points,slots = [],[],[]
        for slot, (key, obj) in enumerate(data["objects"].items()):
            if key=="stand":
                continue
            slots.append(slot)
            self.assertEqual(obj["material"],"chalk")
            # Every edge has one reverse partner and every triangle points out.
            edges = Counter((i,j) for tri in obj["triangles"] for i,j in zip(tri,tri[1:]+tri[:1]))
            for (i,j), count in edges.items():
                self.assertEqual((count,edges[j,i]),(1,1))
            vertices = np.asarray(obj["vertices"])
            a,b,c = vertices[obj["triangles"]].transpose(1,0,2)
            six = np.einsum("ij,ij->i",a,np.cross(b,c))
            self.assertGreater(six.min(),0.)
            volumes.append(six.sum()/6.)
            center = basis.T@(np.array(obj["position"])-box["position"])/box["scale"]
            points.extend(vertices+center)
        self.assertAlmostEqual(sum(volumes),np.prod(box["size"]))
        self.assertAlmostEqual(report["volume"],sum(volumes)*box["scale"]**3)
        self.assertGreater(np.ptp(volumes),.001)
        np.testing.assert_allclose(np.max(points,axis=0),np.array(box["size"])/2)
        np.testing.assert_allclose(np.min(points,axis=0),-np.array(box["size"])/2)
        poses = shot.poses[:,slots]
        self.assertTrue(np.all(poses[:6,:,3:15]==poses[0,:,3:15]))
        self.assertTrue(np.any(poses[6,:,6:15]!=poses[0,:,6:15]))
        self.assertAlmostEqual(report["mass"],2.)
        velocity = np.average((poses[6,:,3:6]-poses[5,:,3:6])*24,axis=0,weights=volumes)
        np.testing.assert_allclose(velocity*report["mass"],event["impulse"],atol=2.e-5)

    def test_fragment_corners_land_above_floor(self):
        source = scene()
        source["frames"] = 30
        floor = .4
        patch, report = fracture.bake(source, subject="pane", frame=5, pieces=6,
                                      floor=floor, impulse=[0,.5,-1.], spread=.6, substeps=16)
        pieces = {k:v for k,v in patch["objects"].items() if v is not None}
        poses = tracks._poses(pieces,source["frames"])
        self.assertGreater(report["physics"]["contacts"],0)
        bottom = []
        for i, item in enumerate(pieces.values()):
            self.assertEqual(item["keys"][0]["frame"],5)
            z = poses[:,i,12:15] @ np.array(item["vertices"]).T
            bottom.append((z * poses[:,i,18:19] + poses[:,i,5:6]).min())
        self.assertAlmostEqual(min(bottom),floor,places=5)

    def test_seed_and_point_move_the_cut(self):
        source = scene()
        def fracture_vertices(seed,x):
            patch, _ = fracture.bake(source, subject="pane", frame=15, pieces=4,
                                     point=[x,0,0], seed=seed)
            return patch["objects"]["pane_part_00"]["vertices"]
        self.assertEqual(fracture_vertices(9,0),fracture_vertices(9,0))
        self.assertNotEqual(fracture_vertices(9,.4),fracture_vertices(9,-.4))
        self.assertNotEqual(fracture_vertices(9,0),fracture_vertices(7,0))

    def test_reject_invalid_or_destructive_targets(self):
        for change in (dict(subject="stand"),dict(frame=16),dict(frame=True),dict(point=[0,.2,0]),
                       dict(impulse=[0.,float("inf"),0.]),dict(pieces=65),dict(seed=-1)):
            with self.subTest(change=change),self.assertRaises(ValueError):
                fracture.bake(scene(),**dict(dict(subject="pane",frame=5),**change))
        for update in (dict(pane=dict(bevel=.01)),dict(pane=dict(keys=[dict(frame=3,scale=1)])),
                       dict(stand=dict(parent="pane")),{"pane_part_00":{}}):
            with self.subTest(update=update),self.assertRaises(ValueError):
                fracture.bake(stage.merged(scene(),{"objects":update}),subject="pane",frame=4)
