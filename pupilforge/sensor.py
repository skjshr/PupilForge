"""Sensor response shared by the unoccluded and through-glass city views."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from os import cpu_count
import cv2 as cv
import numpy as np
from .optics import blur


class _Preview(tuple):
    """Keep linear lens layers only while the engine retains this small pose."""
    layers=None


def _focus(rgb,scratch,mask,sx,sy,amount):
    # Only rows touched by this depth slice need filtering. Keep the full
    # vertical kernel support around them, even at the edge of the frame.
    mask=mask.view(np.uint8)
    _,top,_,height=cv.boundingRect(mask)
    if not height:
        return
    pad=int(5*sy)+1
    rows=slice(max(0,top-pad),top+height+pad)
    smooth=scratch[rows]
    cv.GaussianBlur(rgb[rows],(0,0),sx,sigmaY=sy,dst=smooth)
    cv.addWeighted(rgb[rows],1.-amount,smooth,amount,0,dst=smooth)
    cv.copyTo(smooth,mask[rows],rgb[rows])


@lru_cache(maxsize=3)
def scatter_kernel(h):
    """An oblique flare through fine wiping marks, evaluated at 1/5 size."""
    r=max(9,round(h*.019))
    y,x=np.mgrid[-r:r+1,-r:r+1].astype('f')
    along=.53*x+.848*y
    across=.848*x-.53*y
    core=np.exp(-np.square(across/.91))
    pair=np.exp(-np.square((np.abs(across)-1.93)/.80))
    dust=(core+.173*pair)*np.square(1-np.minimum(1,np.abs(along)/r))
    return dust/dust.sum()


def _wipe_glare(source,depth,cam):
    """Scatter distant light across the fine arcs left by the two blades."""
    h,w=source.shape[:2]
    scale=depth.shape[0]/h
    # Project the two real pivots and the ruled windscreen surface. A radial
    # scratch response that follows a pivot will leave the view on a head turn.
    eye=cam[3:6]
    right,up,look=cam[6:15].reshape(3,3)
    f=cam[15]/scale
    y,x=np.ogrid[:h,:w]
    x=x.astype('f')+.5-w/2
    y=y.astype('f')+.5-h/2
    normal=np.float32([0,.847,.531])
    base=np.float32([0,1.116283,.734929])
    denom=look@normal+(right@normal/f)*x-(up@normal/f)*y
    d=((base-eye)@normal)/np.maximum(denom,.15)
    u=eye[0]+d*(look[0]+(right[0]/f)*x-(up[0]/f)*y)
    v=(eye[2]-base[2]+d*(look[2]+(right[2]/f)*x-(up[2]/f)*y))/.847
    # The intersection parameter d measures axial distance. Depth contains
    # metres along normalized rays, including at oblique viewing angles.
    pane_range=d*np.sqrt(1+(x/f)**2+(y/f)**2)
    behind=cv.resize(depth,(w,h),interpolation=cv.INTER_NEAREST)>pane_range+.025
    gate=np.clip((.91-.1*v-np.abs(u))*34,0,1)*np.clip(v*37,0,1)
    gate*=np.clip((1.245-v)*26,0,1)*behind
    # Integrate a narrow fan perpendicular to each set of circumferential
    # marks. Scale sampling density with screen height, not output pixels.
    incoming=cv.GaussianBlur(source,(0,0),max(.58,h*.0027))
    incoming*=gate[:,:,None]
    total=np.zeros_like(source)
    gx=x+(w-1)*.5
    gy=y+(h-1)*.5
    for pivot in (.55,-.08):
        foot=base-eye
        foot[0]+=pivot
        dx=gx-((w-1)*.5+f*(foot@right)/max(.1,foot@look))
        dy=gy-((h-1)*.5-f*(foot@up)/max(.1,foot@look))
        radius=np.sqrt(np.square(u-pivot)+np.square(v))
        cover=gate*np.clip((radius-.126)*15,0,1)*np.clip((.961-radius)*16,0,1)
        cover*=np.clip((pivot-u+.055)*21,0,1)
        if not cover.any():
            continue
        radius*=325.
        cover*=.89+.18*np.sin(radius)+.22*np.cos(radius*.36)
        strength=.0047*h/np.sqrt(dx*dx+dy*dy+.01)
        dx=dx*strength
        dy=dy*strength
        # Widen the footprint in stages. Offsetting the raw source by
        # a large stride makes a chain of false copies of each streetlamp.
        layer=incoming
        for step in (1.,2.,4.,8.):
            a=cv.remap(layer,gx+step*dx,gy+step*dy,cv.INTER_LINEAR)
            b=cv.remap(layer,gx-step*dx,gy-step*dy,cv.INTER_LINEAR)
            cv.add(a,b,dst=a)
            layer=cv.addWeighted(layer,.56,a,.22,0)
        total+=layer*cover[:,:,None]
    return total


def _flare(radiance,depth,cam):
    h,w=radiance.shape[:2]
    # Narrow LED streaks and a weak, inverted internal reflection. Retain
    # vertical resolution when reducing the long horizontal filter.
    streak=cv.resize(radiance,(w//6,h),interpolation=cv.INTER_AREA)
    streak=cv.GaussianBlur(streak,(0,0),h*.017/6,sigmaY=max(.55,h*.00079))
    oblique=cv.resize(radiance,(w//5,h//5),interpolation=cv.INTER_AREA)
    if len(cam)>18 and cam[18]<0:
        oblique=_wipe_glare(oblique,depth,cam)
    else:
        cv.filter2D(oblique,-1,scatter_kernel(h),dst=oblique,borderType=cv.BORDER_CONSTANT)
    ghost=cv.resize(radiance,(w//8,h//8),interpolation=cv.INTER_AREA)
    ghost=cv.GaussianBlur(ghost,(0,0),h*.00158)
    ghost=cv.warpAffine(ghost,np.float32([[-.72,0,.86*ghost.shape[1]],[0,-.72,.86*ghost.shape[0]]]),ghost.shape[1::-1])
    cv.multiply(ghost,(.00072,.00258,.00199),dst=ghost)
    return streak,oblique,ghost


def _scatter(radiance,depth,cam):
    h,w=radiance.shape[:2]
    # Compute the three scales independently, then sum in the original order.
    # Reuse the broadest halo as scratch for each upsampled flare.
    with ThreadPoolExecutor(max_workers=2) as pool:
        flare=pool.submit(_flare,radiance,depth,cam)
        middle=pool.submit(blur,radiance,h*.007)
        bleed=blur(radiance,h*.00165)
        cv.addWeighted(bleed,.18,middle.result(),.103,0,dst=bleed)
        del middle
        scratch=blur(radiance,h*.040)
        cv.addWeighted(bleed,1.,scratch,.096,0,dst=bleed)
        streak,oblique,ghost=flare.result()
    cv.resize(streak,(w,h),dst=scratch)
    cv.addWeighted(bleed,1.,scratch,.010,0,dst=bleed)
    cv.resize(oblique,(w,h),dst=scratch)
    cv.addWeighted(bleed,1.,scratch,.033 if len(cam)>18 and cam[18]<0 else .036,0,dst=bleed)
    cv.resize(ghost,(w,h),dst=scratch)
    cv.add(bleed,scratch,dst=bleed)
    return bleed


def atmos(rgb,z,cam,wet=True):
    h,w=z.shape
    yy,xx=np.ogrid[:h,:w]
    # Distance normal to the deck. Restrict footprint filtering to the asphalt.
    x=(xx.astype('f')-w/2)/cam[15]
    y=(h/2-yy.astype('f'))/cam[15]
    elev=(cam[14]+cam[11]*y+cam[8]*x)/np.sqrt(1+x*x+y*y)
    road=(np.abs(z*elev+cam[5])<.033)&(z>2)
    k=.50*h/640
    smooth=np.empty_like(rgb)
    _focus(rgb,smooth,road,k*.77,k*1.15,.39)
    del road
    haze=np.minimum(z,220)
    # Keep the background sky luminous, but preserve silhouettes in
    # front of it. A nearby shop window only lights a short air column.
    haze*=-.00535 if len(cam)>18 and cam[18]<0 else -.00875
    np.exp(haze,out=haze)
    np.subtract(1,haze,out=haze)
    haze*=np.clip((z-1.6)/8,0,1)
    # Mix in airlight using two scalar fields, without broadcasting RGB temporaries.
    # Night skyglow pools above the commercial strip. Anchor it in the
    # world rather than at a fixed pixel when the car and head turn.
    from .metropolis import ego,RADIUS
    radius=cam[18] if len(cam)>18 else RADIUS
    az=x+cam[12]+ego(float(cam[2])+.46)[0]/radius
    bank=np.exp(-np.square((az+.063)*3.66))
    if radius<0:
        # The lower sky is lit by the shops. Use a coarse gather of incident
        # radiance as the colour of the local airlight. Limit intense direct
        # hits before filtering so point LEDs cannot fog the entire street.
        reduced=cv.resize(rgb,(w//12,h//12),interpolation=cv.INTER_AREA)
        np.maximum(reduced,0,out=reduced)
        np.minimum(reduced,1.8,out=reduced)
        remote=cv.GaussianBlur(reduced,(0,0),max(2.,h*.0037))
        cv.transform(remote,np.float32([[.52,.25,.13],[.13,.62,.16],[.12,.24,.39]]),dst=remote)
        np.minimum(remote,.221,out=remote)
        cv.multiply(remote,(.169,.202,.263),dst=remote)
        cv.add(remote,(.039,.037,.033),dst=remote)
    elev*=-.98
    elev+=.91
    np.clip(elev,.54,1.,out=elev)
    if radius<0:
        # Low cloud picks up light from beyond the camera. Avoid losing all
        # its structure by mixing the clear sky through a shorter air column.
        np.multiply(haze,.68,out=haze,where=z>254)
        elev*=.75+.67*bank
    else:
        elev*=.61+.83*bank
    elev*=haze
    np.subtract(1,haze,out=haze)
    cv.cvtColor(haze,cv.COLOR_GRAY2RGB,dst=smooth)
    cv.multiply(rgb,smooth,dst=rgb)
    if radius<0:
        cv.resize(remote,(w,h),dst=smooth)
        cv.multiply(smooth,cv.cvtColor(elev,cv.COLOR_GRAY2RGB),dst=smooth)
    else:
        cv.transform(elev,np.float32([[.056],[.051],[.042]]),dst=smooth)
    cv.add(rgb,smooth,dst=rgb)
    del elev,haze
    # Near cabin details fall out of focus when accommodating to the cars outside.
    aperture=h*(.00139 if radius<0 else .00206)
    _focus(rgb,smooth,z<1.15,aperture,aperture,.96)
    near=h*(.00286 if radius<0 else .0037)
    _focus(rgb,smooth,z<.58,near,near,.97)
    radiance=smooth
    np.subtract(rgb,.32,out=radiance)
    np.maximum(radiance,0,out=radiance)
    bleed=_scatter(radiance,z,cam)
    if not wet:
        lights=(None,bleed,None)
        return rgb,_Preview(lights) if h==640 else lights
    pool=blur(radiance,h*.089)
    cv.addWeighted(pool,2.3,blur(radiance,h*.24),2.1,0,dst=pool)
    del radiance,smooth
    lights=np.empty((3,h,w,3),'f')
    lights[0]=pool
    lights[1]=bleed
    lights[2].fill(0)
    return rgb,lights


@lru_cache(maxsize=2)
def maps(h,width=None):
    # OpenCV quantizes linear remaps to the same subpixel grid on every call.
    w=width or h*9//16
    x=np.arange(w,dtype='f')[None,:]-w/2
    y=np.arange(h,dtype='f')[:,None]-h/2
    r2=(x*x+y*y)*4/(w*w+h*h)
    u=x*r2
    v=y*r2
    sx=x+w/2-.048*u
    sy=y+h/2-.048*v
    u*=.0021
    v*=.0021
    coords=(cv.convertMaps(sx+u,sy+v,cv.CV_16SC2),
            cv.convertMaps(sx,sy,cv.CV_16SC2),
            cv.convertMaps(sx-u,sy-v,cv.CV_16SC2))
    return coords,1-.40*r2


_WHITE=(1.,1.042,1.021)
_STRIP=112


def _grain_mix(mono,color):
    return cv.addWeighted(cv.cvtColor(mono,cv.COLOR_GRAY2RGB),.0118,color,.0031,0,dst=color)


def grain(h,n,width=None):
    w=width or h*9//16
    rng=np.random.default_rng(932+n)
    mono=rng.standard_normal((h,w),dtype='f')
    color=rng.standard_normal((h,w,3),dtype='f')
    return _grain_mix(mono,color)


# Only the small comparison frames are revisited by the interactive preview.
preview_grain=lru_cache(maxsize=6)(grain)


def optical(linear,out=None):
    h,w=linear.shape[:2]
    coords,shade=maps(h,w if w!=h*9//16 else None)
    channels=[]
    for i,weight in enumerate(_WHITE):
        plane=cv.extractChannel(linear,i)
        cv.multiply(plane,shade,scale=weight,dst=plane)
        channels.append(cv.remap(plane,*coords[i],cv.INTER_LINEAR))
    merged=cv.merge(channels,dst=out)
    del channels,plane
    return cv.GaussianBlur(merged,(0,0),max(.42,h*.000365))


def image(rgb,lights,c):
    h=rgb.shape[0]
    ev=2.**c['ev']
    density=c['density']
    if isinstance(lights,_Preview):
        # Exposure and bloom gain commute with the linear lens operations.
        if lights.layers is None or lights.layers[0] is not rgb:
            lights.layers=(rgb,optical(rgb),optical(lights[1]))
        _,scene,glow=lights.layers
        signal=cv.addWeighted(scene,ev,glow,ev*density,0)
        linear=None
    else:
        linear=cv.addWeighted(rgb,ev,lights[1],ev*density,0)
        signal=optical(linear,out=linear)
    return _tone(signal,linear,h)


def _tone(signal,linear,h):
    # Bounded highlight shoulder, with a small luminance-dependent white component.
    energy=cv.cvtColor(signal,cv.COLOR_RGB2GRAY)
    np.minimum(energy,2.,out=energy)
    linear=cv.cvtColor(energy,cv.COLOR_GRAY2RGB,dst=linear)
    cv.addWeighted(signal,1.,linear,.032,-.00068,dst=signal)
    np.maximum(signal,0,out=signal)
    np.add(signal,.277,out=linear)
    cv.divide(signal,linear,dst=signal)
    np.sqrt(signal,out=signal)
    cv.addWeighted(signal,1.118,signal,0.,-.083,dst=signal)
    np.maximum(signal,0,out=signal)
    # Slight edge contrast from the camera ISP, limited at hard transitions.
    cv.GaussianBlur(signal,(0,0),max(.71,h*.00091),dst=linear)
    cv.subtract(signal,linear,dst=linear)
    np.clip(linear,-.021/.255,.033/.255,out=linear)
    cv.addWeighted(signal,1.,linear,.255,0,dst=signal)
    return signal


def _bands(rgb,lights,c,worker,first,stop):
    """Preserve full row width and absolute coordinates for bit-exact remaps."""
    h=rgb.shape[0]
    ev=2.**c['ev']
    coords,shade=maps(h)
    linear=np.empty_like(rgb)
    planes=tuple(np.empty_like(shade) for _ in range(3))

    def split(start):
        rows=slice(start,start+_STRIP)
        cv.addWeighted(rgb[rows],ev,lights[1][rows],ev*c['density'],0,dst=linear[rows])
        cv.split(linear[rows],[p[rows] for p in planes])
        for p,weight in zip(planes,_WHITE):
            cv.multiply(p[rows],shade[rows],scale=weight,dst=p[rows])
    # Lens distortion moves a sample by at most .0501*h/2 rows. Include
    # 12 rows for the filters and one for bilinear interpolation.
    margin=13+int(np.ceil(.0501*h/2))
    list(worker.map(split,range(max(0,first-margin),min(h,stop+margin),_STRIP)))

    # At 1920 the two Gaussian kernels reach 3 and 7 rows. Include both
    # margins before discarding each strip's overlap.
    def stripe(start):
        end=min(start+_STRIP,stop)
        top=max(0,start-12)
        rows=slice(top,end+12)
        channels=[cv.remap(p,a[rows],b[rows],cv.INTER_LINEAR)
                  for p,(a,b) in zip(planes,coords)]
        buf=cv.merge(channels)
        del channels
        signal=cv.GaussianBlur(buf,(0,0),max(.42,h*.000365))
        linear[start:end]=_tone(signal,buf,h)[start-top:end-top]

    list(worker.map(stripe,range(first,stop,_STRIP)))
    return linear[first:stop]


@lru_cache(maxsize=6)
def _grain_plan(h,n):
    # Hold just RNG states for one comparison sheet, no full-resolution images.
    return {}


def _noise(worker,h,n,first,stop):
    w=h*9//16
    data=np.empty((4,h,w),'f')
    blocks=data.reshape(32 if h==1920 else 8,-1)
    plan=_grain_plan(h,n)

    # Keep the mono plane followed by interleaved RGB in one stream. Read
    # exact states on the first pass since normal draws consume varying bits.
    def seed_stream():
        rng=np.random.default_rng(932+n)
        snapshots=[]
        for part in blocks:
            snapshots.append(rng.bit_generator.state)
            rng.standard_normal(part.shape,dtype='f',out=part)
        plan['states']=tuple(snapshots)

    def repeat(part,state):
        rng=np.random.default_rng(932+n)
        rng.bit_generator.state=state
        rng.standard_normal(part.shape,dtype='f',out=part)

    if 'states' in plan:
        # Jump to only the blocks covering these rows in the two streams.
        size=blocks.shape[1]//w
        indices={i for a,b in ((first,stop),(h+3*first,h+3*stop))
                 for i in range(a//size,(b-1)//size+1)}
        jobs=[worker.submit(repeat,blocks[i],plan['states'][i]) for i in indices]
    else:
        jobs=[worker.submit(seed_stream)]
    return data,jobs


def develop(rgb,lights,n,c):
    h=rgb.shape[0]
    if rgb.shape[1]!=h*9//16:
        return cv.addWeighted(image(rgb,lights,c),255.,grain(h,n,rgb.shape[1]),255.,0,dtype=cv.CV_8U)
    if h not in (1280,1920):
        signal=image(rgb,lights,c)
        noise=(preview_grain if h==640 else grain)(h,n)
        return cv.addWeighted(signal,255.,noise,255.,0,dtype=cv.CV_8U)

    return _develop_rows(rgb,lights,n,c,0,h)


def develop_crop(rgb,lights,n,c,crop):
    """Develop a full-size proof region, pixel-matched to slicing develop()."""
    x,y,w,h=crop
    if rgb.shape[:2]!=(1920,1080):
        return develop(rgb,lights,n,c)[y:y+h,x:x+w].copy()
    rows=_develop_rows(rgb,lights,n,c,y,y+h)
    return rows[:,x:x+w].copy()


def _develop_rows(rgb,lights,n,c,first,stop):
    h=rgb.shape[0]
    with ThreadPoolExecutor(max_workers=min(cpu_count() or 1,6)) as worker:
        data,jobs=_noise(worker,h,n,first,stop)
        signal=_bands(rgb,lights,c,worker,first,stop)
        for job in jobs:
            job.result()
        noise=data[1:].reshape(rgb.shape)[first:stop]
        mono=data[0,first:stop]
        out=np.empty(signal.shape,'uint8')

        def finish(start):
            rows=slice(start,start+_STRIP)
            grain_rgb=_grain_mix(mono[rows],noise[rows])
            cv.addWeighted(signal[rows],255.,grain_rgb,255.,0,dst=out[rows],dtype=cv.CV_8U)

        list(worker.map(finish,range(0,stop-first,_STRIP)))
        return out
