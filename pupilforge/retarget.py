"""Fit sparse subject silhouettes by editing scene geometry and animation only."""

from dataclasses import dataclass

import cv2 as cv
import numpy as np

from . import tracks


@dataclass
class _Mask:
    area: float
    centre: np.ndarray
    covariance: np.ndarray
    angle: float
    elongated: bool
    clipped: bool


def _measure(mask):
    # Ignore isolated segmentation specks without discarding separate parts
    # of an articulated or partially occluded object.
    if mask.ndim != 2 or mask.dtype != np.bool_ or not mask.size:
        return None
    x0, y0, w, h = cv.boundingRect(mask.view("u1"))
    if w*h < 12:
        return None
    # Avoid allocating a full-resolution label map for distant subjects.
    crop = mask[y0:y0+h, x0:x0+w]
    _, labels, stats, _ = cv.connectedComponentsWithStats(crop.astype("u1"))
    sizes = stats[:, cv.CC_STAT_AREA]
    keep = sizes >= max(4, sizes[1:].max() * .025)
    keep[0] = False
    image = keep[labels].view("u1")
    m = cv.moments(image)
    area = m["m00"]
    if area < 12 or area > .94 * mask.size:
        return None
    centre = np.array([m["m10"], m["m01"]]) / area + [x0, y0]
    cov = np.array([[m["mu20"], m["mu11"]], [m["mu11"], m["mu02"]]]) / area
    # Account for the footprint of each pixel, including one-pixel-wide masks.
    cov += np.eye(2) / 12.
    x, y = cov[0, 0] - cov[1, 1], 2 * cov[0, 1]
    clipped = ((x0 == 0 and image[:, 0].any()) or (x0+w == mask.shape[1] and image[:, -1].any())
               or (y0 == 0 and image[0].any()) or (y0+h == mask.shape[0] and image[-1].any()))
    return _Mask(area, centre, cov, .5 * np.arctan2(y, x),
                 np.hypot(x, y) > .15 * np.trace(cov), clipped)


def _dimensions(spec):
    if spec["shape"] == "box":
        return np.array(spec["size"], float)
    if spec["shape"] == "sphere":
        return np.array(spec["radii"], float) if "radii" in spec else np.full(3, spec["radius"])
    return None


def _widths(a, b, axes, dimensions, box, turn):
    """One regularized log-size step with the camera and orientation held fixed."""
    # Undo the proposed in-plane turn before comparing directional spreads.
    c, s = np.cos(turn), np.sin(turn)
    undo = np.array([[c, s], [-s, c]])
    target = undo @ b.covariance @ undo.T
    directions = np.array([[1, 0], [0, 1], *axes.T])
    directions /= np.maximum(1.e-8, np.linalg.norm(directions, axis=1, keepdims=True))
    directions = directions[np.linalg.norm(directions, axis=1) > .99]
    source = np.sum((directions @ a.covariance) * directions, axis=1)
    goal = np.sum((directions @ target) * directions, axis=1)
    change = .5 * np.log(goal / source)
    # The projected support of a box adds its half-widths. An ellipsoid
    # adds squared radii in quadrature. Damping holds unseen axes at rest.
    weights = np.abs(directions @ axes * dimensions) ** (1 if box else 2)
    weights /= weights.sum(axis=1, keepdims=True)
    return np.linalg.solve(weights.T @ weights + .04 * np.eye(3), weights.T @ change)


def _euler_step(rotation, axis, turn):
    # Differential of the authored Rz Ry Rx order in parent space. Avoid
    # decomposing a matrix back to Euler angles and losing authored turns.
    _, y, z = np.radians(rotation)
    cy, sy, cz, sz = np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    jac = np.array([[cz*cy, -sz, 0.], [sz*cy, cz, 0.], [-sy, 0., 1.]])
    spin = np.linalg.solve(jac.T @ jac + .01 * np.eye(3), jac.T @ axis)
    return np.degrees(turn) * spin / max(1., np.linalg.norm(spin) / 1.5)


@dataclass
class _Fit:
    frame: int
    position: np.ndarray
    units_per_pixel: float
    rotation: np.ndarray
    uniform: float | None
    shape: np.ndarray | None
    residual: np.ndarray
    turn: float = 0.


def _fit(shot, frame, slot, parent, spec, track, a, b, height, step, previous):
    camera = shot.cameras[frame-1].astype(float)
    pose = shot.poses[frame-1, slot].astype(float)
    offset = pose[3:6] - camera[3:6]
    forward = camera[12:15]
    depth = offset @ forward
    if depth <= 1.e-6:
        return None
    plane = np.stack([camera[6:9], -camera[9:12]])
    basis, scale = np.eye(3), 1.
    if parent is not None:
        root = shot.poses[frame-1, parent].astype(float)
        basis, scale = root[6:15].reshape(3, 3), root[18]
    residual = (b.centre - a.centre) / height
    unit = depth / (height * camera[15] * scale)
    shift = (residual @ plane @ basis) * (height * unit)
    if a.clipped or b.clipped:
        return _Fit(frame, shift, unit, np.zeros(3), None, None, residual)

    # Perspective derivative includes the shift of an off-axis point when
    # the local axis also changes its distance to the camera.
    axes = (plane - np.outer(plane @ offset / depth, forward)) @ pose[6:15].reshape(3, 3)
    dimensions = _dimensions(spec)
    turn = 0.
    if b.elongated:
        if a.elongated:
            turn = b.angle - a.angle
        elif spec["shape"] == "sphere" and np.ptp(dimensions) == 0.:
            # A circle has no observable angle. Give the new ellipsoid the
            # closest strongly projected local axis, then fit its radii.
            candidates = axes[:, np.linalg.norm(axes, axis=0) > .6]
            angles = b.angle - np.arctan2(candidates[1], candidates[0])
            turn = angles[np.argmin(np.abs(np.sin(angles - previous)))]
    limit = np.radians(max(15., 48. - 8. * min(step, 5)))
    # Principal axes have no arrow. Choose the representative nearest the
    # previous estimate so a passage through vertical does not reverse spin.
    turn += np.pi * np.rint((previous - turn) / np.pi)
    turn = np.clip(turn, -limit, limit)
    spin = _euler_step(track["rotation"][frame-1], basis.T @ forward, turn)
    uniform = .5 * np.log(b.area / a.area)
    shape = np.full(3, uniform)
    if dimensions is not None and not (spec.get("shape") == "sphere"
                                      and "radius" in spec and not b.elongated):
        shape = _widths(a, b, axes, dimensions, spec["shape"] == "box", turn)
    return _Fit(frame, shift, unit, spin, uniform, shape, residual, turn)


def _knots(frames, values, tolerance):
    """Retain endpoints and sparse changes above the screen/angle tolerance."""
    indices = [0, len(frames)-1]
    while len(indices) < min(16, len(frames)):
        estimated = np.column_stack([np.interp(frames, frames[indices], col[indices])
                                     for col in values.T])
        error = np.linalg.norm(values - estimated, axis=1) / tolerance
        worst = int(np.argmax(error))
        if error[worst] <= 1.:
            break
        indices.append(worst)
        indices.sort()
    return indices


def _channel(edit, keys, name, original, frames, delta, tolerance):
    if np.all(np.linalg.norm(delta, axis=1) < tolerance * .1):
        return
    points = {1: delta[0]}
    if np.any(np.linalg.norm(delta - delta[0], axis=1) > tolerance):
        for i in _knots(frames, delta, tolerance):
            points[int(frames[i])] = delta[i]
    values = np.clip(original + tracks._sample(points, len(original)), *tracks._POS)
    if 1 not in keys or name not in keys[1]:
        edit[name] = values[0].tolist()
    for f in points.keys() - {1}:
        keys.setdefault(f, {"frame": f})[name] = values[f-1].tolist()
    for f, key in keys.items():
        if name in key:
            key[name] = values[f-1].tolist()


def _resize(edit, keys, spec, logs):
    if np.max(np.abs(logs)) < .003:
        return
    ratio = np.exp(np.clip(logs, -.65, .65))
    dimensions = _dimensions(spec)
    if dimensions is None:
        def scaled(value):
            return float(np.clip(value * ratio[0], 1.e-6, 1.e6))
        edit["scale"] = scaled(spec.get("scale", 1.))
        for key in keys.values():
            if "scale" in key:
                key["scale"] = scaled(key["scale"])
        return
    size = np.clip(dimensions * ratio, 1.e-6, 1.e6)
    if spec["shape"] == "box":
        edit["size"] = size.tolist()
        if spec.get("bevel", 0.) > size.min() / 2:
            edit["bevel"] = float(size.min() / 2)
    elif "radius" in spec and np.ptp(ratio) < .015:
        edit["radius"] = float(np.median(size))
    else:
        if "radius" in spec:
            edit["radius"] = None
        edit["radii"] = size.tolist()


def proposals(shot, subject, frames, actual, targets, step, *, grounded=False):
    """Return at most six (label, JSON merge patch) pairs for a fresh 3D trace.

    Only the supplied training frames determine the edits. Hold-out frames,
    collision constraints and the choice to accept a candidate belong to the caller.
    """
    objects = shot.document["objects"]
    if (not isinstance(subject, str) or subject not in objects or type(step) is not int
            or step < 0 or not len(frames) or len(frames) != len(actual)
            or len(frames) != len(targets)
            or any(type(f) is not int or not 1 <= f <= shot.frames for f in frames)
            or len(set(frames)) != len(frames)):
        return []
    spec = objects[subject]
    slot = list(objects).index(subject)
    parent = list(objects).index(spec["parent"]) if "parent" in spec else None
    track = tracks._channels(spec, tracks._OBJECT, shot.frames, "objects." + subject)
    for name in ("position", "rotation"):
        track[name] = np.broadcast_to(track[name], (shot.frames, 3))
    fits = []
    previous = 0.
    for frame, src, dst in sorted(zip(frames, actual, targets)):
        if not isinstance(src, np.ndarray) or not isinstance(dst, np.ndarray) or src.shape != dst.shape:
            continue
        a, b = _measure(src), _measure(dst)
        if a is None or b is None:
            continue
        fit = _fit(shot, frame, slot, parent, spec, track, a, b, src.shape[0], step, previous)
        if fit is not None:
            fits.append(fit)
            if fit.uniform is not None:
                previous = fit.turn
    if not fits:
        return []
    # Reject isolated, large jumps common when segmentation briefly locks
    # onto a different subject. Allow coherent motion over long distances.
    if len(fits) >= 3:
        residual = np.array([r.residual for r in fits])
        steps = np.linalg.norm(np.diff(residual, axis=0), axis=1)
        gap = np.linalg.norm(residual[2:] - residual[:-2], axis=1)
        isolated = np.minimum(steps[1:], steps[:-1]) > np.maximum(.22, gap * 3.)
        fits = [r for r, drop in zip(fits, [False, *isolated, False]) if not drop]
    times = np.array([r.frame for r in fits])
    pixel = np.array([r.units_per_pixel for r in fits])
    delta = np.array([r.position for r in fits])
    complete = [r for r in fits if r.uniform is not None]
    turn_times = np.array([r.frame for r in complete])
    turns = np.array([r.rotation for r in complete])
    uniform = np.full(3, np.median([r.uniform for r in complete])) if complete else np.zeros(3)
    shape = np.median([r.shape for r in complete], axis=0) if complete else uniform
    options = []
    variants = (
            ("silhouette", True, True, shape, 1.),
            ("trajectory", True, False, None, 1.),
            ("dimensions", False, False, shape, 1.),
            ("orientation", False, True, None, 1.),
            ("size + trajectory", True, False, uniform, 1.),
            ("damped silhouette", True, True, shape, .5))
    if grounded:
        # Preserve authored orientation. A perspective silhouette can be tilted
        # even when the object is upright. Fit smooth changes to existing motion
        # instead of turning segmentation noise into acceleration spikes.
        if len(times)>2:
            line = np.column_stack((np.ones(len(times)),times-times[0]))
            delta = line @ np.linalg.lstsq(line,delta,rcond=None)[0]
        variants = (("glide", True, False, None, 1.),
                    ("dimensions", False, False, shape, 1.),
                    ("dimensions + glide", True, False, shape, 1.),
                    ("size + glide", True, False, uniform, 1.),
                    ("damped glide", True, False, shape, .5))
    for label, move, spin, logs, gain in variants:
        edit = {}
        keys = {k["frame"]: k.copy() for k in spec.get("keys", [])}
        if move:
            _channel(edit, keys, "position", track["position"], times, gain * delta, pixel * .55)
        if spin and complete:
            _channel(edit, keys, "rotation", track["rotation"], turn_times, gain * turns, 1.)
        if logs is not None:
            _resize(edit, keys, spec, logs * gain)
        ordered = [keys[f] for f in sorted(keys)]
        if ordered != spec.get("keys", []):
            edit["keys"] = ordered
        patch = {"objects": {subject: edit}}
        if edit and all(patch != previous for _, previous in options):
            options.append((label, patch))
    return options
