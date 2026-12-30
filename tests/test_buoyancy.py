"""Check physical outcomes and consistency with the actual rendered mesh."""
from copy import deepcopy
import json
from math import pi
import unittest

import numpy as np

from pupilforge import buoyancy, stage, water


def scene(z=.57, frames=144):
    return dict(frames=frames, objects=dict(
        ball=dict(shape="sphere", radius=.12, position=[0,0,z]),
        pond=dict(shape="water", size=[4,3], resolution=[64,48], depth=.9)))


def run_shot(doc, mass=2.85, **options):
    return buoyancy.bake(doc, subject="ball", water="pond", mass=mass, **options)


def trajectory(patch):
    return np.array([k["position"] for k in patch["objects"]["ball"]["keys"]])


class BuoyancyTests(unittest.TestCase):
    def test_entry_rebound_and_relaxation(self):
        doc = scene()
        before = deepcopy(doc)
        patch, stats = run_shot(doc)
        self.assertEqual(before, doc)
        self.assertEqual(patch, run_shot(doc)[0])
        json.dumps([patch, stats], allow_nan=False)
        z = trajectory(patch)[:,2]
        np.testing.assert_allclose(z[:8],.57-.5*9.80665*(np.arange(8)/24.)**2)
        self.assertEqual(stats["first_contact"], 9)
        self.assertEqual(stats["max_submerged_fraction"], 1.)
        self.assertLess(z.min(), -.2)
        self.assertGreater(z[20:36].max(), .06)
        self.assertLess(np.ptp(z[-24:]), .02)
        expected = 2.85/(1000*4*pi*.12**3/3)
        self.assertAlmostEqual(stats["final_submerged_fraction"], expected, delta=.02)
        self.assertLess(stats["events"][0]["velocity"], 0.)
        self.assertGreater(stats["events"][1]["velocity"], 0.)
        # The same contact and a similar trajectory at finer integration.
        finer, report = run_shot(doc, substeps=32)
        self.assertEqual(report["first_contact"], 9)
        np.testing.assert_allclose(z, trajectory(finer)[:,2], atol=.012)

    def test_waves_feed_back_and_manual_sources_survive(self):
        doc = scene()
        patch, _ = run_shot(doc)
        # Reserve all source slots for silent manual impulses. The wave-free
        # baseline isolates the response to the sphere's own returning waves.
        manual = [dict(frame=144,position=[0.,0.],velocity=0.)]*64
        doc["objects"]["pond"]["ripples"] = manual
        silent, still = run_shot(doc)
        self.assertEqual([], still["events"])
        self.assertEqual(manual, silent["objects"]["pond"]["ripples"])
        z = trajectory(patch)[:,2]
        flat = trajectory(silent)[:,2]
        np.testing.assert_array_equal(z[:9], flat[:9])
        self.assertGreater(abs(z-flat).max(), .002)
        # An incoming wave changes a resting half-submerged sphere as well.
        doc = scene(z=0)
        half = 1000*2*pi*.12**3/3
        calm, _ = run_shot(doc, mass=half)
        np.testing.assert_allclose(trajectory(calm), 0., atol=1.e-12)
        pulse = dict(frame=5, position=[0,0], radius=.13, velocity=-.67)
        doc["objects"]["pond"]["ripples"] = [pulse]
        moved, _ = run_shot(doc, mass=half)
        self.assertEqual(moved["objects"]["pond"]["ripples"][0], pulse)
        self.assertGreater(abs(trajectory(moved)[:,2]).max(), .005)

    def test_rebaking_translated_scene_preserves_waves_and_spin(self):
        doc = scene()
        launch = dict(velocity=[.42,0,0])
        baseline, _ = run_shot(doc, **launch)
        shift = [1.5, -.4, 3.]
        doc["objects"]["pond"]["position"] = shift
        doc["objects"]["ball"].update(position=[1.5,-.4,3.57], radius=.06, scale=2,
                                      keys=[dict(frame=64, rotation=[0,0,135])])
        patch, stats = run_shot(doc, **launch)
        self.assertTrue(stats["events"])
        np.testing.assert_allclose(trajectory(patch)-shift, trajectory(baseline), atol=1.e-10)
        self.assertEqual(patch["objects"]["ball"]["keys"][63]["rotation"],[0,0,135])
        replay, report = run_shot(stage.merged(doc, patch), **launch)
        self.assertEqual(report["events"], [])
        self.assertEqual(replay, patch)

    def test_probe_matches_animated_mesh_including_reflections(self):
        doc = scene(frames=60)
        doc["objects"]["pond"].update(resolution=[63,48], wind=[.74,.2],
                                       ripples=[dict(frame=2, position=[.3,.2])])
        patch, _ = run_shot(doc, velocity=[.18,0,0])
        spec = stage.merged(doc, patch)["objects"]["pond"]
        sheet = water.compile_surface(spec, 60)
        probe = buoyancy._Probe(spec, 60)
        for frame in range(1, 61):
            # Compare the point evaluator with independent full-grid FFTs.
            x,y,z = sheet.sample(frame)["vertices"][(frame*127)%3136]
            height, _ = probe.interval(frame, float(x), float(y))
            self.assertAlmostEqual(height, float(z), delta=2.e-7)

    def test_sinking_bottom_drag_and_airborne_miss(self):
        doc = scene()
        patch, stats = run_shot(doc, mass=10., velocity=[.4,0,0])
        self.assertAlmostEqual(trajectory(patch)[-1,2], -.78)
        self.assertEqual(stats["final_velocity"][2], 0.)
        self.assertTrue(0.<stats["final_velocity"][0]<.4)
        doc["objects"]["pond"]["position"] = [10,0,0]
        miss, stats = run_shot(doc)
        self.assertIsNone(stats["first_contact"])
        self.assertEqual(stats["events"], [])
        self.assertLess(trajectory(miss)[-1,2], -1.)

    def test_invalid_parameters_and_shapes(self):
        for options in (dict(mass=0),dict(substeps=True),dict(density=-1),
                        dict(velocity=[0,0,float("nan")]),dict(drag=11)):
            with self.subTest(options=options), self.assertRaises(ValueError):
                run_shot(scene(), **options)
        for label, change in (("pond",dict(parent="ball")), ("pond",dict(scale=.8)),
                              ("pond",dict(rotation=[0,0,15])), ("ball",dict(shape="box")),
                              ("ball",dict(position=[0,0,-1.]))):
            shot = scene()
            shot["objects"][label].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                run_shot(shot)
