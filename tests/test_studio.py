"""Exercise an agent session with the real renderer, outside a city preset."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge import __main__ as cli
from pupilforge.server import Session
from pupilforge.studio import Studio
from pupilforge.studio_api import action, tools


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"), "Needs a matching native tracer")
class StudioTests(unittest.TestCase):
    def test_compare_cache_and_revision_guards(self):
        with Studio("new","native") as s:
            old = s.revision
            with patch.object(s.tracer, "render", wraps=s.tracer.render) as render:
                changes = [{"exposure":1}, {"materials":{"grey":{"color":[1,0,0]}}}]
                meta, _ = s.compare(changes, frames=[1], height=64, samples=2)
                self.assertEqual(render.call_count, 2)
                self.assertEqual(s.revision, old)
                self.assertTrue(all(r["rgb_change"][0]>0 for r in meta["rows"][1:]))
                candidate = s.edit(old, patch=changes[0])
                self.assertTrue(candidate["geometry_reused"])
                self.assertEqual(candidate["revision"], meta["rows"][1]["revision"])
                s.preview([1],height=64,samples=2)
                self.assertEqual(render.call_count, 2)
            rev = s.revision
            with self.assertRaises(ValueError):
                s.edit(old, patch=changes[1])
            for broken in ({"exposure":float("inf")},{"objects":None},
                           {"objects":{"subject":{"material":"undefined"}}}):
                with self.assertRaises(ValueError):
                    s.edit(rev,patch=broken)
                self.assertEqual(s.revision,rev)

    def test_compose_reacquires_subject_and_reports_occlusion(self):
        with Studio("new","native") as s:
            s.edit(s.revision,patch={"camera":{"target":[7,0,1]}})
            proposal, _ = action(s, "compose", {"subjects":["subject"], "frames":[1,12]})
            self.assertFalse(proposal["before"]["observations"][0]["pixels"])
            self.assertAlmostEqual(proposal["after"]["span"],.65,delta=.03)
            s.edit(proposal["revision"],patch=proposal["patch"])
            self.assertEqual(s.revision,proposal["candidate_revision"])
            screen = dict(shape="box",size=[20,.1,20],material="grey",position=[0,-2,1])
            s.edit(s.revision,patch={"objects":{"screen":screen}})
            blocked, _ = action(s,"compose",{"subjects":["subject"],"frames":[1]})
            self.assertEqual(blocked["after"]["observations"][0]["pixels"],0)
            self.assertEqual(blocked["patch"],{})

    def test_agent_session_is_replayable_and_writes_only_on_request(self):
        self.assertNotIn("export",[s["name"] for s in tools(False)])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            session = Session("native",None,root,scene="new")
            def call(name,**args):
                result = session.call(dict(name=name,arguments=args))
                self.assertFalse(result["isError"],result["content"][0])
                return json.loads(result["content"][0]["text"])
            try:
                start = call("describe",document=True)
                document = start["document"]
                document["objects"]["subject"]["keys"] = [{"frame":4,"position":[.4,0,.5]}]
                changed = call("edit",revision=start["revision"],scene=document)
                rev = changed["revision"]
                info = call("review",window=[1,4],height=48,samples=1,revision=rev)
                self.assertEqual(info["scanned"],4)
                self.assertEqual(list(root.iterdir()),[])
                saved = call("save_scene",revision=rev)
            finally:
                session.close()
            with Studio(root/saved["file"],"native") as reopened:
                self.assertEqual(reopened.revision,rev)
                _, a = reopened.preview(frames=[1],height=48,layer="id")
                _, b = reopened.preview(frames=[4],height=48,layer="id")
                self.assertFalse(np.array_equal(a,b))

    def test_cli_light_proposal_replay(self):
        def run(*args):
            parsed = cli.parser().parse_args(["--backend","native","--scene","new",*args])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                cli.run(vars(parsed))
            return json.loads(out.getvalue())
        with tempfile.TemporaryDirectory() as folder:
            report = str(Path(folder)/"proposal.json")
            scene = str(Path(folder)/"take.json")
            result = run("optimize","--count","16","--frames","1","--report",report)
            target = run("apply","--from-report",report,"--out",scene)
            self.assertEqual(target["revision"],result["candidate_revision"])
            with self.assertRaises(FileExistsError):
                run("apply","--from-report",report,"--out",scene)
