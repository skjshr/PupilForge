"""An original procedural city. No plates, fonts or downloads required."""
import math
from pathlib import Path

import cv2 as cv
import numpy as np


def lens(n, height):
    t = (n - 1) / 24
    yaw = .013 * math.sin(t * 3.8)
    pitch = -.026 + .005 * math.sin(t * 9) + .001 * math.cos(t * 39)
    eye = [.33 + .018 * math.sin(4*t), .005, 1.26 + .002 * math.sin(34*t)]
    right = [math.cos(yaw), -math.sin(yaw), 0]
    look = [math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)]
    up = np.cross(right, look)
    return np.array([height*9//16, height, t-.12, *eye, *right, *up, *look, height*.61,
                     12, .00094], dtype='f')


def plate(path):
    """Explicit local still, decoded once. No paths from tool arguments."""
    src = Path(path).resolve(strict=True)
    if not src.is_file():
        raise ValueError("Use a local file")
    if src.suffix.lower()=='.mp4':
        with src.open('rb') as stream:
            if stream.read(8)[4:]!=b'ftyp' or src.stat().st_size>128_000_000:
                raise ValueError("Use an MP4 under 128 MB")
        cap=cv.VideoCapture(str(src),cv.CAP_FFMPEG)
        try:
            if not 0<cap.get(cv.CAP_PROP_FRAME_WIDTH)*cap.get(cv.CAP_PROP_FRAME_HEIGHT)<=8_400_000:
                raise ValueError("Cannot open video or video too large")
            images=[]
            for _ in range(24):
                ok,bgr=cap.read()
                if not ok:
                    raise ValueError("Need at least 24 frames")
                images.append(fit_rgb(bgr[:,:,::-1],1080))
            return np.stack(images)
        finally:
            cap.release()
    if src.suffix.lower() not in ('.png', '.jpg', '.jpeg') or src.stat().st_size > 32_000_000:
        raise ValueError('Use a JPEG or PNG of at most 32 MB')
    image = cv.imdecode(np.fromfile(src, np.uint8), cv.IMREAD_COLOR)
    if image is None or image.shape[0]*image.shape[1] > 24_000_000:
        raise ValueError('Invalid or oversized plate')
    return np.ascontiguousarray(image[:, :, ::-1])


def fit_rgb(source,h):
    sh,sw=source.shape[:2]
    w=h*9//16
    cw,ch=min(sw,round(sh*9/16)),min(sh,round(sw*16/9))
    x,y=(sw-cw)//2,(sh-ch)//2
    return cv.resize(source[y:y+ch,x:x+cw],(w,h),
                     interpolation=cv.INTER_AREA if ch>h else cv.INTER_CUBIC)


def sweep(rgb,z,cam):
    """Project rubber and linkage in the same plane and phase as the clearing front."""
    h,w=z.shape
    opacity=np.zeros_like(z)
    for dt in np.linspace(-.0084,.0084,9):
        t=(cam[2]+dt)%1.43
        phase=t/.63 if t<.63 else max(0,(1.29-t)/.66)
        angle=.056+.755*(1-math.cos(math.pi*phase))
        layer=np.zeros_like(z)
        for pivot in (.662,-.08):
            def point(radius,offset=0):
                u=pivot-radius*math.cos(angle+offset)
                v=.007+radius*math.sin(angle+offset)
                delta=np.array([u,1.12-.531*v,.729+.847*v])-cam[3:6]
                k=cam[15]/(delta@cam[12:15])
                return round(w*.5+k*(delta@cam[6:9])),round(h*.5-k*(delta@cam[9:12]))
            cv.line(layer,point(.135),point(.816),1.,max(2,round(.011*h)))
            cv.line(layer,point(.04),point(.47,-.042),.95,max(2,round(.009*h)))
            cv.line(layer,point(.47,-.042),point(.48),1.,max(2,round(.013*h)))
        opacity+=layer/9
    mask=cv.GaussianBlur(opacity,(0,0),h*.0027)
    mask[z<1]=0
    rgb+=(np.array([.002,.0026,.0034],'f')-rgb)*mask[:,:,None]


def environment(frame, h, source=None):
    """Return scene-linear RGB and camera distances in metres."""
    cam = lens(frame,h)
    w = int(cam[0])
    t = (frame-1)/24
    f = cam[15]
    cx, cy = w*.5 - cam[12]*f, h*.5 + cam[14]*f
    y,x = np.ogrid[:h,:w]
    x,y = x.astype('f'),y.astype('f')
    road = y > cy
    dy = np.maximum(y-cy, .1)
    dist = np.minimum(250.,cam[5]*f/dy)
    lateral = (x-cx)*dist/f
    z = np.where(road,dist*np.sqrt(1+((x-cx)/f)**2+((y-cy)/f)**2),120.).astype('f')
    if source is not None:
        im=fit_rgb(source[frame-1] if source.ndim==4 else source,h)
        # Approximate the inverse display shoulder for already graded camera footage.
        d=(im.astype('f')/255)**2
        radiance=.34*d/np.maximum(1-d,.082)
        # Conservative depth proxy. Keep the bottom of the dashboard in front of glass.
        z[:]=np.where(y>h*.741,.40,46.)
        return radiance,z

    rng = np.random.default_rng(30280)
    rgb = np.empty((h,w,3),'f')
    sky = np.clip(y/cy,0,1)**2
    rgb[:] = np.array([.008,.015,.031]) + sky[:,:,None]*np.array([.056,.069,.081])
    # Project office floors from fixed world positions as the vehicle advances.
    palette = [(1.7,1.,.51),(.42,.78,1.1),(.9,1.,.99),(.12,.88,.85)]
    def rect(x0,y0,x1,y1,c):
        if x0<w and x1>=0 and y0<h and y1>=0:
            cv.rectangle(rgb,(round(x0),round(y0)),(round(x1),round(y1)),c,-1)
    for side in (-1,1):
        for j in reversed(range(18)):
            distance = 46 + j*13 - t*25
            scale = f/distance
            center = cx + side * rng.uniform(10,23) * scale
            width = scale*rng.uniform(7,16)
            stories = int(rng.integers(6,28))
            top = cy - stories * 3.1 * scale
            left = center-width/2
            base = float(rng.uniform(.0014,.008))
            rect(left,top,left+width,cy,(base,base*1.4,base*2))
            col = palette[int(rng.integers(0,3))]
            for floor in range(stories):
                yc = top + (.4+floor)*3.1*scale
                bright = rng.uniform(.025,.48) if rng.random()<.72 else .008
                for i in range(9):
                    strength = bright * rng.uniform(.55,1.5)
                    if rng.random()>.29:
                        x0 = left+(i+.17)*width/9
                        sill=yc+scale*(1.15+.28*math.sin(i*7+floor*2))
                        rect(x0,yc,x0+width*.073,sill,
                             tuple(strength*c for c in col))
                        if width>66:
                            jamb=x0+width*(.032+.016*math.cos(floor*4+i))
                            rect(jamb,yc,jamb+.035*scale,sill,(.008,.011,.016))
                            rect(x0,yc,x0+width*.073,yc+.11*scale,
                                 tuple(strength*c*2.8 for c in col))
                            if (i+floor)%3:
                                rect(x0,sill-.33*scale,jamb,sill,tuple(.18*strength*c for c in col))
            if j%3==0:
                rect(center,top-3*scale,center+1,top,(.003,.004,.006))
                cv.circle(rgb,(round(center),round(top-3*scale)),max(1,h//1200),(4.,.015,.002),-1)
            if j in (1,3,6,9):
                sx = center-side*width*.33
                sy = cy-(10+2*j)*scale
                light = (.035,1.65,1.9) if side<0 else (2.4,.12,.027)
                rect(sx-scale,sy,sx+scale,sy+7*scale,light)
                for row in range(6):
                    rect(sx-.58*scale,sy+(.4+row)*scale,sx+.53*scale,sy+(.75+row)*scale,(.06,.046,.053))

    # Perspective-mapped surface, with anisotropic break-up fixed in road space.
    horizon=int(cy)+1
    wet=rgb[horizon:]
    d=dist[horizon:]
    u=lateral[horizon:]
    v=d+t*25
    gravel=np.random.default_rng(838).normal(0,1,(512,512)).astype('f')
    def field(a,b):
        return cv.remap(gravel,(u*a).astype('f'),np.broadcast_to(v*b,u.shape).copy(),
                        cv.INTER_LINEAR,borderMode=cv.BORDER_WRAP)
    slope=field(4.8,1.3)*.53+field(29,9)*.39+field(125,27)*.27
    sy=np.clip(2*cy-y[horizon:]+slope*h*.037,0,horizon-1)
    sx=x+slope*h*.006
    reflected=cv.remap(rgb,sx.astype('f'),sy.astype('f'),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
    wet[:]=np.array([.008,.012,.019])+reflected*np.clip(.24+.12*slope,.03,.68)[:,:,None]
    wet+=np.exp(-u[:,:,None]**2/4)*np.array([.021,.027,.031],dtype='f')
    for lane in (-5.1,-1.7,1.7,5.1):
        stripe=(np.abs(u-lane)<.065)&((np.mod(v,9)<3.8) if abs(lane)<2 else True)
        wet[stripe]+=[.27,.25,.18]
    for sign in (-1,1):
        pts=[(cx+sign*5.6*f/k,cy+hgt*f/k) for k,hgt in ((200,.48),(4,.48),(4,1.26),(200,1.26))]
        cv.fillConvexPoly(rgb,np.rint(pts).astype('i'),(.017,.022,.028))
        cv.line(rgb,tuple(np.rint(pts[0]).astype(int)),tuple(np.rint(pts[1]).astype(int)),
                (.14,.15,.17),max(1,h//560))

    def highlight(xx,yy,r,c):
        cv.circle(rgb,(round(xx),round(yy)),max(1,round(r)),c,-1)
    for i in reversed(range(11)):
        depth=35+i*20-25*t
        for sign in (-1,1):
            pole=cx+sign*5.45*f/depth
            lamp=cx+sign*3.94*f/depth
            top=cy-5.3*f/depth
            amber=(18.,9.,3.8) if sign>0 else (4.8,10.,15.)
            thick=max(1,round(.105*f/depth))
            cv.line(rgb,(round(pole),round(cy+.48*f/depth)),(round(pole),round(top)),
                    (.009,.013,.016),thick)
            cv.line(rgb,(round(pole),round(top)),(round(lamp),round(top)),(.01,.012,.015),thick)
            rect(lamp-.31*f/depth,top,lamp+.31*f/depth,top+.105*f/depth,amber)
            highlight(pole,cy+.40*f/depth,.056*f/depth,(1.,.28,.05))
            if i<4:
                streak=np.exp(-((u-sign*3.94*d/depth+slope*.07)/(.09+.014*d))**2)
                wet+=streak[:,:,None]*np.exp(-np.abs(d-depth*.28)*.18)[:,:,None]*np.array(amber,dtype='f')*.034

    # Rear three-quarter silhouettes and light paths from the same emitter positions.
    for idx,(off,depth) in enumerate([(0,78),(-3.4,48),(3.4,33),(-3.4,17),(0,10.7)]):
        depth-=t*(1.3+idx*.29)
        scale=f/depth
        px=cx+off*scale
        floor=cy+1.26*scale
        if px+scale<0 or px-scale>w:
            continue
        def poly(points,c):
            pts=np.array([(px+a*scale,floor-b*scale) for a,b in points])
            cv.fillConvexPoly(rgb,np.rint(pts).astype('i'),c)
        for a in [-.72,.72]:
            rect(px+(a-.12)*scale,floor-.45*scale,px+(a+.12)*scale,floor,(.001,.001,.002))
            streak=np.exp(-((u-(off+a)*d/depth+.054*slope)/(.09+.022*d))**2)
            wet+=streak[:,:,None]*np.exp(-np.abs(d-depth*.61)*.71)[:,:,None]*np.array([1.2,.018,.005],'f')
        cv.ellipse(rgb,(round(px),round(floor)),(round(1.06*scale),max(1,round(.115*scale))),
                   0,0,360,(.0008,.001,.002),-1)
        poly([(-.93,.13),(-.96,.84),(-.68,1.38),(.62,1.38),(.96,.84),(.92,.13)],(.003,.006,.011))
        poly([(-.77,.89),(-.58,1.31),(.56,1.31),(.74,.89)],(.027,.042,.063))
        poly([(-.67,1.16),(-.58,1.31),(.56,1.31),(.74,.89)],(.012,.019,.029))
        rect(px-.25*scale,floor-1.28*scale,px+.25*scale,floor-1.25*scale,(.45,.011,.005))
        poly([(-.87,.4),(.88,.4),(.78,.26),(-.78,.26)],(.019,.026,.035))
        rect(px-.22*scale,floor-.57*scale,px+.22*scale,floor-.44*scale,(.42,.38,.28))
        if scale>25:
            for digit in (-.14,-.05,.06,.15):
                rect(px+digit*scale,floor-.53*scale,px+(digit+.035)*scale,floor-.47*scale,(.036,.03,.02))
        for a in [-.72,.72]:
            rect(px+(a-.17)*scale,floor-.80*scale,px+(a+.17)*scale,floor-.71*scale,(12.,.09,.015))
        rect(px-.51*scale,floor-.78*scale,px+.51*scale,floor-.75*scale,(2.6,.015,.004))
    # Cowl and instrument hood stay in the car coordinate system.
    cockpit=y>h*(.765-.05*((x-cx)/w)**2)+cy-h*.485
    falloff=np.exp(-((y-.78*h)/(.063*h))**2)
    rgb[cockpit]=((.28+.72*falloff[:,:,None])*np.array([.002,.004,.006])+
                  falloff[:,:,None]*np.mean(rgb[int(.70*h):int(.75*h)],axis=0)*.08)[cockpit]
    z[cockpit]=.44
    cv.ellipse(rgb,(round(cx),round(h*.965)),(round(w*.52),round(h*.17)),0,180,360,
               (.007,.009,.013),round(h*.020))
    cv.ellipse(rgb,(round(cx),round(h*.966)),(round(w*.52),round(h*.18)),0,210,330,
               (.022,.026,.034),max(1,h//480))
    for side in [-1,1]:
        dial=(round(cx+side*w*.146),round(h*.945))
        r=round(w*.127)
        cv.circle(rgb,dial,r,(.035,.065,.078),max(1,h//600))
        for i in range(37):
            angle=math.radians(145+i*7)
            tip=(round(dial[0]+.9*r*math.cos(angle)),round(dial[1]+.9*r*math.sin(angle)))
            cv.line(rgb,tip,(round(.85*tip[0]+.15*dial[0]),round(.85*tip[1]+.15*dial[1])),
                    (.28,.39,.48) if i%3==0 else (.06,.11,.14),1)
            if i%6==0:
                label=str((i//6)*(1 if side<0 else 30))
                origin=(round(dial[0]+.64*r*math.cos(angle)-len(label)*.041*r),
                        round(dial[1]+.64*r*math.sin(angle)+r*.045))
                cv.putText(rgb,label,origin,cv.FONT_HERSHEY_SIMPLEX,r/176.,(.21,.26,.3),max(1,h//900))
        cv.line(rgb,dial,(dial[0]+round(side*r*.35),dial[1]-round(.76*r)),(1.4,.061,.014),max(1,h//400))
        cv.circle(rgb,dial,round(.11*r),(.017,.019,.022),-1)
    return cv.GaussianBlur(rgb,(3,3),.58),z
