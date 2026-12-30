"""Fit edited 3D geometry and trajectories to a short reference video."""
from math import sqrt
from time import perf_counter

import cv2 as cv
import numpy as np

from . import contours, silhouette, stage, tracking
from .studio import _sheet


def _region(mask):
    x,y,w,h = cv.boundingRect(mask.view("u1"))
    if not w:
        raise ValueError("Subject not visible at start. Specify a reference ROI or change the window")
    return [x/mask.shape[1],y/mask.shape[0],w/mask.shape[1],h/mask.shape[0]]


def _observations(studio,shot,subject,times,start,roi,stabilize,full=False):
    ref = studio.reference
    meta = ref.info()
    aspect = shot.aspect[0]/shot.aspect[1]
    # Bound the raw burst, including on 4K sources. Never upscale a source for tracking.
    pixels = 100_000_000 if full else 42_000_000
    max_height = min(meta['height'],meta['width']/aspect,1080,sqrt(pixels/(len(times)*aspect)))
    height = int(max_height)//2*2
    if height<64:
        raise ValueError("Reference crop is too small to measure")
    width = shot.width(height)
    if roi is None:
        roi = _region(silhouette.masks(studio,shot,subject,times[:1],height)[0])
    key = (meta["id"],start,len(times),height,width,stage._canonical(roi),stabilize,full)
    cache = getattr(studio,"_tracked_reference",None)
    if cache is None or cache[0]!=key:
        studio._tracked_reference = None
        video = [ref.frame(start+i,width,height) for i in range(len(times))]
        if stabilize:
            from .stabilize import track_stabilized
            result = track_stabilized(video,roi,full=full)
        else:
            result = tracking.track(video,roi,full=full),{}
        # Retain masks, not the uncompressed video burst.
        studio._tracked_reference = (key,result)
    else:
        result = cache[1]
    return height,roi,*result


def _diff(a,b):
    # Only descend through objects. Array replacement is atomic in merge patch.
    changes = {k:None for k in a if k not in b}
    for k,v in b.items():
        if k not in a or v!=a[k]:
            changes[k] = (_diff(a[k],v) if isinstance(v,dict) and isinstance(a.get(k),dict) else v)
    return changes


def _physical(shot,subject,times,floor,gravity):
    """Check the actual 3D poses between observations, not just their projections."""
    obj = shot.document["objects"][subject]
    slot = list(shot.document["objects"]).index(subject)
    pose = shot.poses[times[0]-1:times[-1],slot].astype(float)
    pos = pose[:,3:6]
    from .ground import extent as support
    extent = support(obj,pose)
    v = np.diff(pos,axis=0)*24.
    report = dict(max_speed_m_s=float(np.max(np.linalg.norm(v,axis=1))),
                  max_accel_m_s2=float(np.max(np.linalg.norm(np.diff(v,axis=0)*24.,axis=1))))
    if floor is None or extent is None:
        return report
    gap = pos[:,2]-extent-floor
    # A rebound can occur between two displayed frames.
    near = gap<=np.maximum(.001,.04*extent)
    hits = np.flatnonzero((v[:-1,2]<-.03)&(v[1:,2]>.03))+1
    report.update(max_penetration_m=float(max(0,-gap.min())),
                  closest_frame=times[int(gap.argmin())],
                  contact_frames=[times[i] for i in np.flatnonzero(near)],
                  rebounds=[dict(frame=times[i],gap_m=float(gap[i])) for i in hits])
    if gravity is not None:
        a = np.diff(v,axis=0)*24.
        air = ~(near[:-2]|near[1:-1]|near[2:])
        # Avoid counting a bounce that lands entirely between samples as flight.
        for i in hits:
            if gap[i] <= max(-v[i-1,2],v[i,2])/24.+.002:
                air[max(0,i-2):i+1] = False
        if air.any():
            report["flight_error_m_s2"] = float(np.median(np.linalg.norm(a[air]+[0,0,gravity],axis=1)))
    return report


def _overlap(a,b):
    # Display the two outlines even if one is hidden. Never alter a renderer input.
    out = np.zeros((*a.shape,3),"u1")
    out[a] = [245,100,53]
    out[b] = [29,192,245]
    out[a&b] = [224,250,232]
    return out


def _proof(studio,base,selected,subject,times,start,observations,indices,height):
    chosen = [times[i] for i in indices]
    h = min(height,480)
    refs = [studio.reference.frame(start+i,base.width(h),h).copy() for i in indices]
    a = list(studio._sequence(base,chosen,h,6,cache=True))
    b = a if selected is base else list(studio._sequence(selected,chosen,h,6,cache=True))
    masks = silhouette.masks(studio,selected,subject,chosen,height)
    overlays = []
    for image,i,mask in zip(refs,indices,masks):
        truth = observations[i][0]
        overlay = _overlap(mask,truth)
        geometry = cv.findContours(truth.view("u1").copy(),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
        scale = np.array([image.shape[1]/mask.shape[1],image.shape[0]/mask.shape[0]])
        cv.drawContours(image,[(c*scale).astype("i4") for c in geometry],-1,(23,224,255),1)
        # A tight inspection tile keeps distant subjects legible in a contact sheet.
        box = cv.boundingRect((truth|mask).view("u1"))
        x,y,w,h0 = box
        if w:
            cx,cy = x+w//2,y+h0//2
            half = max(12,round(.74*max(w,h0)))
            overlay = overlay[max(cy-half,0):cy+half,max(cx-half,0):cx+half]
        w0 = image.shape[1]
        size = min(h,w0)
        ratio = size/max(overlay.shape[:2])
        cropped = cv.resize(overlay,None,fx=ratio,fy=ratio,interpolation=cv.INTER_NEAREST)
        pad = np.zeros_like(image)
        top,left = (h-cropped.shape[0])//2,(w0-cropped.shape[1])//2
        pad[top:top+cropped.shape[0],left:left+cropped.shape[1]] = cropped
        overlays.append(pad)
    return _sheet([refs,a,b,overlays])


def _diagnose(meta):
    result = meta["after"]
    if result is None:
        return dict(check="Inspect the crop and confidence. Choose a clearer start or a shorter window.")
    tips = {
        "shape":"Inspect the outline, missing parts and occlusion before changing materials.",
        "position":"Check camera calibration, object depth and framing.",
        "velocity":"Inspect the approach and departure. Check track spacing and playback rate.",
        "acceleration":"Check adjacent centres for mask jitter, abrupt key changes or impact.",
        "timing":"Compare frames on both sides of the event against contact and rebound times.",
    }
    issues = []
    for cue,tip in tips.items():
        row = max(result["per_frame"],key=lambda r:r[cue])
        if row[cue]>.01:
            issues.append(dict(cue=cue,frame=row["frame"],peak=row[cue],
                               change=result[cue]-meta["before"][cue],check=tip))
    notes = []
    if result["iou"]<.5:
        notes.append("Low mask overlap. Inspect segmentation, depth and source timing.")
    if meta["tracking"]["dropped"]:
        notes.append("Some masks were lost. Inspect gaps for missed impacts.")
    if meta["window"]!=[1,meta["max_frame"]]:
        notes.append("Geometry and tracks may also change outside the measured interval.")
    if meta["mode"]=="tracked":
        notes.append("Projected motion can match despite implausible depth. Check world acceleration.")
    if meta["physics"]["after"].get("max_penetration_m",0)>.002:
        notes.append("The selected subject penetrates the floor.")
    return dict(issues=sorted(issues,key=lambda r:r["peak"],reverse=True),warnings=notes)


def _rebound_height(z,lo,u,contact,gravity):
    """Interpolate a sampled sphere across one impact, in metres.

    Continue the incoming arc forward and the outgoing arc backward. Their
    intersection must be near the known contact plane. Otherwise the samples
    may describe another force, an authored trajectory or multiple contacts.
    """
    hi = np.minimum(lo+1,len(z)-1)
    chord = z[lo]*(1.-u)+z[hi]*u
    g = gravity/(24.*24.)
    incoming = z[lo]-z[np.maximum(0,lo-1)]-.5*g
    outgoing = z[np.minimum(hi+1,len(z)-1)]-z[hi]+.5*g
    impulse = outgoing-incoming+g
    cross = (z[lo]-z[hi]+outgoing+.5*g)/np.maximum(impulse,1.e-9)
    low = z[lo]+cross*(incoming-.5*g*cross)
    event = ((lo>0)&(hi+1<len(z))&(incoming<0)&(outgoing>0)&(cross>=0)&(cross<=1)
             &(np.abs(low-contact)<max(.0005,.02*g)))
    falling = z[lo]+u*(incoming-.5*g*u)
    rising = z[hi]-(1.-u)*(outgoing+.5*g*(1.-u))
    return np.where(event,np.maximum(contact,np.maximum(falling,rising)),chord)


def _at_capture(shot,subject,clock,floor=0.,gravity=9.81):
    """Inspect an isolated ball at exposure times without retiming authored keys."""
    if not clock:
        return shot
    from copy import copy
    from hashlib import sha256
    # A shallow view keeps the geometry, camera and other objects resident.
    # The capture clock applies to the ball only, under the fixed-camera model.
    view = copy(shot)
    slot = list(shot.document["objects"]).index(subject)
    ids = np.array(list(clock))-1
    stamps = np.clip(np.array(list(clock.values()))-1,0,shot.frames-1)
    lo = stamps.astype(int)
    hi = np.minimum(lo+1,shot.frames-1)
    u = (stamps-lo)[:,None]
    view.poses = shot.poses[:ids[-1]+1].copy()
    p = shot.poses[:,slot,3:6]
    view.poses[ids,slot,3:6] = p[lo]*(1.-u)+p[hi]*u
    radius = shot.document["objects"][subject]["radius"]*shot.poses[0,slot,18]
    view.poses[ids,slot,5] = _rebound_height(p[:,2].astype(float),lo,u[:,0],floor+radius,gravity)
    view.radiance_key = sha256(shot.radiance_key+slot.to_bytes(4,"little")+
                               ids.tobytes()+view.poses[ids,slot,3:6].tobytes()).digest()
    return view


def _score(shot_masks, truth, times, indices, clock):
    return contours.evaluate([times[i] for i in indices],
                             [shot_masks[i] for i in indices],[truth[i] for i in indices],clock=clock)


def _passes(before,after):
    if after["loss"]>=before["loss"]-.0005:
        return False
    # A better average must not hide a large regression in one cue.
    return (after["iou"]>=before["iou"]-.025 and
            all(after[k]<=before[k]+.1 for k in ("shape","position","velocity","acceleration","timing")))


def _extras(patches,subject):
    if patches is None:
        return []
    if not isinstance(patches,list) or not 1<=len(patches)<=6:
        raise ValueError("Provide 1 to 6 optional first-round alternatives")
    for p in patches:
        if (not isinstance(p,dict) or set(p)!={"objects"} or not isinstance(p["objects"],dict)
                or set(p["objects"])!={subject} or not isinstance(p["objects"][subject],dict)):
            raise ValueError("Only change the selected subject")
    return [(f"alternative {i+1}",p) for i,p in enumerate(patches)]


def _proposals(shot,subject,frames,masks,targets,step,mode,floor,gravity,clock):
    if mode=="ballistic":
        from . import ballistics
        return ballistics.proposals(shot,subject,frames,masks,targets,step,floor,gravity,clock)
    from . import retarget
    out = retarget.proposals(shot,subject,frames,masks,targets,step,grounded=mode=='grounded')
    if mode=="grounded" and not step:
        out.insert(0,("ground contact",{}))
    return out


def _trial(studio,current,delta,subject,times,mode,floor,vertical):
    base = studio.active.document
    patch = _diff(base,stage.merged(current.document,delta))
    candidate = studio._candidate(patch)
    if mode=="grounded":
        from . import ground
        correction = ground.project(candidate,subject,times,floor,vertical=vertical)
        if correction:
            patch = _diff(base,stage.merged(candidate.document,correction))
            candidate = studio._candidate(patch)
    return candidate,patch


def _search(studio,subject,times,truth,train,height,mode,rounds,extras,floor,gravity,limit,max_accel,carve,clock):
    base = current = studio.active
    frames = [times[i] for i in train]
    # Do not erase tiny subjects in the scout pass.
    span = min(max(cv.boundingRect(truth[i].view("u1"))[2:]) for i in train)
    h = min(height,max(252,round(height*16/span)))
    targets = [cv.resize(truth[i].view("u1"),(base.width(h),h),
                         interpolation=cv.INTER_NEAREST_EXACT).view(bool) for i in train]
    actual = silhouette.masks(studio,_at_capture(current,subject,clock,floor,gravity),subject,frames,h)
    score = contours.evaluate(frames,actual,targets,clock=clock)
    seen = {base.revision}
    history,checkpoints = [],[]
    stalled = False
    for step in range(rounds+int(carve)):
        refining = step==rounds
        if refining:
            from . import hull
            options = hull.proposals(current,subject,frames,[truth[i] for i in train])
        elif stalled:
            continue
        else:
            options = _proposals(current,subject,frames,actual,targets,step,mode,floor,gravity,clock)
        if step==0:
            options = extras+options
        row = dict(round=len(history)+1,loss_before=score["loss"],trials=[],selected=None)
        history.append(row)
        best = score
        planes = ((True,) if refining else (True,False)) if mode=='grounded' else (False,)
        for label,delta,vertical in ((k,d,v) for k,d in options for v in planes):
            trial = dict(label=label+' (vertical)' if vertical else label)
            row["trials"].append(trial)
            try:
                shot,patch = _trial(studio,current,delta,subject,times,mode,floor,vertical)
            except ValueError as exc:
                trial["rejected"] = str(exc)
                continue
            if shot.revision in seen:
                trial["rejected"] = "duplicate"
                continue
            seen.add(shot.revision)
            if floor is not None or max_accel is not None:
                p = _physical(shot,subject,times,floor,gravity)
                if max_accel is not None and p['max_accel_m_s2']>max_accel:
                    trial['rejected'] = 'acceleration limit'
                    continue
                if floor is not None and "max_penetration_m" not in p:
                    trial["rejected"] = "unsupported ground geometry"
                    continue
                if p.get("max_penetration_m",0)>limit:
                    trial["rejected"] = "floor penetration"
                    continue
            masks = silhouette.masks(studio,_at_capture(shot,subject,clock,floor,gravity),subject,frames,h)
            if not all(m.any() for m in masks):
                trial["rejected"] = "missing subject"
                continue
            metrics = contours.evaluate(frames,masks,targets,clock=clock)
            trial["loss"] = metrics["loss"]
            if metrics["loss"]<best["loss"]-.0005:
                best,winner,next_masks = metrics,patch,masks
                row["selected"] = trial["label"]
        row["loss_after"] = best["loss"]
        if best is score:
            stalled = True
            continue
        checkpoints.append((row['round'],winner))
        current,score,actual = studio._candidate(winner),best,next_masks
    return h,history,checkpoints


def conform(studio, *, subject, roi=None, window=None, reference_start=None, rounds=3,
            mode="tracked", floor=None, gravity=None, patches=None, revision=None, stabilize=False,
            max_accel=None, carve=False, full=False):
    """Measure one visible object and return a validated proposal, without committing it."""
    t0 = perf_counter()
    studio._check(revision)
    base = studio.active
    obj = base.document["objects"].get(subject) if isinstance(subject,str) else None
    if not obj:
        raise ValueError("Choose a subject from the scene")
    if studio.reference is None or studio.reference.info()["kind"]!="video":
        raise ValueError("Conform requires a host video reference")
    ref = studio.reference.info()
    if mode not in ("tracked","ballistic","grounded") or type(stabilize) is not bool:
        raise ValueError("Expected tracked, grounded or ballistic and boolean stabilize")
    if type(carve) is not bool or type(full) is not bool:
        raise ValueError("Expected boolean carve and full")
    if carve and obj["shape"]!="box":
        raise ValueError("Carving starts from a box")
    if mode=="ballistic":
        if obj.get("shape")!="sphere" or "radius" not in obj or "parent" in obj or patches is not None:
            raise ValueError("Ballistics requires a single sphere without a parent or custom edits")
        gravity = 9.81 if gravity is None else gravity
    if mode in ("ballistic","grounded"):
        floor = 0. if floor is None else floor
    if floor is not None:
        stage.number(floor,-1.e7,1.e7,"floor")
        if (obj["shape"] not in ("sphere","box") and not
                (obj["shape"]=="mesh" and "vertices" in obj and "deform" not in obj)):
            raise ValueError("Floor checks require a sphere, ellipsoid, box or rigid inline mesh")
    if gravity is not None:
        stage.number(gravity,.01,100,"gravity")
    if mode=="grounded" and max_accel is None:
        max_accel = 9.81 if gravity is None else gravity
    if max_accel is not None:
        stage.number(max_accel,.001,1.e9,"maximum acceleration")
    stage.number(rounds,0,6,"rounds",True)
    extras = _extras(patches,subject)
    if reference_start is not None:
        stage.number(reference_start,1,ref["frames"],"reference start",True)
    if window is None:
        available = ref["frames"]-(reference_start or 1)+1
        window = [1,min(48,base.frames,available)]
    if not isinstance(window,list) or len(window)!=2:
        raise ValueError("Choose [first,last] in the scene")
    first,last = [stage.number(f,1,base.frames,"frame",True) for f in window]
    if not 8<=last-first+1<=48:
        raise ValueError("Choose a window of 8 to 48 frames")
    start = first if reference_start is None else reference_start
    stage.number(start,1,ref["frames"]-(last-first),"reference start",True)
    times = list(range(first,last+1))
    clock = {}
    if mode=="ballistic" and ref.get("fps",0)>=24:
        capture = studio.reference.capture_time
        stamps = [first+24*(capture(start+i)-capture(start)) for i in range(len(times))]
        if np.max(np.abs(np.array(stamps)-times))>1.e-5:
            clock = dict(zip(times,stamps))
    height,roi,obs,stabilization = _observations(studio,base,subject,times,start,roi,stabilize,full)
    truth = [m for m,_ in obs]
    valid = [i for i,(m,c) in enumerate(obs) if c>=.21 and m.any()]
    train = valid[::2]
    if valid and valid[-1] not in train:
        train.append(valid[-1])
    test = [i for i in valid if i not in train]
    tracking_info = dict(roi=roi,confidence=[float(c) for _,c in obs],
                         dropped=[f for i,f in enumerate(times) if i not in valid],
                         stabilization=stabilization)
    selected,patch = base,{}
    physical = _physical(base,subject,times,floor,gravity)
    limit = .002
    meta = dict(subject=subject,mode=mode,full=full,carve=carve,window=window,reference_start=start,reference=ref,
                height=height,width=base.width(height),tracking=tracking_info,capture_frames=list(clock.values()),
                train_frames=[times[i] for i in train],history=[],validation=None,
                status="baseline retained",needs_review=True,reason="insufficient tracking evidence",
                before=None,after=None,physics=dict(before=physical,after=physical,
                                                   floor=floor,gravity=gravity,max_accel=max_accel))
    sufficient = (len(test)>=3 and len(valid)>=len(times)*.75 and valid[0]==0
                  and valid[-1]==len(times)-1 and max(np.diff(valid))<=3)
    display_base = _at_capture(base,subject,clock,floor,gravity)
    if sufficient:
        frames = [times[i] for i in valid]

        def render(shot):
            return dict(zip(valid,silhouette.masks(studio,shot,subject,frames,height)))

        if rounds:
            h,history,checkpoints = _search(studio,subject,times,truth,train,height,mode,rounds,
                                             extras,floor,gravity,limit,max_accel,carve,clock)
            meta.update(scout_height=h,history=history,reason="no verified training gain")
        else:
            checkpoints = []
            meta.update(status="measured",reason="measurement only")
        original = render(display_base)
        before = _score(original,truth,times,valid,clock)
        meta.update(before=before,after=before)
        train_before = _score(original,truth,times,train,clock)
        # Select at measurement resolution on training samples only. Never search
        # again on the withheld scores, even when the last gate rejects the edit.
        for step,delta in reversed(checkpoints):
            shot = studio._candidate(delta)
            aligned = _at_capture(shot,subject,clock,floor,gravity)
            check = dict(zip(train,silhouette.masks(studio,aligned,subject,meta["train_frames"],height)))
            trained = _score(check,truth,times,train,clock)
            if not _passes(train_before,trained):
                continue
            held = [times[i] for i in test]
            check.update(zip(test,silhouette.masks(studio,aligned,subject,held,height)))
            prior = _score(original,truth,times,test,clock)
            proposed = _score(check,truth,times,test,clock)
            after = _score(check,truth,times,valid,clock)
            passed = (_passes(prior,proposed) and _passes(before,after)
                      and all(bool(m.any()) for m in check.values()))
            meta["validation"] = dict(round=step,frames=held,before=prior,proposed=proposed,
                                      passed=passed)
            if passed:
                selected,patch = shot,delta
                meta.update(status="review",reason="verified on withheld frames",after=after)
                meta["physics"]["after"] = _physical(shot,subject,times,floor,gravity)
            else:
                meta["reason"] = "withheld or full sequence check failed"
            break
    worst = (meta["after"] or {}).get("worst_frame")
    events = [r["frame"] for r in meta["physics"]["after"].get("rebounds",[])]
    focus = [first,last,worst,*events,*tracking_info["dropped"],times[len(times)//2],times[len(times)//3]]
    chosen = sorted(list(dict.fromkeys(f for f in focus if f is not None))[:4])
    display = display_base if selected is base else _at_capture(selected,subject,clock,floor,gravity)
    pic = _proof(studio,display_base,display,subject,times,start,obs,[n-first for n in chosen],height)
    meta.update(studio.info(),frames=chosen,patch=patch,candidate_revision=selected.revision,
                trials=sum(len(r["trials"]) for r in meta["history"]),
                ms=round((perf_counter()-t0)*1000,2))
    meta['diagnosis'] = _diagnose(meta)
    return meta,pic
