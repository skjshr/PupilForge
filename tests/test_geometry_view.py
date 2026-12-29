"""City geometry inspection without loading a GPU driver or a native library."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import numpy as np

from pupilforge.__main__ import parser, run
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import action


class GeometryViewTests(unittest.TestCase):
    def test_city_preview_only(self):
        request=dict(jsonrpc="2.0",id=1,method="tools/list")
        for backend,city in (("cpu",None),("native","clear"),("hip","wet")):
            session=Session(backend,None,"out",city=city)
            for tool in response(session,request)["result"]["tools"]:
                self.assertEqual("clay" in tool["inputSchema"]["properties"],
                                 city is not None and tool["name"]=="preview")
        with Engine("cpu") as engine, self.assertRaises(ValueError):
            engine.preview(clay=True)

    @patch("pupilforge.metropolis.Motorway")
    def test_compare_crop_in_both_directions(self,world):
        world.return_value.art_hash=b"test"
        clay=np.arange(32*24*3,dtype="u1").reshape(32,24,3)
        world.return_value.clay_image.return_value=clay
        args=dict(frames=[137],values=dict(lens=1.12),crop=[4,7,12,18])
        with (Engine("native") as e,
              patch.object(e,"inputs_for",return_value=(clay,None,None,None)),
              patch("pupilforge.sensor.develop",return_value=255-clay)):
            with self.assertRaises(ValueError):
                e.preview(clay=1)
            info,held=action(e,"preview",dict(args,clay=True,hold=True))
            world.return_value.clay_image.assert_called_once_with(137,1920,lens=1.12)
            self.assertEqual(info["quality"],"full")
            held.fill(0)
            info["values"]["lens"]=1.
            meta,pair=action(e,"preview",dict(args,compare=True,hold=True))
            self.assertTrue(meta["baseline_clay"])
            self.assertFalse(meta["clay"])
            self.assertEqual(meta["baseline"]["lens"],1.12)
            crop=clay[7:25,4:16]
            np.testing.assert_array_equal(pair,np.vstack([crop,255-crop]))
            meta,pair=action(e,"preview",dict(args,compare=True,clay=True))
            self.assertFalse(meta["baseline_clay"])
            self.assertTrue(meta["clay"])
            np.testing.assert_array_equal(pair,np.vstack([255-crop,crop]))

    @patch("pupilforge.metropolis.Motorway")
    def test_cli_clay(self,world):
        world.return_value.art_hash=b"test"
        world.return_value.kernel.device="CPU"
        world.return_value.clay_image.return_value=np.zeros((640,360,3),"u1")
        args=parser().parse_args(["--backend","native","preview","--clay","--frames","51",
                                  "--values",'{"lens":0.92}'])
        with redirect_stdout(io.StringIO()) as output:
            run(vars(args))
        self.assertTrue(json.loads(output.getvalue())["clay"])
        world.return_value.clay_image.assert_called_once_with(51,640,lens=.92)
