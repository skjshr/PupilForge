"""Exercise posed geometry at the same boundary consumed by Stage."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import numpy as np

from pupilforge import deform, shapes, tracks


def triangle(**controls):
    return dict(shape="mesh", vertices=[[0,0,0],[1,0,0],[0,1,0]], triangles=[[0,1,2]],
                uv=[[0,0],[1,0],[0,1]], normals=[[0,0,1]]*3, deform=controls)


class DeformationTests(unittest.TestCase):
    def test_example_bends_while_morph_widens_the_joint_and_rewinds(self):
        path = Path(__file__).resolve().parents[1] / "docs/deformation.md"
        scene = json.loads(path.read_text(encoding="utf-8").split("```json")[1].split("```")[0])
        obj = scene["objects"]["probe"]
        spec = {k:obj[k] for k in ("shape","vertices","triangles","deform")}
        rig = deform.compile_mesh(spec,scene["frames"])
        self.assertLess(rig.nbytes, 72*58*3*8)
        tip = rig.sample(36)
        self.assertGreater(tip["vertices"][56,0],.08)
        self.assertLess(tip["vertices"][56,2],.15)
        _,faces = shapes.pack(tip)
        self.assertEqual(len(faces),len(spec["triangles"]))
        np.testing.assert_allclose(np.linalg.norm(tip["normals"],axis=1),1.,atol=1.e-6)
        np.testing.assert_allclose(rig.sample(72)["vertices"],spec["vertices"],atol=1.e-10)
        np.testing.assert_array_equal(rig.sample(1)["vertices"],rig.sample(72)["vertices"])
        spec["deform"].pop("morphs")
        narrow = deform.compile_mesh(spec,72).sample(36)
        self.assertAlmostEqual(tip["vertices"][18,1]-narrow["vertices"][18,1],.01)
        np.testing.assert_array_equal(rig.sample(36)["vertices"],tip["vertices"])

    def test_joint_pivots_in_bind_space_follow_parent(self):
        spec = triangle(joints={
            "child":dict(pivot=[1,0,0],parent="root",rotation=[0,0,90]),
            "root":dict(pivot=[0,0,0],rotation=[0,0,90],position=[1,0,0])},
            weights=[{"child":1}]*3,
            morphs={"push":dict(indices=[1],deltas=[[0,.5,0]],weight=1)})
        rig = deform.compile_mesh(spec,3)
        sample = rig.sample(1)
        # A local +Y morph turns first with the child and then with the root.
        np.testing.assert_allclose(sample["vertices"],[[2,1,0],[1,.5,0],[2,0,0]],atol=1.e-9)
        np.testing.assert_array_equal(sample["uv"],spec["uv"])
        shapes.pack(sample)

    def test_twist_blending_and_opposite_quaternion_signs(self):
        joint = dict(pivot=[0,0,0])
        spec = triangle(joints={"a":joint,"b":dict(joint,rotation=[0,0,90])},
                        weights=[{"a":.2,"b":.2}]*3)
        tip = deform.compile_mesh(spec,5).sample(1)["vertices"][1]
        np.testing.assert_allclose(tip,[np.sqrt(.5),np.sqrt(.5),0],atol=1.e-9)
        linear = deepcopy(spec)
        linear["deform"]["skinning"] = "linear"
        np.testing.assert_allclose(deform.compile_mesh(linear,5).sample(1)["vertices"][1],
                                   [.5,.5,0],atol=1.e-9)
        spec["deform"]["joints"]["b"]["rotation"] = [0,0,360]
        np.testing.assert_allclose(deform.compile_mesh(spec,5).sample(1)["vertices"],
                                   spec["vertices"],atol=1.e-9)

    def test_object_and_joint_share_rotation_order(self):
        keys = [dict(frame=5,rotation=[-10,36,35]),dict(frame=9,rotation=[200,-5,49])]
        pose = dict(position=[1,2,3],rotation=[67,39,10],keys=keys)
        objects,_,_ = tracks.motion(dict(frames=11,objects={"surface":pose}))
        rig = deform.compile_mesh(triangle(joints={"j":dict(pose,pivot=[0,0,0])},
                                           weights=[{"j":1}]*3),11)
        for n in (9,1,4,11,7):
            p = rig.sample(n)["vertices"]
            row = objects[n-1,0]
            np.testing.assert_allclose(p[1],row[3:6]+row[6:15].reshape(3,3)[:,0],atol=1.e-6)

    def test_morph_only_updates_normals_without_mutating_source(self):
        spec = triangle(morphs={
            "dense":dict(deltas=[[0,0,0],[0,0,1],[0,0,0]],keys=[dict(frame=3,weight=1)]),
            "sparse":dict(indices=[2],deltas=[[0,0,1]],weight=-.5)})
        rig = deform.compile_mesh(spec,5)
        spec["vertices"][1][0] = 10
        spec["deform"]["morphs"]["dense"]["deltas"][1][2] = 9
        sample = rig.sample(4)
        v = sample["vertices"]
        np.testing.assert_array_equal(v,[[0,0,0],[1,0,1],[0,1,-.5]])
        normal = np.array([-1,.5,1])/1.5
        np.testing.assert_allclose(sample["normals"],[normal]*3)
        np.testing.assert_array_equal(rig.sample(3)["vertices"],v)
        self.assertTrue(0 < rig.sample(2)["vertices"][1,2] < 1)

    def test_validation_and_collapsed_geometry(self):
        joint = dict(pivot=[0,0,0])
        base = dict(joints={"a":joint},weights=[{"a":1}]*3)
        cases = [
            {}, dict(base,skinning="bad"), dict(base,unknown=0),
            dict(base,joints={"a":dict(joint,parent="a")}),
            dict(base,joints={"a":dict(joint,parent="missing")}),
            dict(base,joints={"a":dict(joint,keys=[dict(frame=2,scale=1)])}),
            dict(base,weights=[{"a":1}]), dict(base,weights=[{"b":1}]*3),
            dict(base,weights=[{"a":True}]*3),dict(base,weights=[{"a":0}]*3),
            dict(base,weights=[{"a":-1}]*3),dict(base,weights=[{}]*3),
            dict(morphs={"a":dict(indices=[3],deltas=[[1,0,0]])}),
            dict(morphs={"a":dict(indices=[0,0],deltas=[[1,0,0]]*2)}),
            dict(morphs={"a":dict(deltas=[[0,float("nan"),0]]*3)}),
            dict(morphs={"a":dict(deltas=[[0,1,0]]*3,keys=[dict(frame=6,weight=1)])}),
        ]
        for invalid in cases:
            with self.subTest(case=invalid), self.assertRaises(ValueError):
                deform.compile_mesh(triangle(**invalid),5)
        bad = triangle(morphs={"fold":dict(indices=[1],deltas=[[-1,0,0]],
                                           keys=[dict(frame=3,weight=1)])})
        rig = deform.compile_mesh(bad,5)
        for frame in (0,6,True,1.5,3):
            with self.assertRaises(ValueError):
                rig.sample(frame)
        shapes.pack(rig.sample(1))
