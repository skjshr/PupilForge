"""Short, single-object reference tracks. No model, downloads or output files."""
from dataclasses import dataclass

import cv2 as cv
import numpy as np

from .likeness import _check


@dataclass
class _Object:
    mask: np.ndarray
    x: int
    y: int
    centre: np.ndarray
    area: int
    colour: np.ndarray
    spread: np.ndarray
    small: np.ndarray
    moving: float


def _difference(image,background):
    if background is None:
        return np.zeros(image.shape[:2],"u1")
    r,g,b = cv.split(cv.absdiff(image,background))
    delta = cv.max(r,cv.max(g,b))
    # A camera gain change or camera shake should not label the entire frame.
    noise = np.percentile(delta[::6,::6],80)
    return cv.threshold(delta,max(14.,2.*noise),255,cv.THRESH_BINARY)[1]


def _objects(binary,origin,image,change,area,limit):
    ox,oy = origin
    padded = cv.copyMakeBorder(binary,2,2,2,2,cv.BORDER_CONSTANT,value=0)
    closed = cv.morphologyEx(padded,cv.MORPH_CLOSE,np.ones((3,3),"u1"))[2:-2,2:-2]
    contours,_ = cv.findContours(closed,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    for loop in contours:
        u,v,w,h = cv.boundingRect(loop)
        if min(w,h)<3 or not area<=w*h<=limit:
            continue
        x,y = ox+u,oy+v
        mask = np.zeros((h,w),"u1")
        cv.drawContours(mask,[loop],0,255,cv.FILLED,offset=(-u,-v))
        # Leave open interiors (e.g. a wheel) and cutouts transparent.
        cv.bitwise_and(mask,closed[v:v+h,u:u+w],dst=mask)
        m = cv.moments(mask,binaryImage=True)
        count = int(m["m00"])
        if count<area or count<.12*w*h:
            continue
        centre = np.array([x+m["m10"]/count,y+m["m01"]/count])
        pixels = image[y:y+h,x:x+w]
        mean,sd = cv.meanStdDev(pixels,mask=mask)
        small = cv.resize(mask,(16,16),interpolation=cv.INTER_AREA)
        moving = cv.mean(change[y:y+h,x:x+w],mask=mask)[0]/255.
        yield _Object(mask,x,y,centre,count,mean.ravel(),sd.ravel(),small,moving)


def _initial(image,change,rect):
    x,y,w,h = rect
    pad = max(3,round(.25*max(w,h)))
    left,top = max(0,x-pad),max(0,y-pad)
    patch = image[top:y+h+pad,left:x+w+pad]
    out = np.ones(patch.shape[:2],bool)
    out[y-top:y-top+h,x-left:x-left+w] = False
    ring = patch[out]
    if not len(ring):
        ring = np.vstack((patch[0],patch[-1],patch[:,0],patch[:,-1]))
    bg = np.median(ring,axis=0)
    spread = np.percentile(np.max(np.abs(ring-bg),axis=1),75)
    # Background change helps on textured surfaces. The colour cue also
    # works for a stationary start, or a camera with no empty background.
    diff = change[y:y+h,x:x+w]
    tol = np.clip(spread+12.,16.,100.)
    colour = cv.bitwise_not(cv.inRange(image[y:y+h,x:x+w],bg-tol,bg+tol))
    centre = np.array([x+.5*(w-1),y+.5*(h-1)])
    best,score = None,0.
    region = image[y:y+h,x:x+w]
    selected = np.mean(region.reshape(-1,3),axis=0)
    cue = selected-selected.mean()
    layers = [diff,colour]
    if np.ptp(cue)>23:
        cue /= np.maximum(cue,0).sum()
        tint = cv.transform(region.astype("f"),cue[None,:])
        layers.insert(0,(tint>max(bg@cue+9.,np.percentile(tint,85)*.42)).astype("u1")*255)
    for layer in layers:
        for obj in _objects(layer,(x,y),image,change,max(6,.025*w*h),w*h):
            offset = np.linalg.norm((obj.centre-centre)/[w,h])
            if offset>.4:
                continue
            contrast = min(1.,np.linalg.norm(obj.colour-bg)/max(32.,spread))
            fill = min(1.,np.sqrt(obj.area/(w*h*.58)))
            value = (.38*obj.moving+.36*contrast+.26*fill)*np.exp(-2*offset**2)
            if obj.area>.94*w*h:
                value *= .83
            if value>score:
                best,score = obj,value
    return (best,float(min(score+.16,1.))) if score>.39 else (None,0.)


def _similarity(obj,first,last):
    # Keep a fixed appearance anchor as well as a recent one. Gradual changes
    # in lighting are allowed without relearning a different object on a miss.
    colour = .7*np.linalg.norm(obj.colour-first.colour)+.3*np.linalg.norm(obj.colour-last.colour)
    texture = np.linalg.norm(obj.spread-first.spread)
    shape = cv.mean(cv.absdiff(obj.small,first.small))[0]/255.
    size = abs(np.log(obj.area/last.area))
    h,w = obj.mask.shape
    lh,lw = last.mask.shape
    aspect = abs(np.log(w*lh/(h*lw)))
    a = first.colour-first.colour.mean()
    b = obj.colour-obj.colour.mean()
    same_tint = (np.ptp(a)>23 and np.ptp(b)>13 and
                 np.dot(a,b)>.86*np.linalg.norm(a)*np.linalg.norm(b))
    if same_tint and obj.moving>.22:
        return np.exp(-colour/255.-texture/205.-shape*.95-.22*size-.14*aspect)
    return np.exp(-colour/100.-texture/150.-shape*1.4-.38*size-.36*aspect)


def _follow(image,change,first,last,velocity,gap,started,background,initial,shock):
    predicted = last.centre+velocity*gap
    speed = np.linalg.norm(velocity)
    h,w = image.shape[:2]
    size = np.sqrt(last.area)
    # Loosen the gate on takeoff and allow for acceleration or a missed sample.
    sigma = (max(.85*size,1.4*speed,.025*max(h,w)) if started else
             max(2.*size,.09*max(h,w))) * gap**.65
    sigma = max(sigma,shock)
    radius = int(2.8*sigma+max(last.mask.shape))
    x,y = np.maximum(0,np.floor(predicted-radius).astype(int))
    right,bottom = np.minimum([w,h],np.ceil(predicted+radius).astype(int))
    if right<=x or bottom<=y:
        return None,0.
    crop = image[y:bottom,x:right]
    colour = .65*first.colour+.35*last.colour
    tol = np.clip(2.*first.spread+18,28,82)
    matches = cv.inRange(crop,colour-tol,colour+tol)
    contrast = change[y:bottom,x:right]
    area = max(6,.32*last.area)
    best,score,other = None,0.,0.
    layers = [contrast,matches]
    cue = first.colour-first.colour.mean()
    if background is not None and np.ptp(cue)>23:
        # Defocus and motion blur mix the object and background. Remove the
        # static chroma contribution, ignoring neutral shadows.
        cue /= np.maximum(cue,0).sum()
        residual = cv.subtract(crop,background[y:bottom,x:right],dtype=cv.CV_32F)
        tint = cv.transform(residual,cue[None,:])
        layers.extend((tint>level).astype("u1")*255 for level in (7,11,18,26,36))
    for layer in layers:
        for obj in _objects(layer,(x,y),image,change,area,5*last.area):
            distance = np.linalg.norm(obj.centre-predicted)/sigma
            if speed>size and obj.moving>.25:
                # Impacts can reverse the velocity in a single exposure.
                distance = min(distance,.6+np.linalg.norm(obj.centre-last.centre)/sigma)
            if distance>2.7:
                continue
            if (background is not None and obj.moving<.12 and
                    np.linalg.norm(obj.centre-first.centre)>size):
                # A lookalike that was already sitting here in the first
                # exposure does not become the subject when it goes missing.
                oy,ox = obj.y,obj.x
                oh,ow = obj.mask.shape
                past = initial[oy:oy+oh,ox:ox+ow]
                now = image[oy:oy+oh,ox:ox+ow]
                if max(cv.mean(cv.absdiff(past,now),mask=obj.mask))<12.:
                    continue
            support = 1.-.24*max(0.,last.moving-obj.moving)
            support *= min(1.,np.sqrt(2.*obj.area/first.area))
            value = _similarity(obj,first,last)*support*np.exp(-.22*distance**2)
            # Independent segmentations of one object are not rival identities.
            if best is not None and np.linalg.norm(best.centre-obj.centre)>.6*size:
                other = max(other,min(value,score))
            if value>score:
                best,score = obj,value
    if score<.22:
        return None,0.
    ambiguity = np.clip((other/score-.72)/.28,0.,1.)
    return best,float(score*(1.-.72*ambiguity)/np.sqrt(gap))


def _check_inputs(images,roi):
    if not isinstance(images,(list,tuple)) or not images:
        raise ValueError("Expected a nonempty sequence of RGB frames")
    _check(images[0])
    for image in images[1:]:
        _check(image,images[0].shape)
    if (not isinstance(roi,(list,tuple)) or len(roi)!=4 or
            any(type(v) not in (int,float) or not 0<=v<=1 for v in roi)):
        raise ValueError("Expected normalized ROI [x,y,width,height]")
    u,v,rw,rh = roi
    if min(rw,rh)<=0 or max(u+rw,v+rh)>1.+1.e-9:
        raise ValueError("ROI must fit inside the image")
    return images[0].shape[:2]


def _refine(mask,image,background,box,scale):
    # Follow the robust low-frequency track. Snap its boundary to full-size
    # moving pixels only in a narrow band, without breaking a subject apart
    # because it shares a patch of colour with the distant background.
    l,t,r,b = box
    radius = min(6,max(2,round(1.5/scale)))
    u,v = max(0,l-radius),max(0,t-radius)
    clip = np.s_[v:b+radius,u:r+radius]
    region = mask[clip].view("u1")
    h,w = region.shape
    sx,sy = background.shape[1]/image.shape[1],background.shape[0]/image.shape[0]
    transform = np.array([[sx,0,(u+.5)*sx-.5],[0,sy,(v+.5)*sy-.5]])
    bg = cv.warpAffine(background,transform,(w,h),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,
                       borderMode=cv.BORDER_REPLICATE)
    delta = np.max(cv.absdiff(image[clip],bg),axis=2)
    support = cv.medianBlur((delta>14).view("u1"),3)
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*radius+1,)*2)
    inner = cv.erode(region,kernel)
    outer = cv.dilate(region,kernel)
    refined = cv.morphologyEx(inner|(outer&support),cv.MORPH_CLOSE,np.ones((3,3),"u1"))
    if .9*region.sum()<=refined.sum()<=1.12*region.sum():
        region[:] = refined


def track(images,roi,*,_align=None,full=False):
    """Return one (full-size bool mask, heuristic confidence) per RGB8 frame.

    The normalized ROI [x,y,w,h] encloses the object only in the first frame.
    Missing evidence returns an empty mask. No box or predicted pixels are
    substituted for observations. Intended for short fixed-camera sequences.
    """
    height,width = _check_inputs(images,roi)
    u,v,rw,rh = roi
    # Keep small objects resolvable, cap larger ones at a working long side
    # of 800 px. Never cache the full sequence at a second resolution.
    scale = min(1.,max(800/max(width,height),18/min(rw*width,rh*height)))
    if full and min(rw*width,rh*height)<48:
        scale = 1.
    w,h = max(1,round(width*scale)),max(1,round(height*scale))
    x,y = int(u*w),int(v*h)
    rect = (x,y,min(w,round((u+rw)*w))-x,min(h,round((v+rh)*h))-y)

    def small(index):
        image = images[index] if _align is None else _align(index,images[index])
        return image if (w,h)==(width,height) else cv.resize(image,(w,h),interpolation=cv.INTER_AREA)

    background = None
    if len(images)>=3:
        indices = np.linspace(0,len(images)-1,min(7,len(images)),dtype=int)
        samples = np.stack([small(i) for i in indices],axis=-1)
        mid = len(indices)//2
        samples.partition([mid-1,mid],axis=-1)
        background = (samples[...,mid].copy() if len(indices)%2 else
                      cv.addWeighted(samples[...,mid-1],.5,samples[...,mid],.5,0))
        del samples
    # Ignore narrow slivers of disoccluded background attached to the moving
    # subject. Limit the kernel by its apparent size to protect small targets.
    radius = min(3,min(rect[2:])//24)
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*radius+1,)*2)
    initial = small(0)
    velocity = np.zeros(2)
    started = False
    last = first = None
    gap = 1
    shock = 0.
    result = []
    for i in range(len(images)):
        mask = np.zeros((height,width),bool)
        if min(rect[2:])<3 or gap>3 or (i and last is None):
            result.append((mask,0.))
            continue
        image = initial if not i else small(i)
        change = _difference(image,background)
        if radius:
            core = cv.morphologyEx(change,cv.MORPH_OPEN,kernel)
            change = cv.bitwise_and(change,cv.dilate(core,None))
        if i==0:
            obj,confidence = _initial(image,change,rect)
            first = obj
        else:
            obj,confidence = _follow(image,change,first,last,velocity,gap,started,background,initial,shock)
        if obj is None:
            gap += 1
        else:
            if last is not None:
                delta = (obj.centre-last.centre)/gap
                # A bounce can cancel the filtered velocity. Keep the old
                # speed as a search bound for one more observation.
                shock = np.linalg.norm(velocity) if np.dot(delta,velocity)<.25*np.dot(velocity,velocity) else 0.
                velocity = .82*delta+.18*velocity if started else delta
                started |= bool(np.linalg.norm(delta)>.15*np.sqrt(last.area))
            last,gap = obj,1
            oh,ow = obj.mask.shape
            left,right = round(obj.x*width/w),round((obj.x+ow)*width/w)
            top,bottom = round(obj.y*height/h),round((obj.y+oh)*height/h)
            mask[top:bottom,left:right] = cv.resize(obj.mask,(right-left,bottom-top),
                                                     interpolation=cv.INTER_NEAREST)
            if full and scale<1. and background is not None and obj.moving>.55:
                original = images[i] if _align is None else _align(i,images[i])
                _refine(mask,original,background,(left,top,right,bottom),scale)
        result.append((mask,confidence))
    return result
