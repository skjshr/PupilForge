"""Four original illuminated advertisements. Raster artwork is built at runtime."""
from math import cos, sin, tau
import cv2 as cv
import numpy as np
from .signs import _label


def _word(im, box, text, color, fallback=None, style="roman", stroke=0):
    left, top, right, bottom = box
    mask = np.zeros((bottom-top,right-left), "u1")
    _label(mask,(0,0,right-left,bottom-top), text, fallback, style)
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
    dx,dy=x-358,y-163
    X=.989*dx-.146*dy
    Y=(.146*dx+.989*dy)*1.38
    u=.621*X-.784*Y
    v=.784*X+.621*Y
    r=np.hypot(u,v)
    a=np.arctan2(v,u)
    ax=np.abs(u+28)
    link=(v-21+23*(ax<49))%48
    band=(ax<112)&(np.abs(v)>132)
    phase=.014*(u+29)+1.38*np.sin(v*.006)+.025*link+.91*(ax>49)
    phase+=.39*np.exp(-((link-4)/4)**2)-.65*np.exp(-((link-46)/3)**2)
    strap=_steel(phase)
    strap[(ax>46)&(ax<50)]=.007
    strap[(ax>50)&(ax<53)]+=1.013
    strap[(link<2.4)|(ax>108)]=(.005,.009,.022)
    strap[(link>3)&(link<5)]+=1.12
    strap*=np.clip(1-(np.abs(v)-209)*.0028,.12,1)[...,None]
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
    _glint(im,186,98,56,(2.8,3.92,6.))
    _glint(im,518,238,44,(4.86,3.61,1.71))

    im*=(.046+.954/(1+np.exp((y-347)/12)))[...,None]
    # Wordmark and its split V in a single, slightly forward-leaning lockup.
    logo=np.zeros((97,512,3),"f")
    white=(4.43,4.42,4.21)
    for path in ([(1,10),(27,10),(53,64),(41,88)],[(47,88),(84,10),(111,10),(68,88)]):
        cv.fillPoly(logo,[np.asarray(path,"i")],white)
    _word(logo,(124,10,505,88),"VOLTERA",white,stroke=2)
    logo=cv.warpAffine(logo,_c([[1,-.162,16],[0,1,0]]),(533,97))
    area=im[369:466,97:630]
    area[:]=np.maximum(area,logo)
    _word(im,(260,470,541,486),"C H R O N O G R A P H    0 7",(1.33,1.52,1.72))
    return im


def _tower():
    """Frosted white face and a red folded H, the colours of Hako Bank."""
    y,x=np.indices((512,512),dtype="f")
    panel=3.61-.49*((x-214)**2+(y-185)**2)/105000
    # Uneven diffusion around long vertical banks of fluorescent tubes.
    panel+=.095*np.cos(x*.083)+.041*np.cos(x*.176)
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
    im*=np.interp(y,[0,160,323,470,511],[1.08,1,.86,.97,.84])[...,None]
    _word(im,(55,352,457,431),"ハコバンク",(.229,.004,.002),"HAKOBANK","gothic",6)
    _word(im,(142,452,370,473),"H A K O   B A N K",(.097,.013,.006))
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
    """A brushed winter sky and snowfields lit from the left."""
    rng=np.random.default_rng(418)
    y,x=np.indices((512,1024),dtype="f")
    def cloud(rows,cols):
        return cv.resize(rng.standard_normal((rows,cols),dtype="f"),(1024,512),
                         interpolation=cv.INTER_CUBIC)
    mist=cloud(28,5)*.09+cloud(65,14)*.032+cloud(107,37)*.02
    height=np.maximum(0,y/430+mist*.51)
    im=_c([.0008,.039,.255])+height[:,:,None]**3*_c([.19,1.28,2.03])
    sun=np.hypot((x-596)/81,(y-261)/48)
    im+=np.exp(-sun*.97)[:,:,None]*_c([3.78,3.11,1.82])
    # Orthographic projection of two rough height fields. For each screen
    # column the reverse envelope discards terrain hidden by the nearer ridges.
    for z,(offset,peak,amplitude) in enumerate(((324,386,96),(371,779,229))):
        summit=peak+cloud(4,5)*21+cloud(13,12)*6
        ridge=y*(.26+.00074*y)+offset-amplitude*np.maximum(0,1-np.abs(x-summit)/386)
        ridge+=.15*np.abs(y-.47*np.abs(x-peak))
        fold=np.clip(x-.00155*(x-peak)*y+cloud(11,16)*7,0,1023)
        for n in (12,28,58,118,244,508):
            field=cloud(n//2,n)
            ridge+=cv.remap(field,fold,y,cv.INTER_LINEAR)*(260/n)**.86
        # Holes in the snow cover reveal the dark rock of steep faces.
        slope=cv.Sobel(ridge,cv.CV_32F,1,0)*.125
        tilt=cv.Sobel(ridge,cv.CV_32F,0,1)*.125
        snow=np.clip(1.27+tilt*.46-np.abs(slope)*.29-y*.0027,0,1)
        light=np.clip((.24-slope*.45+tilt*.07)/np.hypot(1,slope),0,1)
        ice=_c([.001,.006,.026])+snow[:,:,None]**2*_c([.036,.119,.278])
        ice+=(light*(.021+snow**2))[:,:,None]*_c([1.88,2.71,3.61])
        envelope=np.minimum.accumulate(ridge[::-1],axis=0)[::-1]
        rows=np.searchsorted((envelope+x*2048).T.ravel(),(y+x*2048).T).T
        projected=ice[(rows-1)%512,x.astype("i")]
        mask=y>=envelope[0]
        if z==0:
            projected=projected*.36+im*.47
        im[mask]=projected[mask]
    im*=np.clip((536-y)/245,.047,1)[:,:,None]
    im*=np.clip(.05+((y-467)/165)**2+(x/706)**4,.05,1)[:,:,None]
    # A thin banking contrail passes above the peaks.
    for shift in (0,5):
        along=np.arange(332,902,dtype="f")
        line=np.stack((along,213-161*((along-332)/570)**2+shift),axis=-1)
        cv.polylines(im,[line.astype("i")],False,(2.96,3.4,3.67),2)
    plane=np.asarray([(875,60),(896,45),(859,34),(868,29),(914,35),(934,22),
                      (940,24),(921,42),(916,78),(908,86),(907,51),(886,64),
                      (881,77),(875,81),(876,66),(859,63),(865,58)],"i")
    cv.fillPoly(im,[plane],(4.,4.3,4.5))
    white=(4.,4.38,4.5)
    _word(im,(67,60,421,174),"北へ。",white,"NORTH","mincho")
    _word(im,(61,390,449,452),"SORALINE",white)
    _word(im,(64,468,356,486),"W I N T E R   /   H O K K A I D O",(.57,1.37,2.25))
    return im


def _whisky():
    """Back-lit amber glass. The curved shoulder and heel refract the light box."""
    y,x=np.indices((512,666),dtype="f")
    u=x-465
    r2=(u/214)**2+((y-330)/219)**2
    im=_c([.008,.001,.0004])+np.exp(-r2*1.87)[:,:,None]*_c([3.58,.59,.032])
    floor=y>468
    im[floor]*=.12
    im+=np.exp(-np.abs(y-469)*.17-((u+50)/210)**2)[:,:,None]*_c([1.63,.51,.077])
    # Radius profile for stopper, collar, taper, curved shoulder and heavy base.
    radius=np.interp(y,[0,21,22,74,77,122,141,156,169,177,192,384,426,450,462,467,468],
                      [0,0,44,44,34,35,42,66,95,107,112,107,108,106,99,87,0]).astype("f")
    t=u/np.maximum(radius,1)
    edge=np.abs(t)
    inside=edge<1
    ang=np.arcsin(np.clip(t,-1,1))
    bend=cv.Sobel(radius,cv.CV_32F,0,1)*.067
    # Amber transmission, cut facets around the base, narrow paired softbox reflections.
    cuts=np.cos(32*ang+.019*y)*np.clip((y-367)/47,0,1)
    path=.85-1.47*edge**4+.41*cuts+.68*np.cos((y-411)/80)
    amber=np.maximum(.004,path)**2*(.43+.57*np.sin(ang*2.4+.77)**2)
    amber[y<151]=.004
    amber[y<178]*=.55
    glass=_c([.027,.004,.0001])+amber[:,:,None]*_c([1.54,.175,.004])
    glass*=np.clip((456-y)/64,.141,1)[:,:,None]
    glass*=np.clip(1.18-t*t,.16,1)[:,:,None]
    for p,w,g in ((-.96,.018,3.),(-.77,.081,.73),(-.63,.012,1.2),
                  (.43,.23,.095),(.81,.032,.65),(.92,.028,2.13)):
        glow=g*np.exp(-((t-p+bend*.39+cuts*.024)/w)**2)
        glass+=glow[:,:,None]*_c([1.,.73,.41])
    for center,width,v in ((80,2,1.6),(146,2,.78),(170,1.2,1.3),(428,4,.16),
                           (447,2.7,.87),(451,1.4,1.54),(458,1,.86)):
        sheen=np.exp(-((y-center+edge**2*6)/width)**2)*(.54+.36*np.cos(ang*5))
        glass+=sheen[:,:,None]*_c([v,v*.79,v*.36])
    im[inside]=glass[inside]
    reflection=im[424:467][::-1]*_c([.17,.13,.072])
    im[469:]+=cv.GaussianBlur(reflection,(7,3),1.2)
    im[463:]*=(1-.91*np.exp(-((y[463:]-467)/5)**2-(u[463:]/100)**8))[:,:,None]
    foil=.12+.85*np.exp(-((t+.44)/.34)**2)+.42*np.exp(-((t-.67)/.18)**2)
    cap=inside&(y<77)
    im[cap]=(foil[cap]*(.36+.23*np.cos(ang[cap]*81)))[:,None]*_c([.21,.083,.015])
    for mid,h in ((25,1),(66,3),(73,1)):
        rule=cap&(np.abs(y-mid)<h+1)
        im[rule]=foil[rule,None]*_c([3.3,1.86,.37])
    # Gold-foiled charcoal paper wraps around the bottle.
    bottom=y+9*t*t
    label=inside&(bottom>214)&(bottom<368)
    im[label]=(.75+.54*np.cos(t[label]*4))[:,None]*_c([.011,.006,.003])
    gold=(2.56,1.38,.36)
    for mid,w in ((219,1.3),(225,.6),(356,.8),(362,1.1)):
        rule=label&(np.abs(bottom-mid)<w)
        im[rule]=foil[rule,None]*_c(gold)
    for radius in (19,16):
        cv.circle(im,(465,251),radius,gold,1)
    for n in range(12):
        theta=n*tau/12
        cv.line(im,(465,251),(465+round(13*sin(theta)),251+round(13*cos(theta))),gold,2)
    _word(im,(404,279,526,321),"宵樽",(3.63,2.27,.77),"YOITARU","mincho")
    _word(im,(400,331,530,343),"Y O I T A R U",gold)
    _word(im,(49,157,286,279),"宵樽",(3.77,1.83,.46),"YOITARU","mincho")
    _word(im,(55,298,278,321),"M A L T   W H I S K Y",gold)
    _word(im,(53,368,286,396),"夜を、ひとくち。",(3.34,2.31,.92),"SIP THE NIGHT","mincho")
    _glint(im,386,164,53,(4.6,2.7,1.23))
    _glint(im,556,437,41,(3.1,1.81,.75))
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
