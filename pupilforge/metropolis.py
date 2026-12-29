"""A self-contained, plate-free driving shot. Retain the geometry across takes."""
from math import sin, cos
from pathlib import Path
import cv2 as cv
import numpy as np

from . import cabin, city, highway, sedan, truck, taxi, signs
from .geometry import Mesh


ROOT=Path(__file__).parent


def lamps(m):
    pole=m.mat((.12,.14,.16),.33,.7)
    housing=m.mat((.39,.42,.46),.4,.5)
    for side in (-1,1):
        for i in range(10):
            y=-7+27*i+(9 if side==1 else 0)
            tint=(1,.66,.405) if (2*i+(side==1))%5==0 else (.75,.89,1.) if i%3 else (1,.93,.77)
            hot=m.mat((.6,.6,.58),emit=np.asarray(tint)*(61 if i!=1 or side!=1 else 25))
            m.tube((side*5.97,y,-.6),(side*5.97,y,6.69),.079,pole,10)
            m.tube((side*5.97,y,6.60),(side*4.99,y,7.51),.067,pole,10)
            m.tube((side*4.99,y,7.51),(side*4.19,y,7.51),.057,pole,10)
            m.box((side*4.16,y,7.54),(.86,.35,.16),housing)
            m.box((side*4.12,y,7.434),(.70,.285,.076),hot)
            yield (side*4.12,y,7.40,*(np.asarray(tint)*51.),.38,1)


def camera(frame,h):
    t=(frame-1)/24
    # A driver glances toward the truck and settles on the car ahead.
    glance=np.exp(-((t-.54)/.41)**2)
    yaw=-.004-.088*glance-.063*np.exp(-((t-2.33)/.40)**2)+.013*sin(3.7*t-.74)
    yaw+=.0013*sin(21*t)+.00054*sin(t*46.4)
    bob=.0036*sin(35*t)*np.exp(-((t-1.77)/.114)**2)
    pitch=.016+.009*sin(t*5.3)+.0014*sin(31*t)+bob-.051*np.exp(-((t-2.21)/.27)**2)
    roll=.023*sin(3.1*t+.4)-.009+.018*glance+.0024*sin(9*t+1.3)
    eye=[.016+.040*sin(3*t)-.042*glance,.048+.061*np.exp(-((t-2.55)/.51)**2),1.358+.009*sin(6*t)+.003*sin(14*t)+.0014*sin(57*t)]
    right=np.array([cos(yaw),-sin(yaw),0])
    look=[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)]
    up=np.cross(right,look)
    rt=right*cos(roll)+up*sin(roll)
    return np.array([h*9//16,h,t-.46,*eye,*rt,*np.cross(rt,look),*look,h*.685,12,.00117],'f')


def blade(m):
    """Radial rubber, spring spine, linkage and mounting boss in the pane basis."""
    rubber=m.mat((.004,.005,.007),.82)
    steel=m.mat((.052,.055,.063),.32,.48)
    # +X lies along the blade, +Y tangent to sweep, +Z outside the glass.
    m.box((.542,0,.009),(.814,.006,.015),rubber)
    m.box((.542,0,.017),(.813,.014,.008),rubber)
    for side in (-1,1):
        m.tube((.478,0,.036),(.48+.216*side,0,.022),.0068,steel,6)
    m.box((.478,0,.031),(.062,.024,.029),rubber)
    m.tube((0,0,.029),(.25,-.022,.042),.0098,steel,7)
    m.tube((.25,-.022,.042),(.49,0,.044),.0069,steel,7)
    m.tube((0,0,.002),(0,0,.041),.028,steel,9)


class Motorway:
    def __init__(self,native=False):
        if native:
            from .native import Kernel, Resident
        else:
            from .gpu import Kernel, Resident
        source=(ROOT/'camera.hip').read_bytes()+b'\n'+(ROOT/'metropolis.hip').read_bytes()
        self.kernel=Kernel(source,b'metropolis')
        self.wet=True
        models=[]
        self.offsets={}
        self.rotors={}
        for name,builder in (('track',highway.build),('blocks',city.build),('wiper',blade),
                             ('inside',cabin.build),('saloon',sedan.build),('truck',truck.build),('taxi',taxi.build)):
            mesh=Mesh()
            builder(mesh)
            if name=='track':
                self.luminaires=list(lamps(mesh))
            self.offsets[name]=tuple(sum(len(arr[i]) for arr in models) for i in range(3))
            models.append(mesh.pack())
            self.rotors[name]=list(mesh.rotors)
            for axle,wheel in mesh.rotors.items():
                self.offsets[name,axle]=tuple(sum(len(part[i]) for part in models) for i in range(3))
                models.append(wheel.pack())
        self.triangles=sum(len(arr[1]) for arr in models)
        self.arrays=[Resident(np.concatenate(parts)) for parts in zip(*models)]
        import hashlib
        atlas=signs.atlas()
        self.art_hash=hashlib.sha256(atlas).digest()
        self.signs=Resident(atlas)

    def setup(self,frame):
        t=(frame-1)/24
        y=25*t
        objects=[]
        lights=[l for l in self.luminaires if -27<l[1]-y<113]
        def place(model,x,d,speed=0,paint=-1,yaw=0):
            objects.append((*self.offsets[model],x,d,0,cos(yaw),sin(yaw),0,speed,0,paint))
        place('inside',0,y,25)
        place('track',0,0)
        # Rigid motion is integrated across the exposure in the same world as the observer.
        for index,(x,d,speed,model,paint) in enumerate([
            (-.554+.248*sin(t*1.5),13.45,22.86,'saloon',0),
            (-3.94,10.9,20.72,'truck',0),(3.08,20.10,26.52,'taxi',0),
            (.1,32,24,'saloon',1),(-3.52,37,22,'saloon',2),
            (3.31,53,26,'saloon',1),(-.21,62,25,'saloon',2),
            (-3.30,74,24,'saloon',1),(3.40,96,24,'saloon',0)]):
            rear=d+t*speed
            braking=0
            if not index:
                lag=max(t-1.86,0.)
                rear-=1.19*lag**2
                speed-=2.38*lag
                braking=min(1,lag*19)
            # Slight steering corrections as the front car settles left of centre.
            yaw=-.0164*cos(t*1.5) if not index else 0.
            place(model,x,rear,speed,paint,yaw)
            for axle,radius in self.rotors[model]:
                # Angular displacement during the shutter is integrated in the shader.
                spin=-speed/radius
                objects.append((*self.offsets[model,(axle,radius)],x-axle*sin(yaw),rear+axle*cos(yaw),radius,
                                -(rear-d)/radius,spin,yaw,speed,0,-2))
            if 0<rear-y<55:
                dx,z=dict(truck=(.756,.756),taxi=(.717,1.128),saloon=(.635,.82))[model]
                for sign in (-1,1):
                    lights.append((x+sign*dx,rear-.07,z,2.2+5.*braking,.034+.082*braking,.008,.22,0))
        if self.wet:
            phase=(t-.46)%1.43
            q=phase/.63 if phase<.63 else max(0,(1.29-phase)/.66)
            a=.056+.755*(1-cos(np.pi*q))
            omega=.755*np.pi*sin(np.pi*q)/(.63 if phase<.63 else -.66)
            for pivot in (.55,-.08):
                objects.append((*self.offsets['wiper'],pivot,y+1.116283,.734929,a,omega,0,25,0,-3))
        place('blocks',0,0)
        for sign in (-1,1):
            lights.append((sign*.7,y+2.34,.68,29.,31.,34.,.18,2))
        return np.asarray(objects,'f'),np.asarray(lights,'f'),y

    def render(self,frame,h,spp=None,road=1.):
        cam=camera(frame,h)
        objects,lights,y=self.setup(frame)
        p=np.r_[cam,np.array([len(objects),len(lights),y,0,.0116,min(1,max(0,((frame-1)/24-1.86)*19)),road],'f')]
        w=int(cam[0])
        samples=spp or {640:5,1280:10,1920:16}[h]
        result=self.kernel.accumulate(np.empty((h,w,4),'f'),*self.arrays,objects,
                                      self.signs,lights,p,samples=samples)
        result/=samples
        if not np.isfinite(result).all():
            raise RuntimeError('Non-finite city radiance')
        image=np.ascontiguousarray(result[:,:,:3])
        depth=np.ascontiguousarray(result[:,:,3])
        return image,depth,cam
