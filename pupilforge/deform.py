"""Seekable skeletal skinning and sparse, pre-skin expression tracks for meshes."""
from dataclasses import dataclass

import numpy as np

from . import shapes, tracks


_JOINT = {"rotation": tracks._OBJECT["rotation"], "position": tracks._OBJECT["position"]}
_MORPH = {"weight": (0., -1., 1.)}
_MAX_TARGET_ROWS = 1_000_000


def _named(data, field):
    items = data.get(field, {})
    if (not isinstance(items, dict) or len(items) > 128 or
            any(not isinstance(k, str) or not 0 < len(k) <= 128 or not isinstance(v, dict)
                for k, v in items.items())):
        raise ValueError(f"deform.{field} must contain at most 128 named objects")
    return items


def _mul(a, b):
    """Hamilton product, with scalar last. Both inputs can be batches."""
    u, v = a[..., :3], b[..., :3]
    w, t = a[..., 3:], b[..., 3:]
    return np.concatenate((w*v + t*u + np.cross(u,v),
                           w*t - (u*v).sum(axis=-1,keepdims=True)), axis=-1)


def _rotate(q, v):
    axis = q[..., :3]
    twice = 2.*np.cross(axis,v)
    return v + q[..., 3:]*twice + np.cross(axis,twice)


def _quaternion(angles):
    # Same active Euler XYZ convention as tracks._rotate.
    half = np.radians(angles.T)*.5
    x, y, z = np.cos(half)
    a, b, c = np.sin(half)
    return np.stack((a*y*z-x*b*c, x*b*z+a*y*c, x*y*c-a*b*z, x*y*z+a*b*c), axis=1)


def _skeleton(joints, frames):
    """Resolve bind-space pivots, preserving hierarchy and insertion order."""
    slots = {name:i for i,name in enumerate(joints)}
    pose = np.empty((frames,len(joints),7))
    for name, parent in tracks._order(joints):
        desc = joints[name]
        pivot = shapes._vector(desc,"pivot")
        keys = {k:v for k,v in desc.items() if k not in ("pivot","parent")}
        channels = tracks._channels(keys, _JOINT, frames, "deform.joints."+name)
        q = _quaternion(channels["rotation"])
        offset = pivot + channels["position"] - _rotate(q,pivot)
        if parent is not None:
            parent_pose = pose[:,slots[parent]]
            offset = _rotate(parent_pose[:,:4],offset) + parent_pose[:,4:]
            q = _mul(parent_pose[:,:4],q)
        slot = pose[:,slots[name]]
        slot[:,:4] = q / np.linalg.norm(q,axis=1,keepdims=True)
        slot[:,4:] = offset
    return pose, slots


def _bindings(weights, count, slots):
    """Group influences by rank so most vertices only participate in one pass."""
    if not isinstance(weights, list) or len(weights) != count:
        raise ValueError("Expected one weights object per mesh vertex")
    layers = []
    for index, row in enumerate(weights):
        if not isinstance(row, dict) or len(row)>8 or row.keys()-slots.keys():
            raise ValueError(f"Invalid joints in weights[{index}]")
        if not row:
            continue
        if any(type(v) not in (int,float) or not 0 <= v <= 1 for v in row.values()):
            raise ValueError(f"Invalid influence in weights[{index}]")
        total = sum(row.values())
        if total <= 0:
            raise ValueError(f"Zero total influence in weights[{index}]")
        for rank, (name, amount) in enumerate(sorted(row.items(),key=lambda kv:-kv[1])):
            if not amount:
                break
            if rank == len(layers):
                layers.append(([],[],[]))
            ids, joints, strength = layers[rank]
            ids.append(index)
            joints.append(slots[name])
            strength.append(amount/total)
    if not layers:
        raise ValueError("The skeleton has no weighted vertices")
    return [(np.asarray(ids), np.asarray(joints), np.asarray(w)[:,None]) for ids,joints,w in layers]


def _skin(p, pose, layers, linear):
    affected, dominant, _ = layers[0]
    q, t = pose[:,:4], pose[:,4:]
    if len(layers) == 1:
        # A rigid binding doesn't need blending or a dual part.
        p[affected] = _rotate(q[dominant], p[affected]) + t[dominant]
    elif linear:
        out = np.zeros_like(p)
        for ids, joints, w in layers:
            out[ids] += w*(_rotate(q[joints],p[ids]) + t[joints])
        p[affected] = out[affected]
    else:
        # Blend equivalent signed representations in the hemisphere of
        # the strongest influence so rotations around a wrap don't cancel.
        dual = .5*_mul(np.column_stack((t,np.zeros(len(t)))),q)
        motor = np.column_stack((q,dual))
        blend = np.zeros((len(p),8))
        reference = np.empty((len(p),4))
        reference[affected] = q[dominant]
        for ids, joints, w in layers:
            dot = (reference[ids]*q[joints]).sum(axis=1,keepdims=True)
            blend[ids] += np.where(dot<0.,-w,w)*motor[joints]
        active = blend[affected]
        active /= np.linalg.norm(active[:,:4],axis=1,keepdims=True)
        real = active[:,:4]
        # The component of the dual part parallel to the real part only
        # contributes to the scalar, which is discarded for translation.
        shift = 2.*_mul(active[:,4:],real*[-1.,-1.,-1.,1.])[:,:3]
        p[affected] = _rotate(real,p[affected]) + shift


def _targets(morphs, count, frames):
    budget = _MAX_TARGET_ROWS
    for name, desc in morphs.items():
        channels = {k:v for k,v in desc.items() if k not in ("indices","deltas")}
        curve = tracks._channels(channels, _MORPH, frames, "deform.morphs."+name)["weight"]
        delta = shapes._table(desc, "deltas", 3, min(count,budget))
        budget -= len(delta)
        if "indices" in desc:
            raw = desc["indices"]
            if (not isinstance(raw, list) or len(raw) != len(delta) or
                    any(type(i) is not int or not 0 <= i < count for i in raw)
                    or len(set(raw)) != len(raw)):
                raise ValueError(f"Invalid or duplicate indices in morph {name}")
            ids = np.asarray(raw)
        elif len(delta) == count:
            ids = slice(None)
        else:
            raise ValueError(f"Morph {name} needs one delta per vertex or explicit indices")
        yield ids, delta.copy(), np.broadcast_to(curve,(frames,))


def _faces(p, triangles):
    # Test the exact float32 representation handed to the triangulated renderer.
    corners = np.asarray(p,dtype="f")[triangles]
    face = np.cross(corners[:,1]-corners[:,0],corners[:,2]-corners[:,0])
    if not np.any(face,axis=1).all():
        raise ValueError("Mesh deformation produced a degenerate triangle")
    return face


def _smooth(p, triangles, fallback):
    face = _faces(p,triangles)
    # Unnormalized face normals weight each incident triangle by its area.
    normals = np.zeros_like(p)
    for ids in triangles.T:
        np.add.at(normals,ids,face)
    size = np.linalg.norm(normals,axis=1)
    missing = size <= 1.e-20
    if np.any(missing):
        # Unreferenced points and coincident opposite faces have no unique
        # smooth normal. Respect the authored direction if one was provided.
        normals[missing] = fallback[missing] if fallback is not None else (0.,0.,1.)
        size[missing] = 1.
    normals /= size[:,None]
    return normals


@dataclass
class _Rig:
    frames: int
    vertices: np.ndarray
    triangles: np.ndarray
    normals: np.ndarray | None
    uv: np.ndarray | None
    pose: np.ndarray
    layers: list
    targets: tuple
    linear: bool

    @property
    def nbytes(self):
        """Account for persistent array storage, excluding per-sample scratch."""
        arrays = (self.vertices,self.triangles,self.normals,self.uv,self.pose)
        total = sum(a.nbytes for a in arrays if a is not None)
        total += sum(a.nbytes for layer in self.layers for a in layer)
        for ids, delta, curve in self.targets:
            total += delta.nbytes + curve.nbytes
            if isinstance(ids,np.ndarray):
                total += ids.nbytes
        return total

    def sample(self, frame):
        """Evaluate this pose from bind space, independently of previous seeks."""
        if type(frame) is not int or not 1 <= frame <= self.frames:
            raise ValueError(f"Expected a frame in 1..{self.frames}")
        p = self.vertices.copy()
        for ids, delta, curve in self.targets:
            weight = curve[frame-1]
            if weight:
                p[ids] += weight*delta
        if self.layers:
            _skin(p, self.pose[frame-1], self.layers, self.linear)
        if not np.isfinite(p).all() or np.max(np.abs(p)) > shapes._LIMIT:
            raise ValueError(f"Deformed mesh out of bounds at frame {frame}")
        normals = _smooth(p, self.triangles, self.normals)
        spec = dict(shape="mesh", vertices=p, triangles=self.triangles, normals=normals)
        if self.uv is not None:
            spec["uv"] = self.uv
        return spec


def compile_mesh(spec, frames):
    """Validate an inline mesh and compile joint poses and scalar morph curves.

    Motion data is stored per joint and per morph, never per vertex per frame.
    Object transforms and materials are supplied by the scene, outside this API.
    """
    if type(frames) is not int or not 3 <= frames <= 2400:
        raise ValueError("Expected 3..2400 frames")
    if (not isinstance(spec,dict) or spec.get("shape") != "mesh"
            or spec.keys()-shapes.FIELDS["mesh"]-{"shape","deform"}):
        raise ValueError("Deformation expects only inline mesh geometry and deform")
    data = spec.get("deform")
    if not isinstance(data,dict) or data.keys()-{"joints","weights","morphs","skinning"}:
        raise ValueError("Expected a deform object with joints, weights, morphs or skinning")
    joints, morphs = _named(data,"joints"), _named(data,"morphs")
    if not joints and not morphs:
        raise ValueError("Deformation requires joints or morphs")
    if not joints and ("weights" in data or "skinning" in data):
        raise ValueError("Weights and skinning require joints")
    method = data.get("skinning","dual_quaternion")
    if method not in ("dual_quaternion","linear"):
        raise ValueError("Expected dual_quaternion or linear skinning")
    p = shapes._table(spec,"vertices",3,shapes.MAX_TRIANGLES).copy()
    tris = shapes._table(spec,"triangles",3,shapes.MAX_TRIANGLES,index=True)
    if tris.min()<0 or tris.max()>=len(p):
        raise ValueError("Triangle index outside vertex array")
    _faces(p,tris)
    tris.flags.writeable = False
    uv = normals = None
    if "uv" in spec:
        uv = shapes._table(spec,"uv",2,len(p)).copy()
        if len(uv) != len(p):
            raise ValueError("Expected one UV pair per vertex")
        uv.flags.writeable = False
    if "normals" in spec:
        normals = shapes._unit(shapes._table(spec,"normals",3,len(p)))
        if len(normals) != len(p):
            raise ValueError("Expected one normal per vertex")
    pose, slots = _skeleton(joints,frames)
    layers = _bindings(data.get("weights"),len(p),slots) if joints else []
    targets = tuple(_targets(morphs,len(p),frames))
    return _Rig(frames,p,tris,normals,uv,pose,layers,targets,method=="linear")
