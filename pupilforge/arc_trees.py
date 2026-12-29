"""Winter trees along the lower street, in the unbent coordinates of the viaduct."""
from math import cos, sin, tau, sqrt
from random import Random


def _unit(v):
    x,y,z=v
    length=sqrt(x*x+y*y+z*z)
    return x/length,y/length,z/length


def _cross(a,b):
    x,y,z=a
    i,j,k=b
    return y*k-z*j,z*i-x*k,x*j-y*i


def _offset(p,d,s=1.):
    return p[0]+s*d[0],p[1]+s*d[1],p[2]+s*d[2]


def _wood(m,points,radii,material,sides):
    """One continuous tapered limb. Transport the ring to avoid twisting at elbows."""
    across=(0.,1.,0.)
    last=None
    for i,(p,radius) in enumerate(zip(points,radii)):
        axis=_unit(_offset(points[min(i+1,len(points)-1)],points[max(0,i-1)],-1))
        up=_unit(_cross(axis,across))
        across=_cross(up,axis)
        normals=[_offset((across[0]*cos(tau*j/sides),across[1]*cos(tau*j/sides),
                          across[2]*cos(tau*j/sides)),up,sin(tau*j/sides))
                 for j in range(sides)]
        ring=[_offset(p,n,radius) for n in normals]
        if last:
            for j in range(sides):
                m.quad(last[j-1],last[j],ring[j],ring[j-1],material,
                       (previous[j-1],previous[j],normals[j],normals[j-1]))
        last,previous=ring,normals
    for j in range(2,sides):
        m.tri(last[0],last[j-1],last[j],material)


def build(m):
    # These pits line the lower service road. Its streetlights start at
    # -5.63 m. There is a gap at the entrance to the hotel arcade.
    bark=m.mat((.051,.039,.028),.61)
    wet=m.mat((.029,.023,.019),.331)
    shoot=m.mat((.078,.057,.039),.49)
    ochre=m.mat((.182,.098,.027),.61)
    copper=m.mat((.092,.053,.019),.69)
    soil=m.mat((.026,.021,.016),.86)
    kerb=m.mat((.124,.119,.105),.47)
    ground=-5.63

    def tree(x,y,height,spread,girth,seed,retained):
        rng=Random(seed)
        pick=rng.uniform
        tips=Random(seed+309)
        azimuth=pick(0,tau)
        mound=(x,y,ground)
        m.box((x,y,ground-.125),(1.72,2.14,.25),soil)
        for s in (-1,1):
            m.box((x+.869*s,y,ground-.07),(.111,2.29,.232),kerb)
            m.box((x,y+1.096*s,ground-.071),(1.68,.103,.232),kerb)
        for j in range(5):
            a=azimuth+j*tau/5
            root=(cos(a),sin(a),0)
            end=_offset(mound,root,pick(.46,.773))
            _wood(m,[(x,y,ground+.39),_offset((x,y,ground+.093),root,.292),
                     (end[0],end[1],ground-.054)],(.147,.101,.034),wet,5)

        # Pruning leaves a clear trunk under the first fork. Its leader
        # leans towards the open street, away from the shop fronts.
        lean=pick(-.62,.16)
        sweep=pick(-.74,.74)
        trunk=[(x+lean*t+.121*sin(t*9),y+sweep*t+.114*sin(t*15),ground+t*height)
               for t in (0,.05,.18,.297,.343,.387,.456,.529,.618,.724)]
        _wood(m,trunk,[girth*d for d in (1.46,1.11,1.,.94,.89,.77,.62,.46,.34,.164)],
              bark,9)

        def leaf(tip,a):
            # Fold each remaining dry leaf along its central vein.
            offset=(cos(a),sin(a),pick(-1.54,.36))
            end=_offset(tip,offset,pick(.078,.154))
            centre=_offset(_offset(tip,offset,.056),(0,0,1),.018)
            across=(-sin(a),cos(a),0.)
            for side in (-1,1):
                wing=_offset(centre,across,.037*side)
                m.tri(tip,wing,centre,ochre)
                m.tri(wing,end,centre,copper if side==1 else ochre)

        def limb(start,angle,run,rise,radius,order):
            # Lower limbs reach out before turning upward. After a fork
            # the leading shoot remains longer than the lateral shoots.
            segments=(2,3,4,6)[order]
            curve=pick(-.54,.54)
            points=[start]
            widths=[radius]
            for i in range(1,segments+1):
                t=i/segments
                a=angle+curve*t+pick(-.12,.12)
                r=run*(t+.254*t*(1-t))
                h=rise*(t-.31*t*(1-t))
                points.append(_offset(start,(r*cos(a),r*sin(a),h+pick(-.036,.036))))
                widths.append(radius*(1-.79*t))
            _wood(m,points,widths,shoot if order<2 else bark,(3,3,4,6)[order])
            if order>=2:
                # New shoots at the cut ends of pruned limbs. The upper
                # twigs bend toward the sky, unlike the low lateral spurs.
                for j in range(1+(order==3)):
                    a=angle+curve+(-1 if j==0 else 1)*tips.uniform(.21,1.14)
                    r=tips.uniform(.17,.35)*(1.6 if order==3 else 1.)
                    h=tips.uniform(.16,.55)*(1.72 if order==3 else 1.)
                    p=_offset(points[-1],(r*.57*cos(a),r*.57*sin(a),h*.46))
                    apex=_offset(points[-1],(r*cos(a+.29),r*sin(a+.29),h))
                    w=widths[-1]*(.73 if j==0 else .51)
                    _wood(m,[points[-1],p,apex],(w,w*.56,w*.14),shoot,3)
                    if tips.random()<.72:
                        b=a+tips.uniform(.78,1.67)
                        lateral=_offset(p,(r*.69*cos(b),r*.69*sin(b),h*.33))
                        _wood(m,[p,lateral],(w*.35,w*.08),shoot,3)
            if not order:
                if rng.random()<retained:
                    for k in range(rng.randint(1,4)):
                        leaf(points[-1],angle+2.4*k)
                return
            side=rng.choice((-1,1))
            for j,index in enumerate(((1,2),(1,2,3),(1,2,3,5))[order-1]):
                if order==1 and j==0 and rng.random()<.34:
                    continue
                side=-side
                a=angle+curve*index/segments+side*pick(.51,1.39)
                reach=pick(.29,.51)*run+(.15 if order==1 else .26)
                lift=rise*pick(.27,.51)*(.97-.36*index/segments)
                limb(points[index],a,reach,lift,widths[index]*.65,order-1)

        for i in range(7):
            t=(6-i)/6
            angle=azimuth+2.40*i+pick(-.36,.36)
            reach=spread*(.18+.55*t)*pick(.82,1.17)
            length=height*(.213+.121*t)*pick(.81,1.24)
            limb(trunk[i+3],angle,reach,length,girth*(.21+.328*t),3)

    tree(15.91,-1.414,14.35,3.475,.249,789,.157)
    tree(14.81,10.71,12.68,3.143,.209,320,.026)
    tree(11.53,20.4,11.81,2.641,.197,841,.114)
    tree(10.14,49.1,17.99,4.66,.299,242,.032)
    tree(11.21,72.7,16.54,4.73,.28,895,.164)
