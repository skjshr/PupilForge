"""One-way sphere/water entry events from actual baked poses."""
from copy import deepcopy
import json
import unittest

import numpy as np

from pupilforge import physics, ripples, stage, water


def shot():
    pond = dict(shape="water", size=[4, 2], position=[3, -1, .7], scale=2)
    ball = dict(shape="sphere", radius=.1, scale=2, position=[2, -.5, 1.2])
    return dict(frames=10, objects=dict(pond=pond, ball=ball))


def fall(doc):
    return physics.bake(doc, bodies={"ball": dict(velocity=[6, 0, -4.8])},
                        gravity=[0, 0, 0], floor=None)[0]


def motion(heights):
    return dict(keys=[dict(frame=f, position=[3, -1, z])
                      for f, z in enumerate(heights, 1)])


class EntryTests(unittest.TestCase):
    def test_bake_crossing_interpolates_local_contact_and_excites_mesh(self):
        doc = shot()
        patch = fall(doc)
        baseline = deepcopy((doc, patch))
        edits, events = ripples.impacts(doc, patch, ["ball"])
        self.assertEqual((doc, patch), baseline)
        self.assertEqual(list(edits["objects"]), ["pond"])
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual((event["frame"], event["body"], event["water"]), (3,"ball","pond"))
        # The ball travels 0.375 m in X before first contact at 1.5 frames.
        np.testing.assert_allclose(event["position"], [-.3125, .25])
        self.assertAlmostEqual(event["speed"], 4.8)
        self.assertLess(event["velocity"], 0)
        json.dumps([edits,events], allow_nan=False)
        updated = stage.merged(stage.merged(doc, patch), edits)
        self.assertEqual(updated["objects"]["ball"]["keys"],patch["objects"]["ball"]["keys"])
        surface = updated["objects"]["pond"]
        sim = water.compile_surface({k: surface[k] for k in ("shape","size","ripples")},10)
        self.assertFalse(sim.sample(3)["vertices"][:,2].any())
        self.assertLess(sim.sample(4)["vertices"][:,2].min(), -.005)
        self.assertEqual(ripples.impacts(updated,patch,["ball"])[1], [])

    def test_manual_precedence_and_reentry_after_exit(self):
        doc = shot()
        manual = dict(frame=3, position=[0,0], velocity=-.02)
        doc["objects"]["pond"]["ripples"] = [manual]
        patch = dict(objects=dict(ball=motion([.1, 1.2, .9, .9, .4, 1.2, .6])))
        edits, events = ripples.impacts(doc, patch, ["ball","ball"])
        self.assertEqual([e["frame"] for e in events], [7])
        sources = edits["objects"]["pond"]["ripples"]
        self.assertEqual(len(sources), 2)
        self.assertEqual(sources[0], manual)
        self.assertEqual(doc["objects"]["pond"]["ripples"],[manual])

    def test_skip_unsupported_and_outside(self):
        patch = fall(shot())
        for label, change in (("pond",dict(position=[20,0,.7])), ("pond",dict(parent="ball")),
                              ("pond",dict(rotation=[0,1,0])),
                              ("pond",dict(keys=[dict(frame=5,position=[0,0,0])])),
                              ("ball",dict(shape="rock")), ("ball",dict(parent="pond")),
                              ("ball",dict(radii=[.1,.1,.2]))):
            doc = shot()
            doc["objects"][label].update(change)
            with self.subTest(change=change):
                self.assertEqual(ripples.impacts(doc,patch,["ball"]),({"objects":{}},[]))
        self.assertEqual(ripples.impacts(shot(),patch,["other"])[1], [])

    def test_capacity_prefers_earliest_and_respects_velocity_limit(self):
        doc = shot()
        doc["objects"]["other"] = doc["objects"]["ball"]
        doc["objects"]["pond"]["ripples"] = [dict(frame=1,position=[0,0])]*63
        patch = dict(objects=dict(ball=motion([2,1,.5]),other=motion([12,.8,.5])))
        edits,events = ripples.impacts(doc,patch,["ball","other"])
        self.assertEqual(len(edits["objects"]["pond"]["ripples"]),64)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["body"],"other")
        self.assertEqual(events[0]["velocity"],-10.)
