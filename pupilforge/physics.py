"""Deterministic rigid-body motion for Studio shots. No image or file I/O."""
from math import sqrt
from time import perf_counter

import numpy as np

from . import tracks
from .stage import number

_FIELDS = {"mass","velocity","angular_velocity","friction","restitution","size","radius"}
_UP = np.array([0.,0.,1.])
# Bound the extra work for a dense cloud or a ball trapped in a narrow gap.
_HITS_PER_STEP = 8
_QUERIES_PER_STEP = 128
_QUERIES_PER_BAKE = 65_536
_APPROACH_LIMIT = 20


def _crossing(distance, speed, acceleration):
    """First inward root of d + v*t + a*t²/2, or infinity if separating."""
    if speed >= 0. and acceleration >= 0.:
        return float("inf")
    disc = speed*speed - 2.*distance*acceleration
    if disc <= 0.:
        return float("inf")
    # Rationalized quadratic for fast arrivals from a very small distance.
    root = sqrt(disc)
    if speed < 0.:
        return 2.*distance/(root-speed)
    return (root+speed)/-acceleration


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
        # Sphere first for sphere/box pairs. Box/box uses discrete SAT.
        keep &= ~(self.box[a] & self.box[b])
        a,b = a[keep],b[keep]
        self.sweep_pairs = np.where(self.box[a],b,a),np.where(self.box[a],a,b)
        self.reach = np.linalg.norm(self.half[:-1],axis=1)
        self.plane_bodies = [i for i in self.dynamic if not self.box[i] and i not in self.vertices]
        self.ccd_hits = self.ccd_queries = self.ccd_limited_steps = 0
        self.ccd_held_s = 0.
        self.accel = np.zeros_like(self.p)
        self.inertia = np.zeros((count+1,3,3))
        self.contacts = set()
        self.events = []
        self.impacts = self.coarse_steps = 0
        self.depth = 0.

    def _support(self,i,normal):
        # Select the centre of the supporting face/edge for aligned contacts.
        axis = self.r[i].T @ normal
        # Transfer the centre of support continuously across a nearly flat
        # face. A hard sign switch here rocks resting blocks between corners.
        return self.r[i] @ (self.half[i]*np.clip(axis/.01,-1.,1.))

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

    def _rest_floor(self,i):
        """Approximate a slow flat contact by a pressure patch on the plane."""
        up = self.r[i,2]
        axis = abs(up).argmax()
        if abs(up[axis]) < .99995:
            return False
        v,w = self.v[i],self.w[i]
        # Preserve rising motion, real rebounds, fast rocking and tipping.
        if not -min(.25,2*self.threshold) <= v[2] <= 0.:
            return False
        if sqrt(w[:2]@w[:2])*self.reach[i] > .1:
            return False
        half = self.half[i]
        face = np.delete(half,axis)
        mu = self.friction[i]
        if mu*half[axis] > min(face) and np.linalg.norm(v[:2]) > .05:
            return False

        # Align the nearest face by the shortest arc, retaining yaw. Correct
        # the origin by the lost support height to keep the face flush.
        column = self.r[i,:,axis]*np.sign(up[axis])
        x,y,z = column
        tilt = np.array([[0.,0.,-x],[0.,0.,-y],[x,y,0.]])
        self.p[i,2] += half[axis]-abs(up)@half
        self.r[i] += (tilt + (tilt@tilt)/(1.+z)) @ self.r[i]
        self.inertia[i] = (self.r[i]*self.diag[i]) @ self.r[i].T
        # Combine sliding and twist in the same Coulomb budget. The mean
        # square face radius is (hx²+hy²)/3 for a uniform rectangle.
        r2 = (face@face)/3.
        slip = sqrt(v[:2]@v[:2]+r2*w[2]*w[2])
        if slip:
            fraction = max(0.,1.+mu*v[2]/slip)
            v[:2] *= fraction
            w[2] *= fraction
        v[2] = 0.
        w[:2] = 0.
        return True

    def _contact(self,a,b,n,depth,point,*,arrival=False):
        # Relative speed at the contact, including the two spinning surfaces.
        ra = point-self.p[a]
        rb = point-self.p[b] if b>=0 else np.zeros(3)
        inv = self.inv[a]+self.inv[b]
        rel = self.v[a]+_cross(self.w[a],ra)-self.v[b]-_cross(self.w[b],rb)
        speed = float(-n@rel)
        self.depth = max(self.depth,float(depth))
        self.active.add((a,b))
        if arrival or ((a,b) not in self.contacts and (a,b) not in self.logged):
            self.logged.add((a,b))
            self.impacts += 1
            if len(self.events)<24:
                self.events.append(dict(frame=self.frame,time_s=float(self.time),a=self.names[a],
                                        b=self.names[b] if b>=0 else None,speed=max(0.,speed)))
        correction = n*(depth/inv)
        self.p[a] += correction*self.inv[a]
        if b>=0:
            self.p[b] -= correction*self.inv[b]
        elif self.box[a] and self._rest_floor(a):
            return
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

        threshold = .05 if arrival else self.threshold
        bounce = min(self.bounce[a],self.bounce[b]) if speed>threshold else 0.
        hit = impulse(n,(1.+bounce)*speed,float("inf"))
        mu = self.friction[a] if b<0 else sqrt(self.friction[a]*self.friction[b])
        if mu>0:
            rel = self.v[a]+_cross(self.w[a],ra)-self.v[b]-_cross(self.w[b],rb)
            tangent = n*(n@rel)-rel
            slip = sqrt(tangent@tangent)
            if slip>1.e-10:
                impulse(tangent/slip,slip,mu*hit)

    def _sweep_pair(self,a,b,limit):
        """Find contact with a swept sphere using conservative advancement.

        The nearest point supplies a separating plane. The sphere cannot touch
        sooner than its accelerated path reaches that plane. For a moving box,
        bound rotation toward the plane by its maximum corner speed. Recompute
        the plane at each proposed arrival, including rounded edge/corner hits.
        """
        offset = self.p[a]-self.p[b]
        velocity = self.v[a]-self.v[b]
        accel = self.accel[a]-self.accel[b]
        radius = self.radius[a]+self.radius[b]
        tol = max(1.e-12,1.e-8*radius)
        box = self.box[b]
        spin = self.w[b]
        rotation_bound = sqrt(spin@spin)*self.reach[b] if box else 0.
        t = 0.
        for _ in range(_APPROACH_LIMIT):
            delta = offset + t*(velocity+.5*t*accel)
            if box:
                basis = self.r[b]
                if t and rotation_bound:
                    basis = _advance(basis[None],spin[None],t)[0]
                local = basis.T @ delta
                arm = basis @ local.clip(-self.half[b],self.half[b])
                delta -= arm
            distance = sqrt(delta@delta)
            gap = distance-radius
            if gap < -tol or distance == 0.:
                # Overlap at the start belongs to the penetration solver.
                return None
            n = delta/distance
            speed = n@(velocity+t*accel)
            if gap <= tol:
                if rotation_bound:
                    speed -= n@_cross(spin,arm)
                if speed < -1.e-7:
                    return t,n
                # At tangency a new parabola can leave and re-enter a thin
                # static surface within the very same substep. At rest,
                # split before gravity alone moves half a radius through it.
                if not t and not rotation_bound and n@accel < 0.:
                    pull = -n@accel
                    if speed > 1.e-7:
                        t = 2.*speed/pull
                        if t<=limit:
                            continue
                    elif pull*limit*limit > radius:
                        return sqrt(radius/pull),None
                return None
            t += _crossing(gap,speed-rotation_bound,n@accel)
            if t>limit:
                return None
        self.limited = True
        return None

    def _next_hit(self,dt,floor):
        first = None
        if floor is not None:
            for i in self.plane_bodies:
                gap = self.p[i,2]-floor-self.radius[i]
                vz,gz = self.v[i,2],self.accel[i,2]
                if gap > dt*(abs(vz)+.5*dt*abs(gz)):
                    continue
                if gap <= 1.e-12 and abs(vz)<1.e-7:
                    continue  # Resting support goes to the discrete solver.
                t = _crossing(max(0.,gap),vz,gz)
                if t<=dt:
                    first = t,i,-1,_UP
                    dt = t

        x,y = self.sweep_pairs
        if not len(x):
            return first
        # Swept AABB. A parabolic arc departs from its chord by at most
        # |relative acceleration|*dt²/8. Include the rotating box corners.
        v = self.v[x]-self.v[y]
        a = self.accel[x]-self.accel[y]
        half_motion = (.5*dt)*v + (.25*dt*dt)*a
        width = (self.radius[x]+self.radius[y])[:,None]
        if self.has_boxes:
            current = np.abs(self.r) @ self.half[:-1,:,None]
            swept = self.reach*dt*np.linalg.norm(self.w[:-1],axis=1)
            width = width + current[y,:,0]+swept[y,None]
        center = self.p[x]-self.p[y]+half_motion
        width = width+abs(half_motion)+(.125*dt*dt)*abs(a)
        candidates = np.flatnonzero((abs(center)<=width).all(axis=1))
        for index in candidates:
            if self.ccd_queries >= self.query_limit:
                self.limited = True
                break
            self.ccd_queries += 1
            i,j = x[index],y[index]
            result = self._sweep_pair(i,j,dt)
            if result is not None:
                dt,n = result
                first = dt,i,j,n
        return first

    def _travel(self,dt):
        if dt:
            self.p += dt*(self.v[:-1]+(.5*dt)*self.accel)
            self.v[:-1] += dt*self.accel
            if self.w.any():
                self.r = _advance(self.r,self.w[:-1],dt)
        self.inertia[:-1] = (self.r*self.diag[:-1,None,:]) @ self.r.transpose(0,2,1)

    def release(self,frame,floor):
        # A sweep starts outside its target. Resolve authored overlaps before
        # fast bodies can cross it, preserving the original release key.
        self.frame,self.time = frame,(frame-1)/tracks._FPS
        self.active,self.logged = set(),set()
        self._travel(0.)
        self._solve(floor)
        self.contacts = self.active

    def step(self,dt,floor,start_time):
        dyn = self.dynamic
        travel = dt*(self.v[dyn]+.5*dt*self.accel[dyn])
        self.coarse_steps += int((np.linalg.norm(travel,axis=1)>self.width[dyn]).any())
        self.active,self.logged = set(),set()
        self.query_limit = min(_QUERIES_PER_BAKE,self.ccd_queries+_QUERIES_PER_STEP)
        self.limited = False
        remaining = dt
        for _ in range(_HITS_PER_STEP):
            arrival = self._next_hit(remaining,floor)
            if arrival is None:
                break
            elapsed,i,j,n = arrival
            self._travel(elapsed)
            remaining -= elapsed
            self.time = start_time+(dt-remaining)
            if n is None:
                self._solve(floor)
            else:
                depth = max(0.,floor+self.radius[i]-self.p[i,2]) if j<0 else 0.
                self._contact(i,j,n,depth,self.p[i]-n*self.radius[i],arrival=True)
                self.ccd_hits += 1
            if remaining <= 1.e-14:
                break
        else:
            self.limited = True
            # Keep the world synchronized at the last safe hit.
            # Advancing unchecked here would let a trapped ball escape.
            self.ccd_held_s += remaining
            remaining = 0.

        self.ccd_limited_steps += int(self.limited)
        self._travel(remaining)
        self.time = start_time+dt
        self._solve(floor)
        self.contacts = self.active

    def _solve(self,floor):
        dyn = self.dynamic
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
                    if self.box[i]:
                        # A settling face can change orientation in _contact.
                        extent[i] = abs(self.r[i]) @ self.half[i]
                        bottom[i] = extent[i,2]
            if not self.active or all(b<0 for _,b in self.active):
                break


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
    world.accel[world.dynamic] = g
    world.has_boxes = bool(world.box.any())
    dt = 1./(tracks._FPS*substeps)
    world.width = world.half[:-1].min(axis=1)+world.radius[:-1]
    world.threshold = max(.05,1.5*np.linalg.norm(g)*dt)
    world.release(start_frame,floor)
    for i in range(start+1,frames):
        world.frame = i+1
        for step in range(substeps):
            world.step(dt,floor,((i-1)*substeps+step)*dt)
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
                 ccd_hits=world.ccd_hits,ccd_queries=world.ccd_queries,
                 ccd_limited_steps=world.ccd_limited_steps,
                 ccd_held_s=float(world.ccd_held_s),
                 ms=round(1000*(perf_counter()-t),2))
    return dict(objects=edits),stats
