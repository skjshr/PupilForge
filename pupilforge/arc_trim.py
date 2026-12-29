"""Optional right screen surround for the wider boulevard eye positions."""

from math import cos, pi, sin

import numpy as np


def surround(m):
    """Add a swept A-pillar, scuttle corner and belt moulding to the cabin."""
    pad = m.mat((.025,.026,.027),.69,kind=5)
    cloth = m.mat((.043,.042,.040),.76,kind=5)
    shade = m.mat((.014,.016,.017),.63,kind=5)
    rubber = m.mat((.008,.009,.010),.57)
    satin = m.mat((.044,.049,.052),.36,.32)
    frit = m.mat((.004,.005,.006),.18,.038)

    def loft(rows, finishes):
        for front,back in zip(rows,rows[1:]):
            for j,finish in enumerate(finishes):
                m.quad(front[j],back[j],back[j+1],front[j+1],finish)

    # The narrow forward edge is embedded in the glass seal. Wrap the cloth
    # around the inner radius before the rubber return to the door aperture.
    stations = (
        (.627,.926,.772,1.48),(.606,.874,.857,1.30),
        (.596,.835,.911,1.16),(.594,.769,.978,1.066),
        (.588,.665,1.071,1.),(.581,.548,1.178,.948),
        (.566,.420,1.301,.936),(.542,.308,1.414,.956),
        (.518,.209,1.525,1.026),(.493,.118,1.622,1.197),
        (.473,.046,1.671,1.438),(.462,-.026,1.701,1.591))
    profile = ((.005,.013),(0,.005),(.001,-.005),(.002,-.009),
               (-.009,-.015),(-.021,-.024),(-.031,-.038),
               (-.034,-.055),(-.036,-.076),(-.033,-.088),(-.028,-.097),
               (-.025,-.100),(-.022,-.100),(-.020,-.102),(-.018,-.103),
               (-.008,-.105),(-.001,-.111),(.004,-.121),(.016,-.122))
    loft([[(x+dx*scale,y+.66*dy*scale,z) for dx,dy in profile]
          for x,y,z,scale in stations],
         (frit,frit,satin,rubber,shade,cloth,cloth,cloth,cloth,cloth,shade,rubber,shade,shade,rubber,
          satin,rubber,frit))

    # Continuous cowl return. The forward edge runs under the existing
    # bonnet; the rear edge is buried beneath the rolled pad at the demister.
    rows = []
    for x,y,z in ((.356,1.051,.796),(.422,1.026,.821),
                  (.478,.994,.848),(.527,.956,.868),
                  (.564,.919,.884),(.596,.880,.894),(.629,.835,.897)):
        rows.append([(x,1.204,.646),(x,1.124,.706),(x,y+.024,z-.029),
                     (x,y+.012,z-.008),(x,y+.005,z),(x,y-.013,z+.004),
                     (x,.801,.852),(x,.702,.822),(x,.591,.724)])
    loft(rows,(rubber,rubber,frit,frit,satin,shade,pad,pad))

    # Door cap and the triangular sail below the quarter light. The inner
    # pad wraps down inside the door while the outer glass run stays narrow.
    _door(m,pad,shade,rubber,satin,frit)


def _door(m, pad, shade, rubber, satin, frit):
    """Driver's door card, belt seal and lower fascia in the mirror-glance view."""
    leather = m.mat((.042,.037,.035),.63,kind=5)
    grain = m.mat((.031,.032,.034),.52,kind=5)
    seam = m.mat((.005,.006,.007),.71)
    floor = m.mat((.015,.016,.018),.94,kind=5)
    stitch = m.mat((.154,.127,.105),.71)
    brushed = m.mat((.218,.234,.24),.273,.75)
    dark = m.mat((.069,.074,.079),.295,.68)
    light = m.mat((.036,.054,.068),.35,emit=(.014,.025,.038))
    symbol = m.mat((.165,.18,.19),.48,emit=(.066,.085,.106))

    def sweep(rows, finishes):
        p = np.asarray(list(rows))
        def unit(a):
            return a/np.maximum(1.e-12,np.linalg.norm(a,axis=-1,keepdims=True))
        along = unit(np.gradient(p,axis=0))
        across = unit(np.diff(p,axis=1))
        # Smooth only within one upholstery panel. The chrome accents and
        # leather folds have their own normals so the glints stay narrow.
        for j,finish in enumerate(finishes):
            lo = hi = across[:,j]
            if j and finishes[j-1]==finish:
                lo = lo+across[:,j-1]
            if j+1<len(finishes) and finishes[j+1]==finish:
                hi = hi+across[:,j+1]
            a,b = unit(np.cross(along[:,j],lo)),unit(np.cross(along[:,j+1],hi))
            for i in range(len(p)-1):
                m.quad(p[i,j],p[i+1,j],p[i+1,j+1],p[i,j+1],finish,
                       normals=(a[i],a[i+1],b[i+1],b[i]))

    def crown(y):
        return .922-.034*(y-.302)**2-.037*max(0,(y-.552)/.25)**2+.004*np.sin(9*y-.8)

    def core(y):
        return .510+.049*(y-.231)**2+.011*max(0,(y-.523)/.279)**2-.006*np.cos((y-.204)*8.)

    def accent(y):
        return min(crown(y)-.082,.798+.042*y+.016*np.sin((y-.28)*4.1))

    def section(y):
        z,x,a = crown(y),core(y),accent(y)
        return [(xx,y,zz) for xx,zz in (
            (.623,.209),(.623,z-.024),(.611,z-.003),(.604,z+.004),
            (.596,z+.001),(.589,z-.009),(.566,z-.012),(.542,z-.019),
            (x+.015,z-.031),(x+.006,z-.044),(x+.003,z-.057),
            (x+.002,a+.022),(x+.004,a+.017),(x+.011,a+.013),
            (x+.009,a+.010),(x+.005,a+.008),(x+.005,a+.005),
            (x+.013,a+.002),(x+.016,a),(x+.016,a-.0016),
            (x+.023,a-.007),(x+.027,a-.029),(x+.024,a-.076),
            (x+.014,a-.118),(x+.019,.549),(x+.021,.510),
            (x+.028,.460),(x+.044,.338),(x+.037,.283),
            (x+.024,.264),(x+.017,.209))]
    ys = np.linspace(-.412,.803,47)
    sweep([section(y) for y in ys],
          (shade,frit,rubber,satin,rubber,pad,pad,pad,pad,pad,
           pad,pad,rubber,dark,brushed,satin,dark,seam,light,
           seam,leather,leather,leather,leather,grain,grain,grain,grain,shade,shade))
    _door_details(m, sweep, core, crown)

    # Behind the end of the dash, the hinge-side bolster meets the sill and
    # carpet. Extend all three way past the field of view during a head turn.
    m.box((.089,.177,.205),(1.073,1.432,.052),floor)
    m.box((.121,.838,.482),(1.049,.104,.586),shade)
    m.box((.601,.171,.406),(.041,1.277,.390),shade)
    m.box((.491,.131,.256),(.121,1.209,.064),rubber)
    apron=[]
    for x in (-.48,-.14,.153,.289,.390,.447,.473,.49,.507,.515,.519):
        bend=max(0,(x-.387)/.132)**2
        apron.append([(x,y+.066*bend,z-.013*bend) for y,z in (
            (.627,.757 if abs(x)<.32 else .820),(.588,.747),(.574,.704),(.574,.682),
            (.577,.677),(.578,.672),(.591,.654),(.628,.626),
            (.657,.607),(.676,.586),(.683,.539),(.699,.402),
            (.741,.278),(.818,.216))])
    sweep(apron,(pad,pad,pad,pad,rubber,shade,shade,shade,shade,shade,shade,floor,floor))
    # The moulded kick panel turns outward to the door seal and inward to
    # the sill, hiding the metal bulkhead behind the dashboard end cap.
    kick=[]
    for z,x,y in ((.189,.396,.504),(.286,.413,.517),(.309,.424,.523),
                  (.372,.442,.549),(.474,.456,.576),(.608,.462,.598),
                  (.651,.454,.615),(.709,.435,.625)):
        kick.append([(xx,yy,z) for xx,yy in (
            (x-.035,.804),(x-.003,y+.087),(x,y+.041),(x+.006,y+.019),
            (x+.015,y+.002),(x+.028,y-.010),(.520,y-.016),
            (.533,y-.009),(.549,y+.012),(.562,.792))])
    sweep(kick,(floor,floor,shade,shade,shade,shade,rubber,rubber,rubber))

    # Soft elbow pad sweeps up to the switch pack. A shadow gap below the
    # grip leaves the lower door pocket in shade, even in the mirror view.
    def height(y):
        return .615+.090*max(0,min(1,(y+.088)/.582))**2-1.87*max(0,y-.418)**2
    def side(y):
        return .414+.021*(y+.06)**2
    arm=[]
    for y in np.linspace(-.352,.594,39):
        x,h=side(y),height(y)
        t=max(0,min(1,(y-.391)/.193))
        taper=1-t*t*(3-2*t)
        arm.append([(.557+taper*(xx-.557),y,z) for xx,z in (
            (.551,h-.119),(.513,h-.098),(x+.020,h-.078),
            (x+.006,h-.055),(x-.001,h-.024),(x,h-.016),
            (x+.006,h-.008),(x+.015,h-.003),(x+.034,h),
            (.500,h-.002),(.524,h-.008),(.553,h-.020))])
    sweep(arm,(seam,shade,shade,leather,leather,leather,leather,
               leather,leather,leather,leather))
    for i in range(79):
        y=-.166+.0065*i
        m.quad((side(y)+.011,y,height(y)-.004),
               (side(y+.004)+.011,y+.004,height(y+.004)-.004),
               (side(y+.004)+.012,y+.004,height(y+.004)-.0035),
               (side(y)+.012,y,height(y)-.0035),stitch)

    def console(x,y,lift):
        return x+.078*max(0,y-.277),y,height(y)+lift
    frame=[]
    for y,w in ((.137,.028),(.143,.037),(.172,.039),(.255,.038),
                (.344,.036),(.390,.034),(.401,.027)):
        frame.append([console(.472+x*w,y,h) for x,h in
                      ((-1.04,-.004),(-1,.001),(-.95,.002),
                       (-.91,.001),(.91,.001),(.95,.002),(1,.001),(1.04,-.004))])
    sweep(frame,(shade,dark,satin,rubber,satin,dark,shade))
    for x in (.456,.488):
        for y in (.216,.286):
            tabs=[]
            for v,z in ((-.025,.001),(-.021,.006),(.013,.009),
                        (.021,.013),(.026,.013),(.027,.000)):
                tabs.append([console(x+u,y+v,z+dz) for u,dz in
                             ((-.014,-.004),(-.012,0),(.012,0),(.014,-.004))])
            sweep(tabs,(satin,grain,shade))
            for v in (-.004,.004):
                m.quad(console(x-.005,y+v,.009),console(x+.005,y+v,.009),
                       console(x+.005,y+v+.001,.009),console(x-.005,y+v+.001,.009),symbol)
            for u in (-.005,.004):
                m.quad(console(x+u,y-.004,.009),console(x+u+.001,y-.004,.009),
                       console(x+u+.001,y+.004,.009),console(x+u,y+.004,.009),symbol)
    m.tube(console(.472,.363,.001),console(.472,.360,.013),.022,shade,16)
    m.tube(console(.472,.36,.013),console(.472,.36,.015),.020,dark,16)
    m.tube(console(.472,.36,.015),console(.472,.36,.016),.017,rubber,16)


def _door_details(m, sweep, core, crown):
    """Near side of the driver's door during the brief mirror check."""
    rubber=m.mat((.007,.008,.010),.67)
    shadow=m.mat((.002,.002,.003),.92)
    abs_black=m.mat((.018,.019,.022),.48)
    moulding=m.mat((.034,.033,.032),.57,kind=5)
    welt=m.mat((.043,.039,.038),.55,kind=5)
    thread=m.mat((.113,.099,.091),.76)
    graphite=m.mat((.086,.089,.091),.32,.34)
    mesh=m.mat((.057,.060,.062),.45,.18)
    satin=m.mat((.213,.216,.220),.268,.68)
    bright=m.mat((.411,.419,.428),.142,.9)
    marking=m.mat((.163,.172,.181),.56,emit=(.048,.053,.063))

    # Sitting in the footprint of the triangular sail, the tweeter points
    # both upward and rearward. The base wraps over the window scraper.
    sail=[]
    for y,x,z in ((.506,.583,.917),(.531,.562,.925),(.558,.550,.937),
                  (.583,.542,.956),(.612,.535,.977),(.636,.531,.993),
                  (.656,.530,.998),(.667,.535,.996),(.685,.557,.976),
                  (.694,.575,.948)):
        sail.append([(.593,y,.896),(x+.007,y,.900),(x,y,.911),
                     (x-.003,y,.916),(x-.003,y,.920),(x,y,.922),
                     (x+.008,y,z-.006),(x+.011,y,z-.002),(x+.015,y,z),
                     (x+.019,y,z-.001),(.588,y,z-.006)])
    sweep(sail,(rubber,rubber,rubber,abs_black,abs_black,
                        moulding,abs_black,abs_black,rubber,rubber))
    for cap in (sail[0],sail[-1]):
        for a,b in zip(cap[1:],cap[2:]):
            m.tri(cap[0],a,b,rubber)
    centre=np.array((.528,.630,.947))
    out=np.array((-1.,-.429,.343))
    out/=np.linalg.norm(out)
    side=np.array((out[1],-out[0],0.))
    side/=np.linalg.norm(side)
    up=np.cross(side,out)

    def grille(u,v,d):
        return centre+side*u+up*v+out*d

    def profile(a):
        return [grille(r*cos(a),r*sin(a),d) for r,d in (
            (.037,-.026),(.035,-.011),(.034,-.006),(.032,-.002),(.030,0),
            (.029,.0002),(.028,-.0004),(.027,0),(.026,.0007),(.025,.0005),
            (.024,-.0002),(.023,-.0008),(.016,-.00035),(.008,-.00005),(.0001,0))]
    sweep((profile(j*pi/24) for j in range(49)),
                (moulding,moulding,moulding,abs_black,abs_black,rubber,
                 graphite,satin,graphite,rubber,abs_black,mesh,mesh,mesh))
    # Countersunk punched pattern, regular staggered rows on a shallow dome.
    for row in range(-9,10):
        for col in range(-8,9):
            u,v=.0028*(col+.5*(row%2)),.002425*row
            if u*u+v*v>.022**2:
                continue
            h=.00015-1.42*(u*u+v*v)
            edge=[grille(u+.00103*cos(a*pi/3),v+.00103*sin(a*pi/3),h) for a in range(6)]
            m.quad(edge[0],edge[1],edge[2],edge[3],shadow)
            m.quad(edge[3],edge[4],edge[5],edge[0],shadow)

    # Door core and beltline follow the companion arc_trim door card.
    def rail(y):
        return [(x,y,crown(y)+h) for x,h in (
            (.564,-.015),(.571,-.009),(.577,-.008),(.578,-.010),
            (.582,-.009),(.586,-.004),(.588,.001),(.592,.004),
            (.593,.007),(.597,.008),(.600,.006),(.601,.003),(.605,.001))]
    sweep((rail(y) for y in np.linspace(-.25,.646,29)),
                (abs_black,abs_black,rubber,shadow,rubber,rubber,
                 rubber,graphite,graphite,abs_black,rubber,rubber))

    # Folded upper bolster with a sunken running stitch below the belt.
    def roll(y):
        a=core(y)
        bulge=.009*max(0.,1-((y-.237)/.323)**2)**2
        end=max(0.,min(1.,(y-.538)/.095))
        tuck=end*end*(3-2*end)
        return [(x+.013*tuck,y,crown(y)-d-.011*tuck) for x,d in (
            (.579,.016),(.570,.009),(.553,.009),(.542,.011),
            (a+.024,.016),(a+.019,.023),(a+.015,.028),
            (a+.013,.029),(a+.010,.029),(a+.005,.032),
            (a+.001-bulge*.4,.038),(a-.001-bulge,.049),
            (a-bulge*.81,.059),(a+.003,.068),(a+.010,.073))]
    sweep((roll(y) for y in np.linspace(-.225,.646,43)),
                (moulding,)*6+(rubber,welt,welt)+(moulding,)*5)
    def stitch(y,d):
        return core(y)+.0188-.79*(d-.023),y,crown(y)-d+.00047
    for i in range(88):
        y=.038+.0058*i
        m.quad(stitch(y,.023),stitch(y+.0038,.0231),
               stitch(y+.0038,.024),stitch(y,.0239),thread)

    # The release lever sits proud of a recessed cup. Its polished upper
    # chamfer rolls away from a scuffed satin thumb face into a dark heel.
    def pull(y,z,d):
        return core(y)+d,y,.759+.069*(y-.352)+z
    def bezel(a):
        c,s=cos(a),sin(a)
        u=np.sign(c)*abs(c)**.55
        v=np.sign(s)*abs(s)**.68*(1+.20*c)
        return [pull(.354+w*u,h*v,d) for w,h,d in (
            (.126,.050,.031),(.123,.048,.018),(.119,.045,.012),
            (.116,.043,.007),(.113,.041,.003),(.110,.039,.001),
            (.109,.038,.0005),(.108,.037,.001),(.106,.035,.004),
            (.104,.034,.006),(.100,.031,.013))]
    recess=[bezel(i*pi/32) for i in range(65)]
    sweep(recess,
                (welt,welt,welt,abs_black,abs_black,graphite,
                 satin,graphite,rubber,shadow))
    for a,b in zip(recess,recess[1:]):
        m.tri(a[-1],b[-1],pull(.354,0,.015),shadow)
    sections=[]
    for y,z,d,k in ((.268,-.003,.004,.06),(.2685,-.003,.003,.44),
                     (.270,-.003,.001,.67),(.273,-.003,-.003,.83),
                     (.277,-.003,-.006,.92),(.285,-.002,-.008,.96),(.296,-.001,-.009,1),
                     (.340,.002,-.011,1.07),(.383,.007,-.009,1.2),
                     (.402,.009,-.006,1.28),(.415,.009,.001,1.34),
                     (.420,.008,.010,1.27),(.421,.007,.019,1.1)):
        sections.append([pull(y,z+k*dz,d+k*dx) for dx,dz in (
            (.008,-.012),(-.003,-.011),(-.006,-.009),(-.008,-.007),
            (-.009,-.004),(-.009,.001),(-.008,.004),(-.007,.007),
            (-.006,.009),(-.003,.011),(.002,.012),(.012,.011),(.016,.006),(.015,-.008),(.008,-.012))])
    sweep(sections,(rubber,abs_black,graphite,graphite,satin,satin,
                            satin,bright,bright,bright,satin,graphite,abs_black,abs_black))
    # A short ribbed lock rocker below the existing red witness mark.
    lock=m.mat((.272,.013,.006),.47,emit=(.016,.0008,.0004))
    m.box(pull(.439,.005,.010),(.021,.017,.036),rubber)
    m.box(pull(.439,.015,-.001),(.002,.011,.006),lock)
    for j in range(4):
        y=.431+j*.004
        m.tube(pull(y,-.008,-.0007),pull(y,.006,-.0013),.00145,abs_black,7)

    # Tactile mirror selector next to the driver's window rockers.
    dial=np.array((.4785,.360,.615+.090*((.360+.088)/.582)**2+.016))
    def knob(a):
        return [dial+np.array((r*cos(a),r*sin(a),d)) for r,d in (
            (.020,-.006),(.020,-.002),(.019,0),(.017,.0007),
            (.016,.0004),(.014,.001),(.014,.007),(.013,.009),
            (.012,.010),(.009,.009),(.0001,.008))]
    sweep((knob(j*pi/20) for j in range(41)),
                (rubber,abs_black,graphite,satin,rubber,abs_black,
                 graphite,graphite,abs_black,abs_black))
    for j in range(4):
        a=j*pi/2
        r=np.array([cos(a),sin(a),0])
        t=np.array([-sin(a),cos(a),0])
        p=dial+np.array([0,0,.010])
        m.tri(p+r*.011,p+r*.007+t*.002,p+r*.007-t*.002,marking)
