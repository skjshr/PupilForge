"""Reference-guided edits. Only scene parameters and the proof leave the worker."""
from time import perf_counter

import cv2 as cv
import numpy as np

from . import likeness, stage
from .studio import _frames, _sheet


def _sample(studio, shot, times, height, spp, aligned):
    refs = [studio.reference.frame(n,shot.width(height),height) for n in times]
    images = list(studio._sequence(shot,times,height,spp,cache=True))
    reports, maps = [], []
    for n, image, ref in zip(times, images, refs):
        scores, heat = likeness.measure(image,ref,aligned=aligned)
        # A bright reference with a different layout can reward clipped whites.
        # Record lost headroom independently of the similarity metric.
        def limits(im):
            gray = cv.cvtColor(im,cv.COLOR_RGB2GRAY)
            return (float((gray>=250).mean()),float((gray<=2).mean()),
                    float((im>=242).mean()))
        white,black,shoulder = limits(image)
        rw,rb,rs = limits(ref)
        penalty = (.95*max(0.,white-rw-.003)
                   + .28*max(0.,shoulder-rs-.015)
                   + .17*max(0.,black-rb-.025))
        reports.append(dict(frame=n,clipped_white=white,crushed_black=black,
                            shoulder=shoulder,penalty=penalty,**scores))
        maps.append(heat)
    loss = sum(r["loss"]+r["penalty"] for r in reports)/len(reports)
    motion = None
    if len(times)>1 and studio.reference.info()["kind"]=="video":
        motion = likeness.motion(images, refs)
        loss = .85*loss + .15*motion
    worst = max(reports,key=lambda r:r["loss"])
    scores = dict(loss=loss, motion=motion, frames=reports, worst_frame=worst["frame"])
    return scores, images, refs, maps


def _diagnose(studio,shot,sample):
    """Associate the residual with visible objects, including a sky miss."""
    stats,images,refs,maps = sample
    i = max(range(len(images)),key=lambda i:stats["frames"][i]["loss"])
    report = stats["frames"][i]
    h,w = maps[i].shape
    ids = studio._linear(shot,report["frame"],h,1,"id")[:,:,3].astype("i4")
    counts = np.bincount(ids.ravel(),weights=maps[i].ravel())
    names = list(shot.document["objects"])
    ranked = []
    for j in np.argsort(-counts)[:5]:
        if counts[j] <= 0:
            break
        name = names[j-1] if j else None
        ranked.append(dict(object=name,material=shot.document["objects"][name]["material"]
                           if name else None,share=float(counts[j]/counts.sum())))
    x,y,dx,dy = report["worst_region"]
    crop = ids[int(y*h):round((y+dy)*h), int(x*w):round((x+dx)*w)]
    index = np.bincount(crop.ravel()).argmax()
    return dict(frame=report["frame"], region=report["worst_region"], contributors=ranked,
                dominant_object=names[index-1] if index else None),ids,i


def _color(v):
    return [float(x) for x in np.clip(v,0,1)]


def _changes(shot, sample, diagnosis, materials, step, aligned):
    """Small physically editable alternatives. Never sample a photo as a render layer."""
    _, images, refs, _ = sample
    details,ids,i = diagnosis
    scene = shot.document
    # Match broad midtone tendencies without assuming corresponding pixels.
    def mean(frames):
        return np.mean([cv.mean(img)[:3] for img in frames],axis=0)
    ratio = (mean(refs)+8.)/(mean(images)+8.)
    shift = float(np.clip(1.9*np.log2(ratio.mean()),-1.75,1.75))
    step_size = .85*(.7**step)
    for value in (shift,-step_size,step_size):
        yield "exposure", {"exposure":float(np.clip(shot.exposure+value,-8,8))}
    lights = {n:L for n,L in scene.get("lights",{}).items()
              if not L.get("keys") and L.get("power",16)>0}
    if lights:
        balance = np.clip((ratio/ratio.mean())**1.5,.72,1.35)
        yield "light colour", {"lights":{n:{"color":_color(L.get("color",[1,.8,.6])*balance)}
                                         for n,L in lights.items()}}
        for n in list(lights)[:3]:
            power = lights[n].get("power",16.)
            for sign in (-1,1):
                yield "light "+n, {"lights":{n:{"power":min(1.e12,power*2**(step_size*sign))}}}
    if step==0 or (not lights and step<3):
        env = scene.get("environment",{})
        gain = np.clip(ratio**1.7,.65,1.5)
        yield "sky radiance", {"environment":{k:np.minimum(1.e4,env.get(k,default)*gain).tolist()
            for k,default in (("horizon",[.35,.42,.5]),("zenith",[.09,.15,.26]),("ground",[.04,.03,.02]))}}
    names = list(dict.fromkeys(c["material"] for c in details["contributors"] if c["material"]))
    if materials is not None:
        names = [n for n in names if n in materials]+[n for n in materials if n not in names]
    for name in names[:2]:
        spec = scene["materials"].get(name)
        if spec is None:
            continue
        rough = spec.get("roughness",.5)
        for sign in (-1,1):
            value = float(np.clip(rough+sign*.27*step_size,.02,1))
            yield "roughness "+name, {"materials":{name:{"roughness":value}}}
        if spec.get("pattern","solid")!="solid" or "texture" in spec:
            for sign in (-1,1):
                value = float(np.clip(spec.get("bump",0)+sign*.32*step_size,0,1))
                yield "relief "+name, {"materials":{name:{"bump":value}}}
        if aligned:
            slots = [j+1 for j,o in enumerate(scene["objects"].values()) if o["material"]==name]
            mask = np.isin(ids,slots).astype("u1")
            if mask.sum()>=25:
                rgb = np.array(cv.mean(refs[i],mask)[:3])
                current = np.array(cv.mean(images[i],mask)[:3])
                gain = np.clip(((rgb+10.)/(current+10.))**1.6,.62,1.6)
                color = _color(spec.get("color",[.5]*3)*gain)
                yield "albedo "+name, {"materials":{name:{"color":color}}}


def _times(frames, count):
    if frames is None:
        frames = sorted({1,count,(count+1)//2}) if count>=5 else sorted({1,count})
    times = sorted(set(_frames(frames,count,3)))
    # Reserve the frames furthest from the training sample times. These are
    # evaluated only once after selection, never fed into the search.
    rest = set(range(1,count+1)).difference(times)
    holdout = []
    while rest and len(holdout)<2:
        n = max(sorted(rest),key=lambda n:min(abs(n-t) for t in times+holdout))
        holdout.append(n)
        rest.remove(n)
    return times,sorted(holdout)


def _rejection(base, candidate, *, independent=False):
    tolerance = .0001
    if independent:
        if candidate["loss"] > base["loss"]+tolerance:
            return "held-out loss"
    elif candidate["loss"] >= base["loss"]-tolerance:
        return "no verified gain"
    if any(c["loss"] > b["loss"]*1.12+.002
           for b,c in zip(base["frames"],candidate["frames"])):
        return "frame regression"
    if base["motion"] is not None and candidate["motion"]>base["motion"]*1.1+.003:
        return "motion regression"
    for b,c in zip(base["frames"],candidate["frames"]):
        if c["clipped_white"]>max(.018,b["clipped_white"]+.008):
            return "clipped highlights"
        if c["detail"]>b["detail"]*1.4+.025:
            return "detail regression"
    return None


def match(studio, *, frames=None, aligned=False, rounds=3, revision=None,
          materials=None, patches=None):
    """Search with short previews, re-trace and compare the winner at unseen times."""
    start = perf_counter()
    studio._check(revision)
    base = studio.active
    if studio.reference is None:
        raise ValueError("Start the worker with a host reference")
    if type(aligned) is not bool:
        raise ValueError("aligned must be boolean")
    stage.number(rounds,0,8,"rounds",True)
    if materials is not None and (not isinstance(materials,list) or len(materials)>12 or
            any(not isinstance(n,str) or n not in base.document["materials"] for n in materials)):
        raise ValueError("Choose material names from describe")
    if patches is not None and (not isinstance(patches,list) or not 1<=len(patches)<=6 or
                                not rounds or any(not isinstance(p,dict) for p in patches)):
        raise ValueError("Choose 1..6 candidate patches and at least one round")
    ref = studio.reference.info()
    times, holdout = _times(frames, min(base.frames,ref["frames"] or base.frames))
    def measure(shot, times, scout=False):
        return _sample(studio,shot,times,112 if scout else 288,4 if scout else 12,aligned)

    shot, patch = base, {}
    history, checkpoints = [], []
    if rounds:
        current = measure(base,times,True)
        starting = current[0]
    for r in range(rounds):
        diagnose = _diagnose(studio,shot,current)
        best, selection, selected = current, patch, None
        choices = _changes(shot,current,diagnose,materials,r,aligned)
        changes = [("agent "+str(j+1),p) for j,p in enumerate(patches or ())] if r==0 else []
        if aligned:
            from .registration import proposals
            registration = proposals(shot,times,current[1],current[2])
            changes.extend((label,stage.merged(patch,delta)) for label,delta in registration)
        changes.extend((label,stage.merged(patch,delta)) for label,delta in choices)
        seen = {shot.revision}
        for label, alternative in changes:
            test = studio._candidate(alternative)
            if test.frames!=base.frames or test.aspect!=base.aspect:
                raise ValueError("Match requires a fixed aspect and shot length")
            if test.revision in seen:
                continue
            seen.add(test.revision)
            sample = measure(test,times,True)
            if any(c["clipped_white"]>max(.015,b["clipped_white"]+.006)
                   for b,c in zip(starting["frames"],sample[0]["frames"])):
                continue
            if sample[0]["loss"] < best[0]["loss"]-.0001:
                best,selection,selected = sample,alternative,label
        history.append(dict(round=r+1, trials=len(seen)-1, selected=selected,
                            loss_before=current[0]["loss"],loss_after=best[0]["loss"]))
        if not selected:
            break
        patch,current = selection,best
        checkpoints.append(patch)
        shot = studio._candidate(patch)
    original = measure(base,times)
    # A low-resolution win can disappear at higher resolution. Recheck
    # earlier accepted steps in reverse order before querying held-out times.
    winner, reason, verification = original, "no scout gain", []
    for index in reversed(range(len(checkpoints))):
        patch = checkpoints[index]
        shot = studio._candidate(patch)
        winner = measure(shot,times)
        reason = _rejection(original[0],winner[0])
        verification.append(dict(round=index+1,loss=winner[0]["loss"],reason=reason))
        if reason is None:
            break
    validation = None
    if holdout and patch and reason is None:
        left = measure(base,holdout)[0]
        right = measure(shot,holdout)[0]
        reason = _rejection(left,right,independent=True)
        validation = dict(times=holdout, before=left, proposed=right, passed=reason is None)
    if reason:
        shot,patch = base,{}
    final = original if reason else winner
    diagnosis,_,_ = _diagnose(studio,shot,final)
    weakest = next(f for f in final[0]["frames"] if f["frame"]==diagnosis["frame"])
    contributors = {"tone":.30,"color":.22,"detail":.20,"contrast":.12,"highlights":.16}
    if aligned:
        contributors = {k:v*.73 for k,v in contributors.items()}
        contributors["structure"] = .27
    diagnosis["largest_term"] = max(contributors,key=lambda k:contributors[k]*weakest[k])
    residuals = []
    for image,heat in zip(final[1],final[3]):
        # Fixed scale across comparisons. Equal pixels keep the rendered image.
        alpha = np.clip((heat-.02)*2.5,0.,.84)[:,:,None]
        residuals.append((image*(1.-alpha)+np.array([255,48,4])*alpha).astype("u1"))
    meta = dict(**studio.info(),frames=times,reference=ref,aligned=aligned,history=history,
                reference_upscaled=(ref["width"]<shot.width(288) or ref["height"]<288),
                trials=sum(h["trials"] for h in history),validation=validation,verification=verification,
                height=288,samples=12,before=original[0],proposed=winner[0],after=final[0],
                diagnosis=diagnosis,patch=patch,candidate_revision=shot.revision,
                needs_review=True,status="measured" if not rounds else
                ("baseline retained" if reason else "review"),
                reason=reason if rounds else None,
                rows=["reference","original","retained","residual"],
                ms=round(1000*(perf_counter()-start),2))
    return meta, _sheet([original[2], original[1], final[1], residuals])
