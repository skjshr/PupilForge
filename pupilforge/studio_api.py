"""Scene-mode tools. All paths and file permissions belong to the host."""
import json
from pathlib import Path
import uuid

from .stage import PASSES, PATTERNS, _canonical


def _range(a,b):
    return dict(type="integer",minimum=a,maximum=b)


def _array(item,low,high):
    return dict(type="array",items=item,minItems=low,maxItems=high)


def tools(writable,has_reference=False):
    result = []
    rev = {"type":"string","description":"Revision returned by describe, edit or preview."}
    def add(name,description,required=(),**props):
        inputs = dict(type="object",properties=props,required=list(required),
                      additionalProperties=False)
        result.append(dict(name=name,description=description,inputSchema=inputs,
                           annotations=dict(readOnlyHint=name not in ("edit","save_scene","export"),
                                            destructiveHint=False,openWorldHint=False)))
    query = dict(revision=rev,height=_range(32,2160),samples=_range(1,1024))
    frame = _range(1,2400)
    obj = dict(type="object")
    add("describe","Read the scene, coordinate system, controls and current revision. "
        "Request document=true to inspect or retain the JSON for replay.",document=dict(type="boolean"))
    add("edit","Commit a JSON merge patch or replace the whole scene in this worker. "
        "Null removes a key. Arrays replace whole arrays. Requires current revision. "
        "Agent requests can reuse loaded assets but cannot open new files.",
        ("revision",),revision=rev,patch=obj,scene=obj)
    add("preview","Render matching times from this scene. Inspect geometry and lighting separately.",
        frames=_array(frame,1,6),layer=dict(type="string",enum=list(PASSES)),**query)
    add("compare","Preview JSON merge patches separately. First row is original. Apply a chosen "
        "patch with edit. This action keeps the original scene.",("patches",),
        patches=_array(obj,1,6),frames=_array(frame,1,4),**dict(query,height=_range(32,720)))
    add("compose","Measure visible bounds of named objects across matched times. Propose camera aim "
        "and lens edits for a centred subject. Fill is the largest width or height fraction "
        "over those times. Zero pixels means no primary hits, including through glass.",
        ("subjects",), subjects=_array(dict(type="string"),1,128),frames=_array(frame,1,4),
        fill=dict(type="number",minimum=.05,maximum=.95),revision=rev)
    add("optimize","Fit exposure and light power in memory. Optionally target normalized regions "
        "with sRGB means. Check the retraced evidence before accepting the returned patch via edit.",
        frames=_array(frame,1,3),lights=_array(dict(type="string"),0,4),
        targets=_array(dict(type="object",properties={
            "rect":_array(dict(type="number",minimum=0,maximum=1),4,4),
            "rgb":_array(dict(type="number",minimum=0,maximum=1),3,3)},
            required=["rect","rgb"],additionalProperties=False),1,8),
        count=_range(16,1024),rounds=_range(1,6),revision=rev)
    add("review","Inspect every time in this shot or inclusive [first,last] window. "
        "Give at least three frames. Check the returned evidence for missed defects.",
        window=_array(frame,2,2),**query)
    add("simulate","Preview rigid motion or triggered fragmentation. Supply either bodies "
        "(object names to mass, velocity, restitution, friction) or fracture "
        "(subject, frame, optional point, impulse and pieces). Apply the returned patch with edit.",
        bodies=obj,fracture=obj,water=dict(type="boolean",description="Generate ripples at sphere crossings."),frames=_array(frame,1,3),revision=rev,start_frame=frame,
        substeps=_range(1,32),floor=dict(type="number"),gravity=_array(dict(type="number"),3,3))
    if has_reference:
        add("match","Diagnose a shot against the host photo or video. Rows show reference, original, "
            "proposal and residual. Use aligned only for matching views. Inspect the worst region, "
            "send optional alternative patches and re-run. Zero rounds only measures. Accept with edit.",
            frames=_array(frame,1,3),revision=rev,rounds=_range(0,8),aligned=dict(type="boolean"),
            patches=_array(obj,1,6),materials=_array(dict(type="string"),0,12))
    if writable:
        add("export","Stream the selected frames at 24fps to a new silent MP4 under the host output directory.",
            ("revision",),start_frame=frame,frames=frame,**query)
        add("save_scene","Save a self-contained JSON scene to a new file under the host output directory.",
            ("revision",),revision=rev)
    return result


def describe(studio,document=False):
    if type(document) is not bool:
        raise ValueError("document must be boolean")
    content = studio.active.document
    meta = dict(**studio.info(),fps=24,passes=list(PASSES),patterns=list(PATTERNS),
                object_names=list(content["objects"]),material_names=list(content["materials"]),
                light_names=list(content.get("lights",{})),
                format=("Metres, Z up, linear RGB. Root keys frames, aspect [9,16] / [16,9] / [1,1], "
                        "camera {eye,target,up,fov,focus,aperture}, environment {horizon,zenith,ground,fog}, "
                        "exposure EV, shutter, bounces, materials {name:{color,roughness,metal,transmission,ior,"
                        "emit,pattern,accent,scale,bump}}, lights {name:{position,color,radius,power}}, "
                        "objects {name:{material,shape,position,rotation in XYZ degrees,scale,parent}}. "
                        "Shape fields: box size and bevel, sphere radius or radii, cylinder radius and height, "
                        "tube a,b,radius, torus radius,minor, rock radius,seed, lathe profile of [r,z] pairs, "
                        "water size, mesh vertices, triangles, optional uv, normals and deform. Use keys:[{frame:1,...},{frame:24,...}] for transforms, "
                        "camera and lights. All time indices start at 1. See docs/scene-format.md."))
    if studio.reference is not None:
        meta["reference"] = studio.reference.info()
    if document:
        meta["document"] = json.loads(_canonical(content))
    return meta


def save(studio, dest, revision):
    studio._check(revision)
    if not isinstance(revision,str):
        raise ValueError("Choose a reviewed revision")
    # A scene moved to another directory would lose its relative assets.
    if studio.active.names or studio.active.imports:
        raise ValueError("Keep relative assets with the host document. Use describe to retrieve the edited JSON.")
    payload = _canonical(studio.active.document)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(payload)
    return dict(file=dest.name,revision=studio.revision)


def action(studio,name,args,directory=None):
    spec = next((tool["inputSchema"] for tool in tools(directory is not None,studio.reference is not None) if tool["name"]==name),None)
    if not spec or not isinstance(args,dict) or args.keys()-spec["properties"].keys():
        raise ValueError("Unsupported scene tool or arguments")
    if set(spec["required"])-args.keys() or any(v is None for v in args.values()):
        raise ValueError("Missing or null scene argument")
    if name=="describe":
        return describe(studio,**args),None
    if name=="edit":
        return studio.edit(**args),None
    if name=="save_scene":
        dest = Path(directory) / ("scene-"+uuid.uuid4().hex+".json")
        return save(studio,dest,args["revision"]),None
    if name=="export":
        return studio.export(directory,**args),None
    if name=="match":
        from .matching import match
        return match(studio,**args)
    if name=="simulate":
        from .simulate import simulate
        return simulate(studio,**args)
    if name=="compose":
        from .framing import compose
        return compose(studio,**args)
    if name=="optimize":
        from .relight import optimize
        return optimize(studio,**args)
    return getattr(studio,name)(**args)


def cli(backend,scene,name,args,directory,out,reference=None):
    from .studio import Studio
    from .stage import load
    if name=="doctor":
        name="describe"
    source = args.pop("from_report",None)
    patch = args.pop("patch",None)
    if source and (patch is not None or "revision" in args):
        raise ValueError("Choose a scene report or manual changes")
    if source:
        recipe,_ = load(source)
        if (not isinstance(recipe,dict) or not isinstance(recipe.get("revision"),str)
                or not isinstance(recipe.get("candidate_revision"),str)
                or not isinstance(recipe.get("patch"),dict)):
            raise ValueError("Expected a scene optimization report")
    if name=="apply" and not out:
        raise ValueError("Use --out with a new .json filename")
    if name=="preview" and "quality" in args:
        mode = args.pop("quality")
        height,samples = {"fast":(360,8),"motion":(192,2),"full":(1080,48)}[mode]
        args.setdefault("height",height)
        args.setdefault("samples",samples)
    with Studio(scene,backend,reference=reference) as studio:
        if source:
            studio.edit(recipe["revision"],patch=recipe["patch"])
            studio._check(recipe["candidate_revision"])
        elif patch is not None:
            studio.edit(args.pop("revision",studio.revision),patch=patch)
        if name=="apply":
            return save(studio,out,args.pop("revision",studio.revision)),None
        if name=="export":
            args.setdefault("revision",studio.revision)
        return action(studio,name,args,directory)
