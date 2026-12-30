"""Compensate short handheld jitter when segmenting the reference only."""

import cv2 as cv
import numpy as np

from . import tracking


def _alignment(first,current,points):
    """Map first-frame coordinates into the current frame without chaining drift."""
    params = dict(winSize=(21,21),maxLevel=3,
                  criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,20,.02))
    target,ok,_ = cv.calcOpticalFlowPyrLK(first,current,points,None,**params)
    back,valid,_ = cv.calcOpticalFlowPyrLK(current,first,target,None,**params)
    good = ((ok & valid).ravel()!=0) & (np.linalg.norm(back-points,axis=2).ravel()<1.25)
    a = points[good,0]
    if len(a)<max(10,.18*len(points)):
        return None
    matrix,inliers = cv.estimateAffinePartial2D(a,target[good,0],method=cv.RANSAC,
                                                ransacReprojThreshold=1.75,maxIters=300)
    if matrix is None or not np.isfinite(matrix).all():
        return None
    stable = a[inliers.ravel()!=0]
    h,w = first.shape
    # Reject solutions supported by only one small moving patch or a single line.
    min_coverage = .12 if len(a)<.3*len(points) else .045
    if (len(stable)<max(10,.6*len(a)) or
            cv.contourArea(cv.convexHull(stable)) < min_coverage*h*w):
        return None
    centre = np.array([w*.5,h*.5])
    shift = matrix@[*centre,1]-centre
    if (np.linalg.norm(shift/[w,h])>.12 or abs(matrix[0,1])>.09
            or abs(np.linalg.norm(matrix[:,0])-1.)>.045):
        return None
    return matrix


def track_stabilized(images,roi,*,full=False):
    """Return (reference-space observations, compact camera diagnostics).

    Estimate a single similarity per frame from the textured background. Missing
    alignment is missing evidence. Never use an extrapolated pose. Only the
    segmentation sees compensated pixels, so the camera motion is still part of
    the trajectory compared to the renderer.
    """
    height,width = tracking._check_inputs(images,roi)
    scale = min(1.,800/max(height,width))
    w,h = max(1,round(width*scale)),max(1,round(height*scale))

    def grey(image):
        reduced = cv.resize(image,(w,h),interpolation=cv.INTER_AREA)
        return cv.cvtColor(reduced,cv.COLOR_RGB2GRAY)

    first = grey(images[0])
    background = np.full((h,w),255,"u1")
    x,y,rw,rh = roi
    cv.rectangle(background,(int(x*w)-7,int(y*h)-7),
                 (round((x+rw)*w)+7,round((y+rh)*h)+7),0,-1)
    points = cv.goodFeaturesToTrack(first,300,.006,max(5,max(h,w)/55),mask=background)
    transforms = {0:np.eye(2,3)}
    centre = np.array([width*.5,height*.5])
    max_shift = 0.
    if points is not None and len(points)>=10:
        # Convert both axes from reduced pixel-centre coordinates.
        ratio = np.array([width/w,height/h])
        offset = (ratio-1.)*.5
        for i in range(1,len(images)):
            matrix = _alignment(first,grey(images[i]),points)
            if matrix is None:
                continue
            matrix[:,:2] *= ratio[:,None]/ratio
            matrix[:,2] = matrix[:,2]*ratio + offset - matrix[:,:2]@offset
            max_shift = max(max_shift,float(np.linalg.norm(matrix@[*centre,1]-centre)))
            transforms[i] = matrix

    # Defer warps to the tracker's sampler. At most the current RGB frame and
    # short background sample are needed, not another full-resolution burst.
    indices = list(transforms)

    def align(index,image):
        if index==0:
            return image
        return cv.warpAffine(image,transforms[indices[index]],(width,height),
                             flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,
                             borderMode=cv.BORDER_REPLICATE)

    data = tracking.track([images[i] for i in indices],roi,_align=align,full=full)
    result = [None]*len(images)
    data.reverse()  # Release the aligned mask as its source-space replacement is made.
    for i in indices:
        mask,confidence = data.pop()
        if i and confidence:
            mask = cv.warpAffine(mask.view("u1"),transforms[i],(width,height),
                                 flags=cv.INTER_NEAREST).view(bool)
            if not mask.any():
                confidence = 0.
        result[i] = mask,confidence
    for i,row in enumerate(result):
        if row is None:
            result[i] = np.zeros((height,width),bool),0.
    return result,dict(aligned=len(transforms)-1,failed=len(images)-len(transforms),
                       max_shift_px=round(max_shift,3))
