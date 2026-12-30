"""Deterministic rigid-body motion for Studio shots. No image or file I/O."""
from math import sqrt
from time import perf_counter

import numpy as np

from . import tracks
from .stage import number

_FIELDS = {"mass","velocity","angular_velocity","friction","restitution","size","radius"}
_UP = np.array([0.,0.,1.])


def _triple(value, name, low, high):
    if not isinstance(value,(list,tuple)) or len(value)!=3:
        raise ValueError(f"Expected XYZ triple for {name}")
    return np.array([number(x,low,high,name) for x in value],dtype=float)


def _cross(a,b):
    x,y,z = a
    i,j,k = b
    return np.array([y*k-z*j,z*i-x*k,x*j-y*i])


def _advance(r,omega,dt):
    """Exponential map for world-space spin. R maps local vectors into world."""
    x,y,z = (omega*dt).T
    k = np.zeros_like(r)
    k[:,0,1],k[:,0,2],k[:,1,2] = -z,y,-x
    k -= k.transpose(0,2,1).copy()
    angle = np.linalg.norm(omega,axis=1)[:,None,None]*dt/np.pi
    return r + (np.sinc(angle)*k + .5*np.sinc(.5*angle)**2*(k@k)) @ r


def _angles(r,previous):
    """Choose the nearest of the two equivalent XYZ decompositions."""
    x = np.arctan2(r[:,2,1],r[:,2,2])
    y = np.arcsin((-r[:,2,0]).clip(-1.,1.))
    z = np.arctan2(r[:,1,0],r[:,0,0])
    locked = np.abs(np.cos(y))<1.e-7
    x[locked] = np.radians(previous[locked,0])
    z[locked] = np.arctan2(-r[locked,0,1],r[locked,1,1])+np.sign(y[locked])*x[locked]
    direct = np.degrees(np.column_stack((x,y,z)))
    other = direct*(1,-1,1)+180.
    a,b = [(t-previous+180.)%360.-180. for t in (direct,other)]
    return previous + np.where((a*a).sum(axis=1)[:,None] <= (b*b).sum(axis=1)[:,None],a,b)


class _World:
    def __init__(self,document,bodies,frames,start):
        objects = document.get("objects")
        if not isinstance(objects,dict) or not isinstance(bodies,dict) or not 1<=len(bodies)<=64:
            raise ValueError("Select 1..64 scene objects in bodies")
        if any(type(k) is not str or k not in objects for k in bodies):
            raise ValueError("Unknown body name")
        self.names = sorted(bodies)
        count = len(bodies)
        # The final slot represents the fixed horizontal plane.
        self.inv = np.zeros(count+1)
        self.diag = np.zeros((count+1,3))
        self.v = np.zeros((count+1,3))
        self.w = self.v.copy()
        self.half = self.v.copy()
        self.radius = np.zeros(count+1)
        self.bounce = np.ones(count+1)
        self.friction = np.ones(count+1)
        self.path = np.empty((frames,count,7))
        self.box = np.zeros(count,dtype=bool)
        self.vertices = {}
        for i,name in enumerate(self.names):
            obj,body = objects[name],bodies[name]
            if not isinstance(body,dict) or body.keys()-_FIELDS:
                raise ValueError(f"Invalid body options for {name}")
            if not isinstance(obj,dict) or "parent" in obj:
                raise ValueError(f"Use a root object as collider for {name}")
            channels = tracks._channels(obj,tracks._OBJECT,frames,"objects."+name)
            path = self.path[:,i]
            path[:,:3] = channels["position"]
            path[:,3:6] = channels["rotation"]
            path[:,6] = channels["scale"]
            scale = path[start,6]
            if np.any(path[start:,6]!=scale):
                raise ValueError(f"Scale must be fixed after launch for {name}")
            mass = number(body.get("mass",1.),0.,1.e6,"mass")
            self.bounce[i] = number(body.get("restitution",.35),0.,1.,"restitution")
            self.friction[i] = number(body.get("friction",.5),0.,2.,"friction")
            self.v[i] = _triple(body.get("velocity",[0]*3),"velocity",-1.e4,1.e4)
            self.w[i] = np.radians(_triple(body.get("angular_velocity",[0]*3),
                                            "angular_velocity",-3600.,3600.))
            if mass:
                self.inv[i] = 1./number(mass,1.e-8,1.e6,"mass")
            elif self.v[i].any() or self.w[i].any() or np.any(path[start:]!=path[start]):
                raise ValueError(f"Static object {name} must stay fixed")
            if "size" in body and "radius" in body:
                raise ValueError("Choose either radius or size for a collider")
            if "size" in body or ("radius" not in body and obj.get("shape")=="box"):
                self.box[i] = True
                dim = _triple(body.get("size",obj.get("size")),"size",1.e-6,1.e6)*scale
                self.half[i] = dim*.5
                self.diag[i] = 12.*self.inv[i]/(np.roll(dim,1)**2+np.roll(dim,2)**2)
            else:
                radius = body.get("radius")
                if "radius" not in body and obj.get("shape") in ("rock","sphere"):
                    radius = obj.get("radius")
                    if radius is None and "radii" in obj:
                        radius = _triple(obj["radii"],"radii",1.e-6,1.e6).max().item()
                self.radius[i] = number(radius,1.e-6,1.e6,"radius or size for "+name)*scale
                self.diag[i] = 2.5*self.inv[i]/self.radius[i]**2
                vertices = obj.get("vertices")
                if (mass and obj.get("shape")=="mesh" and isinstance(vertices,list)
                        and 0<len(vertices)<=4096):
                    self.vertices[i] = scale*np.array([
                        _triple(v,"vertices",-1.e6,1.e6) for v in vertices
                    ])
        self.dynamic = np.flatnonzero(self.inv)
        if not len(self.dynamic):
            raise ValueError("Need at least one body with positive mass")
        self.p = self.path[start,:,:3].copy()
        self.r = tracks._rotate(self.path[start,:,3:6])
        a,b = np.triu_indices(count,1)
        keep = self.inv[a]+self.inv[b]>0.
        self.pairs = a[keep],b[keep]
        self.contacts = set()
        self.events = []
        self.impacts = self.coarse_steps = 0
        self.depth = 0.

    def _support(self,i,normal):
        # Select the centre of the supporting face/edge for aligned contacts.
        axis = self.r[i].T @ normal
        return self.r[i] @ (self.half[i]*np.sign(axis)*(np.abs(axis)>1.e-6))

    def _boxes(self,a,b,delta):
        # The 6 face normals and 9 edge cross products are the separating
        # axis candidates for a pair of oriented cuboids.
        x,y = self.r[a],self.r[b]
        edges = np.cross(x.T[:,None],y.T).reshape(-1,3)
        length = np.linalg.norm(edges,axis=1)
        valid = length>1.e-7
        axes = np.vstack((x.T,y.T,edges[valid]/length[valid,None]))
        distance = axes @ delta
        overlap = np.abs(axes @ x) @ self.half[a] + np.abs(axes @ y) @ self.half[b] - abs(distance)
        k = overlap.argmin()
        if overlap[k]<=0:
            return None
        n = axes[k] if distance[k]>=0 else -axes[k]
        # Project from the smaller face to avoid applying an impulse at
        # the centre of a large support platform far outside the moving box.
        if self.half[a].sum() <= self.half[b].sum():
            point = self.p[a]+self._support(a,-n)
        else:
            point = self.p[b]+self._support(b,n)
        return n,overlap[k],point

    def _overlap(self,a,b):
        d = self.p[a]-self.p[b]
        if self.box[a]:
            return self._boxes(a,b,d)
        if self.box[b]:
            h = self.half[b]
            q = self.r[b].T @ d
            d = self.r[b] @ (q-q.clip(-h,h))
            if not d.any():
                # Sphere centre inside a solid. Exit through the nearest face.
                i = (h-abs(q)).argmin()
                n = self.r[b,:,i]*(1. if q[i]>=0 else -1.)
                return n,self.radius[a]+h[i]-abs(q[i]),self.p[a]-n*self.radius[a]
        gap = sqrt(d@d)
        depth = self.radius[a]+self.radius[b]-gap
        if depth<=0:
            return None
        n = d/gap if gap>1.e-12 else np.array([1.,0.,0.])
        return n,depth,self.p[a]-n*self.radius[a]

    def _contact(self,a,b,n,depth,point):
        # Relative speed at the contact, including the two spinning surfaces.
        ra = point-self.p[a]
        rb = point-self.p[b] if b>=0 else np.zeros(3)
        inv = self.inv[a]+self.inv[b]
        rel = self.v[a]+_cross(self.w[a],ra)-self.v[b]-_cross(self.w[b],rb)
        speed = float(-n@rel)
        self.depth = max(self.depth,float(depth))
        self.active.add((a,b))
        if (a,b) not in self.contacts and (a,b) not in self.logged:
            self.logged.add((a,b))
            self.impacts += 1
            if len(self.events)<24:
                self.events.append(dict(frame=self.frame,a=self.names[a],
                                        b=self.names[b] if b>=0 else None,speed=max(0.,speed)))
        correction = n*(depth/inv)
        self.p[a] += correction*self.inv[a]
        if b>=0:
            self.p[b] -= correction*self.inv[b]
        if speed<=0:
            return

        def impulse(direction, demand, maximum):
            # Inverse effective mass includes the angular leverage of an
            # off-centre impact. Static colliders have zero inverse inertia.
            x,y = _cross(ra,direction),_cross(rb,direction)
            u,v = self.inertia[a]@x,self.inertia[b]@y
            j = min(maximum,demand/(inv+x@u+y@v))
            self.v[a] += direction*(j*self.inv[a])
            self.w[a] += u*j
            if b>=0:
                self.v[b] -= direction*(j*self.inv[b])
                self.w[b] -= v*j
            return j

        bounce = min(self.bounce[a],self.bounce[b]) if speed>self.threshold else 0.
        hit = impulse(n,(1.+bounce)*speed,float("inf"))
        mu = self.friction[a] if b<0 else sqrt(self.friction[a]*self.friction[b])
        if mu>0:
            rel = self.v[a]+_cross(self.w[a],ra)-self.v[b]-_cross(self.w[b],rb)
            tangent = n*(n@rel)-rel
            slip = sqrt(tangent@tangent)
            if slip>1.e-10:
                impulse(tangent/slip,slip,mu*hit)

    def step(self,g,dt,floor):
        dyn = self.dynamic
        # Measure travel before impulses can stop a fast body at contact.
        travel = dt*(self.v[dyn]+.5*dt*g)
        self.coarse_steps += int((np.linalg.norm(travel,axis=1)>self.width[dyn]).any())
        self.p[dyn] += travel
        self.v[dyn] += dt*g
        self.r = _advance(self.r,self.w[:-1],dt)
        self.inertia = np.zeros((len(self.names)+1,3,3))
        self.inertia[:-1] = (self.r*self.diag[:-1,None,:]) @ self.r.transpose(0,2,1)
        extent = np.abs(self.r) @ self.half[:-1,:,None]
        extent = extent[:,:,0]+self.radius[:-1,None]
        # Irregular shards use a cheap proxy for pairs. Their lowest vertex
        # provides the floor distance and lever arm once per orientation.
        bottom = extent[:,2].copy()
        heights = {}
        if floor is not None:
            for i,vertices in self.vertices.items():
                heights[i] = vertices @ self.r[i,2]
                bottom[i] = -heights[i].min()
        self.active,self.logged = set(),set()
        # Repeat for contact chains (e.g. a ball on another ball).
        x,y = self.pairs
        for _ in range(3):
            if len(x):
                candidates = np.flatnonzero((abs(self.p[x]-self.p[y])<extent[x]+extent[y]).all(axis=1))
                for index in candidates:
                    a,b = x[index],y[index]
                    if self.box[a] and not self.box[b]:
                        a,b = b,a
                    contact = self._overlap(a,b)
                    if contact is not None:
                        self._contact(a,b,*contact)
            if floor is not None:
                depth = floor+bottom-self.p[:,2]
                for i in dyn[depth[dyn]>0.]:
                    if i in self.vertices:
                        touching = self.vertices[i][heights[i] <= -bottom[i]+1.e-9]
                        arm = self.r[i] @ touching.mean(axis=0)
                    else:
                        arm = self._support(i,-_UP) if self.box[i] else -_UP*self.radius[i]
                    self._contact(i,-1,_UP,depth[i],self.p[i]+arm)
            if not self.active or all(b<0 for _,b in self.active):
                break
        self.contacts = self.active


def bake(document, *, bodies, gravity=(0.,0.,-9.81), floor=0., substeps=8, start_frame=1):
    """Return (Studio merge patch, diagnostic summary) without editing the input.

    Only the named objects participate. A zero mass marks a fixed obstacle.
    Initial angular velocities are world-axis degrees per second. See docs/physics.md.
    """
    t = perf_counter()
    if not isinstance(document,dict):
        raise ValueError("Expected a scene document")
    frames = number(document.get("frames",96),3,2400,"frames",True)
    start = number(start_frame,1,frames-1,"start_frame",True)-1
    substeps = number(substeps,1,32,"substeps",True)
    g = _triple(gravity,"gravity",-1.e4,1.e4)
    if floor is not None:
        number(floor,-1.e7,1.e7,"floor")
    world = _World(document,bodies,frames,start)
    dt = 1./(tracks._FPS*substeps)
    world.width = world.half[:-1].min(axis=1)+world.radius[:-1]
    world.threshold = max(.05,1.5*np.linalg.norm(g)*dt)
    for i in range(start+1,frames):
        world.frame = i+1
        for _ in range(substeps):
            world.step(g,dt,floor)
        world.path[i,:,:3] = world.p
        world.path[i,:,3:6] = _angles(world.r,world.path[i-1,:,3:6])
    if not (abs(world.path[:,:,:6])<=1.e7).all():
        raise ValueError("Simulated pose outside scene transform limits")
    edits = {}
    for i in world.dynamic:
        name = world.names[i]
        poses = world.path[:,i]
        animated_scale = (poses[:,6]!=document["objects"][name].get("scale",1.)).any()
        keys = []
        for f,row in enumerate(poses,1):
            key = dict(frame=f,position=row[:3].tolist(),rotation=row[3:6].tolist())
            if animated_scale:
                key["scale"] = float(row[6])
            keys.append(key)
        edits[name] = dict(keys=keys)
    stats = dict(frames=frames,substeps=substeps,start_frame=start_frame,dynamic=len(edits),
                 static=len(bodies)-len(edits),contacts=world.impacts,events=world.events,
                 max_overlap_m=world.depth,coarse_steps=world.coarse_steps,
                 ms=round(1000*(perf_counter()-t),2))
    return dict(objects=edits),stats
