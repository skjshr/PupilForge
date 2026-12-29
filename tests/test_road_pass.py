"""Road inspection uses the city camera but never replaces a lit preview."""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import ROAD_PASSES, metropolis, sensor
from pupilforge.__main__ import parser, run
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import action


class RoadPassTests(unittest.TestCase):
    def setUp(self):
        self.world=Mock(art_hash=b"city")
        self.world.kernel.device="mock"
        self.image=np.arange(24*32*3,dtype="u1").reshape(32,24,3)
        self.world.render.return_value=(self.image,None,None)
        for fixture in (patch.object(metropolis,"Motorway",return_value=self.world),
                        patch.object(sensor,"atmos",side_effect=lambda a,z,c,*,wet:(a,None)),
                        patch.object(sensor,"develop",side_effect=lambda rgb,*args:rgb)):
            fixture.start()
            self.addCleanup(fixture.stop)

    def test_compare_and_replay_lit_cache(self):
        args=dict(frames=[98],crop=[4,6,12,16],values=dict(lens=1.11,road=.72))
        with Engine("native",city="boulevard") as e:
            with patch.object(e,"inputs_for",return_value=(255-self.image,None,None,None)):
                _,lit=e.preview(**args,hold=True)
            meta,pair=action(e,"preview",dict(args,road_pass="mirror",compare=True,hold=True))
            self.world.render.assert_called_once_with(98,1920,road=.72,lens=1.11,road_pass="mirror")
            self.assertFalse(sensor.atmos.call_args.kwargs["wet"])
            self.assertEqual(meta["road_pass"],"mirror")
            self.assertIsNone(meta["baseline_road_pass"])
            np.testing.assert_array_equal(pair,np.vstack([lit,self.image[6:22,4:16]]))
            meta,replay=e.preview(**args,compare=True)
            self.assertEqual(meta["baseline_road_pass"],"mirror")
            np.testing.assert_array_equal(replay,np.vstack([255-lit,lit]))
            self.assertEqual(self.world.render.call_count,1)

    def test_switch_rejects_invalid_pass_before_changing_glass(self):
        gpu=SimpleNamespace(Kernel=Mock())
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="wet") as e:
            for invalid in (dict(road_pass="wake"),dict(road_pass="wake",glass="clear",clay=True),
                            dict(road_pass="wake",glass="clear",clay=0),
                            dict(road_pass="bad",glass="clear"),dict(road_pass=1,glass="clear")):
                with self.assertRaises(ValueError):
                    action(e,"preview",invalid)
                self.assertEqual(e.scene,"city-wet")
            self.world.render.assert_not_called()
            meta,_=action(e,"preview",dict(road_pass="wake",frames=[51],glass="clear"))
            self.assertEqual(meta["scene"],"city-clear")
            self.assertFalse(e.inputs)
            for name in ("optimize","export"):
                with self.assertRaises(ValueError):
                    action(e,name,dict(road_pass="mirror"),"out")

    def test_cli_and_schema(self):
        args=parser().parse_args(["--backend","native","preview","--road-pass","water","--frames","12"])
        with redirect_stdout(io.StringIO()) as output:
            run(vars(args))
        self.assertEqual(json.loads(output.getvalue())["road_pass"],"water")
        request=dict(jsonrpc="2.0",id=1,method="tools/list")
        for backend in ("cpu","native","hip"):
            session=Session(backend,None,"out")
            for tool in response(session,request)["result"]["tools"]:
                props=tool["inputSchema"]["properties"]
                self.assertNotIn("road_pass",props["values"]["properties"])
                if tool["name"]=="preview" and backend!="cpu":
                    self.assertEqual(props["road_pass"]["enum"],list(ROAD_PASSES))
                else:
                    self.assertNotIn("road_pass",props)
        with Engine("cpu") as engine,self.assertRaises(ValueError):
            engine.preview(road_pass="diffuse")
