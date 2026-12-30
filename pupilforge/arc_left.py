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
    mirror = m.mat((.006,.011,.014),.044,.12,kind=18)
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
    fin_back=m.mat((.022,.024,.023),.39,.29)
    fin_cap=m.mat((.164,.161,.152),.144,.67)
    bevel=m.mat((.458,.443,.410),.064,.83)
    pewter=m.mat((.162,.161,.150),.163,.59)
    nickel=m.mat((.272,.262,.242),.097,.71)
    rubber=m.mat((.012,.013,.013),.71)
    # Mixed lighting on the acquired floors of the two towers. Floors
    # which share an occupier also share the same lamp colour.
    drafting=m.mat((.031,.044,.061),.21,.19,(.271,.359,.413),11)
    reading=m.mat((.047,.043,.037),.23,.17,(.36,.285,.166),13)
    stacks=m.mat((.033,.048,.046),.19,.22,(.136,.227,.168),12)
    operations=m.mat((.052,.055,.057),.24,.18,(.419,.437,.387),10)
    # Fit out the offices after the main curtain wall and its anchors.
    pockets=[]
    suites=[]
    night_shift=[]
    dining_rooms=[]
    # Stainless caps on the long elevation see the overcast sky and
    # the illuminated street at slightly different grazing angles.
    burnished=m.mat((.384,.358,.312),.083,.8)
    anodised=m.mat((.169,.191,.202),.141,.74)
    blades=[]
    garden=[]
    landings=[]
    neighbours=[]
    frontage=[]

    def glass(f, half, w, bottom, h, material):
        start = len(m.points)
        f.panel(0,0,bottom+h/2,w,h,material)
        if half and material in (mirror,smoke):
            # The insulating sheets of the large-radius tower are cold-bent
            # less tightly than their supporting rail. Small changes of
            # reflected angle at the gaskets keep them distinct at a distance.
            sweep=half*(.71 if f.y<30 else 1.)
            a,b = f.yaw-sweep, f.yaw+sweep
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

    # Clerestory lights behind the otherwise dark insulating units.
    # Keep the backing behind the mullions so each lamp disappears at
    # a different viewing angle on approach. Keys are (bay group, floor).
    transoms={(16,2):(0,1), (17,1):(0,), (19,6):(0,1,3),
              (20,1):(0,1), (21,5):(4,5), (18,8):(1,2,3)}
    apertures=[]

    def tower(x,s,w,d,floors,rad,n,main):
        rng=Random(431 if main else 811)
        top=floors*FLOOR
        skin=list(_skin(m,x,s,w,d,rad,n))
        for k,(f,width,half,count) in enumerate(skin):
            if main and 4<=k<=21:
                frontage.append((k,f,width,half))
            # Narrow unitised panes continue unlit across several stories.
            # A few tenants occupy a whole floor or one side of the tower.
            for j in range(-2,floors):
                z=FLOOR*j
                glass_type=mirror if main else smoke
                if j in (0,3,7,14) and (not half or j==3):
                    glass_type=studio if j==3 else night
                elif not half and rng.random()<(.17 if main else .4):
                    glass_type=rng.choice((night,night,studio,amber))
                if main:
                    # The tangent faces both the watch and the white sign.
                    # Keep the two mezzanine floors continuous reflective
                    # glass, with the occupied galleries above and below.
                    if 16<=k<=21 and j in (1,2):
                        glass_type=mirror
                    if j==3 and half and k<16:
                        glass_type=reading if k in (6,7) else mirror if k>10 else night
                    if 16<=k<=21:
                        if j in (5,6) and k in (16,17,20):
                            glass_type=drafting if k<20 else reading
                        if j==4 and k in (17,18,19):
                            glass_type=operations
                        if j in (9,10) and k>=18:
                            glass_type=stacks if k==18 else operations
                        if j==3:
                            # A night desk spans two suites above the lobby.
                            # Keep the glazing dark around the corner.
                            glass_type=(night,mirror,studio,studio,night,mirror)[k-16]
                        if j==7:
                            glass_type=(night,night,drafting,drafting,mirror,mirror)[k-16]
                        if j in (8,9) and k>=20:
                            glass_type=operations if j==8 else reading
                else:
                    if j==3 and half:
                        glass_type=smoke if k%4 in (0,1) else drafting
                    if 4<=k<=13 and j in (1,5,6,9,11,12):
                        glass_type=(night,reading,stacks,smoke,operations)[(k//3+j)%5]
                    if 9<=k<=13 and j in (2,5,8):
                        landings.append((f,width,k,j))
                pocket=main and ((7<=k<=11 and j in (0,2))
                                 or (k,j) in ((4,1),(5,1),(12,4),(13,4),
                                               (16,4),(17,0),(19,5),(20,4)))
                if not main and ((j==1 and k in (11,12,13)) or (j==3 and k in (12,13))):
                    night_shift.append((f,width,k,j))
                elif main and (k,j) in ((17,3),(18,3),(21,3),(20,0)):
                    # A continuous meeting room, a night office and a
                    # recessed door below the entrance canopy.
                    suites.append((f,width,k,z))
                elif main and 16<=k<=21 and glass_type==mirror and 0<=j<=10:
                    # One insulated unit per pair of fins. After the
                    # road bend each pane has its own plane of reflection.
                    pitch=width/count
                    for bay in range(count):
                        x0=(bay+.5)*pitch-width/2
                        if bay not in transoms.get((k,j),()):
                            f.panel(x0,0,z+FLOOR/2,pitch,FLOOR,mirror)
                            continue
                        apertures.append((f,x0,z,pitch,k,j,bay))
                elif pocket:
                    depth=.91 if half else 1.12
                    px,py,_=f.at(0,-depth,0)
                    rear=Face(m,px,py,f.yaw)
                    glass(rear,0,width,z,FLOOR,plaster if j==0 else recess)
                    pockets.append((f,width,depth,k,j))
                else:
                    glass(f,half,width,z,FLOOR,glass_type)
                f.panel(0,.011,z+.018,width,.038 if main else .38,
                        fin_back if main else cladding)
                if j in (0,4,10,floors-1):
                    f.box(0,.05,z,width+.054,.166 if main else .219,
                          .131 if main else .489,fin_back if main else zinc)
                if j==4 and not half:
                    f.box(0,.088,z-.28,width,.23,.316,recess)
                    if not main or k%3==1:
                        f.panel(.018,.212,z-.393,width*.81,.062,service)
            for i in range(count):
                u=width*(i/count-.5)
                # A dark extrusion, satin leading cap and the shadow line
                # left between them. A few wide fins mark structural columns.
                major=(i==0 and not half)
                size=(.104 if main else .188) if major else (.064 if main else .14)
                # At the inside tangent, deep blades on every pane would
                # obscure all of the glass. Use deep primary fins and thin
                # secondary snap caps between them, as on a curtain wall.
                if f.yaw==pi/2:
                    if main:
                        extent=.145 if major else (.070 if i%2 else .048)
                    else:
                        extent=.241 if major else (.103 if i%3==0 else .052)
                elif half:
                    extent=.078 if main else .178
                else:
                    extent=.381 if major else .237
                # A replacement glass unit spanning two lights has only a
                # flush pressure strip at the old joint. The exposed mullion
                # sits between the projecting end caps of the new panel.
                cap=fin_cap if main else bronze
                if f.yaw==pi/2 and not major:
                    unit=(k,i)
                    if unit in ((17,2),(19,4),(20,1),(21,3),(11,3),(12,2),(13,5)):
                        f.box(u,.016,(top-6.6)/2,.047,.048,top+6.77,fin_back)
                        f.box(u,.043,(top-6.6)/2,.021,.013,top+6.77,anodised)
                        continue
                    if unit in ((17,3),(19,3),(20,2),(21,4),(11,4),(12,3),(13,4)):
                        extent=.145 if main else .197
                        size*=1.28
                        cap=burnished
                f.box(u,.5*extent-.017,(top-6.6)/2,size,extent,top+6.77,
                      fin_back if main else chalk if major else cladding)
                f.box(u,extent-.005,(top-6.6)/2,size*.65,.048,top+6.83,
                      cap)
                if main and f.yaw<pi:
                    blades.append((f,u,extent,size,width/count,top))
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

    # Carry the road-facing glass across the full view on approach. The
    # rounded corner now turns away before the lights opposite come into
    # reflection. A setback behind the trailing edge reveals the next roof.
    tower_x, tower_s, tower_length = -12.65, -26.5, 39.15
    tower(tower_x,tower_s,26.4,tower_length,19,5.43,12,True)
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
                    if j==1 and (idx==2 or f.yaw==pi/2 or 5<=idx<=8):
                        dining_rooms.append((f,span,z,idx,stories,half))
                    elif not half and busy and f.yaw<pi and j!=cut-1:
                        dining(f,span,z,79*idx+3*j+int(s))
                    else:
                        mat=amber if busy else rooms if level else trades
                        if half and not busy and j in (0,cut+1):
                            mat=smoke
                        glass(f,half,span,z,FLOOR,mat)
                    if f.yaw<pi and j>=0:
                        garden.append((f,span,half,j,cut,stories,idx))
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
        if s>140:
            neighbours.append((f,side,w,d,n,seed))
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
        # Keep the front of the fifth-floor roof free for the terrace.
        if seed==7:
            plant(Face(m,x-w/2,s+8.59,0),w,d-8.59,top,seed)
        else:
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
    commercial(-14.08,-34.8,13.6,7.03,6,studio,zinc,5)
    commercial(-11.54,16.5,12.4,15.8,5,trades,slate,7)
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
        # Each mast stands on the lift overrun instead of the roof centre.
        shift,drop,rise,breadth,run=((.19,.34,2.8,.33,.48),
                                    (-.18,.56,5.9,.41,.36),
                                    (.074,.64,4.31,.76,.54))[i%3]
        f.box(width*shift,-depth*drop,h+rise/2,width*breadth,depth*run,rise,zinc)
        for face,span in ((f,width),(side,depth)):
            face.panel(0,.048,h/2,span,h,night if i%3 else trades)
            for j in range(3,n,6):
                if i%3==1 and j+3<=n:
                    face.box(-span*.38,.128,j*FLOOR,.19*span,.442,6*FLOOR,slate)
                else:
                    face.box(0,.174,j*FLOOR,span+.12,.42,1.68 if i%3 else .52,recess)
        if n>12:
            pole=(3.36,6.21,4.29)[i%3]
            f.box(width*shift,-depth*drop,h+rise+pole/2,.13,.13,pole,satin)
            f.box(width*shift,-depth*drop,h+rise+pole,.32,.34,.47,beacon)

    # Entrance canopy of the near tower. Three separate sections follow
    # the bent street. The knife-edge lip hides the lamps from above.
    for i in range(3):
        f=Face(m,tower_x,tower_s+tower_length-5.43+(i-2.5)*5.43,pi/2)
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
    roof=Face(m,tower_x-1.91,tower_s+tower_length-9.42,pi/2)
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
    opal=m.mat((.287,.349,.377),.32,emit=(.186,.263,.284))

    def lathe(f,x,d,z,levels,finish,count=10):
        # Each ring is measured in the plane of the local shop frontage.
        # Shift the axis between rings for leaning bodies and lamp shades.
        prev=None
        for dz,dx,w,depth in levels:
            ring=[f.at(x+dx+w*cos(i*2*pi/count),d+depth*sin(i*2*pi/count),z+dz)
                  for i in range(count)]
            if prev is not None:
                for k in range(count):
                    m.quad(prev[k-1],ring[k-1],ring[k],prev[k],finish)
            else:
                for k in range(2,count):
                    m.tri(ring[0],ring[k-1],ring[k],finish)
            prev=ring
        for k in range(2,count):
            m.tri(prev[0],prev[k],prev[k-1],finish)

    def pendant(f,x,d,ceiling,drop,r,light):
        # A metal lip catches the lamplight along the flared edge.
        z=ceiling-drop
        m.tube(f.at(x,d,z+.083),f.at(x,d,ceiling+.021),.017,slate,5)
        lathe(f,x,d,z,((-.14,0,r,r),(-.09,0,r*.97,r*.97),
                       (.086,0,r*.32,r*.32),(.152,0,.051,.051)),bronze)
        m.ball(f.at(x,d,z-.149),(r*.81,r*.81,r*.257),light,9,5)

    def reader(f,x,d,z,s,coat):
        # Feet on the floor, leaning over an open book. Both forearms
        # rest on the tabletop, with the near elbow slightly further out.
        for a in (-1,1):
            knee=f.at(x+s*.391,d+a*.118,z+.411)
            m.tube(f.at(x,d+a*.091,z+.487),knee,.091,slate,7)
            m.tube(knee,f.at(x+s*.308,d+a*.115,z+.109),.064,slate,6)
            f.box(x+s*.368,d+a*.129,z+.067,.236,.135,.113,shadow)
            elbow=f.at(x+s*(.265+a*.046),d+.21*a,z+.816)
            m.tube(f.at(x+.129*s,d+.159*a,z+.979),elbow,.073,coat,6)
            m.tube(elbow,f.at(x+.489*s,d+.103*a,z+.802),.053,coat,6)
        lathe(f,x,d,z,((.438,0,.169,.182),(.643,.012*s,.149,.177),
                       (.921,.098*s,.152,.206),(.999,.159*s,.139,.199),
                       (1.088,.201*s,.068,.081)),coat)
        m.ball(f.at(x+.266*s,d,z+1.146),(.121,.112,.147),bronze,9,5)
        m.ball(f.at(x+.242*s,d,z+1.208),(.13,.126,.124),shadow,9,5)
        f.box(x-.146*s,d,z+.695,.078,.414,.517,oak)
        f.box(x,d,z+.412,.407,.459,.065,oak)
        for a in (-1,1):
            f.box(x+a*.157,d,z+.206,.068,.412,.397,pewter)

    def pot(f,x,d,z,scale):
        # Leaves wrap and then trail over the rim. Their creased blades
        # separate from the vanishingly thin petioles in silhouette.
        def p(a,b,c):
            return f.at(x+a*scale,d+b*scale,z+c*scale)
        lathe(f,x,d,z,((0,0,.131*scale,.131*scale),
                       (.274*scale,0,.186*scale,.186*scale),
                       (.308*scale,0,.181*scale,.181*scale)),oak)
        for i in range(11):
            a=2.4*i
            r=.235+.108*sin(i*4.03)
            h=.792+.206*sin(i*1.373)
            u,v=cos(a),sin(a)
            node=p(r*u*.64,r*v*.64,h*.77)
            m.tube(p(0,0,.293),node,.013*scale,foliage,4)
            tip=p((r+.144)*u,(r+.144)*v,h-.085)
            mid=p(r*u,r*v,h)
            for side in (-1,1):
                edge=p(r*u-.076*v*side,r*v+.076*u*side,h-.06)
                m.quad(node,edge,tip,mid,foliage if i%4 else fin_back)

    def guest(f,x,d,base,side,standing=False):
        # Bend the spine towards the table, with one arm reaching over
        # the counter. 'base' is the finished floor in this room.
        shoulders=base+(1.33 if standing else .959)
        m.ball(f.at(x,d,shoulders-.166),(.198,.175,.318),shadow,8,5)
        m.ball(f.at(x+side*.063,d,shoulders+.157),(.119,.136,.143),bronze,7,4)
        m.ball(f.at(x+side*.039,d-.01,shoulders+.223),(.127,.137,.114),shadow,7,4)
        elbow=f.at(x+.174*side,d+.114,base+(.97 if standing else .784))
        m.tube(f.at(x,d+.106,shoulders-.031),elbow,.069,slate,6)
        m.tube(elbow,f.at(x+.432*side,d+.141,base+(.946 if standing else .842)),.057,slate,6)

    # The busy window level is an enclosed bay projecting beyond the
    # main facade. Set the rear wall back beyond the original glass line.
    for f,w,z,k,n,half in dining_rooms:
        kitchen=n==6
        if half:
            # In the rounded ends each reveal converges on the centre of
            # the curve. The partitions only close off the ends of the run.
            inner=w-2*.877*sin(half)/cos(half)
            f.panel(0,-.877,z+1.65,inner+.007,3.3,grey if kitchen else plaster)
            for h,mat in ((.192,oak),(2.91,cladding)):
                f.box(0,-.335,z+h,w,1.284,.205,mat)
            if k in (5,8):
                sign=-1 if k==5 else 1
                m.quad(f.at(w*.5*sign,0,z),f.at(inner*.5*sign,-.877,z),
                       f.at(inner*.5*sign,-.877,z+FLOOR),f.at(w*.5*sign,0,z+FLOOR),slate)
            f.box(0,-.244,z+.759,w,.346,.884,oak)
            f.box(0,-.237,z+1.21,w+.021,.439,.087,satin)
            if k in (5,6,7):
                f.box(0,-.361,z+2.74,w-.057,.267,.053,cool if kitchen else tungsten)
            if k==6:
                guest(f,.091,-.605,z+.312,1,standing=True)
            elif k==8:
                f.box(-.186,-.179,z+1.437,.337,.298,.378,lacquer)
                for i in range(5):
                    h=.47+.273*cos(i*4.47)
                    f.box(-.11+.173*sin(i*1.81),-.15,z+1.539+h*.5,.092,.129,h,foliage)
            continue

        side=k>=10
        f.panel(0,-.794,z+1.642,w,3.287,grey if kitchen else plaster)
        f.box(0,.394,z+.122,w,2.434,.247,slate)
        f.box(0,.408,z+3.112,w,2.478,.307,cladding)
        f.box(0,.416,z+2.898,w,2.38,.117,service if kitchen else linen)
        f.box(0,1.488,z+.419,w,.192,.421,slate if kitchen else oak)
        f.box(0,1.517,z+.656,w,.17,.076,nickel)
        for sign in (-1,1):
            u=(w-.102)*.5*sign
            f.box(u,1.474,z+1.62,.105,.173,2.91,bronze)
            if not side or (sign==-1 and k==10) or (sign==1 and k==(11 if kitchen else 12)):
                f.box(u,.351,z+1.622,.138,2.301,3.01,cladding)
        f.box(w*(.197 if k%2 else -.135),1.484,z+1.673,.049,.097,2.701,pewter)
        if kitchen:
            # Brushed stainless-steel pass and a strip of white light
            # between the range hood and the dark serving counter.
            f.box(0,.574,z+.696,w-.15,.65,.878,slate)
            f.box(0,.634,z+1.176,w-.093,.743,.086,satin)
            f.panel(0,.906,z+.981,w-.26,.206,bronze)
            span=w*(.593 if k==10 else .371)
            x=w*(.135 if k==10 else -.2)
            f.box(x,-.156,z+2.492,span,.955,.612,zinc)
            f.box(x,-.095,z+2.153,span-.116,.657,.079,cool if k==10 else service)
            f.panel(x,-.74,z+1.501,span,1.481,opal if k!=11 else service)
            f.box(x,-.461,z+1.34,span,.381,.071,satin)
            for i in (-3,-2,1,2):
                u=x+i*span/9
                f.box(u,-.456,z+1.5,.165,.194,.249,grey if i%2 else shadow)
            if k!=11:
                guest(f,x-.199,.175,z+.248,1,standing=True)
            for i in range(3):
                u=w*(.243 if k==11 else -.354)+i*.216
                h=.231-.061*i
                f.box(u,.626,z+1.22+h*.5,.184,.232,h,linen)
            if k==10:
                # Near the end wall, the counter is seen almost end-on.
                # Put a patron on the high stool in front of the pass.
                seat=-1.137
                guest(f,seat,1.196,z+.455,1)
                m.tube(f.at(seat,1.193,z+.25),f.at(seat,1.193,z+.919),.082,pewter,7)
                m.tube(f.at(seat,1.193,z+.877),f.at(seat,1.193,z+.963),.239,lacquer,10)
                m.tube(f.at(seat,1.174,z+.99),f.at(seat+.358,1.226,z+.855),.106,shadow,7)
                m.tube(f.at(seat+.358,1.226,z+.855),f.at(seat+.267,1.193,z+.369),.075,shadow,7)
                m.tube(f.at(seat+.123,1.154,z+1.364),f.at(seat+.263,.928,z+1.243),.065,slate,6)
                lathe(f,seat+.482,.819,z+1.224,((0,0,.061,.061),(.126,0,.086,.086)),opal,8)
                # A bowed paper lamp beside the return. The two ferrules
                # and a handful of bamboo ribs show through its shade.
                x,d=-w/2-.268,1.097
                m.tube(f.at(x,d,z+2.318),f.at(x,d,z+2.829),.018,recess,5)
                f.box(x+.194,d,z+2.854,.539,.118,.096,bronze)
                lathe(f,x,d,z+1.567,((0,0,.117,.117),(.147,0,.197,.197),
                                     (.343,0,.213,.213),(.625,0,.189,.189),
                                     (.748,0,.118,.118)),lantern,12)
                for h,r in ((1.567,.126),(2.309,.128)):
                    m.tube(f.at(x,d,z+h-.032),f.at(x,d,z+h+.031),r,shadow,10)
                for i in range(5):
                    h=1.758+.097*i
                    r=.216-.004*(i-2)**2
                    m.tube(f.at(x,d,z+h),f.at(x,d,z+h+.014),r,bronze,12)
                for i in range(5):
                    f.box(x+.178,.021+.113*i,z+1.678,.092,.053,2.45,oak)
                for i in range(2):
                    a=1.164+i*.31
                    lathe(f,a,.714,z+1.222,((0,0,.084,.084),(.192,0,.085,.085),
                                             (.304,0,.053,.053),(.382,0,.053,.053)),bronze,7)
            if k==11:
                guest(f,.63,1.169,z+.247,-1)
                f.box(.735,1.198,z+.526,.185,.166,.529,bronze)
                f.box(.752,1.198,z+.762,.492,.411,.097,lacquer)
        else:
            # A group at the long table, with one bay already cleared.
            # The banquet suite has a continuous valance, parted at
            # different widths to leave the curved corner unobstructed.
            f.box(0,-.321,z+.581,w-.29,.506,.683,lacquer)
            f.box(0,-.594,z+1.154,w-.277,.159,.601,oak)
            f.box(0,.48,z+.986,w*.678,.841,.091,linen if k!=12 else oak)
            for s in (-1,1):
                f.box(s*w*.264,.467,z+.609,.117,.614,.668,bronze)
                if s==-1 or k in (2,11):
                    guest(f,s*w*.294,-.204,z+.25,-s)
            if k==11:
                guest(f,-.543,1.106,z+.25,1)
                f.box(-.576,1.256,z+.806,.478,.11,.675,oak)
            f.box(0,1.39,z+2.697,w,.226,.286,oak)
            for i in range({2:6,10:2,11:3,12:8}[k]):
                x=(w*.5-.146-.125*i)*(1 if k%2 else -1)
                f.box(x,1.32+.037*(i%2),z+1.693,.135,.123,2.066,
                      curtain if i%2 else plaster)
            for i in range(1 if k in (2,12) else 2):
                x=w*(.175*(-1)**i if k in (10,11) else -.072)
                h=.634+.082*i
                f.box(x,.338,z+2.82-h/2,.03,.028,h,shadow)
                m.tube(f.at(x,.338,z+2.553-h),f.at(x,.338,z+2.82-h),.284,
                       lantern if k!=12 else curtain,10)
                m.tube(f.at(x,.338,z+2.52-h),f.at(x,.338,z+2.553-h),.243,
                       tungsten if k!=12 else linen,10)
            if k!=12:
                for i in (-1,0,1):
                    f.box(.648*i,.314,z+1.118,.106,.098,.173,opal if i==1 else nickel)

    # On the return past the rail bridge the camera sees these rooms
    # obliquely, so join the adjacent bays at the common slab. Individual
    # solid end walls between desks would hide the whole floor.
    for f,w,k,j in night_shift:
        z=j*FLOOR
        call_room=j==1
        back=(grey if k==11 else opal if k==12 else curtain) if call_room else plaster
        f.panel(0,-2.28,z+1.65,w,FLOOR,back)
        f.box(0,-1.136,z+.12,w,2.283,.24,slate)
        f.box(0,-1.136,z+3.087,w,2.283,.422,cladding)
        f.box(0,-.912,z+2.851,w,1.819,.069,service if call_room else linen)
        if k==(11 if call_room else 12):
            f.box(-w*.5,-1.14,z+1.63,.107,2.34,3.19,slate)
        if k==13:
            f.box(w*.5,-1.15,z+1.63,.12,2.34,3.19,grey)
        active=call_room and k==12 or not call_room and k==13
        if active or k==11:
            f.box(.438,-.66,z+2.767,3.542,.279,.087,cool if call_room else tungsten)
            f.box(-1.61,-1.847,z+2.784,1.702,.161,.092,service)
        f.box(0,-1.82,z+.814,w-.108,.587,1.104,cladding)
        for i in (-1,0,1):
            u=w*i*.321
            f.box(u,-.883,z+1.02,w*.316,.706,.086,oak)
            f.box(u-.601,-.874,z+.613,.087,.51,.738,slate)
            if active or i==1:
                f.box(u+.25,-.837,z+1.256,.092,.083,.392,nickel)
                f.box(u+.25,-.834,z+1.516,.63,.104,.389,shadow)
                f.panel(u+.25,-.768,z+1.514,.577,.336,screen if i!=1 else opal)
            if active and i in (-1,1) or k==11 and i==0:
                guest(f,u-.224,-1.317,z+.241,1)
            elif i==0:
                f.box(u,-1.286,z+1.107,.473,.119,.624,recess)
        # A short row of blinds catches the brighter strip lights.
        drops={(11,1):(.31,1.27,1.49),(12,1):(.49,0,.23),(13,1):(1.21,1.11,2.21),
               (12,3):(1.71,.21,.26),(13,3):(0,.77,.84)}
        for i,h in enumerate(drops[k,j]):
            if h:
                u=(i-1)*w/3
                f.panel(u,-.166,z+2.811-h*.5,w/3-.036,h,grey if call_room else curtain)
                f.box(u,-.161,z+2.801-h,w/3,.093,.06,pewter)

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
                if j==1 and col!=2:
                    f.panel(u,-.139,z+1.76,pitch-.13,2.49,mirror)
                if j==1 and col==2:
                    # The last reading table above the closed shop. The
                    # adjacent bays retain the street reflections.
                    floor=z+.295
                    f.box(u-1.58,-1.26,z+1.653,.123,2.37,2.732,oak)
                    f.box(u+1.586,-1.263,z+1.655,.119,2.36,2.73,cladding)
                    f.box(u,-2.327,z+1.615,3.108,.176,2.654,plaster)
                    f.box(u-.64,-2.177,z+1.552,1.66,.124,2.411,linen)
                    for dx in (.309,.873,1.435):
                        f.box(u+dx,-2.04,z+1.614,.049,.313,2.536,oak)
                    for i in range(5):
                        h=z+.565+.396*i
                        f.box(u+.874,-2.038,h,1.16,.363,.061,oak)
                        for t in range(8):
                            if (i+t*3)%7<2:
                                continue
                            height=.241+.071*sin(t*3.73+i)
                            f.box(u+.398+t*.132,-2.058,h+.032+height*.5,
                                  .122,.256,height,(bronze,grey,lacquer,oak)[(i+t)%4])
                    f.box(u-.061,-1.047,floor+.713,.911,.821,.075,oak)
                    f.box(u-.061,-1.047,floor+.341,.121,.519,.678,slate)
                    reader(f,u-.724,-1.083,floor,1,shadow)
                    pendant(f,u-.183,-1.163,z+2.951,.794,.274,tungsten)
                    for side in (-1,1):
                        spine=u-.14
                        a=spine+.178*side
                        m.quad(f.at(spine,-1.199,floor+.754),f.at(a,-1.199,floor+.795),
                               f.at(a,-.941,floor+.795),f.at(spine,-.941,floor+.754),linen)
                    m.tube(f.at(u+.173,-.96,floor+.752),f.at(u+.173,-.96,floor+.899),.072,plaster,7)
                    pot(f,u+1.13,-.629,floor,1.144)
                    # Stack the folded screen against the right-hand reveal.
                    for i in range(5):
                        f.box(u+1.067+i*.096,-.311+.057*(i%2),z+1.699,
                              .107,.136,2.432,oak if i%2 else curtain)
                    f.box(u,-.239,z+2.842,pitch-.158,.183,.163,bronze)
                    f.box(u,-.115,z+.464,pitch-.099,.176,.234,slate)
                    # The entrance canopy below the window is folded zinc,
                    # with stays running back into the stone piers.
                    for i in range(3):
                        a=u-2.74+1.46*i
                        b=a+1.446
                        m.quad(f.at(a,.154,3.171),f.at(a,1.542,2.733),
                               f.at(b,1.542,2.733),f.at(b,.154,3.171),pewter)
                        f.box(a+.726,1.528,2.679,1.459,.125,.153,bronze)
                        if i==1:
                            f.box(a+.537,1.386,2.667,1.032,.226,.056,lantern)
                    for x in (u-1.609,u+1.554):
                        m.tube(f.at(x,.375,3.67),f.at(x,1.512,2.723),.036,zinc,5)
                    f.box(u-.938,.229,1.704,.129,.227,2.294,bronze)
                    f.box(u-.868,.338,1.709,.031,.071,2.288,pewter)
                    f.box(u+.761,.242,1.698,.119,.227,2.31,bronze)
                    f.box(u-.167,.138,2.412,1.491,.269,.513,oak)
                    f.box(u-.167,.281,2.424,1.417,.037,.359,plaster)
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
                    # The worktop is 93 cm above the finished floor.
                    f.box(u,-.76,z+.703,2.92,.64,.834,oak)
                    f.box(u,-.76,z+1.174,3.02,.73,.104,zinc)
                    if col==2:
                        glow=m.mat((.64,.52,.31),.72,emit=(.63,.36,.154))
                        f.panel(u,-2.405,z+1.948,3.12,1.96,glow)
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
                        # One articulated lamp reaches in from the dark end
                        # of the desk. Shelves recede behind the occupied seat.
                        m.tube(f.at(u-.979,-1.124,z+1.132),f.at(u-1.215,-1.178,z+1.592),.039,bronze,6)
                        m.tube(f.at(u-1.215,-1.178,z+1.592),f.at(u-.883,-1.166,z+1.942),.04,pewter,6)
                        lathe(f,u-.881,-1.162,z+1.827,((0,.031,.142,.137),
                              (.113,0,.064,.059),(.142,-.023,.047,.048)),shadow,8)
                        m.ball(f.at(u-.836,-1.162,z+1.821),(.105,.098,.037),cool,8,4)
                        f.box(u+.929,-.766,z+1.14,.119,.146,.708,slate)
                        m.ball(f.at(u+.903,-.771,z+1.25),(.112,.158,.287),slate,7,5)
                        m.ball(f.at(u+.573,-.915,z+1.725),(.134,.158,.122),shadow,9,4)
                        m.ball(f.at(u+.689,-.92,z+1.765),(.074,.094,.085),shadow,7,4)
                        for h in (1.466,2.137):
                            f.box(u+.862,-2.263,z+h,1.289,.31,.069,bronze)
                        for i in range(6):
                            h=.21+.121*cos(i*2.34)
                            f.box(u+.352+i*.153,-2.271,z+1.505+h*.5,
                                  .132,.224,h,slate if i%3 else curtain)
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
                        f.box(u+.491,-.908,z+.559,.819,.621,.539,oak)
                        pot(f,u+.511,-.872,z+.828,1.362)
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

    # Aluminium returns are almost black from the road. Narrow rolled edges
    # have a different normal on each side and catch the signs as the eye moves.
    for i,(f,u,extent,size,pitch,top) in enumerate(blades):
        for side in (-1,1):
            x=u+side*size*.325
            outer=x+side*size*.173
            m.quad(f.at(x,extent+.020,-6.6),f.at(outer,extent-.011,-6.6),
                   f.at(outer,extent-.011,top),f.at(x,extent+.020,top),bevel)
        if f.yaw<pi/2 or (f.yaw>pi/2 and i%2==1):
            x=u+pitch*(.33 if f.yaw<pi/2 else .5)
            f.box(x,.022,(top-6.6)/2,.043,.057,top+6.6,fin_back)
            f.box(x,.048,(top-6.6)/2,.016,.017,top+6.6,fin_cap)
        for j in (1,3,6):
            if (i+j)%4==0:
                f.box(u,extent+.013,j*FLOOR+.12,size*.87,.061,.192,zinc)

    # Fitted-out reception and waiting areas behind the first tower's fins.
    # The opening has a real sill, head, back and returns, with a clear view
    # through the edges of the vertical blades.
    mint=m.mat((.09,.22,.196),.23,emit=(.211,1.28,.88))
    wrap_sign=m.mat((.021,.116,.126),.36,emit=(1.87,2.25,2.15),kind=22)
    directory=m.mat((.009,.046,.043),.34,emit=(.69,1.61,1.72),kind=21)
    for f,w,depth,k,j in pockets:
        z=j*FLOOR
        f.box(0,-depth*.49,z+.122,w+.066,depth+.06,.246,cladding)
        f.box(0,-depth*.49,z+3.14,w+.057,depth+.06,.31,zinc)
        f.box(0,-depth*.52,z+2.95,w-.035,depth*.82,.081,
              linen if j==0 else opal if k%3==0 else curtain)
        if k in (7,11) or w>1:
            for side in (-1,1):
                if w<1 and ((k==7 and side>0) or (k==11 and side<0)):
                    continue
                f.box(side*(w/2-.036),-depth/2,z+1.63,.084,depth,3.23,slate)
        if w<1:
            if j==0:
                f.box(0,-.54,z+.77,w+.043,.52,1.14,oak)
                f.box(0,-.54,z+1.39,w+.045,.62,.13,chalk)
                if k in (7,9,10):
                    f.box(0,-.51,z+2.69,.027,.025,.56,recess)
                    f.box(0,-.51,z+2.34,.257,.243,.306,lantern)
                if k==8:
                    m.ball(f.at(.11,-.564,z+1.65),(.21,.151,.312),shadow,8,5)
                    m.ball(f.at(.045,-.52,z+2.022),(.128,.143,.158),shadow,8,5)
            elif j==2:
                f.box(0,-.56,z+.86,w+.047,.56,.97,slate)
                f.panel(0,-.27,z+1.33,w-.091,.067,service)
                if k==9:
                    # One recessed tenant board spans five curved sheets.
                    f.box(0,-.56,z+2.102,2.86,.106,1.16,fin_back)
                    f.panel(0,-.49,z+2.102,2.72,1.04,wrap_sign)
            else:
                f.panel(0,-.74,z+1.68,w-.08,2.28,grey if j==4 else oak)
                f.box(0,-.48,z+2.82,w*.88,.18,.094,cool if j==4 else mint)
                f.box(0,-.33,z+.99,w,.34,1.05,cladding)
            continue
        f.panel(0,-depth+.03,z+1.84,w-.3,2.23,
                grey if k==16 else plaster if k==17 else night)
        f.box(0,-.63,z+.74,w-.21,.46,.91,slate)
        f.box(0,-.63,z+1.24,w-.14,.59,.138,bronze)
        for a in (-.33,-.058,.30):
            u=w*a
            f.box(u,-.43,z+2.87,.81,.28,.089,
                  mint if k==16 else cool if k%2==0 else linen)
            if k==19 or (k==17 and a==.30):
                f.box(u,-.58,z+1.48,.27,.28,.37,bronze)
                for i in range(4):
                    h=.29+.22*cos(i*2.5+k)
                    f.box(u+sin(i*4.72)*.14,-.58,z+1.63+h/2,.114,.163,h,foliage)
        if k==16:
            f.box(-.9,-.527,z+1.95,2.68,.193,.89,fin_back)
            f.panel(-.9,-.42,z+1.95,2.54,.805,directory)
            f.box(1.04,-.72,z+1.78,.62,.16,.38,recess)
            f.panel(1.04,-.628,z+1.78,.55,.30,screen)

        if k==17:
            # A ribbed wall, low task light and visitor terminal behind
            # reception. Leave an unlit gap to the waiting area.
            for i in range(12):
                f.box(-2.19+.133*i,-.976,1.76,.053,.112,2.35,oak)
            f.box(-.424,-.56,1.486,.091,.128,.434,fin_back)
            f.box(-.424,-.56,1.765,.727,.125,.457,shadow)
            f.panel(-.424,-.49,1.761,.666,.396,screen)
            f.box(-1.69,-.44,1.981,.097,.082,1.323,bronze)
            f.box(-1.69,-.44,2.494,.506,.27,.296,curtain)
            f.box(-1.69,-.44,2.366,.449,.299,.144,tungsten)
            f.box(.576,-.85,2.32,1.114,.096,.259,fin_back)
            f.panel(.576,-.784,2.32,1.013,.152,opal)
            # A shoulder and a tilted head just visible past the terminal.
            m.ball(f.at(.19,-.839,1.627),(.234,.138,.292),shadow,9,5)
            m.ball(f.at(.105,-.797,2.014),(.123,.121,.151),bronze,8,4)
            m.ball(f.at(.144,-.818,2.096),(.132,.131,.118),shadow,8,4)
            m.tube(f.at(.368,-.808,1.754),f.at(.489,-.619,1.418),.074,shadow,6)

    # At road speed only a few of the late tenants stay in view long
    # enough to resolve people. Set them behind furniture, with the blinds
    # and the frame in front, so these layers move apart on approach.
    for f,w,k,z in suites:
        entry=k==20
        deep=1.74 if entry else 1.34
        finish=bronze if entry else fin_back
        wall=plaster if entry else service if k==17 else grey if k==18 else curtain
        f.box(0,-deep,z+1.65,w,.117,FLOOR,wall)
        f.box(0,-deep/2,z+.119,w,deep,.238,cladding)
        f.box(0,-deep/2,z+3.11,w,deep,.38,finish)
        for sign in (-1,1):
            f.box((w/2-.036)*sign,-deep/2,z+1.65,.082,deep,FLOOR,slate)
        for i in range(3):
            u=(i-1)*w/3
            f.box(u,-.74,z+2.91,w/3-.032,1.272,.062,wall)
            if i!=0 or entry:
                f.box(u,-.61,z+2.83,1.14,.213,.086,tungsten if entry else cool)
        if entry:
            # Sliding doors, stone reveals and a late-lit access panel.
            f.panel(.236,-1.652,1.568,2.692,2.603,night)
            f.box(.38,-1.512,2.39,1.186,.092,.25,mint)
            for a in (-1.83,-.579,.418,1.845):
                f.box(a,-.643,1.572,.073,.079,2.704,pewter)
                f.box(a,-.547,1.435,.091,.062,.811,nickel)
            f.box(0,-.63,1.325,w,.044,.135,linen)
            f.box(-1.943,-.496,1.438,.222,.171,.296,fin_back)
            f.panel(-1.944,-.382,1.476,.135,.081,mint)
            continue
        if k==17:
            # The corridor light is on its own circuit. A green exit sign
            # sits above the emergency door at its dark end.
            f.box(-1.16,-1.161,z+1.37,1.721,.141,2.44,slate)
            f.panel(-1.047,-1.083,z+1.618,.372,1.021,smoke)
            f.box(-1.19,-.558,z+2.736,.049,.048,.303,zinc)
            f.box(-1.19,-.558,z+2.48,.893,.22,.312,mint)
            f.panel(-1.16,-.439,z+2.48,.277,.189,cool)
            for i in range(8):
                x=-.21+i*.308
                level=2.563-.473*(i//4)
                f.box(x,-.944,z+level,.239,.457,.09,cool if i<4 else grey)
                f.panel(x,-.374,z+1.31,.247,1.972,opal if i<4 else grey)
                f.box(x-.144,-.362,z+1.31,.036,.051,2.144,slate)
            f.box(.885,-.292,z+1.233,2.571,.121,.091,pewter)
            continue
        # Half-height partition plus a frosted meeting room on one floor.
        f.box(0,-.657,z+.711,w,.762,.939,finish)
        f.box(0,-.657,z+1.169,w,.843,.066,pewter)
        for i in range(6):
            x=w*((i+.5)/6-.5)
            drop=((.24,.48,.47,1.83,1.95,1.72) if k==18
                  else (.36,.37,0.,0.,.79,1.52))[i]
            if drop:
                f.panel(x,-.061,z+2.804-drop/2,w/6-.071,drop,curtain if k==18 else grey)
                f.box(x,-.071,z+2.804-drop,w/6-.059,.071,.049,satin)
        for x in ((-1.714,-.517) if k==18 else (-1.394,.883,1.73)):
            f.box(x,-.756,z+1.406,.111,.122,.429,slate)
            f.box(x,-.755,z+1.638,.721,.102,.44,shadow)
            if x<0:
                f.panel(x,-.683,z+1.637,.667,.393,screen)
        # A seated employee leans over the worktop.
        x=-.983 if k==18 else .18
        m.ball(f.at(x,-.778,z+1.467),(.237,.159,.328),shadow,9,5)
        m.ball(f.at(x-.139,-.715,z+1.895),(.128,.117,.155),oak,8,4)
        m.ball(f.at(x-.118,-.716,z+1.969),(.141,.131,.123),shadow,8,4)
        elbow=f.at(x+.211,-.462,z+1.296)
        m.tube(f.at(x+.151,-.753,z+1.628),elbow,.081,slate,6)
        m.tube(elbow,f.at(x-.054,-.357,z+1.24),.067,slate,6)

    # Different schedules for the banquet floor and the upper guest rooms.
    # A few turned-down beds and lamps are visible between the dining floors.
    hotel_name=m.mat((.46,.364,.259),.41,emit=(.012,.036,.058),kind=25)
    for f,w,half,j,cut,n,k in garden:
        z=j*FLOOR
        if half:
            if j==cut-1:
                # A lantern-lit stair wraps the corner at the banquet lobby.
                f.panel(0,.036,z+1.64,w+.006,2.01,plaster if k%4 else oak)
                f.panel(0,.066,z+.83,w+.02,.39,bronze)
                if k%3==1:
                    f.box(0,.184,z+1.995,.28,.263,.69,bronze)
                    f.panel(0,.322,z+2.035,.229,.46,tungsten)
            elif j==n-1 and k%4==1:
                f.box(0,.171,z+1.32,.17,.136,1.62,zinc)
                f.box(0,.226,z+2.19,.196,.171,.22,lantern)
            elif j==0 and k%3==0:
                f.panel(0,.177,z+1.1,w*.78,.86,service)
            continue
        if j==cut-1:
            f.box(0,.25,z+1.12,w,.44,.61,bronze)
            f.box(0,.47,z+1.509,w,.13,.08,linen)
            if n==6 and f.yaw==pi/2:
                # A standing bar, with the two end bays lit separately.
                # The shelf in between falls into shadow.
                f.box(0,.251,z+2.61,w,.432,.264,oak)
                x=w*(.21 if k==10 else -.036)
                f.box(x,.337,z+2.448,w*.49,.241,.075,tungsten if k==10 else linen)
                f.panel(x,.069,z+1.982,w*.54,.869,linen if k==10 else plaster)
                for i in (0,1,3,6,7,8):
                    u=x+(i-4)*.183
                    h=(.321,.27,.22)[i%3]
                    f.box(u,.317,z+1.55+h*.5,.109,.124,h,foliage if i%2 else lacquer)
                    f.box(u,.317,z+1.58+h,.052,.052,.111,bronze)
                if k==11:
                    guest(f,w*.309,.308,z+.286,1,standing=True)
            else:
                for a in (-.38,-.12,.11,.36):
                    u=w*a
                    f.box(u,.519,z+1.73,.112,.117,.45,zinc)
                    f.box(u,.51,z+1.99,.24,.24,.264,lantern if a<0 else tungsten)
        if cut<=j<n-1 and (k*3+j)%5 in (1,2):
            # One lit reading corner behind the projecting window bay.
            u=.132*w*(-1 if j%2 else 1)
            f.panel(u,.094,z+1.565,1.74,2.456,plaster)
            f.box(u,.292,z+.76,1.76,.47,.76,oak)
            f.box(u+.25,.368,z+1.37,.078,.095,.5,bronze)
            f.box(u+.25,.368,z+1.69,.507,.368,.315,linen)
            f.box(u+.25,.368,z+1.512,.399,.318,.06,lantern)
            for i in range(4):
                f.box(u-.75+i*.124,.227,z+1.58,.112,.07+.022*(i%2),2.51,
                      curtain if i%2 else grey)
        if j==cut and f.yaw==pi/2 and n==6 and f.y<96:
            f.box(0,.751,z+2.21,w-.208,.237,1.372,cladding)
            f.panel(0,.879,z+2.21,w-.34,1.231,hotel_name)
            for a in (-.34,.34):
                f.box(w*a,.37,z+2.22,.128,.692,1.41,bronze)

    def fold(f,a,b,low,high,material):
        m.quad(f.at(*a,low),f.at(*b,low),f.at(*b,high),f.at(*a,high),material)

    spill=m.mat((.34,.38,.37),.48,emit=(.183,.238,.261))
    office=m.mat((.64,.65,.58),.28,emit=(1.97,2.28,2.41))

    for f,x0,z,pitch,k,j,bay in apertures:
        low=2.12 if j==2 else 2.43
        high=2.86
        f.panel(x0,0,z+low/2,pitch,low,mirror)
        f.panel(x0,0,z+(high+FLOOR)/2,pitch,FLOOR-high,mirror)
        warm=k in (16,21)
        f.box(x0,-.271,z+(low+high)/2,pitch,.043,high-low,
              linen if warm else spill)
        for h in (low,high):
            f.box(x0,-.121,z+h,pitch,.281,.075,fin_cap)
        f.box(x0-pitch/2,-.125,z+(low+high)/2,.055,.276,high-low,slate)
        if bay+1 not in transoms[k,j]:
            f.box(x0+pitch/2,-.125,z+(low+high)/2,.055,.276,high-low,slate)
        f.box(x0,-.15,z+high-.155,pitch*.82,.096,.097,
              tungsten if warm else office)

    # A folded nose presents two grazing angles to the overcast sky and
    # street. The reveal behind the second fin is a charcoal gasket. Project
    # it less on the long tangent so the wall still reflects across the bend.
    brushed=m.mat((.665,.611,.552),.182,.61,emit=(.053,.049,.041))
    # Reflected fill along the turned edge of a pressing. The lower floors
    # face the street lamps, the upper ones see only the overcast sky.
    silver=m.mat((.72,.703,.66),.085,.76,emit=(.113,.102,.084))
    sky_edge=m.mat((.61,.645,.674),.107,.78,emit=(.039,.047,.054))
    honey=m.mat((.66,.51,.33),.17,.65,emit=(.149,.096,.044))
    strip=m.mat((.86,.83,.75),.106,.47,emit=(.158,.184,.201))
    for i,(f,u,depth,size,pitch,top) in enumerate(blades):
        ridge=(u+size*.06,depth+(.051 if f.yaw==pi/2 else .038))
        fold(f,(u-size*.32,depth+.02),ridge,-4,top,nickel)
        fold(f,ridge,(u+size*.32,depth+.02),-4,top,pewter)
        front=f.yaw<pi/2
        if f.yaw==pi/2:
            # A narrow flush pressure plate halfway between the blades.
            # Near the corner it reads as a fine silver line, while further
            # down the tangent its return cannot hide the reflected skyline.
            x=u+pitch*.5
            fold(f,(x-.022,.002),(x-.014,.032),-4,top,fin_back)
            fold(f,(x-.014,.032),(x+.015,.038),-4,top,burnished)
            fold(f,(x+.015,.038),(x+.022,.002),-4,top,fin_back)
            # Roll-formed cover over the exposed pressure strip. Its
            # narrow shoulder catches signs between dark gasket lines.
            # Mounting clips split the reflection at each storey.
            lip=depth+.063+.010*sin(i*4.17)
            for level in range(9):
                z=level*FLOOR
                edge=(u+.012*sin(.53*i+level*.79),lip)
                base=(u-size*.62,depth-.004)
                tip=(u-size*.51,lip-.012)
                finish=anodised if i%5 in (0,3) else burnished
                # Light on the narrow return rises towards the shop
                # windows below, while the upper fins face the dark sky.
                shoulder=(u-size*.61,lip-.036)
                catch=sky_edge if level>5 or i%3==0 else silver
                if level==0 or (level==2 and f.y>0):
                    catch=honey if i%4 else brushed
                elif level in (3,4) and -16<f.y<-.8:
                    catch=strip if i%4 else silver
                web=brushed if level<5 or i%4==1 else fin_cap
                for a,b,mat in ((base,shoulder,web),(shoulder,tip,catch),
                                (tip,edge,catch if i%3 else finish),
                                (edge,(u+size*.48,lip-.014),nickel),
                                ((u+size*.48,lip-.014),(u+size*.55,depth+.017),pewter)):
                    fold(f,a,b,z+.014,z+FLOOR-.013,mat)
        elif front or i%2==0:
            x=u+pitch*(.667 if front else .5)
            lip=.076 if front else .039
            f.box(x,.013,(top-4)/2,.043,.041,top+4,rubber)
            fold(f,(x-.022,.03),(x-.015,lip),-4,top,fin_back)
            fold(f,(x-.015,lip),(x+.013,lip+.008),-4,top,sky_edge if front else pewter)
            fold(f,(x+.013,lip+.008),(x+.018,.032),-4,top,fin_cap)
        # Slender splice covers interrupt the long highlights. They are
        # staggered across neighbouring panels, as on a unitised facade.
        if i%3:
            for z in (3.38,13.28,23.18):
                f.panel(u,depth+.041,z+.087*(i%3),size*.673,.074,rubber)

    # The adjoining low block has a recessed roof terrace. Its cantilever
    # stops short of the services on the back half of the roof, opening a
    # narrow notch between the end of the tower and the hotel.
    terrace=Face(m,-11.54,20.36,pi/2)
    deck=5*FLOOR+.291
    terrace.box(0,-1.63,deck+2.96,8.93,5.87,.246,zinc)
    # Stagger the luminous slots in the soffit. The zinc deck remains
    # visible inside each joint as the roof passes above the driver.
    for v0,v1,mat in ((-4.47,-3.27,curtain),(-3.074,-1.79,plaster),
                      (-1.74,-.46,plaster),(-.249,1.212,curtain),
                      (-3.245,-3.107,tungsten),(-.418,-.284,tungsten)):
        lo,hi=(-4.406,4.406)
        if mat==tungsten:
            lo,hi=(-3.81,2.186) if v0<-1 else (-2.425,3.631)
        z=deck+(2.824 if mat==tungsten else 2.776)
        m.quad(terrace.at(lo,v0,z),terrace.at(hi,v0,z),
               terrace.at(hi,v1,z),terrace.at(lo,v1,z),mat)
    terrace.box(0,-4.37,deck+1.46,8.2,.23,2.92,slate)
    terrace.panel(0,-4.24,deck+1.31,7.73,2.39,reading)
    for i in (-4.04,-.45,4.04):
        terrace.box(i,.75,deck+1.43,.139,.162,2.91,satin)
        terrace.box(i,.31,deck+2.746,.271,.389,.096,tungsten)
    for n in range(8):
        x=(n-3.5)*1.067
        terrace.box(x,.98,deck+.48,1.02,.077,.966,smoke)
        terrace.box(x-.514,.99,deck+.53,.063,.09,1.06,pewter)
    terrace.box(0,.98,deck+1.036,8.62,.121,.082,satin)

    # The second tower turns an illuminated circulation gallery around
    # its north corner. Light behind the slats is deliberately local.
    for f,w,k,j in landings:
        z=j*FLOOR
        if w<1:
            f.box(0,.216,z+.892,w+.04,.228,1.03,cladding)
            f.box(0,.246,z+1.49,w+.09,.26,.11,nickel)
            if j==5:
                f.panel(0,.104,z+2.34,w-.02,1.11,linen if k==9 else curtain)
            continue
        f.box(0,.413,z+.07,w+.063,.896,.25,slate)
        f.box(0,.439,z+3.14,w+.061,.95,.283,zinc)
        f.box(0,.63,z+2.979,w-.07,.474,.062,plaster if j==2 else grey)
        f.box(0,.819,z+.71,w,.072,.987,smoke if j!=8 else cladding)
        f.box(0,.84,z+1.31,w+.012,.084,.079,nickel)
        for t in (-.43,-.12,.24,.48):
            f.box(w*t,.81,z+.71,.069,.093,1.18,pewter)
        if j==2 and k==12:
            # Two people at the lobby doors, backlit by the corridor.
            # The rail cuts across their waists as the car goes past.
            f.box(-.667,.204,z+1.712,2.147,.096,2.334,oak)
            f.box(-.803,.287,z+1.921,1.742,.083,1.937,linen)
            f.box(-.973,.367,z+1.887,.076,.087,2.061,pewter)
            f.box(-.736,.413,z+2.736,1.642,.185,.081,plaster)
            for x,s,h in ((-1.234,1,1.735),(-.423,-1,1.589)):
                lathe(f,x,.59,z+.201,((.728,0,.186,.154),
                      (h-.603,-s*.039,.16,.145),(h-.371,0,.222,.144),
                      (h-.274,s*.044,.071,.079)),shadow,8)
                m.ball(f.at(x+.046*s,.597,z+h+.054),(.121,.121,.148),bronze,8,5)
                m.ball(f.at(x+.034*s,.591,z+h+.111),(.123,.127,.119),shadow,8,5)
                m.tube(f.at(x+s*.133,.683,z+h-.224),
                       f.at(x+s*.262,.691,z+1.402),.073,slate,6)
            m.tube(f.at(-.976,.693,z+1.397),f.at(-.712,.701,z+1.55),.069,shadow,6)
        elif j==2 and k==13:
            f.box(-.573,.391,z+1.009,2.038,.489,.711,bronze)
            for n,h in enumerate((.721,.409,.892)):
                pot(f,-1.187+n*.612,.41,z+1.368,h)
        if (j+k)%3!=2:
            x=w*(.21 if k%2 else -.29)
            if j==2 and k in (11,13):
                pendant(f,x,.587,z+2.941,.423,.244,lantern)
            else:
                f.box(x,.58,z+2.846,1.29,.168,.105,lantern if j==2 else service)
        if j==5 and k in (10,11):
            f.box(0,.31,z+.996,w-.31,.45,.69,bronze)
            for i in range(9):
                h=.56+.28*sin(k+i*2.84)
                f.box(w*(i-4)*.099,.381,z+1.32+h*.5,.39,.27,h,foliage)
        elif j==2:
            for t in (-.37,.31):
                f.box(w*t,.413,z+1.62,.177,.43,2.96,bronze)
                f.box(w*t,.652,z+2.34,.142,.142,.421,linen)

    # The upper lounge faces a different way from the workroom. Its
    # timber screen turns across one end of the window, behind the slab.
    lounge_slat=m.mat((.192,.071,.039),.63,emit=(.052,.017,.006))
    for f,w,stories,depth in fitout:
        u=w/2-w/round(w/3.1)/2
        z=4*FLOOR
        for i in range(6):
            f.box(u-1.392+.19*i,-.369,z+1.628,.113,.23,2.816,lounge_slat)
        f.box(u+.621,-1.79,z+1.76,1.434,.077,1.996,plaster)
        pendant(f,u-.126,-.56,z+2.918,.587,.197,lantern)
        # Stacked Roman shade above the single reader. The workroom and
        # desk above keep their full view down the street.
        for i in range(3):
            f.box(u-.25,-.343+.049*i,FLOOR+2.751-i*.154,
                  2.458,.173,.19,plaster if i==1 else curtain)

    # The service gallery shelters the call centre. Its retractable
    # fabric blinds are anchored to the fascia and drop different lengths
    # outside the bronze mullions. Leave the two figures above in the clear.
    canvas=m.mat((.019,.056,.055),.73,emit=(.002,.007,.006))
    edge_tape=m.mat((.212,.218,.184),.62,emit=(.026,.025,.017))
    for f,w,k,j in landings:
        if j!=2 or k not in (11,12,13):
            continue
        z=FLOOR*j
        reach,drop={11:(.53,.55),12:(1.31,.846),13:(.254,.279)}[k]
        top,tip=.376,.376+reach
        for s in (-1,1):
            u=s*(w/2-.087)
            m.tube(f.at(u,top,z-.787),f.at(u,tip,z-drop),.046,nickel,6)
        # A shallow sag and a short folded hem catch light from the offices.
        h=w/2-.069
        for a,b in ((0.,.57),(.57,1.)):
            p=top+a*reach
            q=top+b*reach
            lo=z-a*drop-.198*a*(1-a)
            hi=z-b*drop-.198*b*(1-b)
            m.quad(f.at(-h,p,lo),f.at(h,p,lo),f.at(h,q,hi),f.at(-h,q,hi),canvas)
        f.box(0,tip,z-drop-.087,h*2,.061,.174,canvas)
        f.box(0,tip,z-drop-.166,h*2,.076,.039,edge_tape)
        if k==11:
            # One stacked blackout screen, with light escaping near the jamb.
            f.box(-.69,.391,z-1.428,2.89,.076,2.57,cladding)
            for i in range(9):
                f.box(-.785,.47,z-.331-.257*i,2.718,.115,.106,fin_back)
            f.box(.738,.461,z-1.501,.096,.22,2.518,bronze)
            f.panel(.888,.418,z-1.519,.174,2.31,linen)
        elif k==13:
            # Exterior return on the upper office. Three opening lights
            # make a single dark recess in the bank of fixed high panes.
            for i in range(3):
                x=w*(1.5-i)/7
                h=FLOOR*3+1.79
                f.panel(x,.103,h-.077,w/7-.042,1.663,recess)
                m.quad(f.at(x-w/14,.172,h+.741),f.at(x+w/14,.172,h+.741),
                       f.at(x+w/14,.65,h-.229),f.at(x-w/14,.65,h-.229),smoke)
                f.box(x,.65,h-.254,w/7,.092,.073,zinc)

    # Short split curtains under the kitchen soffit. The last pair is
    # gathered up by the host's station, with a bare return on the end bay.
    madder=m.mat((.174,.024,.019),.78,emit=(.052,.006,.002))
    for f,w,z,k,n,half in dining_rooms:
        if n!=6 or half or k not in (10,11):
            continue
        f.box(0,1.345,z+2.76,w-.14,.087,.065,oak)
        count=6 if k==10 else 3
        for i in range(count):
            x=(i+.5)*.616-w*.5+.148
            length=(.707,.758,.726,.704,.459,.419)[i]
            if k==11:
                length=.468+.11*i
            # The cloth turns back in a soft fold at the pole. Angle the
            # two hanging planes separately to catch the spilled light.
            for side in (-1,1):
                m.quad(f.at(x,1.31,z+2.764),f.at(x+.295*side,1.36,z+2.764),
                       f.at(x+.286*side,1.36,z+2.75-length+.028*side),
                       f.at(x,1.245+.057*cos(i*2),z+2.749-length),madder)
        if k==11:
            f.box(w*.291,1.33,z+2.29,w*.283,.098,.993,oak)
            for a in (-.093,0,.093):
                f.box(w*(.291+a),1.393,z+2.314,w*.077,.059,.742,linen)

    # The narrow shops beyond the overpass have different setbacks, roof
    # services and floor uses. The bookshop keeps its occupied rooms below
    # a partially screened sixth-floor terrace.
    for f,side,w,d,n,seed in neighbours:
        top=n*FLOOR
        if seed==8:
            z=top-FLOOR*2
            u=w/2-3.24
            f.box(u,.74,z+.135,6.69,1.72,.29,zinc)
            f.box(u,.698,z+3.17,6.86,1.65,.254,slate)
            f.box(u,.82,z+3.013,6.38,1.12,.073,curtain)
            f.box(u,1.54,z+.567,6.57,.12,.652,slate)
            f.box(u,1.55,z+1.219,6.58,.082,.088,nickel)
            for i in range(8):
                x=u+(i-3.5)*.914
                f.box(x,1.49,z+.712,.058,.078,1.13,pewter)
                if i<4:
                    f.box(x,1.06,z+.59,.836,.62,.532,bronze)
                    for j in range(3):
                        h=.98+.31*cos(i*2.46+j*.76)
                        f.box(x+.243*(j-1),1.01,z+.741+h*.5,.288,.473,h,foliage)
            for x in (u-3.18,u+.08,u+3.18):
                f.box(x,1.36,z+1.6,.138,.116,3.1,zinc)
            f.box(u+2.09,1.11,z+2.894,.84,.234,.115,linen)
            for i in range(9):
                x=u-3+.267*i
                f.box(x,.54,top-1.57,.127,.361,2.78,pewter)
            # Strap the drain and insulated refrigerant lines to the side
            # pier behind the condensers, clear of the front windows.
            for j,rad in enumerate((.066,.039,.044)):
                x=-d*.25+(j-1)*.169
                m.tube(side.at(x,.54,-1),side.at(x,.54,z-.35),rad,
                       zinc if j==0 else rubber,6)
                for i in range(1,5):
                    side.box(x,.421,FLOOR*i+.15,.184,.283,.073,zinc)
            for i in (1,3,5):
                h=FLOOR*i
                side.box(-d*.5+1.45,.707,h+.15,2.92,1.48,.23,cladding)
                side.box(-d*.5+1.38,.957,h-.015,.58,.26,.106,service)
            for i in range(9):
                f.box(4.01+.469*i,-.39,top+.69,.066,.059,1.14,pewter)
            f.box(5.899,-.39,top+1.254,3.91,.089,.083,fin_cap)
        else:
            # Distinct glazing groups across the rear silhouettes. The lift
            # stack and cooling enclosure rise independently above the parapet.
            h=(seed%4+1)*FLOOR
            f.box(w*.24,-d*.73,top+h/2,5.32,d*.32,h,slate)
            f.panel(w*.24,-d*.57+.04,top+h/2,4.89,h,stacks if seed==9 else night)
            f.box(w*.24,-d*.73,top+h,5.83,d*.35,.43,pewter)
            for i in range(4):
                f.box(w*.24,-d*.57+.19,top+h-.31-.193*i,5.3,.31,.083,fin_back)
            f.box(w*.33,-d*.63,top+h+1.24,.12,.145,2.21,zinc)
            f.box(w*.33,-d*.63,top+h+2.44,.212,.217,.261,beacon)
            for face,span in ((f,w),(side,d)):
                for j in (n-2,n//2,2):
                    z=j*FLOOR
                    shift=(.131 if (seed+j)%3 else -.16)*span
                    face.panel(shift,.373,z+1.63,span*.59,FLOOR,
                               (reading,operations,night,stacks)[(seed+j)%4])
                    face.box(shift,.456,z+.104,span*.62,.856,.391,
                             bronze if seed==11 else cladding)
                    face.box(shift,.42,z+3.112,span*.64,.781,.364,zinc)
                    for x in (-.269,0,.269):
                        face.box(shift+span*x,.513,z+1.66,.134,.35,3.07,pewter)
                if seed==11:
                    for t in (-.28,-.17,.17,.28):
                        face.box(t*span,.71,top*.52,.348,.611,top*.96,bronze)

    # Through the curved lobby glazing, the public counter reads as a
    # staffed reception rather than a lit strip running round the corner.
    graphite=m.mat((.063,.069,.071),.54,.12)
    hide=m.mat((.181,.076,.042),.41)
    complexion=m.mat((.24,.143,.085),.61)
    for k,f,w,half in frontage:
        if 7<=k<=11:
            # Slatted rear panel, letter trays and a recessed skirting.
            for x in (-.21,0,.21):
                f.box(x,-.854,1.896,.042,.058,1.853,oak)
            f.box(0,-.258,.837,w,.062,.126,bronze)
            f.box(0,-.233,1.331,w,.046,.069,pewter)
            if k==8:
                # The receptionist sits behind a writing pad and angled screen.
                for side in (-1,1):
                    elbow=f.at(.068+side*.205,-.463,1.475)
                    m.tube(f.at(.1+side*.161,-.57,1.833),elbow,.073,shadow,7)
                    m.tube(elbow,f.at(.019+side*.103,-.272,1.519),.062,shadow,7)
                m.ball(f.at(.035,-.523,2.103),(.13,.139,.099),graphite,8,5)
                f.box(.015,-.286,1.493,.449,.197,.045,curtain)
            if k==9:
                f.box(-.145,-.395,1.612,.066,.081,.288,zinc)
                f.box(-.145,-.393,1.823,.384,.054,.274,graphite)
                f.panel(-.145,-.363,1.814,.12,.031,satin)
                f.box(.204,-.416,1.55,.178,.134,.167,hide)
                for j in range(3):
                    f.box(.205+j*.036,-.403,1.679+.025*j,.023,.028,.214,zinc)
            if k==10:
                # A visitor and the handle of a small wheeled case, both
                # in the gap between the reception counter and the glazing.
                m.ball(f.at(-.073,-.117,1.524),(.224,.119,.348),graphite,8,5)
                m.ball(f.at(-.174,-.135,1.996),(.109,.097,.154),complexion,8,5)
                m.ball(f.at(-.155,-.128,2.052),(.13,.11,.151),shadow,8,5)
                m.tube(f.at(.115,-.129,1.75),f.at(.20,-.097,1.415),.072,graphite,6)
                m.tube(f.at(.20,-.097,1.415),f.at(-.077,-.225,1.481),.064,graphite,6)
                for a in (-.147,.032):
                    f.box(a,-.117,.874,.128,.172,.971,shadow)
                f.box(.212,-.085,.666,.267,.121,.547,hide)
                for a in (.129,.294):
                    f.box(a,-.099,1.114,.021,.028,.413,satin)
                f.box(.21,-.097,1.329,.198,.047,.056,shadow)
            if k==11:
                f.box(-.036,-.48,1.584,.263,.265,.266,bronze)
                for j in range(8):
                    h=.396+.216*sin(j*2.682)
                    m.tube(f.at(-.036,-.48,1.667),
                           f.at(-.03+.194*cos(j),-.468+.143*sin(j),1.714+h),
                           .043,foliage,5)
        # A few meeting suites have lowered solar shades. Deep shadowed
        # edges and the exposed bottom rail break up the reflected sky.
        if half and k<14:
            for j in (1,4,6):
                if (j==1 and k not in (7,8,11)) or (j==4 and k>=8) or (j==6 and k<10):
                    continue
                h=.57+.66*(1+cos(k*.94+j))
                z=(j+1)*FLOOR-.17
                f.panel(0,.012,z-h/2,w-.081,h,graphite if j!=6 else curtain)
                f.box(0,.034,z-h,w-.059,.065,.072,fin_cap)
                for n in range(1,int(h/.135)):
                    f.panel(0,.016,z-.133*n,w-.11,.031,fin_back)
        if k in (16,18,21):
            # Stops and suspension brackets of the maintenance track above
            # the entrance soffit, with a gap for drainage at each junction.
            f.box(0,.122,3.93,w-.083,.332,.124,fin_back)
            f.box(0,.298,3.967,w-.074,.067,.056,pewter)
            for x in (-.42,-.16,.16,.42):
                f.box(x*w,.209,3.87,.126,.316,.233,zinc)
                f.box(x*w,.377,3.87,.081,.027,.076,satin)

    # At the end of the bend the shop row used to stop abruptly at the
    # silhouette of the bookshop. An older narrow annex stands between the
    # road and the next office, sharing its service court at the back.
    x,s,w,d=-8.46,167.63,4.63,11.87
    top=FLOOR*6
    front=Face(m,x-w/2,s,0.)
    side=Face(m,x,s+d/2,pi/2)
    front.box(0,-d/2,(top-6)/2,w,d,top+6,slate)
    front.box(-w*.45,-d*.72,top*.39,1.51,3.1,top*.78,cladding)
    for face,width in ((front,w),(side,d)):
        face.panel(0,.044,top*.5,width,top,night)
        for j in range(7):
            z=FLOOR*j
            face.box(0,.126,z+.123,width+.245,.396,.664,biscuit)
            face.box(0,.317,z+.426,width+.261,.205,.094,pewter)
        for a in (-.477,.477):
            face.box(a*width,.209,top*.5,.241,.422,top+.83,biscuit)
    for j in (1,2,4,5):
        z=FLOOR*j
        front.panel(-.33,.117,z+1.721,3.53,2.657,reading if j in (1,5) else operations)
        front.box(.98,.26,z+1.65,.106,.333,3.12,pewter)
        if j==4:
            for i in range(11):
                front.box(-1.358,.19,z+2.82-i*.128,1.24,.116,.063,curtain)
        if j in (1,5):
            front.box(-.55,.643,z+.26,3.06,1.31,.21,zinc)
            front.box(-.55,1.22,z+.87,3.04,.097,.98,cladding)
            front.box(-.55,1.249,z+1.45,3.12,.093,.072,satin)
            for dx in (-1.41,-.44,.54,1.49):
                front.box(-.55+dx,1.195,z+.939,.074,.131,1.18,pewter)
    # Exposed metal escape from the upper floor. Its landings, shadowed
    # doors and the rail running against the sky are seen in three-quarter
    # profile, even though the front of the annex is very narrow.
    u=-d*.5+3.39
    side.box(u,.26,top*.5,6.34,.55,top,cladding)
    for a in (-2.94,2.94):
        side.box(u+a,1.125,top*.5,.124,.127,top+.24,zinc)
    for j in range(6):
        z=j*FLOOR
        sign=1 if j%2 else -1
        x0=u-2.59*sign
        side.box(x0,.604,z+1.25,1.04,.17,2.46,recess)
        side.box(x0,.698,z+1.327,.31,.048,.661,grey if j%3==1 else slate)
        side.box(x0,1.049,z+.104,1.12,1.06,.187,zinc)
        side.box(x0,1.498,z+.616,1.09,.093,.876,slate)
        side.box(x0,1.521,z+1.211,1.09,.077,.071,nickel)
        if j==5:
            break
        x1=u-2.08*sign
        x2=u+2.08*sign
        for k in range(18):
            t=(k+.5)/18
            side.box(x1+(x2-x1)*t,1.054,z+.184+FLOOR*t,.25,.821,.069,pewter)
        for dz,rad in ((.083,.094),(.706,.028),(1.19,.047)):
            m.tube(side.at(x1,1.461,z+dz),side.at(x2,1.461,z+dz+FLOOR),rad,zinc,5)
        for t in (0,.333,.667,1.):
            side.box(x1+(x2-x1)*t,1.46,z+FLOOR*t+.649,.061,.057,1.095,zinc)
    side.box(u,.85,top+.118,6.68,1.71,.222,pewter)
    # The set-back rooftop cabin, perforated service screen and cable runs
    # interrupt the skyline at different depths instead of forming a flat cap.
    front.box(-.47,-7.8,top+1.88,3.36,5.14,3.79,cladding)
    front.box(-.47,-7.8,top+3.83,3.71,5.56,.235,zinc)
    front.panel(-.75,-5.198,top+1.97,2.21,1.69,night)
    for i in range(6):
        front.box(0,-.81,top+.563+.166*i,w-.27,.131,.07,pewter)
    for i in range(6):
        front.box((i-2.5)*.815,-.79,top+.909,.062,.12,1.24,zinc)
    for a,h in ((-.93,2.11),(.38,4.21)):
        front.box(a,-6.38,top+3.94+h*.5,.117,.109,h,pewter)
        for j in (0,1):
            front.box(a,-6.38,top+3.48+h-.482*j,1.14,.069,.086,zinc)
    for i in range(2):
        z=top+4.21+i*.249
        path=[front.at(-.882+1.19*t,-6.38,z-.47*sin(pi*t)) for t in (0,.25,.5,.75,1)]
        for a,b in zip(path,path[1:]):
            m.tube(a,b,.029,rubber,4)
