"""Host-only native fallback and worker limits, without a GPU or compiler."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from pupilforge import native
from pupilforge.engine import Engine


class BackendTests(unittest.TestCase):
    @patch.dict(sys.modules, {"pupilforge.gpu": None})
    def test_city_fallback_requires_explicit_absolute_library(self):
        with patch.dict(os.environ, PUPILFORGE_NATIVE=""), patch.object(native.ct, "CDLL") as load:
            with self.assertRaisesRegex((RuntimeError, ValueError), "HIP"):
                Engine("auto", city="clear")
            for bad in ("city.so", str(Path(__file__).parent.absolute())):
                os.environ["PUPILFORGE_NATIVE"] = bad
                with self.assertRaisesRegex(RuntimeError, "PUPILFORGE_NATIVE"):
                    Engine("auto", city="clear")
            load.assert_not_called()

    @patch.dict(sys.modules, {"pupilforge.gpu": None})
    def test_city_fallback_preserves_scene_and_explicit_hip(self):
        path = str(Path(__file__).absolute())
        with patch.dict(os.environ, PUPILFORGE_NATIVE=path), \
                patch("pupilforge.metropolis.Motorway") as world, patch.object(native.ct, "CDLL") as load:
            world.return_value.art_hash = b"test"
            with Engine("auto", city="boulevard-wet") as engine:
                self.assertEqual(engine.backend, "native")
                self.assertEqual(engine.scene, "city-boulevard-wet")
                self.assertTrue(engine.world.wet)
                self.assertIsNone(engine.source)
            self.assertTrue(world.call_args.kwargs["native"])
            with self.assertRaisesRegex(RuntimeError, "HIP"):
                Engine("hip", city="clear")
            with Engine("auto") as demo:
                self.assertEqual(demo.backend, "cpu")
                self.assertIsNone(demo.world)
            world.assert_called_once()
            load.assert_not_called()

    def test_native_worker_budget(self):
        with patch.dict(os.environ, PUPILFORGE_THREADS="4"), \
                patch.object(os, "process_cpu_count", return_value=8, create=True), \
                patch.object(os, "sched_getaffinity", return_value=set(range(6)), create=True):
            self.assertEqual(native.worker_count(), 4)
            os.environ["PUPILFORGE_THREADS"] = "32"
            self.assertEqual(native.worker_count(), 6)
            for bad in ("0", "33", "-1", "1.5", "many", ""):
                os.environ["PUPILFORGE_THREADS"] = bad
                with self.assertRaisesRegex(ValueError, "PUPILFORGE_THREADS"):
                    native.worker_count()
