"""Minimal HIPRTC driver. Reuse installed Windows ROCm SDK from system Python."""
import ctypes as ct
from functools import lru_cache
import os
from pathlib import Path
import numpy as np

import sys
import sysconfig


def sdk_path():
    candidates = [
        Path(sysconfig.get_path("purelib")) / "_rocm_sdk_core/bin",
        Path(sys.base_prefix) / "Lib/site-packages/_rocm_sdk_core/bin",
    ]
    if "ROCM_BIN" in os.environ:
        candidates.insert(0, Path(os.environ["ROCM_BIN"]))
    for directory in candidates:
        if (directory / "amdhip64_7.dll").is_file() and any(directory.glob("hiprtc0*.dll")):
            return directory.resolve()
    raise RuntimeError("HIP requires Windows ROCm 7. Set ROCM_BIN to its bin directory or use --backend cpu.")


bin_dir = sdk_path()
dll_dir = os.add_dll_directory(str(bin_dir))
hip = ct.CDLL(str(bin_dir/"amdhip64_7.dll"))
rtc = ct.CDLL(str(next(bin_dir.glob("hiprtc0*.dll"))))
Ptr = ct.c_void_p
Int = ct.c_int

def check(code):
    if code:
        raise RuntimeError(f"HIP status {code}")


@lru_cache(maxsize=4)
def _compile(source):
    """Keep lit, clay, windshield and search programs within one worker."""
    pr = Ptr()
    check(rtc.hiprtcCreateProgram(ct.byref(pr),source,b"camera.hip",0,None,None))
    try:
        args = (ct.c_char_p*2)(b"--offload-arch=gfx1201",b"-O3")
        rc = rtc.hiprtcCompileProgram(pr,len(args),args)
        size = ct.c_size_t()
        if rc:
            check(rtc.hiprtcGetProgramLogSize(pr,ct.byref(size)))
            buf = ct.create_string_buffer(size.value)
            check(rtc.hiprtcGetProgramLog(pr,buf))
            raise RuntimeError(buf.value.decode("utf-8","replace"))
        check(rtc.hiprtcGetCodeSize(pr,ct.byref(size)))
        code = ct.create_string_buffer(size.value)
        check(rtc.hiprtcGetCode(pr,code))
        return code
    finally:
        rtc.hiprtcDestroyProgram(ct.byref(pr))


def _load_module(source,name):
    code = _compile(source)
    module,fn = Ptr(),Ptr()
    check(hip.hipModuleLoadData(ct.byref(module),code))
    try:
        check(hip.hipModuleGetFunction(ct.byref(fn),module,name))
    except BaseException:
        check(hip.hipModuleUnload(module))
        raise
    return module,fn


class Resident:
    """Own a contiguous float32 buffer on the device."""
    def __init__(self, data):
        array=np.ascontiguousarray(data,np.float32)
        self.ptr=Ptr()
        self.nbytes=array.nbytes
        self.shape=array.shape
        check(hip.hipMalloc(ct.byref(self.ptr),ct.c_size_t(self.nbytes)))
        check(hip.hipMemcpy(self.ptr,Ptr(array.ctypes.data),ct.c_size_t(self.nbytes),1))

    def write_rows(self, start, data):
        """Replace a contiguous range of faces before dispatching the next frame."""
        if (type(start) is not int or start < 0 or len(self.shape)!=2
                or data.dtype!=np.float32 or not data.flags.c_contiguous
                or data.shape[1:]!=self.shape[1:] or start+len(data)>self.shape[0]):
            raise ValueError("Invalid resident buffer update")
        dest=Ptr(self.ptr.value+start*self.shape[1]*4)
        check(hip.hipMemcpy(dest,Ptr(data.ctypes.data),ct.c_size_t(data.nbytes),1))

    def __del__(self):
        if getattr(self,'ptr',None):
            hip.hipFree(self.ptr)

class Kernel:
    def __init__(self, source, name=b"camera"):
        check(hip.hipInit(0))
        check(hip.hipSetDevice(0))
        label = ct.create_string_buffer(256)
        check(hip.hipDeviceGetName(label,256,0))
        self.device = label.value.decode("utf-8", "replace")
        if b"RX 9070 XT" not in label.value:
            raise RuntimeError("Expected RX 9070 XT at device 0, use --backend cpu")
        source=bytes(source)
        self._city_camera = name == b"metropolis"
        self._clay_source=None
        self._clay_module,self._clay_fn=Ptr(),Ptr()
        if name==b"metropolis" and b"PF_LIT_ONLY" in source and b"PF_CLAY_ONLY" in source:
            # Freeze both programs at the same revision, including during a hot swap.
            self._clay_source=b"#define PF_CLAY_ONLY 1\n#line 1\n"+source
            source=b"#define PF_LIT_ONLY 1\n#line 1\n"+source
        self.module,self.fn=_load_module(source,name)

    def close(self):
        if self._clay_module:
            check(hip.hipModuleUnload(self._clay_module))
            self._clay_module,self._clay_fn=Ptr(),Ptr()
        if self.module:
            check(hip.hipModuleUnload(self.module))
            self.module,self.fn=Ptr(),Ptr()
        self._clay_source=None

    def _function(self,entry,camera):
        if not self.module:
            raise RuntimeError("Kernel is closed")
        if self._clay_source is not None and (not entry or entry==b"metropolis"):
            # accumulate() passes host rows with the same mode for every sample.
            # Low-level run() can also supply a resident camera buffer.
            if camera.nbytes<24*4:
                raise ValueError("Missing city camera mode")
            if isinstance(camera,Resident):
                flag=ct.c_float()
                check(hip.hipMemcpy(ct.byref(flag),Ptr(camera.ptr.value+23*4),ct.sizeof(flag),2))
                clay=flag.value
            else:
                clay=camera.flat[23]
            if clay:
                if not self._clay_module:
                    self._clay_module,self._clay_fn=_load_module(self._clay_source,b"metropolis")
                return self._clay_fn
            return self.fn
        if entry:
            fn=Ptr()
            check(hip.hipModuleGetFunction(ct.byref(fn),self.module,entry))
            return fn
        return self.fn

    def run(self, image, *inputs, entry=None, groups=None):
        return self._launch(image,inputs,entry,groups)

    def accumulate(self, image, *inputs, samples):
        """Return a float4 sum with one download. The kernel must assign the
        first sample, then add each subsequent sample in the same output buffer.
        The final argument is a camera vector with the sample index at slot 21.
        """
        if type(samples) is not int or samples < 1:
            raise ValueError("Expected a positive sample count")
        cam = np.asarray(inputs[-1],dtype=np.float32)
        if cam.ndim != 1 or cam.size < 22 or image.shape != (cam[1],cam[0],4):
            raise ValueError("Camera dimensions must match a float4 target and include a sample slot")
        # Only metropolis stores a signed road radius at slot 25. Other
        # shaders can use the same single-download path with a custom tail.
        if self._city_camera and (cam.size < 30 or (cam[25] < 0 and cam.size < 67)):
            raise ValueError("Incomplete city camera parameters")
        # Upload all camera rows once. A different device pointer per dispatch
        # avoids tiny host writes and stream barriers between shutter samples.
        rows = np.zeros((samples,(cam.size+7)//8*8),dtype=np.float32)
        rows[:,:cam.size] = cam
        rows[:,21] = np.arange(samples,dtype=np.float32)
        return self._launch(image,(*inputs[:-1],rows),None,None,rows)

    def _launch(self, image, inputs, entry, groups, rows=None):
        h,w = image.shape[:2]
        arrays = [x if isinstance(x,Resident) else np.ascontiguousarray(x,np.float32) for x in (image,*inputs)]
        fn=self._function(entry,arrays[-1])
        mem = []
        allocated = []
        try:
            for i,x in enumerate(arrays):
                if isinstance(x,Resident):
                    mem.append(x.ptr)
                    continue
                p = Ptr()
                check(hip.hipMalloc(ct.byref(p),ct.c_size_t(x.nbytes)))
                allocated.append(p)
                mem.append(p)
                if i:
                    check(hip.hipMemcpy(p,Ptr(x.ctypes.data),ct.c_size_t(x.nbytes),1))
            if rows is not None:
                # Keep the allocation's base pointer unchanged for hipFree.
                base = mem[-1].value
                mem[-1] = Ptr(base)
            args = (Ptr*len(mem))(*(ct.addressof(x) for x in mem))
            # One 32-lane wave per tile for the city ray tracer. Keep the
            # original grouping for optics, including explicit search grids.
            bx,by=(8,4) if rows is not None else (16,8)
            gx,gy=groups or ((w+bx-1)//bx,(h+by-1)//by)
            for sample in range(1 if rows is None else len(rows)):
                if rows is not None:
                    mem[-1].value = base + sample*rows.strides[0]
                check(hip.hipModuleLaunchKernel(fn,gx,gy,1,bx,by,1,0,None,args,None))
            check(hip.hipDeviceSynchronize())
            check(hip.hipMemcpy(Ptr(arrays[0].ctypes.data),mem[0],ct.c_size_t(arrays[0].nbytes),2))
            return arrays[0]
        finally:
            for x in allocated:
                hip.hipFree(x)
