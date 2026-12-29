"""Sensor response shared by the unoccluded and through-glass city views."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from .optics import blur


def atmos(rgb,z,cam,wet=True):
    h,w=z.shape
    yy,xx=np.ogrid[:h,:w]
    # Distance normal to the deck. Restrict footprint filtering to the asphalt.
    x=(xx.astype('f')-w/2)/cam[15]
    y=(h/2-yy.astype('f'))/cam[15]
    elev=(cam[14]+cam[11]*y+cam[8]*x)/np.sqrt(1+x*x+y*y)
    road=(np.abs(z*elev+cam[5])<.033)&(z>2)
    k=.50*h/640
    smooth=cv.GaussianBlur(rgb,(0,0),k*.77,sigmaY=k*1.15)
    cv.copyTo(cv.addWeighted(rgb,.61,smooth,.39,0),road.view(np.uint8),rgb)
    haze=(1-np.exp(-.00875*np.minimum(z,220)))*np.clip((z-1.6)/8,0,1)
    ambient=np.array([.061,.060,.056],'f')
    ambient=ambient*np.clip(.98-elev*1.08,.46,1.)[:,:,None]
    rgb+=(ambient-rgb)*haze[:,:,None]
    # Near cabin details fall out of focus when accommodating to the cars outside.
    inside=z<1.15
    close=blur(rgb,h*.00122)
    cv.copyTo(cv.addWeighted(rgb,.14,close,.86,0),inside.view(np.uint8),rgb)
    radiance=np.maximum(rgb-.32,0)
    # Energy above display white leaks into adjacent sensor sites and lens surfaces.
    bleed=blur(radiance,h*.00165)*.18+blur(radiance,h*.007)*.103+blur(radiance,h*.040)*.096
    # Narrow LED streaks and a weak, inverted internal reflection. Retain
    # vertical resolution when reducing the long horizontal filter.
    streak=cv.resize(radiance,(w//6,h),interpolation=cv.INTER_AREA)
    streak=cv.GaussianBlur(streak,(0,0),h*.017/6,sigmaY=max(.55,h*.00079))
    bleed+=cv.resize(streak,(w,h))*.025
    ghost=cv.resize(radiance,(w//8,h//8),interpolation=cv.INTER_AREA)
    ghost=cv.GaussianBlur(ghost,(0,0),h*.00158)
    ghost=cv.warpAffine(ghost,np.float32([[-.72,0,.86*ghost.shape[1]],[0,-.72,.86*ghost.shape[0]]]),ghost.shape[1::-1])
    bleed+=cv.resize(ghost,(w,h))*np.array([.00072,.00258,.00199],'f')
    if not wet:
        return rgb,(None,bleed,None)
    pool=blur(radiance,h*.089)*2.3+blur(radiance,h*.24)*2.1
    flat=np.zeros_like(rgb)
    return rgb,np.stack([pool,bleed,flat])


@lru_cache(maxsize=2)
def maps(h):
    w=h*9//16
    y,x=np.indices((h,w),dtype='f')
    r2=((x-w/2)**2+(y-h/2)**2)*4/(w*w+h*h)
    u=(x-w/2)*r2
    v=(y-h/2)*r2
    return x-.048*u,y-.048*v,.0021*u,.0021*v,(1-.40*r2)[:,:,None]


def develop(rgb,lights,n,c):
    h,w=rgb.shape[:2]
    x,y,du,dv,shade=maps(h)
    rgb=(rgb+lights[1]*c['density'])*shade
    rgb*=np.array([1.,1.042,1.021],'f')*np.float32(2.**c['ev'])
    channels=[]
    for i,delta in enumerate((1,0,-1)):
        channels.append(cv.remap(rgb[:,:,i],x+du*delta,y+dv*delta,cv.INTER_LINEAR))
    signal=cv.merge(channels)
    signal=cv.GaussianBlur(signal,(0,0),max(.42,h*.000365))
    # Bounded highlight shoulder, with a small luminance-dependent white component.
    energy=cv.cvtColor(signal,cv.COLOR_RGB2GRAY)[:,:,None]
    signal+=.056*np.minimum(energy,2.)
    signal=np.maximum(signal-.00049,0)
    response=(signal/(signal+.277))**.50
    response=np.maximum(0,response*1.072-.048)
    # Slight edge contrast from the camera ISP, limited at hard transitions.
    local=cv.GaussianBlur(response,(0,0),max(.71,h*.00091))
    response+=np.clip((response-local)*.255,-.021,.033)
    rng=np.random.default_rng(932+n)
    response+=rng.standard_normal((h,w,1),dtype='f')*.0145
    response+=rng.standard_normal((h,w,3),dtype='f')*.0028
    return np.clip(response*255+.5,0,255).astype('uint8')
