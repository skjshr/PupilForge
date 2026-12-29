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
    ( 31, 14.8,11, 15, 26, 0, .090, 0,  0),
    ( 65, 10,  9,  8,  6, 2,  .10, 22, 27),
    ( 80, 19,  8,  9,  7, 1,  .00,  0,  0),
    (101, 11, 10, 12,  9, 3, -.10, 25, 31),
    (129,  9, 12, 11,  5, 2,  .08,  0,  0),
    (173, 16, 10, 12, 11, 0,  .12,  0,  0),
    (195, 11,  9,  6,  4, 1, -.04,  0,  0),
    (208,  8, 15, 16, 10, 1,  .05,  0,  0),
]
RIGHT = [
    (-15, 10, 14, 15, 14, 0,  .09,  0,  0),
    ( 13, 16, 10, 11,  8, 3, -.05,  0,  0),
    ( 38, 11,  8,  9,  4, 2,  .09, 20, 29),
    ( 57, 11, 12, 13,  8, 1, -.04, 23,  0),
    ( 88, 10, 10, 10,  6, 2,  .03, 24, 26),
    (109, 19, 10, 14, 10, 0, -.08,  0,  0),
    (137, 10, 11,  9,  8, 3,  .01,  0,  0),
    (155, 15, 12,  6,  5, 1,  .02,  0,  0),
    (187, 10, 15, 16, 17, 0, -.12,  0,  0),
    (216, 11, 10, 12,  9, 2,  .04,  0,  0),
]

# Sign faces have luminous substrates and independently lit lettering.
INK = {
    20: ((1.62, 1.44, 1.13), (.75, .023, .008)),
    21: ((.023, .070, .14), (1.36, 2.60, 3.8)),
    22: ((.012, .23, .27), (2.9, 2.8, 2.47)),
    23: ((.028, .045, .094), (1.28, 2.17, 3.15)),
    24: ((.77, .073, .019), (3.42, 2.33, 1.70)),
    25: ((.64, .73, .82), (.016, .060, .111)),
    26: ((.005, .055, .19), (2.21, 2.92, 3.52)),
    27: ((.006, .008, .013), (3.36, 1.75, .81)),
    28: ((.071, .080, .066), (1.08, 1.85, 1.35)),
    29: ((.15, .009, .004), (2.49, 1.48, .72)),
    30: ((.74, .76, .69), (.013, .030, .039)),
    31: ((.005, .010, .032), (1.65, 2.37, 3.22)),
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
    granite = m.mat((.38,.352,.31),.73,kind=6)
    tile = m.mat((.31,.288,.249),.43,.17)
    screen = m.mat((.024,.023,.019),.69)
    copper = m.mat((.33,.17,.072),.33,.54)
    opaque = m.mat((.046,.065,.082),.18,.23)
    frost = m.mat((.178,.21,.20),.33,.16, (.039,.044,.044))
    lit_ceiling = m.mat((.48,.35,.29),.72,emit=(.186,.115,.055))
    warm_sill = m.mat((.32,.25,.19),.62,emit=(.052,.032,.018))
    practical = m.mat((.61,.54,.33),.48,emit=(2.84,1.51,.58))
    fluorescent = m.mat((.42,.56,.66),emit=(1.92,2.61,2.39))
    porthole = m.mat((.11,.13,.15),.24,.18,(.075,.084,.068))
    table_lamp = m.mat((.31,.19,.10),emit=(1.45,.62,.23))
    planter = m.mat((.026,.061,.016),.66)
    lounge = m.mat((.041,.047,.064),.19,.19,(.68,.403,.155),11)
    clerestory = m.mat((.021,.046,.053),.16,.21,(.34,.39,.32),10)
    patina = m.mat((.073,.104,.097),.44,.46)
    amber = m.mat((.36,.21,.09),.44,emit=(.87,.403,.097))
    white_enamel = m.mat((.56,.55,.48),.42,.19)
    fire_red = m.mat((.37,.025,.012),.35,.21)
    indicator = m.mat((.5,.09,.01),emit=(2.4,.05,.017))
    exit_green = m.mat((.035,.29,.10),emit=(.108,1.23,.52))
    galvanized = m.mat((.34,.36,.355),.63,.29)
    rubber = m.mat((.016,.019,.021),.63)
    # Wall finishes have separate material IDs from furniture, machinery
    # and railings. Tile courses are 240 x 75 mm, rainscreens 1550 x 825 mm.
    service_tile = m.mat((.36,.328,.28),.74,.10,(.031,.021,.011),15)
    cream_tile = m.mat((.43,.38,.31),.51,.09,kind=15)
    umber_tile = m.mat((.244,.182,.136),.47,.12,kind=15)
    slate_tile = m.mat((.164,.173,.175),.58,.07,kind=15)
    anodized = m.mat((.298,.322,.346),.38,.53,kind=16)
    pearl_panel = m.mat((.423,.412,.38),.54,.19,kind=16)
    dark_panel = m.mat((.066,.079,.091),.41,.41,kind=16)
    brass_panel = m.mat((.245,.174,.112),.39,.49,kind=16)
    opal = m.mat((.52,.55,.53),.54,.05,(.73,.81,.75))
    extras = []
    sign_returns = []

    def billboard(f, u, z, w, h, kind):
        # Sheet-metal return, inset light box, separate front and hood.
        f.box(u, .22, z, w+.20, .46, h+.20, dark_panel)
        if kind in (26,27,30,31):
            sign_returns.append((f,u,z,w,h))
        f.panel(u, .462, z, w, h, signs[kind])
        f.box(u, .31, z+h/2+.10, w+.38, .66, .094, steel)
        f.box(u, .38, z-h/2-.12, w+.12, .44, .107, alloy)
        if w > h:
            # A maintenance catwalk and three brackets below each roof sign.
            f.box(u, .55, z-h/2-.32, w+.28, .89, .072, steel)
            for t in (-.43, 0, .43):
                f.box(u+t*w, .53, z-h/2-.43, .084, 1.02, .19, black)
                f.box(u+t*w, 1.0, z-h/2-.257, .42, .18, .18, black)
            for i in (-.35,0,.35):
                f.box(u+i*w,.72,z-h/2-.13,.87,.15,.08,white)

    def roof(front, w, depth, top, height, side, sign, near):
        f = front
        f.box(0, -depth/2, top+.13, w+.28, depth+.28, .27, concrete)
        f.box(0, -.04, top+.39, w+.16, .21, .51, steel)
        # Set-back lift house and a roofline broken by compressors and vents.
        hw, hh = w*rng.uniform(.26,.53), rng.uniform(2.7,5.4)
        u = side*.12*w
        f.box(u,-depth*.6,top+.24+hh/2,hw,depth*.43,hh,pearl_panel)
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
            lift = 0
            sw = min(w*.86, 13.4)
            sh = sw/(2.52 if sign%2 else 2.15)
            if sign == 22:
                sw, sh = 9.4, 4.24
            center = -side*(w-sw)*(.56 if sign==22 else .28)
            if near and sign in (23,25):
                # Set the boards diagonally over the inside corner. The rear
                # feet land on the roof; a short truss carries the overhang.
                sw,sh=(8.54,3.52) if side>0 else (9.38,3.82)
                # Clear the sightline over the round stair atrium. This face
                # is seen from a much lower elevation than the hotel sign.
                if side>0:
                    lift=3.52
                    x,y,_=f.at(-w/2+.08,-3.92,0)
                else:
                    x,y,_=f.at(w/2-.58,-depth*.49,0)
                f=Face(m,x,y,f.yaw-side*.91)
                center=0
                for dz in (.32,.94):
                    f.box(0,-.23,top+dz,sw,.28,.17,steel)
                for t in (-.44,.44):
                    m.tube(f.at(t*sw,-.18,top+.36),
                           f.at(t*sw,-4.21,top+.36),.094,steel,5)
                if lift:
                    f.box(0,-.18,top+lift+.44,sw,.24,.176,steel)
                    for t in (-.44,-.13,.13):
                        m.tube(f.at(t*sw,-.17,top+.94),
                               f.at((t+.29)*sw,-.17,top+lift+.44),.082,steel,5)
            for t in (-.44, -.13, .13, .44):
                f.box(center+t*sw,-.12,top+(sh+lift)/2+.56,.13,.18,sh+lift+.90,steel)
                m.tube(f.at(center+t*sw,-.18,top+sh+lift+.7),
                       f.at(center+t*sw,-3.1,top+.26),.059,steel,5)
            billboard(f,center,top+lift+1.28+sh/2,sw,sh,sign)

    def cladding(f, bays, base, count, style, window, wall, distance):
        w = BAY*bays
        h = FLOOR*count
        top = base+h
        f.panel(0,.025,base+h*.5,w,h,window)
        trim = (steel,anodized,cream_tile,slate_tile)[style]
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
            # Deep ceramic spandrels return around the piers on older shops.
            # Respect the clear opening of the corresponding glass family.
            sill = (.0,.127,.085,.203)[style]
            f.box(0,.127,z+sill,w+.26,.34,(.17,.64,1.21,.72)[style],wall)
            if distance < 112:
                f.box(0,.271,z+.16,w+.29,.19,.076,steel)
            if style == 3 and distance < 104 and distance!=101:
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
                if style==1 and j>6:
                    f.box(0,.484,z-.374,w*.78,.05,.063,edge)
            if distance in (38,80):
                f.box(0,.21,top-.33,w+.22,.51,.37,alloy)
                f.box(0,.418,top-.54,w,.115,.092,lit_ceiling)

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
        if not back:
            # The arterial mixes bluish late-shift offices and tungsten-lit hotel rooms.
            room={31:(.20,.274,.31),38:(.46,.29,.17),57:(.54,.52,.415),
                  65:(.42,.338,.212),80:(.32,.41,.43),88:(.31,.328,.272),
                  101:(.59,.341,.176),109:(.153,.214,.262),129:(.47,.43,.29),
                  173:(.201,.258,.32)}.get(y,room)
            wall={-17:anodized,-15:dark_panel,10:umber_tile,13:slate_tile,
                  31:dark_panel,38:umber_tile,57:anodized,65:slate_tile,80:pearl_panel,
                  88:cream_tile,101:umber_tile,109:dark_panel,129:cream_tile,
                  137:slate_tile,173:anodized,208:dark_panel}.get(y,wall)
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
            h=min((7.1,6.7,8.9,9.7,8.1,10.6)[blade-26],top*.74)
            sw=h/(3.45,3.65,4.3,4.46,4.21,3.74)[blade-26]
            z=max(3.4+h/2,top*(.44 if blade==27 else .55))
            for offset in (-.39,.0,.39):
                front.box(-side*w/2,-.13,z+h*offset,2.4,.30,.133,black)
            billboard(front,u,z,sw,h,blade)
        if y<135 and style!=0:
            # Separate shop tenancies end at the party wall, with district-specific
            # channel letters, blinds or a low, illuminated weather canopy.
            for i in range(3):
                u=(i-1)*depth*.308
                z=base+3*FLOOR
                ink=rng.choice((edge,orange,white,sodium))
                if y in (38,80,88) and (i+y)%3:
                    width=depth*.274
                    flank.box(u,.61,z,width,.98,.19,dark_panel)
                    flank.box(u,.74,z-.12,width-.20,.65,.058,lit_ceiling)
                    for lamp in (-1,0,1):
                        flank.box(u+lamp*width*.33,1.105,z,.59,.04,.128,ink)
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
        # Leave sky over the low shops. Distant towers cluster only at the
        # junctions, so back streets open up behind the foreground rooftops.
        heights = (15,22,12,6,8,5,12,18) if side<0 else (14,8,6,12,7,9,16,9)
        for j,height in enumerate(heights):
            block(side, 8+32*j, rng.uniform(36,42), rng.randint(10,16),
                  rng.randint(12,16), height, j%3, rng.uniform(-.18,.21), back=True)
        heights = (18,26,10,9,16) if side<0 else (11,8,25,10,12)
        for j,height in enumerate(heights):
            block(side, 51+43*j, rng.uniform(71,78), 21, 18,
                  height, (j+1)%3, rng.uniform(-.23,.23), back=True)
        block(side, 248, 9, 14, 15, 8+side*2, 1, -.09, back=True)
    # Route continues into haze with distant development across the sightline.
    # Past the elevated highway's end, a station concourse spans the tracks.
    # Keep its front within the primary ray limit even on the first frame.
    station=Face(m,-.36,253.8,.045)
    station.box(0,-5.6,21.23,15.65,11.2,27.5,steel)
    station.panel(0,.062,21.23,15.47,8*FLOOR,curtain)
    for i in range(9):
        z=8+i*FLOOR
        station.box(0,.18,z,15.7,.46,.38,alloy)
        if i in (0,7):
            station.box(0,.43,z+.2,14.65,.12,.17,service)
    station.box(1.37,-5.31,40.3,10.74,8.2,11.16,black)
    station.panel(1.37,-1.168,40.3,10.68,3*FLOOR,curtain)
    for u in (-3.9,6.65):
        station.box(u,-1.19,46.43,.18,.18,1.64,alloy)
        station.box(u,-1.19,47.35,.24,.24,.28,beacon)
    for u in (-6.91,6.92):
        station.box(u,-4.65,2.8,1.41,9.58,10.56,concrete)

    def conduit(f,path,radius,material):
        points=[f.at(*xyz) for xyz in path]
        for a,b in zip(points,points[1:]):
            m.tube(a,b,radius,material,5)

    def exterior_stair(f,depth,base,top):
        # Two 1.65 m flights per floor. The outer run starts at the hotel
        # door; its return and low landing are visible through the railings.
        u=-depth*.5+2.57
        first=base+FLOOR*2
        levels=round((top-first)/FLOOR)
        f.box(u,.29,(top+first)/2,5.06,.64,top-first,cream_tile)
        for x in (u-2.37,u+2.37):
            f.box(x,2.59,(top+first)/2,.13,.15,top-first+1.,steel)
        for i in range(levels):
            z=first+i*FLOOR
            f.box(u+1.91,.67,z+1.10,1.13,.27,2.24,black)
            f.box(u+1.91,.82,z+1.08,1.01,.06,2.07,galvanized)
            f.box(u+2.10,.86,z+1.56,.29,.04,.47,warm_sill if i%3 else warm)
            f.box(u+1.91,.99,z+2.43,.53,.22,.24,black)
            f.box(u+1.91,1.12,z+2.43,.48,.057,.19,exit_green if i in (0,3,6) else service)
            # Landings are flush with the upper tread and share the outer posts.
            for s in (1,-1):
                x=u+1.87*s
                h=z+(.5*FLOOR if s<0 else 0)
                f.box(x,1.65,h-.09,1.12,2.03,.17,steel)
                f.box(x,2.64,h+.32,1.09,.065,.65,patina)
                f.box(x,2.65,h+1.06,1.11,.064,.059,alloy)
                f.box(x-.51*s,2.65,h+.56,.069,.078,1.11,steel)
                for off in (.52,1.05):
                    f.box(u+s*2.41,1.65,h+off,.068,2.05,.066,steel)
            for s in (1,-1):
                h=z+(.5*FLOOR if s<0 else 0)
                out=2.16 if s>0 else 1.17
                for j in range(10):
                    x=u+s*(1.32-.264*(j+.5))
                    f.box(x,out,h+.165*(j+1)-.035,.27,.97,.071,galvanized)
                for dz,radius in ((-.04,.082),(.59,.027),(1.06,.042)):
                    m.tube(f.at(u+s*1.32,out+.46,h+dz),
                           f.at(u-s*1.32,out+.46,h+1.65+dz),radius,steel,4)
                for t in (0,.33,.67,1):
                    f.box(u+s*1.32*(1-2*t),out+.46,h+1.65*t+.54,.052,.046,1.04,steel)
            if i in (1,4,7):
                f.box(u-1.91,.68,z+2.48,1.17,.31,.23,black)
                f.box(u-1.91,.79,z+2.41,.98,.19,.128,opal)
                f.box(u-.72,.71,z+1.17,.63,.24,1.05,fire_red)
                f.box(u-.72,.85,z+1.57,.12,.05,.083,indicator)
        f.box(u,1.53,top-.06,5.16,2.71,.2,steel)
        for dx,rad,material in ((2.64,.11,galvanized),(2.94,.06,rubber)):
            x=u+dx
            conduit(f,[(x,.89,first-.2),(x,.89,top-.8),(x,1.19,top-.6),
                       (x,1.19,top+.48),(x,-.52,top+.48)],rad,material)
            for i in range(levels):
                f.box(x,.712,first+i*FLOOR+1.24,.31,.64,.087,steel)

    def balcony(flank, depth, base, floors, side, r):
        # Individual hotel balconies, frosted dividers and occasional split AC
        # units sit at different depths in front of the room windows.
        modules=int(depth/(2*BAY))
        # The hotel at the bend has a recessed well for its switchback stairs.
        start=2 if side<0 else 0
        length=depth-start*2*BAY
        for floor in range(2,floors):
            z=base+floor*FLOOR
            flank.box(start*BAY, .65,z-.04,length,1.34,.19,pearl_panel)
            flank.box(start*BAY,1.3,z+.99,length,.079,.066,alloy)
            for bay in range(start,modules):
                u=(bay+.5)*BAY*2-depth*.5
                if side*u>depth*.5-4:
                    continue
                k=r.random()
                flank.box(u,1.267,z+.49,3.08,.079,.814,
                          frost if k>.88 else opaque)
                flank.box(u-1.53, .73,z+1.17,.075,1.184,2.18,service_tile)
                if k>.67:
                    flank.box(u-1.013,.89,z+.415,.81,.45,.68,granite)
                    flank.box(u-1.013,1.125,z+.415,.74,.029,.59,black)
                    flank.box(u-1.19,.699,z+1.12,.172,.091,.95,steel)
                if k<.34:
                    flank.box(u+.5,.513,z+2.995,1.47,.68,.13,warm_sill)
                    flank.box(u+.44,.641,z+2.91,.291,.207,.08,
                              practical if k<.12 else lit_ceiling)
                elif k<.505:
                    flank.box(u-.87,.70,z+1.61,.68,.06,.82,ivory)
                    flank.box(u+.11,.65,z+1.72,.83,.06,.66,bronze)
        for i in range(start,modules+1):
            flank.box(i*BAY*2-depth*.5,1.288,base+floors*FLOOR/2,.083,.115,
                      floors*FLOOR,alloy)

    def arcade(f,u,z,w,h,r):
        # A set-back dining floor with pools of light, furniture and patrons.
        f.box(u,.61,z+h/2,w,1.17,h,screen)
        f.panel(u,1.212,z+h/2,w,h,lounge)
        f.box(u,1.65,z+.14,w+.16,1.78,.32,brass_panel)
        f.box(u,1.57,z+h-.18,w+.16,2.27,.30,pearl_panel)
        f.box(u,1.75,z+h-.364,w-.2,1.73,.047,lit_ceiling)
        f.box(u,2.48,z+.557,w,.07,.426,dark_panel)
        f.box(u,2.51,z+.833,w,.068,.048,copper)
        bays=round(w/(2*BAY))
        for i in range(bays):
            x=u+w*((i+.5)/bays-.5)
            f.box(x-w/(2*bays),2.50,z+h/2,.125,.158,h,copper)
            f.box(x,1.76,z+.992,1.32,.63,.097,tile)
            f.box(x,1.73,z+.68,.14,.126,.70,black)
            if r.random()<.84:
                f.box(x,1.72,z+h-.85,.033,.033,1.16,steel)
                f.box(x,1.72,z+h-1.38,.52,.413,.268,table_lamp)
                f.box(x,1.72,z+h-1.53,.405,.377,.069,practical)
            for side in (-1,1):
                f.box(x+side*.987,1.75,z+.918,.155,.614,.72,black)
                if r.random()<.67:
                    xx=x+side*r.uniform(.63,.77)
                    f.box(xx,1.78,z+1.165,.30,.38,.498,screen)
                    m.ball(f.at(xx-side*.068,1.764,z+1.52),(.125,.153,.177),
                           screen,segments=7,rings=4)
        f.box(u+w/2,2.50,z+h/2,.125,.158,h,copper)
        for x in (u-w*.45,u+w*.45):
            f.box(x,2.04,z+.55,.61,.51,.62,bronze)
            for k in range(3):
                f.box(x+r.uniform(-.13,.13),2.04,z+1.06,.13,.18,r.uniform(.55,1.27),planter)

    def corner(f,w,h,base):
        # A department store's projecting, quarter-round stair atrium. Keep
        # smooth broad bands at grazing angles and articulate the upper floors.
        center=-w/2
        radius=2.31
        levels=round(h/FLOOR)
        for i in range(6):
            angle=-pi/2+(i+.5)*pi/12
            x,y,_=f.at(center+radius*sin(angle),radius*cos(angle),0)
            arc=Face(m,x,y,f.yaw+angle)
            width=2*radius*sin(pi/24)/cos(pi/24)
            arc.box(0,-.28,base+h/2,width,.56,h,screen)
            arc.panel(0,.012,base+h/2,width,h,lounge)
            arc.box(width/2,.054,base+h/2,.058,.084,h,steel)
            for j in range(2,levels+1):
                z=base+j*FLOOR
                arc.box(0,.037,z+.036,width+.065,.235,.602,anodized)
                if j in (3,levels):
                    arc.box(0,.181,z-.265,width+.069,.102,.073,warm)
        # Straight wings anchor the curved volume; opaque metal strips return
        # into the original slab instead of ending abruptly at the tangency.
        for a,u,v in ((0,center+2.325,radius),(-pi/2,center-radius,-2.325)):
            x,y,_=f.at(u,v,0)
            wing=Face(m,x,y,f.yaw+a)
            wing.box(0,-radius/2,base+h/2,4.649,radius,h,screen)
            wing.panel(0,.015,base+h*.5,4.65,h,lounge)
            for k in range(4):
                wing.box((k-1.5)*BAY,.035,base+h/2,.083,.137,h,steel)
            for j in range(2,levels+1):
                z=base+j*FLOOR
                wing.box(0,.037,z+.036,4.65,.235,.602,anodized)
                if j in (3,levels):
                    wing.box(0,.181,z-.265,4.65,.102,.073,warm)
        f.box(center+.1,.03,base+h+.32,4.97,4.84,.72,steel)

    def winter_garden(f,depth,z):
        # A double-height winter garden in the close office tower. Alternate
        # narrow and broad fins, leaving gaps over the public galleries.
        span=depth-.7
        f.box(0,.61,z+FLOOR,span,1.21,2*FLOOR,black)
        f.panel(0,1.231,z+FLOOR,span,2*FLOOR,clerestory)
        for h in (0,2*FLOOR):
            f.box(0,1.26,z+h,span+.16,2.48,.44,dark_panel)
            f.box(0,2.51,z+h+.1,span+.21,.119,.095,alloy)
        f.box(0,1.72,z+2*FLOOR-.27,span,1.41,.079,lit_ceiling)
        for i in range(15):
            u=(i-7)*span/15
            f.box(u,1.61,z+FLOOR,.10,.77,2*FLOOR,alloy)
            if i%4==0:
                f.box(u,1.7,z+FLOOR,.38,1.53,2*FLOOR,dark_panel)
                f.box(u,2.49,z+FLOOR,.09,.064,2*FLOOR,bronze)
            if i in (1,2,5,9,10,11):
                f.box(u,1.76,z+6.26,1.18,.17,.081,white)
                f.box(u+.48,1.92,z+5.47,.027,.027,2.09,black)
                f.box(u+.48,1.92,z+4.17,.182,.20,.71,practical)
        for u in (-8.7,-3.9,4.06,8.35):
            f.box(u,1.74,z+.49,2.43,.77,.67,bronze)
            for j in range(9):
                h=1.08+.27*sin(j*3.64+u)
                f.box(u+(j-4)*.24,1.76,z+.6+h/2,.27,.43,h,planter)
        f.box(0,2.31,z+1.31,span,.075,.072,alloy)
        f.box(0,2.31,z+.82,span,.053,.93,opaque)

    def condenser(f,x,z,out):
        # A split-system cabinet on two brackets. Offset fan, compressor
        # access panel and a short insulated line on the opposite side.
        for dx in (-.39,.39):
            f.box(x+dx,out-.12,z-.45,.077,.83,.087,steel)
        f.box(x,out,z,1.17,.53,.81,white_enamel)
        f.box(x+.39,out+.271,z,.32,.03,.76,tile)
        f.box(x+.39,out+.292,z+.19,.232,.029,.081,opaque)
        m.tube(f.at(x-.145,out+.26,z),f.at(x-.145,out+.32,z),.337,rubber,12)
        for i in range(-3,4):
            f.box(x-.145,out+.341,z+.084*i,.66*(1-.033*i*i),.029,.022,alloy)
        f.box(x-.145,out+.351,z,.027,.032,.64,alloy)
        conduit(f,[(x+.5,out,z-.28),(x+.69,out,z-.34),
                   (x+.75,out,z-.55),(x+.75,.42,z-.63)],.047,ivory)

    def service_wall(f,width,base,top):
        # The restaurant's plant bay faces the expressway. A tall extraction
        # duct has flanged joints and a rain hood above the parapet.
        u=width*.5-1.13
        first=base+2*FLOOR
        count=round((top-first)/FLOOR)
        f.box(u,.41,(top+first)/2,2.23,.54,top-first,service_tile)
        for dx in (-.88,.87):
            f.box(u+dx,.746,(top+first)/2,.104,.14,top-first,bronze)
        for i in range(count):
            h=first+i*FLOOR
            f.box(u,.74,h+.14,2.27,.36,.27,cream_tile)
            if i in (0,2,3,5):
                condenser(f,u-.11,h+1.17,.995)
            else:
                f.box(u,.79,h+1.64,1.47,.19,1.26,black)
                for r in range(7):
                    f.box(u,.917,h+1.10+.176*r,1.4,.14,.072,galvanized)
            if i in (1,3):
                f.box(u,.92,h+2.84,.81,.39,.153,steel)
                f.box(u,.96,h+2.766,.74,.22,.078,opal)
        ux=u-1.61
        f.box(ux,.76,(top+first)/2,.67,.64,top-first,galvanized)
        for i in range(2*count+1):
            f.box(ux,.76,first+i*FLOOR*.5,.737,.69,.086,steel)
        for dx in (-.51,-.71):
            conduit(f,[(ux+dx,.79,first),(ux+dx,.79,top-.31),
                       (ux+dx,.46,top-.06),(ux+dx,.46,top+.68)],.049,rubber)
        f.box(ux,.76,top+.61,.67,.64,1.25,galvanized)
        f.box(ux,.76,top+1.26,.79,.75,.13,steel)
        f.box(ux,.76,top+1.57,.66,.62,.51,screen)
        f.box(ux,.76,top+1.83,.98,.94,.14,alloy)

    def utilities(f,u,z,top):
        # Weatherproof boxes and a loop of spare cable at the service entry.
        for x,h,width,height in ((u,z+.47,.66,.91),(u+.66,z+.33,.45,.58)):
            f.box(x,.51,h,width,.31,height,white_enamel)
            f.box(x,.68,h,width-.11,.042,height-.08,tile)
            f.box(x+.09,.72,h,.061,.035,.17,steel)
        for i in range(3):
            x=u-.65+i*.127
            f.box(x,.59,(top+z)/2,.09,.12,top-z,steel if i==0 else rubber)
            for dz in (1.53,1.87):
                f.box(x,.46,z+dz,.13,.41,.083,galvanized)
        for j in range(2):
            conduit(f,[(u+.43+.263*cos(k*pi/6),.72+.069*j,z+1.39+.36*sin(k*pi/6))
                       for k in range(13)],.031,rubber)
        # Clips at either end carry the drooping feeders to a second cabinet.
        for j in range(3):
            rise=.22+.11*j
            path=[]
            for k in range(9):
                t=k/8
                path.append((u-.41+5.48*t,.62+.072*j,z+2.08+.153*j-rise*4*t*(1-t)))
            conduit(f,path,.038 if not j else .025,rubber)
        f.box(u+5.12,.52,z+2.13,.44,.47,.67,black)
        f.box(u+5.12,.77,z+2.27,.19,.04,.104,ivory)

    def tenant_row(side,y,setback,shops):
        # The narrow lots of a side street. Rooflines and column spacing follow
        # the property boundaries, even when the shopfronts share a canopy.
        for index,(bays,floors,blade) in enumerate(shops):
            d=bays*BAY
            w=4*BAY
            x=side*(setback+.43*(index%2))
            f=Face(m,x+side*w*.5,y,0)
            flank=Face(m,x,y+d*.5,-side*pi/2)
            top=floors*FLOOR-.38*index
            wall=(cream_tile,dark_panel,slate_tile)[index%3]
            windows=(lounge,curtain,clerestory)[index%3]
            f.box(0,-d/2,(top-6)/2,w,d,top+6,wall)
            for face,span in ((f,w),(flank,d)):
                face.panel(0,.021,top*.5,span-.44,top,windows)
                for j in range(1,floors+1):
                    h=top-(floors-j)*FLOOR
                    face.box(0,.137,h,span+.26,.38,.55,wall)
                    if (j+index)%3==0:
                        face.box(0,.31,h-.34,span+.26,.52,.109,bronze)
                        face.box(0,.49,h-.406,span-.31,.13,.047,amber)
                for t in (-1,1):
                    face.box(t*(span/2-.18),.18,top/2,.38,.38,top+.33,wall)
                face.box(0,.41,top+.21,span+.4,.63,.24,steel)
            # Wet services face the party wall on the larger shop. The
            # short frontage has older units mounted on visible brackets.
            u=side*(w/2-.73)
            if side>0 and index==0:
                service_wall(flank,d,top-(floors+2)*FLOOR,top)
            elif side<0 and index==0:
                # The confectioner's trading floor has a striped valance
                # and a winding mechanism at the edge of its closed awning.
                h=top-3*FLOOR
                for j in range(17):
                    xx=(j-8)*(d-.18)/17
                    cloth=bronze if j%3 else ivory
                    flank.box(xx,.91,h,(d-.18)/17,1.59,.18,cloth)
                    flank.box(xx,1.66,h-.21,(d-.18)/17,.11,.33,cloth)
                flank.box(0,1.61,h-.35,d,.13,.12,black)
                flank.box(d*.5-.18,.91,h,.33,1.73,.39,steel)
            else:
                for j in range(1,floors,2):
                    condenser(f,u-.13,top-j*FLOOR+.97,.57)
            f.box(u+side*.41,.24,top/2,.14,.33,top+.7,copper)
            f.box(-u*.32,-d*.61,top+.95,w*.63,d*.42,1.89,concrete)
            f.box(-u*.32,-d*.61,top+1.98,w*.64,d*.43,.21,steel)
            if blade:
                h=min(8.04,top*.65)
                z=top-.8-h/2
                for offset in (-.37,.37):
                    f.box(-side*w/2,-.21,z+offset*h,1.89,.32,.18,steel)
                billboard(f,-side*(w/2+.85),z,h*.245,h,blade)
            if side<0 and index==0:
                arcade(flank,0,top-2*FLOOR,d-.63,FLOOR,Random(y))
            if side>0 and index==0:
                arcade(flank,-1.72,top-2*FLOOR,d-3.76,FLOOR,Random(y))
            y+=d+.43

    def steps(f,w,top):
        # The hotel annex rises from the street corner in terraces. A glazed
        # restaurant and its cantilevered metal canopy turn toward the bend.
        for level in range(3):
            h=top+FLOOR*level
            width=w-1.55*(1+level)
            u=1.07*level-.13
            out=-1.15-level*1.49
            d=13.6+out
            f.box(u,out-d/2,h+FLOOR/2,width,d,FLOOR,black)
            f.panel(u,out+.027,h+FLOOR/2,width,FLOOR,lounge if level==1 else clerestory)
            f.box(u,out-.5*d,h+FLOOR,width+1.01,d+.94,.46,pearl_panel)
            f.box(u,out+.47,h+FLOOR-.21,width+1.03,.19,.098,bronze)
            for j in range(round(width/BAY)+1):
                f.box(u-width*.5+j*BAY,out+.15,h+FLOOR/2,.14,.37,FLOOR,copper)
            for offset in (-.39,-.16,.16,.39):
                f.box(u+offset*width,out+.31,h+FLOOR-.32,1.42,.18,.105,practical)
            for dz in (.67,1.09):
                f.box(u,out+1.01,h+dz,width+.56,.071,.071,steel)
            for j in range(10):
                f.box(u+(j/9-.5)*width,out+1.01,h+.58,.056,.066,1.2,steel)
        x,y,_=f.at(3.95,-7.82,0)
        board=Face(m,x,y,f.yaw)
        h=top+3*FLOOR
        for u in (-4.35,-1.48,1.48,4.35):
            board.box(u,0,h+2.8,.16,.19,5.56,steel)
            m.tube(board.at(u,-.1,h+5.52),board.at(u,-3,h+.17),.091,steel,5)
        billboard(board,0,h+3.29,9.96,4.36,21)

    def copper_crown(f,depth,top):
        # A copper-clad plant screen over a recessed suite of offices. The
        # raked cap follows the trusses; only the two high corners have lamps.
        left,right=-6.85,5.55
        front,rear=-1.18,1.96-depth
        h=4*FLOOR
        eaves=top+h
        u=(left+right)/2
        w=right-left
        f.box(u,(front+rear)/2,top+h/2,w,front-rear,h,opaque)
        f.panel(u,front+.025,top+h/2,w,h,clerestory)
        x,y,_=f.at(right,(front+rear)/2,0)
        flank=Face(m,x,y,f.yaw+pi/2)
        flank.panel(0,.021,top+h/2,front-rear,h,curtain)
        for level in range(5):
            z=top+FLOOR*level
            f.box(u,front+.1,z,w+.24,.39,.46,bronze)
            flank.box(0,.11,z,front-rear+.28,.33,.49,bronze)
            if level==4:
                f.box(u,front+.32,z-.21,w+.26,.119,.108,amber)
        for j in range(5):
            f.box(left+j*2*BAY,front+.28,top+h/2,.217,.58,h,steel)
        for out in (front,rear):
            m.quad(f.at(left,out,eaves),f.at(right,out,eaves),
                   f.at(right,out,eaves+1.42),f.at(left,out,eaves+7.6),patina)
            m.tube(f.at(left,out,eaves+7.6),f.at(right,out,eaves+1.42),.132,alloy,5)
        m.quad(f.at(left,front,eaves+7.6),f.at(right,front,eaves+1.42),
               f.at(right,rear,eaves+1.42),f.at(left,rear,eaves+7.6),black)
        for x,rise in ((left,7.6),(right,1.42)):
            m.quad(f.at(x,front,eaves),f.at(x,rear,eaves),
                   f.at(x,rear,eaves+rise),f.at(x,front,eaves+rise),bronze)
        for j in range(9):
            height=7.6-6.18*j/8
            f.box(left+j*BAY,front+.14,eaves+height/2,.128,.38,height,copper)
        # The plant intake narrows under the sloped roof. A maintenance
        # landing continues along the roof's unglazed return.
        for j in range(15):
            width=w*(.96-.057*j)
            z=eaves+1.28+j*.373
            f.box(left+width/2,front+.23,z,width,.32,.16,bronze)
        f.box(left+2.8,front+.31,eaves+.51,5.67,.78,.14,alloy)
        for x in (left+.26,left+5.38):
            f.box(x,front+.44,eaves+.92,.34,.27,.145,warm)
        for out in (front,rear):
            f.box(left,out,eaves+8.11,.124,.131,1.05,steel)
            f.box(left,out,eaves+8.72,.22,.22,.22,beacon)

    # Append close detail after all the window banks to keep the per-panel
    # room seeds stable when a new grille or exterior landing is added.
    for f, flank, w, depth, base, top, side, y in extras:
        local=Random(8240+y)
        if y in (31,109):
            # Deep anodized fins break up the glass facade. Their spacing is
            # half a module, as on the dark slab nearest the elevated road.
            for i in range(round(depth/BAY)*2+1):
                x=i*BAY*.5-depth*.5
                flank.box(x,.25,(base+top)/2,.071,.49,top-base,steel)
                flank.box(x,.51,(base+top)/2,.054,.035,top-base,alloy)
            for j in (3,9):
                z=base+j*FLOOR
                flank.box(0,.5,z,depth,.48,.398,black)
                for k in range(7):
                    flank.box((k-3)*depth/7.5,.656,z-.24,.55,.16,.08,service)
        if y==31:
            winter_garden(flank,depth,base+5*FLOOR)
        if y==38:
            # The music shop has a small listening lounge below a deep
            # copper cornice. Its own projecting piano sign remains outside.
            arcade(flank,-1.42,top-2*FLOOR,depth*.71,FLOOR,local)
            flank.box(-1.42,1.77,top-FLOOR+.068,depth*.74,2.12,.19,copper)
        if y==57:
            corner(f,w,top-base,base)
        if y==65:
            arcade(f,w*.117,base+5*FLOOR,w*.74,FLOOR,local)
            arcade(flank,-.42,base+5*FLOOR,depth*.83,FLOOR,local)
            utilities(f,-w*.41,base+6*FLOOR+.56,top+.33)
        if y==88:
            arcade(flank,-depth*.15,base+4*FLOOR,depth*.58,FLOOR,local)
            utilities(f,-w*.38,base+3*FLOOR+.48,top+.21)
            # A partially clad service shaft and lowered perforated shades
            # interrupt the office grid at the corner.
            x=-w*.5+.49
            f.box(x,.43,(top+base)/2,.95,.57,top-base,slate_tile)
            for j in range(2,8):
                z=base+j*FLOOR
                f.box(x,.74,z+.32,1.08,.39,.42,alloy)
                f.box(x,.76,z+1.33,.46,.24,.99,steel)
                if j in (3,6):
                    f.box(x,.91,z+1.53,.11,.056,.09,indicator)
                if j in (2,4,5):
                    for k in range(6 if j==4 else 3):
                        f.box(x+2.24,.39,z+2.4-.179*k,3.16,.28,.136,tile)
        if y==129:
            steps(f,w,top)
            arcade(f,.53,base+4*FLOOR,w*.68,FLOOR,local)
        if y in (101,137):
            balcony(flank,depth,base,round((top-base)/FLOOR),side,local)
        if y==101:
            exterior_stair(flank,depth,base,top)
        if y in (38,88,109):
            # Rooftop plant with rust-brown cylindrical water tank, ladder and
            # an adjacent narrow pipe. Most of the tank is below sign level.
            x=-side*(w*.5-1.8)
            for span in (-1.13,1.13):
                f.box(x+span,-1.65,top+.68,.122,2.42,1.16,steel)
            m.tube(f.at(x,-1.66,top+1.16),f.at(x,-1.66,top+3.64),1.38,bronze,12)
            for height in (1.19,3.54):
                m.tube(f.at(x,-1.66,top+height),f.at(x,-1.66,top+height+.11),1.44,alloy,12)
            f.box(x,-1.66,top+3.85,.52,.52,.415,steel)
            f.box(x+.49,-.241,top+2.11,.134,.134,3.06,copper)
            for j in range(8):
                f.box(x-.28,-.19,top+1.06+j*.38,.522,.079,.069,steel)
        if y in (57,65,80,137):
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
        if y in (80,109,137):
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
        if y in (80,137,173):
            # Less prominent side alleys. Parked maintenance equipment, caged
            # stairwell windows and small service lamps break the gap below the
            # towers as the car crosses the next intersection.
            u=-side*(w*.5-1.1)
            for i in range(2,8):
                z=base+i*FLOOR
                f.box(u,.323,z+1.5,2.04,.67,3.27,cream_tile)
                f.box(u,.683,z+1.67,.91,.082,1.3,porthole if i%3 else warm)
                f.box(u,.767,z+1.67,.064,.093,1.31,steel)
                f.box(u,.761,z+1.12,1.19,.25,.12,black)
                if i in (2,5):
                    f.box(u,.723,z+2.58,.58,.28,.09,fluorescent)
            m.tube(f.at(u+side*.83,.82,.35),f.at(u+side*.83,.82,top-.7),.087,black,6)
        if y==208:
            # Set-back tower above a wider podium at the end of the canyon.
            # A recessed crown and an open steel mast break up the skyline.
            crown = top+FLOOR*11
            f.box(2.31,-depth*.52,(top+crown)/2,15.6,depth*.78,crown-top,black)
            for x in (-1.62,6.24):
                f.panel(x,-depth*.11+.026,(top+crown)/2,7.75,crown-top,curtain)
            x,y_side,_=f.at(10.11,-depth*.52,0)
            sidewall=Face(m,x,y_side,f.yaw+pi/2)
            sidewall.panel(0,.033,(top+crown)/2,depth*.78,crown-top,clerestory)
            for x in (-6.5,-2.2,2.2,6.5):
                sidewall.box(x,.18,(top+crown)/2,.68,.43,crown-top,patina)
            for i in (2,4,9,10):
                z=top+FLOOR*i
                sidewall.box(0,.208,z,depth*.79,.57,.63,bronze)
                f.box(2.31,-depth*.11+.23,z,15.81,.56,.68,bronze)
                if i==9:
                    sidewall.box(0,.51,z-.38,depth*.79,.078,.113,warm)
                    f.box(2.31,-depth*.11+.55,z-.38,15.81,.069,.112,warm)
            # A narrower communications core breaks the outline on one side.
            x=-5.57
            f.box(x,-depth*.44,top+10.5,4.05,11.8,21.,patina)
            f.box(x,-depth*.44,top+21.35,4.53,12.3,.68,granite)
            for j in range(6):
                f.box(x,-depth*.44+6.06,top+FLOOR*j+1.63,2.5,.33,1.18,
                      warm_sill if j in (2,3,5) else steel)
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
            for j in (0,1,3):
                z=crown+4*j+1.4
                for sign in (-1,1):
                    x=6+sign*(2.46-.39*j)
                    f.box(x,-7,z,.39,.46,1.87,white_enamel)
                    f.box(x-sign*.23,-7,z,.94,.36,.196,steel)

    tenant_row(-1,81.1,9.72,[(5,4,30),(4,6,0)])
    tenant_row(1,107.8,9.53,[(4,5,0),(6,8,29),(5,4,28)])
    for f,_,_,depth,_,top,_,y in extras:
        if y==173:
            copper_crown(f,depth,top)

    # Keep the approach after the original street. Room lighting depends on
    # the panel index, so pre-roll architecture must not renumber the bend.
    def approach(side,setback,end,bays,width,floors,windows,trim):
        d=bays*BAY
        x=side*setback
        top=floors*FLOOR
        front=Face(m,x+side*width/2,end-d,0)
        flank=Face(m,x,end-d/2,-side*pi/2)
        front.box(0,-d/2,(top-6.6)/2,width,d,top+6.6,trim)
        for face,span in ((front,width),(flank,d)):
            face.panel(0,.026,(top-6.6)/2,span,top+6.6,windows)
            for z in range(0,floors+1):
                face.box(0,.115,z*FLOOR,span+.11,.28,.36 if z%3 else .54,trim)
            for t in (-.49,.49):
                face.box(t*span,.13,top/2,.217,.31,top,trim)
        front.box(0,-d*.59,top+1.19,width*.47,d*.46,2.38,steel)
        front.box(0,-d*.59,top+2.44,width*.49,d*.48,.18,alloy)
        return flank,d

    approach(-1,12.8,-32.2,14,14.,9,curtain,patina)
    approach( 1,14.1,-36.6,11,11.,6,clerestory,granite)
    bar,d=approach(-1,8.55,-18.6,7,8.8,4,lounge,bronze)
    # A covered dining counter behind the last open bays of the shelter.
    red_paper=m.mat((.68,.074,.012),.56,emit=(2.96,.218,.032))
    rice_paper=m.mat((.67,.51,.28),.68,emit=(.61,.213,.049))
    bar.box(0,.41,1.95,d-.16,.32,3.27,rice_paper)
    bar.box(0,.63,1.07,d,.29,1.56,patina)
    bar.box(0,.94,1.89,d,1.05,.14,copper)
    bar.box(0,.84,3.92,d,1.63,.21,bronze)
    bar.box(0,1.59,3.72,d,.16,.29,fire_red)
    bar.box(0,.81,3.79,d-.21,1.33,.06,lit_ceiling)
    for j in range(8):
        bar.box((j-3.5)*BAY,.72,2.04,.092,.16,3.59,black)
    for j in range(7):
        u=(j-3)*BAY+.32
        bar.box(u-.30,1.09,3.43,1.44,.058,.65,bronze if j<3 else fire_red)
        if j not in (1,4):
            bar.box(u,1.36,3.41,.035,.035,.86,black)
            m.ball(bar.at(u,1.36,3.05),(.19,.19,.332),red_paper if j%3 else practical,
                   segments=8,rings=5)
            for z in (2.74,3.36):
                bar.box(u,1.36,z,.21,.21,.097,black)

    lobby,d=approach(1,9.2,-17.42,10,9.3,8,clerestory,pearl_panel)
    lobby.box(0,.42,5.82,d,.87,.36,steel)
    lobby.box(0,.61,5.57,d,.95,.16,copper)
    lobby.box(0,.58,5.45,d-.24,.73,.052,lit_ceiling)
    for j in range(6):
        lobby.box((j-2.5)*3.1,.32,4.58,.22,.72,9.16,alloy)
    for j in range(5):
        u=(j-2)*3.1
        lobby.box(u,.72,5.37,1.91,.14,.078,practical if j in (0,2) else warm)
        if j in (0,1,4):
            lobby.box(u,.38,2.15,2.78,.16,3.42,warm_sill)
            for dx in (-.92,0,.92):
                lobby.box(u+dx,.56,2.19,.103,.23,3.48,bronze)
            lobby.box(u,.54,4.24,2.23,.14,.26,amber)

    # Details facing the last bend. Thin valances, slats and cabinet doors are
    # single panels. Reserve solid geometry for the returns and overhangs that
    # read in silhouette from the road or shift visibly against a back wall.
    smoked_oak=m.mat((.13,.076,.028),.49,.09,(.038,.014,.005))
    plaster=m.mat((.53,.39,.28),.83,.02,(.19,.092,.034))
    frosted=m.mat((.32,.31,.28),.35,.13,(.085,.094,.092))
    linen=m.mat((.57,.46,.39),.77,.01,(.27,.182,.09))
    meeting=m.mat((.039,.052,.065),.21,.22,(.47,.374,.268),10)

    def supper_club(f,top):
        # A small counter restaurant above the lower arcade. Shelves and
        # hanging lamps sit behind the front mullions and the customers.
        z=top-2*FLOOR
        u=5.63
        f.panel(u,.397,z+1.62,6.35,3.14,plaster)
        f.box(u,.91,z+.09,6.63,1.67,.26,smoked_oak)
        f.box(u,.87,z+3.13,6.87,1.93,.28,bronze)
        f.panel(u,.46,z+1.87,5.83,1.32,smoked_oak)
        for x in (u-3.18,u+3.18):
            f.box(x,.96,z+1.59,.13,1.41,3.09,bronze)
        for j in range(2):
            h=z+1.24+.62*j
            f.box(u,.64,h,5.89,.48,.086,black)
            f.panel(u,.74,h+.54,5.72,.051,warm)
            for k in range(19):
                if (k+j)%7 in (1,3):
                    continue
                x=u-2.67+.292*k
                b=.24+.056*((j+k*5)%4)
                f.panel(x,.59,h+.042+b/2,.137,b,(patina,copper,ivory)[(k+j)%3])
                f.panel(x,.61,h+.082+b,.061,.11,opaque)
        f.box(u,1.01,z+1.09,6.18,.62,.13,tile)
        f.panel(u,1.32,z+.61,6.18,.87,smoked_oak)
        for j in (0,1,3,4):
            x=u+(j-2)*1.19
            f.panel(x,1.092,z+2.67,.033,.78,black)
            f.box(x,1.08,z+2.28,.42,.34,.26,table_lamp if j!=3 else lit_ceiling)
            f.panel(x,1.26,z+2.14,.32,.066,practical)
        for x,h in ((u-1.96,1.41),(u+.39,1.56),(u+1.18,1.5)):
            f.box(x,1.43,z+h-.36,.388,.316,.53,screen)
            m.ball(f.at(x-.063,1.38,z+h),(.13,.16,.173),screen,segments=6,rings=4)
        for i in range(5):
            f.box(u+(i-2)*BAY,1.619,z+1.59,.077,.092,3.06,patina)
        f.box(u,1.61,z+.87,6.31,.104,.086,alloy)
        # Partially lowered fabric shades in the room above the dining floor.
        for j,drop in enumerate((1.24,1.29,2.07,.58)):
            x=u+(j-1.5)*BAY
            f.panel(x,.29,top-.33-drop/2,1.46,drop,linen if j<2 else frosted)
            f.panel(x,.31,top-.33-drop,1.49,.061,bronze)
            for i in range(3):
                f.panel(x,.32,top-.47-i*.121,1.46,.039,smoked_oak)

    def broadcast_tower(f,depth,top):
        # The transmitter building steps back over a double-height lobby.
        # Fit out the two sides separately so the corner reads across the bend.
        x,y,_=f.at(2.31,-depth*.11,0)
        tower=Face(m,x,y,f.yaw)
        x,y,_=f.at(10.11,-depth*.52,0)
        side=Face(m,x,y,f.yaw+pi/2)
        z=top+FLOOR*4
        for wall,w in ((tower,15.6),(side,depth*.78)):
            wall.panel(0,.51,z+FLOOR,w,2*FLOOR,meeting)
            wall.box(0,.48,z,w+.93,1.17,.54,bronze)
            wall.box(0,.49,z+2*FLOOR,w+1.02,1.16,.69,black)
            wall.panel(0,1.11,z+2*FLOOR-.29,w+.88,.113,warm_sill)
            for j in range(6):
                u=(j/5-.5)*w
                wall.box(u,.78,z+FLOOR,.18,.58,2*FLOOR,bronze)
                if j<5:
                    wall.panel(u+w/10,.798,z+5.99,w*.134,.141,
                               opal if j in (2,3) else warm)
            wall.panel(0,.834,z+1.06,w,.83,opaque)
            wall.panel(0,.855,z+1.51,w,.113,copper)
        # A few suites have roller blinds. The lower floors also have a
        # differently pitched transom and a continuous service gallery.
        for j,start,n in ((1,0,3),(3,5,5),(7,1,4),(8,6,3),(10,0,2)):
            z=top+FLOOR*j+2.83
            for k in range(n):
                u=(start+k-4.5)*BAY
                drop=.37+.39*((j+k*3)%5)
                tower.panel(u,.39,z-drop/2,1.46,drop,porthole if k%3 else warm_sill)
                tower.panel(u,.41,z-drop,1.46,.097,alloy)
        for h in (top-6*FLOOR,top-3*FLOOR):
            f.panel(2.21,.28,h+FLOOR*.5,17.05,FLOOR,lounge if h<top-12 else meeting)
            f.box(2.21,.438,h,17.58,.78,.57,patina)
            for j in range(5):
                f.panel(-5.73+3.66*j,.57,h+2.85,1.05,.128,service if j==3 else warm_sill)
        # Atop the mast the asymmetric service deck supports a short antenna
        # cluster and a single sheltered equipment cabinet beside the ladder.
        z=top+FLOOR*11
        f.box(5.48,-7,z+4.04,6.63,2.57,.302,steel)
        f.box(3.54,-7,z+5.21,1.86,1.66,2.18,galvanized)
        for x,length in ((2.61,6.9),(3.47,4.02),(8.42,9.81)):
            f.box(x,-6.81,z+4.19+length/2,.117,.116,length,steel)
            f.box(x,-6.81,z+3.36+length,.341,.28,1.63,alloy)

    for f,flank,w,depth,base,top,side,y in extras:
        if y==129:
            supper_club(f,top)
        if y==173:
            # The customer lifts are set behind etched glass. Normal office
            # glazing continues past the lobby on the long elevation.
            u=w*.5-2.28
            f.box(u,.327,top*.51,3.21,.654,top*1.023,patina)
            for i in range(11):
                z=top-(i+.5)*FLOOR
                f.panel(u,.674,z,2.74,2.33,frosted if i%4 else warm_sill)
                f.panel(u,.698,z,.081,2.38,steel)
                if i in (1,4,5,9):
                    f.panel(u,.708,z+.94,1.49,.131,warm)
            for n in (2,6,9):
                z=top-FLOOR*n
                flank.panel(-1.41,.38,z+FLOOR*.5,12.4,FLOOR,lounge if n==6 else meeting)
                flank.box(-1.41,.39,z,12.67,.76,.42,concrete)
        if y==208:
            broadcast_tower(f,depth,top)

    # The gap beyond the flyover reveals a narrower, lower block in the
    # next street. Its upper floors peek past the tower only at the end.
    annex=Face(m,-14.82,236.31,-.087)
    top=FLOOR*12
    annex.box(0,-4.28,top/2-2.,12.4,8.56,top+4.,concrete)
    x,y,_=annex.at(6.2,-4.28,0)
    return_wall=Face(m,x,y,annex.yaw+pi/2)
    for wall,w in ((annex,12.4),(return_wall,8.56)):
        wall.panel(0,.031,top/2,w,top,meeting)
        for j in (2,4,6,7,10,12):
            z=FLOOR*j
            wall.box(0,.23,z,w+.38,.55,.52,patina)
            if j in (7,12):
                wall.panel(0,.52,z-.24,w+.21,.144,service)
        wall.panel(0,.23,top-3.5*FLOOR,w,FLOOR,lounge)
    annex.box(-1.74,-4.26,top+2.17,6.27,4.82,4.34,steel)
    for x,h in ((-3.31,4.2),(-2.54,6.8),(.27,3.27)):
        annex.box(x,-3.71,top+4.34+h/2,.159,.162,h,black)
        annex.box(x,-3.72,top+3.55+h,.54,.48,1.59,alloy)
    for j in (3,6,9):
        z=FLOOR*j
        annex.box(4.54,.59,z,3.41,1.25,.37,concrete)
        annex.panel(4.54,1.23,z+.61,3.41,.91,opaque)
        annex.panel(4.54,1.27,z+1.14,3.41,.092,alloy)

    # Keep sign hardware behind the original illuminated face. At this
    # distance a cable is a narrow strip, the angle post and driver box
    # need a full cross-section for the changing silhouette.
    def strap(f,a,b,width,mat):
        m.quad(f.at(*a),f.at(*b),f.at(b[0],b[1],b[2]+width),
               f.at(a[0],a[1],a[2]+width),mat)

    for face,u,z,w,h in sign_returns:
        s=1 if u>0 else -1
        outer=u+s*(w*.5+.117)
        wall=u-s*(w*.5+.29)
        face.box(outer,.13,z,.103,.33,h+.24,steel)
        strap(face,(outer,.14,z+h*.5+.09),(wall,.14,z+h*.5+.81),.074,alloy)
        for offset in (-.38,.06,.38):
            face.panel(outer,.33,z+offset*h,.138,.19,galvanized)
        bottom=z-h*.5
        face.box(wall,.37,bottom-.52,.34,.33,.63,galvanized)
        face.panel(wall,.549,bottom-.52,.29,.43,steel)
        face.panel(wall+.06,.552,bottom-.39,.095,.043,indicator)
        prev=(u,.31,bottom-.16)
        for j in range(1,7):
            t=j/6.
            p=(u+(wall-u)*t,.31+.084*sin(pi*t),bottom-.16-.41*t-.43*sin(pi*t))
            strap(face,prev,p,.044,rubber)
            prev=p

    # Slatted kitchen vents beside the two bright corner businesses. Narrow
    # metal hoods keep the cutouts dark even where street lights face the wall.
    for f,flank,w,d,base,top,side,y in extras:
        if y in (65,88):
            x=-side*(w*.5-(1.32 if y==65 else 2.91))
            z=top-(5.19 if y==65 else 8.5)
            f.box(x,.43,z,1.69,.44,1.37,anodized)
            f.panel(x,.66,z,1.49,1.16,rubber)
            for i in range(6):
                f.panel(x,.69,z-.48+i*.19,1.47,.091,galvanized)
            f.box(x,.76,z+.71,1.89,.82,.121,dark_panel)
            if y==65:
                # Short split curtains hang behind the dining room glass.
                z=base+6*FLOOR-.39
                f.panel(4.97,2.16,z,3.36,.052,bronze)
                for j in range(6):
                    drop=.58+.064*sin(2.2*j)
                    f.panel(3.62+.53*j,2.13,z-drop/2,.488,drop,
                            linen if j in (1,4) else smoked_oak)
        elif y==101:
            # A service cupboard at the foot of the hotel exterior stairs.
            u=-d*.5+3.26
            h=base+3*FLOOR+1.36
            flank.box(u,.54,h,1.01,.55,2.05,slate_tile)
            for s in (-1,1):
                flank.panel(u+s*.24,.841,h,.451,1.82,anodized)
                flank.panel(u+s*.066,.86,h,.044,.22,black)
                for j in range(3):
                    flank.panel(u+s*.24,.867,h+.57+j*.074,.33,.037,opaque)
