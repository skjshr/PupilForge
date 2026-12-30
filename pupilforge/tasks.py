"""A small, closed set of actions. Paths belong to the host, never to tool calls."""
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import perf_counter
import uuid

from . import BOULEVARD_FRAMES, BOULEVARD_LOOK, MOTION_FRAMES, ROAD_PASSES

NAMES = ("film", "sparkle", "reflection", "ev", "density", "road")
VALUES = dict(type="object", additionalProperties=False, properties={
    name: dict(type="number", minimum=-2 if name=="ev" else 0, maximum=3) for name in NAMES
})
CITY_VALUES = dict(VALUES, properties=dict(VALUES["properties"],lens=dict(
    type="number", minimum=.92, maximum=1.23, default=1.,
    description="Focal length multiplier. Lower is wider. Optimization keeps this value fixed.")))
_MATERIALS = {
    "pavement": "Water level and coverage on the road. Lower values expose more asphalt.",
    "glazing": "Strength of reflections in building windows.",
    "cabin": "Light on cabin trim and the instrument hood.",
    "clearcoat": "Strength of reflections in the paint on the vehicles."
}
BOULEVARD_VALUES = dict(CITY_VALUES, properties=dict(CITY_VALUES["properties"],**{
    key:dict(type="number", minimum=0, maximum=2, default=1.,
             description=_MATERIALS[key]+" Retraces the view. Held fixed during optimization.")
    for key in BOULEVARD_LOOK
}))
BOOL = dict(type="boolean")
REVISION = dict(type="string", description="Reject changes of renderer, backend or plate since preview.")


def schema(name, desc, values, required=(), **props):
    if name!="drive_search":
        props["revision"]=REVISION
    return dict(name=name, description=desc, annotations=dict(
        readOnlyHint=name!="export",destructiveHint=False,openWorldHint=False),
        inputSchema=dict(
        type="object", properties=dict(values=values, **props),
        additionalProperties=False, required=list(required)))


def available(writable,max_frame=24,*,city=False,switchable=False):
    values=CITY_VALUES if city else VALUES
    if city and max_frame==BOULEVARD_FRAMES:
        values=BOULEVARD_VALUES
    city_preview=dict(clay=dict(type="boolean",default=False,
        description="Preview bare geometry at the same lens and pose. Hold it to compare with the lit view."),
        road_pass=dict(type="string",enum=list(ROAD_PASSES),
        description="Inspect a road layer with clear glass. In a wet worker set glass to clear. Incompatible with clay.")) if city else {}
    tools = [
        schema("preview", "Render ordered frames to an inline JPEG. Hold stores a baseline. Compare shows it above a matching new view. Crop uses full-resolution x,y,w,h.",
               values, frames=dict(type="array", minItems=1, maxItems=MOTION_FRAMES if city else 6,
                           items=dict(type="integer", minimum=1, maximum=max_frame)),
               hold=BOOL, compare=BOOL, quality=dict(type="string", enum=["fast","full"]),
               crop=dict(type="array", minItems=4, maxItems=4, items=dict(type="integer", minimum=0)),
               **city_preview),
        schema("optimize", "Search lighting. Review top (original) vs bottom (selected). Use options for export. scout=true only proposes unverified values.",
               values, count=dict(type="integer", minimum=64, maximum=4096),
               focus=dict(type="string", enum=["balanced","glass","road"]), scout=BOOL)
    ]
    if city:
        preview=tools[0]["inputSchema"]
        quality=preview["properties"]["quality"]
        quality["enum"].append("motion")
        quality["description"]=("Fast and full accept 1–6 frames. Motion shows 1–12 frames at 180x320 "
                                "in row order, no crop. Omit frames for 12 evenly spaced views.")
        preview["if"]=dict(required=["quality"],properties=dict(quality=dict(const="motion")))
        preview["then"]={"not":dict(required=["crop"])}
        preview["else"]=dict(properties=dict(frames=dict(maxItems=6)))
    tools.append(schema("review",
        "Scan all consecutive frames in memory. Return the largest transition, a local pulse "
        "and the most extreme exposure with three-frame evidence. Inspect each event before export.",
        values, window=dict(type="array",minItems=2,maxItems=2,
                            items=dict(type="integer",minimum=1,maximum=max_frame),
                            description="Inclusive [first,last], at least three frames. Default is the whole shot.")))
    if writable:
        tools.append(schema("export", "Write a unique silent MP4 under the host output directory. Pass revision and values from review.",
                            values, ("revision","values"),
                            start_frame=dict(type="integer",minimum=1,maximum=max_frame,default=1,
                                             description="First frame in the original scene, numbered from 1."),
                            frames=dict(type="integer",minimum=1,maximum=max_frame,
                                        description="Frame count. Omit to continue from start_frame to the end."),
                            height=dict(type="integer", enum=[640,1280,1920])))
        if city:
            tools[-1]["inputSchema"]["properties"]["samples"]=dict(
                type="integer",minimum=1,maximum=128,
                description="Scene samples per pixel. Omit for the resolution default. Wet glass sampling stays unchanged.")
    if city and max_frame==BOULEVARD_FRAMES:
        from .dynamics import DEFAULTS, LIMITS
        drive=dict(type="object",additionalProperties=False,description=(
            "Simulated driver. Omit for authored motion. Use the exact drive returned with the reviewed revision."),
            properties={k:dict(type="number",minimum=lo,maximum=hi,default=DEFAULTS[k])
                        for k,(lo,hi) in LIMITS.items()})
        for tool in tools:
            if tool["name"] in ("preview","review","export"):
                tool["inputSchema"]["properties"]["drive"]=drive
        tools.append(schema("drive_search",
            "Batch-test motion in RAM. Render baseline above candidate on matched frames. "
            "Review both. An unresolved result still violates constraints. "
            "Replay with returned drive, values, revision and glass.",values,drive=drive,
            count=dict(type="integer",minimum=16,maximum=1024,default=256),
            rounds=dict(type="integer",minimum=1,maximum=6,default=3)))
    if city and switchable:
        for tool in tools:
            tool["inputSchema"]["properties"]["glass"]=dict(
                type="string",enum=["clear","wet"],
                description="Glass for this request. Omit for the launch mode. Reuse the reviewed glass and revision for export.")
    return tools


def _check_samples(engine,samples):
    if engine.world is None or engine.backend not in ("hip","native"):
        raise ValueError("Samples require a 3D city export with HIP or native")
    if type(samples) is not int or not 1<=samples<=128:
        raise ValueError("Expected an integer from 1 to 128 for samples")


def _export_count(max_frame, start_frame=1, frames=None, height=640):
    if type(start_frame) is not int or not 1<=start_frame<=max_frame:
        raise ValueError(f"Expected an integer start_frame from 1 to {max_frame}")
    remaining=max_frame-start_frame+1
    if frames is not None and (type(frames) is not int or not 1<=frames<=remaining):
        raise ValueError(f"Expected an integer frame count from 1 to {remaining} for this start_frame")
    if type(height) is not int or height not in (640,1280,1920):
        raise ValueError("Expected a height of 640, 1280 or 1920")
    return remaining if frames is None else frames


def _stream_frames(engine, stream, values, frames, height, *, samples=None, start_frame=1):
    # The movie starts at zero, but motion, glass and sensor noise use scene time.
    timeline=range(start_frame,start_frame+frames)
    def write(image):
        stream.write(memoryview(image) if image.flags.c_contiguous else image.tobytes())

    # Explicit sampling always traces directly, even for a single 640p frame.
    # The preview cache intentionally contains only resolution-default traces.
    if samples is None and (engine.backend!="hip" or frames==1 or engine.world is None or height==640):
        for n in timeline:
            write(engine.render(n,values,height))
        return

    from concurrent.futures import ThreadPoolExecutor
    from . import sensor
    from .engine import look_args

    wet=engine.world.wet
    options=look_args(values)
    if samples is not None:
        options["spp"]=samples

    def finish(n,raw):
        rgb,lights=raw if wet else sensor.atmos(*raw,wet=False)
        write(sensor.develop(rgb,lights,n,values))

    def trace(n):
        return engine.world.render(n,height,road=values["road"],lens=values.get("lens",1.),**options)

    def prepare(n,raw):
        rgb,z,cam=raw
        rgb,lights=sensor.atmos(rgb,z,cam,wet=True)
        return engine._pack_glass(n,height,values,(rgb,z,lights,cam))

    def through_glass(pool):
        # Keep one independent street view ahead of the glass pass. The
        # caller traces N+1 while the worker prepares the airlight for N.
        # Resume after the caller has queued the write, bounding the queue.
        pending=pool.submit(prepare,start_frame,trace(start_frame))
        for n in timeline[1:]:
            street=trace(n)
            yield engine._trace_glass(height,pending.result())
            pending=pool.submit(prepare,n,street)
            del street
        yield engine._trace_glass(height,pending.result())

    # Only the caller touches HIP. One CPU worker serializes atmospheric
    # filtering and ordered writes, including slow or failed FFmpeg pipes.
    with ThreadPoolExecutor(max_workers=1,thread_name_prefix="sensor") as pool:
        previous=None
        views=through_glass(pool) if wet else map(trace,timeline)
        for n,raw in enumerate(views,start_frame):
            if previous is not None:
                previous.result()
            previous=pool.submit(finish,n,raw)
        previous.result()


def encode(engine, directory, values, frames=None, height=640, *, samples=None, start_frame=1):
    if samples is not None:
        _check_samples(engine,samples)
    frames=_export_count(engine.max_frame,start_frame,frames,height)
    values=engine.settings(values)
    def stream(pipe):
        _stream_frames(engine,pipe,values,frames,height,samples=samples,start_frame=start_frame)
    return write_movie(directory,engine.info(),values,frames,height*9//16,height,stream,samples,start_frame)


def write_movie(directory,info,values,frames,width,height,stream,samples,start_frame,*,filename=None):
    """Consume RGB frames from either renderer and publish one verified MP4."""
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("Install FFmpeg with libx264 to export")
    directory=Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    if filename is None:
        filename="take-"+uuid.uuid4().hex+".mp4"
    elif (not isinstance(filename,str) or Path(filename).name!=filename
          or Path(filename).suffix.lower()!=".mp4"):
        raise ValueError("Expected an MP4 filename within the output directory")
    dest=directory/filename
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"Output already exists: {dest}")
    start=perf_counter()
    cmd=[ffmpeg,"-nostdin","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24",
         "-video_size",f"{width}x{height}","-framerate","24","-i","pipe:0",
         "-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
         "-c:v","libx264","-threads","4","-preset","veryfast","-crf","15",
         "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
         # Reserve space for the small index up front. No second pass over the payload.
         "-moov_size",str(max(16384,4096+frames*32))]
    if info.get("scene")=="ljubljana":
        cmd+=["-metadata","comment=Adapted with rain from On the Road: Foggy Ljubljana by Renato Lozinšek. CC BY 3.0 https://creativecommons.org/licenses/by/3.0/ https://commons.wikimedia.org/wiki/File:On_the_Road-_Foggy_Ljubljana.webm"]
    with tempfile.TemporaryDirectory(dir=directory,prefix=".pupilforge-") as workspace:
        if os.name!="nt":
            # Test the destination volume before rendering. Keep both names
            # inside this private directory. The final link remains exclusive.
            probe=Path(workspace)/"probe"
            probe.touch(exist_ok=False)
            try:
                os.link(probe,probe.with_suffix(".link"))
            except OSError as exc:
                raise ValueError("Cannot create a hard link in the output directory. "
                                 "Set --output-dir to a writable filesystem with hard links, such as ext4.") from exc
        pending=Path(workspace)/"render.partial.mp4"
        cmd+=["-f","mp4",str(pending)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL) as process:
            stream(process.stdin)
            process.stdin.close()
            if process.wait():
                raise RuntimeError("Encoding failed. Check libx264 support.")
        _verify_video(pending,width,height,frames)
        digest=hashlib.sha256()
        with pending.open("rb") as stream:
            while block:=stream.read(1024*1024):
                digest.update(block)
        report=dict(**info,file=dest.name,values=values,width=width,height=height,
                    start_frame=start_frame,frames=frames,fps=24,sha256=digest.hexdigest())
        if samples is not None:
            report["samples"]=samples
        # Publish only verified takes. Both operations refuse an existing name
        # and leave the encoded bytes in place on the destination volume.
        if os.name=="nt":
            pending.rename(dest)
        else:
            os.link(pending,dest)
    report["ms"]=round(1000*(perf_counter()-start),2)
    return report


def _verify_video(path,width,height,frames):
    import cv2 as cv
    reader=cv.VideoCapture(str(path))
    decoded=0
    try:
        if not reader.isOpened() or not 23.99<=reader.get(cv.CAP_PROP_FPS)<=24.01:
            raise RuntimeError("Invalid video or frame rate")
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


def action(engine, name, args, directory=None):
    if name=="preview" and engine.world is None and isinstance(args,dict) and "clay" in args:
        raise ValueError("Clay preview requires a 3D city scene. Use the hip or native backend.")
    tools=available(directory is not None,engine.max_frame,city=engine.world is not None,
                    switchable=bool(engine.glass_modes))
    spec=next((item["inputSchema"] for item in tools if item["name"]==name),None)
    if not spec or not isinstance(args,dict) or args.keys()-spec["properties"].keys():
        raise ValueError("Unsupported tool or arguments")
    if set(spec["required"])-args.keys() or None in args.values():
        raise ValueError("Missing or null input")
    args=args.copy()
    if name=="review":
        from .review import review,window_bounds
        window_bounds(args.get("window"),engine.max_frame)
    if engine.glass_modes:
        glass=args.pop("glass",engine.default_glass)
        if name=="export":
            # Fail before a glass switch invalidates the reviewed frame cache.
            _export_count(engine.max_frame,args.get("start_frame",1),args.get("frames"),args.get("height",640))
            if "samples" in args:
                _check_samples(engine,args["samples"])
        if name=="preview":
            engine._preview_frames(args.get("frames"),args.get("quality","fast"),args.get("crop"))
        if "values" in args:
            # A bad control must not evict a reviewed view on a glass switch.
            engine.settings(args["values"])
        if "road_pass" in args:
            # Reject invalid inspector requests before evicting a reviewed view.
            engine._check_road_pass(args["road_pass"],args.get("clay",False),glass=="clear")
        if name=="drive_search" or "drive" in args:
            from .drive import compare,trial
            from .tuning import settings
            settings(args.get("drive"))
            if name=="preview" and (args.get("hold") or args.get("compare")):
                raise ValueError("Use drive_search for matched motion comparisons")
            previous="clear" if engine.clear_city else "wet"
            engine.set_glass(glass)
            try:
                if name=="drive_search":
                    return compare(engine,**args)
                with trial(engine,args.pop("drive")) as params:
                    if args.pop("revision",engine.revision)!=engine.revision:
                        raise ValueError("Motion or scene changed. Preview again.")
                    if name=="preview":
                        meta,image=engine.preview(**args)
                    elif name=="review":
                        meta,image=review(engine,**args)
                    else:
                        meta,image=encode(engine,directory,**args),None
                    return dict(meta,drive=params,glass=glass),image
            finally:
                engine.set_glass(previous)
        engine.set_glass(glass,revision=args.pop("revision",None))
    elif args.pop("revision",engine.revision)!=engine.revision:
        raise ValueError("Revision changed. Preview again.")
    if name=="preview":
        return engine.preview(**args)
    if name=="review":
        return review(engine,**args)
    if name=="optimize":
        from .search import optimize
        return optimize(engine,**args)
    return encode(engine,directory,**args),None


def result(engine, params, directory):
    import cv2 as cv
    meta,image=action(engine,params.get("name"),params.get("arguments",{}),directory)
    return response_content(meta,image)


def response_content(meta,image):
    import cv2 as cv
    content=[dict(type="text",text=json.dumps(meta,allow_nan=False))]
    if image is not None:
        ok,buf=cv.imencode(".jpg",image[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,91])
        if not ok:
            raise RuntimeError("JPEG compression failed")
        content.append(dict(type="image",mimeType="image/jpeg",data=base64.b64encode(buf).decode("ascii")))
    return dict(content=content,isError=False)
