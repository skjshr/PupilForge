"""Station district on the outer and inner verges of the opening two seconds."""
from math import pi
from random import Random

from .city import Face, FLOOR, INK


def build(mesh):
    m = mesh
    rng = Random(13117)
    iron = m.mat((.035,.047,.051),.46,.44)
    zinc = m.mat((.259,.264,.254),.31,.56)
    aluminium = m.mat((.466,.47,.443),.216,.71)
    cream = m.mat((.424,.39,.32),.62,.08,kind=16)
    enamel = m.mat((.182,.211,.226),.4,.37,kind=16)
    mosaic = m.mat((.173,.096,.062),.59,.14,kind=15)
    stone = m.mat((.219,.217,.195),.67,kind=6)
    seal = m.mat((.013,.017,.021),.68)
    jade = m.mat((.041,.096,.086),.38,.43)
    oxide = m.mat((.141,.052,.021),.6,.19)
    glass = m.mat((.015,.032,.041),.086,.19,kind=18)
    rooms = [m.mat((.031,.039,.047),.21,.16,c,10+i) for i,c in enumerate((
        (.286,.341,.363),(.376,.265,.135),(.211,.286,.257),(.49,.332,.201)))]
    white = m.mat((.6,.57,.5),emit=(1.32,1.44,1.52))
    amber = m.mat((.42,.263,.162),emit=(1.52,.751,.234))
    mint = m.mat((.071,.194,.143),emit=(.167,1.21,.703))
    beacon = m.mat((.23,.009,.004),emit=(4.87,.067,.012))
    marker = m.mat((.021,.048,.114),emit=(.006,.064,.444))
    soffit = m.mat((.23,.24,.22),.61,emit=(.078,.095,.091))
    counter = m.mat((.23,.175,.095),.53,emit=(.305,.146,.061))

    def sign(f, u, out, z, w, h, k):
        bg, fg = INK[k]
        print_face = m.mat(bg,emit=fg,kind=k)
        f.box(u,out-.171,z,w+.17,.32,h+.166,iron)
        f.panel(u,out,z,w,h,print_face)
        f.box(u,out-.106,z+h*.5+.073,w+.24,.44,.067,zinc)

    def office(x, s, w, d, n, skin, seed, rear=False):
        """The lift core and equipment sit behind the return rather than the street wall."""
        top = FLOOR*n
        hand = 1 if x>0 else -1
        cx = x+hand*w/2
        cy = s+d/2
        f = Face(m,cx,s+d if rear else s,pi if rear else 0.)
        side = Face(m,x,cy,-hand*pi/2)
        # Split the core and the side glazing on identical chords of the bend.
        for i in range(3):
            v = d*(i-1)/3
            side.box(v,-w/2,(top-7)/2,d/3,w,top+7,skin)
            side.panel(v,.036,(top-6.6)/2,d/3,top+6.6,rooms[(seed+i)%4])
            side.box(v,-w/2,top+.096,d/3,w+.31,.226,zinc)
        f.panel(0,.035,(top-6.6)/2,w,top+6.6,rooms[seed%4])
        for face, span in ((f,w),(side,d)):
            for j in range(n+1):
                z = FLOOR*j
                face.box(0,.19,z+.126,span+.18,.42,.435,skin)
                if j in (n,2,n-1):
                    face.box(0,.437,z-.136,span+.268,.437,.128,aluminium)
            fins = round(span/3.1)
            for j in range(fins+1):
                u = span*(j/fins-.5)
                face.box(u,.166,top/2,.273 if seed%2 else .133,.442,top+.71,skin)
            if seed%2 == 0:
                for j in range(fins):
                    u = span*((j+.5)/fins-.5)
                    face.box(u,.317,top/2,.064,.249,top+.46,iron)
        # One glazed corner reflecting the nearby parapet and the station.
        for j in (1,4):
            if j<n:
                face = f if seed%2 else side
                span = w if face is f else d
                face.panel(0,.079,j*FLOOR+1.73,span*.64,2.57,glass)
        f.box(-w*.11,-d*.58,top+1.93,w*.48,d*.31,3.88,enamel)
        f.box(-w*.11,-d*.58,top+3.97,w*.5,d*.34,.23,zinc)
        for i in range(6):
            f.box(-w*.11,-d*.418,top+1.07+.25*i,w*.41,.234,.127,iron)
        for i in range(3):
            u = w*.294
            v = -d*(.26+i*.149)
            f.box(u,v,top+1.07,2.27,2.05,1.91,cream)
            f.box(u,v,top+2.078,1.89,1.57,.168,iron)
        f.box(0,-d*.45,top+6.1,.104,.126,4.42,zinc)
        f.box(0,-d*.45,top+8.44,.212,.231,.284,beacon)
        return f,side

    def stairs(f, mid, floors):
        """Two flights per landing. The outer flight is visible on edge from the road."""
        for u in (-2.72,2.72):
            for out in (.71,3.013):
                f.box(mid+u,out,(floors-1)*FLOOR/2,.151,.149,(floors+1)*FLOOR,iron)
        for j in range(-1,floors):
            z = j*FLOOR
            f.box(mid-2.01,.48,z+1.21,1.02,.246,2.31,iron)
            f.panel(mid-2.01,.628,z+1.37,.728,.845,counter if j in (0,2) else glass)
            f.box(mid-2.01,.68,z+2.543,.443,.227,.173,mint if j%3==0 else white)
            for h in (0,1):
                p = -1 if h==0 else 1
                y = 1.31 if h==0 else 2.435
                rise = z+h*FLOOR*.5
                u = mid+p*2.06
                f.box(u,1.86,rise,1.398,2.37,.191,zinc)
                f.box(u,3.,rise+1.062,1.398,.072,.072,aluminium)
                for step in range(9):
                    t = (step+.5)/9
                    f.box(mid+p*(1-2*t)*1.354,y,rise+(step+1)*FLOOR/18,
                          .314,1.103,.072,enamel)
                def rail(v, lift, r, mat):
                    a = f.at(mid+p*1.394,v,rise+lift)
                    b = f.at(mid-p*1.394,v,rise+lift+FLOOR*.5)
                    m.tube(a,b,r,mat,4)
                rail(y+.53,.036,.126,iron)
                rail(y+.53,1.096,.046,aluminium)
                for k in range(4):
                    f.box(mid+p*(1-2*k/3)*1.38,y+.53,rise+k*FLOOR/6+.53,
                          .05,.054,1.114,zinc)

    # Left service lane. A stacked kitchen, fire escape and condenser racks.
    front, flank = office(-12.44,-78.7,15.51,18.42,5,mosaic,3)
    stairs(flank,-.714,5)
    for i in range(3):
        u = 3.608+i*.194
        m.tube(flank.at(u,.772,-2),flank.at(u,.772,17.1),.091 if i==0 else .064,zinc,6)
    for j in range(5):
        z = j*FLOOR
        flank.box(5.927,.379,z+1.584,3.14,.265,3.22,cream)
        flank.box(5.924,.849,z+.623,2.872,1.137,.117,iron)
        for u in (5.227,6.59):
            flank.box(u,.942,z+1.193,1.206,.735,1.014,zinc)
            flank.panel(u,1.317,z+1.197,.978,.773,seal)
            for k in range(6):
                flank.panel(u,1.338,z+.89+k*.117,.979,.04,aluminium)
    sign(front,3.81,.895,7.26,2.011,8.047,28)
    front.box(-2.61,.214,3.678,9.54,1.688,.297,oxide)
    for j in range(8):
        front.box(-6.811+j*1.192,.93,3.38,.268,.252,.314,amber)
    office(-10.81,-104.4,18.2,18.6,11,enamel,2,True)
    office(-16.8,-137.1,21.3,24.2,7,cream,1,True)

    # Behind the station, a small hotel and a commercial tower facing the mirror.
    hotel, balcony = office(21.82,-97.2,17.61,21.74,9,cream,1)
    sign(hotel,-4.74,.91,13.551,2.41,9.582,31)
    for j in range(4):
        balcony.box(0,.782,FLOOR*j+.201,17.453,1.54,.25,enamel)
        balcony.box(0,1.419,FLOOR*j+1.19,17.45,.084,.133,zinc)
        for i in range(7):
            balcony.box((i-3)*2.771,1.443,FLOOR*j+.77,.067,.076,1.038,iron)
    back,_ = office(19.26,-126.3,24.67,21.17,14,enamel,2,True)
    sign(back,3.26,.91,12.901,8.01,3.22,20)

    paints = [m.mat(c,.137,.32,kind=3) for c in (
        (.464,.451,.402),(.061,.073,.084),(.226,.244,.251),(.137,.021,.015),(.018,.033,.061))]
    tail = m.mat((.212,.008,.005),.227,.29,emit=(.013,.0004,.0002))
    dim = m.mat((.019,.022,.026),.21,.23)
    cargo = m.mat((.34,.265,.169),emit=(.363,.21,.106))

    def loading(face,u,v,z,paint):
        """Open liftgate with struts, a warm cargo lamp and a shopper under it."""
        def p(x,y,h):
            return face.at(u+x,v+y,z+h)
        face.box(u,v-.052,z+1.033,1.289,.066,.841,seal)
        face.panel(u,v-.013,z+1.04,1.207,.737,dim)
        face.panel(u,v-.003,z+1.349,.538,.049,cargo)
        face.box(u-.333,v+.009,z+.879,.428,.177,.362,cargo)
        face.box(u-.253,v+.107,z+.881,.059,.026,.363,cream)
        for dx in (-.628,.628):
            m.tube(p(dx,-.132,1.227),p(dx,.453,1.967),.022,zinc,5)
            m.tube(p(dx,-.461,1.578),p(dx,.741,2.095),.044,paint,5)
        m.quad(p(-.628,-.461,1.578),p(.628,-.461,1.578),
               p(.628,.741,2.095),p(-.628,.741,2.095),dim)
        face.box(u,v+.74,z+2.093,1.356,.161,.086,paint)
        # Bent forward, right hand on the box, feet slightly apart.
        coat = m.mat((.169,.106,.048),.714,emit=(.061,.025,.004))
        hair = m.mat((.013,.01,.009),.781)
        for k in (-1,1):
            m.tube(p(.211+k*.102,.479+k*.136,.05),p(.21+k*.081,.524,.903),.084,dim,6)
            m.tube(p(.119+k*.185,.321,1.298),p(-.036+k*.166,.206,1.021),.07,coat,6)
        m.tube(p(.21,.522,.806),p(.116,.331,1.326),.209,coat,8)
        m.ball(p(.104,.334,1.305),(.179,.257,.146),coat,8,4)
        m.ball(p(.048,.215,1.532),(.119,.112,.147),hair,8,5)
        m.ball(p(.156,.296,1.38),(.127,.207,.083),dim,8,4)

    def parked(face,u,z,i,load=False,braking=False):
        # Taller vans and compact hatchbacks have shorter overhangs, deeper
        # glazing and vertical lamp clusters. Only the side row reveals tyres.
        paint = paints[(i*3+1)%5] if i%4 else paints[0]
        tall = i%3==0 or braking
        hatch = i%2==1 or load
        roof = 1.84 if tall else 1.578 if hatch else 1.451
        retreat = .213 if tall else .461 if hatch else .888
        v = -.72-rng.uniform(0,.403)
        if load:
            v = -1.171
        def ring(h,a,b,w):
            return [face.at(u+x,v+y,z+h) for x,y in ((-w,a),(w,a),(w,b),(-w,b))]
        rings = [ring(.197,-.083,-4.121,.754),ring(.373,.051,-4.245,.836),
                 ring(.627,0,-4.271,.846),ring(.911,-.071,-4.08,.792),
                 ring(roof-.078,-retreat,-3.212,.712),
                 ring(roof,-retreat-.167,-3.068,.625)]
        for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
            if j<2 and not face.yaw:
                continue
            for k in range(4):
                if load and k==1 and j in (2,3):
                    continue
                m.quad(lo[k-1],lo[k],hi[k],hi[k-1],glass if j==3 else paint)
        m.quad(*rings[-1],paint)
        for k in (0,1):
            m.tube(rings[3][k],rings[4][k],.074,paint,5)
        if face.yaw:
            for axis in (-.811,-3.38):
                m.tube(face.at(u-.827,v+axis,z+.329),
                       face.at(u+.827,v+axis,z+.329),.309,seal,8)
            if load:
                loading(face,u,v,z,paint)
            else:
                face.box(u,v-retreat+.026,z+roof-.068,1.429,.174,.081,paint)
                lit = m.mat((.33,.009,.002),.2,.22,emit=(1.36,.023,.006)) if braking else tail
                face.panel(u,v-retreat+.123,z+roof-.073,.517,.039,lit)
                face.box(u,v-.062,z+.891,1.489,.07,.043,zinc)
                if braking:
                    # A tall hatch, brake lamps running up the two D-pillars.
                    for s in (-1,1):
                        a = face.at(u+s*.739,v-.032,z+.964)
                        b = face.at(u+s*.694,v-.126,z+1.425)
                        m.tube(a,b,.041,lit,6)
                        face.panel(u+s*.605,v-.029,z+.99,.289,.077,lit)
                    # Interior reflection of the neighbouring fluorescent batten.
                    face.panel(u-.234,v-.159,z+1.483,.539,.033,soffit)
                if tall or hatch:
                    m.tube(face.at(u,v-.106,z+.96),face.at(u+.448,v-.152,z+1.021),.019,seal,4)
            if tall and i%2:
                for dx in (-.558,.558):
                    face.box(u+dx,v-1.633,z+roof+.036,.069,2.463,.081,iron)
        if not load:
            face.panel(u,v+.028,z+.583,.339,.164,cream)
            face.panel(u,v+.031,z+.575,.258,.06,seal)
        for direction in (-1,1):
            dx = (.711 if tall or load else .608)*direction
            face.panel(u+dx,v-.007,z+.803 if tall else z+.761,
                       .132 if tall or load else .329,.416 if tall else .161,tail)
            face.panel(u+dx,v+.007,z+.732,.111 if tall or load else .23,.036,zinc)

    def garage():
        """Open car park: four decks, exposed beams and a lit stair core."""
        front = Face(m,30.32,-69.84,0.)
        side = Face(m,19.82,-58.84,-pi/2)
        web = m.mat((.086,.095,.096),.47,.36,kind=16)
        galvanized = m.mat((.428,.397,.349),.195,.68,kind=14)
        lettering = m.mat((.69,.687,.59),.27,.14,emit=(.453,.476,.41))
        guide = [m.mat(c,.36,.16,emit=tuple(v*.41 for v in c)) for c in (
            (.07,.29,.138),(.034,.182,.36),(.64,.138,.023),(.124,.246,.216))]

        def level(j,z,u):
            # Painted level numbers read through the two thinner safety rails.
            side.box(u,.378,z+.118,1.154,.231,.917,guide[j])
            for dx,dz,w,h in ((.162,0,.097,.588),(.293,.247,.31,.089),
                              (.273,.014,.27,.084)):
                side.panel(u+dx,.504,z+.118+dz,w,h,lettering)
            segments = ((0,1,2,4,6),(1,3,4,6),(0,1,2,3,6),(0,1,2,3,5,6))[j]
            for k in segments:
                if k<3:
                    dx,dz,w,h = -.204,(1-k)*.257,.357,.084
                else:
                    dx,dz,w,h = -.339+.27*(k%2==0),.132 if k<5 else -.132,.087,.27
                side.panel(u+dx,.504,z+.118+dz,w,h,lettering)

        rust = m.mat((.127,.084,.052),.618,.237)
        ambered = m.mat((.437,.356,.224),emit=(.579,.433,.251))
        teal = m.mat((.087,.11,.123),.59,emit=(.045,.065,.075))
        fire = m.mat((.414,.021,.006),.48,emit=(.087,.002,.001))
        faded = m.mat((.433,.311,.092),.51,emit=(.057,.029,.004))
        off = m.mat((.096,.109,.112),.391,.403)
        strip = [m.mat(c,.463,.263) for c in (
            (.071,.176,.104),(.083,.173,.252),(.379,.178,.103),(.124,.246,.216))]

        def exterior(j,z):
            # Steel bays retain the original spacing. Only one has been
            # reskinned, with a louvred privacy screen facing the stair.
            for i in range(4):
                u = 5.5*(i-1.5)
                side.box(u,.047,z-.175,5.49,.287,.468,web)
                side.box(u,.209,z-.396,5.49,.308,.051,zinc)
                # The last flight of the escape stair opens onto levels 5–6.
                landing = j>=2 and i==1
                edge = u-.842 if landing else u
                span = 3.802 if landing else 5.482
                side.box(edge,.272,z+.239,span,.192,.377,stone)
                side.panel(u,.211,z-.016,5.47,.094,seal)
                side.panel(edge,.387,z+.381,span-.001,.078,strip[j])
                for k in range(3):
                    v = edge+span*(k-1)/3 if landing else u-1.835+k*1.833
                    side.panel(v,.392,z+.219,.038,.423,iron)
                    side.panel(v,.226,z-.193,.129,.367,zinc)
                    if (i+j+k)%3==1:
                        side.panel(v+.082,.236,z-.102,.051,.199,rust)
                if j==3:
                    continue
                for h in (.502,.856):
                    side.box(edge,.322,z+h,span+.015,.084,.085,galvanized)
                post = 1.154 if landing else 1.342
                for v in (edge-post,edge+post):
                    side.box(v,.326,z+.665,.063,.074,.452,zinc)
                if (j,i) in ((0,3),(2,0),(1,3)):
                    for k in range(12):
                        side.box(u-2.373+k*.197,.166,z+1.513,.112,.201,2.197,enamel)
                # Staggered runs of conduit and patchy replacement lamps.
                side.box(u,-.315,z+2.558,5.504,.151,.123,iron)
                side.box(u,-.226,z+2.532,5.498,.028,.034,oxide)
                if (j,i) in ((0,3),(1,0),(2,1)):
                    continue
                v = u+((-.47,.62,-.36,.54),(-.45,-1.23,-.92,.81),
                       (.56,.19,-1.35,.32))[j][i]
                light = ((white,off,white,off),(off,ambered,white,soffit),
                         (off,off,ambered,white))[j][i]
                side.box(v,-1.726,z+2.509,1.484,.269,.128,zinc)
                for h in (2.384,2.448):
                    side.panel(v,-1.594,z+h,1.391,.047,light)
                if (j,i) in ((0,0),(0,2),(1,1),(2,3)):
                    side.box(u,-4.664,z+2.586,1.154,.29,.087,soffit if i==0 else white)
            level(j,z,-6.33)
            if j<3:
                # Following the stair opening, the cross bracing switches bay.
                mid = (-8.247,-8.247,2.749)[j]
                for a in (-2.634,2.634):
                    m.tube(side.at(mid+a,-.076,z+.302),side.at(mid,-.076,z+2.635),
                           .09,enamel,4)

        def service(j,z):
            # Escape stair behind the short return, perpendicular to the car
            # row. The front spaces stop short of the new landing.
            if j==3:
                return
            back = (-.634,-.664,-.501)[j]
            side.box(7.991,-3.141,z+1.37,5.29,4.853,2.75,web)
            side.panel(8.033,back,z+1.393,5.127,2.623,teal if j==1 else enamel)
            side.panel(9.337,back+.023,z+.842,2.472,.225,strip[j])
            side.box(9.938,back+.061,z+1.375,.183,.141,2.711,web)
            side.box(8.614,back+.101,z+2.403,1.33,.192,.134,iron)
            side.panel(8.614,back+.204,z+2.382,1.204,.059,soffit if j!=1 else ambered)
            # Feed and return lines drop behind the fire cabinet at the stair.
            for dx,c in ((0,oxide),(.153,zinc)):
                x = 8.262+dx
                m.tube(side.at(x,-.443,z+.023),side.at(x,-.443,z+2.324),.052,c,6)
                m.tube(side.at(-5.41,-.846,z+2.277+dx),side.at(5.421,-.846,z+2.277+dx),.046,c,6)
            for x in (-4.68,-1.915,1.336,4.093):
                side.box(x,-.846,z+2.464,.046,.151,.51,zinc)
            side.box(7.213,-.637,z+1.104,1.253,.312,2.197,iron)
            side.panel(7.213,-.471,z+1.114,1.071,2.103,enamel)
            side.panel(7.529,-.459,z+1.47,.208,.727,ambered if j==1 else dim)
            side.box(7.211,-.342,z+2.341,.575,.237,.216,mint if j!=2 else soffit)
            side.box(6.041,-.49,z+1.072,.645,.526,1.022,fire)
            side.panel(6.041,-.221,z+1.284,.443,.111,cream)
            side.panel(6.213,-.219,z+1.463,.112,.084,beacon)
            # Mid-depth cores cut the view across the vehicle aisle. Avoid
            # bright wall-to-wall spill on a deck with a failed fitting.
            side.box(-5.47,-11.312,z+1.36,10.451,.319,2.736,web)
            for i,c in enumerate(((teal,off,soffit),(soffit,teal,teal),(off,off,teal))[j]):
                x = -8.948+i*3.478
                side.panel(x,-11.125,z+1.391,3.453,2.658,c)
                side.panel(x,-11.101,z+1.237,3.457,.281,strip[j])
                if c==soffit:
                    side.box(x,-10.926,z+2.36,1.441,.359,.131,ambered)
            for x in (-7.209,-3.731,-.253):
                side.box(x,-11.124,z+1.371,.309,.514,2.742,stone)
                for h in (.832,1.218):
                    side.panel(x,-10.854,z+h,.311,.207,faded)
            if j==1:
                # Suspended one-way arrow.
                side.box(-3.233,-2.318,z+2.265,1.877,.138,.496,jade)
                for x in (-3.971,-2.493):
                    side.box(x,-2.318,z+2.606,.041,.043,.342,zinc)
                side.panel(-3.212,-2.239,z+2.265,1.189,.089,lettering)
                for h in (-.169,.169):
                    m.tube(side.at(-3.803,-2.237,z+2.265),
                           side.at(-3.505,-2.237,z+2.265+h),.052,lettering,4)

        def drains():
            for i,u in enumerate((-10.844,-5.42,.031,5.556)):
                side.box(u,-.044,3.71,.447,.472,11.863,web)
                for dx,rad,c in ((.126,.092,galvanized),(-.108,.063,iron))[:1+i%2]:
                    m.tube(side.at(u+dx,.513,-1.567),side.at(u+dx,.513,8.853),rad,c,8)
                for j in range(4):
                    h = -.89+3.041*j
                    side.box(u,.392,h+.188,.469,.437,.112,zinc)
                    side.panel(u,.618,h+.188,.295,.063,aluminium)
                if i==2:
                    side.box(u+.481,.329,3.561,.449,.256,.672,enamel)
                    side.panel(u+.481,.467,3.667,.317,.108,lettering)
                    for k in range(4):
                        side.panel(u+.478,.471,3.399+k*.043,.309,.019,seal)

        # A clear L-shaped aisle at the inside corner connects the two rows.
        front.box(5.06,-14.42,3.34,8.47,5.75,12.49,seal)
        front.box(7.73,-18.92,3.416,4.378,4.89,18.18,stone)
        front.box(7.73,-18.92,12.61,4.79,5.243,.326,zinc)
        for j in range(4):
            z = -.89+3.041*j
            front.box(0,-11,z-.146,21.11,22.1,.297,stone)
            front.box(0,-11,z+.011,21.,21.92,.017,iron)
            exterior(j,z)
            service(j,z)
            for k,car in enumerate(((0,7,5,0,6,2),(7,0,3,5,4,0),(0,0,4,0,0,7),(0,6,0,4,0,0))[j]):
                if car:
                    parked(side,(k-3.5)*2.75,z,car,load=(j,k)==(1,4),braking=(j,k)==(1,3))
            front.box(0,.102,z-.08,21.26,.437,.331,cream)
            front.box(0,.232,z+.432,21.,.176,.806,stone)
            front.box(0,.283,z+.882,21.126,.198,.093,zinc)
            if j<3:
                front.box(0,-.31,z+2.501,21.,.524,.49,web)
                front.box(0,-1.004,z+2.811,21.,.061,.074,oxide)
                for i in range(4):
                    u = 5.25*(i-1.5)
                    front.box(u,-1.174,z+2.688,1.34,.237,.117,white if (j,i)!=(1,2) else zinc)
                    front.box(u,-4.43,z+2.547,1.04,.29,.084,white if i%2 else amber)
            for k in range(2,8):
                if rng.random()<(.21 if j<3 else .55):
                    continue
                parked(front,21.*(k-3.5)/8,z,rng.randint(1,18))
            # Back of each deck visible through unoccupied parking spaces.
            if j<3:
                front.box(5.39,-11.273,z+1.38,9.31,.463,2.85,teal if j==2 else soffit)
                front.box(5.39,-11.011,z+1.213,9.31,.167,.39,jade)
                front.box(6.432,-10.863,z+1.156,1.51,.251,2.32,iron)
                front.box(6.432,-10.748,z+2.429,.571,.124,.198,mint)
        drains()
        for face,span in ((front,21.),(side,22.)):
            for k in range(5):
                u = span*(k*.25-.5)
                face.box(u,-.319,1.33,.367,.642,14.154,stone)
                face.box(u,.049,3.494,.16,.128,11.461,zinc)
            for z in (9.031,9.392):
                if face is side:
                    face.box(5.404,.272,z,11.322,.073,.073,aluminium)
                else:
                    face.box(0,.272,z,span+.13,.073,.073,aluminium)
            for i in range(12):
                x = -1.824 if face is side and i==5 else span*(i/11-.5)
                face.box(x,.272,9.081,.074,.074,.681,iron)
        # Enamel and acrylic parking pylon, a separate green vacancy light.
        for x in (-9.42,-6.412):
            front.box(x,-.501,9.862,.164,.192,4.28,iron)
        front.box(-7.911,.07,10.334,3.32,.492,3.34,iron)
        front.panel(-7.911,.326,10.334,3.165,3.19,marker)
        for x,z,w,h in ((-8.502,10.327,.372,2.199),(-7.96,11.262,1.403,.34),
                        (-7.96,10.24,1.403,.328),(-7.325,10.773,.37,1.015)):
            front.panel(x,.349,z,w,h,white)
        front.box(-7.911,.073,8.167,3.28,.465,.791,iron)
        for i in range(4):
            front.panel(-9.+.721*i,.316,8.167,.581,.254,mint)
        for x in (6.18,-2.32):
            front.box(x,-2.616,10.117,.12,.131,4.51,zinc)
            front.box(x,-2.44,12.372,.991,.512,.123,zinc)
            front.box(x,-2.44,12.283,.788,.459,.076,white)

    garage()

    def station():
        """End of a branch line. A two-car unit stands beside the covered platform."""
        rail = Face(m,11.42,-95.,-pi/2)
        # Track, narrow deck cantilever and screen below the sightline.
        for i in range(20):
            u = (i-9.5)*4.86
            rail.box(u,0,-2.128,4.86,5.406,.917,stone)
            rail.box(u,2.699,-1.018,4.86,.154,1.584,jade)
            rail.box(u,2.707,-.216,4.86,.224,.113,zinc)
            for x in (-.533,.533):
                rail.box(u,x,-1.526,4.86,.095,.237,iron)
            if i%3==0:
                rail.box(u,.1,-4.467,2.04,2.559,4.19,stone)
            if i in (1,4,7,10,13,16,19):
                # Hot dipped cantilever, porcelain insulators and feeder.
                rail.box(u,2.482,1.823,.148,.177,7.025,zinc)
                rail.box(u,.951,4.891,.114,3.372,.139,iron)
                m.tube(rail.at(u,2.482,3.623),rail.at(u,.562,4.868),.048,zinc,5)
                for z in (4.623,4.731,4.834):
                    rail.box(u,.016,z,.147,.229,.068,cream)
                rail.box(u,-.021,4.113,.037,.052,.975,iron)
                if i>1:
                    for offset,z,sag in ((0,3.633,.027),(2.341,5.16,.296)):
                        for k in range(5):
                            def wire(t):
                                return rail.at(u-14.58*(1-t),offset,z-4*sag*t*(1-t))
                            m.tube(wire(k/5),wire((k+1)/5),.019,iron,4)
        # The canopy is set back from the parked unit. There are openings
        # towards the street where the uncovered end meets the station stairs.
        for i in range(11):
            u = -11.41+i*5.46
            rail.box(u,-4.292,-.611,5.46,4.458,.563,stone)
            rail.box(u,-2.282,-.291,5.46,.263,.056,counter)
            rail.box(u,-4.373,3.223,5.46,4.938,.273,jade)
            rail.box(u,-4.368,3.064,5.46,4.901,.062,soffit)
            rail.box(u,-2.015,3.178,5.46,.179,.493,zinc)
            rail.box(u,-4.766,1.32,.213,.231,3.387,enamel)
            rail.box(u,-4.366,2.901,.217,4.618,.198,zinc)
            rail.box(u,-3.072,2.914,3.283,.169,.103,white if i!=2 else iron)
            rail.box(u,-6.46,.481,5.46,.161,1.61,stone)
            rail.box(u,-6.46,1.367,5.46,.127,.108,iron)
            if i in (0,3,6,10):
                rail.box(u,-5.644,1.134,3.89,.70,2.904,iron)
                rail.panel(u,-5.269,1.13,3.641,2.467,rooms[i%4])
                rail.box(u,-5.243,2.373,3.794,.234,.16,amber)
            if i in (1,4,7):
                rail.box(u,-2.911,2.456,2.292,.176,.627,iron)
                rail.panel(u,-2.81,2.486,2.159,.486,white)
                rail.panel(u,-2.79,2.373,2.154,.079,jade)
                for j in range(5):
                    rail.panel(u-.844+j*.39,-2.77,2.537,.171,.066,iron)
            if i in (1,2,5):
                for j in range(3):
                    v = u-1.941+j*.908
                    rail.box(v,-4.184,.097,.844,.559,.131,oxide)
                    rail.box(v,-4.453,.362,.844,.108,.529,oxide)
                    rail.box(v,-4.183,-.163,.087,.183,.421,zinc)
        # Portal and warning lamps at the closed end of the track.
        rail.box(-47.376,0,-.422,.827,3.056,1.903,stone)
        rail.box(-47.23,0,.318,.806,2.996,.209,oxide)
        rail.box(-46.899,1.561,.323,.176,.164,3.941,zinc)
        rail.box(-46.899,1.561,1.92,.51,.284,.871,seal)
        rail.box(-46.618,1.561,2.083,.105,.192,.194,beacon)

        for i in range(2):
            u = 17.949+19.79*i
            for j in range(4):
                v = u+(j-1.5)*4.826
                rail.box(v,0,.674,4.826,2.784,3.119,enamel)
                rail.box(v,0,2.284,4.826,2.541,.183,iron)
                rail.box(v,1.392,.764,4.826,.073,2.754,aluminium)
                for z,h,c in ((.217,.273,jade),(.029,.062,oxide),(1.971,.094,jade)):
                    rail.box(v,1.452,z,4.826,.062,h,c)
            for j in (-1,1):
                rail.box(u+j*4.581,.112,2.542,4.481,1.566,.394,zinc)
                rail.box(u+j*4.581,.897,2.55,3.898,.055,.268,iron)
            for j in range(4):
                v = u+(j-1.5)*4.781
                door = v-1.344
                rail.box(door,1.478,.864,1.462,.051,2.266,zinc)
                rail.box(door,1.513,.86,.051,.041,2.24,iron)
                for x in (-.337,.337):
                    rail.panel(door+x,1.516,1.145,.463,1.008,glass)
                for k in range(2):
                    x = v+.215+1.447*k
                    rail.box(x,1.454,1.14,1.423,.086,1.352,iron)
                    rail.panel(x,1.509,1.14,1.348,1.233,soffit if (k+j)%3 else counter)
                    rail.panel(x,1.514,1.673,1.092,.06,white)
                    rail.panel(x,1.515,.635,1.303,.172,jade)
                    for n in range(3):
                        rail.panel(x-.441+n*.441,1.52,1.475,.022,.357,zinc)
        cab = Face(m,11.42,-103.297,pi)
        cab.box(0,.033,.861,2.778,.111,2.719,aluminium)
        cab.panel(0,.098,1.32,2.614,1.583,seal)
        cab.panel(0,.12,1.185,2.464,1.087,glass)
        cab.panel(0,.129,1.218,.083,1.203,zinc)
        cab.panel(0,.132,1.951,.647,.102,amber)
        cab.panel(0,.101,.217,2.756,.279,jade)
        for x in (-1.025,1.025):
            cab.box(x,.123,.401,.314,.077,.116,beacon)
    station()

    # Apartment terraces above the car park and thin office towers visible
    # down cross streets. Offset the two rows so the lights seen in the
    # mirror do not form a straight-cut edge at the end of the viaduct.
    for i,(x,s,w,d,n) in enumerate((
            (51.4,-73.1,23.,22.,11),(47.,-99.3,17.3,21.,17),
            (53.8,-131.7,22.,23.,8),(83.1,-143.6,13.6,25.,19),
            (-42.2,-78.6,18.,17.3,13),(-51.8,-104.4,19.,21.,8),
            (-48.2,-136.4,16.8,27.3,15),(-74.3,-89.8,21.,23.7,21))):
        side = 1 if x>0 else -1
        back = s < -99.
        top = n*FLOOR
        front = Face(m,x+side*w/2,s+d if back else s,pi if back else 0.)
        flank = Face(m,x,s+d/2,-side*pi/2)
        skin = (cream,enamel,iron,mosaic)[i%4]
        front.box(0,-d/2,(top-6)/2,w,d,top+6,skin)
        for face,span in ((front,w),(flank,d)):
            face.panel(0,.052,top/2,span,top,rooms[(i+2)%4])
            for j in range(1,n,3+i%3):
                face.box(0,.143,j*FLOOR,span+.13,.34,.664,skin)
            for v in (-.497,-.283,.183,.497):
                face.box(v*span,.297,top/2,.397,.864,top+.17,skin)
        front.box(-w*.164,-d*.526,top+1.967,w*.56,d*.46,3.94,skin)
        front.box(-w*.164,-d*.526,top+4.055,w*.587,d*.49,.254,zinc)
        for j in range(2+i%3):
            h = 2.58+.657*j
            front.box(-w*.25+j*.881,-d*.461,top+4.15+h*.5,.162,.174,h,zinc)
            if j==0:
                front.box(-w*.25,-d*.461,top+4.31+h,.331,.321,.29,beacon)
        if i==0:
            sign(front,-4.19,1.537,top-2.746,10.646,4.236,22)
            for j in range(1,n-2):
                z = j*FLOOR
                front.box(0,.661,z,w,1.57,.227,stone)
                front.box(0,1.401,z+.512,w,.171,.984,cream)
                front.box(0,1.423,z+1.071,w,.221,.087,aluminium)
                for k in range(5):
                    u = (k-2)*4.52
                    if (j+k)%3:
                        front.box(u,.963,z+2.97,.604,.165,.092,
                                  amber if (j+k)%5 else white)
                    front.box(u-2.23,.863,z+1.55,.143,1.08,3.11,enamel)

    # External fit-out of the corner office in arc_right. Keep the curtain
    # wall in place behind the projecting conference room and sun screens.
    front = Face(m,37.4,-37.,-.128)
    sx,sy,_ = front.at(-10.,-9.,0.)
    flank = Face(m,sx,sy,front.yaw-pi/2)
    brass = m.mat((.237,.135,.063),.27,.47)
    timber = m.mat((.326,.169,.083),.61,emit=(.053,.023,.007))
    shade = m.mat((.289,.313,.312),.51,emit=(.045,.049,.051))
    linen = m.mat((.421,.337,.221),.71,emit=(.217,.138,.069))
    pendant = m.mat((.493,.313,.141),emit=(1.22,.741,.323))
    anode = m.mat((.067,.077,.084),.26,.38,kind=16)

    # Upper plant deck set behind a perforated parapet. The two little
    # rooftop beacons on the original street elevation are left uncovered.
    front.box(-5.41,-4.71,37.32,6.97,5.21,2.53,enamel)
    front.box(-5.41,-4.71,38.62,7.17,5.46,.149,aluminium)
    for i in range(8):
        front.box(-5.41,-2.037,36.35+.274*i,6.82,.228,.158,iron)
    for i in range(3):
        front.box(-7.73+i*2.21,-4.16,39.13,.141,.112,1.134,zinc)
    for f,length,centre in ((front,12.35,-3.82),(flank,7.65,5.162)):
        f.box(centre,.449,31.41,length,.412,3.048,anode)
        for i in range(12):
            f.box(centre,.733,30.17+.212*i,length,.323,.111,zinc if i%4==0 else iron)
        for j in range(5):
            f.box(centre+length*(j/4-.5),.83,31.46,.091,.287,2.88,enamel)
        f.box(centre,.587,32.821,length+.31,1.004,.198,aluminium)

    # Blinds fall in groups of desks rather than across a whole floor.
    # Keep all edges on the 13 by 12 bay grid of the glazed shell.
    for f,span,bays,blocks in (
            (front,20.,13,((0,6,(.77,1.52,1.54,1.12)),(2,1,(2.,2.,1.37)),
                           (4,5,(.62,1.03,1.43)),(5,10,(1.93,1.96)),
                           (7,2,(.58,1.03,1.91,1.91)),(9,6,(1.3,.91)))),
            (flank,18.,12,((0,3,(1.93,1.93,.88)),(3,5,(1.12,.33,1.38,.74)),
                           (5,7,(2.,1.83,1.91,1.54)),(7,3,(.99,1.54,1.33)),
                           (8,6,(.93,.94)),(9,7,(1.91,1.91,1.91,1.77))))):
        pitch = span/bays
        for floor,start,drops in blocks:
            head = 36-floor*FLOOR-.309
            for j,h in enumerate(drops):
                u = (start+j+.5)*pitch-span*.5
                f.panel(u,.243,head-h*.5,pitch-.154,h,linen if floor in (4,8) else shade)
                f.panel(u,.266,head-h,pitch-.113,.082,zinc)
                for k in range(1,round(h/.153)):
                    f.panel(u,.257,head-k*.153,pitch-.172,.028,anode)
        # Two deep horizontal reveals, not a ribbon around every slab.
        for j in (3,8):
            f.box(0,.431,36-j*FLOOR-.046,span+.52,.867,.19,anode)
            f.box(0,.854,36-j*FLOOR-.107,span+.62,.136,.117,zinc)

    # A timber-lined meeting room cantilevered over the corner. The long
    # table sits behind the sill so the pendant cords and chairs move in
    # parallax against the existing wall when the driver turns.
    def meeting(f,mid,width,z,depth,seats):
        f.box(mid,.562,z+1.594,width,.223,3.119,timber)
        f.panel(mid,.687,z+1.782,width-.385,2.339,linen)
        for h in (.144,3.14):
            f.box(mid,depth*.5,z+h,width+.39,depth+.24,.267,anode)
            f.box(mid,depth+.13,z+h+.076,width+.463,.193,.084,brass)
        f.box(mid,depth,z+.595,width,.183,.706,glass)
        f.box(mid,depth,z+.931,width,.155,.078,zinc)
        for i in range(seats+1):
            u = mid+width*(i/seats-.5)
            f.box(u,depth,z+1.613,.111,.235,3.02,anode)
            if i==seats:
                break
            x = u+.51*width/seats
            f.box(x,depth-.547,z+1.143,.537,.187,.608,iron)
            if i%2:
                f.box(x-.224,1.423,z+2.747,.031,.038,.59,zinc)
                f.box(x-.224,1.423,z+2.411,.469,.398,.209,pendant)
        f.box(mid,1.403,z+.972,width-.83,.86,.138,brass)
        f.box(mid,1.44,z+2.988,width-.46,.149,.071,counter)
        for direction in (-1,1):
            f.box(mid+direction*width*.5,depth*.5,z+1.546,.129,depth,2.842,anode)
            f.box(mid+direction*width*.31,1.4,z+.577,.121,.724,.786,iron)

    meeting(front,-3.85,12.29,36-7*FLOOR,2.61,8)
    meeting(flank,4.49,8.96,36-7*FLOOR,2.53,6)
    for x in (-6.98,-5.21):
        m.ball(front.at(x,1.01,14.214),(.232,.147,.32),iron,6,4)
        m.ball(front.at(x-.083,1.087,14.575),(.118,.111,.152),seal,6,4)
    for i in range(8):
        front.box(-9.87+i*.277,.572,7.676,.134,.921,10.064,brass)

    # Rooftop access to the car park, clear of the cars on either side of
    # the aisle. A high landing and a vented return break the open skyline.
    deck = Face(m,19.82,-58.84,-pi/2)
    roof_z = -.89+3*3.041
    deck.box(8.107,-3.23,roof_z+1.69,5.647,5.149,3.373,enamel)
    deck.box(8.107,-2.983,roof_z+3.41,5.985,6.355,.267,zinc)
    deck.box(8.079,-.312,roof_z+3.211,5.804,1.082,.152,iron)
    deck.panel(8.081,-.641,roof_z+1.62,5.43,2.97,shade)
    deck.box(7.24,-.54,roof_z+1.167,1.91,.331,2.332,anode)
    for u in (6.801,7.662):
        deck.panel(u,-.354,roof_z+1.393,.739,1.435,counter)
        deck.box(u,-.289,roof_z+1.012,.811,.096,.091,zinc)
    deck.box(7.255,-.401,roof_z+2.571,.747,.292,.267,mint)
    for i in range(10):
        deck.box(9.497,-.52,roof_z+1.38+i*.146,2.04,.324,.077,iron)
    # A small translucent canopy over the pedestrian strip, with a visible
    # soffit and beams. Keep the driver's sightline to the loading hatch.
    for u in (-5.44,-.04,5.444):
        deck.box(u,-.328,roof_z+1.658,.177,.203,3.31,zinc)
        deck.box(u,-1.479,roof_z+3.154,.163,3.325,.196,iron)
        m.tube(deck.at(u,-.329,roof_z+2.16),deck.at(u,-1.763,roof_z+3.154),.076,zinc,5)
    deck.box(.05,-1.481,roof_z+3.285,11.27,3.315,.147,anode)
    deck.box(.05,.126,roof_z+3.275,11.306,.26,.343,enamel)
    for u in (-2.714,2.668):
        deck.box(u,-1.26,roof_z+3.182,5.221,2.535,.078,soffit)
    deck.box(2.881,-.733,roof_z+3.127,1.433,.263,.081,white)

    # The enclosed stairs stop at the last covered storey. Two exposed
    # flights to the roof pass over the station canopy, outside the deck.
    low = roof_z-3.041
    for z in (9.031,9.392):
        deck.box(-6.437,.272,z,9.252,.073,.073,aluminium)
    for u in (-5.344,-.358):
        deck.box(u,2.729,low+2.189,.142,.144,4.946,anode)
        m.tube(deck.at(u,.197,low-1.473),deck.at(u,2.716,low),.092,zinc,5)
        deck.box(u,1.452,low-.131,.181,2.682,.244,anode)
    for j in range(3):
        z = low+1.5205*j
        u = -4.763 if j==1 else -1.043
        deck.box(u,1.422,z-.103,1.301,2.624,.206,zinc)
        deck.box(u,2.71,z-.112,1.315,.14,.241,anode)
        for h in (.553,1.118):
            deck.box(u,2.71,z+h,1.309,.071,.069,aluminium)
            deck.box(u+(-.622 if j==1 else .622),1.509,z+h,.079,2.478,.073,zinc)
        for x in (u-.601,u+.601):
            deck.box(x,2.711,z+.57,.058,.073,1.136,iron)
        if j==2:
            continue
        v = 1.019 if j==0 else 2.149
        a,b = (-1.689,-4.117) if j==0 else (-4.117,-1.689)
        for k in range(9):
            x = a+(b-a)*(k+.5)/9
            h = z+(k+1)*1.5205/9
            deck.box(x,v,h-.048,.281,1.108,.091,enamel)
            deck.box(x,v+.542,h-.023,.283,.051,.046,aluminium)
        for out in (v-.537,v+.537):
            for lift,r,metal in ((-.074,.118,anode),(1.11,.047,aluminium),(.558,.028,zinc)):
                m.tube(deck.at(a,out,z+lift),deck.at(b,out,z+lift+1.5205),r,metal,4)
            for k in range(5):
                deck.box(a+(b-a)*k/4,out,z+.551+1.5205*k/4,.057,.055,1.138,zinc)
    # Light under the intermediate platform and a shaded fixture over
    # the upper landing, kept to the outside of the hatchback below.
    deck.box(-4.769,2.196,low+1.291,.943,.318,.086,soffit)
    deck.box(-.909,2.683,roof_z+1.493,1.228,.231,.272,iron)
    deck.panel(-.909,2.808,roof_z+1.482,1.117,.141,counter)
