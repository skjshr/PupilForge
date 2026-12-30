"""Depth-guided denoising for the display preview, independent of the backend."""
from math import sqrt

import cv2 as cv
import numpy as np


def filter_rgb(rgb, depth, samples):
    """Filter RGB8 using the tracer's primary distance in metres (zero for sky).

    Operate on display colours only. Keep linear buffers, debug passes and
    high-sample frames available to the caller unchanged.
    """
    if samples < 1:
        raise ValueError("Expected a positive sample count")
    if rgb.dtype != np.uint8 or rgb.shape != (*depth.shape, 3) or depth.ndim != 2:
        raise ValueError("Expected H x W x 3 RGB8 with matching H x W depth")
    if samples > 64 or depth.size <= 1:
        return rgb

    # One-pixel support keeps small glints apart. The range bandwidth follows
    # Monte Carlo standard deviation, tapering further as texture resolves.
    sigma = 250. / sqrt(samples * (1. + samples / 36.))
    out = cv.bilateralFilter(rgb, 3, sigma, .9)

    # Sample only the distance plane of the strided RGBA accumulation.
    # Limit the cost of building a guide for large previews. A 2:1 jump
    # protects occlusion boundaries across both macro and landscape scales.
    step = 1 if depth.size < 32768 else (2 if depth.size < 131072 else 4)
    z = np.ascontiguousarray(depth[::step, ::step], dtype=np.float32)
    near = cv.erode(z, None)
    far = cv.dilate(z, None)
    edge = cv.compare(near, cv.multiply(far, .5), cv.CMP_LT)
    if samples <= 8:
        # Misses contribute zero to the mean distance. At low sample counts,
        # locking a sky transition would preserve jagged coverage noise.
        cv.bitwise_and(edge, cv.compare(near, 0., cv.CMP_GT), dst=edge)
    if cv.countNonZero(edge):
        if step > 1:
            edge = cv.resize(edge, rgb.shape[1::-1], interpolation=cv.INTER_NEAREST)
        cv.copyTo(rgb, edge, out)
    return out
