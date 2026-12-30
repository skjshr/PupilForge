"""Exercise both street modes without loading a native library or GPU driver."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import BOULEVARD_FRAMES
from pupilforge.__main__ import parser
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import action


class BoulevardTests(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("PUPILFORGE_NATIVE"),"Needs a matching local city library")
    def test_real_cpu_rain(self):
        # Load through the same CPU library as the CLI, with no GPU fallback.
        with patch.dict(sys.modules,{"pupilforge.gpu":None}), Engine("native",city="boulevard-wet") as e:
            rain,wet=action(e,"preview",dict(frames=[98],hold=True))
            basis=e.basis(98,1.)
            self.assertEqual(basis.shape,(640,360,19))
            self.assertTrue(np.isfinite(basis).all())
            self.assertGreater(float(basis[:,:,6:9].max()),0.)
            clear,pair=action(e,"preview",dict(frames=[98],glass="clear",compare=True))
            self.assertNotEqual(clear["revision"],rain["revision"])
            np.testing.assert_array_equal(pair[:640],wet)
            self.assertGreater(np.abs(pair[640:].astype(float)-wet).mean(),.5)
            # An omitted glass setting should restore the original wet session.
            again,second=action(e,"preview",dict(frames=[98]))
            self.assertEqual(again["revision"],rain["revision"])
            np.testing.assert_array_equal(second,wet)

    def test_selection_and_guards(self):
        for mode,backend in (("boulevard","native"),("boulevard-wet","native"),("boulevard-wet","hip")):
            opts=parser().parse_args(["--backend",backend,"--city",mode,"serve"])
            session=Session(opts.backend,opts.plate,"out",city=opts.city)
            self.assertEqual(session.config[3],mode)
            request=dict(jsonrpc="2.0",id=1,method="tools/list")
            tools=response(session,request)["result"]["tools"]
            specs={t["name"]:t["inputSchema"]["properties"] for t in tools}
            props=specs["preview"]
            self.assertEqual(props["frames"]["items"]["maximum"],192)
            self.assertEqual(specs["export"]["frames"]["maximum"],192)
            self.assertEqual(specs["export"]["start_frame"]["maximum"],192)
            self.assertIn("lens",props["values"]["properties"])
            self.assertIn("clay",props)
            with self.assertRaises(ValueError):
                Engine(backend,"street.mp4",mode)
        with self.assertRaises(ValueError):
            Engine("native",plate="procedural")
        with self.assertRaises(ValueError):
            Engine("cpu",city="boulevard")

    @patch("pupilforge.metropolis.Motorway")
    def test_native_clear_and_replay(self,motorway):
        motorway.return_value.art_hash=b"demo"
        with Engine("native") as original:
            motorway.assert_called_once_with(native=True)
            revision=original.revision
        with Engine("native",city="boulevard") as e:
            motorway.assert_called_with(native=True,boulevard=True)
            self.assertFalse(e.world.wet)
            self.assertEqual(e.scene,"city-boulevard")
            with self.assertRaises(ValueError):
                action(e,"preview",dict(revision=revision))
            rgb=np.full((64,36,3),.15,"f")
            e.world.clay_image.return_value=np.zeros_like(rgb,dtype="u1")
            with self.assertRaises(ValueError):
                e.preview([BOULEVARD_FRAMES+1],clay=True)
            args=dict(frames=[BOULEVARD_FRAMES],crop=[2,4,19,21],values=dict(lens=1.11))
            action(e,"preview",dict(args,clay=True,hold=True))
            e.world.clay_image.assert_called_once_with(BOULEVARD_FRAMES,1920,lens=1.11)
            with patch.object(e,"inputs_for",return_value=(rgb,None,(None,rgb,None),None)) as trace:
                meta,pair=action(e,"preview",dict(args,compare=True))
                self.assertTrue(meta["baseline_clay"])
                self.assertEqual(pair.shape,(42,19,3))
                self.assertGreater(pair[21:].mean(),pair[:21].mean())
                e.preview([BOULEVARD_FRAMES],quality="full",values=dict(lens=1.11,ev=-1))
                trace.assert_called_once_with(BOULEVARD_FRAMES,1920,1.,1.11)

    @patch("pupilforge.metropolis.Motorway")
    def test_wet_windshield(self,motorway):
        motorway.return_value.art_hash=b"demo"
        gpu=SimpleNamespace(Kernel=Mock())
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="boulevard-wet") as e:
            motorway.assert_called_once_with(native=False,boulevard=True)
            self.assertTrue(e.world.wet)
            self.assertFalse(e.clear_city)
            self.assertEqual(e.scene,"city-boulevard-wet")
            with self.assertRaises(ValueError):
                e.render(BOULEVARD_FRAMES+1,{})
            rgb=np.zeros((640,360,3),"f")
            pool=np.zeros((3,*rgb.shape),"f")
            from pupilforge.boulevard import RADIUS
            layers=rgb,rgb[:,:,0],pool,np.r_[np.zeros(18,dtype="f"),np.float32(RADIUS)]
            with patch.object(e,"inputs_for",return_value=layers) as trace:
                e.kernel.run.return_value=rgb
                e.render(BOULEVARD_FRAMES,dict(lens=.92))
                trace.assert_called_once_with(BOULEVARD_FRAMES,640,1.,.92)
                params=e.kernel.run.call_args.args[2]
                self.assertEqual(params[18],-2)
                np.testing.assert_array_equal(params[25:],e.lut)
