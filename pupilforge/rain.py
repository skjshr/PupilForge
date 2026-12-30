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


def _age(u, v, clock):
    """Time since the rubber last crossed each anchor, or infinity off track."""
    y=v-.007
    age=np.full_like(y,np.inf)
    for pivot in (.55,-.08):
        x=pivot-u
        q=(np.arctan2(y,x)-.056)/1.51
        rr=x*x+y*y
        keep=(rr>=.135**2)&(rr<=.949**2)&(q>=0)&(q<=1)
        f=np.arccos(1-2*q[keep])/np.pi
        since=np.minimum((clock-.63*f)%1.43,(clock-1.29+.66*f)%1.43)
        age[keep]=np.minimum(age[keep],since)
    return age


# One deterministic launch table for every preview in a resident worker.
_LAUNCH=np.random.default_rng(4753).random((2048,6),dtype='f')


def _spray(clock,speed):
    """Evaluate a short window of blade releases directly, including on seeks."""
    # Birth ticks are independent of the shutter. Most of the runoff is
    # thrown off the outer end, a few drops detach along the rubber edge.
    clock=float(clock)
    tick=int(np.floor(clock*1800))
    ids=np.arange(tick-864,tick+1)
    born=ids/1800
    phase=born%1.43
    outward=phase<.63
    q=np.where(outward,phase/.63,(1.29-phase)/.66)
    a=.056+.755*(1-np.cos(np.pi*q))
    omega=.755*np.pi*np.sin(np.pi*q)/np.where(outward,.63,-.66)
    t=np.maximum(0.,clock-born)
    # Fixed integer sequences avoid re-seeding the spray on camera cuts.
    random=_LAUNCH[ids%len(_LAUNCH)]
    radius=.949-.59*random[:,0]**4
    keep=(q>0)&(abs(omega)*radius>random[:,1]*1.71)
    radius,t,a,omega=radius[keep],t[keep],a[keep],omega[keep]
    _,_,kick,out,size,life=random[keep].T
    s,c=np.sin(a),np.cos(a)
    # Tangential impulse from the blade, centrifugal runoff and rapid
    # damping on redeposition. Stretch along the shutter displacement.
    tau=.026+.038*kick
    decay=np.exp(-t/tau)
    tangent=radius*omega*(.38+.52*kick)
    radial=radius*abs(omega)*(.052+.42*out)
    du=s*tangent-c*radial
    dv=c*tangent+s*radial
    drift=.072*(speed/25)**2-.016
    dx=du*decay
    dy=dv*decay+drift
    length=np.maximum(.0001,np.hypot(dx,dy))
    advance=tau*(1-decay)
    v=.007+radius*s+dv*advance+drift*t
    r=(.00030+.00151*size**2)*np.minimum(1,t*95)*np.clip((.13+.35*life-t)*19,0,1)
    h=np.minimum(.0078,r+.0046*length)
    strength=(.34+.24*size)*np.sqrt(r/h.clip(.00001))
    # The front pane shares its bead table with the door. -2 identifies
    # these transient drops to the glass shader without another buffer.
    u=np.where(ids[keep]%2,.55,-.08)-radius*c+du*advance
    live=(r>.00008)&(v>.007)&(_age(u,v,clock)>=t-.012)
    return np.column_stack((u,v,r,h,dx/length,dy/length,
                            np.full_like(t,-2.),strength))[live].astype('f')


def _boulevard(bead,t,clock,speed,travel):
    mobile=(bead[:,2]>.00094)&(bead[:,6]>0)
    b=bead[mobile]
    u,v,r,h,_,_,arrival,strength=b.T
    age=_age(u,v,clock)
    swept=np.isfinite(age)
    # Re-wetting delays vary per blade crossing, never per video frame.
    hit=np.rint((clock-age[swept])*120)
    delay=(arrival[swept]-.015+hit*(.31+strength[swept]))%1.235
    arrival[swept]=.015+delay
    # On an unwiped patch use distance since the first frame rather than
    # current speed times elapsed time, which reverses under hard braking.
    active=np.maximum(0,np.where(swept,age-arrival,t))
    travel=np.where(swept,speed*active,travel)
    mobility=np.clip((r-.00094)/.00148,0,1)**1.65
    drift=mobility*(.00375*travel-.017*active)
    du=drift*(u*.97+.13*np.sin(11*v+15*u+drift*66))
    v+=drift
    u+=du
    # The growth clock starts where the drop landed, not where it is
    # now. If a second blade has caught it in transit, suppress it.
    local=_age(u,v,clock)
    moved=(active>0)&np.isfinite(local)
    arrival[moved]=local[moved]-np.minimum(active[moved],.04)
    arrival[local<active-.008]=2.1
    h+=.00175*mobility
    b[:,4]+=mobility*(u-b[:,4])
    b[:,5]=np.sqrt(np.maximum(0,1-b[:,4]**2))
    bead[mobile]=b
    np.minimum(bead[:,3],.0078,out=bead[:,3])  # Limit to one neighbouring cell.
    return np.concatenate((bead,_spray(clock,speed)))


def wind(grid, t, *, clock=None, speed=24.93, travel=None):
    """Move city drops in pane space. Only the boulevard passes a sweep clock."""
    bead=grid[1].copy()
    if clock is not None:
        bead=_boulevard(bead,t,clock,speed,speed*t if travel is None else travel)
        u,v=bead[:,:2].T
        return index(bead[(v>.001)&(v<1.255)&(np.abs(u)<.999)])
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
