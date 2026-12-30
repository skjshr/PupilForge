"""End-to-end driving search without GPU, images or filesystem output."""
import json
import unittest

from pupilforge.tuning import tune


class TuningTests(unittest.TestCase):
    def test_fixed_environment_and_replayable_failure_frames(self):
        report = tune(dict(steer=5., brake=5.8, grip=.61), count=32, rounds=3)
        json.dumps(report, allow_nan=False)
        before, after = report["before"], report["after"]
        for name in ("grip_excess", "lane_overrun_m"):
            self.assertIn(before["failures"][name]["frame"], report["frames"])
        self.assertIn(before["worst_frame"], report["frames"])
        self.assertEqual(len(set(report["frames"])), 3)
        self.assertTrue(report["needs_review"])
        self.assertEqual(report["trials"], 96)
        for key in ("speed", "offset", "grip", "paint", "roughness"):
            self.assertEqual(report["baseline"][key], report["drive"][key])
        scores = [before["score"]] + [r["score"] for r in report["history"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertLess(after["score"], before["score"])
        self.assertLess(after["max_demand"], before["max_demand"])
        self.assertGreater(after["min_traffic_margin_m"], 0.)

    def test_no_drift_on_a_clean_take_and_unresolved_overlap_is_reported(self):
        clean = tune(count=16, rounds=1)
        self.assertEqual(clean["drive"], clean["baseline"])
        self.assertEqual(clean["after"]["failures"], {})
        # A faster entry reaches the van before the brake ramp. Changing
        # only brake and steering cannot guarantee a collision-free take.
        fast = tune(dict(speed=36.), count=16, rounds=1)
        self.assertIn("traffic_overlap_m", fast["after"]["failures"])
        self.assertIn(fast["after"]["worst_frame"], fast["frames"])
        self.assertEqual(fast["drive"]["speed"], 36.)

    def test_reject_unbounded_or_ambiguous_requests(self):
        for args in (dict(rounds=0), dict(rounds=True), dict(count=1025),
                     dict(drive={"steer": [3]}), dict(drive={"speed": float("nan")}),
                     dict(drive={"grip": True}), dict(drive={"extra": 0})):
            with self.subTest(args=args), self.assertRaises(ValueError):
                tune(**args)
