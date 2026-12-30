"""Host-only scene assets. Materials never trigger an additional file lookup."""
from math import hypot, isfinite
from pathlib import Path, PureWindowsPath

import cv2 as cv
import numpy as np


_MAX_FILE = 32 * 1024 * 1024
_MAX_FLOATS = 1 << 24  # Every float offset in the GPU header must be exact.


def _path(root, name, suffixes):
    if root is None or not isinstance(name, str) or not name or "\x00" in name:
        raise ValueError("Assets require a host scene directory and a relative filename")
    # Check Windows drive-relative, UNC and alternate stream syntax even on POSIX.
    path = PureWindowsPath(name)
    if path.anchor or ":" in name or ".." in path.parts or path.suffix.lower() not in suffixes:
        raise ValueError("Invalid scene asset path or extension")
    try:
        base = Path(root).resolve(strict=True)
        asset = base.joinpath(*path.parts).resolve(strict=True)
        if not asset.is_relative_to(base) or not asset.is_file():
            raise ValueError("Asset must be a file inside the scene directory")
        if asset.stat().st_size > _MAX_FILE:
            raise ValueError("Asset exceeds 32 MiB")
        return asset
    except (OSError, RuntimeError, TypeError) as exc:
        raise ValueError("Scene asset is missing or inaccessible") from exc


def _index(value, count):
    n = int(value)
    if n == 0 or abs(n) > count:
        raise ValueError("OBJ index out of range")
    return n - 1 if n > 0 else count + n


def _corner(token, nv, nt, nn):
    fields = token.split(b"/")
    if len(fields) > 3:
        raise ValueError("Invalid OBJ corner")
    uv = _index(fields[1], nt) if len(fields) >= 2 and fields[1] else None
    normal = _index(fields[2], nn) if len(fields) == 3 else None
    return _index(fields[0], nv), uv, normal


def _triangulate(face, vertices):
    """Project onto the dominant plane and clip ears, preserving input winding."""
    if len(face) == 3:
        yield face
        return
    p = [vertices[i] for i, _, _ in face]
    def area(i, j):
        return sum(a[i]*b[j] - a[j]*b[i] for a,b in zip(p, p[1:]+p[:1]))
    x, y = max(((0,1), (1,2), (2,0)), key=lambda axes: abs(area(*axes)))
    winding = 1 if area(x, y) > 0 else -1

    def side(i, j, k):
        a, b, c = p[i], p[j], p[k]
        return winding*((b[x]-a[x])*(c[y]-a[y]) - (b[y]-a[y])*(c[x]-a[x]))

    ids = list(range(len(face)))
    if all(side(ids[i-2],ids[i-1],k)>0 for i,k in enumerate(ids)):
        for i in range(1,len(face)-1):
            yield face[0], face[i], face[i+1]
        return
    while len(ids) > 3:
        for pos,b in enumerate(ids):
            a,c = ids[pos-1],ids[(pos+1)%len(ids)]
            if side(a,b,c) <= 0:
                continue
            if any(side(a,b,t)>=0 and side(b,c,t)>=0 and side(c,a,t)>=0
                   for t in ids if t not in (a,b,c)):
                continue
            yield face[a], face[b], face[c]
            ids.pop(pos)
            break
        else:
            raise ValueError("Cannot triangulate OBJ polygon")
    yield tuple(face[i] for i in ids)


def _mesh(vertices, texcoords, normals, triangles, corner_uv, corner_normals):
    if not triangles:
        raise ValueError("OBJ has no faces")
    if not corner_normals and not corner_uv:
        return dict(shape="mesh",vertices=vertices,triangles=triangles)
    # One position can have distinct texture seams and hard-edge normals.
    points, uv, directions, lookup = [], [], [], {}
    for t, tri in enumerate(triangles):
        ids = corner_normals.get(t, (None,)*3)
        tex = corner_uv.get(t, (None,)*3)
        if corner_normals and None in ids:
            a, b, c = (vertices[i] for i in tri)
            x,y,z = (u-v for u,v in zip(b,a))
            i,j,k = (u-v for u,v in zip(c,a))
            flat = (y*k-z*j, z*i-x*k, x*j-y*i)
            length = hypot(*flat)
            if not length:
                raise ValueError("Degenerate OBJ face")
            flat = tuple(component/length for component in flat)
        indices = []
        for i, u, j in zip(tri, tex, ids):
            key = (i, u, -1-t if corner_normals and j is None else j)
            if key not in lookup:
                lookup[key] = len(points)
                points.append(vertices[i])
                if corner_uv:
                    uv.append([0.,0.] if u is None else texcoords[u])
                if corner_normals:
                    directions.append(flat if j is None else normals[j])
            indices.append(lookup[key])
        triangles[t] = tuple(indices)
    mesh = dict(shape="mesh",vertices=points,triangles=triangles)
    if directions:
        mesh["normals"] = directions
    if uv:
        mesh["uv"] = uv
    return mesh


def obj(root, filename):
    """Read a mesh with OBJ UVs and normals. Never load MTLs or includes."""
    path = _path(root, filename, (".obj",))
    vertices, texcoords, normals = [], [], []
    fields = {b"v":vertices, b"vt":texcoords, b"vn":normals}
    triangles, corner_uv, corner_normals = [], {}, {}
    try:
        with path.open("rb") as f:
            for n, line in enumerate(f, 1):
                if len(line)>65536:
                    raise ValueError("OBJ line exceeds 64 KiB")
                parts = line.removeprefix(b"\xef\xbb\xbf").partition(b"#")[0].split()
                if not parts:
                    continue
                kind = parts[0]
                if kind in fields:
                    vec = tuple(map(float, parts[1:4]))
                    minimum = 1 if kind==b"vt" else 3
                    if len(vec)<minimum or any(not isfinite(x) or abs(x)>1e6 for x in vec):
                        raise ValueError("Invalid OBJ coordinates")
                    target = fields[kind]
                    if len(target)>=900000:
                        raise ValueError("Too many OBJ coordinates")
                    if kind==b"vn" and not any(vec):
                        raise ValueError("Zero OBJ normal")
                    if kind==b"vt":
                        vec = [vec[0],vec[1] if len(vec)>1 else 0.]
                    target.append(vec)
                elif kind==b"f":
                    if not 3 <= len(parts)-1 <= 256:
                        raise ValueError("Expected 3 to 256 corners per OBJ face")
                    if len(triangles)+len(parts)-3 > 300000:
                        raise ValueError("OBJ exceeds 300000 triangles")
                    face = [_corner(token,len(vertices),len(texcoords),len(normals)) for token in parts[1:]]
                    for tri in _triangulate(face,vertices):
                        ids, uv, directions = zip(*tri)
                        # A partial UV triangle has no well-defined interpolation.
                        # Three zero UVs select the shader's triplanar fallback.
                        if None not in uv:
                            corner_uv[len(triangles)] = uv
                        if any(j is not None for j in directions):
                            corner_normals[len(triangles)] = directions
                        triangles.append(ids)
    except OSError as exc:
        raise ValueError("Cannot read OBJ") from exc
    except ValueError as exc:
        raise ValueError(f"Invalid OBJ data on line {n}") from exc
    return _mesh(vertices,texcoords,normals,triangles,corner_uv,corner_normals)


def _image(path):
    try:
        encoded = path.read_bytes()
        if len(encoded)>_MAX_FILE or not encoded.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("Expected a PNG or JPEG of at most 32 MiB")
        img = cv.imdecode(np.frombuffer(encoded,np.uint8),
                          cv.IMREAD_COLOR | cv.IMREAD_ANYDEPTH | cv.IMREAD_IGNORE_ORIENTATION)
    except (OSError, cv.error) as exc:
        raise ValueError("Unreadable texture") from exc
    if img is None or img.dtype not in (np.uint8,np.uint16):
        raise ValueError("Expected a PNG or JPEG texture")
    return img


def texture_atlas(root, names):
    """Pack sRGB image files into a bounded linear RGB atlas with mip levels."""
    if not isinstance(names,(tuple,list)) or len(names)>1024:
        raise ValueError("Expected at most 1024 image names")
    if not names:
        return np.zeros(1,"f")
    total = 4*len(names)
    images = []
    for name in names:
        image = _image(_path(root,name,(".jpg",".jpeg",".png")))
        total += image.size
        if total>_MAX_FLOATS:
            raise ValueError("Texture atlas exceeds 64 MiB")
        images.append(image)
    # Reserve space for all base images before adding downsampled levels.
    # A 2048² texture fits by dropping the last 1×1 level.
    sizes = [[img.shape[1::-1]] for img in images]
    while True:
        changed = False
        for chain in sizes:
            w,h = chain[-1]
            if (w,h)==(1,1):
                continue
            w,h = max(1,w//2),max(1,h//2)
            if total + w*h*3 <= _MAX_FLOATS:
                chain.append((w,h))
                total += w*h*3
                changed = True
        if not changed:
            break
    atlas = np.empty(total,"f")
    offset = 4*len(names)
    tables = {}
    for i,(img, chain) in enumerate(zip(images,sizes)):
        atlas[4*i:4*i+4] = offset, *chain[0], len(chain)-1
        if img.dtype not in tables:
            peak = np.iinfo(img.dtype).max
            x = np.arange(peak+1, dtype="f")/peak
            tables[img.dtype] = np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
        for level,(w,h) in enumerate(chain):
            buf = atlas[offset:offset+w*h*3].reshape(h,w,3)
            if level:
                cv.resize(last, (w,h), dst=buf, interpolation=cv.INTER_AREA)
            else:
                # Convert in strips so lookup never allocates a second full float image.
                for y in range(0,h,64):
                    buf[y:y+64] = tables[img.dtype][img[y:y+64,:,::-1]]
            last = buf
            offset += buf.size
    return atlas
