"""Bake one translating sphere and a finite-depth free surface together."""
from math import dist, exp, hypot, pi, sin, sqrt
from time import perf_counter

import numpy as np

from . import tracks
from .stage import number
from .water import _source_modes, compile_surface

_G = 9.80665
_FPS = tracks._FPS


class _Probe:
    """Advance the same sine/cosine modes as water.py and query one XY point.

    The sine state gives displacement after weighting by the surface response.
    Impulses enter the cosine state, so height stays continuous at onset.
    """
    def __init__(self, spec, frames):
        self.sheet = s = compile_surface(spec, frames)
        self.width, self.length = spec["size"]
        self.spacing = max(self.width/(len(s._x)-1), self.length/(len(s._y)-1))
        self.ky = s._ky[:len(s._y)]
        self.sources = list(spec.get("ripples", []))
        self.events = []
        self.last_pulse = None
        self.pending = {}
        for at, x, y in s._impulses:
            self.pending.setdefault(at, []).append((x, y))
        decay = exp(-s._decay/_FPS)
        self.sin = decay*np.sin(s._omega/_FPS)
        self.cos = decay*np.cos(s._omega/_FPS)
        self.a = np.zeros_like(self.cos)
        self.b = np.zeros_like(self.cos)
        # A positive frequency stands for both signs in the real transform.
        self.weight = 4.*s._response
        self.weight[0] *= .5
        self.weight[:,0] *= .5

    def pulse(self, frame, x, y, radius, speed, mass, density):
        if len(self.sources) >= 64 or abs(speed) < .06:
            return
        # Replaying an applied patch must honour the same quiet interval
        # after an existing contact as after a newly generated one.
        self.last_pulse = frame
        if any(r["frame"] == frame and dist([x,y], r["position"]) < 1.e-6
               for r in self.sources):
            return
        # Couple to a column of water one radius deep under the Gaussian
        # footprint. Grid-broadened sources impart less speed to a larger mass.
        sigma = min(.72*radius, self.width, self.length)
        resolved = max(sigma, 1.1*self.spacing)
        column = density*2.*pi*resolved**2*radius
        speed *= mass/(mass+column)
        limit = min(10., .5*sqrt(_G*radius))
        speed = max(-limit, min(limit, speed))
        source = dict(frame=frame, position=[x,y], velocity=speed, radius=sigma)
        self.sources.append(source)
        self.events.append(source)
        self.pending.setdefault(frame, []).append((
            _source_modes(self.sheet._kx, self.width, x, resolved)*speed,
            _source_modes(self.ky, self.length, y, resolved)))

    def interval(self, frame, x, y):
        """Height and mean vertical fluid speed over the upcoming frame."""
        s = self.sheet
        px = np.cos(s._kx*(x+self.width*.5))
        py = np.cos(self.ky*(y+self.length*.5))
        projection = self.weight*py[:,None]*px
        start = float(np.sum(projection*self.a))
        for ax, ay in self.pending.pop(frame, ()):
            self.b += ay[:,None]*ax
        self.a, self.b = (self.cos*self.a + self.sin*self.b,
                          self.cos*self.b - self.sin*self.a)
        end = float(np.sum(projection*self.a))
        for kx, ky, amplitude, phase, omega in s._swell:
            angle = kx*x + ky*y + phase - omega*(frame-1)/_FPS
            start += float(amplitude)*sin(angle)
            end += float(amplitude)*sin(angle-omega/_FPS)
        return start, (end-start)*_FPS


def _immersion(h, radius):
    # Spherical cap volume / full volume and projected wet area / disk area.
    t = min(2., max(0., h/radius))
    return .25*t*t*(3.-t), t*(2.-t) if t < 1. else 1.


def bake(document, *, subject, water, mass, velocity=(0.,0.,0.), density=1000.,
         drag=.47, substeps=8):
    """Propose a Studio merge patch for one root sphere and one static pond."""
    started = perf_counter()
    if not isinstance(document, dict) or not isinstance(document.get("objects"), dict):
        raise ValueError("Expected a scene with objects")
    objects = document["objects"]
    if any(type(name) is not str or not isinstance(objects.get(name), dict)
           for name in (subject, water)):
        raise ValueError("Choose named subject and water objects")
    ball, pond = objects[subject], objects[water]
    if ball.get("shape") != "sphere" or "parent" in ball or "radii" in ball:
        raise ValueError("Use a root sphere with a scalar radius")
    frames = number(document.get("frames", 96), 3, 2400, "frames", True)
    static = tracks._channels(pond, tracks._OBJECT, frames, water)
    if (pond.get("shape") != "water" or "parent" in pond or pond.get("keys")
            or static["rotation"].any() or static["scale"][0] != 1.):
        raise ValueError("Use a stationary, unrotated root water surface at unit scale")
    substeps = number(substeps, 1, 32, "substeps", True)
    mass = number(mass, 1.e-8, 1.e9, "mass")
    density = number(density, .1, 2.e4, "density")
    drag = number(drag, 0., 10., "drag")
    if not isinstance(velocity, (list, tuple)) or len(velocity) != 3:
        raise ValueError("Expected a velocity triple")
    vx, vy, vz = [number(v, -1000., 1000., "velocity") for v in velocity]
    channels = tracks._channels(ball, tracks._OBJECT, frames, subject)
    scale = float(channels["scale"][0])
    if np.any(channels["scale"] != scale):
        raise ValueError("A floating sphere must have constant scale")
    radius = number(ball.get("radius"), 1.e-6, 1.e6, "radius")*scale
    if radius < 1.e-4:
        raise ValueError("Use a sphere radius of at least 0.1 mm")
    x, y, z = channels["position"][0].tolist()
    ox, oy, oz = static["position"][0].tolist()
    spec = {k:v for k,v in pond.items() if k not in tracks._OBJECT and k not in ("material","keys")}
    waves = _Probe(spec, frames)
    depth = spec.get("depth", 1.)
    floor = oz-depth+radius
    if abs(x-ox) <= waves.width/2 and abs(y-oy) <= waves.length/2 and z < floor-1.e-9:
        raise ValueError("Initial sphere intersects the water bed")
    displaced = (4./3.)*pi*radius**3*density
    area = pi*radius**2
    dt = 1./(_FPS*substeps)
    keys = []
    contact = None
    peak = 0.
    for frame in range(1, frames+1):
        if max(abs(x),abs(y),abs(z)) > 1.e7:
            raise ValueError("Sphere left scene transform limits")
        key = dict(frame=frame, position=[x,y,z])
        if "keys" in ball:
            rotations = channels["rotation"]
            key.update(rotation=rotations[min(frame,len(rotations))-1].tolist(), scale=scale)
        keys.append(key)
        level, current = waves.interval(frame, x-ox, y-oy)
        for step in range(substeps):
            inside = abs(x-ox) <= waves.width/2 and abs(y-oy) <= waves.length/2
            h = oz+level+step*dt*current-z+radius if inside else 0.
            fraction, wet = _immersion(h, radius)
            peak = max(peak, fraction)
            if fraction and contact is None:
                contact = frame
            if frame == frames:
                break
            # Half the displaced mass approximates entrained water. Integrate
            # quadratic drag in relative velocity space without sign reversal.
            fluid = displaced*fraction
            inertia = mass+.5*fluid
            vz += dt*_G*(fluid-mass)/inertia
            # Approximate the vertical current by a profile vanishing at
            # the bed. Surface height still advances at the full wave speed.
            water_v = current*min(1., max(0., 1.+(z-oz)/depth))
            relative = vz-water_v
            resistance = .5*density*drag*area*wet*hypot(vx,vy,relative)
            factor = 1./(1.+dt*resistance/inertia)
            vx *= factor
            vy *= factor
            # Wave radiation near the waterline damps small residual bobbing.
            radiation = density*area*sqrt(_G*radius)*fraction*(1.-fraction)
            vz = water_v + relative*factor*exp(-dt*radiation/inertia)
            x, y, z = x+vx*dt, y+vy*dt, z+vz*dt
            if not wet:
                z += .5*_G*dt**2  # exact ballistic position in air
            if inside and z < floor:
                z, vz = floor, max(0., vz)
            after = oz+level+(step+1)*dt*current-z+radius
            if not inside or abs(x-ox)>waves.width/2 or abs(y-oy)>waves.length/2:
                continue
            entry = h <= 0. < after
            crossing = (h < radius <= after or h > radius >= after)
            if entry and contact is None:
                contact = frame+1
            if entry or (crossing and (waves.last_pulse is None or frame-waves.last_pulse >= 3)):
                waves.pulse(frame+1, x-ox, y-oy, radius, vz-current, mass, density)
    edits = {subject: dict(keys=keys), water: dict(ripples=waves.sources)}
    stats = dict(frames=frames, substeps=substeps, events=waves.events, first_contact=contact,
                 max_submerged_fraction=peak, final_submerged_fraction=fraction,
                 final_velocity=[vx,vy,vz], ms=round((perf_counter()-started)*1000., 2))
    return dict(objects=edits), stats
