"""Use actual primary hits to check and adjust the framing of named geometry."""
from math import atan, degrees, radians, tan
from time import perf_counter

import numpy as np

from .stage import number
from .studio import _frames, _sheet


def _observe(studio, shot, frames, indices, height, fill):
    stats = []
    for n in frames:
        # No supersampling, shutter blur or depth of field in this ID pass.
        hits = studio._linear(shot, n, height, 1, "id")[:, :, 3]
        y, x = np.nonzero(np.isin(hits, indices + 1))
        row = dict(frame=n, pixels=int(len(x)), bounds=None, touches_edge=False)
        if x.size:
            w = hits.shape[1]
            bounds = [float(x.min()/w), float(y.min()/height),
                      float((x.max()+1)/w), float((y.max()+1)/height)]
            row.update(bounds=bounds, touches_edge=(0. in bounds or 1. in bounds))
        stats.append(row)
    boxes = [r["bounds"] for r in stats if r["bounds"]]
    loss = 4*(len(frames)-len(boxes)) + sum(r["touches_edge"] for r in stats)
    span = max((max(x1-x0, y1-y0) for x0,y0,x1,y1 in boxes), default=0.)
    loss += abs(span-fill) + sum(abs(x0+x1-1)+abs(y0+y1-1)
                                for x0,y0,x1,y1 in boxes)/(2*len(frames))
    return dict(observations=stats, span=span, loss=loss, height=height)


def _reframe(shot, facts, indices, fill):
    # Apply the same focal length ratio over the track, preserving an authored
    # zoom. Correct the aim at sampled times. Never move the camera or subject.
    camera = shot.document.get("camera", {})
    keys = {k["frame"]: dict(k) for k in camera.get("keys", [])}
    ratio = min(2.5, max(.35, facts["span"]/fill)) if facts["span"] else 1.
    if any(r["touches_edge"] for r in facts["observations"]):
        ratio = max(1.3, ratio)

    def zoom(value):
        return min(145., max(5., degrees(2*atan(tan(.5*radians(value))*ratio))))

    for k in keys.values():
        if "fov" in k:
            k["fov"] = zoom(k["fov"])
    for row in facts["observations"]:
        n = row["frame"]
        cam = shot.cameras[n-1].astype(float)
        if row["bounds"]:
            x0,y0,x1,y1 = row["bounds"]
            shift = ((x0+x1-1)*shot.width(facts["height"])/facts["height"]*cam[6:9]
                     + (1-y0-y1)*cam[9:12])/(2*cam[15])
            ray = cam[12:15]+shift
            target = cam[3:6]+ray/np.linalg.norm(ray)*cam[17]
        else:
            # Reacquire a subject outside the view from its world-space pivot.
            target = shot.poses[n-1,indices,3:6].mean(axis=0)
        keys.setdefault(n, {"frame":n})["target"] = target.tolist()
    return {"camera":{"keys":[keys[n] for n in sorted(keys)],
                      "fov":zoom(camera.get("fov", 55.))}}


def compose(studio, subjects, *, frames=None, fill=.65, revision=None):
    """Fit the largest visible span over a few frames. Leave approval to the caller."""
    start = perf_counter()
    studio._check(revision)
    number(fill, .05, .95, "subject fill")
    base = studio.active
    names = list(base.document["objects"])
    if (not isinstance(subjects, list) or not 1<=len(subjects)<=128
            or any(not isinstance(s,str) or s not in names for s in subjects)):
        raise ValueError("Choose 1..128 object names from describe")
    indices = np.array([names.index(s) for s in subjects])
    frames = _frames(frames, base.frames, 4)
    def inspect(shot, height):
        return _observe(studio, shot, frames, indices, height, fill)

    best, patch = base, {}
    facts = inspect(base, 128)
    for _ in range(4):
        try:
            change = _reframe(best, facts, indices, fill)
            trial = studio._candidate(change)
        except ValueError:
            # A subject pivot can coincide with the eye or camera up axis.
            break
        check = inspect(trial, 128)
        if check["loss"] >= facts["loss"]-.002:
            break
        best, patch, facts = trial, change, check
    before = inspect(base, 320)
    after = inspect(best, 320) if patch else before
    if (after["loss"] >= before["loss"]-.002 or
            any(a["pixels"] and not b["pixels"] for a,b in
                zip(before["observations"], after["observations"]))):
        best, patch, after = base, {}, before
    rows = [list(studio._sequence(shot, frames, 320, 6, cache=True)) for shot in (base,best)]
    return dict(**studio.info(), subjects=subjects, frames=frames, fill=fill, patch=patch,
                before=before, after=after, candidate_revision=best.revision,
                needs_review=True, status="review" if patch else "baseline retained",
                ms=round(1000*(perf_counter()-start),2)), _sheet(rows)
