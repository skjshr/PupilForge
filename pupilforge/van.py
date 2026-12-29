"""Pearl three-row people carrier, with a folding third row and sliding doors."""
from math import cos, sin, sqrt, tau

import numpy as np


# Section height, half beam, tail, nose, aft/forward corner setback.
_BODY = np.array([
    (.153,.776,.195,4.778,.248,.225),
    (.187,.838,.139,4.824,.198,.213),
    (.240,.897,.072,4.855,.170,.234),
    (.268,.905,.056,4.872,.171,.248),
    (.286,.902,.049,4.868,.165,.245),
    (.354,.909,.017,4.884,.167,.257),
    (.420,.917,.000,4.886,.165,.251),
    (.471,.911,.011,4.868,.171,.245),
    (.511,.889,.069,4.842,.174,.238),
    (.558,.884,.075,4.825,.169,.231),
    (.735,.896,.068,4.819,.162,.204),
    (.781,.901,.060,4.816,.156,.196),
    (.820,.903,.055,4.815,.151,.193),
    (.916,.898,.067,4.773,.143,.195),
    (.954,.914,.067,4.755,.149,.191),
    (1.010,.915,.069,4.351,.151,.175),
    (1.082,.907,.075,3.989,.162,.151),
    (1.122,.896,.093,3.927,.175,.147),
    (1.159,.883,.097,3.878,.191,.145),
    (1.205,.871,.106,3.814,.191,.144),
    (1.412,.849,.151,3.518,.188,.135),
    (1.627,.816,.196,3.208,.183,.125),
    (1.691,.800,.212,3.091,.171,.122),
    (1.744,.786,.234,2.994,.165,.120),
    (1.792,.761,.255,2.889,.151,.109),
    (1.833,.736,.288,2.751,.145,.099),
    (1.864,.687,.362,2.635,.127,.091),
    (1.879,.595,.487,2.528,.090,.078),
    (1.882,.401,.603,2.345,.065,.061),
])


def build(m):
    pearl=m.mat((.64,.642,.598),.20,.115,kind=3)
    black=m.mat((.009,.010,.013),.23,.15)
    shadow=m.mat((.003,.004,.005),.78)
    cabin=m.mat((.048,.042,.036),.86)
    satin=m.mat((.238,.263,.280),.35,.77)
    chrome=m.mat((.55,.567,.58),.109,.93)
    rubber=m.mat((.013,.015,.017),.64)
    glass=m.mat((.003,.011,.014),.063,.028,kind=4)
    red=m.mat((.165,.002,.002),.17,.09,emit=(.134,.002,.001))
    running=m.mat((.39,.006,.004),.137,.07,emit=(5.95,.053,.015),kind=7)
    chip=m.mat((.55,.029,.016),.188,.085,emit=(18,.38,.089),kind=7)
    stop=m.mat((.12,.003,.001),.214,.064,emit=(11.8,.139,.037),kind=8)
    prism=m.mat((.264,.263,.21),.177,.31,emit=(.016,.015,.012))
    amber=m.mat((.55,.084,.004),.114,.23)
    lamp=m.mat((.523,.601,.67),.21,.16,emit=(3.47,4.126,5.40))
    enamel=m.mat((.57,.56,.52),.39,.016,emit=(.112,.119,.096))
    ink=m.mat((.002,.026,.017),.59)
    green=m.mat((.031,.201,.089),.48)
    blue=m.mat((.007,.154,.252),.46)
    axes=(.904,3.864)

    def strip(knots,mat):
        for (a,b),(c,d) in zip(knots,knots[1:]):
            m.quad(a,b,d,c,mat)

    def line(path,mat,r=.003):
        for a,b in zip(path,path[1:]):
            m.tube(a,b,r,mat,6)

    def loft(rows,mat):
        p=np.asarray(rows)
        a,b=np.gradient(p,axis=(1,0))
        n=np.cross(a,b)
        n/=np.maximum(1.e-12,np.linalg.norm(n,axis=2,keepdims=True))
        for i in range(len(p)-1):
            for j in range(len(p[0])-1):
                m.quad(p[i,j],p[i,j+1],p[i+1,j+1],p[i+1,j],
                       mat(i,j) if callable(mat) else mat,
                       (n[i,j],n[i,j+1],n[i+1,j+1],n[i+1,j]))

    def section(z):
        hi=min(len(_BODY)-1,max(1,_BODY[:,0].searchsorted(z)))
        a,b=_BODY[hi-1:hi+1]
        return a[1:]+(b[1:]-a[1:])*((z-a[0])/(b[0]-a[0]))

    def nose(u,z,d=0):
        w,_,y,_,r=section(z)
        return u*w,y+d-r*(.34*u*u+.66*(1-sqrt(max(0,1-u**4)))),z

    def tail(u,z,d=0):
        w,y,_,r,_=section(z)
        recess=max(0,min(1,(z-.558)/.058,(.820-z)/.049,(.431-abs(u))/.152))
        return u*w,y-d+r*(.205*u*u+.795*(1-sqrt(max(0,1-u**8))))+.067*recess,z

    h=_BODY[:,0]
    half=[0,.116,.254,.307,.380,.437,.613,.712,.79,.832,.869,.912,.945,.969,.991,.999,1.]
    grid=[-i for i in half[:0:-1]]+half
    for end in (tail,nose):
        def finish(i,j):
            u,z=abs(grid[j]+grid[j+1])*.5,h[i]
            if z<.24:
                return black
            if end==nose and 1.082<=z<1.744:
                return glass if u<=.869 and 1.122<=z<1.691 else black
            if end==tail:
                if 1.01<=z<1.744:
                    return glass if u<=.832 and 1.159<=z<1.691 else black
                if .954<=z<1.01 and u<.79:
                    return black
            return pearl
        loft([[end(u,z) for u in grid] for z in h],finish)
    for z,mat in ((.153,shadow),(1.882,pearl)):
        strip([(tail(u,z),nose(u,z)) for u in grid],mat)

    for s in (-1,1):
        def span(z):
            w,t,f,a,b=section(z)
            return t+a,f-b

        def side(y,z,d=0):
            lo,hi=span(z)
            bulge=.010*sin(.5*tau*(y-lo)/(hi-lo))
            return s*(section(z)[0]+bulge+d),y,z

        def shoulder(u,z,d=0):
            lo,hi=span(z)
            return side(lo+(hi-lo)*u,z,d)

        # Open wheel cuts and rolled lips along the flanks.
        rows=sorted(list(h[:12])+[.607,.653,.681,.706,.724,.739,.742])
        cuts=[]
        for z in rows:
            r=sqrt(max(0,.395**2-max(0,z-.347)**2))
            lo,hi=span(z)
            cuts.append((lo,axes[0]-r,axes[0]+r,axes[1]-r,axes[1]+r,hi))
        for j in (0,2,4):
            loft([[side(y,z) for y in np.linspace(cs[j],cs[j+1],7)] for cs,z in zip(cuts,rows)],
                 lambda i,k:black if rows[i]<.187 else pearl)
        for axle in axes:
            arc=[(axle-.395,.153)]
            arc.extend((axle-.395*cos(a),.347+.395*sin(a)) for a in np.linspace(0,tau/2,17))
            arc.append((axle+.395,.153))
            strip([(side(y,z),(s*.58,y,z)) for y,z in arc],shadow)
            line([side(y,z,.002) for y,z in arc],pearl,.009)

        # Pillars and glazing with a swept-up shoulder at the quarter window.
        col=[0,.060,.102,.159,.265,.308,.352,.401,.553,.636,.681,.722,
             .764,.856,.912,.941,.953,.986,1.]
        def edge(f):
            return .069*np.exp(-((f-.115)/.121)**2)-.064*np.exp(-((f-.736)/.05)**2)
        def swept(f,z):
            return shoulder(f,z+edge(f)*max(0,1-abs(z-1.082)/.22))
        def pillars(i,j):
            z=h[11+i]
            if 1.01<=z<1.744:
                return black if j in (0,1,5,6,10,11,15,17) or z<1.082 or z>=1.691 else glass
            return pearl
        loft([[swept(f,z) for f in col] for z in h[11:]],pillars)
        for z,mat,r in ((1.01,chrome,.009),(1.744,satin,.006)):
            line([swept(f,z) for f in col],mat,r)
        for ya,yb,z,w,mat in ((.33,1.49,.934,.018,black),(1.37,3.37,.218,.021,chrome)):
            strip([(side(y,z,.003),side(y,z+w,.004)) for y in np.linspace(ya,yb,7)],mat)
        for y in (1.377,2.639,3.367):
            line([side(y,z,.003) for z in h[2:16]],shadow,.0036)
        for y in (2.413,2.790):
            m.ball(side(y,.911),(.014,.099,.029),black,12,6)
            m.tube(side(y-.085,.915,.019),side(y+.085,.915,.019),.015,chrome,9)
        m.tube(side(3.421,1.088),(s*1.018,3.466,1.17),.036,black,9)
        m.ball((s*1.047,3.457,1.198),(.128,.071,.078),pearl,14,7)
        m.ball((s*1.043,3.414,1.198),(.116,.039,.074),black,12,6)
        m.box((s*1.134,3.471,1.183),(.079,.079,.009),prism)

        def garnish(stations,d,mat):
            strip([(tail(s*u,a,d),tail(s*u,b,d)) for u,a,b in stations],mat)

        # Staggered light pipes follow the shoulder, thin interior return
        # lenses and a tier of individually baffled LED reflectors.
        lamp_profile=[(.126,.993,1.057),(.267,.991,1.065),(.473,.978,1.077),
                      (.652,.953,1.091),(.786,.918,1.104),(.854,.908,1.110),
                      (.912,.925,1.114),(.956,.975,1.116),(.986,1.027,1.114)]
        garnish([(u,a-.011,b+.008) for u,a,b in lamp_profile],.010,black)
        garnish(lamp_profile,.016,red)
        garnish([(u,b-.022,b-.007) for u,a,b in lamp_profile],.021,running)
        garnish([(u,a+.010,a+.019) for u,a,b in lamp_profile[1:]],.021,running)
        garnish([(u,a+.032,a+.047) for u,a,b in lamp_profile[1:-1]],.021,prism)
        for j,u in enumerate(np.linspace(.496,.91,11)):
            z=1.018+.074*(u-.496)
            garnish([(u-.010,z-.021,z+.021),(u+.009,z-.022,z+.022)],.025,chip)
        for j in range(3):
            u=.808+j*.037
            garnish([(u,.945,.966),(u+.025,.95,.966)],.024,amber)
        garnish([(.784,.910,1.114),(.792,.909,1.114)],.029,shadow)
        garnish([(0,.962,.985),(.256,.959,.984),(.633,.924,.945),
                 (.786,.88,.896),(.869,.876,.890)],.019,chrome)
        line([tail(s*u,z,.004) for u,z in ((0,.509),(.613,.509),(.739,.528),
            (.759,.559),(.77,.81),(.79,.91),(.808,1.112),(.886,1.744))],shadow,.004)
        for u in (.372,.781):
            m.tube(tail(s*u,.427,.009),tail(s*u,.427,.010),.013,black,8)
        garnish([(.493,.258,.289),(.687,.260,.306),(.853,.275,.321),
                 (.915,.314,.331)],.009,black)
        garnish([(.656,.293,.307),(.809,.302,.328),(.869,.315,.340)],.014,red)
        garnish([(u,.218,.237) for u in half if u<.932],.011,chrome)
        # Dark lower grille, cut chrome blades, recessed projector optics.
        strip([(nose(s*u,.309,.012),nose(s*u,.913,.012)) for u in half if u<=.713],black)
        for z in (.369,.426,.484,.545,.609,.667,.726,.786,.844,.893):
            strip([(nose(s*u,z,.014),nose(s*u,z+.010,.014))
                   for u in half if u<=.653],satin)
        for u in (.717,.783,.848):
            m.ball(nose(s*u,.808),(.046,.037,.043),lamp,9,5)
        strip([(nose(s*u,.868,.014),nose(s*u,.899,.014))
               for u in half if .613<=u<=.963],lamp)
    # Vented roof spoiler with a separate high-level stop lamp.
    loft([[(u*.785,y+.095*u*u,z-.027*u*u) for u in np.linspace(-1.,1.,19)]
          for y,z in ((.288,1.736),(.129,1.727),(.087,1.738),(.089,1.785),
                      (.161,1.798),(.322,1.816))],pearl)
    m.box((0,.105,1.741),(.522,.042,.027),black)
    m.box((0,.082,1.745),(.481,.014,.016),stop)
    for s in (-1,1):
        line([tail(s*.866,z,.003) for z in (1.142,1.302,1.612,1.728)],black,.012)
        line([(s*.607,y,1.867) for y in (.464,1.208,2.451)],black,.0065)
    for z in np.linspace(1.195,1.615,14):
        line([tail(u,z,.001) for u in (-.793,-.47,.0,.47,.793)],satin,.00048)
    line([tail(u,z,.018) for u,z in ((-.051,1.156),(.041,1.192),(.291,1.242))],black,.013)
    line([tail(u,z,.009) for u,z in ((.031,1.196),(.344,1.254),(.638,1.31))],rubber,.009)
    m.tube(tail(-.051,1.156,.031),tail(-.051,1.156),.027,black,8)
    for mat,u,z,r in ((green,.711,1.25,.039),(blue,.586,1.237,.034)):
        x,y,z=tail(u,z,.014)
        m.tube((x,y,z),(x,y+.005,z),r,mat,13)
        m.box((x,y-.001,z),(.05,.003,.010),enamel)
    m.ball((0,.052,1.058),(.068,.018,.039),chrome,14,7)
    m.ball((0,.043,1.054),(.056,.013,.032),black,12,6)
    line([(-.034,.029,1.076),(0,.029,1.036),(.034,.029,1.076)],chrome,.006)
    # Embossed hatch monogram, chrome kick plate and keyed liftgate release.
    for i in range(7):
        x=(i-3)*.069
        line([(x-.018,.049,.89),(x,.049,.912),(x+.016,.049,.889)],satin,.005)
    strip([(tail(u,.818,.009),tail(u,.834,.008)) for u in grid if abs(u)<.50],chrome)
    m.box((0,.072,.784),(.246,.076,.04),black)
    m.ball((0,.048,.791),(.011,.009,.010),prism,8,5)

    m.box((0,.102,.667),(.358,.034,.180),chrome)
    m.box((0,.078,.667),(.329,.015,.166),enamel)
    for s in (-1,1):
        m.tube((s*.116,.068,.715),(s*.116,.073,.715),.006,satin,6)
        m.box((s*.09,.045,.769),(.036,.018,.007),enamel)
    def stamp(x,z,bars,k):
        bits=[(0,1,1,.185),(.48,.5,.19,1),(.48,-.5,.19,1),(0,-1,1,.185),
              (-.48,-.5,.19,1),(-.48,.5,.19,1),(0,0,1,.185)]
        for bit in bars:
            dx,dz,w,l=bits[int(bit)]
            m.box((x+dx*k,.069,z+dz*k),(w*k,.003,l*k),ink)
    for x,num in zip((-.084,-.031,.066,.117),("01346","12","0123456","023456")):
        stamp(x,.644,num,.036)
    stamp(.017,.645,"6",.018)
    stamp(-.133,.646,"026",.015)
    for x,num in zip((.017,.041,.064),("01236","012345","012345")):
        stamp(x,.720,num,.013)
    for x in (-.071,-.047,-.025):
        stamp(x,.720,"0156",.011)

    # The view through the tinted glazing hits real seat backs and occupants.
    headliner=m.mat((.124,.114,.102),.90)
    hair=m.mat((.021,.018,.015),.74)
    skin=m.mat((.24,.134,.101),.64)
    cotton=m.mat((.130,.113,.096),.90)
    m.box((0,1.713,1.779),(1.413,2.947,.033),headliner)
    m.box((0,1.854,.576),(1.48,3.164,.226),shadow)
    m.box((0,3.809,.986),(1.654,.563,.204),cabin)
    m.box((0,.567,1.048),(1.394,.636,.044),black)
    for side in (-1,1):
        for row,y in enumerate((.837,1.768,2.872)):
            x=side*(.374 if row==0 else .433)
            top=(1.274,1.396,1.362)[row]
            m.ball((x,y,.948),(.279,.092,.332),cabin,12,7)
            m.ball((x,y+.219,.738),(.254,.261,.086),cabin,10,6)
            for u in (-.072,.072):
                m.tube((x+u,y,1.192),(x+u,y,top),.008,satin,6)
            m.ball((x,y,top),(.138,.069,.102),cabin,14,7)
            if (row,side) in ((2,1),(1,-1)):
                # Right-hand drive. Passenger leans toward the left quarter window.
                lean=-.035 if row==2 else -.103
                x+=lean
                y+=.176
                jacket=black if row==2 else cotton
                m.ball((x,y+.051,1.09),(.215,.136,.302),jacket,12,7)
                m.tube((x,y,1.25),(x+lean,y+.018,1.433),.065,skin,9)
                m.ball((x+lean,y+.034,1.487),(.094,.116,.137),skin,13,7)
                m.ball((x+lean,y-.008,1.525),(.105,.111,.124),hair,15,8)
                for arm in (-1,1):
                    elbow=(x+.21*arm,y+.219,1.011)
                    hand=(x+.126*arm,y+.399,1.116 if row==2 else .915)
                    m.tube((x+.14*arm,y+.071,1.203),elbow,.064,jacket,8)
                    m.tube(elbow,hand,.046,jacket,8)
                    m.ball(hand,(.046,.048,.052),skin,8,5)
    line([(.413+.179*cos(a),3.452-.05*sin(a),1.15+.161*sin(a))
          for a in np.linspace(0,tau,17)],black,.017)

    # Deep-cut cast alloys, static sidewalls and independent spinning inserts.
    for axle in axes:
        m.tube((-.776,axle,.338),(.776,axle,.338),.047,black,9)
        for s in (-1,1):
            m.tube((s*.684,axle,.238),(s*.461,axle+.157,.213),.037,satin,7)
            m.tube((s*.691,axle,.235),(s*.664,axle-.06,.567),.031,black,8)
            def wheel(x,r,a):
                return s*(.789+x),axle+r*cos(a),max(0.,.347+r*sin(a))
            ring=np.linspace(0,tau,29)
            tire=[(-.11,.21),(-.117,.276),(-.096,.327),(-.069,.349)]
            for x in (-.046,.011,.054):
                tire.extend(((x-.004,.35),(x,.341),(x+.004,.35)))
            tire.extend(((.074,.347),(.100,.324),(.117,.279),(.106,.213),(-.11,.21)))
            loft([[wheel(x,r,a) for a in ring] for x,r in tire],rubber)
            start=len(m.points)
            loft([[wheel(x,r,a) for a in ring]
                  for x,r in ((-.09,.219),(.082,.215),(.112,.222),(.115,.202))],satin)
            for x0,x1,r,mat in ((.058,.074,.188,black),(.084,.118,.083,satin),
                                (.118,.126,.044,chrome)):
                m.tube(wheel(x0,0,0),wheel(x1,0,0),r,mat,16)
            for i in range(7):
                a=i*tau/7
                for j in (-1,1):
                    m.quad(wheel(.118,.081,a-.121),wheel(.118,.081,a+.121),
                           wheel(.109,.207,a+.172*j+.075),
                           wheel(.109,.207,a+.172*j-.075),chrome)
                m.tube(wheel(.111,.055,a),wheel(.126,.055,a),.009,black,6)
            m.spin(start,axle,.347)
