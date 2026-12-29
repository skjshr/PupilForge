"""Static civil works for the three-lane elevated roadway, dimensions in metres."""
import math
import random


def build(m):
    rng = random.Random(573)
    galvanized = m.mat((.28, .31, .32), rough=.34, metal=.63)
    aluminum = m.mat((.46, .5, .52), rough=.27, metal=.79)
    dark = m.mat((.067, .077, .085), rough=.53, metal=.25)
    gasket = m.mat((.012, .014, .018), rough=.78)
    steel = m.mat((.118, .157, .17), rough=.43, metal=.58)
    concrete = [m.mat((v, v*.981, v*.914), rough=.61, kind=6)
                for v in (.171, .199, .218, .231, .261, .289)]
    guide = [m.mat((.81, .75, .56), rough=.19, emit=(1.65, 1.52, 1.19)),
             m.mat((.78, .34, .044), rough=.2, emit=(2.14, .61, .049))]
    white = m.mat((.68, .76, .78), rough=.46, emit=(.35, .39, .39))
    green = m.mat((.022, .17, .11), emit=(.019, .081, .056))

    def span(x, a, b, z, width, height, mat):
        m.box((x, (a+b)/2, z), (width, b-a, height), mat)

    def wall(side, a, b, mat):
        # Stepped toe, inclined face and chamfered crown. Real recesses remain
        # at the boundaries of adjacent concrete pours.
        profile = [(5.36, -.08), (5.36, .108), (5.498, .31), (5.55, .96),
                   (5.577, .99), (5.868, .99), (5.882, .968), (5.882, -.08)]
        start = [(side*x, a, z) for x, z in profile]
        end = [(side*x, b, z) for x, z in profile]
        for i in range(len(profile)-1):
            m.quad(start[i], start[i+1], end[i+1], end[i], mat)
        # Matching vertices on the base close the two cross sections.
        for section in (start, end):
            for i in range(1, len(section)-1):
                m.tri(section[-1], section[i-1], section[i], mat)

    for sign in (-1, 1):
        light = guide[int(sign > 0)]
        # Short sections keep the conduit and gutter bounds local in the BVH.
        for a in range(-55, 245, 5):
            b = a+5
            span(sign*5.68, a, b, .43, .17, 1., gasket)
            span(sign*5.267, a, b, .015, .19, .036, concrete[0])
            span(sign*5.335, a, b, .038, .044, .036, dark)
            span(sign*5.49, a, b, .86, .066, .049, steel)
            span(sign*5.486, a, b, .794, .044, .043, dark)
        # The two opposite parapets are jointed in sets of five pours.
        for i, a in enumerate(range(-55, 245, 5)):
            gap = .062 if i % 5 == 0 else .019
            wall(sign, a+gap, a+4.992, rng.choice(concrete[1:5]))
            if i % 5 == 0:
                # Expansion joint flashing and the conduit slip collar.
                span(sign*5.513, a-.056, a+.115, .645, .036, .63, dark)
                span(sign*5.475, a-.098, a+.16, .828, .092, .134, galvanized)
            if a < 110:
                # Gully grate in the narrow drainage channel.
                span(sign*5.267, a+.3, a+.83, .034, .173, .01, gasket)
                for j in range(6):
                    y = a+.331+.087*j
                    span(sign*5.267, y, y+.026, .041, .16, .008, steel)
                span(sign*5.496, a+2, a+2.056, .83, .11, .16, galvanized)
            # Tubular edge rail and individual bolted shoes.
            for y in (a+.48, a+2.98):
                m.box((sign*5.697, y, 1.119), (.087, .116, .266), steel)
                if a < 105:
                    m.box((sign*5.69, y, 1.005), (.193, .222, .034), galvanized)
            if i % 2 == (sign > 0):
                # Delineator normal is slightly canted toward the centre lane.
                x, y = sign*5.473, a+2.88
                m.box((sign*5.575, y+.086, 1.105), (.26, .044, .061), steel)
                m.box((x, y, 1.101), (.143, .143, .219), dark, yaw=-sign*.28)
                m.box((x-sign*.024, y-.08, 1.119), (.095, .024, .105), light, yaw=-sign*.28)
                m.box((x-sign*.024, y-.08, 1.034), (.095, .024, .026), light, yaw=-sign*.28)
        for a in range(-55, 245, 5):
            b = min(245, a+5.0)
            x = sign*5.69
            m.tube((x, a, 1.237), (x, b, 1.237), .055, galvanized, sides=8)
            if a < 110:
                m.tube((x, a, 1.237), (x, a+.17, 1.237), .063, aluminum, sides=8)

        # Acoustic screens alternate with long open views. Each aluminium
        # cassette is seated in a channel on both sides.
        bays = [(7, 8), (68, 6), (117, 14)] if sign < 0 else [(31, 10), (95, 8), (175, 19)]
        for start, count in bays:
            end = start+count*2
            span(sign*5.793, start-.07, end+.07, 2.462, .144, .076, galvanized)
            span(sign*5.782, start, end, 1.136, .089, .268, dark)
            for i in range(count+1):
                y = start+i*2
                m.box((sign*5.781, y, 1.73), (.16, .096, 1.482), steel)
                m.box((sign*5.692, y, 1.73), (.025, .138, 1.482), galvanized)
                if i == count:
                    continue
                for j in range(3):
                    z = 1.27+j*.38
                    span(sign*5.792, y+.048, y+1.952, z+.189, .079, .374,
                         galvanized if j < 2 else steel)
                    span(sign*5.741, y+.048, y+1.952, z+.012, .058, .032, dark)
                    if y < 93:
                        span(sign*5.738, y+.048, y+1.952, z+.334, .063, .027, aluminum)

    # Small distance tablets. Slab, rectangular border, then raised seven-
    # segment glyphs on the face looking back along the roadway.
    marks = ((0, .099, .071, .013), (.036, .051, .013, .094),
             (.036, -.051, .013, .094), (0, -.099, .071, .013),
             (-.036, -.051, .013, .094), (-.036, .051, .013, .094),
             (0, 0, .071, .013))
    for index, y in enumerate((44, 144)):
        x = -5.66
        m.box((x, y, 1.418), (.065, .078, .846), galvanized)
        m.box((x, y-.049, 1.77), (.544, .037, .359), white)
        m.box((x, y-.073, 1.77), (.518, .013, .332), green)
        for col, glyph in enumerate(("12", "02346", "12" if index else "012345")):
            xx = x-.154+.134*col+.048*(col == 2)
            for seg in glyph:
                dx, dz, w, h = marks[int(seg)]
                m.box((xx+dx, y-.084, 1.77+dz), (w, .013, h), white)
        m.box((x+.056, y-.084, 1.68), (.022, .013, .022), white)

    # Box-truss gantry. Leave clear space beneath the lower maintenance tray.
    for sign in (-1, 1):
        x = sign*5.998
        m.box((x, 76, .57), (.576, 1.53, 1.52), concrete[2])
        for y in (75.78, 76.47):
            m.box((x, y, 1.37), (.513, .496, .123), dark)
            m.tube((x, y, 1.42), (x, y, 7.513), .158, galvanized, sides=12)
            for z in (2.15, 4.17, 5.805, 7.352):
                m.tube((x, y, z), (x, y, z+.085), .185, steel, sides=12)
        for z in (2.2, 4.21, 5.85, 7.39):
            m.box((x, 76.126, z), (.102, .716, .089), steel)
    for y in (75.813, 76.474):
        for z in (5.705, 7.361):
            m.box((0, y, z), (12.184, .154, .172), galvanized)
        for i in range(10):
            x = -6+1.2*i
            z1, z2 = (5.71, 7.36) if i%2 == 0 else (7.36, 5.71)
            m.tube((x, y, z1), (x+1.2, y, z2), .057, steel, sides=6)
    m.box((0, 75.748, 5.206), (11.772, 1.59, .11), dark)
    m.box((0, 74.933, 5.24), (11.824, .078, .192), galvanized)
    for i in range(17):
        m.box((-5.76+.72*i, 75.754, 5.118), (.063, 1.626, .083), steel)
    for i, x in enumerate((-2.451, 2.451)):
        label = m.mat((.01, .3, .14), emit=(1.4, 1.4, 1.25), kind=32+i)
        m.box((x, 75.693, 6.52), (4.594, .207, 2.214), aluminum)
        m.panel((x-2.27, 75.58, 7.60), (x+2.27, 75.58, 7.60),
                (x+2.27, 75.58, 5.44), (x-2.27, 75.58, 5.44), label)
        for dx in (-1.52, 0., 1.52):
            m.box((x+dx, 75.532, 7.698), (.061, .85, .061), steel)
            m.box((x+dx, 75.909, 7.535), (.066, .077, .311), steel)
            m.box((x+dx, 75.139, 7.674), (.768, .213, .107), dark)
            m.box((x+dx, 75.151, 7.612), (.673, .154, .025), white)

    # A skew interchange in the distance, with twin cap beams and steel webs.
    angle = .21
    c, s = math.cos(angle), math.sin(angle)

    def bridge(x, y, z, size, mat):
        m.box((x*c-y*s, 168+x*s+y*c, z), size, mat, yaw=angle)

    bridge(0, 0, 8.26, (48., 8.592, .569), concrete[2])
    for y in (-4.11, 4.11):
        bridge(0, y, 9.023, (48., .345, 1.153), concrete[4])
    for y in (-3.56, -1.19, 1.19, 3.56):
        bridge(0, y, 7.338, (48., .19, 1.318), steel)
        bridge(0, y, 6.68, (48., .628, .125), galvanized)
        for x in range(-12, 13, 3):
            bridge(x, y, 7.32, (.072, .441, 1.288), dark)
    for x in (-10., 10.):
        bridge(x, 0, 5.962, (2.85, 8.606, 1.327), concrete[1])
        bridge(x, 0, .06, (2.29, 3.398, 10.478), concrete[3])


def shelter(m):
    """Open-sided acoustic canopy with jointed roof panels and inspection lights."""
    frame=m.mat((.138,.172,.165),.48,.44)
    bond=m.mat((.038,.043,.046),.7)
    anodized=m.mat((.255,.275,.281),.30,.57)
    concrete=m.mat((.282,.259,.22),.77,kind=6)
    tile=m.mat((.217,.243,.211),.55)
    brown=m.mat((.173,.097,.048),.62)
    cabinet=m.mat((.5,.054,.016),.46,.19)
    pilot=m.mat((.52,.07,.015),.25,emit=(2.7,.046,.008))
    lamps=[m.mat((.74,.58,.34),.28,emit=c) for c in [(21.,10.8,4.03),(14.3,8.55,3.13),(18.,14.4,8.61)]]
    # Shallow ribs conceal the joints between curved roof bays.
    for bay in range(10):
        y=-54+3.5*bay
        m.box((0,y,6.226),(12.18,.172,.451),frame)
        m.box((0,y,6.029),(12.409,.327,.095),anodized)
        if bay<9:
            m.box((0,y+1.75,6.557),(12.494,3.51,.259),concrete)
            for i in (-4,-3,-2,-1,0,1,2,3,4):
                m.box((i*1.23,y+1.75,6.417),(1.214,3.326,.04),tile)
        for side in (-1,1):
            x=5.919*side
            m.box((x,y,3.54),(.227,.312,5.742),frame)
            for dx in (-.129,.129):
                m.box((x+dx,y,3.54),(.047,.382,5.742),anodized)
            m.box((x,y,1.031),(.654,.719,.283),concrete)
            m.box((x,y,5.967),(.675,.614,.282),bond)
            m.tube((x,y,4.91),(side*4.62,y,6.19),.14,frame,8)
            if bay==9:
                continue
            # Opaque fins transition to a view between the columns at the exit.
            if bay<6 or (side>0 and bay==6):
                for row in range(7):
                    z=1.437+row*.617
                    m.box((side*6.12,y+1.75,z),(.099,3.472,.602),tile if row%3 else concrete)
                    m.box((side*6.05,y+1.75,z-.295),(.06,3.47,.072),frame)
            m.box((x,y+1.75,5.69),(.26,3.50,.471),bond)
            for j in range(3):
                m.tube((side*5.68,y,5.50+.122*j),(side*5.68,y+3.5,5.50+.122*j),.045,brown if j==1 else frame,6)
            if bay in (1,5,8):
                m.box((side*5.56,y+.357,1.548),(.26,.411,.95),cabinet)
                m.box((side*5.413,y+.357,1.82),(.038,.189,.072),pilot)
            if (bay+int(side>0))%2:
                k=2 if bay==8 else int((bay%3)==1)
                m.box((side*4.127,y+1.75,5.982),(.51,2.183,.291),frame)
                m.box((side*4.127,y+1.75,5.805),(.28,1.986,.086),lamps[k])
                yield (side*4.127,y+1.75,5.74,42.,23. if k!=2 else 33.,9. if k!=2 else 20.,.56,1)
    yield (-7.19,-20.605,3.05,21.,2.4,.86,.58,3)
    yield (-7.19,-19.055,3.05,19.,9.4,2.1,.67,3)
    yield (8.48,-18.97,5.37,19.,11.,5.4,1.37,3)
