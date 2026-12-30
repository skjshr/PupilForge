"""CPU diagnostics for matching a rendered shot to a photographic reference.

Distances are bounded ranking signals for a given scene and reference. They do
not measure the probability that a viewer will accept the render as real.
"""
import cv2 as cv
import numpy as np


_LEVEL = np.arange(256, dtype="f") / 255.
_TONE = .5 * (_LEVEL + np.sqrt(_LEVEL))
_SHOULDER = np.square(np.maximum(_LEVEL-.76, 0.) / .24)
_TEXTURE = np.log1p(40.*_LEVEL) / np.log(41.)


def _check(rgb, shape=None):
    if (not isinstance(rgb,np.ndarray) or rgb.dtype != np.uint8 or rgb.ndim != 3
            or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 1
            or shape is not None and rgb.shape != shape):
        raise ValueError("Expected matching nonempty RGB uint8 images")


def _small(rgb, limit):
    h, w = rgb.shape[:2]
    if max(h,w) <= limit:
        return rgb
    scale = limit/max(h,w)
    return cv.resize(rgb,(max(1,round(w*scale)),max(1,round(h*scale))),
                     interpolation=cv.INTER_AREA)


def _transport(a, b, axis):
    """Per-intensity cost of matching sorted samples, using only 256 bins.

    Split the quantile axis wherever either histogram changes value. Each
    interval transports its pixel count from one level in a to one in b.
    Averaging the resulting lookup over a gives the Wasserstein-1 distance.
    """
    ha = cv.calcHist([a],[0],None,[256],[0,256]).ravel()
    hb = cv.calcHist([b],[0],None,[256],[0,256]).ravel()
    ca, cb = np.cumsum(ha), np.cumsum(hb)
    ends = np.union1d(ca,cb)
    src, dst = np.searchsorted(ca,ends), np.searchsorted(cb,ends)
    cost = np.diff(ends,prepend=0) * np.abs(axis[src]-axis[dst])
    return (np.bincount(src,cost,minlength=256)/np.maximum(ha,1)).astype("f")


def _structure(a,b):
    # Local variance of the difference, normalized by both local contrasts.
    # Identical texture shifted only in brightness should cost almost zero.
    def variance(x):
        return np.maximum(cv.blur(x*x,(7,7))-cv.blur(x,(7,7))**2,0.)
    x, y = a.astype("f"), b.astype("f")
    return np.minimum(variance(x-y)/(2*(variance(x)+variance(y))+64),1.)


def _features(rgb):
    y, cr, cb = cv.split(cv.cvtColor(rgb,cv.COLOR_RGB2YCrCb))
    r, g, b = cv.split(rgb)
    peak = cv.max(cv.max(r,g),b)
    chroma = cv.subtract(peak,cv.min(cv.min(r,g),b))
    low = cv.blur(y,(3,3))
    mid = cv.blur(y,(9,9))
    coarse = cv.blur(y,(31,31))
    return y, cr, cb, chroma, peak, cv.absdiff(y,low), cv.absdiff(low,mid), cv.absdiff(mid,coarse)


def _worst(heat):
    h,w = heat.shape
    dx,dy = max(1,round(w/4)),max(1,round(h/4))
    # Only compare windows fully contained in the frame.
    area = cv.blur(heat,(dx,dy),anchor=(0,0))[:h-dy+1,:w-dx+1]
    lo,hi,_,(x,y) = cv.minMaxLoc(area)
    if hi-lo < 1.e-7:
        return [0.,0.,1.,1.]
    return [x/w,y/h,dx/w,dy/h]


def measure(actual, reference, *, aligned=False):
    """Return a JSON-safe report and an HxW float32 heat map in actual space.

    Unaligned comparisons match distributions, regardless of pixel positions.
    Opt in to alignment only when both images have the same framing and time.
    Worst region is normalized [left, top, width, height] from the top left.
    """
    _check(actual)
    _check(reference,actual.shape)
    if type(aligned) is not bool:
        raise ValueError("aligned must be a boolean")
    a,b = (_features(_small(im,448)) for im in (actual,reference))
    report = {}
    heat = np.zeros_like(a[0],dtype="f")

    def difference(i, axis):
        x,y = a[i],b[i]
        dist = cv.LUT(x,_transport(x,y,axis))
        if aligned:
            lut = axis.astype("f",copy=False)
            local = cv.absdiff(cv.LUT(x,lut),cv.LUT(y,lut))
            cv.addWeighted(dist,.2,local,.8,0,dst=dist)
        return dist

    def add(key, weight, field):
        report[key] = float(np.clip(cv.mean(field)[0],0.,1.))
        cv.addWeighted(heat,1.,field,weight,0,dst=heat)

    add("tone",.30,difference(0,_TONE))
    add("color",.22,(difference(1,_LEVEL)+difference(2,_LEVEL)+difference(3,_LEVEL))/3)
    add("detail",.20,.6*difference(5,_TEXTURE)+.4*difference(6,_TEXTURE))
    add("contrast",.12,difference(7,_TEXTURE))
    add("highlights",.16,.6*difference(4,_SHOULDER)+.4*difference(0,_SHOULDER))
    if aligned:
        heat *= .73
        add("structure",.27,_structure(a[0],b[0]))
    np.clip(heat,0.,1.,out=heat)
    report.update(loss=cv.mean(heat)[0],worst_region=_worst(heat))
    if heat.shape != actual.shape[:2]:
        heat = cv.resize(heat,actual.shape[1::-1],interpolation=cv.INTER_LINEAR)
    return report,heat


def motion(actual_list, reference_list):
    """Compare distributions of interframe change at corresponding intervals.

    This tracks amount and timing of change, not object identity or direction.
    """
    if not len(actual_list) or len(actual_list) != len(reference_list):
        raise ValueError("Expected equal nonempty frame sequences")
    shape = None
    total = 0.
    for i,(a,b) in enumerate(zip(actual_list,reference_list)):
        _check(a,shape)
        shape = a.shape
        _check(b,shape)
        # Average away fine grain before measuring both luma and colour changes.
        current = [cv.blur(_small(frame,192),(3,3)) for frame in (a,b)]
        if i:
            x,y = [cv.cvtColor(cv.absdiff(f,g),cv.COLOR_RGB2GRAY)
                   for f,g in zip(current,previous)]
            total += cv.mean(cv.LUT(x,_transport(x,y,_TEXTURE)))[0]
        previous = current
    return min(total/max(1,len(actual_list)-1),1.)
