"""A 20 m pitch suburban trailer car. X runs along track; Z=0 at railhead."""

from math import cos, pi, sin, tau


def build(m):
    start = len(m.points)
    steel = m.mat((.422, .445, .456), .31, .64)
    sheet = m.mat((.347, .368, .376), .29, .68)
    rail = m.mat((.547, .556, .534), .204, .8)
    safety = m.mat((.791,.528,.098),.58,emit=(.051,.027,.002))
    notice = m.mat((.03,.165,.249),.516,emit=(.017,.068,.114))
    rubber = m.mat((.008, .009, .011), .68)
    gasket = m.mat((.022, .028, .03), .38)
    skirt = m.mat((.104, .112, .115), .449, .3)
    stripe = m.mat((.009, .168, .146), .31, .12)
    gold = m.mat((.74, .417, .054), .323)
    # Interior surfaces include the local bounce from the overhead tubes.
    # The carriage windows are open apertures, with a deep, dark reveal.
    ceiling = m.mat((.53, .558, .523), .68, emit=(.293, .356, .355))
    panel = m.mat((.35, .378, .356), .53, emit=(.125, .159, .153))
    trim = m.mat((.133, .151, .149), .43, emit=(.046, .059, .058))
    ivory = m.mat((.61, .59, .53), .54, emit=(.36, .393, .366))
    lamps = [m.mat((.7, .72, .72), .54, emit=c) for c in
             ((2.54, 3.03, 3.17), (2.21, 2.68, 2.87), (2.4, 2.83, 2.89))]
    # (height, half-width) through the rolled skirt, fascia and roof shoulder.
    def sweep(section, mats, side):
        for (z, y), (h, w), mat in zip(section, section[1:], mats):
            m.quad((-9.8, side*y, z), (9.8, side*y, z),
                   (9.8, side*w, h), (-9.8, side*w, h), mat)

    def wall(a, b, low, high, y, mat):
        m.quad((a,y,low),(b,y,low),(b,y,high),(a,y,high),mat)

    def window(a, b, low, high, side, door):
        # Bridge rectangular sheet corners to rounded punched window corners.
        # A return flange and compressed rubber strip line the hole.
        y = 1.372 if door else 1.404
        r = .077 if door else .09
        left, right = a + (.091 if door else .083), b - (.091 if door else .083)
        bottom, top = (1.992, 2.991) if door else (1.95, 3.067)
        steps = 4 if side < 0 else 2
        for j, (sx, sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            cx = right-r if sx > 0 else left+r
            cz = top-r if sz > 0 else bottom+r
            edge = (b if sx > 0 else a, side*y, high if sz > 0 else low)
            arc = []
            for i in range(steps+1):
                t = (j+i/steps)*pi/2
                arc.append([(cx+(r+d)*cos(t), side*(y+dy), cz+(r+d)*sin(t))
                            for d,dy in ((.033,0),(.027,.005),(.007,.004),(0,-.064))])
            if j == 0:
                first, corner = arc[0], edge
            else:
                m.quad(prev, edge, arc[0][0], end[0], sheet if door else steel)
                reveal(end,arc[0])
            for p,q in zip(arc,arc[1:]):
                m.tri(edge,p[0],q[0], sheet if door else steel)
                reveal(p,q)
            end, prev = arc[-1], edge
        m.quad(prev,corner,first[0],end[0],sheet if door else steel)
        reveal(end,first)
        if not door:
            # Drop sash and overlapping polished meeting rails.
            wall(left,right,2.730,2.761,side*(y-.021),gasket)
            wall(left,right,2.743,2.753,side*(y-.024),rail)
            if abs(a)>8 or abs(b)>8:
                # Blue priority-seat notices are printed on the inside.
                x=(a+b)*.5
                wall(x-.22,x+.22,2.038,2.158,side*1.357,notice)
                for i in range(4):
                    left=x-.179+i*.101
                    wall(left,left+.045,2.069,2.119,side*1.359,ivory)
        else:
            x=(a+b)*.5
            wall(x-.078,x+.078,2.05,2.121,side*1.347,safety)
            wall(x-.051,x+.051,2.075,2.101,side*1.349,gasket)

    def reveal(p,q):
        for i, mat in enumerate((rail, rubber, gasket)):
            m.quad(p[i], q[i], q[i+1], p[i+1], mat)

    doors = (-7.05,-2.35,2.35,7.05)
    for s in (-1,1):
        sweep(((.924,1.297),(.935,1.348),(1.009,1.391),(1.054,1.404),
               (1.108,1.409),(1.147,1.409),(1.156,1.404)),
              (skirt,skirt,sheet,steel,rail,gasket),s)
        sweep(((3.18,1.404),(3.269,1.405),(3.287,1.411),(3.318,1.412),
               (3.328,1.408),(3.444,1.385),(3.541,1.329),(3.604,1.248),
               (3.675,1.032),(3.747,.611),(3.79,0)),
              (steel,sheet,stripe,rail,sheet,steel,sheet,skirt,skirt,skirt),s)
        # Inner headers, the pale ceiling and door actuators visible from below.
        sweep(((3.097,1.296),(3.16,1.247),(3.267,1.193),
               (3.283,.812),(3.363,.429),(3.388,0)),
              (trim,panel,ceiling,panel,ceiling),s)
        for d in doors:
            left, right = d-.677, d+.677
            window(left,d-.009,1.156,3.18,s,True)
            window(d+.009,right,1.156,3.18,s,True)
            wall(d-.011,d+.011,1.156,3.18,s*1.361,rubber)
            for x, direction in ((left,-1),(right,1)):
                m.box((x+.009*direction,s*1.376,2.168),(.018,.058,2.024),gasket)
                wall(x-.029,x+.029,1.168,1.256,s*1.408,gold)
            m.box((d,s*1.384,3.169),(1.39,.061,.027),rubber)
            m.box((d,s*1.397,1.157),(1.394,.036,.023),rail)
            m.box((d,s*1.413,3.244),(.071,.004,.029),gasket)
        for a,b in zip((-9.8, *(x+.695 for x in doors)), (*(x-.695 for x in doors),9.8)):
            wall(a,b,1.156,1.548,s*1.404,sheet)
            wall(a,b,1.548,1.56,s*1.405,rail)
            wall(a,b,1.56,1.711,s*1.404,stripe)
            wall(a,b,1.711,1.731,s*1.405,gold)
            wall(a,b,1.731,1.857,s*1.404,steel)
            if b-a>3:
                mid=(a+b)/2
                window(a,mid,1.857,3.18,s,False)
                window(mid,b,1.857,3.18,s,False)
            else:
                # Leave a solid end pier for the vestibule.
                if b<0:
                    wall(a,a+.44,1.857,3.18,s*1.404,steel)
                    a+=.44
                else:
                    wall(b-.44,b,1.857,3.18,s*1.404,steel)
                    b-=.44
                window(a,b,1.857,3.18,s,False)
        for i in range(12):
            center = (i-5.5)*1.584
            m.box((center,.747*s,3.248),(1.54,.249,.065),trim)
            m.box((center,.747*s,3.207),(1.464,.211,.027),lamps[(2*i+s)%3])
        for i in range(6):
            m.box(((i-2.5)*3.201, .184*s, 3.364),(2.85,.137,.031),panel)
        # Hanging rail, overhead parcel rack and supports.
        m.tube((-9.48,.73*s,3.044),(9.48,.73*s,3.044),.016,trim,6)
        for x in (-8.03,-6.09,-4.67,-3.31,-1.36,.043,1.36,3.31,4.74,6.09,8.03):
            m.tube((x,.73*s,3.044),(x,1.15*s,3.235),.016,trim,4)
        for x in (-9.38,-6.05,-3.35,-1.37,1.37,3.35,6.05,9.38):
            m.tube((x,.899*s,1.455),(x,.899*s,3.272),.016,trim,5)
    for x in (-9.78,9.78):
        m.box((x,0,2.231),(.04,2.783,2.583),sheet)
        m.box((x*.993,0,2.18),(.073,.86,1.976),gasket)
        m.box((x*.992,0,2.435),(.074,.725,1.058),trim)
        for y in (-.622,.622):
            m.box((x,y,2.265),(.04,.082,2.292),rubber)
    for x in (-4.79,4.79):
        m.box((x,0,3.816),(3.955,1.632,.193),skirt)
        m.box((x,0,3.963),(3.716,1.587,.164),sheet)
        for j in range(20):
            wall(x-1.611+.166*j,x-1.51+.166*j,3.897,4.01,-.795,gasket)
    m.box((0,0,1.024),(19.56,2.704,.232),skirt)
    # Very shallow, continuous crown on the pressed stainless sheet, with
    # different springback on the recessed doors. Keep seals and edges crisp.
    for i in range(start, len(m.points)):
        if m.indices[i] not in (sheet, steel):
            continue
        tri = m.points[i]
        if not all(abs(y) in (1.404,1.372) for x,y,z in tri):
            continue
        m.normals[i]=[(.015*sin(4.03*x+.82*z), -1 if y<0 else 1,
                       .024*(z-2.24)+.008*cos(7.46*z+.91*x)) for x,y,z in tri]
    _service(m,rubber,skirt)
    _saloon(m,trim,ivory,panel)
    _destination(m,rubber)


def _service(m,rubber,skirt):
    steel = m.mat((.072,.075,.078),.354,.56)
    steel_dark = m.mat((.031,.029,.027),.594,.37)
    ceramic = m.mat((.153,.143,.128),.64,.27)
    # Bolsterless bogies. Wheel treads are centred on 1067 mm track.
    for center in (-6.9,6.9):
        for x in (center-1.05,center+1.05):
            m.tube((x,-.959,.43),(x,.959,.43),.083,steel_dark,8)
            for s in (-1,1):
                m.tube((x,.464*s,.43),(x,.599*s,.43),.43,steel,16)
                m.tube((x,.599*s,.43),(x,.616*s,.43),.353,steel_dark,12)
                m.tube((x,.61*s,.43),(x,.815*s,.43),.145,skirt,8)
                m.box((x,.943*s,.467),(.385,.386,.277),steel_dark)
                m.tube((x,1.124*s,.43),(x,1.179*s,.43),.116,steel,8)
                m.box((x,.923*s,.688),(.31,.313,.168),rubber)
        for s in (-1,1):
            m.box((center,.929*s,.611),(2.461,.221,.157),steel)
            m.box((center,1.036*s,.63),(1.712,.052,.143),steel_dark)
            m.tube((center,1.01*s,.677),(center,1.01*s,.904),.299,rubber,12)
            m.tube((center,1.01*s,.753),(center,1.01*s,.801),.304,steel_dark,12)
            m.tube((center-.821,1.108*s,.52),(center+.32,1.108*s,.744),.047,steel,6)
        m.box((center,0,.486),(.728,1.57,.337),steel_dark)
    # Non-repeating underfloor equipment, compressor tanks and conduit.
    for x,w,h,mat in ((-4.673,1.267,.542,steel),(-3.045,1.651,.649,skirt),
                      (-1.504,1.224,.487,ceramic),(.648,2.77,.627,skirt),
                      (3.218,2.023,.556,steel_dark),(4.769,.87,.45,steel)):
        m.box((x,-.615,.895-h/2),(w,1.047,h),mat)
        for dx in (-w*.438,w*.438):
            m.box((x+dx,-1.142,.895-h/2),(.024,.029,h*.93),steel_dark)
    for x,lines in ((-3.513,12),(-.411,23),(2.418,16)):
        for i in range(lines):
            a=x+.045*i
            m.quad((a,-1.14,.448),(a+.022,-1.14,.448),
                   (a+.022,-1.14,.779),(a,-1.14,.779),rubber)
    for y in (.315,.829):
        m.tube((-5.25,y,.614),(-2.744,y,.614),.236,steel,8)
        m.box((1.368,y,.624),(7.639,.422,.521),steel_dark)
    for y in (-1.224,-1.281):
        m.tube((-5.408,y,.844),(5.408,y,.844),.024,steel,5)
    for x in (-9.493,9.493):
        m.box((x,0,.684),(.596,.314,.208),steel)
        for y in (-.763,.763):
            m.box((x,y,.663),(.415,.602,.376),steel_dark)


def _saloon(m,trim,ivory,panel):
    # A few off-axis posters, narrow hand straps and the ends of longitudinal seats.
    blue = m.mat((.061,.091,.205),.72,emit=(.018,.033,.06))
    ochre = m.mat((.41,.19,.063),.64,emit=(.208,.08,.024))
    for x in (-8.695,-4.706,0,4.706,8.695):
        width=2.639 if abs(x)<8 else 1.424
        for s in (-1,1):
            m.box((x,s*1.102,1.498),(width,.48,.136),blue)
            m.box((x,s*1.251,1.786),(width,.129,.484),blue)
        for y in (-.914,-1.078,-1.221):
            m.tube((x-width*.5,y,2.93),(x+width*.5,y,2.93),.014,trim,4)
    for i, x in enumerate((-8.872,-5.166,-4.236,-.584,1.23,3.76,5.211,8.828)):
        y=(i%3-1)*.059
        m.box((x,y,3.066),(.756,.009,.366),panel)
        m.box((x-.155,y-.007,3.093),(.393,.005,.242),blue if i%3 else ochre)
        m.box((x+.205,y-.007,3.16),(.256,.005,.072),ivory)
        m.box((x+.187,y-.007,3.036),(.222,.005,.106),ochre if i%3 else trim)

    def strap(x,y,z,lean):
        # Plane of the grip faces the platform. Thin webbing flexes at the rail.
        a = (x-lean,y,3.044)
        b = (x,y-.008,z)
        m.quad(a,(a[0]+.028,y,3.044),(x+.024,y-.008,z),b,trim)
        for j in range(3):
            aa,bb=[pi/2+k*tau/3 for k in (j,j+1)]
            def edge(t,r):
                return x+.012+r*cos(t),y-.011,z-.069+r*sin(t)
            m.quad(edge(aa,.082),edge(bb,.082),edge(bb,.048),edge(aa,.048),ivory)

    straps = []
    for group in (-8.784,-4.713,0,4.713,8.784):
        half=1 if abs(group)>8 else 3
        for k in range(-half,half+1):
            x=group+k*.397
            bottom=2.848 if k%3 else 2.735
            strap(x,-.73,bottom,.027*sin(x*5))
            straps.append((x,-.73,bottom-.105))
            strap(x+.029,.73,bottom,.013)
    coats = [m.mat(c,.78,emit=tuple(a*.135 for a in c)) for c in
             ((.025,.032,.041),(.076,.062,.054),(.264,.267,.249),
              (.061,.078,.102),(.093,.106,.083))]
    hair = [m.mat(c,.76) for c in ((.018,.016,.015),(.041,.025,.018),(.084,.083,.078))]
    skin = m.mat((.244,.14,.077),.655,emit=(.037,.027,.019))
    bag = m.mat((.021,.022,.019),.63)
    phone = m.mat((.105,.112,.128),.43,emit=(.196,.291,.322))

    def passenger(x,y,height,facing,index,holding=False):
        # Elliptical sections with sloping shoulders, chin, forehead and hair.
        # Height includes the hair. Seated and standing people share the upper body.
        coat=coats[index%len(coats)]
        top=hair[(index//3)%3 if index%4==0 else 0]
        tilt=.043 if index%3 else .077
        yaw=facing*(.22+.16*(index%4))
        ca,sa=cos(yaw),sin(yaw)
        def local(u,v,z):
            return x+facing*(ca*u-sa*v),y+sa*u+ca*v,height+z
        old=None
        for z,u,w,d,mat in ((-1.039,0,.157,.176,coat),(-.48,0,.13,.209,coat),
                            (-.363,.008,.114,.201,coat),(-.312,.009,.093,.105,coat),
                            (-.286,.019,.066,.063,coat),(-.263,.027,.059,.061,skin),
                            (-.221,tilt+.027,.075,.073,skin),(-.143,tilt,.108,.084,skin),
                            (-.104,tilt,.107,.09,skin),(-.038,tilt-.008,.096,.079,top),
                            (0,tilt-.016,.044,.046,top)):
            ring=[local(u+w*cos(i*pi/4),d*sin(i*pi/4),z) for i in range(8)]
            if old:
                for i in range(8):
                    m.quad(old[i-1],old[i],ring[i],ring[i-1],
                           top if z>=-.221 and i in (4,5) else mat)
            old=ring
        for i in range(2,8):
            m.tri(old[0],old[i-1],old[i],top)
        m.tri(local(tilt+.108,-.029,-.146),local(tilt+.108,.029,-.146),
              local(tilt+.13,0,-.172),skin)
        if index%5==1:
            m.tube(local(tilt-.07,0,-.138),local(tilt-.124,.023,-.37),.076,top,6)
        if holding:
            grip=min(straps,key=lambda p:abs(p[0]-x-.229*facing))
            elbow=(x+.294*facing,y+.026,height-.443)
            m.tube(local(0,-.142,-.406),elbow,.069,coat,6)
            m.tube(elbow,grip,.044,coat,6)
            m.tube(grip,(grip[0]+.027,grip[1],grip[2]+.069),.036,skin,5)
        else:
            hand=local(.296,-.012,-.483 if index%2 else -.371)
            m.tube(local(.05,-.118,-.617),hand,.049,coat,5)
            m.box(hand,(.051,.085,.154),bag,yaw)
            m.box((hand[0]-.027*facing,hand[1],hand[2]),(.007,.059,.119),phone,yaw)
        if index%3==1:
            m.box(local(-.181,.019,-.572),(.165,.307,.427),bag,yaw)
            m.tube(local(-.124,-.122,-.415),local(.024,-.141,-.342),.025,bag,4)

    for i,(x,y,h,face,grip) in enumerate((
            (-8.82,-1.113,2.406,1,0),(-7.33,-1.058,2.871,1,0),
            (-6.798,-.698,2.782,1,0),(-5.31,-.627,2.891,-1,1),
            (-4.62,-1.098,2.452,1,0),(-3.76,-.716,2.827,1,1),
            (-2.698,-.997,2.801,-1,0),(-1.271,-.585,2.862,1,1),
            (-.631,-.827,2.944,-1,0),(.346,-1.115,2.354,1,0),
            (1.051,-.763,2.751,-1,1),(2.685,-1.074,2.836,-1,0),
            (4.037,-1.099,2.469,1,0),(5.049,-.608,2.902,1,1),
            (6.725,-.843,2.803,1,0),(8.984,-.669,2.847,-1,1))):
        passenger(x,y,h,face,i,grip)


def _destination(m,rubber):
    """Backlit side indicator. Each run of pixels is a single narrow quad."""
    green=m.mat((.013,.196,.088),.51,emit=(.02,.502,.247))
    white=m.mat((.62,.666,.654),.51,emit=(1.84,2.17,2.09))
    # 各停　川口
    glyphs=((0x040,0x07e,0x094,0x028,0x1c7,0x07c,0x044,0x044,0x07c),
            (0x088,0x0bf,0x152,0x05e,0x040,0x07f,0x05d,0x044,0x04c),
            (0x082,0x092,0x092,0x092,0x092,0x092,0x092,0x112,0x102),
            (0,0x0fe,0x082,0x082,0x082,0x082,0x082,0x0fe,0))
    m.box((-.009,-1.408,3.328),(1.055,.010,.242),rubber)
    m.box((-.269,-1.4135,3.328),(.461,.001,.196),green)
    for c,glyph in enumerate(glyphs):
        x=(-.47,-.248,.027,.28)[c]
        for j,row in enumerate(glyph):
            z=3.399-.018*j
            i=0
            while i < 9:
                if not row & (256>>i):
                    i+=1
                    continue
                start=i
                while i<9 and row & (256>>i):
                    i+=1
                a,b=x+start*.021,x+.021*i-.001
                m.quad((a,-1.415,z),(b,-1.415,z),(b,-1.415,z-.016),(a,-1.415,z-.016),white)
