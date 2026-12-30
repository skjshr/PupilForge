"""Exercise the trusted Python city editing API without a HIP driver or a city build."""
import unittest
from unittest.mock import patch

import numpy as np

import pupilforge.native as native
from pupilforge.engine import Engine
from pupilforge.geometry import Mesh
from pupilforge.metropolis import Motorway, _fingerprint, _pack_buildings, _pack_steering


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


def shop(m):
    m.box((9.,15.,6.),(2.,5.,12.),m.mat((.1,.2,.3)))


def lit(m):
    shop(m)
    sign=m.mat((.4,.6,.7),kind=20)
    m.panel((8.,14.,7.),(8.,16.,7.),(8.,16.,9.),(8.,14.,9.),sign)


def wheel(m,*,braced=False,shift=.02):
    # Moving this corner leaves the bounding box and relaxed pose unchanged.
    m.tri((0,0,0),(.1,0,0),(shift if braced else 0,.1,0),m.mat((.2,.1,.1)))


def fixture(world):
    m=Mesh()
    cab(m)
    axles=list(m.rotors)
    parts=[model.pack() for model in (m,*m.rotors.values())]
    world.stock_vehicles={'taxi':_fingerprint(parts)}
    world.rotors={'taxi':axles}
    world.model_edits={}
    world.art_hash=b'fixture'
    district=Mesh()
    shop(district)
    blocks,world.billboards,world.stock_buildings=_pack_buildings(district,world.radius,world.boulevard)
    steering,world.grip,world.stock_steering=_pack_steering(wheel)
    world.offsets={}
    buffers=[[],[],[]]
    for name,model in zip(['inside','steering','blocks','taxi',*[('taxi',a) for a in axles],('gauge',84)],
                          [parts[0],steering,blocks,*parts,parts[0]]):
        world.offsets[name]=tuple(sum(map(len,b)) for b in buffers)
        for buf,part in zip(buffers,model):
            buf.append(part)
    arrays=[np.concatenate(b) for b in buffers]
    world.triangles=len(arrays[1])
    return arrays,np.zeros(1,'f')


class VehicleTests(unittest.TestCase):
    def setUp(self):
        with patch.object(Motorway,'_prepare',fixture),patch.object(native,'Kernel') as kernel:
            self.e=Engine('native',city='boulevard')
        self.addCleanup(self.e.close)
        self.assertIs(self.e.world.kernel,kernel.return_value)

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

    def test_steering_tracks_braced_edits_and_restores(self):
        def tighter(m,*,braced=False):
            wheel(m,braced=braced,shift=.05)
        e=self.e
        w=e.world
        revision,original=e.revision,w.arrays
        e._full_proof=object()
        self.assertTrue(e.replace_steering(tighter))
        self.assertNotEqual(e.revision,revision)
        self.assertIsNone(e._full_proof)
        offset=w.offsets['steering'][1]
        w.grip.apply(w.arrays[1],offset,1.)
        self.assertAlmostEqual(w.arrays[1][offset,6],.05)
        self.assertFalse(e.replace_steering(tighter))
        self.assertEqual(w.grip.weight,1.)
        self.assertTrue(e.replace_steering(wheel))
        self.assertEqual(e.revision,revision)
        for a,b in zip(original,w.arrays):
            np.testing.assert_array_equal(a,b)

    def test_invalid_steering_keeps_both_poses(self):
        def outside(m,*,braced=False):
            wheel(m,braced=braced,shift=.66)
        def mismatched(m,*,braced=False):
            wheel(m,braced=braced)
            if braced:
                m.box((0,0,0),(.1,.1,.1),0)
        e=self.e
        w=e.world
        original,grip,revision=w.arrays,w.grip,e.revision
        for bad in (outside,mismatched):
            with self.assertRaises(ValueError):
                e.replace_steering(bad)
            self.assertIs(w.arrays,original)
            self.assertIs(w.grip,grip)
            self.assertEqual(e.revision,revision)

    def test_buildings_restore_with_vehicle_edit(self):
        e=self.e
        w=e.world
        e.replace_vehicle('taxi',marked)
        revision,original,offsets=e.revision,w.arrays,w.offsets.copy()
        e._use_road_cache=True
        e.inputs[1]=e.bases[1]=e.device_bases[1]=e._full_proof=object()
        self.assertFalse(e.replace_buildings(shop))
        self.assertTrue(e.inputs)
        self.assertTrue(e.replace_buildings(lit))
        self.assertNotEqual(e.revision,revision)
        self.assertFalse(e.inputs or e.bases or e.device_bases or e._full_proof)
        w.kernel.clear_road_previews.assert_called_once_with()
        self.assertEqual(w.billboards[0][:3],(8.,15.,8.))
        self.assertEqual(w.offsets['taxi'][1],offsets['taxi'][1]+2)
        self.assertTrue(e.replace_buildings(shop))
        self.assertEqual(w.billboards,[])
        self.assertEqual(e.revision,revision)
        self.assertEqual(w.offsets,offsets)
        for a,b in zip(original,w.arrays):
            np.testing.assert_array_equal(a,b)

    def test_building_swap_hides_actors_in_removed_rooms(self):
        e=self.e
        def occupied(mesh):
            shop(mesh)
            mesh.occupied_rooms=True
        rev=e.revision
        self.assertTrue(e.replace_buildings(occupied))
        self.assertTrue(e.world.occupied_rooms)
        self.assertNotEqual(e.revision,rev)
        self.assertTrue(e.replace_buildings(shop))
        self.assertFalse(e.world.occupied_rooms)
        self.assertEqual(e.revision,rev)

    def test_failed_building_update_does_not_publish_lights(self):
        e=self.e
        w=e.world
        proof=e._full_proof=object()
        original,revision=w.arrays,e.revision
        for invalid in (None,cab,lambda m:None):
            with self.assertRaises(ValueError):
                e.replace_buildings(invalid)
        e._use_road_cache=True
        w.kernel.clear_road_previews.side_effect=RuntimeError('device failed')
        with self.assertRaisesRegex(RuntimeError,'device failed'):
            e.replace_buildings(lit)
        self.assertIs(w.arrays,original)
        self.assertEqual(w.billboards,[])
        self.assertIs(e._full_proof,proof)
        self.assertEqual(e.revision,revision)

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
