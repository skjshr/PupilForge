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
    """Pass CPU pixel coordinates to the original HIP entry point."""
    common, _, rest = source.replace(b"\r\n", b"\n").partition(b"struct View{")
    marker = b"// Per-model BLAS"
    entry = b'extern "C" __global__ void metropolis('
    if marker not in rest or rest.count(entry) != 1:
        raise RuntimeError("Unsupported city shader layout")
    body = rest[rest.index(marker):].replace(entry, b"static inline void metropolis(Pixel threadIdx,")
    program = _HEADER + common + body + _ADAPTER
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


def Resident(data):
    return np.ascontiguousarray(data, dtype=np.float32)


class Kernel:
    """Accept trusted renderer-owned geometry, never arbitrary buffers from tools."""

    def __init__(self, source, name=b"metropolis"):
        if name != b"metropolis":
            raise ValueError("The native backend only implements the 3D city kernel")
        path = Path(os.environ.get("PUPILFORGE_NATIVE", ""))
        if not path.is_absolute() or not path.is_file():
            raise RuntimeError("Set PUPILFORGE_NATIVE to your absolute library path. "
                               "Build with python -m pupilforge.native build --out FILE")
        _, tag = _program(source)
        self._module = ct.CDLL(str(path))
        try:
            version = self._module.pf_version
            version.restype = ct.c_char_p
            version.argtypes = []
            if version() != tag:
                raise RuntimeError("Native shader mismatch. Rebuild under a new filename.")
            self._dispatch = self._module.pf_dispatch
        except AttributeError as exc:
            raise RuntimeError("Not a PupilForge city library") from exc
        self._dispatch.argtypes = [ct.c_void_p]*8 + [ct.c_int]*4
        self._dispatch.restype = None
        workers = min(os.cpu_count() or 1, 32)
        self.device = f"Native CPU ({workers} workers)"
        self._pool = ThreadPoolExecutor(max_workers=workers)

    def close(self):
        self._pool.shutdown(wait=True)

    def accumulate(self, image, *inputs, samples):
        if type(samples) is not int or not 1 <= samples <= 4096 or len(inputs) != 7:
            raise ValueError("Invalid native sample count or city inputs")
        nodes, faces, mats, objects, atlas, lights, cam = map(Resident, inputs)
        if (cam.ndim != 1 or cam.size < 30 or not np.isfinite(cam).all()
                or (cam[25]<0 and cam.size<67)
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
        pointers = [a.ctypes.data_as(ct.c_void_p) for a in arrays]
        height = out.shape[0]

        # CDLL releases the GIL. Disjoint strips avoid locks and preserve sample order.
        def strip(start):
            self._dispatch(*pointers, cam.size, samples, start, min(start+4, height))

        for _ in self._pool.map(strip, range(0, height, 4)):
            pass
        return out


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
