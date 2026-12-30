"""One-way contact coupling from baked sphere motion to linear water waves.

The resting water plane detects entry. Neither buoyancy nor drag changes
the supplied motion. Contacts wholly between two baked poses are unresolved.
"""
from heapq import merge
from math import dist

import numpy as np

from .tracks import _FPS


def _spheres(objects, edits, names):
    for name in sorted(set(names).intersection(edits)):
        obj = objects.get(name, {})
        if obj.get("shape") != "sphere" or "parent" in obj:
            continue
        radius = obj.get("radius")
        if "radii" in obj:
            if len(set(obj["radii"])) != 1:
                continue
            radius = obj["radii"][0]
        keys = edits[name].get("keys", [])
        if radius is None or len(keys) < 2:
            continue
        scale = obj.get("scale", 1.)
        # physics.bake supplies one complete position per frame.
        path = np.array([k["position"] for k in keys], dtype=float)
        radii = np.array([radius*k.get("scale", scale) for k in keys])
        yield name, keys, path, radii


def _entries(surface, name, keys, path, radii):
    origin = np.asarray(surface.get("position", [0., 0., 0.]))
    scale = surface.get("scale", 1.)
    half = np.asarray(surface["size"])*.5
    gap = path[:, 2] - origin[2] - radii
    # Include a grazing landing held exactly tangent by a solid collider.
    hit = (gap[:-1] > 1.e-9) & (gap[1:] <= 1.e-9)
    for i in np.flatnonzero(hit):
        a, b = path[i], path[i+1]
        frame = keys[i+1]["frame"]
        speed = float((a[2]-b[2])*_FPS/(frame-keys[i]["frame"]))
        if speed <= 0.:
            continue
        t = min(1., gap[i]/(gap[i]-gap[i+1]))
        xy = (a[:2] + t*(b[:2]-a[:2]) - origin[:2])/scale
        if np.any(abs(xy) > half):
            continue
        radius = float((radii[i] + t*(radii[i+1]-radii[i]))/scale)
        yield frame, name, xy.tolist(), speed, radius


def impacts(document, body_patch, names):
    """Return a water-only merge patch and events, without mutating inputs.

    Consider root spheres and static horizontal root surfaces. Keep manual
    sources first, then the earliest distinct entries up to the water limit.
    Event speed is world m/s. Source parameters use the patch's local units.
    """
    objects = document["objects"]
    spheres = list(_spheres(objects, body_patch["objects"], names))
    changes, events = {}, []
    for label, surface in objects.items():
        if (surface.get("shape") != "water" or "parent" in surface
                or surface.get("keys") or any(surface.get("rotation", []))
                or label in body_patch["objects"]):
            continue
        sources = list(surface.get("ripples", []))
        if len(sources) >= 64:
            continue
        flows = (_entries(surface, *sphere) for sphere in spheres)
        for frame, name, position, speed, radius in merge(*flows):
            if any(s["frame"] == frame and dist(s["position"], position) <= 1.e-6
                   for s in sources):
                continue
            # A Gaussian footprint narrower than the ball and a fraction of
            # its downward speed approximate the initial displaced water.
            source = dict(frame=frame, position=position,
                          radius=min(min(surface["size"]), max(1.e-6, .6*radius)),
                          velocity=-min(10., .23*speed/surface.get("scale", 1.)))
            sources.append(source)
            events.append(dict(source, body=name, water=label, speed=speed))
            changes[label] = dict(ripples=sources)
            if len(sources) == 64:
                break
    events.sort(key=lambda e: (e["frame"], e["water"], e["body"]))
    return {"objects": changes}, events
