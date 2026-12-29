"""Low parapets, steel crash rail and an oblique ramp in unbent road coordinates."""
from math import cos, sin, pi
from random import Random


def build(m):
    """Build both shoulders. Return lamp centres before the caller bends the road."""
    rng = Random(14087)
    steel = m.mat((.215,.242,.257),.341,.68)
    zinc = m.mat((.328,.357,.364),.259,.74)
    wet = m.mat((.222,.259,.269),.182,.61)
    panel = m.mat((.152,.164,.163),.336,.63)
    graphite = m.mat((.049,.055,.058),.452,.42)
    shadow = m.mat((.009,.012,.014),.842)
    seal = m.mat((.025,.028,.031),.734)
    patina = m.mat((.118,.070,.038),.52,.28)
    dry = [m.mat((v,v*.988,v*.927),.54,kind=6)
           for v in (.247,.266,.281,.294,.309,.331,.345)]
    foot = m.mat((.171,.167,.147),.59,kind=6)
    wash = m.mat((.186,.178,.162),.41,kind=6)
    plug = m.mat((.123,.124,.116),.69,kind=6)
    white = m.mat((.661,.647,.546),.48,emit=(.16,.158,.133))
    green = m.mat((.019,.126,.082),.57,emit=(.007,.047,.031))
    amber = m.mat((.62,.185,.021),.258,emit=(2.18,1.21,.085))
    clear = m.mat((.588,.588,.511),.248,emit=(.891,.934,.78))
    warm = m.mat((.69,.561,.32),.271,emit=(5.75,3.15,.965))

    # Join section vertices rather than overlapping boxes along the curve.
    # A close surface such as a gutter or rail bead stays on the same chord.
    def run(a,b,profile,mats):
        for (x,z),(xx,zz),mat in zip(profile,profile[1:],mats):
            m.quad((x,a,z),(xx,a,zz),(xx,b,zz),(x,b,z),mat)

    def slab(x,a,b,z,w,h,mat):
        m.box((x,.5*(a+b),z),(w,b-a,h),mat)

    def drainage(s,a,b,grate):
        # Recessed longitudinal channel, glistening arris and tapered kerb.
        run(a,b,[(s*x,z) for x,z in ((5.26,-.028),(5.26,.006),
              (5.282,.017),(5.414,.019),(5.434,.056),(5.447,.061))],
            (foot,wash,foot,steel,wet))
        if not grate:
            return
        y=a+.907
        slab(s*5.351,y,y+.739,.019,.147,.014,graphite)
        for x in (5.282,5.422):
            slab(s*x,y,y+.739,.029,.013,.012,panel)
        for i in range(10):
            v=y+.018+i*.071
            m.quad((s*5.288,v,.027),(s*5.412,v,.027),
                   (s*5.412,v+.043,.027),(s*5.288,v+.043,.027),shadow)
            m.quad((s*5.288,v+.044,.031),(s*5.412,v+.044,.031),
                   (s*5.412,v+.055,.032),(s*5.288,v+.055,.032),wet)

    def tie(y,z):
        # Recessed form tie with a chipped lip and a dark cement plug.
        x=-5.506-.050*(z-.343)
        outer,inner=[],[]
        for i in range(8):
            a=i*pi*.25
            v=.0235*cos(a)
            w=.0235*sin(a)
            outer.append((x+.005-.05*w,y+v,z+w))
            inner.append((x+.002-.039*w,y+.76*v,z+.76*w))
        for i in range(8):
            m.quad(outer[i-1],outer[i],inner[i],inner[i-1],dry[6] if i<4 else plug)
        for i in range(1,7):
            m.tri(inner[0],inner[i],inner[i+1],plug)

    def wall(a,b,expansion,close):
        finish=rng.choice(dry[1:6])
        gap=.043 if expansion else .006
        # Pale, nearly flush face. The darker base and ledges take the spray.
        profile=[(-5.429,-.03),(-5.429,.14),(-5.454,.202),
                 (-5.506,.343),(-5.536,.943),(-5.562,.966),
                 (-5.822,.966),(-5.844,.94),(-5.844,-.03)]
        mats=(foot,wash,dry[0],finish,dry[5],wash,foot,foot)
        run(a+gap,b-.006,profile,mats)
        # Short returns frame a sealed joint. The black backing is well behind
        # the face so the chamfer still picks up grazing light in motion.
        for v,d in ((a+gap,-.003),(b-.006,.003)):
            for (x,z),(xx,zz),mat in zip(profile[:6],profile[1:6],mats):
                m.quad((x,v,z),(xx,v,zz),(xx-.012,v+d,zz-.007),
                       (x-.012,v+d,z-.007),mat)
        slab(-5.651,a-.010,a+gap+.004,.459,.169,.997,seal)
        run(a,b,[(-5.451,.197),(-5.405,.201),(-5.404,.227),
                 (-5.417,.244),(-5.468,.247)],(seal,steel,zinc,wet))
        m.tube((-5.445,a,.309),(-5.445,b,.309),.024,graphite,6)
        m.tube((-5.415,a,.285),(-5.415,b,.285),.014,panel,6)
        if close:
            for y in (a+.46,b-.46):
                tie(y,.489)
                tie(y,.802)
            slab(-5.468,a+1.237,a+1.293,.272,.114,.148,steel)
            slab(-5.403,a+1.232,a+1.296,.284,.012,.109,zinc)
            if rng.random()<.47:
                # Damp copper-brown bleed directly under the coping joint.
                y=a+rng.uniform(.12,.23)
                for j in range(rng.randrange(2,6)):
                    z=rng.uniform(.474,.884)
                    x=-5.506-.05*(z-.343)+.003
                    m.tri((-5.534,y,.943),(-5.534,y+rng.uniform(.01,.031),.943),
                          (x,y+.011,z),wash if j else plug)
                    y+=rng.uniform(.028,.065)
        if expansion:
            slab(-5.505,a-.081,a+.116,.648,.024,.625,graphite)
            slab(-5.49,a-.068,a+.090,.648,.012,.615,panel)
            slab(-5.631,a-.091,a+.119,.971,.298,.016,steel)
            slab(-5.434,a-.119,a+.137,.263,.086,.154,graphite)
            for z in (.401,.866):
                for y in (a-.043,a+.067):
                    m.tube((-5.483,y,z),(-5.473,y,z),.013,zinc,6)

    def guard(a,b,expansion,close):
        # A low upstand leaves a view of the city behind the stanchions.
        run(a,b,[(5.431,-.026),(5.431,.133),(5.465,.249),
                 (5.492,.268),(5.931,.268),(5.955,.24),(5.955,-.026)],
            (foot,wash,dry[3],foot,dry[0],foot))
        y=a+.318
        slab(5.704,y-.156,y+.156,.283,.251,.034,graphite)
        slab(5.704,y-.139,y+.139,.305,.228,.017,steel)
        # Rolled H posts with a doubler behind each pressed rail.
        for x in (5.634,5.774):
            m.box((x,y,.665),(.025,.175,.712),steel)
        m.box((5.704,y,.665),(.139,.023,.702),panel)
        m.box((5.702,y,1.019),(.175,.188,.026),zinc)
        if close:
            for v in (y-.095,y+.095):
                m.tube((5.655,v,.311),(5.655,v,.343),.022,steel,6)
        # W-beam with curled returns. Each angled face has its own finish,
        # with distinct wet highlights on the two upward-facing lips.
        profile=[(5.602,.601),(5.591,.631),(5.491,.666),(5.463,.695),
                 (5.465,.723),(5.533,.787),(5.539,.811),(5.457,.880),
                 (5.455,.905),(5.479,.926),(5.591,.96),(5.61,.989)]
        colour=rng.choice((panel,steel,steel,steel))
        mats=(graphite,panel,colour,steel,wet,panel,colour,zinc,wet,steel,graphite)
        run(a,b,profile,mats)
        run(a,b,[(5.63,.398),(5.498,.398),(5.478,.418),(5.478,.49),
                 (5.496,.504),(5.63,.504)],(graphite,steel,panel,zinc,wet))
        run(a,b,[(5.707,1.006),(5.592,1.006),(5.566,1.028),(5.566,1.056),
                 (5.598,1.071),(5.741,1.071),(5.769,1.05),(5.769,1.006)],
            (graphite,steel,zinc,wet,wet,steel,panel))
        m.box((5.594,y,.798),(.113,.162,.239),graphite)
        if close:
            m.tube((5.552,y,.799),(5.513,y,.799),.027,steel,8)
            m.tube((5.516,y,.799),(5.498,y,.799),.017,zinc,6)
        if expansion:
            run(a-.09,a+.195,[(x-.014,z) for x,z in profile],mats)
            for z in (.703,.89):
                for v in (a-.046,a+.053,a+.149):
                    m.tube((5.453,v,z),(5.431,v,z),.016,zinc,6)
            m.box((5.660,a+.036,1.045),(.213,.274,.071),steel)
            slab(5.489,a-.104,a+.174,.454,.052,.117,steel)
            slab(5.481,a-.049,a+.107,.133,.081,.268,graphite)
        if close and rng.random()<.22:
            y=a+.326
            m.tri((5.471,y-.025,.449),(5.472,y+.034,.451),
                  (5.473,y+.008,.396),patina)

    def marker(s,y,lit):
        # Low canted delineators. The left run sits just above the wall;
        # the opposite amber reflectors are clipped between the two beams.
        x,z=(-5.486,1.012) if s<0 else (5.405,.56)
        yaw=-s*.37
        if s<0:
            m.box((-5.538,y+.058,.984),(.252,.092,.037),steel)
        else:
            m.box((5.520,y+.047,.567),(.281,.043,.057),steel)
            m.box((5.606,y+.047,.548),(.044,.154,.111),graphite)
        m.box((x,y,z),(.167,.086,.093),graphite,yaw)
        m.box((x+.045*sin(yaw),y-.045*cos(yaw),z),(.138,.011,.073),zinc,yaw)
        m.box((x+.052*sin(yaw),y-.052*cos(yaw),z),(.120,.011,.056),
              warm if lit else clear if s<0 else amber,yaw)
        if lit:
            m.box((x+.055*sin(yaw),y-.055*cos(yaw),z+.036),(.153,.042,.009),steel,yaw)
            if s<0:
                m.tube((-5.626,y+.09,.979),(-5.626,y+.44,.979),.015,graphite,6)

    def tablet(y,decimal):
        # Small distance plate mounted against the left parapet and angled
        # into traffic. Each printed stroke shares the same plane as its border.
        x,z=-5.416,.682
        nx,ny=cos(.504),-sin(.504)
        def plate(u,v,w,h,lift,mat):
            def pt(du,dv):
                return x-(u+du)*ny+lift*nx,y+(u+du)*nx+lift*ny,z+v+dv
            m.quad(pt(-w,-h),pt(w,-h),pt(w,h),pt(-w,h),mat)
        plate(0,0,.182,.129,0,white)
        plate(0,0,.172,.118,.002,green)
        bars=((0,.059,.031,.006),(.03,.03,.006,.033),(.03,-.03,.006,.033),
              (0,-.059,.031,.006),(-.03,-.03,.006,.033),(-.03,.03,.006,.033),
              (0,0,.031,.006))
        for u,digit in ((-.068,'012356'),(.067,decimal)):
            for i in digit:
                du,dv,w,h=bars[int(i)]
                plate(u+du,dv,w,h,.004,white)
        plate(.003,-.059,.008,.008,.004,white)
        for dz in (-.081,.081):
            m.box((-5.443,y+.128,z+dz),(.192,.049,.025),steel)

    # Append upstream spans to keep the original casting variations stable.
    from itertools import chain
    for i in chain(range(109),range(-38,0)):
        a=-63+i*2.8
        b=a+2.8
        close=-100<a<123
        expansion=(i%8==1)
        wall(a,b,expansion,close)
        guard(a,b,expansion,close)
        for s in (-1,1):
            drainage(s,a,b,close and i%4==(1 if s>0 else 3))
        if i%3==0 or (i<39 and i%3==1):
            marker(-1,a+.71,i%15==6 or (i<39 and i%3==1))
        if i%4==1 or (-16<a<67 and i%4==3):
            marker(1,a+.32,i%16==9)
    for y,digit in zip((-40,60,160),("1256","02356","023456")):
        tablet(y,digit)
    return _overpass(m,dry,graphite,steel,shadow)


def plan(x):
    return 79+.54*x+.006*x*x


def deck(x,u,z):
    """Survey coordinates before bending the carriageway."""
    if x < -9.45:
        t=min(1.,(-x-9.45)/14)
        return x,plan(-9.45)+.52*t+u,z-.104-.014*u
    if x > 9.45:
        # Continue through the service alley beyond the main span.
        t=min(1.,(x-9.45)/13.)
        centre=plan(9.45)+(80.5-plan(9.45))*t*t*(3-2*t)
        pinch=max(0.,1-abs(x-34.8)/13.)
        return x,centre-.26*pinch+u*(1-.41*t-.19*pinch),z+.104-.014*u
    return x,plan(x)+u,z+.011*x-.014*u


def crossing(t, station, radius):
    """Position and tangent of a minibus crossing the ramp above the queue."""
    from .metropolis import curve
    from math import atan2, hypot

    def axle(x):
        # Average over the wheelbase to ease into the bend at the piers.
        _, y, z = deck(x, 0, 7.51)
        y = .5*y + .25*(deck(x-1.5,0,0)[1]+deck(x+1.5,0,0)[1])
        return (*curve(x, y-station, radius), z)

    # 22 km/h across the straight approach, continuing at roughly 25 km/h
    # over the skew span. Both velocities are in the same frame as the eye.
    dx = 6.16
    x = dx*(t-2.10)
    a,b,h = axle(x)
    x0,y0,z0 = axle(x-1.74)
    x1,y1,z1 = axle(x+1.74)
    vx,vy = ((u-v)*dx/.02 for u,v in zip(axle(x+.01)[:2],axle(x-.01)[:2]))
    return a,b,h+.005,atan2(y1-y0,x1-x0),atan2(z1-z0,hypot(x1-x0,y1-y0)),vx,vy


def _overpass(m,concrete,graphite,steel,shadow):
    """A narrow swept ramp crossing the carriageway on a pair of T piers."""
    paint = m.mat((.096,.147,.147),.477,.27,kind=2)
    flange = m.mat((.061,.092,.096),.401,.41,kind=2)
    enamel = m.mat((.291,.349,.327),.392,.27,kind=2)
    flashing = m.mat((.293,.338,.345),.275,.65)
    copper = m.mat((.088,.059,.043),.616,.19)
    lens = [m.mat((.548,.536,.483),.23,emit=e) for e in
            ((14.2,12.1,8.87),(11.8,10.64,8.27),(15.1,13.74,11.79))]
    lamps=[]

    def span(a,b,profile,mats):
        for (u,z),(v,h),mat in zip(profile,profile[1:],mats):
            # The deck is wider than a single chord of the underlying road.
            steps=1+int(abs(v-u)/2.5)
            for j in range(steps):
                p=(u+(v-u)*j/steps,z+(h-z)*j/steps)
                q=(u+(v-u)*(j+1)/steps,z+(h-z)*(j+1)/steps)
                m.quad(deck(a,*p),deck(b,*p),deck(b,*q),deck(a,*q),mat)

    # Recess the box girders behind a weathered concrete nosing. The oblique
    # span is divided into short bays to respect both the ramp and road bends.
    for i in range(14):
        a=(i-7)*1.35
        b=a+1.35
        span(a,b,[(-3.085,7.193),(-3.088,7.466),(-3.011,7.51),
                  (3.011,7.51),(3.088,7.466),(3.085,7.193),
                  (2.216,7.162),(-2.216,7.162),(-3.085,7.193)],
             [concrete[2],concrete[4],graphite,concrete[4],concrete[2],
              concrete[0],graphite,concrete[0]])
        for s in (-1,1):
            span(a,b,[(s*u,z) for u,z in ((3.026,7.472),(3.018,8.012),
                    (2.976,8.065),(2.745,8.065),(2.712,7.73),(2.657,7.49))],
                 (concrete[3 if i%5 else 2],concrete[5],concrete[3],concrete[0],concrete[2]))
            span(a,b,[(s*3.036,7.902),(s*3.036,7.926)],(concrete[0],))
            span(a,b,[(s*3.028,7.538),(s*3.028,7.554)],(graphite,))
            # Twin haunched girders with a returned lower flange and webs.
            span(a,b,[(s*u,z) for u,z in ((2.185,7.201),(2.17,7.039),
                (2.083,7.039),(1.884,6.236),(1.966,6.236),(1.966,6.157),
                (.542,6.157),(.542,6.236),(.614,6.236),(.442,7.162))],
                 (flange,graphite,paint,flange,enamel,flange,paint,graphite,paint))
            if i%2==1:
                for edge in (-.031,.031):
                    m.quad(deck(a+edge,s*2.07,7.042),deck(a+edge,s*2.229,7.042),
                           deck(a+edge,s*2.047,6.229),deck(a+edge,s*1.877,6.229),flange)
                m.quad(deck(a-.031,s*2.229,7.042),deck(a+.031,s*2.229,7.042),
                       deck(a+.031,s*2.047,6.229),deck(a-.031,s*2.047,6.229),paint)
        for u,z,r,mat in ((-2.763,7.045,.081,steel),(-2.519,7.054,.041,copper),
                          (-2.385,7.049,.035,graphite),(.012,6.704,.061,graphite)):
            m.tube(deck(a,u,z),deck(b,u,z),r,mat,7)
        # Exposed cable conduit on the underside of the inside flange and
        # two-bay splice plates. The pipe follows the skew of the bridge.
        for u,r,mat in ((-1.811,.035,steel),(-1.717,.024,flashing),(.676,.031,graphite)):
            m.tube(deck(a,u,6.103),deck(b,u,6.103),r,mat,7)
        for side in (-1,1):
            m.box(deck(a,side*1.714,6.102),(.057,.435,.108),flange)
            if i%3==0:
                m.box(deck(a,side*1.234,6.143),(.34,1.333,.038),paint)
                for x in (a-.127,a+.127):
                    for k in range(7):
                        u=side*(.645+.19*k)
                        m.tube(deck(x,u,6.123),deck(x,u,6.085),.026,flange,6)
        if i%2==0:
            m.box(deck(a,-2.592,7.042),(.068,.611,.246),flange)
            m.box(deck(a,0,6.731),(.112,1.364,.128),flange)
            m.box(deck(a,0,6.665),(.204,1.436,.029),paint)
            m.box(deck(a,-3.037,7.806),(.017,.024,.584),concrete[0])

    # The outer spans peel away behind the first row of buildings. Keep the
    # same edge profile but omit the small fixings hidden from the driver.
    for s in (-1,1):
        for j in range(23 if s<0 else 19):
            a=s*(9.45+2.2*j)
            b=a+2.2*s
            # The deck carries cross traffic beyond the visible piers.
            span(a,b,((-3.011,7.51),(3.011,7.51)),(graphite,))
            span(a,b,((-3.026,7.472),(-3.018,8.012),(-2.976,8.065)),
                 (concrete[3],concrete[5]))
            span(a,b,((-3.036,7.902),(-3.036,7.926)),(concrete[0],))
            span(a,b,((-3.088,7.466),(-3.085,7.193),(-2.185,7.162),
                      (-2.17,7.039),(-2.083,7.039),(-1.884,6.236),
                      (-1.966,6.236),(-1.966,6.157),(1.966,6.157),
                      (2.08,7.039),(3.088,7.193),(3.02,8.065)),
                 (concrete[2],concrete[0],flange,graphite,paint,flange,enamel,
                  flange,paint,concrete[0],concrete[3]))
            if j<5:
                m.tube(deck(a,-2.763,7.045),deck(b,-2.763,7.045),.081,steel,6)
        for x in (s*20.5,s*40.3):
            m.box(deck(x,0,1.48),(.983,1.241,3.24),concrete[2])
            m.box(deck(x,0,4.587),(.983,1.241,3.096),concrete[2])
            m.box(deck(x,0,5.968),(1.219,2.03,.405),concrete[0])
        # Piers stay outside the shoulder. Caps, bearing pads, rain pipes and
        # conduit clips retain distinct silhouettes when passing underneath.
        x=7.36*s
        y=plan(x)
        m.box((x,y,1.431),(.976,1.441,3.078),concrete[2])
        m.box((x,y,3.663),(.976,1.441,1.388),concrete[3])
        m.box((x,y,4.365),(1.008,1.462,.062),concrete[1])
        sections=[(4.380,.711,.481),(4.638,.949,.539),
                  (5.373,2.185,.603),(5.795,2.185,.603)]
        for (z,r,w),(zz,rr,ww) in zip(sections,sections[1:]):
            for sign in (-1,1):
                for lo,hi in ((-1,0),(0,1)):
                    m.quad((x+sign*w,y+lo*r,z),(x+sign*w,y+hi*r,z),
                           (x+sign*ww,y+hi*rr,zz),(x+sign*ww,y+lo*rr,zz),concrete[2])
                m.quad((x-w,y+sign*r,z),(x+w,y+sign*r,z),
                       (x+ww,y+sign*rr,zz),(x-ww,y+sign*rr,zz),concrete[1])
        for sign in (-1,1):
            m.box((x,y+sign*1.327,5.814),(1.194,1.658,.056),concrete[4])
            m.box((x,y+sign*1.327,5.876),(.854,.937,.097),steel)
            m.box((x,y+sign*1.327,6.004),(.728,.834,.179),shadow)
            m.box((x,y+sign*1.327,6.147+.055*s),(.843,.946,.219),flange)
        px=x-s*.657
        pipe=[(x,y-2.763,7.054),(x-s*.572,y-2.763,6.365),
              (px,y-2.459,5.886),(px,y-1.013,4.522),
              (px,y-.809,3.918),(px,y-.809,1.714),(px,y-.809,.04)]
        for p,q in zip(pipe,pipe[1:]):
            m.tube(p,q,.099,steel,9)
        for z in (1.129,2.77,3.92):
            m.box((x-s*.536,y-.75,z),(.316,.253,.072),flashing)
    for i,x in enumerate((-4.138,-.477,3.736)):
        for j,u in enumerate((-1.184,1.319)):
            m.box(deck(x,u,6.116),(.643,1.252,.148),graphite)
            m.box(deck(x,u,6.038),(.603,1.216,.043),flashing)
            m.box(deck(x,u,6.005),(.502,1.096,.048),flange)
            cx,cy,cz=deck(x,u,5.974)
            for dx in (-.114,.114):
                for offset in (-.248,.248):
                    m.box((cx+dx,cy+offset,cz),(.182,.465,.025),lens[(i+j)%3])
            for off in (-.502,0,.502):
                m.box(deck(x,u+off,5.949),(.524,.031,.056),steel)
            m.box(deck(x,u,5.941),(.038,1.088,.055),graphite)
            for dx in (-.277,.277):
                m.box((cx+dx,cy,cz-.005),(.039,1.147,.116),steel)
            lamps.append((*deck(x,u,5.883),21.,18. if j else 16.,13. if j else 11.,.511,1))
    return lamps
