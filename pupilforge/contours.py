"""Compare registered silhouettes at matching 24 fps frame numbers.

These are image-space residuals. A different lens, viewpoint or playback rate
can produce the same residuals as an error in the simulated motion.
"""
from math import hypot, sqrt

import cv2 as cv
import numpy as np


def _outline(a, b):
    """Symmetric chamfer distance after removing translation, retaining scale."""
    if a.shape == b.shape and np.array_equal(a, b):
        return 0.
    # Bound the two distance transforms independently of source resolution.
    span = max(*a.shape, *b.shape)
    size = min(128, span)

    def edge(mask):
        h, w = [max(1, round(d*size/span)) for d in mask.shape]
        if span > size:
            mask = cv.resize(mask.astype("f"), (w,h), interpolation=cv.INTER_AREA)
            # Retain thin structures even if coverage is below half a pixel.
            mask = (mask >= min(.5, float(mask.max())*.5)).view("u1")
        canvas = np.zeros((size+2,size+2), "u1")
        x, y = 1+(size-w)//2, 1+(size-h)//2
        canvas[y:y+h,x:x+w] = mask
        return cv.subtract(canvas, cv.erode(canvas, None))

    def directed(x, y):
        distances = cv.distanceTransform(1-y, cv.DIST_L2, 3)
        return cv.mean(distances, mask=x)[0]

    x, y = edge(a), edge(b)
    return min(1., (directed(x,y)+directed(y,x))/(.4*size))


def _measure(mask, shape):
    if (not isinstance(mask, np.ndarray) or mask.dtype != np.bool_
            or mask.shape != shape or mask.ndim != 2 or not mask.size):
        raise ValueError("Expected matching nonempty HxW bool masks")
    pixels = mask.view("u1")
    x,y,w,h = cv.boundingRect(pixels)
    if not w:
        return None
    crop = pixels[y:y+h,x:x+w]
    m = cv.moments(crop, binaryImage=True)
    area = m["m00"]
    center = np.array([x+m["m10"]/area, y+m["m01"]/area])
    return crop, area, center, (x,y,w,h), np.array([w,h])


def _pair(frame, a, b):
    row = dict(frame=frame, velocity=0., acceleration=0., timing=0.)
    if a is None or b is None:
        miss = float(a is not b)
        row.update(area=miss, aspect=miss, contour=miss, shape=miss,
                   position=miss, iou=1.-miss, timing=miss)
        return row

    x, area, center, (l,t,w,h), _ = a
    y, ref_area, ref_center, (u,v,p,q), _ = b
    i, j = max(l,u), max(t,v)
    dx, dy = min(l+w,u+p)-i, min(t+h,v+q)-j
    common = 0
    if dx>0 and dy>0:
        common = np.count_nonzero(x[j-t:j-t+dy,i-l:i-l+dx] & y[j-v:j-v+dy,i-u:i-u+dx])
    size = abs(area-ref_area)/max(area,ref_area)
    aspect = abs(w*q-h*p)/max(w*q,h*p)
    contour = _outline(x,y)
    distance = hypot(*(center-ref_center))
    row.update(iou=common/(area+ref_area-common),
               area=size, aspect=aspect, contour=contour,
               shape=.25*size+.2*aspect+.55*contour,
               position=distance/(distance+sqrt(.5*(area+ref_area))))
    return row


def _difference(a, b, noise):
    # Opposite velocities of equal magnitude must still disagree. A floor
    # in pixels per second damps centroid quantisation near zero speed.
    return min(1., hypot(*(a-b))/(hypot(*a)+hypot(*b)+noise))


def _motion(rows, tracks, clock=None):
    previous = None
    for i in range(1,len(rows)):
        a,b = tracks[i-1]
        c,d = tracks[i]
        if a is None or b is None or c is None or d is None:
            previous = None  # Never infer a path across missing detections.
            continue
        now,prior = rows[i]["frame"],rows[i-1]["frame"]
        dt = ((clock[now]-clock[prior]) if clock else now-prior)/24.
        va, vb = (c[2]-a[2])/dt, (d[2]-b[2])/dt
        sa, sb = (c[4]-a[4])/dt, (d[4]-b[4])/dt
        rows[i]["velocity"] = _difference(va,vb,1./dt)
        if previous is not None:
            pa,pb,wa,wb,step = previous
            inv = 2./(step+dt)  # Distance between interval midpoints.
            noise = 1./step+1./dt
            middle = rows[i-1]
            middle["acceleration"] = _difference((va-pa)*inv,(vb-pb)*inv,noise*inv)

            # A bounce or stop concentrates velocity change at the shared
            # sample. Compare its strength there even if mean speeds match.
            def event(before, after):
                return hypot(*(after-before))/(hypot(*before)+hypot(*after)+noise)

            # Contact can also squash the outline without moving its centre.
            middle["timing"] = max(abs(event(pa,va)-event(pb,vb)),
                                   .5*abs(event(wa,sa)-event(wb,sb)))
        previous = va,vb,sa,sb,dt


def evaluate(frames, actual, targets, *, clock=None):
    """Rank matching bool mask sequences. Lower is better except for IoU.

    Velocity is assigned to the interval end, acceleration and timing to the
    interior sample. Jointly empty frames have IoU 1 and no motion evidence.
    """
    if (len(frames)<3 or len(frames)!=len(actual) or len(frames)!=len(targets)
            or any(not isinstance(n,(int,np.integer)) or isinstance(n,bool) or n<1
                   for n in frames) or any(a>=b for a,b in zip(frames,frames[1:]))):
        raise ValueError("Expected at least three increasing positive frames and matching masks")
    shape = getattr(actual[0],"shape",None)
    tracks = [(_measure(a,shape),_measure(b,shape)) for a,b in zip(actual,targets)]
    rows = [_pair(int(n),a,b) for n,(a,b) in zip(frames,tracks)]
    _motion(rows,tracks,clock)
    for row,(a,b) in zip(rows,tracks):
        row["loss"] = (1. if (a is None)!=(b is None) else
                       .24*row["shape"]+.18*row["position"]+.16*(1.-row["iou"])
                       +.18*row["velocity"]+.12*row["acceleration"]+.12*row["timing"])
    # Do not dilute a short visible action with empty lead-in or tail frames.
    visible = [r for r,(a,b) in zip(rows,tracks) if a is not None or b is not None] or rows
    report = {}
    for key in ("shape","position","velocity","acceleration","timing","iou","loss"):
        values = [r[key] for r in visible]
        mean = sum(values)/len(values)
        # Preserve isolated contacts in a long sequence.
        report[key] = .7*mean+.3*max(values) if key in ("loss","timing","acceleration") else mean
    worst = max(visible,key=lambda r:r["loss"])
    return dict(report, worst_frame=worst["frame"], per_frame=rows)
