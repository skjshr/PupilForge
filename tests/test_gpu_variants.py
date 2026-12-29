"""Exercise HIP dispatch and module lifetime without an SDK or hardware."""
import ctypes as ct
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import numpy as np


ROOT=Path(__file__).resolve().parents[1]/"pupilforge"


def driver_module(hip):
    # Isolate the driver import so the other tests retain their own backend.
    spec=importlib.util.spec_from_file_location("test_hip_driver",ROOT/"gpu.py")
    gpu=importlib.util.module_from_spec(spec)
    with patch.object(Path,"is_file",return_value=True), \
         patch.object(Path,"glob",side_effect=lambda _: iter([ROOT/"hiprtc0700.dll"])), \
         patch.object(os,"add_dll_directory",create=True), \
         patch.object(ct,"CDLL",return_value=hip):
        spec.loader.exec_module(gpu)
    return gpu


class VariantTests(unittest.TestCase):
    def setUp(self):
        self.hip=hip=Mock()
        for method in ("hipInit","hipSetDevice","hipFree","hipMemcpy","hipDeviceSynchronize"):
            getattr(hip,method).return_value=0
        self.loaded=[]
        self.launched=[]
        self.unloaded=[]

        def load(ptr,code):
            self.loaded.append(code)
            ptr._obj.value=len(self.loaded)
            return 0

        def lookup(ptr,module,entry):
            ptr._obj.value=module.value*10+(entry==b"metrics")
            return 0

        hip.hipDeviceGetName.side_effect=lambda label,*_: setattr(label,"value",b"RX 9070 XT")
        hip.hipMalloc.side_effect=lambda ptr,_: setattr(ptr._obj,"value",4096)
        hip.hipModuleLoadData.side_effect=load
        hip.hipModuleGetFunction.side_effect=lookup
        hip.hipModuleUnload.side_effect=lambda module: self.unloaded.append(module.value)
        hip.hipModuleLaunchKernel.side_effect=lambda fn,*_: self.launched.append(fn.value)
        self.gpu=driver_module(hip)
        self.gpu._compile=Mock(side_effect=lambda source:source)
        self.source=(ROOT/"metropolis.hip").read_bytes()
        self.image=np.empty((4,5,4),"f")
        self.cam=np.zeros(30,"f")
        self.cam[:2]=5,4

    def kernel(self,source,name=b"metropolis"):
        kernel=self.gpu.Kernel(source,name)
        self.addCleanup(kernel.close)
        return kernel

    def test_resident_splice_moves_only_changed_rows_from_host(self):
        source=self.gpu.Resident(np.zeros((6,3),"f"))
        data=np.ones((3,3),"f")
        addresses=iter((8192,12288))
        self.hip.hipMalloc.side_effect=lambda p,_: setattr(p._obj,"value",next(addresses))
        self.hip.hipMemcpy.reset_mock()
        for start,stop,rows in ((1,1,data),(-1,3,data),(0,7,data),(1,3,data[:,::-1])):
            with self.assertRaises(ValueError):
                source.with_rows(start,stop,rows)
        updated=source.with_rows(1,3,data)
        self.assertEqual((updated.shape,updated.nbytes),((7,3),84))
        copies=[(dst.value,src.value,size.value,kind)
                for (dst,src,size,kind),_ in self.hip.hipMemcpy.call_args_list]
        self.assertEqual(copies,[(8192,4096,12,3),(8204,data.ctypes.data,36,1),(8240,4132,36,3)])
        self.hip.hipMemcpy.side_effect=[0,0,7]
        with self.assertRaisesRegex(RuntimeError,"HIP status 7"):
            source.with_rows(1,5,data)
        self.assertEqual([c.args[0].value for c in self.hip.hipFree.call_args_list],[12288])
        self.assertEqual((source.ptr.value,source.shape,source.nbytes),(4096,(6,3),72))

    def test_lit_first_and_clay_once_per_revision(self):
        source=bytearray(self.source)
        first=self.kernel(source)
        self.assertEqual(len(self.loaded),1)
        self.assertTrue(self.loaded[0].startswith(b"#define PF_LIT_ONLY "))
        first.accumulate(self.image,self.cam,samples=2)
        self.assertEqual(len(self.loaded),1)
        source.extend(b"\n// revision 2")
        self.cam[23]=1
        first.accumulate(self.image,self.cam,samples=2)
        first.run(self.image,self.cam,entry=b"metropolis")
        self.assertTrue(self.loaded[1].startswith(b"#define PF_CLAY_ONLY "))
        self.assertTrue(self.loaded[1].endswith(self.source))
        self.cam[23]=0
        first.run(self.image,self.cam)
        self.assertEqual(self.launched,[10,10,20,20,20,10])
        self.assertEqual(self.gpu._compile.call_count,2)
        second=self.kernel(source)
        first.close()
        first.close()
        self.assertCountEqual(self.unloaded,[1,2])
        self.cam[23]=1
        with self.assertRaisesRegex(RuntimeError,"closed"):
            first.accumulate(self.image,self.cam,samples=1)
        second.run(self.image,self.cam)
        self.assertEqual(self.launched[-1],40)
        self.assertTrue(self.loaded[-1].endswith(source))

    def test_road_preview_reuses_storage_only_for_matching_pose(self):
        kernel=self.kernel(self.source)
        self.assertTrue(any(b"#define PF_ROAD_PREVIEW" in s for s in self.loaded))
        cam=np.zeros(67,"f")
        cam[:2]=5,4
        cam[25]=-248
        cam[17]=.00117
        captured=[]
        original=kernel._launch

        def launch(*args,**kwargs):
            rows=args[1][-1]
            captured.append(tuple(rows[:,17]))
            return original(*args,**kwargs)

        def trace():
            kernel.accumulate(self.image,cam,samples=2)

        with patch.object(kernel,"_launch",side_effect=launch):
            with kernel.road_preview():
                trace()
                cam[[16,24,63]]=[2,.7,.9]
                trace()
                for i in (1,2,3,0):
                    cam[2]=i
                    trace()
                # No partial sum should survive a dispatch error.
                with patch.object(self.hip,"hipDeviceSynchronize",return_value=5):
                    with self.assertRaisesRegex(RuntimeError,"HIP status 5"):
                        trace()
                trace()
            cam[17]=2
            trace()
            self.assertEqual(cam[17],2)
        self.assertEqual(captured,[(x,x) for x in (1,2,1,1,1,1,2,1,0)])
        kernel.clear_road_previews()
        self.assertFalse(kernel._road_frames)

    def test_failed_clay_load_can_retry_without_displacing_lit(self):
        kernel=self.kernel(self.source)
        self.cam[23]=1
        self.gpu._compile.side_effect=RuntimeError("bad clay shader")
        with self.assertRaisesRegex(RuntimeError,"bad clay"):
            kernel.accumulate(self.image,self.cam,samples=2)
        self.gpu._compile.side_effect=lambda source:source
        with patch.object(self.hip,"hipModuleGetFunction",return_value=7):
            with self.assertRaisesRegex(RuntimeError,"HIP status 7"):
                kernel.run(self.image,self.cam)
        self.hip.hipMalloc.assert_not_called()
        self.assertEqual(self.unloaded,[2])
        self.cam[23]=0
        kernel.accumulate(self.image,self.cam,samples=1)
        self.cam[23]=1
        kernel.accumulate(self.image,self.cam,samples=1)
        self.assertEqual(self.launched,[10,30])
        kernel.close()
        self.assertCountEqual(self.unloaded,[2,3,1])

    def test_custom_shutter_uses_its_own_camera_layout(self):
        orbit=self.kernel(b"custom",b"orbit")
        cam=self.cam[:28]
        cam[25]=-0.1  # eye velocity, not a boulevard flag
        orbit.accumulate(self.image,cam,samples=2)
        city=self.kernel(self.source)
        for shader, short in ((orbit,cam[:21]),(city,cam),(city,self.cam)):
            with self.assertRaises(ValueError):
                shader.accumulate(self.image,short,samples=1)
        self.assertEqual(self.launched,[10,10])

    def test_resident_camera_and_unrelated_programs(self):
        def copy_flag(target,source,size,kind):
            if kind==2 and size==4:
                self.assertEqual(source.value,4096+23*4)
                target._obj.value=1.
            return 0
        self.hip.hipMemcpy.side_effect=copy_flag
        kernel=self.kernel(self.source)
        kernel.run(self.image,self.gpu.Resident(self.cam))
        self.cam[23]=1
        self.kernel(b"legacy").run(self.image,self.cam)
        camera=self.kernel(b"camera and search",b"camera")
        camera.run(self.image,self.cam)
        camera.run(self.image,self.cam,entry=b"metrics",groups=(1,1))
        self.assertEqual(self.launched,[20,30,40,41])
        self.assertEqual(self.loaded[2:],[b"legacy",b"camera and search"])
