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
    face=np.zeros((400,400,3),"f")
    y,x=np.indices((400,400),dtype="f")-200
    r=np.hypot(x,y)
    a=np.arctan2(y,x)
    # Guilloche dial with opposing sunburst highlights and engraved chapter ring.
    lum=(.29+.245*np.sin(2*a-.5)+.035*np.cos(174*a)+.032*np.sin(r*2.6))
    face[:]=_c([.012,.11,.36])*lum[:,:,None]
    face[r>160]=(.004,.016,.066)
    for radius,color,w in ((163,(.44,.68,.95),2),(182,(.032,.082,.18),8),(190,(.72,.94,1.6),3)):
        cv.circle(face,(200,200),radius,color,w)
    def hand(c,t,start,end,color,width):
        def xy(v):
            return round(c[0]+v*sin(t*tau)),round(c[1]-v*cos(t*tau))
        cv.line(face,xy(start),xy(end),color,width)
    white=(2.6,3.65,4.5)
    metal=(.55,.85,1.25)
    for i in range(60):
        if i%5:
            hand((200,200),i/60,166,175,metal,3)
        else:
            hand((200,200),i/60,139,173,metal,14)
            hand((200,200),i/60,140,168,white,6)
    for center,angle in (((113,202),.89),((287,202),.66),((200,288),.15)):
        cv.circle(face,center,44,metal,-1)
        cv.circle(face,center,39,(.004,.015,.037),-1)
        for i in range(12):
            hand(center,i/12,30,36,metal,2)
        hand(center,angle,-4,29,white,3)
    _word(face,(148,100,252,118),"VOLTERA",white)
    for t,length in ((.84,101),(.16,136)):
        hand((200,200),t,-23,length,(.003,.009,.029),21)
        hand((200,200),t,-20,length,metal,16)
        hand((200,200),t,26,length-8,white,8)
    hand((200,200),.48,-42,169,(4.,.04,.003),4)
    cv.circle(face,(200,200),11,white,-1)
    cv.circle(face,(200,200),7,(.04,.065,.1),-1)
    return face


def _watch():
    y,x=np.indices((512,728),dtype="f")
    im=np.empty((*x.shape,3),"f")
    diagonal=x-y*.62
    im[:]=_c([.017,.024,.09])+np.exp(-((diagonal-230)/285)**2)[:,:,None]*_c([.004,.13,.57])
    for pos,width,tone in ((-100,181,(2.9,.016,.002)),(2,8,(3.4,.37,.012)),
                           (97,32,(2.45,.012,.006)),(422,167,(3.5,.009,.001)),
                           (545,42,(.94,.002,.002)),(527,6,(4.5,1.65,.21)),
                           (587,13,(4.5,.01,.016)),(621,2,(.27,.61,1.75))):
        mix=np.exp(-np.abs((diagonal-pos)/width)**8)
        im+=mix[:,:,None]*(_c(tone)-im)
    lines=.78+.1*np.cos(diagonal*.18)+.13*np.cos(diagonal*.059)
    im*=lines[:,:,None]
    for i in (12,32,93,126,349,425,461,467,514,586):
        flare=np.exp(-((diagonal-i)/2.3)**2-((y-(i*47)%490)/147)**2)
        im+=flare[:,:,None]*_c([3.7,.49,.073])
    # Inverse projection into the watch's own oblique coordinates.
    u=(x-344)*.73+(y-185)*.684
    v=((y-185)*.73-(x-344)*.684)*1.18
    r=np.hypot(u,v)
    a=np.arctan2(v,u)
    def chrome(b):
        streak=.024+1.65*np.cos(b)**12+.44*np.sin(b+.2)**12
        return streak[...,None]*_c([.72,1.05,1.52])
    ax=np.abs(u)
    link=(v+23*(ax<46))%47
    band=(ax<105)&(r>178)
    strap=chrome(u*.012+np.sin(v*.009)+link*.041+.94*(ax>46))
    strap*=np.where(ax<46,.37,.84)[:,:,None]
    strap[(ax>44)&(ax<48)]=.009
    strap[(ax>48)&(ax<51)]+=1.37
    strap[(link<3)|(ax>101)]=(.004,.007,.018)
    strap[(link>3)&(link<6)]+=1.31
    strap*=np.clip(1-(np.abs(v)-214)*.007,.09,1)[:,:,None]
    im[band]=strap[band]
    for level in (-72,0,72):
        button=(u>142)&(u<(228 if level==0 else 208))&(np.abs(v-level)<(26 if level==0 else 18))
        im[button]=chrome((v[button]-level)*.083)*(.81+.31*np.sin(v[button]*1.39))[:,None]
    # Alternating bevels catch the softbox at different angles.
    for outer,inner,offset in ((208,197,.04),(197,192,1.21),(192,182,.54),(182,178,2.3)):
        active=(r<=outer)&(r>inner)
        im[active]=chrome(a[active]-.5+offset+(r[active]-inner)*.077)
    chapter=(r<=178)&(r>154)
    im[chapter]=_c([.003,.009,.047])
    notch=chapter&(r>160)&(np.cos(a*60)>.86)
    im[notch]=(.51,.83,1.28)
    dial=r<=154
    face=cv.remap(_dial(),u*1.25+200,v*1.25+200,cv.INTER_LINEAR)
    face+=np.exp(-((u+83)/45)**2)[:,:,None]*_c([.009,.041,.2])
    face+=np.exp(-((v+.29*u+125)/16)**2)[:,:,None]*_c([.24,.51,.88])
    im[dial]=face[dial]
    _glint(im,499,305,58,(3.,4.,7.))
    _glint(im,192,62,74,(1.5,3.8,6.))
    im[326:]*=np.interp(np.arange(326,512),[326,371,511],[1,.117,.039])[:,None,None]
    _word(im,(138,372,593,457),"VOLTERA",(4.,4.3,4.5))
    _word(im,(249,472,486,492),"P R E C I S I O N   •   0 7",(.92,1.26,1.8),"PRECISION 07")
    return im


def _tower():
    y,x=np.indices((512,512),dtype="f")
    panel=4.3-.52*((x-239)**2+(y-248)**2)/118000+.039*np.cos(x/16)
    im=panel[:,:,None]*_c([1,.989,.93])
    red=(2.7,.022,.003)
    dark=(.22,.012,.002)
    # Folded paper emblem, interrupted with an arrow of negative space.
    for tint,points in ((red,[(57,77),(156,77),(156,334),(57,334)]),
                        (red,[(183,77),(439,77),(439,178),(331,286),(180,286),(256,206),(334,206),(334,165),(183,165)]),
                        ((3.,.091,.003),[(183,184),(245,184),(183,249)]),
                        ((2.1,.006,.003),[(173,317),(354,317),(441,230),(441,334),(173,334)])):
        cv.fillPoly(im,[np.asarray(points,dtype="i")],tint)
    _word(im,(62,361,450,432),"ハコバンク",dark,"HAKOBANK","gothic",5)
    _word(im,(144,451,368,471),"H A K O   B A N K",(.018,.013,.012))
    return im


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
    for dst,draw in zip(out,(_watch,_tower,_mountain,_whisky)):
        image=draw()
        tile=cv.resize(image,(512,512),interpolation=cv.INTER_AREA)
        dst[:]=tile.transpose(2,0,1)
        del image
    np.clip(out,0,8,out=out)
    return out.reshape(12,512,512)
