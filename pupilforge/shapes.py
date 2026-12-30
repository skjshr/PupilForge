"""Validated object-local geometry for the general tracer, in metres.

Each object has one material assigned by the instance. The final six
floats of each 24-float triangle record hold its three optional UV pairs.
"""
from math import pi

import numpy as np

from .geometry import Mesh, bvh

MAX_TRIANGLES = 300_000
_LIMIT = 1_000_000.
_SEGMENTS = dict(box=24, sphere=64, cylinder=48, tube=32, torus=64, rock=48, lathe=64)
FIELDS = {name:frozenset(keys.split()) for name,keys in {
    "box":"size bevel segments",
    "sphere":"radius radii segments",
    "cylinder":"radius height segments",
    "tube":"a b radius segments",
    "torus":"radius minor segments",
    "rock":"radius seed segments",
    "lathe":"profile segments",
    "mesh":"vertices triangles normals uv",
}.items()}


def _number(x, key, low=-_LIMIT, high=_LIMIT, *, integer=False):
    types = (int,) if integer else (int,float)
    if type(x) not in types or not low <= x <= high:
        unit = "an integer" if integer else "a number"
        raise ValueError(f"Expected {key} to be {unit} in [{low}, {high}]")
    return x


def _vector(spec, key, low=-_LIMIT):
    v = spec.get(key)
    if type(v) not in (list, tuple) or len(v) != 3:
        raise ValueError(f"Expected three components for {key}")
    return np.array([_number(x,key,low) for x in v],dtype=float)


def _table(spec, key, width, limit, *, index=False):
    """Accept JSON rows or typed arrays supplied by a host mesh importer."""
    rows = spec.get(key)
    if (not isinstance(rows,(list,tuple,np.ndarray)) or
            (isinstance(rows,np.ndarray) and rows.ndim == 0) or not 1 <= len(rows) <= limit):
        raise ValueError(f"Invalid {key}")
    if isinstance(rows,np.ndarray):
        valid = rows.ndim == 2 and rows.shape[1] == width and rows.dtype.kind in ("iu" if index else "iuf")
    else:
        types = (int,) if index else (int,float)
        valid = all(type(row) in (list,tuple) and len(row) == width and
                    all(type(x) in types for x in row) for row in rows)
    if not valid:
        raise ValueError(f"Invalid {key} rows")
    try:
        data = np.asarray(rows,dtype=float)
    except OverflowError as exc:
        raise ValueError(f"Out of range {key}") from exc
    if not np.isfinite(data).all() or np.max(np.abs(data)) > _LIMIT:
        raise ValueError(f"Non-finite or out of range {key}")
    return data.astype(np.int32) if index else data


def _unit(v):
    size = np.linalg.norm(v,axis=-1,keepdims=True)
    if not (size > 1.e-20).all():
        raise ValueError("A normal or triangle has zero length")
    return v / size


def _pack(points, normals=None, uv=None):
    # Keep indexed data vectorized. A dictionary entry per corner can cost
    # more RAM than the whole BVH of an imported mesh.
    p = np.asarray(points,dtype="f")
    tri = np.zeros((len(p),24),"f")
    tri[:,:3] = p[:,0]
    edges = p[:,1:]-p[:,:1]
    tri[:,3:9] = edges.reshape(-1,6)
    face = np.cross(edges[:,0],edges[:,1])
    if not np.any(face,axis=1).all():
        raise ValueError("Degenerate triangle at float32 precision")
    out = tri[:,9:18].reshape(-1,3,3)
    if isinstance(normals,dict):
        # Mesh.tube supplies only the curved sides. Keep flat caps.
        out[:] = _unit(face)[:,None]
        out[list(normals)] = list(normals.values())
    else:
        out[:] = _unit(face)[:,None] if normals is None else normals
    if uv is not None:
        # Keep seams and unwrapped coordinates attached to their corners
        # through the BVH permutation. Wrapping belongs to the sampler.
        tri[:,18:24] = uv.reshape(-1,6)
    if not np.isfinite(tri).all():
        raise ValueError("Non-finite triangle record")
    nodes, order = bvh(p)
    return nodes, tri[order]


def _mesh(spec):
    p = _table(spec,"vertices",3,3*MAX_TRIANGLES)
    f = _table(spec,"triangles",3,MAX_TRIANGLES,index=True)
    if f.min() < 0 or f.max() >= len(p):
        raise ValueError("Triangle index outside vertex array")
    normals = uv = None
    if "normals" in spec:
        n = _table(spec,"normals",3,len(p))
        if len(n) != len(p):
            raise ValueError("Expected one normal per vertex")
        normals = _unit(n)[f]
    if "uv" in spec:
        coords = _table(spec,"uv",2,len(p))
        if len(coords) != len(p):
            raise ValueError("Expected one uv pair per vertex")
        uv = coords.astype("f")[f]
    return _pack(p[f],normals,uv)


def _grid(height, width, wrap=False):
    """Triangulate consistent outward winding with an optional periodic axis."""
    rows = np.arange(height*width,dtype=np.int32).reshape(height,width)
    if wrap:
        rows = np.column_stack((rows, rows[:,0]))
    a,b,c,d = rows[:-1,:-1], rows[:-1,1:], rows[1:,1:], rows[1:,:-1]
    return np.stack((a,b,c,a,c,d),axis=-1).reshape(-1,3)


def _box(spec, segments):
    size = _vector(spec,"size",1.e-6)
    radius = _number(spec.get("bevel",0),"bevel",0.,size.min()/2)
    if not radius:
        mesh = Mesh()
        mesh.box((0.,0.,0.),size,mesh.mat((1.,1.,1.)))
        return _pack(mesh.points)
    # Six charts of a rounded cuboid. Map edge strips using equal angle
    # increments, keeping the position and normals identical on both seams.
    core = size*.5-radius
    t = np.tan(np.linspace(0,pi/4,1+(segments+7)//8))
    t[-1] = 1.
    coords = [np.r_[-t[::-1], t[int(x==0):]] for x in core]
    points, normals = [], []
    for i in range(3):
        u,v = (i+1)%3,(i+2)%3
        a,b = np.meshgrid(coords[u],coords[v])
        f = _grid(*a.shape)
        for side in (-1,1):
            raw = np.empty((a.size,3))
            raw[:,i],raw[:,u],raw[:,v] = side,a.ravel(),b.ravel()
            n = _unit(raw)
            base = np.where(np.signbit(raw),-core,core)
            index = f if side>0 else f[:,::-1]
            points.append((base+radius*n)[index])
            normals.append(n[index])
    return _pack(np.concatenate(points),np.concatenate(normals))


def _ring(segments):
    a = np.arange(segments)*(2*pi/segments)
    return np.stack((np.cos(a),np.sin(a),np.zeros(segments)),axis=1)


def _sphere(spec, segments, rock=False):
    if not rock and "radii" in spec:
        if "radius" in spec:
            raise ValueError("Choose radius or radii")
        radii = _vector(spec,"radii",1.e-6)
    else:
        radii = _number(spec.get("radius"),"radius",1.e-6)
    # Collapse the poles before displacement so even steep facets share
    # one position and one normal there.
    rings = segments//2
    lat = np.linspace(-pi/2,pi/2,rings+1)[:,None]
    p = _ring(segments)[None,:,:] * np.cos(lat)[:,:,None]
    p[:,:,2] = np.sin(lat)
    p[[0,-1],:,:2] = 0.
    p = p.reshape(-1,3)
    f = _grid(rings+1,segments,True)
    f[f<segments] = 0
    f[f>=len(p)-segments] = len(p)-1
    f = f[(f[:,0]!=f[:,1]) & (f[:,1]!=f[:,2])]
    if not rock:
        return _pack((p*radii)[f],_unit(p/radii)[f])
    seed = _number(spec.get("seed",0),"seed",0,2**32-1,integer=True)
    rng = np.random.default_rng(seed)
    # Intersect a radial hull with random cleavage planes. Smaller bands
    # of relief soften the facets without changing the watertight topology.
    radial = np.ones(len(p))
    for axis in _unit(rng.normal(size=(14,3))):
        radial = np.minimum(radial,rng.uniform(.70,.95)/np.maximum(.1,p@axis))
    for scale,gain in ((5,.029),(11,.017),(23,.008),(46,.004)):
        radial += gain*np.sin(p@rng.normal(size=(3,3))*scale+rng.uniform(0,2*pi,3)).sum(axis=1)
    vertices = p*radial[:,None]*radii*(1.,.86,.72)
    tri = vertices[f]
    cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    n = np.zeros_like(vertices)
    for col in f.T:
        np.add.at(n,col,cross)
    return _pack(tri,_unit(n[f]))


def _revolve(spec,segments):
    if spec["shape"]=="torus":
        r = _number(spec.get("radius"),"radius",1.e-6)
        minor = _number(spec.get("minor"),"minor",1.e-6)
        if minor>=r:
            raise ValueError("A torus needs minor < radius")
        steps = max(12,segments//2)
        angle = np.linspace(0,2*pi,steps+1)
        unit = np.stack((np.cos(angle),np.sin(angle)),axis=1)
        unit[-1] = unit[0]
        profile = unit*minor + (r,0.)
        low,high = unit[:-1],unit[1:]
    else:
        profile = _table(spec,"profile",2,1+MAX_TRIANGLES//(segments*2))
        if len(profile)<2 or np.any(profile[:,0]<0) or np.any(profile[1:-1,0]==0):
            raise ValueError("Use [radius,z] pairs, with axis contacts only at the ends")
        if not np.any(profile[:,0]):
            raise ValueError("The profile must leave the axis")
        radial = _unit(np.diff(profile,axis=0)[:,::-1]*(1.,-1.))
        low,high = radial.copy(),radial.copy()
        # Blend small changes of slope and retain sharp corners at a rim.
        ids = np.arange(0 if np.array_equal(profile[0],profile[-1]) else 1,len(radial))
        ids = ids[(radial[ids-1]*radial[ids]).sum(axis=1)>.55]
        low[ids] = high[ids-1] = _unit(radial[ids-1]+radial[ids])
    ring = _ring(segments)
    def revolve(rows):
        xyz = rows[:,0,None,None]*ring
        xyz[:,:,2] = rows[:,1,None]
        return xyz.reshape(-1,3)
    f = _grid(len(profile),segments,True)
    if profile[0,0]==0:
        f = np.vstack((f[1:2*segments:2],f[2*segments:]))
    if profile[-1,0]==0:
        f = np.vstack((f[:-2*segments],f[-2*segments::2]))
    # A crease shares vertices but has independent normals on each side.
    idx = f + segments*(f[:,:1]//segments)
    n = revolve(np.stack((low,high),axis=1).reshape(-1,2))
    return _pack(revolve(profile)[f],n[idx])


def pack(spec):
    """Build one named type of primitive or a zero-based indexed mesh."""
    if not isinstance(spec,dict) or type(spec.get("shape")) is not str:
        raise ValueError("Expected a shape object")
    kind = spec["shape"]
    if kind not in FIELDS:
        raise ValueError("Expected shape from " + ", ".join(FIELDS))
    if spec.keys()-FIELDS[kind]-{"shape"}:
        raise ValueError(f"Allowed fields for {kind} are shape, " + ", ".join(sorted(FIELDS[kind])))
    if kind=="mesh":
        return _mesh(spec)
    segments = _number(spec.get("segments",_SEGMENTS[kind]),"segments",
                       6 if kind in ("sphere","rock") else 3,256,integer=True)
    if kind=="box":
        return _box(spec,segments)
    if kind in ("sphere","rock"):
        return _sphere(spec,segments,kind=="rock")
    if kind in ("torus","lathe"):
        return _revolve(spec,segments)
    radius = _number(spec.get("radius"),"radius",1.e-6)
    if kind=="tube":
        a,b = _vector(spec,"a"),_vector(spec,"b")
        if np.linalg.norm(a-b)<1.e-6:
            raise ValueError("A tube needs distinct endpoints")
    else:
        z = _number(spec.get("height"),"height",1.e-6)*.5
        a,b = (0.,0.,-z),(0.,0.,z)
    mesh = Mesh()
    mesh.tube(a,b,radius,mesh.mat((1.,1.,1.)),segments)
    return _pack(mesh.points,mesh.normals)
