"""Bake a dynamics proposal and compare it without committing the scene."""
import json
from time import perf_counter

from .stage import number
from .studio import _frames


_PATCH_LIMIT = 1024**2 - 4096
_FRACTURE = {"subject", "frame", "point", "impulse", "pieces", "seed", "mass",
             "spread", "restitution", "friction"}
_BUOYANCY = {"subject", "water", "mass", "velocity", "density", "drag"}
_IK_REQUIRED = {"root", "joint", "tip", "targets", "pole"}
_IK = _IK_REQUIRED | {"contacts", "flexion", "mesh"}


def _budget(size):
    if size > _PATCH_LIMIT:
        raise ValueError("Motion patch exceeds the scene request budget. Shorten the shot "
                         "or reduce the number of moving parts or deformed vertices.")


def simulate(studio, *, bodies=None, fracture=None, buoyancy=None, ik=None,
             frames=None, revision=None,
             gravity=None, floor=0., substeps=8, start_frame=1, water=False):
    """Return an ordinary scene merge patch and matched before/after evidence."""
    start = perf_counter()
    studio._check(revision)
    shot = studio.active
    if type(water) is not bool or (water and bodies is None):
        raise ValueError("Use water only with rigid bodies")
    if sum(v is not None for v in (bodies, fracture, buoyancy, ik)) != 1:
        raise ValueError("Choose exactly one of bodies, fracture, buoyancy or ik")
    if frames is not None:
        frames = _frames(frames, shot.frames, 3)
    number(start_frame, 1, shot.frames, "start_frame", True)
    number(substeps, 1, 32, "substeps", True)
    if buoyancy is not None or ik is not None:
        if gravity is not None or type(floor) not in (int, float) or floor != 0 or start_frame != 1:
            raise ValueError("Use gravity, floor and start_frame only with rigid motion")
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
    elif fracture is not None:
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

    elif buoyancy is not None:
        if (not isinstance(buoyancy, dict) or not {"subject", "water", "mass"} <= buoyancy.keys()
                or buoyancy.keys() - _BUOYANCY):
            raise ValueError("Set buoyancy subject, water and mass. Supply substeps separately.")
        from .buoyancy import bake
        patch, stats = bake(shot.document, **buoyancy, substeps=substeps)
        mode = "buoyancy"
        # Prefer the moment the sphere meets the water to a mid-shot frame.
        if frames is None and stats.get("first_contact") is not None:
            contact = round(stats["first_contact"])
            frames = [1, min(shot.frames-1, max(2, contact)), shot.frames]
    else:
        if (not isinstance(ik, dict) or not _IK_REQUIRED <= ik.keys() or ik.keys() - _IK):
            raise ValueError("Use ik with root, joint, tip, targets, pole and supported joint settings")
        if substeps != 8:
            raise ValueError("IK uses frame targets. Omit substeps.")
        from .ik import bake
        patch, stats = bake(shot.document, **ik)
        mode = "ik"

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
