"""A small, closed set of actions. Paths belong to the host, never to tool calls."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from time import perf_counter
import uuid

NAMES = ("film", "sparkle", "reflection", "ev", "density", "road")
VALUES = dict(type="object", additionalProperties=False, properties={
    name: dict(type="number", minimum=-2 if name=="ev" else 0, maximum=3) for name in NAMES
})
BOOL = dict(type="boolean")
REVISION = dict(type="string", description="Reject changes of renderer, backend or plate since preview.")


def schema(name, desc, required=(), **props):
    return dict(name=name, description=desc, annotations=dict(
        readOnlyHint=name!="export",destructiveHint=False,openWorldHint=False),
        inputSchema=dict(
        type="object", properties=dict(values=VALUES, revision=REVISION, **props),
        additionalProperties=False, required=list(required)))


def available(writable,max_frame=24):
    tools = [
        schema("preview", "Render ordered frames to an inline JPEG. Hold stores a baseline. Compare shows it above a matching new view. Crop uses full-resolution x,y,w,h.",
               frames=dict(type="array", minItems=1, maxItems=6,
                           items=dict(type="integer", minimum=1, maximum=max_frame)),
               hold=BOOL, compare=BOOL, quality=dict(type="string", enum=["fast","full"]),
               crop=dict(type="array", minItems=4, maxItems=4, items=dict(type="integer", minimum=0))),
        schema("optimize", "Search lighting. Review top (original) vs bottom (selected). Use options for export. scout=true only proposes unverified values.",
               count=dict(type="integer", minimum=64, maximum=4096),
               focus=dict(type="string", enum=["balanced","glass","road"]), scout=BOOL)
    ]
    if writable:
        tools.append(schema("export", "Write a unique silent MP4 under the host output directory. Pass revision and values from review.",
                            ("revision","values"), frames=dict(type="integer", minimum=1, maximum=max_frame),
                            height=dict(type="integer", enum=[640,1280,1920])))
    return tools


def encode(engine, directory, values, frames=24, height=640):
    import cv2 as cv
    from .engine import controls
    if type(frames)!=int or not 1<=frames<=engine.max_frame or type(height)!=int or height not in (640,1280,1920):
        raise ValueError("Invalid duration or resolution")
    values=controls(values)
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("Install FFmpeg with libx264 to export")
    directory=Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    width=height*9//16
    dest=directory/("take-"+uuid.uuid4().hex+".mp4")
    start=perf_counter()
    cmd=[ffmpeg,"-nostdin","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24",
         "-video_size",f"{width}x{height}","-framerate","24","-i","pipe:0",
         "-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
         "-c:v","libx264","-threads","4","-preset","veryfast","-crf","15",
         "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
         "-movflags","+faststart"]
    if engine.scene=="ljubljana":
        cmd+=["-metadata","comment=Adapted with rain from On the Road: Foggy Ljubljana by Renato Lozinšek. CC BY 3.0 https://creativecommons.org/licenses/by/3.0/ https://commons.wikimedia.org/wiki/File:On_the_Road-_Foggy_Ljubljana.webm"]
    cmd+=["-f","mp4",str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL) as process:
        for n in range(1,frames+1):
            process.stdin.write(engine.render(n,values,height).tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Encoding failed. Check libx264 support.")
    reader=cv.VideoCapture(str(dest))
    decoded=0
    try:
        while True:
            ok,frame=reader.read()
            if not ok:
                break
            if frame.shape!=(height,width,3):
                raise RuntimeError("Incorrect video dimensions")
            decoded+=1
    finally:
        reader.release()
    if decoded!=frames:
        raise RuntimeError("Incomplete video")
    return dict(**engine.info(),file=dest.name,values=values,width=width,height=height,
                frames=decoded,fps=24,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                ms=round(1000*(perf_counter()-start),2))


def action(engine, name, args, directory=None):
    spec=next((item["inputSchema"] for item in available(directory is not None,engine.max_frame) if item["name"]==name),None)
    if not spec or not isinstance(args,dict) or args.keys()-spec["properties"].keys():
        raise ValueError("Unsupported tool or arguments")
    if set(spec["required"])-args.keys() or None in args.values():
        raise ValueError("Missing or null input")
    args=args.copy()
    if args.pop("revision",engine.revision)!=engine.revision:
        raise ValueError("Revision changed. Preview again.")
    if name=="preview":
        return engine.preview(**args)
    if name=="optimize":
        from .search import optimize
        return optimize(engine,**args)
    return encode(engine,directory,**args),None


def result(engine, params, directory):
    import cv2 as cv
    meta,image=action(engine,params.get("name"),params.get("arguments",{}),directory)
    content=[dict(type="text",text=json.dumps(meta,allow_nan=False))]
    if image is not None:
        ok,buf=cv.imencode(".jpg",image[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,91])
        if not ok:
            raise RuntimeError("JPEG compression failed")
        content.append(dict(type="image",mimeType="image/jpeg",data=base64.b64encode(buf).decode("ascii")))
    return dict(content=content,isError=False)
