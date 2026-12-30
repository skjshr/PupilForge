"""Exercise motion sheets through the CPU sensor with no device or files."""
import sys
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import metropolis, sensor
from pupilforge.__main__ import parser
from pupilforge.engine import Engine
from pupilforge.tasks import action, available


class MotionTests(unittest.TestCase):
    def setUp(self):
        world=metropolis.Motorway.__new__(metropolis.Motorway)
        world.boulevard=False
        world.radius=metropolis.RADIUS
        world.art_hash=b"motion"
        world.setup=Mock(return_value=([],[],0))
        world.arrays=()
        world.signs=None
        def trace(out,*args,samples):
            self.assertEqual(samples,2)
            out[:]=(.2,.15,.1,35.)
            return out
        world.kernel=Mock(device="mock")
        world.kernel.accumulate.side_effect=trace
        fixture=patch.object(metropolis,"Motorway",return_value=world)
        fixture.start()
        self.addCleanup(fixture.stop)

    def test_defaults_and_comparison(self):
        with Engine("native") as e:
            meta,held=e.preview(quality="motion",hold=True,clay=True)
            self.assertEqual(held.shape,(960,720,3))
            self.assertEqual(meta["grid"],dict(columns=4,rows=3,width=180,height=320))
            self.assertEqual((meta["frames"][0],meta["frames"][-1]),(1,e.max_frame))
            self.assertEqual([c.args[0] for c in e.world.setup.call_args_list],meta["frames"])
            _,pair=e.preview(quality="motion",compare=True,road_pass="mirror")
            self.assertEqual(pair.shape,(1920,720,3))
            np.testing.assert_array_equal(held,pair[:960])
            self.assertGreater(pair[960:].mean(),0)
            self.assertFalse(e.inputs or e._full_proof)

    def test_wet_order_padding_and_limits(self):
        gpu=SimpleNamespace(Kernel=Mock())
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="wet") as e:
            e.kernel.run.side_effect=lambda out,packed,*args:packed[:,:,:3].copy()
            for args in (dict(quality="motion",crop=[1,1,3,3]),dict(quality="motion",frames=[1]*13),
                         dict(frames=[1]*7),dict(quality="full",frames=[1]*7)):
                with self.assertRaises(ValueError):
                    action(e,"preview",dict(args,glass="clear"))
                self.assertTrue(e.world.wet)
            order=[8,3,6,3,1]
            _,sheet=action(e,"preview",dict(quality="motion",frames=order))
            unique=list(dict.fromkeys(order))
            self.assertEqual([c.args[0] for c in e.world.setup.call_args_list],unique)
            self.assertEqual(e.kernel.run.call_count,len(unique))
            self.assertEqual(sheet.shape,(640,540,3))
            self.assertFalse(sheet[320:,360:].any())
            np.testing.assert_array_equal(sheet[:320,180:360],sheet[320:,:180])

    def test_overlapped_sensor_matches_serial_and_preserves_hold(self):
        gpu=SimpleNamespace(Kernel=Mock())
        caller=threading.get_ident()
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="clear") as e:
            def glass(out,packed,*args):
                self.assertEqual(threading.get_ident(),caller)
                return packed[:,:,:3].copy()

            def setup(n):
                self.assertEqual(threading.get_ident(),caller)
                return [],[],0

            e.kernel.run.side_effect=glass
            e.world.setup.side_effect=setup
            for mode,layer in (("clear",None),("clear","mirror"),("wet",None)):
                e.set_glass(mode)
                args=dict(frames=[8,3,8,4,6],quality="motion",road_pass=layer,
                          values=dict(ev=-.13,lens=1.08,density=1.09))
                # Keep the same trace and sensor, bypass only the HIP scheduler.
                with patch.object(e,"backend","native"):
                    _,serial=e.preview(**args)
                e._clear_render_cache()  # Force the overlapped path after the serial control.
                _,batch=e.preview(**args,hold=True)
                np.testing.assert_array_equal(batch,serial)
                with patch.object(sensor,"develop",side_effect=RuntimeError("sensor failure")):
                    with self.assertRaisesRegex(RuntimeError,"sensor failure"):
                        e.preview(frames=[1,2,3],quality="motion",hold=True)
                _,pair=e.preview(**args,compare=True)
                np.testing.assert_array_equal(pair,np.vstack([serial,serial]))
                self.assertFalse(e.inputs or e._full_proof)

    def test_motion_slide_and_regrade_match_fresh_views(self):
        gpu=SimpleNamespace(Kernel=Mock())
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="wet") as e:
            e.kernel.run.side_effect=lambda out,packed,*args:packed[:,:,:3].copy()
            for mode in ("clear","wet"):
                e.set_glass(mode)
                first=dict(quality="motion",frames=list(range(1,13)))
                next_view=dict(first,frames=list(range(2,14)))
                _,held=e.preview(**first,hold=True)
                e.world.setup.reset_mock()
                _,pair=e.preview(**first,values=dict(ev=-.3,density=1.15),compare=True)
                e.world.setup.assert_not_called()
                np.testing.assert_array_equal(held,pair[:960])
                _,slide=e.preview(**next_view)
                self.assertEqual([c.args[0] for c in e.world.setup.call_args_list],[13])
                self.assertEqual(set(e._motion_proof),set(next_view["frames"]))
                e._clear_render_cache()
                _,fresh=e.preview(**next_view)
                np.testing.assert_array_equal(slide,fresh)
                e._clear_render_cache()
                _,graded=e.preview(**first,values=dict(ev=-.3,density=1.15))
                np.testing.assert_array_equal(pair[960:],graded)
                e.world.setup.reset_mock()
                e.preview(**first,values=dict(film=.8) if mode=="wet" else dict(road=.7))
                self.assertEqual(e.world.setup.call_count,12)

    def test_city_only(self):
        args=parser().parse_args(["--city","boulevard","preview","--quality","motion"])
        self.assertEqual(args.quality,"motion")
        for city in (True,False):
            props=available(False,city=city)[0]["inputSchema"]["properties"]
            self.assertEqual("motion" in props["quality"]["enum"],city)
            self.assertEqual(props["frames"]["maxItems"],12 if city else 6)
        with Engine("cpu") as e,self.assertRaises(ValueError):
            e.preview(quality="motion")
