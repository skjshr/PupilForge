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
    # Set the light boxes proud of the spandrel, including the curvature
    # of the road. The previous recessed mounting clipped their lettering.
    display(r,7.82,3.,13.5,23,u=-3.6,out=1.263)
    display(r,4.36,2.82,13.5,24,u=4.315,out=1.142)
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
    display(f,9.7,3.73,10.962,21,roof_at=8.19)
    restaurant(f,11.382,4.89)
    blade(f,13.3,4.3,5.83,28)
    f,r=building(21.1,152.3,19.,19.9,27.33,-.082,0,dark)
    restaurant(r,15.18,7.53)
    display(f,13.92,4.21,29.991,20,roof_at=27.33)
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
            display(f,9.9,3.69,z+2.576,(22,23,25,20,21)[j%5],roof_at=z)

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
            cornice(face,w,1.325,z,ochre,strip if j==1 else gold)
            face.box(0,.963,z+.391,w,.267,.335,tinted)
            if j!=1:
                for i in range(6):
                    face.box((i-2.5)*w/6,1.051,z+2.754,.566,.151,.084,lamp)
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
            corner.box(0,.152,z-.164,span+.077,.092,.042,gold)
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
    display(crown,7.281,1.857,36.48,24,u=-2.01,out=.699)
    for u in (-5.183,.871):
        crown.box(u,.287,35.591,.137,.169,1.78,steel)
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
        unit_glass(watch,u,1.736,2.637,.779,4.114,showroom if j in (0,5) else tinted)
        if j in (2,4):
            watch.box(u,1.832,2.402,.045,.054,1.121,brass)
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
        hotel.box(u,1.163,7.98,1.508,.267,.086,strip)
        if j<3:
            unit_glass(hotel,u,.872,14.039,1.509,2.383,office)
            for t in range(4):
                hotel.box(u-.56+t*.365,.972,14.039,.057,.211,2.448,brass)
    cornice(hotel,12.743,1.288,8.289,bronze,gold)
    display(hotel,3.491,1.142,6.555,24,u=-3.453,out=1.441)
    hotel.box(-3.452,.983,6.556,3.52,.298,1.152,dark)
    for i in range(3):
        x=1.738*i+.627
        left,right=x-.859,x+.859
        mat=velvet if i!=1 else bronze
        m.quad(hotel.at(left,1.044,5.107),hotel.at(right,1.044,5.107),
               hotel.at(right,2.626,4.56),hotel.at(left,2.626,4.56),mat)
        hotel.box(x,2.621,4.465,1.725,.062,.232,mat)
        hotel.box(x,2.627,4.355,1.724,.073,.021,cream)
        hotel.box(x,1.944,4.551,.412,.16,.058,lamp)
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
    projecting(f,-9.04,14.067,1.462,6.946,26,.468,1.934,ice)

    # Close the open ends of the gallery and restore the depth of the
    # original masonry returns. Service panels occupy the opposite end.
    for s in (-1,1):
        f.box(s*8.639,1.198,17.786,.239,1.927,3.279,terrazzo)
        f.box(s*8.835,1.381,7.541,.19,2.117,3.254,bronze)
        f.box(s*8.791,1.064,12.906,.168,1.621,7.039,dark)
    f.box(9.847,.632,10.749,2.226,1.761,24.844,bottle)
    f.box(9.847,.893,23.123,2.517,1.81,.224,steel)
    for z in (3.868,7.383,14.413,20.789):
        patch(9.702,1.516,z,1.492,1.896,black)
        for j in range(8):
            patch(9.702,1.529,z-.819+j*.225,1.505,.106,steel)
    for x in (9.127,10.685):
        f.box(x,1.555,11.392,.092,.091,23.122,nickel)
    # Mounting frame, continuous maintenance rail, mixed awnings, canopy
    # undersides and the deeper returns of the original pair of signs.
    for u,w in ((-3.6,7.92),(4.315,4.463)):
        f.box(u,.501,13.517,w,.659,2.837,dark)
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
    shade(watch,-.583,9.614,10.587,2.192,bottle,6)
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
    shade(hotel,-.497,11.969,10.894,2.426,bronze,5)
    stained_return(hotel,-5.734,1.124,13.864,.856,2.771)
    for n in range(2):
        u=-5.877+n*.203
        angle(hotel,(u,1.171,12.427),(u,1.171,15.232),.083,oxide)
        angle(hotel,(u,1.171,15.232),(u,.043,15.748),.089,mill)
    for j in range(8):
        u=-5.074+1.414*j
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
    shade(bar,-.052,10.37,12.008,1.921,mill,5)
    shade(bar,.431,6.891,11.778,2.112,bottle,7)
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
