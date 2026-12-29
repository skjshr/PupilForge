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
    filament=m.mat((.057,.019,.011),.55)
    rubber=m.mat((.010,.012,.014),.72)
    brushed=m.mat((.19,.218,.239),.31,.76)
    polished=m.mat((.54,.567,.578),.14,.89)
    reflector=m.mat((.18,.006,.003),.16,.23,emit=(.15,.002,.001))
    red=m.mat((.31,.005,.002),.21,.06,emit=(1.79,.019,.004),kind=7)
    diode=m.mat((.41,.013,.006),.178,.1,emit=(9.9,.19,.029),kind=7)
    spill=m.mat((.25,.006,.002),.182,.17,emit=(3.13,.036,.009),kind=7)
    return_lens=m.mat((.074,.004,.003),.146,.39,emit=(.042,.001,.001))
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
                # Curved rear glazing and the cabin are fitted in taxi_trim.
                return None
            return lacquer
        skin([[end(u,z,front=front) for u in cuts] for z in levels],panel)
    # The outboard floor is split at both wheelhouses. A single full-width
    # floor would cut straight through the tyres below the axle.
    band([(end(u,1.740),end(u,1.740,front=True)) for u in cuts],roof)
    band([(end(u,.156),end(u,.156,front=True)) for u in cuts if abs(u)<=.736],dark)
    inner=end(.736,.156)[0]
    liner=m.mat((.003,.0035,.0042),.83,kind=1)
    shield=m.mat((.017,.021,.024),.60,kind=1)
    seal=m.mat((.008,.009,.011),.52,kind=1)
    axles=(.78,3.52)

    for s in (-1,1):
        def side(y,z,lift=0):
            w,tail,nose,a,b=section(z)
            ripple=sin((y-tail-a)/(nose-b-tail-a)*tau*.5)
            return s*(w+.013*ripple+lift),y,z

        def points(z):
            _,tail,nose,a,b=section(z)
            gap=sqrt(max(0,.365**2-max(0,z-.322)**2)) if z<.687 else 0.
            return tail+a,axles[0]-gap,axles[0]+gap,axles[1]-gap,axles[1]+gap,nose-b

        rows=sorted(set(levels[:11])|{.322,.615,.641,.660,.672,.680,.685,.687})
        for i in (0,2,4):
            skin([[side(y,z) for y in np.linspace(*points(z)[i:i+2],7)] for z in rows],
                 lambda k,j: skirt if rows[k]<.285 else lacquer)
        # Join the corner returns to the central undertray along the same
        # edge as the outer skin and cap both ends of the sliding-door sill.
        floor=points(.156)
        for front,i in ((False,0),(True,4)):
            ys=np.linspace(*floor[i:i+2],7)
            if front:
                ys=ys[::-1]
            outline=[end(s*u,.156,front=front) for u in half if u>=.736]
            outline.extend(side(y,.156) for y in ys[1:])
            toe=(s*inner,ys[-1],.156)
            for p,q in zip(outline,outline[1:]):
                m.tri(toe,p,q,liner)
        span=np.linspace(*floor[2:4],7)
        band([((s*inner,y,.156),side(y,.156)) for y in span],liner)
        for z0,z1,d0,d1,finish in ((.187,.221,.003,.016,shield),
                                    (.221,.239,.016,.009,skirt),
                                    (.239,.245,.009,.002,seal)):
            band([(side(y,z0,d0),side(y,z1,d1)) for y in span],finish)

        for i,axle in zip((1,3),axles):
            # Every lip vertex comes from the panel cut. A separately
            # tessellated half-circle used to let light through at the crown.
            arch=[(points(z)[i],z) for z in rows[:-1]]
            arch.extend((points(z)[i+1],z) for z in rows[-3::-1])
            hem=[]
            for y,z in arch:
                u=y-.008*(y-axle)/.365
                h=z-.008*max(0,z-.322)/.365
                hem.append((side(y,z),side(y,z,.006),side(u,h,.003),
                            side(u,h,-.022),(s*inner,u,h)))
            for p,q in zip(hem,hem[1:]):
                for k,mat in enumerate((skirt,lacquer,seal,liner)):
                    m.quad(p[k],p[k+1],q[k+1],q[k],mat)
                m.tri((s*inner,axle,.156),p[-1],q[-1],liner)
            for lip in (hem[0],hem[-1]):
                for k in (1,2,3):
                    m.tri(lip[0],lip[k],lip[k+1],liner)
                m.tri(lip[0],lip[-1],(s*inner,lip[0][1],.156),liner)
            # The splash flap is clamped into the back of the liner.
            m.quad((s*.633,axle-.36,.23),(s*.821,axle-.36,.23),
                   (s*.827,axle-.39,.106),(s*.636,axle-.392,.115),seal)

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
        # Fleet stripes and rear sliding-door rail.
        for z,h,mat in ((.782,.023,crest),(.818,.008,white),(.862,.033,skirt)):
            band([(side(y,z,.005),side(y,z+h,.005)) for y in np.linspace(.355,3.11,10)],mat)
        m.tube(side(3.031,1.063),(s*.99,3.048,1.128),.032,skirt,9)
        m.ball((s*.990,3.021,1.143),(.118,.068,.080),lacquer,16,8)
        m.ball((s*.989,2.981,1.143),(.110,.035,.071),smoked,12,6)
        m.box((s*1.055,3.015,1.131),(.101,.074,.008),clear)
    # Parcel shelf and rear screen seals. The adjustable head restraints
    # and fitted fabric covers share a frame in taxi_trim.
    m.box((0,.747,1.555),(1.272,1.12,.032),seats)
    m.box((0,.466,1.097),(1.35,.636,.047),dark)
    m.box((0,.462,1.174),(1.24,.18,.16),seats)
    for s in (-1,1):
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
        lens(lamp,.013,dark)
        lens(lamp,.018,reflector,.046,.954)
        # Separate the unlit reversing/indicator chambers from the light
        # guide. Each upper reflector cell has a bright core and a weaker
        # return; the guide fades before the pointed end of the housing.
        lens(lamp[:4],.021,return_lens,.102,.902)
        lens(lamp[2:4],.025,clear,.34,.63)
        lens(lamp[3:-2],.023,red,.13,.246)
        lens(lamp[3:-1],.024,red,.704,.78)
        for i,z in enumerate(np.linspace(.961,1.486,19)):
            if i in (5,15):
                continue
            rows=[(h,*(np.interp(h,[p[0] for p in lamp],[p[k] for p in lamp])
                       for k in (1,2))) for h in (z,z+.011)]
            lens(rows,.026,spill,.218,.659)
            lens(rows,.028,diode if 0<i<16 else red,.275,.48+.065*sin(i*.39))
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

    # Unsprung assembly. All rolling parts share the road-referenced axle
    # transform while the caliper and control arms stay clear of the spokes.
    tyre=m.mat((.019,.021,.024),.39,kind=1)
    tread=m.mat((.022,.024,.026),.328,kind=1)
    shoulder=m.mat((.027,.029,.032),.286,kind=1)
    groove=m.mat((.004,.005,.006),.78,kind=1)
    alloy=m.mat((.227,.24,.255),.313,.54,kind=1)
    bright=m.mat((.347,.362,.366),.235,.73,kind=1)
    barrel=m.mat((.042,.047,.051),.413,.54,kind=1)
    friction=m.mat((.146,.139,.129),.348,.68,kind=1)
    casting=m.mat((.066,.061,.056),.464,.38,kind=1)
    for axle in axles:
        m.tube((-.757,axle,.322),(.757,axle,.322),.038,shield,8)
        for s in (-1,1):
            m.tube((s*.566,axle,.588),(s*.612,axle,.247),.031,shield,7)
            m.tube((s*.42,axle-.157,.174),(s*.690,axle,.245),.028,shield,6)
            m.tube((s*.679,axle,.322),(s*.752,axle,.322),.061,barrel,12)
            m.box((s*.765,axle-.131,.333),(.080,.051,.112),casting)
            m.box((s*.802,axle-.123,.333),(.015,.045,.080),barrel)
            start=len(m.points)

            def wheel(dx,r,a):
                return s*(.746+dx),axle+r*cos(a),.322+r*sin(a)

            def lathe(profile,count):
                # Shared angular tangent across the last/first slice. A small
                # phase offset staggers contact across the four tread lands.
                rings=[]
                for j,(x,r,mat,phase) in enumerate(profile):
                    xa,ra=profile[max(0,j-1)][:2]
                    xb,rb=profile[min(len(profile)-1,j+1)][:2]
                    inv=1/sqrt((xb-xa)**2+(rb-ra)**2)
                    nx,nr=s*(ra-rb)*inv,(xb-xa)*inv
                    row=[]
                    for i in range(count):
                        a=(i+phase)*tau/count
                        row.append((wheel(x,r,a),(nx,nr*cos(a),nr*sin(a))))
                    rings.append(row)
                for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
                    for k in range(count):
                        pts,ns=zip(lo[k-1],lo[k],hi[k],hi[k-1])
                        m.quad(*pts,profile[j][2],ns)

            # A 195 mm road tyre with a wet shoulder and a moulded bead.
            # The crown compresses about 1.4 mm into the road at the patch.
            profile=[(-.089,.194,tyre,0),(-.098,.262,tyre,0),
                     (-.086,.308,shoulder,0),(-.068,.321,tread,0)]
            for i,x in enumerate((-.039,0,.039)):
                profile.extend(((x-.004,.3234,groove,.25*i),
                                (x,.316,groove,.25*i+.125),
                                (x+.004,.3234,tread,.25*i+.25)))
            profile.extend(((.07,.321,shoulder,.75),(.087,.308,shoulder,.75),
                            (.096,.286,tyre,.75),(.098,.254,tyre,.75),
                            (.094,.226,tyre,.75),(.093,.216,seal,.75),
                            (.095,.211,tyre,.75),(.089,.194,groove,.75),
                            (-.089,.194,groove,0)))
            lathe(profile,40)
            # Recessed steel barrel, bright rolled lip and the swept faces
            # of the brake disc. The fixed caliper wraps around its rear edge.
            lathe([(-.096,.202,barrel,0),(-.091,.181,barrel,0),
                   (.072,.178,barrel,0),(.091,.183,alloy,0),
                   (.103,.194,bright,0),(.099,.202,alloy,0),(.091,.204,alloy,0)],32)
            lathe([(.017,.042,casting,0),(.017,.146,barrel,0),
                   (.034,.146,friction,0),(.035,.092,casting,0),
                   (.050,.080,barrel,0),(.050,.041,barrel,0)],24)
            m.tube(wheel(.011,0,0),wheel(.089,0,0),.068,barrel,16)
            m.tube(wheel(.089,0,0),wheel(.108,0,0),.072,alloy,20)
            m.tube(wheel(.108,0,0),wheel(.112,0,0),.032,bright,14)
            m.tube(wheel(.112,0,0),wheel(.113,0,0),.026,barrel,14)
            # Dished wheel cover with ten tapered vents and recessed nuts.
            for i in range(10):
                a=i*tau/10
                if not i%2:
                    m.tube(wheel(.107,.048,a),wheel(.109,.048,a),.012,barrel,7)
                    m.tube(wheel(.109,.048,a),wheel(.114,.048,a),.008,bright,6)
                previous=None
                for r,dx,offset,width in ((.064,.108,0,.308),
                                          (.117,.106,.027,.173),
                                          (.185,.096,.078,.226)):
                    row=[wheel(dx+depth,r,a+offset+w*width) for depth,w in
                         ((-.022,-.92),(-.005,-1.),(0,-.77),(.002,.66),(-.005,1.),(-.022,.91))]
                    if previous:
                        for k,mat in enumerate((barrel,bright,alloy,alloy,barrel)):
                            m.quad(previous[k],previous[k+1],row[k+1],row[k],mat)
                    previous=row
            m.spin(start,axle,.322)

    from . import taxi_trim
    taxi_trim.build(m)
