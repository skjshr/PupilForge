"""Exercise reference sampling, path privacy and resource bounds."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from pupilforge import reference


CLIP = Path(reference.__file__).with_name("ljubljana.mp4")


class ReferenceTests(unittest.TestCase):
    def test_still_crop_rgb_cache_and_close(self):
        with tempfile.TemporaryDirectory() as root:
            original = np.zeros((32, 96, 3), np.uint8)
            original[:, 32:64] = [31, 70, 210]
            for ext in (".png", ".jpeg"):
                path = Path(root) / ("映像資料" + ext)
                path.write_bytes(cv.imencode(ext, original)[1].tobytes())
                with reference.Reference(path) as ref:
                    metadata = ref.info()
                    self.assertEqual(metadata["kind"], "still")
                    self.assertEqual((metadata["width"], metadata["height"]), (96, 32))
                    self.assertIsNone(metadata["frames"])
                    self.assertNotIn(path.stem, str(metadata))
                    frame = ref.frame(1, 16, 16)
                    self.assertEqual(frame.shape, (16, 16, 3))
                    self.assertEqual(frame.dtype, np.uint8)
                    self.assertFalse(frame.flags.writeable)
                    np.testing.assert_allclose(frame[8, 8], [210, 70, 31], atol=2)
                    if ext == ".png":
                        self.assertTrue((frame == [210, 70, 31]).all())
                    self.assertIs(ref.frame(900, 16, 16), frame)
                    self.assertEqual(ref.frame(1, 128, 64).shape, (64, 128, 3))
                ref.close()
                with self.assertRaisesRegex(ValueError, "closed"):
                    ref.frame(1, 16, 16)

    def test_bundled_footage_random_access_and_eviction(self):
        with patch.object(reference, "_CACHE_BYTES", 2 * 96 * 96 * 3):
            with reference.Reference(CLIP) as ref:
                meta = ref.info()
                self.assertEqual((meta["kind"], meta["fps"], meta["frames"]), ("video", 24, 24))
                self.assertNotIn(str(CLIP), str(meta))
                first = ref.frame(1, 96, 96)
                last = ref.frame(24, 96, 96)
                self.assertFalse(np.array_equal(first, last))
                self.assertIs(first, ref.frame(1, 96, 96))
                ref.frame(3, 96, 96)
                again = ref.frame(24, 96, 96)
                self.assertIsNot(again, last)
                np.testing.assert_array_equal(again, last)
                with self.assertRaisesRegex(ValueError, "24 fps"):
                    ref.frame(25, 96, 96)
                for bad in [(0, 96, 96), (1.5, 5, 5), (1, 0, 96), (1, 5000, 5000)]:
                    with self.assertRaises(ValueError):
                        ref.frame(*bad)

    def test_video_preserves_duration_and_sample_times(self):
        with tempfile.TemporaryDirectory() as root:
            for fps, length in [(12, 24), (48, 6), (30, 10)]:
                path = Path(root) / f"{fps}.mp4"
                writer = cv.VideoWriter(str(path), cv.CAP_FFMPEG,
                                        cv.VideoWriter_fourcc(*"mp4v"), fps, (64, 32))
                if not writer.isOpened():
                    self.skipTest("FFmpeg MP4V writer unavailable")
                try:
                    for n in range(12):
                        writer.write(np.full((32, 64, 3), n * 20, np.uint8))
                finally:
                    writer.release()
                with reference.Reference(path) as ref:
                    self.assertEqual(ref.info()["frames"], length)
                    for n in range(length):
                        value = ref.frame(n + 1, 32, 16).mean()
                        self.assertAlmostEqual(value, (n * fps // 24) * 20, delta=6)
                        self.assertAlmostEqual(ref.capture_time(n + 1), (n * fps // 24) / fps)
                    with self.assertRaises(ValueError):
                        ref.frame(length + 1, 32, 16)

    def test_no_path_in_errors_or_playlist_decoding(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "private-id.mp4"
            path.write_bytes(b"#EXTM3U\nother.mp4")
            with patch.object(cv, "VideoCapture") as decoder:
                for item in (path, path.with_suffix(".png"), Path(root)):
                    with self.assertRaises(ValueError) as error:
                        reference.Reference(item)
                    self.assertNotIn("private-id", str(error.exception))
                decoder.assert_not_called()
