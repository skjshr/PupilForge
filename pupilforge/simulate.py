"""Bake a dynamics proposal and compare it without committing the scene."""
import json
from time import perf_counter

from .stage import number
from .studio import _frames


_PATCH_LIMIT = 1024**2 - 4096
_FRACTURE = {"subject", "frame", "point", "impulse", "pieces", "seed", "mass",
             "spread", "restitution", "friction"}


def _budget(size):
    if size > _PATCH_LIMIT:
        raise ValueError("Motion patch exceeds the scene request budget. Shorten the shot "
                         "or use fewer bodies or fragments.")


def simulate(studio, *, bodies=None, fracture=None, frames=None, revision=None,
             gravity=None, floor=0., substeps=8, start_frame=1, water=False):
    """Return an ordinary scene merge patch and matched before/after evidence."""
    start = perf_counter()
    studio._check(revision)
    shot = studio.active
    if type(water) is not bool or (water and bodies is None):
        raise ValueError("Use water only with rigid bodies")
    if (bodies is None) == (fracture is None):
        raise ValueError("Choose exactly one of bodies or fracture")
    if frames is not None:
        frames = _frames(frames, shot.frames, 3)
    number(start_frame, 1, shot.frames, "start_frame", True)
    common = dict(floor=floor, substeps=substeps)
    if gravity is not None:
        common["gravity"] = gravity

    if bodies is not None:
        if not isinstance(bodies, dict) or not bodies:
            raise ValueError("Choose named scene objects in bodies")
        # Every moving body emits a position + rotation key at every frame.
        # Even a compact all-zero key needs over 48 bytes. Reject impossible
        # jobs before the solver spends time on thousands of substeps.
        moving = sum(isinstance(b, dict) and b.get("mass", 1) != 0 for b in bodies.values())
        _budget(moving * shot.frames * 48)
        from .physics import bake
        patch, stats = bake(shot.document, bodies=bodies, start_frame=start_frame, **common)
        if water:
            from .ripples import impacts
            from .stage import merged
            waves,events = impacts(shot.document,patch,[n for n,b in bodies.items() if b.get("mass",1)])
            patch = merged(patch,waves)
            stats["ripples"] = events
        mode = "bodies"
        if frames is None:
            first = min(start_frame, shot.frames-2)
            # Show the first impact when available, including late releases.
            middle = next((e["frame"] for e in stats.get("events", ())
                           if first < e["frame"] < shot.frames), (first+shot.frames)//2)
            frames = [first, middle, shot.frames]
    else:
        if (not isinstance(fracture, dict) or not {"subject", "frame"} <= fracture.keys()
                or fracture.keys() - _FRACTURE):
            raise ValueError("Use fracture with subject, frame and supported break settings")
        if start_frame != 1:
            raise ValueError("Use fracture.frame instead of start_frame for a break")
        pieces = number(fracture.get("pieces", 12), 2, 64, "pieces", True)
        _budget(pieces * shot.frames * 48)
        from .fracture import bake
        patch, stats = bake(shot.document, **fracture, **common)
        mode = "fracture"
        if frames is None:
            hit = fracture["frame"]
            frames = [max(1, min(shot.frames-2, hit-1)), min(shot.frames-1, hit+3), shot.frames]

    # Budget for an edit call, including ordinary JSON whitespace and a small
    # allowance for the protocol envelope. Check before tracing either row.
    size = len(json.dumps(patch, allow_nan=False))
    _budget(size)
    bake_ms = round(1000*(perf_counter()-start), 2)
    meta, sheet = studio.compare([patch], frames=frames, height=256, samples=6,
                                 revision=shot.revision)
    meta.update(mode=mode, patch=patch, stats=stats, patch_bytes=size,
                candidate_revision=meta["rows"][1]["revision"], needs_review=True,
                status="review", bake_ms=bake_ms, compare_ms=meta["ms"],
                ms=round(1000*(perf_counter()-start), 2))
    return meta, sheet
