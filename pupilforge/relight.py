"""Search small changes to light power and exposure on an immutable Studio shot."""
from time import perf_counter

import numpy as np

from .stage import number
from .studio import _frames, _sheet


def _controls(shot, lights, targets):
    specs = shot.document.get("lights", {})
    fixed = {name: spec.get("power", 16.) for name, spec in specs.items()
             if not spec.get("keys") and spec.get("power", 16.) > 0}
    if lights is None:
        lights = list(fixed)[:3]
    if (not isinstance(lights, list) or len(lights) > 4
            or any(not isinstance(k, str) or k not in fixed for k in lights)
            or len(set(lights)) != len(lights)):
        raise ValueError("Select up to four distinct, unanimated lights with positive power")
    if targets is None:
        targets = []
    if not isinstance(targets, list) or len(targets) > 8:
        raise ValueError("Use at most eight RGB targets")
    for target in targets:
        if not isinstance(target, dict) or target.keys() != {"rect", "rgb"}:
            raise ValueError("Each target needs rect and rgb")
        for name, size in (("rect", 4), ("rgb", 3)):
            if not isinstance(target[name], list) or len(target[name]) != size:
                raise ValueError(f"Use {size} numbers for {name}")
            for x in target[name]:
                number(x, 0, 1, name)
        x, y, w, h = target["rect"]
        if not (x < x+w <= 1 and y < y+h <= 1):
            raise ValueError("Target rect must be a positive [x,y,w,h] inside the image")
    return lights, np.array([fixed[k] for k in lights]), targets


def _region(image, rect):
    h, w = image.shape[:2]
    x, y, dx, dy = rect
    return image[int(h*y):int(np.ceil(h*(y+dy))), int(w*x):int(np.ceil(w*(x+dx))), :3]


def _observe(studio, shot, frames, rects):
    # Fixed subpixel sequences keep noise correlated when a light changes.
    # The complete image stays in the bounded Studio cache for repeat queries.
    def grid(region, side):
        p = (np.arange(side)+.5)/side
        h, w = region.shape[:2]
        return region[(p*h).astype(int)[:,None], (p*w).astype(int), :3].reshape(-1,3)
    observations = []
    for n in frames:
        raw = studio._linear(shot, n, 96, 3, "beauty")
        observations.append(np.vstack([grid(raw, 16)] + [grid(_region(raw,r),8) for r in rects]))
    return np.stack(observations)


def _highlights(display):
    # The shoulder can flatten clouds or metal well before a channel clips.
    near = np.square(np.maximum(display - .85, 0.)/.15)
    return (display >= .995).mean(axis=(1,2,3)), near.mean(axis=(1,2,3))


def _loss(mean, clip, shoulder, rgb):
    # mean is [versions, times, regions, RGB]. With no colour directive
    # preserve deliberate low/high-key looks near a soft midtone band.
    if rgb.size:
        err = np.square(mean-rgb).mean(axis=(1,2,3))
    else:
        gray = mean @ np.array([.2126,.7152,.0722],"f")
        err = np.square(np.maximum(abs(gray-.46)-.06, 0)).mean(axis=(1,2))
    return err + .12*clip + (.09 if rgb.size else .6)*shoulder


def _evaluate(basis, options, rgb):
    # Work in bounded chunks independent of trial count. Approximate only the
    # display transform here. The final decision goes through the full sensor.
    results = []
    for begin in range(0,len(options),64):
        coeff = np.exp2(options[begin:begin+64]).astype("f")
        coeff[:,1:] = (coeff[:,1:]-1)*coeff[:,:1]
        levels = (coeff @ basis.reshape(len(basis),-1)).reshape(-1,*basis.shape[1:])
        x = .68*np.clip(levels,0.,1.e4)
        y = np.minimum((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),1.)
        pic = np.where(y<.0031308,12.92*y,1.055*np.power(y,1./2.4)-.055)
        clip, shoulder = _highlights(pic[:,:,:256])
        mean = pic[:,:,256:].reshape(len(pic),pic.shape[1],-1,64,3).mean(axis=3)
        results.append(_loss(mean, clip, shoulder, rgb))
    return np.concatenate(results)


def _verify(studio, shot, frames, rects, rgb):
    images = list(studio._sequence(shot, frames, 256, 8, cache=True))
    mean = np.array([[_region(im,r).mean(axis=(0,1))/255 for r in rects] for im in images])
    clip, shoulder = _highlights(np.stack(images).reshape(1,len(images),-1,3).astype("f")/255)
    score = _loss(mean[None], clip, shoulder, rgb)[0]
    return dict(loss=float(score), clipped=float(clip[0]), shoulder=float(shoulder[0]),
                mean_rgb=mean.round(5).tolist()), images


def optimize(studio, *, frames=None, lights=None, targets=None, count=256,
             rounds=3, revision=None):
    """Propose an explicit merge patch. Never apply it or write to disk."""
    start = perf_counter()
    studio._check(revision)
    shot = studio.active
    frames = _frames(frames, shot.frames, 3)
    lights, powers, targets = _controls(shot, lights, targets)
    number(count,16,1024,"count",True)
    number(rounds,1,6,"rounds",True)
    rects = [t["rect"] for t in targets] or [[.25,.25,.5,.5]]
    rgb = np.array([t["rgb"] for t in targets],"f")

    # Transport is linear in emitter flux before outlier suppression. Estimate
    # one difference per light, keeping materials and sampling dimensions fixed.
    base = _observe(studio, shot, frames, rects)
    terms = [base]
    for key in lights:
        dark = studio._candidate({"lights":{key:{"power":0.}}})
        terms.append(base-_observe(studio, dark, frames, rects))
    basis = np.stack(terms)
    initial = np.r_[shot.exposure, np.zeros(len(lights))]
    lo = np.r_[max(-8.,shot.exposure-3), np.full(len(lights),-2.)]
    hi = np.r_[min(8.,shot.exposure+3), np.minimum(2., np.log2(1.e12)-np.log2(powers))]
    rng = np.random.default_rng(7)
    best = initial
    history = []
    for step in range(rounds):
        radius = (hi-lo)*(.5/2**step)
        options = rng.uniform(np.maximum(lo,best-radius), np.minimum(hi,best+radius),
                              (count,len(initial)))
        options[0] = best
        if lights:
            options[1::4,1:] = best[1:]  # Keep some purely photographic changes.
            options[2::4,0] = best[0]
        score = _evaluate(basis, options, rgb)
        penalty = .00015*np.square(options-initial).sum(axis=1)
        i = int((score+penalty).argmin())
        best = options[i]
        history.append(dict(loss=float(score[i]), exposure=float(best[0]),
                            multipliers=np.exp2(best[1:]).tolist()))

    patch = {"exposure":float(best[0])} if best[0]!=initial[0] else {}
    changed = {k:{"power":min(1.e12,float(p*2**stops))}
               for k,p,stops in zip(lights,powers,best[1:]) if stops!=0}
    if changed:
        patch["lights"] = changed
    before, a = _verify(studio, shot, frames, rects, rgb)
    proposal = studio._candidate(patch) if patch else shot
    proposed, b = _verify(studio, proposal, frames, rects, rgb) if patch else (before,a)
    accepted = (proposed["loss"] + 1.e-5 < before["loss"]
                and proposed["clipped"] <= before["clipped"] + .01)
    if not accepted:
        patch, proposal, b = {}, shot, a
    sheet = _sheet([a,b])
    meta = dict(**studio.info(), candidate_revision=proposal.revision, patch=patch,
                status="review" if accepted else "baseline retained", needs_review=True,
                selected_lights=lights, targets=targets, frames=frames, count=count, rounds=rounds,
                history=history, trials=count*rounds, before=before, proposed=proposed,
                after=proposed if accepted else before, height=256, samples=8,
                rows=[shot.revision,proposal.revision], ms=round(1000*(perf_counter()-start),2))
    return meta, sheet
