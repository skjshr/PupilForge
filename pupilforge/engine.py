"""Bounded render state shared by the CLI and the MCP worker."""
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from copy import copy
import hashlib
from pathlib import Path
from time import perf_counter

import cv2 as cv
import numpy as np

from . import (BOULEVARD_LOOK, CITY_FRAMES, CLEAR_CITY_MODES, MOTION_FRAMES, MOTION_HEIGHT, ROAD_PASSES,
               city_frames, optics, scene, rain, sensor, scene_mode)

HERE=Path(__file__).parent
DEFAULTS=dict(road=1.,film=1.,sparkle=1.,reflection=1.,ev=0.,density=1.)
CITY_DEFAULTS=dict(DEFAULTS,lens=1.)
BOULEVARD_DEFAULTS=dict(CITY_DEFAULTS,**dict.fromkeys(BOULEVARD_LOOK,1.))
cv.setNumThreads(2)


def controls(values,*,city=None,boulevard=False):
    # Standalone callers can supply scene controls. An engine knows its scene.
    if city is None and isinstance(values,dict):
        boulevard=any(k in values for k in BOULEVARD_LOOK)
    allowed=DEFAULTS if city is False else BOULEVARD_DEFAULTS if boulevard else CITY_DEFAULTS
    if not isinstance(values,dict) or values.keys()-allowed.keys():
        raise ValueError('Expected an object with controls: '+', '.join(allowed))
    v=dict(allowed if city or boulevard else DEFAULTS,**values)
    for name,value in v.items():
        low,high=(.92,1.23) if name=='lens' else (-2 if name=='ev' else 0,3)
        if name in BOULEVARD_LOOK:
            high=2
        if type(value) not in (float,int) or not low<=value<=high:
            raise ValueError('Invalid control: '+name)
    return v


def look_values(values):
    """Only non-default material overrides need forwarding to the renderer."""
    return {k:values[k] for k in BOULEVARD_LOOK if k in values and values[k]!=1.}


def look_args(values):
    """Pack the four shader multipliers in camera ABI order."""
    if not look_values(values):
        return {}
    return dict(look=tuple(values.get(k,1.) for k in BOULEVARD_LOOK))


def cached(table,key,size,make):
    if key not in table:
        while len(table)>=size:
            table.popitem(last=False)
        table[key]=make()
    table.move_to_end(key)
    return table[key]


def _overlap(pool,views,process):
    """Pull the next GPU view on the caller while one CPU result is pending."""
    pending=None
    for n,raw in views:
        if pending is not None:
            yield last,pending.result()
        pending=pool.submit(process,n,raw)
        last=n
        del raw
    if pending is not None:
        yield last,pending.result()


def contact(rows):
    sheet=np.vstack([np.hstack(row) for row in rows])
    scale=min(1,1800/sheet.shape[1],1920/sheet.shape[0])
    if scale<1:
        sheet=cv.resize(sheet,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA)
    return sheet


def motion_contact(takes):
    """Keep every tile at native size, including both halves of a comparison."""
    count=len(takes[0])
    rows=(count+3)//4
    cols=(count+rows-1)//rows
    h,w=takes[0][0].shape[:2]
    sheet=np.zeros((len(takes)*rows*h,cols*w,3),'u1')
    for i,panels in enumerate(takes):
        for j,frame in enumerate(panels):
            row,col=divmod(j,cols)
            y,x=(i*rows+row)*h,col*w
            sheet[y:y+h,x:x+w]=frame
    return sheet,dict(columns=cols,rows=rows,width=w,height=h)


class Engine:
    def __init__(self,backend='auto',plate=None,city=None):
        self.kernel=None
        self._closed=False
        self.reason=''
        if backend not in ('auto','cpu','hip','native'):
            raise ValueError('Unknown backend')
        plate,city=scene_mode(backend,plate,city)
        if backend not in ('cpu','native'):
            try:
                from .gpu import Kernel
                code=b'\n'.join((HERE/name).read_bytes() for name in ('camera.hip','search.hip'))
                self.kernel=Kernel(code)
            except (RuntimeError,ImportError,OSError,AttributeError,StopIteration) as exc:
                if backend=='hip':
                    raise RuntimeError(f'HIP unavailable: {exc}') from exc
                self.reason='HIP unavailable. Using CPU. Use --backend hip for diagnostics.'
                if city is not None:
                    from .native import configured
                    if configured():
                        backend='native'
                        self.reason='HIP unavailable. Using the configured native CPU library.'
        self.backend='hip' if self.kernel else backend if backend=='native' else 'cpu'
        self.scene="night-drive" if plate=="procedural" else "plate"
        if plate and plate!="procedural" and Path(plate).resolve()==(HERE/"ljubljana.mp4").resolve():
            self.scene="ljubljana"
        self.world=None
        if city is not None:
            if not self.kernel and backend!='native':
                raise ValueError('3D scenes need HIP or a matching native CPU library. Build with python -m pupilforge.native build --out PATH and set PUPILFORGE_NATIVE to that file.')
            from .metropolis import Motorway
            if city in ('boulevard','boulevard-wet'):
                self.world=Motorway(native=backend=='native',boulevard=True)
            else:
                self.world=Motorway(native=backend=='native')
            self.world.wet=city not in CLEAR_CITY_MODES
            self.scene='city-'+city
        self.source=None if self.world or plate=="procedural" else scene.plate(plate)
        self.max_frame=city_frames(city)
        self.intro_frames=self.max_frame-CITY_FRAMES if city else 0
        self.grid=rain.cells(city=self.world is not None)
        if self.world:
            beads=self.grid[1]
            beads[:,2:4]*=.74
            beads[::5,2:4]*=1.36
        self.inputs=OrderedDict()
        self.bases=OrderedDict()
        self.device_bases=OrderedDict()
        self.anchor=None
        self._full_proof=None
        self._motion_proof=None
        # Only this stock street program confines the pavement controls to
        # shading after visibility. A replacement shader can change that rule.
        self._use_road_cache=bool(self.backend=='hip' and self.intro_frames and
                                  hasattr(type(self.world.kernel),'road_preview'))
        domain=np.exp2(np.linspace(-14,6,33,dtype='f'))
        self.lut=optics.curve(np.stack(np.meshgrid(domain,domain,domain,indexing='ij'),axis=-1)).ravel()
        self.glass_modes={}
        if self.world:
            self.glass_modes=({'clear':'city-boulevard','wet':'city-boulevard-wet'}
                              if self.intro_frames else {'clear':'city-clear','wet':'city-wet'})
        self.default_glass='clear' if self.clear_city else 'wet'
        self._revisions,self._fixed_sources,_=self._read_revision()
        self._source_revisions=self._revisions
        self.revision=self._revisions[self.scene]

    def _read_revision(self):
        """Hash the same source snapshot that will be passed to the compiler."""
        digest=hashlib.sha256()
        fixed={}
        shaders={}
        for path in sorted([*HERE.glob('*.py'),*HERE.glob('*.hip')]):
            data=path.read_bytes().replace(b'\r\n',b'\n')
            digest.update(path.name.encode())
            digest.update(data)
            if path.suffix=='.hip':
                shaders[path.name]=data
            if path.name=='metropolis.hip':
                # Guard the visible entry declaration. Buffer layouts remain the caller's contract.
                args=data.partition(b'extern "C" __global__ void metropolis(')[2].partition(b'{')[0]
                fixed[path.name]=b''.join(args.split())
            else:
                fixed[path.name]=hashlib.sha256(data).digest()
        if self.source is not None:
            digest.update(str(self.source.shape).encode())
            digest.update(memoryview(self.source))
        digest.update(self.backend.encode())
        # Sign both glass settings from the loaded snapshot. An unrelated
        # edit on disk must not change the identity of resident geometry.
        revisions={}
        for name in self.glass_modes.values() or (self.scene,):
            variant=digest.copy()
            if self.world:
                variant.update(name.encode())
                variant.update(self.world.art_hash)
            revisions[name]=variant.hexdigest()[:16]
        return revisions,fixed,shaders

    def _clear_render_cache(self):
        self._full_proof=None
        self._motion_proof=None
        self.inputs.clear()
        self.bases.clear()
        self.device_bases.clear()

    def set_glass(self,glass,*,revision=None):
        """Switch between clear and wet on the same city, between draws.

        Keep the comparison image, meshes and programs. Even after a rain
        adjustment the wipers are geometry, so retrace the next view.
        """
        if self._closed or not self.glass_modes:
            raise RuntimeError('Glass switching requires an open city engine')
        if not isinstance(glass,str) or glass not in self.glass_modes:
            raise ValueError("Expected glass 'clear' or 'wet'")
        target=self.glass_modes[glass]
        if revision is not None and revision!=self._revisions[target]:
            raise ValueError('Revision changed. Preview again.')
        if self.scene==target:
            return False
        if self._use_road_cache:
            self.world.kernel.clear_road_previews()
        self._clear_render_cache()
        self.world.wet=glass=='wet'
        self.scene=target
        self.revision=self._revisions[target]
        return True

    def _with_models(self,revisions):
        edits=getattr(self.world,'model_edits',None)
        if not edits:
            return revisions
        signature=b''.join(name.encode()+edits[name] for name in sorted(edits))
        return {mode:hashlib.sha256(rev.encode()+signature).hexdigest()[:16]
                for mode,rev in revisions.items()}

    def replace_vehicle(self,name,builder):
        """Rebuild one traffic model in a resident city, between draws.

        Pass trusted Python code accepting a fresh Mesh. Preserve the axles
        and lamp locations. Return False for an identical packed model.
        """
        if self._closed or self.world is None:
            raise RuntimeError('Vehicle replacement requires an open city engine')
        return self._replace_model(self.world._replace_vehicle,name,builder)

    def replace_buildings(self,builder):
        """Replace the static city blocks between draws, retaining the sign atlas.

        Pass trusted Python code building the entire district in road coordinates
        on a fresh Mesh. Return False when geometry and billboard lights match.
        """
        if self._closed or self.world is None:
            raise RuntimeError('Building replacement requires an open city engine')
        return self._replace_model(self.world._replace_buildings,builder)

    def replace_steering(self,builder):
        """Replace the boulevard wheel, hand and sleeve between draws.

        A trusted builder(mesh, *, braced=False) must build matching relaxed
        and braced poses around the hub. Return False if both are unchanged.
        """
        if self._closed or self.world is None or not self.world.boulevard:
            raise RuntimeError('Steering replacement requires an open boulevard engine')
        return self._replace_model(self.world._replace_steering,builder)

    def _replace_model(self,replace,*args):
        invalidate=self.world.kernel.clear_road_previews if self._use_road_cache else None
        if not replace(*args,before_commit=invalidate):
            return False
        self._revisions=self._with_models(self._source_revisions)
        self.revision=self._revisions[self.scene]
        self._clear_render_cache()
        return True

    def reload_shader(self):
        """Apply a trusted, ABI-compatible metropolis.hip edit between draws.

        Return False if unchanged, True after a successful swap. Other source
        edits require restarting Python. Call only on the rendering thread.
        """
        if self._closed or self.backend!='hip' or self.world is None:
            raise RuntimeError('Shader reload requires an open HIP city engine')
        revisions,fixed,shaders=self._read_revision()
        revised=self._with_models(revisions)
        revision=revised[self.scene]
        if fixed!=self._fixed_sources:
            raise RuntimeError('Only the body of metropolis.hip may change. Restart Python for other code or ABI changes.')
        if revision==self.revision:
            return False

        from .gpu import Kernel
        # Reuse the resident geometry and textures without touching the active
        # kernel or its caches until a separate, small render has passed.
        probe=copy(self.world)
        probe.kernel=Kernel(shaders['camera.hip']+b'\n'+shaders['metropolis.hip'],b'metropolis')
        try:
            rgb,depth,_=probe.render(51,128,spp=1)
            if (rgb.shape!=(128,72,3) or depth.shape!=(128,72) or
                    not np.isfinite(rgb).all() or not np.isfinite(depth).all() or not np.any(rgb>0)):
                raise RuntimeError('Invalid city shader preview')
            if self._read_revision()[0]!=revisions:
                raise RuntimeError('Sources changed during shader reload. Retry with a stable checkout.')
            self.world.kernel.close()
        except BaseException:
            probe.kernel.close()
            raise
        self.world.kernel=probe.kernel
        self._use_road_cache=False
        self._source_revisions=revisions
        self._revisions=revised
        self.revision=revision
        self._clear_render_cache()
        return True

    def close(self):
        """Release large cached arrays and device programs between scenes."""
        self.anchor=None
        self._clear_render_cache()
        self.source=None
        if self.world is not None:
            self.world.kernel.close()
            self.world=None
        if self.kernel is not None:
            self.kernel.close()
            self.kernel=None
        self._closed=True

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()

    def info(self):
        return dict(backend=self.backend,device=self.world.kernel.device if self.world else self.kernel.device if self.kernel else 'CPU',
                    note=self.reason,scene=self.scene,
                    revision=self.revision,max_frame=self.max_frame)

    @property
    def clear_city(self):
        return self.scene.removeprefix('city-') in CLEAR_CITY_MODES

    def settings(self,values):
        return controls(values,city=self.scene.startswith('city-'),boulevard=bool(self.intro_frames))

    def _look_key(self,look):
        if not look:
            return ()
        if look.keys()-BOULEVARD_LOOK:
            raise ValueError('Unexpected material control')
        return look_args(self.settings(look)).get('look',())

    def inputs_for(self,n,h=640,road=1.,lens=1.,**look):
        if self._closed:
            raise RuntimeError('Engine is closed')
        motion=h==MOTION_HEIGHT and self.world is not None
        if type(n) is not int or n<1 or n>self.max_frame or (not motion and h not in (640,1280,1920)):
            raise ValueError('Invalid frame or height for this scene.')
        materials=self._look_key(look)
        def build():
            if self.world:
                rgb,z,cam=self.world.render(n,h,road=road,lens=lens,**look_args(look))
                rgb,lights=sensor.atmos(rgb,z,cam,wet=self.world.wet)
                return rgb,z,lights,cam
            rgb,z=scene.environment(n,h,self.source)
            cam=scene.lens(n,h)
            lights=optics.lighting(rgb,z)
            if self.source is not None:
                # A dashcam is mechanically fixed to the glass. Motion is in the plate.
                cam[3:15]=scene.lens(1,h)[3:15]
                lights[0]*=.12
                lights[1]*=.26
                lights[2,:,:,0]*=.25
                lights[2,:,:,1]*=.08
                cam[17]=.00165
            scene.sweep(rgb,z,cam)
            return rgb,z,lights,cam
        key=(n,road,lens,*materials) if self.world else n
        return cached(self.inputs,key,6,build) if h==640 else build()

    def hip_args(self,n,h,v,bake=False):
        inputs=self.inputs_for(n,h,v['road'],v.get('lens',1.),**look_values(v))
        return self._pack_glass(n,h,v,inputs,bake)

    def _pack_glass(self,n,h,v,inputs,bake=False):
        """Prepare host arrays only. Exports may do this off the HIP thread."""
        rgb,z,pool,cam=inputs
        # The windshield and search shaders expect 18 camera floats before the controls.
        p=np.r_[cam[:18],np.array([v['road'],v['film'],v['sparkle'],v['reflection'],
                              2 if bake else int(h==640),2**v['ev'],v['density']],'f'),self.lut]
        if self.world:
            # Negative values bypass the flat road effect. -2 additionally
            # enables droplets on the side window of the boulevard model.
            p[18]=-2. if len(cam)>18 and cam[18]<0 else -1.
            if not bake:
                p[22]=0
        if h>640:
            p[16]=32 if h==1280 else 64
        if self.world and p[18]==-2.:
            from .metropolis import ego, shot_time
            if len(cam)>=23:
                speed,travel=map(float,cam[20:22])
            else:
                distance,speed=ego(shot_time(n,True))
                travel=distance-ego(shot_time(1,True))[0]
            drops=rain.wind(self.grid,(n-1)/24,clock=float(cam[2]),speed=speed,travel=travel)
        else:
            drops=rain.wind(self.grid,(n-1)/24) if self.world else self.grid
        packed=cv.cvtColor(rgb,cv.COLOR_RGB2RGBA)
        cv.insertChannel(z,packed,3)
        return packed,p,*drops,pool

    def basis(self,n,road,lens=1.,**look):
        def make():
            if self.clear_city:
                rgb,_,lights,_=self.inputs_for(n,640,road,lens,**look)
                out=np.zeros((640,360,19),'f')
                out[:,:,:3]=rgb
                out[:,:,12:15]=lights[1]
                out[:,:,18]=1.
                return out
            if self.kernel or self.world:
                v=controls(dict(road=road,lens=lens,film=0,sparkle=0,reflection=0,**look))
                return self._run_glass(np.empty((640,360,19),'f'),*self.hip_args(n,640,v,True))
            return optics.cpu_basis(*self.inputs_for(n),self.grid[1],road)
        return cached(self.bases,(n,road,lens,*self._look_key(look)),3,make)

    def hip_linear(self,n,h,v):
        return self._trace_glass(h,self.hip_args(n,h,v))

    def _run_glass(self,out,*args):
        # CPU search consumes a host basis. Keep self.kernel reserved
        # for HIP so search never sends a native buffer to the GPU.
        if self.kernel is not None:
            return self.kernel.run(out,*args)
        return self.world.kernel.glass(out,*args)

    def _trace_glass(self,h,args):
        # Only the fast display and basis paths read the two auxiliary
        # layers. Keep them on the host when developing linear RGB here.
        lights=args[-1]
        irradiance=lights if args[1][22]>0 else lights[0]
        linear=self._run_glass(np.empty((h,h*9//16,3),'f'),*args[:-1],irradiance)
        if not np.isfinite(linear).all():
            raise ValueError('Nonfinite radiance')
        return linear,lights

    def render(self,n,values,h=640):
        v=self.settings(values)
        if self.clear_city:
            rgb,z,lights,cam=self.inputs_for(n,h,v['road'],v['lens'],**look_values(v))
            return sensor.develop(rgb,lights,n,v)
        if self.kernel or self.world:
            linear,lights=self.hip_linear(n,h,v)
            if self.world:
                return sensor.develop(linear,lights,n,v)
            if h==640:
                return np.clip(linear*255+.5,0,255).astype('uint8')
            y,x=np.ogrid[:h,:linear.shape[1]]
            radius=((x-linear.shape[1]*.5)**2+(y-h*.5)**2)*4/(linear.shape[1]**2+h**2)
            vig=(1-.123*radius).astype('f')
            out=optics.display(linear,*lights[1:],vig[:,:,None],v['ev'],v['density'])
            return cv.remap(out,(x-.035*radius*(x-linear.shape[1]*.5)).astype('f'),
                            (y-.035*radius*(y-h*.5)).astype('f'),cv.INTER_LINEAR)
        b=self.basis(n,v['road']) if h==640 else optics.cpu_basis(
            *self.inputs_for(n,h),self.grid[1],v['road'])
        if not np.isfinite(b).all():
            raise ValueError('Nonfinite radiance')
        return optics.resolve(b,v)

    def _preview_batch(self,frames,h,v,finish,road_pass=None):
        wet=self.world.wet
        options=look_args(v)
        if road_pass is not None:
            options['road_pass']=road_pass

        def prepare(n,raw):
            rgb,z,cam=raw
            rgb,lights=sensor.atmos(rgb,z,cam,wet=wet)
            if wet:
                return self._pack_glass(n,h,v,(rgb,z,lights,cam))
            return finish(n,rgb,lights)

        # Both GPU stages run on the caller. The same CPU worker handles
        # atmosphere and development in order, even for repeated frame IDs.
        street=((n,self.world.render(n,h,road=v['road'],lens=v['lens'],**options)) for n in frames)
        with ThreadPoolExecutor(max_workers=1,thread_name_prefix='sensor') as pool:
            prepared=_overlap(pool,street,prepare)
            if not wet:
                return [image for _,image in prepared]
            glass=((n,self._trace_glass(h,args)) for n,args in prepared)
            developed=_overlap(pool,glass,lambda n,raw:finish(n,*raw))
            return [image for _,image in developed]

    def _prepare_proofs(self,keep,v,height):
        # Stage the next sheet separately. A failed trace or sensor pass
        # should leave the previous poses available for another try.
        motion=height==MOTION_HEIGHT
        pose=(self.revision,v['road'],v['lens'],*self._look_key(look_values(v)))
        if not self.clear_city:
            pose+=(v['film'],v['sparkle'],v['reflection'])
        old=(self._motion_proof if motion else self._full_proof) or {}
        proofs={n:old[n] for n in keep if n in old and old[n][0]==pose}
        missing=[n for n in keep if n not in proofs]
        if self.backend=='hip' and (self.clear_city or motion) and len(missing)>1:
            def finish(n,rgb,lights):
                if not self.clear_city:
                    lights=(None,lights[1].copy(),None)
                return self._develop_proof(n,v,pose,rgb,lights)

            proofs.update(zip(missing,self._preview_batch(missing,height,v,finish)))
        return pose,proofs

    @staticmethod
    def _develop_proof(n,v,pose,rgb,lights):
        return pose,rgb,lights,(v['ev'],v['density']),sensor.develop(rgb,lights,n,v)

    def _proof(self,n,v,crop,pose,proofs,height):
        grade=(v['ev'],v['density'])
        proof=proofs.get(n)
        if proof is None:
            if self.clear_city:
                rgb,_,lights,_=self.inputs_for(n,height,v['road'],v['lens'],**look_values(v))
            else:
                # Avoid pinning the rain kernel's auxiliary layers.
                rgb,pool=self.hip_linear(n,height,v)
                lights=(None,pool[1].copy(),None)
                del pool
        else:
            _,rgb,lights,last_grade,image=proof
            if last_grade==grade:
                if not crop:
                    return image
                x,y,w,h=crop
                return image[y:y+h,x:x+w].copy()
            if crop:
                # Keep the full image available for the previous grade.
                return sensor.develop_crop(rgb,lights,n,v,crop)
        proofs[n]=self._develop_proof(n,v,pose,rgb,lights)
        image=proofs[n][-1]
        if crop:
            x,y,w,h=crop
            return image[y:y+h,x:x+w].copy()
        return image

    def _check_road_pass(self,road_pass,clay,clear):
        if self.world is None or not clear:
            raise ValueError('Road passes require a 3D city with clear glass')
        if clay is not False:
            raise ValueError('Choose either clay or a road pass')
        if not isinstance(road_pass,str) or road_pass not in ROAD_PASSES:
            raise ValueError('Expected road_pass to be one of: '+', '.join(ROAD_PASSES))

    def _road_image(self,n,height,opt,road_pass):
        # Inspector layers use the same camera and sensor as the lit scene.
        # Keep them out of both the lighting cache and the full proof cache.
        raw=self.world.render(n,height,road=opt['road'],lens=opt['lens'],road_pass=road_pass,**look_args(opt))
        rgb,lights=sensor.atmos(*raw,wet=False)
        return sensor.develop(rgb,lights,n,opt)

    def _preview_frames(self,frames=None,quality='fast',crop=None):
        motion=quality=='motion'
        if quality not in ('fast','full','motion'):
            raise ValueError('Invalid preview quality')
        if motion and (self.world is None or crop is not None):
            raise ValueError('Motion requires a 3D city preview without a crop')
        if frames is None:
            if motion:
                return np.rint(np.linspace(1,self.max_frame,MOTION_FRAMES)).astype(int).tolist()
            # Sample the opening, then keep the same two moments in traffic.
            return [24 if self.intro_frames else 12,51+self.intro_frames,134+self.intro_frames] if self.world else [1,12,21]
        limit=MOTION_FRAMES if motion else 6
        if not isinstance(frames,list) or not 1<=len(frames)<=limit:
            raise ValueError(f'Choose 1 to {limit} frames')
        if any(type(n) is not int or not 1<=n<=self.max_frame for n in frames):
            raise ValueError('Invalid frame for this scene.')
        return frames

    def preview(self,frames=None,values=None,quality='fast',hold=False,compare=False,crop=None,clay=False,
                road_pass=None):
        start=perf_counter()
        frames=self._preview_frames(frames,quality,crop)
        args=(frames,values,quality,hold,compare,crop,clay,road_pass,start)
        # A longer sequence would evict its own first frame on every pass.
        # Writes stay on the render thread, even with parallel sensor work.
        if (self._use_road_cache and self.clear_city and not clay and
                quality!='motion' and len(set(frames))<=3):
            with self.world.kernel.road_preview():
                return self._preview(*args)
        return self._preview(*args)

    def _preview(self,frames,values,quality,hold,compare,crop,clay,road_pass,start):
        if any(type(flag) is not bool for flag in (hold,compare,clay)):
            raise ValueError('Invalid preview options')
        if clay and self.world is None:
            raise ValueError('Clay preview requires a 3D city scene')
        if road_pass is not None:
            self._check_road_pass(road_pass,clay,self.clear_city)
        if crop is not None:
            if not isinstance(crop,list) or len(crop)!=4 or any(type(v)!=int for v in crop):
                raise ValueError('Expected [x,y,width,height]')
            x,y,w,h=crop
            if min(x,y)<0 or min(w,h)<1 or x+w>1080 or y+h>1920:
                raise ValueError('Crop must fit 1080x1920')
            quality='full'
        opt=self.settings({} if values is None else values)
        layout=(tuple(frames),quality,tuple(crop) if crop else None)
        if compare and (not self.anchor or self.anchor[0]!=layout):
            raise ValueError('Hold a preview with matching frames and crop first')
        height={'fast':640,'full':1920,'motion':MOTION_HEIGHT}[quality]
        panels=[]
        keep=[]
        if quality in ('full','motion') and self.scene.startswith('city-') and not clay and road_pass is None:
            # Retain only the last sheet at each size. Twelve motion poses
            # total 17.8 MiB, less than half of one full-resolution pose.
            limit=MOTION_FRAMES if quality=='motion' else 3
            keep=list(dict.fromkeys(frames))[:limit]
            pose,proofs=self._prepare_proofs(keep,opt,height)
        if quality=='motion' and self.backend=='hip' and road_pass is not None and len(frames)>1:
            def finish(n,rgb,lights):
                return sensor.develop(rgb,lights,n,opt)

            panels=self._preview_batch(frames,height,opt,finish,road_pass)
        else:
            for n in frames:
                if clay:
                    im=self.world.clay_image(n,height,lens=opt['lens'])
                elif road_pass is not None:
                    im=self._road_image(n,height,opt,road_pass)
                elif n in keep:
                    panels.append(self._proof(n,opt,crop,pose,proofs,height))
                    continue
                else:
                    im=self.render(n,opt,height)
                panels.append(im[y:y+h,x:x+w].copy() if crop else im)
        rows=[panels]
        info=dict(**self.info(),frames=frames,values=opt,quality=quality)
        if self.world is not None:
            info['clay']=clay
            if road_pass is not None:
                info['road_pass']=road_pass
        if compare:
            info['baseline']=self.anchor[2].copy()
            if self.world is not None:
                info['baseline_clay']=self.anchor[3]
                info['baseline_revision']=self.anchor[4]
                info['baseline_scene']=self.anchor[5]
                if self.anchor[6] is not None or road_pass is not None:
                    info['baseline_road_pass']=self.anchor[6]
            rows.insert(0,self.anchor[1])
        if quality=='motion':
            proof,info['grid']=motion_contact(rows)
            if keep:
                self._motion_proof=proofs
        else:
            proof=contact(rows)
            if keep:
                self._full_proof=proofs
        if hold:
            self.anchor=(layout,panels,opt.copy(),clay,self.revision,self.scene,road_pass)
        info['ms']=round((perf_counter()-start)*1000,2)
        return info,proof
