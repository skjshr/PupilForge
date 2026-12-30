"""Scene-independent rendering and non-destructive look development."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import cv2 as cv
import numpy as np

from . import review, stage
from .stage import number
from .tracer import Tracer, source

# Keep scratch data bounded even if a caller changes the shot in every call.
_CACHE = 64 * 1024**2


def develop(raw, exposure, layer="beauty", samples=8):
    """Linear scene colour to an RGB8 monitor image. Diagnostics keep their ranges."""
    rgb = cv.cvtColor(raw,cv.COLOR_RGBA2RGB)
    if layer in ("normal","depth","id"):
        return np.clip(rgb*255+.5,0,255).astype("u1")
    if layer == "beauty":
        rgb *= 2.**exposure
        # Modest optical scatter from bright sources before the display shoulder.
        h,w = rgb.shape[:2]
        small = cv.resize(rgb,(max(1,w//6),max(1,h//6)),interpolation=cv.INTER_AREA)
        scatter = cv.GaussianBlur(np.minimum(small,16.),(0,0),1.2+max(h,w)*.001)
        cv.addWeighted(rgb,.984,cv.resize(scatter,(w,h)),.016,0,dst=rgb)
        # A smooth filmic roll-off. Preserve low-level differences in dark material.
        np.clip(rgb,0.,1.e4,out=rgb)
        rgb *= .68
        rgb = (rgb*(2.51*rgb+.03))/(rgb*(2.43*rgb+.59)+.14)
    rgb = np.clip(rgb,0.,1.)
    display = np.where(rgb<.0031308,rgb*12.92,1.055*np.power(rgb,1./2.4)-.055)
    out = (display*255+.5).astype("u1")
    if layer=="beauty" and samples<=64:
        # Avoid blurring across silhouettes. Leave high-sample finals unfiltered.
        from .denoise import filter_rgb
        out = filter_rgb(out,raw[:,:,3],samples)
    return out


def _frames(frames, count, maximum=6):
    if frames is None:
        return [1,(count+1)//2,count]
    if not isinstance(frames,list) or not 1<=len(frames)<=maximum:
        raise ValueError(f"Choose 1..{maximum} frames")
    return [number(n,1,count,"frame",True) for n in frames]


def _settings(height,samples):
    number(height,32,2160,"height",True)
    number(samples,1,1024,"samples",True)


def _sheet(rows):
    from .engine import contact
    return contact(rows)


class Studio:
    """A serial worker. Swap immutable scene snapshots between draws."""
    def __init__(self, scene, backend="auto", *, reference=None):
        document,root = stage.load(scene)
        self.tracer = Tracer(backend)
        self.backend = self.tracer.backend
        self.reference = None
        try:
            code = sha256(source()+self.backend.encode())
            for file in sorted(Path(__file__).parent.glob("*.py")):
                code.update(file.read_bytes().replace(b"\r\n",b"\n"))
            self.signature = code.digest()
            self.active = stage.Stage(self.tracer,document,self.signature,root=root)
            if reference is not None:
                from .reference import Reference
                self.reference = Reference(reference)
        except BaseException:
            self.tracer.close()
            raise
        self.cache = OrderedDict()
        self.cache_bytes = 0

    @property
    def revision(self):
        return self.active.revision

    def info(self):
        shot = self.active
        return dict(backend=self.backend,device=self.tracer.device,scene="studio",
                    revision=shot.revision,max_frame=shot.frames,aspect=list(shot.aspect),
                    instances=len(shot.document["objects"]),unique_shapes=len(shot.geometry.keys),
                    triangles=shot.geometry.triangles,lights=len(shot.document.get("lights",{})),
                    materials=len(shot.materials),cache_bytes=self.cache_bytes)

    def _check(self, revision):
        if revision is not None and revision != self.revision:
            raise ValueError("Scene changed. Inspect its revision and replay the edit.")

    def _candidate(self,patch):
        return stage.Stage(self.tracer,stage.merged(self.active.document,patch),self.signature,
                           previous=self.active)

    def edit(self,revision,*,patch=None,scene=None):
        """Validate a complete replacement or a JSON merge patch before committing it."""
        self._check(revision)
        if (scene is None)==(patch is None) or not isinstance(revision,str):
            raise ValueError("Provide the current revision and either a scene or a patch")
        shot = (self._candidate(patch) if scene is None else
                stage.Stage(self.tracer,scene,self.signature,previous=self.active))
        reused = shot.geometry is self.active.geometry
        self.active = shot
        self._conform_candidate = None
        return dict(**self.info(),geometry_reused=reused)

    def _linear(self,shot,n,height,samples,layer):
        key = (shot.radiance_key,n,height,samples,layer)
        if key not in self.cache:
            raw = shot.trace(self.tracer,n,height,samples,layer)
            if raw.nbytes > _CACHE:
                return raw
            while self.cache_bytes+raw.nbytes > _CACHE:
                self.cache_bytes -= self.cache.popitem(last=False)[1].nbytes
            self.cache[key] = raw
            self.cache_bytes += raw.nbytes
        self.cache.move_to_end(key)
        return self.cache[key]

    def _sequence(self,shot,frames,height,samples,layer="beauty",cache=False):
        # Only the caller submits device work. At most one CPU finish is pending.
        pending = None
        with ThreadPoolExecutor(max_workers=1,thread_name_prefix="develop") as pool:
            for n in frames:
                raw = (self._linear(shot,n,height,samples,layer) if cache else
                       shot.trace(self.tracer,n,height,samples,layer))
                if pending is not None:
                    yield pending.result()
                pending = pool.submit(develop,raw,shot.exposure,layer,samples)
            if pending is not None:
                yield pending.result()

    def preview(self,frames=None,height=360,samples=8,layer="beauty",revision=None,patch=None):
        start = perf_counter()
        self._check(revision)
        _settings(height,samples)
        if layer not in stage.PASSES:
            raise ValueError("Choose " + ", ".join(stage.PASSES))
        shot = self.active if patch is None else self._candidate(patch)
        frames = _frames(frames,shot.frames)
        if len(frames)*height*shot.width(height)>18_000_000:
            raise ValueError("Choose fewer frames or a smaller preview height")
        images = list(self._sequence(shot,frames,height,samples,layer,True))
        sheet = _sheet([images]) if len(images)>1 else images[0]
        meta = dict(**self.info(),frames=frames,height=height,samples=samples,layer=layer,
                    ms=round((perf_counter()-start)*1000,2))
        if patch is not None:
            meta.update(candidate_revision=shot.revision,triangles=shot.geometry.triangles,
                        unique_shapes=len(shot.geometry.keys))
        return meta,sheet

    def review(self,window=None,height=192,samples=2,revision=None):
        start = perf_counter()
        self._check(revision)
        _settings(height,samples)
        first,last = review.window_bounds(window,self.active.frames)
        seq = self._sequence(self.active,range(first,last+1),height,samples)
        meta,sheet = review.scan(seq,first=first)
        meta.update(self.info(),height=height,samples=samples,ms=round((perf_counter()-start)*1000,2))
        return meta,sheet

    def compare(self, patches, frames=None, height=288, samples=6, revision=None):
        """A/B visible edits at matched times, retaining the current scene."""
        start = perf_counter()
        self._check(revision)
        _settings(height,samples)
        frames = _frames(frames,self.active.frames,4)
        if height>720 or not isinstance(patches,list) or not 1<=len(patches)<=6:
            raise ValueError("Use 1..6 scene patches and a height up to 720")
        rows,results = [],[]
        for patch in [None,*patches]:
            shot = self.active if not rows else self._candidate(patch)
            if shot.aspect!=self.active.aspect or shot.frames!=self.active.frames:
                raise ValueError("Compare at fixed shot length and aspect")
            images = list(self._sequence(shot,frames,height,samples,cache=True))
            diffs = [round(float(cv.absdiff(a,b).mean()),3)
                     for a,b in zip(rows[0] if rows else images,images)]
            results.append(dict(revision=shot.revision,geometry_reused=shot.geometry is self.active.geometry,
                                rgb_change=diffs))
            rows.append(images)
            del shot
        return dict(**self.info(),frames=frames,rows=results,height=height,samples=samples,
                    ms=round((perf_counter()-start)*1000,2)),_sheet(rows)

    def export(self,directory,*,revision,height=720,samples=16,start_frame=1,frames=None):
        from .tasks import write_movie
        self._check(revision)
        _settings(height,samples)
        if not isinstance(revision,str) or height%2:
            raise ValueError("Export needs a reviewed revision and even height")
        first = number(start_frame,1,self.active.frames,"start frame",True)
        left = self.active.frames-first+1
        count = left if frames is None else number(frames,1,left,"frames",True)
        def stream(pipe):
            for image in self._sequence(self.active,range(first,first+count),height,samples):
                pipe.write(memoryview(image))
        return write_movie(directory,self.info(),{},count,self.active.width(height),height,
                           stream,samples,first)

    def close(self):
        from . import silhouette
        silhouette.clear(self)
        self.__dict__.pop('_tracked_reference',None)
        self._conform_candidate = None
        self.cache.clear()
        self.cache_bytes = 0
        if self.reference is not None:
            self.reference.close()
        self.active = None
        self.tracer.close()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()
