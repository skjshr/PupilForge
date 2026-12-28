"""Metre-scale office blocks, shop fronts and rooftops beside the expressway."""
from math import cos, sin, pi
from random import Random


BAY = 1.55
FLOOR = 3.30

# Near corner y, setback from route centre, width/depth in bays, floors visible
# above the deck, glass family, angle, rooftop sign, projecting sign.  Spaces
# between parcels are deliberate streets. Keep the leading skyline asymmetric.
LEFT = [
    (-17, 13, 10, 14,  9, 1, -.08,  0,  0),
    ( 10, 14, 10, 10,  7, 3,  .06,  0, 28),
    ( 31, 14.3,11, 17, 26, 0, .162, 0,  0),
    ( 65, 10,  9,  8,  6, 2,  .10, 22, 27),
    ( 80, 13,  8,  9,  8, 1,  .00,  0,  0),
    (101, 11, 12, 16, 13, 3, -.10,  0, 30),
    (134,  9,  8, 10,  8, 2,  .04, 25,  0),
    (154, 12, 15, 15, 21, 0,  .07,  0,  0),
    (185,  9,  9, 10,  6, 1, -.04, 20, 26),
    (208, 10, 15, 16, 14, 1,  .05,  0,  0),
]
RIGHT = [
    (-15, 10, 14, 15, 14, 0,  .09,  0,  0),
    ( 13, 16, 10, 11,  8, 3, -.05,  0,  0),
    ( 38, 11,  8,  9,  4, 2,  .09, 20, 29),
    ( 57, 10, 12, 13,  8, 1, -.04, 23,  0),
    ( 88,  9, 10, 10,  7, 2,  .03, 24, 26),
    (109, 16, 13, 15, 18, 0, -.08,  0,  0),
    (137, 10, 11,  9,  8, 3,  .01, 21, 31),
    (159, 10, 12, 13,  7, 1,  .02,  0,  0),
    (187, 10, 15, 16, 15, 0, -.12,  0,  0),
    (216, 11, 10, 12,  9, 2,  .04, 23, 28),
]

# Sign faces have luminous substrates and independently lit lettering.
INK = {
    20: ((1.62, 1.44, 1.13), (.75, .023, .008)),
    21: ((.023, .070, .14), (1.36, 2.60, 3.8)),
    22: ((.012, .23, .27), (2.9, 2.8, 2.47)),
    23: ((.028, .045, .094), (1.28, 2.17, 3.15)),
    24: ((.77, .073, .019), (3.42, 2.33, 1.70)),
    25: ((.88, .97, 1.05), (.016, .060, .111)),
    26: ((.015, .156, .305), (2.21, 2.92, 3.52)),
    27: ((.020, .032, .046), (3.36, 1.75, .81)),
    28: ((.071, .080, .066), (1.08, 1.85, 1.35)),
    29: ((.32, .025, .010), (2.49, 1.48, .72)),
    30: ((.74, .76, .69), (.013, .030, .039)),
    31: ((.012, .031, .087), (1.65, 2.37, 3.22)),
}


class Face:
    """Coordinates along a facade, out from its surface, and above the road."""
    def __init__(self, mesh, x, y, yaw):
        self.mesh = mesh
        self.x, self.y, self.yaw = x, y, yaw
        self.c, self.s = cos(yaw), sin(yaw)

    def at(self, u, out, z):
        return self.x + self.c*u + self.s*out, self.y + self.s*u - self.c*out, z

    def box(self, u, out, z, width, depth, height, mat):
        self.mesh.box(self.at(u, out, z), (width, depth, height), mat, self.yaw)

    def panel(self, u, out, z, width, height, mat):
        l, r = u-width/2, u+width/2
        lo, hi = z-height/2, z+height/2
        self.mesh.panel(self.at(l,out,hi), self.at(r,out,hi),
                        self.at(r,out,lo), self.at(l,out,lo), mat)


def build(m):
    rng = Random(382797)
    steel = m.mat((.117,.135,.147), .39, .56)
    black = m.mat((.031,.037,.041), .42, .37)
    alloy = m.mat((.31,.34,.35), .31, .64)
    ivory = m.mat((.46,.44,.37), .70)
    concrete = m.mat((.22,.22,.21), .76)
    bronze = m.mat((.23,.16,.087), .37, .61)
    beacon = m.mat((.14,.009,.002), emit=(9.,.102,.021))
    sodium = m.mat((.42,.38,.29), emit=(1.5,.87,.42))
    white = m.mat((.33,.36,.44), emit=(1.35,1.63,1.92))
    orange = m.mat((.31,.18,.12), emit=(.81,.32,.067))
    edge = m.mat((.21,.26,.30), emit=(.38,.71,.87))
    signs = {k:m.mat(bg, emit=fg, kind=k) for k,(bg,fg) in INK.items()}
    service = m.mat((.25,.28,.27), emit=(.19,.247,.31))
    warm = m.mat((.33,.29,.21), emit=(.41,.235,.092))
    curtain = m.mat((.017,.023,.028),.32,.29,(.145,.197,.23),11)
    extras = []

    def billboard(f, u, z, w, h, kind):
        # Sheet-metal return, inset light box, separate front and hood.
        f.box(u, .22, z, w+.20, .46, h+.20, black)
        f.panel(u, .462, z, w, h, signs[kind])
        f.box(u, .31, z+h/2+.10, w+.38, .66, .094, steel)
        f.box(u, .38, z-h/2-.12, w+.12, .44, .107, alloy)
        if w > h:
            # A maintenance catwalk and three brackets below each roof sign.
            f.box(u, .55, z-h/2-.32, w+.28, .89, .072, steel)
            for t in (-.43, 0, .43):
                f.box(u+t*w, .53, z-h/2-.43, .084, 1.02, .19, black)
                f.box(u+t*w, 1.0, z-h/2-.257, .42, .18, .18, black)
            f.box(u, .57, z-h/2-.156, .94*w, .033, .052, white)

    def roof(front, w, depth, top, height, side, sign, near):
        f = front
        f.box(0, -depth/2, top+.13, w+.28, depth+.28, .27, concrete)
        f.box(0, -.04, top+.39, w+.16, .21, .51, steel)
        # Set-back lift house and a roofline broken by compressors and vents.
        hw, hh = w*rng.uniform(.26,.53), rng.uniform(2.7,5.4)
        u = side*.12*w
        f.box(u,-depth*.6,top+.24+hh/2,hw,depth*.43,hh,concrete)
        f.box(u,-depth*.6,top+.32+hh,hw+.36,depth*.43+.38,.19,steel)
        if near:
            for i in range(5):
                f.box(u,-depth*.383,top+hh-.32-.21*i,hw*.89,.14,.12,black)
            for i in range(3):
                f.box(-side*w*.36,-depth*(.33+i*.19),top+.94,1.99,1.63,1.35,alloy)
                f.box(-side*w*.36,-depth*(.33+i*.19),top+1.67,1.38,1.31,.15,black)
            if height < 48:
                for i in range(3):
                    f.box(0,-.19,top+.56+.31*i,w,.035,.034,steel)
                for i in range(11):
                    f.box((i-5)*w*.097,-.19,top+.76,.046,.046,1.01,steel)
        if height > 36 or rng.random() < .24:
            mast = rng.uniform(3.0,8.5)
            bottom = top+hh+.36
            f.box(u,-depth*.54,bottom+mast/2,.134,.134,mast,steel)
            f.box(u,-depth*.54,bottom+mast,.23,.23,.28,beacon)
            for a in (-1,1):
                f.box(a*w*.476,-.32,top+.78,.14,.14,.53,black)
                f.box(a*w*.476,-.32,top+1.1,.17,.17,.215,beacon)
            if near:
                for dz in (.37,.54,.82):
                    f.box(u,-depth*.54,bottom+mast*dz,1.2,.073,.082,alloy)
        if sign:
            sw = min(w*.86, 13.4)
            sh = sw/(2.52 if sign%2 else 2.15)
            if sign == 22:
                sw, sh = 9.4, 4.24
            center = -side*(w-sw)*(.56 if sign==22 else .28)
            for t in (-.44, -.13, .13, .44):
                f.box(center+t*sw,-.12,top+sh/2+.56,.13,.18,sh+.90,steel)
                m.tube(f.at(center+t*sw,-.18,top+sh+.7),
                       f.at(center+t*sw,-3.1,top+.26),.059,steel,5)
            billboard(f,center,top+1.28+sh/2,sw,sh,sign)

    def cladding(f, bays, base, count, style, window, wall, distance):
        w = BAY*bays
        h = FLOOR*count
        top = base+h
        f.panel(0,.025,base+h*.5,w,h,window)
        trim = [steel,alloy,ivory,concrete][style]
        # Deeper spandrels in older buildings. Tower mullions run past floors.
        pitch = (1, 3, 2, 4)[style]
        for i in range(0,bays+1,pitch):
            if distance > 126 and i % (pitch*2):
                continue
            size = (.13,.23,.28,.35)[style]
            f.box(i*BAY-w/2,.11,base+h*.5,size,.24,h+.20,trim)
        f.box(w/2,.083,base+h*.5,.191,.22,h+.25,trim)
        for j in range(1,count):
            z = base+j*FLOOR
            if style == 0 and j%5:
                continue
            if distance > 138 and j%3:
                continue
            f.box(0,.127,z,w+.26,.34,(.17,.24,.53,.34)[style],wall)
            if distance < 112:
                f.box(0,.271,z+.16,w+.29,.19,.076,steel)
            if style == 3 and distance < 104:
                f.box(0,.42,z+.07,w+.09,.87,.16,concrete)
                f.box(0,.79,z+.47,w,.12,.76,wall)
                f.box(0,.83,z+1.01,w,.061,.078,alloy)
        if distance < 130:
            # Occasional continuous mechanical floors and downlights.
            for j in range(5,count,8):
                z = base+j*FLOOR
                f.box(0,.23,z,w+.25,.38,.77,black)
                for row in range(4):
                    f.box(0,.46,z-.32+.18*row,w+.33,.19,.05,steel)
                if style != 0 or j>6:
                    f.box(0,.484,z-.374,w*.97,.05,.073,edge if style<2 else orange)
            if style in (1,2):
                f.box(0,.21,top-.33,w+.22,.51,.37,alloy)
                f.box(0,.418,top-.54,w,.115,.092,sodium)

    def block(side, y, setback, nx, ny, count, style, yaw, sign=0, blade=0, back=False):
        w, depth = nx*BAY, ny*BAY
        base = -2*FLOOR+rng.uniform(-.8,.8)
        count += 2
        top = base+FLOOR*count
        cx, cy = side*(setback+w/2), y+depth/2
        c,s = cos(yaw), sin(yaw)
        front = Face(m,cx+s*depth/2,cy-c*depth/2,yaw)
        flank = Face(m,cx-side*c*w/2,cy-side*s*w/2,yaw-side*pi/2)
        wall = rng.choice((steel,black,concrete) if style<2 else (bronze,ivory,concrete))
        tint = ((.024,.045,.062),(.052,.064,.074),(.079,.079,.068),(.035,.041,.045))[style]
        room = rng.choice([(.32,.365,.405),(.334,.31,.258),(.393,.30,.176),
                           (.185,.227,.241),(.44,.415,.362)])
        scale = rng.uniform(.52,1.15) * (.67 if back else 1)
        window = m.mat(tint,.23,.24,tuple(v*scale for v in room),10+style)
        front.box(0,-depth/2,(top-9)/2,w,depth,top+9,wall)
        for face,bays in ((front,nx),(flank,ny)):
            if back:
                face.panel(0,.031,(base+top)/2,bays*BAY,top-base,window)
                face.box(0,.068,top-.24,bays*BAY,.21,.40,steel)
                for j in range(5,count,8):
                    face.box(0,.075,base+j*FLOOR,bays*BAY,.20,.43,black)
            else:
                cladding(face,bays,base,count,style,window,wall,y)
        roof(front,w,depth,top,top-base,side,sign,not back and y<138)
        if back:
            return
        extras.append((front,flank,w,depth,base,top,side,y))
        if blade:
            # Double-faced shop sign cantilevered off the leading pier.
            u = -side*(w/2+1.17)
            h = min(9.84,top*.71)
            sw = h*.236
            z = max(3.4+h/2,top*.50)
            for offset in (-.39,.0,.39):
                front.box(-side*w/2,-.13,z+h*offset,2.4,.30,.133,black)
            billboard(front,u,z,sw,h,blade)
        if y<135 and style != 0:
            # Set the taller blades against fine-grained street-level shop lights.
            for i in range(3):
                u = (i-1)*depth*.315
                z = base+3*FLOOR
                flank.box(u,.58,z,depth*.31,.44,.95,black)
                flank.box(u,.81,z,depth*.295,.042,.49,rng.choice((edge,orange,white,sodium)))
            if style==2:
                billboard(flank,depth*.03,top-4.22,depth*.67,3.64,
                          25 if y==38 else 22 if side>0 else 25)
        if y<119:
            # Service risers at the less prominent edge, with stand-off clamps.
            for x in (.16,.48):
                edge_x = side*(w/2-x)
                m.tube(front.at(edge_x,.56,base),front.at(edge_x,.56,top-.78),.09,steel,7)
            for i in range(1,count,2):
                front.box(side*(w/2-.31),.493,base+i*FLOOR,.79,.43,.098,black)

    for side, parcels in ((-1,LEFT),(1,RIGHT)):
        for spec in parcels:
            block(side,*spec)
        # A second staggered skyline seen between parcels and in bodywork.
        for j in range(8):
            height = (15,25,18,32,17,22,13,20)[(j+side)%8]
            block(side, 8+32*j, rng.uniform(36,42), rng.randint(10,16),
                  rng.randint(12,16), height, j%3, rng.uniform(-.18,.21), back=True)
        for j in range(5):
            block(side, 51+43*j, rng.uniform(71,78), 21, 18,
                  rng.randint(21,39), (j+1)%3, rng.uniform(-.23,.23), back=True)
        block(side, 248, 9, 14, 15, 13+side*4, 1, -.09, back=True)
    # Route continues into haze with distant development across the sightline.
    block(1, 307, -8.5, 17, 16, 11, 0, .02, back=True)

    # Append close detail after all the window banks to keep the per-panel
    # room seeds stable when a new grille or exterior landing is added.
    for f, flank, w, depth, base, top, side, y in extras:
        if y in (57,65,80,101,137):
            # Fire stairs in the road-facing service bay. Thin parapets and
            # louvres mask a portion of the glazing, especially at grazing angles.
            u = side*(depth*.5-2.15)
            for i in range(2,round((top-base)/FLOOR)):
                z = base+i*FLOOR
                flank.box(u,.73,z,3.37,1.45,.18,steel)
                flank.box(u,1.44,z+.56,3.37,.067,.88,black)
                flank.box(u,1.47,z+1.09,3.42,.078,.073,alloy)
                for t in (-1.59,1.59):
                    flank.box(u+t,1.38,z+1.65,.093,.093,3.3,steel)
                dx = 1.55*(-1 if i%2 else 1)
                for lift in (.06,.92):
                    m.tube(flank.at(u-dx,1.19,z+lift),
                           flank.at(u+dx,1.19,z+FLOOR+lift),.081,alloy,4)
                if (i+y)%3:
                    flank.box(u-.39,.64,z+2.91,.86,.185,.094,warm if y==65 else service)
        if y in (80,101,109,137,154):
            # Small clusters of relay antennas and vent risers in silhouette.
            for j in range(3):
                x = -side*(w*.41-1.81*j)
                tall = (5.87,8.4,3.21)[(y+j)%3]
                f.box(x,-1.37,top+tall*.5,.158,.158,tall,black)
                for o in (-.26,.26):
                    f.box(x+o,-1.36,top+tall-.88,.28,.37,1.71,alloy)
                f.box(x,-1.37,top+tall-.94,.94,.144,.16,steel)
                if tall>7:
                    f.box(x,-1.37,top+tall+.12,.185,.185,.24,beacon)
        if y==208:
            # Set-back tower above a wider podium at the end of the canyon.
            # A recessed crown and an open steel mast break up the skyline.
            crown = top+FLOOR*11
            f.box(2.31,-depth*.52,(top+crown)/2,15.6,depth*.78,crown-top,black)
            for x in (-1.62,6.24):
                f.panel(x,-depth*.11+.026,(top+crown)/2,7.75,crown-top,curtain)
            for i in range(6):
                x = 2.31+(i-2.5)*3.1
                f.box(x,-depth*.11+.12,(top+crown)/2,.235,.34,crown-top,steel)
            for i in range(7):
                f.box(2.31,-depth*.11+.21,crown+.32*i,15.72,.194,.179,
                      service if i==1 else steel)
            for x in (-5.34,9.98):
                f.box(x,-depth*.11,crown+2.33,.32,.32,.46,beacon)
            for i in range(5):
                z = crown+4*i
                a = 2.4-.4*i
                for direction in (-1,1):
                    foot = f.at(6+direction*a,-7,z)
                    for sign in (-1,1):
                        m.tube(foot,f.at(6+sign*(a-.4),-7,z+4),.136,steel,4)
                f.box(6,-7,z,2*a,.24,.24,steel)
            f.box(6,-7,crown+22,.28,.28,5.48,alloy)
            f.box(6,-7,crown+24.93,.38,.38,.51,beacon)
