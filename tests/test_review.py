"""The inspection pass is independent of the lighting and motion shortlists."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import numpy as np

from pupilforge.__main__ import parser, replay, run
from pupilforge.engine import Engine
from pupilforge.review import scan
from pupilforge.tasks import action


class ReviewTests(unittest.TestCase):
    def test_single_pass_reused_buffer_boundaries_and_local_flash(self):
        frame = np.zeros((120,240,3),"u1")
        def source():
            for i,v in enumerate((32,32,32,32,32,32,255)):
                frame[:] = v
                if i==2:
                    frame[40:50,60:80] = 202
                yield frame
        report,proof = scan(source(),first=34)
        events = {evt["metric"]:evt for evt in report["events"]}
        self.assertEqual(report["window"],[34,40])
        self.assertEqual(report["adjacent_identical"],3)
        self.assertEqual(events["local_pulse"]["grid_xy"],[3,4])
        self.assertEqual(events["local_pulse"]["frame"],36)
        self.assertEqual(events["change"]["frames"],[38,39,40])
        self.assertEqual(events["change"]["frame"],40)
        self.assertEqual(events["extreme_luma"]["frame"],40)
        self.assertEqual(proof.shape,(360,720,3))
        # The flash is present in the same thumbnail that triggered it.
        self.assertEqual(proof[160,300,0],202)
        self.assertEqual(proof[160,60,0],32)

    def test_first_pair_and_bad_input(self):
        a = np.zeros((48,48,3),"u1")
        stats,_ = scan([a,a+128,a+127])
        self.assertEqual(stats["events"][0]["frame"],2)
        for invalid in ([a,a],[a,a,a[:12]],[a.astype(float)]):
            with self.assertRaises(ValueError):
                scan(invalid)

    def test_video_check_is_host_only_and_never_opens_an_engine(self):
        import pupilforge
        path = Path(pupilforge.__file__).with_name("ljubljana.mp4")
        args = parser().parse_args(["review-video",str(path)])
        with patch("pupilforge.engine.Engine") as engine, redirect_stdout(io.StringIO()) as out:
            run(vars(args))
        engine.assert_not_called()
        self.assertEqual(json.loads(out.getvalue())["scanned"],24)

    def test_cli_and_replay_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"check.json"
            output = io.StringIO()
            args = parser().parse_args(["--backend","cpu","review","--window","8","10",
                                        "--report",str(path)])
            with redirect_stdout(output):
                run(vars(args))
            self.assertEqual(json.loads(output.getvalue()),json.loads(path.read_bytes()))
            self.assertEqual(json.loads(output.getvalue())["scanned"],3)
            # A triage record alone is never an approved settings recipe.
            with self.assertRaises(ValueError):
                replay(path,"export")
            opts = dict(drive=dict(steer=3.),values={},glass="wet",revision="1234")
            path.write_text(json.dumps(dict(opts,status="unresolved",after={"failures":{"lane":1}})))
            self.assertEqual(replay(path,"review"),opts)
            with self.assertRaisesRegex(ValueError,"Unresolved"):
                replay(path,"export")
            path.write_text(json.dumps(dict(opts,status="review",after={"failures":{}})))
            self.assertEqual(replay(path,"export"),opts)

    def test_bad_window_does_not_start_tracing(self):
        with Engine("cpu") as e, patch.object(e,"render") as draw:
            for bad in ([3,2],[False,4],[2,3],[2,25],[1,4,5],"all"):
                with self.assertRaises(ValueError):
                    action(e,"review",dict(window=bad))
            draw.assert_not_called()
