"""Check city export sampling without a GPU or native compiler."""
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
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

    def test_segments_keep_scene_time_through_glass_and_sensor(self):
        # Each channel stamps a different pipeline stage, without encoding.
        def trace(n,h,**opts):
            return np.array([[[n,0,0]]],"u1"),None,None
        def glass(n,h,v,data,bake=False):
            data[0][0,0,1]=n
            return data[0],None
        def develop(rgb,lights,n,v):
            rgb=rgb.copy()
            rgb[0,0,2]=n
            return rgb
        self.world.render.side_effect=trace
        with Engine("hip",city="boulevard") as e, patch.object(sensor,"develop",develop), \
                patch.object(e,"_pack_glass",glass),patch.object(e,"_trace_glass",lambda h,data:data):
            for mode,height,samples in (("clear",640,None),("clear",1280,1),("wet",1920,None),("wet",640,5)):
                e.set_glass(mode)
                def render(start,count):
                    stream=io.BytesIO()
                    _stream_frames(e,stream,e.settings({}),count,height,start_frame=start,samples=samples)
                    return stream.getvalue()
                full=render(1,192)
                for start,count in ((169,24),(192,1)):
                    e.inputs.clear()
                    self.world.render.reset_mock()
                    part=render(start,count)
                    self.assertEqual(part,full[3*(start-1):])
                    self.assertEqual(part[-3:],bytes([192,192 if mode=="wet" else 0,192]))
                    self.assertEqual([call.args[0] for call in self.world.render.call_args_list],
                                     list(range(start,193)))

    def test_segment_validation_precedes_glass_switch(self):
        with Engine("hip",city="boulevard-wet") as e:
            args=dict(values={},revision=e._revisions["city-boulevard"],glass="clear")
            invalid=[dict(start_frame=x) for x in (True,None,0,-1,193,"169",169.0)]
            invalid.extend(dict(start_frame=169,frames=x) for x in (True,None,0,-1,25,"24",24.0))
            with patch("pupilforge.tasks.encode") as encoder:
                for bad in invalid+[dict(height=640.0)]:
                    with self.assertRaises(ValueError):
                        action(e,"export",dict(args,**bad),"out")
                    self.assertTrue(e.world.wet)
                encoder.assert_not_called()

    def test_export_only_and_rejection_before_glass_switch(self):
        for city in (True,False):
            for tool in available(True,city=city):
                props=tool["inputSchema"]["properties"]
                self.assertEqual("start_frame" in props,tool["name"]=="export")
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
            self.assertEqual(json.loads(output.getvalue())["start_frame"],1)
            self.world.render.assert_called_once_with(1,640,road=1.,lens=1.,spp=32)

    @unittest.skipUnless(shutil.which("ffmpeg"),"Optional FFmpeg missing")
    def test_cli_segment_defaults_to_remaining_frames(self):
        self.world.render.side_effect=lambda *a,**k:(np.zeros((640,360,3),"u1"),None,None)
        with tempfile.TemporaryDirectory() as folder,redirect_stdout(io.StringIO()) as output:
            args=parser().parse_args(["--backend","native","--city","boulevard","export",
                                      "--output-dir",folder,"--start-frame","191"])
            run(vars(args))
            report=json.loads(output.getvalue())
            self.assertEqual((report["start_frame"],report["frames"]),(191,2))
            self.assertEqual([call.args[0] for call in self.world.render.call_args_list],[191,192])
            self.assertEqual([p.name for p in Path(folder).iterdir()],[report["file"]])
