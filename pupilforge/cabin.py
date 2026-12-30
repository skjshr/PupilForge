"""Right-hand drive interior. All dimensions are metres relative to the eye."""
from math import cos, hypot, pi, radians, sin, sqrt

import numpy as np


# Single-line instrument type. The fine strokes are actual raised dial furniture.
_STROKES = {
    "0": "20 50 71 79 5A 2A 09 01 20",
    "1": "18 4A 40",
    "2": "09 2A 5A 79 77 01 00 70",
    "3": "09 2A 5A 79 77 55 35 / 55 74 71 50 20 01",
    "4": "5A 03 73 / 50 57",
    "5": "7A 0A 05 16 56 74 71 50 20 01",
    "6": "79 5A 3A 17 04 01 20 50 71 74 55 25 04",
    "7": "0A 7A 77 30",
    "8": "25 07 09 2A 5A 79 77 55 25 04 01 20 50 71 74 55",
    "9": "01 20 40 63 76 79 5A 2A 09 06 25 55 76",
    "D": "00 0A 4A 78 72 40 00",
    "k": "00 0A / 02 67 / 34 70",
    "m": "00 07 05 27 46 40 / 45 67 86 80",
    "/": "00 7A",
    "h": "0A 00 / 05 27 56 60",
}


_CENTER = .014
STEERING_CENTER = (_CENTER-.005, .393, .838)


def _cluster(m, boulevard=False):
    # Instrument panel local axes. The dial normals face up and aft.
    centre_z = .855 if boulevard else .879
    def panel(x, y, h):
        return x+_CENTER, .662+.42*y-.9075*h, centre_z+.9075*y+.42*h

    def rectangle(x, y, w, h, z, mat):
        m.quad(panel(x-w/2,y-h/2,z),panel(x+w/2,y-h/2,z),
               panel(x+w/2,y+h/2,z),panel(x-w/2,y+h/2,z),mat)

    def strip(a, b, z, w, mat, end=None):
        dx, dy = b[0]-a[0], b[1]-a[1]
        inv = .5/hypot(dx,dy)
        u, v = -dy*inv, dx*inv
        end = w if end is None else end
        m.quad(panel(a[0]-w*u,a[1]-w*v,z),panel(b[0]-end*u,b[1]-end*v,z),
               panel(b[0]+end*u,b[1]+end*v,z),panel(a[0]+w*u,a[1]+w*v,z),mat)

    def label(txt, cx, cy, height, thick, z, mat):
        spacing = height*.854
        x = cx - (len(txt)-1)*spacing*.5 - height*.289
        for char in txt:
            last = None
            for token in _STROKES[char].split():
                if token=="/":
                    last=None
                    continue
                p=(x+int(token[0])*.0825*height, cy+(int(token[1],16)-5)*height*.1)
                if last:
                    strip(last,p,z,thick,mat)
                last=p
            x+=spacing
    return panel, rectangle, strip, label


def gauge(m, kmh, *, boulevard=False):
    """Only the speed display and moving pointers. Keep the same gear under braking."""
    _, _, strip, label = _cluster(m, boulevard)
    lcd = m.mat((.24, .26, .26), .47, emit=(.286,.325,.343) if boulevard else (.36, .417, .45))
    warning = m.mat((.31, .021, .014), .4, emit=(.51, .033, .015))
    hot = m.mat((.4, .04, .018), .23, emit=(1.1, .071, .02))
    speed = min(180, max(0, round(kmh)))
    height, weight = (.0186,.00202) if boulevard else (.021,.0024)
    label(str(speed), -.001, .029, height, weight, .0008, lcd)
    for x, fraction in ((-.114, 2.27/8*speed/90), (.114, speed/180)):
        a = radians(219-258*fraction)
        def tip(r):
            return x+r*cos(a), r*sin(a)
        if boulevard:
            strip(tip(-.013),tip(.058),.004,.0042,warning,.00110)
            strip(tip(.009),tip(.059),.0044,.0019,hot,.00063)
        else:
            strip(tip(-.019), tip(.063), .004, .006, warning, .00145)
            strip(tip(.008), tip(.064), .0044, .0028, hot, .00074)


def _cover(m, panel, graphite, black, rubber):
    """Single optical surface over both dials and the centre display."""
    lens = m.mat((.003, .005, .006), .045, kind=17)
    radius = .210

    def sample(x, v):
        # Shallow compound crown with a steeper lower return. This moves the
        # steering-wheel reflection across the upper third as the eye shifts.
        h = .0415 - .25*x*x + .056*v - .95*v*v
        dx, dv = -.50*x, .056-1.90*v
        # Cross product of local tangents in the panel's world-space basis.
        ny, nz = -.9075-.42*dv, .42-.9075*dv
        nx = -dx*(.42**2+.9075**2)
        inv = 1/sqrt(nx*nx+ny*ny+nz*nz)
        return panel(x,v,h), (nx*inv,ny*inv,nz*inv)

    def bounds(u):
        return -.096+.018*u**8, .094-.100*u**6

    # The transmitting surface has no back face, overlapping rim or solid
    # thickness. The second intersection must resolve to a dial, not glass.
    previous = None
    boundary = []
    bottom = []
    for i in range(-32,33):
        u = i/32
        lo,hi = bounds(u)
        x = radius*u
        column = [sample(x,lo+(hi-lo)*j/12) for j in range(13)]
        if previous:
            for j in range(12):
                points,normals = zip(previous[j],column[j],column[j+1],previous[j+1])
                m.quad(*points,lens,normals)
        previous = column
        boundary.append((x,hi))
        bottom.append((x,lo))

    # A narrow dark glazing bead with a rolled lip and a black return wall.
    # Share the perimeter positions so no light leaks between lens and cowl.
    def side(sign):
        lo,hi = bounds(sign)
        return [(radius*sign,lo+(hi-lo)*j/12) for j in range(1,12)]

    perimeter = boundary+side(1)[::-1]+bottom[::-1]+side(-1)
    previous = None
    for x,v in perimeter+[perimeter[0]]:
        p,n = sample(x,v)
        def rim(scale,lift):
            q = panel(x*scale,v*scale,0)
            origin = panel(x,v,0)
            return tuple(p[j]+q[j]-origin[j]+n[j]*lift for j in range(3))
        section = [p,rim(1.009,.0016),rim(1.018,.0021),
                   rim(1.030,.0005),panel(x*1.037,v*1.037,-.008)]
        if previous:
            for j,mat in enumerate((rubber,graphite,black,rubber)):
                m.quad(previous[j],section[j],section[j+1],previous[j+1],mat)
        previous = section


def _upholstery(m, paths, finishes):
    """Sweep a moulded surface with continuous normals and sharp material boundaries."""
    p = np.asarray(list(paths))
    def unit(a):
        return a/np.maximum(1.e-12,np.linalg.norm(a,axis=-1,keepdims=True))
    # The long, gently curved top and small rolled front edge have very
    # different section spacing. Give either tangent equal weight at the roll.
    dx = unit(np.gradient(p,axis=0))
    dy = unit(np.diff(p,axis=1))
    tangent = np.concatenate((dy[:,:1],dy[:,1:]+dy[:,:-1],dy[:,-1:]),axis=1)
    n = unit(np.cross(dx,tangent))
    for i in range(len(p)-1):
        for j,finish in enumerate(finishes):
            m.quad(p[i,j],p[i+1,j],p[i+1,j+1],p[i,j+1],finish,
                   normals=(n[i,j],n[i+1,j],n[i+1,j+1],n[i,j+1]))


def _upper_pad(m, pad, hide, padded, graphite, blackout):
    """A rolled crash pad, windscreen demister and outboard quarter-glass vent."""
    edge = m.mat((.034,.033,.031),.386,.08)
    louvre = m.mat((.016,.017,.018),.55,.04)
    base = m.mat((.008,.008,.009),.59)
    seal = m.mat((.016,.016,.017),.385,.04)
    deck = m.mat((.065,.062,.059),.533,kind=5)
    # A shallow join separates the soft front section from the firmer
    # upper deck. The joint passes just below the side demister.
    profile = ((.58,.7),(.60,.82),(.616,.858),(.63,.867),(.66,.878),
               (.688,.885),(.711,.889),(.715,.889),(.716,.887),
               (.718,.887),(.719,.890),(.736,.893),(.760,.896),(.782,.898),
               (.795,.899),(.804,.898),(.811,.896),(.817,.892),(.820,.886),
               (.822,.879),(.822,.871),(.827,.860),(.840,.851),(.871,.855),
               (.897,.868),(.909,.886),(.916,.900),(.925,.907),(.929,.908),
               (.932,.909),(.934,.915),(.937,.917),(.943,.917),(.948,.913),
               (.951,.906),(.963,.876),(.994,.819),(1.057,.754),(1.108,.719))
    finishes = ([hide]*7+[edge,base,edge]+[deck]*9+[edge,base,blackout,blackout,base,
                base,base,base,base,blackout,seal,seal,seal,seal,graphite]+[base]*4)
    # Use half-millimetre stations so coincident pad and shoulder samples
    # share a tangent rather than creating a strip of zero-width quads.
    stations = {25*i for i in range(-90,49)} | {
        round(2000*_CENTER)+s*(388+i*8) for s in (-1,1) for i in range(22)}
    xs = (i*.0005 for i in sorted(stations))
    _upholstery(m,([pad(x,y,z) for y,z in profile] for x in xs),finishes)

    # The upper lips just clear the partly occluded floor of the plenum.
    # Keep the rear return inside the slot as it narrows at the A pillar.
    for x0,x1 in ((-1.014,-.293),(-.262,.389)):
        steps=round((x1-x0)/.018)
        for i in range(steps):
            a=x0+(x1-x0)*i/steps
            b=x0+(x1-x0)*(i+1)/steps
            m.quad(pad(a,.841,.851),pad(a+.006,.902,.870),
                   pad(a+.006,.902,.899),pad(a,.841,.889),louvre)
            m.quad(pad(a,.841,.889),pad(a+.006,.902,.899),
                   pad(a+.0074,.902,.899),pad(a+.0014,.841,.889),edge)
            m.quad(pad(a,.870,.894),pad(b,.870,.894),
                   pad(b,.873,.894),pad(a,.873,.894),louvre)
            m.quad(pad(a,.873,.894),pad(b,.873,.894),
                   pad(b,.874,.891),pad(a,.874,.891),base)

    # The side outlet is moulded into the same crown, so its frame and
    # blades follow the pad without intersecting the neighbouring A pillar.
    def vent(u,v,h):
        x=.414+.92*u+.34*v
        y=.763+.77*v+.21*u
        z=.896+.105*(y-.76)-.94*(y-.76)**2
        return pad(x,y,z+h)
    def border(w,h,lift):
        return [vent(u,v,lift) for u,v in ((-w+.007,-h),(w-.007,-h),
                (w,-h+.007),(w,h-.007),(w-.007,h),(-w+.007,h),
                (-w,h-.007),(-w,-h+.007))]
    rings = [border(.061,.027,-.001),border(.058,.024,.0014),
             border(.053,.020,.002),border(.052,.019,.0008)]
    for outer,inner,finish in zip(rings,rings[1:],(padded,edge,louvre)):
        for j in range(8):
            m.quad(outer[j-1],outer[j],inner[j],inner[j-1],finish)
    for j in range(8):
        m.tri(rings[-1][j-1],rings[-1][j],vent(0,0,.0018),blackout)
    for j in range(-4,5):
        u=.0103*j
        m.quad(vent(u-.003,-.018,.0021),vent(u,-.018,.0025),
               vent(u+.004,.018,.0027),vent(u+.001,.018,.0023),graphite)


def _leather(m, boulevard):
    if boulevard:
        hide = m.mat((.034,.033,.032),.635,kind=5)
        padded = m.mat((.020,.021,.022),.53,kind=5)
        rim = m.mat((.026,.025,.025),.448,kind=5)
    else:
        hide = m.mat((.026, .027, .029), .67, kind=5)
        padded = m.mat((.014, .016, .019), .56, kind=5)
        rim = m.mat((.021, .022, .024), .42, kind=5)
    thread = m.mat((.085, .074, .065), .81)
    return hide,padded,rim,thread


def build(m, moving=False, *, boulevard=False):
    hide,padded,rim,thread = _leather(m,boulevard)
    graphite = m.mat((.021, .024, .028), .38, .23)
    blackout = m.mat((.003, .004, .005), .87)
    piano = m.mat((.011, .013, .016), .1, kind=4)
    satin = m.mat((.23, .245, .261), .33, .77)
    nickel = m.mat((.39, .403, .41), .18, .92)
    led = m.mat((.36, .36, .36), .45, emit=(.203,.25,.274) if boulevard else (.27, .341, .385))
    dim = m.mat((.13, .14, .15), .55, emit=(.047,.065,.08) if boulevard else (.066, .095, .124))
    warning = m.mat((.31, .021, .014), .4, emit=(.51, .033, .015))
    amber = m.mat((.36, .11, .04), .4, emit=(.58, .158, .04))
    screen = m.mat((.008, .011, .014), .23, emit=(.0011, .0025, .0046))

    def sweep(paths, mats):
        """Join adjacent cross-sections. Keep hard edges at material changes."""
        prev = None
        for path in paths:
            if prev:
                for j, mat in enumerate(mats):
                    m.quad(prev[j], path[j], path[j+1], prev[j+1], mat)
            prev = path

    # Return the upper pad to the glass with a rolled edge. The demister is
    # recessed in this surface, following the plan curvature of the cowl.
    def pad(x,y,z):
        back = max(0.,1-((x+.265)/.85)**2)
        forward = max(0.,min(1.,(y-.70)/.2))
        recess = max(0.,min(1.,(.247-abs(x-.014))/.043))
        shoulder = max(0.,1-((x-.075)/.328)**2)**2
        base = .005*cos(x*9) - .025*(x+.35)**2
        crest=max(0.,1-((y-.909)/.127)**2)**2
        if boulevard:
            # Roll the pad underneath the hood. A linear notch cut into the
            # coarse shoulder produced alternating triangular facets here.
            r = max(0.,min(1.,(.243-abs(x-_CENTER))/.049))
            t = max(0.,min(1.,(.788-y)/.113))
            sink = .105*r*r*(3-2*r)*t*t*(3-2*t)
            # Broad transverse camber, easing into the glass at either end.
            # Pull the recess closed before the side demister and A pillar.
            u=(x+.218)/.875
            span=max(0.,min(1.,(y-.604)/.251))
            span=span*span*(3-2*span)
            wrap=.010-.106*u*u+.008*sin(5*x+.2)
            fall=.010-.028*u*u
            f=max(0.,min(1.,(x-.370)/.138))
            end=f*f*(3-2*f)
            # The passenger-side arc terminates in a tight solid bridge at
            # the right windscreen seal, rather than a slot under the trim.
            shoulder_z=max(0.,1-((y-.874)/.140)**2)**2
            close=max(0.,min(1.,(y-.781)/.049,(.986-y)/.045))
            close=close*close*(3-2*close)*end
            # A single, softly crowned pad shoulders into the higher glass
            # seal. Keep the quarter light outlet below the mirror sightline.
            crown=.006+.006*cos(4*x-.22)
            inset=max(0.,min(1.,(y-.822)/.098))
            inset=inset*inset*(3-2*inset)
            return (x,y+(wrap+.044*end)*span+.012*close-.020*inset*(1-end),
                    z+fall*(.42+.58*span)-sink+.012*end*shoulder_z
                    +(.883-z)*close+((crown-.004)*span-.026*inset)*(1-end))
        return (x,y+(.033*back-.030)*forward+.023*crest,
                z+base-.116*recess*max(0.,min(1.,(.853-y)/.115))+.009*shoulder*forward+.019*crest)

    profile = ((.58,.7),(.6,.82),(.616,.862),(.63,.872),
               (.66,.883),(.76,.895),(.834,.901),(.871,.898),
               (.890,.895),(.899,.891),(.902,.886),(.903,.874),
               (.938,.853),(.944,.864),(.948,.866),(.956,.860),
               (.967,.843),(.994,.807),(1.057,.754),(1.108,.719))
    if boulevard:
        _upper_pad(m,pad,hide,padded,graphite,blackout)
        # Close the footwell behind the two registers without intersecting
        # the instrument cluster or the contact surfaces of the wheel.
        m.box((-.195,.729,.714),(1.405,.036,.217),blackout)
    else:
        sweep(([pad(i*.0125,y,z) for y,z in profile] for i in range(-90,49)),
              [hide]*10+[graphite,blackout,blackout,graphite]+[hide]*5)
        for i in range(-83,43):
            x=i*.0125
            m.quad(pad(x,.903,.883),pad(x+.003,.903,.883),
                   pad(x+.003,.942,.861),pad(x,.942,.861),graphite)
            m.tube(pad(x,.895,.894),pad(x+.0125,.895,.894),.0017,padded,5)

    # Vented scuttle and an off-centre bonnet, looking from the right-hand seat.
    coat=m.mat((.015,.022,.028),.115,.51,kind=3)
    def shell(u,v):
        x=-.39+u*.921
        y=1.189+v*.893-.178*v*abs(u)**2.6-.018*u*u
        z=.735+.013*sin(v*pi)-.152*v-.138*v**5-.023*u*u
        ridge=(abs(u)-(.629+.072*v))/.074
        z+=.0058*max(0,1-ridge*ridge)**2+.019*abs(u)**7
        if boulevard:
            # Maintain the shallow strip of bodywork beyond the higher
            # scuttle, blending back into the original hinge and shut lines.
            z+=.034*(1-u**6)*sin(pi*v*.87)
        return x,y,z
    def bonnet(u,v):
        x0,y0,z0=shell(u-.0001,v)
        x1,y1,z1=shell(u+.0001,v)
        _,y2,z2=shell(u,v-.0001)
        _,y3,z3=shell(u,v+.0001)
        row=(z3-z2)/(y3-y2)
        side=(z1-z0-row*(y1-y0))/(x1-x0)
        scale=1/sqrt(1+side*side+row*row)
        return shell(u,v),(-side*scale,-row*scale,scale)
    for i in range(96):
        for j in range(16):
            pts,ns=zip(*(bonnet((i+di)/48-1,(j+dj)/16) for di,dj in [(0,0),(1,0),(1,1),(0,1)]))
            m.quad(*pts,coat,ns)
    m.box((-.33,1.135,.681),(1.766,.157,.039),blackout)
    m.box((-.28,1.186,.682),(1.741,.043,.078),blackout)
    m.box((-.30,1.075,.662),(1.75,.159,.104),blackout)
    for y in (1.073,1.094,1.116):
        m.tube((-1.12,y,.708),(.54,y,.708),.003,rim,6)

    offset = _CENTER

    def hood(x, depth):
        if boulevard:
            # Short, broad instrument hood with a shallow downturn. A low
            # trailing edge keeps the full plenum visible across the dash.
            u=x/.998 if x>0 else x/1.012
            drop=.011*u*u+.045*u**4+.112*u**8
            t=depth
            reveal=.010*max(0.,1-(u/.68)**2)**2
            y=.590+.216*t+(.043*u*u+reveal)*(1-t)
            # The foam-backed skin rolls away from the driver before
            # falling back into the pad. Preserve both ends at the crown.
            crown=.051*t*(1-t)**2*(1-u*u)
            z=1.000-.033*t-.082*t*t+crown-drop*(1-.80*t)
            return offset+x*(.251+.066*t),y,z
        # Asymmetric brow, wrapped lip and the narrowing return at the windscreen.
        u = x/(1.01 if x < 0 else .99)
        drop = .152*u**4 + .029*u*u
        t = depth
        y = .598 + .047*u*u + .363*t
        z = 1.047 - drop*(1-.57*t) - .079*t - .124*t*t
        return offset+x*(.229+.024*t), y, z

    def hood_section(x):
        a, b, c = hood(x, 0)
        if boulevard:
            # Dark underside, narrow reveal, then a tightly radiused upper
            # skin. Both returns lie outside the clear instrument cover.
            lip=[(a,b+dy,c+dz) for dy,dz in
                 ((.038,-.017),(.020,-.016),(.010,-.015),(.004,-.015),
                  (.001,-.014),(-.001,-.013),(-.003,-.011),(-.004,-.009),
                  (-.004,-.006),(-.003,-.003))]
            # The wrapped front of the hood turns into a recessed joint
            # along the top. Trace the bead around both falling shoulders.
            for t,dz in ((0.,0.),(.023,.001),(.059,.001),(.077,.0005),
                         (.084,-.0016),(.096,-.0016),(.104,.0002)):
                x0,y0,z0=hood(x,t)
                lip.append((x0,y0,z0+dz))
            return lip+[hood(x,j/16) for j in range(2,17)]
        lip = [(a, b+.088, c-.032), (a, b+.021, c-.038),
               (a, b+.01, c-.038), (a, b-.001, c-.034),
               (a, b-.001, c-.0315), (a, b-.002, c-.026),
               (a, b-.005, c-.02), (a, b-.005, c-.013),
               (a, b-.0035, c-.007), (a, b-.001, c-.003)]
        return lip + [hood(x, j/12) for j in range(13)]

    brow = [blackout,graphite,piano,satin,piano]+[padded]*17
    if boulevard:
        top=m.mat((.020,.019,.019),.49,kind=5)
        lip_finish=m.mat((.125,.129,.132),.30,.44)
        brow=[blackout,blackout,piano,lip_finish,graphite]+[padded]*3+[hide]*5
        brow+=[padded,blackout,padded]+[top]*15
        _upholstery(m,(hood_section(i/64) for i in range(-64,65)),brow)
        # A single topstitch sits on the turn of the wrapped nose.
        yarn=m.mat((.153,.137,.114),.72,kind=5)
        def stitch(x,v):
            a,b,c=hood(x,.054)
            return a,b+v,c+.00135
        for i in range(-51,52):
            x=i*.0189
            m.quad(stitch(x,0.),stitch(x+.0122,0.),stitch(x+.0122,.0006),
                   stitch(x,.0006),yarn)
    else:
        sweep((hood_section(i/36) for i in range(-36,37)),brow)
        for row in (.009,.013):
            for i in range(-51, 52):
                x = i*.0189
                a, b, c = hood(x, 0)
                d, e, f = hood(x+.0122, 0)
                m.quad((a,b-.0053,c-row),(d,e-.0053,f-row),
                       (d,e-.0053,f-row-.00058),(a,b-.0053,c-row-.00058),thread)

    panel, rectangle, strip, label = _cluster(m, boulevard)

    def surround(u):
        x=.217*u
        return [panel(x, .098-.103*u**6, -.008),
                panel(x,-.104,-.008), panel(x,-.105,.002),
                panel(x,-.103,.055), panel(x,-.11,.06)]

    sweep((surround(i/32) for i in range(-32,33)), [blackout, graphite, graphite, piano])
    if boulevard:
        # Close the reveal between the cover and the underside of the
        # brow. The pad continues behind both ends of the dial cluster.
        def reveal(u):
            a,b,c=hood(u,0)
            return [(a,b+.010,c-.015),panel(.214*u,.096-.102*u**6,.041-.010*u*u),
                    surround(u)[0]]
        sweep((reveal(i/64) for i in range(-64,65)),[blackout,graphite])
    # Recessed LCD. Its matte reveal casts a fine border around the active
    # display without obscuring the independently animated segments.
    rectangle(0,.005,.061,.108,.0001,piano)
    rectangle(0,.005,.056,.104,.0004,screen)
    def frame(w,h,depth):
        return [panel(s*w,.005+t*h,depth) for s,t in
                ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
    inner = frame(.028,.052,.0004)
    lip = frame(.030,.054,.0048)
    outer = frame(.032,.056,.0010)
    for j in range(4):
        m.quad(inner[j],inner[j+1],lip[j+1],lip[j],graphite)
        m.quad(lip[j],lip[j+1],outer[j+1],outer[j],piano)
    if not moving:
        gauge(m, 90, boulevard=boulevard)
    label("km/h",.013,.009,.0047,.00064,.0008,dim)
    label("D",-.017,.008,.007,.0009,.0008,led)
    rectangle(0,-.001,.048,.00072,.0008,dim)
    label("20184",.003,-.014,.005,.00053,.0008,dim)
    for i in range(10):
        rectangle(i*.0045-.020,-.031,.0031,.0032,.0008,dim if i>5 else led)

    def dial(x, rpm):
        def radial(r, angle):
            a = radians(angle)
            return x+r*cos(a), r*sin(a)

        def arc(r, a, h):
            u, v = radial(r,a)
            return panel(u,v,h)

        # Machined bezel. Each annulus has its own depth and finish.
        profile = ((.028, .000), (.047, .000), (.049, .001), (.066, .001),
                   (.068, .002), (.069, .004), (.072, .004), (.073, .01),
                   (.074, .015), (.075, .0165), (.076, .016), (.078, .013),
                   (.079, .008), (.0795, -.008))
        mats=[blackout,graphite,blackout,graphite,dim,blackout,piano,graphite,
              nickel,satin,graphite,piano,blackout]
        sweep(([arc(r, a, z) for r,z in profile] for a in range(0,361,5)), mats)
        for a in range(0,360,5):
            m.tri(panel(x,0,0),arc(.028,a,0),arc(.028,a+5,0),blackout)
        count=40 if rpm else 90
        for i in range(count+1):
            angle=219-258*i/count
            red=rpm and i>=33
            major=i%5==0
            strip(radial(.057 if major else .062,angle),radial(.066,angle),
                  .0016,.0015 if major else .00072,warning if red else led if major else dim)
            if major and (rpm or i%10==0):
                a,b=radial(.049 if rpm else .046,angle)
                label(str(i//5 if rpm else i*2),a,b,.0095 if rpm else .0087,
                      .001,.00175,warning if red else led)
        if rpm:
            label("1000",x,-.022,.004,.0006,.0019,dim)
        else:
            label("km/h",x,-.022,.004,.0006,.0019,dim)
        m.tube(panel(x,0,.001),panel(x,0,.009),.011,graphite,24)
        m.tube(panel(x,0,.009),panel(x,0,.010),.009,piano,24)
        m.tube(panel(x,0,.010),panel(x,0,.011),.0041,satin,20)

    dial(-.114,True)
    dial(.114,False)
    _cover(m,panel,graphite,piano,blackout)

    # Horizontally slatted side vents, piano-black fascia and thumbwheels.
    for side in (-1,1):
        x=side*(.287 if side<0 else .273)
        width=.113 if side<0 else .089
        if boulevard:
            # A single rolled recess, with a thin metal inlay catching the
            # light along the shoulder. The vanes sit behind the bezel.
            def bezel(y,w,h,r,centre=.849):
                for i,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                    for j in range(5):
                        a=(i+j*.25)*pi*.5
                        yield (x+sx*(w*.5-r)+r*cos(a),y,
                               centre+sz*(h*.5-r)+r*sin(a))
            rings=[list(bezel(*params)) for params in
                   ((.698,width+.024,.114,.018,.811),(.657,width+.021,.116,.016,.834),
                    (.621,width+.019,.117,.014,.845),(.596,width+.016,.115,.013),
                    (.589,width+.012,.108,.012),(.587,width+.009,.104,.011),
                    (.587,width+.006,.101,.009),(.588,width,.094,.008),
                    (.599,width-.005,.089,.006))]
            sweep(([row[i%20] for row in rings] for i in range(21)),
                  (padded,padded,padded,padded,piano,satin,graphite,blackout))
            for i in range(20):
                m.tri(rings[-1][i-1],rings[-1][i],(x,.599,.849),blackout)
            # The movable vanes have a rolled leading edge. Their short
            # inclined tops pick up the side-light, with a gap behind.
            blade=m.mat((.031,.033,.033),.42,kind=5)
            for j in range(8):
                z=.810+j*.011
                half=width*.5-(.005 if j in (0,7) else .003)
                vane=[(.598,z-.0025),(.589,z+.001),(.588,z),(.589,z-.0015),(.598,z-.005)]
                sweep(([(x+tip,y,h) for y,h in vane] for tip in (-half,half)),
                      [blade,satin,graphite,blackout])
            m.box((x,.584,.855),(.037,.011,.009),piano)
            m.box((x,.578,.855),(.033,.002,.002),nickel)
            continue
        for y,w,h,mat in ((.625,width+.014,.112,piano),(.619,width+.004,.099,satin),
                          (.616,width,.094,graphite),(.615,width-.006,.088,blackout)):
            m.box((x,y,.849),(w,.006,h),mat)
        for j in range(8):
            m.box((x,.607,.81+j*.011),(width-.011,.015,.003),graphite)
            m.box((x,.599,.811+j*.011),(width-.012,.001,.0008),satin)
        m.box((x,.595,.856),(.038,.012,.011),piano)
        m.box((x,.588,.856),(.035,.002,.002),nickel)

    if boulevard:
        # The fixed column ends inside the rotating horn pad. Its axis
        # points away from the driver and down towards the firewall.
        center=np.asarray(STEERING_CENTER)
        axis=np.array((0,.954,-.30))
        m.tube(center+.035*axis,center+.146*axis,.047,graphite,32)
        m.tube(center+.141*axis,center+.224*axis,.035,blackout,28)
        m.tube(center+.017*axis,center+.057*axis,.046,blackout,32)
        if moving:
            return  # The steering assembly is instanced in Motorway.setup.
    _wheel(m,STEERING_CENTER,boulevard,hide,padded,rim,thread)


def steering(m, *, braced=False):
    """One steering assembly, with corresponding vertices in both grip poses.

    Pair the two meshes before BVH sorting. The column, spokes and leather
    have identical local coordinates and therefore zero displacement.
    """
    _wheel(m,(0.,0.,0.),True,*_leather(m,True),braced=braced)


def _wheel(m,center,boulevard,hide,padded,rim,thread,*,braced=False):
    x,y,z=center

    def wheel(a, b, radius=.0188):
        ca, sa = cos(a), sin(a)
        r=.178+radius*cos(b)
        h=.91*radius*sin(b)
        return x+r*sa, y+.30*r*ca-.954*h, z+.954*r*ca+.30*h

    def surface(a, b):
        cb, sb = cos(b), sin(b)/.91
        k=sqrt(cb*cb+sb*sb)
        return (sin(a)*cb/k, (.30*cos(a)*cb-.954*sb)/k,
                (.954*cos(a)*cb+.30*sb)/k)

    # The mirror check catches the right spoke and the seam below it.
    # Keep the cropped rim for the fixed forward view on the expressway.
    span=90 if boulevard else 50
    for i in range(-span,span):
        a,b=radians(2*i),radians(2*i+2)
        for j in range(22):
            lo,hi=2*pi*j/22,2*pi*(j+1)/22
            m.quad(wheel(a,lo),wheel(b,lo),wheel(b,hi),wheel(a,hi),
                   rim if abs(i)<25 else hide,
                   normals=(surface(a,lo),surface(b,lo),surface(b,hi),surface(a,hi)))
        for seam in (1.55,1.78):
            m.quad(wheel(a,seam,.01895),wheel(b,seam,.01895),
                   wheel(b,seam+.052,.01895),wheel(a,seam+.052,.01895),padded)
    for i in (range(-149,150) if boulevard else range(-73,74)):
        a=i*.021
        for start,end in ((1.54,1.69),(1.68,1.81)):
            m.quad(wheel(a,start,.0191),wheel(a+.004,start,.0191),
                   wheel(a+.012,end,.0191),wheel(a+.008,end,.0191),thread)

    if boulevard:
        _wheel_core(m,center,padded,hide)
        _driver_grip(m, wheel, braced)


def _wheel_core(m,center,padded,hide):
    """Three swept spokes and a rounded, recessed airbag housing."""
    x,y,z=center
    trim=m.mat((.101,.106,.111),.37,.65)

    def local(u,v,d):
        return x+u,y+.30*v-.954*d,z+.954*v+.30*d

    # Radius, half width across the spoke, depth and half thickness.
    for a in (radians(-95),radians(95),pi):
        prev=None
        for r,w,d,h in ((.042,.039,-.015,.021),(.079,.034,-.014,.019),
                        (.113,.026,-.010,.015),(.144,.022,-.006,.013),
                        (.158,.024,-.004,.013),(.174,.03,-.003,.014)):
            row=[]
            for i in range(16):
                b=i*pi/8
                side=w*cos(b)*(1+.36*sin(b)**2)
                depth=d+h*sin(b)*(1+.36*cos(b)**2)
                row.append(local(r*sin(a)+side*cos(a),r*cos(a)-side*sin(a),depth))
            if prev:
                for i in range(16):
                    m.quad(prev[i-1],prev[i],row[i],row[i-1],trim if i in (2,7) else hide)
            prev=row

    profile=((.030,-.041),(.065,-.035),(.078,-.016),(.079,.004),
             (.075,.012),(.069,.016),(.053,.019))
    prev=None
    for i in range(49):
        b=2*pi*i/48
        row=[local(r*cos(b),.86*r*sin(b),d) for r,d in profile]
        if prev:
            for j in range(1,len(row)):
                m.quad(prev[j-1],prev[j],row[j],row[j-1],padded)
            m.tri(prev[-1],row[-1],local(0,0,.021),padded)
        prev=row


def _driver_grip(m, wheel, braced):
    """The palm and fingers close around the same moving leather grip."""
    # Stations in mm: outward from rim, along rim towards little finger,
    # towards driver, half width, half thickness, section roll in degrees.
    # Transport the entire grip around the actual leather, including the
    # inside of the curled fingers. The wrist leaves the rim on a tangent.
    angle = radians(48)
    palm = m.mat((.293,.158,.106),.57,kind=40)
    skin = m.mat((.251,.125,.081),.55,kind=40)
    joint = m.mat((.257,.107,.074),.57,kind=40)
    fold = m.mat((.164,.064,.048),.64,kind=40)
    vein = m.mat((.226,.121,.086),.56,kind=40)
    web = m.mat((.225,.110,.072),.59,kind=40)
    nail = m.mat((.341,.182,.146),.39,kind=40)
    cuticle = m.mat((.271,.121,.084),.55,kind=40)
    tip_edge = m.mat((.409,.288,.215),.44,kind=40)
    cuff = m.mat((.029,.037,.047),.69)
    twill = m.mat((.033,.040,.049),.69)
    welt = m.mat((.038,.041,.046),.61)

    def loft(stations, finishes, *, n=18, dorsum=False, thumb=False, finger=False, sleeve=False):
        # Rounded longitudinal interpolation, with shared normals across
        # material seams. Flatten the back slightly over the metacarpals.
        rows = np.asarray(stations,dtype=float)
        a = np.arange(n)*2*pi/n
        c,s = np.cos(a),np.sin(a)
        if dorsum:
            c,s = c*(1+.14*s*s),s*(1+.19*c*c)
        u,v,d,w,h,roll = rows.T[:,:,None]
        b = np.deg2rad(roll)
        rise = h*c
        rings = np.stack((u+np.cos(b)*rise,v+w*s,d+np.sin(b)*rise),axis=-1)
        if thumb:
            # The thumb reaches along the wheel. Transport each section
            # perpendicular to its phalanx, turning the nail towards the eye.
            tangent=np.gradient(rows[:,:3],axis=0)
            tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
            side=np.cross((0.,0.,1.),tangent)
            side/=np.linalg.norm(side,axis=1,keepdims=True)
            back=np.cross(tangent,side)
            across=side*np.cos(b)+back*np.sin(b)
            normal=back*np.cos(b)-side*np.sin(b)
            rings=(rows[:,None,:3]+across[:,None,:]*(w*s)[...,None]
                   +normal[:,None,:]*(h*c)[...,None])
        slope = np.gradient(rings,axis=0)
        sections = []
        for t in (0,.333,.667):
            sections.append(rings[:-1]*(1-t)**2*(1+2*t)+rings[1:]*t*t*(3-2*t)
                            + t*(1-t)*((1-t)*slope[:-1]-t*slope[1:]))
        p=np.concatenate((np.stack(sections,axis=1).reshape(-1,n,3),rings[-1:]))
        if dorsum:
            # Tendons fan from a narrow wrist to four separate knuckles.
            # Work on the interpolated surface so soft valleys survive the
            # changing width of the palm, rather than corrugating each ring.
            along=np.arange(len(p))[:,None]/3
            spread=np.clip((along-1)/5,0,1)
            offset=s[None,:]
            relief=np.zeros_like(p[:,:,0])
            for base,tip,weight in ((-.38,-.72,1.),(-.11,-.25,1.22),
                                    (.13,.23,.94),(.34,.70,.61)):
                delta=offset-(base+(tip-base)*spread)
                relief+=weight*(1.45*np.exp(-(delta/.126)**2-((along-4)/2.5)**2)
                                +3.09*np.exp(-(delta/.187)**2-((along-5.9)/1.44)**2))
            # A shallow Y-shaped vein and two short compression lines
            # fade into the skin before crossing the knuckles.
            path=.14+.17*np.sin(1.27*along+.54)-.082*along
            channels=np.maximum(np.exp(-((offset-path)/.092)**2),
                                np.exp(-((offset-path-.34*(along-3))/.075)**2))
            channels*=np.exp(-((along-3.45)/1.55)**2)*np.maximum(c,0)
            relief+=channels*.61
            for crease in (2.16,2.55):
                relief-=1.12*np.exp(-((along-crease-.31*offset)/.22)**2-(offset/.65)**2)
            if braced:
                relief*=1.36
            p[:,:,0]+=np.maximum(c,0)*relief
            p[:,:,2]+=.58*np.maximum(c,0)*relief
            p[:,:,2]-=1.85*np.exp(-((along-4.6)/1.7)**2-(s/.3)**2)
            # The web spreads below the extended first metacarpal, then
            # narrows again before the knuckle, freeing the index to curl.
            web_side=np.clip((-s-.28)/.72,0,1)
            saddle=np.exp(-((along-3.21)/1.30)**2)
            p[:,:,0]-=web_side*saddle*(3.32+.54*braced)
            p[:,:,1]+=web_side*(1.6*np.exp(-((along-5.6)/.89)**2)
                                 -(3.16+.52*braced)*saddle)
            p[:,:,2]+=web_side*(2.4*saddle-.8*np.exp(-((along-5.2)/.72)**2))
            # The radial side of the wrist flares at the base of the thumb.
            styloid=np.exp(-((along-2.5)/.59)**2-((s+.65)/.31)**2)
            p[:,:,0]+=1.2*styloid*np.maximum(c,0)
            p[:,:,1]-=.9*styloid
        if sleeve:
            # Gather the cloth diagonally as it enters the ribbed cuff.
            along=np.arange(len(p))[:,None]/3
            fold_line=along+.37*s+.19*c
            pleat=(2.8*np.sin(4*a+.5*along)+1.9*np.cos(7*a-.35*along))
            pleat*=np.exp(-((along-8.3)/2.44)**2)
            pleat-=4.6*np.exp(-((fold_line-8.95)/.43)**2)
            pleat+=.38*np.cos(10*a+.63)*np.clip((6.2-along)*1.8,0,1)
            pleat+=.64*np.exp(-((along-4.95+.28*s)/.32)**2)
            p[:,:,0]+=c*pleat
            p[:,:,1]+=s*pleat
            p[:,:,2]+=.9*np.sin(3*a+.6)*np.exp(-((along-2)/3.6)**2)
            p[:,:,2]+=(5.2*s-3.4*c)*np.exp(-((along-7.6)/2.6)**2)
        if thumb:
            # The two small flexion creases taper out before the nail bed.
            # Shape the plate on the same grid so it cannot lift off under load.
            along=np.arange(len(p))[:,None]/3
            lines=np.exp(-((along-6.77-.33*s)/.21)**2)+.79*np.exp(-((along-7.49-.2*s)/.19)**2)
            lines+=.47*np.exp(-((along-4.26-.34*s)/.14)**2)
            bed=np.abs((along-10.94-.19*s)/1.84)**2.36+np.abs((s+.11)/.704)**2.8
            plate=np.clip((1.25-bed)*2.2,0,1)*np.maximum(c,0)
            p[:,:,2]+=.53*plate-.82*lines*np.maximum(c,0)
            ridge=np.exp(-((along-6.86-.24*s)/.96)**2)*np.maximum(c,0)
            p[:,:,2]+=1.31*ridge*(1.1-.43*s)
            p[:,:,0]-=.92*ridge*s**2
            lines+=.54*np.exp(-((along-7.96-.22*s)/.27)**2)
            # Extensor tendon from the wrist to the first thumb knuckle.
            track=np.exp(-((s+.13+.09*along)/.26)**2-((along-3.9)/1.7)**2)
            p[:,:,2]+=1.85*track*np.maximum(c,0)
            p[:,:,0]+=.91*track*np.maximum(c,0)
            boundary=(bed[:-1]+bed[1:])*.5
            boundary=.5*(boundary+np.roll(boundary,1,axis=1))
        if finger:
            # Short, off-axis folds on the visible side of each knuckle.
            along=np.arange(len(p))[:,None]/3
            wrinkle=(np.exp(-((along-1.28-.28*s)/.16)**2)
                     +.77*np.exp(-((along-1.83-.22*s)/.15)**2))
            wrinkle*=np.clip(.45+.63*c-.56*s,0,1)
            pad=np.exp(-((along-2.5)/.84)**2)*np.maximum(c,0)
            p[:,:,0]+=1.38*pad*(.6-.51*s)
            p[:,:,0]-=.82*wrinkle*c
            p[:,:,1]-=.66*wrinkle*s
            if rows[0,1]<-25:
                p[:,:,1]-=3.6*np.exp(-((along-2.65)/2.15)**2)
        if braced:
            # The forearm takes the load first. Carry the cuff and wrist
            # forward together; fade to zero where the hand meets the rim.
            u,v,d=p.transpose(2,0,1)
            load=np.clip((d-8)/68,0,1)
            load=load*load*(3-2*load)
            u-=3.2*load
            v+=4.6*load
            d-=9.5*load+.037*np.maximum(0,d-88)
            if thumb:
                # The joint rolls inward and the pad sinks into the leather.
                joint_load=np.exp(-((along-5.8)/3.8)**2)
                v+=4.5*joint_load
                d-=3.6*joint_load
                u+=1.65*np.exp(-((along-3.5)/2.3)**2)-1.1*joint_load
                # The thumb rolls over the near shoulder as pressure rises.
                reach=np.clip((along-7)/6,0,1)
                u+=4.3*reach
                v+=2.1*reach
                d-=1.7*reach
                d-=.11*lines*np.maximum(c,0)
            elif finger:
                # Expose the proximal knuckles and draw the pads inward.
                # The distal contacts on the far side stay planted.
                # Use distance, not ring number, across the tightly spaced
                # flexion creases so those triangles cannot fold backwards.
                flex=np.exp(-((d-6)/13)**2)*np.clip((u-9)/10,0,1)
                u+=flex*(2.82*np.maximum(c,0)-.8)
                d-=1.47*flex
                v-=.038*v*flex
        u,v,d=(p*.001).transpose(2,0,1)
        # Compress the pads against the elliptical grip. A small overlap
        # keeps the skin in contact between the rim's polygon vertices.
        squash = np.maximum(1.,.0185 / np.maximum(np.hypot(u,d/.91),1e-6))
        u,d = u*squash,d*squash
        # A fixed hand span follows a shorter arc on the outside of the rim.
        bend = np.clip((.079-d)/.035,0,1)
        a = angle+bend*v/(.178+u)
        radial = np.stack((np.sin(a),.30*np.cos(a),.954*np.cos(a)),axis=-1)
        tangent = np.array((cos(angle),-.30*sin(angle),-.954*sin(angle)))
        pos = np.asarray(wheel(angle,0,0)) + radial*(.178+u)[...,None] \
            - .178*np.array((sin(angle),.30*cos(angle),.954*cos(angle))) \
            + d[...,None]*np.array((0,-.954,.30)) + ((1-bend)*v)[...,None]*tangent
        dx = np.gradient(pos,axis=0)
        dy = np.roll(pos,-1,axis=1)-np.roll(pos,1,axis=1)
        normals = np.cross(dy,dx)
        normals /= np.maximum(1.e-12,np.linalg.norm(normals,axis=2,keepdims=True))
        if dorsum or finger:
            # Smooth the transition across the exposed index knuckle.
            mound=np.exp(-((u-.032)/.011)**2-((v+.032)/.013)**2-((d-.018)/.011)**2)
            ridge=np.array((.10,-.62,.78))
            side=normals@ridge
            blend=.89*mound*np.clip((np.abs(side)-.04)*3.,0,1)
            normals+=(ridge*np.sign(side)[...,None]-normals)*blend[...,None]
            normals/=np.maximum(1.e-12,np.linalg.norm(normals,axis=2,keepdims=True))
        if thumb or dorsum:
            # The web is continuous skin. Ease the two loft normals into a
            # shared tangent at the exposed saddle, away from the nail and rim.
            blend=np.exp(-((u-.003)/.014)**2-((v+.018)/.022)**2-((d-.043)/.021)**2)
            common=np.array((-.21,-.955,.206))
            facing=normals@common
            weight=.94*blend*np.clip((np.abs(facing)-.06)*3.2,0,1)
            normals+=(common*np.sign(facing)[...,None]-normals)*weight[...,None]
            normals/=np.maximum(1.e-12,np.linalg.norm(normals,axis=2,keepdims=True))
        for i in range(len(pos)-1):
            for j in range(n):
                mat=finishes[i//3]
                if mat==skin and c[j]<-.55:
                    mat=palm
                if dorsum and channels[i,j]>.53:
                    mat=vein
                if finger and wrinkle[i,j]>.53:
                    mat=web
                if thumb and c[j]>.24:
                    if 5.7<along[i,0]<8.5 and lines[i,j]>.34:
                        mat=web
                    if boundary[i,j]<1.16:
                        mat=cuticle if boundary[i,j]>.82 else nail
                        if i>=37 and boundary[i,j]<.97:
                            mat=tip_edge
                m.quad(pos[i,j-1],pos[i,j],pos[i+1,j],pos[i+1,j-1],mat,
                       normals=(normals[i,j-1],normals[i,j],normals[i+1,j],normals[i+1,j-1]))

    # Wrist merges into the cuff. Lower knuckles slope away from the index.
    loft((( 6,40,105,24,15, 3),( 9,30,85,26,16, 5),(9,18,61,32,19,14),
          (11,10,48,38,19.5,24),(16,4,35,41,17,32),(23,1,21,42,14,24),
          (27, 0,10,40,11,12),(26,0,5,39,10,7),(25,0,-1,36,8,0),
          (24,0,-4,33, 4,-8),(23,0,-5,30,.1,-10)),
         (skin,skin,skin,skin,skin,skin,skin,joint,skin,skin),n=72,dorsum=True)

    # Proximal joints, two fine creases on the flexed index, then the pads
    # of the distal phalanges disappearing behind the inner leather edge.
    for y,k,knuckle in ((-32,1.04,1.7),(-10,1.04,3.6),(11,.98,1.05),(30,.91,-2)):
        # The shorter little finger reaches only the back of the leather.
        # Curling all four equally exposes its tip below the thumb web.
        tip=((-10,y,-24,7,7,-117),(-13,y,-22,6,6,-128),
             (-16,y,-20,4,4,-138),(-17,y,-18,.1,.1,-146)) if y>20 else (
             (-13,y,-21,8*k,8*k,-132),(-17,y,-16,8*k,7*k,-143),
             (-18,y,-13,5*k,4*k,-149),(-19,y,-11,.1,.1,-154))
        loft(((24,y,24,6*k,5*k,23),(29+.55*knuckle,y,15,9.5*k,9.4*k,17),
              (30+knuckle,y,8,10.1*k,10.7*k,8),
              (29+.45*knuckle,y,-4,10*k,10*k,-8),
              (28,y,-9,9.6*k,9.2*k,-16),(27.7,y,-10,9.4*k,8.9*k,-19),
              (27.1,y,-11,9.5*k,9.4*k,-22),(26.7,y,-12,9.4*k,9.1*k,-24),
              (25,y,-16,9.8*k,10*k,-37),(21,y,-20,10*k,10*k,-55),
              (10,y,-25,9*k,8*k,-76),(-4,y,-25,8*k,8*k,-102),*tip),
             (skin,skin,joint,skin,fold,joint,joint,joint,joint,skin,skin,palm,palm,palm,palm),
             finger=True)

    # The distal pad crosses the stitch line on the near side of the rim.
    # Leave the saddle open beneath the curled index knuckle.
    loft(((11,-4,49,9,9,-8),(4,-14,45,17,14,-8),(-.4,-22,41,18,14,-9),
          (-3.8,-30,36.8,16,13.2,-11),(-5.8,-37,31.8,13.8,12,-14),
          (-5.7,-43,28.3,11.6,11.1,-16),(-4.7,-48.3,26.3,10.8,10.1,-19),
          (-2.7,-53,26,11.7,10.7,-21),(.35,-57,25.7,10.9,10.3,-23),
          (3.2,-61.3,25.4,10.4,9.9,-25),(5.9,-66,24.8,10.3,9.4,-26),
          (8.2,-70.4,23.8,10.1,8.9,-27),(9.9,-73.5,23,9,7.7,-28),
          (11,-75.4,22.4,6,5,-29),(11.8,-76.6,21.9,.1,.1,-30)),
         (skin,skin,skin,web,skin,skin,joint,joint,skin,skin,skin,skin,palm,palm),
         n=48,thumb=True)

    # Jacket cuff with a folded return. The higher grip extends the
    # forearm while the elbow stays low, inboard of the door card.
    loft(((9,29,81,24,14,-7),(9,29,78,34,24,-7),(9,30,79,36,26,-7),
          (8,30,81,36,26,-7),(8,31,85,35,25,-7),(8,34,94,35,25,-4),
          (7,37,99,37,27,-1),(6,40,102,40,30,5),(4,44,109,47,37,8),
          (3,49,114,42,33,10),(0,58,125,48,41,2),(-9,78,145,45,38,-6),
          (-35,123,195,51,47,0),(-80,191,295,62,59,0),(-131,246,368,72,72,0)),
         (cuff,welt,welt,cuff,cuff,cuff)+(twill,)*8,n=32,sleeve=True)
