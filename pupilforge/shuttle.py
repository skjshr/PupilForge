"""Short right-hand-drive neighbourhood bus, +X forward, road at zero."""
from math import cos, sin, pi


def build(m):
    ivory=m.mat((.622,.593,.494),.281,.112)
    blue=m.mat((.034,.191,.193),.287,.231)
    aqua=m.mat((.169,.413,.427),.339,.17)
    rubber=m.mat((.009,.012,.013),.681)
    trim=m.mat((.024,.03,.037),.332,.213)
    steel=m.mat((.346,.371,.372),.301,.679)
    seat=m.mat((.043,.098,.127),.737,emit=(.011,.027,.033))
    skin=m.mat((.151,.082,.049),.66,emit=(.026,.014,.01))
    amber=m.mat((.581,.175,.009),emit=(3.81,1.031,.028))
    red=m.mat((.382,.006,.001),emit=(3.727,.042,.005))
    headlight=m.mat((.617,.614,.568),emit=(7.1,6.81,5.972))
    tubes=[m.mat((.646,.635,.522),emit=k) for k in
           ((.45,.61,.57),(1.19,1.27,1.11),(.66,1.01,1.04),(.18,.22,.201))]
    fascia=m.mat((.017,.097,.101),.27,.29)
    screen=m.mat((.042,.067,.074),.115,.281,emit=(.018,.035,.052))
    aisle=m.mat((.235,.257,.201),emit=(.32,.241,.13))
    liner=m.mat((.345,.369,.339),.68,emit=(.126,.159,.152))
    bounce=m.mat((.184,.216,.194),.51,emit=(.083,.152,.169))
    pole=m.mat((.664,.37,.064),.43,emit=(.196,.092,.009))
    glass=m.mat((.024,.04,.048),.117,.192)
    mirror=m.mat((.302,.321,.342),.1,.82)
    grey=m.mat((.155,.15,.142),.62)
    coats=(trim,rubber,grey,seat)

    def box(x,y,z,w,d,h,mat):
        m.box((x,y,z),(w,d,h),mat)

    # Rolled shoulder over a full-depth saloon. Windows facing the moving
    # camera are actual apertures, with the shaded far panes as a backdrop.
    box(0,0,.979,6.518,1.992,.443,ivory)
    box(0,0,.508,6.392,1.343,.531,rubber)
    box(0,0,1.213,6.477,1.964,.054,trim)
    # Light through the far windows falls off beyond the rear seats.
    for a,b,finish in ((-3.14,-2.18,screen),(-2.18,-1.145,bounce),
                        (-1.145,.016,aisle),(.016,1.01,bounce),
                        (1.01,2.07,aisle),(2.07,3.14,screen)):
        box((a+b)/2,.969,1.761,b-a,.024,1.059,finish)
    # Deep painted cant rail, black window reveal and smoked transoms.
    box(0,-.992,2.408,6.456,.023,.174,fascia)
    box(0,-.993,2.317,6.389,.022,.039,rubber)
    for a,b in ((-3.012,-2.176),(-1.147,.016),(.993,2.071),(2.071,3.036)):
        box((a+b)*.5,-.979,2.197,b-a-.067,.014,.185,screen)
    # The dark partition behind the driver keeps the saloon glare off the windscreen.
    box(2.171,-.249,1.795,.048,.922,.981,trim)
    box(0,0,2.363,6.465,1.972,.137,trim)
    box(0,0,2.517,6.48,1.987,.183,ivory)
    box(0,0,2.295,6.264,1.828,.059,liner)
    for s in (-1,1):
        section=((.992,2.599),(.967,2.673),(.874,2.719),(.65,2.749),(0,2.759))
        for (a,z),(b,h) in zip(section,section[1:]):
            m.quad((-3.218,s*a,z),(3.218,s*a,z),(3.218,s*b,h),(-3.218,s*b,h),ivory)
            for x in (-3.218,3.218):
                m.tri((x,0,2.592),(x,s*a,z),(x,s*b,h),ivory)
        # Deep sill and paired belt lines follow the wheel openings.
        for z,h,mat in ((1.164,.034,steel),(1.076,.104,aqua),(.928,.157,blue),(.799,.031,steel)):
            box(0,s*.997,z,6.475,.021,h,mat)
        for a,b in ((-3.253,-2.368),(-1.580,1.301),(2.089,3.244)):
            box((a+b)/2,s*.834,.502,b-a,.321,.538,ivory)
            box((a+b)/2,s*.995,.299,b-a,.028,.113,blue)
        for x in (-1.974,1.695):
            for y,r,mat in ((.933,.353,rubber),(.955,.218,steel),(.981,.159,trim),(.992,.091,steel)):
                m.tube((x,s*(y-.19),.353),(x,s*(y+.022),.353),r,mat,16 if mat==rubber else 10)
            for i in range(12):
                def point(j,r):
                    return x+r*cos(j*pi/12),s*1.017,.353+r*sin(j*pi/12)
                p,q=point(i,.394),point(i+1,.394)
                m.quad(p,q,point(i+1,.354),point(i,.354),rubber)
                m.quad(p,q,(q[0],q[1],.761),(p[0],p[1],.761),ivory)
                m.quad(p,q,(q[0],s*.685,q[2]),(p[0],s*.685,p[2]),rubber)
            box(x-.391,s*.876,.334,.056,.246,.33,rubber)
        for x in (-3.152,-2.176,-1.147,.016,.993,2.071,3.036):
            box(x,s*.947,1.759,.077,.098,1.116,trim)
        box(-.538,s*.982,2.083,5.164,.029,.04,trim)
        box(-.071,s*.97,1.273,6.291,.069,.073,rubber)
        box(-3.103,s*.925,1.764,.262,.147,1.211,ivory)
        # Sealed engine hatch, tail lamps and retroreflective markers.
        for j in range(6):
            box(-2.801,s*1.013,.477+.044*j,.513,.017,.019,trim)
        for x in (-3.116,-.446,2.981):
            box(x,s*1.015,.788,.116,.02,.045,amber)
        for x in (-3.136,3.106):
            box(x,s*.991,2.528,.113,.024,.043,red if x<0 else amber)
        for i,x in enumerate((-2.451,-.936,.578,2.085)):
            box(x,s*.664,2.242,1.281,.17,.065,tubes[i])
        for x in (-2.177,-1.145,.02,1.01,2.072):
            m.tube((x,s*.637,1.229),(x,s*.637,2.274),.021,pole,5)

    # Right-side cab window, raked windshield and a two-piece front fascia.
    box(0,0,2.816,2.877,1.482,.186,ivory)
    box(0,0,2.925,2.472,1.334,.05,steel)
    for j in range(14):
        box(-1.196+.181*j,-.744,2.828,.105,.018,.084,trim)
    box(-3.253,0,1.786,.149,1.916,1.588,ivory)
    box(-3.332,0,1.83,.025,1.571,.849,glass)
    box(-3.255,0,.43,.19,1.948,.287,trim)
    box(3.217,0,.817,.232,1.904,.772,ivory)
    box(3.246,0,.373,.208,1.926,.172,blue)
    box(3.337,0,.691,.026,1.052,.284,rubber)
    for z in (.637,.745):
        box(3.347,0,z,.005,.953,.022,steel)
    m.quad((3.317,-.923,1.188),(3.317,.923,1.188),(3.17,.921,2.398),(3.17,-.921,2.398),glass)
    box(3.213,0,2.469,.144,1.879,.306,rubber)
    for s in (-1,1):
        m.tube((3.25,s*.92,1.128),(3.122,s*.921,2.548),.079,ivory,8)
        box(3.323,s*.736,.682,.039,.302,.144,headlight)
        box(-3.299,s*.886,.774,.077,.134,.352,red)
        m.tube((2.93,s*.924,2.331),(3.272,s*.99,2.136),.024,trim,5)
        box(3.257,s*.953,2.008,.165,.127,.271,trim)
        box(3.168,s*.951,2.007,.014,.102,.209,mirror)

    # Opposite-side sliding doors and the folding front entrance.
    for center,w in ((-.491,1.026),(2.584,.831)):
        box(center,1.011,1.304,w,.023,2.073,rubber)
        for sign in (-1,1):
            box(center+sign*w*.244,1.02,1.506,w*.411,.01,1.454,glass)
    box(-.376,-.982,2.189,1.244,.057,.316,rubber)
    # Dot-matrix route number 02 and destination 川口. Merge adjacent lit
    # pixels in a row, retaining the separate scan lines at grazing angles.
    rows=((14,17,19,21,25,17,14),(14,17,1,2,4,8,31),
          (34,42,42,42,42,42,74),(0,63,33,33,33,33,63))
    for front in (False,True):
        def led(u,v):
            return (3.289,u*1.395,2.469+v) if front else (-.376+u,-1.014,2.189+v)
        for char,glyph in enumerate(rows):
            for j,bits in enumerate(glyph):
                bit=0
                while bit<7:
                    if not bits&(64>>bit):
                        bit+=1
                        continue
                    left=bit
                    while bit<7 and bits&(64>>bit):
                        bit+=1
                    a=-.563+char*.273+.032*left
                    b=a+.032*(bit-left)-.004
                    z=.112-.032*j
                    m.quad(led(a,z),led(b,z),led(b,z-.026),led(a,z-.026),amber)


    # Short saloon. The two banks are offset so the same silhouettes never
    # repeat against the far panes. Leave a wheelchair bay by the centre doors.
    for y,xs in ((-.68,(-2.73,-1.88,-.99,-.162,.69,1.59)),
                 (.68,(-2.68,-1.76,.55,1.37))):
        for i,x in enumerate(xs):
            m.tube((x-.247,y,1.207),(x-.319,y,1.572+.039*(i%3)),.096,seat,6)
            box(x-.241,y,1.397,.118,.427,.418+.047*(i%3),seat)
            box(x-.241,y,1.634+.02*(i%3),.108,.296,.052,grey)
    for x,y,h,t,j in ((-2.69,-.68,1.816,.082,0),(-1.71,.68,1.849,.021,2),
                      (-.931,-.68,1.769,.157,1),(.553,.68,1.82,.046,3),
                      (1.593,-.68,1.881,.068,0),(2.529,-.57,1.886,.042,1)):
        coat=coats[j]
        m.ball((x,y,1.426),(.173,.226,h-1.617),coat,8,5)
        m.ball((x+t*.43,y,h-.216),(.163,.226,.136),coat,8,5)
        m.ball((x+t,y,h),(.108,.093,.139),skin,8,5)
        m.ball((x+t-.036,y,h+.031),(.113,.107,.127),rubber,8,5)
        m.ball((x+t+.098,y,h-.023),(.029,.026,.023),skin,6,3)
    # Two standing commuters, one leaning into a strap, the other
    # looking down over a coat collar. Keep both out of the door sweep.
    for x,y,h,coat,lean in ((-1.436,-.28,2.013,trim,.037),(.655,-.226,1.951,trim,.078)):
        m.ball((x,y,h-.405),(.191,.224,.29),coat,8,5)
        m.ball((x+lean,y,h-.194),(.155,.183,.091),coat,8,4)
        m.ball((x+lean,y,h-.035),(.105,.094,.124),skin,8,5)
        m.ball((x+lean-.027,y,h+.012),(.115,.111,.117),rubber,9,5)
    m.tube((-1.408,-.438,1.756),(-1.25,-.48,1.702),.066,trim,6)
    m.tube((-1.25,-.48,1.702),(-1.113,-.346,1.892),.049,trim,6)
    m.ball((-1.083,-.335,1.891),(.047,.048,.062),skin,6,4)
    # Bag strap and a folded arm break the profile between two stanchions.
    m.tube((.524,-.42,1.709),(.784,-.42,1.441),.033,grey,5)
    m.tube((.652,-.391,1.719),(.826,-.427,1.591),.053,trim,6)
    m.tube((.826,-.427,1.591),(.952,-.362,1.742),.043,trim,5)
    m.ball((.942,-.347,1.768),(.048,.037,.062),skin,6,4)
    box(2.276,-.569,1.443,.119,.47,.561,seat)
    box(2.98,.115,1.405,.299,.309,.419,grey)
    box(2.976,-.344,1.302,.355,1.09,.219,trim)
    m.tube((3.081,-.573,1.289),(2.88,-.573,1.521),.051,trim,6)
    m.tube((2.872,-.57,1.533),(2.903,-.57,1.485),.187,trim,10)
    for y in (-.733,-.408):
        m.tube((2.542,y,1.616),(2.68,y,1.445),.063,trim,6)
        m.tube((2.68,y,1.445),(2.834,y,1.541),.057,trim,6)
        m.ball((2.834,y,1.545),(.063,.052,.048),skin,6,3)

    m.tube((-2.97,-.335,2.168),(2.081,-.335,2.168),.022,steel,6)
    for x in (-2.81,-1.17,.981,1.85):
        box(x,-.335,2.212,.033,.039,.124,steel)
    for i,x in enumerate((-2.517,-2.105,-1.627,-1.073,-.668,-.195,.23,.689,1.211,1.775)):
        z=1.985-.034*(i%3)
        box(x,-.335,(z+2.168)*.5,.026,.018,2.168-z,grey)
        for d in (-1,1):
            m.tube((x,-.335,z),(x+.061*d,-.335,z-.093),.013,liner,4)
        box(x,-.335,z-.093,.131,.023,.021,liner)
