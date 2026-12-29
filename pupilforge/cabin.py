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


def build(m):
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
    lcd = m.mat((.24, .26, .26), .47, emit=(.36, .417, .45))
    dim = m.mat((.13, .14, .15), .55, emit=(.066, .095, .124))
    warning = m.mat((.31, .021, .014), .4, emit=(.51, .033, .015))
    hot = m.mat((.4, .04, .018), .23, emit=(1.1, .071, .02))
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

    # The long dash extends farther left toward the centre console.
    def pad_section(i):
        x = -.99 + i * .025
        height = .003 * cos(x*12) - .024 * x*x
        recess = max(0, min(1, (.245-abs(x-.014))/.040))
        profile = ((.58, .7), (.6, .82), (.616, .862), (.63, .872),
                   (.66, .883), (.76, .881), (.88, .844), (.982, .799),
                   (1.057, .764), (1.108, .73), (1.142, .704))
        return [(x, y, z+height-.109*recess*max(0,min(1,(.83-y)/.11)))
                for y, z in profile]

    sweep((pad_section(i) for i in range(61)), [hide]*10)
    for sign in (-1, 1):
        # Demister grille and a pair of small dashboard deflectors.
        m.box((.307*sign, .968, .805), (.321, .026, .004), blackout)
        for i in range(33):
            m.box((sign*(.154+i*.0095), .968, .807), (.0027, .025, .002), graphite)

    # Vented scuttle and an off-centre bonnet, looking from the right-hand seat.
    coat=m.mat((.015,.022,.028),.115,.51,kind=3)
    def shell(u,v):
        x=-.39+u*.921
        y=1.14+v*.973-.132*v*(abs(u)**3)
        z=.74+.019*sin(v*pi)-.112*v-.134*v**5
        z+=.051*abs(u)**3+.009*max(0,1-abs(abs(u)-.644)*23)
        ridge=abs(u)-.644
        crease=.207*(1 if ridge<0 else -1) if abs(ridge)<.043 else 0
        normal=(-.16*u*abs(u)-(crease if u>0 else -crease),-.061*cos(v*pi)+.114+.688*v**4,1.)
        return (x,y,z),normal
    for i in range(64):
        for j in range(12):
            pts,ns=zip(*(shell((i+di)/32-1,(j+dj)/12) for di,dj in [(0,0),(1,0),(1,1),(0,1)]))
            m.quad(*pts,coat,ns)
    m.box((-.33,1.114,.736),(1.53,.088,.029),blackout)
    for y in (1.09,1.103,1.124):
        m.tube((-1.08,y,.755),(.50,y,.755),.004,rim,6)

    offset = .014

    def hood(x, depth):
        # Asymmetric brow, wrapped lip and the narrowing return at the windscreen.
        u = x/(1.01 if x < 0 else .99)
        drop = .158*u**4 + .012*u*u
        t = depth
        y = .598 + .047*u*u + .363*t
        z = 1.031 - drop*(1-.57*t) - .093*t - .152*t*t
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

    # Instrument panel local axes. The dial normals face up and aft.
    def panel(x, y, h):
        return x+offset, .662+.42*y-.9075*h, .879+.9075*y+.42*h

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

    def surround(i):
        u=i/32
        x=.217*u
        return [panel(x, .083-.102*u**6, -.008),
                panel(x,-.104,-.008), panel(x,-.105,.002),
                panel(x,-.103,.055), panel(x,-.11,.06)]

    sweep((surround(i) for i in range(-32,33)), [blackout, graphite, graphite, piano])
    rectangle(0,.005,.061,.108,.0001,piano)
    rectangle(0,.005,.056,.104,.0004,screen)
    label("90",-.001,.029,.021,.0024,.0008,lcd)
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
        angle=219-258*(2.27/8 if rpm else .5)
        strip(radial(-.019,angle),radial(.063,angle),.004,.006,warning,.00145)
        strip(radial(.008,angle),radial(.064,angle),.0044,.0028,hot,.00074)
        m.tube(panel(x,0,.001),panel(x,0,.009),.011,graphite,24)
        m.tube(panel(x,0,.009),panel(x,0,.010),.009,piano,24)
        m.tube(panel(x,0,.010),panel(x,0,.011),.0041,satin,20)

    dial(-.114,True)
    dial(.114,False)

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
        return offset-.005+r*sa, .369+.30*r*ca-.954*h, .826+.954*r*ca+.30*h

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
