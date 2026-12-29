"""Sensor response shared by the unoccluded and through-glass city views."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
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
    haze*=-.00875
    np.exp(haze,out=haze)
    np.subtract(1,haze,out=haze)
    haze*=np.clip((z-1.6)/8,0,1)
    # Mix in airlight using two scalar fields, without broadcasting RGB temporaries.
    # Night skyglow pools above the commercial strip. Anchor it in the
    # world rather than at a fixed pixel when the car and head turn.
    from .metropolis import ego,RADIUS
    az=x+cam[12]+ego(float(cam[2])+.46)[0]/RADIUS
    bank=np.exp(-np.square((az+.063)*3.66))
    elev*=-.98
    elev+=.91
    np.clip(elev,.54,1.,out=elev)
    elev*=.61+.83*bank
    elev*=haze
    np.subtract(1,haze,out=haze)
    cv.cvtColor(haze,cv.COLOR_GRAY2RGB,dst=smooth)
    cv.multiply(rgb,smooth,dst=rgb)
    cv.transform(elev,np.float32([[.056],[.051],[.042]]),dst=smooth)
    cv.add(rgb,smooth,dst=rgb)
    del elev,haze
    # Near cabin details fall out of focus when accommodating to the cars outside.
    _focus(rgb,smooth,z<1.15,h*.00122,h*.00122,.86)
    radiance=smooth
    np.subtract(rgb,.32,out=radiance)
    np.maximum(radiance,0,out=radiance)
    # Energy above display white leaks into adjacent sensor sites and lens surfaces.
    bleed=blur(radiance,h*.00165)
    cv.addWeighted(bleed,.18,blur(radiance,h*.007),.103,0,dst=bleed)
    cv.addWeighted(bleed,1.,blur(radiance,h*.040),.096,0,dst=bleed)
    # Narrow LED streaks and a weak, inverted internal reflection. Retain
    # vertical resolution when reducing the long horizontal filter.
    streak=cv.resize(radiance,(w//6,h),interpolation=cv.INTER_AREA)
    streak=cv.GaussianBlur(streak,(0,0),h*.017/6,sigmaY=max(.55,h*.00079))
    cv.addWeighted(bleed,1.,cv.resize(streak,(w,h)),.010,0,dst=bleed)
    oblique=cv.resize(radiance,(w//5,h//5),interpolation=cv.INTER_AREA)
    cv.filter2D(oblique,-1,scatter_kernel(h),dst=oblique,borderType=cv.BORDER_CONSTANT)
    cv.addWeighted(bleed,1.,cv.resize(oblique,(w,h)),.036,0,dst=bleed)
    ghost=cv.resize(radiance,(w//8,h//8),interpolation=cv.INTER_AREA)
    ghost=cv.GaussianBlur(ghost,(0,0),h*.00158)
    ghost=cv.warpAffine(ghost,np.float32([[-.72,0,.86*ghost.shape[1]],[0,-.72,.86*ghost.shape[0]]]),ghost.shape[1::-1])
    cv.multiply(ghost,(.00072,.00258,.00199),dst=ghost)
    cv.add(bleed,cv.resize(ghost,(w,h)),dst=bleed)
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
def maps(h):
    # OpenCV quantizes linear remaps to the same subpixel grid on every call.
    w=h*9//16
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


def grain(h,n):
    w=h*9//16
    rng=np.random.default_rng(932+n)
    mono=rng.standard_normal((h,w),dtype='f')
    color=rng.standard_normal((h,w,3),dtype='f')
    return cv.addWeighted(cv.cvtColor(mono,cv.COLOR_GRAY2RGB),.0118,color,.0031,0,dst=color)


# Only the small comparison frames are revisited by the interactive preview.
preview_grain=lru_cache(maxsize=6)(grain)


def optical(linear,out=None):
    h=linear.shape[0]
    coords,shade=maps(h)
    channels=[]
    for i,weight in enumerate((1.,1.042,1.021)):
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


def develop(rgb,lights,n,c):
    h=rgb.shape[0]
    if h==640:
        signal=image(rgb,lights,c)
        noise=preview_grain(h,n)
    else:
        # Full frames are not cached. Generate the frame's grain alongside the ISP.
        with ThreadPoolExecutor(max_workers=1) as worker:
            future=worker.submit(grain,h,n)
            signal=image(rgb,lights,c)
            noise=future.result()
    return cv.addWeighted(signal,255.,noise,255.,0,dtype=cv.CV_8U)
