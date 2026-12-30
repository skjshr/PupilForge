"""Parametric Japanese sport sedan, in metres. +Y toward the front axle.

All details, including lamp light guides and registration strokes, are geometry.
The rear bumper is the longitudinal datum. The tyres sit on the XY plane.
"""
from math import cos, exp, pi, sin, sqrt

import numpy as np


# Horizontal sections: z, half beam, aft, fore, aft wrap, fore wrap.
# Closely paired stations form the creases and return faces on the bumpers.
_SECTIONS = np.array([
    (.140, .781, .192, 4.450, .300, .290),
    (.184, .843, .115, 4.535, .374, .325),
    (.213, .885, .089, 4.641, .407, .411),
    (.238, .891, .109, 4.613, .396, .405),
    (.269, .891, .099, 4.642, .395, .418),
    (.300, .898, .071, 4.667, .425, .418),
    (.322, .899, .064, 4.675, .434, .421),
    (.366, .904, .044, 4.689, .449, .434),
    (.445, .921, .012, 4.711, .478, .460),
    (.483, .929, .001, 4.719, .490, .471),
    (.507, .931, .000, 4.720, .491, .472),
    (.526, .932, .011, 4.717, .479, .469),
    (.549, .934, .055, 4.706, .436, .458),
    (.577, .936, .069, 4.695, .422, .447),
    (.646, .940, .075, 4.668, .417, .420),
    (.701, .939, .074, 4.644, .418, .414),
    (.717, .939, .056, 4.633, .436, .403),
    (.732, .938, .046, 4.620, .446, .392),
    (.757, .936, .040, 4.581, .452, .374),
    (.832, .930, .047, 4.349, .450, .366),
    (.870, .926, .041, 4.094, .460, .357),
    (.890, .922, .026, 3.911, .471, .350),
    (.909, .919, .023, 3.739, .485, .329),
    (.922, .910, .038, 3.635, .505, .326),
    (.939, .901, .130, 3.541, .491, .321),
    (.950, .893, .301, 3.481, .422, .316),
    (.966, .881, .493, 3.421, .349, .311),
    (.986, .870, .552, 3.372, .330, .305),
    (1.018,.858, .610, 3.318, .339, .309),
    (1.098,.824, .769, 3.175, .337, .295),
    (1.185,.788, .950, 3.025, .320, .280),
    (1.259,.756, 1.118,2.894, .308, .266),
    (1.318,.727, 1.274,2.787, .289, .248),
    (1.364,.698, 1.425,2.697, .265, .224),
    (1.397,.662, 1.571,2.611, .222, .192),
    (1.415,.604, 1.692,2.542, .191, .175),
    (1.432,.501, 1.822,2.452, .157, .149),
    (1.443,.352, 1.915,2.380, .129, .121),
    (1.450,.154, 2.025,2.267, .070, .064),
    (1.452,.040, 2.097,2.192, .022, .019),
])


def _driver_face(m, grid, ribbon, centre):
    """Head loft in millimetres, with +Y looking down the road."""
    # Height, half width, front and back at the jaw, cheekbones and temples.
    # The upper rings tuck into the existing swept hairline.
    sections=np.array([
        (1115,18,65,46),(1120,35,81,10),(1136,56,90,-27),
        (1148,64,88,-46),(1155,67,91,-54),(1162,70,92,-60),
        (1171,73,89,-66),(1181,76,90,-73),(1190,78,93,-78),
        (1198,80,94,-82),(1207,81,95,-86),(1215,82,95,-88),
        (1224,83,95,-89),(1231,84,96,-90),(1239,85,97,-91),
        (1246,85,97,-92),(1261,85,96,-92),(1274,84,92,-93),
        (1293,78,81,-90),(1311,64,64,-77),(1328,37,36,-56)])
    heights=sections[:,0]
    def point(z,angle,relief=0):
        width,front,back=(np.interp(z,heights,p) for p in sections.T[1:])
        x=width*sin(angle)
        c=cos(angle)
        y=.5*(front+back+(front-back)*np.sign(c)*abs(c)**.69)
        if c>0:
            a=abs(x)
            def mound(u,v,w,h):
                return exp(-((a-u)/w)**2-((z-v)/h)**2)
            # Eye sockets, supraorbital ridge, malar pad and nasal bridge.
            y+=(-9*mound(32,1224,19,10)+5*mound(31,1239,27,7)
                +5*mound(43,1205,20,14)+12*mound(0,1215,10,24)
                +20*mound(0,1198,11,11)+6*mound(12,1191,8,6)
                +3*mound(0,1164,21,7)-4*mound(42,1165,16,19))
        # A small turn towards the bend, with the chin behind the brow.
        return (centre+.001*(x-.067*y-.03*(z-1220)),
                2.331+.001*(y+.067*x+relief),.001*(z+.04*x))

    # Transmission through the windscreen reads the first material beneath
    # the glass. Keep the cabin fill low in the sockets and below the jaw.
    skin=[m.mat((.118*k,.067*k,.047*k),.77) for k in (.23,.36,.47,.62,.78,.92,1.08)]
    angles=np.radians([-180,-149,-122,-97,-79,-65,-54,-46,-39,-33,-28,-23,
                       -19,-15,-11,-7,-3,0,3,7,11,15,19,23,28,33,39,46,54,65,79,97,122,149,180])
    def tone(i,j):
        z=(heights[i]+heights[i+1])*.5
        a=abs((angles[j]+angles[j+1])*.5)
        if a>1.39 or z<1136:
            return skin[1]
        if 1215<=z<1231 and .14<a<.76:
            return skin[1 if z>1224 else 2]
        if 1181<z<1198 and a<.26:
            return skin[2]
        if z<1181 or a>1.03:
            return skin[2 if a>.49 else 3]
        if a<.14 or (1198<=z<1215 and .35<a<.69):
            return skin[6]
        return skin[4 if a>.71 or z>1246 else 5]
    rings=[[point(z,a) for a in angles] for z in heights]
    grid(rings,tone)
    for a,b in zip(rings[0],rings[0][1:]):
        m.tri((centre,2.381,1.114),a,b,skin[1])
    for a,b in zip(rings[-1],rings[-1][1:]):
        m.tri((centre,2.321,1.332),b,a,skin[0])

    # The brow, partly shaded sclera and lids follow the recessed surface.
    brow=m.mat((.017,.011,.009),.86)
    sclera=m.mat((.105,.089,.075),.53)
    lip=m.mat((.071,.027,.023),.72)
    for sign in (-1,1):
        def band(path,material,depth):
            ribbon([(point(z-h,sign*a,depth),point(z+h,sign*a,depth))
                    for a,z,h in path],material)
        band([(.13,1236,1),(.22,1238,3),(.4,1241,3.4),(.56,1241,2.6),
              (.71,1237,.5)],brow,2.3)
        band([(.21,1223,.2),(.29,1225,2),(.4,1226,2.7),(.5,1225,1.9),
              (.58,1224,.2)],sclera,2.8)
        band([(.32,1226,.3),(.36,1225,3.4),(.42,1225,3.4),(.46,1226,.3)],brow,4)
        band([(.19,1223,.3),(.32,1228,1.2),(.42,1229,1.3),
              (.51,1227,1.2),(.61,1224,.3)],brow,4.4)
        band([(.06,1188,.2),(.12,1188,1.6),(.17,1190,.4)],skin[0],2)
        band([(0,1161,3),(.08,1162,4),(.22,1160,2),(.32,1159,.2)],lip,2.2)
        band([(0,1161,1.1),(.13,1161,.9),(.29,1159,.3)],skin[0],3.2)


def build(m, paint=(.032, .044, .059), *, merging=False):
    coat = m.mat(paint, .195, .31, kind=3)
    seam = m.mat((.0025, .003, .004), .76)
    rubber = m.mat((.012, .013, .014), .68)
    fascia = m.mat((.019, .022, .025), .34, .25)
    black = m.mat((.007, .009, .012), .19, .14)
    glass = m.mat((.006, .012, .015), .078, .035, kind=4)
    chrome = m.mat((.58, .63, .68), .149, .90)
    alloy = m.mat((.33, .36, .39), .24, .78)
    steel = m.mat((.10, .103, .108), .40, .65)
    lens = m.mat((.085, .002, .003), .128, .15)
    signal = m.mat((.26, .006, .002), .16, .14, (.52, .0025, .0015))
    guide = m.mat((.32, .012, .01), .19, .12, (5.8, .044, .012),kind=7)
    led = m.mat((.68, .024, .017), .23, .09, (16., .38, .18),kind=7)
    # This unit is viewed through the sloped backlight. Its emitters sit in
    # reflector cups behind a continuous, unlit lens when the brake is off.
    stop = m.mat((.12, .002, .002), .2, .14, (34.,.36,.074),kind=8)
    stop_glow = m.mat((.07, .002, .002), .21, .11, (7.6,.052,.008),kind=8)
    pearl = m.mat((.318, .352, .31), .73, .015, (.042, .052, .042),kind=9)
    white = m.mat((.59, .65, .75), .15, .36, (.37, .40, .51))
    smoked = m.mat((.025, .031, .033), .283, .52)
    seating = m.mat((.052, .046, .042), .79)
    bolster = m.mat((.108, .089, .073), .78)
    piping = m.mat((.027, .024, .023), .76)
    shoulder = m.mat((.018, .023, .032), .87)
    heater = m.mat((.187, .082, .041), .54, .21)
    mirror = m.mat((.48, .50, .52), .049, .95)
    machined = m.mat((.255, .254, .24), .216, .69)
    ruby = m.mat((.082, .0012, .0015), .14, .16, (.21, .0013, .0006))
    prism = m.mat((.55, .013, .01), .16, .14,
                  (5.35,.043,.007) if merging else (2.85,.024,.004),kind=7)
    sooted = m.mat((.054, .052, .049), .355, .71)
    axles = (.85, 3.70)
    if merging:
        # Peak radiance is specified before the clear covers. The renderer
        # gates both lamp assemblies with the same turn-signal envelope.
        amber = m.mat((.39,.137,.017),.19,.14,(29.,5.45,.20),kind=19)
        amber_pipe = m.mat((.206,.092,.021),.22,.18,(5.9,1.06,.037),kind=19)
        clear = m.mat((.025,.031,.032),.067,.016,kind=4)
        inactive = m.mat((.21,.074,.011),.22,.16)
        privacy = m.mat((.004,.008,.011),.095,.061,kind=4)
        # Admit a little more of the street through the rear pane. The darker
        # rear quarter lights retain their privacy tint.
        backlight = m.mat((.004,.010,.012),.093,.050,kind=4)
        belt_trim = m.mat((.143,.154,.165),.244,.65)
        # Recessed red clusters use separate optics for the running light,
        # the brake emitters and their dimmer, internally reflected image.
        red_wall = m.mat((.078,.002,.001),.184,.22,(.077,.0007,.0002))
        # Red source intensities before the moulded cover. Its transmission
        # falls off around the corner, keeping the individual wells distinct.
        red_return = m.mat((.151,.007,.004),.17,.24,(.56,.0046,.0016),kind=7)
        red_core = m.mat((.381,.014,.005),.21,.16,(4.77,.030,.013),kind=7)
        red_cell = m.mat((.529,.018,.009),.22,.09,(18.7,.246,.073),kind=7)
        stop_die = m.mat((.28,.009,.004),.204,.12,(45.4,.566,.127),kind=8)
        nickel = m.mat((.207,.209,.218),.183,.78)
        diffuser = m.mat((.031,.033,.036),.508,.096)
        carbon = m.mat((.011,.012,.013),.625)
        # The forward optics are also directly sampled by mirror rays. Their
        # radiance therefore belongs to the projector faces, behind no proxy.
        low_beam = m.mat((.47,.55,.63),.097,.19,(83.2,98.7,112.8))
        cutoff = m.mat((.18,.225,.295),.126,.26,(3.14,3.94,5.46))
        running = m.mat((.433,.510,.591),.169,.12,(2.65,3.09,3.44))
        unlit = m.mat((.022,.042,.068),.074,.47,(.037,.054,.095))
        intake = m.mat((.005,.006,.009),.49,.15)
        graphite = m.mat((.008,.009,.010),.68,.05)
        recess_black = m.mat((.0034,.0038,.0041),.79)
        rib_edge = m.mat((.013,.014,.015),.55)
        soot = m.mat((.0013,.0011,.001),.88)
        rolled = m.mat((.047,.045,.042),.385,.72)
        hot_steel = m.mat((.027,.024,.019),.469,.67)
        heat_wrap = m.mat((.059,.056,.050),.559,.43)
        wet_plastic = m.mat((.023,.024,.029),.393,.17)

    def section(z):
        i = min(len(_SECTIONS)-2, max(0, int(_SECTIONS[:, 0].searchsorted(z))-1))
        a, b = _SECTIONS[i:i+2]
        return a[1:] + (b[1:]-a[1:])*((z-a[0])/(b[0]-a[0]))

    def end(u, z, front=False, lift=0):
        w, back, nose, tail_wrap, nose_wrap = section(z)
        bend = .26*u*u + .74*(1-sqrt(max(0, 1-u**4)))
        if front:
            return (u*w, nose-nose_wrap*bend+lift, z)
        # Pressing under the boot handle. It fades smoothly into the corners.
        recess = min(1., max(0., (z-.525)/.052), max(0., (.732-z)/.034))
        recess *= min(1., max(0., (.47-abs(u))/.19))
        if merging:
            # The centre is stamped separately. Leave just the shallow draw
            # outside the opening as it rolls towards the lamp clusters.
            recess *= .21
        # The shoulder pressing turns the street highlights around the tail.
        haunch = max(0.,1-((abs(u)-.756)/.241)**2)**2
        haunch *= max(0.,1-((z-.684)/.348)**2)**2
        y=back+tail_wrap*bend+.046*recess-.022*haunch-lift
        if merging and z<.735:
            # Shoulder crease, reverse curve below the bumper crown and the
            # shallow draw around the registration recess. All trim follows it.
            a=abs(u)
            shoulder=exp(-((a-.80)/.151)**2)*max(0.,1-a**14)
            valley=.358+.076*a**3
            y+=.029*shoulder*exp(-((z-valley)/.044)**2)
            y+=.013*(1-a**4)*exp(-((z-.381)/.067)**2)
            y-=.024*shoulder*exp(-((z-.483)/.052)**2)
            # A drawn return above the diffuser. The centre rolls under
            # gradually and blends out before the two corner reflectors.
            if .30<z<.518 and a<.62:
                waist=1-(a/.62)**2
                y+=waist**2*(.015*exp(-((z-.354-.045*a*a)/.043)**2)
                             -.009*exp(-((z-.452+.063*a*a)/.041)**2))
            y+=.004*exp(-((a-.266)/.093)**2-((z-.628)/.083)**4)
        return u*w,y,z

    def grid(vertices, mat):
        v = np.asarray(vertices, float)
        dz, du = np.gradient(v, axis=(0, 1))
        normals = np.cross(du, dz)
        normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=2, keepdims=True))
        for i in range(len(v)-1):
            for j in range(v.shape[1]-1):
                face = mat(i, j) if callable(mat) else mat
                if face is not None:
                    m.quad(v[i,j], v[i,j+1], v[i+1,j+1], v[i+1,j], face,
                           normals=(normals[i,j], normals[i,j+1], normals[i+1,j+1], normals[i+1,j]))

    def ribbon(points, mat):
        for (a, b), (c, d) in zip(points, points[1:]):
            m.quad(a, b, d, c, mat)

    def line(points, radius, mat, sides=6):
        for a,b in zip(points, points[1:]):
            m.tube(a,b,radius,mat,sides)

    levels = _SECTIONS[:,0]
    half = [0, .115, .205, .282, .365, .47, .54, .62, .69, .75,
            .785, .817, .855, .898, .934, .961, .981, .994, 1.]
    widths = [-v for v in half[:0:-1]] + half

    # Rear glass and front windshield are integral patches of the same loft.
    for front in (False, True):
        rows=levels
        if merging and not front:
            rows=np.sort(np.r_[levels,.338,.393,.414,.429,.467,.559,.602,.674])
        def paint_end(i, j):
            level, u = rows[i], abs((widths[j]+widths[j+1])*.5)
            if merging and not front and level<.300 and u<.934:
                return None   # sculpted lower valance takes the place of this patch
            if merging and not front and .526<=level<.732 and u<.282:
                return None   # boot pressing, with a physical return below the plate
            if .986 <= level < 1.397 and u < .855:
                if level < 1.018 or level >= 1.364 or u > .817:
                    return black
                return backlight if merging and not front else glass
            if level < .269:
                if merging:
                    return diffuser if level>=.184 else carbon
                return fascia if level != .213 else steel
            return coat
        hull=np.array([[end(u,z,front) for u in widths] for z in rows])
        grid(hull,paint_end)
        if merging and not front:
            deck,heights=hull,rows
        for z in (.986, 1.397):
            line([end(u, z, front, .001) for u in widths if abs(u)<=.855], .003, black)
        for side in (-1, 1):
            line([end(side*.855, z, front, .001) for z in levels if .986<=z<=1.397], .003, black)
    if merging:
        # Tunnel the bumper back to the undertray. On either side the surface
        # falls behind the tailpipes and returns to the original corner radius.
        def chin(u,z,depth):
            x,y,_=end(u,z)
            fade=min(1.,max(0.,(.934-abs(u))/.129))
            port=min(1.,max(0.,(abs(u)-.459)/.132))
            return x,y+fade*depth*(1+.41*port),z
        profile=((.140,0.),(.157,-.006),(.165,.011),(.179,.078),
                 (.184,.118),(.213,.128),(.238,.107),(.255,.087),
                 (.267,.061),(.269,.043),(.279,.006),(.288,-.003),
                 (.295,-.002),(.300,0.))
        inner=[u for u in widths if abs(u)<=.934]
        grid([[chin(u,z,d) for u in inner] for z,d in profile],
             lambda i,j: (graphite,carbon,graphite,soot,soot,soot,soot,soot,
                          graphite,carbon,diffuser,black,coat)[i])
    m.box((0, 2.144, 1.4505), (.079, .091, .003), coat)
    # Shark-fin aerial with a swept leading edge.
    for sign in (-1, 1):
        m.quad((sign*.026,1.628,1.401), (sign*.027,1.846,1.424),
               (sign*.006,1.663,1.495), (sign*.005,1.632,1.494), coat)
    m.quad((-.026,1.628,1.401),(.026,1.628,1.401),(.005,1.632,1.494),(-.005,1.632,1.494),coat)
    m.quad((-.027,1.846,1.424),(.027,1.846,1.424),(.006,1.663,1.495),(-.006,1.663,1.495),coat)
    if merging:
        # Low moulded skirt over the roof penetration, following the roof slope.
        grid([[(r*.038*cos(a),1.739+r*.129*sin(a),
                1.4205+r*.016*sin(a)+lift) for a in np.linspace(0,2*pi,17)]
              for r,lift in ((1,-.005),(1,.004),(.89,.008),(.52,.012))],
             lambda i,j: rubber if i==0 else coat)

    # Door skin and flared wheel openings, with the tyre wells recessed.
    def openings(z):
        w, tail, nose, rt, rn = section(z)
        dz = max(0, z-.338)
        q = sqrt(max(0, .381**2-dz**2))
        return [tail+rt, axles[0]-q, axles[0]+q, axles[1]-q, axles[1]+q, nose-rn]

    for s in (-1, 1):
        def side_point(y,z,relief=0):
            width = section(z)[0]
            arch = min((y-c)**2 for c in axles)
            swell = .008*max(0,1-arch/.46)*max(0,1-abs(z-.656)*4)
            if merging and .24<z<.732 and 1.23<y<3.31:
                # Draw the lower door in between the arches. A shallow
                # rising crease returns the sky reflection above the sill.
                span=sin(pi*(y-1.23)/2.08)
                h=(z-.24)/.492
                swell+=span*span*sin(pi*h)*(
                    .017*exp(-((z-.452+.061*(y-2.2))/.052)**2)-.022)
            return (s*(width+swell+relief), y, z)

        rows = sorted(set(levels[levels<=.732])|{.68,.706,.715,.718,.719})
        door_rows=rows
        if merging:
            door_rows=sorted(set(rows)|{.335,.390,.412,.426,.463,.491,.512,.561,.601})
        for start in (0,2,4):
            skin = []
            count=15 if merging and start==2 else 7
            stations=door_rows if start==2 else rows
            for z in stations:
                a,b = openings(z)[start:start+2]
                skin.append([side_point(y,z) for y in np.linspace(a,b,count)])
            grid(skin, lambda i,j: fascia if stations[i]<.213 else coat)
        for axle in axles:
            if merging:
                # Follow the panel cuts into the arch. An independent
                # semicircle leaves gaps between the stamped edge and liner.
                k=1 if axle==axles[0] else 3
                lo=door_rows if k==3 else rows
                hi=door_rows if k==1 else rows
                arc=[(openings(z)[k],z) for z in lo if z<=.719]
                arc+=[(openings(z)[k+1],z) for z in reversed(hi) if z<.719]
                lip=[side_point(y,z) for y,z in arc]
                inner=[(s*.58575,y,z) for y,z in arc]
                ribbon(list(zip(lip,inner)),seam)
                for a,b in zip(inner,inner[1:]):
                    m.tri((s*.58575,axle,.14),a,b,seam)
                grid([[side_point(y+t*(axle-y),z-t*max(0,z-.338),d) for y,z in arc]
                      for t,d in ((0,0),(.009,.005),(.018,.004),(.022,-.013))],
                     lambda i,j:(coat,coat,rubber)[i])
                continue
            arc = [(axle-.381,.155), (axle-.381,.338)]
            arc += [(axle-.381*cos(a),.338+.381*sin(a)) for a in np.linspace(0,pi,21)[1:]]
            arc += [(axle+.381,.155)]
            ribbon([(side_point(y,z), (s*.59,y,z)) for y,z in arc], seam)
            line([side_point(y,z,.003) for y,z in arc], .009, coat)

        def belt(z,f,d=0):
            _,a,b,r,n = section(z)
            return side_point(a+r+f*(b-n-a-r),z,d)
        knots = [0,.035,.087,.19,.30,.391,.421,.53,.66,.82,.925,.976,1.]
        upper = levels[levels>=.732]
        if merging:
            upper=np.sort(np.r_[upper,.991,1.002,1.034,1.296,1.336,1.352,1.361])
        def finish(i,j):
            z = upper[i]
            if .986<=z<1.364 and j in range(1,11):
                if merging:
                    if j==5 or z<1.002 or z>=1.352:
                        return black
                    return privacy if j<5 else glass
                return black if j in (1,5,10) or z<1.018 else glass
            return coat
        if merging:
            # Lay out the glass in car coordinates. The centre post aligns
            # with the door cut at its foot and leans back towards the roof.
            # The short runs at the corners roll the opening into the pillars.
            cuts=(.986,.991,1.002,1.034,1.185,1.296,1.336,1.352,1.361,1.364)
            aft=(.115,.090,.068,.053,.052,.063,.080,.109,.154,.210)
            fore=(.893,.926,.947,.962,.964,.950,.926,.899,.856,.800)
            def row(z):
                if z<.986 or z>1.364:
                    return [belt(z,f) for f in knots]
                h=(z-.986)/.378
                lo,hi=np.interp(z,cuts,aft),np.interp(z,cuts,fore)
                _,back,nose,rear_wrap,front_wrap=section(z)
                span=nose-front_wrap-back-rear_wrap
                post=(1.908+.110*h-back-rear_wrap)/span
                reach=.043/span
                ring=[]
                for f in knots:
                    if f in (0,1):
                        ring.append(belt(z,f))
                        continue
                    u=np.interp(f,(.035,.391,.421,.976),(lo,post-reach,post+reach,hi))
                    # The upper edge is crowned. The belt kicks up at the rear.
                    dz=.011*(1-h)*(1-f)**3+h*(.008-.037*(f-.5)**2)
                    inset=.006*min(1,35*h,32*(1-h))
                    if f in (.391,.421):
                        inset*=.38
                    ring.append(belt(z+dz,u,-inset))
                return ring
            shell=np.array([row(z) for z in upper])
            grid(shell,finish)
            opening=shell[(upper>=.986)&(upper<=1.364),1:-1]
            # Extrude one continuous seal around all four corners. The soft
            # inner lip sits on the glass, backed by a narrower rolled bead.
            loop=np.vstack((opening[0,:-1],opening[:-1,-1],
                            opening[-1,:0:-1],opening[:0:-1,0]))
            tangent=np.roll(loop,-1,axis=0)-loop
            tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
            tangent+=np.roll(tangent,1,axis=0)
            inward=np.stack((np.zeros(len(loop)),-tangent[:,2],tangent[:,1]),axis=1)
            inward/=np.linalg.norm(inward,axis=1,keepdims=True)
            inward[:,0]=-s*.47*inward[:,2]
            profile=((-.012,-.003),(-.010,.006),(-.006,.011),
                     (-.004,.012),(.003,.012),(.005,.010),
                     (.007,.006),(.013,.004),(.017,-.003))
            rails=[loop+inward*t+(s*d,0,0) for t,d in profile]
            grid([np.vstack((p,p[0])) for p in rails],
                 lambda i,j:(rubber,black,belt_trim,nickel,belt_trim,black,rubber,black)[i])
            # Quarter-light divider and the two separate glass runs of the
            # centre post. The face is satin black with polished edges.
            for j,w in ((2,.009),(4,.005),(5,.005)):
                rail=opening[:,j]
                grid([rail+(s*d,t,0) for t,d in ((-w,-.001),(-w,.006),
                      (-.60*w,.009),(.60*w,.009),(w,.006),(w,-.001))],
                     lambda i,j:(rubber,fascia,black,fascia,rubber)[i])
        else:
            grid([[belt(z,t) for t in knots] for z in upper],finish)
            for z in (.986,1.364):
                line([belt(z,f,.003) for f in (.035,.39,.66,.976)],.006,chrome)
            for f in (.035,.976):
                line([belt(z,f,.003) for z in upper if .986<=z<=1.364],.006,chrome)
        for y0,y1,z0 in [(1.33,1.056,.69),(2.10,1.879,.238),(3.223,3.138,.238)]:
            if merging:
                # Keep the shut line on the stamping through the change of
                # slope below the handle. A straight chord sinks into the door.
                zs=[z0]+[z for z in door_rows if z0<z<.732]
                zs.extend(z for z in upper if z<.982)
                zs.append(.982)
                edge=[(y0+(y1-y0)*(z-z0)/(.982-z0),z) for z in zs]
                grid([[side_point(y+offset,z,lift) for y,z in edge]
                      for offset,lift in ((-.008,-.001),(-.005,.004),(-.003,.0045),
                                          (.003,.0045),(.005,.004),(.008,-.001))],
                     lambda i,j:(coat,fascia,seam,fascia,coat)[i])
            else:
                line([side_point(y0+(y1-y0)*(z-z0)/(.982-z0),z,.003)
                      for z in np.linspace(z0,.982,10)],.0034,seam)
        for y in (1.384,2.246):
            m.ball(side_point(y,.855,.012),(.022,.091,.018),coat,12,5)
            m.tube(side_point(y-.063,.858,.032),side_point(y+.065,.858,.032),.005,alloy,6)
        m.tube((s*.850,3.04,1.003),(s*1.003,2.965,1.066),.029,black,8)
        m.ball((s*1.012,2.973,1.091),(.121,.084,.064),coat,14,7)
        m.ball((s*1.012,2.913,1.087),(.105,.034,.048),mirror,12,6)
        if merging and s==-1:
            # The pressed shoulder continues into the left rear quarter.
            ribbon([(side_point(y,.887,.002),side_point(y,.897,.004))
                    for y in (.507,.713,1.081,1.493,2.28,3.15,3.50)],coat)
            # Folded edge of the fuel flap. Follow the wheel-arch swell
            # through the vertical runs as well as around the four corners.
            def flap(radius,d):
                rim=[]
                for j,(dy,dz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                    for a in np.linspace(j*pi/2,(j+1)*pi/2,6):
                        rim.append(side_point(.853+.071*dy+radius*cos(a),
                                               .814+.042*dz+radius*sin(a),d))
                    if j%2==0:
                        rim.append(side_point(.853,.814+dz*(.042+radius),d))
                    else:
                        for z in (.814+.018*dz,.814-.018*dz):
                            rim.append(side_point(.853+dy*(.071+radius),z,d))
                return rim+[rim[0]]
            grid([flap(r,d) for r,d in ((.037,-.001),(.030,.006),(.025,.0057),
                                         (.023,.0015),(.017,.0015),(.015,.0049),
                                         (.010,.0052),(.003,-.001))],
                 lambda i,j:(coat,coat,fascia,seam,black,coat,coat)[i])
            # Folded sill and return behind the mudflap. Break the flat lower
            # door into a rocker panel with a narrow reflected shoulder.
            grid([[side_point(y,z,d*min(1,(y-1.238)*7,(3.319-y)*7))
                   for y in (1.244,1.301,1.41,2.01,2.789,3.164,3.251,3.315)]
                  for z,d in ((.201,.004),(.225,.016),(.242,.022),(.251,.021),
                              (.263,.014),(.281,.006),(.343,.001))],
                 lambda i,j: (rubber,belt_trim,black,coat,coat,coat)[i])
            # Carry the rear door cut down to the sill, past the wheel opening.
            line([side_point(y,z,d) for y,z,d in (
                (1.33,.690,.003),(1.352,.646,.003),(1.357,.606,.003),
                (1.342,.549,.004),(1.321,.483,.004),(1.299,.366,.004),
                (1.293,.322,.005),(1.291,.281,.006),(1.29,.251,.011))],
                .0034,seam,5)
            for y in (1.384,2.246):
                m.ball(side_point(y,.854,.001),(.012,.126,.036),fascia,12,4)
                m.tube(side_point(y+.065,.858,.033),side_point(y+.065,.858,.035),
                       .007,black,6)
            # Mirror repeater wraps past the tip toward the approaching POV.
            # Each layer lies on its own ellipsoid, with a recessed reflector.
            def repeater(t,h,d):
                k=sqrt(1-(h/.064)**2)
                return (-1.012-(.121+d)*k*cos(t),2.973+(.084+d)*k*sin(t),
                        1.086+h+.006*sin(t))
            def arc(ts,h,d,mat):
                ribbon([(repeater(t,-h,d),repeater(t,h,d)) for t in ts],mat)
            arc(np.linspace(-.665,1.16,16),.014,.004,black)
            arc(np.linspace(-.62,1.12,16),.010,.006,amber_pipe)
            for a in np.linspace(-.543,1.033,9):
                arc((a-.079,a+.079),.007,.007,amber)
            arc(np.linspace(-.633,1.13,16),.0107,.012,clear)
            for sign in (-1,1):
                ribbon([(repeater(t,sign*.0107,.012),repeater(t,sign*.014,.003))
                        for t in np.linspace(-.633,1.13,16)],belt_trim)
            rim=[(-1.012+.106*cos(t),2.903,1.087+.048*sin(t))
                 for t in np.linspace(0,2*pi,23)]
            line(rim,.004,black,5)

    # Rear ceramic frit, embedded electrical leads and a flush perimeter seal.
    # The width samples follow the breakpoints of the loft, including the bend
    # at its lower corners.  Straight chords would float off the curved pane.
    glass_widths = [-.804]+[u for u in widths if abs(u)<=.785]+[.804]
    def trace(u,z):
        # 12.5 mm along Y gives 3.6–5.6 mm normal clearance on the raked
        # pane, including the upper edge where the roof turns toward level.
        return end(u,z,False,-.0125)
    def print_line(z,us,half_height=.00029):
        ribbon([(trace(u,z-half_height),trace(u,z+half_height))
                for u in us],heater)
    for s in (-1, 1):
        line([end(s*.844,z,False,.002) for z in levels if .986<=z<=1.397],.005,smoked,5)
        ribbon([(trace(s*.799,z),trace(s*.810,z)) for z in
                (1.032,1.098,1.185,1.259,1.302)],heater)
        line([end(s*u,z,False,.003) for u,z in
              ((.75,1.018),(.784,1.024),(.803,1.039),(.817,1.063))],.004,black,5)
    # Screen-printed on the inner face at constant pitch measured along the
    # glass, not in projected height. Upper traces are a separate radio aerial.
    zs=np.array([1.039,1.098,1.185,1.259,1.296])
    curve=np.array([end(0,z) for z in zs])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(curve,axis=0),axis=1))]
    for z in np.interp(np.linspace(0,arc[-1],12),arc,zs):
        print_line(z,glass_widths)
    print_line(1.319,glass_widths[1:-1],.00021)
    print_line(1.339,glass_widths[3:-1],.00021)
    ribbon([(trace(.783,z),trace(.785,z))
            for z in (1.319,1.339)],heater)
    if merging:
        # Thin ceramic border and bus bars disappear under the window gasket.
        for s in (-1, 1):
            ribbon([(end(s*.804,z,False,.002),end(s*.843,z,False,.002)) for z
                    in (1.018,1.098,1.185,1.259,1.318,1.364)],black)
        line([end(u,1.003,False,.0028) for u in glass_widths],.004,rubber,5)
        # Two small oval environmental decals following the raked glass. Keep
        # their ink matte so they still pick up the headlamps at close range.
        border=m.mat((.267,.271,.235),.77)
        blue=m.mat((.021,.084,.152),.69)
        green=m.mat((.048,.156,.089),.69)
        for u,z,colour in ((.714,1.046,blue),(.711,1.071,green)):
            def decal(x,h,lift):
                return end(u+x,z+h,False,lift)
            for a,b in zip(np.arange(20)*pi/10,np.arange(1,21)*pi/10):
                def edge(angle,r):
                    return decal(.056*r*cos(angle),.0113*r*sin(angle),.005)
                m.quad(edge(a,1.),edge(b,1.),edge(b,.865),edge(a,.865),border)
                m.tri(decal(0,0,.005),edge(a,.865),edge(b,.865),colour)
            for sz,h in ((.030,-.003),(.019,.002)):
                ribbon([(decal(x,h,.006),decal(x,h+.0014,.006))
                        for x in (-sz,0.,sz)],border)

    # A parcel shelf and seat backs provide real occlusion for the rays that
    # pass through the tinted rear pane. Leave the centre aisle and upper
    # windshield unobstructed so passing light is visible from behind.
    m.box((0,.979,.957),(1.342,.612,.059),piping)
    # Rear-facing lamp in the parcel shelf. A light trap under the glass
    # shields the front seats; the pitch and brake animation stay on the car.
    def housing(x,y,z):
        return x,y+.009*(x/.19)**2,z
    hood=[(-.207,.992),(-.191,1.032),(-.169,1.063),(-.144,1.069),
          (0,1.070),(.144,1.069),(.169,1.063),(.191,1.032),(.207,.992)]
    grid([[housing(x*scale,y,.984+(z-.984)*height) for x,z in hood]
          for y,scale,height in ((.742,1,1),(.783,1,1),(.842,.986,.91),
                                 (.902,.97,.52),(.961,.937,.015))],rubber)
    ribbon([(housing(x,.752,.982),housing(x,.752,z)) for x,z in hood],black)
    def light_strip(xs,lo,hi,y,material):
        ribbon([(housing(x,y,lo),housing(x,y,hi)) for x in xs],material)
    if merging:
        # The centre brake lamp has a flocked light trap under its lower
        # edge. The last two cups follow the sweep of the parcel-shelf hood.
        def shelf(x,y,h):
            end_rake=(x/.158)**4
            return housing(x,y,1.0445-.0017*end_rake+h*(1-.32*end_rake))
        edge=np.linspace(-.158,.158,17)
        grid([[shelf(x,y,h) for x in edge] for y,h in
              ((.751,-.015),(.739,-.015),(.738,-.012),(.749,-.011),
               (.749,.011),(.742,.013),(.743,.015),(.752,.015))],
             lambda i,j:(graphite,fascia,red_wall,lens,ruby,red_wall,graphite)[i])
        for i in range(-6,7):
            x=i*.023
            def cup(w,h,y):
                return [shelf(x+dx*w,y,dy*h) for dx,dy in
                        ((-1,-1),(1,-1),(.79,1),(-.79,1),(-1,-1))]
            outer=cup(.0113,.011,.748)
            rim=cup(.0108,.010,.740)
            core=cup(.0072,.006,.745)
            ribbon(list(zip(outer,rim)),red_wall)
            ribbon(list(zip(rim,core)),stop_glow)
            for a,b in zip(core,core[1:]):
                m.tri(a,b,shelf(x,.742,.001),stop)
    else:
        light_strip(np.linspace(-.158,.158,15),1.031,1.057,.750,lens)
        light_strip(np.linspace(-.151,.151,15),1.035,1.054,.748,stop_glow)
        for i in range(-6,7):
            x=i*.023
            light_strip((x-.009,x+.009),1.037,1.052,.746,stop)
    if merging:
        # The window transmission pass sees the first surface under glass.
        # Use real inset panels with differently dyed faces and side bolsters.
        shadow_fabric=m.mat((.012,.013,.015),.91)
        twill=m.mat((.046,.047,.051),.79)
        velvet=m.mat((.086,.079,.070),.84)
        crown=m.mat((.143,.126,.113),.72)
        welt=m.mat((.116,.103,.097),.71)
    def cushion(x,y,z,width,depth,height):
        # Sculpted cloth returns and a recessed rear insert. Separate the rear
        # and driver-side headrests in projection without widening the cabin.
        loop=np.linspace(0,2*pi,17)
        def point(t,s,a):
            u,v=cos(a),sin(a)
            if merging:
                # A taper at the crown and a raised centre around the stalks.
                compressed=.015*max(0,-t)**3*(1-u*u)
                return (x+width*s*np.sign(u)*abs(u)**.78,
                        y+depth*s*np.sign(v)*abs(v)**.72+.028*t+.014*u*u,
                        z+height*t+.007*(1-u*u)+compressed)
            return (x+width*s*np.sign(u)*sqrt(abs(u)),
                    y+depth*s*np.sign(v)*sqrt(abs(v))+.018*t+.013*u*u,z+height*t)
        stations=((-1,.03),(-.995,.68),(-.86,.93),(-.58,1),(.33,.97),
                  (.68,.912),(.86,.81),(.89,.79),(.96,.68),(1,.36),(1,.03))
        def cover(i,j):
            if merging:
                if i==6:
                    return piping
                if i>6:
                    return crown if y<1.5 else velvet
                if i<3:
                    return shadow_fabric
                if j in (9,14):
                    return velvet if y<1.5 else twill
                if j in (8,15):
                    return piping
                return twill if y<1.5 else shadow_fabric
            if i==6:
                return piping
            return bolster if i>6 or j in (8,9,14,15) else seating
        grid([[point(t,s,a) for a in loop] for t,s in stations],cover)
        if merging:
            for a in (1.25*pi,1.75*pi):
                line([point(t,scale,a) for t,scale in stations[2:8]],.0019,welt,4)
    for s in (-1,1):
        m.ball((s*.413,.979,.987),(.121,.078,.006),rubber,14,4)
        for x,y,height,rest in ((s*.441,1.348,1.019,1.086 if s==1 else 1.118),
                                (s*.382,2.079,1.044,1.172 if s==1 else 1.137)):
            if merging and s<0 and y>1.5:
                y+=.087
                rest-=.037
            m.ball((x,y,.816),(.271,.099,height-.816),seating,16,10)
            m.ball((x,y,height-.061),(.221,.078,.076),seating,16,8)
            if merging and y<1.5:
                # The unoccupied rear restraints are pushed down. The front
                # pair stay taller, with asymmetric fore/aft seat adjustment.
                rest=1.047 if s==1 else 1.059
                cushion(x,y-.008,rest,.138,.080,.057)
            elif merging:
                cushion(x,y-.009,rest,.112,.083,.086)
            else:
                cushion(x,y-.008,rest,.123,.076,.081)
            for dx in (-.063,.063):
                if not merging or y>1.5:
                    m.tube((x+dx,y,height-.02),(x+dx,y,rest-.055),.006,
                           steel if merging else machined,6)
        m.box((s*.712,1.99,.984),(.04,.095,.492),black)
        m.tube((s*.647,1.406,1.185),(s*.581,1.351,.929),.012,shoulder,6)
    m.ball((0,1.342,.857),(.29,.081,.128),seating,12,6)
    cushion(0,1.34,1.016,.111,.057,.052)
    # Right-hand drive. The driver's slightly forward lean exposes one ear
    # and the nape beside the headrest, keeping a natural asymmetric contour.
    skin=m.mat((.168,.091,.059) if merging else (.206,.109,.069),.71)
    hair=m.mat((.019,.014,.012),.83)
    lean=.047 if merging else 0.
    m.ball((.352,2.261,.968),(.228,.124,.207),shoulder,14,8)
    m.tube((.338,2.260,1.096),(.314-lean,2.304,1.212),.068,skin,10)
    ear=skin
    if merging:
        _driver_face(m,grid,ribbon,.311-lean)
        ear=m.mat((.083,.039,.031),.78)
    else:
        m.ball((.311,2.335,1.220),(.089,.106,.118),skin,16,10)
    for sign in (-1,1):
        m.ball((.311-lean+sign*.087,2.31,1.203),(.014,.022,.032),ear,9,6)
        elbow=(.338+.209*sign,2.487,.896)
        m.tube((.342+.163*sign,2.29,1.062),elbow,.059,shoulder,9)
        m.tube(elbow,(.382+.132*sign,2.681,1.014),.046,shoulder,9)
    hairline=[(1.158,.056,.069),(1.209,.086,.095),(1.241,.097,.119),
              (1.284,.100,.118),(1.319,.086,.096),(1.343,.052,.069),
              (1.348,.016,.029),(1.349,.001,.001)]
    if merging:
        # A jacket over the shirt collar, turned toward the shoulder belt.
        # Separate neck and rear hairline from the dark head restraint.
        weave=m.mat((.173,.196,.225),.84)
        collar=m.mat((.328,.312,.291),.80)
        edge_hair=m.mat((.049,.037,.030),.89)
        temple=m.mat((.068,.047,.034),.80)
        arc=np.linspace(.66*pi,1.95*pi,16)
        grid([[(.301+rx*cos(a),2.268+ry*sin(a),z+.012*cos(a)) for a in arc]
              for rx,ry,z in ((.204,.111,1.016),(.166,.117,1.071),(.105,.096,1.111),
                              (.097,.090,1.151),(.092,.083,1.154),(.079,.084,1.114))],
             lambda i,j:(shoulder,weave,shadow_fabric,collar,collar)[i])
        m.ball((.311-lean-.085,2.303,1.207),(.016,.024,.033),ear,10,6)
        m.ball((.311-lean-.084,2.288,1.211),(.009,.011,.021),temple,8,5)
    def hair_material(i,j):
        if i==0 or j<7 or j>16:
            return hair
        if i>=4 or j==9:
            return edge_hair
        return temple if j==10 and i>=2 else hair
    grid([[(.305-lean+rx*cos(a)-.128*(z-1.255),2.313+ry*sin(a)+.201*(z-1.255),
            z+.14*rx*cos(a)+max(0,1.265-z)*max(0,sin(a)))
           for a in np.linspace(0,2*pi,19)] for z,rx,ry in hairline],
         hair_material if merging else hair)
    m.box((0,2.907,.893),(1.40,.548,.167),rubber)
    if not merging:
        m.box((0,2.643,1.249),(.232,.039,.057),black)
    m.tube((0,2.632,1.274),(0,2.596,1.396),.011,black,6)
    m.box((0,2.646,1.013),(.204,.04,.129),black)
    if merging:
        # The mirror is cocked towards the driver. Its silvered face sits
        # inside a recessed dark rim, with the latch on the underside.
        mirror_face=m.mat((.128,.174,.178),.065,.84)
        def mirror_edge(scale,d):
            return [(x*scale,2.618+.109*x+d,1.249+z*scale+.018*x)
                    for x,z in ((-.119,.017),(-.112,.031),(-.103,.033),
                                (.101,.033),(.114,.028),(.119,.017),(.113,-.024),
                                (.104,-.033),(-.104,-.033),(-.115,-.026),(-.119,.017))]
        grid([mirror_edge(k,d) for k,d in ((.91,.031),(1,.005),(.98,-.004),(.88,-.004),(.86,-.002))],
             lambda i,j:(black,fascia,rubber,black)[i])
        # The exterior sees the convex ABS back, not the silvered glass.
        # Roll the existing rear rim towards the socket at the mount.
        rear=np.array(mirror_edge(.91,.031))
        hub=np.array((0.,2.649,1.249))
        grid([hub+(rear-hub)*k+(0,d,0) for k,d in
              ((1.,0.),(.93,.006),(.73,.010),(.42,.013),(.14,.014))],
             lambda i,j:rubber if i==0 else black)
        cap=hub+(rear-hub)*.14+(0,.014,0)
        for a,b in zip(cap,cap[1:]):
            m.tri(hub+(0,.014,0),a,b,black)
        inner=mirror_edge(.86,-.002)
        for a,b in zip(inner,inner[1:]):
            m.tri((0,2.616,1.249),a,b,mirror_face)
        m.box((.012,2.614,1.212),(.039,.019,.011),rubber)
        # Sensor shroud and small recorder hanging from the upper front
        # windshield. The mounting tongue follows the glass rake.
        m.tube((-.128,2.662,1.377),(-.128,2.688,1.304),.008,rubber,7)
        m.box((-.128,2.684,1.289),(.086,.033,.041),rubber)
        m.tube((-.128,2.695,1.286),(-.128,2.722,1.286),.021,black,10)
        # Right-hand-drive steering wheel tilted back toward the driver's chest.
        # The rim reaches the shirt cuffs at roughly ten and two o'clock.
        def wheel(a):
            return (.382+.167*sin(a),2.653+.057*cos(a),.928+.157*cos(a))
        line([wheel(a) for a in np.linspace(0,2*pi,29)],.016,piping,6)
        m.ball((.382,2.653,.928),(.087,.042,.057),black,10,5)
        for sign in (-1,1):
            m.tube((.382,2.653,.928),wheel(1.46*sign),.021,fascia,6)
            x,y,z=wheel(sign*.914)
            m.ball((x,y-.009,z),(.034,.037,.046),skin,10,5)
            m.tube((x,y-.022,z-.011),(x-.031*sign,y-.016,z+.018),.014,skin,7)
            for j in range(4):
                p=wheel(sign*(.734+j*.111))
                m.tube((p[0],p[1]-.009,p[2]+.016),
                       (p[0],p[1]+.019,p[2]+.007),.009,skin,5)
        m.ball((.229-lean,2.336,1.228),(.009,.024,.029),hair,8,4)

    m.box((0, 2.354, .177), (1.300, 4.046, .095), seam)
    # An undertray closes the shell for the grazing reflection from the asphalt.
    if merging:
        # Trim the pan at the inboard wall. The previous full-width floor
        # intersected the rotating tyre and showed through the lower spokes.
        ribbon([(end(u,.140),end(u,.140,True)) for u in widths if abs(u)<=.75],seam)
        for s in (-1,1):
            for i in (0,2,4):
                ys=np.linspace(*openings(.140)[i:i+2],7)
                if i==2:
                    ribbon([((s*.58575,y,.14),(s*.781,y,.14)) for y in ys],seam)
                    continue
                if i==4:
                    ys=ys[::-1]
                edge=[end(s*u,.14,i==4) for u in half if u>=.75]
                edge.extend((s*.781,y,.14) for y in ys[1:])
                for a,b in zip(edge,edge[1:]):
                    m.tri((s*.58575,ys[-1],.14),a,b,seam)
    else:
        ribbon([(end(u,.140),end(u,.140,True)) for u in widths],seam)
    if merging:
        # Wheel materials have their own surface class. The dark lower bumper
        # and tailpipe treatment must not cut across a rotating machined face.
        # Only the exposed rubber carries a film. The grooves remain matte
        # while each land can return a soft reflection of the wet asphalt.
        sidewall=m.mat((.016,.017,.019),.412,kind=1)
        tread=m.mat((.014,.015,.017),.382,kind=1)
        shoulder_wet=m.mat((.020,.022,.024),.302,kind=1)
        channel=m.mat((.003,.0035,.004),.79,kind=1)
        painted=m.mat((.117,.128,.138),.335,.64,kind=1)
        turned=m.mat((.254,.269,.278),.238,.78,kind=1)
        inner=m.mat((.031,.035,.041),.426,.49,kind=1)
        swept=m.mat((.099,.095,.090),.359,.73,kind=1)
        hat=m.mat((.047,.044,.041),.492,.40,kind=1)

    def rolling_wheel(s,axle):
        def point(dx,r,a):
            return (s*(.794+dx),axle+r*cos(a),.336+r*sin(a))

        def lathe(path,count,phases=None):
            # Analytic angular tangent keeps a continuous normal across 0/2pi.
            # Each profile station gives the material for the segment after it.
            def circle(phase):
                return [(cos(t),sin(t)) for t in (np.arange(count)+phase)*(2*pi/count)]
            rings={p:circle(p) for p in set(phases or [0])}
            vertices=[]
            for i,(dx,r,mat) in enumerate(path):
                x0,r0,_=path[max(i-1,0)]
                x1,r1,_=path[min(i+1,len(path)-1)]
                a,b=r0-r1,x1-x0
                inv=1/sqrt(a*a+b*b)
                angles=rings[phases[i] if phases else 0]
                vertices.append([((s*(.794+dx),axle+r*c,.336+r*v),
                                  (s*a*inv,b*c*inv,b*v*inv)) for c,v in angles])
            for i,(lo,hi) in enumerate(zip(vertices,vertices[1:])):
                if phases and i in (3,4,13,14):
                    # A cut crosses both shoulder lands, sloping out of the
                    # water channel. Its two walls meet below the contact face.
                    def edge(k,fraction,depth):
                        dx,r,_=path[k]
                        angle=(j+phases[k]+fraction)*2*pi/count
                        return point(dx,r-depth,angle)
                    for j in range(count):
                        a,b=lo[j],hi[j]
                        c,d=edge(i,.11,0),edge(i+1,.11,0)
                        p,q=edge(i,.055,.005),edge(i+1,.055,.005)
                        m.quad(a[0],p,q,b[0],channel)
                        m.quad(p,c,d,q,channel)
                        m.quad(c,lo[(j+1)%count][0],hi[(j+1)%count][0],d,tread,
                               (a[1],lo[(j+1)%count][1],hi[(j+1)%count][1],b[1]))
                    continue
                for j in range(count):
                    points,ns=zip(lo[j-1],lo[j],hi[j],hi[j-1])
                    m.quad(*points,path[i][2],ns)

        # Curved shoulders transition to a 236 mm section with three water
        # channels. A two-millimetre allowance at the loaded crown keeps
        # a finite footprint on the road throughout the rotation.
        profile=[(-.109,.220,sidewall),(-.119,.275,sidewall),
                 (-.105,.314,shoulder_wet),(-.084,.333,tread),(-.065,.337,tread)]
        for dx in (-.045,0.,.045):
            profile.extend(((dx-.0045,.338,channel),(dx,.330,channel),
                            (dx+.0045,.338,tread)))
        profile.extend(((.067,.337,tread),(.092,.333,shoulder_wet),
                        (.110,.319,shoulder_wet),(.119,.297,sidewall),
                        (.122,.273,sidewall),(.117,.246,sidewall),
                        (.112,.220,channel),(-.109,.220,channel)))
        phases=[.43,.43,.43,.43,.18,0.,.125,.25,.25,.375,.5,.5,.625,
                .75,.92,1.18,1.18,1.18,1.18,1.18,1.18,.43]
        lathe(profile,44,phases)

        # Rolled rim, drop centre and friction track sit at different depths.
        lathe([(-.103,.217,inner),(.097,.211,painted),(.104,.226,painted),
               (.112,.231,turned),(.117,.227,turned),(.116,.217,painted),
               (.102,.211,inner)],32)
        lathe([(.036,.171,hat),(.058,.171,swept),(.059,.107,hat),
               (.073,.089,inner),(.073,.041,inner)],20)
        m.tube(point(.04,0,0),point(.116,0,0),.056,painted,12)
        m.tube(point(.116,0,0),point(.119,0,0),.026,inner,8)
        for j in range(5):
            a0=2*pi*j/5
            m.tube(point(.115,.039,a0),point(.119,.039,a0),.008,inner,6)
            # Paired, dished spokes. The triangular bevels catch moving glints
            # while the darker return faces occlude the brake disc beneath.
            for sign in (-1,1):
                previous=None
                for r,dx,spread,half in ((.048,.112,.195,.192),
                                         (.102,.119,.165,.123),
                                         (.217,.109,.223,.061)):
                    a=a0+sign*spread
                    row=[point(dx+d,r,a+half*w) for d,w in
                         ((-.026,-.82),(-.006,-1.),(.000,-.64),
                          (.002,.53),(-.005,1.),(-.026,.82))]
                    if previous is not None:
                        for k,mat in enumerate((inner,painted,turned,painted,inner)):
                            m.quad(previous[k],previous[k+1],row[k+1],row[k],mat)
                    previous=row

    for axle in axles:
        m.tube((-.805,axle,.332),(.805,axle,.332),.045,steel,8)
        for s in (-1, 1):
            if merging:
                # The chassis pitches under braking. Tyre, rim and disc share
                # a road-referenced axle, independent of the sprung body pose.
                start=len(m.points)
                rolling_wheel(s,axle)
                m.spin(start,axle,.336)
                continue
            # Sidewall/bead section, carved circumferential water grooves.
            profile = [(-.113,.217),(-.121,.276),(-.111,.312),(-.087,.334)]
            for v in (-.055, -.016, .024, .062):
                profile.extend([(v-.004,.336),(v,.329),(v+.004,.336)])
            profile.extend([(.082,.335),(.099,.329),(.115,.313),(.121,.278),
                            (.119,.252),(.114,.227),(.108,.220),(-.113,.217)])
            def spoke(dx,r,a):
                return (s*(.794+dx),axle+r*cos(a),.336+r*sin(a))
            angles = np.linspace(0,2*pi,29)
            grid([[spoke(dx,r,a) for a in angles] for dx,r in profile],rubber)
            start=len(m.points)
            grid([[spoke(dx,r,a) for a in angles] for dx,r in
                  ((-.089,.220),(.111,.220),(.111,.231),(.118,.231),(.118,.213))], alloy)
            m.tube(spoke(.045,0,0), spoke(.060,0,0), .180, steel, 18)
            m.tube(spoke(.05,0,0), spoke(.12,0,0), .053, alloy, 14)
            for j in range(5):
                a0 = 2*pi*j/5
                for sign in (-1,1):
                    a = a0+sign*.182
                    m.quad(spoke(.116,.052,a0-.20),spoke(.116,.052,a0+.20),
                           spoke(.109,.216,a+.048),spoke(.109,.216,a-.048),alloy)
                m.tube(spoke(.118,.036,a0),spoke(.125,.036,a0),.008,black,6)

            m.spin(start,axle,.336)

    # Recessed registration plate with stamped strokes and two overhead lamps.
    def plate(x,y,z):
        if merging:
            # Tip the entire assembly, including the embossing, into the recess.
            y+=.082*(z-.629)+.010
        return x,y,z
    if merging:
        # Join the die-formed opening directly to the perimeter of the loft.
        # The folded lower sill catches the headlamps and stops the plate
        # being mirrored into a broad flat surface beneath its own edge.
        sides=[u for u in widths if abs(u)<=.282]
        bands=[z for z in heights if .526<=z<=.732]
        border=([(u,.526) for u in sides]+[(.282,z) for z in bands[1:]]+
                [(u,.732) for u in sides[-2::-1]]+[(-.282,z) for z in bands[-2::-1]])
        def pressing(u,z,width,bottom,top,depth):
            t,v=u/.282,(z-.629)/.103
            corner=abs(t*v)**5
            x=width*t*(1-.062*corner+.039*v)
            h=.5*(bottom+top+(top-bottom)*v*(1-.076*corner))
            surface=end(u,z)[1]
            # The lower reveal is deeper than the overhanging brow. The
            # back wall has the same rake as the carrier on its rubber feet.
            back=.132+.082*(h-.629)
            return x,surface+depth*(back-surface),h
        mouth=[[end(u,z) for u,z in border]]
        for station in ((.248,.527,.730,.038),(.237,.529,.728,.125),
                        (.226,.531,.726,.367),(.214,.532,.724,.658),
                        (.204,.534,.722,.883),(.198,.535,.721,.982),
                        (.193,.536,.720,1.)):
            mouth.append([pressing(u,z,*station) for u,z in border])
        grid(mouth,lambda i,j: (coat,coat,coat,coat,fascia,graphite,recess_black)[i])
        for a,b in zip(mouth[-1],mouth[-1][1:]):
            m.tri(a,b,(0,.132,.629),recess_black)
        # Two mounted bosses and the lower bump stops stand on the pressing.
        for x in (-.110,.110):
            for z,r in ((.687,.020),(.563,.014)):
                m.tube(plate(x,.125,z),plate(x,.088,z),r,graphite,10)
        # The carrier has a dark rubber seat and a rolled stainless outer edge.
        # Each profile follows the four rounded corners of the 330 x 165 mm plate.
        def outline(w,h,r,y):
            ring=[]
            for j,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(6):
                    a=(j+k/5)*pi*.5
                    ring.append(plate((w-r)*sx+r*cos(a),y,.629+(h-r)*sz+r*sin(a)))
            return ring+[ring[0]]
        edge=outline(.183,.089,.018,.116)
        for w,h,r,y,mat in (
                (.182,.089,.017,.100,graphite),(.179,.088,.016,.092,rubber),
                (.176,.087,.014,.087,black),(.173,.086,.012,.079,belt_trim),
                (.171,.085,.011,.076,chrome),(.169,.084,.010,.075,machined),
                (.166,.082,.009,.075,alloy),(.165,.081,.008,.080,rubber),
                (.163,.080,.007,.079,pearl),(.160,.077,.006,.076,pearl),
                (.158,.075,.005,.076,pearl),(.156,.073,.004,.079,pearl)):
            new=outline(w,h,r,y)
            ribbon(list(zip(edge,new)),mat)
            edge=new
        for a,b in zip(edge,edge[1:]):
            m.tri(a,b,plate(0,.079,.629),pearl)
        # Registration seal, recessed bolt and sprung retaining tabs.
        for x in (-.110,.110):
            def stud(top,base,r,mat,n):
                m.tube(plate(x,top,.687),plate(x,base,.687),r,mat,n)
            stud(.077,.080,.014 if x<0 else .008,steel,14)
            if x<0:
                stud(.068,.077,.0134,machined,16)
                stud(.067,.068,.011,alloy,16)
                stud(.066,.067,.007,belt_trim,10)
            else:
                stud(.072,.077,.0055,machined,6)
                stud(.071,.072,.0028,rubber,6)
            m.box(plate(x,.075,.547),(.026,.009,.009),belt_trim)
        # Moulded boot pull above the recessed plate. The centre arches
        # forward of the lamps, then folds back to meet the bevelled edge.
        def pull(x,y,z):
            a=abs(x)/.249
            taper=1-.90*a**7
            return x,.055+.013*a*a+(y-.055)*taper,.730+(z-.730)*taper+.003*a*a
        pull_x=(-.249,-.241,-.227,-.204,-.168,-.098,0,.098,.168,.204,.227,.241,.249)
        grid([[pull(x,y,z) for x in pull_x]
              for y,z in ((.119,.718),(.071,.717),(.047,.716),(.036,.719),
                          (.033,.724),(.033,.728),(.035,.730),(.039,.733),
                          (.047,.736),(.063,.737))],
             lambda i,j:(recess_black,rubber,fascia,smoked,belt_trim,nickel,
                         machined,coat,coat)[i])
        for x in (-.117,.117):
            # Each lens points down and back into the recess. The lip shields
            # it from direct view, leaving a narrow return at the lower edge.
            grid([[(x+dx,y+.0016*(dx/.024)**2,z+.002*(dx/.024)**4)
                   for dx in (-.024,-.021,-.016,0,.016,.021,.024)]
                  for y,z in ((.049,.719),(.053,.713),(.059,.712),
                              (.074,.713),(.079,.717),(.079,.720))],
                 lambda i,j:white if i in (1,2) and 0<j<5 else smoked)
    else:
        m.box((0,.106,.629),(.37,.020,.179),black)
        m.box((0,.091,.629),(.337,.018,.169),machined)
        m.box((0,.081,.629),(.33,.004,.165),pearl)
        for x in (-.161,.161):
            m.box((x,.078,.629),(.002,.002,.157),machined)
        for z in (.551,.707):
            m.box((0,.078,z),(.324,.002,.002),machined)
        for x in (-.117,.117):
            # Rear registration seal on the left-hand fastener.
            if x<0:
                m.tube((x,.069,.687),(x,.079,.687),.0136,machined,12)
                m.tube((x,.068,.687),(x,.070,.687),.010,alloy,12)
            m.tube((x,.067,.687),(x,.081,.687),.0057,steel,6)
            m.box((x,.060,.716),(.055,.023,.010),black)
            m.box((x,.061,.710),(.041,.015,.004),white)
    ink=m.mat((.002,.013,.009),.83)
    # Rounded embossed strokes use their own outlines. Straight seven-segment
    # numerals look like a lit dashboard display on a reflective plate.
    glyphs={
        '9':[(.40,.09),(.21,-.06),(-.21,-.06),(-.42,.14),(-.42,.72),(-.22,.92),
             (.21,.92),(.42,.72),(.42,-.66),(.22,-.91),(-.22,-.91),(-.41,-.72)],
        '8':[(.22,0),(.42,.21),(.42,.72),(.21,.92),(-.21,.92),(-.42,.72),
             (-.42,.21),(-.22,0),(.22,0),(.44,-.2),(.44,-.70),(.21,-.92),
             (-.21,-.92),(-.44,-.70),(-.44,-.20),(-.22,0)],
        '7':[(-.42,.61),(-.42,.92),(.44,.92),(.44,.62),(-.17,-.43),(-.17,-1)],
        '5':[(.49,.92),(-.39,.92),(-.41,.08),(-.16,.19),(.23,.19),(.44,-.02),
             (.44,-.67),(.22,-.92),(-.22,-.92),(-.42,-.72)],
        '0':[(-.21,.92),(-.43,.69),(-.43,-.69),(-.21,-.92),(.21,-.92),
             (.43,-.69),(.43,.69),(.21,.92),(-.21,.92)],
        '3':[(-.42,.73),(-.21,.92),(.21,.92),(.42,.72),(.42,.22),(.17,.02),
             (-.14,.02),(.17,.02),(.42,-.2),(.42,-.72),(.21,-.92),(-.21,-.92),(-.42,-.73)]
    }
    def stamp(x,z,digit,k):
        line([plate(x+a*k,.077,z+b*k) for a,b in glyphs[digit]],.122*k,ink,5)
    for x,digit in zip((-.081,-.028,.067,.120),'9875'):
        stamp(x,.604,digit,.036)
    m.box(plate(.0195,.077,.604),(.021,.003,.006),ink)
    for x,digit in zip((.019,.042,.065),'300'):
        stamp(x,.681,digit,.013)

    # Embossed regional marks and a smaller class character.
    def glyph_line(coords):
        line([plate(x,.077,z) for x,z in coords],.002,ink,5)
    for x,z in ((-.036,.688),(-.044,.673),(-.028,.673)):
        glyph_line([(x-.006,z-.005),(x-.006,z+.005),(x+.006,z+.005),
                    (x+.006,z-.005),(x-.006,z-.005)])
    for x in (-.012,-.003,.005):
        glyph_line([(x,.694),(x,.674),(x-.003,.667)])
    glyph_line([(-.127,.625),(-.135,.607),(-.138,.593)])
    glyph_line([(-.139,.618),(-.119,.620)])
    glyph_line([(-.119,.608),(-.122,.593),(-.127,.590),(-.131,.592),(-.129,.598),
                (-.123,.599),(-.113,.592)])

    if merging:
        # Sample the actual two triangles of each shell quad. On the steep
        # return below the deck, evaluating the continuous profile instead
        # can put a narrow flange several millimetres under its own panel.
        def on_panel(u,z,lift):
            i=heights.searchsorted(z)-1
            j=np.searchsorted(widths,u)-1
            a=(u-widths[j])/(widths[j+1]-widths[j])
            b=(z-heights[i])/(heights[i+1]-heights[i])
            p=deck[i,j]*(1-max(a,b))+deck[i+1,j+1]*min(a,b)
            corner=deck[i,j+1] if a>=b else deck[i+1,j]
            return p+corner*abs(a-b)-(0,lift,0)

        def folded_edge(side,path):
            # Two rolled painted edges meet a recessed gasket. The inner
            # fold belongs to the moving lid and stands slightly prouder.
            profile=((-1,-.0004),(-.64,.0054),(-.43,.0058),(-.30,.0013),
                     (.30,.0013),(.43,.0041),(.64,.0043),(1,-.0004))
            grid([[on_panel(side*(u+du*t),z+dz*t,lift) for u,z,du,dz in path]
                  for t,lift in profile],
                 lambda i,j:(coat,coat,fascia,seam,black,coat,coat)[i])

        # One flush tow-eye access panel. Its rounded, slightly raked
        # shut line follows the stamped bumper through the shoulder crease.
        def hatch(size,lift):
            points=[]
            for j,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(5):
                    a=(j+k/4)*pi*.5
                    v=size*(.023*sz+.011*sin(a))
                    u=size*(.035*sx+.012*cos(a))+.22*v
                    points.append(on_panel(.607+u,.451+v,lift))
            return points+[points[0]]
        grid([hatch(size,lift) for size,lift in
              ((1.1,-.0003),(1.04,.0018),(1.,.0014),(.941,.0007),
               (.907,.0024),(.853,.0027),(.793,-.0004))],
             lambda i,j:(coat,graphite,seam,black,coat,coat)[i])

    # Rear boot seam, diffuser, LED guide and individually baffled diodes.
    for s in (-1,1):
        def strip(stations, mat, projection, front=False):
            ribbon([(end(s*u,lo,front,projection),end(s*u,hi,front,projection))
                    for u,lo,hi in stations],mat)
        strip([(u,.519,.524) for u in half],seam,.003)
        strip([(u,.909,.913) for u in half if u<.93],fascia,.003)
        # Body-coloured lip with tapered tips and an undercut. The crease is
        # defined by its surfaces so glints can run across the boot in motion.
        edge=[u for u in half if u<.664]+[.644,.664]
        def flange(u,dz,lift):
            taper=max(.025,1-(u/.664)**6)
            x,y,_=end(u,.91)
            return (s*x,y-lift*taper,.91+dz*taper)
        grid([[flange(u,dz,depth) for u in edge] for dz,depth in
              ((.001,.000),(.006,.017),(.019,.023),(.027,.018),
               (.029,.006),(.028,-.016),(.022,-.065),(.012,-.102))],coat)
        line([flange(u,.003,.008) for u in edge],.0019,rubber,4)
        # Small catches of satin finish on the underside of the boot latch.
        strip([(u,.727,.733) for u in half if (.205 if merging else .115)<=u<=.54],machined,.007)
        # Sample every change in deck slope so the seam does not vanish
        # behind the lip. The two ends meet the parting line in the lens.
        lower=((0,.556),(.282 if merging else .205,.556),
               (.322 if merging else .282,.556),(.365,.556),(.47,.557),
               (.518,.562),(.557,.573),(.586,.596),(.601,.624),(.61,.646),
               (.624,.701),(.631,.717),(.638,.732),(.644,.755))
        upper=((.644,.857),(.65,.870),(.658,.890),(.665,.909),(.67,.922),
               (.686,.939),(.706,.950),(.742,.966),(.763,.986))
        if merging:
            folded_edge(s,[(u,z,.012*sin(a),-.007*cos(a)) for (u,z),a in
                           zip(lower[1:],(0,0,0,.046,.148,.418,.804,1.16,
                                          1.28,1.30,1.27,1.22,1.22))])
            folded_edge(s,[(u,z,.011,0) for u,z in upper])
        else:
            for path,r in ((lower,.0022),(upper,.0023)):
                line([end(s*u,z,False,.004) for u,z in path],r,seam)
        # Signature two-level wraparound light. Each lens follows the quarter panel.
        stations=[(.173,.821,.832),(.335,.792,.837),(.47,.781,.844),
                  (.535,.764,.85),(.62,.755,.858),(.672,.752,.86),(.75,.751,.862),
                  (.817,.76,.865),(.855,.773,.865),(.898,.796,.862),(.934,.818,.852),
                  (.961,.832,.846),(.981,.839,.841)]
        if merging:
            # Smoked red housings sit in a rubber seat. The tape-like upper
            # running lamp ends at the boot joint. An array of separate deeper
            # brake cups occupies the outboard section above the indicator.
            stations=[(.201,.809,.840),(.272,.801,.842),(.335,.792,.845),
                      (.425,.776,.850),(.487,.763,.854),(.542,.754,.858),
                      (.622,.746,.866),(.649,.745,.867),(.679,.743,.868),
                      (.751,.745,.872),(.812,.750,.873),(.851,.758,.873),
                      (.899,.775,.869),(.927,.794,.864),(.951,.810,.859),
                      (.973,.824,.851),(.986,.835,.844)]
            strip([(u,a-.008,b+.006) for u,a,b in stations],rubber,.010)
            grid([[end(s*u,a+(b-a)*t,False,d) for u,a,b in stations]
                  for t,d in ((-.015,.010),(.024,.021),(.061,.025),(.211,.026),
                              (.54,.022),(.801,.024),(.952,.025),(1.008,.014))],
                 lambda i,j:(smoked,lens,red_wall,lens,red_wall,lens,ruby)[i])
            def sill(u):
                a,b=next((a,b) for a,b in zip(stations,stations[1:])
                         if a[0]<=u<=b[0])
                q=(u-a[0])/(b[0]-a[0])
                return (a[1]+(b[1]-a[1])*q,a[2]+(b[2]-a[2])*q)
            # Machined surround, deep ruby return faces and clear reverse
            # reflector. Facets in two pitches break up the headlamp glint.
            strip([(u,a+.007,a+.010) for u,a,b in stations[2:-1]],nickel,.028)
            strip([(.282,.809,.819),(.365,.798,.814),(.434,.792,.810),
                   (.486,.788,.808)],black,.033)
            for u in np.linspace(.324,.475,13):
                z=.813-.079*(u-.324)
                strip([(u-.004,z-.006,z+.003),(u+.004,z-.007,z+.005)],
                      nickel,.035)
            # A narrow diffuser winds up from the inner casting. Slightly
            # offset mould ribs, a diamond cutoff and dim lower return image.
            spine=[(.241,.825,.06),(.289,.824,.42),(.359,.823,.91),
                   (.427,.823,1.),(.501,.826,1.),(.593,.836,.91),(.638,.844,.67)]
            grid([[end(s*u,z+h*w,False,d) for u,z,w in spine] for h,d in
                  ((.016,.026),(.011,.032),(.006,.036),(-.003,.037),
                   (-.009,.036),(-.015,.029))],
                 lambda i,j:(red_wall,red_return,red_core,ruby,lens)[i])
            for u in np.linspace(.352,.627,22):
                z=np.interp(u,[p[0] for p in spine],[p[1] for p in spine])
                strip([(u-.0017,z-.006,z+.002),(u+.0017,z-.002,z+.008)],
                      red_wall,.038)
            # Deep faceted wells behind the common cover. The backs turn
            # towards traffic as the outer wing curls away. The reflector
            # below a die catches more light than the hood above it.
            def cell(u,z,w,h,light):
                turn=max(0.,(u-.674)/.216)
                rake=.31-.21*turn
                def point(dx,dy,depth):
                    t=u+w*dx*(1-.093*dy)+h*rake*dy
                    return end(s*t,z+h*dy,False,depth)
                def rim(width,height,depth):
                    return [point(dx*width,dy*height,depth) for dx,dy in
                            ((-.64,-1),(.61,-1),(1,-.43),(1,.51),(.65,1),
                             (-.66,1),(-1,.49),(-1,-.48),(-.64,-1))]
                seat=rim(1,1,.026)
                lip=rim(.971,.956,.041)
                bowl=rim(.81,.836,.039)
                ribbon(list(zip(seat,lip)),red_wall)
                ribbon(list(zip(lip,bowl)),red_return)
                # Compression at the corner changes the aperture and the
                # apparent depth of each lens without moving the LED centre.
                def pupil(dx,dy):
                    return point(.54*dx,(.47-.086*turn)*dy,
                                 .032+.0028*turn*dx-.0015*dy)
                core=[pupil(dx,dy) for dx,dy in
                      ((-.51,-1),(.51,-1),(1,-.50),(1,.50),(.51,1),
                       (-.51,1),(-1,.50),(-1,-.50),(-.51,-1))]
                center=point(0,0,.037)
                for j,mat in enumerate((prism,prism,red_core,red_return,
                                        red_wall,red_return,red_core,prism)):
                    m.quad(bowl[j],bowl[j+1],core[j+1],core[j],mat)
                    m.tri(core[j],core[j+1],center,light)
                # Split return from the two lower mould facets. A narrow
                # dark valley separates the direct and reflected images.
                for d in (-1,1):
                    m.tri(point(d*.065,-.65,.039),point(d*.69,-.68,.039),
                          point(d*.36,-.81,.0395),red_return)
            for i,u in enumerate((.504,.534,.564,.594,.624)):
                cell(u,.793+i*.003,.0135-.0011*(i==4),.016+.0009*i,red_cell)
            for i,u in enumerate((.674,.710,.746,.782,.818,.854,.89)):
                cell(u,.841+.007*sin(i*.47),.0164,(.015,.016,.017,.017,.016,.014,.012)[i],stop_die)
            # The corner tip carries a directional side marker.
            strip([(.884,.854,.858),(.909,.833,.855),(.941,.828,.848),
                   (.968,.835,.843)],red_return,.033)
            for u in np.linspace(.908,.953,6):
                z=.831+(u-.908)*.10
                strip([(u-.002,z-.006,z+.013),(u+.002,z-.004,z+.009)],
                      red_core,.034)
            # Thin passive reflector and a lower row of shielded running-light
            # modules. Vary the radius to follow the quarter panel.
            for i,u in enumerate(np.linspace(.505,.891,14)):
                z,_=sill(u)
                h=.007+.004*sin(i*.42)
                strip([(u-.013,z+.013,z+.013+h*.33),
                       (u+.006,z+.012,z+.014+h),
                       (u+.012,z+.018,z+.017+h)],red_return,.033)
                if u>.653:
                    strip([(u-.008,z+.014,z+.017),(u+.007,z+.017,z+.022)],
                          prism,.035)
            strip([(.469,.779,.782),(.533,.768,.775),(.616,.760,.768),
                   (.635,.763,.766)],red_core,.032)
        else:
            strip([(u,a-.009,b+.008) for u,a,b in stations],black,.015)
            strip(stations,lens,.021)
            strip([(u,a+(b-a)*.35,b-.008) for u,a,b in stations[1:-2]],signal,.024)
            strip([(u,b-.024,b-.009) for u,a,b in stations[1:-2]],guide,.028)
            strip([(u,b-.019,b-.012) for u,a,b in stations[1:-2]],prism,.030)
            strip([(u,a+.005,a+.012) for u,a,b in stations[2:-2]],guide,.028)
            strip([(u,a-.005,a+.002) for u,a,b in stations[1:-2]],ruby,.028)
            for z,width,mat in ((.802,.005,steel),(.809,.005,black),(.818,.004,alloy)):
                strip([(u,z,z+width) for u in (.375,.425,.470,.498,.513)],mat,.035)
            for u in np.linspace(.552,.842,12):
                if abs(u-.648)>.015:
                    z=.802+.018*(u-.55)
                    strip([(t,z-.017,z+.017) for t in (u-.010,u+.010)],ruby,.032)
                    strip([(t,z-.011,z+.011) for t in (u-.007,u+.007)],led,.034)
            for u in np.linspace(.848,.904,7):
                z=.804+.32*(u-.848)
                strip([(t,z-.009,z+.011) for t in (u-.0028,u+.0028)],prism,.030)
        if merging:
            # Both clusters have the same optics. Only the left one signals.
            # Separate amber chamber between the two continuous red guides.
            def chamber(u,h,d):
                z=.801+.006*(u-.66)/.236+.014*max((u-.795)/.103,0)**2
                taper=1-.54*max(0,(u-.825)/.075)**2
                return end(s*u,z+h*taper,False,d)
            def band(us,h,d,mat):
                ribbon([(chamber(u,-h,d),chamber(u,h,d)) for u in us],mat)
            band(np.linspace(.655,.904,18),.021,.029,black)
            band(np.linspace(.660,.900,18),.016,.032,amber_pipe if s<0 else inactive)
            for u in np.linspace(.671,.889,11):
                band((u-.0088,u,u+.0088),.012,.035,amber if s<0 else inactive)
            arc_u=np.linspace(.657,.902,19)
            for sign in (-1,1):
                ribbon([(chamber(u,sign*.017,.043),chamber(u,sign*.022,.029))
                        for u in arc_u],machined)
            for u in (arc_u[0],arc_u[-1]):
                ribbon([(chamber(u,-h,d),chamber(u,h,d))
                        for h,d in ((.017,.043),(.021,.029))],steel)
            # Each half of the cluster has a single clear cover. The brake,
            # turn and running lamps all sit behind it, so a passing reflection
            # travels across the guide and the dark gaps between the dies.
            def cover(u,t,d):
                lo,hi=sill(u)
                # Follow the rolled ridge of the deck, then taper into the
                # fender. Keep the tip clear of the outboard marker.
                taper=max(0.,(u-.922)/.064)**2
                z=lo+(hi-lo)*t
                return end(s*u,z,False,d-.007*taper)
            for low,high in ((.201,.640),(.649,.986)):
                samples=[low]+[u for u,_,_ in stations if low<u<high]+[high]
                profile=((0,.014),(.024,.038),(.057,.045),(.22,.048),
                         (.54,.050),(.80,.048),(.94,.046),(.986,.039),(1,.016))
                grid([[cover(u,t,d) for u in samples] for t,d in profile],
                     lambda i,j: smoked if i in (0,7) else clear)
                for u in (low,high):
                    ribbon([(cover(u,t,.009),cover(u,t,d)) for t,d in profile],rubber)
            strip([(.640,.744,.868),(.649,.744,.868)],seam,.045)
        else:
            strip([(.640,.750,.865),(.649,.750,.865)],seam,.036)
            strip([(u,.787,.794) for u in (.470,.505,.54,.59,.62)],alloy,.031)
        # Flush proximity sensors interrupt the clearcoat at the bumper corners.
        for u in (.344,.821):
            if merging:
                # Recess the acoustic membrane inside its isolating ring.
                # Compress the footprint on the steep corner of the bumper.
                span=.84 if u>.7 else 1.03
                grid([[on_panel(s*(u+span*r*cos(a)),.470+r*sin(a),lift)
                       for a in np.linspace(0,2*pi,17)]
                      for r,lift in ((.013,-.0003),(.011,.0019),(.010,.002),
                                     (.009,.0008),(.0075,.0014),(.006,.0016))],
                     lambda i,j:(coat,fascia,rubber,seam,fascia)[i])
                disc=[on_panel(s*(u+span*.006*cos(a)),.470+.006*sin(a),.0016)
                      for a in np.linspace(0,2*pi,17)]
                for a,b in zip(disc,disc[1:]):
                    m.tri(on_panel(s*u,.470,.0018),a,b,fascia)
                continue
            px,py,pz=end(s*u,.470)
            a=(px,py+.003,pz)
            b=(px+s*u*.009,py-.009,pz)
            m.tube(a,b,.011,fascia,10)
            m.tube(b,(b[0],b[1]-.001,pz),.008,coat,10)
        if merging:
            # Passive corner reflectors share a rubber lip with the valance.
            profile=[(.604,.346,.001),(.625,.349,.008),(.788,.358,.011),
                     (.856,.365,.011),(.906,.373,.008),(.933,.381,.002)]
            for margin,d,mat in ((.009,.008,rubber),(.003,.012,lens),(0.,.015,ruby)):
                strip([(u,z-h-margin,z+h+margin) for u,z,h in profile],mat,d)
            for u in np.linspace(.638,.895,23):
                z=np.interp(u,[p[0] for p in profile],[p[1] for p in profile])
                strip([(u-.003,z-.006,z+.006),(u+.003,z-.006,z+.006)],signal,.016)
            # A continuous splash guard returns into the bumper. The ribs
            # shelter the hot shield instead of leaving it hanging in the air.
            def guard(row,dz,depth):
                return [(s*x,y+depth,z+dz) for x,y,z in row]
            shelf=((.391,.116,.254),(.462,.114,.255),(.524,.109,.281),
                   (.603,.119,.288),(.691,.144,.287),(.757,.177,.266),
                   (.795,.213,.259),(.835,.253,.268),(.859,.326,.279),
                   (.868,.388,.301))
            grid([guard(shelf,z,d) for z,d in (
                (.043,.044),(.022,-.012),(.010,-.019),(.003,-.012),
                (-.005,.007),(-.023,.059))],
                lambda i,j:(graphite,wet_plastic,diffuser,graphite,soot)[i])
            # Turn the outside of the guard back into the quarter panel. The
            # flange disappears into the wheel arch as it sweeps forward.
            grid([[(s*x,y+d,z) for x,y,z in row] for row,d in (
                (((.743,.181,.269),(.795,.213,.259),(.835,.253,.268),
                  (.859,.326,.279),(.868,.388,.301)),.001),
                (((.744,.171,.245),(.792,.213,.237),(.827,.263,.237),
                  (.855,.327,.249),(.869,.401,.269)),.004),
                (((.748,.173,.187),(.783,.219,.177),(.814,.257,.177),
                  (.839,.330,.198),(.859,.422,.224)),.002),
                (((.747,.179,.150),(.775,.220,.146),(.789,.258,.147),
                  (.821,.346,.161),(.837,.429,.194)),.015),
                (((.742,.212,.141),(.758,.252,.137),(.767,.292,.138),
                  (.787,.37,.144),(.804,.435,.177)),.036))],
                lambda i,j:(wet_plastic,graphite,recess_black,soot)[i])
            for sign in (-1,1):
                x=.602+sign*.133
                y=.105+.27*(x-.50)
                grid([[(s*(x+sign*d),y+t,z) for d,t in
                       ((-.013,.071),(0,.012),(.011,.004),(.034,.041),(.042,.086))]
                      for z in (.148,.164,.237,.269,.283)],
                     lambda i,j:(graphite,wet_plastic,carbon,graphite)[j])
            # Smudged rolled tips project only slightly past the layered
            # heat shield. The more exposed underside retains a small glint.
            circle=[(cos(t),sin(t)) for t in np.linspace(0,2*pi,25)]
            def surround(dx,dz,y):
                pts=[]
                for c,b in circle:
                    x=.602+dx*np.sign(c)*abs(c)**.57
                    z=.218+dz*np.sign(b)*abs(b)**.62+.009*c
                    pts.append((s*x,y+.27*(x-.50),z))
                return pts
            grid([surround(*profile) for profile in (
                (.163,.091,.165),(.146,.081,.101),(.125,.067,.081),
                (.117,.059,.083),(.112,.054,.095),(.109,.053,.117),
                (.107,.053,.196))],
                lambda i,j:(carbon,wet_plastic,graphite,hot_steel,heat_wrap,soot)[i])
            for x in (.476,.728):
                y=.081+.27*(x-.50)
                m.tube((s*x,y,.219),(s*x,y+.014,.219),.006,hot_steel,6)
            for center in (.551,.652):
                def tip(radius,d):
                    return [(s*(center+radius*c),.088+.269*(center+radius*c-.50)
                             +d-.30*radius*b,.216+radius*b-.084*d)
                            for c,b in circle]
                grid([tip(r,d) for r,d in ((.041,.153),(.044,.027),(.044,.006),
                     (.043,.002),(.041,.000),(.039,.002),(.038,.007),
                     (.037,.015),(.036,.067),(.031,.147))],
                     lambda i,j:(graphite,hot_steel,rolled,
                                 rolled if 13<=j<=19 else hot_steel,
                                 hot_steel,graphite,soot,soot,soot)[i])
            # Shallow ribs in the black liner turn away from the lamps.
            # Their narrow crests fade back into the tunnel at the outlets.
            liner=((.135,.029),(.171,.026),(.192,.010),(.196,.009),
                   (.200,.026),(.215,.025),(.232,.014),(.235,.013),
                   (.239,.028),(.274,.019))
            def rib_finish(i,j):
                if i in (2,6):
                    return rib_edge if j<3 else graphite if j==3 else recess_black
                if i in (1,5):
                    return graphite if j<2 else recess_black if j<4 else soot
                return soot
            grid([[(s*x,.181+.24*x*x+d*(1-2.1*x*x),z+.067*x*x)
                   for x in (0,.081,.161,.245,.331,.397,.469)] for z,d in liner],
                 rib_finish)
            # Folded vanes tuck into the sloping floor. Chord and height change
            # from the middle to the corners. The edge meets a narrow black lip.
            for x in (.106,.264,.407):
                y=.073+x*.125
                p=[(s*x,yy,z) for yy,z in ((y,.216),(y+.005,.183),
                     (y+.045,.143),(.231,.127),(.328,.132),(.280,.237),(y+.028,.264))]
                q=[(xx+s*.010,yy,z) for xx,yy,z in p]
                ribbon(list(zip(p+[p[0]],q+[q[0]])),graphite)
                for i in range(1,len(p)-1):
                    m.tri(p[0],p[i],p[i+1],carbon)
                    m.tri(q[0],q[i],q[i+1],carbon)
            grid([[(s*x,.109+.22*x*x+d,z+.052*x*x) for x in
                   (0,.08,.16,.249,.361,.414,.474)] for z,d in
                   ((.129,.108),(.134,.051),(.146,.028),(.158,.028),(.170,.093))],
                 lambda i,j:(graphite,recess_black,carbon,recess_black)[i])
            # A moulded undertray closes the gap behind the vanes. The
            # rolled bottom curls up at each heat shield and runs forwards
            # beneath the rear crossmember, clear of the tyre envelopes.
            def pan(x,y,z):
                return (s*x,y+.17*x*x,z+.033*(x/.455)**4)
            folded=((.156,.149),(.154,.130),(.168,.118),(.191,.101),
                    (.209,.096),(.269,.095),(.351,.105),(.482,.131),
                    (.631,.137),(.631,.190))
            grid([[pan(x,y,z) for x in (0,.11,.213,.282,.330,.381,.424,.455)]
                  for y,z in folded],
                 lambda i,j:(graphite,carbon,graphite,recess_black,soot,
                             soot,recess_black,recess_black,soot)[i])
            rim=[pan(.455,y,z) for y,z in folded]
            for p,q in zip(rim,rim[1:]+rim[:1]):
                m.tri(pan(.455,.32,.143),p,q,soot)
        else:
            strip([(u,.345+.045*(u-.69),.361+.063*(u-.69)) for u in half if .62<=u<=.934],signal,.011)
            # Chrome-trimmed trapezoidal exhausts in the valance.
            outline=[(.496,.264),(.701,.259),(.722,.245),(.696,.197),(.518,.194),(.496,.210)]
            edge=[(s*x,.092+.20*(x-.49),z) for x,z in outline]
            line(edge+[edge[0]],.0042,sooted)
            line([(x,y-.002,z+.003) for x,y,z in edge[:3]],.0018,steel)
            for a,b in zip(edge,edge[1:]+edge[:1]):
                m.tri(a,b,(s*.60,.124,.226),seam)
            for x in (.18,.37):
                m.box((s*x,.190,.188),(.012,.185,.05),rubber)
        strip([(u,.286,.294) for u in half if u<.54],smoked,.003)
        if merging:
            # The dark recess, lower intake and grille follow the nose loft.
            # Separate angled fins let the passing street lights rake across it.
            us=(0,.115,.205,.282,.365,.422,.463)
            grid([[end(s*u,z+u*u*rise,True,.011) for u in us]
                  for z,rise in ((.274,.113),(.369,.115),(.417,.017),
                                 (.45,.017),(.483,.016),(.507,.016),
                                 (.549,.02),(.570,.025),(.646,.112),
                                 (.711,.106))],intake)
            for z in (.303,.351,.404,.449,.496,.542,.590,.633,.674):
                row=us[2:] if .4<=z<.55 else us
                strip([(u,z+.076*u*u,z+.010+.076*u*u) for u in row],
                      belt_trim if z>.54 else diffuser,.016,True)
            strip([(u,.705+u*u*.106,.718+u*u*.106) for u in us],alloy,.021,True)
            ribbon([(end(s*(u-.011),z,True,.020),end(s*u,z,True,.020))
                    for u,z in ((.402,.30),(.462,.344),(.470,.448),(.477,.513),
                                (.484,.627),(.453,.726))],belt_trim)
            # A low outboard duct set below the lamp.
            duct=((.596,.318,.389),(.677,.300,.477),(.759,.3,.503),
                  (.82,.327,.524),(.866,.408,.493))
            strip(duct,carbon,.013,True)
            for z in (.368,.416,.459):
                strip([(u,z+.053*(u-.7),z+.009+.053*(u-.7))
                       for u in (.673,.755,.816)],smoked,.022,True)
            # Moulded lamp runs into the fender. Keep the continuous cool
            # position strip separate from the much brighter low-beam core.
            lamp=((.438,.704,.73),(.48,.645,.732),(.540,.625,.742),
                  (.62,.627,.748),(.719,.632,.757),(.815,.647,.765),
                  (.891,.686,.773),(.938,.725,.778),(.972,.764,.774))
            strip([(u,a-.005,b+.006) for u,a,b in lamp],rubber,.015,True)
            grid([[end(s*u,a+(b-a)*f,True,d) for u,a,b in lamp]
                  for f,d in ((0,.023),(.079,.029),(.149,.026),(.806,.020),
                              (.914,.026),(1,.017))],
                 lambda i,j:(smoked,steel,black,sooted,belt_trim)[i])
            strip([(u,b-min(.019,(b-a)*.52),b-.006) for u,a,b in lamp[1:-1]],
                  running,.033,True)
            strip([(.788,.734,.751),(.811,.717,.738),(.834,.697,.719),
                   (.858,.701,.71)],running,.036,True)
            strip([(.845,.714,.719),(.89,.715,.734),(.943,.741,.759)],
                  amber_pipe if s<0 else inactive,.031,True)

            def projector(center,radius,lit):
                # A chamfered barrel, dark pupil stop, ground edge and convex
                # luminous face. The inner high-beam module stays unlit.
                z=.694+.021*(center-.719)
                angles=np.linspace(0,2*pi,17 if lit else 13)
                def ring(r,d):
                    return [end(s*(center+radius*r*cos(a)/.939),
                                z+radius*r*min(sin(a),.79),True,d) for a in angles]
                last=ring(1.06,.019)
                for r,d,material in ((1.,.038,steel),(.90,.044,alloy),
                                     (.77,.038,black),(.666,.050,cutoff if lit else smoked)):
                    arc=ring(r,d)
                    ribbon(list(zip(last,arc)),material)
                    last=arc
                pole=end(s*center,z,True,.057)
                for a,b in zip(last,last[1:]):
                    m.tri(a,b,pole,low_beam if lit else unlit)
            projector(.719,.041,True)
            projector(.572,.035,False)
        else:
            # Headlight cluster and grille slats.
            strip([(u,.65,.767) for u in half if u<.5],black,.012,True)
            for z in (.434,.479,.524,.569,.614,.659,.704):
                strip([(u,z,z+.011) for u in half if u<.5],steel,.019,True)
            strip([(u,.652,.758) for u in half if .47<=u<=.934],black,.024,True)
            strip([(u,.695,.752) for u in half if .54<=u<=.898],white,.029,True)
    if merging:
        # Reflection in the door mirror reads the same bay number as the rear.
        # Flat ink at this distance saves the extra extrusion triangles.
        m.box((0,4.726,.462),(.349,.010,.176),black)
        m.box((0,4.733,.462),(.330,.004,.165),pearl)
        def print_front(path,width):
            for (u,z),(v,h) in zip(path,path[1:]):
                scale=width/sqrt((v-u)**2+(h-z)**2)
                dx,dz=(h-z)*scale,(u-v)*scale
                m.quad((u-dx,4.736,z-dz),(v-dx,4.736,h-dz),
                       (v+dx,4.736,h+dz),(u+dx,4.736,z+dz),ink)
        for x,digit in zip((.081,.028,-.067,-.120),'9875'):
            print_front([(x-.036*a,.437+.036*b) for a,b in glyphs[digit]],.0042)
        print_front([(-.030,.437),(-.009,.437)],.003)
        for x,digit in zip((-.019,-.042,-.065),'300'):
            print_front([(x-.013*a,.514+.013*b) for a,b in glyphs[digit]],.0016)
        for x,z in ((.036,.521),(.044,.506),(.028,.506)):
            print_front([(x-.006,z-.005),(x-.006,z+.005),(x+.006,z+.005),
                         (x+.006,z-.005),(x-.006,z-.005)],.0016)
        for x in (.012,.003,-.005):
            print_front([(x,.527),(x,.500)],.0016)
        print_front([(.127,.458),(.135,.440),(.138,.426)],.002)
        print_front([(.139,.451),(.119,.453)],.002)
        print_front([(.119,.441),(.122,.426),(.127,.423),(.131,.425),
                     (.129,.431),(.123,.432),(.113,.425)],.002)
        for x in (-.11,.11):
            m.box((x,4.736,.52),(.011,.002,.011),alloy)
        # Matching split-fin marque centered on the upper grille.
        def badge(w,h,d):
            return [end(w*cos(a),.661+h*sin(a),True,d) for a in np.linspace(0,2*pi,25)]
        inner=badge(.055,.029,.037)
        ribbon(list(zip(badge(.068,.037,.031),inner)),alloy)
        for a,b in zip(inner,inner[1:]):
            m.tri(a,b,end(0,.661,True,.037),black)
        for s in (-1,1):
            m.quad(*(end(s*u,z,True,.040) for u,z in
                     ((.004,.642),(.045,.673),(.020,.676),(.004,.658))),chrome)
    # Small dimensional marque, model and trim castings.
    if merging:
        # Smoked enamel inset into a die-cast oval. The three bevels reflect
        # different parts of the street as the car changes pitch.
        silver=m.mat((.524,.531,.542),.208,.62)
        def oval(x,z,y):
            # Rake the socket with the boot lid and let the polished ridge
            # run into the dark enamel with a convex return on both axes.
            return [(x*cos(a),y+.0025*sin(a)+.0016*cos(a)**2,.796+z*sin(a))
                    for a in np.linspace(0,2*pi,41)]
        hoops=[oval(x,z,y) for x,z,y in (
            (.071,.045,.052),(.070,.044,.042),(.067,.041,.039),
            (.065,.040,.037),(.064,.039,.032),(.062,.037,.028),
            (.060,.035,.026),(.057,.032,.026),(.054,.029,.029),
            (.053,.028,.033),(.038,.020,.031),(.018,.009,.029))]
        grid(hoops,lambda i,j:(coat,coat,seam,black,belt_trim,nickel,
                               silver,chrome,steel,black,black)[i])
        for a,b in zip(hoops[-1],hoops[-1][1:]):
            m.tri(a,b,(0,.028,.796),black)
        # Split, swept fins. Each half has a satin face and a polished chamfer.
        for s in (-1,1):
            tail=(s*.003,.025,.775)
            ridge=(s*.003,.019,.784)
            top=(s*.003,.025,.792)
            wing=(s*.042,.025,.808)
            tip=(s*.037,.019,.811)
            cap=(s*.017,.025,.811)
            m.quad(tail,wing,tip,ridge,belt_trim)
            m.quad(ridge,tip,cap,top,silver)
            m.tri(wing,cap,tip,chrome)
            m.tri(tail,top,ridge,chrome)
            line([tail,wing,cap,top],.0014,chrome,5)
        # Offset camera pod below the chrome. The lens looks down towards
        # the rear edge of the bumper, leaving the pull clear of the latch.
        cx=.037
        grid([[(cx+u*w,y+.005*u*u,z+.003*u*u) for u in (-1,-.78,-.43,0,.43,.78,1)]
              for w,y,z in ((.024,.045,.720),(.021,.036,.716),(.017,.039,.703),
                            (.016,.046,.700),(.021,.072,.717))],
             lambda i,j:(fascia,black,graphite,rubber)[i])
        m.tube((cx,.036,.709),(cx,.046,.714),.009,belt_trim,12)
        m.tube((cx,.034,.708),(cx,.037,.710),.007,black,12)
        m.tube((cx,.033,.707),(cx,.035,.709),.004,smoked,10)
    else:
        m.ball((0,.030,.796),(.057,.012,.034),black,16,7)
        mark=[(.053*cos(a),.016,.797+.031*sin(a)) for a in np.linspace(0,2*pi,21)]
        line(mark,.0035,machined,5)
        for s in (-1,1):
            line([(0,.010,.775),(s*.034,.014,.810),(s*.019,.013,.810),
                  (0,.010,.791)],.0041,chrome,6)
    casts={
        'N':[(0,0),(0,1),(1,0),(1,1)],
        'A':[(0,0),(.55,1),(1,0),(.78,.45),(.24,.45)],
        'V':[(0,1),(.45,0),(1,1)],
        'I':[(.5,0),(.5,1)],
        'X':[(0,1),(1,0),(.49,.5),(1,1),(0,0)],
        'S':[(1,1),(.1,1),(0,.9),(0,.57),(.1,.49),(.89,.49),(1,.42),(1,.1),(.89,0),(0,0)],
        'E':[(1,1),(0,1),(0,.5),(.88,.5),(0,.5),(0,0),(1,0)]
    }
    for start,name in ((-.516,'NAVIX'),(.439,'SE')):
        for i,letter in enumerate(name):
            if merging:
                for d,r,mat in ((.007,.004,black),(.011,.0033,silver)):
                    line([end((start+.034*i+.022*a+.004*b)/.94,
                              .675+.026*b,False,d) for a,b in casts[letter]],r,mat,6)
            else:
                line([end((start+.029*i+.020*a)/.94,.658+.021*b,False,.005)
                      for a,b in casts[letter]],.0026,machined,5)
    if not merging:
        m.ball((0,.041,.725),(.018,.012,.011),seam,10,5)

    # Lift the trailing lip towards the wheel arches, maintaining the same
    # edge positions for the exhaust surrounds, quarter panels and undertray.
    body=np.asarray(m.points,dtype=np.float64)
    x,y,z=body.transpose(2,0,1)
    side=np.clip((np.abs(x)-.72)/.10,0,1)
    if merging:
        # Smooth the lower corner without flattening the return faces. Carry
        # the stamped panel normals through the same non-uniform displacement.
        def smooth(t):
            return t*t*(3-2*t)
        def slope(t):
            return 6*t*(1-t)
        v=np.clip((.455-z)/.237,0,1)
        u=np.clip((.50-y)/.19,0,1)
        height=.046+.023*smooth(side)
        rise=height*smooth(v)*smooth(u)
        keys=np.array(list(m.normals))
        keys=keys[np.any(rise[keys]>0,axis=1)]
        normals=np.array([m.normals[i] for i in keys])
        dz=1-height[keys]*slope(v[keys])*smooth(u[keys])/.237
        dx=.23*np.sign(x[keys])*slope(side[keys])*smooth(v[keys])*smooth(u[keys])
        dy=-height[keys]*slope(u[keys])*smooth(v[keys])/.19
        normals[:,:,2]/=dz
        normals[:,:,0]-=normals[:,:,2]*dx
        normals[:,:,1]-=normals[:,:,2]*dy
        normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1e-12)
        m.normals.update(zip(keys,normals))
    else:
        rise=(.053+.060*side)*np.clip((.401-z)/.13,0,1)*np.clip((.50-y)/.19,0,1)
    body[:,:,2]+=rise
    m.points=body
