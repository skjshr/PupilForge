"""Four original illuminated advertisements. Raster artwork is built at runtime."""
from math import cos, sin, tau
import cv2 as cv
import numpy as np
from . import signs


def _word(im, box, text, color, fallback=None, style="roman", stroke=0):
    left, top, right, bottom = box
    mask = np.zeros((bottom-top,right-left), "u1")
    signs._label(mask,(0,0,right-left,bottom-top), text, fallback, style)
    if stroke:
        mask = cv.dilate(mask, np.ones((stroke,stroke),"u1"))
    layer=im[top:bottom,left:right]
    layer+=(np.asarray(color,"f")-layer)*(mask[:,:,None].astype("f")/255)


def _glint(im,x,y,span,color):
    r=int(span*1.6)
    a,b=max(x-r,0),max(0,y-r)
    sub=im[b:y+r,a:x+r]
    j,i=np.indices(sub.shape[:2],dtype="f")
    i=(i+a-x)/span
    j=(j+b-y)/span
    r2=i*i+j*j
    shine=np.exp(-r2*7)*.26+np.exp(-r2*2.5)*(np.exp(-i*i*1300)+np.exp(-j*j*750))
    sub+=shine[:,:,None]*np.asarray(color,"f")


def _c(v):
    return np.asarray(v,"f")


def _dial():
    """Brushed midnight-blue chronograph, engraved scales and applied indices."""
    y,x=np.indices((400,400),dtype="f")-200
    r=np.hypot(x,y)
    a=np.arctan2(y,x)
    lum=.23+.18*np.sin(2*a-.43)+.032*np.cos(143*a)+.013*np.sin(r*2.23)
    face=_c([.028,.148,.49])*lum[...,None]
    face[r>161]=(.007,.015,.038)
    for radius,tint,w in ((159,(.046,.132,.24),4),(164,(.46,.51,.59),1),
                          (184,(.081,.12,.205),7),(190,(.8,.89,1.15),2)):
        cv.circle(face,(200,200),radius,tint,w)

    def hand(c,t,start,end,color,width):
        def xy(v):
            return round(c[0]+v*sin(t*tau)),round(c[1]-v*cos(t*tau))
        cv.line(face,xy(start),xy(end),color,width)

    ivory=(2.27,2.41,2.65)
    metal=(.376,.487,.655)
    dark=(.007,.014,.022)
    for i in range(120):
        if i%10:
            hand((200,200),i/120,166 if i%2==0 else 173,179,metal,1)
        else:
            t=i/120
            hand((202,203),t,136,173,dark,12)
            hand((200,200),t,136,173,metal,11)
            hand((200,200),t-.003,137,172,ivory,2)
            hand((200,200),t,142,165,(1.14,1.42,1.59),4)
    # Sunken counter dials with concentric grooves and a bright turned lip.
    for cx,cy,t in ((109,199,.915),(291,199,.66),(200,292,.136)):
        dx,dy=x+200-cx,y+200-cy
        radius=np.hypot(dx,dy)
        theta=np.arctan2(dy,dx)
        mask=radius<43
        edge=.034+1.55*np.sin(theta+.65)**8
        groove=.017+.006*np.cos(radius*2.7)+.098*np.cos(2*theta-.3)**4
        face[mask]=np.where(radius>36,edge,groove)[mask,None]*_c([.57,.78,1.])
        for i in range(24):
            hand((cx,cy),i/24,27 if i%4==0 else 31,35,metal,2)
        hand((cx,cy),t,-5,27,ivory,2)
        cv.circle(face,(cx,cy),4,metal,-1)
    _word(face,(145,97,255,116),"VOLTERA",ivory)
    _word(face,(165,124,235,132),"AUTOMATIC",metal)
    for t,length in ((.84,103),(.16,139)):
        hand((204,205),t,-19,length,dark,15)
        hand((200,200),t,-19,length,metal,14)
        hand((200,200),t+.003,-12,length,ivory,4)
        hand((200,200),t,20,length-9,(1.17,1.84,2.12),5)
    hand((200,200),.517,-42,166,(3.9,.174,.003),3)
    cv.circle(face,(200,200),9,ivory,-1)
    cv.circle(face,(200,200),6,dark,-1)
    return face


def _steel(phi):
    """Cool broad strip lights and one hot reflector in the polished case."""
    cool=.018+.36*np.sin(phi+.69)**8+2.18*np.cos(phi)**34
    cool+=.681*np.cos(phi-.37)**64
    warm=.91*np.maximum(0,np.sin(phi-.55))**22
    return cool[...,None]*_c([.73,.891,1.32])+warm[...,None]*_c([1.24,.34,.067])


def _watch():
    y,x=np.indices((512,728),dtype="f")
    # A foil ribbon curls around the product. Tight hot streaks only catch
    # part of the sweep, rather than passing under the whole wordmark.
    sweep=y-.58*x+.00079*(x-436)**2
    im=np.empty((*x.shape,3),"f")
    im[:]=(.011,.004,.004)
    for pos,width,tint in ((-217,158,(2.57,.008,.002)),(-81,62,(2.33,.333,.005)),
                           (67,107,(2.22,.062,.001)),(165,68,(2.97,.24,.007)),
                           (208,19,(2.73,.481,.045)),(251,54,(2.09,.009,.002)),
                           (336,141,(.94,.003,.001))):
        im+=np.exp(-((sweep-pos)/width)**2)[...,None]*_c(tint)
    arc=x-.51*y+.00078*y*y
    mix=np.clip((arc-564)/88,0,1)
    blue=_c([.006,.022,.12])+np.exp(-((arc-661)/24)**2)[...,None]*_c([.18,.38,.91])
    im+=mix[...,None]*(blue-im)
    im+=np.exp(-((arc-597)/9)**2)[...,None]*_c([2.19,1.32,.68])
    for pos,w in ((-174,8),(-156,2),(-117,3),(-93,1),(65,3),(174,2),(213,7),(228,2),(261,3)):
        gleam=np.exp(-((sweep-pos)/w)**2-((x-(pos*37)%728)/223)**2)
        im+=gleam[...,None]*_c([4.1,1.18,.372])

    # Oblique projection. The stacked steel case stands well above the
    # bracelet, leaving a band of reflected orange under the sapphire lip.
    # Let the bracelet run off both edges and keep the product in the
    # upper right. The opposite diagonal is reserved for the campaign copy.
    dx,dy=(x-494)/1.18,(y-191)/1.18
    X=.989*dx-.146*dy
    Y=(.146*dx+.989*dy)*1.38
    u=.81*X-.5864*Y
    v=.5864*X+.81*Y
    r=np.hypot(u,v)
    a=np.arctan2(v,u)
    ax=np.abs(u+28)
    # Cambered faces of the bracelet, with staggered, brushed centre links.
    along=v-21+23*(ax<49)-.00092*ax**2
    link=along%48
    band=(ax<112)&(np.abs(v)>132)
    phase=.014*(u+29)+1.38*np.sin(v*.006)+.017*link+.91*(ax>49)
    phase+=.32*np.cos(.016*v)+.47*(u>22)+.146*np.cos(1.973*np.floor(along/48))
    phase+=.39*np.exp(-((link-4)/4)**2)-.65*np.exp(-((link-46)/3)**2)
    strap=_steel(phase)
    grain=np.random.default_rng(917).normal(1,.074,980).astype("f")
    brushed=(ax<46)&band
    strap[brushed]=(strap[brushed]*.67+.065)*grain[(u[brushed]*3+490).astype("i"),None]
    strap+=np.exp(-((ax-88)/22)**2)[...,None]*_c([.29,.053,.009])
    strap[(ax>46)&(ax<50)]=.007
    strap[(ax>50)&(ax<53)]+=1.013
    strap[(link<2.4)|(ax>108)]=(.005,.009,.022)
    strap[(link>3)&(link<5)]+=1.12
    strap*=np.clip(1-(np.abs(v)-209)*.0035,.08,1)[...,None]
    strap*=np.clip((r-181)/61,.109,1)[...,None]
    im[band]=strap[band]

    # Contoured lugs, crown and countersunk pushers.
    lug=(ax>94)&(ax<142-.31*(np.abs(v)-145))&(np.abs(v)>116)&(np.abs(v)<221)
    im[lug]=_steel(ax[lug]*.066+.009*v[lug])
    for level in (-82,0,82):
        button=(u>138)&(u<(232 if level==0 else 214))&(np.abs(v-level)<(28 if level==0 else 18))
        phase=(v[button]-level)*.062+.34*np.sin(.103*u[button])
        im[button]=_steel(phase)*(.71+.265*np.sin(v[button]*1.46))[:,None]
    body=np.hypot(X-3,Y-51)
    rim=(body<209)&(r>205)
    angle=np.arctan2(Y[rim]-51,X[rim]-3)
    im[rim]=_steel(2.01*angle+.31*np.sin(body[rim]*.19))*.42
    joint=rim&((body>200)&(body<204))
    im[joint]*=.085
    # The alternating polished facets reflect the softboxes at different
    # angles. Millimetre grooves interrupt the outer bright edge.
    for outer,inner,offset,slope in ((211,204,.43,.216),(204,199,1.53,.11),
                                      (199,180,.23,.051),(180,175,2.2,.18),
                                      (175,171,2.63,.39)):
        area=(r<=outer)&(r>inner)
        phi=1.37*a[area]+offset+(r[area]-inner)*slope
        im[area]=_steel(phi)
    im[(r>204)&(r<210)&(np.cos(133*a)>.57)]*=.18
    chapter=(r<=171)&(r>153)
    im[chapter]=(.013,.039,.079)
    im[chapter&(r>159)&(np.cos(a*60)>.88)]=(.74,.825,1.027)
    dial=r<=153
    face=cv.remap(_dial(),u*1.267+200,v*1.267+200,cv.INTER_LINEAR)
    # A broad, curved reflection on the crystal plus the edge of the softbox.
    reflection=Y+.634*X+.0029*X*X+52
    face+=np.exp(-(reflection/58)**2)[...,None]*_c([.068,.111,.307])
    face+=np.exp(-((reflection+47)/7)**2)[...,None]*_c([.437,.606,1.054])
    im[dial]=face[dial]
    _glint(im,291,115,41,(2.8,3.92,6.))
    _glint(im,683,280,26,(4.86,3.61,1.71))

    # Keep the hot edge of the bracelet but graduate to deep red behind
    # the copy. The reflected scarlet continues down to the cabinet seam.
    flag=np.clip((y-.53*x+24)/211,0,1)*np.clip((r-203)/58,0,1)
    im*=1-flag[...,None]*_c([.855,.978,.99])
    im+=np.exp(-((sweep-299)/99)**2)[...,None]*_c([.374,.004,.001])
    _word(im,(36,216,216,258),"一秒を、",(3.68,3.13,2.76),"SEIZE THE","mincho")
    _word(im,(36,271,220,314),"つかめ。",(3.68,3.13,2.76),"SECOND.","mincho")
    # Wordmark and its split V in a single, slightly forward-leaning lockup.
    logo=np.zeros((97,512,3),"f")
    white=(4.89,4.87,4.62)
    for path in ([(1,10),(27,10),(53,64),(41,88)],[(47,88),(84,10),(111,10),(68,88)]):
        cv.fillPoly(logo,[np.asarray(path,"i")],white)
    _word(logo,(124,10,505,88),"VOLTERA",white,stroke=2)
    logo=cv.warpAffine(logo,_c([[1,-.162,16],[0,1,0]]),(533,97))
    area=im[391:462,27:417]
    logo=cv.resize(logo,(390,71),interpolation=cv.INTER_AREA)
    area[:]=np.maximum(area,logo)
    _word(im,(122,468,401,482),"CHRONOGRAPH   /   SERIES 07",(1.33,1.52,1.72))
    return im


def _tower():
    """Frosted white face and a red folded H, the colours of Hako Bank."""
    y,x=np.indices((512,512),dtype="f")
    panel=3.84-.49*((x-214)**2+(y-185)**2)/105000
    # Uneven diffusion around long vertical banks of fluorescent tubes.
    panel+=.193*np.cos(x*.083)+.061*np.cos(x*.176)
    panel-=1.25*np.exp(-((x-397)/36)**2-((y-131)/181)**2)
    panel-=.91*np.exp(-((x-94)/51)**2-((y-377)/83)**2)
    im=panel[...,None]*_c([1,.977,.893])
    # The two uprights and the connecting fold are a single box monogram.
    # Leave enough optical space for the negative shapes to survive bloom.
    for tint,points in (
        ((1.65,.007,.002),[(81,80),(167,54),(167,275),(81,303)]),
        ((.61,.002,.001),[(81,303),(167,275),(167,211)]),
        ((1.27,.006,.002),[(345,109),(431,63),(431,300),(345,327)]),
        ((2.39,.034,.002),[(192,141),(431,63),(344,164),(192,214)]),
        ((.66,.003,.001),[(192,235),(318,194),(318,259),(192,302)])):
        cv.fillPoly(im,[np.asarray(points,dtype="i")],tint)
    # Slightly proud red acrylic leaves a soft return on the white face.
    mark=(im[:,:,1]<.1).astype("f")
    shadow=cv.GaussianBlur(mark,(19,19),4.3)*(1-mark)
    im*=1-shadow[...,None]*_c([.78,1.14,1.24])
    im*=np.interp(y,[0,160,323,470,511],[1.08,1,.86,.97,.84])[...,None]
    _word(im,(49,348,463,421),"ハコバンク",(.149,.004,.002),"HAKOBANK","gothic",8)
    # Replaceable branch blade, lit separately from the main lettering.
    im[447:]=panel[447:, :,None]*_c([.53,.57,.61])
    im[442:447]=(.244,.021,.016)
    _word(im,(38,466,259,491),"HAKO BANK",(.114,.009,.003),"GINZA BRANCH")
    _word(im,(328,462,471,492),"銀座支店",(.01,.036,.063),"ATM","gothic",2)
    for seam in (126,255,384):
        im[:442,seam:seam+2]*=.54
        im[:442,seam+2]*=1.13
    return im


def _cover(im, index):
    """Static dirt on the protective faces. The shader resolves LED cabinets."""
    rng=np.random.default_rng(876+index)
    def texture(h,w):
        return cv.resize(rng.standard_normal((h,w),dtype="f"),(512,512),
                         interpolation=cv.INTER_CUBIC)
    y,x=np.indices((512,512),dtype="f")
    edge=np.minimum(np.minimum(x,511-x),np.minimum(y,511-y))
    # Traces of run-off accumulate below the upper trim. A faint interior
    # veil scatters only neighbouring highlights, preserving the dark print.
    runs=np.maximum(0,texture(4,157)-.44)*np.exp(-y/104)
    gain=.994+.023*texture(6,8)+.012*texture(512,512)
    gain-=.067*runs+.339*np.exp(-edge/6.1)
    im*=gain[...,None]
    return im*.972+.028*cv.GaussianBlur(im,(15,15),3.3)


def _mountain():
    """Orthographic snow relief, raking sun and three planes of winter mist."""
    rng=np.random.default_rng(418)
    y,x=np.indices((512,1024),dtype="f")
    def cloud(rows,cols):
        return cv.resize(rng.standard_normal((rows,cols),dtype="f"),(1024,512),
                         interpolation=cv.INTER_CUBIC)
    mist=cloud(26,5)*.059+cloud(58,14)*.023+cloud(113,37)*.012
    height=np.maximum(0,y/415+mist*.41)
    im=_c([.0008,.025,.163])+height[...,None]**3*_c([.172,1.28,2.23])
    sun=np.hypot((x-600)/93,(y-259)/64)
    im+=np.exp(-sun*1.41)[...,None]*_c([2.89,2.47,1.82])
    # A shallow band of wind-blown ice crystals above the furthest ridge.
    cirrus=np.clip((mist+.031)*2.3,0,.42)*np.exp(-((y+.127*x-258)/56)**2)
    im+=cirrus[...,None]*_c([.53,.487,.34])
    for z,(offset,peak,amplitude) in enumerate(((335,277,113),(360,507,101),(383,792,236))):
        summit=peak+cloud(4,5)*31+cloud(13,12)*9
        ridge=y*(.355+.00049*y)+offset-amplitude*np.maximum(0,1-np.abs(x-summit)/398)
        ridge+=.12*np.abs(y-.39*np.abs(x-peak))
        # Domain-warp the gullies as they split towards the valley floor.
        warp=x-.00057*(x-peak)*y+cloud(7,14)*18+cloud(22,42)*3.68
        depth=y+cloud(10,11)*8.68+.39*np.abs(x-peak)
        for n in (15,34,71,143,285,568):
            field=cloud(n//3,n)
            layer=cv.remap(field,warp,depth,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
            ridge+=(.43*layer-.82*np.abs(layer))*(263/n)**.83
        # Solar rays come from the left. Sweep the previous terrain heights
        # towards each point to distinguish self-shadow from back-facing rock.
        horizon=ridge-.37*x
        shadow=np.clip((horizon-np.minimum.accumulate(horizon,axis=1))*.227,0,1)
        slope=cv.Sobel(ridge,cv.CV_32F,1,0)*.125
        tilt=cv.Sobel(ridge,cv.CV_32F,0,1)*.125
        frost=cloud(83,264)*.133+cloud(217,549)*.081
        snow=np.clip(1.17+.39*tilt-.413*np.abs(slope)-.00191*y+frost,0,1)
        sunlit=np.clip((.37-slope-.12*tilt)/np.sqrt(1+slope*slope+tilt*tilt),0,1)
        sunlit*=1-.91*shadow
        # Cold skylight in the hollows, warm snow on the broken ridge.
        ice=_c([.004,.012,.034])+snow[...,None]**2*_c([.041,.109,.227])
        ice+=(sunlit*(.071+snow**2))[...,None]*_c([2.16,2.1,2.29])
        # Suppress hidden surfaces before sampling the projected relief.
        envelope=np.minimum.accumulate(ridge[::-1],axis=0)[::-1]
        rows=np.searchsorted((envelope+x*2048).T.ravel(),(y+x*2048).T).T
        projected=ice[(rows-1)%512,x.astype("i")]
        mask=y>=envelope[0]
        if z<2:
            haze=(.49 if z==0 else .231)+mist*.42
            projected+=(im-projected)*haze[...,None]
        im[mask]=projected[mask]
    veil=np.exp(-((y+.059*x-428)/47)**2)*np.maximum(.008,.103+mist)
    im+=veil[...,None]*_c([.237,.577,.793])
    im*=np.clip((568-y)/279,.068,1)[...,None]
    im*=np.clip(.08+((y-467)/164)**2+(x/688)**4,.052,1)[...,None]
    # The two trails merge and disperse into the cirrus. Keep the head
    # of the plume just short of the aircraft and above the sunlit ridge.
    along=np.clip((x-315)/550,0,1)
    trail=y-194+135*along**1.68+(1-along)*cloud(16,20)*4
    width=1.34+9*(1-along)**2
    vapour=np.exp(-((np.abs(trail)-3)/width)**2)*along**1.77
    vapour*=np.clip((868-x)/13,0,1)
    im+=vapour[...,None]*_c([3.01,3.49,3.83])
    plane=np.asarray([(875,60),(896,45),(859,34),(868,29),(914,35),(934,22),
                      (940,24),(921,42),(916,78),(908,86),(907,51),(886,64),
                      (881,77),(875,81),(876,66),(859,63),(865,58)],"i")
    cv.fillPoly(im,[plane],(4.,4.3,4.5))
    white=(4.,4.38,4.5)
    _word(im,(55,49,401,167),"北へ。",white,"NORTH","mincho")
    _word(im,(55,386,395,440),"SORALINE",white)
    _word(im,(58,457,391,479),"冬の北海道キャンペーン",(.85,1.61,2.38),"HOKKAIDO WINTER","gothic")
    # A short route and frequency lockup is legible crossing the bridge.
    # Deepen the gradient over the foothills to hold the smaller type.
    shade=np.clip((y-309)/94,0,1)*np.clip((x-440)/244,0,1)
    im*=1-.82*shade[...,None]
    _word(im,(601,421,835,464),"羽田―新千歳",white,"HND - CTS","gothic")
    cv.circle(im,(919,424),66,(1.73,.009,.023),-1)
    if signs._font("gothic"):
        _word(im,(891,380,946,404),"毎日",white,style="gothic")
        _word(im,(879,413,924,467),"8",white)
        _word(im,(934,433,963,466),"便",white,style="gothic")
    else:
        _word(im,(901,374,937,416),"8",white)
        _word(im,(864,423,974,440),"FLIGHTS",white)
        _word(im,(884,447,954,465),"DAILY",white)
    return im


def _whisky():
    """Studio pack shot. Resolve a turned glass profile against a warm strip light."""
    y,x=np.indices((512,666),dtype="f")
    u=x-466
    rng=np.random.default_rng(704)
    def gaussian(t,w):
        return np.exp(-(t/w)**2)

    # Small out-of-focus practicals at the back of the bar and a polished
    # walnut counter. Keep the left of the image in deep shade for the copy.
    glow=gaussian(u-7,133)*gaussian(y-339,142)
    im=_c([.004,.0007,.0003])+glow[...,None]*_c([2.09,.301,.008])
    im+=(gaussian(u+17,234)*gaussian(y-251,207))[...,None]*_c([.156,.018,.002])
    for px,py,r,g in ((617,135,45,.067),(638,223,31,.126),(613,280,18,.163),
                      (331,62,28,.054),(301,98,17,.033),(35,469,63,.031)):
        dist=np.hypot(x-px,y-py)
        disk=g*(.5+.5*np.tanh((r-dist)/8)+.36*gaussian(dist-r,8))
        im+=disk[...,None]*_c([1.01,.229,.016])
    grain=cv.resize(rng.standard_normal((124,23),dtype="f"),(666,512))
    table=gaussian(u,209)*gaussian(y-452,43)*(.641+.115*grain)
    im[y>444]=table[y>444,None]*_c([1.05,.18,.012])
    im+=gaussian(y-446,2.2)[...,None]*table[...,None]*_c([.67,.217,.057])
    im*=1-(.998*gaussian(y-466,11)*np.exp(-(u/108)**8))[...,None]

    # Surface of revolution. The rounded shoulder, thick heel and stopper
    # have continuously varying normals, not bands of painted highlights.
    heights=[0,25,27,67,69,74,80,83,89,128,142,151,159,169,182,198,213,
             228,301,382,401,415,422,428,433,439,451,458,464,467,468,511]
    widths=[0,0,39,39,33,37,37,30,28,29,31,36,46,68,89,100,104,
            104,100,97,98,100,102,102,100,102,101,98,90,77,0,0]
    profile=np.interp(np.arange(512),heights,widths).astype("f")
    profile=cv.GaussianBlur(profile[:,None],(1,13),2.31)[:,0]
    profile[468:]=0
    profile[:24]=0
    profile[24:32]=(28,35,37,38,39,39,39,39)
    radius=profile[:,None]
    slope=np.gradient(profile)[:,None]
    t=np.clip(u/np.maximum(radius,1),-1,1)
    inside=np.abs(u)<radius
    angle=np.arcsin(t)
    depth=np.sqrt(1-t*t)
    # Fine fluting on the lower glass catches thin lines from the softbox.
    flutes=np.clip((y-352)/23,0,1)*np.clip((423-y)/17,0,1)
    flutes+=.51*gaussian(y-204,19)
    ripple=cv.resize(rng.standard_normal((16,116),dtype="f"),(666,512),
                     interpolation=cv.INTER_CUBIC)
    cut=np.sin(angle*31+.38*np.sin(y*.056))*flutes
    normal=angle+.093*cut+.014*ripple
    inv=1/np.sqrt(1+slope*slope)
    nx,ny,nz=np.sin(normal)*inv,-slope*inv,np.cos(normal)*inv
    rx,ry,rz=2*nx*nz,2*ny*nz,2*nz*nz-1
    fresnel=.041+.959*np.maximum(0,1-nz)**5

    # A barrel-shaped bottle lenses the luminous card behind it. Absorption
    # is channel-dependent and follows the chord through the amber spirit.
    inner=np.maximum(radius-8.4,0)*np.clip((444-y-7*depth)/14,0,1)
    distance=np.sqrt(np.maximum(0,inner**2-(u/1.36)**2))/93
    meniscus=113+2.4*depth
    spirit=(y>meniscus)&(distance>.01)&inside
    exit_angle=2*(angle-np.arcsin(t/1.38))+.19*cut+.21*slope+.016*ripple
    caustic=gaussian(exit_angle-.16,.39)+.49*gaussian(exit_angle+.69,.074)
    caustic*=.136+.94*gaussian(y-402,39)+.32*gaussian(y-193,39)
    caustic+=.28*(.5+.5*np.cos(32*angle))*flutes
    caustic+=1.44*gaussian(exit_angle+.077,.142)*gaussian(y-419,16)
    back=(.009+caustic*6.71)*(.14+.86*np.clip((y-134)/68,0,1))
    glass=np.exp(-distance[...,None]*_c([1.91,4.61,9.76]))*back[...,None]*_c([1.,.841,.512])
    glass*=1-np.clip((195-y)/39,0,1)[...,None]*_c([.29,.683,.948])
    # The transparent neck, heavy base and trapped reflections remain visible
    # beyond the fill level. Each heel bevel refracts a different card.
    heel=y+6*(1-depth)
    bevel=t+(.086*np.sin(heel*.28)+.051*np.cos(angle*16)+.009*ripple)*gaussian(y-448,20)
    base=.009+gaussian(bevel+.522,.061)+.75*gaussian(bevel-.31,.028)
    base+=.88*gaussian(t-.702,.097)+gaussian(t+.732,.036)
    base*=.19+.94*gaussian(heel-452,9)
    glass[~spirit]=base[~spirit,None]*_c([1.36,.69,.213])
    glass*=np.clip((1.033-np.abs(t))*4,.012,1)[...,None]
    glass*=np.where(spirit & (distance<.41) & (y>425),.112,1.)[...,None]
    for line,w,p in ((meniscus,.93,1.11),(428,2,.42),(438,1.4,1.28),
                     (445,.94,.41),(454,1.68,1.67),(462,1.2,.68)):
        bounce=p*gaussian(heel-line,w)*(.4+.29*np.sin(8*angle+y*.27))
        glass+=bounce[...,None]*_c([2.33,1.17,.321])

    # The key, narrow edge cards and negative fill are sampled in reflected
    # direction. The side strips turn around the shoulder and heel.
    studio=np.arctan2(rx,rz)
    for pos,width,power,tint in (
            (-2.53,.057,11.,(1.,.671,.246)),(-2.08,.169,8.,(1.,.752,.413)),
            (-1.517,.191,8.6,(1.,.945,.876)),(-1.26,.037,15.3,(1.,.945,.886)),
            (.274,.49,.59,(.91,.86,.72)),(1.44,.072,4.12,(1.,.77,.33)),
            (2.25,.102,16.,(1.,.807,.526)),(2.81,.041,11.,(1.,.617,.236))):
        strip=gaussian(studio-pos,width)*gaussian(ry,.82)
        glass+=(strip*fresnel*power)[...,None]*_c(tint)
    skylight=gaussian(ry+.765,.059)*gaussian(rx+.33,.36)
    glass+=(skylight*fresnel)[...,None]*_c([16.,13.4,9.2])
    glass+=(fresnel*gaussian(ry+.126,.38))[...,None]*_c([.217,.119,.047])

    # Matte black paper, gilded double rule and a curved crest. Project the
    # typesetting from a flat print using the arc distance round the bottle.
    paper=np.empty((136,221,3),"f")
    paper[:]=(.013,.006,.002)
    gold=(2.87,1.51,.381)
    for edge in (3,7):
        cv.rectangle(paper,(edge,edge),(220-edge,135-edge),gold,1)
    for rad in (19,16):
        cv.circle(paper,(110,34),rad,gold,1)
    for n in range(14):
        theta=n*tau/14
        cv.line(paper,(110,34),(110+round(13*sin(theta)),34+round(13*cos(theta))),gold,2)
    _word(paper,(44,59,177,102),"宵樽",(3.41,2.43,1.007),"YOITARU","mincho")
    _word(paper,(56,112,165,122),"Y O I T A R U",gold)
    px=110+angle*106
    py=y-217+9*(1-depth)
    label=(px>=0)&(px<=220)&(py>=0)&(py<=135)
    stamped=cv.remap(paper,px,py,cv.INTER_LINEAR)
    foil=.237+.58*gaussian(t+.263,.446)+.844*gaussian(t-.371,.128)
    foil+=.096*rng.random(t.shape,dtype="f")
    glass[label]=stamped[label]*foil[label,None]
    glass[label]+=(gaussian(t[label]+.69,.123)*.12)[:,None]*_c([1.,.67,.36])

    # Rolled brass tamper band, lacquer and fine vertical milling.
    cap=y<71
    knurl=.65+.35*np.cos(angle*93)
    brass=.076+.98*gaussian(t+.553,.188)+.761*gaussian(t-.379,.293)
    glass[cap]=(knurl*brass)[cap,None]*_c([.143,.062,.027])
    for line,w in ((29,1.27),(33,.69),(61,.94),(66,2.42),(74,1.42),(81,.91)):
        rule=np.abs(y+2*(1-depth)-line)<w
        glass[rule]=brass[rule,None]*_c([3.39,1.69,.398])
    opacity=np.clip(radius-np.abs(u),0,1)
    im+=(glass-im)*opacity[...,None]
    reflection=im[423:467][::-1]*_c([.184,.136,.073])
    im[468:]+=cv.GaussianBlur(reflection,(7,3),1.4)
    # Warm foil stock in the lettering, quieter than the specular accents.
    _word(im,(42,142,291,271),"宵樽",(3.27,1.769,.557),"YOITARU","mincho")
    _word(im,(48,292,292,315),"M A L T   W H I S K Y",gold)
    _word(im,(52,363,289,391),"夜を、ひとくち。",(2.74,1.742,.586),"SIP THE NIGHT","mincho")
    _glint(im,393,180,27,(2.62,1.66,.779))
    _glint(im,551,447,24,(2.13,1.49,.633))
    return im


def atlas():
    """Four 512-square RGB panels, three contiguous radiance planes per panel."""
    out=np.empty((4,3,512,512),"f")
    for i,draw in enumerate((_watch,_tower,_mountain,_whisky)):
        image=draw()
        tile=cv.resize(image,(512,512),interpolation=cv.INTER_AREA)
        out[i]=_cover(tile,i).transpose(2,0,1)
        del image
    np.clip(out,0,8,out=out)
    return out.reshape(12,512,512)
