"""Fleet livery, occupied cabin and optical trim for the compact taxi."""
from math import cos, hypot, pi, sin, sqrt, tau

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
        if driver:
            _rail(m,[(x+.094,y-.023,z+.011),(x+.081,y+.071,z+.015),
                     (x+.054,y+.102,z+.014),(x+.011,y+.107,z+.015)],.003,black)
            m.ball((x+.047,y+.089,z+.012),(.012,.008,.005),hair,7,4)
        else:
            m.ball((x-.034,y-.116,z+.038),(.072,.055,.063),hair,10,6)

    # Steering wheel, angled driver arms and the shoulder belt.
    for s in (-1,1):
        elbow=(.413+s*.216,2.493,1.008)
        hand=(.416+s*.153,2.761,1.155)
        m.tube((.417+s*.169,2.351,1.185),elbow,.067,cloth,9)
        m.tube(elbow,hand,.047,cloth,8)
        m.ball(hand,(.042,.053,.048),skin,8,5)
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
