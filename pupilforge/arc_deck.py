"""Low parapets, steel crash rail and an oblique ramp in unbent road coordinates."""
from math import cos, sin, pi
from random import Random


def build(m):
    """Build both shoulders. Return lamp centres before the caller bends the road."""
    rng = Random(14087)
    weather = Random(1958)
    soot = m.mat((.103,.089,.077),.507,kind=6)
    def metals(kind=0):
        return (m.mat((.258,.268,.247),.295,.593,kind=kind or 14),
                m.mat((.124,.139,.147),.37,.51,kind=kind or 14),
                m.mat((.215,.242,.257),.341,.68,kind=kind),
                m.mat((.328,.357,.364),.259,.74,kind=kind),
                m.mat((.222,.259,.269),.182,.61,kind=kind),
                m.mat((.152,.164,.163),.336,.63,kind=kind),
                m.mat((.049,.055,.058),.452,.42,kind=kind))

    rolled,aged,steel,zinc,wet,panel,graphite=metals()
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
    amber = m.mat((.62,.185,.021),.258,emit=(.102,.052,.009),kind=39)
    clear = m.mat((.588,.588,.511),.248,emit=(.087,.084,.067),kind=39)
    warm = m.mat((.69,.561,.32),.271,emit=(4.32,2.71,.932))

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

    def concrete_face(a,b,finish,top,expansion):
        # Hairline seal, fan of damp concrete and a narrow discoloured toe.
        # All edges belong to the casting itself; an overlaid texture plane
        # would slide into the wall on the outside of the road bend.
        offsets = (.0,.018,.052,.138,.469,1.217,2.207,b-a-.192,b-a-.045,b-a-.013,b-a)
        bleed = weather.uniform(.004,.041)
        pooled = weather.random()<.52
        bands = ((wash if not expansion else plug),soot,foot if pooled else wash,
                 wash if pooled else finish,finish,finish,finish,
                 wash if weather.random()<.36 else finish,wash,plug)
        def edge(offset):
            base=.343
            u=a+offset
            drift=min(1.,offset*3.,(b-u)*3.)
            toe=.391+weather.uniform(.006,.107)*drift
            rim=top-bleed-weather.uniform(.002,.071)*drift
            end=weather.uniform(-.1,.092)*drift
            return ((-5.506,u,base),(-5.506-.05*(toe-base),u+end,toe),
                    (-5.506-.05*(rim-base),u-.62*end,rim),(-5.536,u,top))
        prev=edge(offsets[0])
        for offset,c in zip(offsets[1:],bands):
            line=edge(offset)
            for j,tint in enumerate((wash if c==finish else foot,c,
                                      wash if c==finish else plug)):
                m.quad(prev[j],prev[j+1],line[j+1],line[j],tint)
            prev=line

    def wall(a,b,expansion,close):
        finish=rng.choice(dry[1:6])
        gap=.046 if expansion else .009
        # Minute level changes between adjacent pours stop the narrow wet
        # highlight running like a chrome strip across every expansion bay.
        top=.943+weather.uniform(-.012,.009) if close and not expansion else .943
        profile=[(-5.429,-.03),(-5.429,.14),(-5.454,.202),
                 (-5.506,.343),(-5.536,top),(-5.562,top+.023),
                 (-5.822,top+.023),(-5.844,top-.003),(-5.844,-.03)]
        mats=(foot,wash,dry[0],finish,dry[5],wash,foot,foot)
        if close:
            run(a+gap,b-.006,profile[:4],mats[:3])
            concrete_face(a+gap,b-.006,finish,top,expansion)
            run(a+gap,b-.006,profile[4:],mats[4:])
        else:
            run(a+gap,b-.006,profile,mats)
        # A recessed seal stays visible as a narrow vertical shadow between
        # weathered chamfers, even at a grazing angle.
        for v,d in ((a+gap,-.004),(b-.006,.004)):
            for (x,z),(xx,zz),mat in zip(profile[:6],profile[1:6],mats):
                m.quad((x,v,z),(xx,v,zz),(xx-.012,v+d,zz-.007),
                       (x-.012,v+d,z-.007),mat)
        slab(-5.651,a-.011,a+gap+.004,.459,.169,.997,seal)
        run(a,b,[(-5.451,.197),(-5.405,.201),(-5.404,.227),
                 (-5.417,.244),(-5.468,.247)],(seal,graphite,panel,rolled))
        # Each lower conduit is tucked back below the live face. The hidden
        # halves and internal endcaps don't contribute at driver eye height.
        for x,z,r,c in ((-5.445,.309,.024,graphite),(-5.415,.285,.014,rolled)):
            run(a,b,[(x+r*cos(t*pi/4),z+r*sin(t*pi/4)) for t in range(-2,4)],(c,)*5)
        if close:
            for y in (a+.46,b-.46):
                tie(y,.489)
                tie(y,.802)
            slab(-5.468,a+1.237,a+1.293,.272,.114,.148,steel)
            slab(-5.403,a+1.232,a+1.296,.284,.012,.109,zinc)
            if rng.random()<.47:
                y=a+rng.uniform(.12,.23)
                for j in range(rng.randrange(2,6)):
                    z=rng.uniform(.474,.884)
                    x=-5.506-.05*(z-.343)+.003
                    m.tri((-5.534,y,top),(-5.534,y+rng.uniform(.019,.062),top),
                          (x,y+.011,z),soot if j else plug)
                    y+=rng.uniform(.032,.082)
            if weather.random()<.265:
                # Patched formwork and dark water under a failed tie.
                y=weather.choice((a+.46,b-.46))
                z=weather.choice((.489,.802))
                m.tri((-5.503-.05*(z-.343),y-.028,z-.025),
                      (-5.503-.05*(z-.343),y+.041,z-.018),
                      (-5.505,y+.004,.373),plug)
        if expansion:
            slab(-5.505,a-.081,a+.116,.648,.024,.625,graphite)
            slab(-5.49,a-.068,a+.090,.648,.012,.615,rolled)
            slab(-5.631,a-.091,a+.119,.971,.298,.016,steel)
            slab(-5.434,a-.119,a+.137,.263,.086,.154,graphite)
            for z in (.401,.866):
                for y in (a-.043,a+.067):
                    m.tube((-5.483,y,z),(-5.473,y,z),.013,zinc,6)

    # Only the galvanised barrier receives the road spray and zinc shader.
    # Cabinets, drain edges and the far parapet use the original finishes.
    galvanised=metals(41)
    scars=Random(40697)

    def guard(a,b,expansion,close,i):
        rolled,aged,steel,zinc,wet,panel,graphite=galvanised
        # A low upstand leaves a view of the city behind the stanchions.
        curb=[(5.431,-.026),(5.431,.133),(5.465,.249),
              (5.492,.268),(5.931,.268),(5.955,.24),(5.955,-.026)]
        run(a,b,curb,(foot,wash,dry[3],foot,dry[0],foot))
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
            # Sediment trapped against the anchor plate, thinning towards
            # the gutter. The fan is clipped by the edge of the plinth.
            edge=y-scars.uniform(.097,.251)
            m.quad((5.589,y-.174,.269),(5.495,edge,.269),
                   (5.495,edge+scars.uniform(.21,.50),.269),(5.589,y+.169,.269),soot)
            if scars.random()<.49:
                m.tri((5.464,edge,.25),(5.464,edge+scars.uniform(.036,.181),.25),
                      (5.429,edge+scars.uniform(-.027,.085),.112),soot)

        # The bends have rounded highlights. At each post
        # the bracket settles a few millimetres and twists the exposed ribs.
        # Adjacent lengths share their end sections, including the normals.
        def fit(j):
            return .005*sin(1.97*j)+.002*sin(.57*j), .005*sin(2.27*j), .023*sin(1.23*j)
        dz,dx,roll=fit(i)
        ez,ex,tilt=fit(i+1)

        def point(x,z,v,lift=0.):
            u=(v-a)/(b-a)
            rake=roll+u*(tilt-roll)
            return (x+dx+u*(ex-dx)-rake*(z-.8)-lift,v,z+dz+u*(ez-dz)+rake*(x-5.55))

        def press(profile,mats,lo=a,hi=b,lift=0.):
            start=[point(x,z,lo,lift) for x,z in profile]
            end=[point(x,z,hi,lift) for x,z in profile]
            def normal(ring,k):
                x,_,z=ring[max(0,k-1)]
                xx,_,zz=ring[min(len(ring)-1,k+1)]
                scale=((z-zz)**2+(xx-x)**2)**-.5
                return ((z-zz)*scale,0.,(xx-x)*scale)
            for j,mat in enumerate(mats):
                normals=None
                if close and 0<j<len(mats)-1:
                    normals=(normal(start,j),normal(start,j+1),normal(end,j+1),normal(end,j))
                m.quad(start[j],start[j+1],end[j+1],end[j],mat,normals)

        profile=[(5.602,.601),(5.591,.631),(5.491,.666),(5.463,.695),
                 (5.465,.723),(5.533,.787),(5.539,.811),(5.457,.880),
                 (5.455,.905),(5.479,.926),(5.591,.96),(5.61,.989)]
        colour=rng.choice((rolled,aged,aged,steel))
        # Repair crews replace the entire two-post panel between splices.
        # Fresh zinc on the folds contrasts with the retained cap and posts.
        fresh=close and (i if i%2 else i-1) in (-29,-17,-1,11,21,27,43,57)
        if fresh:
            mats=(panel,rolled,steel,zinc,zinc,steel,zinc,zinc,wet,zinc,panel)
        else:
            mats=(graphite,panel,colour,rolled,wet,panel,colour,rolled,wet,colour,graphite)
        press(profile,mats)
        lower=[(5.63,.398),(5.498,.398),(5.478,.418),(5.478,.49),
               (5.496,.504),(5.63,.504)]
        press(lower,(graphite,aged,panel,rolled,aged))
        cap=[(5.707,1.006),(5.592,1.006),(5.566,1.028),(5.566,1.056),
             (5.598,1.071),(5.741,1.071),(5.769,1.05),(5.769,1.006)]
        press(cap,(graphite,aged,rolled,wet,rolled,steel,panel))
        m.box((5.594,y,.798),(.113,.162,.239),graphite)

        def bolt(x,z,v,finish):
            # Dark washer and the raised head share the same seating plane.
            px,_,pz=point(x,z,v)
            # Only the exposed face and chamfer contribute from the road.
            for j in range(6):
                sy,sz=cos(j*pi/3),sin(j*pi/3)
                ey,ez=cos((j+1)*pi/3),sin((j+1)*pi/3)
                h=(px-.011,v+.017*sy,pz+.017*sz)
                k=(px-.011,v+.017*ey,pz+.017*ez)
                m.quad((px-.002,v+.027*sy,pz+.027*sz),h,k,
                       (px-.002,v+.027*ey,pz+.027*ez),graphite)
                m.tri(h,(px-.016,v,pz),k,finish)

        if close:
            bolt(5.536,.799,y,zinc)
            bolt(5.478,.453,y,steel)
        if expansion or (close and i%2==1):
            # Formed fishplate, cut far edge and shadow in the reverse view.
            end=a+.197 if expansion else a+.112
            press(profile,(rolled,)*11,a-.092,end,.014)
            for v,mat in ((a-.092,aged),(end,shadow)):
                for p,q in zip(profile,profile[1:]):
                    m.quad(point(*p,v,.014),point(*q,v,.014),point(*q,v),point(*p,v),mat)
            for z,x in ((.709,5.45),(.892,5.442)):
                for v in ((a-.046,a+.053,a+.149) if expansion else (a-.043,a+.055)):
                    m.tube(point(x+.004,z,v),point(x-.018,z,v),.019,zinc,5)
            if expansion:
                # A telescoping collar wraps each smaller rail. Only the
                # mating edge is black, so it stays legible at speed.
                for rib,centre in ((lower,.451),(cap,1.038)):
                    lip=[(x+.139*(x-5.624),z+.23*(z-centre)) for x,z in rib]
                    press(lip,(steel,)*(len(rib)-1),a-.104,a+.171)
                    press(lip,(seal,)*(len(rib)-1),a+.171,a+.202)
                    for v,mat in ((a-.104,aged),(a+.202,shadow)):
                        for j in (1,2,3):
                            m.quad(point(*lip[j],v),point(*lip[j+1],v),
                                   point(*rib[j+1],v),point(*rib[j],v),mat)
                slab(5.469,a-.049,a+.107,.133,.081,.268,seal)
        if close and rng.random()<.22:
            # Rust leaches from the lower washer. Keep the stain on the
            # vertical face where it is shielded by the upper beam.
            for d in (-.014,.008):
                v=y+d
                m.tri(point(5.478,.451,v-.013,.002),point(5.478,.451,v+.011,.002),
                      point(5.478,scars.uniform(.419,.431),v+.007,.002),patina)

        if close and scars.random()<.15 and not fresh:
            # A tyre rub follows the lower crown. A thinner score through
            # the zinc trails it, with tapered ends instead of painted lines.
            v=a+scars.uniform(.43,.81)
            w=b-scars.uniform(.19,1.06)
            def crest(s,h,lift=.002):
                return point(5.463+(h-.695)/14,h,s,lift)
            m.quad(crest(v,.701),crest(v+.16,.72),crest(w-.129,.716),crest(w,.699),seal)
            m.tri(crest(v+.084,.716,.003),crest(v+.412,.721,.003),crest(w+.108,.721,.003),steel)

    def marker(s,y,lit):
        # Low canted delineators. The left run sits just above the wall;
        # the opposite amber reflectors are clipped between the two beams.
        x,z=(-5.486,1.012) if s<0 else (5.405,.56)
        yaw=-s*.37
        if s<0:
            m.box((-5.538,y+.058,.977),(.252,.092,.055),steel)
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

    def cabinet(y,height):
        # Lockable termination box bolted to the outer coping. The armoured
        # cable turns down the back and cannot project into the carriageway.
        z=.964+height*.5
        slab(-5.696,y-.339,y+.339,.987,.304,.064,graphite)
        slab(-5.733,y-.276,y+.276,z+.047,.292,height,rolled)
        slab(-5.733,y-.311,y+.311,z+height*.5+.068,.341,.051,aged)
        slab(-5.577,y-.254,y+.254,z+.042,.022,height-.069,seal)
        slab(-5.563,y-.244,y+.244,z+.042,.019,height-.084,aged)
        slab(-5.547,y-.219,y-.185,z+.04,.025,.097,zinc)
        slab(-5.549,y+.043,y+.209,z+.059,.013,.059,dry[6])
        for i in range(3):
            slab(-5.547,y+.044,y+.212,z-.008-i*.028,.022,.014,graphite)
        for v in (y-.162,y+.166):
            m.tube((-5.943,v,.127),(-5.943,v,1.117),.031,graphite,6)
            m.tube((-5.943,v,1.117),(-5.866,v,1.168),.031,graphite,6)

    def phone(y):
        # A single emergency call point on the service side of the wall.
        # The small angled green plate is legible against the dark windows.
        x,z=-5.732,1.738
        slab(x,y-.131,y+.178,.995,.276,.097,steel)
        m.tube((x,y,.986),(x,y,1.758),.059,rolled,8)
        m.box((x,y,1.291),(.289,.331,.466),aged)
        m.box((x+.151,y,1.288),(.028,.286,.409),green)
        m.box((x+.167,y-.079,1.286),(.014,.023,.087),zinc)
        yaw=.508
        co,si=cos(yaw),sin(yaw)
        def pt(u,h,d=.055):
            return (x+u*co+d*si,y+u*si-d*co,z+h)
        reflect=m.mat((.705,.694,.579),.37,emit=(.124,.129,.108))
        m.box(pt(0,0,0),(.49,.085,.497),panel,yaw)
        m.box(pt(0,0,.041),(.466,.015,.473),reflect,yaw)
        m.box(pt(0,0,.051),(.436,.012,.443),green,yaw)
        # Receiver, with a flared earpiece at either end.
        edge=[(-.149,.101),(-.075,.153),(-.018,.085),(-.058,.038),
              (-.022,-.013),(.036,-.057),(.08,-.017),(.154,-.078),
              (.098,-.153),(.018,-.13),(-.063,-.076),(-.127,.018)]
        for a,b,c,d in ((0,1,2,3),(0,3,4,11),(11,4,5,10),(10,5,8,9),(5,6,7,8)):
            m.quad(*(pt(*edge[k],.061) for k in (a,b,c,d)),reflect)
        m.box(pt(0,.258,.041),(.508,.161,.026),rolled,yaw)

    def shield(y):
        # Short folded sheet behind the post protecting a service crossing.
        # Keep the upper edge below the billboard sightline.
        for a in (y,y+1.387):
            slab(5.839,a,a+1.376,.732,.039,.918,aged)
            for h in (.398,.679,.995,1.166):
                slab(5.803,a,a+1.376,h,.063,.037,panel)
        for u in (y+.037,y+1.389,y+2.74):
            slab(5.795,u-.064,u+.064,.745,.136,.936,graphite)
            slab(5.789,u-.104,u+.104,.284,.247,.046,steel)
        slab(5.812,y-.013,y+2.786,1.214,.152,.051,rolled)

    for y,h in ((-17.973,.364),(64.535,.443),(108.132,.298)):
        cabinet(y,h)
    phone(10.873)
    for y in (-55.963,-12.263,48.918,88.543):
        shield(y)

    # Append upstream spans to keep the original casting variations stable.
    from itertools import chain
    for i in chain(range(109),range(-38,0)):
        a=-63+i*2.8
        b=a+2.8
        close=-100<a<123
        expansion=(i%8==1)
        wall(a,b,expansion,close)
        guard(a,b,expansion,close,i)
        for s in (-1,1):
            drainage(s,a,b,close and i%4==(1 if s>0 else 3))
        if i%3==0 or (i<39 and i%9==4):
            marker(-1,a+.71,i%15==6 or (i<39 and i%9==4) or (-52<a<60 and i%3==0))
        if i%4==1 or (-16<a<67 and i%8==3):
            marker(1,a+.32,i%16==9)
    for y,digit in zip((-40,60,160),("1256","02356","023456")):
        tablet(y,digit)
    # Raised reflectors in the gaps between the lane markings. A bevelled
    # cast shell projects just above the asphalt. Two recessed return faces
    # light up separately as the car moves relative to its headlamps.
    shell = m.mat((.203,.194,.167),.341,.26)
    prism = m.mat((.61,.504,.219),.207,emit=(.042,.034,.014),kind=39)
    stud_rng = Random(5109)
    for j in range(-13,19):
        for side in (-1,1):
            y=10*j+7.54+stud_rng.uniform(-.05,.05)
            x=side*1.725+stud_rng.uniform(-.008,.008)
            if stud_rng.random()<.09:
                continue
            base=[(x+u*.073,y+v*.052,.0003) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
            cap=[(x+u*.054,y+v*.019,.0198) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
            for k in range(4):
                m.quad(base[k-1],base[k],cap[k],cap[k-1],shell)
            m.quad(*cap,zinc)
            for u in (-.027,.027):
                a,b=x+u-.022,x+u+.022
                m.quad((a,y-.049,.003),(b,y-.049,.003),
                       (b,y-.034,.016),(a,y-.034,.016),prism)
    _exit(m,-17.9)
    return _overpass(m,dry,graphite,steel,shadow)


def _exit(m,y):
    """Cantilever over the slow lane. Two small lights wash the guide panel."""
    zinc=m.mat((.22,.252,.263),.352,.57)
    dull=m.mat((.116,.124,.137),.513,.32)
    edge=m.mat((.361,.376,.353),.258,.75)
    paint=m.mat((.081,.088,.083),.475,.19)
    label=m.mat((.004,.102,.059),.37,emit=(.744,1.01,.898),kind=32)
    lamp=m.mat((.54,.65,.68),.28,emit=(1.94,2.31,2.38))
    lamppost=-5.964
    m.box((lamppost,y,.588),(.549,.804,1.39),m.mat((.195,.174,.157),.648,kind=6))
    m.box((lamppost,y,1.307),(.52,.631,.075),paint)
    m.tube((lamppost,y,1.32),(lamppost,y,7.49),.191,zinc,12)
    for z in (1.39,2.14,4.93,5.73,7.08,7.43):
        m.tube((lamppost,y,z),(lamppost,y,z+.071),.21,dull,12)
    # A cable follows the outside of the mast and then the lower chord.
    m.tube((-5.852,y-.196,1.28),(-5.852,y-.196,5.74),.025,paint,6)
    for z in (5.76,7.11):
        m.tube((lamppost,y,z),(-.49,y,z),.114,zinc,10)
        for dx in (-5.62,-5.538,-2.732,-2.682):
            m.tube((dx,y,z),(dx+.027,y,z),.168,dull,10)
        for x in (-4.134,-2.712,-1.27):
            m.box((x,y-.087,z),(.12,.388,.33),dull)
    for i in range(5):
        z,zz=(5.76,7.11) if i%2 else (7.11,5.76)
        m.tube((-5.92+i*1.067,y,z),(-5.92+(i+1)*1.067,y,zz),.045,zinc,6)
    m.tube((-5.852,y-.196,5.74),(-1.194,y-.196,5.74),.027,paint,6)
    m.box((-2.71,y-.32,6.455),(4.607,.108,2.23),edge)
    for z in (5.381,5.78,6.457,7.11,7.523):
        m.box((-2.71,y-.242,z),(4.51,.062,.072),zinc)
    m.panel((-4.986,y-.38,7.539),(-.434,y-.38,7.539),
            (-.434,y-.38,5.371),(-4.986,y-.38,5.371),label)
    for x in (-3.984,-1.039):
        # Front visor and drip lip shade the approaching motorist.
        m.box((x,y-.234,5.366),(.095,.151,.548),dull)
        m.box((x,y-.645,5.112),(.087,1.086,.061),dull)
        m.tube((x,y-.191,5.839),(x,y-.358,5.11),.038,zinc,6)
        m.box((x,y-1.018,5.159),(.651,.241,.119),zinc)
        m.box((x,y-1.127,5.213),(.662,.039,.141),paint)
        m.box((x,y-1.016,5.229),(.593,.152,.021),lamp)
        for dx in (-.239,-.147,-.061,.036,.111,.212):
            m.box((x+dx,y-1.018,5.081),(.022,.194,.065),dull)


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
