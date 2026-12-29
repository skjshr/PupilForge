"""Right-hand drive interior. All dimensions are metres relative to the eye."""
from math import cos, hypot, pi, radians, sin, sqrt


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


def _cluster(m):
    # Instrument panel local axes. The dial normals face up and aft.
    def panel(x, y, h):
        return x+_CENTER, .662+.42*y-.9075*h, .879+.9075*y+.42*h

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


def gauge(m, kmh):
    """Only the speed display and moving pointers. Keep the same gear under braking."""
    _, _, strip, label = _cluster(m)
    lcd = m.mat((.24, .26, .26), .47, emit=(.36, .417, .45))
    warning = m.mat((.31, .021, .014), .4, emit=(.51, .033, .015))
    hot = m.mat((.4, .04, .018), .23, emit=(1.1, .071, .02))
    speed = min(180, max(0, round(kmh)))
    label(str(speed), -.001, .029, .021, .0024, .0008, lcd)
    for x, fraction in ((-.114, 2.27/8*speed/90), (.114, speed/180)):
        a = radians(219-258*fraction)
        def tip(r):
            return x+r*cos(a), r*sin(a)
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


def build(m, moving=False):
    hide = m.mat((.026, .027, .029), .67, kind=5)
    padded = m.mat((.014, .016, .019), .56, kind=5)
    rim = m.mat((.021, .022, .024), .42, kind=5)
    thread = m.mat((.085, .074, .065), .81)
    graphite = m.mat((.021, .024, .028), .38, .23)
    blackout = m.mat((.003, .004, .005), .87)
    piano = m.mat((.011, .013, .016), .1, kind=4)
    satin = m.mat((.23, .245, .261), .33, .77)
    nickel = m.mat((.39, .403, .41), .18, .92)
    led = m.mat((.36, .36, .36), .45, emit=(.27, .341, .385))
    dim = m.mat((.13, .14, .15), .55, emit=(.066, .095, .124))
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
        return (x,y+(.033*back-.030)*forward+.023*crest,
                z+base-.116*recess*max(0.,min(1.,(.853-y)/.115))+.009*shoulder*forward+.019*crest)

    profile = ((.58,.7),(.6,.82),(.616,.862),(.63,.872),
               (.66,.883),(.76,.895),(.834,.901),(.871,.898),
               (.890,.895),(.899,.891),(.902,.886),(.903,.874),
               (.938,.853),(.944,.864),(.948,.866),(.956,.860),
               (.967,.843),(.994,.807),(1.057,.754),(1.108,.719))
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
        # Asymmetric brow, wrapped lip and the narrowing return at the windscreen.
        u = x/(1.01 if x < 0 else .99)
        drop = .152*u**4 + .029*u*u
        t = depth
        y = .598 + .047*u*u + .363*t
        z = 1.047 - drop*(1-.57*t) - .079*t - .124*t*t
        return offset+x*(.229+.024*t), y, z

    def hood_section(x):
        a, b, c = hood(x, 0)
        lip = [(a, b+.088, c-.032), (a, b+.021, c-.038),
               (a, b+.01, c-.038), (a, b-.001, c-.034),
               (a, b-.001, c-.0315), (a, b-.002, c-.026),
               (a, b-.005, c-.02), (a, b-.005, c-.013),
               (a, b-.0035, c-.007), (a, b-.001, c-.003)]
        return lip + [hood(x, j/12) for j in range(13)]

    sweep((hood_section(i/36) for i in range(-36, 37)),
          [blackout, graphite, piano, satin, piano, padded, padded, padded,
           padded, padded]+[padded]*12)

    # Parallel rows of recessed stitches follow the curved face of the hood.
    for row in (.009, .013):
        for i in range(-51, 52):
            x = i*.0189
            a, b, c = hood(x, 0)
            d, e, f = hood(x+.0122, 0)
            m.quad((a,b-.0053,c-row),(d,e-.0053,f-row),
                   (d,e-.0053,f-row-.00058),(a,b-.0053,c-row-.00058),thread)

    panel, rectangle, strip, label = _cluster(m)

    def surround(i):
        u=i/32
        x=.217*u
        return [panel(x, .098-.103*u**6, -.008),
                panel(x,-.104,-.008), panel(x,-.105,.002),
                panel(x,-.103,.055), panel(x,-.11,.06)]

    sweep((surround(i) for i in range(-32,33)), [blackout, graphite, graphite, piano])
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
        gauge(m, 90)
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
        for y,w,h,mat in ((.625,width+.014,.112,piano),(.619,width+.004,.099,satin),
                          (.616,width,.094,graphite),(.615,width-.006,.088,blackout)):
            m.box((x,y,.849),(w,.006,h),mat)
        for j in range(8):
            m.box((x,.607,.81+j*.011),(width-.011,.015,.003),graphite)
            m.box((x,.599,.811+j*.011),(width-.012,.001,.0008),satin)
        m.box((x,.595,.856),(.038,.012,.011),piano)
        m.box((x,.588,.856),(.035,.002,.002),nickel)

    # Cast steering wheel core, a tapered leather crown and fine seams.
    def wheel(a, b, radius=.0188):
        ca, sa = cos(a), sin(a)
        r=.178+radius*cos(b)
        h=.91*radius*sin(b)
        return offset-.005+r*sa, .393+.30*r*ca-.954*h, .838+.954*r*ca+.30*h

    def surface(a, b):
        cb, sb = cos(b), sin(b)/.91
        k=sqrt(cb*cb+sb*sb)
        return (sin(a)*cb/k, (.30*cos(a)*cb-.954*sb)/k,
                (.954*cos(a)*cb+.30*sb)/k)

    # Only the top 200 degrees can enter the driver camera's frustum.
    for i in range(-50,50):
        a,b=radians(2*i),radians(2*i+2)
        for j in range(22):
            lo,hi=2*pi*j/22,2*pi*(j+1)/22
            m.quad(wheel(a,lo),wheel(b,lo),wheel(b,hi),wheel(a,hi),
                   rim if abs(i)<25 else hide,
                   normals=(surface(a,lo),surface(b,lo),surface(b,hi),surface(a,hi)))
        for seam in (1.55,1.78):
            m.quad(wheel(a,seam,.01895),wheel(b,seam,.01895),
                   wheel(b,seam+.052,.01895),wheel(a,seam+.052,.01895),padded)
    for i in range(-73,74):
        a=i*.021
        for start,end in ((1.54,1.69),(1.68,1.81)):
            m.quad(wheel(a,start,.0191),wheel(a+.004,start,.0191),
                   wheel(a+.012,end,.0191),wheel(a+.008,end,.0191),thread)
