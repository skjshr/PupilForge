"""Time a small, common visibility workload on two CPU renderers."""
import argparse
import base64
import hashlib
import json
from math import pi, radians, tan
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter
import zlib


def fixture(repeats):
    """The exact same unlit triangles and RGB radiances feed both engines."""
    colors = [[.07,.18,.32],[.95,.47,.07],[.05,.65,.54],[.86,.86,.76],[.72,.09,.05]]
    # A tilted panel, an overlapping triangle, and three near silhouettes.
    shapes = [
        [[-2.4,.52,-1.16],[2.2,.44,-.95],[2.4,.44,1.12],[-2.2,.52,1.34]],
        [[-2.,.16,-.92],[.72,.16,-.92],[-.65,.16,1.26]],
        [[-.78,-.13,-.72],[1.93,-.13,-.72],[1.64,-.13,.49],[-.52,-.13,.49]],
        [[.05,-.27,.18],[.95,-.27,-.38],[1.43,-.27,.74]],
        [[-1.1,-.56,-.52],[-.48,-.56,-.36],[-.53,-.56,.19],[-1.15,-.56,.03]],
    ]
    scene = dict(frames=1+repeats,aspect=[16,9],bounces=1,shutter=0,
                 camera=dict(eye=[0,-4,0],target=[0,0,0],fov=44),
                 environment=dict(horizon=[0]*3,zenith=[0]*3,ground=[0]*3),
                 materials={},objects={})
    # Shift eye and target together, then return to centre for image checks.
    scene["camera"]["keys"] = [
        dict(frame=i+2,eye=[x,-4,0],target=[x,0,0])
        for i,x in enumerate([.0625*(-1)**k for k in range(repeats-1)] + [0.])]
    for i,(vertices,color) in enumerate(zip(shapes,colors)):
        name = "panel"+str(i)
        scene["materials"][name] = dict(color=[0]*3,ior=1.,emit=color)
        scene["objects"][name] = dict(shape="mesh",material=name,vertices=vertices,
                                       triangles=[[0,i-1,i] for i in range(2,len(vertices))])
    return scene


def measure(draw, repeats):
    times = []
    for n in range(1+repeats):
        start = perf_counter()
        result = draw(n)
        times.append(1000*(perf_counter()-start))
    return dict(first_ms=times[0],warm_ms=times[1:],median_ms=statistics.median(times[1:])), result


def cycles_worker(config):
    import bpy
    import numpy as np
    doc = fixture(config["repeats"])
    start = perf_counter()
    scene = bpy.data.scenes.new("visibility")
    bpy.context.window.scene = scene
    render = scene.render
    render.engine = "CYCLES"
    render.threads_mode = "FIXED"
    render.threads = config["threads"]
    render.resolution_x,render.resolution_y = config["width"],config["height"]
    render.resolution_percentage = 100
    render.use_compositing = render.use_sequencer = False
    render.use_persistent_data = True
    scene.cycles.device = "CPU"
    scene.cycles.samples = config["samples"]
    scene.cycles.max_bounces = doc["bounces"]
    scene.cycles.use_adaptive_sampling = scene.cycles.use_denoising = False
    scene.cycles.pixel_filter_type = "BOX"
    scene.view_settings.view_transform = "Raw"
    scene.world = bpy.data.worlds.new("black")
    scene.world.color = (0,0,0)
    lens = bpy.data.cameras.new("lens")
    lens.sensor_fit = "VERTICAL"
    lens.sensor_height = 32
    lens.lens = lens.sensor_height/(2*tan(radians(doc["camera"]["fov"])/2))
    camera = bpy.data.objects.new("camera",lens)
    scene.collection.objects.link(camera)
    camera.location = doc["camera"]["eye"]
    camera.rotation_euler = (pi/2,0,0)
    scene.camera = camera
    for name,panel in doc["objects"].items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(panel["vertices"],[],panel["triangles"])
        mesh.update()
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        emitter = tree.nodes.new("ShaderNodeEmission")
        emitter.inputs["Color"].default_value = [*doc["materials"][name]["emit"],1.]
        output = tree.nodes.new("ShaderNodeOutputMaterial")
        tree.links.new(emitter.outputs[0],output.inputs["Surface"])
        mesh.materials.append(material)
        scene.collection.objects.link(bpy.data.objects.new(name,mesh))
    setup = 1000*(perf_counter()-start)

    def draw(n):
        if n:
            camera.location = doc["camera"]["keys"][n-1]["eye"]
        if "FINISHED" not in bpy.ops.render.render(write_still=False):
            raise RuntimeError("Cycles render did not finish")

    stats,_ = measure(draw,config["repeats"])
    # In background mode Render Result can expose a zero-length pixels array.
    # Transfer just the final linear result, outside every timing interval.
    render.image_settings.file_format = "OPEN_EXR"
    render.image_settings.color_depth = "32"
    path = str(Path(config["temp"])/"final.exr")
    bpy.data.images["Render Result"].save_render(path,scene=scene)
    image = bpy.data.images.load(path,check_existing=False)
    w,h = image.size
    data = np.empty(len(image.pixels),dtype="f")
    image.pixels.foreach_get(data)
    pixels = data.reshape(h,w,-1)[::-1,:,:3].astype("<f4")
    stats.update(version=bpy.app.version_string,setup_ms=setup,threads=render.threads,
                 pixels=base64.b64encode(zlib.compress(pixels.tobytes())).decode("ascii"))
    print("BENCH_SCENE "+json.dumps(stats),flush=True)


def cycles(path,config):
    import numpy as np
    with tempfile.TemporaryDirectory(prefix="pf-bench-") as tmp:
        cmd = [str(path.resolve()),"--background","--factory-startup","--disable-autoexec",
               "--threads",str(config["threads"]),"--python-exit-code","1",
               "--python",str(Path(__file__).resolve()),"--","--cycles-worker",
               json.dumps(dict(config,temp=tmp))]
        env = dict(os.environ,TEMP=tmp,TMP=tmp,TMPDIR=tmp)
        result = subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                env=env,timeout=240)
    lines = result.stdout.splitlines()
    marker = next((line for line in lines if line.startswith(b"BENCH_SCENE ")),None)
    if result.returncode or marker is None:
        raise RuntimeError("Cycles failed. "+result.stdout[-1200:].decode("utf8","replace"))
    stats = json.loads(marker.split(b" ",1)[1])
    data = zlib.decompress(base64.b64decode(stats.pop("pixels")))
    return stats,np.frombuffer(data,dtype="<f4").reshape(config["height"],config["width"],3)


def main():
    import numpy as np
    from pupilforge import __version__,native
    from pupilforge.studio import Studio

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--blender",type=Path,help="Absolute path to a trusted Blender executable")
    cli.add_argument("--height",type=int,default=180)
    cli.add_argument("--threads",type=int,default=min(4,native.worker_count()))
    cli.add_argument("--samples",type=int,default=8)
    cli.add_argument("--repeats",type=int,default=5)
    cli.add_argument("--out",type=Path,help="Optional new PNG with both results and 4x difference")
    args = cli.parse_args()
    if not 36<=args.height<=720 or args.height%18:
        cli.error("Height must be a multiple of 18 from 36 to 720")
    if not 2<=args.samples<=64 or not 3<=args.repeats<=21 or not 1<=args.threads<=32:
        cli.error("Use 2..64 samples, 3..21 repeats and 1..32 threads")
    if args.blender and (not args.blender.is_absolute() or not args.blender.is_file()):
        cli.error("Use the absolute path to a trusted Blender executable")
    if args.out and (not args.blender or args.out.suffix.lower()!=".png" or args.out.exists()):
        cli.error("--out needs --blender and an unused .png path")
    os.environ["PUPILFORGE_THREADS"] = str(args.threads)
    config = dict(height=args.height,width=args.height*16//9,samples=args.samples,
                  threads=native.worker_count(),repeats=args.repeats)
    doc = fixture(args.repeats)
    report = dict(workload="emissive visibility",config=config,
                  platform=platform.platform(),processor=platform.processor(),
                  scene_sha256=hashlib.sha256(json.dumps(doc,sort_keys=True).encode()).hexdigest())
    start = perf_counter()
    with Studio(doc,backend="native") as studio:
        setup = 1000*(perf_counter()-start)
        shot = studio.active
        # Explicit linear draws bypass Studio's final-frame cache.
        stats,raw = measure(lambda n: shot.trace(studio.tracer,n+1,args.height,args.samples,"beauty"),
                            args.repeats)
        stats.update(version=__version__,setup_ms=setup,revision=studio.revision,
                     triangles=studio.info()["triangles"])
        report["pupilforge"] = stats
        pixels = raw[:,:,:3]
        def preview(_):
            return studio.preview(frames=[1],height=args.height,samples=args.samples)[1]
        cached,_ = measure(preview,args.repeats)
        report["separate_preview"] = dict(fill_ms=cached["first_ms"],hit_ms=cached["warm_ms"],
                                           cache_bytes=studio.cache_bytes,hit_median_ms=cached["median_ms"])
    if args.blender:
        other,target = cycles(args.blender,config)
        report["cycles"] = other
        delta = np.abs(pixels-target)
        if not np.isfinite(delta).all():
            raise RuntimeError("Non-finite pixels")
        left,right = (np.max(rgb,axis=2)>.04 for rgb in (pixels,target))
        iou = float((left & right).sum()/max(1,(left | right).sum()))
        report["linear_rgb"] = dict(mae=float(delta.mean()),rmse=float(np.sqrt(np.mean(delta**2))),
                                    peak=float(delta.max()),foreground_iou=iou)
        if iou>=.97 and delta.mean()<.01 and other["threads"]==config["threads"]:
            report["cycles_over_pupilforge_warm_time"] = other["median_ms"]/stats["median_ms"]
        else:
            report["warning"] = "Image or thread check failed. No timing ratio reported."
        if args.out:
            import cv2 as cv
            x = np.clip(np.hstack([pixels,target,4*delta]),0,1)
            rgb = np.where(x<.0031308,12.92*x,1.055*x**(1/2.4)-.055)
            ok,png = cv.imencode(".png",(rgb[:,:,::-1]*255+.5).astype("u1"))
            if not ok:
                raise RuntimeError("PNG encoding failed")
            with args.out.open("xb") as stream:
                stream.write(png)
    print(json.dumps(report,allow_nan=False,indent=2))


if __name__=="__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--")+1:][:1]==["--cycles-worker"]:
        cycles_worker(json.loads(sys.argv[-1]))
    else:
        try:
            main()
        except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
            raise SystemExit(str(exc)) from exc
