"""Replayable, isolated motion trials on the resident 3D boulevard."""
from collections import OrderedDict
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from math import atan, cos, degrees, sin
from time import perf_counter
from types import SimpleNamespace

import numpy as np

from . import BOULEVARD_FRAMES, dynamics, tuning


@lru_cache(maxsize=12)
def _trajectory(key):
    # No camera buffers or images. A small table allows arbitrary seeks and
    # replay of the selected trajectory without re-running all candidates.
    columns = {k: v[0] for k, v in dynamics.simulate(**dict(key)).items()}
    columns["travel"] = columns["distance"] - columns["distance"][0]
    for source, name in (("steering", "rate"), ("pitch", "nod"), ("roll", "bank"),
                         ("lift", "bounce"), ("yaw", "turn")):
        columns[name] = np.gradient(columns[source]) * 24.
    signature = sha256(np.stack(list(columns.values())).astype("<f4").tobytes()).hexdigest()
    states = tuple(SimpleNamespace(**dict(zip(columns, row))) for row in zip(*columns.values()))
    return states, signature


def to_vehicle(objects, lights, state):
    """Map the exterior into car space. Never move the wheel relative to the dash."""
    c, s = cos(state.yaw), sin(state.yaw)
    def rotate(x, y):
        return c*x - s*y, s*x + c*y

    # Interior, instruments, rubber blades and steering shaft stay local.
    outside = (objects[:,11] != -3) & (objects[:,11] != -5)
    outside[:2] = False
    body = outside & (objects[:,11] != -2)
    objects[outside,3], objects[outside,4] = rotate(
        objects[outside,3]-state.lateral, objects[outside,4])
    objects[body,6], objects[body,7] = rotate(objects[body,6], objects[body,7])
    objects[outside & ~body,8] += state.yaw
    # Subtract lateral camera slip during the shutter, in addition to the
    # forward velocity already present in the ray generation kernel.
    vx, vy = rotate(objects[outside,10], objects[outside,9])
    slip = state.speed * sin(state.slip)
    objects[outside,10], objects[outside,9] = vx-slip, vy
    city = lights[:-2]
    city[:,0], city[:,1] = rotate(city[:,0]-state.lateral, city[:,1])
    vx, vy = rotate(city[:,8], city[:,9])
    city[:,8], city[:,9] = vx-slip, vy
    city[city[:,7] > 4.,7] += state.yaw


def suspension(cam, motion, state):
    """Approximate the seated head's response, including shutter-time movement."""
    c, s = cos(state.pitch), sin(state.pitch)
    a, b = cos(state.roll), sin(state.roll)
    axes = cam[6:15].reshape(3,3)
    axes[:] = axes @ np.array([[a,0,-b],[b*s,c,a*s],[b*c,-s,a*c]])
    cam[5] += state.lift
    motion[:3] += (state.nod, state.bank, -state.turn)
    motion[5] += state.bounce


@contextmanager
def trial(engine, drive):
    """Temporarily swap motion and render caches, even on a failed request."""
    params = tuning.settings(drive)
    states, signature = _trajectory(tuple(sorted(params.items())))
    original = engine.world.drive
    saved = {k:getattr(engine,k) for k in (
        "inputs","bases","device_bases","_motion_proof","_full_proof",
        "_use_road_cache","revision","anchor")}
    try:
        engine.world.drive = states
        engine.inputs, engine.bases, engine.device_bases = OrderedDict(), OrderedDict(), OrderedDict()
        engine._motion_proof = engine._full_proof = None
        engine._use_road_cache = False
        engine.revision = sha256((engine.revision+signature).encode()).hexdigest()[:16]
        yield params
    finally:
        engine.world.drive = original
        vars(engine).update(saved)


def compare(engine, drive=None, count=256, rounds=3, values=None):
    """Select in RAM, then render both takes at the SAME times on one worker."""
    start = perf_counter()
    opt = engine.settings({} if values is None else values)
    result = tuning.tune(drive, count, rounds)
    points = set(result["frames"])
    for key in ("before","after"):
        points.update(item["frame"] for item in result[key]["failures"].values())
    worst = result["before"]["worst_frame"] or 178
    # See adjacent frames AND unrelated parts of the shot. A dynamic
    # excursion alone cannot predict flicker, bad framing or a dark cabin.
    peaks = [worst] + [item["frame"] for report in ("before","after")
                       for item in result[report]["failures"].values()]
    ordered = [*peaks, *sorted(points)]
    ordered.extend(n + step for n in peaks for step in (-1,1))
    ordered.extend((24,63,98,145,182,192,1,90,110,41,122,135,75))
    frames = sorted(list(dict.fromkeys(n for n in ordered if 1 <= n <= BOULEVARD_FRAMES))[:12])
    rows = []
    for name in ("baseline","drive"):
        with trial(engine, result[name]):
            if rows and result["baseline"] == result["drive"]:
                image = rows[0]
            else:
                meta, image = engine.preview(values=opt, frames=frames, quality="motion")
            result["baseline_revision" if name=="baseline" else "revision"] = engine.revision
            rows.append(image)
    # Keep each image measurement tied to a replayable frame. Adjacent
    # deltas flag cuts or sudden motion for inspection, not photorealism.
    grid = meta["grid"]
    def tiles(image):
        return image.reshape(grid["rows"],grid["height"],grid["columns"],grid["width"],3).swapaxes(
            1,2).reshape(-1,grid["height"],grid["width"],3)[:len(frames)].astype("i2")
    a,b = map(tiles, rows)
    delta = np.abs(b-a).mean(axis=(1,2,3))
    result["image_review"] = [
        dict(frame=f,change=round(float(delta[i]),3),
             adjacent_mae=[round(float(np.abs(x[i]-x[i-1]).mean()),3) for x in (a,b)]
             if i and frames[i-1]+1==f else None)
        for i,f in enumerate(frames)]
    f = .515 * opt["lens"]
    result.update(frames=frames,grid=meta["grid"],values=opt,glass="clear" if engine.clear_city else "wet",
                  sensor_fov_deg=[round(degrees(2*atan(a/f)),2) for a in (9/32,.5)],
                  mean_abs_rgb=float(delta.mean()), status="unresolved" if result["after"]["failures"] else "review",
                  simulation_ms=result.pop("ms"),total_ms=round(1000*(perf_counter()-start),2))
    return result, np.vstack(rows)
