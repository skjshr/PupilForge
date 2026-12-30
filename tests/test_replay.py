"""Comparison proofs retain the host reference and the original scene separately."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock

import cv2 as cv
import numpy as np

from pupilforge import conform, replay, tasks
from pupilforge.studio import Studio


class ReplayTests(unittest.TestCase):
    def test_existing_proof_and_bad_extension_stop_before_tracing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"kept.mp4"
            path.write_bytes(b"prior")
            with self.assertRaises(FileExistsError):
                replay.write(None,{},path)
            with self.assertRaises(ValueError):
                replay.write(None,{},path.with_suffix(".mov"))
            self.assertEqual(path.read_bytes(),b"prior")

    @unittest.skipUnless(shutil.which("ffmpeg") and os.getenv("PUPILFORGE_TRACER"),
                         "Optional FFmpeg and native scene tracer required")
    def test_single_verified_movie_preserves_scene(self):
        def frame(n,width,height):
            image = np.zeros((height,width,3),"u1")
            cv.circle(image,(36+4*(n-1),64),11,(210,60,30),-1)
            return image

        ball = dict(shape="sphere",radius=.35,position=[-.91,0,0],material="red")
        doc = dict(frames=12,aspect=[1,1],camera=dict(eye=[0,-4,0],target=[0,0,0]),
                   materials={"red":{}},objects={"ball":ball})
        with Studio(doc,"native") as s, tempfile.TemporaryDirectory() as folder:
            s.reference = Mock()
            s.reference.info.return_value = dict(kind="video",width=128,height=128,frames=12,id="test")
            s.reference.frame.side_effect = frame
            meta,_ = conform.conform(s,subject="ball")
            dest = Path(folder)/"comparison.mp4"
            self.assertNotEqual(meta["revision"],meta["candidate_revision"])
            with self.assertRaises(ValueError):
                replay.write(s,dict(meta,candidate_revision="stale"),dest)
            report = replay.write(s,meta,dest)
            self.assertEqual(s.revision,meta["revision"])
            self.assertEqual(list(Path(folder).iterdir()),[dest])
            self.assertEqual(report["file"],dest.name)
            self.assertTrue(report["contains_reference"])
            self.assertEqual(report["sha256"],hashlib.sha256(dest.read_bytes()).hexdigest())
            self.assertEqual((report["frames"],report["fps"]),(12,24))
            with self.assertRaises(ValueError):
                tasks.write_movie(folder,{}, {},1,2,2,None,None,1,filename="../escape.mp4")
