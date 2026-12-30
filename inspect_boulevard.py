"""Inspect the sedan, track the taxi or compare the driver's view with bare geometry."""
import argparse
from math import cos, sin
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import perf_counter

import cv2 as cv
import numpy as np

from pupilforge import BOULEVARD_FRAMES, boulevard, sensor
from pupilforge.engine import controls, look_args
from pupilforge.metropolis import Motorway, CityView, curve, ego, shot_time
from pupilforge.tasks import _verify_video

FRAME = 98
LOOK = controls(dict(ev=.395, density=1.205, road=.88, pavement=.92,
                     glazing=1.09, cabin=.75, clearcoat=1.19))

# Frame 98 is held. Only the inspection rig moves. Rows give the eye,
# the point being looked at, and the focal length / image height.
KEYS = np.array([
    [.13, .044, 1.354, 2.42, 7.16, 1.34, .575],
    [.75, 1.7, 1.30, 2.92, 7.04, 1.17, .64],
    [2.35, 2.44, .82, 3.07, 6.75, 1.09, .72],
    [4.22, 2.7, .39, 3.11, 6.3, .88, .72],
    [4.26, 2.72, .29, 3.08, 6.26, .81, .78],
    [2.66, 2.23, .36, 2.91, 6.64, .84, .81],
    [.37, 2.84, .57, 2.77, 6.98, .88, .87],
    [-1.40, 4.24, .83, 2.80, 7.25, .89, .96],
    [-2.10, 6.38, 1.19, 2.87, 7.46, .91, 1.13],
    [-2.04, 8.82, 1.58, 2.83, 7.50, .91, 1.16],
    [-1.08, 10.65, 1.60, 2.67, 7.53, .85, 1.07],
    [.06, 11.31, 1.15, 2.68, 7.93, .77, .96],
    [.60, 11.66, .71, 2.68, 8.24, .71, .89],
])


def path(u):
    """Uniform Catmull-Rom path, with ease at the two endpoints."""
    t = (len(KEYS)-1) * (u - .093*np.sin(2*np.pi*u))
    i = min(int(t), len(KEYS)-2)
    s = t - i
    a, b, c, d = KEYS[np.clip(np.arange(i-1, i+3), 0, len(KEYS)-1)]
    return b + .5*s*((c-a) + s*((2*a-5*b+4*c-d) + s*(3*(b-c)+d-a)))


def render(world, u, height, samples, clay=False):
    x, y, z, tx, ty, tz, focal = path(u)
    # Change from the dashboard insert to the exterior model after the
    # bonnet clears the frame. The other cars and the street do not change.
    view = CityView((x, y, z), (tx, ty, tz), float(focal), exterior=bool(y > 2.18))
    width = height * 16 // 9
    raw = world.render(FRAME, height, width=width, view=view, spp=samples,
                       clay=clay, road=LOOK['road'], **look_args(LOOK))
    if clay:
        rgb = cv.remap(raw[0], *sensor.maps(height, width)[0][1], cv.INTER_LINEAR)
        return np.clip(255*rgb+.5, 0, 255).astype('uint8')
    linear, glare = sensor.atmos(*raw, wet=False)
    return sensor.develop(linear, glare, FRAME, LOOK)


TAXI_LOOK = controls(dict(LOOK, ev=.025, density=1.32, lens=1.043))
FIRST = 44
PASS_FRAMES = 96


def taxi_pose(n):
    """Place a tracking rig relative to the taxi, in the driver's moving frame."""
    t = shot_time(n, True)
    _, _, lane, station, *_ = next(car for car in boulevard.traffic(t) if car[0] == "taxi")
    distance = station - ego(t)[0]
    x, y = curve(lane, distance, boulevard.RADIUS)
    angle = distance / boulevard.RADIUS
    c, s = cos(angle), sin(angle)
    u = (n - FIRST) / (PASS_FRAMES - 1)
    phase = (u - .5) * 2.65 + .058
    right = .38 + 3.28 * cos(phase)
    ahead = 2.11 + 6.48 * sin(phase)
    eye = x + right*c + ahead*s, y + ahead*c - right*s, .77 + .32*cos(phase+.49)
    return eye, (x + 2.14*s, y + 2.14*c, .863)


class TaxiView(CityView):
    def __init__(self, frame):
        self.frame = frame
        super().__init__(*taxi_pose(frame), focal=.904, exterior=True)

    def _motion(self, velocity, radius):
        # Add camera travel and pan to the world motion of the driver's rig.
        def rig(frame):
            view = CityView(*taxi_pose(frame))
            return np.array([*view.eye, *view._axes]).reshape(4, 3)
        delta = (rig(self.frame+.02) - rig(self.frame-.02)) * (24/.04)
        axes = np.reshape(self._axes, (3, 3))
        spin = .5 * np.cross(axes, delta[1:]).sum(axis=0)
        return super()._motion(velocity, radius) + np.r_[spin, delta[0]]


def taxi_width(height):
    return 2 * round(height * 45 / 52)


def inspection(world, u, args):
    if not args.taxi_pair and args.pov_pair:
        n = 1 + round(u * (BOULEVARD_FRAMES - 1))
        h, lens = args.height, TAXI_LOOK["lens"]
        raw = world.render(n, h, spp=args.samples, road=TAXI_LOOK["road"],
                           lens=lens, **look_args(TAXI_LOOK))
        lit = sensor.develop(*sensor.atmos(*raw, wet=False), n, TAXI_LOOK)
        clay = world.clay_image(n, h, lens=lens, spp=min(args.samples, 4))
        return np.hstack((lit, np.full((h, 8, 3), 14, 'u1'), clay))
    if args.orbit_pair:
        # Keep the same eye, shutter clock and lens map for the two panels.
        # The clay pass needs fewer samples because it skips the wet BRDF.
        top = render(world, u, args.height, args.samples)
        bottom = render(world, u, args.height, min(args.samples, 4), clay=True)
        return np.vstack((top, np.full((8, top.shape[1], 3), 14, 'u1'), bottom))
    if not args.taxi_pair:
        return render(world, u, args.height, args.samples, args.clay)
    n = FIRST + round(u * (PASS_FRAMES-1))
    h, w = args.height, taxi_width(args.height)
    options = dict(width=w, view=TaxiView(n), road=TAXI_LOOK["road"], **look_args(TAXI_LOOK))
    raw = world.render(n, h, spp=args.samples, **options)
    top = sensor.develop(*sensor.atmos(*raw, wet=False), n, TAXI_LOOK)
    clay = world.render(n, h, spp=min(args.samples, 4), clay=True, **options)[0]
    clay = cv.remap(clay, *sensor.maps(h, w)[0][1], cv.INTER_LINEAR)
    bottom = np.clip(clay*255 + .5, 0, 255).astype('uint8')
    return np.vstack((top, np.full((8, w, 3), 14, 'u1'), bottom))


def movie(world, dest, args):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("This example needs FFmpeg with libx264 for video")
    if args.taxi_pair:
        width, height = taxi_width(args.height), 2*args.height + 8
        frames = PASS_FRAMES
    elif args.pov_pair:
        width, height = 2 * (args.height * 9 // 16) + 8, args.height
        frames = BOULEVARD_FRAMES
    else:
        width = args.height * 16 // 9
        height = 2 * args.height + 8 if args.orbit_pair else args.height
        frames = 192
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        temp = Path(work) / "pending.mp4"
        cmd = [ffmpeg, "-v", "error", "-nostdin", "-n", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-framerate", "24",
               "-i", "pipe:0", "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
               "-c:v", "libx264", "-threads", "4", "-crf", "15", "-preset", "veryfast",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-moov_size", "16384", str(temp)]
        start = perf_counter()
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for i in range(frames):
                encoder.stdin.write(inspection(world, i/(frames-1), args))
                if (i+1) % 48 == 0:
                    print(f"{i+1}/{frames}  {perf_counter()-start:.1f}s", flush=True)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError("FFmpeg encoding failed")
        _verify_video(temp, width, height, frames)
        if os.name == "nt":
            temp.rename(dest)
        else:
            os.link(temp, dest)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", choices=("hip", "native"), default="hip")
    p.add_argument("--height", type=int, choices=(360, 540, 624, 720, 960, 1080, 1920), default=540)
    p.add_argument("--samples", type=int, default=8)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--clay", action="store_true", help="Render bare geometry")
    mode.add_argument("--taxi-pair", action="store_true",
                      help="Follow the moving taxi with lit and clay views stacked vertically")
    mode.add_argument("--orbit-pair", action="store_true",
                      help="Move around the sedan at frame 98, with bare geometry below the lit view")
    mode.add_argument("--pov-pair", action="store_true",
                      help="Show the driver's lit view and bare geometry side by side")
    p.add_argument("--at", type=float, help="Render one PNG at a path position from 0 to 1")
    p.add_argument("--out", type=Path, required=True, help="New MP4, or PNG with --at")
    args = p.parse_args()
    if args.height == 624 and not args.taxi_pair:
        p.error("624 is a panel height for --taxi-pair")
    if args.height in (960, 1920) and not args.pov_pair:
        p.error("960 and 1920 are panel heights for --pov-pair")
    ext = ".mp4" if args.at is None else ".png"
    if args.out.suffix.lower() != ext or os.path.lexists(args.out) or not args.out.parent.is_dir():
        p.error(f"Use an unused {ext} filename in an existing directory")
    if args.at is not None and not 0 <= args.at <= 1:
        p.error("--at must be between 0 and 1")
    if not 1 <= args.samples <= 128:
        p.error("--samples must be between 1 and 128")
    world = Motorway(native=args.backend == "native", boulevard=True)
    try:
        world.wet = False
        if args.at is None:
            movie(world, args.out, args)
        else:
            rgb = inspection(world, args.at, args)
            ok, data = cv.imencode(".png", rgb[:, :, ::-1])
            if not ok:
                raise RuntimeError("PNG encoding failed")
            with args.out.open("xb") as f:
                f.write(data)
        print(args.out)
    finally:
        world.kernel.close()


if __name__ == "__main__":
    main()
