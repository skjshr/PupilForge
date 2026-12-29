"""Inspect bare city geometry through the same camera as the lit shot."""
import argparse
import os
from pathlib import Path

import cv2 as cv

from pupilforge import CLEAR_CITY_MODES, city_frames
from pupilforge.metropolis import Motorway


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend",choices=("hip","native"),default="hip",
                   help="Use HIP (default) or the CPU build set in PUPILFORGE_NATIVE")
    p.add_argument("--city",choices=CLEAR_CITY_MODES,default="clear")
    p.add_argument("--frame",type=int,default=51,help="One-based frame number (default 51)")
    p.add_argument("--height",type=int,choices=(640,1280,1920),default=1920,
                   help="Portrait frame height in pixels (default 1920)")
    p.add_argument("--lens",type=float,default=1.,help="Focal length multiplier (0.92 to 1.23)")
    p.add_argument("--out",type=Path,default=Path("clay.png"),help="Create a new PNG (default clay.png)")
    args=p.parse_args(argv)
    limit=city_frames(args.city)
    if not 1<=args.frame<=limit:
        p.error(f"--frame must be between 1 and {limit}")
    if not .92<=args.lens<=1.23:
        p.error("--lens must be between 0.92 and 1.23")
    if os.path.lexists(args.out):
        p.error(f"Output already exists: {args.out}")
    if not args.out.parent.is_dir():
        p.error(f"Output directory does not exist: {args.out.parent}")

    try:
        renderer=Motorway(native=args.backend=="native",boulevard=args.city=="boulevard")
        try:
            renderer.wet=False
            rgb=renderer.clay_image(args.frame,args.height,lens=args.lens,spp=32)
        finally:
            renderer.kernel.close()
        ok,image=cv.imencode(".png",rgb[:,:,::-1])
        if not ok:
            raise RuntimeError("PNG encoding failed")
        with args.out.open("xb") as f:
            f.write(image)
    except (OSError,ImportError,ValueError,RuntimeError,cv.error) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
