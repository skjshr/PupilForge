"""Exercise the generic trace ABI with independent CPU and HIP backends."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from pupilforge.geometry import Mesh
from pupilforge.tracer import Tracer, build, source


def cube(tracer):
    mesh = Mesh()
    mesh.box((0., 0., 0.), (1., 1., 1.), mesh.mat((1., 1., 1.)))
    nodes, faces, _ = mesh.pack()
    objects = np.zeros((1, 20), "f")
    objects[0, 6:15] = np.eye(3).ravel()
    objects[0, 18:] = 1., 1.
    materials = np.zeros((1, 16), "f")
    materials[0, :4] = .6, .3, .1, .5
    materials[0, 9] = 1.5
    lights = np.zeros((1, 8), "f")
    cam = np.zeros(42, "f")
    cam[:2] = 33, 25
    cam[3:6] = 0., -3., 0.
    cam[6:15] = 1., 0., 0., 0., 0., 1., 0., 1., 0.
    cam[15:21] = 32., 0., 3., 1., 0., 2.
    cam[34] = 4  # albedo
    return (tracer.resident(nodes), tracer.resident(faces), objects, materials, lights,
            tracer.resident(np.zeros(1, "f")), cam)


class TracerTests(unittest.TestCase):
    @patch.dict(sys.modules, {"pupilforge.gpu": None})
    def test_no_implicit_native_build(self):
        with patch.dict(os.environ, PUPILFORGE_TRACER="relative.so"), \
                patch("pupilforge.tracer.subprocess.run") as compiler:
            with self.assertRaisesRegex(RuntimeError, "PUPILFORGE_TRACER"):
                Tracer("auto")
            with self.assertRaisesRegex(RuntimeError, "HIP"):
                Tracer("hip")
            compiler.assert_not_called()

    def test_build_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as root:
            old = Path(root)/"old.so"
            old.write_bytes(b"old")
            with self.assertRaises(FileExistsError):
                build(old)
            self.assertEqual(old.read_bytes(), b"old")

    def verify_cube(self, backend):
        with Tracer(backend) as tracer:
            inputs = cube(tracer)
            image = tracer.render(*inputs, samples=5)
            self.assertEqual(image.shape, (25,33,4))
            np.testing.assert_allclose(image[12,16,:3], [.6,.3,.1], atol=1e-5)
            self.assertAlmostEqual(float(image[12,16,3]), 2.5, delta=.01)
            self.assertEqual(image[0,0,3], 0.)
            self.assertEqual(inputs[-1][23], 0.)
            # Update an instance, retaining the original resident geometry.
            inputs[2][0,4] += 1.
            moved = tracer.render(*inputs, samples=2)
            self.assertAlmostEqual(float(moved[12,16,3]), 3.5, delta=.01)
            with self.assertRaises(ValueError):
                tracer.render(*inputs, samples=0)
            with self.assertRaises(ValueError):
                tracer.render(*inputs[:-1], inputs[-1][:-1], samples=1)
        with self.assertRaises(RuntimeError):
            tracer.render(*inputs, samples=1)

    @unittest.skipUnless(os.getenv("PUPILFORGE_TRACER"), "Needs a matching native tracer")
    def test_cpu_cube_and_shader_guard(self):
        self.verify_cube("native")
        with patch("pupilforge.tracer.source", return_value=source()+b"\n// revision"):
            with self.assertRaisesRegex(RuntimeError, "mismatch"):
                Tracer("native")

    @unittest.skipUnless(os.getenv("PUPILFORGE_TEST_HIP")=="1", "Needs a supported HIP device")
    def test_hip_cube(self):
        self.verify_cube("hip")
