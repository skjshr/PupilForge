"""Exercise the trusted Python traffic API without a HIP driver or a city build."""
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge.engine import Engine
from pupilforge.geometry import Mesh
from pupilforge.metropolis import Motorway, _fingerprint


def cab(m):
    paint=m.mat((.3,.5,.7))
    m.box((0,2.,.6),(1.5,4.,1.),paint)
    for axle in (.78,3.52):
        first=len(m.points)
        m.tube((-.79,axle,.32),(.79,axle,.32),.32,paint)
        m.spin(first,axle,.32)


def marked(m):
    cab(m)
    m.box((0,1.,1.21),(.3,.2,.18),m.mat((.9,.4,.01)))


def fixture(world):
    m=Mesh()
    cab(m)
    axles=list(m.rotors)
    parts=[model.pack() for model in (m,*m.rotors.values())]
    world.stock_vehicles={'taxi':_fingerprint(parts)}
    world.rotors={'taxi':axles}
    world.vehicle_edits={}
    world.art_hash=b'fixture'
    # A sentinel object on either side of the body and both wheels.
    world.offsets={}
    buffers=[[],[],[]]
    for name,model in zip(['inside','taxi',*[('taxi',a) for a in axles],('gauge',84)],
                          [parts[0],*parts,parts[0]]):
        world.offsets[name]=tuple(sum(map(len,b)) for b in buffers)
        for buf,part in zip(buffers,model):
            buf.append(part)
    arrays=[np.concatenate(b) for b in buffers]
    world.triangles=len(arrays[1])
    return arrays,np.zeros(1,'f')


class VehicleTests(unittest.TestCase):
    def setUp(self):
        with patch.object(Motorway,'_prepare',fixture),patch('pupilforge.native.Kernel'):
            self.e=Engine('native',city='boulevard')
        self.addCleanup(self.e.close)

    def test_round_trip_preserves_neighbours(self):
        e=self.e
        w=e.world
        anchor=e.anchor=object()
        proof=e._full_proof=object()
        revision=e.revision
        original=w.arrays
        old=w.offsets.copy()
        self.assertFalse(e.replace_vehicle('taxi',cab))
        self.assertIs(e._full_proof,proof)
        self.assertTrue(e.replace_vehicle('taxi',marked))
        self.assertIs(e.anchor,anchor)
        self.assertIsNone(e._full_proof)
        self.assertNotEqual(e.revision,revision)
        self.assertEqual(w.triangles,len(original[1])+12)
        for i,(new,prior) in enumerate(zip(w.arrays,original)):
            np.testing.assert_array_equal(new[:w.offsets['taxi'][i]],prior[:old['taxi'][i]])
            gauge=('gauge',84)
            np.testing.assert_array_equal(new[w.offsets[gauge][i]:],prior[old[gauge][i]:])
        self.assertTrue(e.replace_vehicle('taxi',cab))
        self.assertEqual(e.revision,revision)
        self.assertEqual(w.offsets,old)
        for src,restored in zip(original,w.arrays):
            np.testing.assert_array_equal(src,restored)

    def test_invalid_edit_preserves_render(self):
        def too_large(m):
            cab(m)
            m.box((0,6.,9.),(.1,.1,.1),0)
        def detached(m):
            cab(m)
            m.rotors.clear()
        def bad_wheel(m):
            cab(m)
            next(iter(m.rotors.values())).box((0,0,2.),(.1,.1,.1),0)
        e=self.e
        proof=e._full_proof=object()
        original=e.world.arrays
        revision=e.revision
        for name,build in [('track',cab),('truck',cab),('taxi',too_large),
                           ('taxi',detached),('taxi',bad_wheel)]:
            with self.assertRaises(ValueError):
                e.replace_vehicle(name,build)
            self.assertIs(e._full_proof,proof)
            self.assertIs(e.world.arrays,original)
            self.assertEqual(e.revision,revision)
