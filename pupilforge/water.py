"""Seekable, linear, finite-depth gravity and capillary waves for a rectangular patch."""
from math import hypot, pi, sqrt

import numpy as np

from .shapes import _grid

_FPS = 24.
_TAU = 2*pi
_FIELDS = {"shape", "size", "resolution", "depth", "wind", "seed", "ripples", "damping"}
_IMPULSE = {"frame", "position", "radius", "velocity"}


def _number(v, low, high, label, integer=False):
    if type(v) not in ((int,) if integer else (int, float)) or not low <= v <= high:
        raise ValueError(f"Expected water {label} in [{low}, {high}]")
    return v


def _pair(v, low, high, label, integer=False):
    if type(v) not in (list, tuple) or len(v) != 2:
        raise ValueError(f"Expected water {label} as a pair")
    return tuple(_number(x, low, high, label, integer) for x in v)


def _omega(k, depth):
    # SI units. The capillary coefficient is surface tension divided by density.
    return np.sqrt((9.80665*k + 7.28e-5*k**3)*np.tanh(depth*k))


def _source_modes(k, length, position, sigma):
    # Even periodic extension of a Gaussian velocity impulse. Its cosine
    # coefficients fit a reflecting wall at each end. The inverse real FFT
    # supplies the factor of two for nonzero frequency pairs.
    return (sqrt(2*pi)*sigma/length * np.exp(-.5*(k*sigma)**2)
            * np.cos(k*(position+length*.5)))


def _wind(wind, depth, spacing, seed):
    """Low-steepness directional swell with deterministic phases."""
    speed = hypot(*wind)
    if speed == 0:
        return (), 0.
    rng = np.random.default_rng(seed)
    directions = np.arctan2(wind[1],wind[0]) + rng.normal(0.,.32,12)
    # Limit waves to at least six cells and avoid frequencies near the
    # shutter's temporal Nyquist limit even for a centimetre-scale patch.
    smallest = max(6*spacing,.026)
    peak = max(1.5*smallest,.116*speed**2)
    wavelengths = np.geomspace(max(.4*peak,smallest),2.8*peak,len(directions))
    k = _TAU/wavelengths
    weights = np.exp(-1.8*np.log(wavelengths/peak)**2)
    amplitude = weights * min(.0014*speed**2/np.sqrt(.5*(weights@weights)),
                              .38/(weights@k), .17*depth/weights.sum())
    phases = rng.uniform(0.,_TAU,len(k))
    waves = tuple(zip(k*np.cos(directions), k*np.sin(directions),
                      amplitude, phases, _omega(k,depth)))
    return waves, float(amplitude.sum())


class _Surface:
    def __init__(self, spec, frames):
        self._frames = frames
        width, height = _pair(spec.get("size"),.001,1.e4,"size")
        nx, ny = _pair(spec.get("resolution",[96,96]),4,256,"resolution",True)
        depth = _number(spec.get("depth",1.),.001,1.e4,"depth")
        self._decay = _number(spec.get("damping",.65),0.,32.,"damping")
        seed = _number(spec.get("seed",0),0,2**32-1,"seed",True)
        wind = _pair(spec.get("wind",[0,0]),-40.,40.,"wind")
        sources = spec.get("ripples",[])
        if not isinstance(sources,list) or len(sources)>64:
            raise ValueError("Expected up to 64 water ripples")
        self._x = np.linspace(-.5*width,.5*width,nx+1)
        self._y = np.linspace(-.5*height,.5*height,ny+1)
        self._faces = _grid(ny+1,nx+1)
        self.triangles = len(self._faces)
        self._uv = np.stack(np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1)),
                            axis=-1).reshape(-1,2).astype("f")
        self._uv.flags.writeable = self._faces.flags.writeable = False
        spacing = max(width/nx,height/ny)
        self._swell, bound = _wind(wind,depth,spacing,seed)

        # One dispersion grid per patch. Keep only two 1D vectors per event,
        # never a trajectory, a spatial grid per ripple or a mesh per frame.
        self._kx = kx = np.arange(nx+1)*(pi/width)
        ky = np.arange(ny+1)*(pi/height)
        self._ky = np.r_[ky, -ky[-2:0:-1]]
        self._omega = _omega(np.hypot(kx,ky[:,None]),depth)
        self._omega[0,0] = 1.  # eliminate division by zero before removing DC
        # Taper the upper band smoothly between 9 and 11 Hz.
        t = np.clip((11.-self._omega/_TAU)*.5,0.,1.)
        self._response = t*t*(3.-2.*t)/self._omega
        self._response[0,0] = 0.  # displacement conserves the mean level
        self._response[-1,:] = self._response[:,-1] = 0.
        self._impulses = []
        for item in sources:
            if not isinstance(item,dict) or item.keys()-_IMPULSE:
                raise ValueError("Unknown water ripple settings")
            at = _number(item.get("frame"),1,frames,"ripple frame",True)
            px, py = _pair(item.get("position"),-1.e4,1.e4,"ripple position")
            if abs(px)>width/2 or abs(py)>height/2:
                raise ValueError("Ripple position outside water surface")
            speed = _number(item.get("velocity",-.45),-10.,10.,"ripple velocity")
            radius = _number(item.get("radius",min(.08,width,height)),1.e-6,
                             min(width,height),"ripple radius")
            # A source narrower than a cell would ring with the grid.
            sigma = max(radius,1.1*spacing)
            x = _source_modes(kx,width,px,sigma)*speed
            y = _source_modes(ky,height,py,sigma)
            self._impulses.append((at,x,y))
            # |sin| <= 1. Account for both signs of both spatial frequencies.
            bound += 4.*np.sum(np.abs(y[:,None]*x)*self._response)
        self.radius = float(hypot(.5*width,.5*height,bound))+.0001
        # Host-side array storage is independent of shot length. The stage
        # budgets geometry buffers and frame scratch space separately.
        self.nbytes = (sum(a.nbytes for a in (self._x,self._y,self._faces,self._uv,
                                               self._kx,self._ky,self._omega,self._response))
                       + sum(x.nbytes+y.nbytes for _,x,y in self._impulses)
                       + len(self._swell)*5*8)

    def _field(self, frame):
        spectrum = np.zeros_like(self._omega)
        active = False
        for at, x, y in self._impulses:
            if frame <= at:
                continue
            age = (frame-at)/_FPS
            spectrum += y[:,None]*x*np.sin(self._omega*age)*np.exp(-self._decay*age)
            active = True
        if not active:
            return np.zeros((3,*spectrum.shape))
        spectrum *= self._response
        # Mirror Y explicitly. irfft2 restores the other half of X. Taking
        # derivatives in wave-number space yields continuous reflection normals.
        sy = np.concatenate((spectrum,spectrum[-2:0:-1]))
        ny,nx = spectrum.shape
        def inverse(modes):
            return np.fft.irfft2(modes,norm="forward")[:ny,:nx].copy()
        return (inverse(sy),inverse(sy*(1j*self._kx)),inverse(sy*(1j*self._ky[:,None])))

    def sample(self, frame):
        """Evaluate the original shot clock directly. No integration or disk cache."""
        frame = _number(frame,1,self._frames,"sample frame",True)
        z, dx, dy = self._field(frame)
        elapsed = (frame-1)/_FPS
        for kx,ky,a,phase,w in self._swell:
            angle = ky*self._y[:,None]+kx*self._x+(phase-w*elapsed)
            z += a*np.sin(angle)
            slope = a*np.cos(angle)
            dx += kx*slope
            dy += ky*slope
        vertices = np.empty((*z.shape,3),"f")
        vertices[:,:,0],vertices[:,:,1],vertices[:,:,2] = self._x,self._y[:,None],z
        normals = np.stack((-dx,-dy,np.ones_like(z)),axis=-1)
        normals /= np.sqrt(1.+dx*dx+dy*dy)[:,:,None]
        return dict(shape="mesh", vertices=vertices.reshape(-1,3),
                    normals=normals.reshape(-1,3).astype("f"),
                    triangles=self._faces, uv=self._uv)


def compile_surface(spec, frames):
    """Compile object-local shape fields after removing material and transform."""
    if not isinstance(spec,dict) or spec.get("shape")!="water" or spec.keys()-_FIELDS:
        raise ValueError("Expected water shape fields: "+", ".join(sorted(_FIELDS)))
    return _Surface(spec, _number(frames,1,2400,"frame count",True))
