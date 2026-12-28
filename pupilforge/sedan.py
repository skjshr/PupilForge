"""Parametric Japanese sport sedan, in metres. +Y toward the front axle.

All details, including lamp light guides and registration strokes, are geometry.
The rear bumper is the longitudinal datum. The tyres sit on the XY plane.
"""
from math import cos, pi, sin, sqrt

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


def build(m, paint=(.032, .044, .059)):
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
    stop = m.mat((.09, .002, .002), .2, .14, (10.,.13,.032),kind=8)
    pearl = m.mat((.46, .51, .46), .46, .03, (.088, .1, .088))
    white = m.mat((.59, .65, .75), .15, .36, (.37, .40, .51))
    axles = (.85, 3.70)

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
        return (u*w, back+tail_wrap*bend+.046*recess-lift, z)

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
        def paint_end(i, j):
            level, u = levels[i], abs((widths[j]+widths[j+1])*.5)
            if .986 <= level < 1.397 and u < .855:
                return black if level < 1.018 or level >= 1.364 or u > .817 else glass
            if level < .269:
                return fascia if level != .213 else steel
            return coat
        grid([[end(u, z, front) for u in widths] for z in levels], paint_end)
        for z in (.986, 1.397):
            line([end(u, z, front, .001) for u in widths if abs(u)<=.855], .003, black)
        for side in (-1, 1):
            line([end(side*.855, z, front, .001) for z in levels if .986<=z<=1.397], .003, black)
    m.box((0, 2.144, 1.4505), (.079, .091, .003), coat)
    # Shark-fin aerial with a swept leading edge.
    for sign in (-1, 1):
        m.quad((sign*.026,1.628,1.401), (sign*.027,1.846,1.424),
               (sign*.006,1.663,1.495), (sign*.005,1.632,1.494), coat)
    m.quad((-.026,1.628,1.401),(.026,1.628,1.401),(.005,1.632,1.494),(-.005,1.632,1.494),coat)
    m.quad((-.027,1.846,1.424),(.027,1.846,1.424),(.006,1.663,1.495),(-.006,1.663,1.495),coat)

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
            return (s*(width+swell+relief), y, z)

        rows = sorted(set(levels[levels<=.732])|{.68,.706,.715,.718,.719})
        for start in (0,2,4):
            skin = []
            for z in rows:
                a,b = openings(z)[start:start+2]
                skin.append([side_point(y,z) for y in np.linspace(a,b,7)])
            grid(skin, lambda i,j: fascia if rows[i]<.213 else coat)
        for axle in axles:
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
        def finish(i,j):
            z = upper[i]
            if .986<=z<1.364 and j in range(1,11):
                return black if j in (1,5,10) or z<1.018 else glass
            return coat
        grid([[belt(z,t) for t in knots] for z in upper],finish)
        for z in (.986,1.364):
            line([belt(z,f,.003) for f in (.035,.39,.66,.976)],.006,chrome)
        for f in (.035,.976):
            line([belt(z,f,.003) for z in upper if .986<=z<=1.364],.006,chrome)
        for y0,y1,z0 in [(1.33,1.056,.69),(2.10,1.879,.238),(3.223,3.138,.238)]:
            line([side_point(y0+(y1-y0)*(z-z0)/(.982-z0),z,.003)
                  for z in np.linspace(z0,.982,10)],.0034,seam)
        for y in (1.384,2.246):
            m.ball(side_point(y,.855,.012),(.022,.091,.018),coat,12,5)
            m.tube(side_point(y-.063,.858,.032),side_point(y+.065,.858,.032),.005,alloy,6)
        m.tube((s*.850,3.04,1.003),(s*1.003,2.965,1.066),.029,black,8)
        m.ball((s*1.012,2.973,1.091),(.121,.084,.064),coat,14,7)
        m.ball((s*1.012,2.913,1.087),(.105,.034,.048),glass,12,6)

    m.box((0, 2.354, .177), (1.300, 4.046, .095), seam)
    # An undertray closes the shell for the grazing reflection from the asphalt.
    ribbon([(end(u,.140),end(u,.140,True)) for u in widths],seam)
    for axle in axles:
        m.tube((-.805,axle,.332),(.805,axle,.332),.045,steel,8)
        for s in (-1, 1):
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
    m.box((0,.106,.629),(.37,.020,.179),black)
    m.box((0,.091,.629),(.337,.018,.169),chrome)
    m.box((0,.081,.629),(.33,.004,.165),pearl)
    for x in (-.117,.117):
        m.tube((x,.075,.687),(x,.081,.687),.006,steel,8)
        m.box((x,.060,.716),(.055,.023,.010),black)
        m.box((x,.061,.710),(.041,.015,.004),white)
    ink=m.mat((.005,.028,.022),.41)
    def stamp(x,z,glyph,k):
        bars=[(0,1,1,.2),(.5,.5,.2,1),(.5,-.5,.2,1),(0,-1,1,.2),
              (-.5,-.5,.2,1),(-.5,.5,.2,1),(0,0,1,.2)]
        for idx in glyph:
            dx,dz,w,h=bars[int(idx)]
            m.box((x+dx*k,.077,z+dz*k),(w*k,.003,h*k),ink)
    for x,glyph in zip((-.081,-.028,.067,.120),('01256','0123456','012','02356')):
        stamp(x,.604,glyph,.036)
    stamp(.0195,.604,'6',.021)
    for x,glyph in zip((.012,.035,.058),('01236','012345','012345')):
        stamp(x,.681,glyph,.013)

    # Embossed regional marks and a smaller class character.
    def glyph_line(coords):
        line([(x,.077,z) for x,z in coords],.002,ink,5)
    for x,z in ((-.036,.688),(-.044,.673),(-.028,.673)):
        glyph_line([(x-.006,z-.005),(x-.006,z+.005),(x+.006,z+.005),
                    (x+.006,z-.005),(x-.006,z-.005)])
    for x in (-.012,-.003,.005):
        glyph_line([(x,.694),(x,.674),(x-.003,.667)])
    glyph_line([(-.127,.625),(-.135,.607),(-.138,.593)])
    glyph_line([(-.139,.618),(-.119,.620)])
    glyph_line([(-.119,.608),(-.122,.593),(-.127,.590),(-.131,.592),(-.129,.598),
                (-.123,.599),(-.113,.592)])

    # Rear boot seam, diffuser, LED guide and individually baffled diodes.
    for s in (-1,1):
        def strip(stations, mat, projection, front=False):
            ribbon([(end(s*u,lo,front,projection),end(s*u,hi,front,projection))
                    for u,lo,hi in stations],mat)
        strip([(u,.519,.524) for u in half],seam,.003)
        strip([(u,.909,.913) for u in half if u<.93],fascia,.003)
        line([end(s*u,z,False,.004) for u,z in
              ((0,.556),(.40,.556),(.50,.559),(.57,.578),(.601,.617),
               (.621,.704),(.634,.752),(.664,.882),(.68,.916),(.69,.937),(.71,.965))],
             .0028,seam)
        # Signature two-level wraparound light. Each lens follows the quarter panel.
        stations=[(.173,.821,.832),(.335,.792,.837),(.47,.781,.844),
                  (.535,.764,.85),(.62,.755,.858),(.672,.752,.86),(.75,.751,.862),
                  (.817,.76,.865),(.855,.773,.865),(.898,.796,.862),(.934,.818,.852),
                  (.961,.832,.846),(.981,.839,.841)]
        strip([(u,a-.009,b+.008) for u,a,b in stations],black,.015)
        strip(stations,lens,.021)
        strip([(u,a+(b-a)*.35,b-.008) for u,a,b in stations[1:-2]],signal,.024)
        strip([(u,b-.029,b-.006) for u,a,b in stations[1:-2]],guide,.028)
        strip([(u,b-.017,b-.009) for u,a,b in stations[1:-2]],led,.030)
        strip([(u,a+.005,a+.017) for u,a,b in stations[2:-2]],guide,.028)
        for u in np.linspace(.552,.842,12):
            if abs(u-.648)>.015:
                strip([(t,.794,.816) for t in (u-.007,u+.007)],led,.032)
        strip([(.640,.750,.865),(.649,.750,.865)],seam,.036)
        strip([(u,.787,.794) for u in (.470,.505,.54,.59,.62)],alloy,.031)
        # Flush proximity sensors interrupt the clearcoat at the bumper corners.
        for u in (.344,.821):
            px,py,pz=end(s*u,.470)
            a=(px,py+.003,pz)
            b=(px+s*u*.009,py-.009,pz)
            m.tube(a,b,.011,fascia,10)
            m.tube(b,(b[0],b[1]-.001,pz),.008,coat,10)
        strip([(u,.345+.045*(u-.69),.361+.063*(u-.69)) for u in half if .62<=u<=.934],signal,.011)
        # Chrome-trimmed trapezoidal exhausts in the valance.
        outline=[(.496,.264),(.701,.259),(.722,.245),(.696,.197),(.518,.194),(.496,.210)]
        edge=[(s*x,.092+.20*(x-.49),z) for x,z in outline]
        line(edge+[edge[0]],.008,chrome)
        for a,b in zip(edge,edge[1:]+edge[:1]):
            m.tri(a,b,(s*.60,.126,.228),seam)
        for x in (.08,.22,.36):
            m.box((s*x,.205,.185),(.013,.220,.080),fascia)
        # Headlight cluster and grille slats.
        strip([(u,.65,.767) for u in half if u<.5],black,.012,True)
        for z in (.434,.479,.524,.569,.614,.659,.704):
            strip([(u,z,z+.011) for u in half if u<.5],steel,.019,True)
        strip([(u,.652,.758) for u in half if .47<=u<=.934],black,.024,True)
        strip([(u,.695,.752) for u in half if .54<=u<=.898],white,.029,True)
    strip([(u,1.032,1.046) for u in widths if abs(u)<=.206],stop,.006)
    # Silver wing and recessed camera under its lower lip.
    m.ball((0,.030,.796),(.057,.012,.034),black,16,7)
    for s in (-1,1):
        line([(0,.015,.767),(s*.046,.017,.801),(s*.049,.017,.816),
              (s*.027,.015,.817),(0,.015,.797)],.0047,chrome,7)
    m.ball((0,.041,.725),(.018,.012,.011),seam,10,5)

    # Lift the trailing lip towards the wheel arches, maintaining the same
    # edge positions for the exhaust surrounds, quarter panels and undertray.
    body=np.asarray(m.points,dtype=np.float64)
    x,y,z=body.transpose(2,0,1)
    side=np.clip((np.abs(x)-.72)/.10,0,1)
    rise=(.053+.060*side)*np.clip((.401-z)/.13,0,1)*np.clip((.50-y)/.19,0,1)
    body[:,:,2]+=rise
    m.points=body
