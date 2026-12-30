"""A host scene can preload assets for file-free edits on a native worker."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from pupilforge.studio import Studio


@unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"),"Needs a matching native tracer")
class SceneAssetTests(unittest.TestCase):
    def test_texture_on_imported_mesh_and_isolated_edits(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            quad = b"v -1 0 -1\nv 1 0 -1\nv 1 0 1\nv -1 0 1\nf 1 2 3 4\n"
            stripe = np.zeros((16,16,3),"u1")
            stripe[:,:8,2] = 255
            stripe[:,8:,0] = 255
            ok, png = cv.imencode(".png",stripe)
            self.assertTrue(ok)
            # Both pairs exist on disk. Only the first is declared at startup.
            for name in ("card","other"):
                (root/(name+".obj")).write_bytes(quad)
                (root/(name+".png")).write_bytes(png.tobytes())
            scene = dict(
                aspect=[1,1],frames=3,
                camera=dict(eye=[0,-3,0],target=[0,0,0],fov=60),
                materials=dict(printing=dict(color=[1,1,1],texture="card.png")),
                objects=dict(card=dict(shape="obj",file="card.obj",material="printing")))
            path = root/"scene.json"
            path.write_text(json.dumps(scene),encoding="utf-8")
            with Studio(path,backend="native") as studio:
                preview = dict(frames=[1],height=64,samples=2,layer="albedo")
                meta, image = studio.preview(**preview)
                self.assertEqual(meta["triangles"],2)
                self.assertEqual(image.shape,(64,64,3))
                np.testing.assert_array_equal(image[0,0],[0,0,0])
                # The card spans two periods of the red and blue texture.
                for channel in (0,2):
                    self.assertGreater((image[32,:,channel]>240).sum(),8)
                self.assertEqual(int(image[:,:,1].max()),0)

                with patch.object(Path,"open",side_effect=AssertionError("Edit opened a file")):
                    for bad in ({"objects":{"card":{"file":"other.obj"}}},
                                {"materials":{"printing":{"texture":"other.png"}}}):
                        with self.assertRaises(ValueError):
                            studio.edit(meta["revision"],patch=bad)
                        self.assertEqual(studio.revision,meta["revision"])
                    # A valid edit should still use the original geometry and pixels.
                    result = studio.edit(meta["revision"],patch={"objects":{"card":{"position":[.75,0,0]}}})
                    self.assertTrue(result["geometry_reused"])
                    _, moved = studio.preview(**preview)
                    self.assertGreater(image[32,20].max(),200)
                    self.assertEqual(moved[32,20].max(),0)
                    self.assertGreater(moved[32,48].max(),200)

            # A sideways UV chart rotates the stripes. An untextured mesh,
            # or accidental object-axis projection, would fail this check.
            uv_quad = quad.split(b"f ")[0] + (
                b"vt 0 0\nvt 0 1\nvt 1 1\nvt 1 0\nf 1/1 2/2 3/3 4/4\n")
            (root/"card.obj").write_bytes(uv_quad)
            with Studio(path,backend="native") as studio:
                _, printed = studio.preview(**preview)
                np.testing.assert_array_equal(printed[22,22],[0,0,255])
                np.testing.assert_array_equal(printed[22,40],[0,0,255])
                np.testing.assert_array_equal(printed[40,22],[255,0,0])
