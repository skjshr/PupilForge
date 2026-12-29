"""Compact touring wagon with a rolled hatch, high combination lights and roof rails."""
from math import cos, sin, sqrt, tau

import numpy as np


# Height, half width, longitudinal bounds, setback of each corner at the flanks.
_BODY = np.array([
    (.145,.740,.202,4.386,.202,.226),
    (.183,.805,.139,4.431,.184,.220),
    (.225,.843,.073,4.493,.176,.216),
    (.269,.854,.031,4.537,.174,.208),
    (.343,.862,.008,4.563,.162,.202),
    (.411,.861,.000,4.570,.160,.204),
    (.441,.859,.005,4.569,.162,.211),
    (.459,.856,.035,4.549,.164,.219),
    (.473,.853,.059,4.531,.164,.224),
    (.507,.858,.054,4.522,.170,.237),
    (.547,.862,.052,4.511,.184,.247),
    (.652,.869,.063,4.493,.197,.254),
    (.665,.872,.064,4.490,.199,.259),
    (.692,.876,.062,4.475,.196,.258),
    (.730,.873,.059,4.451,.193,.251),
    (.757,.865,.057,4.411,.190,.242),
    (.815,.877,.069,4.115,.196,.202),
    (.847,.873,.079,3.829,.207,.197),
    (.876,.864,.095,3.697,.216,.192),
    (.895,.852,.105,3.622,.225,.179),
    (.924,.836,.116,3.574,.232,.170),
    (.972,.819,.132,3.502,.232,.159),
    (1.145,.783,.214,3.237,.235,.143),
    (1.316,.748,.322,2.941,.203,.136),
    (1.359,.733,.358,2.844,.191,.131),
    (1.395,.720,.395,2.742,.165,.130),
    (1.426,.699,.429,2.626,.153,.130),
    (1.454,.658,.481,2.512,.143,.114),
    (1.469,.568,.562,2.431,.126,.108),
    (1.480,.412,.711,2.321,.089,.081),
])


def build(m):
    silver=m.mat((.350,.377,.395),.248,.495,kind=3)
    black=m.mat((.009,.011,.013),.276,.053)
    shadow=m.mat((.003,.004,.006),.73)
    cloth=m.mat((.062,.053,.046),.83)
    satin=m.mat((.197,.201,.204),.354,.78)
    chrome=m.mat((.542,.555,.579),.124,.89)
    rubber=m.mat((.014,.014,.015),.63)
    glass=m.mat((.006,.013,.018),.055,.02,kind=4)
    red=m.mat((.184,.003,.001),.159,.04,emit=(.16,.002,.001))
    running=m.mat((.32,.008,.002),.179,.08,emit=(3.41,.046,.014),kind=7)
    hot=m.mat((.41,.027,.008),.168,.045,emit=(10.1,.232,.084),kind=7)
    brake=m.mat((.129,.001,.001),.17,.055,emit=(13.7,.189,.048),kind=8)
    prism=m.mat((.214,.219,.228),.176,.35)
    amber=m.mat((.49,.106,.009),.195,.19)
    lamp=m.mat((.556,.531,.478),.166,.08,emit=(9.8,9.26,7.87))
    reflector=m.mat((.23,.221,.219),.152,.57,emit=(.33,.306,.24))
    guide=m.mat((.381,.399,.402),.164,.24,emit=(1.28,1.40,1.45))
    graphite=m.mat((.041,.044,.049),.267,.61)
    enamel=m.mat((.55,.53,.46),.436,.037,emit=(.082,.079,.063))
    ink=m.mat((.003,.031,.013),.53)
    blue=m.mat((.013,.13,.209),.495)
    green=m.mat((.057,.215,.094),.478)
    axes=(.936,3.610)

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
        recess=max(0,min(1,(z-.507)/.040,(.730-z)/.038,(.444-abs(u))/.138))
        return u*w,y-d+r*(.171*u*u+.829*(1-sqrt(max(0,1-u**8))))+.068*recess,z

    h=_BODY[:,0]
    half=[0,.104,.225,.304,.375,.444,.549,.634,.712,.749,.777,.83,.878,.918,.953,.977,.993,1.]
    grid=[-i for i in half[:0:-1]]+half
    for end in (tail,nose):
        def finish(i,j):
            u,z=abs(grid[j]+grid[j+1])*.5,h[i]
            if z<.183:
                return black
            if end==nose and .876<=z<1.395:
                return glass if u<=.878 and .924<=z<1.359 else black
            if end==tail and .895<=z<1.395:
                return glass if u<=.777 and .972<=z<1.316 else black
            return silver
        loft([[end(u,z) for u in grid] for z in h],finish)
    for z,mat in ((.145,shadow),(1.480,silver)):
        strip([(tail(u,z),nose(u,z)) for u in grid],mat)

    for s in (-1,1):
        def span(z):
            _,t,f,a,b=section(z)
            return t+a,f-b

        def side(y,z,d=0):
            lo,hi=span(z)
            crown=.008*sin(.5*tau*(y-lo)/(hi-lo))
            return s*(section(z)[0]+crown+d),y,z

        # Open wheel arches and rolled returns, all sampled on the same lip.
        rows=sorted(list(h[:12])+[.312,.387,.559,.593,.619,.639,.661,.665])
        cuts=[]
        for z in rows:
            r=sqrt(max(0,.353**2-max(0,z-.312)**2))
            lo,hi=span(z)
            cuts.append((lo,axes[0]-r,axes[0]+r,axes[1]-r,axes[1]+r,hi))
        for j in (0,2,4):
            loft([[side(y,z) for y in np.linspace(cs[j],cs[j+1],7)] for cs,z in zip(cuts,rows)],
                 lambda i,k:black if rows[i]<.183 else silver)
        for j in (1,3):
            arc=[(cs[j],z) for cs,z in zip(cuts,rows)]
            arc+=[(cs[j+1],z) for cs,z in zip(cuts,rows)][-2::-1]
            strip([(side(y,z),(s*.567,y,z)) for y,z in arc],shadow)
            line([side(y,z,.001) for y,z in arc],silver,.008)

        # Swept D pillar, quarter light, and two doors. Fixed B pillar position
        # through the tumblehome keeps the door shuts aligned with their glass.
        def belt(z):
            lo,hi=span(z)
            t=min(1,max(0,(z-.895)/.5))
            col=(lo,lo+.121,lo+.17,1.19+.053*t,1.254+.034*t,1.33,1.71,
                 2.125-.029*t,2.24-.017*t,2.29,2.49,hi-.095,hi-.043,hi)
            return [side(y,z+max(0,.092*(1-y/1.24))*max(0,1-abs(z-.924)/.204))
                    if j in (1,2,3) else side(y,z) for j,y in enumerate(col)]
        def panel(i,j):
            z=h[i+12]
            if .895<=z<1.395:
                if j in (0,12):
                    return silver
                if j in (1,3,4,7,8,11) or z<.924 or z>=1.359:
                    return black
                return glass
            return silver
        loft([belt(z) for z in h[12:]],panel)
        line(belt(.895)[1:-1],satin,.008)
        line(belt(1.395)[1:-1],black,.006)
        for y in (2.224,3.151):
            line([side(y,z,.003) for z in h[2:20]],shadow,.0036)
        line([side(y,z,.002) for y,z in ((1.318,.198),(1.32,.461),(1.282,.533),
            (1.194,.604),(1.171,.663),(1.192,.815),(1.22,.927))],shadow,.004)
        for y in (1.447,2.416):
            m.ball(side(y,.765),(.014,.102,.026),black,12,5)
            m.tube(side(y-.092,.773,.015),side(y+.086,.773,.02),.015,silver,9)
        for z,w,mat in ((.229,.012,black),(.47,.021,silver),(.489,.006,satin)):
            strip([(side(y,z,.004),side(y,z+w,.006))
                   for y in np.linspace(1.311,3.214,8)],mat)
        m.tube(side(3.09,.917),(s*.914,3.096,.973),.03,black,8)
        m.ball((s*.925,3.093,.999),(.103,.072,.063),silver,14,7)
        m.ball((s*.926,3.042,.995),(.094,.028,.056),black,12,6)
        m.ball((s*.926,3.028,.999),(.081,.021,.046),satin,12,6)
        if s==-1:
            line([side(.805+.084*cos(a),.752+.067*sin(a),.005)
                  for a in np.linspace(0,tau,21)],shadow,.0028)

        # Longitudinal runners sit on low rubber-mounted saddles.
        rail=[(.544,.493,1.446),(.566,.592,1.482),(.577,.696,1.500),
              (.582,1.157,1.511),(.584,1.895,1.513),(.582,2.315,1.503),
              (.572,2.493,1.467),(.562,2.571,1.411)]
        line([(s*x,y,z) for x,y,z in rail],satin,.017)
        for y,z in ((.606,1.457),(1.445,1.477),(2.417,1.459)):
            m.ball((s*.577,y,z),(.042,.138,.032),black,10,5)

        # Combination lamps curl from the hatch edge into the pillar. The
        # lower incandescent pod and the upper blade share an unlit red lens.
        def ribbon(rows,mat,d):
            strip([(tail(s*a,z,d),tail(s*b,z,d)) for z,a,b in rows],mat)
        lens=[(.732,.807,.901),(.751,.731,.945),(.786,.708,.972),
              (.855,.707,.976),(.921,.708,.963),(.978,.729,.949),
              (1.071,.755,.939),(1.185,.794,.912),(1.293,.823,.888),
              (1.339,.845,.864)]
        ribbon([(z,a-.012,b+.008) for z,a,b in lens],black,.011)
        ribbon(lens,red,.018)
        ribbon([(.779,.722,.95),(.816,.72,.964),(.848,.719,.971)],prism,.023)
        ribbon([(.798,.861,.944),(.828,.862,.946)],amber,.027)
        ribbon([(.871,.739,.943),(.924,.726,.936),(.974,.744,.919),
                (1.013,.776,.902)],running,.026)
        ribbon([(1.026,.781,.914),(1.122,.81,.909),(1.236,.843,.887),
                (1.278,.849,.871)],running,.024)
        for j in range(5):
            u=.766+.028*j
            z=.934+.009*sin(.8*j)
            r=.022+.015*sin(.8*j)
            ribbon([(z-r,u-.009,u+.009),(z+r,u-.009,u+.009)],hot,.03)
        for z in (.794,.816,.833):
            ribbon([(z,.73,.835),(z+.004,.73,.835)],chrome,.027)
        line([tail(s*u,z,.007) for u,z in ((0,.469),(.496,.469),(.611,.479),
              (.662,.516),(.682,.707),(.696,.904),(.755,1.122),
              (.81,1.323),(.856,1.41))],shadow,.004)
        strip([(tail(s*u,.733,.011),tail(s*u,.749,.014)) for u in half[:6]],chrome)
        strip([(tail(s*u,.315,.010),tail(s*u,.331,.009)) for u in half],black)
        ribbon([(.244,.752,.906),(.267,.744,.916),(.28,.761,.923)],red,.009)
        for u in (.369,.778):
            m.tube(tail(s*u,.39,.005),tail(s*u,.39,.007),.011,black,8)
        # The two air openings curve around the bumper, with a painted
        # bridge wide enough to take the plate between them.
        def grille(rows,face):
            loft([[nose(s*f*w,z,d) for f in (0,.29,.57,.79,.94,1)]
                  for z,w,d in rows],face)
        grille(((.496,.412,.008),(.506,.444,.017),(.525,.464,.012),
                (.642,.514,.010),(.694,.552,.014),(.708,.561,.026),
                (.718,.575,.023),(.729,.594,.003)),
               lambda i,j:(graphite,black,shadow,shadow,graphite,satin,silver)[i])
        grille(((.213,.617,.002),(.236,.599,.019),(.251,.581,.013),
                (.329,.546,.013),(.349,.504,.020),(.363,.491,.002)),
               lambda i,j:(black,graphite,shadow,black,silver)[i])
        for z,width in ((.264,.573),(.302,.542),(.546,.47),(.596,.49),(.646,.517)):
            grille(((z,width,.014),(z+.003,width,.028),(z+.010,width,.029),
                    (z+.017,width,.014)),
                   lambda i,j:satin if i==1 and z>.5 else graphite)
        strip([(nose(s*w,z,.026),nose(s*(w+.017),z,.019)) for z,w in
               ((.506,.439),(.525,.464),(.642,.514),(.694,.552),(.708,.561))],satin)

        # Recessed optics with a swept running light and two dished reflectors.
        outline=((.514,.605,.681),(.559,.567,.703),(.644,.552,.711),
                 (.742,.559,.722),(.833,.575,.736),(.91,.607,.739),
                 (.962,.657,.735),(.986,.695,.726))
        loft([[nose(s*u,lo+(hi-lo)*v,d) for u,lo,hi in outline]
              for v,d in ((-.048,.006),(.036,.023),(.14,.025),(.21,.016),
                          (.83,.015),(.953,.026),(1.03,.005))],
             lambda i,j:(black,satin,graphite,shadow,black,rubber)[i])
        strip([(nose(s*u,hi-.018,.042),nose(s*u,hi-.008,.038))
               for u,lo,hi in outline[:-1]],guide)
        strip([(nose(s*u,lo+.012,.033),nose(s*u,hi-.022,.034))
               for u,lo,hi in outline[-3:]],amber)
        for centre,z,r,material in ((.626,.629,.037,prism),(.78,.643,.046,lamp)):
            def ring(scale,d):
                return [nose(s*(centre+1.14*r*scale*cos(a)),z+r*scale*sin(a),d)
                        for a in np.linspace(0,tau,17)]
            loft([ring(k,d) for k,d in ((1.29,.016),(1.18,.038),(.97,.043),
                  (.81,.030),(.68,.044),(.36,.053),(.03,.055))],
                 lambda i,j:(black,satin,reflector,reflector,material,material)[i])
        # Outboard brake duct and its body-coloured rolled edge.
        duct=((.639,.265,.323),(.678,.248,.358),(.824,.257,.365),
              (.893,.283,.363),(.937,.324,.355))
        loft([[nose(s*u,lo+(hi-lo)*v,d) for u,lo,hi in duct]
              for v,d in ((-.19,.001),(0,.022),(.15,.014),(.82,.012),
                          (1,.023),(1.12,.002))],
             lambda i,j:(silver,black,shadow,graphite,silver)[i])
        line([nose(s*u,z,.003) for u,z in
              ((.485,.723),(.56,.757),(.611,.815),(.638,.847),(.68,.876))],shadow,.003)

    # Same oval and split chevron as the hatch, over the upper slats.
    oval=np.linspace(0,tau,21)
    loft([[(.074*k*cos(a),y,.615+.046*k*sin(a)) for a in oval]
          for k,y in ((1,4.509),(1,4.555),(.9,4.564),(.77,4.561),(.01,4.562))],
         lambda i,j:(black,satin,chrome,black)[i])
    line([(-.047,4.566,.625),(.004,4.566,.598),(.041,4.566,.632)],chrome,.006)
    m.box((0,4.566,.424),(.37,.047,.194),black)
    m.box((0,4.591,.424),(.347,.009,.177),satin)
    m.box((0,4.598,.424),(.33,.006,.165),enamel)
    for x in (-.107,.107):
        m.tube((x,4.600,.483),(x,4.605,.483),.007,graphite,6)

    # Upper hatch return, wiper pivot, blade, defrost conductors and inspection seals.
    strip([(tail(u,1.387,.018),tail(u,1.424,.076)) for u in grid[3:-3]],silver)
    strip([(tail(u,1.368,.014),tail(u,1.391,.035)) for u in grid[13:22]],brake)
    for z in np.arange(.995,1.3,.036):
        strip([(tail(u,z,.004),tail(u,z+.00085,.004)) for u in grid[9:-9]],satin)
    m.tube(tail(-.05,.953),tail(-.05,.953,.047),.025,black,10)
    line([tail(u,z,.04) for u,z in ((-.05,.953),(.067,.984),(.287,1.011))],black,.011)
    line([tail(u,z,.02) for u,z in ((.03,.99),(.199,1.002),(.362,1.009),(.551,1.017))],black,.009)
    for z,mat in ((1.032,blue),(1.078,green)):
        m.ball(tail(-.593,z,.006),(.049,.009,.018),mat,12,5)
        m.ball(tail(-.593,z,.011),(.033,.006,.004),enamel,8,4)
    m.ball(tail(0,.808,.009),(.062,.013,.037),chrome,15,7)
    m.ball(tail(0,.808,.017),(.053,.009,.03),black,12,6)
    line([(-.035,.039,.814),(0,.039,.795),(.033,.039,.824)],chrome,.004)
    for i in range(6):
        m.box((-.487+.026*i,.05,.588),(.017,.006,.018),satin)
    m.tube((.543,.209,.174),(.543,.079,.174),.047,satin,12)
    m.tube((.543,.083,.174),(.543,.078,.174),.039,shadow,12)
    m.box((0,.109,.622),(.366,.017,.186),black)
    m.box((0,.098,.622),(.33,.008,.165),enamel)
    for x in (-.107,.107):
        m.tube((x,.093,.681),(x,.087,.681),.008,satin,8)

    def stamp(x,z,bars,k):
        bits=[(0,1,1,.185),(.48,.5,.19,1),(.48,-.5,.19,1),(0,-1,1,.185),
              (-.48,-.5,.19,1),(-.48,.5,.19,1),(0,0,1,.185)]
        for bit in bars:
            dx,dz,w,l=bits[int(bit)]
            m.box((x+dx*k,.092,z+dz*k),(w*k,.003,l*k),ink)
            # The front registration reads the same way from the opposite end.
            u,v=-(x+dx*k),z+dz*k-.198
            m.quad(*[(u+a*w*k,4.602,v+b*l*k)
                     for a,b in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5))],ink)
    for x,num in zip((-.084,-.031,.066,.117),("012","02356","1256","01346")):
        stamp(x,.598,num,.034)
    stamp(.017,.601,"6",.015)
    stamp(-.133,.601,"056",.014)
    for x,num in zip((.017,.041,.064),("02356","012345","12")):
        stamp(x,.674,num,.013)
    for x in (-.071,-.043,-.015):
        stamp(x,.674,"01456",.011)

    # Cargo blind, overnight bag and a blanket visible through the backlight.
    bag=m.mat((.112,.044,.017),.852)
    wool=m.mat((.076,.089,.102),.924)
    skin=m.mat((.103,.055,.036),.74)
    hair=m.mat((.018,.013,.009),.84)
    m.box((0,1.58,.479),(1.345,2.736,.212),shadow)
    m.box((0,1.617,1.412),(1.251,2.155,.021),cloth)
    m.box((0,3.445,.837),(1.472,.464,.146),black)
    m.box((0,.81,.848),(1.493,1.124,.027),black)
    m.ball((-.34,.92,.922),(.289,.24,.145),bag,15,7)
    for x in (-.469,-.224):
        line([(x,.707,.876),(x,.791,1.035),(x,.919,1.075),(x,1.099,.997)],black,.017)
    m.ball((.165,.826,.888),(.261,.233,.093),wool,12,7)
    for s in (-1,1):
        for y,top in ((1.436,1.053),(2.379,1.127)):
            x=s*.391
            m.ball((x,y,.793),(.276,.098,.267),cloth,12,6)
            m.ball((x,y+.179,.593),(.241,.268,.069),cloth,11,6)
            for u in (-.073,.073):
                m.tube((x+u,y,.991),(x+u,y,top),.009,satin,6)
            m.ball((x,y,top),(.142,.074,.104),cloth,12,6)
    m.ball((.411,2.624,.903),(.217,.137,.27),wool,12,7)
    m.tube((.412,2.610,1.064),(.427,2.593,1.192),.068,skin,9)
    # Low cabin fill under the roof. The eyes sit below the brow and the
    # cheeks catch more light than the chin when viewed through the glass.
    shade=m.mat((.044,.023,.016),.79)
    cheek=m.mat((.131,.074,.047),.73)
    brow=m.mat((.023,.012,.009),.83)
    def face(x,y,z):
        return .414+x+.05*y,2.612+y-.05*x,1.205+z-.038*x
    sections=((-.107,.023,.072),(-.086,.058,.101),(-.062,.067,.112),
              (-.043,.074,.108),(-.022,.081,.117),(.002,.085,.116),
              (.014,.087,.109),(.024,.088,.108),(.037,.087,.119),
              (.064,.086,.112),(.091,.077,.089),(.117,.055,.068),(.133,.015,.031))
    def head(i,j):
        if j<4 or j>15 or i>9:
            return hair
        if i<3 or i in (5,6):
            return shade
        return cheek if i==4 and 7<=j<=12 else skin
    loft([[face(w*sin(t),d*cos(t),z) for t in np.linspace(-tau/2,tau/2,21)]
          for z,w,d in sections],head)
    loft([[face(k*w,d+(.016 if not k else 0.),z) for k in (-1,0,1)]
          for w,d,z in ((.015,.118,-.022),(.018,.121,-.013),
                        (.010,.116,.017),(.012,.114,.035))],
         lambda i,j:shade if i==0 else cheek)
    for sign in (-1,1):
        m.ball(face(sign*.086,.002,-.003),(.012,.024,.031),shade,8,4)
        m.ball(face(sign*.032,.103,.013),(.015,.006,.005),brow,8,4)
        line([face(sign*x,y,z) for x,y,z in
              ((.011,.119,.026),(.033,.112,.031),(.059,.09,.025))],brow,.004)
    line([face(-.022,.108,-.057),face(0,.114,-.055),face(.022,.108,-.057)],shade,.002)
    m.ball(face(0,-.033,.053),(.098,.093,.101),hair,12,6)
    # Mirror shroud and socket against the upper windscreen.
    m.tube((0,2.796,1.267),(0,2.775,1.379),.013,rubber,7)
    m.box((0,2.787,1.256),(.217,.04,.062),black,.13)
    m.ball((0,2.807,1.256),(.101,.014,.023),rubber,9,5)
    line([(.417+.168*cos(a),3.037-.05*sin(a),.929+.154*sin(a))
          for a in np.linspace(0,tau,17)],black,.016)
    for s in (-1,1):
        elbow=(.393+s*.219,2.768,.784)
        hand=(.417+s*.158,3.02,.965)
        m.tube((.393+s*.152,2.588,1.025),elbow,.064,wool,8)
        m.tube(elbow,hand,.046,wool,8)
        m.ball(hand,(.041,.052,.049),skin,9,5)

    # Static contact patch. Each axle owns a rolling set of cast wheel centres.
    for axle in axes:
        m.tube((-.742,axle,.311),(.742,axle,.311),.042,black,9)
        for s in (-1,1):
            m.tube((s*.659,axle,.219),(s*.434,axle+.157,.201),.029,satin,7)
            m.tube((s*.689,axle,.235),(s*.634,axle-.061,.567),.031,black,8)
            def wheel(x,r,a):
                return s*(.748+x),axle+r*cos(a),max(0.,.312+r*sin(a))
            ring=np.linspace(0,tau,25)
            tire=[(-.095,.19),(-.107,.261),(-.077,.303),(-.056,.315)]
            tire.extend(((.016,.316),(.022,.307),(.028,.316)))
            tire.extend(((.069,.313),(.092,.289),(.103,.259),(.094,.192),(-.095,.19)))
            loft([[wheel(x,r,a) for a in ring] for x,r in tire],rubber)
            start=len(m.points)
            loft([[wheel(x,r,a) for a in ring]
                  for x,r in ((-.075,.198),(.078,.192),(.099,.199),(.101,.18))],satin)
            for x0,x1,r,mat in ((.052,.071,.158,black),(.078,.107,.078,satin),
                                (.109,.11,.042,chrome)):
                m.tube(wheel(x0,0,0),wheel(x1,0,0),r,mat,16)
            for i in range(5):
                a=i*tau/5
                m.quad(wheel(.104,.065,a-.399),wheel(.104,.065,a+.399),
                       wheel(.099,.184,a+.206),wheel(.099,.184,a-.206),satin)
                m.quad(wheel(.106,.076,a-.274),wheel(.106,.076,a+.274),
                       wheel(.101,.183,a+.172),wheel(.101,.183,a-.172),chrome)
                m.tube(wheel(.105,.055,a),wheel(.11,.055,a),.009,black,6)
            m.spin(start,axle,.312)
