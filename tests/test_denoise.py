"""Check display-space noise, subpixel contours and the raw distance contract."""
import unittest

import numpy as np

from pupilforge.denoise import filter_rgb


class DenoiseTests(unittest.TestCase):
    def test_uniform_patch_noise_and_input_ownership(self):
        rng = np.random.default_rng(812)
        clean = np.array([125, 100, 84], dtype="f")
        rgb = np.clip(clean + rng.normal(0, 16, (64, 96, 3)), 0, 255).astype("u1")
        raw = np.full((*rgb.shape[:2], 4), 2.5, "f")
        original = rgb.copy()
        result = filter_rgb(rgb, raw[:, :, 3], 4)
        self.assertEqual(result.dtype, np.uint8)
        self.assertLess(np.mean((result - clean)**2), .5 * np.mean((rgb - clean)**2))
        np.testing.assert_array_equal(rgb, original)
        self.assertTrue(np.all(raw == 2.5))

    def test_subtle_occlusion_edge_at_different_scene_scales(self):
        for h, w in ((37, 51), (192, 288), (321, 445)):
            rgb = np.full((h, w, 3), 110, "u1")
            rgb[:, w//2:] = 130
            depth = np.ones((h, w), "f")
            # The colour step alone is below the noise threshold.
            self.assertFalse(np.array_equal(filter_rgb(rgb, depth, 4), rgb))
            depth[:, w//2:] = 4.
            for scale in (.013, 850.):
                np.testing.assert_array_equal(filter_rgb(rgb, depth * scale, 4), rgb)

    def test_high_sample_detail_and_single_pixel_are_untouched(self):
        rgb = np.zeros((32, 32, 3), "u1")
        rgb[:, 15] = 22
        sky = np.zeros((32, 32), "f")
        np.testing.assert_array_equal(filter_rgb(rgb, sky, 96), rgb)
        pixel = rgb[:1, 15:16]
        np.testing.assert_array_equal(filter_rgb(pixel, sky[:1, :1], 1), pixel)

    def test_incompatible_distance_plane_fails_before_filtering(self):
        with self.assertRaises(ValueError):
            filter_rgb(np.zeros((12, 7, 3), "u1"), np.zeros((7, 12), "f"), 8)
