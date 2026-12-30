"""Convert sparse JSON tracks into seekable shutter-centre transforms."""
import numpy as np

_FPS = 24.
_POS = (-1.e7, 1.e7)
_OBJECT = {
    "position": ((0., 0., 0.), *_POS),
    "rotation": ((0., 0., 0.), *_POS),
    "scale": (1., 1.e-6, 1.e6),
}
_LIGHT = {
    "position": ((-2., -3., 4.), *_POS),
    "radius": (.35, 0., 1.e6),
    "color": ((1., .8, .6), 0., 1.),
    "power": (16., 0., 1.e12),
}
_CAMERA = {
    "eye": ((0., -4., 1.4), *_POS),
    "target": ((0., 0., 1.), *_POS),
    "up": ((0., 0., 1.), *_POS),
    "fov": (55., 5., 145.),
    "aperture": (0., 0., .2),
    "focus": (None, 1.e-6, 4.e7),
}


def _value(v, spec, path):
    default, lo, hi = spec
    if isinstance(default, tuple):
        if not isinstance(v, (list, tuple)) or len(v) != 3:
            raise ValueError(f"{path} requires three numbers")
        items = v
    else:
        items = (v,)
    if any(type(x) not in (int, float) or not lo <= x <= hi for x in items):
        raise ValueError(f"{path} requires values in [{lo}, {hi}]")
    return v


def _sample(points, count):
    """Componentwise monotone cubic Hermite interpolation, without overshoot."""
    if len(points) == 1:
        return np.asarray([points[1]], dtype=float)
    t = np.asarray(list(points))
    y = np.asarray(list(points.values()), dtype=float).reshape(len(t), -1)
    h = np.diff(t)[:, None]
    delta = np.diff(y, axis=0) / h
    slope = np.zeros_like(y)
    slope[0] = delta[0]
    if t[-1] == count:
        slope[-1] = delta[-1]
    a, b = delta[:-1], delta[1:]
    # A weighted harmonic mean gives zero slope at reversals. The endpoints
    # of an interval next to a held value must have zero tangent there too.
    u, v = 2*h[1:] + h[:-1], h[1:] + 2*h[:-1]
    np.divide((u+v)*a*b, u*b + v*a, out=slope[1:-1], where=a*b > 0.)
    frames = np.minimum(np.arange(1, count+1), t[-1])
    i = np.searchsorted(t, frames, side="right").clip(1, len(t)-1) - 1
    f = (frames - t[i])[:, None] / h[i]
    result = (y[i] + f*f*(3.-2.*f)*(y[i+1]-y[i]) +
              f*(1.-f)*h[i]*((1.-f)*slope[i] - f*slope[i+1]))
    return result[:, 0] if result.shape[1] == 1 else result


def _channels(desc, fields, count, path):
    if not isinstance(desc, dict):
        raise ValueError(f"{path} must be an object")
    if fields is not _OBJECT and desc.keys() - fields.keys() - {"keys"}:
        raise ValueError(f"Unknown field in {path}")
    keys = desc.get("keys", [])
    if not isinstance(keys, list) or len(keys) > count:
        raise ValueError(f"{path}.keys must be a list of at most {count} keys")
    points = {k: {1: _value(desc[k], spec, path+"."+k) if k in desc else spec[0]}
              for k, spec in fields.items()}
    last = 0
    for i, key in enumerate(keys):
        label = f"{path}.keys[{i}]"
        if (not isinstance(key, dict) or len(key) < 2 or
                key.keys() - fields.keys() - {"frame"}):
            raise ValueError(f"Invalid animation channels in {label}")
        frame = key.get("frame")
        if type(frame) is not int or not last < frame <= count:
            raise ValueError(f"{label}.frame must increase and be in 1..{count}")
        last = frame
        for name, value in key.items():
            if name != "frame":
                points[name][frame] = _value(value, fields[name], label+"."+name)
    if fields is _CAMERA and points["focus"][1] is None:
        if len(points["focus"]) == 1:
            del points["focus"]  # Continuous focus on the moving target.
        else:
            points["focus"][1] = np.linalg.norm(np.subtract(points["target"][1], points["eye"][1]))
    return {k: _sample(channel, count) for k, channel in points.items()}


def _rotate(degrees):
    # Column vectors. Keep authored spins, including turns beyond 360 degrees.
    angles = np.radians(degrees.T)
    x, y, z = np.cos(angles)
    a, b, c = np.sin(angles)
    return np.stack((z*y, z*b*a-c*x, z*b*x+c*a,
                     c*y, c*b*a+z*x, c*b*x-z*a,
                     -b, y*a, y*x), axis=1).reshape(-1, 3, 3)


def _order(objects):
    """Resolve arbitrary input order without recursion, retaining stable slots."""
    parents = {}
    for name, spec in objects.items():
        if not isinstance(spec, dict):
            raise ValueError(f"objects.{name} must be an object")
        if "parent" in spec:
            parent = spec["parent"]
            if not isinstance(parent, str) or parent not in objects:
                raise ValueError(f"Unknown parent for objects.{name}")
            parents[name] = parent
    done = set()
    for name in objects:
        path = {}
        while name is not None and name not in done:
            if name in path:
                raise ValueError(f"Parent cycle at objects.{name}")
            path[name] = None
            name = parents.get(name)
        for item in reversed(path):
            done.add(item)
            yield item, parents.get(item)


def _poses(objects, count):
    out = np.zeros((count, len(objects), 20), dtype="f")
    slots = {name: i for i, name in enumerate(objects)}
    for name, parent in _order(objects):
        track = _channels(objects[name], _OBJECT, count, "objects."+name)
        p, rot, scale = track["position"], _rotate(track["rotation"]), track["scale"]
        if parent is not None:
            root = out[:, slots[parent]]
            basis = root[:, 6:15].reshape(-1, 3, 3)
            p = root[:, 3:6] + (basis @ p[..., None])[..., 0] * root[:, 18:19]
            rot = basis @ rot
            scale = root[:, 18] * scale
            if np.any((scale < 1.e-6) | (scale > 1.e6)) or np.max(np.abs(p)) > _POS[1]:
                raise ValueError(f"World transform out of bounds for objects.{name}")
        slot = out[:, slots[name]]
        slot[:, 3:6], slot[:, 6:15], slot[:, 18] = p, rot.reshape(-1, 9), scale
        if len(p) > 1:
            slot[:, 15:18] = np.gradient(p, axis=0) * _FPS
    return out


def _angular_velocity(axes):
    """World rad/s from the shortest turn between successive orientation matrices."""
    axes = axes.astype(float)
    change = axes[1:] @ axes[:-1].transpose(0,2,1)
    skew = change - change.transpose(0,2,1)
    axis = skew[:, (2,0,1), (1,2,0)]
    speed = np.linalg.norm(axis, axis=1)
    angle = np.arctan2(speed, np.trace(change, axis1=1, axis2=2)-1.)
    omega = axis * (_FPS*angle/np.maximum(speed, 1.e-10))[:,None]
    return np.vstack([omega[0],(omega[:-1]+omega[1:])*.5,omega[-1]])


def spins(poses):
    """Allocate an optional dispatch tail only if an instance actually rotates."""
    angles = None
    for i in range(poses.shape[1]):
        rows = poses[:,i,6:15]
        if np.all(rows == rows[0]):
            continue
        if angles is None:
            angles = np.zeros((*poses.shape[:2],3),"f")
        angles[:,i,:] = _angular_velocity(rows.reshape(-1,3,3))
    return angles


def _camera(desc, count):
    track = _channels(desc, _CAMERA, count, "camera")
    eye = track["eye"]
    direction = track["target"] - eye
    distance = np.linalg.norm(direction, axis=1)
    if np.any(distance < 1.e-6):
        raise ValueError("Camera eye and target coincide at frame " + str(np.argmin(distance)+1))
    forward = direction / distance[:, None]
    right = np.cross(forward, track["up"])
    length = np.linalg.norm(right, axis=1)
    if np.any(length < 1.e-7):
        raise ValueError("Camera up is zero or parallel to view at frame " + str(np.argmin(length)+1))
    right /= length[:, None]
    up = np.cross(right, forward)
    cam = np.zeros((count, 42), dtype="f")
    cam[:, 2] = np.arange(count)/_FPS
    cam[:, 3:6], cam[:, 6:9], cam[:, 9:12], cam[:, 12:15] = eye, right, up, forward
    cam[:, 15] = .5/np.tan(np.radians(track["fov"])*.5)
    cam[:, 16], cam[:, 17] = track["aperture"], track.get("focus", distance)
    if len(eye) > 1:
        cam[:, 36:39] = np.gradient(eye, axis=0)*_FPS
    axes = cam[:,6:15].reshape(-1,3,3).transpose(0,2,1)
    cam[:,39:42] = _angular_velocity(axes)
    return cam


def motion(scene, *, poses=None):
    """Pack all frame transforms once, independent of ray backend or resolution."""
    count = scene["frames"]
    lights = scene.get("lights", {})
    cameras = _camera(scene.get("camera", {}), count)
    packed = np.zeros((count, max(1,len(lights)), 8), dtype="f")
    for i, (name, desc) in enumerate(lights.items()):
        track = _channels(desc, _LIGHT, count, "lights."+name)
        packed[:, i, :3] = track["position"]
        packed[:, i, 3] = track["radius"]
        packed[:, i, 4:7] = track["color"] * track["power"][:, None]
    return (_poses(scene["objects"], count) if poses is None else poses), packed, cameras
