"""Estimate conservative camera edits for matched views of the same subject."""
from copy import deepcopy

import cv2 as cv
import numpy as np

from . import tracks


def _edges(rgb):
    h,w = rgb.shape[:2]
    s = min(1.,384/max(h,w))
    if s < 1:
        rgb = cv.resize(rgb,(round(w*s),round(h*s)),interpolation=cv.INTER_AREA)
    y = cv.GaussianBlur(cv.cvtColor(rgb,cv.COLOR_RGB2GRAY),(5,5),1.)
    dx = cv.Sobel(y,cv.CV_32F,1,0)
    dy = cv.Sobel(y,cv.CV_32F,0,1)
    mag = cv.magnitude(dx,dy)
    peak = float(np.percentile(mag,98))
    if peak < 24:
        return None
    return cv.convertScaleAbs(mag,alpha=190/peak)


def _fit(image,reference):
    """Track distributed edges, rejecting weak, rotating or inconsistent fits."""
    if min(image.shape[:2]) < 32 or image.shape != reference.shape:
        return None
    a,b = _edges(image),_edges(reference)
    if a is None or b is None:
        return None
    h,w = a.shape
    p = cv.goodFeaturesToTrack(a,128,.015,max(4.,min(h,w)/17),blockSize=5)
    if p is None or len(p)<8:
        return None
    args = dict(winSize=(15,15),maxLevel=2)
    q,ok,err = cv.calcOpticalFlowPyrLK(a,b,p,None,**args)
    back,rev,_ = cv.calcOpticalFlowPyrLK(b,a,q,None,**args)
    keep = (ok & rev).ravel().astype(bool) & (err.ravel()<35)
    keep &= np.linalg.norm((p-back)[:,0],axis=1)<.85
    need = max(8,int(np.ceil(len(p)*.42)))
    if keep.sum()<need:
        return None
    centre = np.array([(w-1)/2,(h-1)/2],"f")
    x,y = p[keep,0]-centre,q[keep,0]-centre
    model,mask = cv.estimateAffinePartial2D(x,y,ransacReprojThreshold=max(1.,h*.006))
    if model is None or mask.sum()<need or abs(model[1,0])>.032:
        return None
    span = np.ptp(x[mask.ravel()==1],axis=0)
    if span[0]<.3*w or span[1]<.3*h:
        return None
    dx,dy = model[:,2]
    zoom = model[0,0]-1.
    if abs(dx)>.09*w or abs(dy)>.09*h or abs(zoom)>.10:
        return None
    return np.array([dx/h,dy/h,zoom])


def _camera_patch(shot,offset,zoom):
    # Move all target knots by one world-space delta, preserving the original
    # track, including sparse keys for eye, aperture, focus and roll.
    original = shot.document.get("camera",{})
    patch = {}
    keys = deepcopy(original.get("keys",[]))
    for entry in [patch,*keys]:
        base = original if entry is patch else entry
        if np.any(offset) and (entry is patch or "target" in entry):
            target = base.get("target",tracks._CAMERA["target"][0])
            entry["target"] = (target+offset).tolist()
        if zoom and (entry is patch or "fov" in entry):
            old = base.get("fov",tracks._CAMERA["fov"][0])
            new = np.degrees(2*np.arctan(np.tan(np.radians(old)/2)/(1+zoom)))
            entry["fov"] = float(np.clip(new,5.,145.))
    if keys != original.get("keys",[]):
        patch["keys"] = keys
    try:
        tracks._camera({**original,**patch},shot.frames)
    except ValueError:
        return None
    return {"camera":patch}


def proposals(shot,frames,images,refs):
    """Return up to three (label, merge patch) candidates for a real retrace.

    Only call for already comparable shots. The fit never warps output pixels.
    """
    if not frames or len(frames)!=len(images) or len(images)!=len(refs):
        return []
    observations = []
    for n,a,b in zip(frames,images,refs):
        fit = _fit(a,b)
        if fit is not None:
            observations.append((n,fit))
    if len(observations)*2 <= len(frames):
        return []
    ids,estimates = zip(*observations)
    fit = np.median(estimates,axis=0)
    consistent = np.all(np.abs(estimates-fit)<[.009,.009,.015],axis=1)
    if consistent.sum()*2 <= len(frames):
        return []
    dx,dy,zoom = np.median(np.asarray(estimates)[consistent],axis=0)
    zoom = float(np.clip(zoom,-.045,.045)) if abs(zoom)>.005 else 0.
    offset = np.zeros(3)
    if np.hypot(dx,dy)>.003:
        # Projection uses focal length in units of image height and a +Y-up
        # camera basis. Panning left moves an object to the right in the image.
        idx = np.asarray(ids)[consistent]-1
        cam = shot.cameras[idx].astype(float)
        track = tracks._channels(shot.document.get("camera",{}),tracks._CAMERA,
                                 shot.frames,"camera")
        distance = np.linalg.norm(track["target"]-track["eye"],axis=1)
        ranges = np.broadcast_to(distance,(shot.frames,))
        shift = (-dx*cam[:,6:9]+dy*cam[:,9:12])*(ranges[idx]/cam[:,15])[:,None]
        offset = np.median(shift,axis=0)
        offset *= min(1.,.04*ranges.min()/max(1.e-12,np.linalg.norm(offset)))
    if not np.any(offset) and not zoom:
        return []
    options = [("camera fit",offset,zoom)]
    if np.any(offset) and zoom:
        options += [("camera aim",offset,0.),("camera angle of view",offset*0,zoom)]
    else:
        options.append(("camera half step",offset*.5,zoom*.5))
    result = []
    for label,shift,scale in options:
        patch = _camera_patch(shot,shift,scale)
        if patch and all(patch!=prior for _,prior in result):
            result.append((label,patch))
    return result
