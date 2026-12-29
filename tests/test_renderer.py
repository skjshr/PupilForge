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

from pupilforge.engine import Engine
from pupilforge.server import Session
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
                     dict(values=dict(ev=float("nan"))),dict(values=dict(road=4)),
                     dict(revision="stale"),dict(path="../x"),dict(values={"code":1})]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                action(self.e,"preview",args)
        with self.assertRaises(ValueError):
            action(self.e,"export",{})
        with self.assertRaises(ValueError):
            action(self.e,"export",dict(values={},revision=self.e.revision,path="../x"),"out")
        self.assertEqual(len(available(False)),2)

    def test_control_precision(self):
        from pupilforge.search import KEYS, controls
        seed=np.ones(len(KEYS))
        seed[KEYS.index("ev")]=-.12345678
        self.assertEqual(controls(seed,1.)["ev"],-.12345678)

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
        # Exercise the full 72-frame mux path without a GPU in CI.
        image=self.e.render(1,{})
        with tempfile.TemporaryDirectory() as folder, patch.object(self.e,"max_frame",72), \
                patch.object(self.e,"render",return_value=image), patch("pupilforge.tasks.uuid.uuid4") as uid:
            uid.return_value.hex="same"
            report,_=action(self.e,"export",args,folder)
            self.assertEqual(report["frames"],72)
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
