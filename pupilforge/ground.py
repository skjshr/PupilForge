"""Seat a tracked subject on a horizontal plane, preserving its ray or XY path."""

import numpy as np

from . import stage, tracks


def extent(obj, pose):
    """Analytic world-Z support radius of each oriented primitive."""
    basis, scale = pose[:, 12:15], pose[:, 18]
    if obj["shape"] == "box":
        # A rounded box is a smaller box plus a spherical offset.
        bevel = obj.get("bevel", 0.)
        core = np.asarray(obj["size"]) * .5 - bevel
        return (np.abs(basis) @ core + bevel) * scale
    if obj["shape"] == "mesh" and "vertices" in obj and "deform" not in obj:
        # An asymmetric mesh need not have its origin halfway up its bounds.
        points = np.asarray(obj["vertices"],dtype=float)
        # Stage may contain large imported meshes. Bound the projection scratch.
        low = np.full(len(pose),np.inf)
        for i in range(0,len(points),4096):
            low = np.minimum(low,np.min(basis @ points[i:i+4096].T,axis=1))
        return -low*scale
    if obj["shape"] == "sphere":
        radii = obj["radii"] if "radii" in obj else obj["radius"]
        return np.linalg.norm(basis * radii, axis=1) * scale
    return None


def _keys(obj, count, indices, positions):
    """Preserve other channels and the original samples outside the window."""
    keys = {k["frame"]: k.copy() for k in obj.get("keys", [])}
    points = {1: obj.get("position", [0., 0., 0.])}
    points.update((f, k["position"]) for f, k in keys.items() if "position" in k)
    wanted = np.broadcast_to(tracks._sample(points, count), (count, 3)).copy()
    wanted[indices] = positions

    # Keep two neighbouring samples on either side for cubic tangents. Long
    # holds and constant-velocity tracks usually need no further samples.
    for i in range(max(0, indices[0]-2), min(count, indices[-1]+3)):
        points[i+1] = wanted[i].tolist()
    actual = tracks._sample(dict(sorted(points.items())), count)
    if not np.allclose(actual, wanted, atol=1.e-10, rtol=1.e-12):
        # Splitting a curved Hermite interval can affect distant tangents.
        # Bake moving samples (at most Stage's 2400 frames), skipping holds.
        changing = np.any(np.diff(wanted, axis=0) != 0., axis=1)
        for i in np.flatnonzero(np.r_[changing, False] | np.r_[False, changing]):
            points[int(i)+1] = wanted[i].tolist()
    for f, position in points.items():
        keys.setdefault(f, {"frame": f})["position"] = position
    return [keys[f] for f in sorted(keys)]


def project(shot, subject, frames, floor, *, vertical=False):
    """Return position keys for continuous contact at the requested shutter centres.

    Default projection stays on the viewing ray. Vertical projection keeps
    world XY when depth is poorly constrained by a near-horizontal ray.
    """
    objects = shot.document["objects"]
    if not isinstance(subject, str) or subject not in objects:
        raise ValueError("Expected a named subject")
    stage.number(floor, -1.e7, 1.e7, "floor")
    if (not isinstance(frames, (list, tuple)) or not 1 <= len(frames) <= shot.frames
            or any(type(f) is not int or not 1 <= f <= shot.frames for f in frames)
            or any(a+1 != b for a, b in zip(frames, frames[1:]))):
        raise ValueError("Ground contact needs consecutive scene frames")
    obj = objects[subject]
    indices = np.arange(frames[0]-1, frames[-1])
    pose = shot.poses[indices, list(objects).index(subject)].astype(float)
    radius = extent(obj, pose)
    if radius is None:
        raise ValueError("Ground contact needs a box, sphere, ellipsoid or rigid inline mesh")
    z = floor + radius
    cam = shot.cameras[indices].astype(float)
    eye = cam[:, 3:6]
    ray = pose[:, 3:6] - eye
    depth = np.sum(ray * cam[:, 12:15], axis=1)
    if np.any(depth <= 1.e-6):
        raise ValueError("Ground contact needs centres in front of the camera")

    # Float32 poses need a small tolerance for replay of an accepted patch.
    moved = ~np.isclose(pose[:, 5], z, atol=2.e-7, rtol=2.e-7)
    if not moved.any():
        return {}
    indices = indices[moved]
    if vertical:
        centres = pose[moved, 3:6].copy()
        centres[:, 2] = z[moved]
    else:
        if np.any(np.abs(ray[moved, 2]) <= 1.e-8 * depth[moved]):
            raise ValueError("Viewing ray is parallel to the contact plane")
        t = (z[moved] - eye[moved, 2]) / ray[moved, 2]
        centres = eye[moved] + t[:, None] * ray[moved]
    forward = np.sum((centres - eye[moved]) * cam[moved, 12:15], axis=1)
    if np.any(forward <= 1.e-6) or np.max(np.abs(centres)) > tracks._POS[1]:
        raise ValueError("No forward ground intersection within scene bounds")

    if "parent" in obj:
        root = shot.poses[indices, list(objects).index(obj["parent"])].astype(float)
        local = (centres - root[:, 3:6]) / root[:, 18:19]
        centres = np.linalg.solve(root[:, 6:15].reshape(-1, 3, 3), local[..., None])[..., 0]
        if np.max(np.abs(centres)) > tracks._POS[1]:
            raise ValueError("Ground intersection exceeds parent-local bounds")
    keys = _keys(obj, shot.frames, indices, centres)
    return {"objects": {subject: {"keys": keys}}}
