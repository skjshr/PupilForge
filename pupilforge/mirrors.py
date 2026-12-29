"""Door mirror with a convex reflector, folded lip and painted upper fairing."""
from math import pi, sin, cos, copysign
import numpy as np


def wing(m):
    def unit(a):
        return a/np.linalg.norm(a)

    # The chief ray at the neutral shoulder position looks into the next lane.
    center = np.array((.817,.531,1.018))
    sight = unit(center-(.127,.027,1.298))
    normal = unit(unit(np.array((.384,-1.,-.036)))-sight)
    right = unit(np.cross((0.,0.,1.),normal))
    up = np.cross(normal,right)
    radius = 1.112
    silver = m.mat((.49,.54,.56),.005,.98,kind=38)
    black = m.mat((.008,.009,.012),.38,.14)
    graphite = m.mat((.028,.030,.033),.36,.24)
    gasket = m.mat((.005,.006,.007),.71)
    edge = m.mat((.211,.231,.247),.186,.69)
    paint = m.mat((.116,.127,.141),.24,.46,kind=3)
    steps = 64

    def signed(v):
        return copysign(abs(v)**.579,v)

    shape=[]
    for i in range(steps):
        a=i*2*pi/steps
        x,z=signed(cos(a)),signed(sin(a))
        shape.append((.115*x-.014*z,.068*z*(1-.062*x)-.017*x))

    def ring(scale,offset=0.):
        vertices=[]
        for u,v in shape:
            u*=scale
            v*=scale
            sag=(u*u+v*v)/(2*radius)
            p=center+u*right+v*up+(offset-sag)*normal
            vertices.append((p,unit(normal+(u*right+v*up)/radius)))
        return vertices

    prev=ring(.125)
    for j in range(steps):
        a,b=prev[j-1],prev[j]
        m.tri(center,a[0],b[0],silver,(normal,a[1],b[1]))
    # The optical normal is continuous through the triangle edges.
    for i in range(2,9):
        outer=ring(i/8)
        for j in range(steps):
            a,b,c,d=prev[j-1],outer[j-1],outer[j],prev[j]
            m.quad(a[0],b[0],c[0],d[0],silver,(a[1],b[1],c[1],d[1]))
        prev=outer
    for scale,depth,material in (
        (1.006,-.0007,edge),(1.02,-.003,gasket),(1.03,.006,black),
        (1.063,.014,graphite),(1.098,.015,black),(1.124,.012,graphite),
        (1.146,.005,graphite),(1.153,-.004,black),(1.15,-.008,gasket),
        (1.15,-.010,paint),(1.13,-.025,paint),(.98,-.053,paint),
        (.74,-.078,paint),(.42,-.096,paint),(.17,-.103,paint)):
        outer=ring(scale,depth)
        for j in range(steps):
            finish=black if material==paint and shape[j][1]<-.023 else material
            m.quad(prev[j-1][0],outer[j-1][0],outer[j][0],prev[j][0],finish)
        prev=outer
    for j in range(steps):
        m.tri(prev[j-1][0],prev[j][0],center-.105*normal,paint)

    # Fixed base, pivot and underside, just below the outer glass seal.
    sections=[]
    for x,y,z,w,h,finish in (
        (.610,.562,.893,.102,.057,gasket),(.631,.559,.897,.096,.049,gasket),
        (.637,.559,.898,.090,.046,graphite),(.648,.566,.903,.079,.036,black),
        (.687,.578,.919,.051,.020,black),(.727,.583,.925,.042,.018,black),
        (.761,.586,.929,.042,.019,black),(.775,.588,.937,.040,.020,graphite),
        (.783,.588,.951,.039,.024,gasket),(.794,.588,.966,.040,.023,black)):
        ring_points=[(x,y+w*cos(j*pi/12),z+h*signed(sin(j*pi/12))) for j in range(24)]
        if sections:
            for j in range(24):
                trim=edge if j==9 and x<.777 else finish
                m.quad(sections[j-1],sections[j],ring_points[j],ring_points[j-1],trim)
        sections=ring_points
    # Part of the car's own door is visible on the inner edge of a mirror.
    for y in (-.86,-1.826):
        for x,z,xx,zz,mat in ((.62,.914,.638,.894,black),(.638,.894,.659,.863,paint),
                               (.659,.863,.669,.81,paint),(.669,.81,.662,.29,paint)):
            m.quad((x,y,z),(xx,y,zz),(xx,y+.964,zz),(x,y+.964,z),mat)
