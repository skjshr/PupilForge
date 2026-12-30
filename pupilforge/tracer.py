"""General scene ray dispatch. Both backends compile the same packaged shader."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes as ct
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import cv2 as cv
import numpy as np

from . import native


_ROOT = Path(__file__).parent
_ENTRY = b'extern "C" __global__ void trace('
_ADAPTER = b"""
PF_EXPORT void pf_trace(float *out, const float *nodes, const float *faces,
    const float *objects, const float *materials, const float *lights, const float *textures,
    const float *rows, int stride, int samples, int start, int stop) {
    const int width = int(rows[0]);
    for (int y = start; y < stop; ++y)
        for (int x = 0; x < width; ++x)
            for (int s = 0; s < samples; ++s)
                trace({x,y},out,nodes,faces,objects,materials,lights,textures,rows+s*stride);
}
"""


def source():
    """Assemble the shader before hashing, so a pattern edit invalidates both builds."""
    code = (_ROOT / "trace.hip").read_bytes()
    patterns = (_ROOT / "patterns.hip").read_bytes()
    if code.count(_ENTRY) != 1 or code.count(b"// PF_MATERIALS") != 1:
        raise RuntimeError("Unexpected scene shader layout")
    return code.replace(b"// PF_MATERIALS", patterns).replace(b"\r\n", b"\n")


def _program(code):
    body = code.replace(_ENTRY, b"static inline void trace(Pixel threadIdx,")
    program = native._HEADER + body + _ADAPTER
    tag = hashlib.sha256(program).hexdigest().encode("ascii")
    return program + b'PF_EXPORT const char *pf_trace_version() { return "' + tag + b'"; }\n', tag


def build(out):
    """Opt-in ahead-of-time CPU build. No compilation on import or at render time."""
    out = Path(out).absolute()
    if os.path.lexists(out):
        raise FileExistsError(f"Choose an unused output filename: {out}")
    compiler = shutil.which("g++")
    if not compiler:
        raise RuntimeError("Building the CPU scene tracer requires a local C++14 g++ compiler")
    program, _ = _program(source())
    flags = ["-std=c++14", "-O3", "-march=native", "-fno-math-errno", "-shared"]
    flags += ["-static-libgcc", "-static-libstdc++"] if os.name == "nt" else ["-fPIC"]
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        src, lib = Path(folder)/"trace.cpp", Path(folder)/"trace.bin"
        src.write_bytes(program)
        env = dict(os.environ, TMP=folder, TEMP=folder, TMPDIR=folder)
        subprocess.run([compiler, *flags, str(src), "-o", str(lib)], env=env, check=True)
        with lib.open("rb") as reader, out.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
    return out


class _Native(native.Kernel):
    """Share the city dispatcher's disjoint CPU strips and worker lifetime."""

    def __init__(self, code):
        path = Path(os.environ.get("PUPILFORGE_TRACER", ""))
        if not path.is_absolute() or not path.is_file():
            raise RuntimeError("Build with python -m pupilforge.tracer build --out FILE "
                               "and set PUPILFORGE_TRACER to the absolute library path.")
        workers = native.worker_count()
        self._module = ct.CDLL(str(path))
        try:
            version = self._module.pf_trace_version
            version.argtypes = []
            version.restype = ct.c_char_p
            if version() != _program(code)[1]:
                raise RuntimeError("Scene tracer shader mismatch. Rebuild under a new filename.")
            self._dispatch = self._module.pf_trace
        except AttributeError as exc:
            raise RuntimeError("Expected a PupilForge scene tracer library") from exc
        self._dispatch.argtypes = [ct.c_void_p]*8 + [ct.c_int]*4
        self._dispatch.restype = None
        self.device = f"Native CPU ({workers} workers)" if workers > 1 else "Native CPU (1 worker)"
        self._pool = ThreadPoolExecutor(max_workers=workers)

    def accumulate(self, image, *inputs, samples):
        cam = inputs[-1]
        rows = np.tile(cam, (samples, 1))
        rows[:, 21] = np.arange(samples, dtype=np.float32)
        arrays = (image, *inputs[:-1], rows)
        return self._strips(self._dispatch, arrays, cam.size, samples)


class Tracer:
    """Own a scene program. Inputs must come from the trusted scene compiler."""

    def __init__(self, backend="auto"):
        if backend not in ("auto", "hip", "native", "cpu"):
            raise ValueError("Unknown scene backend")
        code = source()
        self._kernel = None
        if backend in ("auto", "hip"):
            try:
                from .gpu import Kernel, Resident
                self._kernel = Kernel(code, b"trace")
            except (RuntimeError, ImportError, OSError, AttributeError, StopIteration) as exc:
                if backend == "hip":
                    raise RuntimeError(f"HIP unavailable: {exc}") from exc
        if self._kernel is None:
            self._kernel = _Native(code)
            self.backend = "native"
            self._resident = native.Resident
        else:
            self.backend = "hip"
            self._resident = Resident
        self.device = self._kernel.device

    def resident(self, data):
        """Upload persistent geometry once. The caller owns the returned allocation."""
        if self._kernel is None:
            raise RuntimeError("Tracer is closed")
        array = native.Resident(data)
        # Check in place. A mask the size of the whole texture atlas or
        # triangle table would compete with the resident copy for RAM.
        if not array.size or not cv.checkRange(array)[0]:
            raise ValueError("Empty or non-finite scene buffer")
        return self._resident(array)

    def render(self, nodes, faces, objects, materials, lights, textures, cam, samples):
        """Average sequential samples with one readback of linear RGB and distance (object slot + 1 on the ID pass)."""
        if self._kernel is None:
            raise RuntimeError("Tracer is closed")
        if type(samples) is not int or not 1 <= samples <= 4096:
            raise ValueError("Expected 1 to 4096 samples")
        cam = np.array(cam, dtype=np.float32, copy=True, order="C")
        if cam.ndim != 1 or cam.size < 42 or not np.isfinite(cam).all():
            raise ValueError("Expected a finite camera vector with a 42-float header")
        # A moving frame appends world-space angular velocity (rad/s) for
        # every instance. Validate the object count against the buffers below.
        if not ((cam[35] == 0 and cam.size == 42) or
                (cam[35] == 1 and cam.size == 42 + 3 * int(cam[18]))):
            raise ValueError("Invalid camera layout or instance angular velocities")
        width, height = map(int, cam[:2])
        if (width != cam[0] or height != cam[1] or min(width, height) < 1
                or width * height > 2**26):
            raise ValueError("Invalid scene dimensions")
        if self.backend == "native":
            # A raw float64 or strided array would otherwise reach the
            # external float-pointer ABI without any conversion.
            nodes, faces, textures = map(native.Resident, (nodes, faces, textures))
        objects, materials, lights = map(native.Resident, (objects, materials, lights))
        if (any(len(a.shape) != 2 or not a.shape[0] or a.shape[1] != stride
                for a, stride in ((nodes,8),(faces,24),(objects,20),(materials,16),(lights,8)))
                or len(textures.shape) != 1 or not textures.shape[0]
                or objects.shape[0] != cam[18] or cam[19] < 0
                or cam[19] != int(cam[19]) or max(1, int(cam[19])) != lights.shape[0]
                or not all(np.isfinite(a).all() for a in (objects, materials, lights))):
            raise ValueError("Invalid scene buffer layout")
        cam[23] = samples
        out = np.empty((height, width, 4), dtype=np.float32)
        self._kernel.accumulate(out, nodes, faces, objects, materials, lights, textures, cam,
                                samples=samples)
        out /= samples
        if not cv.checkRange(out)[0]:
            raise RuntimeError("Non-finite scene radiance or distance")
        return out

    def close(self):
        if self._kernel is not None:
            self._kernel.close()
            self._kernel = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def main():
    parser = argparse.ArgumentParser(prog="python -m pupilforge.tracer")
    parser.add_argument("command", choices=["build"])
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(build(args.out))
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
