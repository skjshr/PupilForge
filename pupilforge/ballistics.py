"""Fit a falling sphere to calibrated silhouettes, then bake a rigid-body take.

The fit uses only the supplied samples. No image, trajectory or score is
cached between requests. A static pinhole camera, constant physical radius
and a single horizontal contact plane are assumed.
"""
import cv2 as cv
import numpy as np

from . import physics, stage, tracks


_SUBSTEPS = 8


def _measure(mask):
    """Centroid relative to the optical axis, and blur-aware radius."""
    if mask[0].any() or mask[-1].any() or mask[:,0].any() or mask[:,-1].any():
        return None  # Truncated silhouettes bias both depth and radius.
    m = cv.moments(mask.astype(np.uint8),binaryImage=True)
    area = m["m00"]
    if area < 12 or 2*np.pi*(m["mu20"]+m["mu02"]) > 2.75*area**2:
        return None
    h,w = mask.shape
    # Directional shutter blur leaves the minor second moment of a
    # sphere nearly intact while inflating its area. A filled disc has
    # variance r²/4. Include the variance within a pixel for small masks.
    spread = m["mu20"]+m["mu02"]
    gap = np.hypot(m["mu20"]-m["mu02"],2*m["mu11"])
    r = np.sqrt(area/np.pi)
    if gap>.6*spread:
        r = np.sqrt(2*(spread-gap)/area+1./3.)
    return np.array([m["m10"]/area+.5-w/2,h/2-.5-m["m01"]/area,r])


def _project(camera, relative, radius):
    """Project sphere silhouette ellipses, including the off-axis centre shift."""
    xyz = relative @ camera[6:15].reshape(3,3).T
    x,y,z = np.moveaxis(xyz,-1,0)
    denominator = np.maximum(z*z-radius**2,1.e-15)
    b = radius / np.sqrt(denominator)
    equivalent = b * (1.+(x*x+y*y)/denominator)**.25
    result = np.stack((x*z/denominator,y*z/denominator,equivalent),axis=-1)
    result[z <= radius] = 1.e3
    return result


def _rays(normalized, camera):
    # Recover centre bearings and r/depth from measured ellipse areas.
    q = normalized[:,:2]
    b = normalized[:,2].copy()
    for _ in range(4):
        b = normalized[:,2] / (1.+(q*q).sum(axis=1)/(1.+b*b))**.25
    slopes = q/(1.+b[:,None]**2)
    return camera[12:15] + slopes @ camera[6:12].reshape(2,3), b/np.sqrt(1.+b*b)


def _flight(params, t, g, floor):
    """Vectorized flight segments and sliding impulses, with no frame loop."""
    p,v = params[:,:3],params[:,3:6]
    r,e,mu = params[:,6:].T
    vertical = p[:,2,None]+v[:,2,None]*t-.5*g*t*t
    horizontal = np.broadcast_to(t,vertical.shape).copy()
    if floor is not None:
        height = np.maximum(0.,p[:,2]-floor-r)
        vz = v[:,2].copy()
        speed = np.maximum(np.linalg.norm(v[:,:2],axis=1),1.e-10)
        consumed = np.zeros_like(speed)
        start = np.zeros_like(vz)
        # Continuous plane contact splits each physics step at the actual
        # arrival time. Quantizing to a substep biases all following arcs.
        # Solid-sphere inertia is 2mr²/5. With zero initial spin, friction
        # can remove at most 2/7 of the tangential momentum before rolling.
        for _ in range(24):
            impact = np.sqrt(vz*vz+2*g*height)
            duration = (vz+impact)/g
            start += duration
            if np.min(start)>t[-1]:
                break
            vz = np.where(impact>.05,e*impact,0.)
            rest = vz <= 1.e-7
            vz[rest] = 0.
            dt = np.maximum(t-start[:,None],0.)
            after = (t >= start[:,None])
            bounce = np.maximum(0.,vz[:,None]*dt-.5*g*dt**2)
            vertical = np.where(after,(floor+r)[:,None]+bounce,vertical)
            slip = np.minimum(2./7.-consumed,mu*(impact+vz)/speed)
            horizontal -= slip[:,None]*dt
            consumed += slip
            # A low-speed landing may leave a short sliding interval.
            drag = np.where(rest,mu*g/speed,0.)[:,None]
            free = (2./7.-consumed)[:,None]
            sliding = np.minimum(dt,free/np.maximum(drag,1.e-12))
            horizontal -= drag*sliding*(dt-.5*sliding)
            start[rest] = np.inf
            height = 0.
    xy = p[:,None,:2]+v[:,None,:2]*horizontal[:,:,None]
    return np.concatenate((xy,vertical[:,:,None]),axis=-1)


def _seeds(camera, observed, t, g, floor, radius, step):
    # Try multiple initial free-flight intervals. Later samples may already
    # be in rebound. A calibrated depth prior also covers very short arcs.
    ray, ratio = _rays(observed,camera)
    eye = camera[3:6]
    radii = [radius]
    if floor is not None:
        contact = (eye[2]-floor)/np.maximum(1.-ray[:,2]/ratio,1.e-9)
        positive = contact[contact>0.]
        if len(positive):
            radii.append(positive.min())
    radii.extend([radius*.55,radius*1.7])
    forward = camera[12:15]
    axes = np.eye(3)-ray[:,:,None]*forward
    # Solve position and velocity directly against measured image bearings
    # rather than converting every noisy area into an independent depth.
    rows = np.concatenate([axes,(ratio[:,None]*forward)[:,None,:]],axis=1)
    a = np.concatenate((rows,t[:,None,None]*rows),axis=2)
    b = rows[:,:,2]*(.5*g*t[:,None]**2)
    unit = np.array([0.,0.,0.,1.])
    estimates = []
    for n in np.unique(np.linspace(3,len(t),min(8,len(t)-2),dtype=int)):
        system = a[:n].reshape(-1,6)
        rhs = b[:n].reshape(-1)
        size = np.tile(unit,n)
        unconstrained = np.linalg.lstsq(np.column_stack((system,-size)),rhs,rcond=None)[0]
        candidates = [*radii,unconstrained[-1]]
        for r in candidates:
            if not radius*.13<=r<=radius*8:
                continue
            pv = np.linalg.lstsq(system,rhs+r*size,rcond=None)[0]
            pv[:3] += eye
            for e,mu in [(.25,.01),(.58,.28),(.86,.06)]:
                estimates.append([*pv,r,(e+.07*(step%3))%1.,mu])
    return np.array(estimates)

def _score(residual):
    # Pseudo-Huber loss gives smaller influence to isolated bad masks.
    return (np.sqrt(1.+(residual/1.75)**2)-1.).mean(axis=1)


def _fit(camera, observed, t, g, floor, radius, step, focal):
    # Optimize many hypotheses together, evaluating exact contact times.
    def constrain(x):
        x = np.clip(x,[-1.e7]*3+[-1.e4]*3+[.125*radius,0.,0.],
                    [1.e7]*3+[1.e4]*3+[8.*radius,1.,2.])
        if floor is not None:
            x[:,2] = np.maximum(x[:,2],floor+x[:,6])
        return x

    def errors(x):
        path = _flight(x,t,g,floor)
        image = _project(camera,path-camera[3:6],x[:,6,None])
        return ((image-observed)*focal).reshape(len(x),-1)

    x = constrain(_seeds(camera,observed,t,g,floor,radius,step))
    starts = np.argsort(_score(errors(x)))
    x = x[np.unique(np.r_[starts[:16],starts[::max(1,len(x)//10)]])]
    damping = np.full(len(x),.001)
    spacing = np.array([radius]*6+[radius,1.,1.])
    for _ in range(19):
        residual = errors(x)
        delta = np.maximum(np.abs(x),spacing)*1.e-5
        perturbed = x[:,None,:]+np.eye(9)*delta[:,None,:]
        diff = errors(perturbed.reshape(-1,9)).reshape(len(x),9,-1)
        jac = (diff-residual[:,None,:])/delta[:,:,None]
        weight = 1./np.sqrt(1.+(residual/1.75)**2)
        normal = (jac*weight[:,None,:]) @ jac.transpose(0,2,1)
        normal += np.eye(9)*(damping[:,None,None]*normal+1.e-9)
        rhs = jac @ (weight*residual)[:,:,None]
        try:
            change = np.linalg.solve(normal,rhs)[:,:,0]
        except np.linalg.LinAlgError:
            break
        trial = constrain(x-change)
        better = _score(errors(trial)) < _score(residual)
        x[better] = trial[better]
        damping = np.clip(damping*np.where(better,.35,6.),1.e-7,1.e4)
    return x


def _candidates(camera, observed, usable, gravity, floor, radius, step, focal, clock=None):
    starts = [(0,usable[0])]
    stamps = np.array([clock[f] for f in usable] if clock else usable)
    # A ball can be held before release. Also test the end of a measured
    # initial hold. Never infer a hold solely from a gap in the observations.
    motion = np.linalg.norm(observed-observed[0],axis=1)*focal
    # A stationary mask can shift with the hand that releases the ball.
    # Keep the immediate-release alternative even with a plausible hold.
    moving = np.flatnonzero(motion>max(.75,.25*observed[0,2]*focal))
    if not np.any(motion>.75):
        return []  # No measurable flight or rebound to constrain the fit.
    if len(moving) and 2<=moving[0]<=len(usable)-3:
        index = int(moving[0]-1)
        first,last = usable[index:index+2]
        # A release can also fall between two training samples. Budget at
        # most two extra starts without reading any held-out masks.
        starts.append((index,first))
        if last-first>1:
            starts.append((index,(first+last)//2))
    candidates = []
    for index,start in starts:
        times = np.maximum(0.,stamps-start)/tracks._FPS
        choices = _fit(camera,observed[index:],times[index:],gravity,floor,radius,step,focal)
        predicted = _flight(choices,times,gravity,floor)
        pixels = _project(camera,predicted-camera[3:6],choices[:,6,None])*focal
        losses = _score((pixels-observed*focal).reshape(len(choices),-1))
        candidates.extend((loss,start,row,image) for loss,row,image in zip(losses,choices,pixels)
                          if np.isfinite(loss) and np.isfinite(row).all())
    candidates.sort(key=lambda c:c[0])
    return candidates


def proposals(shot, subject, frames, actual, targets, step, floor, gravity, clock=None):
    """Return up to four (label, merge patch) pairs for a fixed-camera sphere.

    The masks must align with the sparse, one-based training frames. Coefficients
    describe candidate simulations. With no contact or slip, the corresponding
    coefficients cannot be identified from a silhouette alone.
    """
    objects = shot.document["objects"]
    item = objects.get(subject)
    if (not item or item.get("shape") != "sphere" or "radius" not in item or "parent" in item
            or any(obj.get("parent")==subject for obj in objects.values())):
        return []
    if len(frames)<4 or len(frames)!=len(actual) or len(frames)!=len(targets):
        return []
    if (any(type(f) is not int or not 1<=f<=shot.frames for f in frames)
            or np.any(np.diff(frames)<=0)):
        return []
    stage.number(gravity,1.e-6,1.e4,"gravity")
    if floor is not None:
        stage.number(floor,-1.e7,1.e7,"floor")
    slot = list(objects).index(subject)
    poses = shot.poses[:,slot,:]
    camera = shot.cameras[0].astype(float)
    if np.any(poses[:,18]!=poses[0,18]) or np.any(shot.cameras[:,3:16]!=camera[3:16]):
        return []
    scale = float(poses[0,18])
    radius = item["radius"]*scale
    shape = np.shape(targets[0])
    if len(shape)!=2 or min(shape)<3:
        return []
    focal = camera[15]*shape[0]
    usable, measured, calibration = [],[],{}
    for frame, source, target in zip(frames,actual,targets):
        if np.shape(target)!=shape or np.shape(source)!=shape:
            return []
        obs = _measure(target)
        if obs is not None:
            usable.append(frame)
            measured.append(obs)
        # Correct a consistent projected area bias, e.g. a coarse sphere mesh.
        prior = _measure(source)
        if prior is not None:
            relative = poses[frame-1,3:6]-camera[3:6]
            size = _project(camera,relative,radius)[2]*focal
            if size>0. and .9 < prior[2]/size < 1.1:
                calibration[tuple(relative)] = prior[2]/size
    if len(usable)<4:
        return []
    observed = np.asarray(measured)/focal
    if len(calibration)>=3:
        observed[:,2] /= np.median(list(calibration.values()))
    choices = _candidates(camera,observed,usable,gravity,floor,radius,step,focal,clock)
    result, paths = [],[]
    angle = tracks._channels(item,tracks._OBJECT,shot.frames,"subject")["rotation"][0].tolist()
    for loss,start,row,pixels in choices:
        # Reserve the render budget for credible, visibly different options.
        if loss>max(.05,3.5*choices[0][0]):
            break
        if not 1.e-6<=row[6]/scale<=1.e6:
            continue
        if np.any(pixels[:,2]>2*max(shape)) or any(
                np.max(np.abs(pixels-other))<.5 for other in paths):
            continue
        pos,vel = row[:3].tolist(),row[3:6].tolist()
        r,e,mu = row[6:].tolist()
        edit = dict(position=pos,rotation=angle,scale=scale,radius=r/scale,keys=[])
        body = dict(velocity=vel,restitution=e,friction=mu)
        doc = stage.merged(shot.document,{"objects":{subject:edit}})
        try:
            baked,stats = physics.bake(doc,bodies={subject:body},floor=floor,start_frame=start,
                                       gravity=[0.,0.,-gravity],substeps=_SUBSTEPS)
        except ValueError:
            continue
        edit.update(baked["objects"][subject])
        coefficients = f"e={e:.3f} mu={mu:.3f}" if stats["contacts"] else "free flight"
        label = (f"ballistics r={r:.4g}m v=({vel[0]:.3f},{vel[1]:.3f},{vel[2]:.3f})m/s "
                 f"{coefficients} start={start} contacts={stats['contacts']}")
        result.append((label,{"objects":{subject:edit}}))
        paths.append(pixels)
        if len(result)>=4:
            break
    return result
