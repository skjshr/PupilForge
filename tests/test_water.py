"""Check free-surface propagation before rasterisation or ray sampling."""
import unittest

import numpy as np

from pupilforge import shapes, water


SPLASH = dict(frame=4, position=[-.4,.5], radius=.15, velocity=-.15)
POND = dict(shape="water", size=[4,3], resolution=[72,54], ripples=[SPLASH])


class WaterTests(unittest.TestCase):
    def test_seek_replay_stable_mesh_and_bounded_arrays(self):
        spec = dict(POND,wind=[1.8,-.4],seed=427)
        surface = water.compile_surface(spec,2400)
        short = water.compile_surface(spec,12)
        self.assertEqual(surface.nbytes,short.nbytes)
        self.assertEqual(surface.triangles,2*72*54)
        original = surface.sample(11)
        for frame in (2400,1,120,4,78):
            shot = surface.sample(frame)
            self.assertLess(np.linalg.norm(shot["vertices"],axis=1).max(),surface.radius)
            self.assertIs(shot["triangles"],original["triangles"])
            self.assertIs(shot["uv"],original["uv"])
        for repeat in (surface.sample(11),short.sample(11)):
            for key in ("vertices","triangles","uv","normals"):
                np.testing.assert_array_equal(original[key],repeat[key])
        alternate = water.compile_surface(dict(spec,seed=42),12)
        self.assertFalse(np.array_equal(original["vertices"],alternate.sample(11)["vertices"]))
        nodes,faces = shapes.pack(original)
        self.assertEqual(len(faces),surface.triangles)
        self.assertTrue(np.isfinite(nodes).all())
        # Outward orientation and UV coverage survive the BVH permutation.
        self.assertGreater(np.cross(faces[:,3:6],faces[:,6:9])[:,2].min(),0.)
        uv = faces[:,18:24].reshape(-1,2)
        np.testing.assert_array_equal(uv.min(axis=0),[0,0])
        np.testing.assert_array_equal(uv.max(axis=0),[1,1])

    def test_onset_and_normals_follow_height(self):
        surface = water.compile_surface(POND,100)
        for frame in (1,4):
            self.assertFalse(surface.sample(frame)["vertices"][:,2].any())
        splash = surface.sample(5)["vertices"]
        deepest = splash[splash[:,2].argmin()]
        np.testing.assert_allclose(deepest[:2],SPLASH["position"],atol=.03)
        self.assertLess(deepest[2],-.005)
        for frame in (8,21,92):
            shot = surface.sample(frame)
            z = shot["vertices"][:,2].reshape(55,73)
            n = shot["normals"].reshape(55,73,3)
            np.testing.assert_allclose(np.linalg.norm(n,axis=2),1.,atol=2.e-6)
            # No normal flux through any wall, even after a reflection.
            self.assertLess(abs(n[:,[0,-1],0]).max(),1.e-6)
            self.assertLess(abs(n[[0,-1],:,1]).max(),1.e-6)
            # Trapezoidal volume excludes the extra half-cell at the walls.
            volume = (z[1:,1:]+z[1:,:-1]+z[:-1,1:]+z[:-1,:-1]).mean()*.25
            self.assertAlmostEqual(float(volume),0.,places=8)
            for axis in (0,1):
                slope = -n[:,:,axis]/n[:,:,2]
                sampled = np.gradient(z,4./72.,axis=1-axis)
                residual = (sampled-slope)[1:-1,1:-1]
                self.assertLess(np.linalg.norm(residual),.06*np.linalg.norm(slope))

    def test_packet_propagates_and_slows_in_shallow_water(self):
        spec = dict(shape="water",size=[6,6],resolution=[128,128],damping=0,
                    ripples=[dict(frame=5,position=[0,0],radius=.13,velocity=-.04)])
        def spread(depth,frame):
            p = water.compile_surface(dict(spec,depth=depth),48).sample(frame)["vertices"]
            energy = p[:,2]**2
            return np.average(np.linalg.norm(p[:,:2],axis=1),weights=energy)
        near = spread(.6,6)
        self.assertLess(near,.18)
        self.assertGreater(spread(.6,25),.9)
        self.assertLess(spread(.05,25),.65)
        self.assertGreater(spread(.05,25),near*2.)

    def test_damping_and_superposition(self):
        b = dict(frame=16,position=[.2,.14],velocity=.09)
        def surface(ripples,decay):
            return water.compile_surface(dict(POND,ripples=ripples,damping=decay),72)
        first,second = surface([SPLASH],0.),surface([b],0.)
        both = surface([SPLASH,b],1.)
        for f in (8,16,28,57):
            a = first.sample(f)["vertices"][:,2]
            c = second.sample(f)["vertices"][:,2]
            expected = a*np.exp(-(f-4)/24.) + c*np.exp(-(f-16)/24.)
            np.testing.assert_allclose(both.sample(f)["vertices"][:,2],expected,atol=1.e-8)

    def test_invalid_geometry_and_unsafe_budgets(self):
        for change in (dict(size=[3,-1]),dict(swell=3),dict(resolution=[True,42]),
                       dict(resolution=[8,10000]),dict(depth=0),dict(seed=-1),
                       dict(damping=float("nan")),dict(wind=[0,float("inf")]),
                       dict(ripples=[SPLASH]*65),dict(ripples=[dict(SPLASH,frame=97)]),
                       dict(ripples=[dict(SPLASH,position=[0,1.6])]),
                       dict(ripples=[dict(SPLASH,radius=0)])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                water.compile_surface(dict(POND,**change),96)
        surface = water.compile_surface(POND,96)
        for frame in (False,0,2.5,97):
            with self.assertRaises(ValueError):
                surface.sample(frame)
