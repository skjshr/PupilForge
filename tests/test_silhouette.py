"""Silhouettes must match a full ID trace, including animated occluders."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge import silhouette
from pupilforge.studio import Studio


def scene():
    box = dict(shape="box",size=[1,.25,1],material="grey")
    return dict(frames=5,aspect=[1,1],materials={"grey":{},"red":{"color":[1,0,0]}},
                camera=dict(eye=[0,-4,0],target=[0,0,0]),
                objects={
                    "hidden":dict(box,position=[0,-9,0]),
                    "subject":box,
                    "parent":dict(box,position=[-2,0,3],
                                  keys=[dict(frame=5,position=[2,0,3])]),
                    "blocker":dict(box,parent="parent",position=[0,-2,-3])})


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"), "Needs a matching native tracer")
class SilhouetteTests(unittest.TestCase):
    def test_occlusion_pose_and_reuse(self):
        with Studio(scene(),"native") as studio:
            def check(shot):
                expected = [shot.trace(studio.tracer,n,64,1,"id")[:,:,3]==2
                            for n in (1,2,3,4,5)]
                got = silhouette.masks(studio,shot,"subject",[1,2,3,4,5],64)
                np.testing.assert_array_equal(got,expected)
                self.assertTrue(all(m.dtype==bool for m in got))
                return got

            base = check(studio.active)
            self.assertGreater(base[0].sum(),0)
            self.assertFalse(base[2].any())
            with patch.object(studio.tracer,"render",wraps=studio.tracer.render) as draw:
                self.assertFalse(silhouette.masks(studio,studio.active,"hidden",[3],64)[0].any())
                edit = studio._candidate(dict(objects={"subject":{"material":"red"}},
                                              lights={"lamp":{"power":3}},exposure=2,shutter=0))
                held = silhouette.masks(studio,edit,"subject",[5,1,1],64)
                np.testing.assert_array_equal(held,[base[4],base[0],base[0]])
                held[1][:] = False
                np.testing.assert_array_equal(held[2],base[0])
                draw.assert_not_called()
            shifted = studio._candidate(dict(objects={"parent":{"position":[0,0,3]}}))
            self.assertFalse(check(shifted)[0].any())
            closer = studio._candidate(dict(camera={"fov":32}))
            self.assertGreater(check(closer)[0].sum(),base[0].sum())
            self.assertEqual(studio.cache_bytes,0)

    def test_morph_changes_after_identical_first_frame(self):
        doc = scene()
        morph = dict(indices=[2],deltas=[[1,0,0]],keys=[dict(frame=5,weight=1)])
        doc["objects"] = {"flag":dict(shape="mesh",material="grey",
                          vertices=[[-1,0,-1],[1,0,-1],[0,0,1]],triangles=[[0,1,2]],
                          deform=dict(morphs={"stretch":morph}))}
        with Studio(doc,"native") as studio:
            shot = studio.active
            first,last = silhouette.masks(studio,shot,"flag",[1,5],64)
            self.assertFalse(np.array_equal(first,last))
            changed = studio._candidate(dict(objects={"flag":{"deform":{
                "morphs":{"stretch":{"deltas":[[-1,0,0]]}}}}}))
            self.assertEqual(shot.geometry.digest,changed.geometry.digest)
            revised = silhouette.masks(studio,changed,"flag",[5],64)[0]
            np.testing.assert_array_equal(revised,changed.trace(studio.tracer,5,64,1,"id")[:,:,3]==1)
            self.assertFalse(np.array_equal(revised,last))
            np.testing.assert_array_equal(silhouette.masks(studio,shot,"flag",[5,1],64),[last,first])

    def test_packed_budget_and_validation(self):
        with Studio(scene(),"native") as studio,patch.object(silhouette,"_LIMIT",512):
            with patch.object(studio.tracer,"render",wraps=studio.tracer.render) as draw:
                silhouette.masks(studio,studio.active,"subject",[1,2,2,1],64)
                self.assertEqual(draw.call_count,3)
                self.assertEqual(studio._mask_bytes,512)
            silhouette.clear(studio)
            self.assertEqual(studio._mask_bytes,0)
            for subject,frame in [("missing",1),("subject",0),("subject",True)]:
                with self.assertRaises(ValueError):
                    silhouette.masks(studio,studio.active,subject,[frame],64)
