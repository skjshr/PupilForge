"""Fleet livery, occupied cabin and optical trim for the compact taxi."""
from math import cos, exp, hypot, pi, sin, sqrt, tau

import numpy as np


def _strip(m, edges, material):
    for (a,b),(c,d) in zip(edges,edges[1:]):
        m.quad(a,b,d,c,material)


def _rail(m, points, radius, material, sides=5):
    for a,b in zip(points,points[1:]):
        m.tube(a,b,radius,material,sides)


def _fleet_number(m,point,material):
    """The same compact 057 stencil on the gate and both sliding doors."""
    for offset,digit in zip((-1.52,0.,1.52),('abcdef','acdfg','abc')):
        for segment in digit:
            j='abcdefg'.index(segment)
            u,v=((0,.93),(.52,.46),(.52,-.46),(0,-.93),(-.52,-.46),
                 (-.52,.46),(0,0))[j]
            w,h=(.59,.087) if j in (0,3,6) else (.086,.438)
            m.quad(*(point(offset+u+x,v+y) for x,y in ((-w,-h),(w,-h),(w,h),(-w,h))),
                   material)


def _loft(m, sections, material, sides=12):
    """Rings of varying width and rake, with +Y facing front."""
    previous=None
    for x,y,z,w,r in sections:
        ring=[(x+w*sin(a*tau/sides),y+r*cos(a*tau/sides),z) for a in range(sides)]
        if previous:
            for j in range(sides):
                mat=material(j) if callable(material) else material
                m.quad(previous[j-1],previous[j],ring[j],ring[j-1],mat)
        previous=ring


def _surface(m,rows,material):
    """A smooth open-ended sweep with no split at the meridian."""
    p=np.asarray(rows)
    n=np.cross(np.roll(p,-1,axis=1)-np.roll(p,1,axis=1),np.gradient(p,axis=0))
    n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1.e-12)
    for i in range(len(p)-1):
        for j in range(len(p[i])):
            mat=material(i,j) if callable(material) else material
            m.quad(p[i,j-1],p[i,j],p[i+1,j],p[i+1,j-1],mat,
                   (n[i,j-1],n[i,j],n[i+1,j],n[i+1,j-1]))


def _driver_face(m,x,y,z,hair,shade):
    """Profile in millimetres relative to eye height. +Y faces the road."""
    # Half-width, forward plane and occiput vary independently, especially
    # at the jaw. The near cheek catches more side spill than the eye socket.
    profile=np.array([(-108,19,77,43),(-103,37,88,9),(-91,53,93,-18),
                      (-79,61,88,-38),(-71,65,92,-45),(-65,67,94,-49),
                      (-59,69,93,-54),(-49,72,91,-61),(-40,74,92,-69),
                      (-35,76,93,-72),(-31,77,93,-74),(-27,78,93,-76),
                      (-22,79,94,-79),(-17,81,94,-81),(-9,82,95,-84),
                      (0,83,95,-89),(8,84,94,-91),(18,85,97,-94),
                      (30,85,97,-96),(51,83,92,-95),(74,76,79,-89),
                      (95,58,65,-76),(112,31,37,-52)])
    def point(h,a,push=0):
        w,front,rear=[np.interp(h,profile[:,0],col) for col in profile.T[1:]]
        u=w*sin(a)
        v=.5*(front+rear+(front-rear)*cos(a))
        if cos(a)>0:
            def bump(cx,cy,rx,ry):
                return exp(-((abs(u)-cx)/rx)**2-((h-cy)/ry)**2)
            v+=(-10*bump(32,2,19,11)+5*bump(31,17,26,8)
                +7*bump(45,-16,22,17)+8.5*bump(0,-6,12,24)
                +13.4*bump(0,-26,14,12)+6*bump(13,-32,11,8)
                +2.5*bump(0,-60,19,6)-6*bump(49,-66,20,18))
        # The driver holds the chin back and sights just left of straight.
        return (x+.001*(u-.07*v),y+.001*(v+.07*u+.041*h+push),z+.001*(h-.026*u))

    skin=[m.mat((.146*k,.073*k,.048*k),.79) for k in (.27,.43,.58,.77,.96,1.12)]
    eyes=m.mat((.112,.087,.066),.63)
    lip=m.mat((.078,.027,.023),.73)
    angles=np.radians((-180,-133,-105,-86,-68,-55,-43,-33,-25,-17,-11,-5,0,
                       5,11,17,25,33,43,55,68,79,89,101,119,143))
    def tone(i,j):
        h=.5*(profile[i,0]+profile[i+1,0])
        a=abs(.5*(angles[j-1]+angles[j]))
        if j==0 or h<-95 or a>1.56:
            return skin[0]
        if (-9<h<8 and .13<a<.79) or (-40<h<-30 and a<.31):
            return skin[1]
        if h<-66 or a>1.17:
            return skin[2]
        if a<.12 or (-27<h<-9 and .29<a<.76):
            return skin[5]
        return skin[3 if a>.85 or h<-46 else 4]
    _surface(m,[[point(h,a) for a in angles] for h in profile[:,0]],tone)
    for s in (-1,1):
        def detail(path,material,lift):
            _strip(m,[(point(h-r,s*a,lift),point(h+r,s*a,lift)) for a,h,r in path],material)
        detail(((.13,16,.8),(.27,19,3.4),(.49,21,3.8),(.73,16,1.2)),hair,2)
        detail(((.19,2,.4),(.33,3,3.3),(.45,3,3),(.6,1,.4)),eyes,2)
        detail(((.295,3,1),(.35,3,3.7),(.42,3,3),(.45,3,.6)),hair,3.2)
        detail(((.18,3,.4),(.35,6,1.6),(.49,5,1.5),(.63,1,.7)),hair,4.1)
        detail(((.054,-34,.6),(.145,-33,2.2),(.21,-32,.4)),hair,2.6)
        detail(((0,-63,3.2),(.11,-64,4.3),(.24,-63,2.7),(.35,-60,.3)),lip,1.6)
        detail(((0,-63,.8),(.155,-63.5,1.3),(.31,-61,.6)),hair,2.8)
    m.ball((x+.083,y-.009,z-.016),(.016,.019,.034),skin[3],10,6)
    m.ball((x+.096,y-.011,z-.014),(.005,.012,.022),shade,8,4)
    m.ball((x+.099,y+.001,z-.019),(.005,.006,.009),skin[4],7,4)
    # A short sideburn, swept temples and a shallow part above the brow.
    rows=[]
    for height,w,r in ((-.08,.068,.071),(-.027,.092,.097),(.023,.096,.114),
                       (.081,.096,.117),(.111,.078,.098),(.134,.047,.062),(.14,.002,.003)):
        row=[]
        for i in range(22):
            a=tau*i/22
            rise=max(0,.063-height)*max(0,cos(a))**.74
            wave=min(1.,w/.069)*(.007*sin(3*a)-.005*sin(a))
            row.append((x+w*sin(a),y-.014+r*cos(a)+height*.043,z+height+rise+wave))
        rows.append(row)
    _surface(m,rows,hair)


def _driver_arms(m,cloth,linen,skin,shade):
    """Gathered suit sleeves and fingers curled around the inclined wheel."""
    lapel=m.mat((.042,.049,.059),.79)
    shadow=m.mat((.015,.018,.026),.85)
    for s in (-1,1):
        rows=[]
        for width,forward,height,radius in (
                (.141,2.31,1.227,.033),(.166,2.33,1.211,.078),
                (.18,2.369,1.171,.082),(.21,2.438,1.071,.064),
                (.217,2.467,1.029,.072),(.216,2.492,1.015,.066),
                (.205,2.521,1.026,.06),(.193,2.542,1.044,.069),
                (.173,2.572,1.067,.058),(.161,2.645,1.104,.05),
                (.16,2.664,1.111,.056),(.158,2.677,1.117,.048),
                (.157,2.691,1.125,.044)):
            rows.append((.416+s*width,forward,height-(.023 if s<0 else 0),radius))
        path=np.asarray(rows)
        frame=np.gradient(path[:,:3],axis=0)
        frame/=np.linalg.norm(frame,axis=1,keepdims=True)
        up=np.cross(frame,(1.,0.,0.))
        up/=np.linalg.norm(up,axis=1,keepdims=True)
        out=np.cross(up,frame)
        a=np.arange(10)*tau/10
        rings=path[:,None,:3]+path[:,None,3:]*(
            np.cos(a)[None,:,None]*out[:,None,:]+np.sin(a)[None,:,None]*up[:,None,:])
        def material(i,j):
            if i==11:
                return linen
            return shadow if i in (4,7,9) else lapel if i in (1,6,10) else cloth
        _surface(m,rings,material)
        # The thumb is on the inner face, with the four tips curling over
        # the front. Stagger the hands a little around the inclined rim.
        angle=1.11 if s>0 else 1.26
        def grip(a,r,d):
            return (.416+s*r*sin(a),2.735+.049*cos(a)+d,1.079+.166*cos(a)+.29*d)
        m.tube(tuple(path[-1,:3]),grip(angle,.181,-.014),.032,skin,8)
        m.ball(grip(angle,.18,-.009),(.038,.033,.045),skin,10,6)
        m.tube(grip(angle,.16,-.015),grip(angle-.24,.152,-.008),.014,skin,7)
        for j in range(4):
            b=angle+(j-1.5)*.108
            m.tube(grip(b,.197,-.014),grip(b,.19,.018),.01,skin,6)
            m.tube(grip(b,.19,.018),grip(b,.164,.021),.009,shade,6)


def _cabin(m,black,steel):
    # The automotive glass shader samples the first material behind each
    # pane. Separate the instrument spill, shadow and light-facing cheek.
    cloth=m.mat((.027,.032,.043),.77)
    seam=m.mat((.061,.070,.079),.74)
    linen=m.mat((.136,.144,.136),.82)
    hair=m.mat((.016,.012,.012),.86)
    skin=m.mat((.122,.062,.042),.78)
    cheek=m.mat((.172,.093,.064),.82)
    shade=m.mat((.063,.031,.024),.87)
    wool=m.mat((.084,.057,.046),.86)
    lcd=m.mat((.019,.045,.063),.37,emit=(.019,.059,.078))
    fare=m.mat((.16,.037,.01),.42,emit=(.52,.074,.016))
    cotton=[m.mat((.158*k,.133*k,.108*k),.87) for k in (.32,.47,.63,.79,1.)]

    # Front bucket seats and head restraints. The fitted covers stop just
    # below their rounded crowns; piping traces the fabric edge.
    for s in (-1,1):
        x=s*.393
        _loft(m,[(x,2.189,.702,.23,.122),(x,2.121,1.055,.225,.102),
                 (x,2.078,1.196,.195,.083),(x,2.076,1.243,.146,.068),
                 (x,2.077,1.249,.014,.018)],cloth)
        for dx in (-.065,.065):
            m.tube((x+dx,2.076,1.214),(x+dx,2.055,1.352),.007,steel,6)
        _loft(m,[(x,2.071,1.275,.108,.054),(x,2.067,1.289,.131,.072),
                 (x,2.05,1.395,.129,.079),(x,2.051,1.428,.107,.064),
                 (x,2.052,1.441,.012,.008)],seam)
        _loft(m,[(x,2.052,1.37,.136,.084),(x,2.053,1.416,.129,.077),
                 (x,2.053,1.44,.106,.056),(x,2.055,1.448,.009,.006)],linen)
        # Different detents on the two rear rests. Mesh the loose hem over
        # the padded shoulder, shaded by the headliner on its outside edge.
        x=s*.356
        z=1.362 if s<0 else 1.318
        for dx in (-.063,.063):
            m.tube((x+dx,.458,1.185),(x+dx,.458,z),.009,steel,6)
        m.ball((x,.47,z-.036),(.154,.094,.125),cloth,14,7)
        m.ball((x,.466,z+.015),(.151,.09,.076),seam,18,9)
        prev=None
        for i,(h,w,r) in enumerate(((0,.161,.105),(.01,.16,.104),(.056,.15,.095),
                                    (.084,.105,.063),(.096,.003,.003))):
            row=[]
            for a in np.linspace(-pi,pi,25):
                sag=.013*sin(2*a+s)+.007*cos(5*a+.47*s)-.011*cos(a)
                fold=.004*sin(9*a+s)
                row.append((x+w*sin(a),.466-(r+fold)*cos(a),z+h+sag*(1-i*.25)))
            if i==0:
                _rail(m,row[6:19],.0025,seam)
            else:
                for j in range(24):
                    k=(1,3,4,3)[i-1]-(s>0)-(abs(j-11.5)>4)-(j in (9,14))
                    m.quad(prev[j],prev[j+1],row[j+1],row[j],cotton[max(0,k)])
            prev=row
        m.box((s*.697,2.046,1.265),(.055,.112,.568),black)
        m.box((s*.674,1.124,1.291),(.066,.085,.54),cloth)
        m.box((s*.705,1.932,1.014),(.043,1.944,.054),cloth)
    m.box((0,1.97,1.611),(1.298,1.435,.05),cloth)
    m.box((0,1.704,1.565),(.254,.139,.047),seam)
    m.box((0,1.71,1.54),(.164,.076,.008),linen)

    # A passenger leaning inward and the driver looking past the bend.
    # Leave a strip of collar between hair, jaw and the dark jacket.
    for driver in (True,False):
        x,y,z=(.416,2.361,1.372) if driver else (.232,.804,1.366)
        coat=cloth if driver else wool
        _loft(m,[(x,y-.047,.88,.184,.108),(x,y-.06,z-.23,.223,.135),
                 (x,y-.036,z-.166,.219,.128),(x,y-.017,z-.123,.142,.102),
                 (x,y-.016,z-.109,.077,.077)],coat)
        _loft(m,[(x,y-.025,z-.162,.096,.091),(x,y-.022,z-.12,.089,.094),
                 (x,y-.017,z-.107,.077,.079)],linen if driver else seam)
        m.tube((x,y-.022,z-.126),(x-.013,y,z-.045),.059,shade,10)
        x-=.011 if driver else .045
        y+=.015 if driver else .044
        if driver:
            _driver_face(m,x,y,z,hair,shade)
            continue
        def complexion(j):
            return cheek if j in (1,2,3,4) else skin if j in (5,14,15,0) else shade
        _loft(m,[(x,y+.054,z-.106,.03,.038),(x,y+.028,z-.085,.056,.065),
                 (x,y+.011,z-.049,.072,.085),(x,y,z+.012,.086,.099),
                 (x,y,z+.061,.084,.096),(x,y,z+.102,.049,.064)],complexion,16)
        m.ball((x,y+.095,z-.017),(.015,.023,.021),skin,8,4)
        m.ball((x+.084,y-.011,z-.019),(.014,.021,.029),skin,8,4)
        m.ball((x+.096,y-.015,z-.017),(.004,.011,.017),shade,7,4)
        # Sweep the hairline down over the nape without covering the face.
        rows=[]
        for h,w,r in ((-.058,.079,.083),(.001,.095,.109),(.059,.096,.11),
                      (.103,.079,.092),(.127,.045,.062),(.134,.003,.002)):
            rows.append([(x+w*sin(a),y-.016+r*cos(a),
                          z+h+max(0,.053-h)*max(0,cos(a)))
                         for a in np.linspace(0,tau,17)])
        for low,high in zip(rows,rows[1:]):
            _strip(m,list(zip(low,high)),hair)
        m.ball((x-.034,y-.116,z+.038),(.072,.055,.063),hair,10,6)

    # Steering wheel, angled driver arms and the shoulder belt.
    _driver_arms(m,cloth,linen,skin,shade)
    _rail(m,[(.416+.173*sin(a),2.735+.049*cos(a),1.079+.166*cos(a))
             for a in np.linspace(0,tau,21)],.018,black,7)
    m.quad((.682,2.079,1.425),(.682,2.124,1.425),
           (.567,2.404,1.171),(.571,2.346,1.171),seam)
    m.box((0,2.922,.976),(1.446,.512,.138),cloth)
    m.box((0,2.818,1.102),(.296,.072,.151),black)
    m.box((0,2.777,1.106),(.251,.013,.115),lcd)
    m.box((.033,2.783,1.203),(.197,.101,.059),black)
    for i in range(4):
        m.box((.061+i*.017,2.73,1.205),(.009,.004,.026),fare)
    m.box((0,2.727,1.464),(.211,.061,.069),black,-.14)
    m.tube((0,2.717,1.476),(0,2.615,1.584),.013,black,6)


def _doors(m,side,section,black,steel):
    # Screen-printed fleet mark. The strokes follow the door pressing so
    # the reflected street runs through the lettering and the clear coat.
    cream=m.mat((.584,.543,.432),.23,.13,kind=3)
    aqua=m.mat((.034,.252,.285),.25,.21,kind=3)
    gold=m.mat((.465,.271,.076),.22,.33,kind=3)
    visor=m.mat((.012,.017,.023),.147,.18)
    rubber=m.mat((.019,.021,.022),.51)
    for s in (-1,1):
        def mark(u,v):
            return side(s,2.683+s*u,.633+v,.0021)

        def stroke(line,r,mat):
            for (x,y),(u,v) in zip(line,line[1:]):
                length=hypot(u-x,v-y)
                a,b=(v-y)*r/length,(x-u)*r/length
                m.quad(mark(x+a,y+b),mark(u+a,v+b),
                       mark(u-a,v-b),mark(x-a,y-b),mat)

        # A three-blade emblem and short gold keyline, followed by TAXI.
        for j in range(3):
            angle=tau*j/3+.28
            def petal(x,y):
                return mark(-.203+x*cos(angle)-y*sin(angle),y*cos(angle)+x*sin(angle))
            m.quad(petal(.008,.004),petal(.064,.001),petal(.061,.024),
                   petal(.023,.043),aqua if j==1 else gold)
        stroke([(-.123,-.054),(.266,-.054)],.0043,gold)
        for path in (
                ((-.12,.041),(-.036,.041)),((-.078,-.034),(-.078,.042)),
                ((-.028,-.035),(.006,.047),(.017,.047),(.049,-.035)),
                ((-.016,-.008),(.037,-.008)),
                ((.075,.048),(.143,-.035)),((.141,.048),(.075,-.035)),
                ((.182,.049),(.182,-.034))):
            stroke(path,.0105,cream)
        for k in range(3):
            stroke([(.209+.016*k,-.029),(.229+.016*k,.045)],.0035,aqua)
        _fleet_number(m,lambda u,v:side(s,1.589+s*.037*u,.634+.036*v),cream)
        _strip(m,[(side(s,y,.564),side(s,y,.571))
                  for y in (1.466,1.591,1.712)],gold)

        # The leading edge of the sliding door has an inspection label.
        # Hide the reverse behind a dark adhesive pad, visible through the
        # opposite window, and separate the metallic stripe from the seal.
        def window(f,z,h):
            _,tail,nose,a,b=section(z)
            return side(s,tail+a+f*(nose-b-tail-a),z,h)
        for f0,f1,z,h,lift,mat in ((.346,.411,1.095,.069,.003,black),
                                   (.348,.409,1.097,.065,.004,cream),
                                   (.349,.366,1.099,.061,.005,aqua),
                                   (.37,.406,1.137,.017,.005,visor),
                                   (.37,.401,1.114,.008,.005,visor)):
            m.quad(window(f0,z,lift),window(f1,z,lift),
                   window(f1,z+h,lift),window(f0,z+h,lift),mat)
        for lo,hi in ((.312,.627),(.675,.951)):
            # Pressed rain guards over the glass, with a short rolled lip.
            points=np.linspace(lo,hi,10)
            _strip(m,[(window(f,1.57,.009),window(f,1.524,.034)) for f in points],visor)
            _strip(m,[(window(f,1.524,.034),window(f,1.511,.031)) for f in points],rubber)
            _strip(m,[(window(f,1.572,.013),window(f,1.578,.015)) for f in points],steel)
        for f in (.267,.324,.627,.685,.93):
            _strip(m,[(window(f,z,.006),window(f+.006,z,.008))
                      for z in (1.04,1.088,1.317,1.516)],rubber)
        for y in (1.914,2.383):
            for d in (-.065,.066):
                m.tube(side(s,y+d,.93),side(s,y+d,.93,.021),.013,steel,6)
            m.tube(side(s,y-.052,.929,.034),side(s,y-.052,.932,.035),.006,black,6)


def _lenses(m,rear,black,steel):
    # Dark separator, bright internal return and prismatic reverse lens.
    # Preserve the actual brake-responsive diodes beneath the cover.
    ruby=m.mat((.153,.006,.004),.18,.28,emit=(.076,.001,.001))
    optic=m.mat((.163,.145,.134),.21,.43)
    amber=m.mat((.29,.071,.006),.22,.36)
    stops=((.758,.787,.964),(.85,.752,.97),(.94,.759,.955),
           (1.015,.776,.944),(1.087,.80,.934),(1.28,.807,.938),
           (1.47,.836,.926),(1.542,.875,.91))
    height,left,right=np.asarray(stops).T
    for s in (-1,1):
        def at(z,q,d=.031):
            lo=np.interp(z,height,left)
            hi=np.interp(z,height,right)
            return rear(s*(lo+(hi-lo)*q),z,d)
        for lo,hi,mat in ((.031,.071,black),(.08,.115,ruby),
                          (.595,.628,ruby),(.805,.921,ruby),(.94,.967,steel)):
            _strip(m,[(at(z,lo),at(z,hi)) for z in height],mat)
        for z in (.791,.847,.881,.984,1.213,1.42):
            m.quad(at(z,.085,.032),at(z,.926,.032),
                   at(z+.006,.926,.032),at(z+.006,.085,.032),ruby)
        for j in range(7):
            a=.376+.056*j
            m.quad(at(.797,a),at(.797,a+.022),at(.842,a+.04),at(.842,a+.016),amber)
        for j in range(5):
            z=.856+j*.012
            m.quad(at(z,.32,.033),at(z,.62,.033),
                   at(z+.005,.62,.033),at(z+.005,.32,.033),optic)


def build(m):
    """Populate the shell after the wheel assemblies have been separated."""
    from .taxi import _PROFILE

    def section(z):
        zgrid=_PROFILE[:,0]
        k=max(1,min(len(zgrid)-1,zgrid.searchsorted(z)))
        a,b=_PROFILE[k-1:k+1]
        return a[1:]+(b[1:]-a[1:])*((z-a[0])/(b[0]-a[0]))

    def rear(u,z,lift=0):
        w,tail,_,a,_=section(z)
        return u*w,tail+a*(.22*u*u+.78*(1-sqrt(max(0.,1-u**6))))-lift,z

    def side(s,y,z,lift=.003):
        w,tail,nose,a,b=section(z)
        return s*(w+.013*sin(pi*(y-tail-a)/(nose-b-tail-a))+lift),y,z

    black=m.mat((.006,.008,.009),.46)
    steel=m.mat((.237,.237,.219),.27,.73)
    glass=m.mat((.006,.011,.017),.085,.083,kind=4)
    _cabin(m,black,steel)
    _doors(m,side,section,black,steel)
    _lenses(m,rear,black,steel)
    _fleet_number(m,lambda u,v:rear(.541+.027*u,.706+.022*v,.003),steel)
    # Recessed tailgate release and the reversing camera under its lip.
    m.box((0,.069,.796),(.174,.034,.029),black)
    m.box((0,.056,.807),(.192,.032,.011),steel)
    m.tube((.056,.043,.778),(.056,.064,.791),.013,black,10)
    m.tube((.056,.041,.777),(.056,.044,.779),.008,steel,10)

    # Close the curved rear opening on the shell's exact edge samples.
    half=(.105,.238,.273,.32,.412,.58,.664,.736,.785)
    cuts=[-u for u in half[::-1]]+[0.,*half]
    pane=np.asarray([[rear(u,z) for u in cuts] for z in (1.088,1.317,1.536)])
    n=np.cross(*np.gradient(pane,axis=(1,0)))
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    for i in range(2):
        for j in range(len(cuts)-1):
            corners=((i,j),(i,j+1),(i+1,j+1),(i+1,j))
            m.quad(*(pane[k] for k in corners),glass,normals=tuple(n[k] for k in corners))
