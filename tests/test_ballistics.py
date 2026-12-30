"""Sparse silhouette fitting checked against independent pinhole ray masks."""
from copy import deepcopy
from types import SimpleNamespace
import unittest

import numpy as np

from pupilforge import ballistics, physics, stage


def compile_shot(doc):
    return stage.Stage(SimpleNamespace(resident=lambda x:x),doc,b"test")


def masks(shot, frames, height=160):
    # Evaluate ray/sphere intersections instead of using the fitter's model.
    w = shot.width(height)
    cam = shot.cameras[0].astype(float)
    y,x = np.indices((height,w))
    rays = (x+.5-w/2)[...,None]*cam[6:9]+(height/2-y-.5)[...,None]*cam[9:12]
    rays += cam[12:15]*height*cam[15]
    rays /= np.linalg.norm(rays,axis=2,keepdims=True)
    result = []
    for frame in frames:
        pose = shot.poses[frame-1,0]
        center = pose[3:6]-cam[3:6]
        radius = shot.document["objects"]["ball"]["radius"]*pose[18]
        axis = rays @ center
        result.append((axis>0.) & (axis*axis>center@center-radius*radius))
    return result


def scene():
    return dict(frames=24,aspect=[16,9],materials={"rubber":{}},
                camera=dict(eye=[1.,-4.,1.7],target=[0.,0.,1.],fov=42.),
                objects={"ball":dict(shape="sphere",radius=.12,position=[.45,.2,1.],
                                     scale=1.25,material="rubber",segments=16)})


def reference(doc,pos,vel,r,e,mu,floor=0.,gravity=9.81,start=1):
    gold = deepcopy(doc)
    gold["objects"]["ball"].update(position=pos,radius=r/gold["objects"]["ball"]["scale"])
    patch,_ = physics.bake(gold,bodies={"ball":dict(velocity=vel,restitution=e,friction=mu)},
                           floor=floor,gravity=[0.,0.,-gravity],start_frame=start)
    return compile_shot(stage.merged(gold,patch))


def similarity(first,second):
    return np.mean([(a&b).sum()/max(1,(a|b).sum()) for a,b in zip(first,second)])

class BallisticsTests(unittest.TestCase):
    def check_fit(self,pos,vel,r,e,mu,floor=0.,gravity=9.81,start=1):
        doc = scene()
        prior = compile_shot(doc)
        original = deepcopy(prior.document)
        gold = reference(doc,pos,vel,r,e,mu,floor,gravity,start)
        train = list(range(1,24,2))+[24]
        held = list(range(2,24,2))
        source,target = masks(prior,train),masks(gold,train)
        options = ballistics.proposals(prior,"ball",train,source,target,0,floor,gravity)
        self.assertEqual(prior.document,original)
        self.assertTrue(1<=len(options)<=4)
        label,patch = options[0]
        self.assertEqual(set(patch),{"objects"})
        self.assertEqual(set(patch["objects"]),{"ball"})
        edit = patch["objects"]["ball"]
        self.assertEqual(len(edit["keys"]),doc["frames"])
        self.assertAlmostEqual(edit["radius"]*edit["scale"],r,delta=.01)
        recovered = compile_shot(stage.merged(doc,patch))
        self.assertGreater(similarity(masks(recovered,held),masks(gold,held)),.94)
        if start>1:
            poses = recovered.poses[:start,0,3:6]
            self.assertTrue(np.all(poses==poses[0]))
        return label

    def test_predictor_and_bake_agree_between_substeps(self):
        pos,vel = [-.6,.2,.625],[2.,.1,-.317]
        radius,e,mu = .14,.86,.013
        doc = dict(frames=48,objects={"ball":dict(shape="sphere",position=pos,radius=radius)})
        body = dict(velocity=vel,restitution=e,friction=mu)
        patch,stats = physics.bake(doc,bodies={"ball":body})
        self.assertGreaterEqual(stats["ccd_hits"],4)
        baked = [k["position"] for k in patch["objects"]["ball"]["keys"]]
        row = np.array([[*pos,*vel,radius,e,mu]])
        predicted = ballistics._flight(row,np.arange(48)/24.,9.81,0.)[0]
        np.testing.assert_allclose(predicted,baked,atol=1.e-9,rtol=0.)

    def test_elongated_mask_preserves_the_minor_radius(self):
        y,x = np.indices((60,80))
        mask = ((x-39)/24)**2+((y-29)/7)**2<=1
        for observation in (mask,mask.T):
            estimate = ballistics._measure(observation)
            self.assertAlmostEqual(estimate[2],7.,delta=.3)

    def test_sliding_impact(self):
        label = self.check_fit([-.6,.2,1.5],[2.3,.25,.35],.14,.65,.015)
        self.assertIn("contacts=1",label)
        self.assertIn("mu=",label)
        self.assertIn("e=",label)

    def test_repeated_bounces(self):
        self.check_fit([-.7,0.,.75],[1.8,.2,-.3],.18,.55,.1)

    def test_raised_floor_and_custom_gravity(self):
        self.check_fit([-.2,.3,2.2],[.12,.2,-.35],.23,.81,.4,.4,10.)

    def test_free_flight_and_delayed_release(self):
        label = self.check_fit([-.85,.1,1.4],[1.,-.35,1.5],.11,.6,.19,None,2.)
        self.assertIn("free flight",label)
        self.check_fit([-.7,0.,2.],[1.7,.4,-.2],.2,.71,.05,start=8)

    def test_skip_unknown_geometry_motion_and_incomplete_masks(self):
        doc = scene()
        frames = [1,5,7,9,13]
        obs = masks(compile_shot(doc),frames)
        def fit(shot,targets):
            return ballistics.proposals(shot,"ball",frames,obs,targets,0,0.,9.81)
        clipped = np.zeros_like(obs[0])
        clipped[:10,:10] = True
        self.assertEqual(fit(compile_shot(doc),[clipped]*5),[])
        self.assertEqual(fit(compile_shot(doc),obs[:2]),[])
        self.assertEqual(fit(compile_shot(doc),obs),[])
        moving = [np.roll(mask,idx*2,axis=0) for idx,mask in enumerate(obs)]
        edits = [
            {"camera":{"keys":[{"frame":2,"eye":[.1,-3.,2.]}]}},
            {"objects":{"ball":{"shape":"box","radius":None,"size":[.3]*3}}},
            {"objects":{"ball":{"keys":[{"frame":3,"scale":1.2}]}}},
        ]
        for edit in edits:
            with self.subTest(edit=edit):
                self.assertEqual(fit(compile_shot(stage.merged(doc,edit)),moving),[])
