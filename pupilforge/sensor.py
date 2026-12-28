"""Sensor response shared by the unoccluded and through-glass city views."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from .optics import blur


def atmos(rgb,z,cam):
    h,w=z.shape
    yy,xx=np.ogrid[:h,:w]
    # Distance normal to the deck. Restrict footprint filtering to the asphalt.
    x=(xx.astype('f')-w/2)/cam[15]
    y=(h/2-yy.astype('f'))/cam[15]
    elev=(cam[14]+cam[11]*y+cam[8]*x)/np.sqrt(1+x*x+y*y)
    road=(np.abs(z*elev+cam[5])<.033)&(z>2)
    k=.70*h/640
    smooth=cv.GaussianBlur(rgb,(0,0),k*.58,sigmaY=k*1.6)
    rgb[road]=.31*rgb[road]+.69*smooth[road]
    haze=(1-np.exp(-.007*np.minimum(z,220)))*np.clip((z-1.6)/8,0,1)
    ambient=np.array([.048,.050,.056],'f')
    ambient=ambient*np.clip(.96-elev*1.57,.21,1.)[:,:,None]
    rgb+=(ambient-rgb)*haze[:,:,None]
    # Near cabin details fall out of focus when accommodating to the cars outside.
    inside=z<1.15
    close=blur(rgb,h*.00122)
    rgb[inside]=.14*rgb[inside]+.86*close[inside]
    radiance=np.maximum(rgb-.32,0)
    # Energy above display white leaks into adjacent sensor sites and lens surfaces.
    bleed=blur(radiance,h*.0022)*.22+blur(radiance,h*.008)*.119+blur(radiance,h*.047)*.082
    pool=blur(radiance,h*.089)*2.3+blur(radiance,h*.24)*2.1
    stretch=cv.GaussianBlur(radiance,(0,0),h*.016,sigmaY=h*.00084)
    bleed+=stretch*.024
    flat=np.zeros_like(rgb)
    return rgb,np.stack([pool,bleed,flat])


@lru_cache(maxsize=2)
def maps(h):
    w=h*9//16
    y,x=np.indices((h,w),dtype='f')
    r2=((x-w/2)**2+(y-h/2)**2)*4/(w*w+h*h)
    u=(x-w/2)*r2
    v=(y-h/2)*r2
    return x-.048*u,y-.048*v,.0015*u,.0015*v,(1-.37*r2)[:,:,None]


def develop(rgb,lights,n,c):
    h,w=rgb.shape[:2]
    x,y,du,dv,shade=maps(h)
    rgb=(rgb+lights[1]*c['density'])*shade
    rgb*=np.array([1.04,1.015,.967],'f')*np.float32(2.**c['ev'])
    channels=[]
    for i,delta in enumerate((1,0,-1)):
        channels.append(cv.remap(rgb[:,:,i],x+du*delta,y+dv*delta,cv.INTER_LINEAR))
    signal=cv.merge(channels)
    signal=cv.GaussianBlur(signal,(0,0),max(.42,h*.000365))
    # Bounded highlight shoulder, with a small luminance-dependent white component.
    energy=cv.cvtColor(signal,cv.COLOR_RGB2GRAY)[:,:,None]
    signal+=.040*np.minimum(energy,1.5)
    signal=np.maximum(signal-.00038,0)
    response=(signal/(signal+.30))**.50
    response=np.maximum(0,response*1.073-.044)
    rng=np.random.default_rng(932+n)
    response+=rng.standard_normal((h,w,1),dtype='f')*.0125
    response+=rng.standard_normal((h,w,3),dtype='f')*.0028
    return np.clip(response*255+.5,0,255).astype('uint8')
