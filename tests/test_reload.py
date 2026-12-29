"""Exercise trusted in-process shader swaps without loading a GPU driver."""
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np

from pupilforge.engine import Engine
from pupilforge.metropolis import camera
from pupilforge.tasks import action


class World:
    def __init__(self,**options):
        self.kernel=Mock(device="mock HIP")
        self.kernel.trace.side_effect=lambda *args: layers(args[2],.045)
        self.arrays=object()
        self.art_hash=b"signs"

    def render(self,n,h,spp=None,**options):
        return self.kernel.trace(self.arrays,n,h,spp)


def layers(h,level):
    depth=np.full((h,h*9//16),5,"f")
    return np.full((*depth.shape,3),level,"f"),depth,camera(51,h)


class ReloadTests(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.shader=self.root/"metropolis.hip"
        self.shader.write_bytes(b'extern "C" __global__ void metropolis(float *out){}')
        for name in ("camera.hip","search.hip","scene.py"):
            (self.root/name).write_bytes(name.encode())
        self.compile=Mock()
        gpu=SimpleNamespace(Kernel=self.compile)
        for fixture in (patch("pupilforge.engine.HERE",self.root),
                        patch("pupilforge.metropolis.Motorway",World),
                        patch.dict(sys.modules,{"pupilforge.gpu":gpu})):
            fixture.start()
            self.addCleanup(fixture.stop)
        self.e=Engine("hip",city="boulevard")
        self.addCleanup(self.e.close)
        self.world=self.e.world
        self.old=self.world.kernel
        self.revision=self.e.revision
        self.compile.reset_mock()
        self.candidate=Mock(device="mock HIP")
        self.compile.return_value=self.candidate

    def test_swap_keeps_geometry_and_baseline(self):
        e=self.e
        _,before=e.preview([51],hold=True)
        e.basis(51,1.)
        e.device_bases["old"]=object()
        e._full_proof=object()
        self.assertFalse(e.reload_shader())
        self.compile.assert_not_called()
        self.assertTrue(e.inputs and e.bases and e.device_bases)
        self.shader.write_bytes(self.shader.read_bytes()+b" // brighter")
        def trace(arrays,n,h,spp):
            self.assertIs(arrays,self.world.arrays)
            if spp:
                self.assertIs(e.world.kernel,self.old)
            return layers(h,.35)
        self.candidate.trace.side_effect=trace
        self.assertTrue(e.reload_shader())
        self.compile.assert_called_once_with(b"camera.hip\n"+self.shader.read_bytes(),b"metropolis")
        self.candidate.trace.assert_called_once_with(self.world.arrays,51,128,1)
        self.old.close.assert_called_once()
        self.assertIs(e.world,self.world)
        self.assertIs(e.world.kernel,self.candidate)
        self.assertFalse(e.inputs or e.bases or e.device_bases or e._full_proof)
        self.assertNotEqual(self.revision,e.revision)
        with self.assertRaisesRegex(ValueError,"Revision changed"):
            action(e,"preview",dict(revision=self.revision))
        meta,both=e.preview([51],compare=True)
        self.assertEqual(meta["baseline_revision"],self.revision)
        np.testing.assert_array_equal(both[:640],before)
        self.assertGreater(both[640:].mean(),before.mean())
        self.assertFalse(e.reload_shader())
        with Engine("hip",city="boulevard") as fresh:
            self.assertEqual(e.revision,fresh.revision)

    def test_failed_candidates_preserve_active_state(self):
        e=self.e
        self.shader.write_bytes(self.shader.read_bytes()+b" // candidate")
        cached=e.inputs["held"]=object()
        self.compile.side_effect=RuntimeError("compiler error")
        with self.assertRaisesRegex(RuntimeError,"compiler error"):
            e.reload_shader()
        self.compile.side_effect=None
        self.candidate.trace.return_value=layers(128,np.nan)
        with self.assertRaisesRegex(RuntimeError,"Invalid"):
            e.reload_shader()
        self.candidate.close.assert_called_once()
        self.candidate.close.reset_mock()
        def edited(*args):
            self.shader.write_bytes(self.shader.read_bytes()+b" // concurrent edit")
            return layers(128,1.)
        self.candidate.trace.side_effect=edited
        with self.assertRaisesRegex(RuntimeError,"changed during"):
            e.reload_shader()
        self.candidate.close.assert_called_once()
        self.old.close.assert_not_called()
        self.assertIs(e.world.kernel,self.old)
        self.assertIs(e.inputs["held"],cached)
        self.assertEqual(e.revision,self.revision)

    def test_restart_required_for_other_changes(self):
        for name in ("scene.py","camera.hip","search.hip","metropolis.hip"):
            path=self.root/name
            original=path.read_bytes()
            path.write_bytes(original.replace(b"float",b"short") if path==self.shader else b"edited")
            with self.subTest(name=name),self.assertRaisesRegex(RuntimeError,"Restart"):
                self.e.reload_shader()
            path.write_bytes(original)
        self.compile.assert_not_called()

    def test_rejects_unsupported_engines(self):
        for backend,plate in (("native",None),("cpu",None),("hip","procedural")):
            with Engine(backend,plate) as e,self.assertRaises(RuntimeError):
                e.reload_shader()
        self.e.close()
        with self.assertRaises(RuntimeError):
            self.e.reload_shader()
