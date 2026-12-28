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
        _symbol(s, 0, 46, 92, 240)
        _label(s, (318, 71, 948, 239), "東岬電工", "TOMISAKI")
        _label(s, (330, 274, 933, 316), "TOMISAKI   ELECTRIC", style="roman")
    elif index == 1:
        _symbol(s, 1, 75, 60, 280)
        _label(s, (419, 69, 904, 234), "LUNOE", style="roman")
        _label(s, (528, 279, 800, 333), "ルノエ", "ROOFTOP")
    elif index == 2:
        _label(s, (49, 50, 462, 93), "まちの、その先へ。", "URBAN PARTNERS")
        _label(s, (38, 139, 760, 319), "汐風開発", "SHIOKAZE", "mincho")
        _symbol(s, 2, 795, 122, 195)
    elif index == 3:
        _symbol(s, 3, 57, 63, 269)
        _label(s, (349, 109, 955, 284), "SOLMET", style="roman")
    elif index == 4:
        _label(s, (117, 43, 875, 90), "く ら し に 、 彩 り を 。", "EVERYDAY COLOUR")
        _symbol(s, 4, 61, 130, 211)
        _label(s, (326, 140, 934, 327), "花結び", "HANAMUSUBI", "mincho")
    else:
        cv.rectangle(s,(12,12),(987,387),255,8)
        _symbol(s, 5, 65, 102, 211)
        _label(s, (322, 91, 926, 219), "星ノ庭ホテル", "HOSHINOWA")
        _label(s, (331, 264, 911, 311), "HOSHINOWA   HOTEL", style="roman")
    return s


def _vertical(index):
    word, roman = (("東岬電工", "TOMISAKI"), ("ルノエ", "LUNOE"),
                   ("汐風開発", "SHIOKAZE"), ("楽器館", "SOLMET"),
                   ("花結び", "HANA"), ("星ノ庭", "HOTEL"))[index]
    s = np.zeros((1200,300), "u1")
    if index in (1, 3):
        cv.rectangle(s, (14, 12), (285, 1187), 255, 9)
    elif index == 4:
        _symbol(s, index, 61, 957, 178)
    else:
        _symbol(s, index, 61, 44, 178)
    style = "mincho" if index in (2,4,5) else "gothic"
    text = word if _font(style) else roman
    top, bottom = {1:(83,943), 3:(105,1100), 4:(64,875)}.get(index,(254,1044))
    spacing = (bottom-top)/len(text)
    size = min(212, round(spacing*.84))
    for i, letter in enumerate(text):
        y = round(top+(i+.5)*spacing) - size//2
        x = (300-size)//2
        _label(s,(x,y,x+size,y+size),letter,style=style)
    if index == 1:
        _symbol(s, index, 70, 971, 160)
    elif index == 2:
        _label(s,(37,1097,263,1148),roman,style="roman")
    elif index in (0,5):
        cv.rectangle(s, (17,1074), (282,1181), 255, -1)
        _label(s,(33,1104,267,1151),roman,style="roman",ink=0)
    return s


def _direction(exit_left):
    s = np.zeros((400,840), "u1")
    cv.rectangle(s,(8,8),(831,391),255,6)
    if exit_left:
        cv.rectangle(s,(34,34),(300,111),255,-1)
        if _font("gothic"):
            _label(s,(50,46,160,98),"出口",ink=0)
            _label(s,(177,54,285,91),"EXIT",style="roman",ink=0)
        else:
            _label(s,(89,47,243,98),"EXIT",style="roman",ink=0)
        _label(s,(336,45,454,100),"15",style="roman")
        _label(s,(568,46,799,97),"300m",style="roman")
        _label(s,(306,139,702,273),"銀 座","GINZA")
        _label(s,(393,303,619,358),"Ginza",style="roman")
        arrow = [(50,153),(202,153),(202,189),(117,189),(252,324),
                 (221,355),(86,220),(86,305),(50,305)]
    else:
        cv.circle(s,(155,102),67,255,7)
        _label(s,(126,62,183,142),"1",style="roman")
        _label(s,(311,45,717,218),"上 野","UENO")
        _label(s,(394,246,628,310),"Ueno",style="roman")
        _label(s,(372,335,661,368),"本 線  THROUGH","THROUGH")
        arrow = [(155,188),(253,286),(226,313),(177,264),(177,364),
                 (133,364),(133,264),(84,313),(57,286)]
    cv.fillPoly(s,[np.asarray(arrow,"i")],255)
    return s


def atlas():
    """Return 14 contiguous float coverage maps, in material order 20..33."""
    output = np.empty((14,512,512),"f")
    for k, layer in enumerate(output):
        if k < 6:
            design = _commercial(k)
        elif k < 12:
            design = _vertical(k-6)
        else:
            design = _direction(k==12)
        layer[:] = cv.resize(design,(512,512),interpolation=cv.INTER_AREA)
    output *= 1/255
    return output
