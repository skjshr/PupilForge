"""Minimal HIPRTC driver. Reuse installed Windows ROCm SDK from system Python."""
from collections import OrderedDict
from contextlib import contextmanager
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

# A float4 sum and a one-byte asphalt mask per pixel, up to one proof sheet.
_ROAD_FRAMES = 3
_ROAD_BYTES = _ROAD_FRAMES * 1920 * 1080 * 17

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

    def with_rows(self, start, stop, data):
        """Return a new buffer replacing [start, stop), uploading only data."""
        if (len(self.shape)!=2 or not self.shape[1] or not self.ptr
                or type(start) is not int or type(stop) is not int
                or not 0<=start<stop<=self.shape[0]
                or not isinstance(data,np.ndarray) or data.dtype!=np.float32
                or not data.flags.c_contiguous or data.shape[1:]!=self.shape[1:]):
            raise ValueError("Invalid resident row replacement")
        stride=self.shape[1]*data.itemsize
        prefix=start*stride
        suffix=(self.shape[0]-stop)*stride
        result=Resident.__new__(Resident)
        result.nbytes=prefix+data.nbytes+suffix
        if not result.nbytes:
            raise ValueError("Resident row replacement would leave an empty buffer")
        result.shape=(result.nbytes//stride,self.shape[1])
        dest=Ptr()
        check(hip.hipMalloc(ct.byref(dest),ct.c_size_t(result.nbytes)))
        try:
            if prefix:
                check(hip.hipMemcpy(dest,self.ptr,ct.c_size_t(prefix),3))
            if data.nbytes:
                check(hip.hipMemcpy(Ptr(dest.value+prefix),Ptr(data.ctypes.data),ct.c_size_t(data.nbytes),1))
            if suffix:
                check(hip.hipMemcpy(Ptr(dest.value+prefix+data.nbytes),
                                    Ptr(self.ptr.value+stop*stride),ct.c_size_t(suffix),3))
        except BaseException:
            hip.hipFree(dest)
            raise
        # Transfer ownership only after all three regions are complete.
        result.ptr=dest
        return result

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
        self._road_supported=False
        self._road_active=False
        self._road_frames=OrderedDict()
        self._clay_source=None
        self._clay_module,self._clay_fn=Ptr(),Ptr()
        if self._city_camera and b"PF_LIT_ONLY" in source and b"PF_CLAY_ONLY" in source:
            # Freeze both programs at the same revision, including during a hot swap.
            self._clay_source=b"#define PF_CLAY_ONLY 1\n#line 1\n"+source
            self._road_supported=b"PF_ROAD_PREVIEW" in source
            if self._road_supported:
                source=b"#define PF_ROAD_PREVIEW 1\n"+source
            source=b"#define PF_LIT_ONLY 1\n#line 1\n"+source
        self.module,self.fn=_load_module(source,name)

    def close(self):
        self.clear_road_previews()
        if self._clay_module:
            check(hip.hipModuleUnload(self._clay_module))
            self._clay_module,self._clay_fn=Ptr(),Ptr()
        if self.module:
            check(hip.hipModuleUnload(self.module))
            self.module,self.fn=Ptr(),Ptr()
        self._clay_source=None

    @contextmanager
    def road_preview(self):
        """Reuse non-road samples across previews of deterministic city poses.

        Only road, pavement and road_pass may vary without a full trace.
        Clear the saved poses after any edit to resident geometry or textures.
        """
        previous=self._road_active
        self._road_active=self._road_supported
        try:
            yield self
        finally:
            self._road_active=previous

    def clear_road_previews(self):
        while self._road_frames:
            ptr,_=self._road_frames.popitem()[1]
            check(hip.hipFree(ptr))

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
        if self._city_camera and (cam.size < 30 or (cam[25] < 0 and cam.size < 70)):
            raise ValueError("Incomplete city camera parameters")
        # Upload all camera rows once. A different device pointer per dispatch
        # avoids tiny host writes and stream barriers between shutter samples.
        rows = np.zeros((samples,(cam.size+7)//8*8),dtype=np.float32)
        rows[:,:cam.size] = cam
        rows[:,21] = np.arange(samples,dtype=np.float32)
        if self._road_active and cam.size==70 and cam[25]<0 and not cam[23]:
            size=image.shape[0]*image.shape[1]*17
            if size<=_ROAD_BYTES:
                return self._road_trace(image,inputs[:-1],rows,size)
        if self._road_supported and cam[17] in (1,2):
            rows[:,17]=0
        return self._launch(image,(*inputs[:-1],rows),None,None,rows)

    def _road_trace(self,image,inputs,rows,size):
        # The frame time also determines the steering grip. Static meshes
        # and atlas stay resident, object transforms and lights are per-pose.
        pose=rows[0].copy()
        pose[[16,24,63]]=0
        key=(len(rows),pose.tobytes(),*(x if isinstance(x,Resident) else
             np.ascontiguousarray(x,np.float32).tobytes() for x in inputs))
        frames=self._road_frames
        saved=frames.pop(key,None)
        if saved is None:
            while len(frames)>=_ROAD_FRAMES or size+sum(n for _,n in frames.values())>_ROAD_BYTES:
                old,_=frames.popitem(last=False)[1]
                check(hip.hipFree(old))
            ptr=Ptr()
            check(hip.hipMalloc(ct.byref(ptr),ct.c_size_t(size)))
            rows[:,17]=1
        else:
            ptr,_=saved
            rows[:,17]=2
        try:
            result=self._launch(image,(*inputs,rows),None,None,rows,output=ptr)
            frames[key]=(ptr,size)
            return result
        except BaseException:
            # A partially overwritten sum must never serve another preview.
            hip.hipFree(ptr)
            raise

    def _launch(self, image, inputs, entry, groups, rows=None, *, output=None):
        h,w = image.shape[:2]
        arrays = [x if isinstance(x,Resident) else np.ascontiguousarray(x,np.float32) for x in (image,*inputs)]
        fn=self._function(entry,arrays[-1])
        if self._road_supported and rows is None and fn.value==self.fn.value:
            # Direct run() has no storage after the float4 output. Never
            # interpret a caller's camera as a request to read or write a mask.
            camera=arrays[-1]
            if isinstance(camera,Resident):
                host=np.empty(camera.nbytes//4,np.float32)
                check(hip.hipMemcpy(Ptr(host.ctypes.data),camera.ptr,ct.c_size_t(camera.nbytes),2))
                camera=host
            if camera.flat[17] in (1,2):
                arrays[-1]=camera.copy()
                arrays[-1].flat[17]=0
        mem = []
        allocated = []
        try:
            for i,x in enumerate(arrays):
                if i==0 and output is not None:
                    mem.append(output)
                    continue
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
