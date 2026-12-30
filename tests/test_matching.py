"""Cross-check a real reference session, a controlled relight and a bad holdout."""
import json
import os
from pathlib import Path
import tempfile
import unittest

import cv2 as cv
import numpy as np

from pupilforge import __main__, stage
from pupilforge.server import Session, response
from pupilforge.studio import Studio
from pupilforge.studio_api import action, tools


class ReferenceContract(unittest.TestCase):
    def test_only_host_supplies_paths(self):
        self.assertNotIn("match",[t["name"] for t in tools(True)])
        spec = next(t for t in tools(False,True) if t["name"]=="match")
        self.assertNotIn("reference",spec["inputSchema"]["properties"])
        self.assertIn("aligned",spec["inputSchema"]["properties"])
        args = __main__.parser().parse_args(["--reference","image.jpg","--scene","new","match","--rounds","0"])
        self.assertEqual(args.rounds,0)


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"),"Needs a matching native tracer")
class MatchingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"reference.png"
        self.doc,_ = stage.load("new")
        self.doc.update(frames=7,aspect=[1,1])
        with Studio(self.doc,"native") as studio:
            _,rgb = studio.preview([1],height=288,samples=12)
            self.path.write_bytes(cv.imencode(".png",rgb[:,:,::-1])[1])

    def test_repeated_improvement_replay_and_no_disk_trials(self):
        with Studio(dict(self.doc,exposure=-2),"native",reference=self.path) as s:
            old = s.revision
            meta,sheet = action(s,"match",dict(aligned=True,rounds=3))
            self.assertEqual(sheet.shape,(1152,864,3))
            self.assertGreaterEqual(len(meta["history"]),2)
            self.assertEqual(meta["status"],"review")
            self.assertTrue(meta["validation"]["passed"])
            self.assertTrue(set(meta["frames"]).isdisjoint(meta["validation"]["times"]))
            self.assertLess(meta["after"]["loss"],meta["before"]["loss"]*.3)
            self.assertEqual(s.revision,old)
            self.assertEqual(list(self.path.parent.iterdir()),[self.path])
            s.edit(old,patch=meta["patch"])
            self.assertEqual(s.revision,meta["candidate_revision"])
            check,_ = action(s,"match",dict(aligned=True,rounds=0))
            self.assertEqual(check["after"],meta["after"])
            self.assertEqual(check["trials"],0)
            with self.assertRaises(ValueError):
                action(s,"match",dict(revision=old))
            with self.assertRaises(ValueError):
                action(s,"match",dict(reference="elsewhere.png"))

    def test_holdout_vetoes_an_edit_good_only_at_sample_times(self):
        with Studio(dict(self.doc,exposure=-.22),"native",reference=self.path) as s:
            # Exactly match frame one but remove the subject later in the shot.
            bad = {"exposure":0,"objects":{"subject":{"keys":[
                {"frame":2,"position":[0,0,1]},{"frame":3,"position":[100,0,0]}]}}}
            meta,_ = action(s,"match",dict(frames=[1],aligned=True,rounds=1,patches=[bad]))
            self.assertEqual(meta["history"][0]["selected"],"agent 1")
            self.assertFalse(meta["validation"]["passed"])
            self.assertEqual(meta["candidate_revision"],s.revision)
            self.assertEqual(meta["patch"],{})
            self.assertEqual(meta["after"],meta["before"])

    def test_mcp_video_reference_and_recovery(self):
        clip = Path(stage.__file__).with_name("ljubljana.mp4")
        session = Session("native",None,None,scene="new",reference=clip)
        try:
            def invoke(**args):
                return response(session,dict(jsonrpc="2.0",id=1,method="tools/call",
                                params=dict(name="match",arguments=args)))["result"]
            self.assertTrue(invoke(frames=[25])["isError"])
            result = invoke(frames=[2,4],rounds=0)
            self.assertFalse(result["isError"])
            meta = json.loads(result["content"][0]["text"])
            self.assertNotIn(str(clip),str(meta))
            self.assertEqual(meta["reference"]["frames"],24)
            self.assertGreater(meta["after"]["motion"],0)
            self.assertEqual(result["content"][1]["type"],"image")
        finally:
            session.close()
