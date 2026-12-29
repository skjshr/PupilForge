"""Compact Japanese fleet cab. All graphics, including registration, use geometry."""
from math import cos, sin, sqrt, tau

import numpy as np


# Height, half width, aft and fore sections, length of the curved corners.
_PROFILE = np.array([
    (.156, .716, .146, 4.258, .199, .196),
    (.211, .793, .071, 4.307, .183, .229),
    (.285, .837, .039, 4.347, .157, .256),
    (.310, .864, .031, 4.363, .152, .262),
    (.401, .875, .003, 4.379, .148, .258),
    (.443, .880, .000, 4.380, .146, .258),
    (.482, .877, .006, 4.371, .147, .258),
    (.501, .871, .024, 4.368, .143, .239),
    (.530, .855, .065, 4.328, .138, .217),
    (.586, .850, .074, 4.315, .136, .217),
    (.748, .861, .069, 4.305, .135, .214),
    (.782, .871, .068, 4.301, .137, .210),
    (.825, .872, .071, 4.258, .136, .178),
    (.850, .866, .076, 4.209, .136, .169),
    (.885, .861, .079, 4.033, .135, .148),
    (.958, .855, .087, 3.510, .133, .125),
    (.992, .848, .089, 3.383, .134, .120),
    (1.040,.836, .094, 3.335, .143, .119),
    (1.088,.829, .098, 3.290, .143, .117),
    (1.317,.789, .131, 3.066, .135, .115),
    (1.536,.743, .174, 2.808, .130, .111),
    (1.570,.732, .185, 2.746, .126, .100),
    (1.601,.720, .198, 2.677, .126, .099),
    (1.642,.704, .227, 2.589, .129, .093),
    (1.678,.688, .263, 2.496, .135, .091),
    (1.714,.632, .339, 2.352, .110, .084),
    (1.733,.538, .458, 2.234, .092, .063),
    (1.740,.422, .610, 2.072, .080, .058),
])


def build(m):
    lacquer=m.mat((.012,.029,.061),.144,.25,kind=3)
    roof=m.mat((.343,.384,.392),.213,.23)
    skirt=m.mat((.032,.038,.044),.37,.27)
    smoked=m.mat((.007,.012,.020),.086,.052,kind=4)
    dark=m.mat((.005,.007,.009),.50)
    seats=m.mat((.017,.021,.026),.76)
    headrest=m.mat((.052,.063,.070),.88)
    filament=m.mat((.057,.019,.011),.55)
    rubber=m.mat((.010,.012,.014),.72)
    brushed=m.mat((.19,.218,.239),.31,.76)
    polished=m.mat((.54,.567,.578),.14,.89)
    reflector=m.mat((.18,.006,.003),.16,.23,emit=(.15,.002,.001))
    red=m.mat((.31,.005,.002),.21,.06,emit=(4.1,.036,.007),kind=7)
    diode=m.mat((.41,.013,.006),.178,.1,emit=(13.3,.22,.025),kind=7)
    indicator=m.mat((.47,.155,.011),.274,.38,emit=(.18,.05,.002))
    stop=m.mat((.111,.001,.002),.22,.07,emit=(12.,.18,.028),kind=8)
    clear=m.mat((.38,.402,.422),.13,.29)
    white=m.mat((.55,.55,.49),.53,.04,emit=(.14,.136,.112))
    plate=m.mat((.015,.089,.057),.46,.04,emit=(.001,.019,.007))
    crest=m.mat((.42,.245,.068),.24,.61,emit=(.068,.032,.009))
    decal=m.mat((.018,.172,.22),.38,.04,emit=(.011,.091,.147))
    ivory=m.mat((.72,.60,.39),.37,.07,emit=(1.66,1.186,.584))
    amber=m.mat((.68,.215,.019),.23,.08,emit=(3.06,.722,.042))
    projector=m.mat((.63,.67,.72),.17,.09,emit=(4.26,4.87,6.18))

    def band(vertices,material):
        for (a,b),(c,d) in zip(vertices,vertices[1:]):
            m.quad(a,b,d,c,material)

    def skin(rows,material):
        p=np.asarray(rows)
        u,v=np.gradient(p,axis=(1,0))
        n=np.cross(u,v)
        n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-14)
        for i in range(len(rows)-1):
            for j in range(len(rows[i])-1):
                mat=material(i,j) if callable(material) else material
                if mat is not None:
                    m.quad(p[i,j],p[i,j+1],p[i+1,j+1],p[i+1,j],mat,
                           (n[i,j],n[i,j+1],n[i+1,j+1],n[i+1,j]))

    def rail(pts,r,mat):
        for a,b in zip(pts,pts[1:]):
            m.tube(a,b,r,mat,5)

    def section(z):
        k=max(1,min(len(_PROFILE)-1,_PROFILE[:,0].searchsorted(z)))
        lo,hi=_PROFILE[k-1:k+1]
        return lo[1:]+(hi[1:]-lo[1:])*((z-lo[0])/(hi[0]-lo[0]))

    def end(u,z,out=0,front=False):
        w,tail,nose,a,b=section(z)
        sweep=.22*u*u+.78*(1-sqrt(max(0,1-u**6)))
        if front:
            return u*w,nose-b*sweep+out,z
        pocket=.044*min(1,max(0,(z-.530)/.056),max(0,(.825-z)/.077))
        pocket*=min(1,max(0,(.412-abs(u))/.14))
        return u*w,tail+a*sweep+pocket-out,z

    half=[0,.105,.238,.273,.32,.412,.58,.664,.736,.785,.82,.856,.89,
          .925,.946,.963,.978,.99,.998,1.]
    cuts=[-i for i in half[:0:-1]]+half
    levels=_PROFILE[:,0]
    for front in (False,True):
        def panel(i,j):
            z=levels[i]
            u=abs((cuts[j]+cuts[j+1])*.5)
            if z<.285:
                return skirt
            if z>=1.642 or (front and .85<=z<.992):
                return roof
            if .992<=z<1.601 and u<.856:
                if z<1.040 or z>=1.570 or u>.82:
                    return dark
                if front or z<1.088 or z>=1.536 or u>.785:
                    return smoked
                # Open recess with a second tinted pane behind the seat backs.
                return None
            return lacquer
        skin([[end(u,z,front=front) for u in cuts] for z in levels],panel)
    for z,mat in ((.156,dark),(1.740,roof)):
        band([(end(u,z),end(u,z,front=True)) for u in cuts],mat)

    for s in (-1,1):
        def side(y,z,lift=0):
            w,tail,nose,a,b=section(z)
            ripple=sin((y-tail-a)/(nose-b-tail-a)*tau*.5)
            return s*(w+.013*ripple+lift),y,z

        def points(z):
            w,tail,nose,a,b=section(z)
            gap=sqrt(max(0,.365**2-max(0,z-.322)**2))
            return tail+a,.78-gap,.78+gap,3.52-gap,3.52+gap,nose-b

        rows=sorted(set(levels[:11])|{.615,.651,.672,.684,.687})
        for i in (0,2,4):
            skin([[side(y,z) for y in np.linspace(*points(z)[i:i+2],7)] for z in rows],
                 lambda k,j: skirt if rows[k]<.285 else lacquer)
        for axle in (.78,3.52):
            edge=[(axle-.365,.156)]
            edge+=[(axle-.365*cos(a),.322+.365*sin(a)) for a in np.linspace(0,tau/2,15)]
            edge.append((axle+.365,.156))
            band([(side(y,z),(s*.538,y,z)) for y,z in edge],dark)
            rail([side(y,z,.002) for y,z in edge],.008,skirt)

        def along(f,z,lift=0):
            _,tail,nose,a,b=section(z)
            return side(tail+a+f*(nose-b-tail-a),z,lift)
        upper=levels[10:]
        columns=(0,.032,.083,.205,.267,.285,.324,.468,.592,.627,.653,
                 .685,.779,.863,.93,.958,.978,1.)
        def doors(i,j):
            z=upper[i]
            if z>=1.642:
                return roof
            if .992<=z<1.601:
                if z<1.04 or z>=1.570 or j in (0,1,4,5,9,10,14,15,16):
                    return dark
                return smoked
            return lacquer
        skin([[along(t,z) for t in columns] for z in upper],doors)
        for z,r,mat in ((.996,.009,polished),(.759,.005,brushed),(1.610,.008,polished)):
            rail([along(t,z,.009) for t in (0,.08,.28,.53,.74,.93,1)],r,mat)
        for y in (1.192,2.244,3.117):
            rail([side(y,z,.003) for z in (.209,.31,.50,.586,.748,.782,.825,.885,.958,.992)],.0031,dark)
        for y in (1.914,2.383):
            m.ball(side(y,.924),(.011,.094,.03),skirt,12,6)
            m.tube(side(y-.081,.931,.019),side(y+.081,.931,.019),.014,polished,8)
        # Fleet stripes, rear sliding-door rail, quarter-panel marker.
        for z,h,mat in ((.782,.023,crest),(.818,.008,white),(.862,.033,skirt)):
            band([(side(y,z,.005),side(y,z+h,.005)) for y in np.linspace(.355,3.11,10)],mat)
        m.ball(side(2.717,.588),(.018,.248,.109),white,16,8)
        m.ball(side(2.717,.588,.007),(.019,.105,.088),decal,14,6)
        m.tube(side(3.031,1.063),(s*.99,3.048,1.128),.032,skirt,9)
        m.ball((s*.990,3.021,1.143),(.118,.068,.080),lacquer,16,8)
        m.ball((s*.989,2.981,1.143),(.110,.035,.071),smoked,12,6)
        m.box((s*1.055,3.015,1.131),(.101,.074,.008),clear)
    # Rear cabin, retracting head restraints, parcel shelf and rear screen seals.
    m.box((0,1.309,1.303),(1.45,.04,.632),smoked)
    m.box((0,.747,1.555),(1.272,1.12,.032),seats)
    m.box((0,.466,1.097),(1.35,.636,.047),dark)
    m.box((0,.462,1.174),(1.24,.18,.16),seats)
    for s in (-1,1):
        m.box((s*.649,.695,1.302),(.061,1.107,.456),dark)
        for x in (.289,.418):
            m.tube((s*x,.458,1.185),(s*x,.458,1.363),.009,brushed,6)
        m.ball((s*.356,.470,1.325),(.154,.094,.125),seats,14,7)
        m.ball((s*.356,.466,1.376),(.151,.090,.076),headrest,18,9)
        m.tube((s*.617,.203,1.460),(s*.500,.454,1.165),.014,rubber,6)
        # Dispatch credentials and two inspection seals attached to rear glass.
        if s==1:
            for x,z,r,mat in ((.558,1.158,.039,decal),(.466,1.163,.038,crest)):
                m.tube((x,.114,z),(x,.117,z),r,mat,14)
                m.box((x,.113,z),(.056,.003,.013),white)
        else:
            m.box((-.478,.141,1.158),(.215,.006,.059),decal)
            m.box((-.541,.137,1.158),(.062,.003,.051),white)
            for z in (1.147,1.164):
                m.box((-.437,.137,z),(.106,.003,.006),white)
        rail([end(s*.786,z,.005) for z in (1.04,1.088,1.317,1.536,1.57)],.009,dark)
        # Chrome handle and embossed rear gate shut line.
        rail([end(s*u,z,.005) for u,z in ((0,.526),(.42,.526),(.673,.526),
              (.728,.552),(.735,.586),(.739,.748),(.74,.946),(.779,1.039))],.004,dark)
        band([(end(s*u,.817,.009),end(s*u,.850,.009)) for u in half if u<=.736],polished)
        band([(end(s*u,.854,.003),end(s*u,.876,.003)) for u in half if u<=.736],dark)
        band([(end(s*u,.306,.004),end(s*u,.328,.004)) for u in half if .664<=u<=.946],reflector)
        for x in (.26,.68):
            m.tube(end(s*x,.419,.007),end(s*x,.419,.010),.013,skirt,8)
        # Tail-lamp housing wraps upward past the rear glass to the roof.
        lamp=[(.741,.885,.933),(.758,.787,.964),(.85,.752,.97),(.94,.759,.955),
              (1.015,.776,.944),(1.087,.80,.934),(1.28,.807,.938),(1.47,.836,.926),
              (1.542,.875,.91),(1.553,.891,.899)]
        def lens(profile,lift,mat,lo=0.,hi=1.):
            band([(end(s*(a+(b-a)*lo),z,lift),end(s*(a+(b-a)*hi),z,lift))
                  for z,a,b in profile],mat)
        for lift,mat,lo,hi in ((.013,dark,0,1),(.018,reflector,.046,.954),
                               (.024,red,.135,.31),(.024,red,.65,.77)):
            lens(lamp,lift,mat,lo,hi)
        lens(lamp[1:4],.025,clear,.38,.60)
        for z in np.linspace(.885,1.490,23):
            a,b=(np.interp(z,[p[0] for p in lamp],[p[i] for p in lamp]) for i in (1,2))
            lens([(z,a,b),(z+.012,a,b)],.028,diode,.215,.578)
        lens([(.796,.782,.948),(.844,.77,.959)],.027,indicator,.42,.78)
        band([(end(s*u,.389,.009,True),end(s*u,.727,.009,True))
              for u in half if u<.58],skirt)
        band([(end(s*u,.702,.012,True),end(s*u,.826,.012,True))
              for u in half if .58<=u<=.95],projector)
        for z in (.412,.482,.525,.579,.640,.673):
            rail([end(s*u,z,.023,True) for u in (0,.24,.48,.55)],.009,polished)
    for z in np.linspace(1.105,1.511,15):
        rail([end(u,z) for u in (-.77,-.34,.34,.77)],.0007,filament)
    # A sprung wiper, spoiler with inset high stop lamp and radio antenna.
    rail([(-.034,.071,1.064),(.149,.099,1.136),(.249,.109,1.183)],.011,dark)
    rail([(.056,.098,1.136),(.247,.110,1.184),(.480,.126,1.242)],.009,dark)
    m.tube((-.034,.067,1.064),(-.034,.121,1.064),.022,dark,8)
    skin([[(u*.708,.073+y+.051*u*u,z-.049*u*u) for u in np.linspace(-1,1,23)]
          for y,z in ((.197,1.622),(.005,1.605),(0,1.644),(.197,1.675))],roof)
    m.box((0,.078,1.613),(.427,.038,.022),stop)
    m.tube((.370,.662,1.739),(.379,.585,1.844),.005,dark,6)
    # Warm taxi dome with a star and cutouts in the illuminated fascia.
    m.box((0,1.773,1.761),(.399,.211,.049),skirt)
    m.ball((0,1.752,1.789),(.222,.108,.108),ivory,24,12)
    m.box((0,1.710,1.806),(.268,.138,.084),ivory)
    for s in (-1,1):
        m.ball((s*.194,1.746,1.798),(.037,.086,.057),amber,14,6)
        m.box((s*.087,1.637,1.806),(.057,.012,.014),plate)
    for i in range(5):
        a=i*tau/5
        m.tri((0,1.632,1.806),(.029*sin(a),1.632,1.806+.029*cos(a)),
              (.029*sin(a+tau*.4),1.632,1.806+.029*cos(a+tau*.4)),plate)
    # Green registration plate. Separate bars, screws and downlighting.
    m.box((0,.097,.663),(.359,.024,.181),brushed)
    m.box((0,.081,.663),(.329,.012,.166),plate)
    for s in (-1,1):
        m.tube((s*.116,.073,.718),(s*.116,.082,.718),.006,polished,6)
        m.box((s*.110,.061,.762),(.054,.044,.010),ivory)
    def stamp(x,z,glyph,k):
        bars=[(0,1,1,.18),(.48,.5,.19,1),(.48,-.5,.19,1),(0,-1,1,.18),
              (-.48,-.5,.19,1),(-.48,.5,.19,1),(0,0,1,.18)]
        for idx in glyph:
            dx,dz,w,h=bars[int(idx)]
            m.box((x+dx*k,.074,z+dz*k),(w*k,.003,h*k),white)
    for x,code in zip((-.083,-.029,.063,.119),("01236","012345","02356","012")):
        stamp(x,.640,code,.036)
    stamp(.018,.64,"6",.021)
    for x,code in zip((.016,.037,.058),("02356","012345","012345")):
        stamp(x,.717,code,.012)
    for x,z in ((-.048,.724),(-.055,.710),(-.041,.71)):
        stamp(x,z,"012345",.005)
    for x in (-.024,-.015,-.006):
        m.box((x,.073,.717),(.003,.004,.026),white)
    stamp(-.134,.631,"02356",.012)
    # Offset fleet number pressed into the tailgate trim.
    for u in (.490,.558,.626):
        x,y,z=end(-u,.746,.005)
        rail([(x-.014,y,z-.010),(x,y,z+.009),(x+.014,y,z-.010)],.0035,polished)
    m.ball((0,.054,.929),(.053,.012,.029),polished,12,6)
    m.ball((0,.048,.929),(.038,.012,.020),decal,12,6)

    # Independent spinning hubs and tire shoulders. The contact patch stays level.
    for axle in (.78,3.52):
        m.tube((-.719,axle,.318),(.719,axle,.318),.045,skirt,8)
        for s in (-1,1):
            m.tube((s*.581,axle+.051,.346),(s*.587,axle+.258,.180),.027,brushed,7)
            m.tube((s*.394,axle-.157,.173),(s*.677,axle,.238),.027,skirt,6)
            def wheel(dx,r,a):
                return s*(.746+dx),axle+r*cos(a),max(0,.322+r*sin(a))
            angles=np.linspace(0,tau,29)
            wall=[(-.100,.194),(-.109,.263),(-.078,.313),(-.055,.324)]
            for d in (-.034,.013,.044):
                wall.extend(((d-.004,.325),(d,.319),(d+.004,.325)))
            wall.extend(((.069,.321),(.092,.304),(.109,.267),(.104,.2),(-.100,.194)))
            skin([[wheel(dx,r,a) for a in angles] for dx,r in wall],rubber)
            start=len(m.points)
            skin([[wheel(dx,r,a) for a in angles] for dx,r in
                  ((-.069,.205),(.078,.204),(.107,.211),(.114,.209),(.118,.187))],brushed)
            for x0,x1,r,mat in ((.048,.073,.179,skirt),(.086,.122,.078,brushed),(.122,.129,.036,polished)):
                m.tube(wheel(x0,0,0),wheel(x1,0,0),r,mat,18)
            for i in range(10):
                a=i*tau/10
                m.quad(wheel(.12,.072,a-.17),wheel(.12,.072,a+.17),
                       wheel(.112,.197,a+.181),wheel(.112,.197,a-.057),polished)
                if not i%2:
                    m.tube(wheel(.122,.054,a),wheel(.131,.054,a),.008,dark,6)
            m.spin(start,axle,.322)
