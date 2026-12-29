"""Pressed front panels, radiator openings and lamp optics for the fleet cab."""
from math import cos, sin, sqrt, tau

import numpy as np


def build(m, section, half, skin, paint, skirt, brushed, polished, plate):
    black=m.mat((.005,.006,.007),.75)
    graphite=m.mat((.022,.027,.030),.334,.42)
    nickel=m.mat((.233,.245,.253),.21,.77)
    foil=m.mat((.44,.47,.49),.13,.84)
    badge=m.mat((.012,.049,.083),.124,.47)
    cover=m.mat((.043,.058,.071),.069,.013,kind=4)
    low=m.mat((.74,.77,.79),.12,.06,emit=(45.,45.,52.))
    halo=m.mat((.46,.48,.52),.21,.17,emit=(3.9,4.,4.6))
    guide=m.mat((.49,.54,.59),.19,.11,emit=(5.6,5.9,6.7))
    turn=m.mat((.51,.182,.019),.19,.29,emit=(.48,.124,.012))

    # The bumper crown and the bonnet shoulder each return to the original
    # fender at full width. The lower and upper rails meet the floor and cowl.
    keys=(.156,.211,.247,.274,.310,.39,.401,.443,.482,.501,.530,.586,
          .641,.705,.748,.782,.809,.825,.850,.885,.958,.992)
    noses=(4.258,4.317,4.348,4.355,4.366,4.389,4.391,4.396,4.393,4.388,
           4.378,4.363,4.349,4.34,4.331,4.317,4.301,4.283,4.227,4.049,3.515,3.383)

    def face(u,z,depth=0.):
        w,_,nose,_,radius=section(z)
        edge=nose-radius
        a=abs(u)
        blend=min(1.,(z-.156)/.085,(.992-z)/.118)
        # Flare the top of the radiator throat. The lamp sweeps up as it
        # turns the corner; the short outer edge still lands on the wing.
        taper=min(1.,a/.58,(1.-a)/.42)
        band=max(0.,min(1.,(.802-z)/.255,(z-.409)/.121))
        v=a-.089*band*taper
        strength=.22+.214*blend
        sweep=strength*v*v+(1-strength)*(1-sqrt(max(0.,1-v**6)))
        fore=np.interp(z,keys,noses)
        y=fore+(edge-fore)*sweep
        roll=max(0.,min(1.,(z-.482)/.104,(.85-z)/.068))
        # Sweep the outer canthus up into the fender. The rise tapers to
        # zero at the side seam so the wing and hood share their outline.
        outer=max(0.,min((a-.856)/.134,(1.-a)/.01))
        toe=max(0.,min((z-.501)/.085,(.762-z)/.176))
        z+=.052*roll*max(0.,(a-.58)/.42)*min(1.,(1-a)/.055)+.086*outer*outer*toe
        return (1 if u>=0 else -1)*w*v, y+depth, z

    cols=[-u for u in half[:0:-1]]+half
    # Rectangular parameter cuts become flared openings on the swept shell.
    holes=[(-.58,.58,.247,.401),(-.58,.58,.530,.782)]
    for s in (-1,1):
        holes.extend(((min(s*.58,s*.99),max(s*.58,s*.99),.586,.782),
                      (min(s*.736,s*.925),max(s*.736,s*.925),.285,.443)))
    rows=sorted((*keys,.285))

    def finish(i,j):
        u=.5*(cols[j]+cols[j+1])
        z=.5*(rows[i]+rows[i+1])
        if any(a<u<b and c<z<d for a,b,c,d in holes):
            return None
        if z<.247:
            return skirt
        return paint

    skin([[face(u,z) for u in cols] for z in rows],finish)

    def strip(a,b,mat):
        for j in range(1,len(a)):
            m.quad(a[j-1],a[j],b[j],b[j-1],mat)

    for n,(a,b,c,d) in enumerate(holes):
        lamp=n in (2,4)
        us=[u for u in cols if a<=u<=b]
        zs=[z for z in rows if c<=z<=d]
        perimeter=([(u,c) for u in us]+[(b,z) for z in zs[1:]]+
                   [(u,d) for u in us[-2::-1]]+[(a,z) for z in zs[-2::-1]])
        # Rolled painted edge, bright lip, gasket, then the deep return
        # into the lamp bucket or the shadowed face of the radiator.
        def ring(du,dz,depth):
            return [face(u+du*(a+b-2*u)/(b-a),z+dz*(c+d-2*z)/(d-c),depth)
                    for u,z in perimeter]
        previous=ring(0,0,0)
        for du,dz,depth,mat in ((.006,.004,.003,paint),(.016,.011,.004,nickel),
                               (.020,.014,-.005,graphite),(.020,.014,-.09,black)):
            rim=ring(du,dz,depth)
            strip(previous,rim,mat)
            previous=rim
        def grid(depth):
            return [[face(u+.020*(a+b-2*u)/(b-a),
                          z+.014*(c+d-2*z)/(d-c),depth) for u in us] for z in zs]
        skin(grid(-.09),black)
        if lamp:
            skin(grid(-.005),cover)

    # Overlapping radiator fins behind the recessed slats. Each moulding
    # has a sloped upper surface, a thin plated leading edge and a dark heel.
    for large in (False,True):
        base,top=(.539,.768) if large else (.254,.391)
        for u in np.linspace(-.498,.498,19 if large else 13):
            strip([face(u-.006,z,-.082) for z in (base,top)],
                  [face(u+.006,z,-.074) for z in (base,top)],graphite)
        for z in ((.574,.618,.663,.708,.748) if large else (.287,.326,.363)):
            line=np.linspace(-.568,.568,15)
            profile=((-.014,-.054),(-.006,-.022),(.002,-.018),(.007,-.019),(.012,-.044))
            pts=[[face(u,z+h,depth) for u in line] for h,depth in profile]
            for j,mat in enumerate((black,graphite,nickel if large else graphite,graphite)):
                strip(pts[j],pts[j+1],mat)
    m.ball((0,4.326,.667),(.095,.027,.055),nickel,20,8)
    m.ball((0,4.333,.667),(.084,.024,.047),badge,20,8)
    for j in range(3):
        a=tau*j/3
        m.tri((0,4.359,.667),(.068*cos(a),4.358,.667+.037*sin(a)),
              (.038*cos(a+.82),4.359,.667+.024*sin(a+.82)),polished)

    for s in (-1,1):
        # Recessed projection lens and a separate unlit high-beam bowl.
        # All dimensions are in metres; the small condenser is 62 mm across.
        def optics(u,z,r,lit):
            def roundel(radius,depth):
                return [face(s*(u+radius*cos(t)/.86),z+radius*sin(t),depth)
                        for t in np.linspace(0,tau,21)]
            prev=roundel(r,-.081)
            for scale,depth,mat in ((1.,-.033,graphite),(.94,-.026,foil),
                                    (.82,-.029,nickel),(.65,-.056,foil),
                                    (.57,-.034,halo if lit else graphite),
                                    (.47,-.029,halo if lit else nickel)):
                rim=roundel(scale*r,depth)
                strip(prev,rim,mat)
                prev=rim
            for k in range(20):
                m.tri(prev[k],prev[k+1],face(s*u,z,-.021),low if lit else foil)
        optics(.783,.676,.062,True)
        optics(.652,.674,.042,False)
        # Diffusing light pipe follows the upper edge then hooks down at the
        # indicator, leaving a dark separation from the main light source.
        path=[.613,.664,.736,.785,.82,.856,.89,.916,.936,.951,.963]
        heights=[.744,.748,.749,.749,.749,.749,.748,.745,.74,.73,.718]
        def pipe(dz,depth):
            return [face(s*u,h+dz,depth) for u,h in zip(path,heights)]
        strip(pipe(.011,-.032),pipe(-.013,-.032),nickel)
        strip(pipe(.004,-.018),pipe(-.006,-.018),guide)
        for i,u in enumerate((.87,.89,.91,.93,.95)):
            z0=.63+.003*i*i
            strip([face(s*u,z,-.032) for z in (z0,.696)],
                  [face(s*(u+.014),z,-.038) for z in (z0+.006,.699)],
                  turn if i in (1,2,3) else nickel)
        # Trim around the lower brake duct and a small unlit auxiliary lens.
        for h in (.324,.359,.394):
            line=[s*u for u in (.75,.785,.82,.856,.89,.91)]
            strip([face(u,h,-.021) for u in line],
                  [face(u,h+.009,-.032) for u in line],graphite)
        center=face(s*.826,.363,-.032)
        m.ball(center,(.045,.019,.045),nickel,12,6)
        m.ball((center[0],center[1]+.009,center[2]),(.036,.018,.036),graphite,12,6)
        # Bonnet fold and shut line leading out of the lamp.
        for edge in (.612,.902):
            curve=[(s*(edge+.019*f),z) for f,z in enumerate((.825,.85,.885,.958,.992))]
            strip([face(u,z,.003) for u,z in curve],
                  [face(u+s*.007,z,.003) for u,z in curve],black if edge>.8 else paint)
    strip([face(u,.824,.002) for u in cols],[face(u,.829,.002) for u in cols],black)

    # Recessed brackets carry the regulation-size fleet plate. Its lettering
    # is stamped by the same geometry routine as the rear plate.
    m.box((0,4.392,.462),(.355,.042,.184),graphite)
    m.box((0,4.415,.462),(.337,.009,.170),brushed)
    m.box((0,4.421,.462),(.330,.005,.165),plate)
    for x in (-.116,.116):
        m.tube((x,4.423,.517),(x,4.429,.517),.006,polished,8)
