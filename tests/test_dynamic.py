"""Exercise animated mesh dispatch and seek on shared geometry."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge import shapes, stage


def scene():
    flex = dict(indices=[1], deltas=[[0,0,1.5]], keys=[dict(frame=3, weight=1)])
    arm = dict(shape="mesh", material="m", vertices=[[0,0,0],[1,0,0],[0,1,0]],
               triangles=[[0,1,2]], uv=[[0,0],[1,0],[0,1]], deform=dict(morphs=dict(flex=flex)))
    return dict(frames=4, materials={"m":{}}, objects={
        "floor":dict(shape="box", size=[2,2,.1], material="m"),
        "arm":arm, "copy":dict(arm, scale=2, position=[2,0,0], rotation=[0,0,45])})


class Capture:
    """Take a snapshot at dispatch, before the next frame reuses its storage."""
    def resident(self, array):
        return array

    def render(self, nodes, faces, poses, *args):
        return nodes.copy(), faces.copy(), poses.copy()


class DeviceRows:
    def __init__(self, array):
        self.buffer = array
        self.writes = []

    def write_rows(self, start, rows):
        self.writes.append((start,len(rows)))
        self.buffer[start:start+len(rows)] = rows

    def copy(self):
        return self.buffer.copy()


class DynamicTests(unittest.TestCase):
    def test_shared_instances_and_shared_edits_can_seek_independently(self):
        tracer = Capture()
        shot = stage.Stage(tracer,scene(),b"")
        nodes, faces, poses = shot.trace(tracer,1,32,1,"depth")
        node, face = map(int,poses[1,:2])
        np.testing.assert_array_equal(poses[1,:2], poses[2,:2])
        self.assertGreater(face,0)
        with patch.object(shapes,"pack",wraps=shapes.pack) as pack:
            tree, moved, motion = shot.trace(tracer,3,32,1,"id")
            grade = stage.Stage(tracer,dict(scene(),exposure=1),b"",previous=shot)
            self.assertIs(grade.geometry,shot.geometry)
            self.assertEqual(grade.radiance_key,shot.radiance_key)
            self.assertNotEqual(grade.revision,shot.revision)
            grade.trace(tracer,3,32,1,"normal")
            self.assertEqual(pack.call_count,1)
            self.assertTrue(np.array_equal(grade.trace(tracer,1,32,1,"id")[1], faces))
            np.testing.assert_array_equal(shot.trace(tracer,3,32,1,"beauty")[1], moved)
        np.testing.assert_array_equal(nodes[:node],tree[:node])
        np.testing.assert_array_equal(faces[:face],moved[:face])
        np.testing.assert_array_equal(faces[face,18:],moved[face,18:])
        self.assertEqual(moved[face,5],1.5)
        np.testing.assert_array_equal(motion[:,:19],poses[:,:19])
        # The BVH and the object bounds both include a small epsilon.
        self.assertGreater(motion[1,19],np.sqrt(4.25))
        self.assertAlmostEqual(motion[2,19]-.0001,2*(motion[1,19]-.0001),places=5)
        self.assertEqual(shot.revision,stage.Stage(tracer,scene(),b"").revision)

    def test_water_writes_only_its_range_and_rewinds(self):
        tracer = Capture()
        tracer.resident = DeviceRows
        doc = scene()
        doc["objects"]["pool"] = dict(shape="water",material="m",size=[4,3],
            resolution=[32,24],ripples=[dict(frame=2,position=[0,0],radius=.18,velocity=-.5)])
        shot = stage.Stage(tracer,doc,b"")
        _, initial, poses = shot.trace(tracer,1,32,1,"beauty")
        _, moved, _ = shot.trace(tracer,4,32,1,"normal")
        pool = int(poses[-1,1])
        self.assertEqual(shot.geometry.faces.writes,[(int(poses[1,1]),1),(pool,1536)])
        self.assertFalse(np.array_equal(initial[pool:],moved[pool:]))
        np.testing.assert_array_equal(shot.trace(tracer,1,32,1,"beauty")[1], initial)

    def test_length_invalidates_clip_and_memory_is_bounded(self):
        tracer = Capture()
        shot = stage.Stage(tracer,scene(),b"")
        longer = stage.Stage(tracer,dict(scene(),frames=7),b"",previous=shot)
        self.assertIsNot(shot.geometry,longer.geometry)
        longer.trace(tracer,7,32,1,"normal")
        with patch.object(stage,"_MAX_MOTION_BYTES",1), self.assertRaisesRegex(ValueError,"motion"):
            stage.Stage(tracer,scene(),b"")

    @unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"),"Needs a matching native tracer")
    def test_documented_scenes_render_and_rewind_without_a_preview_cache(self):
        from pupilforge.studio import Studio
        docs = Path(__file__).resolve().parents[1] / "docs"
        for name in ("deformation","water"):
            text = (docs / (name+".md")).read_text(encoding="utf-8")
            document = json.loads(text.split("```json")[1].split("```")[0])
            with self.subTest(name=name), Studio(document,"native") as studio:
                first,middle,replay = (studio.active.trace(studio.tracer,n,96,1,"normal")
                                       for n in (1,36,1))
                self.assertTrue(np.isfinite(middle).all())
                self.assertGreater(np.count_nonzero(abs(first[:,:,:3]-middle[:,:,:3])>.01),100)
                np.testing.assert_array_equal(first,replay)
