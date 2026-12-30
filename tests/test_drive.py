"""Probe motion trials through the actual agent interface."""
import json
import os
import unittest

import numpy as np

from pupilforge.engine import Engine
from pupilforge.tasks import action, available


class DriveTests(unittest.TestCase):
    def test_only_boulevard_exposes_trials(self):
        for frames in (24,144,192):
            specs = {t["name"]:t["inputSchema"]["properties"]
                     for t in available(True,frames,city=frames>24,switchable=frames>24)}
            self.assertEqual("drive_search" in specs,frames==192)
            for name in ("preview","export"):
                self.assertEqual("drive" in specs[name],frames==192)
            self.assertNotIn("drive",specs["optimize"])

    @unittest.skipUnless(os.getenv("PUPILFORGE_TEST_HIP")=="1","Needs HIP")
    def test_review_replay_and_restore(self):
        with Engine("hip",city="boulevard") as engine:
            start,_ = action(engine,"preview",dict(frames=[62],quality="motion"))
            for glass in ("clear","wet"):
                info,proof = action(engine,"drive_search",dict(
                    drive={"steer":5.,"brake":5.8,"grip":.61},glass=glass,count=64,rounds=2))
                json.dumps(info,allow_nan=False)
                self.assertTrue({61,62,63,178}.issubset(info["frames"]))
                self.assertTrue(info["needs_review"])
                self.assertGreater(info["mean_abs_rgb"],0.)
                replay = {k:info[k] for k in ("drive","values","revision","glass","frames")}
                replay["quality"]="motion"
                _,screen = action(engine,"preview",replay)
                np.testing.assert_array_equal(screen,proof[len(screen):])
                replay["drive"]=dict(replay["drive"],speed=19.)
                with self.assertRaisesRegex(ValueError,"Motion"):
                    action(engine,"preview",replay)
                self.assertIsNone(engine.world.drive)
                self.assertEqual(start["revision"],engine.revision)
                self.assertTrue(engine.clear_city)
