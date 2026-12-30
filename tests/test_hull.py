"""Multi-view geometry refinement and rejection of unreliable evidence."""
from collections import Counter
from copy import deepcopy
import json
import os
from types import SimpleNamespace
import unittest

import numpy as np

from pupilforge import hull, shapes, silhouette, stage, tracks
from pupilforge.studio import Studio


def _scene(size, moving=True):
    camera = dict(eye=[0,-4,0],target=[0,0,0],fov=60)
    if moving:
        camera["keys"] = [dict(frame=5,eye=[4,0,0]),dict(frame=9,eye=[0,4,0])]
    prop = dict(shape="box",size=size,bevel=.02,segments=6,material="clay")
    doc = dict(frames=9,aspect=[1,1],camera=camera,objects={"prop":prop},materials={"clay":{}})
    poses,_,cameras = tracks.motion(doc)
    return SimpleNamespace(document=doc,frames=9,poses=poses,cameras=cameras)


class HullTests(unittest.TestCase):
    def test_closed_oriented_contacting_mesh_on_each_axis(self):
        y,x = np.mgrid[-64:64,-64:64]
        mask = (y+.5)**2+(x+.5)**2 < 28**2
        for axis in range(3):
            size = [2.,2.,2.]
            size[axis] = 2.1
            shot = _scene(size)
            original = deepcopy(shot.document)
            options = hull.proposals(shot,"prop",[1,3,5,7,9],[mask]*5)
            self.assertTrue(options)
            self.assertLessEqual(len(options),3)
            self.assertEqual(original,shot.document)
            for _,patch in options:
                encoded = json.dumps(patch,allow_nan=False)
                obj = stage.merged(original,json.loads(encoded))["objects"]["prop"]
                self.assertEqual(obj.pop("material"),"clay")
                self.assertEqual(obj["shape"],"mesh")
                shapes.pack(obj)
                vertices = np.array(obj["vertices"])
                self.assertLessEqual(len(vertices),600)
                self.assertEqual(vertices[:,2].min(),-size[2]/2)
                triangles = np.array(obj["triangles"])
                # Two opposite uses of every edge and positive signed volume.
                edges = Counter((u,v) for a,b,c in triangles for u,v in ((a,b),(b,c),(c,a)))
                self.assertTrue(all(n==1 and edges[v,u]==1 for (u,v),n in edges.items()))
                self.assertEqual(len(vertices)-len(edges)//2+len(triangles),2)
                a,b,c = vertices[triangles].transpose(1,0,2)
                self.assertGreater((a*np.cross(b,c)).sum(),0)

    def test_no_parallax_clipping_or_bad_prior(self):
        shot = _scene([2,2,2],moving=False)
        mask = np.zeros((128,128),bool)
        mask[32:96,32:96] = True
        frames = [1,3,5,7,9]
        self.assertEqual(hull.proposals(shot,"prop",frames,[mask]*5),[])
        shot = _scene([2,2,2])
        clipped = np.roll(mask,32,axis=1)
        self.assertEqual(hull.proposals(shot,"prop",frames,[mask]*3+[clipped]*2),[])
        wrong = np.zeros_like(mask)
        wrong[5:22,5:22] = True
        self.assertEqual(hull.proposals(shot,"prop",frames,[wrong]*5),[])

    @unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"),"Needs a matching native tracer")
    def test_improvement_from_unseen_viewpoints(self):
        doc = _scene([2,2,2]).document
        with Studio(doc,"native") as s:
            sphere = dict(shape="sphere",size=None,bevel=None,radius=1.,segments=36)
            target = s._candidate({"objects":{"prop":sphere}})
            frames = [1,3,5,7,9]
            masks = silhouette.masks(s,target,"prop",frames,128)
            options = hull.proposals(s.active,"prop",frames,masks)
            held = [2,4,6,8]
            truth = np.array(silhouette.masks(s,target,"prop",held,128))

            def iou(shot):
                actual = np.array(silhouette.masks(s,shot,"prop",held,128))
                return (truth&actual).sum()/(truth|actual).sum()

            self.assertGreater(iou(s._candidate(options[0][1])),iou(s.active)+.12)
