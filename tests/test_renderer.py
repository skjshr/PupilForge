import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import cv2 as cv
import numpy as np

from pupilforge.engine import Engine
from pupilforge.server import Session
from pupilforge.tasks import action, available


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Engine("cpu")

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

    def test_search(self):
        result,_=action(self.e,"optimize",dict(count=64,scout=True))
        self.assertEqual(result["status"],"unverified")
        self.assertNotIn("options",result)
        result,_=action(self.e,"optimize",dict(count=64))
        self.assertFalse(set(result["fit_frames"]) & set(result["validation_frames"]))
        if result["chosen"]:
            self.assertTrue(result["full"]["passed"])
            self.assertEqual(result["full"]["frame"],6)
        else:
            self.assertEqual(result["options"],result["initial"])

    def test_procedural(self):
        engine=Engine("cpu","procedural")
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
