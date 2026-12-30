"""Opt-in CPU backend for the city. Compilation is a separate, explicit command."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np


ROOT = Path(__file__).parent
_HEADER = b"""
#include <cmath>
#define __device__
#ifdef _WIN32
#define PF_EXPORT extern "C" __declspec(dllexport)
#else
#define PF_EXPORT extern "C" __attribute__((visibility("default")))
#endif
inline float rsqrtf(float x) { return 1.f / sqrtf(x); }
struct Pixel { int x, y; };
constexpr Pixel blockIdx = {0, 0}, blockDim = {1, 1};
"""
_ADAPTER = b"""
static_assert(sizeof(Basis) == 19 * sizeof(float) && alignof(Basis) == alignof(float),
              "Unexpected glass basis layout");
PF_EXPORT void pf_glass(float *out, const float *packed, const float *params,
    const float *spans, const float *beads, const float *irradiance, int start, int stop) {
    const int width = int(params[0]);
    for (int y = start; y < stop; ++y)
        for (int x = 0; x < width; ++x)
            camera({x,y},out,packed,params,spans,beads,irradiance);
}

PF_EXPORT void pf_dispatch(float *out, const float *nodes, const float *faces,
    const float *materials, const float *objects, const float *atlas,
    const float *lights, const float *rows, int stride, int samples, int start, int stop) {
    const int width = int(rows[0]);
    for (int y = start; y < stop; ++y)
        for (int x = 0; x < width; ++x)
            for (int s = 0; s < samples; ++s)
                metropolis({x,y},out,nodes,faces,materials,objects,atlas,lights,rows+s*stride);
}
"""


def _program(source):
    """Pass CPU pixel coordinates to both original HIP entry points."""
    body = source.replace(b"\r\n", b"\n")
    for name in (b"camera", b"metropolis"):
        entry = b'extern "C" __global__ void ' + name + b'('
        if body.count(entry) != 1:
            raise RuntimeError("Unsupported city shader layout")
        body = body.replace(entry, b"static inline void " + name + b"(Pixel threadIdx,")
    program = _HEADER + body + _ADAPTER
    return program, hashlib.sha256(program).hexdigest().encode("ascii")


def build(out):
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise FileExistsError(f"Choose an unused output filename: {out}")
    compiler = shutil.which("g++")
    if not compiler:
        raise RuntimeError("A local g++ compiler is required for this optional build")
    source = (ROOT/"camera.hip").read_bytes() + b"\n" + (ROOT/"metropolis.hip").read_bytes()
    program, tag = _program(source)
    program += b'PF_EXPORT const char *pf_version() { return "' + tag + b'"; }\n'
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        tmp = Path(folder)
        src = tmp/"city.cpp"
        lib = tmp/"city.bin"
        src.write_bytes(program)
        flags = ["-std=c++14", "-O3", "-march=native", "-fno-math-errno", "-shared"]
        flags += ["-static-libgcc", "-static-libstdc++"] if os.name == "nt" else ["-fPIC"]
        env = dict(os.environ, TMP=str(tmp), TEMP=str(tmp), TMPDIR=str(tmp))
        subprocess.run([compiler, *flags, str(src), "-o", str(lib)], env=env, check=True)
        with lib.open("rb") as reader, out.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
    return out


def _library_path():
    path = Path(os.environ.get("PUPILFORGE_NATIVE", ""))
    if not path.is_absolute() or not path.is_file():
        raise RuntimeError("Set PUPILFORGE_NATIVE to your absolute library path. "
                           "Build with python -m pupilforge.native build --out FILE")
    return path


def configured():
    """Only an explicit host path opts a city into native CPU fallback."""
    if not os.environ.get("PUPILFORGE_NATIVE"):
        return False
    _library_path()
    return True


def worker_count():
    """Respect the process CPU allowance and an optional lower host limit."""
    limit = os.environ.get("PUPILFORGE_THREADS", "32")
    if not (1 <= len(limit) <= 2 and limit.isascii() and limit.isdecimal()
            and 1 <= int(limit) <= 32):
        raise ValueError("PUPILFORGE_THREADS must be an integer from 1 to 32")
    available = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    if hasattr(os, "sched_getaffinity"):
        try:
            available = min(available, len(os.sched_getaffinity(0)) or 1)
        except OSError:
            pass
    return min(available, int(limit))


def Resident(data):
    return np.ascontiguousarray(data, dtype=np.float32)


class Kernel:
    """Accept trusted renderer-owned geometry, never arbitrary buffers from tools."""

    def __init__(self, source, name=b"metropolis"):
        if name != b"metropolis":
            raise ValueError("The native backend only implements the 3D city kernel")
        path = _library_path()
        workers = worker_count()
        _, tag = _program(source)
        self._module = ct.CDLL(str(path))
        try:
            version = self._module.pf_version
            version.restype = ct.c_char_p
            version.argtypes = []
            if version() != tag:
                raise RuntimeError("Native shader mismatch. Rebuild under a new filename.")
            self._dispatch = self._module.pf_dispatch
            self._glass = self._module.pf_glass
        except AttributeError as exc:
            raise RuntimeError("Not a PupilForge city library") from exc
        self._dispatch.argtypes = [ct.c_void_p]*8 + [ct.c_int]*4
        self._dispatch.restype = None
        self._glass.argtypes = [ct.c_void_p]*6 + [ct.c_int]*2
        self._glass.restype = None
        self.device = f"Native CPU ({workers} workers)" if workers > 1 else "Native CPU (1 worker)"
        self._pool = ThreadPoolExecutor(max_workers=workers)

    def close(self):
        self._pool.shutdown(wait=True)

    def _strips(self, kernel, arrays, *extra):
        pointers = [a.ctypes.data_as(ct.c_void_p) for a in arrays]
        height = arrays[0].shape[0]

        # CDLL releases the GIL. Disjoint strips avoid locks and preserve sample order.
        def strip(start):
            kernel(*pointers, *extra, start, min(start+4, height))

        for _ in self._pool.map(strip, range(0, height, 4)):
            pass
        return arrays[0]

    def glass(self, image, packed, params, spans, beads, irradiance):
        """Trace the city glass in linear RGB or bake its 19-channel search basis."""
        if (not isinstance(image, np.ndarray) or image.ndim != 3 or image.dtype != np.float32
                or not image.flags.carray):
            raise ValueError("Expected a writable, contiguous float32 glass target")
        h, w, channels = image.shape
        # View.at reads a bilinear footprint. Bound the shader's 32-bit index arithmetic.
        if not (2 <= h <= 8192 and 2 <= w <= 8192):
            raise ValueError("Invalid glass image dimensions")
        params = np.asarray(params)
        if params.ndim != 1 or params.size < 25:
            raise ValueError("Expected city glass camera parameters")
        # Pin layout, loop bounds and offsets while the GIL is released. Neither
        # supported mode uses the interactive display LUT following slot 24.
        p = np.array(params[:25], dtype=np.float32, copy=True)
        if (not np.isfinite(p).all() or (p[0], p[1]) != (w, h) or not 0 < p[15] <= 1e6
                or not 1 <= p[16] <= 4096 or p[16] != int(p[16]) or not 0 <= p[17] <= .01
                or p[18] not in (-1, -2) or p[22] not in (0, 2)):
            raise ValueError("Invalid city glass camera or mode")
        # The trace converts pupil intersections to integer grid coordinates.
        # Keep the driver clear of both pane planes, even at the pupil edge.
        x, y, z = p[3:6]
        if (np.abs(p[3:15]).max() > 4 or .75*(1.12-y)+.47*(.729-z) < .05
                or (p[18] == -2 and .634-x+.148*(.92-z) < .05)):
            raise ValueError("Expected a camera inside the city vehicle")
        bake = p[22] == 2
        packed, beads, irradiance = (np.require(a, np.float32, ["C", "A"])
                                     for a in (packed, beads, irradiance))
        if (channels != (19 if bake else 3) or packed.shape != (h, w, 4)
                or irradiance.shape != ((3, h, w, 3) if bake else (h, w, 3))
                or any(np.shares_memory(image, a) for a in (packed, beads, irradiance))):
            raise ValueError("Unexpected city glass layer layout or overlapping target")
        if not np.isfinite(packed).all() or not np.isfinite(irradiance).all():
            raise ValueError("Expected finite city glass inputs")
        offsets = np.array(spans, dtype=np.float32, copy=True, order="C")
        if (beads.ndim != 2 or beads.shape[1] != 8 or len(beads) > 2**24
                or offsets.shape != (256*160+1,) or offsets[0] != 0 or offsets[-1] != len(beads)
                or not np.all(offsets[1:] >= offsets[:-1]) or not np.all(offsets == np.floor(offsets))
                or not np.isfinite(beads).all() or not np.all(beads[:, 2:4] > 0)):
            raise ValueError("Invalid city glass bead grid")
        return self._strips(self._glass, (image, packed, p, offsets, beads, irradiance))

    def accumulate(self, image, *inputs, samples):
        if type(samples) is not int or not 1 <= samples <= 4096 or len(inputs) != 7:
            raise ValueError("Invalid native sample count or city inputs")
        nodes, faces, mats, objects, atlas, lights, cam = map(Resident, inputs)
        if (cam.ndim != 1 or cam.size < 30 or not np.isfinite(cam).all()
                or (cam[25]<0 and cam.size<70)
                or image.shape != (cam[1], cam[0], 4)
                or atlas.shape != (28 if cam[25]<0 else 16, 512, 512)
                or objects.shape != (cam[18], 12) or lights.shape != (cam[19], 10)
                or any(a.ndim != 2 or not len(a) or a.shape[1] != width
                       for a, width in ((nodes, 8), (faces, 24), (mats, 9)))):
            raise ValueError("Unexpected native city buffer layout")
        out = Resident(image)
        if not out.flags.writeable:
            raise ValueError("The native target must be writable")
        rows = np.tile(cam, (samples, 1))
        rows[:, 21] = np.arange(samples, dtype=np.float32)
        arrays = (out, nodes, faces, mats, objects, atlas, lights, rows)
        return self._strips(self._dispatch, arrays, cam.size, samples)


def main():
    parser = argparse.ArgumentParser(prog="python -m pupilforge.native")
    parser.add_argument("command", choices=["build"])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(build(args.out))
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
