"""Short wheelbase aluminium box truck, in metres from the rear bumper."""
from math import cos, hypot, sin, tau


# Single-stroke fleet stencil, in local sign coordinates from the baseline.
_GLYPHS = {
    'S': ('786919080615647371601001',),
    'E': ('79090070','0454'),
    'I': ('3930',),
    'T': ('0979','3930'),
    'O': ('081969787160100108',),
    'P': ('00096978756404',),
    'K': ('0900','0479','2470'),
    'Y': ('093579','3530'),
    '1': ('174940',),
    '4': ('5950','590373',),
    '7': ('097920',),
    '-': ('0464',),
}


def _stencil(place, text, u, z, height, mat, slant=0., weight=1.35):
    size=height/9
    for ch in text:
        for line in (() if ch==' ' else _GLYPHS[ch]):
            points=[(u+size*(int(x)+slant*int(y)),z+size*int(y))
                    for x,y in zip(line[::2],line[1::2])]
            for (a,b),(c,d) in zip(points,points[1:]):
                scale=weight*size*.5/hypot(c-a,d-b)
                dx,dy=(c-a)*scale,(d-b)*scale
                k=.46 if dx*dy else .9
                place(((a-k*dx-dy,b-k*dy+dx),(a-k*dx+dy,b-k*dy-dx),
                       (c+k*dx+dy,d+k*dy-dx),(c+k*dx-dy,d+k*dy+dx)),mat)
        u+=10.7*size


def _wing(place, u, z, width, dark, accent):
    """Two tapered vanes form the forward arrow of the carrier's painted emblem."""
    for color,points in (
        (dark, ((0,.79),(.68,.79),(1,.48),(.56,.48))),
        (accent, ((.07,.15),(.61,.15),(1,.44),(.42,.44))),
        (accent, ((.13,.65),(.03,.48),(.28,.48),(.42,.51)))):
        place([(u+x*width,z+y*width) for x,y in points],color)


def build(m):
    paint = m.mat((.62, .65, .63), .28, kind=3)
    alloy = m.mat((.48, .50, .51), .34, .67, kind=14)
    folded = m.mat((.37, .40, .43), .42, .63, kind=14)
    satin = m.mat((.48, .50, .52), .24, .84)
    steel = m.mat((.25, .265, .27), .39, .79)
    old = m.mat((.145, .133, .11), .61, .43)
    frame = m.mat((.032, .038, .042), .51, .24)
    rubber = m.mat((.017, .018, .019), .77)
    tread = m.mat((.027, .028, .03), .68)
    glass = m.mat((.008, .023, .029), .08, kind=4)
    gasket = m.mat((.008, .009, .011), .62)
    stripe = m.mat((.008, .07, .085), .34, kind=3)
    leaf = m.mat((.018, .28, .285), .34, kind=3)
    yellow = m.mat((.70, .37, .015), .27, emit=(.23, .108, .004))
    vermilion = m.mat((.50, .021, .004), .28, emit=(.095, .004, .001))
    amber = m.mat((.54, .121, .004), .19, emit=(3.1, .66, .015))
    red = m.mat((.29, .004, .001), .22, emit=(.69, .006, .001))
    leds = m.mat((.60, .012, .002), .17, emit=(10.9, .123, .024))
    stop = m.mat((.147, .002, .001), .20, emit=(.022, .001, 0))
    signal = m.mat((.39, .061, .001), .23, emit=(.05, .007, 0))
    lens = m.mat((.27, .28, .29), .19, .26)
    headlamp = m.mat((.56, .58, .60), .17, emit=(6.9, 6.3, 5.7))
    number = m.mat((.01, .094, .059), .4, emit=(.003, .024, .012))
    ink = m.mat((.74, .747, .706), .39, emit=(.40, .372, .295))
    navy = m.mat((.006,.021,.037),.45)
    teal = m.mat((.008,.138,.146),.46)
    ivory = m.mat((.615,.639,.591),.56)
    ochre = m.mat((.68,.332,.018),.63)
    scuff = m.mat((.084,.073,.062),.71)

    def box(x, y, z, w, d, h, mat):
        m.box((x, y, z), (w, d, h), mat)

    def rod(a, b, r, mat, sides=8):
        m.tube(a, b, r, mat, sides)

    def side_panel(x, outline, mat):
        a, b, c, d = [(x, y, z) for y, z in outline]
        m.quad(a, b, c, d, mat)

    def lettering(poly,mat):
        # Clip each decal against the ribs. The printed ink follows each fold,
        # including the dull recesses between adjacent extrusions.
        lo=min(z for y,z in poly)
        hi=max(z for y,z in poly)
        for i in range(max(0,int((lo-1.13)/.059)),min(32,int((hi-1.13)/.059)+1)):
            bottom=1.13+i*.059
            for a,b,r0,r1 in ((0,.014,1.007,1.022),(.014,.041,1.022,1.022),
                              (.041,.055,1.022,1.007)):
                if lo>bottom+b or hi<bottom+a:
                    continue
                strip=poly
                for lim,sign in ((bottom+a,1),(bottom+b,-1)):
                    clipped=[]
                    for j,(y,z) in enumerate(strip):
                        y0,z0=strip[j-1]
                        if (z0<lim)!=(z<lim):
                            clipped.append((y0+(y-y0)*(lim-z0)/(z-z0),lim))
                        if (z-lim)*sign>=0:
                            clipped.append((y,z))
                    strip=clipped
                vertices=[(s*(r0+(r1-r0)*(z-bottom-a)/(b-a)+.00075),
                           y if s>0 else 4.79-y,z) for y,z in strip]
                for j in range(2,len(vertices)):
                    m.tri(vertices[0],vertices[j-1],vertices[j],mat)

    def bevel(x, y, z, w, d, h, r, mat):
        # Rounded vertical corners. Adjacent faces share normals along the bend.
        rim = []
        for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for j in range(4):
                t = (i + j / 3) * tau / 4
                n = (cos(t), sin(t), 0.)
                rim.append(((x + sx * (.5*w-r) + r*n[0],
                             y + sy * (.5*d-r) + r*n[1]), n))
        low, high = z - h / 2, z + h / 2
        for (a, u), (b, v) in zip(rim, rim[1:] + rim[:1]):
            m.quad((*a, low), (*b, low), (*b, high), (*a, high),
                   mat, normals=(u, v, v, u))
            m.tri((x, y, high), (*a, high), (*b, high), mat)
            m.tri((x, y, low), (*b, low), (*a, low), mat)

    # Load bed and its hollow, extruded corner rails.
    box(0, 2.395, 2.028, 2.012, 4.376, 2.058, alloy)
    box(0, 2.402, 1.009, 2.071, 4.405, .122, frame)
    box(0, 2.393, 3.06, 2.082, 4.454, .079, satin)
    for s in (-1, 1):
        for y in (.201, 4.572):
            bevel(s*.998, y, 2.048, .096, .105, 2.096, .018, satin)
        box(s*1.019, 2.39, 1.052, .052, 4.454, .153, folded)
        for z in (.987, 1.111, 3.017, 3.085):
            box(s*1.043, 2.39, z, .012, 4.43, .012, satin)
        # Folded horizontal corrugations, individually faceted to catch street lamps.
        for i in range(32):
            z = 1.13 + i * .059
            for a, b, xa, xb, mat in ((0, .014, 1.007, 1.022, folded),
                                      (.014, .041, 1.022, 1.022, alloy),
                                      (.041, .055, 1.022, 1.007, alloy)):
                m.quad((s*xa, .24, z+a), (s*xa, 4.55, z+a),
                       (s*xb, 4.55, z+b), (s*xb, .24, z+b), mat)
        for y in (.31, 1.76, 3.055, 4.446):
            box(s*1.051, y, 1.052, .019, .132, .059, frame)
            box(s*1.063, y, 1.053, .012, .105, .034, amber)
            box(s*1.071, y, 1.057, .008, .044, .013, yellow)
            box(s*1.044, y, 3.049, .014, .075, .026, amber)
        for z, height, mat in ((1.52, .108, stripe), (1.619, .027, leaf)):
            box(s*1.024, 2.39, z, .004, 4.27, height, mat)
        _wing(lettering,.69,1.90,.89,navy,teal)
        _stencil(lettering,"SEITO",1.79,2.205,.322,navy,.13,1.52)
        _stencil(lettering,"TOKYO  417",1.83,1.985,.091,navy)
        lettering(((3.08,1.994),(3.60,1.994),(3.68,2.075),(3.16,2.075)),teal)
        for y in (.393,1.51,2.688,3.881,4.313):
            box(s*1.052,y,1.047,.012,.071,.055,steel)
            rod((s*1.055,y,1.047),(s*1.064,y,1.047),.015,satin,6)

    # Rear barn doors sit slightly behind the frame, with an inset rubber seal.
    box(0, .185, 2.045, 2.016, .068, 1.953, gasket)
    box(0, .129, 1.036, 2.082, .079, .116, steel)
    box(0, .138, 3.041, 2.076, .065, .106, folded)
    box(0, .102, 3.087, 2.083, .012, .015, satin)
    for s in (-1, 1):
        box(s*.475, .154, 2.044, .913, .029, 1.858, alloy)
        for x in (.026, .920):
            box(s*x, .132, 2.043, .022, .023, 1.866, satin)
        for z in (1.126, 2.962):
            box(s*.475, .126, z, .900, .021, .026, folded)
        box(s*.949, .134, 2.044, .022, .05, 1.926, rubber)
        box(s*.999, .126, 2.047, .076, .052, 1.942, satin)
        # Rebated panels and shallow folded beads.
        for x in (.224, .461, .697):
            for a, b, da, db in ((-.043, -.031, .139, .134),
                                 (-.031, .031, .134, .134), (.031, .043, .134, .139)):
                m.quad((s*(x+a), da, 1.184), (s*(x+b), db, 1.184),
                       (s*(x+b), db, 2.903), (s*(x+a), da, 2.903), alloy)
        # Zinc hinge straps with pivot barrels and rivets.
        for z in (1.31, 1.826, 2.343, 2.807):
            box(s*.842, .112, z, .203, .038, .068, folded)
            box(s*.855, .090, z, .171, .009, .022, satin)
            box(s*.995, .092, z, .065, .029, .105, steel)
            rod((s*.952, .075, z-.064), (s*.952, .075, z+.064), .019, satin)
            for x in (.778, .881, .991):
                rod((s*x, .065, z), (s*x, .093, z), .011, steel, 6)
        # Stainless locking rods, keeper plates, over-centre handles and hasps.
        for x in (.104, .623):
            rod((s*x, .082, 1.062), (s*x, .082, 3.007), .016, satin, 10)
            for z in (1.081, 2.99):
                box(s*x, .066, z, .108, .052, .059, steel)
                box(s*(x+.013), .038, z, .051, .013, .032, satin)
            for z in (1.171, 1.984, 2.899):
                box(s*x, .108, z, .087, .050, .066, steel)
                box(s*x, .065, z, .045, .033, .061, satin)
            sign = 1 if x < .5 else -1
            z = 1.555 if x < .5 else 1.428
            box(s*(x+.129*sign), .119, z, .309, .04, .082, folded)
            box(s*x, .069, z, .055, .069, .066, satin)
            box(s*(x+.141*sign), .048, z, .263, .026, .035, satin)
            box(s*(x+.235*sign), .066, z, .046, .088, .071, steel)
            box(s*(x+.235*sign), .016, z, .023, .018, .026, old)
        # Reflective conspicuity stripes on the lower sill.
        box(s*.553, .086, 1.002, .752, .014, .060, yellow)
        for k in range(5):
            x = .188 + k*.145
            m.quad((s*x, .078, .972), (s*(x+.066), .078, .972),
                   (s*(x+.115), .078, 1.032), (s*(x+.049), .078, 1.032), vermilion)
        box(s*.933, .096, 3.043, .118, .03, .053, rubber)
        box(s*.933, .074, 3.043, .096, .025, .033, red)
        box(s*.933, .060, 3.043, .055, .008, .015, leds)
        box(s*.932, .091, 1.165, .052, .017, .111, vermilion)
    box(0, .100, 3.043, .46, .023, .045, stop)
    box(.768, .126, 2.643, .189, .011, .108, number)
    for i in range(3):
        box(.768, .118, 2.665-.019*i, .121-.018*i, .008, .009, alloy)

    def back_mark(points, mat):
        m.quad(*[(x,.128,z) for x,z in points],mat)
    _wing(back_mark,-.543,2.391,.343,navy,teal)
    _stencil(back_mark,"SEITO",-.526,2.334,.063,navy,.13)
    _stencil(back_mark,"T-417",.198,2.678,.056,navy)
    # Operator check label with a tapered diagonal safety band on the other door.
    box(.357,.132,1.794,.412,.005,.168,ochre)
    for i in range(6):
        x=.154+.064*i
        back_mark(((x,1.713),(x+.032,1.713),(x+.055,1.746),(x+.023,1.746)),navy)
    m.tri((.178,.128,1.759),(.284,.128,1.759),(.231,.128,1.865),navy)
    box(.231,.126,1.813,.009,.002,.039,ochre)
    box(.231,.126,1.78,.009,.002,.009,ochre)
    _stencil(back_mark,"STOP",.313,1.792,.048,navy)
    box(-.374,.13,1.746,.306,.005,.052,navy)
    for i in range(7):
        box(-.505+i*.037,.126,1.746,.016+.008*(i%2),.001,.022,ivory)

    # Rear lamp carriers, deep reflectors and three rows of red optics.
    box(0, .067, .392, 1.938, .122, .144, alloy)
    box(0, .005, .354, 1.892, .008, .011, steel)
    box(0, .128, .762, 1.965, .103, .204, frame)
    for s in (-1, 1):
        box(s*.353, .24, .605, .087, .26, .575, steel)
        box(s*.353, .126, .427, .09, .153, .112, old)
        box(s*.929, .064, .392, .103, .128, .148, rubber)
        box(s*.645, .184, .889, .518, .102, .052, old)
        box(s*.754, .081, .756, .447, .068, .166, gasket)
        box(s*.754, .056, .756, .422, .021, .132, steel)
        box(s*.756, .042, .756, .191, .019, .112, red)
        box(s*.601, .041, .756, .101, .021, .109, lens)
        box(s*.912, .041, .756, .089, .021, .109, signal)
        for i in range(-2, 3):
            x = s*(.756 + .035*i)
            for j in (-1, 0, 1):
                box(x, .029, .756+j*.031, .029, .011, .022, leds)
        for i in range(-1, 2):
            box(s*.601, .029, .756+i*.028, .092, .004, .012, alloy)
            box(s*.912, .029, .756+i*.028, .075, .004, .012, signal)
        box(s*.750, .282, .563, .41, .028, .071, rubber)
        box(s*.750, .264, .560, .188, .019, .039, vermilion)
        box(s*.718, .004, .411, .167, .006, .056, yellow)

    # Commercial vehicle plate. Fictional number, raised segments.
    box(0, .070, .737, .376, .069, .205, steel)
    box(0, .033, .736, .339, .012, .169, number)
    box(0, .022, .831, .192, .041, .029, frame)
    box(0, .017, .814, .141, .012, .009, ink)
    for x in (-.127, .127):
        rod((x, .019, .795), (x, .03, .795), .008, satin)
    for x, glyph in zip((-.090, -.037, .043, .100), ("abc", "bcfg", "abdeg", "abcdfg")):
        for label, dx, dz, w, h in (("a", 0, .03, .037, .008),
                                    ("b", .017, .015, .008, .026),
                                    ("c", .017, -.015, .008, .026),
                                    ("d", 0, -.03, .037, .008),
                                    ("e", -.017, -.015, .008, .026),
                                    ("f", -.017, .015, .008, .026),
                                    ("g", 0, 0, .037, .008)):
            if label in glyph:
                box(x+dx, .025, .711+dz, w, .005, h, ink)
    box(0, .025, .711, .016, .004, .007, ink)
    for i in range(6):
        box(-.065 + i*.026, .025, .784, .016, .004, .021, ink)

    # Chassis: exposed differential, spare, twin longitudinal channels and tank.
    rod((0, .486, .54), (0, .486, .803), .322, rubber, 20)
    rod((0, 1.32, .387), (0, 5.18, .442), .054, steel, 10)
    m.ball((0, 1.32, .389), (.208, .186, .159), frame, 16, 8)
    for y in (1.32, 5.38):
        rod((-.91, y, .381), (.91, y, .381), .087, old, 10)
    for s in (-1, 1):
        box(s*.426, 3.13, .787, .132, 6.00, .225, frame)
        for z in (.684, .869):
            box(s*.43, 3.13, z, .163, 5.98, .031, steel)
        for y in (.488, 1.817, 2.75, 4.227, 5.022):
            box(s*.705, y, .865, .504, .064, .117, frame)
        for y in (1.32, 5.38):
            for i in range(3):
                z = .473 + .024*i
                a = .61 - .106*i
                for d in (-1, 1):
                    rod((s*.458, y, z), (s*.458, y+d*a, z+.136), .018, old, 6)
            box(s*.459, y, .563, .105, .154, .24, frame)
        tank = alloy if s > 0 else frame
        bevel(s*.722, 2.879, .616, .492, 1.197, .485, .064, tank)
        for y in (2.482, 3.212):
            box(s*.722, y, .616, .502, .048, .496, steel)
        for z in (.327, .572):
            box(s*1.008, 3.382, z, .057, 2.579, .073, folded)
        for y in (2.187, 3.936, 4.554):
            box(s*.966, y, .562, .054, .054, .604, steel)
        box(s*1.043, 3.402, .579, .016, .094, .037, amber)

    def tire(s, y, center, outer):
        # Revolve the cross section. Flatten the tread at the contact patch.
        profile = [(-.105, .208), (-.116, .270), (-.109, .337),
                   (-.096, .377), (-.073, .393), (.073, .393),
                   (.096, .377), (.109, .337), (.116, .270), (.105, .208)]
        rings = []
        for x, r in profile:
            rings.append([(s*(center+x), y+r*cos(i*tau/24), max(0., .382+r*sin(i*tau/24)))
                          for i in range(24)])
        for k, (a, b) in enumerate(zip(rings, rings[1:])):
            for i in range(24):
                m.quad(a[i-1], a[i], b[i], b[i-1], tread if k == 4 else rubber)
        def disc(lo, hi, r, mat, seg=24):
            rod((s*(center+lo), y, .382), (s*(center+hi), y, .382), r, mat, seg)
        disc(-.11, .08, .212, steel)
        if not outer:
            return
        start=len(m.points)
        disc(.077, .116, .221, folded)
        disc(.112, .119, .190, steel)
        disc(.116, .129, .124, alloy)
        disc(.123, .152, .087, steel, 16)
        for i in range(6):
            a = i*tau/6
            for phase, r, radius, mat, lo, hi in ((0, .155, .028, gasket, .116, .122),
                                                 (.524, .098, .013, satin, .126, .143)):
                v, w = y+r*cos(a+phase), .382+r*sin(a+phase)
                rod((s*(center+lo), v, w), (s*(center+hi), v, w), radius, mat, 6)

        m.spin(start,y,.382)

    for s in (-1, 1):
        tire(s, 1.32, .600, False)
        tire(s, 1.32, .849, True)
        tire(s, 5.38, .826, True)
        box(s*.742, .823, .419, .536, .034, .622, rubber)
        box(s*.742, .795, .145, .520, .026, .029, frame)
        box(s*.742, .789, .577, .527, .037, .064, frame)
        box(s*.813, 4.899, .442, .310, .031, .593, rubber)
        # Reinforced mud skirts, lower guard wear and keeper hardware.
        for j in range(6):
            x=s*(.53+.083*j)
            rod((x,.766,.574),(x,.794,.574),.011,old,6)
            box(x,.802,.347,.011,.014,.34,scuff)
        for y in (2.187,3.936,4.554):
            for z in (.327,.572):
                rod((s*1.031,y,z),(s*1.045,y,z),.014,old,6)
        for j in range(9):
            y=2.26+.262*j
            z=.29+.011*(j%3)
            side_panel(s*1.037,[(y,z),(y+.049,z+.014),(y+.11,z+.011),
                                (y+.028,z-.002)],scuff)
        for y in (.808,4.889):
            box(s*.996,y,.500,.037,.051,.47,frame)
            box(s*1.019,y,.554,.012,.057,.079,steel)
            rod((s*1.025,y,.554),(s*1.034,y,.554),.015,old,6)
        for y in (1.32, 5.38):
            for i in range(16):
                a, b = i*tau/32, (i+1)*tau/32
                def p(angle, r, x):
                    return s*x, y+r*cos(angle), .382+r*sin(angle)
                m.quad(p(a, .472, .481), p(b, .472, .481), p(b, .472, 1.013),
                       p(a, .472, 1.013), frame)
                m.quad(p(a, .472, 1.013), p(b, .472, 1.013), p(b, .421, 1.013),
                       p(a, .421, 1.013), frame if y < 2 else paint)
                m.quad(p(a,.427,1.019),p(b,.427,1.019),p(b,.421,1.018),
                       p(a,.421,1.018),old)
                m.quad(p(a,.421,1.018),p(b,.421,1.018),p(b,.421,.998),
                       p(a,.421,.998),rubber)
                if i%3==0:
                    rod(p(a,.45,1.012),p(a,.45,1.021),.0085,steel,6)

    # Cab-over engine. Keep the wheel well hollow: the bumper stops ahead
    # of the arch and the running board sits below a recessed black riser.
    bevel(0, 5.442, 1.159, 1.939, 1.620, .704, .105, paint)
    bevel(0, 4.724, 1.864, 1.913, .179, .819, .043, paint)
    bevel(0, 5.388, 2.249, 1.908, 1.425, .170, .077, paint)
    bevel(0, 6.072, .742, 1.925, .456, .151, .079, paint)
    bevel(0, 6.105, .439, 1.935, .394, .155, .054, paint)
    bevel(0, 6.09, .351, 1.857, .329, .042, .036, frame)
    bevel(0, 6.08, .59, 1.662, .391, .174, .05, frame)
    box(0, 6.262, .921, 1.014, .062, .321, gasket)
    for i in range(3):
        box(0, 6.295, .803+.102*i, .981, .01, .022, satin)
    m.quad((-.859, 6.245, 1.509), (.859, 6.245, 1.509),
           (.859, 6.098, 2.190), (-.859, 6.098, 2.190), glass)

    # The fairing takes a shallow curve into the roof instead of a flat wedge.
    fairing = ((4.652,2.93,.904), (4.805,2.898,.903), (5.109,2.783,.896),
               (5.552,2.542,.879), (5.755,2.406,.871), (5.875,2.326,.859))
    for (a,za,wa),(b,zb,wb) in zip(fairing,fairing[1:]):
        m.quad((-wa,a,za),(wa,a,za),(wb,b,zb),(-wb,b,zb),paint)
        for s in (-1,1):
            m.quad((s*.895,a,2.322),(s*.895,b,2.322),
                   (s*wb,b,zb),(s*wa,a,za),paint)
    box(0,4.655,2.6,1.79,.009,.597,frame)
    box(0,4.829,1.817,1.826,.036,.682,rubber)
    _driver(m, frame, rubber, gasket, steel)

    # A small compound radius on the mirror glass catches the passing street.
    mirror = m.mat((.34,.365,.364),.086,.874)
    for s in (-1, 1):
        for i in range(16):
            def wheel_lip(j,top):
                t=j*tau/32
                return (s*(.9695 if top else 1.013),5.38+.472*cos(t),
                        .889 if top else .382+.472*sin(t))
            m.quad(wheel_lip(i,0),wheel_lip(i+1,0),wheel_lip(i+1,1),
                   wheel_lip(i,1),paint)
        # Wheelhouse return, inner liner, sill and anti-slip steps.
        box(s*.55,5.38,.551,.058,.939,.436,gasket)
        box(s*.789,5.841,.532,.39,.047,.304,gasket)
        bevel(s*.983,5.875,.559,.059,.063,.356,.011,paint)
        box(s*.792,4.789,.633,.319,.204,.405,frame)
        box(s*.93,4.764,.746,.115,.281,.152,paint)
        box(s*.909,4.757,.602,.182,.269,.055,steel)
        box(s*.921,4.749,.643,.156,.231,.028,rubber)
        for y in (4.68,4.732,4.784,4.836):
            box(s*.922,y,.659,.155,.022,.01,old)
        box(s*.953,5.926,.517,.042,.221,.018,satin)
        for y in (5.956,6.014,6.072,6.13):
            box(s*.89,y,.519,.121,.02,.011,old)
        box(s*.869,6.221,.593,.124,.101,.161,paint)
        for y in (5.928,6.224):
            rod((s*.96,y,.4),(s*.978,y,.4),.012,old,6)

        # Three-dimensional rubber window reveal. Behind it the glazing
        # sees a seated driver, with a fixed quarter-light ahead of the sash.
        rings=[]
        for x,inset in ((.952,0),(.973,.012),(.974,.026),(.954,.034)):
            profile=[]
            for i,(sy,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for j in range(4):
                    t=(i+j/3)*tau/4
                    z=1.837+sz*.278+(.056-inset)*sin(t)
                    y=5.483+sy*.645+(.056-inset)*cos(t)
                    y-=.221*(z-1.503)*max(0,(y-4.782)/1.402)
                    profile.append((s*x,y,z))
            rings.append(profile)
        for j in range(16):
            for layer,mat in enumerate((paint,frame,gasket)):
                a,b=rings[layer:layer+2]
                m.quad(a[j-1],a[j],b[j],b[j-1],mat)
            m.tri((s*.954,5.461,1.839),rings[-1][j-1],rings[-1][j],glass)
        box(s*.922,4.758,1.838,.089,.167,.684,paint)
        box(s*.948,5.395,2.172,.048,1.285,.051,paint)
        box(s*.94,5.423,1.514,.054,1.421,.036,gasket)
        box(s*.961,5.874,1.838,.026,.034,.611,frame)
        box(s*.976,5.86,1.838,.005,.006,.609,steel)
        rod((s*.94,6.181,1.496),(s*.94,6.038,2.188),.055,paint,10)
        m.quad((s*.94,6.178,1.496),(s*.848,6.245,1.496),
               (s*.848,6.098,2.19),(s*.94,6.041,2.19),paint)
        # Door shut lines, return over the wheel and a recessed pull handle.
        for y in (4.749,6.127):
            box(s*.971,y,1.237,.006,.007,.534,gasket)
        for y,z,yy,zz in ((4.749,.978,4.797,.923),(4.797,.923,6.119,.923),
                          (6.119,.923,6.127,.975),(4.749,1.494,4.749,2.193),
                          (4.749,2.193,6.004,2.193)):
            rod((s*.972,y,z),(s*.972,yy,zz),.0037,rubber,4)
        box(s*.972,5.443,1.131,.018,1.366,.09,stripe)
        box(s*.972,5.443,1.181,.018,1.366,.011,leaf)
        box(s*.971,5.47,1.475,.015,1.29,.022,steel)
        bevel(s*.974,4.976,1.351,.016,.187,.074,.007,gasket)
        bevel(s*.991,4.975,1.374,.037,.149,.032,.012,frame)
        box(s*1.008,4.975,1.384,.004,.128,.005,steel)
        rod((s*.97,4.928,1.273),(s*.979,4.928,1.273),.015,satin,8)
        box(s*.98,4.928,1.273,.003,.003,.016,gasket)
        box(s*.976, 5.947, 1.346, .014, .101, .108, teal)
        for i in range(3):
            box(s*.984,5.947,1.362-i*.017,.002,.065-i*.012,.008,ivory)
        def cab_mark(points,mat):
            side_panel(s*.978,[(u if s>0 else 11.09-u,z) for u,z in points],mat)
        _wing(cab_mark,5.29,1.219,.217,navy,teal)
        _stencil(cab_mark,"417",5.55,1.283,.081,navy)
        box(s*.740,6.244,.901,.314,.064,.196,headlamp)
        bevel(s*.962,6.082,.978,.059,.134,.081,.022,frame)
        bevel(s*.977,6.082,.978,.047,.109,.062,.018,amber)
        box(s*1.001,6.082,.979,.003,.083,.014,yellow)
        # Cast supports and split convex mirror, both aimed slightly inwards.
        for y,z in ((6.029,1.492),(6.035,2.159)):
            bevel(s*.977,y,z,.062,.107,.068,.011,frame)
            rod((s*.983,y,z),(s*1.176,6.201,z+.021),.017,frame)
        rod((s*1.176,6.201,1.512),(s*1.176,6.201,2.18),.016,frame)
        for z,h in ((1.902,.296),(1.684,.113)):
            def shell(u,v,d):
                return (s*(1.183+u+.129*d),6.14-.129*u+d,z+v)
            edge=[]
            for j,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(4):
                    a=(j+k/3)*tau/4
                    edge.append([(shell(sx*.071+r*cos(a),sz*(h*.5-.032)+r*sin(a),d))
                                 for r,d in ((.004,.077),(.029,.039),(.032,0),
                                             (.021,-.003),(.019,.003))])
            for j,a in enumerate(edge):
                b=edge[j-1]
                for k,mat in enumerate((frame,rubber,frame,gasket)):
                    m.quad(a[k],b[k],b[k+1],a[k+1],mat)
                m.tri(a[0],b[0],shell(0,0,.079),frame)
                def normal(p):
                    return (s*(.129+1.57*(s*p[0]-1.183)),-1.,(p[2]-z)*1.2)
                m.tri(a[-1],b[-1],shell(0,0,-.003),mirror,
                      (normal(a[-1]),normal(b[-1]),(s*.129,-1.,0.)))


def _driver(m, frame, rubber, gasket, steel):
    """Right-hand driving position. Faces and sleeves are seen through the side glass."""
    seat=m.mat((.058,.063,.071),.87)
    navy=m.mat((.039,.065,.099),.79)
    cloth=m.mat((.114,.168,.211),.83)
    cuff=m.mat((.295,.353,.371),.72)
    skin=m.mat((.293,.151,.092),.71)
    shadow=m.mat((.154,.074,.043),.77)
    light=m.mat((.436,.234,.131),.67)
    hair=m.mat((.021,.015,.011),.8)
    screen=m.mat((.016,.024,.032),.32,emit=(.037,.094,.113))

    # Sculpted seat backs, adjustable restraints, sun visors and instrument hood.
    for s in (-1,1):
        for x in (.473,.66):
            m.tube((x*s,5.181,1.681),(x*s,5.163,1.872),.011,steel,6)
        m.ball((s*.563,5.181,1.551),(.269,.106,.242),seat,10,5)
        m.ball((s*.563,5.161,1.912),(.157,.087,.139),seat,10,5)
        m.box((s*.568,6.023,2.104),(.453,.04,.112),frame)
    m.box((0,5.427,2.151),(1.864,1.134,.052),seat)
    m.box((0,6.082,1.52),(1.801,.249,.103),frame)
    m.ball((.594,5.997,1.557),(.25,.13,.124),rubber,12,5)
    m.box((.591,5.878,1.586),(.203,.015,.052),screen)
    # Wheel tilted about 30 degrees above horizontal.
    wheel=[]
    for i in range(20):
        a=tau*i/20
        wheel.append((.619+.184*cos(a),5.811+.16*sin(a),1.63+.091*sin(a)))
    for j,p in enumerate(wheel):
        m.tube(wheel[j-1],p,.018,rubber,5)
    m.tube((.619,5.811,1.63),(.619,5.96,1.39),.043,frame,8)
    m.box((.619,5.816,1.628),(.174,.099,.062),rubber)
    for j in (0,10):
        m.tube((.619,5.812,1.634),wheel[j],.018,frame,5)

    # The driver leans a little forward, eyes on the road. The brow and ears,
    # cap brim, collar, shoulder belt and hands break up the profile.
    def section(rows,segments=12):
        prev=None
        for y,z,w,d,mat in rows:
            ring=[(.637+w*cos(tau*i/segments),y+d*sin(tau*i/segments),z)
                  for i in range(segments)]
            if prev:
                for i,(a,b) in enumerate(zip(prev,ring)):
                    m.quad(prev[i-1],a,b,ring[i-1],mat)
            prev=ring

    section(((5.375,1.423,.189,.134,navy),(5.398,1.641,.206,.152,navy),
             (5.414,1.746,.215,.143,cloth),(5.417,1.79,.158,.117,navy),
             (5.442,1.821,.097,.093,cloth),(5.446,1.836,.077,.083,cuff),
             (5.462,1.922,.062,.073,shadow)))
    # Jaw, cheeks and cranium; rear hair wraps down below the ears.
    section(((5.554,1.837,.034,.047,shadow),(5.536,1.852,.061,.078,shadow),
             (5.511,1.908,.087,.106,skin),(5.514,1.951,.083,.104,light),
             (5.512,1.979,.082,.102,skin),(5.509,2.017,.088,.106,shadow),
             (5.493,2.055,.076,.094,hair),(5.489,2.075,.021,.036,hair)))
    m.ball((.637,5.438,1.974),(.093,.074,.117),hair,12,6)
    m.ball((.716,5.492,1.928),(.018,.021,.034),skin,8,4)
    m.ball((.636,5.618,1.924),(.022,.022,.017),skin,8,4)
    m.tube((.718,5.523,1.969),(.675,5.606,1.968),.006,hair,5)
    m.ball((.687,5.596,1.955),(.01,.005,.004),gasket,6,4)
    section(((5.488,1.999,.101,.135,navy),(5.488,2.024,.102,.134,navy),
             (5.484,2.064,.096,.109,cloth),(5.479,2.093,.055,.072,navy),
             (5.479,2.099,.002,.002,navy)))
    m.ball((.637,5.618,2.009),(.098,.095,.011),navy,12,4)
    m.quad((.904,4.835,1.835),(.932,4.835,1.796),(.845,5.429,1.763),
           (.802,5.438,1.795),gasket)
    m.quad((.802,5.438,1.795),(.845,5.429,1.763),(.535,5.592,1.501),
           (.494,5.584,1.528),gasket)
    for shoulder,elbow,grip in (((.803,5.418,1.715),(.84,5.553,1.506),wheel[2]),
                                 ((.467,5.428,1.72),(.422,5.562,1.519),wheel[9])):
        m.ball(shoulder,(.082,.085,.071),cloth,8,4)
        m.tube(shoulder,elbow,.074,navy,8)
        m.ball(elbow,(.067,.072,.066),navy,8,4)
        wrist=tuple(a+.807*(b-a) for a,b in zip(elbow,grip))
        m.tube(elbow,wrist,.052,cloth,8)
        m.tube(wrist,grip,.03,skin,7)
        m.ball(wrist,(.047,.032,.032),cuff,8,4)
        m.ball(grip,(.039,.053,.047),skin,8,4)
