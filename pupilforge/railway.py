"""Single-track steel viaduct in its own rigid frame, across the expressway."""
from math import sin, cos

CHAINAGE = 31.35
SKEW = .195
TOP = 7.92
PITCH = 20.
SPEED = 14.6


def train(t):
    # Keep both ends off the road while the span is in view.
    offset=(SPEED*t-5.7+PITCH*.5)%PITCH-PITCH*.5
    for car in range(-2,3):
        yield car*PITCH+offset


def build(m):
    steel=m.mat((.079,.122,.127),.49,.43)
    edge=m.mat((.139,.181,.169),.4,.31)
    plate=m.mat((.117,.166,.146),.51,.27)
    grey=m.mat((.241,.215,.172),.72,kind=6)
    dark=m.mat((.033,.035,.038),.69)
    weather=m.mat((.168,.104,.064),.6,.26)
    alloy=m.mat((.33,.357,.361),.34,.62)
    porcelain=m.mat((.47,.45,.321),.57)
    blade=m.mat((.51,.63,.61),.28,emit=(7.5,12.6,11.8))
    ruby=m.mat((.46,.021,.008),.26,emit=(6.8,.039,.016))
    def bar(a,b,r,mat):
        m.tube(a,b,r,mat,6)

    # Pad foundations, flared cap, pair of sliding bearings per pier.
    for x in (-8.31,8.31):
        m.box((x,0,-1.28),(1.68,2.72,13.36),grey)
        m.box((x,0,5.69),(2.13,4.32,.83),grey)
        for side in (-1,1):
            m.box((x,1.39*side,6.17),(.87,.82,.2),dark)
            m.box((x,1.39*side,6.28),(1.,.92,.09),edge)
        bar((x-.87,-1.02,-2),(x-.87,-1.02,5.22),.098,dark)
        bar((x-.87,-1.02,5.22),(x-1.16,-1.72,5.86),.098,dark)

    m.box((0,0,7.46),(56,4.27,.344),grey)
    for side in (-1,1):
        y=1.39*side
        m.box((0,y,6.8),(56,.071,1.01),steel)
        for z in (6.335,7.263):
            m.box((0,y,z),(56,.49,.083),edge)
        for i in range(-9,10):
            x=i*1.55
            m.box((x,y,6.81),(.083,.392,.92),plate)
            if i%4==2:
                m.box((x,y+side*.049,6.808),(.59,.057,.824),plate)
                for u in (-.223,.223):
                    for j in range(5):
                        m.box((x+u,y+side*.09,6.46+j*.169),(.066,.039,.062),weather)
        m.box((0,side*2.085,7.748),(56,.187,.349),steel)
        m.box((0,side*.5335,TOP-.068),(56,.081,.136),weather)
        m.box((0,side*.5335,TOP-.011),(56,.092,.022),alloy)
        for i in range(-13,14):
            m.box((i*1.49,side*2.09,8.21),(.049,.052,.908),edge)
        for z in (8.,8.26,8.64):
            bar((-26,side*2.09,z),(26,side*2.09,z),.027,alloy)
    for i in range(-5,6):
        x=i*3.1
        m.box((x,0,6.95),(.13,2.735,.651),steel)
        m.box((x,0,6.64),(.28,2.735,.068),dark)
        m.box((x,-1.716,6.721),(.084,.83,.092),edge)
        m.box((x,-2.067,7.019),(.065,.075,.66),edge)
        if i<5:
            bar((x,-1.38,6.55),(x+3.1,1.38,6.55),.048,steel)
            bar((x,1.38,6.55),(x+3.1,-1.38,6.55),.048,steel)
    for j in range(4):
        bar((-26,-1.88+j*.077,6.83+.119*j),(26,-1.88+j*.077,6.83+.119*j),
            .063 if not j else .045,dark if j%2 else alloy)
    for x in (-4.26,3.61):
        m.box((x,0,6.484),(1.99,.52,.216),dark)
        m.box((x,0,6.362),(1.81,.36,.062),alloy)
        for y in (-.077,.077):
            m.box((x,y,6.324),(1.66,.066,.033),blade)
    for x in (-9.1,6.88):
        m.box((x,1.79,11.09),(.21,.233,7.03),steel)
        m.box((x,.45,14.26),(.133,3.52,.13),alloy)
        bar((x,1.79,12.92),(x,-.27,14.26),.049,alloy)
        for j in range(6):
            m.box((x,0,14.10-.081*j),(.245,.165,.044),porcelain)
        m.box((x,0,13.395),(.083,.044,.627),alloy)
        m.box((x,-2.225,7.86),(.145,.14,.18),ruby)
    for z in (13.08,13.67):
        bar((-30,0,z),(30,0,z),.012,dark)
    for x in range(-15,16,5):
        bar((x,0,13.08),(x,0,13.67),.008,dark)
