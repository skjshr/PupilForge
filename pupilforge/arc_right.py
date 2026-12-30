"""Street-facing side of the left-hand bend, in centreline coordinates."""
from math import pi, sin, cos, hypot, atan2
from random import Random

from .city import BAY, FLOOR, INK, Face


# Billboard centres (x, station, elevation), yaw, screen width and aspect.
# The bright square and the watch are staggered along two different streets.
SCREENS = (
    (34, 25.7, 21.4, 18.75, -.347, 14.2, 1.42),
    (35, 20.6, 43.0, 22.12, -.196, 11.6, 1.),
    (36, 25.6, 103., 21.18, -.304, 16., 2.),
    (37, 19.4, 129., 20.6, -.219, 13., 1.30),
)


def path(t):
    """Unwrapped footpath position and velocity in centreline coordinates."""
    yaw=-.196
    u,d=-2.29+.86*t,3.589
    return (20.6+cos(yaw)*u+sin(yaw)*d,43.+sin(yaw)*u-cos(yaw)*d,
            .617,.86*cos(yaw),.86*sin(yaw))


def couple(m, phase):
    """Four matching poses, 0.30 s apart. Walk along +Y with +X kerbside."""
    ink=m.mat((.027,.038,.055),.41)
    storm=m.mat((.089,.168,.16),.39)
    trousers=m.mat((.035,.032,.039),.65)
    boots=m.mat((.028,.021,.018),.32)
    skin=m.mat((.337,.177,.116),.55)
    hair=m.mat((.024,.017,.016),.38)
    bag=m.mat((.206,.113,.053),.48)
    scarf=m.mat((.364,.203,.128),.68)
    metal=m.mat((.204,.192,.184),.29,.71)
    fabric=m.mat((.039,.064,.098),.28,.12)
    edge=m.mat((.125,.137,.148),.27,.3)

    # Loft corresponding sections without rotating the seam as joints flex.
    # The last field shears a cross section to turn hips and shoulders.
    def body(rows,mat,n=8,*,pitch=0.):
        prev=None
        for x,y,z,w,r,twist in rows:
            row=[(x+w*cos(i*2*pi/n),y+r*sin(i*2*pi/n)+twist*cos(i*2*pi/n),
                  z-pitch*r*sin(i*2*pi/n))
                 for i in range(n)]
            if prev:
                for i in range(n):
                    m.quad(prev[i-1],prev[i],row[i],row[i-1],mat)
            prev=row

    def arm(start,end,r0,r1,mat):
        # Keep the same transverse meridian even as a forearm goes from
        # vertical to nearly horizontal. Caps sit inside cuffs and elbows.
        y,z=end[1]-start[1],end[2]-start[2]
        length=hypot(y,z)
        def ring(center,r):
            x0,y0,z0=center
            return [(x0+r*cos(i*pi/4),y0+r*sin(i*pi/4)*z/length,
                     z0-r*sin(i*pi/4)*y/length) for i in range(8)]
        a,b=ring(start,r0),ring(end,r1)
        for i in range(8):
            m.quad(a[i-1],a[i],b[i],b[i-1],mat)

    def joint(center,w,r,h,mat):
        # A short loft avoids the coincident pole triangles of a UV sphere.
        x,y,z=center
        body(((x,y,z+h*t,w*b,r*b,0) for t,b in
              ((-.98,.15),(-.67,.78),(0,1),(.67,.78),(.98,.15))),mat)

    for holder in (True,False):
        # The companion is one quarter cycle behind. Each supporting shoe
        # travels exactly -.258 m per pose, cancelling forward translation.
        k=(phase if holder else phase-1)%4
        lead=(1,0,-1,0)[k]
        support=(0,1,0,-1)[k]
        x,y,h,coat=(.266,.18,1.735,ink) if holder else (-.266,-.20,1.592,storm)
        rise=abs(support)*(.029 if holder else .024)
        hip=x+.034*support
        shoulder=hip+(-.042 if holder else .031)
        twist=.029*lead-.007*support
        for side in (-1,1):
            moving=side*support<0
            foot_x=x+.096*side
            foot_y=y+.258*side*lead
            lift=(.069 if holder else .058) if moving else 0.
            knee_x=.5*(foot_x+hip+.092*side)
            knee_y=y+.119*side*lead+(.16 if moving else .04)
            knee_z=.256*h+.5*(lift+rise)
            body(((foot_x,foot_y,.064+lift,.059,.062,0),
                  (foot_x,foot_y,.102+lift,.07,.079,0),
                  (knee_x,.5*(foot_y+knee_y),.5*(knee_z+lift)+.068,.073,.075,0),
                  (knee_x,knee_y,knee_z,.071,.076,0),
                  (knee_x,knee_y+.014,knee_z+.055,.08,.084,0),
                  (hip+.092*side,y+twist*side,.498*h+rise,.097,.107,0)),trousers)
            # A compact heel, long vamp and almost flat rubber sole.
            body(((foot_x,foot_y+.048,lift,.059,.137,0),
                  (foot_x,foot_y+.048,lift+.018,.064,.141,0),
                  (foot_x,foot_y+.051,lift+.056,.065,.136,0),
                  (foot_x,foot_y+.004,lift+.096,.061,.073,0)),boots,
                 pitch=.21 if moving else 0.)

        hem=.419 if holder else .364
        body(((hip,y+.038,hem*h+rise,.227,.206,2*twist),
              (hip,y+.036,(hem+.019)*h+rise,.225,.204,2*twist),
              (hip,y,.53*h+rise,.195,.142,twist),
              (hip,y+.017,.64*h+rise,.173,.122,0),
              (shoulder,y+.043,.762*h+rise,.218,.132,-twist),
              (shoulder,y+.054,.817*h+rise,.203,.114,-twist),
              (shoulder,y+.064,.851*h+rise,.08,.087,0)),coat,10)
        # Lean in towards the dry centre of the canopy. A turned collar and
        # hair leave a narrow lit cheek visible against the shop window.
        hx=shoulder+(-.012 if holder else .022)
        hy=y+.089+.009*support
        hz=.915*h+rise-.009*lead
        body(((shoulder,y+.061,hz-.17,.126,.123,0),
              (hx,hy-.016,hz-.108,.112,.109,0),
              (hx,hy,hz-.082,.076,.071,0)),coat if holder else scarf)
        body(((hx,hy+.031,hz-.117,.057,.066,0),(hx,hy,hz-.067,.089,.108,0),
              (hx,hy,hz+.031,.096,.108,0),(hx,hy,hz+.087,.059,.076,0)),skin)
        body(((hx,hy-.049,hz-(.065 if holder else .155),.094,.057,0),
              (hx,hy-.036,hz,.106,.096,0),(hx,hy-.005,hz+.057,.108,.114,0),
              (hx,hy,hz+.113,.08,.081,0),(hx,hy,hz+.134,.004,.004,0)),hair,10)
        for side in (-1,1):
            swing=side*(lead+.14*support)
            start=(shoulder+.168*side,y+.051-side*twist,.789*h+rise)
            if holder and side<0:
                elbow=(.024,y-.041,.599*h+rise)
                grip=(.029+.016*support,y+.078+.012*lead,.721*h+rise)
                wrist=grip
            else:
                elbow=(shoulder+.234*side,y+.018-.083*swing,.637*h+rise)
                wrist=(hip+.252*side,y+.128-.143*swing,.504*h+rise+.033*abs(swing))
            arm(start,elbow,.089,.071,coat)
            arm(elbow,wrist,.076,.055,coat)
            joint(elbow,.072,.076,.074,coat)
            joint(wrist,.047,.058,.071,skin)
            if not holder and side<0:
                bx,by,bz=wrist
                by+=.053*support
                for sign in (-1,1):
                    arm(wrist,(bx,by+.091*sign,bz-.143),.011,.011,bag)
                m.box((bx,by,bz-.245),(.116,.302,.219),bag)
                m.box((bx+.062,by,bz-.201),(.016,.291,.098),boots)

    # The carrier's left hand fixes the shaft. The canopy lags the rolling
    # shoulder slightly and rises on each passing step.
    x,y,z=grip
    cx=x+(.008,.022,-.009,-.019)[phase]
    cy=y-.232+(-.022,.009,.026,-.012)[phase]
    cz=z+.799
    tilt=.084+.021*(1,0,-1,0)[phase]
    def pole(f):
        return x+(cx-x)*f,y+(cy-y)*f,z+(cz-z)*f
    m.tube(pole(-.19),pole(1.075),.012,metal,7)
    m.tube(pole(-.21),pole(-.04),.022,boots,7)
    def canopy(i,r,drop):
        a=2*pi*i/32
        u,v=r*cos(a),r*sin(a)
        return cx+u,cy+v,cz-drop-.062*u+tilt*v
    for i in range(32):
        a,b=canopy(i,.42,.102),canopy(i+1,.42,.102)
        c=canopy(i,.736,.313-.041*sin(pi*(i%4)/4))
        d=canopy(i+1,.736,.313-.041*sin(pi*((i+1)%4)/4))
        m.tri((cx,cy,cz),a,b,fabric)
        m.quad(a,c,d,b,fabric if (i//4)%3 else ink)
        if i%4==0:
            m.tube(a,c,.006,metal,4)
        m.tube(c,d,.007,edge,4)


def build(m):
    rng=Random(822921)
    black=m.mat((.016,.019,.022),.52,.13)
    steel=m.mat((.186,.21,.227),.35,.59)
    rim=m.mat((.42,.421,.384),.33,.66)
    copper=m.mat((.35,.183,.087),.37,.61)
    dark=m.mat((.04,.052,.061),.38,.29,kind=16)
    porcelain=m.mat((.441,.421,.374),.52,.18,kind=16)
    bronze=m.mat((.291,.202,.111),.39,.47,kind=16)
    stone=m.mat((.303,.314,.301),.68,kind=15)
    fired=m.mat((.196,.128,.081),.57,.14,kind=15)
    glass=m.mat((.024,.039,.046),.113,.25,kind=18)
    panes=[m.mat((.033,.044,.052),.21,.167,c,10+i) for i,c in enumerate(
        ((.327,.386,.415),(.512,.376,.192),(.461,.486,.425),(.246,.225,.194)))]
    cream=m.mat((.39,.285,.169),.52,emit=(.169,.102,.041))
    lamp=m.mat((.52,.441,.286),emit=(2.692,1.389,.485))
    mint=m.mat((.087,.217,.167),emit=(.197,1.272,.665))
    white=m.mat((.597,.585,.557),emit=(1.479,1.611,1.605))
    strip=m.mat((.307,.235,.129),emit=(.798,.44,.147))
    ruby=m.mat((.286,.012,.002),emit=(8.077,.083,.014))
    signs={k:m.mat(bg,emit=fg,kind=k) for k,(bg,fg) in INK.items()}

    def offset(face,u,out,yaw):
        x,y,_=face.at(u,out,0)
        return Face(m,x,y,face.yaw+yaw)

    def display(f,w,h,z,kind,u=0.,out=.53,roof_at=None):
        f.box(u,out-.232,z,w+.24,.434,h+.29,dark)
        f.panel(u,out,z,w,h,signs[kind])
        f.box(u,out-.044,z+h*.5+.104,w+.38,.57,.091,steel)
        f.box(u,out-.014,z-h*.5-.116,w+.32,.46,.107,rim)
        if roof_at is not None:
            # Smaller skyline signs have their own rear props and concrete shoes.
            for x in (u-w*.38,u,u+w*.38):
                f.box(x,-.408,roof_at+.116,.418,1.403,.243,stone)
                f.box(x,-.016,(z+roof_at)*.5,.171,.304,z-roof_at,steel)
                m.tube(f.at(x,.112,z+h*.22),f.at(x,-1.026,roof_at+.139),.068,steel,4)
        if kind<34:
            return
        # Grating walk, service rail and floodlight housings sit below the image.
        base=z-h*.5
        f.box(0,.687,base-.47,w+.31,.97,.096,steel)
        f.box(0,1.091,base-.224,w+.29,.036,.046,rim)
        for j in range(8):
            x=(j-3.5)*w/7.26
            f.box(x,1.083,base-.287,.04,.047,.491,steel)
            f.box(x,.07,base-.684,.237,1.45,.378,black)
            f.box(x,.996,base-.305,.62,.295,.195,black)
            f.box(x,1.147,base-.342,.426,.042,.084,white)
        for j in (-1,1):
            for p in range(3):
                f.box(j*(w/2+.136),.02,z+(p-1)*h*.42,.18,.4,.378,steel)
        for j in range(5):
            x=(j-2)*w*.222
            f.box(x,-.251,z-.421,.21,.402,h+.888,steel)
            m.tube(f.at(x,-.383,z+h*.312),f.at(x,-3.687,base-.892),.087,steel,5)
        f.box(0,-.31,z+.377,w+.02,.208,.29,steel)

    def roof(f,w,d,z,tall):
        f.box(0,-d*.5,z,w+.176,d+.299,.249,stone)
        f.box(0,-.073,z+.284,w+.06,.165,.445,steel)
        u=w*rng.uniform(-.221,.223)
        h=rng.uniform(2.08,4.76)
        f.box(u,-d*.635,z+h*.5,w*.374,d*.371,h,stone)
        f.box(u,-d*.635,z+h,w*.374+.3,d*.371+.24,.261,steel)
        if tall:
            pole=rng.uniform(4.038,8.076)
            f.box(u,-d*.62,z+h+pole*.5,.14,.14,pole,steel)
            f.box(u,-d*.62,z+h+pole,.207,.207,.298,ruby)
            for i in (-1,1):
                f.box(i*w*.469,-.276,z+.447,.19,.182,.505,black)
                f.box(i*w*.469,-.276,z+.816,.231,.227,.238,ruby)
        if z<32:
            for j in range(3):
                f.box(u,-d*.442,z+h-.566-.238*j,w*.296,.186,.149,black)
                f.box(-w*.394,-d*(.33+j*.156),z+.714,1.862,1.621,1.181,steel)
                f.box(-w*.394,-d*(.33+j*.156),z+1.33,1.768,1.511,.144,black)

    def restaurant(f,w,z):
        # Lit double-depth dining bay. The back wall is also divided into rooms.
        f.box(0,.375,z+1.61,w,.72,3.21,black)
        f.panel(0,.76,z+1.61,w,3.21,panes[1])
        for height,mat in ((0,bronze),(3.21,dark),(2.994,cream)):
            f.box(0,1.181,z+height,w+.18,2.499,.192,mat)
        f.box(0,2.286,z+.478,w,.106,.811,glass)
        f.box(0,2.336,z+.896,w,.107,.079,copper)
        corner=w>17.
        n=round(w/2.91)
        fit=Random(round(f.x+97*f.y))
        lanterns=fit.choice((0,1,2))
        for i in range(n):
            u=w*((i+.5)/n-.5)
            if not corner or i in (0,2,5):
                f.box(u-w/(2*n),2.311,z+1.619,.106,.201,3.269,bronze)
            u+=fit.uniform(-.263,.263)
            d=fit.uniform(1.29,1.937)
            f.box(u,d,z+1.026,fit.uniform(.82,1.418),.76,.119,fired)
            f.box(u,d,z+.462,.122,.133,1.,steel)
            if corner and i<2:
                # Cove lighting by the open kitchen, leaving the corridor dim.
                f.box(u,1.658,z+2.768,2.861,.471,.218,steel)
                f.box(u,1.843,z+2.641,2.557,.081,.054,strip)
            elif corner and i in (3,4):
                for p in (-.367,.248):
                    f.box(u+p,d,z+2.649,.026,.021,.719,bronze)
                    m.ball(f.at(u+p,d,z+2.225),(.171,.171,.261),lamp,8,5)
            elif lanterns==0:
                f.box(u,d,z+2.871,1.651,.21,.057,strip)
            elif fit.random()<.77:
                f.box(u,d,z+2.571,.027,.027,.839,black)
                if lanterns==1:
                    f.box(u,d,z+2.073,.398,.381,.262,strip)
                    f.box(u,d,z+1.908,.296,.289,.068,lamp)
                else:
                    m.ball(f.at(u,d,z+2.043),(.152,.152,.204),lamp,8,4)
            for direction in (-1,1):
                if rng.random()<.33:
                    continue
                x=u+direction*fit.uniform(.643,.876)
                f.box(x,d,z+1.104,.377,.363,.489,rng.choice((dark,steel,black)))
                m.ball(f.at(x-direction*.096,d,z+fit.uniform(1.377,1.486)),(.112,.099,.153),black,6,4)
        f.box(w/2,2.31,z+1.619,.106,.201,3.269,bronze)

    def gallery(f, span, level, style):
        # Each tenant has its own frontage, fit-out and lighting circuit.
        # Vary the recess rather than repeating a single plane of furniture.
        decor=Random(round(37*f.x+117*f.y))
        office=style==2 and f.y<15
        emits=((.073,.119,.139),(.188,.108,.043),(.11,.138,.125),(.183,.066,.026))
        area=m.mat((.32,.37,.39),.49,emit=emits[style])
        fabric=m.mat((.28,.28,.24),.83,emit=tuple(a*.45 for a in emits[style]))
        sage=m.mat((.023,.048,.017),.71)
        bays=((.13,.37,.57,.84,1.),(.23,.48,.62,1.),(.14,.31,.47,.61,.82,1.),
              (.29,.47,.74,1.))[style]
        low=level+.06
        front=(1.71,2.33,2.02,1.55)[style]
        finish=(dark,bronze,steel,fired)[style]
        f.box(0,.46,low+1.51,span,.21,3.08,area)
        for dz in (.085,3.016):
            f.box(0,front*.5,low+dz,span+.16,front+.23,.195,finish)
        f.box(0,front,low+2.942,span+.24,.206,(.23,.408,.14,.53)[style],finish)
        if style==0:
            f.box(0,front+.091,low+2.792,span,.054,.038,white)
        f.box(0,front,low+.36,span,.086,.61,glass)
        f.box(0,front+.047,low+.682,span,.078,.061,rim)
        def guest(x,y,h):
            coat=decor.choice((steel,black,bronze))
            m.ball(f.at(x,y,low+h-.388),(.228,.164,.333),coat,7,4)
            m.ball(f.at(x+.067,y,low+h),(.103,.098,.141),black,7,4)
        for i,(a,b) in enumerate(zip((0.,*bays),bays)):
            w=span*(b-a)
            u=span*((a+b)*.5-.5)
            d=decor.uniform(.938,front-.33)
            f.box(u-.5*w,front,low+1.5,.072,.184,3.,finish)
            if decor.random()<.7:
                f.box(u,1.133,low+2.891,w*(.31 if style==0 else .72),.263,.06,
                      lamp if style%2 else white)
            blinds=((.37,0,0,.17,1.9),(0,.6,1.22,0),(.42,.84,0,1.48,.18,0),
                    (0,1.81,0,.37))[style][i]
            if blinds:
                for j in range(round(blinds/.099)):
                    f.box(u,front-.102,low+2.741-j*.099,w-.07,.091,.086,fabric)
                f.box(u,front-.096,low+2.804-blinds,w-.062,.086,.035,rim)
            if style==0:
                # Blue showroom, taller light boxes and a pair of mannequins.
                if i in (0,4):
                    f.box(u,.784,low+1.521,w-.121,.349,2.876,dark)
                elif i==1:
                    # Display forms are supported by a plinth and narrow stem.
                    # Line the recess in dark wood so the silhouettes are not
                    # pasted onto a single uniformly lit sheet.
                    f.box(u,.688,low+1.526,w-.141,.14,2.743,bronze)
                    f.panel(u,.766,low+1.491,w-.362,2.566,panes[1])
                    for j in range(2):
                        x=u+(.569 if j else -.414)
                        h=1.936 if j else 1.692
                        f.box(x,d,low+.577,.677,.498,.786,porcelain)
                        f.box(x,d,low+1.115,.072,.066,.534,steel)
                        guest(x,d,h)
                        f.box(x,d,low+h-.211,.476,.17,.143,steel if j else dark)
                        f.box(x,d,low+2.698,.185,.148,.076,lamp)
                elif i==2:
                    f.box(u,.691,low+1.571,w*.872,.129,2.479,black)
                    f.box(u,.77,low+1.579,w*.78,.076,2.33,glass)
                    for j in range(3):
                        f.box(u,1.039,low+.831+j*.563,w*.726,.441,.061,steel)
                        f.box(u,1.223,low+.888+j*.563,w*.68,.071,.038,strip)
                else:
                    for j in range(3):
                        h=1.412-.297*j
                        f.box(u+(j-1)*.721,d,low+h/2,.591,.56,h,steel)
                        f.box(u+(j-1)*.721,d,low+h+.143,.212,.167,.281,copper)
            elif style==1:
                # Hotel lobby. Low sofas, tall wood screen and wall sconces.
                if i==2:
                    for j in range(9):
                        f.box(u+w*(j-4)/10,1.055,low+1.415,.071,.264,2.75,bronze)
                else:
                    f.box(u,d,low+.792,w*.874,.672,.532,fired)
                    f.box(u-w*.36,.767,low+1.97,.219,.153,.461,strip)
                    if i==1:
                        guest(u+.28,d,1.453)
                    if i==3:
                        f.box(u,1.63,low+1.128,1.391,.721,.079,steel)
                        guest(u-.92,1.613,1.749)
            elif style==2:
                # Desks grouped in pairs. Leave circulation around the stair door.
                if i==4:
                    f.box(u,.672,low+1.201,1.369,.168,2.338,steel)
                    f.box(u,.777,low+1.528,1.117,.123,1.38,glass)
                    if office:
                        f.box(u,.815,low+2.462,.492,.103,.19,mint)
                elif i!=3:
                    f.box(u,d,low+.987,w*.885,.714,.093,stone)
                    for j in range(1+int(w>2.55)):
                        x=u-.338+j*1.103
                        f.box(x,d,low+1.179,.093,.09,.398,steel)
                        f.box(x,d,low+1.437,.667,.094,.409,black)
                    if i==(1 if office else 2):
                        guest(u+.22,d+.26,1.532)
            else:
                # Backlit bottle shelves confined to the bar. Leave one dark bay.
                if i==0:
                    for j in range(4):
                        z=low+.73+j*.438
                        f.box(u,.891,z,w*.85,.51,.067,bronze)
                        for k in range(9):
                            x=u+w*(k-4)*.09+decor.uniform(-.057,.057)
                            h=decor.uniform(.17,.315)
                            if decor.random()<(.46 if j==1 else .22):
                                continue
                            f.box(x,.933,z+h*.5,.124,.16,h,decor.choice((sage,fired,black)))
                            f.box(x,.933,z+h,.051,.056,.112,black)
                            if k%3:
                                f.box(x,1.018,z+h*.55,.104,.019,h*.42,
                                      decor.choice((porcelain,cream)))
                elif i>=2:
                    f.box(u,d,low+1.096,w,.63,.107,fired)
                    if i==2:
                        guest(u-.55,d,1.653)
                        guest(u+.34,d,1.492)
                    f.box(u+.2,d,low+2.568,.024,.024,.674,steel)
                    m.ball(f.at(u+.2,d,low+2.208),(.169,.169,.182),lamp,8,4)
        f.box(span*.5,front,low+1.5,.078,.182,3.,finish)

    def building(x,y,w,d,top,yaw,style,finish,near=True):
        f=Face(m,x,y,yaw)
        side=offset(f,-w/2,-d/2,-pi/2)
        floors=round((top+6.73)/FLOOR)
        height=FLOOR*floors
        mid=top-height*.5
        f.box(0,-d*.5,mid,w,d,height,finish)
        for k,face,width in ((0,f,w),(1,side,d)):
            face.panel(0,.082,mid,width,height,panes[style])
            if not near:
                face.box(0,.116,top-.648,width+.167,.189,.773,finish)
                continue
            # Recessed windows between projecting vertical fins and floor slabs.
            count=round(width/BAY)
            step=(1,2,3,4)[style]
            for j in sorted(set(range(0,count+1,step))|{count}):
                face.box(width*(j/count-.5),.177,mid,(.104,.175,.328,.371)[style],
                         .395,height+.081,finish)
            for j in range(floors):
                z=top-j*FLOOR
                if style==0 and j%4:
                    continue
                face.box(0,.202,z-.081,width+.237,.467,(.24,.597,1.04,.764)[style],finish)
                face.box(0,.443,z-.159,width+.286,.151,.079,steel)
                if style in (1,3) and j%3==0:
                    # At the bend only the banquet and lobby floors have
                    # illuminated fascia. Office spandrels stay dark.
                    lit=style==1 and (y!=196 or j in (3,15)) and (y!=103. or j==0)
                    face.box(0,.42,z-.417,width-.092,.18,.072,strip if lit else rim)
                if j%7==6 and z>2.:
                    for l in range(4):
                        face.box(0,.483,z+l*.172,width+.287,.225,.073,black)
            face.box(0,.379,top-.183,width+.288,.42,.106,rim)
            if style in (0,2):
                face.box(-width*.418,.442,mid,1.382,.156,height,glass)
            if style==1 and k:
                for l in range(3):
                    u=width*.5-.762-l*.152
                    face.box(u,.541,mid,.079,.297,height,bronze)
        roof(f,w,d,top,top>35 or (not near and rng.random()<.3))
        return f,side

    def blade(f,w,z,h,k):
        tab=offset(f,-w*.5-1.442,-1.173,0)
        for dz in (-.32,.31):
            tab.box(.619,-.033,z+h*dz,1.827,.209,.167,steel)
        display(tab,1.782,h,z,k)

    def atrium(f,w,top):
        # Curved stair pavilion with fritted glass and ring beams. The
        # straight segments are tangent to the same cylinder at each floor.
        radius=2.53
        span=2*radius*sin(pi/32)/cos(pi/32)
        for i in range(8):
            angle=(i-7.5)*pi/16
            bay=offset(f,-w/2+radius*sin(angle),radius*cos(angle),angle)
            # Recess the inner skin to leave room for the spiral flights.
            # Radial sills span the annular gap under each landing.
            back=span*(radius-.716)/radius
            bay.box(0,-1.469,top-8.35,back,1.494,16.7,black)
            bay.panel(0,-.716,top-8.35,back,16.7,panes[1])
            if i in (0,7):
                side=-.5 if i==0 else .5
                m.quad(bay.at(side*back,-.716,top-16.7),bay.at(side*span,0,top-16.7),
                       bay.at(side*span,0,top),bay.at(side*back,-.716,top),steel)
            bay.box(span/2,.076,top-8.35,.041,.13,16.7,steel)
            for floor in range(5):
                z=top-.23-floor*FLOOR
                bay.box(0,.033,z,span+.08,.33,.452,dark)
                m.quad(bay.at(-span/2,0,z),bay.at(span/2,0,z),
                       bay.at(back/2,-.716,z),bay.at(-back/2,-.716,z),black)
                bay.box(0,.187,z+.128,span+.071,.135,.072,rim)
                bay.box(0,.157,z-.207,span+.067,.125,.054,strip)
                bay.box(0,.087,z-2.64,span+.04,.099,.634,glass)

    def storefront(f,w,z,delivery=False):
        # A mix of lit display cases and closed roller shutters, with a
        # cantilevered canopy capping the retail level along the street.
        f.box(0,.833,z+1.731,w+.177,1.849,.283,dark)
        f.box(0,1.643,z+1.562,w,.07,.038,strip)
        decor=Random(round(f.y*93))
        for j in range(4):
            x=w*((j+.5)*.25-.5)
            width=w*.25-.215
            f.box(x,.262,z,width,.581,3.127,black)
            if rng.random()<.32:
                for row in range(19):
                    f.box(x,.609,z+(row-9)*.161,width,.093,.142,steel)
            else:
                f.panel(x,.585,z,width,3.087,panes[1])
                if not delivery:
                    f.box(x,1.112,z-.857,width,.872,.458,bronze)
                    f.box(x,1.112,z-.616,width,.873,.052,cream)
                for p in (-.32,0,.32):
                    u=x+width*p
                    f.box(u,1.061,z+1.401,.169,.153,.102,decor.choice((lamp,strip,cream)))
                    h=decor.uniform(.193,1.128)
                    xpos=u+decor.uniform(-.21,.21)
                    d=decor.uniform(.956,1.324)
                    size=decor.uniform(.229,.571)
                    finish=rng.choice((black,bronze,stone))
                    if not delivery:
                        f.box(xpos,d,z-.591+h*.5,size,.284,h,finish)
                        f.box(xpos,d+.146,z-.591+h*.63,size*.61,.017,.055,cream)
                if not delivery:
                    f.box(x,1.432,z,.062,.069,3.107,copper)
            f.box(x-width*.5,1.026,z,.175,.998,3.228,dark)

    # Foreground street stays well east of the first two advertising faces.
    building(37.4,-37.,20.,18.,36.,-.128,0,dark)
    # Set the restaurant behind the mouth of a side street. The original
    # advertising block remains on the far corner, visible past the opening.
    f,r=building(49.6,-15.7,21.2,24.,22.8,-.216,3,dark)
    restaurant(r,17.74,5.98)
    gallery(r,17.17,16.19,2)
    old_front=r

    for i,(k,x,y,z,yaw,w,ratio) in enumerate(SCREENS):
        h=w/ratio
        hue=((.71,.157,.115),(.98,.821,.688),(.074,.398,.761),(.784,.345,.047))[i]
        signs[k]=m.mat(tuple(.55*a for a in hue),emit=tuple(2*a for a in hue),kind=k)
        roofline=z-h*.5-.942
        width=w+1.113
        f,r=building(x,y,width,(14.1,13.8,16.7,14.8)[i],roofline,yaw,
                     (0,2,1,3)[i],(dark,porcelain,bronze,stone)[i])
        display(f,w,h,z,k)
        gallery(f,width-1.55,roofline-6.62,i)
        # An uneven service chase along the concrete return, under the sign.
        for j in range(3):
            xpipe=width*.5-.173-j*.126
            f.box(xpipe,.691,roofline*.49,.067,.082,roofline,steel)
            for rise in range(1,int(roofline),2):
                f.box(xpipe,.669,rise,.106,.242,.084,rim)
        restaurant(r,11.8,roofline-(6.6 if i%2 else 3.3))
        if i==0:
            atrium(f,width,roofline-.246)
            # Lighted company name on the headframe above the LED wall.
            for u in (1.34,4.98):
                f.box(u,-.157,z+h*.5+1.,.134,.222,2.44,steel)
            display(f,5.74,1.591,z+h*.5+1.422,23,u=3.15)
        else:
            blade(f,width,roofline*.513,min(9.4,roofline-.4),(31,29,26,27)[i])
        storefront(f,width-1.84,2.38,delivery=i==3)
        if i==2:
            # An unlit service balcony under the airport poster. Alternate
            # the dark aluminium plant and strip lights of the access door.
            plenum=m.mat((.188,.226,.216),.56,.27)
            tube=m.mat((.29,.37,.33),emit=(.81,1.14,1.04))
            floor=roofline-2.91
            f.box(0.,1.26,floor,width-.26,1.19,.14,steel)
            for u in (-4.81,-3.39,-1.97,-.55,3.93,5.35):
                f.box(u,1.134,floor+.673,1.314,.65,1.17,plenum)
                for j in range(9):
                    f.box(u,1.472,floor+.218+.107*j,1.19,.048,.073,black)
            for u in (1.55,2.43):
                f.box(u,.904,floor+1.16,.868,.13,2.18,steel)
                f.box(u,.983,floor+1.63,.67,.035,.528,dark)
            f.box(1.97,1.147,floor+2.36,1.64,.221,.068,tube)
            for u in range(-7,9):
                f.box(u,1.837,floor+.545,.044,.054,1.095,steel)
            for height in (.22,.61,1.12):
                f.box(.5,1.841,floor+height,15.12,.059,.054,rim)
        else:
            display(f,width*.437,1.897,roofline-1.83,(21,25,None,22)[i],
                    u=width*.157,out=.853)
        if i in (0,2):
            display(r,7.4,2.786,2.2,21 if i==0 else 25,u=-.714,out=.726)

    f,r=building(23.3,62.5,12.9,14.7,20.46,-.146,1,bronze)
    restaurant(f,11.83,17.16)
    restaurant(r,11.83,17.16)
    storefront(f,11.64,2.777)
    display(f,8.76,2.78,12.17,24,out=.849)
    display(r,6.873,2.78,12.17,24,u=2.25,out=.869)
    blade(f,12.9,8.201,10.73,26)
    f,r=building(29.72,84.62,13.3,11.4,8.19,-.085,2,stone)
    display(f,9.7,3.73,10.962,21,roof_at=8.19)
    restaurant(f,11.382,4.89)
    blade(f,13.3,4.3,5.83,28)
    f,r=building(21.1,152.3,19.,19.9,27.33,-.082,0,dark)
    restaurant(r,15.18,7.53)
    display(f,13.92,4.21,29.991,20,roof_at=27.33)
    blade(f,19.,13.452,12.83,30)
    # Break the silhouette down the curve. Keep towers stepped back from
    # the first roof signs, leaving atmospheric negative space at the crest.
    beyond={}
    for j,(x,y,w,d,z) in enumerate((
            (20.,178.,14.,14.,17.),(27.,196.,25.,18.,52.),(19.,221.,15.,14.,33.),
            (66.,14.,12.,14.,20.),(45.,43.,16.,13.,29.),(43.,62.,18.,16.,33.),
            (62.,68.,13.,21.,23.),(45.,92.,16.,15.,43.),(55.,115.,23.,16.,32.),
            (44.,135.,17.,19.,47.),(51.,163.,24.,21.,30.),
            (45.,189.,14.,22.,68.),(54.,219.,20.,17.,46.),
            (79.,33.,22.,16.,17.6),(87.,56.,23.,28.,31.),(84.,89.,28.,25.,56.),
            (90.,125.,28.,33.,47.),(72.,171.,15.,18.,58.),
            (90.,197.,22.,24.,61.))):
        f,r=building(x,y,w,d,z,rng.uniform(-.117,.04),j%4,
                     (porcelain,dark,stone,fired)[j%4],j<3)
        if y in (135,178,189,196):
            beyond[y]=f,r
        if j in (0,4,8,10):
            display(f,9.9,3.69,z+2.576,(22,23,25,20,21)[j%5],roof_at=z)

    # Past the bend a taller office block occupies the gap behind the
    # foreground shops. Set the mechanical floor back under its landing deck.
    office_front=Face(m,34.,265.,-.26)
    office_side=offset(office_front,-11.,-11.5,-pi/2)
    office_front.box(0,-11.5,35,22.,23.,82.,dark)
    for face,span in ((office_front,22.),(office_side,23.)):
        face.panel(0,.071,38.,span,76.,panes[3])
        for level in (1,4,6,11,14):
            z=76.-level*FLOOR
            face.box(0,.174,z,span+.47,.51,.76,steel)
            if level in (1,6,11):
                face.panel(span*.17,.27,z+1.43,span*.46,1.89,panes[1])
        for dx in (-.46,-.33,.18,.44):
            face.box(span*dx,.164,38.,.485,.729,76.23,dark)
    office_front.box(2,-12,79.,14.,12.,6.,dark)
    office_front.panel(2,-5.91,79.4,13.7,3.5,panes[1])
    for x in (-9,-2,9):
        for y in (-2,-17):
            office_front.box(x,y,79.3,.71,.82,6.7,steel)
    office_front.box(-1,-10,82.96,22.8,19.,.98,steel)
    office_front.box(-1,-.44,82.96,22.1,.21,.31,cream)
    for x in (-12,10):
        office_front.box(x,-1,83.6,.34,.34,.33,ruby)
    for z in (60.,63.3):
        office_front.box(.4,.12,z,20.,.63,2.93,black)
        office_front.panel(.56,.536,z,18.,1.1,panes[2])

    # The service crane sits on the main slab behind the lift room.
    platform,_=beyond[189]
    jib=offset(platform,-3.86,-8.84,.23)
    jib.box(0,0,68.49,5.31,4.99,.92,steel)
    for side in (-1,1):
        for x in (-1.24,1.24):
            jib.box(x,side*1.14,82.49,.326,.329,27.14,steel)
        for j in range(7):
            a,b=(-1.24,1.24) if j%2 else (1.24,-1.24)
            z=68.91+j*3.86
            m.tube(jib.at(a,side*1.14,z),jib.at(b,side*1.14,z+3.86),.155,steel,4)
        jib.box(-6.5,side*.928,88.,40.,.284,.293,steel)
        for j in range(15):
            a=-26.5+j*8/3
            low=j%2
            m.tube(jib.at(a,side*.928*(1-low),88+2*low),
                   jib.at(a+8/3,side*.928*low,90-2*low),.127,steel,4)
    jib.box(0,0,96.,2.86,2.62,.245,steel)
    jib.box(-6.5,0,90,40.,.322,.317,steel)
    jib.box(0,0,87.82,4.,3.,1.26,dark)
    jib.box(-2.47,1.09,87.23,1.81,1.32,2.19,steel)
    jib.panel(-2.47,1.79,87.54,1.68,1.19,glass)
    jib.box(11.,0,87.12,4.51,2.11,2.56,stone)
    for x in (-24.,-13.,12.1):
        m.tube(jib.at(0,0,96),jib.at(x,0,90.),.108,steel,5)
    for x,z in ((0,96.3),(-26.4,90.25),(13.,90.25)):
        jib.box(x,0,z,.316,.314,.327,ruby)
    # The unloaded hoist has been parked a few metres below the trolley.
    jib.box(-18.,0,87.72,1.74,2.17,.41,steel)
    for x in (-18.23,-17.77):
        jib.box(x,0,85.23,.063,.064,4.89,steel)
    jib.box(-18.,0,82.64,.764,.59,.931,bronze)

    # The corner department store catches the last light between the two
    # rooftop advertisements. Its upper floors step in from the retail base.
    decor=Random(521481)
    nickel=m.mat((.343,.373,.376),.227,.74)
    velvet=m.mat((.171,.014,.019),.718)
    brass=m.mat((.417,.237,.092),.227,.673)
    tea=m.mat((.074,.125,.043),.783)
    leaf=m.mat((.035,.068,.017),.731)
    gold=m.mat((.426,.284,.116),emit=(1.74,.841,.201))
    ice=m.mat((.217,.462,.491),emit=(.31,1.21,1.51))
    scarlet=m.mat((.347,.033,.011),emit=(1.84,.142,.021))
    ochre=m.mat((.179,.133,.092),.352,.471,emit=(.097,.048,.012),kind=16)
    tinted=m.mat((.016,.029,.039),.093,.271,kind=18)
    showroom=m.mat((.062,.047,.029),.171,.182,(.721,.483,.211),11)
    office=m.mat((.026,.049,.054),.159,.191,(.336,.388,.34),10)

    def projecting(f,u,z,width,height,kind,yaw,bracket,edge):
        # Two return flanges remain visible as the camera passes the front.
        sign=offset(f,u,bracket,yaw)
        for dz in (-height*.39,height*.39):
            f.box(u,bracket*.5,z+dz,.173,bracket,.113,steel)
            f.box(u,.431,z+dz,.37,.061,.294,black)
        sign.box(0,-.087,z,width+.23,.263,height+.213,dark)
        display(sign,width,height,z,kind,out=.43)
        for side in (-1,1):
            sign.box(side*(width*.5+.117),.073,z,.067,.453,height+.14,nickel)
            sign.box(side*(width*.5+.161),.286,z,.045,.058,height-.107,edge)

    def unit_glass(f,u,out,z,w,h,mat):
        # Different mounting angles on adjoining units split the reflection
        # of the opposite street. Keep each pane and its cap in one plane.
        face=offset(f,u,out,decor.uniform(-.029,.029))
        face.panel(0,.004,z,w-.039,h,mat)
        face.box(-w*.5,.031,z,.061,.144,h+.019,nickel)
        face.box(0,.019,z+h*.5,w,.076,.044,steel)

    def cornice(f,w,out,z,finish,line):
        f.box(0,out*.49,z,w+.126,out+.068,.332,finish)
        f.box(0,out,z+.133,w+.14,.145,.074,nickel)
        f.box(0,out-.117,z-.176,w,.092,.061,line)

    def boxes(f,u,out,z,w):
        f.box(u,out,z,w,.437,.356,stone)
        f.box(u,out,z+.193,w+.044,.456,.053,rim)
        for i in range(round(w*3.5)):
            x=u-w*.5+.126+i*.279
            m.ball(f.at(x,out+decor.uniform(-.144,.143),z+decor.uniform(.284,.443)),
                   (.239,.196,decor.uniform(.167,.413)),decor.choice((leaf,tea)),5,3)

    tower=Face(m,23.3,62.5,-.146)
    western=offset(tower,-6.45,-7.35,-pi/2)
    back=offset(tower,.37,-.19,0)
    # Stack three executive floors on the old roof. Breathing space is left
    # above the brass dining pavilion and below the set-back glass plant room.
    back.box(0,-7.01,25.426,12.11,13.75,9.836,dark)
    back.box(1.147,-7.091,31.588,7.64,8.05,2.828,stone)
    back.box(1.147,-7.091,33.026,7.962,8.328,.216,steel)
    for face,w in ((tower,12.936),(western,14.739)):
        for j in range(3):
            z=20.46+FLOOR*j
            face.box(0,.381,z+1.645,w,.839,3.254,bronze)
            face.panel(0,.829,z+1.581,w-1.21,2.888,showroom if j!=1 else office)
            for i in range(8):
                face.box((i-3.5)*(w-1.17)/7,.917,z+1.635,.109,.236,3.256,brass)
            cornice(face,w,1.325,z,ochre,(cream,bronze,dark)[j])
            face.box(0,.963,z+.391,w,.267,.335,tinted)
            if j!=1:
                # Independent circuits. The maintenance floor above the
                # offices has one inspection light on the alley return.
                for i in range(6):
                    active=(i in ((1,2,4) if face is tower else (1,4))
                            if j==0 else face is western and i==2)
                    face.box((i-2.5)*w/6,1.051,z+2.754,.566,.151,.084,
                             lamp if active else dark)
        cornice(face,w,1.466,30.327,bronze,cream)
        face.box(0,.34,30.76,w,.723,.582,dark)
        face.box(0,.692,30.983,w+.218,.171,.077,rim)
        for i in range(9):
            face.box((i-4.)*w*.121,.239,31.383,.053,.058,.846,steel)
        face.box(0,.239,31.785,w,.062,.06,nickel)

    # Chamfered corner with transparent upper shopfronts and copper spandrels.
    # The busier upper storeys follow the same radius as the existing street.
    for idx in range(5):
        theta=-(idx+.5)*pi/10
        corner=offset(tower,-5.97+2.319*sin(theta),-.38+2.319*cos(theta),theta)
        span=2*2.319*sin(pi/20)/cos(pi/20)
        corner.box(0,-.849,24.044,span,1.723,13.044,black)
        corner.panel(0,.039,23.966,span,12.965,showroom)
        corner.box(-span/2,.093,24.04,.037,.081,13.108,brass)
        for j in range(5):
            z=17.16+FLOOR*j
            corner.box(0,.059,z,span+.085,.286,.289,ochre)
            corner.box(0,.152,z-.164,span+.077,.092,.042,gold if j==0 else rim)
            corner.box(0,.125,z+.363,span+.059,.069,.368,tinted)
    # A penthouse restaurant above the service deck. The sign is offset
    # towards the bend to clear the nearer white board in the first shot.
    crown=offset(tower,-.846,.287,0)
    crown.box(0,-5.142,32.76,10.92,10.442,4.069,dark)
    crown.panel(0,.157,32.833,10.754,3.366,showroom)
    end=offset(crown,-5.461,-5.14,-pi/2)
    end.panel(0,.156,32.833,10.272,3.366,showroom)
    for face,w in ((crown,10.907),(end,10.484)):
        for j in range(8):
            face.box(w*(j-3.5)/7,.215,32.83,.115,.231,3.388,brass)
        cornice(face,w,.687,34.568,bronze,gold)
    crown.box(0,-5.132,34.85,11.253,10.886,.247,steel)
    # Individual channel letters rather than another backlit tenant board.
    # The two horizontal rails are visible behind the open strokes.
    neon=m.mat((.549,.176,.072),.32,emit=(4.54,.796,.312))
    strokes={
        'S':(((1,.94),(.82,1),(.16,1),(0,.89),(0,.62),(.16,.53),(.84,.47),
              (1,.38),(1,.11),(.84,0),(.18,0),(0,.06)),),
        'K':(((0,0),(0,1)),((.98,1),(0,.45)),((.35,.63),(1,0))),
        'Y':(((0,1),(.5,.5),(1,1)),((.5,.5),(.5,0))),
        'B':(((0,0),(0,1),(.79,1),(.96,.88),(.96,.64),(.79,.5),(0,.5)),
             ((.79,.5),(1,.4),(1,.12),(.79,0),(0,0))),
        'A':(((0,0),(.44,1),(.56,1),(1,0)),((.2,.38),(.8,.38))),
        'R':(((0,0),(0,1),(.79,1),(1,.86),(1,.64),(.79,.51),(0,.51)),
             ((.45,.51),(1,0))),
    }
    for u in (-5.183,-1.88,.871):
        crown.box(u,.287,35.794,.137,.169,1.858,steel)
    for z in (35.55,36.63):
        crown.box(-1.696,.361,z,7.51,.135,.108,steel)
    for i,letter in enumerate("SKYBAR"):
        u=-5.189+i*1.137+(.52 if i>2 else 0)
        for path in strokes[letter]:
            for depth,radius,material in ((.502,.094,dark),(.592,.062,neon)):
                pts=[crown.at(u+.83*x,depth,35.439+1.306*y) for x,y in path]
                for a,b in zip(pts,pts[1:]):
                    m.tube(a,b,radius,material,6)
    crown.box(-5.261,-1.012,35.121,.085,.096,1.029,steel)
    crown.box(-5.261,-1.012,35.73,.152,.143,.183,ruby)
    projecting(tower,-6.101,14.92,2.079,6.16,27,-.324,2.749,gold)
    # A metallic rain screen on the return; fragments alternate with glass.
    for j in range(6):
        u=(j-2.5)*1.581-1.
        unit_glass(western,u,.752,8.51,1.581,9.73,office if j%3 else tinted)
        for n in range(3):
            western.box(u,.841,4.166+3.28*n,1.571,.249,.379,bronze)
    boxes(western,-3.83,1.234,7.439,3.939)

    # Luxury retail wing beneath the watch. Narrow, staggered glass fins
    # reflect passing headlamps, with deeper niches around the street doors.
    watch=Face(m,25.7,21.4,-.347)
    returning=offset(watch,-7.656,-7.05,-pi/2)
    projecting(watch,6.663,8.391,1.374,5.509,27,-.48,2.34,ice)
    for i in range(5):
        u=-5.684+i*1.103
        unit_glass(watch,u,.852,11.079,1.103,2.604,tinted if i in (0,2) else showroom)
        watch.box(u,.922,10.066,1.076,.069,.252,brass)
    watch.box(-3.494,1.102,12.478,5.721,.973,.146,nickel)
    watch.box(-3.494,1.473,12.371,5.616,.069,.083,ice)
    # A stepped salon entry with an up-lit suspended canopy.
    for j in range(7):
        u=(j-3)*.779-1.172
        unit_glass(watch,u,1.532,2.637,.779,4.114,
                   showroom if j in (0,1,4,6) else tinted)
    for level in (4.823,5.061):
        watch.box(-1.173,2.102,level,5.927,2.019,.145,dark)
        watch.box(-1.173,3.115,level,5.976,.057,.052,brass)
    watch.box(-1.173,2.927,4.716,5.813,.057,.038,gold)
    for side in (-1,1):
        u=-1.173+side*2.571
        m.tube(watch.at(u,2.934,5.109),watch.at(u,.672,6.041),.028,steel,6)
        for i in range(4):
            watch.box(u+side*(.27+i*.169),1.971,2.641,.065,.305,4.186,brass)
        boxes(watch,u+side*.579,2.09,1.239,1.937)
    for j in (0,1):
        watch.box(3.571,1.064,5.417+.276*j,4.457,.283,.183,glass)
        watch.box(3.571,1.232,5.376+.276*j,4.459,.067,.042,ice if j else nickel)
    display(watch,3.422,1.181,4.095,22,u=4.072,out=2.047)
    watch.box(4.094,1.157,4.114,3.361,1.012,.996,steel)
    # Late glimpse along the side as the roadway curves away.
    for i in range(6):
        u=-5.091+i*1.643
        unit_glass(returning,u,.732,6.864,1.643,5.57,office if i%4 else tinted)
        returning.box(u,.846,6.213,1.656,.239,.273,dark)
        returning.box(u,.903,6.364,1.648,.154,.037,ice)
    projecting(returning,-3.289,7.356,1.241,4.987,31,1.021,1.979,white)

    # The pale department store has a different window rhythm: offset
    # horizontal panels above a row of narrow fabric awnings.
    hotel=Face(m,20.6,43.,-.196)
    west=offset(hotel,-6.356,-6.91,-pi/2)
    projecting(hotel,5.79,9.956,1.142,5.673,30,-.183,2.933,scarlet)
    for j in range(8):
        u=-5.309+j*1.509
        unit_glass(hotel,u,.832,6.934,1.509,2.654,
                   showroom if j in (0,1,4,5,6) else tinted)
        hotel.box(u,.989,5.801,1.512,.381,.294,ochre)
        hotel.box(u,1.163,7.98,1.508,.267,.086,strip if j in (1,2,5) else bronze)
        if j<3:
            unit_glass(hotel,u,.872,14.039,1.509,2.383,office)
            for t in range(4):
                hotel.box(u-.56+t*.365,.972,14.039,.057,.211,2.448,brass)
    cornice(hotel,12.743,1.288,8.289,bronze,gold)
    # Leave the hotel name on the upper sign alone. A small tea room faces
    # the greenery below, with a glazed return and a deep wooden sill.
    hotel.box(-3.453,1.159,7.041,4.196,.23,1.892,bronze)
    hotel.panel(-3.453,1.293,7.024,4.032,1.77,ochre)
    hotel.box(-3.453,1.727,7.956,4.257,1.313,.113,bronze)
    hotel.box(-3.452,1.729,5.694,4.257,1.313,.164,dark)
    hotel.box(-5.545,1.769,6.87,.121,1.231,2.216,brass)
    # The deep canvas hood covers only the entrance. Turn the return
    # down at both ends and let the adjoining window sit in shadow.
    last=(1.094,5.257)
    for n in range(1,9):
        a=n*pi/16
        d,z=1.094+2.234*sin(a),4.167+1.09*cos(a)
        mat=velvet if n<8 else fired
        m.quad(hotel.at(.011,*last),hotel.at(3.364,*last),
               hotel.at(3.364,d,z),hotel.at(.011,d,z),mat)
        for x in (.011,3.364):
            m.tri(hotel.at(x,1.094,4.167),hotel.at(x,*last),hotel.at(x,d,z),velvet)
            m.tube(hotel.at(x,*last),hotel.at(x,d,z),.024,bronze,5)
        last=d,z
    hotel.box(1.687,3.335,4.068,3.351,.055,.211,velvet)
    hotel.box(1.687,3.357,3.969,3.362,.058,.029,cream)
    hotel.box(1.685,2.232,4.152,3.369,2.189,.073,bronze)
    hotel.box(1.447,2.907,4.077,1.979,.121,.067,lamp)
    hotel.box(4.236,1.523,4.977,1.719,1.328,.242,dark)
    hotel.box(4.256,1.993,4.832,1.383,.179,.061,cream)
    boxes(hotel,-1.381,1.588,5.912,2.944)
    boxes(hotel,3.044,1.588,5.912,3.853)
    for u in (-5.591,-4.061,-2.531,-1.001,.529,2.059,3.589,5.119):
        unit_glass(west,u,.697,13.897,1.53,2.956,
                   tinted if u<.5 else showroom)
        west.box(u,.827,12.612,1.533,.249,.165,copper)
    west.box(.491,.989,12.733,11.38,.088,.059,strip)
    # Hotel service stairs, skylit landings and a little vertical wayfinding.
    for floor in range(3):
        z=2.09+floor*3.302
        west.box(-4.762,1.165,z,2.436,1.471,.187,stone)
        for bar in range(3):
            west.box(-4.762,1.897,z+.37+bar*.313,2.473,.042,.039,steel)
        for p in (-.978,0,.978):
            west.box(-4.762+p,1.902,z+.585,.061,.041,1.173,nickel)
        west.box(-5.611,1.374,z+1.68,.112,.137,3.339,steel)
        west.box(-4.862,.797,z+2.329,.534,.138,.203,mint if floor==1 else cream)
    projecting(west,-3.552,10.31,1.074,5.479,31,.742,2.391,white)

    # An older multi-tenant building on the immediate right. The original
    # stair core and exterior risers remain visible beside newer shop fronts.
    f=old_front
    oxide=m.mat((.198,.122,.075),.651,.238)
    terrazzo=m.mat((.281,.224,.173),.648,.085,kind=15)
    soot=m.mat((.091,.086,.074),.722)
    bottle=m.mat((.024,.078,.062),.377,.33,kind=16)
    reed=m.mat((.362,.277,.185),.761,emit=(.057,.027,.009))

    def patch(u,out,z,w,h,mat):
        # Sheet details and recessed vents only need an outward face.
        m.quad(f.at(u-w*.5,out,z-h*.5),f.at(u+w*.5,out,z-h*.5),
               f.at(u+w*.5,out,z+h*.5),f.at(u-w*.5,out,z+h*.5),mat)

    # Repaired tile stairwell, rain streaks and a ventilated overrun on
    # the outer corner. All new elements stay behind the old sightline.
    f.box(-10.374,.417,10.271,2.525,1.122,26.446,terrazzo)
    f.box(-10.278,-1.199,24.813,2.936,4.332,3.597,dark)
    f.box(-10.278,-1.199,26.659,3.113,4.471,.172,rim)
    f.box(-9.533,-.32,27.912,.085,.085,2.547,black)
    f.box(-9.533,-.32,29.226,.121,.121,.156,ruby)
    patch(-10.368,.981,24.929,2.072,1.743,black)
    for j in range(9):
        patch(-10.368,.99,24.203+j*.176,2.061,.069,steel)
    for j in range(7):
        z=1.647+FLOOR*j
        f.box(-10.112,1.005,z,1.533,.113,1.407,black)
        patch(-10.112,1.068,z,1.405,1.273,office if j%3 else tinted)
        patch(-10.36,1.076,z,.065,1.276,rim)
        f.box(-10.112,1.122,z-.665,1.688,.329,.104,stone)
        if j in (1,4,5):
            patch(-10.09,1.082,z+.462,.649,.098,white if j==4 else strip)
        for n in range(5):
            u=-10.921+decor.random()*1.566
            length=decor.uniform(.195,1.669)
            width=decor.uniform(.027,.124)
            a=z-.669
            m.quad(f.at(u,.981,a),f.at(u+width,.981,a),
                   f.at(u+width*.49,.981,a-length),f.at(u,.981,a-.33*length),
                   oxide if n%2 else soot)
    for u,radius,mat in ((-11.411,.081,oxide),(-11.131,.135,steel),(-9.267,.061,black)):
        m.tube(f.at(u,1.145,-2.),f.at(u,1.145,23.735),radius,mat,6)
        for j in range(6):
            f.box(u,1.139,2.06+j*3.629,radius*2.39,radius*2.24,.083,rim)
    # Flush blind wall to the stair core; light only at the landing slots.
    f.box(-9.106,.847,11.168,.207,.589,22.8,dark)

    # Close the open ends of the gallery and restore the depth of the
    # original masonry returns. Service panels occupy the opposite end.
    for s in (-1,1):
        f.box(s*8.639,1.198,17.786,.239,1.927,3.279,terrazzo)
        f.box(s*8.835,1.381,7.541,.19,2.117,3.254,bronze)
        f.box(s*8.791,1.064,12.906,.168,1.621,7.039,dark)
    f.box(9.847,.412,10.749,2.226,1.321,24.844,bottle)
    f.box(9.847,.893,23.123,2.517,1.81,.224,steel)
    for z in (3.868,7.383,14.413,20.789):
        patch(9.702,1.079,z,1.492,1.896,black)
        for j in range(8):
            patch(9.702,1.092,z-.819+j*.225,1.505,.106,steel)
    for x in (9.127,10.685):
        f.box(x,1.112,11.392,.092,.091,23.122,nickel)
    # Mirrored screen in front of the old services floor. Deep piers divide
    # the dark strip asymmetrically, exposing a single occupied suite.
    for j in range(12):
        unit_glass(f,-7.323+j*1.283,.943,13.864,1.283,3.84,
                   office if j in (1,2,7) else tinted)
    for x in (-7.999,-4.183,.941,7.46):
        f.box(x,1.051,13.881,.213,.466,4.207,steel)
    f.box(-.279,1.154,11.482,15.923,1.672,.128,steel)
    f.box(-.279,1.983,11.531,15.927,.083,.083,nickel)
    for u in (-7.381,-4.47,-1.193,2.954,6.085):
        m.tube(f.at(u,1.887,11.443),f.at(u,.408,10.757),.058,steel,4)
    for n in range(11):
        u=-7.981+1.423*n
        unit_glass(f,u,.896,10.249,1.423,1.693,tinted if n<4 or n==8 else office)
    # A small lit counter under a deep green fascia. The shuttered next door
    # unit and dark service stair keep the occupied strip asymmetrical.
    f.box(-4.757,.364,3.572,7.833,.643,3.754,ochre)
    f.box(-4.757,1.119,5.514,8.063,2.157,.491,bottle)
    f.box(-4.757,2.061,5.197,7.827,.083,.083,lamp)
    f.box(-4.757,1.713,2.557,7.951,.678,1.624,fired)
    for j in range(4):
        u=-7.675+j*1.957
        unit_glass(f,u,.87,4.257,1.937,1.968,showroom)
        f.box(u-.84,1.822,4.361,.091,.131,2.037,brass)
        f.box(u,1.826,4.963,1.774,.054,.564,reed if j<3 else velvet)
        f.box(u,1.668,4.599,.297,.248,.304,strip)
        if j in (1,2):
            m.ball(f.at(u+.24,1.313,3.753),(.27,.177,.453),black,7,4)
            m.ball(f.at(u+.177,1.32,4.176),(.115,.122,.152),black,6,4)
    f.box(1.387,.726,3.563,3.927,.711,3.523,dark)
    for j in range(22):
        patch(1.376,1.093,1.983+j*.146,3.701,.119,steel)
    f.box(1.387,1.048,5.391,4.106,.692,.424,terrazzo)

    # Maintenance steelwork is built in the sign's own frame. The angle
    # irons have a narrow return catching specular light at grazing angles.
    zinc=m.mat((.279,.29,.283),.41,.67)
    mill=m.mat((.081,.086,.078),.389,.62)
    cable=m.mat((.015,.014,.012),.791)
    runoff=m.mat((.098,.069,.04),.763)
    plaster=m.mat((.283,.25,.191),.684,.064,kind=15)

    def angle(f,a,b,width,mat):
        du,dv,dz=(v-u for u,v in zip(a,b))
        length=(du*du+dv*dv+dz*dz)**.5
        if abs(du)+abs(dz)>abs(dv):
            scale=width/(du*du+dz*dz)**.5
            x,y,z=-scale*dz,0.,scale*du
        else:
            x,y,z=width,0.,0.
        # Cross the beam direction with the flange for its second leg.
        return_leg=((dv*z-dz*y)/length,(dz*x-du*z)/length,(du*y-dv*x)/length)
        for v in ((x,y,z),return_leg):
            aa=tuple(u+t for u,t in zip(a,v))
            bb=tuple(u+t for u,t in zip(b,v))
            m.quad(f.at(*a),f.at(*b),f.at(*bb),f.at(*aa),mat)

    def service_loop(f,a,b,slack,width=.031):
        last=a
        for j in range(1,9):
            t=j/8
            x,d,z=(u+(v-u)*t for u,v in zip(a,b))
            nxt=(x,d+.054*sin(pi*t),z-4*t*(1-t)*slack)
            angle(f,last,nxt,width,cable)
            last=nxt

    for k,x,y,z,yaw,w,ratio in SCREENS:
        f=Face(m,x,y,yaw)
        width=w*.5
        top=z+width/ratio
        sill=z-width/ratio
        deck=sill-.94
        # Hot-dip galvanized maintenance deck behind the upper coping.
        extension=.828 if k in (34,37) else .361
        f.box(0,-.34,top+.083,w+.54,1.183,.092,mill)
        for j in range(8):
            u=(j-3.5)*w/7
            angle(f,(u,-.818,top),(u,-.818,top+extension),.048,zinc)
            angle(f,(u,-.85,top+.027),(u,.148,top-.536),.086,mill)
        for dz in ((.421,extension) if k in (34,37) else (extension,)):
            angle(f,(-width,-.814,top+dz),(width,-.814,top+dz),.041,zinc)
        for s in (-1,1):
            # The bar's west post bolts to the rear of the shallow cabinet.
            edge=s*(width-.114 if k==37 and s<0 else width+.229)
            # Triangular outer frame with gussets at the purlins.
            f.box(edge,-.126,z-.328,.156,.216,top-deck-.116,steel)
            f.box(edge,-1.604,deck+.127,.219,3.386,.247,mill)
            angle(f,(edge,-3.245,deck+.118),(edge,-.103,top-.253),.139,zinc)
            for i in range(4):
                high=deck+.209+(top-deck-.497)*(i+1)/4
                low=deck+.209+(top-deck-.497)*i/4
                back=-3.228+.778*i
                angle(f,(edge,back,low),(edge,.096,low),.088,mill)
                angle(f,(edge,back,low),(edge,-.041,high),.073,zinc)
                f.box(edge,.068,low,.27,.297,.233,mill)
        # Access ladder is always outboard of the advertising artwork.
        side=-1 if k==34 else 1
        center=side*(width+.612)
        ladder_top=top+(1.13 if k!=36 else .773)
        for u in (center-.247,center+.247):
            f.box(u,-.101,(ladder_top+deck)*.5,.064,.091,ladder_top-deck,zinc)
            angle(f,(u,-.101,ladder_top),(u,-.617,ladder_top),.057,mill)
            angle(f,(u,-.617,ladder_top),(u,-.617,top+.066),.057,mill)
        for j in range(int((top-deck)/.32)):
            h=deck+.262+.32*j
            angle(f,(center-.24,-.108,h),(center+.24,-.108,h),.041,zinc)
        for h in (deck+.322,z-.374,top-.238,top+.091):
            f.box(side*(width+.463),-.383,h,.876,.687,.097,steel)
        # Power boxes, conduit drops and short slack runs below the board.
        port=side*(width-.41)
        f.box(port,.028,deck+.419,.754,.62,.613,steel)
        angle(f,(port,.335,deck+.46),(port,.456,deck-.253),.068,mill)
        service_loop(f,(port,.329,deck+.19),(port*.475,.096,deck+.391),.431)
        if k in (34,37):
            f.box(-side*(width-.648),-.44,top+1.026,.081,.092,2.071,mill)
            f.box(-side*(width-.648),-.44,top+2.117,.127,.134,.142,ruby)
            service_loop(f,(side*width,-.812,top+extension),
                         (side*(width-w*2/7),-.812,top+extension),.334,.022)
        # Bolt-on grating and the repaired steel beds under the floodlights.
        for i in range(7):
            u=(i-3)*w/7.26
            angle(f,(u-.423,1.02,sill-.495),(u+.267,.162,deck+.117),.067,zinc)
            angle(f,(u-.386,.192,deck+.062),(u+.381,.192,sill-.147),.088,mill)

        if k in (34,35):
            # A folded aluminium edge returns onto the original sign box.
            # Leave the front panel, floodlights and ladder rungs clear.
            for side in (-1,1):
                x=side*(width+.092)
                f.box(x,.402,z,.177,.379,2*width/ratio+.231,black)
                f.box(x,.609,z,.164,.071,2*width/ratio+.226,zinc)
                f.box(x+side*.091,.359,z,.062,.59,2*width/ratio+.231,steel)
                for j in range(1,5):
                    f.box(x,.665,sill+.4*j*width/ratio,.189,.045,.071,mill)
            f.box(0,.357,top+.248,w+.512,.923,.194,mill)
            f.box(0,.796,top+.346,w+.571,.137,.056,zinc)
            f.box(0,1.124,sill-.562,w+.618,.302,.173,mill)
            f.box(0,1.286,sill-.488,w+.653,.059,.081,zinc)
            f.box(0,.563,deck+.086,w+.331,.488,.208,black)
            # Web stiffeners bridge the existing lamp brackets. The two
            # large end haunches tie the deck back to the parapet.
            for i in (0,1,3,5,6):
                u=(i-3.)*w/7.26
                f.box(u,.831,deck+.284,.079,.716,.389,steel)
                angle(f,(u,.401,deck+.139),(u,1.193,sill-.589),.092,zinc)
            for side in (-1,1):
                u=side*(width-.278)
                f.box(u,.197,deck+.097,.483,1.672,.264,steel)
                f.box(u,.468,deck-.151,.69,1.194,.204,mill)
                angle(f,(u,.323,deck-.156),(u,1.142,sill-.587),.163,zinc)
        if k==35:
            # The large white panel terminates against a narrow service
            # spine. Deep folded bays stagger its vertical joints. Keep
            # the outer brace and the opposing ladder open to the air.
            left=-width-.381
            f.box(left,-.867,z-.186,.337,1.688,top-deck-.741,dark)
            for j in range(6):
                center_z=deck+1.093+j*(top-deck-.27)/6
                f.box(left,-.005,center_z,.393,.108,1.824,steel if j in (0,3,4) else mill)
                f.box(left,.047,center_z-.942,.439,.186,.104,zinc)
            f.box(left,-.916,top+.199,.453,1.961,.164,zinc)
            # A short landing and its rail serve the upper disconnector.
            f.box(left-.612,-.947,deck+.151,.842,1.897,.173,mill)
            for out in (-1.826,-.964,-.089):
                f.box(left-.979,out,deck+.719,.046,.047,1.075,steel)
            for level in (.762,1.246):
                f.box(left-.98,-.955,deck+level,.063,1.809,.049,zinc)
            f.box(left-.478,-.516,deck+.563,.492,.698,.773,steel)
            f.box(left-.471,-.122,deck+.648,.391,.127,.397,dark)
            service_loop(f,(left-.603,-.102,deck+.39),(left-.125,-.063,deck+.79),.362,.037)
            # An aerial is fixed to the rear upright, not to the sign skin.
            for level in (top-2.436,top-1.106,top+.024):
                f.box(left,-1.874,level,.334,.573,.124,steel)
            f.box(left,-2.093,top-.394,.136,.143,4.62,mill)
            f.box(left,-2.096,top+2.394,.071,.067,1.593,zinc)
            f.box(left,-2.095,top+1.609,.127,.117,.28,steel)
            # The west return has a split cover and six outside hinges.
            # Small gaps expose the dark face of the service spine.
            for j in range(6):
                z0=deck+.896+1.926*j
                f.box(left-.178,-.864,z0,.054,1.547,1.813,
                      steel if j in (0,1,4) else mill)
                f.box(left-.219,-.264,z0,.058,.211,.216,zinc)
                f.box(left-.235,-.818,z0+.871,.107,1.586,.085,steel)
            # Steel marquee between the gallery ceiling and the corner
            # office. A recessed hotel entrance arrow is readable when
            # the projecting blade at the adjoining store is edge-on.
            f.box(-3.629,1.641,12.471,3.983,.523,.726,dark)
            f.box(-3.626,1.915,12.849,4.081,.254,.086,zinc)
            f.box(-3.526,1.921,12.471,3.573,.053,.541,bronze)
            for i in (-1,1):
                angle(f,(-5.174,1.997,12.455+i*.209),(-4.879,1.997,12.455),.076,cream)
                angle(f,(-4.795,1.997,12.455+i*.209),(-4.499,1.997,12.455),.076,cream)
            for x in (-5.207,-3.604,-1.961):
                f.box(x,1.021,12.486,.116,1.047,.377,mill)
            f.box(-3.147,1.984,12.456,2.207,.099,.039,strip)
            # The underhung drain tray clears the access ladder on the right.
            for x1,x2,drop in ((-5.167,-2.274,.319),(-2.274,2.581,.37),(2.581,4.777,.282)):
                service_loop(f,(x1,1.019,deck+.043),(x2,1.019,deck+.043),drop,.048)
                f.box(x1,.691,deck+.042,.126,.768,.16,steel)
        if k==34:
            # Ladder cage bolted to the outside of the watch block. The
            # lower hoop begins above the first platform. It is visible
            # edge-on through the gap between the two large panels.
            x=-width-.612
            for j in range(6):
                height=deck+2.824+j*1.479
                for i in range(6):
                    a,b=i*pi/6,(i+1)*pi/6
                    angle(f,(x+.417*cos(a),-.11+.692*sin(a),height),
                          (x+.417*cos(b),-.11+.692*sin(b),height),.055,zinc)
                for side in (-1,1):
                    f.box(x+side*.331,-.102,height,.204,.093,.077,mill)
            for i in (1,3,5):
                f.box(x+.417*cos(i*pi/6),-.11+.692*sin(i*pi/6),deck+6.511,
                      .044,.055,7.46,mill)
            # Recessed tenant panels occupy the first two floors under
            # the LED wall. The upright is offset from the ventilation
            # stack and leaves the upper end of the gutter accessible.
            for h in (8.659,10.348,12.263):
                f.box(-5.888,1.886,h,.18,1.632,.13,steel)
                angle(f,(-5.888,1.412,h-.527),(-5.888,2.534,h),.069,zinc)
            corner=offset(f,-5.898,2.634,-.404)
            corner.box(0,-.097,10.581,2.494,.327,4.134,dark)
            for u in (-1.215,1.215):
                corner.box(u,.059,10.58,.118,.135,4.137,zinc)
            for level,kind in ((11.967,23),(10.817,22),(9.661,24)):
                corner.box(0,.102,level,2.319,.179,1.087,steel)
                corner.panel(0,.206,level,2.192,.944,signs[kind])
            corner.box(0,.109,8.866,2.344,.133,.419,dark)
            corner.box(0,.183,8.855,1.266,.036,.033,rim)

    def stained_return(f,u,out,z,w,h):
        # Patchy runoff follows the drip edge and the anchor holes; keep the
        # streaks on the facing sheet instead of drawing through the railings.
        f.box(u,out-.423,z,w,.846,h,plaster)
        for j in range(16):
            x=u+w*decor.uniform(-.48,.45)
            start=z+h*.5
            length=h*decor.uniform(.044,.77)
            width=decor.uniform(.018,.105)
            layer=out+.004+j*.0004
            m.quad(f.at(x,layer,start),f.at(x+width,layer,start),
                   f.at(x+width*.48,layer,start-.811*length),
                   f.at(x+width*.34,layer,start-length),
                   decor.choice((runoff,oxide,terrazzo,terrazzo)))
        f.box(u,out+.039,z+h*.5,w+.064,.238,.104,zinc)
        f.box(u,out+.092,z-h*.5,w+.107,.24,.127,mill)

    def shade(f,x,z,w,d,mat,count):
        # Thin cantilever, dark soffit, recessed pin spots and knee brackets.
        f.box(x,d*.5,z,w,d,.193,mat)
        f.box(x,d*.676,z-.107,w-.12,d*.623,.074,black)
        f.box(x,d,z-.043,w+.098,.09,.227,steel)
        for j in range(count):
            u=x+w*((j+.5)/count-.5)
            angle(f,(u,.268,z-.763),(u,d-.058,z-.076),.052,mill)
            if j%4!=1:
                f.box(u,d-.361,z-.156,.248,.231,.041,lamp)
        f.box(x,d-.107,z-.099,w,.053,.042,nickel)

    # VOLTERRA: repair the over-simplified headframe and put a recessed
    # service riser between the glass atrium and the entrance.
    for u in (1.34,4.98):
        watch.box(u,-.023,25.184,.183,.517,.224,steel)
        angle(watch,(u,.082,25.436),(u,-.81,23.816),.092,steel)
    riser=-6.499
    for z,h in ((2.572,5.291),(7.048,3.66),(10.758,3.731)):
        stained_return(watch,riser,1.079,z,1.182,h)
    for u,r,mat in ((-6.933,.076,oxide),(-6.686,.101,zinc),(-6.046,.052,cable)):
        m.tube(watch.at(u,1.194,-.263),watch.at(u,1.194,12.929),r,mat,6)
        for z in (2.993,6.141,9.164,12.331):
            watch.box(u,1.138,z,r*2.52,.41,.063,steel)
    watch.box(-6.502,.579,12.86,1.09,1.326,.241,mill)
    for i in range(3):
        z=4.126+i*3.26
        watch.box(-6.34,1.229,z,.459,.347,.813,steel)
        for j in range(5):
            angle(watch,(-6.527,1.407,z+.231-j*.063),(-6.157,1.407,z+.231-j*.063),.034,black)
        angle(watch,(-6.34,1.407,z-.183),(-6.176,1.407,z-.183),.063,cream)
    shade(watch,-3.331,9.614,5.113,2.192,bottle,3)
    shade(watch,3.211,12.497,7.79,1.46,mill,5)
    # Flexible cable tails between the lighting trough and the corner raceway.
    service_loop(watch,(-6.902,1.176,12.791),(-3.334,1.421,12.453),.453,.036)
    service_loop(watch,(-6.902,1.176,12.678),(-3.334,1.421,12.453),.297,.024)
    watch.box(-3.349,1.308,12.451,.424,.521,.253,steel)
    # Narrow outer corner fins sit over, never through, the display recess.
    for x in (-5.767,-3.116,-1.902,2.108,4.637):
        watch.box(x,1.749,7.695,.094,.289,3.694,brass)
        watch.box(x,1.902,7.746,.034,.032,3.571,rim)
    for i in range(10):
        u=2.792+i*.206
        watch.box(u,1.784,7.693,.049,.084,3.32,brass)
    for u in (.31,1.071):
        angle(watch,(u,.227,12.936),(u,1.465,12.524),.047,zinc)
    # On the next frontage the projecting lamp troughs are sunk into a
    # stained lintel. Two conduits follow the top of the existing tiled pier.
    shade(hotel,2.634,11.969,4.607,2.492,bronze,2)
    stained_return(hotel,-5.734,1.124,13.864,.856,2.771)
    for n in range(2):
        u=-5.877+n*.203
        angle(hotel,(u,1.171,12.427),(u,1.171,15.232),.083,oxide)
        angle(hotel,(u,1.171,15.232),(u,.043,15.748),.089,mill)
    for u in (-5.074,-3.15,-1.493,1.603,3.411,4.819):
        hotel.box(u,2.346,10.296,.086,.234,3.069,bronze)
    service_loop(hotel,(-5.672,1.181,15.261),(-3.428,.738,15.338),.366)

    # The bottle bar in the final approach has a much older service end:
    # a patched masonry blade, polished elevator doors and an air intake.
    bar=Face(m,19.4,129.,-.219)
    flank=offset(bar,-7.056,-7.4,-pi/2)
    for z,h in ((3.173,6.388),(8.151,3.461),(11.802,3.83)):
        stained_return(bar,-6.427,1.238,z,1.227,h)
    for u,r,mat in ((-6.852,.088,zinc),(-6.591,.076,cable)):
        m.tube(bar.at(u,1.388,-.268),bar.at(u,1.388,13.704),r,mat,6)
        for z in (1.772,3.834,8.518,11.158,13.61):
            bar.box(u,1.321,z,.211,.351,.104,mill)
    bar.box(-6.482,.683,13.723,1.179,1.677,.124,zinc)
    for i in range(3):
        z=4.341+i*3.33
        bar.box(-6.189,1.381,z,.492,.317,.817,black)
        bar.box(-6.189,1.548,z,.329,.084,.636,cream if i!=1 else strip)
        angle(bar,(-6.276,1.408,z+.318),(-6.621,1.408,z+.51),.047,cable)
    shade(bar,1.674,10.37,8.602,1.921,mill,4)
    shade(bar,3.497,6.891,5.646,2.112,bottle,2)
    # Facing the road: ventilator fins and entrance mullions, then the
    # striped canvas return of the last unit. No additional luminous signs.
    for i in range(8):
        u=-5.231+1.464*i
        unit_glass(bar,u,.846,5.524,1.451,2.601,office if i in (3,4,6) else tinted)
        bar.box(u,1.084,4.522,1.462,.536,.322,steel)
        if i in (0,1,2,5):
            for j in range(6):
                y=5.093+j*.25
                angle(bar,(u-.69,.941,y),(u+.69,.941,y),.131,zinc)
    bar.box(1.74,1.116,4.214,9.981,.251,.09,brass)
    bar.box(-.061,1.681,7.582,11.409,.249,.204,bronze)
    for u in (-5.451,-2.601,-.932,1.842,4.853):
        bar.box(u,1.641,8.955,.116,.269,2.728,copper)
        bar.box(u,1.783,8.966,.061,.035,2.627,rim)
    for u in (-3.456,.575,3.901):
        service_loop(bar,(u-1.044,1.678,7.526),(u+.986,1.678,7.517),.172,.023)
    for j in range(6):
        u=-4.398+j*1.624
        unit_glass(flank,u,.692,11.979,1.61,2.897,tinted if j%3 else office)
    flank.box(-.382,.853,10.415,11.476,.383,.287,mill)
    flank.box(-.382,.98,10.319,11.359,.173,.091,strip)
    # The west wall of the office across the service street catches the
    # final few frames. The overhung plant stack breaks its blank corner.
    rear=Face(m,21.1,152.3,-.082)
    stained_return(rear,-8.034,1.128,13.068,1.913,25.923)
    for j in range(6):
        z=3.141+j*3.297
        rear.box(-8.041,1.337,z,1.412,.539,1.992,black)
        for n in range(8):
            zz=z-.834+n*.219
            angle(rear,(-8.721,1.683,zz),(-7.367,1.683,zz),.143,zinc)
        rear.box(-8.041,1.504,z-1.079,1.927,.923,.136,steel)
        if j in (1,4):
            rear.box(-8.041,1.753,z-1.167,.716,.193,.101,cream)
    for u in (-8.929,-7.071):
        angle(rear,(u,1.314,.138),(u,1.314,26.082),.116,mill)
        for j in range(7):
            z=1.987+j*3.297
            rear.box(u,1.182,z,.169,.427,.098,zinc)
    rear.box(-8.024,.711,26.364,2.099,1.802,.523,dark)
    angle(rear,(-8.289,.346,26.513),(-8.289,.166,27.645),.189,steel)

    # The older commercial block has an exterior two-flight fire escape
    # between the service stack and the corner bays. Keep the upper and
    # lower flights in separate planes, so the steps really meet the landings.
    f=offset(old_front,.625,-.489,0.)
    riser=FLOOR/20
    for i in range(6):
        level=2.83+i*FLOOR
        f.box(8.96,1.631,level+1.076,1.038,.236,2.133,mill)
        f.box(8.921,1.769,level+1.387,.502,.078,.841,cream if i in (2,5) else tinted)
        f.box(8.97,1.863,level+2.253,.343,.315,.164,strip if i%3 else white)
        f.box(8.519,2.247,level-.078,1.232,2.348,.182,zinc)
        f.box(8.516,3.373,level-.066,1.344,.222,.291,dark)
        for dz in (.513,.986):
            angle(f,(7.921,3.401,level+dz),(9.103,3.401,level+dz),.044,steel)
        if i==5:
            continue
        f.box(11.774,2.428,level+FLOOR*.5-.079,.853,1.968,.183,zinc)
        for start,sign,out,lift in ((9.103,1,3.353,0),(11.359,-1,2.471,FLOOR*.5)):
            base=level+lift
            end=start+2.256*sign
            for d in (out,out-.811):
                angle(f,(start,d,base-.087),(end,d,base+FLOOR*.5-.087),.167,dark)
            for j in range(10):
                x=start+.2256*sign*j
                y=x+.242*sign
                h=base+riser*(j+1)
                m.quad(f.at(x,out,h),f.at(y,out,h),f.at(y,out-.816,h),f.at(x,out-.816,h),zinc)
                angle(f,(x,out,h),(y,out,h),.061,steel)
                if j%3==0:
                    angle(f,(x,out,h-.177),(x,out,h+.893),.041,steel)
            for dz in (.61,1.046):
                angle(f,(start,out,base+dz),(end,out,base+FLOOR*.5+dz),.049,rim)
        for z in (.411,1.037):
            angle(f,(11.354,3.351,level+1.65+z),(12.164,3.351,level+1.65+z),.037,steel)
            angle(f,(12.164,3.351,level+1.65+z),(12.164,2.441,level+1.65+z),.039,steel)
        angle(f,(11.971,3.179,level+1.558),(10.873,.446,level+.663),.106,zinc)
    for x in (7.918,9.091,11.359,12.122):
        f.box(x,3.391,6.716,.093,.093,27.221,steel)
    for z in (-4.74,-1.44,1.86):
        angle(f,(7.918,3.395,z),(11.21,.321,z),.127,zinc)
        angle(f,(12.122,3.395,z),(11.21,.321,z),.127,zinc)
    for z in (2.718,6.019,9.315,12.614,15.918,19.221):
        angle(f,(8.403,3.339,z),(8.403,1.122,z-1.082),.122,mill)
    f=old_front
    # A steel-framed tank and a shallow screen of louvers on the roof,
    # set back from the nearer tiled stair head.
    for x in (-5.411,-2.285):
        for y in (-1.543,-3.864):
            f.box(x,y,23.747,.151,.151,1.798,zinc)
        angle(f,(x,-1.547,24.526),(x,-3.864,22.873),.129,mill)
        angle(f,(x,-3.864,24.526),(x,-1.547,22.873),.129,mill)
    for s in (-1,1):
        angle(f,(-3.848+s*1.56,-1.515,22.855),(-3.848-s*1.56,-1.515,24.58),.081,zinc)
    f.box(-3.848,-2.719,24.557,3.786,2.886,.18,mill)
    f.box(-3.848,-2.719,25.741,3.59,2.667,2.209,terrazzo)
    f.box(-3.848,-2.719,26.919,3.743,2.822,.153,zinc)
    for x in (-5.559,-4.442,-3.254,-2.149):
        f.box(x,-1.381,25.716,.066,.117,2.276,steel)
    f.box(-3.848,-1.357,25.741,3.617,.158,.107,steel)
    for x in (-5.034,-4.819):
        m.tube(f.at(x,-1.211,23.001),f.at(x,-1.211,27.354),.062,steel,6)
        angle(f,(x,-1.211,27.354),(x,-2.161,27.354),.092,mill)
    for x in (2.367,4.593,6.819):
        f.box(x,-1.636,23.813,2.146,1.55,1.697,stone)
        f.box(x,-.839,23.909,1.956,.082,1.25,black)
        for l in range(7):
            angle(f,(x-.989,-.773,23.365+l*.163),(x+.989,-.773,23.365+l*.163),.09,zinc)
        f.box(x,-1.658,24.746,2.232,1.714,.199,steel)
    # Offset office blinds and two different screens above the retail signs.
    for i in range(8):
        u=4.301+i*.358
        f.box(u,2.324,18.411,.105,.641,5.761,bronze)
        f.box(u,2.662,18.459,.051,.051,5.751,rim)
    for u,w in ((-6.121,4.074),(-2.022,3.731),(.429,1.009)):
        f.box(u,1.964,19.681,w,1.008,.164,mill)
        f.box(u,2.431,19.611,w,.081,.084,nickel)
    for i in range(12):
        angle(f,(-7.976,2.213,16.854+i*.133),(-5.948,2.213,16.854+i*.133),.106,steel)
    # Split the continuous dining strip: a louvered kitchen flue, the open
    # pass counter and a much deeper bay with a pleated canvas awning.
    f.box(-2.418,2.118,7.603,1.57,1.05,3.625,mill)
    for i in range(13):
        angle(f,(-3.112,2.693,6.213+.222*i),(-1.724,2.693,6.213+.222*i),.136,zinc)
    for u in (-3.211,-1.623):
        f.box(u,2.641,7.61,.123,.169,3.703,brass)
    f.box(-5.94,2.254,8.701,5.27,1.089,.475,bottle)
    f.box(-5.94,2.749,8.416,5.262,.078,.081,strip)
    for i in range(7):
        u=-8.151+i*.727
        f.box(u,2.447,8.037,.704,.061,.682,reed if i<5 else velvet)
        f.box(u,2.495,7.736,.699,.037,.051,mill)
        f.box(u,2.493,8.063,.058,.042,.428,bronze)
        if i in (0,4,6):
            f.box(u,2.237,7.013,.47,.29,.216,cream)
    for i in range(9):
        x=1.227+i*.701
        m.quad(f.at(x,1.902,9.583),f.at(x+.706,1.902,9.583),
               f.at(x+.706,3.666,8.835),f.at(x,3.666,8.835),velvet)
        f.box(x+.35,3.635,8.707,.703,.07,.276,velvet)
        f.box(x+.35,3.679,8.589,.703,.027,.026,cream)
    for u in (1.249,4.378,7.479):
        angle(f,(u,3.604,8.811),(u,2.281,7.718),.074,zinc)
    boxes(f,2.71,2.54,6.798,2.542)
    boxes(f,6.62,2.54,6.798,1.415)

    # A boutique visible just above the parapet. Open central passage,
    # backlit jewelry cases and a rail of coats in the left display window.
    alabaster=m.mat((.59,.492,.361),.497,emit=(.444,.279,.137))
    rosewood=m.mat((.156,.062,.031),.316,.184)
    charcoal=m.mat((.029,.026,.038),.697)
    linen=m.mat((.331,.263,.193),.756)
    silk=m.mat((.373,.32,.243),.624,emit=(.077,.046,.024))
    complexion=m.mat((.234,.131,.084),.717)
    def visitor(f,x,d,z,turn,coat,h):
        # Bent elbow, jacket shoulder and hair profiles remain distinct from
        # the mannequins. Feet sit on the actual raised shop floor.
        hip=z+h*.48
        shoulder=z+h*.783
        for s in (-1,1):
            m.tube(f.at(x+s*.089,d,hip),f.at(x+s*.123,d+.048*s,z+.067),.079,charcoal,5)
            f.box(x+s*.123+turn*.034,d+s*.048,z+.043,.201,.123,.087,black)
        m.ball(f.at(x,d,(hip+shoulder)*.5),(.184,.205,(shoulder-hip)*.694),coat,8,5)
        m.ball(f.at(x+turn*.064,d,z+h-.157),(.105,.102,.145),complexion,8,5)
        m.ball(f.at(x+turn*.036,d,z+h-.113),(.118,.104,.119),charcoal,8,4)
        for s in (-1,1):
            elbow=f.at(x+turn*.083,d+s*.195,shoulder-.265)
            m.tube(f.at(x,d+s*.147,shoulder),elbow,.061,coat,6)
            m.tube(elbow,f.at(x+turn*.294,d+s*.116,shoulder-.194),.048,coat,6)

    watch.box(-1.177,2.311,.657,5.591,1.773,.186,rosewood)
    watch.box(-1.177,2.124,3.991,5.626,1.196,1.198,dark)
    watch.box(-1.177,2.495,3.342,5.519,1.107,.116,alabaster)
    watch.box(-1.177,2.773,4.496,5.496,.071,.087,nickel)
    for x in (-3.745,-2.075,-.112,1.357):
        watch.box(x,2.943,2.59,.068,.164,3.913,brass)
        watch.box(x,3.022,2.524,.024,.032,3.52,cream)
    for x in (-2.879,.644):
        watch.box(x,1.647,2.03,1.365,.142,2.501,alabaster)
        for j in range(5):
            watch.box(x+(j-2)*.266,1.735,2.08,.041,.049,2.337,copper)
        watch.box(x,2.421,1.041,1.384,.909,.588,rosewood)
        watch.box(x,2.451,1.372,1.457,.951,.098,cream)
    m.tube(watch.at(-3.576,2.186,2.909),watch.at(-2.139,2.186,2.909),.028,nickel,6)
    for u in (-3.576,-2.139):
        watch.box(u,2.186,3.139,.044,.042,.464,brass)
    for j,mat in enumerate((charcoal,linen,velvet,silk,cable)):
        u=-3.428+j*.269
        hem=1.508+decor.uniform(0,.22)
        angle(watch,(u,2.18,2.923),(u,2.18,2.783),.021,steel)
        for side in (-1,1):
            m.quad(watch.at(u-.111,2.186,2.789),watch.at(u-.084,2.186+side*.219,2.627),
                   watch.at(u-.134,2.186+side*.309,hem),watch.at(u-.142,2.186,hem+.044),mat)
        watch.box(u,2.188,(hem+2.662)*.5,.154,.437,2.662-hem,mat)
    for x in (.278,.81,1.168):
        h=decor.uniform(.24,.479)
        watch.box(x,2.473,1.403+h*.5,.288,.308,h,steel)
        watch.box(x,2.43,1.437+h,.248,.177,.107,brass)
    visitor(watch,-1.606,2.296,.752,1,linen,1.69)
    visitor(watch,-.738,2.022,.752,-1,charcoal,1.812)
    # An illuminated circular emblem, mounted flush to the shop's soffit.
    for i in range(20):
        def point(j):
            a=j*pi/10
            return watch.at(-1.179+.334*cos(a),2.757,3.99+.33*sin(a))
        m.tube(point(i),point(i+1),.029,lamp,5)
    watch.box(-1.179,2.783,3.967,.061,.058,.45,brass)
    # Replace a band of anonymous shut shop windows with individual
    # lighted fittings, boxes and patrons in front of the hotel bakery.
    hotel.box(-2.97,1.887,.514,5.789,1.68,.243,stone)
    hotel.box(-2.97,1.511,2.432,5.807,.142,3.713,rosewood)
    hotel.box(-2.917,1.926,3.889,5.966,1.381,.351,bottle)
    hotel.box(-2.917,2.627,3.812,5.978,.064,.081,lamp)
    for x,backing in ((-4.672,silk),(-2.79,alabaster),(-.988,rosewood)):
        hotel.box(x,1.624,2.293,1.672,.086,2.414,backing)
        hotel.box(x-.873,2.469,2.243,.089,.119,3.361,copper)
        hotel.box(x,2.241,1.192,1.719,.752,1.11,terrazzo)
        for i in range(3):
            z=1.738+.29*i
            hotel.box(x,2.241,z,1.747,.731,.058,brass)
            hotel.box(x,2.491,z-.054,1.617,.116,.058,strip if x==-2.79 or i==1 else brass)
            for j in range(4):
                if decor.random()<.34:
                    continue
                hotel.box(x+(j-1.5)*.361,2.259,z+.109,.282,.249,.166,
                          decor.choice((reed,velvet,silk,oxide,black)))
    visitor(hotel,-5.837,2.411,.642,1,bronze,1.742)
    # A black outer return seals the reveal where the display meets the street.
    hotel.box(-5.997,2.066,2.232,.107,1.176,3.371,dark)
    hotel.box(-.069,2.066,2.232,.107,1.176,3.371,brass)

    # The night shift is receiving stock under the bar. Keep the work
    # behind the shop threshold so the moving camera can see past the jamb.
    carton=m.mat((.318,.216,.104),.789,emit=(.033,.018,.008))
    packing=m.mat((.484,.354,.187),.537)
    jacket=m.mat((.026,.065,.084),.63)
    milk=m.mat((.443,.457,.415),.63,emit=(.163,.181,.165))
    vine=m.mat((.027,.066,.024),.548)
    moss=m.mat((.051,.113,.039),.491)
    rng=Random(311)

    def delivery_case(f,u,d,z,w,h):
        f.box(u,d,z+h*.5,w,.475,h,carton)
        f.box(u,d+.241,z+h*.5,w*.097,.011,h,packing)
        f.box(u,d,z+h+.002,w*.097,.48,.006,packing)
        f.box(u-w*.286,d+.244,z+h*.638,w*.238,.011,.092,milk)
        f.box(u+w*.331,d+.244,z+.076,w*.164,.011,.037,soot)

    def palm(f,u,d,z,height):
        f.box(u,d,z+.208,.38,.37,.416,terrazzo)
        f.box(u,d,z+.421,.416,.413,.058,steel)
        for i in range(12):
            a=i*2.398
            rise=height*rng.uniform(.69,1.)
            r=rng.uniform(.215,.489)
            stem=f.at(u+.133*cos(a),d+.133*sin(a),z+rise-.316)
            m.tube(f.at(u,d,z+.426),stem,.017,vine,4)
            tip=f.at(u+r*cos(a),d+r*sin(a),z+rise-.119)
            mid=tuple((x+y)*.5 for x,y in zip(stem,tip))
            for s in (-1,1):
                m.tri(stem,tip,(mid[0]+s*.129*sin(a),mid[1]-s*.129*cos(a),mid[2]+.107),
                      moss if i%4==0 else vine)

    floor=.868
    bar.box(-2.99,1.169,floor-.076,6.26,1.541,.163,stone)
    bar.box(-2.966,1.76,floor+.037,6.174,.124,.117,rim)
    bar.box(-4.528,.701,2.416,2.68,.154,2.964,alabaster)
    bar.box(-1.518,.697,2.462,2.846,.137,2.847,milk)
    bar.box(-2.976,1.119,3.635,6.04,.962,.264,bottle)
    bar.box(-2.976,1.56,3.496,5.949,.081,.058,strip)
    # Two flywheel pairs, handle and wire deck on the folding dolly.
    bar.box(-4.097,1.333,1.079,1.087,.661,.086,jacket)
    for u in (-4.494,-3.704):
        for d in (1.078,1.592):
            m.tube(bar.at(u,d-.037,.962),bar.at(u,d+.037,.962),.087,black,8)
    for d in (1.163,1.565):
        m.tube(bar.at(-3.561,d,1.079),bar.at(-3.423,d,1.975),.032,zinc,6)
    m.tube(bar.at(-3.423,1.146,1.975),bar.at(-3.423,1.579,1.975),.038,black,6)
    delivery_case(bar,-4.125,1.356,1.123,.836,.419)
    delivery_case(bar,-4.224,1.318,1.544,.613,.312)
    delivery_case(bar,-5.562,1.291,floor,.689,.469)
    # A worker in a dark jacket leans toward the trolley at the doorway.
    for s in (-1,1):
        foot=-2.534+s*.248
        m.tube(bar.at(foot,1.314+s*.115,.946),bar.at(-2.654,1.314+s*.097,1.717),.101,charcoal,7)
        bar.box(foot-.049,1.314+s*.115,.918,.246,.135,.091,black)
        m.tube(bar.at(-2.895,1.325+s*.189,2.086),bar.at(-3.346,1.341+s*.171,1.952),.079,jacket,7)
        m.ball(bar.at(-3.402,1.34+s*.178,1.966),(.071,.053,.051),silk,6,4)
    m.tube(bar.at(-2.65,1.321,1.655),bar.at(-2.926,1.321,2.199),.212,jacket,10)
    m.ball(bar.at(-3.012,1.31,2.356),(.138,.119,.164),complexion,9,5)
    m.ball(bar.at(-2.989,1.31,2.425),(.146,.135,.127),charcoal,9,5)
    m.ball(bar.at(-3.129,1.31,2.409),(.112,.091,.021),jacket,8,4)
    for j in range(3):
        delivery_case(bar,-.516,1.348,floor+j*.38,.684,.378)
    # The last bay is closed: nested cafe stools below the partly lowered blind.
    bar.box(4.625,1.081,.898,2.889,1.268,.164,terrazzo)
    bar.box(4.607,.717,2.419,2.831,.12,2.961,tinted)
    for i in range(11):
        u=3.429+i*.232
        bar.box(u,1.449,3.24,.218,.049,1.154,reed if i<7 else bronze)
    for u in (3.834,4.536):
        for h in (1.591,1.697,1.803):
            bar.box(u,1.287,h,.489,.381,.077,rosewood)
            for sign in (-1,1):
                angle(bar,(u+.155*sign,1.442,h),(u+.221*sign,1.443,h-.611),.032,steel)
    palm(bar,5.522,1.239,.982,1.501)
    bar.box(-1.347,.891,2.827,1.488,.076,.611,steel)
    for j in range(4):
        bar.box(-1.853+j*.317,.938,2.845,.249,.022,.453,porcelain if j!=2 else packing)

    # Fluted timber around a recessed backbar; a bartender between the
    # seated pair and their hanging lamp. The regular top row is left dark.
    bar.box(2.61,.655,8.688,5.896,.149,2.936,rosewood)
    bar.box(2.18,.728,9.033,3.994,.112,1.779,alabaster)
    for i in range(10):
        bar.box(4.316+i*.142,.825,8.729,.077,.178,2.85,copper)
    bar.box(1.868,1.129,8.462,5.731,.444,.158,black)
    bar.box(1.868,1.317,8.381,5.623,.063,.047,strip)
    visitor(bar,-.174,.762,7.242,1,charcoal,1.792)
    palm(bar,5.113,1.194,7.218,1.904)

    # The eastern office has a vacant upper suite, a partially screened
    # conference room and one occupied floor at the end of the workday.
    rear_side=offset(rear,-9.5,-9.95,-pi/2)
    for unit,u in enumerate((-5.49,-2.361,.768,3.897,7.026)):
        unit_glass(rear,u,.617,22.227,3.122,3.038,tinted if unit!=4 else office)
        if unit<3:
            for j in range(9):
                angle(rear,(u-1.494,.698,23.49-j*.161),(u+1.494,.698,23.49-j*.161),.099,steel)
    rear.box(.747,.649,20.715,15.679,.423,.213,dark)
    rear.box(1.19,.517,18.749,15.069,.252,3.199,soot)
    for i in range(7):
        u=-4.902+2.073*i
        rear.box(u,.681,18.794,2.027,.073,2.77,milk if i in (0,1,2,6) else tinted)
        rear.box(u-.999,1.646,18.855,.093,.145,3.075,nickel)
        if i in (1,2,6):
            rear.box(u,1.144,18.172,1.792,.815,.127,rosewood)
            rear.box(u-.133,1.238,18.422,.091,.061,.518,steel)
            rear.box(u-.133,1.266,18.761,.811,.112,.508,black)
            rear.box(u+.247,1.007,19.964,1.435,.173,.043,white)
    for z in (17.362,20.267):
        rear.box(.822,.907,z,15.133,1.647,.167,dark)
        rear.box(.822,1.732,z,15.317,.129,.101,zinc)
    palm(rear,-5.174,1.171,17.459,1.928)
    visitor(rear,-4.254,1.182,17.458,-1,jacket,1.721)
    for j in range(5):
        u=-7.842+j*2.116
        unit_glass(rear_side,u,.612,15.655,2.114,6.249,tinted if j in (0,1,4) else showroom)
        rear_side.box(u,.658,15.446,2.116,.307,.281,steel)

    # On the turn, close the exposed sides of the projecting dining room.
    # The copper corner has one private room and an unlit return above it.
    for face in (tower,western):
        for side in (-1,1):
            face.box(side*5.824,1.402,18.779,.172,2.024,3.182,bronze)
            face.box(side*5.822,2.468,18.634,.091,.129,2.881,brass)
        for i in range(4):
            x=-4.23+i*1.134
            face.box(x,2.389,19.452,1.087,.072,.788,fired if i<3 else reed)
            face.box(x,2.409,19.042,1.082,.103,.053,bronze)
        boxes(face,3.424,2.415,17.823,3.227)
    for i in range(4):
        x=-3.02+i*1.564
        unit_glass(tower,x,1.077,28.67,1.554,2.791,tinted)
        for j in range(8):
            angle(tower,(x-.748,1.114,29.975-j*.171),(x+.733,1.114,29.975-j*.171),.119,mill)
    for i in (0,1,3,4,6):
        u=-5.11+i*1.638
        western.box(u,1.307,25.309,.107,.417,3.059,bronze)
    western.box(.127,1.194,23.919,11.53,1.24,.244,zinc)
    palm(western,-3.505,1.379,24.044,2.123)
    palm(western,2.143,1.37,24.044,1.75)
    western.box(-.627,1.287,24.861,3.511,.672,.109,rosewood)
    for u in (-1.793,.536):
        western.box(u,1.292,24.468,.113,.526,.77,steel)
    # Close the exposed returns beneath the mountain sign. Delivery stock
    # is set on the sill, inside the service doors, clear of the road.
    showroom_face=Face(m,25.6,103.,-.304)
    for side in (-1,1):
        showroom_face.box(side*7.761,1.379,12.773,.151,1.668,3.272,steel)
    showroom_face.box(-1.15,1.026,3.798,10.211,.864,.114,dark)
    for i in range(3):
        u=-4.974+i*1.676
        unit_glass(showroom_face,u,1.541,2.372,1.656,2.818,tinted if i!=1 else office)
    showroom_face.box(3.012,1.598,1.22,5.171,.994,.242,steel)
    delivery_case(showroom_face,2.169,1.778,1.343,.851,.591)
    delivery_case(showroom_face,1.235,1.778,1.343,.851,.456)
    palm(showroom_face,4.858,1.642,1.349,2.155)

    # A cross street, viewed across the service road. The lift tower is a
    # full block beyond the near parapet, behind a much lower shop roof.
    ceramic=m.mat((.482,.516,.518),.42,.223,(.026,.035,.049),16)
    spine=m.mat((.426,.511,.559),.33,.349,(.259,.347,.424),16)
    stairlight=m.mat((.294,.36,.396),.38,.086,(.882,1.105,1.243))
    garnet=m.mat((.173,.021,.015),.381,.197)
    onyx=m.mat((.026,.032,.043),.419,.43,kind=16)
    shaft=Face(m,49.3,19.2,-.526)
    flank=offset(shaft,-4.45,-5.82,-pi/2)
    shaft.box(0,-5.82,9.57,8.9,11.64,30.26,onyx)
    shaft.box(1.249,-6.214,26.163,6.086,9.413,3.471,dark)
    shaft.box(1.248,-6.214,27.998,6.474,9.691,.226,zinc)
    # Corner stair seen through a strip of milky wire glass. Broad black
    # returns and alternate dark bays interrupt the narrow white blade.
    for face,w,split in ((shaft,8.9,5),(flank,11.64,7)):
        bay=w/split
        for i in range(split):
            u=w*(-.5+(i+.5)/split)
            unit_glass(face,u,.105,9.531,bay,30.136,tinted)
            face.box(u-bay*.5,.131,9.584,.099,.258,30.42,steel)
        for j in range(8):
            z=23.83-j*3.35
            face.box(0,.178,z,w+.089,.286,.382,onyx)
            if face is shaft and j in (1,4,7):
                face.panel(1.116,.346,z-1.643,4.562,2.779,office)
                for a in (-1,0,1):
                    face.box(1.116+a*1.53,.391,z-.479,.789,.085,.091,white)
                    face.box(1.89+a*1.53,.414,z-1.74,.079,.121,2.955,nickel)
            if face is flank and j in (2,6):
                face.panel(-1.26,.348,z-1.652,7.44,2.627,office)
                face.box(-1.217,.419,z-.417,6.943,.197,.096,cream)
        face.box(0,.196,24.399,w+.152,.398,.187,rim)
    for u,start,height,mat in ((-4.231,3.59,22.555,ceramic),(-3.561,1.274,24.833,spine),
                               (-2.185,6.717,19.391,ceramic),(-1.693,4.927,20.71,steel),
                               (3.874,.976,23.223,ceramic)):
        shaft.box(u,.523,start+height*.5,.308,1.356,height,mat)
        shaft.box(u-.147,1.182,start+height*.5,.051,.092,height,nickel)
    shaft.box(-3.112,-.432,25.303,2.59,2.52,1.586,onyx)
    shaft.box(-3.01,.238,26.174,3.149,1.974,.19,rim)
    for i in range(7):
        z=23.88-i*3.35
        shaft.box(-2.887,.503,z,.942,.936,2.994,
                  stairlight if i in (0,3,4) else glass if i==1 else spine)
        for j in range(3):
            shaft.box(-2.888,.99,z-1.236+j*1.004,1.009,.109,.058,zinc)
        shaft.box(-2.879,.673,z-1.617,1.213,1.002,.198,steel)
    # The lift overrun, a narrow aerial and a couple of low service lights.
    shaft.box(3.404,-4.022,29.566,.105,.111,3.197,mill)
    shaft.box(3.404,-4.022,31.191,.146,.154,.17,ruby)
    # The service lift behind the low roof. The occupied floor behind
    # the fire doors is warm, the maintenance level above it is unlit.
    shaft.box(2.369,.467,8.181,1.843,.831,11.531,bronze)
    for u in (1.577,3.173):
        shaft.box(u,.892,8.147,.092,.148,11.576,steel)
    for z in (6.531,9.881,13.231):
        shaft.box(2.338,.94,z,1.556,.196,.155,zinc)
        shaft.box(2.338,.928,z-.87,1.313,.119,1.329,black)
        shaft.panel(2.289,1.,z-.864,.912,1.169,cream if z==13.231 else glass)
    shaft.panel(.037,.377,12.13,2.726,2.937,showroom)
    for u in (-1.311,-.062,1.322):
        shaft.box(u,.466,12.121,.099,.246,3.091,steel)
    shaft.box(.089,.963,13.702,2.993,1.602,.221,bronze)
    shaft.box(.089,1.568,13.561,2.839,.133,.071,strip)
    for i in range(9):
        shaft.box(1.119,.403,16.901-i*.326,4.609,.463,.136,mill)
    for z in (10.449,20.494):
        flank.box(-.331,.304,z,10.747,.556,.119,steel)
        flank.panel(-3.193,.457,z+1.68,4.956,2.858,office)
        for i in range(5):
            flank.box(-5.639+1.218*i,.531,z+1.68,.094,.193,3.174,steel)

    # A two-storey corner facing the service lane. The upper office is
    # set behind the old shop beam. Its ventilation returns up the side.
    podium=Face(m,35.59,5.04,-.314)
    side=offset(podium,-4.505,-3.926,-pi/2)
    podium.box(0,-3.926,.985,9.01,7.852,13.164,onyx)
    for face,w in ((podium,9.01),(side,7.852)):
        face.panel(0,.147,2.987,w,8.609,tinted)
        face.box(0,.174,7.486,w+.189,.472,.397,mill)
        face.box(0,.379,7.686,w+.167,.088,.087,steel)
        for i in range(6):
            u=w*(i/5-.5)
            face.box(u,.253,3.163,.105,.317,8.387,dark)
            angle(face,(u,.188,7.626),(u,.188,8.644),.052,zinc)
        for z in (8.145,8.665):
            angle(face,(-w*.5,.193,z),(w*.5,.193,z),.052,zinc)
        face.box(0,.293,4.539,w,.62,.539,terrazzo)
        face.box(0,.614,4.807,w,.169,.074,zinc)
    podium.box(-1.238,-2.732,8.271,3.71,2.121,1.427,dark)
    podium.box(-1.238,-2.732,9.016,3.857,2.279,.148,zinc)
    for j in range(5):
        angle(podium,(-2.858,-1.614,7.827+j*.224),(.419,-1.614,7.827+j*.224),.126,steel)
    podium.box(2.009,-2.743,7.989,2.879,.889,.721,zinc)
    podium.box(3.136,-2.742,8.452,.651,.882,1.693,mill)
    for face,u,w in ((podium,-1.328,6.187),(side,2.193,3.302)):
        face.panel(u,.423,6.057,w,2.35,office)
        face.box(u,.58,4.984,w+.111,.442,.298,stone)
        for i in range(5):
            face.box(u+w*(i/4-.5),.528,6.109,.066,.196,2.323,rim)
    for x,w,rows in ((-3.648,1.46,5),(-1.328,3.06,13),(.981,1.472,3)):
        for i in range(rows):
            angle(podium,(x-w/2,.592,7.121-i*.117),(x+w/2,.592,7.121-i*.117),.079,steel)
    # A compressor rack, cable trays and two insulated risers.
    side.box(-1.691,.423,6.088,3.884,.583,2.301,onyx)
    for x in (-2.64,-1.31):
        side.box(x,1.057,5.788,1.167,.74,1.03,stone)
        side.box(x,1.441,5.793,.897,.058,.818,black)
        for i in range(6):
            side.box(x,1.487,5.462+i*.128,.866,.103,.052,zinc)
        angle(side,(x,1.417,5.211),(x,.526,4.645),.091,mill)
    side.box(-1.957,1.104,5.231,3.08,1.04,.096,steel)
    for x in (-.407,-.218):
        side.box(x,.866,6.223,.13,.141,4.891,steel)
        side.box(x,-.913,8.609,.147,3.694,.153,mill)
    service_loop(side,(-3.748,.812,7.308),(-.237,.812,7.512),.654,.048)

    # Small counter restaurant. The long frontage has stools and open
    # timber sliders, the short return looks straight into the kitchen.
    paper=m.mat((.593,.237,.063),.62,emit=(3.14,.742,.133))
    for face,u,w,d in ((podium,-1.194,6.534,2.558),(side,1.629,4.589,1.684)):
        face.box(u,1.03,.681,w+.14,2.217,.316,stone)
        face.box(u,.319,2.386,w,.325,3.047,bronze)
        face.panel(u,.493,2.392,w-.241,2.859,alabaster if face is podium else silk)
        face.box(u,d*.5,3.97,w+.121,d,.371,rosewood)
        face.box(u,d*.62,3.75,w,.68*d,.106,reed)
        face.box(u,d+.052,3.926,w+.144,.154,.164,brass)
        for x in (u-w*.49,u+w*.49):
            face.box(x,d*.574,2.319,.251,d*.965,3.376,bronze)
            angle(face,(x,.499,4.813),(x,d,4.076),.075,steel)
        for i in range(4):
            x=u+(i-1.5)*w*.228
            face.box(x,.917,3.67,.66,.207,.078,strip)
            face.box(x,.849,2.008,.956,.493,.082,rosewood)
            for j in range(3):
                h=.187+.064*((i+j)%3)
                face.box(x+.212*(j-1),.918,2.041+h*.5,.127,.117,h,
                         (bottle,porcelain,steel)[(i+j)%3])
    podium.box(-1.154,1.629,1.325,5.942,.541,.976,rosewood)
    podium.box(-1.154,1.645,1.819,6.073,.679,.092,reed)
    podium.box(-1.154,1.958,1.782,6.106,.056,.076,strip)
    podium.box(-1.154,2.336,.871,6.385,.906,.168,mill)
    visitor(podium,-.718,1.286,.837,-1,linen,1.763)
    for x,lean,coat in ((-3.221,1,jacket),(-2.368,-1,velvet),(.653,-1,charcoal)):
        podium.box(x,2.252,1.211,.191,.205,.549,steel)
        podium.box(x,2.252,1.493,.421,.411,.096,rosewood)
        m.ball(podium.at(x,2.241,1.854),(.253,.186,.416),coat,7,4)
        m.ball(podium.at(x+.106*lean,2.153,2.352),(.136,.156,.179),charcoal,7,4)
        for s in (-1,1):
            m.tube(podium.at(x+s*.227,2.211,2.02),podium.at(x+s*.298,1.884,1.909),.079,coat,5)
    # Hand-split cotton panels hang a little unevenly under the brass rail.
    # Keep the service gap open. Only the end panels have a woven stripe.
    podium.box(-1.224,2.333,3.615,6.424,.054,.059,nickel)
    for j in (0,1,2,3,4,6,7,8):
        x=-4.278+j*.692
        hem=2.856+.087*sin(j*2.23)
        for a in (-1,1):
            m.quad(podium.at(x+.317,2.274,hem-.041),podium.at(x+.317+a*.317,2.343,hem),
                   podium.at(x+.317+a*.317,2.335,3.642),podium.at(x+.317,2.328,3.642),
                   garnet if a>0 else velvet)
        if j in (0,4,8):
            podium.box(x+.339,2.354,hem+.096,.632,.024,.052,reed)
    for face,x,d,z in ((podium,1.649,2.496,3.002),(side,3.169,1.704,2.961),
                       (side,.116,1.704,3.211)):
        face.box(x,d,(3.839+z)*.5,.034,.041,3.839-z,steel)
        m.ball(face.at(x,d,z),(.264,.251,.501),paper,9,6)
        for dz in (-.449,.449):
            face.box(x,d,z+dz,.249,.245,.073,black)
        for dz in (-.28,.273):
            face.box(x,d+.212,z+dz,.232,.049,.029,bronze)
    side.box(1.615,1.255,1.279,4.541,.63,.876,terrazzo)
    side.box(1.615,1.263,1.744,4.634,.71,.097,nickel)
    for i in range(6):
        side.box(-.438+i*.794,1.422,2.746,.072,.115,2.051,rosewood)
    side.panel(1.589,.646,3.045,3.818,.775,cream)
    for i in range(8):
        side.box(.048+i*.402,.681,3.031,.284,.067,.492,reed if i!=6 else velvet)
    # The shutters of the adjacent tenancy are down. Its rain gutter,
    # service entry, and return wall sit behind the projecting eaves.
    for face,u,w in ((side,-2.296,3.142),(podium,3.302,2.107)):
        face.box(u,.304,2.399,w,.473,3.573,onyx)
        for j in range(15):
            face.box(u,.588,1.084+j*.184,w-.413,.086,.158,mill)
        face.box(u,.724,3.989,w+.121,.743,.402,terrazzo)
        face.box(u,1.092,3.903,w+.11,.064,.081,steel)
        face.box(u+w*.415,.693,2.383,.122,.137,3.92,zinc)
    boxes(side,-1.907,.978,1.101,2.127)
    side.box(-1.907,.803,.789,2.383,.995,.293,stone)
    podium.box(2.408,1.207,.613,.851,.963,.407,stone)
    palm(podium,2.408,1.357,.81,1.837)

    # Reverse the light direction at the boutique opposite. The recess
    # below the small blue sign is a staffed fitting counter. A planted
    # divider and a half-drawn grille conceal the unused end of the bay.
    watch.box(4.397,1.489,.861,4.349,1.367,.175,stone)
    watch.box(4.397,1.421,3.318,4.473,1.626,.207,bronze)
    watch.box(4.397,2.237,3.224,4.483,.107,.094,nickel)
    watch.panel(3.898,.807,2.097,3.116,2.199,alabaster)
    for u in (2.349,4.699,5.677,6.464):
        watch.box(u,1.917,2.114,.092,.227,2.36,brass)
        watch.box(u,2.044,2.114,.035,.052,2.334,rim)
    watch.box(3.618,1.798,1.384,2.327,.547,.872,bronze)
    watch.box(3.618,1.798,1.866,2.349,.579,.117,reed)
    watch.box(3.618,2.083,1.817,2.287,.025,.041,strip)
    watch.box(4.263,1.847,2.046,.104,.153,.319,steel)
    watch.box(4.263,1.829,2.239,.519,.098,.319,black)
    visitor(watch,3.171,1.266,.957,1,bottle,1.664)
    watch.box(5.557,1.111,2.142,1.602,.444,2.316,onyx)
    for i in range(9):
        watch.box(5.552,1.744,3.107-i*.115,1.576,.191,.083,steel)
    palm(watch,5.146,1.604,.947,1.492)
    for u in (2.893,4.365):
        watch.box(u,1.413,3.19,.579,.217,.039,white)

    # The centre upstairs shelving used to read as three bare strips.
    # Vary the stock by shelf and expose a shadow behind the hung display.
    for x,z,h,finish in ((-.91,7.238,.288,velvet),(-.371,7.238,.254,reed),
                         (-.132,7.801,.294,brass),(-.701,8.364,.327,bottle)):
        watch.box(x,1.093,z+h/2,.347,.167,h,finish)
        watch.box(x,1.19,z+h*.661,.104,.032,.055,nickel)
        for s in (-1,1):
            angle(watch,(x+s*.127,1.121,z+h),(x,1.121,z+h+.134),.029,bronze)
    watch.box(2.847,.645,8.269,3.389,.119,2.103,rosewood)
    watch.panel(2.537,.713,8.308,2.582,1.892,silk)
    watch.box(2.612,1.039,8.872,2.801,.073,.068,nickel)
    for u in (1.695,2.836,3.428):
        watch.box(u,1.04,8.58,.036,.046,.549,copper)
        watch.box(u,1.04,8.273,.335,.317,.176,brass)
        watch.box(u,1.04,8.173,.298,.277,.037,strip)
    # A smaller service stair runs behind the curved entrance. Treads
    # and handrail ends are visible between the brass mullions.
    for j in range(8):
        a=(j-7.5)*pi/16
        face=offset(watch,-7.656+2.53*sin(a),2.53*cos(a),a)
        for base in (2.791,9.391):
            z=base+j*.168
            face.box(0,-.238,z,.512,.731,.124,bronze)
            face.box(0,.147,z+.051,.529,.056,.052,cream)
            angle(face,(-.261,.144,z+.961),(.261,.145,z+1.129),.056,rim)
            face.box(-.224,.164,z+.543,.044,.052,.916,nickel)

    # Two isolated streetlights viewed down the gap. Their poles start at
    # the lower street, well off the viaduct, not on the motorway shoulder.
    for x,y,h in ((26.317,-.47,5.917),(39.41,14.027,5.122)):
        m.tube((x,y,-5.63),(x,y,h),.083,steel,7)
        m.tube((x,y,h-.217),(x+1.21,y-.303,h+.341),.061,zinc,6)
        m.box((x+1.35,y-.329,h+.34),(.723,.332,.138),mill,-.246)
        m.box((x+1.35,y-.329,h+.259),(.588,.289,.048),white,-.246)
        m.box((x,y,2.531),(.319,.296,.622),black)
        m.box((x,y-.158,2.63),(.163,.039,.115),scarlet)

    # A radio plant above the narrow dark tower. The front riser changes
    # depth at the mechanical floor and clears the existing lift overrun.
    # A rail and a short array of antennas stand in silhouette on the bend.
    mast,west=beyond[189]
    mast.box(-4.39,.473,41.75,2.43,.811,52.6,dark)
    mast.box(-5.57,.936,41.75,.17,.23,52.6,zinc)
    mast.box(-3.24,.937,41.75,.146,.235,52.6,steel)
    for j in range(15):
        z=66.224-j*FLOOR
        mast.box(-4.39,.893,z,1.87,.129,1.31,black)
        if j in (0,4,5,10):
            mast.panel(-4.613,.97,z,1.137,.874,cream if j==5 else silk)
        for i in range(3):
            angle(mast,(-5.39,1.013,z-.489+.38*i),(-3.39,1.013,z-.489+.38*i),.074,mill)
    mast.box(-2.731,-3.09,71.74,6.74,5.28,7.34,dark)
    mast.box(-2.731,-3.09,75.471,7.04,5.57,.237,zinc)
    mast.box(2.39,-2.71,69.739,3.52,4.49,3.382,steel)
    mast.box(2.39,-2.71,71.462,3.69,4.603,.191,zinc)
    for f,span in ((offset(mast,-2.731,-.45,0),6.74),
                   (offset(mast,-6.101,-3.09,-pi/2),5.28)):
        f.box(0,.058,72.264,span-.53,.14,4.825,black)
        for j in range(12):
            angle(f,(-span/2,.286,70.12+.39*j),(span/2,.286,70.12+.39*j),.157,steel)
        for x in (-.47,0,.47):
            f.box(span*x,.267,72.028,.161,.321,5.24,mill)
    for u,h in ((-5.03,7.19),(-1.29,4.87)):
        mast.box(u,-2.67,75.58+h*.5,.158,.172,h,zinc)
        for i in (-1,1):
            angle(mast,(u,-2.67,77.469),(u+.89*i,-1.64,75.58),.084,steel)
            mast.box(u+.354*i,-2.67,74.25+h,.213,.282,1.912,steel)
        mast.box(u,-2.67,74.541+h,.994,.164,.106,steel)
    service_loop(mast,(-5.03,-2.67,78.57),(-1.29,-2.67,78.19),1.337,.054)
    mast.box(-5.03,-2.67,82.891,.212,.192,.241,ruby)
    # A lit studio wraps the corner below the vacant upper floor. The
    # honeycomb screens on the stair side hide the glazing behind them.
    for face,u,span in ((mast,-1.469,10.83),(west,6.94,8.02)):
        face.box(u,.242,59.73,span,.396,3.143,black)
        face.panel(u,.458,59.74,span-.18,2.744,office)
        for j in range(6):
            face.box(u+span*(j/5-.5),.561,59.74,.126,.25,3.111,zinc)
        face.box(u,.477,58.213,span,.651,.212,steel)
        face.panel(u,.177,56.365,span,3.066,tinted)

    # The nearer block has shuttered meeting rooms above the mountain
    # sign. The bright corner stops at the divider, not at a floor slab.
    east,flank=beyond[135]
    for face,u,w in ((flank,3.42,11.98),(east,-5.17,6.45)):
        face.box(u,.221,42.016,w,.43,3.278,bronze)
        face.panel(u,.45,42.21,w-.163,2.39,tinted)
        for j in range(7):
            face.box(u,.524,41.19+j*.327,w,.239,.097,mill)
        face.panel(u,.196,45.343,w,2.96,office if face is flank else showroom)
        for i in range(7):
            face.box(u+w*(i/6-.5),.28,45.343,.113,.329,3.16,steel)
        face.box(u,.25,46.928,w+.299,.754,.249,zinc)
    east.box(-4.473,-2.56,49.163,6.439,4.287,4.13,steel)
    east.box(-4.473,-2.56,51.311,6.739,4.577,.197,zinc)
    for i in range(5):
        east.box(-4.473,-.332,48.12+.566*i,6.211,.297,.29,black)
    for x,h in ((-6.72,3.194),(-4.37,1.62)):
        east.box(x,-3.2,51.368+h*.5,.914,1.18,h,mill)
        east.box(x,-3.2,51.398+h,1.139,1.398,.178,zinc)

    # Banquet hall on the inside edge of the distant skyline. A fire
    # stair runs along the concrete return. The stair meets alternate
    # exits and is carried on crossbeams fixed into each floor slab.
    hall,escape=beyond[196]
    hall.box(-6.94,-3.29,54.19,8.78,5.683,4.148,bronze)
    hall.box(-6.94,-3.29,56.36,9.273,6.069,.214,steel)
    hall.panel(-6.94,-.439,54.34,8.44,2.57,panes[1])
    for i in range(8):
        hall.box(-11.143+1.2*i,-.339,54.3,.091,.171,3.33,steel)
    hall.box(-6.94,-.286,55.92,8.771,.173,.119,strip)
    for u in (-4.19,2.21):
        escape.box(u,2.025,25.86,.184,.224,54.917,zinc)
    escape.box(-.99,.401,26.932,6.61,.447,55.79,dark)
    escape.box(-.99,-.606,53.374,6.61,1.744,2.886,dark)
    for j in range(17):
        level=52.12-(16-j)*FLOOR
        sign=(-1 if j%2 else 1)
        u=-.99-2.632*sign
        escape.box(u,1.353,level-.116,1.422,1.641,.228,mill)
        escape.box(u,2.151,level+.521,1.37,.151,1.04,steel)
        escape.box(u,.686,level+1.097,1.167,.114,2.211,black)
        if j%3!=1:
            escape.panel(u,.758,level+1.566,.612,.549,silk if j%4 else cream)
            escape.box(u,.894,level+2.254,.682,.313,.117,strip if j%4 else white)
        if j==16:
            break
        x0=-.99-1.939*sign
        x1=-.99+1.939*sign
        for out in (.86,2.07):
            angle(escape,(x0,out,level-.174),(x1,out,level+FLOOR-.174),.257,mill)
        for i in range(17):
            x=x0+(x1-x0)*i/17
            end=x+.247*sign
            z=level+FLOOR*(i+1)/17
            m.quad(escape.at(x,.859,z),escape.at(end,.859,z),
                   escape.at(end,2.074,z),escape.at(x,2.074,z),zinc)
            if i%4==0:
                angle(escape,(x,2.081,z-.286),(x,2.081,z+.973),.072,zinc)
        for dz in (.61,1.14):
            angle(escape,(x0,2.109,level+dz),(x1,2.109,level+FLOOR+dz),.062,rim)
        angle(escape,(u,.458,level-1.076),(u,2.122,level-.181),.158,steel)
    # Floor-by-floor use, including an entire vacant office under the
    # restaurant. The plant floor has louvers instead of glowing windows.
    for z,w,u in ((47.05,10.63,-6.93),(40.45,15.81,4.23),(27.25,20.73,.44)):
        hall.panel(u,.392,z,w,2.677,tinted)
        if z==40.45:
            for i in range(8):
                hall.box(u,.573,z-1.093+.312*i,w,.302,.139,mill)
    hall.box(-5.99,.557,50.162,12.193,.386,2.747,black)
    hall.panel(-5.99,.758,50.324,11.719,2.106,showroom)
    for j in range(8):
        hall.box(-11.89+1.677*j,.919,50.23,.137,.251,2.633,brass)

    # A late-opening counter on the narrow frontage after the white
    # hanging sign. The adjacent closed bay has a lowered metal shutter.
    shop,return_wall=beyond[178]
    shop.box(-1.41,.642,7.176,9.98,.497,3.177,black)
    shop.box(-1.41,1.652,5.633,9.99,2.561,.27,bronze)
    shop.box(-1.41,1.709,8.713,10.21,2.727,.312,zinc)
    shop.box(-1.41,1.953,8.497,9.921,1.671,.117,silk)
    shop.panel(-3.296,.923,7.131,5.803,2.683,cream)
    for i in range(14):
        shop.box(1.64,1.829,5.849+.192*i,3.447,.136,.177,mill)
    for u in (-6.21,-.24,3.41):
        shop.box(u,1.738,7.135,.24,2.213,2.99,steel)
    shop.box(-3.28,1.651,6.713,5.792,.531,.15,rosewood)
    shop.box(-3.28,1.623,6.152,5.66,.432,1.078,fired)
    for u in (-5.92,-3.216,-1.247):
        shop.box(u,1.989,8.154,.041,.035,.759,steel)
        shop.box(u,1.989,7.777,.489,.402,.237,lamp)
    visitor(shop,-4.813,2.252,5.784,1,velvet,1.686)
    visitor(shop,-4.15,2.335,5.784,-1,charcoal,1.801)
    visitor(shop,-1.942,1.243,5.784,-1,linen,1.741)
    boxes(shop,-3.316,2.817,5.991,5.447)
    shop.box(-3.316,2.827,6.986,5.823,.094,.098,brass)
    for x in (-5.927,-3.028,-.74):
        shop.box(x,2.823,6.397,.079,.088,1.162,steel)
    for f,u,w in ((shop,.11,13.294),(return_wall,2.249,8.34)):
        f.panel(u,.441,12.167,w,2.81,tinted)
        f.box(u,.506,13.661,w+.35,.477,.241,steel)
        f.panel(u,.442,15.249,w,2.564,office)
        for i in range(5):
            f.box(u+w*(i/4-.5),.513,15.284,.161,.318,2.801,dark)

    # In the gap above the hanging pharmacy sign, the communications
    # building steps from a dark service core into a staffed control room.
    # Carry the ceiling and its bank of lights around the outside corner.
    monitor=m.mat((.17,.21,.22),.43,.17,emit=(.091,.176,.219))
    for face,u,w in ((mast,-.26,12.94),(west,4.74,12.41)):
        face.box(u,.331,65.938,w,.463,3.463,dark)
        face.panel(u,.584,65.861,w-.23,2.718,office)
        face.box(u,.686,64.769,w,.301,.548,mill)
        face.box(u,.598,67.456,w+.17,.616,.211,zinc)
        face.panel(u,.925,67.422,w-.23,.072,rim)
        for j in range(7):
            x=u+w*(j/7-.5)
            face.box(x,.672,65.972,.125,.18,3.071,steel)
            if j in ((0,1,4) if face is mast else (2,5,6)):
                face.box(x+w/14,.694,67.116,w/7-.18,.136,.103,stairlight)
            if j in ((2,5) if face is mast else (3,4)):
                drop=1.91 if j==3 else 1.24
                face.panel(x+w/14,.602,67.21-drop/2,w/7-.14,drop,mill)
                face.box(x+w/14,.638,67.21-drop,w/7-.12,.101,.091,zinc)
        if face is west:
            # Blue light from two of the consoles. An unlit monitor and
            # low equipment cabinets separate the pools of light.
            for j in range(3):
                face.panel(u+3.216+j*.95,.645,65.42,.767,.446,
                           monitor if j!=1 else black)
    # A wall-mounted ladder and landing on the west side of the roof
    # plant stay above the parapet and clear the twin antenna supports.
    service_wall=offset(mast,-6.101,-3.09,-pi/2)
    for x in (-2.31,-1.645):
        service_wall.box(x,.39,72.472,.092,.094,9.03,zinc)
        for z in (69.21,72.58,75.38):
            service_wall.box(x,.18,z,.093,.411,.13,steel)
    for j in range(21):
        service_wall.box(-1.978,.39,68.36+.354*j,.681,.101,.077,rim)
    service_wall.box(-1.978,.44,75.617,1.819,1.036,.159,steel)
    for x in (-2.827,-1.129):
        service_wall.box(x,.915,76.133,.094,.095,1.137,zinc)
    service_wall.box(-1.978,.915,76.737,1.814,.127,.102,zinc)
    for x in (-2.844,-1.138):
        service_wall.box(x,.901,76.136,.077,.243,.991,mill)
    # Glimpses of the restaurant at the top of the adjacent building.
    # Warm pendants hang behind the parapet, beneath a shaded canopy.
    hall.box(-6.963,-.281,54.651,8.869,.238,.145,bronze)
    hall.box(-6.963,-.136,54.513,8.869,.538,.089,cream)
    for j in (0,1,3,4,5):
        x=-10.478+1.345*j
        h=.63 if j<3 else .88
        hall.box(x,-.073,54.478-h/2,.043,.041,h,steel)
        hall.box(x,-.073,54.478-h,.361,.284,.238,cream)
        hall.box(x,-.073,54.337-h,.247,.175,.066,lamp)
    hall.box(-6.932,-.168,53.066,8.79,.46,.534,bronze)
    hall.box(-6.932,.023,53.357,8.79,.118,.092,brass)
    for x in (-10.987,-9.838,-6.29,-5.472):
        hall.box(x,-.218,53.614,.274,.198,.432,black)
        hall.box(x,-.218,53.909,.179,.147,.196,mill)

    # Looking up through the hotel windows, the first thing visible is the
    # ceiling. The downlights sit in two recessed coffers, with the darker
    # centre left free for the existing screen and the stair entrance.
    lantern=m.mat((.51,.283,.109),.46,emit=(2.04,.672,.176))
    paper=m.mat((.59,.44,.301),.68,emit=(.379,.197,.085))
    def hanging_light(face,x,d,ceiling,drop,width,light):
        face.box(x,d,ceiling-drop*.5,.024,.024,drop,black)
        z=ceiling-drop
        face.box(x,d,z-.048,width+.05,width+.05,.102,rosewood)
        face.box(x,d,z-.227,width,width,.261,light)
        face.box(x,d,z-.365,width+.021,width+.021,.031,brass)

    for x,width in ((-3.041,4.877),(3.443,4.102)):
        hotel.box(x,1.231,11.488,width,1.267,.115,rosewood)
        hotel.box(x,1.793,11.398,width,.112,.096,copper)
        hotel.box(x,1.667,11.413,width-.244,.122,.043,strip)
    # A timber alcove cuts the first two sofa bays off from the lobby.
    # Backlit paper behind the server, with a small inset textile.
    shoji=m.mat((.59,.46,.33),.73,emit=(.73,.393,.19))
    hotel.box(-3.108,.611,10.32,4.871,.071,2.14,rosewood)
    for x,art in ((-4.063,velvet),(-2.134,bronze)):
        hotel.box(x,.685,10.354,1.895,.093,2.037,shoji)
        for u in (-.72,-.48,.48,.72):
            hotel.box(x+u,.743,10.354,.025,.031,2.03,rosewood)
        for z in (9.826,10.339,10.852):
            hotel.box(x,.743,z,1.895,.031,.022,rosewood)
        hotel.box(x+.224,.772,10.718,.241,.031,.776,art)
        hotel.box(x+.224,.791,10.329,.281,.021,.039,brass)
        hanging_light(hotel,x+.391,1.832,11.421,.427,.282,lantern)
    for j in range(6):
        hotel.box(-5.376+.084*j,2.169,10.168,.041,.135,2.37,bronze)
    hotel.box(-4.175,2.067,9.685,1.339,.309,.088,brass)
    hotel.box(-4.176,2.067,9.319,.511,.296,.648,dark)
    hotel.box(-4.281,2.067,9.843,.252,.181,.222,milk)
    # An arriving guest at the end of the reception counter. The receptionist
    # is already modelled in the gallery, behind the existing desk return.
    hotel.box(2.572,.664,10.329,2.218,.126,2.184,paper)
    hotel.box(2.086,2.022,9.485,1.293,.361,1.003,rosewood)
    hotel.box(2.086,2.036,10.021,1.338,.403,.097,brass)
    hotel.box(2.086,2.211,9.947,1.212,.02,.034,strip)
    hotel.box(1.789,1.947,10.207,.119,.149,.347,steel)
    hotel.box(1.789,1.943,10.441,.532,.124,.328,black)
    visitor(hotel,4.511,1.914,9.003,-1,velvet,1.609)
    hanging_light(hotel,2.556,1.808,11.431,.282,.44,cream)
    # The glazed bakery front has a half-drawn screen on its end bay.
    hotel.box(-4.83,2.479,3.478,1.703,.234,.18,copper)
    for j in range(6):
        hotel.box(-4.83,2.494,3.341-.14*j,1.662,.109,.123,reed)
    hotel.box(-4.83,2.507,2.523,1.679,.125,.079,bronze)
    for x in (-3.032,-2.498,-1.128):
        hotel.box(x,1.697,3.249,.342,.047,.394,velvet if x>-2.9 else cream)
        hotel.box(x,1.735,3.126,.289,.029,.08,silk)

    # The late bar wraps around the corner. Set the users of the counter
    # in front of the backlit bottle rack and behind the brass sill. The
    # end windows look past the service lift into a darker room.
    return_bar=offset(crown,-5.461,-5.14,-pi/2)
    for side,face in enumerate((crown,return_bar)):
        x=-.34 if side==0 else .53
        span=9.808 if side==0 else 8.764
        face.box(x,.728,31.677,span,1.187,.21,bronze)
        face.box(x,.749,34.397,span,1.252,.119,black)
        face.box(x,1.389,34.388,span,.08,.118,brass)
        face.box(x,1.221,34.303,span-.115,.122,.061,gold)
        face.box(x,1.281,32.029,span,.105,.587,bronze)
        face.box(x,1.247,32.516,span,.226,.114,rosewood)
        face.box(x,1.392,32.503,span,.087,.052,strip)
        for i in range(7):
            face.box(x+span*(i/6-.5),1.311,33.071,.071,.119,2.536,brass)
        for sign in (-1,1):
            face.box(x+sign*(span*.5-.041),.695,33.038,.083,1.194,2.616,bronze)
        for j in ((0,1,3,4) if not side else (2,3,5)):
            u=x+span*((j+.5)/6-.5)
            face.box(u,.347,33.047,span/6-.03,.074,2.347,paper if j!=3 else cream)
            face.box(u,.448,33.748,span/6-.069,.152,.096,rosewood)
            hanging_light(face,u+.071,.931,34.329,.249 if j!=3 else .464,.352,lantern)
            if j not in (0,4):
                continue
            face.box(u,.484,33.113,1.224,.199,.068,rosewood)
            for k in range(5):
                a=u+(k-2)*.203
                h=(.34,.241,.169,.311,.218)[k]
                face.box(a,.499,33.147+h*.5,.106,.112,h,bottle if k%2 else bronze)
                face.box(a,.499,33.19+h,.053,.054,.086,bottle)
    visitor(crown,-3.387,.773,31.783,1,charcoal,1.78)
    visitor(crown,-2.605,.758,31.783,-1,jacket,1.663)
    visitor(return_bar,1.273,.814,31.783,1,charcoal,1.748)
    # The opposite office is still working. A frosted return and a lowered
    # steel blind interrupt the otherwise identical dark windows.
    tower.box(-2.348,1.092,25.292,4.608,.102,2.52,milk)
    tower.box(-2.348,1.226,25.247,4.626,.177,.148,steel)
    for u in (-4.641,-3.107,-1.591,-.053):
        tower.box(u,1.194,25.314,.116,.219,2.732,bronze)
    for j in range(7):
        tower.box(-3.854,1.278,26.443-j*.18,1.396,.119,.146,mill)
    tower.box(-1.592,1.304,24.593,2.971,.315,.523,black)
    for u in (-2.549,-.577):
        tower.box(u,1.209,25.097,.107,.064,.484,steel)
        tower.box(u,1.214,25.439,.734,.137,.439,dark)

    # Last glimpse under the whisky sign. Move the loading bay away from
    # the same luminous blank wall as the bar. The open industrial rack
    # and cartons are clear of the worker's path and dolly handles.
    bar.box(-1.444,.813,2.211,2.654,.063,2.508,steel)
    for i in range(7):
        bar.box(-1.44,.859,1.436+i*.256,2.689,.062,.166,mill)
    bar.box(-4.211,1.47,3.323,3.21,.246,.168,steel)
    bar.box(-4.211,1.461,3.22,2.996,.217,.063,white)
    for u in (-5.742,-4.776):
        bar.box(u,1.613,2.122,.057,.069,2.438,bottle)
    for j in range(4):
        bar.box(-5.259,1.251,1.461+.559*j,1.046,.699,.077,jacket)
    for i,(x,j) in enumerate(((-5.471,0),(-5.043,0),(-5.061,1),(-5.367,2))):
        bar.box(x,1.174,1.665+.559*j,.386,.386,.33,milk if i==2 else carton)
        bar.box(x,1.375,1.664+.559*j,.058,.02,.331,packing)
    bar.box(-2.224,1.558,3.186,.693,.136,.254,mint)
    # A valance above the delivery door is tucked between the two service
    # piers. Its end panels are rolled back, exposing the pale lining.
    for j in range(4):
        u=-4.515+j*1.217
        mat=velvet if j!=2 else garnet
        m.quad(bar.at(u-.609,1.26,4.19),bar.at(u+.609,1.26,4.19),
               bar.at(u+.609,2.311,3.679),bar.at(u-.609,2.311,3.679),mat)
        bar.box(u,2.327,3.574,1.208,.05,.212,mat)
        bar.box(u,2.334,3.489,1.208,.061,.033,cream)

    # Three separate tenants under the bank. The tea room's last two
    # customers sit just behind the pane. Leave the right end unoccupied.
    def seated(f,x,d,z,turn,coat):
        f.box(x,d,z+.455,.464,.462,.131,rosewood)
        f.box(x-.197*turn,d,z+.779,.094,.47,.634,bronze)
        # One guest leans over a teacup. The other sits back, a hand
        # propped against one cheek. Break the previous mirrored outline.
        dx=.097 if turn>0 else .029
        for s in (-1,1):
            f.box(x+.167*s,d,z+.214,.046,.374,.432,steel)
            elbow=f.at(x+.184*turn,d+.157*s,z+.803)
            wrist=f.at(x+.326*turn,d+.12*s,z+.891)
            if turn<0:
                elbow=f.at(x-.241,d+.144*s,z+.806)
                wrist=f.at(x-.116,d+.081*s,z+1.137) if s>0 else f.at(x-.12,d-.111,z+.575)
            m.tube(f.at(x+dx,d+.134*s,z+1.019),elbow,.066,coat,6)
            m.tube(elbow,wrist,.049,coat,5)
        m.ball(f.at(x+dx*.45,d,z+.802),(.159,.184,.333),coat,9,6)
        m.ball(f.at(x+dx,d,z+1.117),(.082,.076,.127),complexion,7,4)
        m.ball(f.at(x+dx*1.25+.049*turn,d,z+1.237),(.113,.109,.149),complexion,8,5)
        m.ball(f.at(x+dx*1.2,d,z+1.297),(.114,.119,.121),charcoal,8,4)
        if turn<0:
            m.ball(f.at(x+.103,d,z+1.255),(.086,.101,.101),charcoal,7,4)
    hotel.box(-4.157,1.317,6.997,2.322,.077,1.747,paper)
    hotel.box(-4.167,1.81,6.521,.809,.613,.098,rosewood)
    hotel.box(-4.167,1.81,6.132,.114,.359,.699,brass)
    seated(hotel,-4.818,1.834,5.777,1,charcoal)
    seated(hotel,-3.514,1.831,5.777,-1,garnet)
    for x in (-4.371,-3.952):
        hotel.box(x,1.827,6.646,.129,.128,.144,cream)
    hanging_light(hotel,-4.114,1.977,7.89,.272,.317,lantern)
    hotel.box(-4.083,2.31,6.006,2.973,.148,.497,tinted)
    hotel.box(-4.083,2.316,6.281,2.973,.181,.063,brass)
    for x in (-5.521,-2.902,-1.39):
        hotel.box(x,2.266,6.812,.11,.235,2.222,bronze)
    # Dressed linen drapes over the vacant booth. The corner drape has
    # been pulled to the right so it clears the two patrons.
    for i in range(12):
        x=-2.899+.12*i
        hotel.box(x,2.125+.044*(i%2),7.197,.131,.077,1.453,silk if i%2 else linen)
    hotel.box(1.861,1.116,6.883,2.711,.116,1.975,tinted)
    for i in range(5):
        hotel.box(2.475,1.241,7.862-.143*i,1.379,.133,.104,mill)

    # On the pavement the bakery is closing up. The last shelves hold
    # uneven stacks of cartons and the cashier stands in the door recess.
    hotel.box(-.974,2.387,3.557,1.688,.254,.241,mill)
    for i in range(6):
        hotel.box(-.974,2.517,3.385-i*.112,1.68,.134,.089,steel)
    for j,n in enumerate((2,1,3)):
        for i in range(n):
            hotel.box(-1.539+j*.51,2.354,2.452+i*.168,.419,.334,.16,
                      carton if j!=1 else packing)
    hotel.box(-2.728,2.212,3.633,1.582,.558,.124,rosewood)
    hanging_light(hotel,-3.211,2.219,3.564,.221,.249,lantern)
    hotel.box(-2.362,1.735,3.036,.58,.077,.781,bottle)
    for i,width in enumerate((.309,.412,.419,.299)):
        hotel.box(-2.382,1.777,3.217-.107*i,width,.026,.034,milk)
    # The near jamb slides past the attendant, revealing the darker hall.
    hotel.box(1.684,1.729,.581,3.407,1.953,.143,stone)
    hotel.box(1.716,1.584,2.42,3.44,.24,3.523,charcoal)
    hotel.box(1.207,1.74,2.161,1.963,.093,2.896,paper)
    hotel.box(1.207,1.78,3.45,1.921,.228,.249,bronze)
    for x in (.102,2.286,3.431):
        hotel.box(x,2.425,2.404,.091,.158,3.559,brass)
    for x in (1.93,2.976):
        hotel.box(x,2.397,2.061,.98,.086,2.804,tinted)
        hotel.box(x-.463,2.448,2.113,.054,.052,2.863,rim)
        hotel.box(x-.244,2.505,1.891,.057,.093,.797,brass)
    hotel.box(1.73,2.216,4.045,3.411,.818,.264,rosewood)
    hotel.box(.812,2.244,3.882,.827,.249,.072,strip)
    visitor(hotel,.667,2.096,.659,1,bottle,1.769)
    hotel.box(1.019,2.19,1.476,.316,.234,.464,carton)
    # Old track brackets retain a mineral stain below the projecting sill.
    for x in (-4.88,-2.16,.164,2.537):
        angle(hotel,(x,1.313,5.121),(x,2.417,5.56),.095,mill)
        for j in range(3):
            u=x+.083*j
            m.quad(hotel.at(u,1.46,5.58),hotel.at(u+.054,1.46,5.58),
                   hotel.at(u+.043,1.46,5.318+.066*j),hotel.at(u+.022,1.46,5.223+.06*j),runoff)
    hotel.box(-2.727,1.34,5.301,5.753,.218,.569,plaster)
    hotel.box(-2.737,1.514,5.557,5.816,.391,.082,zinc)

    # String instruments in the narrow return below the restaurant. This
    # section becomes visible only after passing the projecting shop sign.
    music=offset(hotel,-6.356,-6.91,-pi/2)
    music.box(1.562,.682,6.528,6.644,.349,3.472,bottle)
    music.box(2.179,.915,6.662,5.133,.116,2.741,silk)
    music.box(1.535,1.276,8.071,6.753,1.237,.229,bronze)
    music.box(1.541,1.317,5.386,6.746,1.195,.913,rosewood)
    music.box(1.547,1.469,5.868,6.784,.986,.127,brass)
    music.box(2.294,1.636,7.932,4.426,.104,.092,strip)
    for x in (-1.803,-.333,2.742,4.85):
        music.box(x,1.823,6.735,.086,.097,2.768,bronze)
    # Pegboard, felt supports and staggered acoustic bodies.
    music.box(1.172,1.087,7.444,2.894,.199,.166,rosewood)
    for i,(x,finish) in enumerate(((.184,brass),(.779,fired),(1.504,velvet),(2.252,rosewood))):
        z=6.241+.163*(i%2)
        music.box(x,1.211,z+.936,.085,.126,1.166,black)
        music.box(x,1.235,z+1.429,.164,.186,.174,finish)
        for dz,width in ((.194,.24),(.489,.17)):
            m.ball(music.at(x,1.36,z+dz),(.123,width,.229),finish,8,5)
        m.ball(music.at(x,1.486,z+.384),(.027,.082,.085),black,7,4)
        music.box(x,1.554,z+.216,.19,.039,.053,cream)
        music.box(x+.157,1.702,6.027,.179,.077,.116,milk)
    for j in range(9):
        music.box(3.815,1.721,7.894-.143*j,1.906,.128,.126,mill)
    music.box(3.811,1.771,6.663,1.941,.149,.088,zinc)
    # Repaired vent over a closed bay. A single conduit trails behind the
    # vertical blade. Let the other bays stay quiet in the reflections.
    stained_return(music,-1.083,1.158,6.693,1.184,2.491)
    music.box(-1.057,1.394,6.924,1.111,.489,.91,zinc)
    for j in range(7):
        music.box(-1.055,1.647,6.61+.102*j,.861,.086,.061,dark)
    service_loop(music,(-1.617,1.358,6.868),(-1.949,.843,7.456),.569)
    for x,h in ((-1.798,1.78),(-.299,.683),(1.211,1.12),(2.708,2.18)):
        music.box(x,1.045,15.265-h*.5,1.429,.139,h,bronze if x>1.3 else tinted)
        music.box(x,1.147,15.269-h,1.447,.15,.058,brass)

    # On the neighbouring tower the former line of matching spotlights
    # gives way to one service ledge, shuttered on the side facing the bar.
    tower.box(-2.387,1.425,27.365,5.255,1.281,.234,zinc)
    tower.box(-2.386,2.086,27.421,5.317,.116,.219,mill)
    for u in (-4.187,-2.609):
        tower.box(u,1.452,28.062,1.416,.663,1.212,stone)
        tower.box(u,1.803,28.115,1.149,.074,.94,black)
        for i in range(8):
            tower.box(u,1.866,27.695+i*.111,1.19,.136,.058,zinc)
        tower.box(u,1.523,28.732,1.427,.759,.106,plaster)
    for x in (-1.646,-1.41):
        m.tube(tower.at(x,1.521,27.508),tower.at(x,1.521,30.114),.078,mill,6)
    for i in range(5):
        tower.box(-4.948+1.29*i,2.059,27.96,.062,.077,1.121,zinc)
    for z in (27.824,28.479):
        tower.box(-2.382,2.088,z,5.257,.086,.059,steel)
    # A much dimmer office behind the lower part of the stair window.
    # Blackout blinds cut across just the two centre bays.
    for x,h in ((-2.344,1.498),(-.821,.709)):
        tower.box(x,1.409,26.554-h*.5,1.392,.089,h,steel)
        tower.box(x,1.466,26.552-h,1.405,.046,.068,zinc)
    tower.box(-1.546,1.47,24.347,3.093,.813,.165,bronze)
    tower.box(-1.54,1.835,24.964,3.131,.094,1.069,tinted)
    tower.box(-1.54,1.86,25.519,3.159,.13,.081,brass)
    for x in (-4.572,-2.558,-1.211,.41,2.349):
        western.box(x,1.141,28.673,.216,.639,2.833,bronze)
    western.box(-3.526,1.267,28.594,1.808,.216,2.775,dark)
    for j in range(10):
        western.box(-3.527,1.412,28.691+.128*j,1.824,.178,.084,mill)
    western.box(.738,1.232,22.314,4.19,.253,2.214,rosewood)
    western.box(.147,1.412,22.032,2.722,.157,1.688,paper)
    western.box(.147,1.589,21.483,2.943,.699,.893,bronze)
    hanging_light(western,.24,1.654,23.433,.391,.427,lantern)

    # The bakery opens onto a narrow arcade. Its paving continues
    # past the bronze returns of the two adjoining shop windows.
    walk=.617
    wet_tile=m.mat((.188,.175,.154),.179,.21)
    hotel.box(-1.118,3.617,walk-.179,10.102,1.927,.358,wet_tile)
    hotel.box(-1.118,4.545,walk-.072,10.113,.144,.138,zinc)
    for i in range(11):
        hotel.box(-5.788+i*.929,3.646,walk+.003,.023,1.754,.009,mill)

    # Cross sections stand in the local street plane. Taper the hem
    # and shoulders independently so the silhouettes work in profile.
    def profile(f,x,d,z,rings,finish,sides=10):
        previous=None
        for height,dx,width,depth in rings:
            ring=[f.at(x+dx+width*cos(2*pi*i/sides),d+depth*sin(2*pi*i/sides),
                       z+height) for i in range(sides)]
            if previous:
                for i in range(sides):
                    m.quad(previous[i-1],ring[i-1],ring[i],previous[i],finish)
            previous=ring

    # More of the counter becomes visible as the car passes. Short
    # rows of bread on a tiered display and a half drawn outer screen.
    for x,w,h in ((-4.664,1.596,1.144),(-2.806,1.629,.489),(-.931,1.538,.818)):
        hotel.box(x,2.671,1.179,w,.149,1.03,rosewood)
        hotel.box(x,2.733,1.595,w,.127,.072,brass)
        hotel.box(x,2.648,3.668-h*.5,w,.134,h,bottle)
        hotel.box(x,2.736,3.681-h,w,.126,.063,copper)
        for j in range(5):
            hotel.box(x+(j-2)*.318,2.755,1.137,.044,.039,.797,bronze)
    for j in range(3):
        z=1.824+.285*j
        hotel.box(-2.729,2.555,z,1.493,.281,.049,reed)
        for i in range(4 if j<2 else 2):
            x=-3.196+.311*i
            m.ball(hotel.at(x,2.583,z+.098),(.138,.087,.082),
                   carton if (i+j)%3 else packing,7,4)
    for u in (-3.391,-2.393):
        hotel.box(u,2.698,2.276,.226,.036,.124,milk)
    for x in (-4.413,-2.376):
        hanging_light(hotel,x,2.982,3.806,.23,.202,lantern)
        hotel.box(x,2.723,3.838,.054,.616,.041,brass)

    # A wall-backed cabinet behind the occupied tea room. Change
    # the silhouette at the edge of the blind with a row of tins.
    hotel.box(-4.244,1.368,7.419,2.193,.108,.619,rosewood)
    hotel.box(-4.241,1.511,7.256,2.194,.222,.089,reed)
    hotel.box(-4.252,1.562,7.697,2.171,.172,.079,strip)
    for i in (0,1,2,4,5,6,7):
        x=-5.146+.224*i
        h=.182+.108*(i%3==1)
        hotel.box(x,1.482,7.28+h*.5,.168,.189,h,reed if i%3 else bottle)
        hotel.box(x,1.484,7.287+h,.171,.19,.042,brass)
    for x in (-4.972,-3.124):
        hotel.box(x,2.294,7.644,.147,.091,.526,velvet)
    # A strip of light caught on the edge of an opened service window.
    hotel.box(-1.213,2.077,6.907,.069,.146,2.173,nickel)
    hotel.box(-.703,1.802,6.995,1.047,.142,1.887,tinted)

    # Between the rotating door and the curved shop corner the occupied
    # window is one bay deep. Brass hangers in front of a lit fabric wall
    # give separate highlights when the car passes the edge of the atrium.
    watch.box(-4.402,1.192,7.601,2.541,.108,2.832,rosewood)
    watch.panel(-4.507,1.266,7.627,2.152,2.256,paper)
    watch.box(-4.489,1.526,6.613,2.341,.687,.252,onyx)
    watch.box(-4.49,1.868,6.706,2.346,.047,.034,nickel)
    watch.box(-4.484,1.482,8.924,2.377,.673,.236,mill)
    watch.box(-4.484,1.769,8.773,2.208,.108,.073,strip)
    m.tube(watch.at(-5.563,1.532,8.493),watch.at(-3.451,1.532,8.493),.033,brass,7)
    for u in (-5.488,-3.512):
        watch.box(u,1.532,8.673,.034,.037,.376,brass)
    for i,finish in enumerate((bottle,jacket,garnet,silk,bronze)):
        x=-5.317+i*.21
        hanger=watch.at(x,1.531,8.417)
        m.tube(hanger,watch.at(x,1.531,8.528),.013,brass,4)
        for sign in (-1,1):
            m.tube(hanger,watch.at(x+.041*sign,1.531+.212*sign,8.261),.018,brass,4)
        profile(watch,x,1.535,7.026+.043*i,
                [(0,-.012,.091,.212),(.681,.009,.077,.169),
                 (1.225-.043*i,.018,.105,.23),(1.318-.043*i,0,.066,.073)],finish,8)
    watch.box(-3.801,1.596,6.889,.519,.424,.277,brass)
    watch.box(-3.811,1.596,7.156,.427,.259,.232,garnet)
    for side in (-1,1):
        angle(watch,(-3.811+.14*side,1.599,7.268),(-3.811,1.599,7.441),.032,bronze)
    # The service bay next door is mostly closed. One narrow light is on
    # above the access door, with a dark return separating it from retail.
    watch.box(-4.924,1.637,3.104,1.664,.277,5.204,steel)
    watch.box(-4.874,1.796,2.604,1.294,.149,3.529,dark)
    watch.box(-4.879,1.934,4.551,1.521,.363,.144,zinc)
    watch.box(-4.819,1.951,4.453,.706,.181,.082,milk)
    watch.box(-4.833,1.893,3.279,.728,.071,.616,tinted)
    for j in range(7):
        watch.box(-4.912,1.834,4.812+.148*j,1.33,.134,.073,mill)
    for x in (-5.578,-5.417):
        angle(watch,(x,1.828,.7),(x,1.828,5.822),.067,oxide)
        angle(watch,(x,1.828,5.822),(x+.469,1.833,6.283),.076,zinc)

    # Wet service ledge on the west return. The AC cabinet and the
    # screen share a steel shelf, with a riser behind the outside rail.
    wing=returning
    wing.box(.218,1.224,4.513,3.639,1.196,.167,zinc)
    wing.box(.219,1.819,4.468,3.724,.106,.236,mill)
    for u in (-1.132,.117,1.613):
        angle(wing,(u,.514,3.688),(u,1.671,4.468),.121,steel)
        wing.box(u,1.842,5.124,.062,.078,1.189,steel)
    for z in (4.912,5.658):
        wing.box(.214,1.851,z,3.692,.084,.079,steel)
    for x,ht in ((-.842,1.237),(.706,1.038)):
        wing.box(x,1.201,4.587+ht*.5,1.347,.609,ht,stone)
        wing.box(x,1.204,4.613+ht,1.399,.643,.088,zinc)
        wing.box(x+.512,1.523,4.912,.226,.041,.171,mill)
        a=x-.126
        z=4.611+ht*.5
        m.tube(wing.at(a,1.504,z),wing.at(a,1.539,z),.456,dark,14)
        m.tube(wing.at(a,1.534,z),wing.at(a,1.552,z),.101,steel,9)
        for j in range(-4,5):
            half=(.431**2-(j*.091)**2)**.5
            wing.box(a,1.56,z+j*.091,half*2,.038,.023,zinc)
        service_loop(wing,(x+.58,1.303,5.071),(x+.733,.783,4.783),.283)
    for x in (1.664,1.846):
        angle(wing,(x,1.095,4.414),(x,1.095,9.481),.093,zinc)
        angle(wing,(x,1.095,9.481),(x,.616,9.737),.087,steel)
    # The corner window is still open. Light from the street picks out
    # the return of the glass fins next to a pair of lowered shades.
    wing.box(3.659,.916,7.928,3.38,.207,2.919,bronze)
    wing.panel(3.609,1.045,7.962,3.044,2.59,milk)
    wing.box(3.677,1.472,6.704,3.48,1.179,.355,dark)
    wing.box(3.678,1.447,9.36,3.51,1.278,.226,bronze)
    wing.box(3.678,2.056,9.245,3.308,.117,.058,nickel)
    for x in (2.412,3.916):
        hanging_light(wing,x,1.743,9.224,.184,.291,cream)
    wing.box(3.114,1.766,7.376,2.23,.428,.933,rosewood)
    wing.box(3.114,1.753,7.856,2.326,.509,.069,brass)
    wing.box(3.162,2.006,7.798,2.189,.051,.051,strip)
    visitor(wing,3.297,1.292,6.886,1,jacket,1.68)
    for u,d in ((4.469,1.659),(5.074,.932)):
        wing.box(u,1.858,9.212-d*.5,.581,.116,d,bottle)
        wing.box(u,1.871,9.212-d,.618,.163,.072,zinc)
    for u in (2.063,2.794,4.119,5.377):
        wing.box(u,2.068,8.043,.074,.094,2.43,nickel)
    for j in range(5):
        wing.box(2.263+j*.131,1.728,7.945,.091,.222,.109,carton if j%2 else milk)

    # The upper workshop faces the ring stair. A shallow bay sits under
    # the sign apron and stops short of the illuminated shop name.
    task=m.mat((.43,.496,.504),.53,emit=(.41,.534,.552))
    frost=m.mat((.35,.37,.39),.21,.18,emit=(.116,.163,.18))
    for z,mat in ((9.834,dark),(12.328,mill)):
        watch.box(-3.565,1.534,z,4.81,1.307,.143,mat)
        watch.box(-3.578,2.197,z+.036,4.831,.069,.058,nickel)
    watch.box(-3.546,1.026,11.085,4.762,.099,2.346,frost)
    watch.box(-5.861,1.62,11.088,.201,1.139,2.497,zinc)
    watch.box(-1.253,1.62,11.088,.147,1.139,2.497,black)
    watch.panel(-3.179,1.093,11.149,2.323,2.163,milk)
    watch.box(-3.442,1.557,12.184,4.36,1.044,.157,steel)
    for x,span,mat in ((-4.618,.974,silk),(-2.642,1.755,white)):
        watch.box(x,1.728,12.071,span,.236,.078,mat)
    watch.box(-3.523,1.43,10.269,4.531,.629,.723,mill)
    watch.box(-3.53,1.408,10.662,4.551,.667,.071,nickel)
    for x,level in ((-4.816,10.743),(-4.198,10.729),(-2.539,10.799)):
        watch.box(x,1.631,level,.411,.276,(level-10.69)*2,reed)
    # A long-arm task lamp and the silhouette of the last technician.
    seated(watch,-3.447,1.99,9.906,1,jacket)
    angle(watch,(-2.156,1.457,10.707),(-2.016,1.456,11.427),.038,nickel)
    angle(watch,(-2.016,1.456,11.427),(-2.518,1.561,11.203),.047,steel)
    watch.box(-2.594,1.569,11.204,.412,.212,.122,black)
    watch.box(-2.587,1.572,11.119,.37,.198,.048,task)
    for x in (-5.792,-4.463,-2.809,-1.27):
        watch.box(x,2.134,11.088,.069,.12,2.42,dark)
        watch.box(x,2.206,11.098,.031,.036,2.417,nickel)
    for x,w,h in ((-5.149,1.267,1.583),(-3.638,1.57,.274),(-2.038,1.443,.522)):
        watch.box(x,2.093,12.218-h*.5,w,.055,h,silk if x<-4 else frost)
        watch.box(x,2.137,12.211-h,w,.093,.061,steel)
    watch.box(-3.529,2.16,10.129,4.548,.068,.345,tinted)
    watch.box(-3.529,2.212,10.324,4.579,.069,.072,rim)

    # Light follows the stair landing around the curved corner, separated
    # by the original dark beams and projected rails. Different panes
    # face the dark service door, the lit lobby and a frosted stair well.
    for i in range(8):
        a=(i-7.5)*pi/16
        face=offset(watch,-7.656+2.53*sin(a),2.53*cos(a),a)
        if 1<=i<=6:
            face.panel(0,-.702,7.37,.361,2.47,
                       (glass,frost,frost,task,milk,milk,silk,glass)[i])
            face.box(0,.076,8.517,.501,.129,.105,white if i in (2,3,4) else nickel)
            face.box(0,.107,6.576,.497,.124,.833,rosewood if i<5 else tinted)
            face.box(0,.185,7.021,.492,.074,.064,brass)
        if i>=3:
            face.panel(0,-.701,10.812,.361,2.192,alabaster if i<6 else paper)
            face.box(0,-.351,11.911,.414,.31,.098,strip if i>=5 else silk)
        if i==4:
            visitor(face,0,-.294,10.125,1,bottle,1.632)
        if i==5:
            face.box(0,-.581,7.649,.297,.091,.729,black)
            face.panel(0,-.531,7.682,.258,.593,milk)
        if i in (1,5,7):
            face.box(-.234,.126,7.42,.057,.128,2.969,brass)
    # A second curved rail crosses the bright band at the half landing.
    for i in range(7):
        a=(i-7.5)*pi/16
        face=offset(watch,-7.656+2.53*sin(a),2.53*cos(a),a)
        z=7.14+i*.126
        angle(face,(-.274,.255,z),(.274,.255,z+.126),.042,bronze)
        face.box(-.249,.235,(z+6.64)*.5,.043,.045,z-6.64,steel)

    # Bank block, below the headframe. The office in the corner still
    # has an illuminated desk, but the outer blind is pulled almost shut.
    hotel.box(-3.468,1.614,12.861,3.736,1.451,.114,mill)
    hotel.box(-3.468,1.624,15.198,3.762,1.435,.159,bronze)
    hotel.box(-3.468,1.652,15.106,3.644,1.267,.066,milk)
    for x in (-5.299,-1.676):
        hotel.box(x,1.649,14.074,.155,1.36,2.241,bronze)
    hotel.panel(-3.49,1.102,14.029,3.492,2.181,frost)
    hotel.panel(-4.245,1.133,14.113,1.781,1.902,task)
    hotel.box(-3.811,1.699,15.047,2.249,.191,.064,white)
    hotel.box(-3.474,1.286,13.25,3.491,.273,.661,steel)
    hotel.box(-3.458,1.594,13.65,3.467,.458,.079,rosewood)
    for u in (-4.874,-3.433,-1.972):
        hotel.box(u,1.658,13.253,.085,.443,.712,black)
    for x,mat in ((-4.421,task),(-2.409,black)):
        hotel.box(x,1.618,13.819,.068,.126,.263,steel)
        hotel.box(x,1.645,14.057,.646,.103,.404,dark)
        hotel.panel(x,1.706,14.053,.593,.346,mat)
    seated(hotel,-3.722,2.035,12.923,-1,charcoal)
    for x,span,h in ((-4.769,.924,.36),(-3.621,1.30,.298),(-2.329,1.159,1.572)):
        hotel.box(x,2.237,15.061-.5*h,span,.049,h,milk if h<1 else reed)
        hotel.box(x,2.243,15.05-h,span,.069,.059,mill)
        hotel.box(x-.5*span,2.321,14.003,.063,.107,2.186,brass)
    hotel.box(-3.477,2.326,13.145,3.619,.076,.423,tinted)
    hotel.box(-3.477,2.349,13.392,3.659,.057,.063,nickel)

    # Practice rooms in the return of the music store. Their shades
    # expose a warmly lit piano and close off the neighbouring room.
    music.box(3.826,.929,13.872,4.301,.136,2.334,paper)
    for z in (12.794,15.179):
        music.box(3.816,1.391,z,4.486,1.215,.163,bronze)
    music.box(3.91,1.012,13.941,2.762,.073,2.055,silk)
    music.box(3.869,1.134,14.325,2.269,.084,1.089,alabaster)
    music.box(3.967,1.231,13.481,1.716,.44,1.216,onyx)
    music.box(3.968,1.484,13.622,1.793,.289,.111,black)
    music.box(3.969,1.533,13.691,1.517,.169,.055,milk)
    music.box(3.948,1.48,13.914,.562,.048,.314,linen)
    seated(music,3.502,1.812,12.882,1,velvet)
    hanging_light(music,4.486,1.719,15.093,.295,.359,lantern)
    for u in (1.748,2.814,4.979,5.933):
        music.box(u,1.957,13.963,.081,.128,2.361,brass)
    for x,w,h in ((2.216,.907,1.723),(5.473,.89,2.001),(3.929,2.085,.228)):
        music.box(x,1.859,15.084-h*.5,w,.069,h,rosewood if x<3 else silk)
        music.box(x,1.887,15.08-h,w,.087,.064,bronze)

    # A folded shop window steps forward from the thin upper office
    # and cantilevers over just one doorway. Both cheeks return into
    # the older bronze storefront. The eaves follow the same broken line.
    outline=((-5.913,1.729),(-5.402,2.618),(-3.246,3.062),
             (-2.761,2.789),(-2.718,1.841))
    for i,(a,b) in enumerate(zip(outline,outline[1:])):
        span=hypot(b[0]-a[0],b[1]-a[1])
        face=offset(watch,(a[0]+b[0])*.5,(a[1]+b[1])*.5,-atan2(b[1]-a[1],b[0]-a[0]))
        face.box(-span*.5,.08,7.727,.104,.168,3.327,bronze)
        face.box(-span*.5,.177,7.727,.029,.029,3.329,nickel)
        for z,h,finish in ((6.239,.406,onyx),(6.516,.163,brass),(9.216,.582,bottle),
                           (9.558,.104,zinc)):
            face.box(0,.118,z,span+.077,.289,h,finish)
        if i in (0,3):
            face.panel(0,.019,7.747,span,2.345,tinted)
        if i==1:
            face.box(0,.195,8.951,span-.15,.193,.062,strip)
            face.box(0,.128,6.776,span,.141,.481,rosewood)
        for z,mat in ((6.107,steel),(9.504,dark)):
            m.tri(watch.at(-4.437,1.585,z),watch.at(*a,z),watch.at(*b,z),mat)
    # A single building pier carries both the showroom sill and the
    # exposed stair enclosure. Leave the adjacent retail recess open.
    watch.box(-5.941,1.638,5.314,.479,.722,8.876,mill)
    watch.box(-5.931,2.015,6.441,.339,.122,6.667,dark)
    for z in (4.807,5.011):
        watch.box(-5.471,2.201,z,1.286,1.514,.147,black)
    # Upper-floor slatted blinds on the quiet end. The brass edges
    # still catch the light around the open centre shelves.
    watch.box(4.974,1.917,7.737,1.229,.329,3.556,mill)
    for j in range(13):
        watch.box(4.979,2.12,6.106+.266*j,1.211,.264,.107,steel)
    for x,h in ((2.528,.741),(3.546,1.578)):
        watch.box(x,1.963,9.357-h*.5,.926,.171,h,reed)
        watch.box(x,2.057,9.364-h,.96,.167,.081,bronze)

    # Two different leases meet at the masonry pier above the street
    # canopy. The reception end is glazed continuously. The tea room
    # has a deep sloping eave and a shadowed band of sliding shutters.
    hotel.box(-.518,1.698,8.538,1.467,1.672,7.025,fired)
    hotel.box(-.575,2.563,8.498,1.284,.153,6.966,rosewood)
    hotel.box(-.438,2.651,8.767,.781,.121,6.221,onyx)
    for u in (-1.147,-.937,.021,.155):
        hotel.box(u,2.728,8.797,.079,.184,6.307,bronze)
    for z in (5.611,8.602,11.958):
        hotel.box(-.498,2.473,z,1.709,.713,.167,brass)
    for x in (-5.378,-1.574):
        hotel.box(x,2.493,9.997,.143,.247,3.086,rosewood)
        angle(hotel,(x,2.331,10.714),(x,3.596,11.168),.11,bronze)
    last=(.731,12.174)
    for d,z in ((2.499,11.449),(3.681,11.227),(3.839,11.262)):
        for side in (-5.839,-1.164):
            m.tri(hotel.at(side,.736,11.135),hotel.at(side,*last),hotel.at(side,d,z),rosewood)
        m.quad(hotel.at(-5.839,*last),hotel.at(-1.164,*last),
               hotel.at(-1.164,d,z),hotel.at(-5.839,d,z),bottle)
        for j in range(9):
            x=-5.821+j*.581
            angle(hotel,(x,*last),(x,d,z),.041,mill)
        last=d,z
    hotel.box(-3.5,3.809,11.123,4.761,.179,.255,bronze)
    hotel.box(-3.513,2.416,11.17,4.631,2.724,.162,rosewood)
    hotel.box(-3.354,3.237,11.041,2.636,.139,.086,strip)
    for i in range(6):
        u=-5.575+i*.179
        hotel.box(u,2.689,9.822,.108,.153,2.658,brass if i==0 else rosewood)
    # A projecting stone sill belongs to the quieter bay. The windows
    # above the other awning are framed by the existing recessed planters.
    hotel.box(-3.473,2.416,8.217,4.516,.902,.243,stone)
    hotel.box(-3.474,2.792,8.292,4.598,.351,.156,bronze)
    hotel.box(-3.926,2.572,8.061,2.479,.193,.053,cream)

    # Two flights connect the delivery mezzanine, bar and plant access.
    # The replacement escape is independent of the neighbouring shop's
    # canopy. The loading crew can pass under the first landing.
    oxide_rail=m.mat((.127,.086,.065),.439,.51)
    for n,(x,z) in enumerate(((-5.036,4.366),(.349,7.976),(-5.036,11.195))):
        # Keep the outside edge aligned with the flights. The bar projects
        # further than the service rooms, so only this landing is shallower.
        inner=1.803 if n==1 else .668
        door=1.893 if n==1 else 1.157
        bar.box(x,(inner+3.278)*.5,z-.094,1.592,3.278-inner,.192,mill)
        bar.box(x,3.271,z-.079,1.613,.134,.248,oxide_rail)
        bar.box(x,door,z+1.117,1.296,.18,2.24,dark)
        bar.box(x,door+.107,z+1.48,.797,.065,.703,glass if n!=1 else frost)
        bar.box(x,door+.282,z+2.299,1.418,.646,.118,zinc)
        if n!=1:
            bar.box(x,1.712,z+2.211,.748,.166,.073,cream if n==0 else milk)
        end=x+.734*(1 if n==1 else -1)
        for height in (.584,1.087):
            bar.box(x,3.277,z+height,1.604,.064,.051,nickel)
            bar.box(end,(door+3.513)*.5,z+height,.057,3.07-door,.06,zinc)
        for dx in (-.737,-.121,.731):
            bar.box(x+dx,3.284,z+.532,.064,.067,1.131,oxide_rail)
        bar.box(end,door+.252,z+.51,.085,.088,1.161,zinc)
        if n:
            for dx in (-.613,.613):
                angle(bar,(x+dx,1.216,z-1.169),(x+dx,3.071,z-.176),.111,steel)
    for x0,x1,z0,z1,steps in ((-4.282,-.41,4.366,7.976,20),
                               (-.41,-4.282,7.976,11.195,18)):
        run=(x1-x0)/steps
        rise=(z1-z0)/steps
        for d in (2.166,3.266):
            angle(bar,(x0,d,z0-.173),(x1,d,z1-.173),.146,oxide_rail)
            angle(bar,(x0,d,z0-.106),(x1,d,z1-.106),.081,mill)
            for h in (.599,1.083):
                m.tube(bar.at(x0,d,z0+h),bar.at(x1,d,z1+h),.038,steel,6)
        for i in range(steps):
            x=x0+run*(i+.5)
            z=z0+(i+1)*rise
            bar.box(x,2.691,z-.048,abs(run)+.037,1.081,.082,mill)
            if i%3==1:
                bar.box(x,3.271,z+.442,.046,.055,1.157,oxide_rail)
            if i%6==2:
                bar.box(x,2.166,z+.47,.059,.067,1.108,mill)
    for x in (-5.774,-4.379):
        bar.box(x,2.606,4.492,.15,.211,9.774,steel)
    bar.box(-5.098,2.164,9.594,1.318,.817,.125,mill)
    bar.box(-5.114,2.493,9.473,.921,.163,.073,strip)
    # Screen the closed end of the neighbouring bar. Offset the luminous
    # dining bay so the dark return and stairs can overlap in perspective.
    bar.box(5.132,1.994,8.791,1.923,.721,2.972,bronze)
    bar.box(5.069,2.376,8.792,1.679,.101,2.517,dark)
    for h in (8.744,9.043,9.342,9.641):
        bar.box(5.063,2.514,h,1.528,.263,.14,mill)
    bar.box(2.671,2.128,7.626,2.973,1.527,.244,oxide_rail)
    bar.box(2.722,2.861,7.789,2.983,.123,.237,brass)
    bar.box(2.754,2.831,8.074,2.951,.167,.472,tinted)
    bar.box(2.746,2.862,8.332,2.871,.113,.088,nickel)
    for x in (1.418,4.032):
        bar.box(x,2.842,8.892,.127,.122,2.405,oxide_rail)
        angle(bar,(x,1.716,10.267),(x,3.164,9.718),.09,brass)
    m.quad(bar.at(1.169,1.628,10.385),bar.at(4.309,1.628,10.385),
           bar.at(4.309,3.238,9.687),bar.at(1.169,3.238,9.687),garnet)
    bar.box(2.719,3.226,9.562,3.147,.11,.251,garnet)
    bar.box(2.719,3.272,9.416,3.151,.077,.047,reed)
    for x in (1.709,3.173):
        hanging_light(bar,x,2.327,9.966,.307,.343,lantern)

    # A timber screen shades the end of the reception gallery. The two
    # leaves overlap where the middle pane was slid back. The curtain
    # bunches up against its stop rather than covering the counter.
    for z in (8.937,11.396):
        hotel.box(3.126,2.537,z,5.39,.43,.147,bronze)
    for x,d in ((.568,2.48),(1.543,2.48),(3.177,2.586),(3.692,2.492),
                (4.392,2.586),(5.659,2.492)):
        hotel.box(x,d,10.177,.084,.091,2.431,rosewood)
    for x,w,d in ((1.041,.963,2.48),(3.791,1.286,2.586),(4.688,2.031,2.492)):
        hotel.box(x,d,10.972,w,.097,.076,brass)
        hotel.box(x,d,9.361,w,.088,.766,bronze)
        hotel.box(x,d,9.773,w,.117,.079,brass)
    for j in range(8):
        x=5.582-j*.103
        hotel.box(x,2.332+.053*(j%2),10.531,.111,.072,1.611,
                  silk if j%2 else linen)
    # Pleated reed shade fixed to the outer eave of the private alcove.
    # Leave the street end high, with a view past the lower hem to the lamps.
    for x,w,h in ((-4.911,1.105,1.323),(-3.621,1.434,.252),(-2.123,1.486,.464)):
        hotel.box(x,3.602,11.015-h*.5,w,.048,h,linen if h>1 else reed)
        hotel.box(x,3.626,11.008-h,w,.082,.071,rosewood)
        for j in range(int(h/.22)):
            z=.113+j*.22
            hotel.box(x,3.637,11.015-z,w,.021,.023,silk)
        for side in (-1,1):
            hotel.box(x+side*w*.345,3.639,11.015-h*.5,.026,.028,h,bronze)

    # A recessed vestibule beyond the planting box. One sidelight stays
    # clear beside the closed woven screen. It shares the reception pier.
    hotel.box(1.611,1.345,6.861,2.348,.264,1.915,onyx)
    hotel.panel(1.377,1.497,6.858,1.653,1.669,paper)
    for x in (.537,1.18,2.193,2.822):
        hotel.box(x,1.997,6.886,.081,.226,2.064,bronze)
    hotel.box(1.792,1.562,7.081,.626,.043,.974,reed)
    for j in range(6):
        hotel.box(1.551+j*.103,1.594,7.099,.034,.046,.941,rosewood)
    hotel.box(1.668,1.851,7.853,2.398,1.219,.136,mill)
    hotel.box(.901,1.956,7.738,.496,.192,.056,strip)

    # The office above the railway has a deep return between the meeting
    # room and a dark store. One roller blind is still half down. The thin
    # projecting sash above the desk picks up a strip of reflected sky.
    rear.box(-1.783,1.827,20.219,8.671,1.151,.165,dark)
    rear.box(-1.801,2.356,20.197,8.643,.095,.106,zinc)
    for u,h in ((-4.902,.451),(-2.829,1.456),(-.756,.343),(1.317,2.289)):
        rear.box(u,1.764,20.119-h*.5,1.984,.059,h,frost if h<2 else steel)
        rear.box(u,1.826,20.102-h,2.009,.066,.061,mill)
        rear.box(u-.996,1.921,18.849,.076,.144,2.924,dark)
    for u in (-4.902,-.756):
        a,b=u-.955,u+.955
        for x in (a,b):
            angle(rear,(x,1.887,19.569),(x,2.236,18.983),.049,steel)
        rear.box(u,2.236,18.983,1.942,.079,.078,zinc)
        m.quad(rear.at(a,1.887,19.569),rear.at(b,1.887,19.569),
               rear.at(b,2.236,18.983),rear.at(a,2.236,18.983),glass)
    # A narrow lit stair turns the corner under the old sign. Recess the
    # ceiling fixtures and keep the adjoining office behind opaque panels.
    rear.box(-1.697,.531,25.384,10.387,.128,3.143,dark)
    for u,w,light in ((-5.62,2.342,frost),(-3.244,2.215,ceramic),(-.448,3.196,tinted)):
        rear.panel(u,.621,25.364,w,2.416,light)
    for z in (24.012,26.719):
        rear.box(-3.001,1.101,z,7.956,1.336,.158,mill)
    rear.box(-5.311,.914,26.554,2.183,.319,.069,white)
    rear.box(-3.514,.983,25.353,1.727,.837,.141,steel)
    rear.box(-6.739,.967,24.106,.36,.845,.117,mill)
    for j in range(8):
        u=-6.43+j*.29
        rear.box(u,.973,24.17+j*.169,.313,.784,.14,steel)
    for x in (-6.876,-5.729,-4.487,-3.337,-2.086,-.674):
        rear.box(x,1.672,25.357,.071,.104,2.668,mill)
    angle(rear,(-6.581,1.482,25.012),(-4.263,1.482,26.398),.073,mill)
    for j in (0,3,7):
        rear.box(-6.43+j*.29,1.482,24.653+j*.169,.052,.053,.912,mill)

    # The top floor is still serving. Two monitors face the road on
    # the occupied floor. The neighbouring projection blind stays down.
    for face,w in ((tower,12.936),(western,14.739)):
        left=-(w-1.17)*.5
        bay=(w-1.17)/7
        for index,height in enumerate((1.049,0,.432,2.212,0,0,1.701)):
            x=left+bay*(index+.5)
            if face is tower:
                wall=(showroom,paper,silk,tinted,tinted,tinted,monitor)[index]
                face.panel(x,1.032,22.173,bay-.124,2.364,wall)
            elif index in (0,1,5,6):
                face.panel(x,1.028,22.184,bay-.126,2.409,dark if index<2 else office)
            if height:
                face.box(x,1.196,23.418-height*.5,bay-.086,.051,height,
                         reed if face is tower and index<3 else mill)
                face.box(x,1.23,23.396-height,bay-.068,.075,.049,nickel)
            if index in (0,3,5,6):
                face.box(x-bay*.5,1.284,22.132,.122,.662,2.903,bronze)
        for z in (20.936,23.527):
            face.box(0,1.331,z,w-.89,1.021,.119,mill)
        face.box(0,1.793,21.236,w-.957,.146,.541,tinted)
        face.box(0,1.878,21.532,w-.917,.081,.088,brass)
    tower.box(-3.577,1.533,21.727,3.722,.563,.098,rosewood)
    for u in (-4.993,-3.082,-1.995):
        tower.box(u,1.563,21.336,.081,.431,.756,steel)
    for x in (-3.984,-2.457):
        tower.box(x,1.521,21.907,.119,.134,.279,mill)
        tower.box(x,1.583,22.139,.782,.134,.414,black)
        tower.panel(x,1.654,22.151,.71,.352,monitor if x<-3. else dark)
    for x in (-3.486,-1.782):
        tower.box(x,1.351,23.426,1.327,.171,.059,cream)
    # The return of the empty level above is visible through the curved
    # end. Place the painted backpan in the same facet as the glass.
    for idx in range(5):
        theta=-(idx+.5)*pi/10
        face=offset(tower,-5.97+2.319*sin(theta),-.38+2.319*cos(theta),theta)
        width=2*2.319*sin(pi/20)/cos(pi/20)-.025
        face.panel(0,.068,28.711,width,2.216,tinted)
        face.panel(0,.071,25.485,width,2.201,tinted if idx>1 else office)
        face.panel(0,.067,22.184,width,2.236,showroom if idx<3 else tinted)
        if idx in (0,2,3):
            face.box(0,.103,22.532,width,.068,.043,brass)
        if idx in (0,1,2):
            face.box(0,.177,23.706,width+.055,.326,.142,bronze)
            face.box(0,.31,23.639,width,.062,.042,strip)

    # The travel office below the mountain board has shut its street
    # door. On the mezzanine a pool of task lights still cuts across the
    # stock shelves. Leave a dark suite between it and the escalator.
    front=showroom_face
    for z in (4.563,7.486):
        front.box(-.309,1.262,z,14.793,1.679,.153,onyx)
        front.box(-.309,2.086,z,14.817,.131,.156,steel)
    for x,w,mat in ((-6.153,2.973,tinted),(-3.331,2.434,milk),(-.97,2.123,office),
                    (1.899,3.388,onyx),(5.427,3.391,tinted)):
        front.panel(x,.896,6.029,w,2.721,mat)
        front.box(x-w*.5,1.641,6.021,.119,1.104,2.866,steel)
    front.box(-2.27,1.312,5.422,4.268,.432,.118,zinc)
    front.box(-2.272,1.337,4.967,4.037,.271,.772,steel)
    for x in (-3.667,-2.229):
        front.box(x,1.436,5.735,.091,.082,.542,black)
        front.box(x,1.467,5.985,.766,.103,.436,onyx)
        front.box(x,1.414,7.319,1.282,.106,.068,white)
    front.box(-4.174,1.224,6.291,.646,.261,1.885,mill)
    for j in range(4):
        front.box(-4.165,1.403,5.59+j*.406,.72,.194,.079,steel)
    front.box(-3.017,1.917,6.044,.069,.107,2.782,mill)
    front.box(-2.263,2.018,5.344,4.73,.091,.336,tinted)
    visitor(front,-1.063,1.806,4.644,1,jacket,1.736)
    for x,drop in ((-3.879,.339),(-2.534,.827),(-1.036,.472)):
        front.box(x,2.056,7.342-drop*.5,1.319,.091,drop,ceramic)
        front.box(x,2.118,7.34-drop,1.342,.061,.059,nickel)
    # One entrance shutter stops short of the sill, with just a strip of
    # warm light under the door. A separate canopy hides its winding box.
    front.box(-5.445,1.836,2.489,3.714,.171,2.427,mill)
    front.box(-5.446,1.938,1.328,3.659,.04,.067,cream)
    for j in range(12):
        front.box(-5.444,1.941,1.471+.177*j,3.672,.089,.082,steel)
    shade(front,-4.782,3.953,4.933,2.893,onyx,2)

    # Service kitchen behind the escape at the whisky bar. A cool
    # preparation station opens onto a much warmer dining room above it.
    bar.box(1.239,1.396,5.669,4.948,.326,2.602,steel)
    bar.panel(.358,1.586,5.755,2.745,2.196,frost)
    bar.panel(1.973,1.592,5.868,.449,1.893,milk)
    bar.box(.428,1.645,6.346,2.719,.078,.108,steel)
    for u in (-.81,-.331,.668):
        bar.box(u,1.682,6.124,.029,.034,.375,mill)
        bar.box(u,1.691,5.895,.243,.049,.111,onyx)
    bar.box(1.122,1.774,6.804,4.714,.507,.183,dark)
    bar.box(.672,1.899,6.674,2.361,.163,.066,task)
    bar.box(.979,1.862,5.122,4.043,.647,.178,zinc)
    bar.box(.976,2.032,4.771,4.076,.291,.628,onyx)
    bar.box(2.679,1.861,6.199,1.466,.529,.719,steel)
    for j in range(3):
        bar.box(2.711,2.173,6.005+j*.168,1.219,.17,.105,mill)
    for u in (-1.274,.968,2.112,3.504):
        bar.box(u,2.011,5.55,.092,.194,2.453,mill)
    for x,w,h in ((-.606,.423,.339),(.024,.618,.492),(1.557,.427,.369)):
        bar.box(x,1.946,5.221+h*.5,w,.318,h,black)
        bar.box(x,1.939,5.231+h,w+.08,.337,.061,nickel)
