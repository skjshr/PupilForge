"""Outward normals, volume and rejected scene data, without a native backend."""
import unittest
from math import pi

import numpy as np

from pupilforge.shapes import pack


class ShapeTests(unittest.TestCase):
    def test_closed_solids_match_metric_volumes_and_bounds(self):
        size = [1.,2.,3.]
        r = .2
        x,y,z = np.asarray(size)-2*r
        rounded = x*y*z+2*r*(x*y+y*z+z*x)+pi*r*r*(x+y+z)+4*pi*r**3/3
        cases = [
            (dict(shape="box",size=size),6.),
            (dict(shape="box",size=size,bevel=r),rounded),
            (dict(shape="sphere",radii=[1,1,2]),8*pi/3),
            (dict(shape="cylinder",height=2,radius=1.),2*pi),
            (dict(shape="tube",a=[-1,0,0],b=[2,4,0],radius=.2),5*pi*.2**2),
            (dict(shape="torus",radius=2.,minor=.5),pi**2),
            (dict(shape="lathe",profile=[[0,-1],[1,-1],[1,1],[0,1]]),2*pi),
        ]
        for spec,volume in cases:
            with self.subTest(shape=spec):
                nodes,f = pack(spec)
                self.assertEqual((nodes.dtype,f.dtype),(np.float32,np.float32))
                cross = np.cross(f[:,3:6],f[:,6:9])
                measured = float((f[:,:3]*cross).sum())/6
                self.assertAlmostEqual(measured,volume,delta=.013*volume)
                n = f[:,9:18].reshape(-1,3,3)
                np.testing.assert_allclose(np.linalg.norm(n,axis=2),1.,atol=1.e-6)
                self.assertTrue(((n*cross[:,None]).sum(axis=2)>0.).all())
                p = np.stack([f[:,:3],f[:,:3]+f[:,3:6],f[:,:3]+f[:,6:9]],axis=1)
                self.assertTrue(((p>=nodes[1,:3]) & (p<=nodes[1,3:6])).all())

    def test_seeded_rock_keeps_relief_fixed_across_rebuilds(self):
        spec = dict(shape="rock",radius=2.,segments=32)
        _,first = pack(dict(spec,seed=7))
        _,other = pack(dict(spec,seed=8))
        self.assertGreater(np.abs(first[:,:3]-other[:,:3]).max(),.1)
        np.testing.assert_array_equal(first,pack(dict(spec,seed=7))[1])

    def test_import_with_and_without_normal_data(self):
        tri = dict(shape="mesh",vertices=[[0,0,0],[1,0,0],[0,1,0]],triangles=[[0,1,2]])
        np.testing.assert_allclose(pack(tri)[1][0,9:12],[0.,0.,1.])
        tri.update(normals=np.array([[0,0,1],[0,3,4],[0,0,7]]))
        np.testing.assert_allclose(pack(tri)[1][0,12:18],[0.,.6,.8,0.,0.,1.])

    def test_separate_uvs_at_shared_positions_survive_bvh_reordering(self):
        vertices,triangles,uv = [],[],[]
        for x in reversed(range(6)):
            # Each tile has its own UV island. The bottom right corner
            # shares its position with the next tile's bottom left.
            i = len(vertices)
            triangles.append([i,i+1,i+2])
            vertices.extend([[x,0,0],[x+1,0,0],[x,1,0]])
            uv.extend([[0,-x],[1,-x],[0,1-x]])
        spec = dict(shape="mesh",vertices=vertices,triangles=triangles)
        plain = pack(spec)[1]
        self.assertFalse(plain[:,18:].any())
        mapped = pack(dict(spec,uv=uv))[1]
        np.testing.assert_array_equal(plain[:,:18],mapped[:,:18])
        self.assertNotEqual(mapped[0,0],vertices[0][0])
        for face in mapped:
            x = face[0]
            np.testing.assert_array_equal(face[18:],[0,-x,1,-x,0,1-x])

    def test_reject_broken_geometry_before_dispatch(self):
        base = dict(shape="mesh",vertices=[[0,0,0],[1,0,0],[1,1,0]],triangles=[[0,1,2]])
        for invalid in [
            {}, dict(shape="box",size=[1,1,1],bevel=.6),
            dict(shape="box",size=[1,1,1],extra=7),
            dict(shape="torus",radius=1,minor=1),
            dict(shape="tube",a=[1,2,3],b=[1,2,3],radius=.1),
            dict(shape="cylinder",radius=0,height=2),
            dict(shape="sphere",radii=[1,1,np.inf]),
            dict(shape="sphere",radius=True),
            dict(shape="sphere",radius=1,segments=2**31),
            dict(shape="rock",radius=1,seed=-1),
            dict(shape="lathe",profile=[[0,0],[1,1],[1,1]]),
            dict(base,normals=[[0,0,0]]*3), dict(base,vertices=[[1,0,0]]*3),
            dict(base,uv=[[0,0]]*2), dict(base,uv=[[0,0,0]]*3),
            dict(base,uv=[[0,np.nan]]*3),
            dict(base,triangles=[[0,1,3]]), dict(base,triangles=[[0,-1,1]]),
            dict(base,triangles=[[0,True,2]]), dict(base,triangles=[[0,1,2.0]]),
        ]:
            with self.subTest(spec=invalid),self.assertRaises(ValueError):
                pack(invalid)
