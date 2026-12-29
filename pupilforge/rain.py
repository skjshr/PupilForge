"""Capillary beads in car space, indexed by metric position on the inclined pane."""
import numpy as np

def cells(city=False):
    rng=np.random.default_rng(1567)
    n=70000
    u=rng.uniform(-.82,.82,n)
    v=rng.uniform(.018,1.138,n)
    a=rng.uniform(0,1,n)
    r=.00018+.00108*a**2+.00252*a**23
    h=r*rng.uniform(1.04,1.84,n)
    tilt=rng.normal(.38,.20,n)
    arrival=rng.uniform(.015,1.25,n)
    permanent=rng.random(n)<.095
    r[permanent]*=.52
    h[permanent]*=1.53
    # Sweep streaks retain the tangent of the rubber edge path.
    for pivot in ((.55 if city else .662),-.08):
        tracks=rng.uniform(.19,.939 if city else .806,54)
        radial=np.repeat(tracks,64)+rng.normal(0,.00019,len(tracks)*64)
        angle=rng.uniform(.06,1.55,len(radial))
        idx=slice(n-len(radial),n)
        u[idx]=pivot-radial*np.cos(angle)
        v[idx]=.007+radial*np.sin(angle)
        tilt[idx]=angle
        r[idx]=rng.uniform(.00008,.00023,len(radial))
        h[idx]=rng.uniform(.00045,.0021,len(radial))
        permanent[idx]=True
        n-=len(radial)
    arrival[permanent]=-1
    strength=rng.uniform(.32,.65,len(u))
    blob=np.column_stack([u,v,r,h,np.sin(tilt),np.cos(tilt),arrival,strength])
    if city:
        # Allow the eye to pitch above the older fixed camera's upper border.
        # Add a contiguous strip so the rest of the beading stays deterministic.
        extra=blob[rng.integers(0,n,round(n*.112/1.12))].copy()
        extra[:,0]=rng.uniform(-.82,.82,len(extra))
        extra[:,1]=rng.uniform(1.138,1.25,len(extra))
        blob=np.vstack([blob,extra])
    return index(blob)


def wind(grid, t):
    """A few mobile beads drift upward under the slipstream. Small ones stay pinned."""
    bead=grid[1].copy()
    u,v,r=bead[:,0],bead[:,1],bead[:,2]
    mobile=np.clip((r-.00116)/.00165,0,1)**2
    active=np.maximum(0,t-.6*bead[:,7])
    slide=(.010*active+.043*active**1.28)*mobile
    v+=slide
    u+=slide*(u*.85+.13*np.sin(v*11+u*15+3*t))
    bead[:,3]+=mobile*.0016
    return index(bead[(v<1.255)&(np.abs(u)<.999)])


def index(blob):
    # 8 mm uniform grid. Intersections visit the containing cell and neighbours.
    u,v=blob[:,0],blob[:,1]
    x=np.floor((u+1)*125).astype(int)
    y=np.floor(v*125).astype(int)
    key=x+256*y
    order=np.argsort(key)
    spans=np.searchsorted(key[order],np.arange(256*160+1))
    return spans.astype('f'),blob[order].astype('f')
