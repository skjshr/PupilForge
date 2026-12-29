"""Boulevard material changes invalidate lighting, not just the display grade."""
import io
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import BOULEVARD_LOOK, metropolis, search, sensor
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import _stream_frames, action


LOOK=dict(pavement=0,glazing=.8,cabin=2,clearcoat=1.5)


class LookTests(unittest.TestCase):
    def setUp(self):
        self.world=Mock(art_hash=b"city")
        self.image=np.zeros((32,24,3),"u1")
        self.world.render.return_value=(self.image,None,None)
        for fixture in (patch.object(metropolis,"Motorway",return_value=self.world),
                        patch.object(sensor,"atmos",side_effect=lambda rgb,z,c,*,wet:(rgb,(None,rgb,None))),
                        patch.object(sensor,"develop",return_value=self.image)):
            fixture.start()
            self.addCleanup(fixture.stop)

    def test_schema_and_limits(self):
        request=dict(jsonrpc="2.0",id=1,method="tools/list")
        for city in ("boulevard","boulevard-wet","clear","wet"):
            session=Session("hip",None,"out",city=city)
            for tool in response(session,request)["result"]["tools"]:
                props=tool["inputSchema"]["properties"]["values"]["properties"]
                self.assertEqual(set(props).intersection(LOOK),set(LOOK) if city.startswith("boulevard") else set())
        with Engine("native") as e,self.assertRaises(ValueError):
            e.preview([1],values=dict(cabin=1))
        with Engine("native",city="boulevard") as e:
            for k in BOULEVARD_LOOK:
                self.assertEqual(e.settings({})[k],1)
                for bad in (True,-.1,2.1,float("nan"),float("inf")):
                    with self.assertRaises(ValueError):
                        e.preview([1],values={k:bad})
        self.world.render.assert_not_called()

    def test_preview_proof_inspector_and_export(self):
        with Engine("native",city="boulevard") as e:
            for crop in (None,[1,1,8,8]):
                e.preview([1],hold=True,crop=crop)
                meta,_=e.preview([1],values=LOOK,compare=True,crop=crop)
                self.assertEqual(meta["baseline"]["cabin"],1)
                self.assertEqual(meta["values"]["cabin"],2)
                e.preview([1],values=LOOK,crop=crop)
                self.assertEqual(self.world.render.call_count,2)
                self.assertEqual(self.world.render.call_args.kwargs["look"],tuple(LOOK.values()))
                self.world.render.reset_mock()
            e.preview([1],values=LOOK,road_pass="mirror")
            self.world.render.assert_called_once_with(1,640,road=1.,lens=1.,road_pass="mirror",look=tuple(LOOK.values()))
            hip=SimpleNamespace(backend="hip",world=self.world)
            _stream_frames(hip,io.BytesIO(),meta["values"],2,1280)
            self.assertEqual(self.world.render.call_count,3)
            for call in self.world.render.call_args_list:
                self.assertEqual(call.kwargs["look"],tuple(LOOK.values()))

    def test_wet_search_cache_and_replay(self):
        gpu=SimpleNamespace(Kernel=Mock(),Resident=lambda array:array)
        with patch.dict(sys.modules,{"pupilforge.gpu":gpu}), Engine("hip",city="boulevard-wet") as e:
            with self.assertRaises(ValueError):
                action(e,"preview",dict(glass="clear",values=dict(clearcoat=-1)))
            self.assertTrue(e.world.wet)
            e.kernel.run.side_effect=lambda out,*args:out
            with patch.object(e,"hip_args",return_value=()) as trace:
                base=search.Search(e,1.).basis(1)
                self.assertIs(search.Search(e,1.,cabin=1.).basis(1),base)
                self.assertIsNot(search.Search(e,1.,**LOOK).basis(1),base)
                self.assertEqual(trace.call_count,2)
                self.assertEqual(trace.call_args.args[2]["pavement"],0)
            image=np.zeros((640,360,3),"u1")
            with patch.object(search,"Search") as scoring,patch.object(e,"render",return_value=image):
                scoring.return_value.evaluate.side_effect=lambda n,b,s:np.zeros((len(b),4,4))
                for scout,field in ((True,"proposal"),(False,"options")):
                    meta,_=search.optimize(e,values=LOOK,count=64,scout=scout)
                    for k,v in LOOK.items():
                        self.assertEqual(scoring.call_args.kwargs[k],v)
                        self.assertEqual(meta[field][k],v)
