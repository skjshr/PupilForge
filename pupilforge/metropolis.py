"""A self-contained, plate-free driving shot. Retain the geometry across takes."""
import hashlib
from math import atan, atan2, cos, radians, sin
from pathlib import Path
import cv2 as cv
import numpy as np

from . import boulevard as arc, cabin, city, highway, sedan, truck, taxi, signs, van, estate, railway, commuter
from .geometry import Mesh
from . import CITY_FRAMES, BOULEVARD_INTRO, MOTION_HEIGHT


ROOT=Path(__file__).parent


def shot_time(frame,boulevard=False):
    # Keep the origin of the surveyed road and the train clock independent
    # of the opening, which starts 41 frames back inside a noise canopy.
    return (frame-42-(BOULEVARD_INTRO if boulevard else 0))/24


def lamps(m):
    pole=m.mat((.12,.14,.16),.33,.7)
    housing=m.mat((.39,.42,.46),.4,.5)
    for side in (-1,1):
        for i in range(10):
            y=-7+27*i+(9 if side==1 else 0)
            if y==29:
                continue  # Clearance for the railway parapet.
            tint=(1.13,.56,.182) if i in (0,1) else (.73,1.,.934) if i in (2,3) else (1.,.725,.38) if i%2 else (.74,.88,1.)
            output=(.85,1.13,.92,.71,1.04,.97,.98,.85,.93,1.1)[i]
            hot=m.mat((.6,.6,.58),emit=np.asarray(tint)*(56*output))
            m.tube((side*5.97,y,-.6),(side*5.97,y,6.69),.079,pole,10)
            m.tube((side*5.97,y,6.60),(side*4.99,y,7.51),.067,pole,10)
            m.tube((side*4.99,y,7.51),(side*4.19,y,7.51),.057,pole,10)
            m.box((side*4.16,y,7.54),(.86,.35,.16),housing)
            m.box((side*4.12,y,7.434),(.70,.285,.076),hot)
            yield (side*4.12,y,7.40,*(np.asarray(tint)*81.*output),.38,1)


# Centre-line radius in metres. Author the street in (lateral, chainage,
# elevation), then bake one stationary mesh and move the eye along the arc.
RADIUS=339.


def curve(x,s,radius=RADIUS):
    theta=s/radius
    return radius-(radius-x)*cos(theta),(radius-x)*sin(theta)


def wrap_deck(mesh,radius=RADIUS):
    p=np.asarray(mesh.points,dtype='d')
    angles=p[:,:,1]/radius
    radial=radius-p[:,:,0]
    # The differential scales the tangential axis by radial / R.
    if mesh.normals:
        ids=list(mesh.normals)
        theta=angles[ids]
        vectors=np.asarray(list(mesh.normals.values()),dtype='d')
        x=vectors[:,:,0].copy()
        y=vectors[:,:,1]*radius/radial[ids]
        vectors[:,:,0]=x*np.cos(theta)+y*np.sin(theta)
        vectors[:,:,1]=y*np.cos(theta)-x*np.sin(theta)
        vectors/=np.maximum(np.linalg.norm(vectors,axis=2,keepdims=True),1.e-12)
        mesh.normals=dict(zip(ids,vectors))
    p[:,:,0]=radius-radial*np.cos(angles)
    p[:,:,1]=radial*np.sin(angles)
    mesh.points=p


def smooth(t,start,stop):
    u=min(1.,max(0.,(t-start)/(stop-start)))
    return u*u*(3-2*u)


def stop_distance(dt,decel,ramp):
    """Displacement lost and speed lost as braking builds linearly."""
    if dt<=0:
        return 0.,0.
    if dt<=ramp:
        return decel*dt**3/(6*ramp),decel*dt**2/(2*ramp)
    return decel*((dt-.5*ramp)**2/2+ramp*ramp/24),decel*(dt-.5*ramp)


def ego(t):
    lost,slower=stop_distance(t-2.338,4.27,.226)
    return 24.93*t-lost,24.93-slower


def kmh(t):
    return round(ego(t)[1]*3.6)


def pedestrians(t,distance,radius):
    """Walk along the hotel frontage using its curved pavement tangent."""
    from .arc_right import path
    x,station,z,dx,ds=path(t)
    y=station-distance
    s,c=sin(y/radius),cos(y/radius)
    speed=ds*(1-x/radius)
    vx,vy=c*dx+s*speed,c*speed-s*dx
    return (*curve(x,y,radius),z,atan2(-vx,vy),vx,vy)


def grip_pressure(t):
    """An early squeeze on seeing the stop lamps, then brace and regrip."""
    warning=.16*smooth(t,1.36,1.63)
    brake=.78*smooth(t,2.20,2.58)
    release=.31*(smooth(t,2.78,3.14)-smooth(t,3.39,3.78))
    return warning+brake-release+.06*smooth(t,3.84,4.13)


def steering_angle(t,radius):
    """Handwheel radians, positive clockwise from the driver's seat."""
    # Bicycle model with a 2.71 m wheelbase and a 14.5:1 steering ratio.
    bend=14.5*atan(2.71/radius)
    # Small corrections as the driver looks in the mirror and the saloon
    # pulls alongside. Ease off the rim briefly as the belt takes the load.
    trim=.58*sin(3.4*t+.34)+.23*sin(6.7*t-.55)
    trim-=1.66*(smooth(t,-3.38,-2.95)-smooth(t,-2.71,-2.02))
    trim+=1.04*(smooth(t,-.58,-.03)-smooth(t,.28,.95))
    load=smooth(t,2.338,2.65)-smooth(t,2.66,2.92)
    check=smooth(t,2.69,3.01)-smooth(t,3.04,3.45)
    # The brief left input is checked when the taxi closes the escape gap.
    brace=smooth(t,3.57,3.96)-smooth(t,3.96,4.29)
    return bend+radians(trim+2.4*load-3.8*check+4.6*brace)


def joint(s):
    """Damped pitch response to the steel strips between concrete spans."""
    age=((s-14.08)%22)/24.9
    return sin(age*38)*np.exp(-age*13.8)


def screen_emitters(atlas):
    """Reduce the four linear RGB signs to luminous centres in panel UVs."""
    samples={}
    # The atlas starts at the top left of each face. Keep the original
    # four rays per panel, but move each sample towards brighter artwork.
    centers=(np.arange(256,dtype='f')+.5)/512.
    for k,layers in enumerate(atlas.reshape(4,3,512,512),34):
        points=[]
        for col in range(2):
            for row in range(2):
                tile=layers[:,row*256:(row+1)*256,col*256:(col+1)*256]
                lum=.2126*tile[0]+.7152*tile[1]+.0722*tile[2]
                energy=float(lum.sum(dtype='d'))
                u=v=.25
                if energy>0.:
                    u=float(np.dot(lum.sum(axis=0,dtype='d'),centers))/energy
                    v=float(np.dot(lum.sum(axis=1,dtype='d'),centers))/energy
                rgb=tile.mean(axis=(1,2),dtype='d')
                points.append((u+.5*col,v+.5*row,rgb))
        samples[k]=points
    return samples


def light_boxes(mesh,screens=None):
    """Approximate the spill of each illuminated panel by a soft local emitter."""
    for idx,(tri,width,height,_) in mesh.panels.items():
        if tri!=1:
            continue
        material=mesh.materials[mesh.indices[idx]]
        if not (20<=material[8]<=31 or 34<=material[8]<=37):
            continue
        a,_,c=mesh.points[idx]
        area=width*height
        color=np.array(material[:3])*.74+np.array(material[4:7])*.26
        if material[8]>=34:
            # Four area samples span the illuminated face. Nearby parapets,
            # sheet metal and adjacent facades see different parts of the sign.
            b=mesh.points[idx][1]
            if screens is None:
                points=[(u,v,color) for u in (.23,.77) for v in (.24,.76)]
            else:
                points=screens[material[8]]
            for u,v,power in points:
                pos=a+(np.asarray(b)-a)*u+(np.asarray(c)-b)*v
                yield (*pos,*(power*area*.193),area**.5*.28,3)
        else:
            yield (*((np.asarray(a)+c)*.5),*(color*min(47.,area*.61)),area**.5*.58,3)


def camera(frame,h,boulevard=False):
    t=shot_time(frame,boulevard)
    if boulevard:
        eye,yaw,pitch,roll=arc.camera_pose(t)
    else:
        # Eyes return to the lane ahead of the truck. The body follows after
        # the brake lights, then leans into the belt as the car slows down.
        glance=smooth(t,-.10,.43)-smooth(t,.64,1.26)
        forward=smooth(t,2.25,2.69)-.41*smooth(t,2.77,3.17)
        shock=joint(ego(t)[0])
        yaw=.021-.087*glance+.019*sin(4.35*t-.74)-.031*smooth(t,1.93,2.14)
        brace=smooth(t,3.31,4.21)
        yaw-=.147*brace
        yaw+=.00114*sin(21*t)+.00058*sin(t*46.4)+.006*sin(t*7.18)
        pitch=.009+.008*sin(t*4.79)+.00104*sin(t*31)+.0041*shock
        # A brief head raise toward the passing carriage, then a lower fixation
        # through the opening under the bridge. The horizontal scan leads the nod.
        pitch+=.025*(smooth(t,.03,.37)-smooth(t,.48,.79))
        pitch-=.039*(smooth(t,.57,.92)-smooth(t,1.08,1.56))
        pitch-=.032*smooth(t,2.09,2.26)+.044*forward-.046*smooth(t,2.69,2.97)
        pitch-=.123*brace-.014*smooth(t,3.98,4.25)
        roll=.007+.049*brace+.019*sin(2.48*t+.91)-.014*glance+.0034*sin(11.45*t)-.019*forward
        eye=[.026+.029*sin(3*t)-.048*glance-.014*forward+.037*brace,.048+.088*forward+.044*brace,
             1.348+.007*sin(6.65*t)+.002*sin(11*t)+.001*sin(57*t)+.011*shock-.018*forward-.033*brace]
    right=np.array([cos(yaw),-sin(yaw),0])
    look=[sin(yaw)*cos(pitch),cos(yaw)*cos(pitch),sin(pitch)]
    up=np.cross(right,look)
    rt=right*cos(roll)+up*sin(roll)
    return np.array([h*9//16,h,t-.46,*eye,*rt,*np.cross(rt,look),*look,h*(.515 if boulevard else .595),12,.00117],'f')


class CityView:
    """An inspection camera fixed to the moving car's local frame, in metres.

    X points right, Y points forward and Z points up from the road. The focal
    length is in units of image height. This rig is independent of the driver's
    head and glass. It is for inspecting the 3D boulevard without the rain pass.
    """
    def __init__(self, eye, target, focal=.75, *, exterior=False):
        eye, target = np.asarray(eye, dtype=float), np.asarray(target, dtype=float)
        if (eye.shape != (3,) or target.shape != (3,) or
                not np.isfinite([eye, target]).all() or np.abs([eye, target]).max() > 1e4):
            raise ValueError("Expected two finite 3D points within the city")
        if type(focal) not in (int, float) or not .1 <= focal <= 10.:
            raise ValueError("Focal length must be between 0.1 and 10 image heights")
        look = target - eye
        right = np.array([look[1], -look[0], 0.])
        if np.linalg.norm(right) < 1.e-6:
            raise ValueError("The viewing direction needs a horizontal component")
        look /= np.linalg.norm(look)
        right /= np.linalg.norm(right)
        if type(exterior) is not bool:
            raise ValueError("exterior must be a boolean")
        self.exterior = exterior
        self.eye = tuple(eye)
        self.focal = focal
        self._axes = (*right, *np.cross(right, look), *look)

    def _camera(self, frame, height):
        return np.array([height*9//16, height, shot_time(frame, True)-.46, *self.eye,
                         *self._axes, height*self.focal, 12, .00117], 'f')

    def _motion(self, velocity, radius):
        # The off-axis origin also sweeps an arc during exposure.
        spin = -velocity / radius
        x, y, _ = self.eye
        return np.array([0., 0., spin, -spin*y, spin*x, 0.], 'f')


def shutter_motion(frame, height, velocity, radius):
    """World angular velocity and cabin-relative eye velocity, per second."""
    before=camera(frame-.02,height,True)[3:15].reshape(4,3)
    after=camera(frame+.02,height,True)[3:15].reshape(4,3)
    speed=(after-before)*600  # separated by 0.04 frames at 24 Hz
    # Sum over the camera triad to recover rotation about the optical axis
    # as well as pan and tilt. The vehicle follows the tangent of the bend.
    spin=.5*np.cross(before[1:],speed[1:]).sum(axis=0)
    spin[2]-=velocity/radius
    return np.concatenate((spin,speed[0]))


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


def _fingerprint(parts):
    digest=hashlib.sha256()
    for model in parts:
        for rows in model:
            digest.update(len(rows).to_bytes(8,'little'))
            digest.update(memoryview(np.ascontiguousarray(rows)))
    return digest.digest()


def _pack_buildings(mesh,radius,boulevard,screens=None):
    if not len(mesh.points) or mesh.rotors:
        raise ValueError('Expected nonempty static buildings')
    # Lamp positions are in chainage coordinates. Extract before bending
    # the deck and fingerprint their full precision for setup() culling.
    lights=list(light_boxes(mesh,screens))
    emitters=np.asarray(lights,dtype='<f8')
    if not np.isfinite(emitters).all():
        raise ValueError('Invalid billboard light')
    wrap_deck(mesh,radius)
    part=mesh.pack(spatial=boulevard)
    if not len(part[1]) or part[2].ndim!=2 or part[2].shape[1]!=9:
        raise ValueError('Invalid building materials or faces')
    occupancy=np.array([mesh.occupied_rooms],dtype=np.uint8)
    return part,lights,_fingerprint([part,(emitters,occupancy)])


def _pack_staff(room,radius):
    from . import arc_staff
    keys=[]
    for key in range(13):
        pose=Mesh()
        arc_staff.build(pose,room,key)
        wrap_deck(pose,radius)
        keys.append(pose)
    return keys[0].pack_motion(*keys[1:])


def _pack_steering(builder):
    if not callable(builder):
        raise ValueError('Expected a steering mesh builder')
    relaxed,pressed=Mesh(),Mesh()
    for pose,braced in ((relaxed,False),(pressed,True)):
        builder(pose,braced=braced)
        # Stage.intersect culls the rotating assembly around the hub.
        if pose.rotors or not len(pose.points) or np.linalg.norm(pose.points,axis=-1).max()>=.65:
            raise ValueError('Expected steering geometry within 65 cm of the hub')
    part,grip=relaxed.pack_motion(pressed)
    if part[2].ndim!=2 or part[2].shape[1]!=9:
        raise ValueError('Invalid steering materials')
    # The packed face buffer holds only the relaxed pose. A change in the
    # braced pose may still leave every bounding box unchanged.
    motion=(np.array([grip.start],dtype='<i4'),grip.keys[1])
    return part,grip,_fingerprint([part,motion])


def _pack_vehicle(mesh,axles):
    if list(mesh.rotors)!=axles:
        raise ValueError('Keep the existing two axle positions, radii and order')
    # Stage.intersect bounds the moving assembly before tracing any part.
    # Leave room for 10 cm of pitch and 6 cm of suspension travel.
    centre=np.array([0.,3.,1.42])
    if not len(mesh.points) or np.linalg.norm(mesh.points-centre,axis=-1).max()>=4.3:
        raise ValueError('Missing body or geometry outside traffic bounds')
    for (axle,height),rotor in mesh.rotors.items():
        limit=min(1.25,4.34-np.linalg.norm(centre-[0.,axle,height]))
        if not len(rotor.points) or np.linalg.norm(rotor.points,axis=-1).max()>=limit:
            raise ValueError('Missing wheels or geometry outside axle bounds')
    parts=[part.pack() for part in (mesh,*mesh.rotors.values())]
    if any(mat.ndim!=2 or mat.shape[1]!=9 or not len(faces) for _,faces,mat in parts):
        raise ValueError('Invalid vehicle materials or faces')
    return parts


class Motorway:
    drive=None

    def __init__(self,native=False,boulevard=False):
        self.boulevard=boulevard
        self.radius=arc.RADIUS if boulevard else RADIUS
        if native:
            from .native import Kernel, Resident
        else:
            from .gpu import Kernel, Resident
        source=(ROOT/'camera.hip').read_bytes()+b'\n'+(ROOT/'metropolis.hip').read_bytes()
        self.wet=True
        kernel=None
        try:
            if native:
                kernel=Kernel(source,b'metropolis')
                arrays,atlas=self._prepare()
            else:
                # Build the CPU geometry while HIPRTC compiles. The worker
                # never touches the device or GPU allocations.
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=1) as pool:
                    scene=pool.submit(self._prepare)
                    kernel=Kernel(source,b'metropolis')
                    arrays,atlas=scene.result()
            self.arrays=[Resident(data) for data in arrays]
            self.signs=Resident(atlas)
            self.kernel=kernel
        except BaseException:
            if kernel is not None:
                kernel.close()
            raise

    def _prepare(self):
        boulevard=self.boulevard
        models=[]
        self.offsets={}
        self.rotors={}
        self.stock_vehicles={}
        self.model_edits={}
        self.screen_lights=None
        if boulevard:
            from .marquees import atlas as color_atlas
            screens=color_atlas()
            self.screen_lights=screen_emitters(screens)
            from . import arc_deck, arc_right, shuttle
            self.indoor={}
            static=[('track',arc_deck.build),('steering',cabin.steering),
                    ('blocks',arc.buildings),('shuttle',shuttle.build),
                    ('couple',arc_right.couple),('service',None),('bookshop',None)]
        else:
            static=[('track',highway.build),('blocks',city.build),('bridge',railway.build),
                    ('commuter',commuter.build),('truck',truck.build)]
        for name,builder in static+[
                ('wiper',blade),('inside',cabin.build),('saloon',sedan.build),
                ('taxi',taxi.build),('van',van.build),('estate',estate.build)]:
            self.offsets[name]=tuple(sum(len(arr[i]) for arr in models) for i in range(3))
            if name in ('service','bookshop'):
                model,self.indoor[name]=_pack_staff(name,self.radius)
                models.append(model)
                self.rotors[name]=[]
                continue
            if name=='steering':
                model,self.grip,self.stock_steering=_pack_steering(builder)
                models.append(model)
                self.rotors[name]=[]
                continue
            mesh=Mesh()
            if name=='inside':
                builder(mesh,moving=True,boulevard=boulevard)
                if boulevard:
                    from .arc_trim import surround
                    from .mirrors import wing
                    surround(mesh)
                    wing(mesh)
            elif name=='track':
                local=builder(mesh)
                if boulevard:
                    self.luminaires=list(local)+list(arc.luminaires(mesh))
                else:
                    self.luminaires=list(lamps(mesh))+list(highway.shelter(mesh))
            elif name=='couple':
                builder(mesh,0)
            elif name=='saloon' and boulevard:
                builder(mesh,merging=True)
            else:
                builder(mesh)
            if name=='track':
                wrap_deck(mesh,self.radius)
            if name=='blocks':
                part,self.billboards,self.stock_buildings=_pack_buildings(mesh,self.radius,boulevard,self.screen_lights)
                self.occupied_rooms=mesh.occupied_rooms
                models.append(part)
            elif name=='couple':
                keys=[Mesh() for _ in range(3)]
                for phase,pose in enumerate(keys,1):
                    builder(pose,phase)
                model,self.walk=mesh.pack_motion(*keys)
                models.append(model)
            else:
                models.append(mesh.pack(spatial=boulevard and name=='track'))
            self.rotors[name]=list(mesh.rotors)
            vehicle=name in ('saloon','taxi','van','truck','estate')
            if vehicle and len(mesh.rotors)!=2:
                raise ValueError('The traffic accelerator requires two axles per vehicle')
            for axle,wheel in mesh.rotors.items():
                self.offsets[name,axle]=tuple(sum(len(part[i]) for part in models) for i in range(3))
                models.append(wheel.pack())
            if vehicle:
                self.stock_vehicles[name]=_fingerprint(models[-3:])
        # The boulevard supports different approach speeds and braking.
        speeds=range(145) if boulevard else sorted({kmh(shot_time(i+1)) for i in range(CITY_FRAMES)})
        for speed in speeds:
            mesh=Mesh()
            cabin.gauge(mesh,speed,boulevard=boulevard)
            self.offsets['gauge',speed]=tuple(sum(len(a[i]) for a in models) for i in range(3))
            models.append(mesh.pack())
        self.triangles=sum(len(arr[1]) for arr in models)
        arrays=[np.concatenate(parts) for parts in zip(*models)]
        atlas=signs.atlas()
        if boulevard:
            atlas=np.concatenate([atlas,screens])
        self.art_hash=hashlib.sha256(atlas).digest()
        return arrays,atlas

    def _replace_buildings(self,builder,before_commit=None):
        if not callable(builder):
            raise ValueError('Expected a building mesh builder')
        mesh=Mesh()
        builder(mesh)
        part,lights,stamp=_pack_buildings(mesh,self.radius,self.boulevard,getattr(self,"screen_lights",None))
        if not self._replace_parts(['blocks'],[part],stamp,self.stock_buildings,before_commit):
            return False
        self.billboards=lights
        self.occupied_rooms=mesh.occupied_rooms
        return True

    def _replace_steering(self,builder,before_commit=None):
        part,grip,stamp=_pack_steering(builder)
        if not self._replace_parts(['steering'],[part],stamp,self.stock_steering,before_commit):
            return False
        self.grip=grip
        return True

    def _replace_vehicle(self,name,builder,before_commit=None):
        if not isinstance(name,str) or name not in self.stock_vehicles or not callable(builder):
            raise ValueError('Expected an existing traffic model and a mesh builder')
        mesh=Mesh()
        builder(mesh)
        axles=self.rotors[name]
        parts=_pack_vehicle(mesh,axles)
        keys=[name]+[(name,axle) for axle in axles]
        return self._replace_parts(keys,parts,_fingerprint(parts),self.stock_vehicles[name],before_commit)

    def _replace_parts(self,keys,parts,stamp,stock,before_commit):
        name=keys[0]
        if self.model_edits.get(name,stock)==stamp:
            return False

        # BVH indices are local. Move the following models intact and update
        # their three base pointers, including any animated faces and gauges.
        first=self.offsets[name]
        tail=self.offsets[keys[-1]]
        end=min(p for p in self.offsets.values() if p[0]>tail[0])
        offsets=self.offsets.copy()
        cursor=first
        for key,part in zip(keys,parts):
            offsets[key]=cursor
            cursor=tuple(i+len(rows) for i,rows in zip(cursor,part))
        delta=tuple(i-j for i,j in zip(cursor,end))
        for key,pos in self.offsets.items():
            if pos[0]>=end[0]:
                offsets[key]=tuple(i+d for i,d in zip(pos,delta))
        # Instance offsets travel through the float32 camera interface.
        if any(src.shape[0]+d>2**24 for src,d in zip(self.arrays,delta)):
            raise ValueError("Scene exceeds exact float32 addressing")
        edits=self.model_edits.copy()
        if stamp==stock:
            edits.pop(name)
        else:
            edits[name]=stamp
        # Commit only after every allocation and transfer succeeds.
        arrays=[]
        for src,i,j,group in zip(self.arrays,first,end,zip(*parts)):
            if isinstance(src,np.ndarray):
                arrays.append(np.concatenate((src[:i],*group,src[j:])))
            else:
                arrays.append(src.with_rows(i,j,np.concatenate(group)))
        if before_commit is not None:
            before_commit()
        self.arrays,self.offsets,self.model_edits=arrays,offsets,edits
        self.triangles+=delta[1]
        return True

    def setup(self,frame,*,exterior=False):
        t=shot_time(frame,self.boulevard)
        state=self.drive[frame-1] if self.drive is not None else None
        distance,velocity=ego(t) if state is None else (state.distance,state.speed)
        radius=self.radius
        objects=[]
        lights=[(*curve(l[0],l[1]-distance,radius),*l[2:]) for l in self.luminaires
                if -27<l[1]-distance<120]
        for x,station,z,r,g,b,size,kind in self.billboards:
            s=station-distance
            if -28<s<94 and z<26:
                fade=min((s+28)*.1,(94-s)/14,1.) if self.boulevard else 1.
                fade=fade*fade*(3.-2.*fade)
                lights.append((*curve(x,s,radius),z,r*fade,g*fade,b*fade,size,kind))
        # Static lamps have zero velocity. Move vehicle lamps at the same
        # shutter instant as the corresponding body, even at close range.
        lights=[(*lamp,0.,0.) for lamp in lights]
        def place(model,x,d,speed=0,paint=-1,yaw=0,pitch=0,lift=0,lateral=0):
            objects.append((*self.offsets[model],x,d,lift,cos(yaw),sin(yaw),pitch,speed,lateral,paint))
        if exterior:
            if self.wet or not self.boulevard:
                raise ValueError("Exterior rig requires the boulevard with clear glass")
            # Swap the close-up dashboard, gauge and steering inserts for an
            # exterior body and its two spinning axles. The street moves to
            # the steering slot, keeping the lead sedan at instance three.
            place('estate',-.39,-2.49,velocity,paint=2)
            for axle,wheel in self.rotors['estate']:
                objects.append((*self.offsets['estate',(axle,wheel)],-.39,axle-2.49,wheel,
                                -distance/wheel,-velocity/wheel,0.,velocity,0.,-2))
        else:
            place('inside',0,0,velocity)
            place(('gauge',round(velocity*3.6)),0,0,velocity)
        # Rotate the fixed world into the car's tangent frame about the
        # common centre of curvature. The glass stays in vehicle coordinates.
        theta=distance/radius
        tx,ty=curve(0,-distance,radius)
        if not exterior:
            place('track',tx,ty,yaw=theta)
        # Independent lane offsets, steering corrections, wheel and body response.
        for index,traffic in enumerate(self._traffic(t)):
            model,paint,lane,s,ds,cross,travel,speed,decel,braking=traffic
            wheel_speed=speed
            x,y=curve(lane,s-distance,radius)
            turn=(s-distance)/radius
            if self.boulevard:
                speed=ds*(1-lane/radius)
            vy=speed*cos(turn)-cross*sin(turn)
            vx=speed*sin(turn)+cross*cos(turn)
            yaw=-turn-2.27/radius-cross/speed
            pitch=-.00347*decel
            rear,front=sorted(a for a,_ in self.rotors[model])
            pitch+=.0024*joint(s+front)-.00182*joint(s+rear)
            lift=.0041*joint(s+rear)-(front+rear)*.5*pitch
            # The fractional part of the paint slot carries lamp intensity / 2.
            place(model,x,y,vy,paint+.5*braking,yaw,pitch,lift,vx)
            for axle,wheel_radius in self.rotors[model]:
                # Spin about the axle; the wheels remain in contact while the body pitches.
                spin=-wheel_speed/wheel_radius
                objects.append((*self.offsets[model,(axle,wheel_radius)],x-axle*sin(yaw),y+axle*cos(yaw),wheel_radius,
                                -travel/wheel_radius,spin,yaw,vy,vx,-2))
            if 0<y<55 or (self.boulevard and index==0 and -20<y<=0):
                dx,z=dict(truck=(.756,.756),taxi=(.717,1.128),saloon=(.635,.82),van=(.694,1.056),estate=(.701,.935))[model]
                for sign in (-1,1):
                    lights.append((x+sign*dx*cos(yaw),y-.025+sign*dx*sin(yaw),z+lift,
                                   1.7+5.7*braking,.033+.088*braking,.009,.192,0,vx,vy))
                if self.boulevard and index==0 and arc.indicator(t)>0.:
                    blink=arc.indicator(t)
                    lights.append((x-.74*cos(yaw)-.087*sin(yaw),y-.74*sin(yaw)+.087*cos(yaw),
                                   .804+lift,6.7*blink,1.55*blink,.031*blink,.145,0,vx,vy))
                gain=(1.,.74,.91,.8,.82,.71,.75,.88,.72,.76)[index]
                if self.boulevard and model in ('taxi','saloon'):
                    # Split the flux between projectors just outside the
                    # lens covers. Each source follows the pitching bonnet.
                    dx,reach,z=(.651,4.315,.701) if model=='taxi' else (.675,4.738,.694)
                    power=31.5*gain
                    for side in (-dx,dx):
                        lights.append((x+side*cos(yaw)-reach*sin(yaw),y+side*sin(yaw)+reach*cos(yaw),
                                       z+lift+reach*pitch,.77*power,.89*power,power,.092,5.+yaw,vx,vy))
                else:
                    reach=front+(.97 if model!='truck' else 1.32)
                    tint=(1.,.77,.52) if index in (1,4,6,8) else (.77,.89,1.)
                    lights.append((x-sin(yaw)*reach,y+cos(yaw)*reach,.79 if model=='truck' else .63,
                                   *(np.asarray(tint)*63.*gain),.57,5.+yaw,vx,vy))
        if self.boulevard:
            from .arc_deck import crossing
            bx,by,z,angle,slope,vx,vy=crossing(t,distance,radius)
            place('shuttle',bx,by,vy,-4,angle,slope,z,vx)
            x,y,z,yaw,vx,vy=pedestrians(t,distance,radius)
            place('couple',x,y,vy,yaw=yaw,lift=z,lateral=vx)
            if self.occupied_rooms:
                for room in self.indoor:
                    place(room,tx,ty,yaw=theta)
        else:
            # A rigid crossing in the instantaneous vehicle frame.
            bx,by=curve(0,railway.CHAINAGE-distance)
            angle=railway.SKEW-(railway.CHAINAGE-distance)/radius
            place('bridge',bx,by,yaw=angle)
            # The rails do not share the circular deformation of the roadway.
            for along in railway.train(t):
                place('commuter',bx+along*cos(angle),by+along*sin(angle),
                      speed=railway.SPEED*sin(angle),yaw=angle,lift=railway.TOP,
                      lateral=railway.SPEED*cos(angle))
            for along in (-4.26,3.61):
                lights.append((bx+along*cos(angle),by+along*sin(angle),6.284,14.,23.,19.,.63,1,0.,0.))
        if self.wet:
            phase=(t-.46)%1.43
            q=phase/.63 if phase<.63 else max(0,(1.29-phase)/.66)
            a=.056+.755*(1-cos(np.pi*q))
            omega=.755*np.pi*sin(np.pi*q)/(.63 if phase<.63 else -.66)
            for pivot in (.55,-.08):
                objects.append((*self.offsets['wiper'],pivot,1.116283,.734929,a,omega,0,velocity,0,-3))
        if exterior:
            place('track',tx,ty,yaw=theta)
        elif self.boulevard:
            # Use the same curve for placement and for shutter-time motion.
            angle=steering_angle(t,radius)
            rate=(steering_angle(t+.001,radius)-steering_angle(t-.001,radius))*500
            if state is not None:
                angle,rate=state.steering,state.rate
            objects.append((*self.offsets['steering'],*cabin.STEERING_CENTER,
                            angle,rate,0,velocity,0,-5))
        place('blocks',tx,ty,yaw=theta)
        for sign in (-1,1):
            lights.append((-.28+sign*.7,2.34,.68,22.,24.,26.,.158,2,0.,velocity))
        objects,lights=np.asarray(objects,'f'),np.asarray(lights,'f')
        if state is not None:
            # Geometry lives in the road tangent frame. Keep the cabin, glass
            # and ego lights fixed to the car and move the whole street once.
            from .drive import to_vehicle
            to_vehicle(objects,lights,state)
        return objects,lights,distance

    def _traffic(self,t):
        if self.boulevard:
            yield from arc.traffic(t)
            return
        radius=self.radius
        for index,(center,start,v,model,paint,drift,freq,phase) in enumerate([
            (-.46,14.42,22.71,'saloon',0,.269,1.21,-.64),
            (-3.80,11.52,20.84,'truck',0,.084,1.11,1.36),
            (3.21,18.76,27.24,'taxi',0,.141,1.17,2.19),
            (-.14,36.1,21.14,'van',0,.12,.82,.40),
            (-3.75,28.8,22.58,'estate',0,.19,.84,2.3),
            (3.36,45.6,24.93,'estate',2,.21,1.34,-1.37),
            (-.53,59,21.8,'saloon',2,.14,.85,1.14),
            (-3.59,65,21.5,'van',0,.13,.95,-.25),
            (3.22,81,24.75,'saloon',0,.157,1.15,.9),
            (-.46,89,23.87,'truck',0,.097,1.08,-1.14)]):
            # A turn on the outside lane covers more distance per degree.
            lane=center+drift*sin(t*freq+phase)
            cross=drift*freq*cos(t*freq+phase)
            # A van upstream eases off first. The sedan reacts, then the viewer.
            onset,decel={3:(1.15,2.51),0:(1.86,3.49)}.get(index,(float('inf'),0.))
            lag=t-onset
            lost,slower=stop_distance(lag,decel,.187)
            s=start+(v*t-lost)*radius/(radius-center)
            speed=v-slower
            yield (model,paint,lane,s,speed*radius/(radius-center),cross,v*t-lost,speed,
                   decel*smooth(lag,0,.239),smooth(lag,0,.071))

    def clay_image(self,frame,h,lens=1.,spp=None):
        """Return a lens-matched RGB8 proof without lighting, blur or sensor noise."""
        from .sensor import maps
        rgb,_,_=self.render(frame,h,spp=spp,lens=lens,clay=True)
        coords,_=maps(h)
        clay=cv.remap(rgb,*coords[1],cv.INTER_LINEAR)
        return np.clip(clay*255,0,255).astype(np.uint8)

    def render(self,frame,h,spp=None,road=1.,lens=1.,clay=False,*,width=None,road_pass=None,look=None,view=None):
        """Trace a new view. Lens scales the focal length before ray generation."""
        # Four host uniforms follow the boulevard's two motion vectors.
        # Keep the expressway's shorter parameter block unchanged.
        if look is not None and (not self.boulevard or not isinstance(look, (tuple,list))
                                 or len(look)!=4 or any(type(x) not in (float,int) or not 0<=x<=2 for x in look)):
            raise ValueError("A boulevard look needs four multipliers from 0 to 2")
        probe=0
        if road_pass is not None:
            from . import ROAD_PASSES
            if self.wet or clay or not isinstance(road_pass,str) or road_pass not in ROAD_PASSES:
                raise ValueError("A valid road pass requires clear glass and shaded geometry")
            probe=ROAD_PASSES.index(road_pass)+1
        if not .92<=lens<=1.23:
            raise ValueError("Lens must be between 0.92 and 1.23")
        if view is not None and self.drive is not None:
            raise ValueError("Motion trials require the driver camera")
        if view is not None and (self.wet or not self.boulevard or not isinstance(view,CityView)):
            raise ValueError("CityView requires the boulevard with clear glass")
        cam=view._camera(frame,h) if view is not None else camera(frame,h,self.boulevard)
        if width is not None:
            if type(width) is not int or not 1<=width<=2*h:
                raise ValueError("Expected a positive film width up to twice the height")
            cam[0]=width
        cam[15]*=lens
        exterior=view is not None and view.exterior
        objects,lights,y=self.setup(frame,exterior=True) if exterior else self.setup(frame)
        t=shot_time(frame,self.boulevard)
        state=self.drive[frame-1] if self.drive is not None else None
        velocity=ego(t)[1] if state is None else state.speed
        if self.boulevard:
            from .arc_staff import phase
            self.walk.apply(self.arrays[1],self.offsets['couple'][1],t/.30)
            if self.occupied_rooms:
                for room,poses in self.indoor.items():
                    poses.apply(self.arrays[1],self.offsets[room][1],phase(frame,room))
            if not exterior:
                self.grip.apply(self.arrays[1],self.offsets['steering'][1],grip_pressure(t))
            motion=(view._motion(velocity,self.radius) if view is not None else
                    shutter_motion(frame,h,velocity,self.radius))
            if state is not None:
                from .drive import suspension
                suspension(cam,motion,state)
            omega=np.cross(motion[:3],cam[12:15])
        else:
            omega=(camera(frame+.02,h)[12:15]-camera(frame-.02,h)[12:15])*600
        exposure=.0102
        if self.boulevard:
            # The tracking rig integrates half a frame at 24 fps. The
            # driver's shorter exposure lengthens during the mirror check.
            # Readout stays at 3.9 ms regardless of integration time.
            shade=smooth(t,-3.68,-3.02)-smooth(t,-2.24,-1.57)
            exposure=1./48 if exterior else .009108+.00297*shade
        pan=np.dot(omega,cam[6:9])+(0. if self.boulevard else velocity/self.radius)
        p=np.r_[cam,np.array([len(objects),len(lights),y,0,exposure,float(clay),road,self.radius,velocity,pan,
                                np.dot(omega,cam[9:12]),arc.indicator(t) if self.boulevard else 0.],'f')]
        if self.boulevard:
            # cam[30] is the rear axle station. Thirteen (lateral, age)
            # pairs cover the previous 24 m, including the current contact.
            rear=min(a for a,_ in self.rotors['saloon'])
            p=np.concatenate((p,np.asarray(arc.rear_track(t,rear),'f'),motion,
                              np.asarray(look if look is not None else (1.,1.,1.,1.),'f'),
                              np.asarray((state.lateral,cos(state.yaw),sin(state.yaw)) if state
                                         else (0.,1.,0.),'f')))
        w=int(cam[0])
        # Slot 16 is private to the city trace here. The post pass uses the original cam.
        p[16]=probe
        samples=spp or {MOTION_HEIGHT:2,640:5,1280:10,1920:16}[h]
        result=self.kernel.accumulate(np.empty((h,w,4),'f'),*self.arrays,objects,
                                      self.signs,lights,p,samples=samples)
        result/=samples
        # Check all four float channels in place. A full boolean mask would
        # commit another 7.9 MiB while the previous frame is being developed.
        if not cv.checkRange(result)[0]:
            raise RuntimeError('Non-finite city radiance')
        # The fourth channel is distance. Copy the lanes without rescaling.
        image=cv.cvtColor(result,cv.COLOR_RGBA2RGB)
        depth=cv.extractChannel(result,3)
        if self.boulevard:
            cam=np.append(cam,np.float32(self.radius))
            if state is not None:
                cam=np.append(cam,np.asarray([y,velocity,state.travel,state.yaw],'f'))
        return image,depth,cam
