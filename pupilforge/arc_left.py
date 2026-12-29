"""The inside of the expressway bend, in straight road coordinates."""
from math import cos, sin, pi, ceil
from random import Random

from .city import Face, FLOOR, BAY


def _skin(m, x, s, width, depth, radius, divisions):
    """Break long wall runs into bays before the road is curved.

    Yield each face, its width, whether the surface is an arc and the number
    of intervals between vertical fins. Even the rear corners are visible in
    the glazing and bodywork on the outside of the bend.
    """
    def straight(cx, cy, yaw, span):
        n = max(1, ceil(span / 5.6))
        step = span / n
        for i in range(n):
            offset = (i + .5 - n/2) * step
            face = Face(m, cx + offset*cos(yaw), cy + offset*sin(yaw), yaw)
            yield face, step, 0., max(1, round(step / (.5*BAY)))

    def arc(cy, a0):
        half = pi / (4*divisions)
        r = radius*cos(half)
        for i in range(divisions):
            a = a0+(2*i+1)*half
            f = Face(m, x-radius+r*sin(a), cy-r*cos(a), a)
            yield f, 2*radius*sin(half), half, 1

    u = x - (width+radius)/2
    yield from straight(u, s, 0, width-radius)
    yield from arc(s+radius, 0)
    yield from straight(x, s+depth/2, pi/2, depth-2*radius)
    yield from arc(s+depth-radius, pi/2)
    yield from straight(u, s+depth, pi, width-radius)


def build(m):
    """Build the shaded office district, terraced hotel and distant blocks."""
    zinc = m.mat((.183,.198,.205),.42,.46,kind=16)
    satin = m.mat((.41,.401,.397),.31,.66)
    chalk = m.mat((.437,.412,.362),.63,.11,kind=16)
    cladding = m.mat((.092,.104,.107),.4,.33,kind=16)
    slate = m.mat((.052,.068,.085),.29,.32,kind=15)
    biscuit = m.mat((.395,.337,.285),.61,.15,kind=15)
    bronze = m.mat((.269,.165,.089),.33,.51)
    recess = m.mat((.022,.026,.031),.56)
    shadow = m.mat((.013,.016,.014),.81)
    lacquer = m.mat((.144,.051,.024),.42,.13)
    foliage = m.mat((.033,.061,.018),.78)
    # Mirror and occupied panes are different surfaces. Real mullions stand
    # proud of both; leave clear apertures for the opposite sign reflections.
    mirror = m.mat((.015,.023,.027),.061,.16,kind=18)
    smoke = m.mat((.026,.039,.041),.096,.18,kind=18)
    night = m.mat((.026,.039,.047),.22,.26,(.127,.164,.19),10)
    studio = m.mat((.034,.044,.053),.21,.21,(.42,.51,.55),11)
    amber = m.mat((.07,.057,.041),.23,.22,(.62,.371,.127),11)
    rooms = m.mat((.042,.044,.04),.24,.22,(.56,.37,.218),13)
    trades = m.mat((.055,.047,.04),.28,.16,(.405,.339,.263),12)
    plaster = m.mat((.38,.31,.24),.7,emit=(.121,.067,.031))
    linen = m.mat((.34,.31,.24),.68,emit=(.245,.149,.069))
    cool = m.mat((.36,.41,.44),emit=(.91,1.17,1.29))
    service = m.mat((.34,.38,.37),emit=(.156,.202,.184))
    lantern = m.mat((.51,.29,.21),emit=(1.65,.762,.216))
    tungsten = m.mat((.61,.49,.33),emit=(2.51,1.56,.714))
    beacon = m.mat((.15,.008,.002),emit=(6.49,.08,.015))

    def glass(f, half, w, bottom, h, material):
        start = len(m.points)
        f.panel(0,0,bottom+h/2,w,h,material)
        if half and material in (mirror,smoke):
            # Only the actual curved mirrors need a continuous reflection.
            a,b = f.yaw-half, f.yaw+half
            l,r = (sin(a),-cos(a),0), (sin(b),-cos(b),0)
            m.normals[start] = (l,r,r)
            m.normals[start+1] = (l,r,l)

    def plant(f,w,d,top,seed):
        r=Random(seed)
        f.box(0,-d*.59,top+1.91,w*.47,d*.38,3.84,cladding)
        f.box(0,-d*.59,top+3.94,w*.47+.38,d*.38+.43,.23,zinc)
        for i in range(7):
            f.box(0,-d*.398,top+1.71+i*.253,w*.406,.189,.143,recess)
        for i in range(3):
            u=w*(.19+i*.105)
            f.box(u,-d*.21,top+1.1,1.46,2.09,2.2,zinc)
            f.box(u,-d*.21,top+2.24,1.18,1.71,.24,recess)
            f.box(u,-d*.21+.97,top+1.15,1.33,.24,1.64,slate)
        for i in range(1+seed%3):
            x=(i-1)*1.74
            h=r.uniform(2.6,8.1)
            f.box(x,-d*.48,top+4+h/2,.116,.135,h,zinc)
            if i==0:
                f.box(x,-d*.48,top+4+h,.214,.23,.28,beacon)
            for dx in (-.24,.24):
                f.box(x+dx,-d*.48,top+2.93+h,.236,.324,1.46,satin)
        if top>40:
            for x in (-.44,.38):
                f.box(w*x,-.69,top+.39,.18,.16,.69,cladding)
                f.box(w*x,-.69,top+.82,.26,.25,.23,beacon)

    def tower(x,s,w,d,floors,rad,n,main):
        rng=Random(431 if main else 811)
        top=floors*FLOOR
        skin=list(_skin(m,x,s,w,d,rad,n))
        for k,(f,width,half,count) in enumerate(skin):
            # Narrow unitised panes continue unlit across several stories.
            # A few tenants occupy a whole floor or one side of the tower.
            for j in range(-2,floors):
                z=FLOOR*j
                glass_type=mirror if main else smoke
                if j in (0,3,7,14) and (not half or j==3):
                    glass_type=studio if j==3 else night
                elif not half and rng.random()<(.17 if main else .4):
                    glass_type=rng.choice((night,night,studio,amber))
                if not main and half and j==3 and k%4 in (0,1):
                    glass_type=smoke
                glass(f,half,width,z,FLOOR,glass_type)
                f.panel(0,.022,z+.025,width,.17 if main else .38,cladding)
                if j in (0,4,10,floors-1):
                    f.box(0,.05,z,width+.054,.219,.253 if main else .489,zinc)
                if j==4 and not half:
                    f.box(0,.088,z-.28,width,.23,.316,recess)
                    if not main or k%3==1:
                        f.panel(.018,.212,z-.393,width*.81,.062,service)
            for i in range(count):
                u=width*(i/count-.5)
                # A dark extrusion, satin leading cap and the shadow line
                # left between them. A few wide fins mark structural columns.
                major=(i==0 and not half)
                size=.188 if major else (.088 if main else .14)
                # At the inside tangent, deep blades on every pane would
                # obscure all of the glass. Use deep primary fins and thin
                # secondary snap caps between them, as on a curtain wall.
                if f.yaw==pi/2:
                    extent=.278 if major else (.118 if i%3==0 else .066)
                elif half:
                    extent=.223 if main else .178
                else:
                    extent=.381 if major else .237
                f.box(u,.5*extent-.017,(top-6.6)/2,size,extent,top+6.77,
                      zinc if main else chalk)
                f.box(u,extent-.005,(top-6.6)/2,size*.65,.048,top+6.83,
                      satin if main else bronze)
            f.box(0,.025,top,width+.135,.46,.68,cladding)
            f.panel(0,.267,top-.29,width,.072,service if not main else zinc)
        root=Face(m,x-w/2,s,0)
        root.box(0,-d/2,top-.23,w-2*rad,d-.16,.42,cladding)
        root.box(0,-d/2,top-.23,w-.16,d-2*rad,.42,cladding)
        root.box(-w/2,-d/2,(top-6.6)/2,.32,d,top+6.6,slate)
        plant(root,w,d,top,int(s))

    def dining(f,w,z,seed):
        # Fully recessed fixtures, counter and banquettes in front of a
        # second, shaded glazed wall. Sight lines pass between the posts.
        r=Random(seed)
        f.panel(0,.107,z+1.64,w,3.28,plaster)
        f.panel(0,.142,z+1.83,w-.17,1.85,amber if seed%3==0 else plaster)
        f.box(0,.76,z+.11,w,1.6,.28,bronze)
        f.box(0,.83,z+3.12,w,1.86,.272,chalk)
        f.box(0,.85,z+2.954,w-.08,1.56,.079,linen)
        f.box(0,1.47,z+.49,w,.146,.62,lacquer)
        f.box(0,1.48,z+.839,w,.137,.073,bronze)
        modules=max(2,round(w/2.39))
        for i in range(modules):
            u=w*((i+.5)/modules-.5)
            f.box(u-w/(2*modules),1.47,z+1.62,.093,.187,3.19,bronze)
            f.box(u,.89,z+.987,1.01,.724,.097,biscuit)
            f.box(u,.89,z+.661,.11,.13,.68,recess)
            if r.random()<.83:
                drop=r.uniform(.63,.99)
                f.box(u,.91,z+2.96-drop/2,.026,.026,drop,shadow)
                f.box(u,.91,z+2.91-drop,.446,.35,.316,lantern)
                f.box(u,.91,z+2.72-drop,.372,.302,.053,tungsten)
            for side in (-1,1):
                f.box(u+side*.816,.91,z+.833,.134,.536,.68,lacquer)
                if r.random()<.56:
                    a=u+side*.683
                    f.box(a,.86,z+1.125,.312,.38,.47,shadow)
                    m.ball(f.at(a-side*.062,.86,z+1.515),(.13,.154,.172),
                           shadow,segments=7,rings=4)
            if r.random()<.37:
                f.panel(u,1.38,z+2.64,w/modules-.09,.54,linen)

    tower(-10.65,-12.,26.4,42.,19,5.43,12,True)
    tower(-13.2,110.,19.6,27.,16,3.37,7,False)

    def hotel(x,s,w,d,stories):
        # The two wings either side of the overpass share a bronze cornice.
        # Terraces follow a smaller footprint above the banquet floors.
        rng=Random(int(s*23))
        cut=4 if stories>7 else 3
        for level in (0,1):
            inset=1.71*level
            width=w-2*inset
            length=d-2*inset
            low,high=((-2,cut),(cut,stories))[level]
            radius=3.61-level*.76
            for idx,(f,span,half,div) in enumerate(_skin(
                    m,x-inset,s+inset,width,length,radius,7)):
                # The long elevation wraps the corner, then steps back
                # behind the balustrade of the public roof garden.
                for j in range(low,high):
                    z=j*FLOOR
                    busy=j in (1,cut-1,stories-1)
                    if not half and busy and f.yaw<pi and j!=cut-1:
                        dining(f,span,z,79*idx+3*j+int(s))
                    else:
                        mat=amber if busy else rooms if level else trades
                        if half and not busy and j in (0,cut+1):
                            mat=smoke
                        glass(f,half,span,z,FLOOR,mat)
                    f.box(0,.14,z,span+.081,.482,.527,bronze if busy else biscuit)
                    if busy:
                        f.box(0,.357,z+2.995,span+.193,.82,.345,bronze)
                        f.panel(0,.776,z+2.861,span+.173,.089,
                                linen if half else tungsten if j==cut-1 else service)
                    if not half and level and j<high-1 and f.yaw<pi:
                        bays=max(1,div//3)
                        for i in range(bays):
                            u=span*((i+.5)/bays-.5)
                            if rng.random()<.44:
                                drop=rng.uniform(.74,2.06)
                                f.panel(u,.062,z+2.93-drop/2,span/bays-.17,drop,
                                        plaster if rng.random()<.5 else cladding)
                for i in range(max(1,div//2)):
                    u=span*(i/max(1,div//2)-.5)
                    h=(high-low)*FLOOR
                    f.box(u,.115,low*FLOOR+h/2,.093,.262,h,zinc)
                z=high*FLOOR
                f.box(0,.155,z,span+.093,.603,.356,chalk)
                f.box(0,.43,z+.151,span+.17,.43,.092,bronze)
                if level:
                    f.panel(0,.667,z+.088,span+.081,.106,linen)
                else:
                    f.box(0,.219,z+.79,span+.088,.105,.825,smoke)
                    f.box(0,.22,z+1.24,span+.105,.11,.082,satin)
                    f.box(0,-.79,z,span+.071,2.31,.26,recess)
                    if not half and f.yaw<pi:
                        f.box(0,-.31,z+.48,span-.2,.62,.64,bronze)
                        for i in range(8):
                            u=span*((i+.5)/8-.5)
                            h=rng.uniform(.53,1.14)
                            f.box(u,-.21,z+.76+h/2,span/8,.41,h,foliage)
                        f.box(0,-.47,z+1.91,.11,.09,1.88,satin)
                        f.box(0,-.47,z+2.77,.46,.36,.146,tungsten)
            f=Face(m,x-w/2,s+inset,0)
            f.box(-width/2,-length/2,FLOOR*(low+high)/2,.26,length,
                  FLOOR*(high-low),cladding)
            if level:
                f.box(0,-length/2,high*FLOOR-.16,width-.38,length-2*radius,.32,zinc)
                f.box(0,-length/2,high*FLOOR-.16,width-2*radius,length-.38,.32,zinc)
                plant(f,width,length,high*FLOOR,int(s))

    hotel(-10.92,49.4,19.8,20.44,9)
    hotel(-11.16,87.9,15.72,16.45,6)

    fitout=[]

    def commercial(x,s,w,d,n,glazing,wall,seed):
        # Smaller tenancies on the side streets have loading bays, paired
        # heat pumps, external pipework and a weathered water tank.
        top=FLOOR*n
        f=Face(m,x-w/2,s,0)
        side=Face(m,x,s+d/2,pi/2)
        # The last shop facing the camera has real recessed rooms. Keep
        # the side wall at the street line and push only the core back.
        inset=2.56 if seed==8 else 0
        if inset:
            fitout.append((f,w,n,inset))
        f.box(0,-(d+inset)/2,(top-7)/2,w,d-inset,top+7,wall)
        for face,span in ((side,d),(f,w)):
            offset=inset if face is f else 0
            face.panel(0,.037-offset,(top-6.6)/2,span,top+6.6,
                       recess if offset else glazing)
            for j in range(n+1):
                z=j*FLOOR
                face.box(0,.147,z+.08,span+.28,.37,.58,wall)
                if j in (1,n-1,n):
                    face.box(0,.299,z+.27,span+.34,.314,.147,zinc)
            bays=round(span/3.1)
            for i in range(bays+1):
                u=span*(i/bays-.5)
                face.box(u,.13,top/2,.29,.41,top+.76,wall)
        plant(f,w,d,top,seed)
        f.box(0,-d*.5,top+.156,w+.36,d+.39,.32,zinc)
        u=-d/2+1.48
        side.box(u,.51,top/2,2.62,.62,top,biscuit)
        for j in range(0,n,2):
            z=j*FLOOR+1.11
            for dx in (-.594,.594):
                a=u+dx
                side.box(a,1.1,z,1.08,.59,.88,chalk)
                side.box(a,1.41,z,.862,.061,.67,recess)
                for i in range(4):
                    side.box(a,1.46,z-.24+.15*i,.81,.074,.034,zinc)
            side.box(u,1.11,z-.5,2.49,.73,.112,zinc)
            side.box(u,.91,z+1.42,.53,.31,.103,service if j%4 else linen)
        for i in range(2):
            a=u+1.41+i*.208
            m.tube(side.at(a,.682,-1),side.at(a,.682,top+.68),.079,zinc,6)
        if seed%2:
            u=-w*.29
            for dx in (-.93,.93):
                f.box(u+dx,-2.18,top+.8,.153,2.51,1.3,zinc)
            m.tube(f.at(u,-2.18,top+1.38),f.at(u,-2.18,top+3.93),1.48,bronze,16)
            for z in (1.42,3.86):
                m.tube(f.at(u,-2.18,top+z),f.at(u,-2.18,top+z+.146),1.54,satin,16)
        if s<155:
            side.box(2.01,.79,3.59,d*.58,1.58,.227,bronze)
            for i in range(4):
                side.box(2.01+(i-1.5)*d*.117,1.37,3.436,.684,.24,.098,lantern)

    commercial(-14.95,-54.5,16.,16.4,8,night,slate,4)
    commercial(-10.64,-34.8,13.6,16.1,6,studio,zinc,5)
    commercial(-13.86,33.1,12.4,11.6,5,trades,slate,7)
    commercial(-10.85,142.2,16.2,13.71,7,amber,biscuit,8)
    commercial(-13.31,162.7,19.4,18.6,12,night,cladding,9)
    commercial(-11.43,188.8,15.3,15.5,8,rooms,bronze,11)
    commercial(-17.91,210.2,17.2,21.6,13,studio,zinc,13)

    # Leave the overpass and the top of the bend open to the sky. A second
    # row returns warm office light in reflections through the dark gaps.
    for i,(s,width,depth,n) in enumerate((
            (-52,19,21,11),(-25,22,24,15),(14,15,18,8),(34,18,23,12),
            (88,23,17,13),(117,25,23,19),(158,28,24,16),(202,24,28,21))):
        f=Face(m,-42-width/2,s,0)
        side=Face(m,-42,s+depth/2,pi/2)
        h=n*FLOOR
        f.box(0,-depth/2,(h-6)/2,width,depth,h+6,cladding)
        f.box(1,-depth*.48,h+2.51,width*.63,depth*.55,5.02,zinc)
        for face,span in ((f,width),(side,depth)):
            face.panel(0,.048,h/2,span,h,night if i%3 else trades)
            for j in range(3,n,6):
                face.box(0,.08,j*FLOOR,span+.12,.24,.82,recess)
        if n>12:
            f.box(0,-depth*.5,h+7.54,.13,.13,5.63,satin)
            f.box(0,-depth*.5,h+10.54,.32,.34,.47,beacon)

    # Entrance canopy of the near tower. Three separate sections follow
    # the bent street. The knife-edge lip hides the lamps from above.
    for i in range(3):
        f=Face(m,-10.65,7.83+i*5.43,pi/2)
        f.box(0,.96,3.34,5.43,2.04,.214,cladding)
        f.box(0,1.97,3.33,5.43,.083,.32,zinc)
        f.box(0,.99,3.207,5.34,1.79,.057,plaster)
        for j in range(3):
            u=(j-1)*1.81
            f.box(u,1.51,3.162,.63,.216,.081,cool if i==1 else linen)
            f.box(u,.41,.59,1.72,.56,1.37,slate)
            f.box(u,.67,1.32,1.73,.143,.113,satin)
        if i!=1:
            f.box(0,1.63,1.54,.162,.14,3.41,zinc)
        else:
            for u in (-1.54,1.54):
                m.tube(f.at(u,.12,4.91),f.at(u,1.87,3.45),.034,satin,6)
    # The rooftop plant room is recessed behind a wind screen. Its last
    # few uprights catch the light at the extreme upper left of the shot.
    roof=Face(m,-12.56,20.58,pi/2)
    h=19*FLOOR
    roof.box(0,-2.36,h+1.29,8.31,4.92,2.66,slate)
    for i in range(8):
        roof.box(0,.18,h+.44+.265*i,8.64,.173,.112,zinc)
    for i in range(6):
        roof.box((i-2.5)*1.67,.24,h+1.43,.098,.153,2.94,satin)
    roof.box(4.18,.24,h+3.05,.203,.196,.24,beacon)

    # The final three visible floors belong to different tenants. Back
    # walls, work surfaces and blinds separate in parallax as the car passes.
    oak=m.mat((.16,.074,.027),.52,.08,(.039,.017,.005))
    curtain=m.mat((.17,.15,.14),.68,.07,(.05,.042,.029))
    grey=m.mat((.25,.31,.31),.61,.03,(.098,.122,.119))
    screen=m.mat((.092,.126,.15),.17,.17,(.12,.246,.31))
    for f,w,stories,depth in fitout:
        pitch=w/round(w/3.1)
        left=w/2-3*pitch
        f.panel((left-w/2)*.5,0,stories*FLOOR*.5,left+w/2,stories*FLOOR,night)
        f.box(left,-depth*.5,stories*FLOOR*.5,.14,depth,stories*FLOOR,slate)
        for j in range(stories):
            z=j*FLOOR
            if j not in (1,2,3,4):
                f.panel(left+1.5*pitch,0,z+1.65,3*pitch,FLOOR,smoke)
                continue
            back=(recess,curtain,plaster,grey,linen)[j]
            f.panel(left+1.5*pitch,-2.43,z+1.65,3*pitch,FLOOR,back)
            f.box(left+1.5*pitch,-1.22,z+.149,3*pitch,2.53,.29,cladding)
            f.box(left+1.5*pitch,-1.22,z+3.09,3*pitch,2.53,.253,back)
            for col in range(3):
                u=left+(col+.5)*pitch
                f.box(u,-.061,z+1.65,.071,.091,FLOOR,bronze)
                f.box(u,-.064,z+.71,pitch,.115,.19,zinc)
                if j==1:
                    f.panel(u,-.139,z+1.76,pitch-.13,2.49,mirror if col!=2 else night)
                if j==2:
                    # The bookshop workroom: wall-mounted shelving, stacks
                    # of different heights, warm pendant over the till.
                    r=Random(846+col)
                    for row in range(3):
                        h=z+1.03+.48*row
                        f.box(u,-2.149,h,2.69,.37,.067,oak)
                        for k in range(12):
                            if r.random()<.36:
                                continue
                            b=r.uniform(.14,.36)
                            f.box(u+(k-5.5)*.212,-2.15,h+.04+b/2,
                                  r.uniform(.087,.208),.208,b,
                                  r.choice((oak,slate,curtain,bronze,linen)))
                    f.box(u,-.76,z+.801,2.92,.64,1.03,oak)
                    f.box(u,-.76,z+1.37,3.02,.73,.104,zinc)
                    if col!=1:
                        x=u+(.62 if col==0 else -.73)
                        f.box(x,-1.24,z+2.73,.025,.024,.61,shadow)
                        f.box(x,-1.24,z+2.38,.57,.38,.231,lantern)
                        f.box(x,-1.24,z+2.24,.49,.36,.046,tungsten)
                if j==3:
                    # One late desk with a lit screen in an otherwise dim suite.
                    if col==2:
                        f.box(u,-1.32,z+1.08,2.36,.83,.097,oak)
                        for dx in (-1.03,1.03):
                            f.box(u+dx,-1.32,z+.68,.076,.67,.79,recess)
                        f.box(u-.48,-1.35,z+1.37,.135,.14,.48,shadow)
                        f.box(u-.48,-1.35,z+1.67,.72,.11,.46,recess)
                        f.panel(u-.48,-1.28,z+1.67,.656,.395,screen)
                        f.box(u+.43,-1.55,z+2.89,.86,.24,.096,service)
                    else:
                        f.box(u,-1.9,z+1.16,2.37,.64,1.62,cladding)
                if j==4:
                    # Unoccupied lounge, with a recessed side-lit ceiling.
                    f.box(u,-2.26,z+2.72,2.95,.31,.21,oak)
                    f.panel(u,-2.09,z+2.61,2.89,.076,tungsten)
                    f.box(u,-1.92,z+.77,2.82,.65,.83,lacquer)
                    f.box(u,-1.62,z+.68,2.76,.48,.221,curtain)
                    if col==2:
                        f.box(u+.69,-.59,z+.68,.56,.53,.64,recess)
                        for k in range(8):
                            b=.86+.441*sin(5.91*k+1.36)
                            f.box(u+.69+.259*sin(k*3.63),-.59+.18*cos(k),
                                  z+.92+b/2,.142,.15,b,foliage)
                # The roller shades are operated separately, with visible
                # slats in just the partly open front row.
                drop={2:(1.37,0,.27),3:(2.18,1.77,.58),4:(.46,.83,0)}.get(j)
                if drop and drop[col]:
                    h=drop[col]
                    for k in range(ceil(h/.132)):
                        f.box(u,-.21,z+2.899-k*.132,pitch-.21,.092,.093,
                              curtain if j!=4 else plaster)
                    f.box(u,-.223,z+2.927-h,pitch-.18,.125,.089,bronze)

        for u,out,z,lean in ((5.78,-1.54,2*FLOOR+1.89,.09),
                             (3.87,-1.36,2*FLOOR+1.79,-.10),
                             (7.15,-.91,3*FLOOR+1.65,-.13)):
            m.ball(f.at(u,out,z-.43),(.229,.19,.365),shadow,segments=9,rings=6)
            m.ball(f.at(u+lean,out,z),(.123,.146,.166),shadow,segments=9,rings=6)
            m.tube(f.at(u-.16,out,z-.32),f.at(u-.27+lean,out+.1,z-.57),.074,shadow,6)
            m.tube(f.at(u-.27+lean,out+.1,z-.57),f.at(u+lean,out+.29,z-.53),.061,shadow,6)
