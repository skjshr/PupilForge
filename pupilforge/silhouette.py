"""Bounded primary-hit masks for comparing moving subjects in one Studio."""
from collections import OrderedDict
from hashlib import sha256
from struct import pack

import numpy as np

from .stage import number


_LIMIT = 32 * 1024**2


def clear(studio):
    """Release only the silhouette cache. Never evict a reviewed beauty pass."""
    studio._mask_cache = OrderedDict()
    studio._mask_bytes = 0


class _Visibility:
    """Filter the instance rows after Stage has updated any deforming bounds."""

    def __init__(self, tracer, slot):
        self.tracer = tracer
        self.slot = slot

    def render(self, nodes, faces, objects, materials, lights, textures, cam, samples):
        # ID rays originate at the pinhole at shutter centre. A sphere
        # lying entirely outside one frustum plane cannot block the subject.
        # Use full sensor bounds with a conservative float32 error margin.
        eye = cam[3:6].astype(float)
        centres = objects[:,3:6] - eye
        x,y,z = (centres @ cam[6:15].reshape(3,3).T).T
        sx,sy = .5*cam[:2].astype(float)/cam[15]
        radius = objects[:,19] + 1.e-4*(1 + np.abs(centres).sum(axis=1))
        keep = ((z >= -radius)
                & (abs(x) <= sx*z + np.hypot(1.,sx)*radius)
                & (abs(y) <= sy*z + np.hypot(1.,sy)*radius))
        if not keep[self.slot]:
            return None
        if not keep.all():
            # Preserve order for exact ties. The shader reports the compact
            # one-based slot, so update the queried index in the same order.
            self.slot = int(keep[:self.slot].sum())
            objects = objects[keep]
            cam[18] = len(objects)
        return self.tracer.render(nodes,faces,objects,materials,lights,textures,cam,samples)


def masks(studio, shot, subject, frames, height):
    """Return independent boolean masks of a named object, including occlusion.

    Reuse static poses across times and look edits. Only geometry, object
    transforms and the pinhole camera affect the single-sample ID pass.
    """
    names = shot.document["objects"]
    if not isinstance(subject,str) or subject not in names:
        raise ValueError("Choose an object name from the scene")
    number(height,32,2160,"height",True)
    width = shot.width(height)
    slot = list(names).index(subject)
    if not hasattr(studio,"_mask_cache"):
        clear(studio)
    cache = studio._mask_cache
    # The first mesh can be identical across edits to later morph keys.
    # Include the clip definitions as well as the packed geometry digest.
    base = sha256(shot.geometry.digest)
    base.update(b"".join(shot.geometry.keys))
    base.update(pack("<III",width,height,slot))
    result = []
    for frame in frames:
        number(frame,1,shot.frames,"frame",True)
        state = base.copy()
        state.update(shot.cameras[frame-1,3:16])
        # Keep node/face bindings, resolved parent poses and scale. Exclude
        # material IDs, velocities and derived culling bounds.
        poses = shot.poses[frame-1]
        state.update(poses[:, :2].tobytes())
        state.update(poses[:, 3:15].tobytes())
        state.update(poses[:, 18].tobytes())
        if shot.animated:
            state.update(pack("<I",frame))
        key = state.digest()
        data = cache.get(key)
        if data is not None:
            cache.move_to_end(key)
            mask = np.unpackbits(data,count=width*height).view(bool).reshape(height,width)
        else:
            view = _Visibility(studio.tracer,slot)
            raw = shot.trace(view,frame,height,1,"id")
            mask = (np.zeros((height,width),bool) if raw is None
                    else raw[:,:,3] == view.slot+1)
            del raw
            data = np.packbits(mask)
            if data.nbytes <= _LIMIT:
                # Also cap small entries so metadata stays bounded.
                while cache and (len(cache)>=4096 or studio._mask_bytes+data.nbytes > _LIMIT):
                    studio._mask_bytes -= cache.popitem(last=False)[1].nbytes
                cache[key] = data
                studio._mask_bytes += data.nbytes
        result.append(mask)
    return result
