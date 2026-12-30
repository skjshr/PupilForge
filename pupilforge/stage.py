"""Compile a declarative shot into resident meshes and per-frame transforms."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from . import assets, shapes, tracks


PASSES = ("beauty", "clay", "normal", "depth", "albedo", "id")
PATTERNS = ("solid", "wood", "stone", "brushed", "fabric", "concrete",
            "marble", "ceramic", "rubber", "ice")
PRESETS = ("workbench", "orbit")
_FIELDS = {"frames","aspect","camera","environment","materials","objects","lights",
           "bounces","shutter","exposure"}
_TRANSFORM = {"position","rotation","scale","material","parent","keys"}
_MAX_BYTES = 32 * 1024 * 1024
_MAX_MOTION_BYTES = 256 * 1024 * 1024


def number(value, low, high, name, integer=False):
    if type(value) not in ((int,) if integer else (int,float)) or not low <= value <= high:
        raise ValueError(f"Expected {name} between {low} and {high}")
    return value


def _rgb(value, limit=1.):
    if not isinstance(value,list) or len(value) != 3:
        raise ValueError("Use a linear RGB triple")
    return [number(c,0,limit,"channel") for c in value]


def _table(table, limit, name, minimum=1):
    if (not isinstance(table,dict) or not minimum <= len(table) <= limit
            or any(not isinstance(k,str) or not 0<len(k)<=128 or
                   not isinstance(v,dict) for k,v in table.items())):
        raise ValueError(f"Expected {minimum}..{limit} named {name}")
    return table


def _material(spec, names):
    allowed = {"color","roughness","emit","metal","transmission","ior","pattern",
               "scale","bump","accent","texture"}
    if spec.keys()-allowed:
        raise ValueError("Unknown material field: " + str(spec.keys()-allowed))
    base = _rgb(spec.get("color",[.5]*3))
    if "texture" in spec:
        if "pattern" in spec or spec["texture"] not in names:
            raise ValueError("Use a texture from the host scene instead of a procedural pattern")
        pattern = len(PATTERNS) + names.index(spec["texture"])
    else:
        label = spec.get("pattern","solid")
        if label not in PATTERNS:
            raise ValueError("Unknown pattern. Choose " + ", ".join(PATTERNS))
        pattern = PATTERNS.index(label)
    return [*base, number(spec.get("roughness",.5),0,1,"roughness"),
            *_rgb(spec.get("emit",[0]*3),1e5), number(spec.get("metal",0),0,1,"metal"),
            number(spec.get("transmission",0),0,1,"transmission"),
            number(spec.get("ior",1.5),1,3,"ior"), pattern,
            number(spec.get("scale",1),1e-5,1e5,"pattern scale"),
            number(spec.get("bump",0),0,1,"bump"),
            *_rgb(spec.get("accent",[v*.5 for v in base]))]


def _canonical(document):
    # Preserve object order for the ID pass, including across scene edits.
    try:
        data = json.dumps(document, allow_nan=False, separators=(",",":")).encode()
    except (TypeError,RecursionError,OverflowError,ValueError) as exc:
        raise ValueError("Expected finite JSON data") from exc
    if len(data) > _MAX_BYTES:
        raise ValueError("Scene description exceeds 32 MiB")
    return data


def load(path):
    """Read a trusted host document. Agent requests cannot pass a path."""
    if isinstance(path,dict):
        return json.loads(_canonical(path)), None
    if path == "new":
        return {"materials":{"grey":{}}, "objects":{"subject":{
            "shape":"sphere","radius":.75,"position":[0,0,1],"material":"grey"}}}, None
    if path in PRESETS:
        path = Path(__file__).parent / "scenes" / (path+".json")
    src = Path(path).resolve(strict=True)
    if src.suffix.lower() != ".json" or not src.is_file() or src.stat().st_size > _MAX_BYTES:
        raise ValueError("Expected a local scene .json of at most 32 MiB")
    try:
        return json.loads(src.read_bytes()), src.parent
    except RecursionError as exc:
        raise ValueError("Scene nested too deeply") from exc


def merged(base, patch):
    """JSON merge patch. Null removes a property and lists replace whole lists."""
    if not isinstance(patch,dict):
        raise ValueError("Expected a scene patch object")
    result = dict(base) if isinstance(base,dict) else {}
    for k,v in patch.items():
        if v is None:
            result.pop(k,None)
        else:
            result[k] = merged(result.get(k),v) if isinstance(v,dict) else v
    return result


def _dynamic(spec):
    return spec.get("shape") == "water" or (spec.get("shape") == "mesh" and "deform" in spec)


def _radius(tree):
    # Local BVH root bounds include every vertex, including smooth faces.
    return float(np.linalg.norm(np.maximum(abs(tree[1,:3]),abs(tree[1,3:6]))))


def _replace(buffer, start, rows):
    if isinstance(buffer, np.ndarray):
        buffer[start:start+len(rows)] = rows
    else:
        buffer.write_rows(start, np.ascontiguousarray(rows, np.float32))


@dataclass
class _Animated:
    clip: object
    nodes: int
    faces: int
    radius: float


@dataclass
class Geometry:
    keys: tuple
    offsets: dict
    nodes: object
    faces: object
    digest: bytes
    triangles: int
    dynamic: dict
    frame: int | None = 1

    def seek(self, frame):
        # Edits share these buffers. Track the resident frame here, never on
        # a particular Stage, and invalidate it before any partial updates.
        if self.frame == frame:
            return
        self.frame = None
        for key, block in self.dynamic.items():
            tree, triangles = shapes.pack(block.clip.sample(frame))
            if len(tree) != block.nodes or len(triangles) != block.faces:
                raise ValueError("Animated meshes must keep the same topology")
            node, face, _ = self.offsets[key]
            _replace(self.nodes, node, tree)
            _replace(self.faces, face, triangles)
            block.radius = _radius(tree)
        self.frame = frame


def _geometry(tracer, keys, unique, previous, root, imports, frames):
    if previous and previous.keys == keys:
        return previous
    node_parts, face_parts, offsets = [], [], {}
    dynamic = {}
    nodes = faces = motion_bytes = 0
    for key in keys:
        spec = unique[key]
        clip = None
        if _dynamic(spec):
            if spec["shape"] == "water":
                from .water import compile_surface
                clip = compile_surface(spec, frames)
            else:
                from .deform import compile_mesh
                clip = compile_mesh(spec, frames)
            motion_bytes += clip.nbytes
            if motion_bytes > _MAX_MOTION_BYTES:
                raise ValueError("Dynamic geometry exceeds 256 MiB of motion data")
            tree, triangles = shapes.pack(clip.sample(1))
        elif spec.get("shape") == "obj":
            if set(spec) != {"shape", "file"}:
                raise ValueError("An OBJ needs a file and no other shape fields")
            path = spec["file"]
            if not isinstance(path,str):
                raise ValueError("OBJ requires a relative filename")
            if path not in imports:
                imports[path] = shapes.pack(assets.obj(root,path))
            tree, triangles = imports[path]
        else:
            tree, triangles = shapes.pack(spec)
        radius = _radius(tree)
        if clip is not None:
            dynamic[key] = _Animated(clip, len(tree), len(triangles), radius)
        offsets[key] = (nodes, faces, radius)
        nodes += len(tree)
        faces += len(triangles)
        if faces > 1_000_000:
            raise ValueError("More than one million unique triangles")
        node_parts.append(tree)
        face_parts.append(triangles)
    a,b = np.concatenate(node_parts), np.concatenate(face_parts)
    return Geometry(keys, offsets, tracer.resident(a), tracer.resident(b),
                    sha256(memoryview(b)).digest(), faces, dynamic)


class Stage:
    def __init__(self, tracer, document, signature, *, root=None, previous=None):
        if not isinstance(document,dict) or document.keys()-_FIELDS:
            raise ValueError("Expected scene keys: " + ", ".join(sorted(_FIELDS)))
        blob = _canonical(document)
        self.document = document = json.loads(blob)
        self.frames = number(document.setdefault("frames",96),3,2400,"frames",True)
        self.aspect = document.get("aspect",[9,16])
        if self.aspect not in ([9,16],[16,9],[1,1]):
            raise ValueError("Use aspect [9,16], [16,9] or [1,1]")
        self.exposure = number(document.get("exposure",0),-8,8,"exposure")
        materials = _table(document.get("materials"),256,"materials")
        objects = _table(document.get("objects"),1024,"objects")
        lights = _table(document.get("lights",{}),64,"lights",0)
        env = document.get("environment",{})
        if not isinstance(env,dict) or env.keys()-{"horizon","zenith","ground","fog"}:
            raise ValueError("Unknown environment settings")
        # A look change never re-interpolates or repacks the object tracks.
        # IDs depend on dictionary order. Compare the encoded records exactly.
        self.layout = sha256(_canonical([self.frames,list(materials),objects])).digest()
        reuse = previous is not None and previous.layout == self.layout
        self.poses,self.lights,self.cameras = tracks.motion(
            document, poses=previous.poses if reuse else None)
        self.spin = previous.spin if reuse else tracks.spins(self.poses)
        cam = self.cameras
        cam[:,18:21] = (len(objects),len(lights),number(document.get("bounces",4),1,8,"bounces",True))
        cam[:,22] = number(document.get("shutter",.5),0,1,"shutter")/24.
        cam[:,24:33] = [*_rgb(env.get("horizon",[.35,.42,.5]),1e4),
                        *_rgb(env.get("zenith",[.09,.15,.26]),1e4),
                        *_rgb(env.get("ground",[.04,.03,.02]),1e4)]
        cam[:,33] = number(env.get("fog",0),0,2,"fog")
        self.imports = dict(previous.imports) if previous is not None else {}
        if reuse:
            self.geometry, self.animated = previous.geometry, previous.animated
        else:
            unique, parts = {}, []
            for name, item in objects.items():
                material = item.get("material")
                if not isinstance(material,str) or material not in materials:
                    raise ValueError(f"{name} needs a declared material")
                spec = {k:v for k,v in item.items() if k not in _TRANSFORM}
                # A clip's validated tracks and solver depend on the shot length.
                key = sha256(_canonical([self.frames,spec] if _dynamic(spec) else spec)).digest()
                unique[key] = spec
                parts.append((key,material))
            keys = tuple(unique)
            self.geometry = _geometry(tracer,keys,unique,previous.geometry if previous else None,
                                      root,self.imports,self.frames)
            ids = {name:i for i,name in enumerate(materials)}
            self.animated = []
            for i,(key,material) in enumerate(parts):
                node, face, radius = self.geometry.offsets[key]
                if key in self.geometry.dynamic:
                    self.animated.append((i,self.geometry.dynamic[key]))
                self.poses[:,i,:3] = node, face, ids[material]
                self.poses[:,i,19] = radius*self.poses[:,i,18]+.0001
        if not all(np.isfinite(a).all() for a in (self.poses,self.lights,cam)):
            raise ValueError("Invalid transform or light")
        if previous is not None:
            self.names,self.textures,self.art = previous.names,previous.textures,previous.art
        else:
            paths = [s["texture"] for s in materials.values() if "texture" in s]
            if not all(isinstance(p,str) for p in paths):
                raise ValueError("Use relative texture filenames")
            self.names = list(dict.fromkeys(paths))
            atlas = assets.texture_atlas(root,self.names)
            self.textures = tracer.resident(atlas)
            self.art = sha256(memoryview(atlas)).digest()
        self.materials = np.asarray([_material(spec,self.names) for spec in materials.values()],"f")
        # Exposure is applied to the linear result. Keep identical transport
        # reusable across grades while still versioning the exact document.
        basis = sha256(signature + self.geometry.digest + self.art + self.materials.tobytes())
        self.revision = sha256(basis.digest() + _canonical(document)).hexdigest()[:16]
        basis.update(_canonical({k:v for k,v in document.items() if k!="exposure"}))
        self.radiance_key = basis.digest()

    def width(self,height):
        x,y = self.aspect
        return 2*round(height*x/y/2)

    def trace(self,tracer,frame,height,samples,layer):
        number(frame,1,self.frames,"frame",True)
        number(height,32,2160,"height",True)
        if layer not in PASSES:
            raise ValueError("Unknown render pass")
        camera = self.cameras[frame-1].copy()
        camera[:2] = self.width(height), height
        camera[15] *= height
        camera[34] = PASSES.index(layer)
        if self.spin is not None and samples>1 and camera[22]>0:
            camera[35] = 1.
            camera = np.concatenate((camera,self.spin[frame-1].ravel()))
        poses = self.poses[frame-1]
        if self.animated:
            self.geometry.seek(frame)
            poses = poses.copy()
            for i,block in self.animated:
                poses[i,19] = block.radius*poses[i,18]+.0001
        return tracer.render(self.geometry.nodes,self.geometry.faces,poses,
                             self.materials,self.lights[frame-1],self.textures,camera,samples)
