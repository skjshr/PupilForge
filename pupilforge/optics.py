"""Linear-light radiance and CPU preview of the wet optical path."""
import numpy as np
import cv2 as cv


def blur(a, sigma):
    h,w=a.shape[:2]
    step=max(1,int(sigma/5))
    reduced=cv.resize(a,(w//step,h//step),interpolation=cv.INTER_AREA) if step>1 else a
    result=cv.GaussianBlur(reduced,(0,0),sigma/step)
    return cv.resize(result,(w,h)) if step>1 else result


def lighting(rgb,z):
    h,w=z.shape
    far=np.clip((z-8)/38,0,1)
    haze=1-np.exp(-.0022*np.minimum(z,250))
    light=np.clip(rgb-.2,0,24)
    glow=sum(blur(light,h*s)*weight for s,weight in ((.003,.09),(.018,.11),(.065,.16)))
    pool=blur(light,h*.082)*3+blur(light,h*.23)*6
    low=cv.cvtColor(blur(np.minimum(rgb,.18),h*.026),cv.COLOR_RGB2GRAY)
    factors=np.dstack([haze,.32*far,np.clip(1-low/.08,0,1)])
    return np.stack([pool,glow,factors]).astype('f')


def curve(rgb):
    # A gentle shoulder preserves the colour of bright emissive surfaces.
    x=np.maximum(rgb,0)
    mapped=x/(x+.38)
    neutral=(x.sum(axis=-1,keepdims=True)/3)
    y=mapped*.93+.07*neutral/(neutral+.38)
    return np.sqrt(y)


def display(rgb,glow,aux,vignette,ev,density):
    fog=aux[...,0:1]*density
    rgb=(rgb+np.maximum(rgb-.075,0)*aux[...,1:2])*(1-.81*fog)
    rgb+=fog*np.array([.0744,.0688,.0604],'f')+glow*(.64*density)
    k=aux[...,2:3]
    weights=np.array([.299,.587,.114],'f')
    l=(rgb*weights).sum(axis=-1,keepdims=True)
    rgb=rgb*(1+.69*k/(1+15*l))+np.array([.0015,.0016,.00174],'f')*k
    rgb=curve(rgb*np.array([.96,1.025,1.018],'f')*np.exp2(np.float32(ev))*vignette)
    base=.09855*(rgb*weights).sum(axis=-1,keepdims=True)-.036
    return np.clip((rgb*.99645+base)*255+.5,0,255).astype('uint8')


def visible_beads(beads,t):
    u,v=beads[:,0],beads[:,1]-.007
    age=np.full_like(u,2.)
    for pivot in [.662,-.08]:
        r=np.hypot(pivot-u,v)
        q=(np.arctan2(v,pivot-u)-.056)/1.51
        f=np.arccos(1-2*np.clip(q,0,1))/np.pi
        elapsed=np.minimum((t-.63*f)%1.43,(t-.63-.66*(1-f))%1.43)
        age=np.minimum(age,np.where((q>0)&(q<1)&(r>.135)&(r<.816),elapsed,2))
    return np.clip((age-beads[:,6])*40,0,1)


def cpu_basis(rgb,z,lights,cam,beads,road):
    """Project car-space bead footprints and approximate their normals in screen space."""
    h,w=z.shape
    eye=cam[3:6]
    f=cam[15]
    y,x=np.indices((h,w),dtype='f')
    radius=((x-w*.5)**2+(y-h*.5)**2)*4/(w*w+h*h)
    vig=1-.123*radius
    sx=x-.035*radius*(x-w*.5)
    sy=y-.035*radius*(y-h*.5)
    def sample(im,dx=0,dy=0):
        return cv.remap(im,sx+dx,sy+dy,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
    mask=(sample(z)>1.1).astype('f')
    pool,glow,fac=[sample(p) for p in lights]
    # Road detail follows the car's speed along the forward axis.
    distance=sample(z)
    depth=distance+25*(cam[2]+.12)
    ripple=np.sin(15.3*depth+np.sin(.17*x))*np.cos(4.77*depth+.23*x)
    wet=mask*(distance<37)*(sy>h*.506)*road*h/640
    direct=sample(rgb,wet*ripple,wet*(1.9*ripple+np.sin(depth*5)))
    direct=direct*.78+.22*sample(rgb)
    # A bounded scatter over projected points avoids rasterizing one Python ellipse per bead.
    u,v=beads[:,:2].T
    points=np.stack([u,1.12-v*.531,.729+v*.847],axis=1)-eye
    dist=points@cam[12:15]
    valid=dist>.12
    scale=f/np.maximum(.12,dist)
    bx=(w*.5+scale*(points@cam[6:9])).astype('i')
    by=(h*.5-scale*(points@cam[9:12])).astype('i')
    valid&=(bx>=0)&(bx<w)&(by>=0)&(by<h)
    seeds=np.zeros_like(z)
    strength=np.clip(beads[:,2]*scale*.4,.09,1.6)*visible_beads(beads,cam[2])
    np.maximum.at(seeds,(by[valid],bx[valid]),strength[valid])
    water=blur(seeds,max(.61,h*.0011))*mask*(h/640)**1.6
    dx=cv.Sobel(water,cv.CV_32F,1,0)
    dy=cv.Sobel(water,cv.CV_32F,0,1)
    bend=np.minimum((dx*dx+dy*dy)*3,1)
    bent=sample(rgb,dx*f*.23,dy*f*.23)
    fixed=direct+(np.minimum(3,bent)-direct)*bend[:,:,None]*.85
    film=pool*blur(water,3)[:,:,None]*.18
    spark=pool*(np.maximum(dx-dy,0)**2*1.4+water*.06)[:,:,None]
    reflection=np.minimum(.12,sample(rgb,0,np.maximum(0,h*.88-y)))*mask[:,:,None]*.043
    return np.concatenate([fixed,film,spark,reflection,glow,fac,vig[:,:,None]],axis=2)


def resolve(basis,controls):
    v=controls
    rgb=basis[...,:3]+basis[...,3:6]*v['film']+basis[...,6:9]*v['sparkle']+basis[...,9:12]*v['reflection']
    return display(rgb,basis[...,12:15],basis[...,15:18],basis[...,18:19],v['ev'],v['density'])
