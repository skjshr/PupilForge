"""Street-facing side of the left-hand bend, in centreline coordinates."""
from math import pi, sin, cos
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

    def display(f,w,h,z,kind,u=0.,out=.53):
        f.box(u,out-.232,z,w+.24,.434,h+.29,dark)
        f.panel(u,out,z,w,h,signs[kind])
        f.box(u,out-.044,z+h*.5+.104,w+.38,.57,.091,steel)
        f.box(u,out-.014,z-h*.5-.116,w+.32,.46,.107,rim)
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
        n=round(w/2.91)
        fit=Random(round(f.x+97*f.y))
        lanterns=fit.choice((0,1,2))
        for i in range(n):
            u=w*((i+.5)/n-.5)
            f.box(u-w/(2*n),2.311,z+1.619,.106,.201,3.269,bronze)
            u+=fit.uniform(-.263,.263)
            d=fit.uniform(1.29,1.937)
            f.box(u,d,z+1.026,fit.uniform(.82,1.418),.76,.119,fired)
            f.box(u,d,z+.462,.122,.133,1.,steel)
            if lanterns==0:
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
                    for j in range(2):
                        x=u+(.448 if j else -.34)
                        f.box(x,d,low+.504,.594,.462,.632,porcelain)
                        guest(x,d,1.884 if j else 1.68)
                elif i==2:
                    f.box(u,.657,low+1.71,w*.78,.129,1.488,black)
                    f.box(u,.758,low+1.685,w*.68,.076,1.273,cream)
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
                            x=u+w*(k-4)*.09
                            h=decor.uniform(.17,.315)
                            f.box(x,.933,z+h*.5,.124,.16,h,decor.choice((sage,fired,black)))
                            f.box(x,.933,z+h,.051,.056,.112,black)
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
                    face.box(0,.42,z-.417,width-.092,.18,.072,strip if style==1 else rim)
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
            bay.box(0,-1.11,top-8.35,span,2.22,16.7,black)
            bay.panel(0,.015,top-8.35,span,16.7,panes[1])
            bay.box(span/2,.076,top-8.35,.041,.13,16.7,steel)
            for floor in range(5):
                z=top-.23-floor*FLOOR
                bay.box(0,.033,z,span+.08,.33,.452,dark)
                bay.box(0,.187,z+.128,span+.071,.135,.072,rim)
                bay.box(0,.157,z-.207,span+.067,.125,.054,strip)
                bay.box(0,.087,z-2.64,span+.04,.099,.634,glass)

    def storefront(f,w,z):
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
                f.box(x,1.112,z-.857,width,.872,.458,bronze)
                f.box(x,1.112,z-.616,width,.873,.052,cream)
                for p in (-.32,0,.32):
                    u=x+width*p
                    f.box(u,1.061,z+1.401,.169,.153,.102,decor.choice((lamp,strip,cream)))
                    h=decor.uniform(.193,1.128)
                    f.box(u+decor.uniform(-.21,.21),decor.uniform(.956,1.324),
                          z-.591+h*.5,decor.uniform(.229,.571),.284,h,rng.choice((black,bronze,stone)))
                f.box(x,1.432,z,.062,.069,3.107,copper)
            f.box(x-width*.5,1.026,z,.175,.998,3.228,dark)

    # Foreground street stays well east of the first two advertising faces.
    building(37.4,-37.,20.,18.,36.,-.128,0,dark)
    f,r=building(36.6,-12.3,21.2,24.,22.8,-.142,3,stone)
    restaurant(r,17.74,5.98)
    gallery(r,17.17,16.19,2)
    display(r,7.82,3.,13.5,23,u=-3.6)
    display(r,4.36,2.82,13.5,24,u=4.315)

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
        storefront(f,width-1.84,2.38)
        display(f,width*.437,1.897,roofline-1.83,(21,25,24,22)[i],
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
    display(f,9.7,3.73,10.962,21)
    restaurant(f,11.382,4.89)
    blade(f,13.3,4.3,5.83,28)
    f,r=building(21.1,152.3,19.,19.9,27.33,-.082,0,dark)
    restaurant(r,15.18,7.53)
    display(f,13.92,4.21,29.991,20)
    blade(f,19.,13.452,12.83,30)
    # Break the silhouette down the curve. Keep towers stepped back from
    # the first roof signs, leaving atmospheric negative space at the crest.
    for j,(x,y,w,d,z) in enumerate((
            (20.,178.,14.,14.,17.),(27.,196.,25.,18.,52.),(19.,221.,15.,14.,33.),
            (54.,14.,18.,21.,24.),(45.,43.,16.,13.,29.),(43.,62.,18.,16.,33.),
            (62.,68.,13.,21.,23.),(45.,92.,16.,15.,43.),(55.,115.,23.,16.,32.),
            (44.,135.,17.,19.,47.),(51.,163.,24.,21.,30.),
            (45.,189.,14.,22.,68.),(54.,219.,20.,17.,46.),
            (79.,33.,22.,16.,43.),(87.,56.,23.,28.,31.),(84.,89.,28.,25.,56.),
            (90.,125.,28.,33.,47.),(72.,171.,15.,18.,58.),
            (90.,197.,22.,24.,61.))):
        f,r=building(x,y,w,d,z,rng.uniform(-.117,.04),j%4,
                     (porcelain,dark,stone,fired)[j%4],j<3)
        if j in (0,3,4,8,10):
            display(f,9.9,3.69,z+2.576,(22,23,25,20,21)[j%5])
