"""Single-pass visual triage for rendered RGB sequences. No files or model required."""
from collections import deque
from time import perf_counter

import cv2 as cv
import numpy as np


def scan(frames, *, first=1):
    """Consume an iterable of consecutive RGB8 frames and return (report, proof).

    The caller may reuse the input buffer. Each proof row contains a three-frame
    window around a measured peak, including a transition at either boundary.
    A large difference can be intentional. Nothing here certifies realism.
    """
    if type(first) is not int or first < 1:
        raise ValueError("First frame must be a positive integer")
    recent = deque(maxlen=3)
    peaks = {}
    count = duplicates = 0
    shape = None

    def record(kind, value, frame, **detail):
        if kind in peaks and value <= peaks[kind][0]:
            return
        ids = [n for n, _, _ in recent]
        event = dict(metric=kind, value=round(float(value), 4), frame=frame,
                     frames=ids, **detail)
        peaks[kind] = value, event, tuple(im for _, im, _ in recent)

    def exposure(frame, image):
        luma = cv.cvtColor(image, cv.COLOR_RGB2GRAY)
        dark = float((luma <= 3).mean())
        white = float((luma >= 252).mean())
        record("extreme_luma", dark + white, frame, dark=round(dark,6), white=round(white,6))

    for n, rgb in enumerate(frames, first):
        if (not isinstance(rgb, np.ndarray) or rgb.ndim != 3 or rgb.shape[2] != 3
                or rgb.dtype != np.uint8 or min(rgb.shape[:2]) < 1):
            raise ValueError("Expected RGB uint8 frames with three channels")
        if shape is None:
            shape = rgb.shape
            scale = min(1., 320 / max(shape))
            size = tuple(max(1, round(x * scale)) for x in shape[1::-1])
        if shape != rgb.shape:
            raise ValueError("Frame dimensions changed during review")
        image = cv.resize(rgb, size, interpolation=cv.INTER_AREA)
        gray = cv.cvtColor(image, cv.COLOR_RGB2GRAY)
        # Average into a small grid before looking for one-frame spikes.
        # This suppresses grain and retains small flashes lost in a global mean.
        light = cv.resize(gray, (12, 12), interpolation=cv.INTER_AREA).astype("i2")
        recent.append((n, image, light))
        count += 1
        if count < 3:
            continue
        (i, a, x), (j, b, y), (k, c, z) = recent
        # Delay scoring the centre until the next frame is available.
        change = cv.absdiff(a, b)
        record("change", change.mean(), j)
        duplicates += int(not change.any())
        # Distance outside the interval between the two neighbouring exposures.
        pulse = np.maximum(y - np.maximum(x, z), np.minimum(x, z) - y)
        row, col = np.unravel_index(pulse.argmax(), pulse.shape)
        record("local_pulse", max(0, int(pulse[row, col])), j,
               grid_xy=[int(col), int(row)])
        if count == 3:
            exposure(i, a)
        exposure(j, b)
    if count < 3:
        raise ValueError("Review requires at least three consecutive frames")
    change = cv.absdiff(b, c)
    record("change", change.mean(), k)
    duplicates += int(not change.any())
    exposure(k, c)
    events = [item[1] for item in peaks.values()]
    sheet = np.vstack([np.hstack(item[2]) for item in peaks.values()])
    return dict(window=[first, first + count - 1], scanned=count, events=events,
                tile_size=list(size), adjacent_identical=duplicates, needs_review=True), sheet


def window_bounds(window, last):
    if window is None:
        return 1, last
    if (not isinstance(window, list) or len(window) != 2 or
            any(type(n) is not int for n in window) or
            not 1 <= window[0] <= window[1] - 2 <= last - 2):
        raise ValueError(f"Expected an inclusive window of at least three frames in 1..{last}")
    return tuple(window)


def review(engine, values=None, window=None):
    """Trace every time in a window, independently of the physics shortlist."""
    start = perf_counter()
    first, last = window_bounds(window, engine.max_frame)
    opt = engine.settings({} if values is None else values)
    height = 320 if engine.world else 640

    def sequence():
        if engine.world and engine.backend == "hip":
            # The next GPU trace overlaps CPU development. Limit the number
            # of finished thumbnails while leaving the held preview untouched.
            from .sensor import develop
            for n in range(first, last+1, 12):
                span = range(n, min(n+12, last+1))
                yield from engine._preview_batch(
                    span, height, opt, lambda i, rgb, lights: develop(rgb, lights, i, opt))
        else:
            for n in range(first, last+1):
                yield engine.render(n, opt, height)

    report, proof = scan(sequence(), first=first)
    report.update(engine.info(), values=opt, render_height=height,
                  ms=round(1000*(perf_counter()-start), 2))
    if engine.world:
        report["glass"] = "clear" if engine.clear_city else "wet"
    return report, proof


def video(path):
    """Check an existing trusted local MP4. No renderer or GPU is started."""
    from pathlib import Path
    start = perf_counter()
    src = Path(path).resolve(strict=True)
    if not src.is_file() or src.suffix.lower() != ".mp4":
        raise ValueError("Expected a local MP4")
    with src.open("rb") as stream:
        if stream.read(8)[4:] != b"ftyp":
            raise ValueError("Expected an MP4 file type box")
    cap = cv.VideoCapture(str(src), cv.CAP_FFMPEG)
    try:
        if not cap.isOpened():
            raise ValueError("Cannot decode MP4 with this OpenCV build")
        size = [int(cap.get(prop)) for prop in (cv.CAP_PROP_FRAME_WIDTH,cv.CAP_PROP_FRAME_HEIGHT)]
        expected = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv.CAP_PROP_FPS)
        def decoded():
            while True:
                ok, bgr = cap.read()
                if not ok:
                    break
                yield cv.cvtColor(bgr, cv.COLOR_BGR2RGB)
        report,proof = scan(decoded())
        if expected > 0 and report["scanned"] != expected:
            raise ValueError(f"Decoded {report['scanned']} of {expected} reported frames")
        report.update(source_size=size, fps=fps if np.isfinite(fps) and fps>0 else None,
                      ms=round(1000*(perf_counter()-start),2))
        return report,proof
    finally:
        cap.release()
