import base64
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2 as cv
import numpy as np

from pupilforge import BOULEVARD_FRAMES, CITY_FRAMES
from pupilforge.engine import Engine
from pupilforge.server import Session, response
from pupilforge.tasks import action, available


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from pupilforge.engine import HERE
        cls.e=Engine("cpu",HERE/"ljubljana.mp4")

    def test_proof_and_replay(self):
        engine=self.e
        args=dict(frames=[1,13],hold=True)
        info,baseline=action(engine,"preview",args)
        self.assertEqual(baseline.shape,(640,720,3))
        self.assertGreater(baseline.std(),15)
        self.assertGreater(cv.absdiff(*np.hsplit(baseline,2)).mean(),1)
        _,comparison=action(engine,"preview",dict(frames=[1,13],compare=True,values=dict(ev=-1)))
        np.testing.assert_array_equal(baseline,comparison[:640])
        self.assertGreater(baseline.mean(),comparison[640:].mean())
        self.assertEqual(info["scene"],"ljubljana")

    def test_bounds(self):
        for args in [dict(frames=[0]),dict(frames=[True]),dict(crop=[0,0,1081,4]),
                     dict(values=dict(ev=float("nan"))),dict(values=dict(road=4)),dict(values=dict(lens=1.1)),
                     dict(revision="stale"),dict(path="../x"),dict(values={"code":1})]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                action(self.e,"preview",args)
        with self.assertRaises(ValueError):
            action(self.e,"export",{})
        with self.assertRaises(ValueError):
            action(self.e,"export",dict(values={},revision=self.e.revision,path="../x"),"out")
        self.assertEqual({item["name"] for item in available(False)},{"preview","review","optimize"})

    def test_control_precision(self):
        from pupilforge.search import KEYS, controls
        seed=np.ones(len(KEYS))
        seed[KEYS.index("ev")]=-.12345678
        self.assertEqual(controls(seed,1.)["ev"],-.12345678)

    def test_wet_proof_group_reuses_light_until_the_rain_changes(self):
        with Engine("cpu") as e:
            e.scene="city-boulevard-wet"

            def layers(n,h,v):
                rgb=np.full((64,36,3),.07*n,"f")
                return rgb,np.stack([rgb,rgb*.12,rgb])

            with patch.object(e,"hip_linear",side_effect=layers) as trace:
                _,first=e.preview([1,2,3],crop=[4,7,11,13],hold=True)
                _,pair=e.preview([1,2,3],values=dict(ev=.5),crop=[4,7,11,13],compare=True)
                self.assertEqual(trace.call_count,3)
                np.testing.assert_array_equal(first,pair[:13])
                self.assertGreater(pair[13:].mean(),first.mean())
                e.preview([3,2,4],quality='full')
                self.assertEqual(trace.call_count,4)
                for name in ('sparkle','film','reflection','lens','road'):
                    e.preview([3,2,4],quality='full',values={name:1.1})
                self.assertEqual(trace.call_count,19)

    def test_clear_proof_reuse(self):
        # Tiny stand-in for the traced layers. Use the actual sensor without HIP.
        from pupilforge import sensor
        rgb=np.full((64,36,3),.12,"f")
        layers=(rgb,None,(None,rgb*.35,None),None)
        with Engine("cpu") as e, patch.object(e,"inputs_for",return_value=layers) as trace, \
                patch.object(sensor,"develop",wraps=sensor.develop) as develop:
            e.scene="city-clear"
            _,full=e.preview([1],quality="full")
            _,crop=e.preview([1],crop=[3,4,16,20])
            np.testing.assert_array_equal(crop,full[4:24,3:19])
            self.assertEqual(develop.call_count,1)
            with self.assertRaises(ValueError):
                e.preview([True],quality="full")
            _,darker=e.preview([1],values=dict(ev=-1),quality="full")
            self.assertLess(darker.mean(),full.mean())
            _,dim=e.preview([1],values=dict(ev=-1,density=0),quality="full")
            self.assertLess(dim.mean(),darker.mean())
            trace.assert_called_once_with(1,1920,1.,1.)
            # Ordinary rendering bypasses the interactive cache.
            np.testing.assert_array_equal(dim,e.render(1,dict(ev=-1,density=0),1920))
            e.preview([1],values=dict(road=.8),quality="full")
            e.preview([2],values=dict(road=.8),quality="full")
            e.preview([1],values=dict(road=.8),quality="full")
            e.preview([1],values=dict(road=.8,lens=1.1),quality="full")
            trace.assert_called_with(1,1920,.8,1.1)
            self.assertEqual(trace.call_count,6)
        self.assertIsNone(e._full_proof)

    def test_search(self):
        def cli(*args,success=True):
            p=subprocess.run([sys.executable,"-m","pupilforge","--backend","cpu",*args],
                             capture_output=True,timeout=90)
            self.assertEqual(p.returncode,0 if success else 1,p.stderr)
            return json.loads(p.stdout if success else p.stderr)

        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            scout=root/"scout.json"
            result=cli("optimize","--count","64","--scout","--report",scout)
            self.assertEqual(result["status"],"unverified")
            self.assertNotIn("options",result)
            self.assertIn("validated",cli("export","--from-report",scout,
                          "--output-dir",root,success=False)["error"])

            report=root/"settings"/"checked.json"
            proof=root/"comparison.jpg"
            result=cli("optimize","--count","64","--report",report,"--out",proof)
            payload=report.read_bytes()
            self.assertEqual(json.loads(payload),result)
            self.assertTrue(proof.is_file())
            self.assertFalse(set(result["fit_frames"]) & set(result["validation_frames"]))
            if result["chosen"]:
                self.assertTrue(result["full"]["passed"])
                self.assertEqual(result["full"]["frame"],6)
            else:
                self.assertEqual(result["options"],result["initial"])

            other=root/"unused.jpg"
            self.assertIn("exists",cli("optimize","--report",report,"--out",other,success=False)["error"])
            self.assertEqual(report.read_bytes(),payload)
            self.assertFalse(other.exists())
            if shutil.which("ffmpeg"):
                take=cli("export","--from-report",report,"--output-dir",root,"--frames","1")
                self.assertEqual(take["values"],result["options"])
                self.assertEqual(take["revision"],result["revision"])
                self.assertTrue((root/take["file"]).is_file())

    def test_procedural(self):
        with patch("pupilforge.scene.plate",side_effect=AssertionError("Unexpected footage")):
            engine=Engine("cpu")
        self.assertEqual(engine.scene,"night-drive")
        self.assertEqual(Session("hip",None,None).config[3],"clear")
        self.assertNotEqual(engine.revision,self.e.revision)
        self.assertGreater(engine.render(12,{}).std(),10)

    def test_city_timeline(self):
        request=dict(jsonrpc="2.0",id=1,method="tools/list")
        for backend,limit in (("hip",CITY_FRAMES),("native",CITY_FRAMES),("cpu",24)):
            tools=response(Session(backend,None,"out"),request)["result"]["tools"]
            specs={t["name"]:t["inputSchema"]["properties"] for t in tools}
            self.assertEqual(specs["preview"]["frames"]["items"]["maximum"],limit)
            self.assertEqual(specs["export"]["frames"]["maximum"],limit)
            self.assertNotIn("default",specs["export"]["frames"])
            self.assertEqual(specs["export"]["start_frame"]["maximum"],limit)
            self.assertEqual(specs["export"]["start_frame"]["default"],1)
            for spec in specs.values():
                self.assertEqual("lens" in spec["values"]["properties"],backend!="cpu")

        # Stamp frame numbers into pixels to check the layout without a GPU.
        def frame(n,v,h):
            return np.full((640,360,3),n+(80 if h==1920 else int(v["ev"])),"u1")
        with patch("pupilforge.metropolis.Motorway") as world:
            world.return_value.art_hash=b"test"
            with Engine("native") as e, patch.object(e,"render",frame):
                info,first=e.preview(hold=True)
                self.assertEqual(info["values"]["lens"],1.)
                self.assertEqual(info["frames"],[12,51,134])
                self.assertEqual(info["max_frame"],CITY_FRAMES)
                _,both=e.preview(compare=True,values=dict(ev=1))
                np.testing.assert_array_equal(both[:640],first)
                np.testing.assert_array_equal(both[640:],first+1)
                with self.assertRaises(ValueError):
                    e.preview([CITY_FRAMES+1])
                with patch("pupilforge.search.Search") as search:
                    search.return_value.evaluate.side_effect=lambda n,b,s:np.zeros((len(b),4,4))
                    args=dict(count=64,values=dict(lens=1.126))
                    report,sheet=action(e,"optimize",args)
                    scout,_=action(e,"optimize",dict(args,scout=True))
                    search.assert_called_with(e,road=1.,lens=1.126)
                self.assertEqual(report["options"]["lens"],1.126)
                self.assertEqual(scout["proposal"]["lens"],1.126)
                self.assertEqual(report["fit_frames"],(12,50,108))
                self.assertEqual(report["validation_frames"],(65,66,67,136,137,138))
                self.assertIn(137,report["columns"])
                stamps=[n+80 if n==137 else n for n in report["columns"]]
                np.testing.assert_array_equal(sheet[::640,::360,0],[stamps,stamps])
            with Engine("native",city="boulevard") as e, patch.object(e,"render",return_value=first[:,:360]):
                info,_=e.preview()
                self.assertEqual(info["frames"],[24,99,182])
                with patch("pupilforge.search.Search") as search:
                    search.return_value.evaluate.side_effect=lambda n,b,s:np.zeros((len(b),4,4))
                    report,_=action(e,"optimize",dict(count=64))
                self.assertEqual(report["fit_frames"],(24,98,156))
                self.assertEqual(report["validation_frames"],(113,114,115,184,185,186))
                self.assertIn(185,report["columns"])

    def test_lens_change_retraces_the_same_frame(self):
        from pupilforge.metropolis import camera
        from pupilforge.search import Search
        def trace(n,h,road,lens):
            return np.full((h,h*9//16,3),lens-.9,"f"),np.full((h,h*9//16),9,"f"),camera(n,h)
        with patch("pupilforge.metropolis.Motorway") as world:
            world.return_value.art_hash=b"test"
            world.return_value.render.side_effect=trace
            with Engine("native") as e:
                for lens in (True,.919,1.231,float("nan")):
                    with self.assertRaises(ValueError):
                        e.preview([1],values=dict(lens=lens))
                _,wide=e.preview([1],values=dict(lens=.92),hold=True)
                info,pair=e.preview([1],values=dict(lens=1.23),compare=True)
                self.assertEqual(info["baseline"]["lens"],.92)
                np.testing.assert_array_equal(wide,pair[:640])
                self.assertGreater(pair[640:].mean(),wide.mean())
                a=Search(e,1.,.92).basis(1)
                b=Search(e,1.,1.23).basis(1)
                self.assertGreater(b[0,0,0],a[0,0,0])
                self.assertEqual(world.return_value.render.call_count,2)

    def test_worker_restart(self):
        s=Session("cpu",None,None)
        self.addCleanup(s.close)
        query=dict(name="preview",arguments=dict(frames=[10]))
        self.assertFalse(s.call(query)["isError"])
        s.process.kill()
        s.process.join(10)
        self.assertFalse(s.call(query)["isError"])

    def test_stdio(self):
        messages=[dict(method="initialize",params=dict(protocolVersion="2025-06-18")),
                  dict(method="notifications/initialized"),dict(method="tools/list"),
                  dict(method="tools/call",params=dict(name="preview",arguments={"frames":[99]})),
                  dict(method="tools/call",params=dict(name="preview",arguments={"frames":[12]}))]
        for i,m in enumerate(messages):
            m["jsonrpc"]="2.0"
            if i!=1:
                m["id"]=i
        p=subprocess.run([sys.executable,"-m","pupilforge","--backend","cpu","serve"],
                         input="".join(json.dumps(m)+"\n" for m in messages),text=True,
                         stdout=subprocess.PIPE,check=True,timeout=60)
        responses=list(map(json.loads,p.stdout.splitlines()))
        self.assertEqual([r["id"] for r in responses],[0,2,3,4])
        self.assertTrue(responses[2]["result"]["isError"])
        jpeg=base64.b64decode(responses[3]["result"]["content"][1]["data"])
        self.assertEqual(cv.imdecode(np.frombuffer(jpeg,"u1"),1).shape,(640,360,3))

    @unittest.skipUnless(shutil.which("ffmpeg"),"Optional FFmpeg missing")
    def test_export(self):
        with tempfile.TemporaryDirectory() as folder:
            args=dict(revision=self.e.revision,values={},frames=3)
            out,_=action(self.e,"export",args,folder)
            self.assertEqual(out["frames"],3)
            self.assertTrue((Path(folder)/out["file"]).is_file())

    @unittest.skipUnless(shutil.which("ffmpeg"),"Optional FFmpeg missing")
    def test_full_take_and_no_clobber(self):
        args=dict(revision=self.e.revision,values={})
        # Exercise the full city mux path without a GPU in CI.
        image=self.e.render(1,{})
        with tempfile.TemporaryDirectory() as folder, patch.object(self.e,"max_frame",BOULEVARD_FRAMES), \
                patch.object(self.e,"render",return_value=image), patch("pupilforge.tasks.uuid.uuid4") as uid:
            uid.return_value.hex="same"
            report,_=action(self.e,"export",args,folder)
            self.assertEqual(report["frames"],BOULEVARD_FRAMES)
            dest=Path(folder)/report["file"]
            content=dest.read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(),report["sha256"])
            self.assertLess(content.index(b"moov"),content.index(b"mdat"))
            with self.assertRaises(FileExistsError):
                action(self.e,"export",dict(args,frames=1),folder)
            self.assertEqual(dest.read_bytes(),content)
            self.assertEqual(list(Path(folder).iterdir()),[dest])

    @unittest.skipUnless(shutil.which("ffmpeg"),"Optional FFmpeg missing")
    def test_validation_failure_leaves_no_take(self):
        args=dict(revision=self.e.revision,values={},frames=1)
        with tempfile.TemporaryDirectory() as folder, patch("cv2.VideoCapture") as capture:
            capture.return_value.isOpened.return_value=False
            with self.assertRaises(RuntimeError):
                action(self.e,"export",args,folder)
            self.assertEqual(list(Path(folder).iterdir()),[])
