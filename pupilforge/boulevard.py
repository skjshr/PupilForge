"""Night commercial district with a left bend and a passing vehicle."""
from math import sin, cos, sqrt, pi, atan2, tanh

RADIUS = -248.


def _ease(t, begin, end):
    f = min(1., max(0., (t-begin)/(end-begin)))
    return f*f*f*(10.+f*(6.*f-15.))


def camera_pose(t):
    """Driver looks past the nearest corner, checks the passing car and brakes."""
    from .metropolis import ego, joint, curve
    s, _ = ego(t)
    up = _ease(t,-1.65,-.39)-_ease(t,-.39,.12)
    look = _ease(t,-.38,.11)-_ease(t,.12,.91)
    follow = _ease(t,.29,.79)-_ease(t,.71,2.41)
    notice = _ease(t,1.04,1.43)
    lean = _ease(t,2.02,2.98)
    brace = _ease(t,3.11,4.17)
    bounce = joint(s)
    scan = 1.-_ease(t,-.55,.12)
    yaw = -.012+.170*up-.077*_ease(t,.1,.69)
    yaw += .039*notice-.014*brace+.013*sin(3.8*t-.21)+.008*sin(8.2*t)
    yaw += .0011*sin(27.1*t)+.00053*sin(63.6*t)
    pitch = .063+.066*up-.034*_ease(t,.05,.67)-.023*notice-.019*lean-.065*brace
    pitch += .072*scan
    pitch += .012*sin(3.1*t+.43)+.004*sin(9.8*t)+.004*bounce+.001*sin(43.5*t)
    roll = .032+.022*up-.035*look-.048*_ease(t,.02,.81)+.015*follow+.012*sin(2.98*t)-.037*brace+.003*sin(13*t)
    roll += .026*scan
    eye = (.067+.021*sin(t*2.6)+.047*up+.029*look-.041*lean-.052*brace,
           .018+.031*up+.015*look+.064*lean+.088*brace,
           1.365-.05*scan+.042*brace+.0049*sin(7.6*t)+.0016*sin(34.6*t)+.009*bounce-.021*lean-.053*brace)
    # The eyes lead the shoulder toward the right door mirror, then settle
    # back onto the road before the overtaking car draws level.
    glance = _ease(t,-3.52,-2.91)-_ease(t,-2.49,-1.73)
    shift = _ease(t,-3.41,-2.68)-_ease(t,-2.34,-1.63)
    yaw += .912*glance+.035*shift
    pitch -= .378*glance+.022*shift
    roll -= .102*shift+.038*(glance-shift)
    eye = (eye[0]+.078*shift,eye[1]+.009*shift,eye[2]-.017*shift)
    # Lean back as attention returns to the tangent of the bend. Unwind
    # the tilt before looking right again to follow the passing car.
    bend = _ease(t,-2.46,-1.54)-_ease(t,-1.12,.09)
    settle = _ease(t,-2.21,-1.31)-_ease(t,-1.04,-.08)
    yaw -= .089*bend+.011*settle
    pitch += .010*bend-.017*settle
    roll -= .191*bend-.030*settle
    eye = (eye[0]-.043*bend-.021*settle,eye[1]-.028*bend+.014*settle,
           eye[2]-.044*bend+.036*settle)

    # Follow the passing car's actual bearing, with a short delay. The
    # eyes take up most of the excursion when it is still alongside.
    track = _ease(t,-.86,.19)-_ease(t,1.34,2.33)
    if track > 0.:
        at = t-.115
        x, y = curve(_merge(at)[0], _distance(at)-ego(at)[0], RADIUS)
        bearing = atan2(x-eye[0], y-eye[1])
        aim = .317*tanh(bearing/.423)
        yaw += track*(aim-yaw+.006*sin(7.4*t)+.0021*bounce)
        pitch += track*(.012-pitch+.008*sin(5.2*t)+.005*bounce)
        pitch += .046*track*(1.-_ease(t,-.16,.58))
    reach = _ease(t,-.67,.32)-_ease(t,.69,1.95)
    roll -= .019*reach
    eye = (eye[0]+.022*reach,eye[1]+.013*reach,eye[2]-.012*reach)
    # A short belt load, then a smaller rebound. The driver starts to
    # check the gap alongside the taxi, fixes on the brake lights and
    # finally ducks. Translation lags the turn of the head.
    load = _ease(t,2.338,2.68)-.76*_ease(t,2.65,3.09)
    check = _ease(t,2.64,2.96)-_ease(t,2.98,3.41)
    shoulder = _ease(t,2.74,3.09)-_ease(t,3.15,3.56)
    recoil = _ease(t,3.57,4.27)
    dip = _ease(t,3.92,4.37)
    yaw += -.116*check+.018*shoulder-.067*recoil
    roll += .036*load-.048*shoulder+.102*recoil+.041*dip
    # The belt arrests the initial lunge. As the taxi closes the gap
    # the driver recoils against the seat, keeping the lamps in view
    # while the right hand takes up the steering correction.
    rebound = _ease(t,2.75,3.64)-.32*_ease(t,3.81,4.36)
    tuck = _ease(t,3.24,3.81)-_ease(t,3.87,4.23)
    pitch -= .062*load+.022*check+.084*recoil+.069*dip+.039*tuck
    eye = (eye[0]-.032*shoulder+.061*recoil+.025*rebound,
           eye[1]+.051*load+.019*shoulder+.042*recoil-.103*rebound,
           eye[2]-.031*load+.008*shoulder-.052*recoil-.047*dip-.019*rebound)
    return eye, yaw, pitch, roll


def _merge(t):
    # Move the axle along a C2 path, with zero lateral speed at both ends.
    start, duration = -.32, 2.98
    u = min(1., max(0., (t-start)/duration))
    crossing = _ease(t, start, start+duration)
    correction = .19*_ease(t,2.08,3.92)
    v = min(1., max(0., (t-2.08)/1.84))
    lane = 3.38-3.98*crossing+correction
    sideways = -3.98*30*(u*(1-u))**2/duration+.19*30*(v*(1-v))**2/1.84
    return lane, sideways


def _speed(t):
    from .metropolis import stop_distance
    lost,slower = stop_distance(t-1.09,6.32,.202)
    return 30.12*t-lost,30.12-slower


def _forward(t):
    # A lateral manoeuvre consumes part of the vehicle's speed. Chainage
    # measures distance on the road centreline, not on the outer lane.
    lane, across = _merge(t)
    return sqrt(_speed(t)[1]**2-across*across)*RADIUS/(RADIUS-lane)


def _distance(t):
    # Composite Simpson integration is cheap relative to even a single ray pass.
    n = 48
    dt = t/n
    total = _forward(0.)+_forward(t)
    total += sum((2 if j%2==0 else 4)*_forward(j*dt) for j in range(1,n))
    return 3.62+dt*total/3.


def rear_track(t, axle):
    """Rear tyre centre history in road coordinates, every two metres.

    Start at the actual rear axle. Walk backwards in time and resample by
    chainage so a fixed point on the road keeps its mark as the car steers
    and slows. Only the merging car crosses the established wheel paths.
    """
    from math import atan2, hypot

    def contact(at, station):
        lane, cross = _merge(at)
        yaw = -2.27/RADIUS-cross/(_forward(at)*(1-lane/RADIUS))
        x = lane-axle*sin(yaw)
        y = axle*cos(yaw)
        return station+RADIUS*atan2(-y,x-RADIUS), RADIUS+hypot(x-RADIUS,y)

    station = _distance(t)
    here, lateral = contact(t,station)
    samples = [here,lateral,0.]
    prev, start = here,t
    forward = _forward(t)
    goal = here-2
    # Each 50 ms step covers at most 1.52 m in this shot. Two seconds
    # covers the full 24 m even on the last frame under braking.
    for _ in range(40):
        last, left, end = prev,lateral,start
        start -= .05
        speed = _forward(start)
        station -= (forward+4*_forward(start+.025)+speed)*(.05/6)
        forward = speed
        prev,lateral = contact(start,station)
        if prev<=goal:
            u = (last-goal)/(last-prev)
            samples.extend((left+(lateral-left)*u,t-end+.05*u))
            if len(samples)==27:
                return samples
            goal -= 2
    raise ValueError("Wheel history outside the supported speed range")


def indicator(t):
    age=t+1.212
    phase=age%.692
    return (_ease(phase,0,.034)-_ease(phase,.303,.352)) if 0<age<3.46 else 0.


def traffic(t):
    """Yield body pose, centreline velocity, wheel travel and brake response."""
    from .metropolis import stop_distance
    lane, cross = _merge(t)
    travel,speed = _speed(t)
    yield ('saloon',0,lane,_distance(t),_forward(t),cross,travel,speed,
           6.32*_ease(t,1.09,1.292),_ease(t,1.09,1.17))
    for model,paint,x,offset,v,phase,brake,decel in (
        ('taxi',0,-3.73,24.8,18.2,1.39,7.,0.),
        ('van',0,.42,57.,18.23,.09,.29,3.44),
        ('estate',1,3.12,60.,21.25,2.58,7.,0.),
        ('van',0,-3.53,76.4,20.5,5.24,7.,0.),
        ('estate',2,-.25,79.,18.1,2.11,1.01,2.78)):
        lag=t-brake
        lost,slower=stop_distance(lag,decel,.19)
        travel=v*t-lost
        speed=v-slower
        lane=x+.099*sin(.923*t+phase)
        cross=.099*.923*cos(.923*t+phase)
        factor=RADIUS/(RADIUS-x)
        yield (model,paint,lane,offset+travel*factor,speed*factor,cross,travel,speed,
               decel*_ease(lag,0,.19),_ease(lag,0,.064))


def buildings(mesh):
    from . import arc_left,arc_right,arc_approach,arc_trees
    arc_left.build(mesh)
    arc_right.build(mesh)
    arc_approach.build(mesh)
    arc_trees.build(mesh)
    # Custom districts have no actors unless the matching rooms are present.
    mesh.occupied_rooms=True


def luminaires(m):
    """Staggered warm low pressure and cooler LED luminaires."""
    dark=m.mat((.091,.103,.11),.35,.57)
    back=m.mat((.18,.173,.152),.39,.62)
    galvanized=m.mat((.244,.21,.191),.3,.61)
    for i,y in enumerate((-58.,-34.,-7.,21.,47.,70.,96.,126.,151.,178.,205.,231.,-81.,-107.,-131.,-155.)):
        side=1 if i in (0,3,4,7,9,11,13,15) else -1
        tint=(.76,.93,1.12) if i in (0,2,5,8,10,12,15) else (1.17,.86,.51)
        power=1.+.24*sin(23.41*i)
        emit=m.mat((.55,.54,.52),.4,emit=tuple(67*power*k for k in tint))
        x=5.89*side
        m.box((x,y,.8),(.26,.25,1.68),dark)
        m.tube((x,y,.86),(x,y,7.76),.076,galvanized,12)
        for z in (1.67,1.88,4.37,6.02,7.12,7.58):
            m.tube((x,y,z),(x,y,z+.043),.086,dark,10)
        a=(x,y,7.12)
        for j in range(1,9):
            angle=j*pi/16
            b=(x-side*.966*(1-cos(angle)),y,7.12+1.341*sin(angle))
            m.tube(a,b,.055,galvanized,8)
            a=b
        m.tube(a,(side*4.42,y,8.461),.043,dark,8)
        m.box((side*4.14,y,8.453),(.798,.352,.097),back)
        m.box((side*4.14,y,8.39),(.664,.28,.075),emit)
        yield (side*4.14,y,8.31,*(k*power*74. for k in tint),.41,1)
