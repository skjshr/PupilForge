"""Local, opt-in motion proof containing the host video and two actual renders."""
from pathlib import Path

import cv2 as cv
import numpy as np

from . import conform, silhouette, tasks
from .studio import develop


def _label(bar, text, x=10, colour=(224,232,241)):
    cv.putText(bar,text,(x,20),cv.FONT_HERSHEY_SIMPLEX,.5,colour,1,cv.LINE_AA)


def _detail(tile,actual,reference,span):
    x,y,w,h = cv.boundingRect((actual|reference).view("u1"))
    if not w:
        return
    # Follow the pair without changing zoom every time either mask jitters.
    # Only pull back if the two shapes would no longer fit together.
    height,width = tile.shape[:2]
    scale = min(width,height)/(1.15*max(w,h,span))
    transform = np.array([[scale,0,(width-1-scale*(2*x+w-1))*.5],
                          [0,scale,(height-1-scale*(2*y+h-1))*.5]])
    cv.warpAffine(conform._overlap(actual,reference),transform,(width,height),
                  dst=tile,flags=cv.INTER_NEAREST)


def write(studio,meta,dest):
    """Encode one verified 24 fps proof on the host. Never change the live scene."""
    dest = Path(dest)
    if dest.suffix.lower()!=".mp4":
        raise ValueError("Choose an MP4 path for the comparison video")
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"Output already exists: {dest}")
    studio._check(meta["revision"])
    if studio.reference is None or studio.reference.info()!=meta["reference"]:
        raise ValueError("Use the same reference as the motion report")
    base = studio.active
    selected = studio._candidate(meta["patch"]) if meta["patch"] else base
    if selected.revision!=meta["candidate_revision"]:
        raise ValueError("Motion proposal changed before replay")
    subject,start = meta["subject"],meta["reference_start"]
    times = range(meta["window"][0],meta["window"][1]+1)
    clock = dict(zip(times,meta.get("capture_frames",[])))
    if clock:
        timing = (subject,clock,meta["physics"]["floor"],meta["physics"]["gravity"])
        base = conform._at_capture(base,*timing)
        selected = conform._at_capture(selected,*timing) if meta["patch"] else base
    tracking = meta["tracking"]
    height,_,obs,_ = conform._observations(studio,base,subject,times,start,tracking["roi"],
                                           bool(tracking["stabilization"]),meta.get("full",False))
    dropped = set(tracking["dropped"])
    spans = [max(cv.boundingRect(m.view("u1"))[2:]) for n,(m,_) in zip(times,obs)
             if n not in dropped]
    span = max([16,*spans])
    h,samples = 360,4
    w = base.width(h)
    panel = np.empty((2*(h+30),2*w+4,3),"u1")

    def render(shot,n):
        raw = shot.trace(studio.tracer,n,h,samples,"beauty")
        return develop(raw,shot.exposure,samples=samples)

    def stream(pipe):
        for i,n in enumerate(times):
            panel[:] = (15,21,29)
            split = ("NO TRACK" if n in dropped else "FIT" if n in meta["train_frames"] else "TEST")
            _label(panel,f"REF {start+i}   {split}")
            _label(panel,f"ORIGINAL {n}",w+14)
            _label(panel[h+30:],("PROPOSAL" if selected is not base else "RETAINED")+f" {n}")
            legend = panel[h+30:,w+4:]
            _label(legend,"3D",10,(255,138,83))
            _label(legend,"REF",50,(64,206,255))
            _label(legend,"OVERLAP",100,(224,250,232))
            panel[30:h+30,:w] = studio.reference.frame(start+i,w,h)
            original = panel[30:h+30,w+4:]
            original[:] = render(base,n)
            panel[h+60:,:w] = original if selected is base else render(selected,n)
            mask = silhouette.masks(studio,selected,subject,[n],height)[0]
            truth = obs[i][0] if n not in dropped else np.zeros_like(mask)
            _detail(panel[h+60:,w+4:],mask,truth,span)
            pipe.write(memoryview(panel))

    return tasks.write_movie(dest.parent,{"contains_reference":True},{},len(times),
                             panel.shape[1],panel.shape[0],stream,samples,times[0],filename=dest.name)
