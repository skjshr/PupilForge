"""Optional right screen surround for the wider boulevard eye positions."""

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
               (-.033,-.061),(-.028,-.088),(-.018,-.103),
               (-.008,-.105),(-.001,-.111),(.004,-.121),(.016,-.122))
    loft([[(x+dx*scale,y+.66*dy*scale,z) for dx,dy in profile]
          for x,y,z,scale in stations],
         (frit,frit,satin,rubber,shade,cloth,cloth,cloth,shade,rubber,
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
    m.quad((.585,.509,.903),(.565,.657,1.012),
           (.573,.721,.925),(.603,.777,.865),shade)
    m.quad((.585,.509,.903),(.565,.657,1.012),
           (.571,.660,1.019),(.589,.506,.907),rubber)


def _door(m, pad, shade, rubber, satin, frit):
    """Driver's door card, belt seal and lower fascia in the mirror-glance view."""
    leather = m.mat((.042,.037,.035),.63,kind=5)
    grain = m.mat((.031,.032,.034),.52,kind=5)
    seam = m.mat((.005,.006,.007),.71)
    floor = m.mat((.015,.016,.018),.94,kind=5)
    stitch = m.mat((.154,.127,.105),.71)
    bright = m.mat((.444,.466,.477),.176,.87)
    brushed = m.mat((.218,.234,.24),.273,.75)
    dark = m.mat((.069,.074,.079),.295,.68)
    light = m.mat((.036,.054,.068),.35,emit=(.014,.025,.038))
    symbol = m.mat((.165,.18,.19),.48,emit=(.066,.085,.106))

    def sweep(rows, finishes):
        p = np.asarray(rows)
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
        return .923-.034*(y-.302)**2-.037*max(0,(y-.552)/.25)**2

    def core(y):
        return .510+.049*(y-.231)**2+.011*max(0,(y-.523)/.279)**2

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
    # A raised welt with two rows of short thread passes.
    def point(v,d):
        x=core(v)+.00565-.232*(d-.044)
        return x,v,crown(v)-d
    for i in range(114):
        y=-.146+i*.0062
        for dz in (.045,.050):
            m.quad(point(y,dz),point(y+.0041,dz+.00027),
                   point(y+.0041,dz+.00105),point(y,dz+.00078),stitch)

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

    # Recessed release cup, with a raised tapered bright-metal lever. The
    # pivot sits at the forward end; the free end curves back into the cup.
    def handle(y,z,depth):
        return core(y)+depth,y,.759+.069*(y-.352)+z
    def ring(width,height,depth):
        path=[]
        for a in np.linspace(0,2*np.pi,41):
            c,s=np.cos(a),np.sin(a)
            y=.354+width*np.sign(c)*abs(c)**.55
            z=height*np.sign(s)*abs(s)**.68*(1+.20*c)
            path.append(handle(y,z,depth))
        return path
    cups=[ring(*args) for args in ((.117,.041,.035),(.112,.039,.012),
          (.109,.038,.006),(.105,.035,.005),(.100,.031,.008),(.091,.026,.018))]
    sweep(list(zip(*cups)),(leather,shade,dark,frit,seam))
    for a,b in zip(cups[-1],cups[-1][1:]):
        m.tri(a,b,handle(.354,0,.017),seam)

    lever=[]
    for y,h,d,scale in ((.271,-.003,.003,.18),(.274,-.003,-.002,.66),
            (.286,-.002,-.007,.88),(.323,.001,-.010,1),
            (.376,.006,-.009,1.16),(.405,.009,-.004,1.26),
            (.417,.010,.006,1.22),(.419,.009,.018,.90)):
        lever.append([handle(y,h+v*scale,d+dx*scale) for dx,v in (
              (.005,-.009),(-.003,-.008),(-.006,-.005),(-.007,.002),
              (-.006,.006),(-.004,.009),(.000,.010),(.011,.010),
              (.012,.006),(.011,-.007),(.005,-.009))])
    sweep(lever,(dark,satin,brushed,brushed,bright,bright,brushed,dark,satin,dark))
    lock=m.mat((.272,.013,.006),.47,emit=(.016,.0008,.0004))
    m.box(handle(.439,.005,.012),(.021,.017,.036),rubber)
    m.box(handle(.439,.015,.001),(.002,.011,.006),lock)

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
