"""Check city export sampling without a GPU or native compiler."""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pupilforge import metropolis, sensor
from pupilforge.__main__ import parser, run
from pupilforge.engine import Engine
from pupilforge.tasks import _stream_frames, action, available, encode


class ExportSamplesTests(unittest.TestCase):
    def setUp(self):
        self.world=Mock(art_hash=b"city")
        self.world.kernel.device="mock"
        def trace(n,h,**opts):
            return np.full((1,1,3),opts.get("spp",5),"u1"),None,None
        self.world.render.side_effect=trace
        for fixture in (patch.object(metropolis,"Motorway",return_value=self.world),
                        patch.object(sensor,"atmos",side_effect=lambda rgb,z,c,*,wet:(rgb,None)),
                        patch.object(sensor,"develop",side_effect=lambda rgb,*args:rgb),
                        patch.dict(sys.modules,{"pupilforge.gpu":SimpleNamespace(Kernel=Mock())})):
            fixture.start()
            self.addCleanup(fixture.stop)

    def test_single_frame_bypasses_and_preserves_preview_cache(self):
        with Engine("native",city="boulevard") as e:
            values=e.settings(dict(glazing=1.09))
            original=e.render(1,values)
            stream=io.BytesIO()
            _stream_frames(e,stream,values,1,640,samples=32)
            _stream_frames(e,stream,values,1,640)
            self.assertEqual(stream.getvalue(),bytes([32]*3)+original.tobytes())
            self.assertEqual(self.world.render.call_count,2)
            self.assertEqual(self.world.render.call_args.kwargs,
                             dict(road=1.,lens=1.,look=(1.,1.09,1.,1.),spp=32))

    def test_hip_stream_preserves_wet_pass_and_boundaries(self):
        with Engine("hip",city="wet") as e:
            with patch.object(e,"_pack_glass",side_effect=lambda n,h,v,data:data), \
                    patch.object(e,"_trace_glass",side_effect=lambda h,data:(data[0]+1,None)) as glass:
                for mode,samples in (("wet",128),("clear",1)):
                    e.set_glass(mode)
                    stream=io.BytesIO()
                    _stream_frames(e,stream,e.settings({}),2,1920,samples=samples)
                    self.assertEqual(stream.getvalue(),bytes([samples+int(e.world.wet)])*6)
                self.assertEqual(glass.call_count,2)

    def test_export_only_and_rejection_before_glass_switch(self):
        for city in (True,False):
            for tool in available(True,city=city):
                props=tool["inputSchema"]["properties"]
                self.assertEqual("samples" in props,city and tool["name"]=="export")
                self.assertNotIn("samples",props["values"]["properties"])
        with Engine("hip",city="boulevard-wet") as e:
            args=dict(values={},revision=e._revisions["city-boulevard"],glass="clear")
            for bad in (True,None,0,129,"32",1.5):
                with self.assertRaises(ValueError):
                    action(e,"export",dict(args,samples=bad),"out")
                self.assertTrue(e.world.wet)
            for name in ("preview","optimize"):
                with self.assertRaises(ValueError):
                    action(e,name,dict(samples=32))
        with Engine("cpu") as e,self.assertRaises(ValueError):
            encode(e,"out",{},samples=32)
        self.world.render.assert_not_called()

    @unittest.skipUnless(shutil.which("ffmpeg"),"Optional FFmpeg missing")
    def test_cli_export_records_override(self):
        self.world.render.side_effect=lambda *a,**k:(np.zeros((640,360,3),"u1"),None,None)
        with tempfile.TemporaryDirectory() as folder,redirect_stdout(io.StringIO()) as output:
            args=parser().parse_args(["--backend","native","export","--output-dir",folder,
                                      "--samples","32","--frames","1"])
            run(vars(args))
            self.assertEqual(json.loads(output.getvalue())["samples"],32)
            self.world.render.assert_called_once_with(1,640,road=1.,lens=1.,spp=32)
