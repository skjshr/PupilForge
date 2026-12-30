"""PupilForge CLI and local stdio server."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from time import perf_counter


def parser():
    from . import BOULEVARD_LOOK, CITY_MODES, ROAD_PASSES, __version__
    cli=argparse.ArgumentParser(prog="pupilforge")
    cli.add_argument("--version",action="version",version=f"%(prog)s {__version__}")
    cli.add_argument("--backend",choices=["cpu","auto","hip","native"],default="auto")
    cli.add_argument("--reference",type=Path,help="Local photo or CFR MP4 to compare with a 3D scene")
    modes=cli.add_mutually_exclusive_group()
    modes.add_argument("--city",choices=CITY_MODES,help="Trace the expressway or boulevard. Requires HIP or a configured native build.")
    modes.add_argument("--scene",help="General 3D mode. Choose a JSON path, new, workbench or orbit")
    modes.add_argument("--dashcam",action="store_true",help="Use the bundled Ljubljana footage")
    modes.add_argument("--plate",help="Trusted local JPEG, PNG or 24 fps MP4")
    modes.add_argument("--procedural",action="store_true",help="Use the synthetic test track")
    cmds=cli.add_subparsers(dest="command",required=True)
    cmds.add_parser("doctor")
    server=cmds.add_parser("serve")
    server.add_argument("--output-dir",type=Path,help="Enable MP4 export here")
    server.add_argument("--export-timeout",type=int,metavar="SECONDS",
                        help="Set the MCP export deadline with --output-dir. Defaults to 300 seconds for cities and 150 elsewhere.")
    bench=cmds.add_parser("benchmark")
    bench.add_argument("--count",type=int,default=512)
    preview=cmds.add_parser("preview")
    preview.add_argument("--frames",nargs="+",type=int)
    preview.add_argument("--crop",nargs=4,type=int)
    preview.add_argument("--quality",choices=["fast","full","motion"],
                         help="Motion is a city-only sheet of up to 12 frames at 180x320. Omit --crop.")
    view=preview.add_mutually_exclusive_group()
    view.add_argument("--clay",action="store_true",default=None,
                      help="Show bare geometry at the same camera pose (3D city only)")
    view.add_argument("--road-pass",choices=ROAD_PASSES,
                      help="Inspect a road layer in a clear 3D city view")
    opt=cmds.add_parser("optimize")
    opt.add_argument("--count",type=int)
    opt.add_argument("--focus",choices=["balanced","glass","road"])
    opt.add_argument("--scout",action="store_true",default=None)
    opt.add_argument("--report",type=Path,help="Create a new JSON report. Only validated reports can be exported.")
    drive=cmds.add_parser("drive_search",help="Compare steering and braking trials in a 3D boulevard")
    drive.add_argument("--count",type=int)
    drive.add_argument("--rounds",type=int)
    review=cmds.add_parser("review",help="Find transitions, local brightness pulses and extreme exposures in a shot")
    review.add_argument("--window",nargs=2,type=int,metavar=("FIRST","LAST"),
                        help="Inclusive frame range, at least three. Default is the entire shot")
    video_check=cmds.add_parser("review-video",help="Check a local MP4 from any renderer without rendering again")
    video_check.add_argument("path",type=Path)
    for cmd in [drive,review,video_check]:
        cmd.add_argument("--report",type=Path,help="Save a new JSON record of this check")
    for cmd in [preview,opt,drive,review,video_check]:
        cmd.add_argument("--out",type=Path,help="Create a new JPEG or PNG")
    video=cmds.add_parser("export")
    video.add_argument("--output-dir",type=Path,default=Path("out"))
    video.add_argument("--height",type=int,default=640)
    video.add_argument("--samples",type=int,metavar="SPP",
                       help="Scene or 3D city export. Override samples per pixel, leaving wet glass unchanged.")
    video.add_argument("--start-frame",type=int,default=1,help="First frame in the source scene (default 1)")
    video.add_argument("--frames",type=int,help="Frame count, default is all frames from --start-frame to the end")
    for cmd in [preview,review,video]:
        cmd.add_argument("--from-report",type=Path,help="Replay settings from compose, optimize or drive_search")
    for cmd in [preview,video,drive,review]:
        cmd.add_argument("--drive",type=json.loads,help="Boulevard driving parameters as a JSON object")
    for cmd in [preview,opt,video,drive,review]:
        cmd.add_argument("--values",type=json.loads,
                         help='JSON controls. City lens 0.92 to 1.23, e.g. {"lens":1.1}. '
                              'Boulevard multipliers (0 to 2, default 1): '+', '.join(BOULEVARD_LOOK))
        if cmd is not drive:
            cmd.add_argument("--revision")
    compare=cmds.add_parser("compare",help="Compare scene patches with matching views")
    compare.add_argument("--patches",type=json.loads,required=True,help="JSON array of 1 to 6 independent changes")
    compare.add_argument("--out",type=Path)
    compose=cmds.add_parser("compose",help="Check subject visibility and propose camera changes")
    compose.add_argument("--subjects",nargs="+",required=True,help="Object names to frame together")
    compose.add_argument("--fill",type=float,help="Largest subject span as a fraction of frame width or height")
    compose.add_argument("--out",type=Path)
    compose.add_argument("--report",type=Path)
    fit=cmds.add_parser("conform",help="Fit a 3D subject to an observed video silhouette and its motion")
    fit.add_argument("--subject",required=True)
    fit.add_argument("--full",action="store_true",help="Measure up to 1080p using a larger RAM budget")
    fit.add_argument("--carve",action="store_true",help="Refine a box into an indexed mesh from silhouettes")
    fit.add_argument("--proof-video",type=Path,help="Optional local comparison MP4 including reference frames")
    fit.add_argument("--stabilize",action="store_true",help="Compensate small camera motion while tracking")
    fit.add_argument("--roi",type=float,nargs=4,metavar=("X","Y","WIDTH","HEIGHT"))
    fit.add_argument("--window",type=int,nargs=2,metavar=("FIRST","LAST"))
    fit.add_argument("--reference-start",type=int)
    fit.add_argument("--mode",choices=["tracked","ballistic","grounded"])
    fit.add_argument("--gravity",type=float)
    fit.add_argument("--max-accel",type=float,help="Peak centre acceleration in m/s^2")
    fit.add_argument("--floor",type=float)
    fit.add_argument("--rounds",type=int)
    fit.add_argument("--revision")
    fit.add_argument("--patches",type=json.loads)
    match=cmds.add_parser("match",help="Compare with the host reference and iteratively test scene changes")
    match.add_argument("--aligned",action="store_true",help="Match location as well as appearance")
    match.add_argument("--rounds",type=int,help="0 for analysis only, up to 8 rounds")
    match.add_argument("--patches",type=json.loads,help="Additional first-round alternatives")
    match.add_argument("--materials",nargs="*",help="Editable materials, empty for lighting only")
    sim=cmds.add_parser("simulate",help="Bake motion into keyframes and inspect the proposal")
    choice=sim.add_mutually_exclusive_group(required=True)
    choice.add_argument("--bodies",type=json.loads)
    choice.add_argument("--fracture",type=json.loads)
    choice.add_argument("--buoyancy",type=json.loads)
    choice.add_argument("--ik",type=json.loads)
    sim.add_argument("--gravity",type=float,nargs=3)
    sim.add_argument("--water",action="store_true",default=None)
    sim.add_argument("--floor",type=float)
    sim.add_argument("--substeps",type=int)
    sim.add_argument("--start-frame",type=int)
    for cmd in (match,sim,fit):
        cmd.add_argument("--out",type=Path)
        cmd.add_argument("--report",type=Path)
    describe=cmds.add_parser("describe",help="Inspect a general 3D scene")
    describe.add_argument("--document",action="store_true")
    apply=cmds.add_parser("apply",help="Write a new self-contained scene with a selected edit")
    apply.add_argument("--out",required=True,type=Path)
    apply.add_argument("--from-report",type=Path)
    apply.add_argument("--revision")
    preview.add_argument("--layer",choices=("beauty","clay","normal","depth","albedo","id"))
    for cmd in [preview,review,compare]:
        cmd.add_argument("--height",type=int,help="Scene output height in pixels")
        cmd.add_argument("--samples",type=int,help="Samples per pixel in scene mode")
    for cmd in [compare,compose,opt,match,sim]:
        cmd.add_argument("--frames",type=int,nargs="+")
        if cmd is not opt:
            cmd.add_argument("--revision")
    opt.add_argument("--lights",nargs="*",help="Static scene lights to fit")
    opt.add_argument("--targets",type=json.loads,help="Scene targets as normalized rectangles and sRGB colours")
    opt.add_argument("--rounds",type=int)
    for cmd in [apply,preview,review,video]:
        cmd.add_argument("--patch",type=json.loads,help="One in-memory scene merge patch")
    return cli


def benchmark(engine,count):
    from .search import optimize,Search,candidates
    import numpy as np
    if not 64<=count<=4096:
        raise ValueError("count must be 64..4096")
    def timed(fn):
        start=perf_counter()
        fn()
        return round(1000*(perf_counter()-start),3)
    first=timed(engine.preview)
    warm=[timed(engine.preview) for _ in range(3)]
    check,_=optimize(engine,count=count)
    report=dict(**engine.info(),count=count,first_preview_ms=first,warm_preview_ms=warm,
                optimize_ms=check["ms"],status=check["status"])
    if engine.kernel and not engine.clear_city:
        search=Search(engine,1)
        search.basis(12)
        rows=candidates(64)
        def score(fresh):
            return search.evaluate(12,rows,1,fresh)
        diff=float(np.max(np.abs(score(True)-score(False)),axis=(0,1))[0])
        fresh=[timed(lambda:score(True)) for _ in range(3)]
        cached=[timed(lambda:score(False)) for _ in range(3)]
        report["hip_frame12_64_full_grid"]=dict(retrace_ms=fresh,cached_ms=cached,
                                                max_band_mean_delta=diff)
    return report


def replay(path, command):
    """Load a small recipe, never paths, output flags or executable callbacks."""
    with path.open("rb") as stream:
        body=stream.read(1024*1024+1)
    if len(body)>1024*1024:
        raise ValueError("Report is larger than 1 MiB")
    try:
        data=json.loads(body)
    except RecursionError as exc:
        raise ValueError("Invalid nested report") from exc
    if not isinstance(data,dict) or not isinstance(data.get("revision"),str):
        raise ValueError("Expected a validated report with a revision")
    if data.get("status") in ("checked","baseline retained") and isinstance(data.get("options"),dict):
        return dict(values=data["options"],revision=data["revision"])
    if (data.get("status") in ("review","unresolved") and isinstance(data.get("drive"),dict)
            and isinstance(data.get("values"),dict) and isinstance(data.get("after"),dict)
            and data.get("glass") in ("clear","wet")):
        if command=="export" and (data["status"]!="review" or data["after"].get("failures")!={}):
            raise ValueError("Unresolved motion constraints. Inspect the take before choosing another drive.")
        return {k:data[k] for k in ("values","revision","drive","glass")}
    raise ValueError("Expected a validated optimize or drive_search report")


def run(args):
    backend=args.pop("backend")
    plate=args.pop("plate")
    if args.pop("dashcam"):
        plate=Path(__file__).parent/"ljubljana.mp4"
    if args.pop("procedural"):
        plate="procedural"
    city=args.pop('city')
    scene=args.pop("scene",None)
    reference=args.pop("reference",None)
    name=args.pop("command")
    if reference is not None and (scene is None or name not in ("conform","match","describe","doctor","serve")):
        raise ValueError("Use --reference with --scene and conform, match, describe, doctor or serve")
    if name in ("conform","match") and reference is None:
        raise ValueError("Set --scene and --reference before comparing")
    directory=args.pop("output_dir",None)
    if name=="serve":
        from .server import serve
        serve(backend,plate,directory,city,export_timeout=args.get("export_timeout"),scene=scene,reference=reference)
        return
    out=args.pop("out",None)
    report=args.pop("report",None)
    if name=="apply" and out.suffix.lower()!=".json":
        raise ValueError("Expected a JSON scene output")
    if name!="apply" and out and out.suffix.lower() not in (".jpg",".jpeg",".png"):
        raise ValueError("Choose a JPEG or PNG path")
    if report and report.suffix.lower()!=".json":
        raise ValueError("Choose a JSON report path")
    # Avoid an expensive render on a known collision. Exclusive opens below
    # also protect existing files if another process wins the race.
    proof=args.get("proof_video")
    if proof and proof.suffix.lower()!=".mp4":
        raise ValueError("Choose a new MP4 proof path")
    for path in (out,report,proof):
        if path and (path.exists() or path.is_symlink()):
            raise FileExistsError(f"Output already exists: {path}")
    args={key:value for key,value in args.items() if value is not None}
    if scene is not None:
        from .studio_api import cli
        meta,image=cli(backend,scene,name,args,directory,out,reference=reference)
        emit(meta,image,out,report)
        return
    if name in ("describe","apply","compare","compose","match","conform","simulate"):
        raise ValueError("This command requires --scene")
    if name=="export":
        # Reject invalid ranges before loading the scene or compiling HIP.
        from . import city_frames, scene_mode
        from .tasks import _export_count
        _,mode=scene_mode(backend,plate,city)
        _export_count(city_frames(mode),args.get("start_frame",1),args.get("frames"),args["height"])
    source=args.pop("from_report",None)
    if source:
        if any(k in args for k in ("values","drive","revision")):
            raise ValueError("Use a report or manual settings")
        args.update(replay(source,name))
    if name=="review":
        from . import city_frames
        from .review import window_bounds
        window_bounds(args.get("window"),city_frames(city))
    if name=="review-video":
        if city or plate:
            raise ValueError("Use review-video with only the MP4 path and output options")
        from .review import video
        meta,image=video(args["path"])
    else:
        meta,image=run_engine(backend,plate,city,name,args,directory)
    emit(meta,image,out,report)


def run_engine(backend,plate,city,name,args,directory):
    import cv2 as cv
    from .engine import Engine
    from .tasks import action
    image=None
    with Engine(backend,plate,city) as engine:
        if name=="doctor":
            meta=dict(**engine.info(),ffmpeg=bool(shutil.which("ffmpeg")),opencv=cv.__version__)
        elif name=="benchmark":
            meta=benchmark(engine,**args)
        else:
            if name=="export":
                args.setdefault("values",{})
                if "drive" in args and "revision" not in args:
                    raise ValueError("Review a simulated preview and pass its --revision")
                args.setdefault("revision",engine.revision)
            meta,image=action(engine,name,args,directory)
    return meta,image


def emit(meta,image,out,report):
    import cv2 as cv
    if out and image is not None:
        ok,buf=cv.imencode(out.suffix.lower(),image[:,:,::-1])
        if not ok:
            raise RuntimeError("Proof encoding failed")
        out.parent.mkdir(exist_ok=True,parents=True)
        with out.open("xb") as file:
            file.write(buf)
        meta["proof"]=str(out)
    payload=json.dumps(meta,allow_nan=False)
    if report:
        report.parent.mkdir(exist_ok=True,parents=True)
        with report.open("x",encoding="utf-8") as file:
            file.write(payload+"\n")
    print(payload)


def main():
    try:
        run(vars(parser().parse_args()))
    except (ValueError,RuntimeError,OverflowError,OSError,ImportError) as exc:
        print(json.dumps(dict(error=str(exc)[:450])),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
