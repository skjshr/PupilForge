"""The native city never falls back to a photo, even without an accelerator."""
import hashlib
import os
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge import BOULEVARD_FRAMES, BOULEVARD_INTRO, CITY_FRAMES
from pupilforge import cabin, city, commuter, estate, highway, railway, sedan, taxi, truck, van
from pupilforge.engine import Engine, controls
from pupilforge.geometry import Mesh
from pupilforge.metropolis import RADIUS, curve, ego, shot_time, stop_distance, wrap_deck
from pupilforge.tasks import _stream_frames, available


class CityTests(unittest.TestCase):
    def test_bright_corner_supplies_the_nearby_panel_light(self):
        from pupilforge.metropolis import screen_emitters, light_boxes
        atlas=np.zeros((12,512,512),'f')
        atlas[0,:128,:128]=4.
        mesh=Mesh()
        mesh.panel((0.,10.,8.),(8.,10.,8.),(8.,10.,0.),(0.,10.,0.),
                   mesh.mat((1.,1.,1.),kind=34))
        lamps=np.array(list(light_boxes(mesh,screen_emitters(atlas))))
        np.testing.assert_allclose(lamps[0,:6],[1.,10.,7.,64*.193,0.,0.])
        np.testing.assert_allclose(lamps[-1,:6],[6.,10.,2.,0.,0.,0.])


    def test_steering_assembly_fits_ray_bounds(self):
        # Include the entire cuff in the broad-phase test used for cabin
        # reflections. Rotation around the hub preserves this radius.
        m=Mesh()
        cabin.steering(m)
        self.assertLess(np.linalg.norm(m.points,axis=2).max(),.65)

    def test_fingers_move_inside_shared_bounds_and_can_rewind(self):
        from pupilforge.metropolis import grip_pressure
        m,braced=Mesh(),Mesh()
        cabin.steering(m)
        cabin.steering(braced,braced=True)
        (tree,faces,_),pose=m.pack_motion(braced)
        self.assertLess(np.linalg.norm(braced.points,axis=2).max(),.65)
        rest=faces.copy()
        split=int(tree[0,0])
        leaves=tree[split:]
        self.assertTrue(np.all(tree[1:split,7]==0))
        self.assertTrue(np.all(leaves[:,7]>0))
        lo=np.repeat(leaves[:,:3],leaves[:,7].astype(int),axis=0)
        hi=np.repeat(leaves[:,3:6],leaves[:,7].astype(int),axis=0)
        for n in (192,145,177,1):
            pose.apply(faces,0,grip_pressure(shot_time(n,True)))
            for p in (faces[:,:3],faces[:,:3]+faces[:,3:6],faces[:,:3]+faces[:,6:9]):
                self.assertTrue(np.all((lo<=p)&(p<=hi)))
            if n==192:
                self.assertGreater(np.max(np.abs(faces[:,:3]-rest[:,:3])),.01)
        np.testing.assert_array_equal(faces,rest)

    def test_indoor_actions_stop_on_the_counter_and_rewind(self):
        from pupilforge import arc_staff
        from pupilforge.boulevard import RADIUS as radius
        from pupilforge.metropolis import _pack_staff
        for room,top in [('service',9.729),('bookshop',7.826)]:
            (_,faces,_),poses=_pack_staff(room,radius)
            rest=faces.copy()
            poses.apply(faces,0,arc_staff.phase(192,room))
            # The lacquer tray is rigid and comes to rest on the top
            # of the corresponding ledge, without looping back.
            on_top=(abs(faces[:,2]-top)<.001) & (abs(faces[:,11])>.999)
            self.assertTrue(np.any(np.linalg.norm(faces[on_top,3:6],axis=1)>.25))
            self.assertGreater(np.max(np.abs(faces[:,:3]-rest[:,:3])),1.)
            poses.apply(faces,0,arc_staff.phase(1,room))
            np.testing.assert_array_equal(faces,rest)

    def test_walking_pair_rewinds_and_keeps_feet_on_the_pavement(self):
        from pupilforge.arc_right import couple
        from pupilforge.boulevard import RADIUS as radius
        from pupilforge.metropolis import pedestrians
        poses=[Mesh() for _ in range(4)]
        for phase,m in enumerate(poses):
            couple(m,phase)
        (_,faces,_),cycle=poses[0].pack_motion(*poses[1:])
        rest=faces.copy()
        # Start mid-step on both sides of the loop, as a seek can cross t=0.
        cycle.apply(faces,0,-.5)
        prev=faces.copy()
        cycle.apply(faces,0,1.5)
        self.assertGreater(np.max(np.abs(prev[:,:3]-faces[:,:3])),.08)
        cycle.apply(faces,0,3.5)
        np.testing.assert_array_equal(faces,prev)
        cycle.apply(faces,0,4.)
        np.testing.assert_array_equal(faces,rest)
        # A stance foot stays in the same place while the body advances.
        # Freeze the observation frame. Check the soles on both walkers
        # through all four transitions, including the wrap to the first pose.
        def feet(t):
            cycle.apply(faces,0,t/.30)
            x,y,z,yaw,_,_=pedestrians(t,0,radius)
            p=faces[:,:3]
            self.assertGreaterEqual(p[:,2].min(),-1.e-5)
            on_ground=p[:,2]<.0001
            self.assertTrue(on_ground.any())
            c,s=np.cos(yaw),np.sin(yaw)
            return on_ground,p[:,:2]@np.array([[c,s],[-s,c]])+[x,y]

        contact,xy=feet(0.)
        for t in (.3,.6,.9,1.2):
            other,after=feet(t)
            same=contact&other
            self.assertTrue(any(same&(faces[:,0]>0)))
            self.assertTrue(any(same&(faces[:,0]<0)))
            self.assertLess(np.linalg.norm(xy[same]-after[same],axis=1).max(),.003)
            contact,xy=other,after

    def test_exposure_follows_the_camera_on_the_bend(self):
        from pupilforge.boulevard import RADIUS as radius
        from pupilforge.metropolis import camera, shutter_motion
        for n in (1, 13, 24, 39, 63, 123, 166, 192):
            distance, velocity = ego(shot_time(n, True))

            def basis(frame):
                # The camera is expressed in the road tangent at each frame.
                # Move both observations into the tangent frame at n.
                angle = (ego(shot_time(frame, True))[0] - distance) / radius
                c, s = np.cos(angle), np.sin(angle)
                axes = camera(frame, 1920, True)[6:15].reshape(3, 3)
                return axes @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

            motion = shutter_motion(n, 1920, velocity, radius)
            rate = (basis(n + .01) - basis(n - .01)) * 1200
            np.testing.assert_allclose(np.cross(motion[:3], basis(n)), rate, atol=.0002)

    def test_glare_stops_at_an_oblique_windscreen(self):
        from pupilforge.metropolis import camera
        from pupilforge.sensor import _wipe_glare

        cam = camera(64, 640, True)
        h, w = 128, 72
        eye = cam[3:6]
        right, up, look = cam[6:15].reshape(3, 3)
        y, x = np.mgrid[:h, :w]
        rays = (look * cam[15] / 5 + (x + .5 - w/2)[..., None] * right
                - (y + .5 - h/2)[..., None] * up)
        rays /= np.linalg.norm(rays, axis=2, keepdims=True)
        normal = np.array([0, .847, .531])
        base = np.array([0, 1.116283, .734929])
        distance = ((base - eye) @ normal) / (rays @ normal)
        depth = np.repeat(np.repeat(distance, 5, axis=0), 5, axis=1).astype('f')
        source = np.ones((h, w, 3), 'f')
        self.assertFalse(_wipe_glare(source, depth, cam).any())
        self.assertGreater(_wipe_glare(source, depth + 8, cam).max(), 0.)

    def test_boulevard_traffic(self):
        from pupilforge import boulevard as arc
        # A changing lateral offset must not make the wheels slide along the
        # outer lane. Confirm travel against the curved path, in metres.
        poses=[]
        for frame in range(1,BOULEVARD_FRAMES+1):
            t=shot_time(frame,boulevard=True)
            _,_,lane,s,_,_,travel,speed,_,braking=next(arc.traffic(t))
            poses.append((*curve(lane,s,arc.RADIUS),travel,speed,s-ego(t)[0],braking))
        poses=np.array(poses)
        steps=np.diff(poses,axis=0)
        np.testing.assert_allclose(np.linalg.norm(steps[:,:2],axis=1),steps[:,2],atol=.0006)
        self.assertLess(poses[0,4],0.)
        self.assertGreater(poses[:,4].max(),10.)
        self.assertTrue(2.4<poses[-1,4]<3.)
        self.assertGreater(poses[-1,5],.99)
        self.assertAlmostEqual(shot_time(1,boulevard=True),shot_time(1)-2.)
        self.assertEqual(shot_time(BOULEVARD_FRAMES,boulevard=True),shot_time(CITY_FRAMES))
        self.assertGreater(arc.indicator(shot_time(50+BOULEVARD_INTRO,boulevard=True)),.95)
        self.assertEqual(arc.indicator(shot_time(BOULEVARD_FRAMES,boulevard=True)),0.)

    def test_rear_track_follows_the_moving_axle(self):
        from pupilforge import boulevard as arc
        mesh=Mesh()
        sedan.build(mesh,merging=True)
        axle=min(x for x,_ in mesh.rotors)
        for frame in (1,49,98,119,136,175,BOULEVARD_FRAMES):
            t=shot_time(frame,boulevard=True)
            row=arc.rear_track(t,axle)
            self.assertEqual(len(row),27)
            self.assertEqual(row[2],0.)
            self.assertTrue(np.all(np.diff(row[2::2])>0))
            for j,(x,age) in enumerate(zip(row[1::2],row[2::2])):
                _,_,lane,s,_,cross,_,speed,*_=next(arc.traffic(t-age))
                heading=(s+2.27)/arc.RADIUS+np.arcsin(cross/speed)
                actual=curve(x,row[0]-2*j,arc.RADIUS)
                axle_pose=curve(lane,s,arc.RADIUS)+axle*np.array([np.sin(heading),np.cos(heading)])
                np.testing.assert_allclose(actual,axle_pose,atol=.004)

    def test_illuminated_displays(self):
        from pupilforge.marquees import atlas
        screens=atlas()
        self.assertEqual(screens.shape,(12,512,512))
        self.assertEqual(screens.dtype,np.float32)
        self.assertTrue(np.isfinite(screens).all())
        for face in screens.reshape(4,3,512,512):
            self.assertGreater(face.max(),1.)
            self.assertGreater(np.ptp(face.mean(axis=0)),.25)

    def test_model_acceleration(self):
        vehicles=(sedan,taxi,truck,van,estate)
        for model in (cabin,city,highway,commuter,railway,*vehicles):
            with self.subTest(model=model.__name__):
                m=Mesh()
                model.build(m)
                if model in vehicles:
                    # Stage.intersect skips the body and both axles together.
                    # Reserve 10 cm for pitch and 6 cm for suspension travel.
                    centre=np.array([0.,3.,1.42])
                    self.assertEqual(len(m.rotors),2)
                    body=np.linalg.norm(m.points-centre,axis=-1).max()
                    self.assertLess(body+.10,4.4)
                    for (axle,radius),rotor in m.rotors.items():
                        # A sphere about the axle is invariant under wheel spin.
                        wheel=np.linalg.norm(rotor.points,axis=-1).max()
                        self.assertLess(wheel,1.25)
                        offset=np.linalg.norm(centre-[0.,axle,radius])
                        self.assertLess(offset+wheel+.06,4.4)
                for part in (m,*m.rotors.values()):
                    nodes,faces,materials=part.pack()
                    self.assertEqual(nodes[:,7].sum(),len(faces))
                    self.assertGreater(len(faces),0)
                    self.assertTrue(np.all(faces[:,18]<len(materials)))
                    bounds=nodes[1]
                    for v in (faces[:,:3],faces[:,:3]+faces[:,3:6],faces[:,:3]+faces[:,6:9]):
                        self.assertTrue(np.all((bounds[:3]<=v)&(v<=bounds[3:6])))

    def test_braking_velocity_is_derivative_of_travel(self):
        ramp=.25
        for motion,times in ((lambda t: stop_distance(t,4.,ramp),(0.,ramp,.5)),
                             (ego,np.linspace(shot_time(1),shot_time(CITY_FRAMES),CITY_FRAMES))):
            for t in times:
                step=1.e-5
                speed=(motion(t+step)[0]-motion(t-step)[0])/(2*step)
                self.assertAlmostEqual(speed,motion(t)[1],places=6)
        self.assertGreater(ego(0.)[1],ego(3.)[1])

    def test_curved_deck_tracks_moving_lane(self):
        mesh=Mesh()
        corners=[(-3.,0.,.1),(-3.,65.,.2),(3.,120.,.3)]
        mesh.tri(*corners,0,normals=[(1.,0.,0.)]*3)
        wrap_deck(mesh)
        for (x,s,z),point,normal in zip(corners,mesh.points[0],mesh.normals[0]):
            np.testing.assert_allclose(point,(*curve(x,s),z),atol=1.e-9)
            # An inward side normal must still point at the bend's centre.
            np.testing.assert_allclose(point+(RADIUS-x)*normal,(RADIUS,0,z),atol=1.e-9)

    def test_no_implicit_plate(self):
        with patch("pupilforge.scene.plate",side_effect=AssertionError("Unexpected plate read")):
            with self.assertRaisesRegex(ValueError,"HIP"):
                Engine("cpu",city="wet")
        tools=available(True,CITY_FRAMES)
        self.assertEqual(tools[-1]["inputSchema"]["properties"]["frames"]["maximum"],144)

    def test_wet_pipeline_order_and_errors(self):
        from io import BytesIO
        from threading import get_ident
        from types import SimpleNamespace
        driver=get_ident()
        def trace(n,h,**kw):
            self.assertEqual(get_ident(),driver)
            return n,0,0
        def glass(h,args):
            self.assertEqual(get_ident(),driver)
            return args[0],args[2]
        def develop(rgb,lights,n,values):
            self.assertEqual((rgb,lights),(n,n+10))
            return np.array([n],dtype='uint8')
        e=SimpleNamespace(backend="hip",world=SimpleNamespace(wet=True,render=trace),
                          _pack_glass=lambda n,h,v,data:data,_trace_glass=glass)
        with patch("pupilforge.sensor.atmos",side_effect=lambda n,*a,**k:(n,n+10)), \
                patch("pupilforge.sensor.develop",side_effect=develop):
            out=BytesIO()
            _stream_frames(e,out,{"road":1.},5,1280)
            self.assertEqual(out.getvalue(),bytes(range(1,6)))
            class BrokenPipe:
                def write(self,data):
                    raise BrokenPipeError("test sink stopped")
            with self.assertRaisesRegex(BrokenPipeError,"test sink stopped"):
                _stream_frames(e,BrokenPipe(),{"road":1.},5,1280)

    @unittest.skipUnless(os.getenv("PUPILFORGE_TEST_HIP")=="1","Requires RX 9070 XT and Windows ROCm")
    def test_plate_free_hip(self):
        with patch("pupilforge.scene.plate",side_effect=AssertionError("Unexpected plate read")), \
                patch("pupilforge.scene.environment",side_effect=AssertionError("Unexpected screen-space track")):
            for mode in ("clear","wet","boulevard","boulevard-wet"):
                e=Engine("hip",city=mode)
                self.assertIsNone(e.source)
                a,b=(e.render(n,{}) for n in (9,e.max_frame))
                self.assertEqual(a.shape,(640,360,3))
                self.assertGreater(np.abs(a.astype(float)-b).mean(),5)
                self.assertGreater(a.std(),10)
                if mode=="boulevard":
                    # Both headlamps must be visible in the reflected view.
                    # Check scene radiance before bloom, grading and lens distortion.
                    rgb,_,cam=e.world.render(24,640,spp=8,lens=1.159)
                    center=np.array([.817,.531,1.018])-cam[3:6]
                    scale=cam[15]/np.dot(cam[12:15],center)
                    u=int(cam[0]/2+scale*np.dot(cam[6:9],center))
                    v=int(cam[1]/2-scale*np.dot(cam[9:12],center))
                    self.assertLess(abs(u-180),44)
                    self.assertLess(abs(v-320),70)
                    patch_rgb=rgb[v-20:v+22,u-40:u+40]
                    self.assertGreater(patch_rgb[:,:39,2].max(),2.)
                    self.assertGreater(patch_rgb[:,41:,2].max(),2.)
                    # Confirm that a local edit cannot alter any off-road
                    # sample. Include the convex side mirror and mixed edges.
                    for n in (24,98,185):
                        with e.world.kernel.road_preview():
                            e.world.render(n,640,spp=5)
                        for probe in (None,'mirror'):
                            opts=dict(spp=5,road=.71,look=(1.4,1.,1.,1.),road_pass=probe)
                            full=e.world.render(n,640,**opts)
                            with e.world.kernel.road_preview():
                                replay=e.world.render(n,640,**opts)
                            for expected,actual in zip(full,replay):
                                np.testing.assert_array_equal(expected,actual)
                    # Two glass modes share traffic but have separate revisions.
                    versions=e._revisions.copy()
                    _,stock=e.preview([157],hold=True)
                    def roof_box(m):
                        taxi.build(m)
                        m.box((0,1.2,1.87),(1.1,1.2,.25),m.mat((.7,.3,.1)))
                    self.assertTrue(e.replace_vehicle('taxi',roof_box))
                    self.assertFalse(e.world.kernel._road_frames)
                    self.assertTrue(all(e._revisions[k]!=version for k,version in versions.items()))
                    with self.assertRaises(ValueError):
                        e.set_glass('wet',revision=versions['city-boulevard-wet'])
                    self.assertFalse(e.reload_shader())
                    info,pair=e.preview([157],compare=True)
                    self.assertEqual(info['baseline_revision'],versions['city-boulevard'])
                    self.assertFalse(np.array_equal(*np.vsplit(pair,2)))
                    self.assertTrue(e.replace_vehicle('taxi',taxi.build))
                    self.assertEqual(e._revisions,versions)
                    np.testing.assert_array_equal(e.preview([157])[1],stock)
                    e.world.kernel.clear_road_previews()
                # Check the final, ordered pixel stream without writing frames.
                settings=controls({"road":.76,"ev":.06,"density":1.14})
                if mode.startswith("boulevard"):
                    # Isolate steering at one instant. The hand and rim
                    # change depth in the near field with either windshield.
                    # The skyline and traffic are independent of this pose.
                    _,grip,_=e.world.render(177,640,spp=2,lens=1.098)
                    with patch("pupilforge.metropolis.steering_angle",return_value=.17):
                        _,turned,_=e.world.render(177,640,spp=2,lens=1.098)
                    np.testing.assert_array_equal(grip[:320],turned[:320])
                    self.assertGreater(np.count_nonzero(np.abs(grip[480:]-turned[480:])>.008),80)
                    from pupilforge.search import _city_pair
                    fixed=dict(road=.76,lens=1.098,pavement=.92,glazing=1.33,cabin=.75,clearcoat=1.19)
                    settings=e.settings({**settings,**fixed})
                    candidate=dict(settings,ev=.28,density=.89,film=.73,reflection=.81,sparkle=1.2)
                    with patch.object(e.world,"render",wraps=e.world.render) as trace:
                        pair=_city_pair(e,185,settings,candidate,fixed)
                    self.assertEqual(trace.call_count,1)
                    self.assertFalse(np.array_equal(*pair))
                    for frame,values in zip(pair,(settings,candidate)):
                        np.testing.assert_array_equal(frame,e.render(185,values,1920))
                serial=hashlib.sha256()
                parallel=hashlib.sha256()
                for n in (1,2,3):
                    serial.update(e.render(n,settings,1280))
                class Sink:
                    write=staticmethod(parallel.update)
                _stream_frames(e,Sink(),settings,3,1280)
                self.assertEqual(parallel.digest(),serial.digest())
                with self.assertRaises(ValueError):
                    e.render(e.max_frame+1,{})
                e.close()
