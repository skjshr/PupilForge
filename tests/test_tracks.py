"""Seekable motion is independent of object insertion order and tracing backend."""
import unittest

import numpy as np

from pupilforge.tracks import motion


class TrackTests(unittest.TestCase):
    def test_child_orbit_scale_velocity_and_explicit_turns(self):
        scene = dict(frames=9, objects={
            "moon": dict(parent="planet", position=[2,0,0], scale=.25),
            "planet": dict(parent="pivot", position=[1,0,0], scale=.5),
            "pivot": dict(scale=2, position=[0,0,3], keys=[dict(frame=9,rotation=[0,0,360])]),
        })
        poses, lights, cam = motion(scene)
        self.assertEqual(poses.shape, (9,3,20))
        self.assertEqual(lights.shape, (9,1,8))
        self.assertEqual(cam.shape, (9,42))
        for values in (poses,lights,cam):
            self.assertEqual(values.dtype, np.float32)
            self.assertTrue(values.flags.c_contiguous)
        np.testing.assert_allclose(poses[[8,2,4,0],0,3:6],
                                   [[4,0,3],[0,4,3],[-4,0,3],[4,0,3]],atol=1.e-5)
        np.testing.assert_allclose(poses[:,0,18],.25)
        self.assertLess(poses[2,0,15],-60.)
        self.assertAlmostEqual(poses[2,0,16],0.,places=4)
        np.testing.assert_allclose(poses[:,2,15:18],0.,atol=1.e-5)

    def test_sparse_channels_ignore_unrelated_keys_and_hold_last(self):
        light = dict(power=4, color=[1,.5,.1], keys=[
            dict(frame=1,power=10), dict(frame=3,color=[0,1,1]),
            dict(frame=6,power=0), dict(frame=7,radius=2)])
        _, lights, cam = motion(dict(frames=9, objects={"a":{}},lights={"key":light},
            camera=dict(eye=[0,-2,1], target=[0,0,1], fov=90,
                        keys=[dict(frame=9,eye=[0,-6,1])])))
        self.assertTrue((lights[:,0,4:7] >= 0).all())
        np.testing.assert_allclose(lights[0,0,4:7],[10,5,1])
        np.testing.assert_allclose(lights[5:,0,4:7],0.)
        np.testing.assert_allclose(lights[6:,0,3],2.)
        np.testing.assert_allclose(cam[:,15],.5)
        np.testing.assert_allclose(cam[:,17],np.linspace(2,6,9))
        np.testing.assert_allclose(cam[:,37],-12.)
        np.testing.assert_allclose(cam[:,39:42],0.,atol=1.e-5)

    def test_camera_rotation_in_world_space_including_roll(self):
        camera = dict(eye=[0,0,0], target=[0,1,0],
                      keys=[dict(frame=3,up=[1,0,0])])
        _,_,cam = motion(dict(frames=3,objects={"a":{}},camera=camera))
        np.testing.assert_allclose(cam[:,40],np.pi*.25*24,atol=1.e-5)
        np.testing.assert_allclose(cam[:,[39,41]],0.,atol=1.e-5)
        np.testing.assert_allclose(cam[-1,6:12],[0,0,-1,1,0,0],atol=1.e-5)

    def test_bad_hierarchy_invalid_tracks_and_singular_views(self):
        for obj in ({"a":{"parent":"a"}}, {"a":{"parent":"b"},"b":{"parent":"a"}},
                    {"a":{"parent":"missing"}}, {"a":{"scale":0}},
                    {"a":{"keys":[{"frame":1,"position":[1,True,3]}]}},
                    {"a":{"keys":[{"frame":1,"scale":1},{"frame":1,"scale":2}]}}):
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                motion(dict(frames=3,objects=obj))
        for extra in (dict(camera=dict(fov=float("nan"))),
                      dict(camera=dict(eye=[0,-1,1],target=[0,0,1],
                                       keys=[dict(frame=3,eye=[0,1,1])])),
                      dict(camera=dict(keys=[dict(frame=0,focus=2)])),
                      dict(camera=dict(up=[0,0,0])),
                      dict(lights={"lamp":dict(power=-1)}),
                      dict(lights={"lamp":dict(keys=[dict(frame=2,scale=1)])})):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                motion(dict(frames=3,objects={"a":{}},**extra))
