"""Procedural signage. Coverage only, from unsqueezed artwork in panel space.

The geometry chooses the paint, ink and light intensity. Type is rasterized at
runtime using local fonts when available. No fonts or brand artwork are bundled.
"""
from functools import lru_cache
import os
from pathlib import Path

import cv2 as cv
import numpy as np


@lru_cache(maxsize=3)
def _font(style):
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    directory = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    bold = directory / "meiryob.ttc"
    first = {"gothic": bold, "mincho": directory / "yumindb.ttf",
             "roman": directory / "arialbd.ttf"}[style]
    for path in (first, bold, Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
                 Path("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc")):
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), 176)
            except OSError:
                continue
    return None


def _label(surface, box, word, english=None, style="gothic", ink=255):
    """Optical bounds are intentional. Each inscription has its own tracking."""
    font = _font(style)
    if font:
        mask = font.getmask(word, mode="L")
        glyphs = np.asarray(mask, np.uint8).reshape(mask.size[::-1])
    else:
        face = cv.FONT_HERSHEY_DUPLEX
        word = english or word
        (width, height), base = cv.getTextSize(word, face, 4, 9)
        glyphs = np.zeros((height + base + 16, width + 16), np.uint8)
        cv.putText(glyphs, word, (8, height+8), face, 4, 255, 9, cv.LINE_AA)
    x, y, w, h = cv.boundingRect(glyphs)
    left, top, right, bottom = box
    alpha = cv.resize(glyphs[y:y+h, x:x+w], (right-left, bottom-top),
                      interpolation=cv.INTER_AREA).astype("f") / 255
    patch = surface[top:bottom, left:right]
    patch[:] = patch*(1-alpha) + ink*alpha


def _symbol(s, index, x, y, size):
    """Six fictional marks on a 200-unit construction grid."""
    def pos(i, j):
        return x + round(i*size/200), y + round(j*size/200)

    def poly(points, value=255):
        cv.fillPoly(s, [np.array([pos(i,j) for i,j in points], "i")], value)

    def dot(i, j, r, value=255):
        cv.circle(s, pos(i, j), round(r*size/200), value, -1)

    if index == 0:
        for a in (0, 65):
            poly([(0, 172-a), (61, 70-a), (103, 70-a), (45, 172-a)])
            poly([(75, 172-a), (117, 100-a), (193, 172-a)])
    elif index == 1:
        dot(100, 100, 99)
        dot(143, 68, 69, 0)
        dot(126, 101, 26)
    elif index == 2:
        for i in range(3):
            k = i*53
            poly([(k,188), (k,60), (k+38,13), (k+38,141)])
    elif index == 3:
        dot(100, 100, 97)
        for i in (0, 68, 136):
            poly([(i-32,180), (i+68,10), (i+86,10), (i-14,180)], 0)
    elif index == 4:
        for angle in np.arange(6)*np.pi/3:
            dot(100+63*np.cos(angle), 100+63*np.sin(angle), 32)
        dot(100, 100, 22)
    else:
        poly([(0, 60), (62, 60), (100, 0), (138, 60), (200, 60),
              (150, 117), (166, 194), (100, 149), (34, 194), (50, 117)])
        dot(100, 99, 31, 0)


def _commercial(index):
    s = np.zeros((400,1000), "u1")
    if index == 0:
        # Red lacquer mark on an enamel tower sign.
        cv.rectangle(s,(0,0),(310,400),255,-1)
        mark = np.zeros((260,260),"u1")
        _symbol(mark,0,9,19,232)
        s[70:330,25:285] = 255-mark
        _label(s,(361,40,686,76),"技術でつなぐ明日", "TOMISAKI GROUP",ink=211)
        _label(s,(348,103,965,258),"東岬電工", "TOMISAKI")
        cv.line(s,(350,286),(958,286),221,4)
        _label(s,(358,310,944,352),"TOMISAKI   ELECTRIC",style="roman")
    elif index == 1:
        # A crescent light box over a pinstriped horizon.
        for y in range(255,401,11):
            cv.line(s,(0,y),(999,y),38+(y-255)//3,6)
        cv.rectangle(s,(422,269),(932,369),0,-1)
        _symbol(s,1,54,49,273)
        for x,y,r in ((224,50,7),(315,86,11),(274,154,7),(353,23,4)):
            cv.line(s,(x-r,y),(x+r,y),240,3)
            cv.line(s,(x,y-r),(x,y+r),240,3)
        _label(s,(382,92,956,244),"LUNOE",style="roman")
        _label(s,(466,293,896,345),"銀座ルノエ 本館", "GINZA MAIN STORE")
    elif index == 2:
        # A layered waterfront development ad, with the copy clear of the roofline.
        y,x=np.ogrid[:400,:1000]
        s[:]=np.clip(36-abs(y-310)*.079-abs(x-857)*.103,0,49)
        cv.circle(s,(814,212),153,91,-1)
        for left,w,top in ((574,100,211),(681,65,131),(757,81,83),
                           (851,46,166),(904,56,127),(957,46,247)):
            cv.rectangle(s,(left,top),(left+w,376),3,-1)
            cv.rectangle(s,(left,top),(left+w//4,366),53,-1)
            for t in range(top+9,359,11):
                cv.line(s,(left+w//3,t),(left+w-5,t),84 if t%5 else 27,3)
        cv.fillPoly(s,[np.array([(0,355),(329,378),(611,328),(835,351),
                                 (999,323),(999,399),(0,399)],"i")],4)
        for n in range(3):
            cv.ellipse(s,(496,469+n*17),(535,144),-6,194,320,161-n*45,4)
        _label(s,(43,49,480,92),"湾岸の街と、住まい。","WATERFRONT RESIDENCES")
        _label(s,(35,135,536,266),"汐風開発","SHIOKAZE")
        _symbol(s,2,42,282,51)
        _label(s,(100,295,378,322),"SHIOKAZE",style="roman",ink=202)
    elif index == 3:
        # A stylised record. Grooves stay visible even when the name leaves the frame.
        for r in range(180,41,-12):
            cv.circle(s,(141,191),r,130 if r%8 else 68,6)
        cv.circle(s,(141,191),116,249,-1)
        cv.circle(s,(141,191),51,10,-1)
        cv.circle(s,(141,191),15,255,-1)
        cv.fillPoly(s,[np.array([(129,210),(196,10),(250,10),(185,202)],"i")],0)
        _label(s,(328,103,967,258),"SOLMET",style="roman")
        _label(s,(341,284,678,321),"S O U N D   L A B",style="roman",ink=193)
        for i,height in enumerate((18,36,52,39,26,46,25,24,34)):
            cv.line(s,(725+i*27,301-height//2),(725+i*27,301+height//2),211,12)
    elif index == 4:
        # Gift confectionery campaign with a stylised blossom pattern.
        for x,y,r in ((8,29,100),(345,406,116),(939,-8,70),(752,382,44)):
            for angle in np.arange(5)*np.pi*.4:
                a=x+round(r*np.sin(angle))
                b=y+round(r*np.cos(angle))
                cv.circle(s,(a,b),round(r*.56),17,-1)
        _symbol(s,4,74,78,244)
        _label(s,(366,54,696,109),"銀座の和菓子","GINZA SWEETS")
        _label(s,(361,138,920,300),"花結び","HANAMUSUBI","mincho")
        _label(s,(682,322,921,351),"HANAMUSUBI",style="roman",ink=187)
    else:
        _symbol(s,5,63,42,186)
        _label(s,(278,60,937,209),"星ノ庭ホテル","HOSHINOWA")
        cv.rectangle(s,(0,263),(999,399),255,-1)
        _label(s,(80,298,650,356),"HOSHINOWA  HOTEL",style="roman",ink=0)
        _label(s,(757,295,921,352),"本館","MAIN",ink=0)
    return s


def _stack(s,top,bottom,word,roman,size=214,style="gothic",ink=255):
    text = word if _font(style) else roman
    spacing = (bottom-top)/len(text)
    size = min(size, round(spacing*.86))
    for i,letter in enumerate(text):
        y=round(top+(i+.5)*spacing)-size//2
        x=(300-size)//2
        _label(s,(x,y,x+size,y+size),letter,style=style,ink=ink)


def _vertical(index):
    s = np.zeros((1200,300), "u1")
    if index == 0:
        # Two independent tenants share the same projecting frame.
        cv.rectangle(s,(9,10),(290,764),255,-1)
        mark=np.zeros((161,161),"u1")
        _symbol(mark,index,4,7,151)
        s[32:193,70:231]=255-mark
        _stack(s,181,739,"東岬電工","TOMISAKI",ink=0)
        cv.rectangle(s,(14,799),(285,1185),245,5)
        _label(s,(48,855,256,991),"貸室","RENT")
        cv.line(s,(40,1034),(260,1034),187,3)
        _label(s,(40,1087,262,1133),"受付 3F","3F")
    elif index == 1:
        # Neon outline and a basement live house.
        cv.rectangle(s,(10,9),(289,1190),195,6)
        _symbol(s,1,52,36,198)
        _label(s,(46,264,252,301),"L U N O E",style="roman")
        _stack(s,337,986,"ルノエ","LUNOE",185)
        cv.rectangle(s,(36,1015),(264,1157),255,-1)
        _label(s,(72,1044,225,1128),"B1F",style="roman",ink=0)
    elif index == 2:
        _label(s,(37,64,261,110),"新築分譲","FOR SALE")
        cv.rectangle(s,(44,143),(256,147),255,-1)
        _stack(s,168,896,"汐風開発","SHIOKAZE",style="mincho")
        _symbol(s,2,72,907,163)
        _label(s,(42,1099,257,1138),"SHIOKAZE",style="roman")
    elif index == 3:
        cv.rectangle(s,(0,0),(299,241),255,-1)
        # Grand piano keys, with a black fascia and brass line below.
        for i in range(8):
            cv.line(s,(i*43,0),(i*43,242),0,4)
            if i in (1,2,4,5,6):
                cv.rectangle(s,(i*43-11,0),(i*43+11,149),0,-1)
        _stack(s,279,990,"楽器館","MUSIC",209)
        cv.line(s,(29,1014),(272,1014),255,5)
        _label(s,(41,1067,259,1122),"銀 座 店","GINZA")
    elif index == 4:
        _label(s,(58,57,242,106),"御菓子司","SWEETS")
        _stack(s,143,878,"花結び","HANA",189,"mincho")
        _symbol(s,4,68,907,164)
        _label(s,(42,1111,254,1143),"HANAMUSUBI",style="roman")
    else:
        _symbol(s,5,73,39,154)
        _stack(s,214,892,"星ノ庭","HOSHI",202,"mincho")
        _label(s,(28,932,272,991),"HOTEL",style="roman")
        cv.rectangle(s,(23,1048),(275,1174),255,-1)
        _label(s,(52,1070,244,1150),"空室","OPEN",ink=0)
    return s


def _direction(exit_left):
    s = np.zeros((400,840), "u1")
    # Rounded corners, shared baselines and clear route shields.
    for y in (7,392):
        cv.line(s,(23,y),(816,y),255,6)
    for x in (7,832):
        cv.line(s,(x,23),(x,376),255,6)
    for x,y,a in ((23,23,180),(816,23,270),(23,376,90),(816,376,0)):
        cv.ellipse(s,(x,y),(16,16),0,a,a+90,255,6)
    if exit_left:
        cv.rectangle(s,(36,37),(258,119),255,-1)
        if _font("gothic"):
            _label(s,(48,50,161,105),"出口",ink=0)
            _label(s,(176,62,248,93),"EXIT",style="roman",ink=0)
        else:
            _label(s,(79,47,214,106),"EXIT",style="roman",ink=0)
        _label(s,(279,48,369,109),"15",style="roman")
        _label(s,(557,46,781,115),"300m",style="roman")
        _label(s,(324,145,706,282),"銀 座","GINZA")
        _label(s,(423,303,617,358),"Ginza",style="roman")
        arrow = [(59,165),(201,165),(201,195),(115,195),(244,324),
                 (218,350),(89,221),(89,308),(59,308)]
    else:
        cv.circle(s,(158,104),64,255,6)
        _label(s,(139,67,171,141),"1",style="roman")
        _label(s,(342,43,691,161),"上 野","UENO")
        _label(s,(448,177,591,220),"Ueno",style="roman")
        _label(s,(402,234,632,313),"入 谷","IRIYA")
        _label(s,(466,326,571,365),"Iriya",style="roman")
        arrow = [(158,194),(253,289),(232,310),(175,253),(175,357),
                 (141,357),(141,253),(84,310),(63,289)]
    cv.fillPoly(s,[np.asarray(arrow,"i")],255)
    return s


def _lane(exit_left):
    """High-aspect pavement stencil. The arrow points along the lane."""
    s=np.zeros((1536,320),'u1')
    if exit_left:
        arrow=[(23,19),(213,19),(213,82),(116,82),(188,233),
               (188,508),(133,508),(133,256),(80,136),(80,242),(23,242)]
    else:
        arrow=[(160,18),(284,213),(239,238),(186,152),
               (186,507),(134,507),(134,152),(81,238),(36,213)]
    cv.fillPoly(s,[np.asarray(arrow,"i")],255)
    if _font('gothic'):
        for i,kanji in enumerate("銀座" if exit_left else "上野"):
            y=574+i*477
            _label(s,(30,y,290,y+430),kanji)
    else:
        _label(s,(22,609,298,1408),"EXIT" if exit_left else "UENO",style="roman")
    return s


def atlas():
    """Fourteen sign designs plus two pavement stencils."""
    output = np.empty((16,512,512),"f")
    for k, layer in enumerate(output):
        if k < 6:
            design = _commercial(k)
        elif k < 12:
            design = _vertical(k-6)
        elif k < 14:
            design = _direction(k==12)
        else:
            design = _lane(k==14)
        layer[:] = cv.resize(design,(512,512),interpolation=cv.INTER_AREA)
    output *= 1/255
    return output
