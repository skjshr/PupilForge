"""Bake a world-space two-bone solve to editable Studio rotation keys."""
from time import perf_counter

import numpy as np

from . import deform, shapes, tracks
from .physics import _angles
from .stage import number


def _points(keys, frames, label):
    if (not isinstance(keys, list) or not keys or len(keys) > frames or
            any(not isinstance(k, dict) or set(k) != {"frame", "position"} for k in keys)
            or keys[0]["frame"] != 1):
        raise ValueError(f"{label} must contain frame and position keys starting at frame 1")
    channel = {"position": tracks._OBJECT["position"]}
    raw = tracks._channels({"keys": keys}, channel, frames, label)["position"]
    return np.broadcast_to(raw, (frames, 3))


def _trajectory(targets, contacts, frames):
    raw = _points(targets, frames, "targets")
    points = {k["frame"]: k["position"] for k in targets}
    held = np.zeros(frames, bool)
    sample = np.arange(frames)
    last = 0
    if not isinstance(contacts, list) or len(contacts) > frames:
        raise ValueError("Expected contacts as a list of [start,end] intervals")
    for span in contacts:
        if type(span) not in (tuple, list) or len(span) != 2:
            raise ValueError("Expected [start,end] for a contact")
        start = number(span[0], last + 1, frames, "contact start", True)
        last = number(span[1], start, frames, "contact end", True)
        held[start-1:last] = True
        sample[start-1:last] = start - 1
        # Fit the release from the held location instead of jumping back to
        # where the noisy tracker would have been on the following frame.
        for i in range(start + 1, last):
            points.pop(i, None)
        points[start] = points[last] = raw[start-1]
    position = tracks._sample(dict(sorted(points.items())), frames)
    return np.broadcast_to(position, raw.shape), held, sample


def _ancestors(table, name):
    chain = {}
    while name is not None:
        if (not isinstance(name, str) or not name or name in chain
                or not isinstance(table.get(name), dict)):
            raise ValueError("Unknown IK node or cyclic hierarchy")
        chain[name] = table[name]
        name = table[name].get("parent")
    return list(reversed(chain.values()))


def _chain(document, names, mesh, frames):
    objects = document.get("objects")
    if not isinstance(objects, dict) or not 1 <= len(objects) <= 1024:
        raise ValueError("Expected scene objects")
    if any(not isinstance(n, str) or not n for n in names) or len(set(names)) != 3:
        raise ValueError("Expected three distinct IK node names")
    table = objects
    nodes = _ancestors(objects, mesh if mesh is not None else names[-1])
    split = len(nodes)
    if mesh is not None:
        data = nodes[-1].get("deform")
        if nodes[-1].get("shape") != "mesh" or not isinstance(data, dict):
            raise ValueError("IK mesh requires deform.joints")
        table = deform._named(data, "joints")
        nodes += _ancestors(table, names[-1])
    if (any(not isinstance(table.get(n), dict) for n in names)
            or any(table[b].get("parent") != a for a, b in zip(names, names[1:]))):
        raise ValueError("Expected the direct parent chain root -> joint -> tip")

    # A mesh pivot lives in bind space. Differences between consecutive
    # pivots act like object-local offsets, including above the solved chain.
    p = np.zeros((frames, 3))
    r = np.broadcast_to(np.eye(3), (frames, 3, 3))
    scale = np.ones((frames, 1))
    pivot = np.zeros(3)
    positions, rotations, offsets = [], [], []
    for i,node in enumerate(nodes):
        if i < split:
            channels = tracks._channels(node, tracks._OBJECT, frames, "IK object")
            offset = channels["position"]
        else:
            track = {k:v for k,v in node.items() if k not in ("parent", "pivot")}
            channels = tracks._channels(track, deform._JOINT, frames, "IK joint")
            bind = shapes._vector(node, "pivot")
            offset = channels["position"] + bind - pivot
            pivot = bind
        if i == len(nodes) - 3:
            parent = r
        displacement = offset * scale
        p = p + (r @ displacement[..., None])[..., 0]
        r = r @ tracks._rotate(channels["rotation"])
        if "scale" in channels:
            scale = scale * channels["scale"].reshape(-1, 1)
        if np.any((scale < 1.e-6) | (scale > 1.e6)) or np.max(np.abs(p)) > 1.e7:
            raise ValueError("IK transform exceeds scene limits")
        if i >= len(nodes) - 3:
            positions.append(p)
            rotations.append(r)
            offsets.append(displacement)
    return table, parent, positions, rotations, offsets[1:]


def _unit(v):
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    if np.any(length < 1.e-9):
        raise ValueError("IK needs nonzero bone lengths and pole direction")
    return v / length


def _perpendicular(axis, hint):
    side = hint - (hint * axis).sum(axis=-1, keepdims=True) * axis
    bad = np.linalg.norm(side, axis=1) < 1.e-7
    if bad.any():
        a = axis[bad]
        fallback = np.eye(3)[np.argmin(abs(a), axis=1)]
        side[bad] = fallback - (fallback*a).sum(axis=1, keepdims=True)*a
    return _unit(side)


def _basis(axis, normal):
    return np.stack((axis, np.cross(normal, axis), normal), axis=-1)


def _axes(reach, initial, pole):
    # A coincident target has no preferred direction. Keep the last good axis.
    index = np.arange(len(reach))
    valid = np.linalg.norm(reach, axis=1) > 1.e-9
    prior = np.maximum.accumulate(np.where(valid, index+1, 0))
    axis = _unit(np.vstack([initial, reach])[prior])
    normal = np.cross(pole, axis)
    valid = np.linalg.norm(normal, axis=1) > 1.e-6
    if not valid.all():
        # At a pole singularity borrow the last good plane, or look ahead
        # when starting on the pole. Use a stable fallback for a parallel shot.
        source = np.maximum.accumulate(np.where(valid, index, valid.argmax()))
        normal = _perpendicular(axis, normal[source])
    else:
        normal = _unit(normal)
    # When crossing the pole, preserve the continuous bend branch instead of
    # flipping the elbow to the opposite side of the target path in one frame.
    flipped = (normal[1:]*normal[:-1]).sum(axis=1) < 0
    nearby = (axis[1:]*axis[:-1]).sum(axis=1) > 0
    normal[1:] *= np.cumprod(np.where(flipped & nearby, -1., 1.))[:,None]
    return axis, normal


def _solve(positions, rotations, offsets, target, pole, limits, sample):
    base, elbow, end = positions
    upper, lower = offsets
    a, b = (np.linalg.norm(v, axis=1, keepdims=True) for v in offsets)
    first, second = _unit(upper), _unit(lower)
    reach = target - base
    locked = sample != np.arange(len(sample))
    if locked.any():
        # If the first requested plant is unreachable, pin the closest point
        # actually reached. Don't slide toward the impossible mark on release.
        size = np.linalg.norm(reach, axis=1, keepdims=True)
        far, near = [np.sqrt((a-b)**2 + 4*a*b*np.cos(t*.5)**2) for t in np.radians(limits)]
        axis, _ = _axes(reach, elbow[0]-base[0], pole)
        anchor = base + axis*size.clip(near, far)
        reach[locked] = anchor[sample[locked]] - base[locked]
    distance = np.linalg.norm(reach, axis=1, keepdims=True)
    axis, normal = _axes(reach, elbow[0]-base[0], pole)
    lateral = np.cross(axis, normal)
    cosine = (distance**2 - a*a - b*b)/(2*a*b)
    bend = np.arccos(cosine.clip(-1., 1.)).clip(*np.radians(limits))
    # Resolve the triangle in the target plane without dividing by a zero reach.
    actual = np.sqrt((a-b)**2 + 4*a*b*np.cos(bend*.5)**2)
    alpha = np.arctan2(b*np.sin(bend), a+b*np.cos(bend))
    alpha[actual < 1.e-10] = np.pi*.5
    desired = [np.cos(t)*axis + np.sin(t)*lateral for t in (alpha, alpha-bend)]

    # Establish one local hinge axis from the initial bend and reuse it, so
    # both segments rotate in the same plane without rolling independently.
    hinge = np.cross(_unit(elbow[0]-base[0]), _unit(end[0]-elbow[0]))
    if np.linalg.norm(hinge) < 1.e-6:
        hinge = np.cross(pole[0], _unit(elbow[0]-base[0]))
    hinge = normal[0] if np.linalg.norm(hinge) < 1.e-6 else _unit(hinge)
    world = []
    for old, local, direction in zip(rotations, (first, second), desired):
        local_hinge = _perpendicular(local, old[0].T @ hinge)
        world.append(_basis(direction, normal) @ _basis(local, local_hinge).transpose(0,2,1))
    return world, base + actual*axis


def bake(document, *, root, joint, tip, targets, pole, contacts=None, flexion=None, mesh=None):
    """Bake an object chain or a mesh joint chain. See docs/ik.md for units."""
    start = perf_counter()
    if not isinstance(document, dict):
        raise ValueError("Expected a scene document")
    frames = number(document.get("frames",96), 3, 2400, "frames", True)
    names = (root, joint, tip)
    limits = [0, 180] if flexion is None else flexion
    if type(limits) not in (tuple, list) or len(limits) != 2:
        raise ValueError("Expected flexion as [minimum,maximum] in degrees")
    number(limits[0], 0, 180, "minimum flexion")
    number(limits[1], limits[0], 180, "maximum flexion")
    target, held, sample = _trajectory(targets, [] if contacts is None else contacts, frames)
    table, parent, positions, rotations, offsets = _chain(document, names, mesh, frames)
    if isinstance(pole, list) and pole and isinstance(pole[0], dict):
        pole = _unit(_points(pole, frames, "pole") - positions[0])
    else:
        pole = np.broadcast_to(_unit(shapes._vector({"pole": pole}, "pole")), (frames, 3))
    world, reached = _solve(positions, rotations, offsets, target, pole, limits, sample)
    world.append(rotations[-1][sample])
    local = np.stack([before.transpose(0,2,1) @ after
                      for before, after in zip([parent, *world], world)], axis=1)
    old_keys = [{k["frame"]:k for k in table[n].get("keys", [])} for n in names]
    edits = {n:{"keys":[]} for n in names}
    angles = np.zeros((3,3))
    for f, bases in enumerate(local, 1):
        angles = _angles(bases, angles)
        for n, original, xyz in zip(names, old_keys, angles):
            key = dict(original.get(f, {}), frame=f, rotation=xyz.tolist())
            edits[n]["keys"].append(key)
    if mesh is not None:
        edits = {mesh:{"deform":{"joints":edits}}}
    error = np.linalg.norm(reached - target, axis=1)
    drift = np.linalg.norm(reached - reached[sample], axis=1)
    stats = dict(frames=frames, root=root, joint=joint, tip=tip, mesh=mesh,
                 contact_frames=int(held.sum()), clamped_frames=int((error > 1.e-7).sum()),
                 max_error_m=float(error.max()), max_slip_m=float(drift.max()),
                 ms=round(1000*(perf_counter()-start), 2))
    return {"objects":edits}, stats
