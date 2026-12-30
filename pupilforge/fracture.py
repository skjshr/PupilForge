"""Bake a brittle, solid box into closed, independently moving convex pieces."""
from dataclasses import dataclass

import numpy as np

from . import stage, tracks


@dataclass
class _Cell:
    points: np.ndarray
    faces: list
    triangles: list
    center: np.ndarray
    volume: float
    radius: float


def _cell(vertices, faces):
    # A crossing belongs to two adjacent faces. Keep its index shared and
    # remove only unused vertices, preserving winding at the cut boundary.
    used = sorted({i for face in faces for i in face})
    index = {i: j for j, i in enumerate(used)}
    points = np.asarray(vertices)[used]
    faces = [[index[i] for i in f] for f in faces]
    triangles = [[f[0], j, k] for f in faces for j, k in zip(f[1:], f[2:])]
    a, b, c = points[triangles].transpose(1, 0, 2)
    normal = np.cross(b-a, c-a)
    # An interior reference gives non-negative tetrahedral volumes, even
    # after the centre of the original box is outside the remaining solid.
    ref = points.mean(axis=0)
    weights = np.einsum("ij,ij->i", normal, a-ref)
    volume = weights.sum()/6.
    if volume <= 0. or np.any(weights <= 0.):
        raise ValueError("Degenerate fracture cell, change the dimensions or seed")
    center = (ref + np.average(a+b+c, axis=0, weights=weights)) * .25
    distances = np.einsum("ij,ij->i", normal, a-center) / np.linalg.norm(normal,axis=1)
    return _Cell(points, faces, triangles, center, float(volume), float(distances.min()))


def _cut(cell, normal, distance):
    """Clip both half-spaces together, closing them with opposite cap normals."""
    vertices = list(cell.points)
    faces = ([], [])
    crossing = {}
    for loop in cell.faces:
        clipped = ([], [])
        for a, b in zip(loop, loop[1:]+loop[:1]):
            clipped[int(distance[a] > 0.)].append(a)
            if (distance[a] > 0.) != (distance[b] > 0.):
                key = (min(a,b),max(a,b))
                if key not in crossing:
                    t = distance[a]/(distance[a]-distance[b])
                    crossing[key] = len(vertices)
                    vertices.append(vertices[a] + t*(vertices[b]-vertices[a]))
                for part in clipped:
                    part.append(crossing[key])
        for half, part in zip(faces, clipped):
            if len(part) >= 3:
                half.append(part)
    ids = np.array(list(crossing.values()))
    plane = np.asarray(vertices)[ids]
    plane -= plane.mean(axis=0)
    u = np.cross(normal, np.eye(3)[np.abs(normal).argmin()])
    v = np.cross(normal, u)
    cap = ids[np.argsort(np.arctan2(plane @ v, plane @ u))].tolist()
    faces[0].append(cap)
    faces[1].append(cap[::-1])
    return [_cell(vertices, half) for half in faces]


def _partition(size, point, count, rng):
    corners = np.array([[x,y,z] for z in (-.5,.5) for y in (-.5,.5) for x in (-.5,.5)])
    cells = [_cell(corners*size, [[0,2,3,1], [4,5,7,6], [0,1,5,4],
                                   [1,3,7,5], [3,2,6,7], [2,0,4,6]])]
    length = np.linalg.norm(size)
    while len(cells) < count:
        # Bias subdivision toward the impact. Cutting across a long
        # dimension keeps thin panels in one layer instead of thin flakes.
        i = max(range(len(cells)), key=lambda j:
                cells[j].volume/(.13 + np.linalg.norm(cells[j].center-point)/length)**2)
        cell = cells.pop(i)
        extent = np.ptp(cell.points, axis=0)
        for _ in range(48):
            normal = rng.normal(size=3)*extent
            normal /= np.linalg.norm(normal)
            axis = (cell.points-cell.center) @ normal
            width = np.ptp(axis)
            offset = .19*np.clip((point-cell.center) @ normal, -.31*width, .31*width)
            signed = axis - (offset + rng.uniform(-.12,.12)*width)
            if np.min(np.abs(signed)) < .002*width or signed.min() >= 0 or signed.max() <= 0:
                continue
            halves = _cut(cell, normal, signed)
            if min(x.volume for x in halves) >= .14*cell.volume:
                cells.extend(halves)
                break
        else:
            raise ValueError("Could not make a stable cut, try another seed")
    return cells


def _motion(cells, mass, dimension, point, impulse, spread, rng):
    """Compute initial velocities in the material frame, in metres and seconds."""
    centers = np.stack([c.center for c in cells])
    weights = np.array([c.volume for c in cells])
    weights /= weights.sum()
    radial = centers - point
    distance = np.linalg.norm(radial,axis=1)
    unit = radial / np.maximum(distance[:,None], 1.e-12)
    kick = unit * (spread * rng.uniform(.55,1.6,len(cells)) /
                   (1. + distance/np.linalg.norm(dimension)))[:,None]
    kick -= weights @ kick
    # Conserve total linear impulse. Transfer the off-centre hit into a
    # common rotation, correcting for orbital momentum from the spread.
    inertia = mass * (dimension @ dimension - dimension**2) / 12.
    torque = np.cross(point, impulse) - mass * (weights @ np.cross(centers, kick))
    omega = torque / inertia
    linear = impulse/mass + np.cross(omega, centers) + kick
    # Independent tumbling is an artistic approximation, bounded for slivers.
    radius = np.array([c.radius for c in cells])
    spin = rng.uniform(-1.,1.,centers.shape) * np.minimum(.4*spread/radius, 9.)[:,None]
    spin -= np.average(spin,axis=0,weights=weights*radius**2)
    return mass*weights, linear, np.degrees(omega+spin)


def _vector(value, label, low=-1.e6, high=1.e6):
    if type(value) not in (list,tuple) or len(value)!=3:
        raise ValueError(f"{label} must be a vector of three numbers")
    return np.array([stage.number(x, low, high, label) for x in value], dtype=float)


def bake(document, *, subject, frame, point=(0.,0.,0.), impulse=(0.,4.,0.),
         pieces=12, seed=0, mass=1., spread=1., gravity=(0.,0.,-9.81), floor=0.,
         substeps=8, restitution=.35, friction=.5):
    """Return a scene merge patch and statistics without changing the input.

    The point is relative to the box centre in unscaled local coordinates.
    Impulse is a world-space vector in N s. The body stays intact through
    the selected shutter centre. Subsequent poses use physics.bake.
    """
    from . import physics

    if not isinstance(document,dict) or not isinstance(document.get("objects"),dict):
        raise ValueError("Fracture requires a scene document")
    objects = document["objects"]
    item = objects.get(subject) if isinstance(subject,str) and subject else None
    if (not isinstance(item,dict) or item.get("shape")!="box" or "parent" in item
            or item.get("keys",[]) != [] or item.get("bevel",0) != 0
            or any(isinstance(o,dict) and o.get("parent")==subject for o in objects.values())):
        raise ValueError("Choose a static, unbevelled box without a parent or children")
    if (not isinstance(document.get("materials"),dict) or not isinstance(item.get("material"),str)
            or item["material"] not in document["materials"]):
        raise ValueError("Box needs a declared material")
    frames = stage.number(document.get("frames",96),3,2400,"frames",True)
    stage.number(frame,1,frames-1,"frame",True)
    stage.number(pieces,2,64,"pieces",True)
    stage.number(seed,0,2**32-1,"seed",True)
    stage.number(mass,1.e-6,1.e6,"mass")
    stage.number(spread,0,1.e4,"spread")
    names = [f"{subject}_part_{i:02d}" for i in range(pieces)]
    if len(names[0])>128 or set(names).intersection(objects) or len(objects)+pieces-1>1024:
        raise ValueError("Fragment names collide or exceed the scene name or object limits")
    size = _vector(item.get("size"), "size", 1.e-6)
    local = _vector(point, "point")
    if np.any(np.abs(local) > size/2):
        raise ValueError("Impact point must lie in or on the box")
    origin = _vector(item.get("position",[0]*3), "position", -1.e7,1.e7)
    angles = _vector(item.get("rotation",[0]*3), "rotation", -1.e7,1.e7)
    rotation = tracks._rotate(angles[None])[0]
    scale = stage.number(item.get("scale",1.),1.e-6,1.e6,"scale")
    impulse = _vector(impulse, "impulse")
    rng = np.random.default_rng(seed)
    cells = _partition(size*scale, local*scale, pieces, rng)
    masses, linear, angular = _motion(cells,mass,size*scale,local*scale,rotation.T@impulse,spread,rng)
    patch = {"objects":{subject:None}}
    bodies = {}
    for i, (name, cell) in enumerate(zip(names,cells)):
        patch["objects"][name] = dict(
            shape="mesh", material=item["material"], scale=scale,
            position=(origin+rotation@cell.center).tolist(), rotation=angles.tolist(),
            vertices=((cell.points-cell.center)/scale).tolist(), triangles=cell.triangles)
        bodies[name] = dict(mass=float(masses[i]), radius=.999*cell.radius/scale,
                            velocity=(rotation@linear[i]).tolist(),
                            angular_velocity=(rotation@angular[i]).tolist(),
                            friction=friction, restitution=restitution)
    keys, stats = physics.bake(stage.merged(document,patch), bodies=bodies, gravity=gravity,
                               floor=floor, substeps=substeps, start_frame=frame)
    # The base pose also serves as the frame 1 key. Keeping just the launch
    # pose and moving keys avoids serialising hundreds of identical frames.
    for name, track in keys["objects"].items():
        patch["objects"][name]["keys"] = [k for k in track["keys"] if k["frame"] >= frame]
    return patch, dict(subject=subject,frame=frame,pieces=pieces,seed=seed,
                       volume=sum(c.volume for c in cells),mass=float(masses.sum()),
                       impulse=impulse.tolist(),collision="inscribed spheres",physics=stats)
