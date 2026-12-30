"""Read an explicit local reference on the renderer's 1-based 24 fps timeline."""

from collections import OrderedDict
from fractions import Fraction
import hashlib
import math
from pathlib import Path

import cv2 as cv
import numpy as np


_CACHE_BYTES = 32 * 1024 * 1024
_MAX_PIXELS = 8_400_000


class Reference:
    """One host-selected image or constant-frame-rate MP4, decoded on demand.

    A still is valid at any positive frame. Video samples use the source frame
    covering the start of each output interval. Only one source frame and a
    bounded LRU of read-only RGB8 views are kept, independent of duration.
    """

    def __init__(self, path: str | Path):
        self._cap = None
        self._image = None
        self._index = -1
        self._cache = OrderedDict()
        self._bytes = 0
        self._closed = False
        self._fps = self._frames = None
        try:
            self._open(Path(path))
        except (TypeError, OSError, RuntimeError, cv.error, OverflowError):
            self.close()
            raise ValueError("Cannot open local reference media") from None
        except ValueError:
            self.close()
            raise

    def _open(self, path):
        if path.anchor.startswith(("\\\\", "//")) or not path.is_file():
            raise ValueError("Reference must be a local file")
        ext = path.suffix.lower()
        with path.open("rb") as stream:
            magic = stream.read(8)
            stream.seek(0)
            if ext == ".mp4" and magic[4:] == b"ftyp":
                # Hash in chunks so an ID remains stable across renames.
                digest = hashlib.sha256()
                for block in iter(lambda: stream.read(1 << 20), b""):
                    digest.update(block)
                self._id = digest.hexdigest()[:16]
            elif ((ext in (".jpg", ".jpeg") and magic.startswith(b"\xff\xd8\xff"))
                  or (ext == ".png" and magic == b"\x89PNG\r\n\x1a\n")):
                data = stream.read((32 << 20) + 1)
                if len(data) > 32 << 20:
                    raise ValueError("Reference image exceeds 32 MiB")
                self._id = hashlib.sha256(data).hexdigest()[:16]
                self._image = cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_COLOR)
                if self._image is None or self._image.size > 3 * 24_000_000:
                    raise ValueError("Invalid reference image or more than 24 MP")
                self._height, self._width = self._image.shape[:2]
                return
            else:
                raise ValueError("Reference must be a JPEG, PNG or MP4")

        self._cap = cap = cv.VideoCapture(str(path.resolve()), cv.CAP_FFMPEG,
                                          [cv.CAP_PROP_N_THREADS, 1])
        if not cap.isOpened():
            raise ValueError("Could not decode MP4 reference")
        self._width = int(cap.get(cv.CAP_PROP_FRAME_WIDTH))
        self._height = int(cap.get(cv.CAP_PROP_FRAME_HEIGHT))
        if min(self._width, self._height) < 1 or self._width * self._height > _MAX_PIXELS:
            raise ValueError("Invalid video dimensions or more than 8.4 MP")
        self._fps = cap.get(cv.CAP_PROP_FPS)
        count = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
        if not 0.001 <= self._fps <= 1000 or count <= 0:
            raise ValueError("Reference requires a known frame rate and length")
        self._step = Fraction(self._fps).limit_denominator(1_000_000) / 24
        self._frames = math.ceil(count / self._step)

    def info(self) -> dict:
        """Report original fps and the length at 24 fps without a file path."""
        return {"kind": "still" if self._frames is None else "video",
                "width": self._width, "height": self._height,
                "fps": self._fps, "frames": self._frames, "id": self._id}

    def capture_time(self, n):
        """Exposure time of the actual source sample decoded for scene frame n."""
        if self._frames is None or type(n) is not int or not 1<=n<=self._frames:
            raise ValueError("Expected a reference video frame")
        return int((n-1)*self._step) / self._fps

    def _decode(self, index):
        cap = self._cap
        if cap is None or index == self._index:
            return self._image
        # A failed grab/read leaves the decoder cursor undefined. Seek again
        # next time, even if the next request is for the very first sample.
        gap = index - self._index if self._index is not None else 0
        self._index = None
        self._image = None
        try:
            if gap <= 0 or gap > 24:
                if not cap.set(cv.CAP_PROP_POS_FRAMES, index):
                    raise ValueError("Could not seek reference video")
            else:
                for _ in range(gap - 1):
                    if not cap.grab():
                        raise ValueError("Reference video ended early")
            ok, image = cap.read()
        except cv.error:
            raise ValueError("Could not decode reference video frame") from None
        if not ok or image is None or image.shape != (self._height, self._width, 3):
            raise ValueError("Reference video ended early or changed dimensions")
        self._index, self._image = index, image
        return image

    def frame(self, n: int, width: int, height: int) -> np.ndarray:
        """Center-crop to the target aspect before resampling, without stretching."""
        if self._closed:
            raise ValueError("Reference is closed")
        if any(type(v) is not int or v <= 0 for v in (n, width, height)):
            raise ValueError("Frame number and dimensions must be positive integers")
        if width * height > _MAX_PIXELS:
            raise ValueError("Requested reference frame exceeds 8.4 MP")
        if self._frames is not None and n > self._frames:
            raise ValueError(f"Reference only has {self._frames} frames at 24 fps")
        index = 0 if self._frames is None else int((n - 1) * self._step)
        key = index, width, height
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]

        source = self._decode(index)
        sw, sh = self._width, self._height
        cw = min(sw, max(1, round(sh * width / height)))
        ch = min(sh, max(1, round(sw * height / width)))
        x, y = (sw - cw) // 2, (sh - ch) // 2
        crop = source[y:y + ch, x:x + cw]
        if (cw, ch) != (width, height):
            method = cv.INTER_AREA if cw > width or ch > height else cv.INTER_LANCZOS4
            crop = cv.resize(crop, (width, height), interpolation=method)
        rgb = cv.cvtColor(crop, cv.COLOR_BGR2RGB)
        rgb.setflags(write=False)
        while self._cache and (len(self._cache) >= 32 or self._bytes + rgb.nbytes > _CACHE_BYTES):
            self._bytes -= self._cache.popitem(last=False)[1].nbytes
        if rgb.nbytes <= _CACHE_BYTES:
            self._cache[key] = rgb
            self._bytes += rgb.nbytes
        return rgb

    def close(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self._image = None
        self._cache.clear()
        self._bytes = 0
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
