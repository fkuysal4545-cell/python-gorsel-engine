#!/usr/bin/env python3
"""
two_of_us_ascii.py  -  four tiny date scenes of an invented couple, drawn with text
====================================================================================
Mia and Leo are drawn procedurally (rotating heads, blinking, talking mouths, blushing, waving arms,
steam, rain, flour, hearts) into an RGB picture, which is converted into a grid of 144 x 78
coloured characters. Speech bubbles are typed out letter by letter.

  0 -  5   cafe     a rainy window, "you're late!", a slice of cake, forgiven
  5 - 10   roof     sunset on a rooftop, a blanket for two, "stay a bit longer?"
 10 - 15   kitchen  night baking, a boop of flour
 15 - 20   couch    movie night, she falls asleep on his shoulder, "i love you"
  (the last scene cuts back to the first one, so the video loops)

usage
  python two_of_us_ascii.py out.mp4        # 720x1280, 60 fps, no sound
  python two_of_us_ascii.py out.mp4 --range 0 400
  python two_of_us_ascii.py --still 1 3 6 8 12 14 17 19
needs: python3, numpy, opencv-python, pillow, ffmpeg
"""
import numpy as np, cv2, math, sys, os, re, subprocess, argparse
from PIL import Image, ImageDraw, ImageFont

FPS, DUR = 60, 20.0
CW, CH, C, R = 5, 9, 144, 78
W, H = C * CW, R * CH                  # art area 720 x 702
FW, FH = 720, 1280
SS = 2                                 # ray samples per cell side
rs = np.random.RandomState(12)
HERE = os.path.abspath(__file__)


def find_font(*c):
    for p in c:
        if os.path.exists(p):
            return p
    raise SystemExit('font not found: ' + c[0])


F_MONO = find_font('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', '/usr/share/fonts/dejavu/DejaVuSansMono.ttf')
F_MONOB = find_font('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSansMono-Bold.ttf')


def sst(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def sst5(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


# =============================================================== glyphs / palette (same look as the heart video)
fnt_m = ImageFont.truetype(F_MONO, 8)


def glyph(ch):
    im = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(im).text((CW / 2, CH - 1.5), ch, font=fnt_m, fill=255, anchor='ms')
    return np.asarray(im, np.float32) / 255


_chars = list(".,:;'`-~+=/|ox?*X#%&8@$HBMW")
_gl = [glyph(c) for c in _chars]
_order = np.argsort([g.mean() for g in _gl])
atlas = np.stack([np.zeros((CH, CW), np.float32)] + [_gl[i] for i in _order])
NG = len(atlas)
CHIDX = {_chars[i]: 1 + k for k, i in enumerate(_order)}
SPARK = np.array([CHIDX[c] for c in ".,'+*"])

PL = np.array([0, 0.18, 0.42, 0.70, 0.95, 1.25], np.float32)
PR = np.array([0.12, 0.40, 0.84, 1.0, 1.0, 1.0], np.float32)
PG = np.array([0.00, 0.02, 0.09, 0.34, 0.70, 0.90], np.float32)
PB = np.array([0.04, 0.11, 0.27, 0.50, 0.70, 0.84], np.float32)


def pal(l):
    l = np.clip(l, 0, 1.25)
    return np.stack([np.interp(l, PL, PR), np.interp(l, PL, PG), np.interp(l, PL, PB)], -1).astype(np.float32)


rnd = rs.rand(R, C).astype(np.float32)
rnd2 = rs.rand(R, C).astype(np.float32)
phc = (rs.rand(R, C) * 6.28).astype(np.float32)


def glyph_layer(idx, rgb):
    a = atlas[idx].transpose(0, 2, 1, 3).reshape(H, W)
    return a[..., None] * np.repeat(np.repeat(rgb, CH, 0), CW, 1)


def idx_density(l, t, flick=0.07):
    step = np.floor(t * 7.0)
    jit = np.where(rnd2 < flick, np.sin(phc * 40 + step * 1.7) * 0.5 + 0.5, rnd)
    ii = np.clip(np.round(l * (NG - 1) + 1.2 * (jit - 0.5)), 0, NG - 1).astype(int)
    ii[l < 0.04] = 0
    return ii


def idx_random(t, rate=14):
    step = int(t * rate)
    return 1 + ((np.arange(R)[:, None] * 73 + np.arange(C)[None, :] * 151 + step * 997 + (rnd * 1000).astype(int)) % (NG - 1))


# =============================================================== small helpers
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def C_(r, g, b):
    return (int(r * 255), int(g * 255), int(b * 255))


def mixc(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def vgrad(img, y0, y1, c0, c1, x0=0, x1=W):
    ys = np.linspace(0, 1, max(y1 - y0, 1), dtype=np.float32)[:, None, None]
    col = np.array(c0, np.float32) * (1 - ys) + np.array(c1, np.float32) * ys
    img[y0:y1, x0:x1] = np.clip(col * 255, 0, 255).astype(np.uint8)


def aell(img, center, axes, angle, color, alpha):
    cx, cy = int(center[0]), int(center[1])
    ax, ay = int(axes[0]) + 2, int(axes[1]) + 2
    r = max(ax, ay) + 2
    x0, y0, x1, y1 = max(cx - r, 0), max(cy - r, 0), min(cx + r, W), min(cy + r, H)
    if x1 <= x0 or y1 <= y0:
        return
    roi = img[y0:y1, x0:x1]
    ov = roi.copy()
    cv2.ellipse(ov, (cx - x0, cy - y0), (max(ax - 2, 1), max(ay - 2, 1)), angle, 0, 360, color, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, roi, 1 - alpha, 0, roi)


def glow_dot(img, x, y, r, color, amt):
    r = int(r)
    if r < 1:
        return
    size = r * 6
    x0, y0 = int(x) - size, int(y) - size
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + 2 * size, W), min(y0 + 2 * size, H)
    if X1 <= X0 or Y1 <= Y0:
        return
    g = np.exp(-(((XX[Y0:Y1, X0:X1] - x) ** 2 + (YY[Y0:Y1, X0:X1] - y) ** 2) / (2 * (r * 1.6) ** 2)))[..., None]
    roi = img[Y0:Y1, X0:X1].astype(np.float32)
    roi += g * np.array(color, np.float32) * 255 * amt
    img[Y0:Y1, X0:X1] = np.clip(roi, 0, 255).astype(np.uint8)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def bumpf(t, c, w):
    return math.exp(-((t - c) / w) ** 2)


OUT = C_(0.20, 0.07, 0.18)
SKIN = {'mia': C_(1.0, 0.82, 0.74), 'leo': C_(0.97, 0.77, 0.62)}
HAIR = {'mia': C_(0.34, 0.12, 0.30), 'leo': C_(0.17, 0.11, 0.20)}
TOP = {'mia': C_(1.0, 0.52, 0.70), 'leo': C_(0.64, 0.56, 0.96)}
TOP2 = {'mia': C_(1.0, 0.75, 0.85), 'leo': C_(0.86, 0.82, 1.0)}
RAD = 80


class Rig:
    def __init__(self, cx, cy, tilt):
        self.cx, self.cy, self.tilt = cx, cy, tilt
        self.c, self.s = math.cos(tilt), math.sin(tilt)

    def T(self, x, y):
        return (self.cx + self.c * x - self.s * y, self.cy + self.s * x + self.c * y)

    def Ti(self, x, y):
        a, b = self.T(x, y)
        return (int(round(a)), int(round(b)))

    @property
    def deg(self):
        return math.degrees(self.tilt)


def poly_t(img, rig, pts, color, outline=True, thick=3):
    a = np.array([rig.Ti(x * RAD, y * RAD) for x, y in pts], np.int32)
    cv2.fillPoly(img, [a], color, cv2.LINE_AA)
    if outline:
        cv2.polylines(img, [a], True, OUT, thick, cv2.LINE_AA)


def ell_t(img, rig, x, y, rx, ry, color, outline=True, thick=3):
    c = rig.Ti(x * RAD, y * RAD)
    ax = (max(int(rx * RAD), 1), max(int(ry * RAD), 1))
    cv2.ellipse(img, c, ax, rig.deg, 0, 360, color, -1, cv2.LINE_AA)
    if outline:
        cv2.ellipse(img, c, ax, rig.deg, 0, 360, OUT, thick, cv2.LINE_AA)


def arm(img, shoulder, hand, sleeve, skin, bend=1.0):
    sx, sy = shoulder
    hx, hy = hand
    mx, my = (sx + hx) / 2, (sy + hy) / 2
    dx, dy = hx - sx, hy - sy
    L = math.hypot(dx, dy) + 1e-3
    ex, ey = mx - dy / L * 0.20 * L * bend * np.sign(sx - 360 if sx != 360 else 1), my + abs(dx) / L * 0.12 * L + 14
    pts = [(int(sx), int(sy)), (int(ex), int(ey)), (int(hx), int(hy))]
    for (a, b) in ((0, 1), (1, 2)):
        cv2.line(img, pts[a], pts[b], OUT, 40, cv2.LINE_AA)
    for (a, b) in ((0, 1), (1, 2)):
        cv2.line(img, pts[a], pts[b], sleeve, 34, cv2.LINE_AA)
    cv2.circle(img, pts[2], 21, OUT, -1, cv2.LINE_AA)
    cv2.circle(img, pts[2], 18, skin, -1, cv2.LINE_AA)


def draw_body(img, who, cx, cy, lean):
    bx = cx - lean * 0.6
    top, top2 = TOP[who], TOP2[who]
    y0 = int(cy + RAD * 0.88)
    pts = np.array([(bx - 64, y0), (bx + 64, y0), (bx + 98, y0 + 190), (bx - 98, y0 + 190)], np.int32)
    cv2.fillPoly(img, [pts], top, cv2.LINE_AA)
    cv2.circle(img, (int(bx - 64), y0 + 18), 24, top, -1, cv2.LINE_AA)
    cv2.circle(img, (int(bx + 64), y0 + 18), 24, top, -1, cv2.LINE_AA)
    cv2.polylines(img, [pts], True, OUT, 3, cv2.LINE_AA)
    cv2.ellipse(img, (int(bx), y0 - 2), (36, 20), 0, 0, 180, top2, -1, cv2.LINE_AA)
    cv2.ellipse(img, (int(bx), y0 - 2), (36, 20), 0, 0, 180, OUT, 3, cv2.LINE_AA)
    if who == 'mia':
        for k in (-1, 1):
            cv2.circle(img, (int(bx + k * 26), y0 + 72), 9, top2, -1, cv2.LINE_AA)
        cv2.circle(img, (int(bx), y0 + 96), 9, top2, -1, cv2.LINE_AA)
    else:
        cv2.line(img, (int(bx - 20), y0 + 10), (int(bx - 24), y0 + 60), top2, 4, cv2.LINE_AA)
        cv2.line(img, (int(bx + 20), y0 + 10), (int(bx + 24), y0 + 60), top2, 4, cv2.LINE_AA)
        cv2.rectangle(img, (int(bx - 36), y0 + 110), (int(bx + 36), y0 + 150), top2, -1)
        cv2.rectangle(img, (int(bx - 36), y0 + 110), (int(bx + 36), y0 + 150), OUT, 3)


def draw_face(img, who, rig, p):
    R_ = RAD
    skin, hair = SKIN[who], HAIR[who]
    if who == 'mia':
        ell_t(img, rig, 0, 0.08, 1.12, 1.08, hair)
        for k in (-1, 1):
            ell_t(img, rig, k * 0.98, 0.70, 0.27, 0.80, hair)
        cv2.circle(img, rig.Ti(-0.60 * R_, -1.06 * R_), int(0.36 * R_), hair, -1, cv2.LINE_AA)
        cv2.circle(img, rig.Ti(-0.60 * R_, -1.06 * R_), int(0.36 * R_), OUT, 3, cv2.LINE_AA)
    ell_t(img, rig, 0, 0.10, 0.94, 0.90, skin)
    if who == 'mia':
        poly_t(img, rig, [(-0.96, -0.10), (-0.72, -0.84), (0, -1.04), (0.72, -0.84), (0.96, -0.10), (0.56, -0.46), (0.26, -0.14), (0, -0.44), (-0.26, -0.14), (-0.56, -0.46)], hair)
        poly_t(img, rig, [(-0.40, -0.86), (-0.62, -1.08), (-0.62, -0.66)], C_(1.0, 0.45, 0.66))
        poly_t(img, rig, [(-0.40, -0.86), (-0.20, -1.10), (-0.16, -0.70)], C_(1.0, 0.45, 0.66))
    else:
        top_arc = [(math.cos(math.radians(a)) * 1.06, math.sin(math.radians(a)) * 1.04 - 0.02) for a in range(0, -181, -15)]
        fringe = [(0.98, 0.00), (0.82, -0.40), (0.58, -0.20), (0.30, -0.48), (0.0, -0.26), (-0.30, -0.46), (-0.56, -0.22), (-0.82, -0.38), (-0.98, 0.0)]
        poly_t(img, rig, fringe + [(x, y) for x, y in top_arc], hair)
        poly_t(img, rig, [(-0.10, -1.02), (0.06, -1.36), (0.24, -1.00)], hair)
        poly_t(img, rig, [(0.30, -1.0), (0.52, -1.28), (0.62, -0.92)], hair)
    # ---- eyes
    ex = 0.38
    ey = 0.12
    lk = p.get('look', (0, 0))
    mode = p.get('eye', 0)
    blink = p.get('blink', 0.0)
    for k in (-1, 1):
        cxe, cye = ex * k, ey
        if mode == 1 or (mode == 0 and blink > 0.85 and False):
            pts = [rig.Ti((cxe + 0.14 * math.cos(a)) * R_, (cye + 0.02 - 0.15 * math.sin(a)) * R_) for a in np.linspace(0.15, math.pi - 0.15, 9)]
            cv2.polylines(img, [np.array(pts, np.int32)], False, OUT, 5, cv2.LINE_AA)
        elif mode == 2 or blink > 0.8:
            a_ = rig.Ti((cxe - 0.14) * R_, cye * R_)
            b_ = rig.Ti((cxe + 0.14) * R_, (cye + 0.02) * R_)
            cv2.line(img, a_, b_, OUT, 5, cv2.LINE_AA)
        elif mode == 3:
            a1, b1 = rig.Ti((cxe - 0.12 * k) * R_, (cye - 0.10) * R_), rig.Ti((cxe + 0.10 * k) * R_, cye * R_)
            a2 = rig.Ti((cxe - 0.12 * k) * R_, (cye + 0.10) * R_)
            cv2.line(img, a1, b1, OUT, 5, cv2.LINE_AA)
            cv2.line(img, a2, b1, OUT, 5, cv2.LINE_AA)
        else:
            c = rig.T((cxe + lk[0] * 0.05) * R_, (cye + lk[1] * 0.05) * R_)
            cv2.ellipse(img, (int(c[0]), int(c[1])), (int(0.125 * R_), int(0.175 * R_)), rig.deg, 0, 360, C_(0.14, 0.06, 0.16), -1, cv2.LINE_AA)
            h1 = rig.T((cxe + lk[0] * 0.05 - 0.04) * R_, (cye + lk[1] * 0.05 - 0.07) * R_)
            cv2.circle(img, (int(h1[0]), int(h1[1])), max(2, int(0.05 * R_)), (255, 255, 255), -1, cv2.LINE_AA)
            h2 = rig.T((cxe + lk[0] * 0.05 + 0.05) * R_, (cye + lk[1] * 0.05 + 0.06) * R_)
            cv2.circle(img, (int(h2[0]), int(h2[1])), max(1, int(0.025 * R_)), (255, 255, 255), -1, cv2.LINE_AA)
        # brows
        bl = p.get('brow', 0.0)
        pts = [rig.Ti((cxe + dx * 0.15 * k) * R_, (cye - 0.30 - 0.06 * math.sin(math.pi * (dx + 1) / 2) - bl * 0.07 * dx * k * -1) * R_) for dx in (-1, 0, 1)]
        if who == 'mia' or True:
            cv2.polylines(img, [np.array(pts, np.int32)], False, HAIR[who], 4, cv2.LINE_AA)
    if who == 'leo':
        for k in (-1, 1):
            c = rig.Ti(ex * k * R_, ey * R_)
            cv2.circle(img, c, int(0.285 * R_), OUT, 5, cv2.LINE_AA)
            cv2.line(img, rig.Ti((ex * k - 0.10) * R_, (ey - 0.18) * R_), rig.Ti((ex * k + 0.02) * R_, (ey - 0.26) * R_), (255, 255, 255), 2, cv2.LINE_AA)
        cv2.line(img, rig.Ti(-0.10 * R_, ey * R_), rig.Ti(0.10 * R_, ey * R_), OUT, 4, cv2.LINE_AA)
    # blush
    bs = p.get('blush', 0.3)
    for k in (-1, 1):
        c = rig.T(0.60 * k * R_, 0.42 * R_)
        aell(img, c, (0.20 * R_, 0.11 * R_), rig.deg, C_(1.0, 0.42, 0.55), 0.25 + 0.5 * bs)
    # nose and mouth
    cv2.circle(img, rig.Ti(0.0, 0.34 * R_), 3, OUT, -1, cv2.LINE_AA)
    m = p.get('mouth', 0.0)
    sm = p.get('smile', 0.4)
    if m > 0.10:
        c = rig.Ti(0, 0.56 * R_)
        cv2.ellipse(img, c, (int((0.11 + 0.05 * m) * R_), int((0.04 + 0.15 * m) * R_)), rig.deg, 0, 360, C_(0.30, 0.06, 0.18), -1, cv2.LINE_AA)
        c2 = rig.Ti(0, (0.56 + 0.06 * m) * R_)
        cv2.ellipse(img, c2, (int(0.07 * R_), int(0.045 * R_ * (0.5 + m))), rig.deg, 0, 360, C_(1.0, 0.45, 0.55), -1, cv2.LINE_AA)
    else:
        pts = [rig.Ti(dx * 0.13 * R_, (0.52 + (0.03 + 0.09 * sm) * (1 - dx * dx)) * R_) for dx in np.linspace(-1, 1, 7)]
        cv2.polylines(img, [np.array(pts, np.int32)], False, OUT, 4, cv2.LINE_AA)


def person(img, who, cx, cy, p, hands=None, draw_arms=True):
    lean = p.get('lean', 0.0)
    tilt = p.get('tilt', 0.0)
    bob = p.get('bob', 0.0)
    cy = cy + bob
    draw_body(img, who, cx + lean, cy, lean)
    rig = Rig(cx + lean, cy, tilt)
    draw_face(img, who, rig, p)
    if hands and draw_arms:
        sx = cx + lean * 0.4
        sy = cy + RAD * 0.95 + 22
        if hands[0] is not None:
            arm(img, (sx - 66, sy), hands[0], TOP[who], SKIN[who])
        if hands[1] is not None:
            arm(img, (sx + 66, sy), hands[1], TOP[who], SKIN[who])
    return rig


# =============================================================== scene backgrounds and props
SCN_LEN = 5.0


# --- scene: cafe
def bg_cafe(img, ts, t):
    vgrad(img, 0, H, (0.99, 0.78, 0.74), (0.90, 0.46, 0.60))
    # window with the rainy night
    x0, y0, x1, y1 = 120, 60, 600, 330
    vgrad(img, y0, y1, (0.16, 0.12, 0.34), (0.50, 0.28, 0.56), x0, x1)
    rs_ = np.random.RandomState(4)
    for k in range(16):
        bx = int(rs_.randint(x0 + 20, x1 - 20))
        by = int(rs_.randint(y0 + 30, y1 - 20))
        glow_dot(img, bx + 6 * math.sin(t * 0.4 + k), by, 7 + k % 5, [(1.0, 0.65, 0.4), (1.0, 0.4, 0.7), (0.6, 0.7, 1.0)][k % 3], 0.5)
    for k in range(40):
        rx = (rs_.rand() * (x1 - x0) + x0 + 40 * math.sin(k)) % (x1 - x0) + x0
        ry = (rs_.rand() * (y1 - y0) + t * (260 + 140 * rs_.rand())) % (y1 - y0) + y0
        cv2.line(img, (int(rx), int(ry)), (int(rx - 6), int(ry + 22)), C_(0.78, 0.84, 1.0), 2, cv2.LINE_AA)
    cv2.rectangle(img, (x0, y0), (x1, y1), C_(0.98, 0.80, 0.72), 14)
    cv2.line(img, ((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1), C_(0.98, 0.80, 0.72), 10)
    cv2.line(img, (x0, (y0 + y1) // 2), (x1, (y0 + y1) // 2), C_(0.98, 0.80, 0.72), 8)
    cv2.rectangle(img, (x0 - 16, y1), (x1 + 16, y1 + 20), C_(0.90, 0.62, 0.58), -1)
    # hanging lamp
    cv2.line(img, (360, 0), (360, 36), OUT, 4)
    cv2.ellipse(img, (360, 52), (44, 26), 0, 180, 360, C_(1.0, 0.72, 0.55), -1, cv2.LINE_AA)
    cv2.ellipse(img, (360, 52), (44, 26), 0, 180, 360, OUT, 3, cv2.LINE_AA)
    glow_dot(img, 360, 62, 22, (1.0, 0.8, 0.5), 0.9)


def fg_cafe(img, ts, t, st):
    # table
    cv2.ellipse(img, (360, 585), (330, 62), 0, 0, 360, C_(0.80, 0.46, 0.42), -1, cv2.LINE_AA)
    cv2.ellipse(img, (360, 585), (330, 62), 0, 0, 360, OUT, 4, cv2.LINE_AA)
    cv2.ellipse(img, (360, 590), (300, 48), 0, 0, 360, C_(0.88, 0.54, 0.48), -1, cv2.LINE_AA)
    cv2.rectangle(img, (150, 620), (570, H), C_(0.62, 0.34, 0.36), -1)
    cv2.line(img, (150, 620), (150, H), OUT, 4)
    cv2.line(img, (570, 620), (570, H), OUT, 4)
    # mugs and steam
    for mx in (232, 488):
        cv2.ellipse(img, (mx, 560), (36, 12), 0, 0, 360, C_(0.98, 0.92, 0.90), -1, cv2.LINE_AA)
        cv2.rectangle(img, (mx - 36, 560), (mx + 36, 610), C_(0.98, 0.92, 0.90), -1)
        cv2.ellipse(img, (mx, 610), (36, 12), 0, 0, 180, C_(0.98, 0.92, 0.90), -1, cv2.LINE_AA)
        cv2.ellipse(img, (mx, 560), (36, 12), 0, 0, 360, C_(0.50, 0.22, 0.24), -1, cv2.LINE_AA)
        cv2.rectangle(img, (mx - 36, 560), (mx + 36, 610), OUT, 3)
        cv2.ellipse(img, (mx + 44, 585), (14, 18), 0, -90, 90, OUT, 5, cv2.LINE_AA)
        for k in range(3):
            pts = [(int(mx - 14 + 14 * k + 8 * math.sin(t * 2.2 + j * 0.9 + k * 2)), int(548 - j * 11)) for j in range(8)]
            cv2.polylines(img, [np.array(pts, np.int32)], False, C_(1.0, 0.94, 0.92), 4, cv2.LINE_AA)
    # cake slice slides in
    px = 780 - 420 * ease((ts - 1.9) / 0.9) if ts > 1.9 else 900
    if px < 760:
        cv2.ellipse(img, (int(px), 592), (60, 18), 0, 0, 360, C_(1.0, 0.97, 0.95), -1, cv2.LINE_AA)
        tri = np.array([(px - 38, 584), (px + 38, 572), (px + 26, 548), (px - 28, 540)], np.int32)
        cv2.fillPoly(img, [tri], C_(1.0, 0.82, 0.88), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array([(px - 38, 584), (px + 38, 572), (px + 26, 548), (px - 28, 540)], np.int32)], C_(1.0, 0.82, 0.88))
        cv2.rectangle(img, (int(px - 36), 556), (int(px + 34), 566), C_(0.95, 0.42, 0.55), -1)
        cv2.circle(img, (int(px - 4), 538), 11, C_(0.95, 0.20, 0.32), -1, cv2.LINE_AA)
        cv2.polylines(img, [tri], True, OUT, 3, cv2.LINE_AA)


# --- scene: roof
def bg_roof(img, ts, t):
    vgrad(img, 0, 300, (0.30, 0.18, 0.50), (0.96, 0.46, 0.60))
    vgrad(img, 300, 470, (0.96, 0.46, 0.60), (1.0, 0.76, 0.56))
    img[470:H] = C_(0.12, 0.06, 0.20)
    glow_dot(img, 360, 420 - 8 * ts, 90, (1.0, 0.85, 0.55), 0.9)
    cv2.circle(img, (360, int(420 - 8 * ts)), 80, C_(1.0, 0.92, 0.70), -1, cv2.LINE_AA)
    rs_ = np.random.RandomState(6)
    x = 0
    while x < W:
        w_, h_ = int(rs_.randint(30, 70)), int(rs_.randint(40, 190))
        cv2.rectangle(img, (x, 470 - h_), (x + w_, 480), C_(0.20, 0.09, 0.28), -1)
        for wy in range(470 - h_ + 10, 460, 16):
            for wx in range(x + 6, x + w_ - 6, 12):
                if rs_.rand() < 0.35 + 0.4 * ease(ts / 4):
                    cv2.rectangle(img, (wx, wy), (wx + 5, wy + 7), C_(1.0, 0.82, 0.50), -1)
        x += w_ + int(rs_.randint(0, 6))
    for k in range(60):
        sx, sy = int(rs_.randint(0, W)), int(rs_.randint(0, 220))
        a = max(0.0, math.sin(t * 2 + k)) * ease((ts - 1.5) / 3)
        if a > 0.05:
            cv2.circle(img, (sx, sy), 2, C_(1.0 * a + 0.0, 0.95 * a, 1.0 * a), -1)
    # string lights
    pts = [(int(x), int(70 + 60 * math.sin(math.pi * x / W) + 12 * math.sin(x * 0.04))) for x in range(0, W + 1, 12)]
    cv2.polylines(img, [np.array(pts, np.int32)], False, OUT, 3, cv2.LINE_AA)
    for k, (bx, by) in enumerate(pts[::3]):
        on = 0.55 + 0.45 * math.sin(t * 3 + k)
        glow_dot(img, bx, by + 8, 7, (1.0, 0.78, 0.45), 0.85 * on)
        cv2.circle(img, (bx, by + 8), 5, C_(1.0, 0.92, 0.7), -1, cv2.LINE_AA)


def fg_roof(img, ts, t, st):
    cv2.rectangle(img, (0, 560), (W, H), C_(0.20, 0.09, 0.28), -1)
    cv2.line(img, (0, 560), (W, 560), OUT, 5)
    pts = np.array([(150, 520), (570, 520), (610, H), (110, H)], np.int32)
    cv2.fillPoly(img, [pts], C_(1.0, 0.72, 0.78), cv2.LINE_AA)
    for yy_ in range(540, H, 36):
        cv2.line(img, (130, yy_), (590, yy_), C_(1.0, 0.92, 0.92), 12)
    for xx_ in range(180, 560, 44):
        cv2.line(img, (xx_, 520), (xx_ + (xx_ - 360) // 6, H), C_(0.98, 0.45, 0.62), 12)
    cv2.polylines(img, [pts], True, OUT, 4, cv2.LINE_AA)


# --- scene: kitchen
def bg_kitchen(img, ts, t):
    vgrad(img, 0, H, (0.17, 0.11, 0.33), (0.40, 0.22, 0.46))
    cv2.rectangle(img, (480, 70), (660, 270), C_(0.10, 0.07, 0.26), -1)
    cv2.rectangle(img, (480, 70), (660, 270), C_(0.98, 0.80, 0.72), 12)
    cv2.line(img, (570, 70), (570, 270), C_(0.98, 0.80, 0.72), 8)
    cv2.circle(img, (540, 130), 30, C_(1.0, 0.94, 0.78), -1, cv2.LINE_AA)
    cv2.circle(img, (552, 122), 27, C_(0.10, 0.07, 0.26), -1, cv2.LINE_AA)
    rs_ = np.random.RandomState(12)
    for k in range(10):
        sx, sy = int(rs_.randint(490, 650)), int(rs_.randint(80, 260))
        if sx > 560 or sy > 160:
            cv2.circle(img, (sx, sy), 2, C_(1, 1, 1), -1)
    for sy in (60, 150):
        cv2.rectangle(img, (40, sy + 40), (320, sy + 52), C_(0.80, 0.46, 0.42), -1)
        for k in range(5):
            jx = 66 + k * 54
            cv2.rectangle(img, (jx, sy), (jx + 34, sy + 40), [C_(1.0, 0.6, 0.74), C_(1.0, 0.82, 0.55), C_(0.7, 0.62, 1.0), C_(0.6, 0.9, 0.85), C_(1.0, 0.75, 0.62)][k], -1)
            cv2.rectangle(img, (jx, sy), (jx + 34, sy + 40), OUT, 3)
            cv2.rectangle(img, (jx - 3, sy - 8), (jx + 37, sy), C_(0.98, 0.92, 0.90), -1)
    cv2.line(img, (360, 0), (360, 30), OUT, 4)
    cv2.ellipse(img, (360, 44), (40, 24), 0, 180, 360, C_(1.0, 0.70, 0.56), -1, cv2.LINE_AA)
    glow_dot(img, 360, 56, 24, (1.0, 0.8, 0.55), 0.8)


def fg_kitchen(img, ts, t, st):
    cv2.rectangle(img, (0, 560), (W, H), C_(1.0, 0.78, 0.82), -1)
    for xx_ in range(0, W, 60):
        cv2.line(img, (xx_, 560), (xx_, H), C_(0.96, 0.58, 0.68), 3)
    for yy_ in range(560, H, 46):
        cv2.line(img, (0, yy_), (W, yy_), C_(0.96, 0.58, 0.68), 3)
    cv2.rectangle(img, (0, 548), (W, 566), C_(0.80, 0.46, 0.42), -1)
    cv2.line(img, (0, 548), (W, 548), OUT, 4)
    # mixing bowl and whisk
    cv2.ellipse(img, (250, 560), (88, 20), 0, 0, 360, C_(0.98, 0.94, 0.92), -1, cv2.LINE_AA)
    cv2.ellipse(img, (250, 560), (88, 20), 0, 0, 360, OUT, 3, cv2.LINE_AA)
    cv2.ellipse(img, (250, 560), (80, 14), 0, 0, 360, C_(1.0, 0.9, 0.72), -1, cv2.LINE_AA)
    cv2.ellipse(img, (250, 575), (88, 40), 0, 0, 180, C_(0.98, 0.94, 0.92), -1, cv2.LINE_AA)
    cv2.ellipse(img, (250, 575), (88, 40), 0, 0, 180, OUT, 3, cv2.LINE_AA)
    # flour sack
    cv2.rectangle(img, (500, 520), (600, 600), C_(1.0, 0.96, 0.9), -1)
    cv2.rectangle(img, (500, 520), (600, 600), OUT, 3)
    cv2.putText(img, 'FLOUR', (512, 568), cv2.FONT_HERSHEY_SIMPLEX, 0.7, C_(0.60, 0.30, 0.40), 2, cv2.LINE_AA)
    # puffs
    pu = st.get('puff', 0.0)
    if pu > 0:
        rs_ = np.random.RandomState(3)
        for k in range(14):
            a = rs_.rand() * 6.28
            r = 20 + 90 * pu * (0.4 + rs_.rand())
            c = (int(268 + math.cos(a) * r), int(395 + math.sin(a) * r * 0.8 - 30 * pu))
            aell(img, c, (14 + 14 * pu, 14 + 14 * pu), 0, C_(1.0, 0.98, 0.95), 0.75 * (1 - pu))


# --- scene: couch
def bg_couch(img, ts, t):
    vgrad(img, 0, H, (0.22, 0.12, 0.38), (0.46, 0.22, 0.52))
    for k in range(18):
        bx = 30 + k * 40
        by = 60 + 22 * math.sin(k * 0.9)
        glow_dot(img, bx, by, 5, [(1.0, 0.7, 0.5), (1.0, 0.5, 0.8), (0.7, 0.8, 1.0)][k % 3], 0.5 + 0.5 * math.sin(t * 2 + k))
    cv2.rectangle(img, (30, 150), (190, 520), C_(0.18, 0.09, 0.26), -1)
    for sy in (230, 320, 410):
        cv2.line(img, (30, sy), (190, sy), C_(0.30, 0.15, 0.36), 5)
    cv2.circle(img, (640, 470), 36, C_(0.40, 0.20, 0.40), -1)
    for a in range(0, 360, 50):
        cv2.line(img, (640, 440), (640 + int(60 * math.cos(math.radians(a))), 440 - int(70 * abs(math.sin(math.radians(a))))), C_(0.35, 0.80, 0.55), 6, cv2.LINE_AA)
    # tv glow on the whole room
    tvc = mixc((0.45, 0.60, 1.0), (1.0, 0.45, 0.75), 0.5 + 0.5 * math.sin(t * 1.7))
    fl = 0.55 + 0.25 * math.sin(t * 5.3) * math.sin(t * 1.9)
    glow_dot(img, 360, 700, 300, tvc, 0.55 * fl)


def fg_couch(img, ts, t, st):
    cv2.rectangle(img, (40, 430), (680, H), C_(0.58, 0.28, 0.50), -1)
    cv2.rectangle(img, (40, 430), (680, H), OUT, 4)
    cv2.ellipse(img, (110, 440), (70, 30), 0, 0, 360, C_(0.70, 0.36, 0.58), -1, cv2.LINE_AA)
    cv2.ellipse(img, (610, 440), (70, 30), 0, 0, 360, C_(0.70, 0.36, 0.58), -1, cv2.LINE_AA)
    pts = np.array([(140, 560), (580, 560), (650, H), (70, H)], np.int32)
    cv2.fillPoly(img, [pts], C_(1.0, 0.78, 0.66), cv2.LINE_AA)
    for k in range(7):
        for j in range(6):
            cv2.circle(img, (150 + k * 66 + (j % 2) * 30, 585 + j * 28), 8, C_(1.0, 0.92, 0.84), -1, cv2.LINE_AA)
    cv2.polylines(img, [pts], True, OUT, 4, cv2.LINE_AA)
    # popcorn bowl
    cv2.ellipse(img, (360, 585), (62, 18), 0, 0, 360, C_(0.95, 0.28, 0.40), -1, cv2.LINE_AA)
    cv2.rectangle(img, (302, 585), (418, 625), C_(0.95, 0.28, 0.40), -1)
    cv2.ellipse(img, (360, 625), (58, 14), 0, 0, 180, C_(0.95, 0.28, 0.40), -1, cv2.LINE_AA)
    for k in range(10):
        cv2.circle(img, (326 + k * 8 + (k % 3) * 3, 572 - (k % 4) * 6), 11, C_(1.0, 0.97, 0.86), -1, cv2.LINE_AA)
        cv2.circle(img, (326 + k * 8 + (k % 3) * 3, 572 - (k % 4) * 6), 11, C_(0.88, 0.74, 0.52), 2, cv2.LINE_AA)
    cv2.ellipse(img, (360, 585), (62, 18), 0, 0, 360, OUT, 3, cv2.LINE_AA)
    # zzz
    z0 = st.get('zzz', 0.0)
    if z0 > 0:
        for k in range(3):
            u = (z0 * 2.0 - k * 0.5)
            if 0 < u < 1.6:
                a = min(u, 1.6 - u) / 0.6
                col = tuple(int(c * min(a, 1)) for c in C_(0.85, 0.82, 1.0))
                cv2.putText(img, 'Z', (int(330 + 24 * k + 14 * math.sin(u * 4)), int(300 - 52 * u)), cv2.FONT_HERSHEY_SIMPLEX, 0.9 + 0.35 * k, col, 4, cv2.LINE_AA)


# =============================================================== choreography
def mouth_for(who, ts, talk):
    for (w_, a, b, txt) in talk:
        if w_ == who and a <= ts <= b:
            n = len(txt)
            if ts - a < n * 0.05 + 0.25:
                return 0.15 + 0.75 * abs(math.sin(ts * 2 * math.pi * 4.2))
    return 0.0


TALK = {
    0: [('mia', 0.7, 2.3, "you're late!"), ('leo', 2.4, 3.9, 'i brought cake'), ('mia', 3.95, 4.95, '...forgiven <3')],
    1: [('leo', 0.5, 2.1, 'look! the city'), ('mia', 2.2, 3.7, 'stay a bit longer?'), ('leo', 3.75, 4.95, 'forever.')],
    2: [('leo', 0.4, 1.5, 'psst, mia'), ('mia', 2.55, 3.7, 'LEO!!'), ('leo', 3.75, 4.95, 'hehe sorry')],
    3: [('mia', 0.4, 1.9, "i'm not sleepy"), ('leo', 2.0, 3.3, "sure you're not"), ('leo', 3.45, 4.98, 'i love you')],
}
SCENE_NAMES = ['cafe', 'roof', 'kitchen', 'couch']


def blink_at(t, off):
    ph = (t + off) % 3.3
    return 1.0 if ph < 0.13 else 0.0


def scene_frame(k, ts, t):
    img = np.zeros((H, W, 3), np.uint8)
    st = {}
    talk = TALK[k]
    mm, ml = mouth_for('mia', ts, talk), mouth_for('leo', ts, talk)
    bobm, bobl = 3 * math.sin(t * 2.0), 3 * math.sin(t * 2.0 + 1.3)
    if k == 0:
        bg_cafe(img, ts, t)
        mia = dict(tilt=0.05 * math.sin(t * 1.2) + (0.08 if ts < 2 else 0), eye=1 if ts > 4.0 else 0, mouth=mm, smile=0.7 if ts > 3.6 else 0.15, blush=0.3 + 0.7 * ease((ts - 3.8) / 0.6),
                   look=(0.8, 0.1), blink=blink_at(t, 0.0), bob=bobm, brow=-0.8 if ts < 2.2 else 0.0)
        leo = dict(tilt=-0.05 * math.sin(t * 1.1), eye=0, mouth=ml, smile=0.9, blush=0.35, look=(-0.8, 0.0), blink=blink_at(t, 1.2), bob=bobl)
        rm = person(img, 'mia', 215, 350, mia, hands=((236, 548), (196, 552)))
        px = 780 - 420 * ease((ts - 1.9) / 0.9)
        hnd = (min(px + 60, 600), 560) if ts < 3.0 else (590, 548)
        person(img, 'leo', 505, 350, leo, hands=((470, 552), hnd))
        fg_cafe(img, ts, t, st)
        st['pop'] = ts > 4.0
    elif k == 1:
        bg_roof(img, ts, t)
        look_m = (0.0, -0.8) if ts < 2.2 else (0.7, 0.2)
        look_l = (0.0, -0.8) if ts < 2.2 else (-0.7, 0.2)
        near = ease((ts - 2.2) / 1.0)
        mia = dict(tilt=0.10 + 0.14 * near, eye=1 if ts > 4.1 else 0, mouth=mm, smile=0.6, blush=0.35 + 0.6 * near, look=look_m, blink=blink_at(t, 0.4), bob=bobm, lean=14 * near)
        leo = dict(tilt=-0.08 - 0.10 * near, eye=1 if ts > 4.1 else 0, mouth=ml, smile=0.8, blush=0.4 + 0.5 * near, look=look_l, blink=blink_at(t, 1.6), bob=bobl, lean=-14 * near)
        person(img, 'mia', 285, 372, mia, hands=((330, 520), None))
        person(img, 'leo', 435, 368, leo, hands=(None, (395, 520)))
        fg_roof(img, ts, t, st)
    elif k == 2:
        bg_kitchen(img, ts, t)
        boop = ts > 2.3
        puff = ease((ts - 2.3) / 0.9) if boop else 0.0
        st['puff'] = puff if (boop and ts < 3.3) else 0.0
        reach = ease((ts - 1.1) / 1.1) * (1 - ease((ts - 2.5) / 0.6))
        wh = (250 + 24 * math.cos(t * 9), 545 + 8 * math.sin(t * 9)) if ts < 2.3 else (250, 548)
        mia = dict(tilt=0.04 * math.sin(t * 1.5), eye=3 if boop and ts < 3.6 else (1 if ts > 4.0 else 0), mouth=mm if not (boop and ts < 2.5) else 0.9, smile=0.5,
                   blush=0.4 + 0.5 * boop, look=(0.8, 0.2) if not boop else (0.0, 0.0), blink=blink_at(t, 0.0) if not boop else 0, bob=bobm, brow=0.6 if boop else 0.0, lean=-10 * puff)
        leo = dict(tilt=-0.05 - 0.10 * reach, eye=1 if boop else 0, mouth=ml if not boop else 0.55 * (0.5 + 0.5 * math.sin(t * 14)), smile=0.9, blush=0.5, look=(-0.8, 0.1), blink=blink_at(t, 1.4), bob=bobl, lean=-120 * reach)
        rm = person(img, 'mia', 230, 355, mia, hands=((196, 545), wh))
        lh = (560 - 250 * reach, 520 - 120 * reach)
        person(img, 'leo', 500, 350, leo, hands=((540, 540), lh))
        fg_kitchen(img, ts, t, st)
        if boop and ts < 6:
            cv2.circle(img, (int(rm.T(0, 0.34 * RAD)[0]), int(rm.T(0, 0.34 * RAD)[1])), 12, C_(1.0, 0.99, 0.97), -1, cv2.LINE_AA)
    else:
        bg_couch(img, ts, t)
        slide = ease((ts - 1.5) / 1.8)
        sleepy = ease((ts - 2.2) / 1.2)
        mia = dict(tilt=0.04 + 0.22 * slide, eye=2 if sleepy > 0.9 else 0, mouth=mm if ts < 2.0 else 0.0, smile=0.3 + 0.4 * slide, blush=0.5 + 0.4 * slide, look=(0.0, 0.0),
                   blink=1.0 if (0.55 < sleepy < 0.9 and int(t * 5) % 3 == 0) else 0.0, bob=bobm * (1 - slide), lean=70 * slide)
        leo = dict(tilt=-0.04 - 0.08 * slide, eye=1 if ts > 4.0 else 0, mouth=ml, smile=0.9, blush=0.5 + 0.5 * slide, look=(-0.7 + 0.3 * slide, 0.4), blink=blink_at(t, 0.9), bob=bobl)
        person(img, 'mia', 250, 385, mia, hands=((300, 600), None))
        person(img, 'leo', 460, 372, leo, hands=(None, (420, 600)))
        st['zzz'] = max((ts - 3.4) / 1.8, 0.0) % 1.0 if ts > 3.4 else 0.0
        fg_couch(img, ts, t, st)
        # warm tv glow on the faces
        tvc = mixc((0.45, 0.60, 1.0), (1.0, 0.45, 0.75), 0.5 + 0.5 * math.sin(t * 1.7))
        glow_dot(img, 360, 360, 150, tvc, 0.07 + 0.03 * math.sin(t * 5.3))
    return img, st


# =============================================================== hearts / bubbles at cell level
PAT = [np.array([[0, 1, 0, 1, 0], [1, 1, 1, 1, 1], [0, 1, 1, 1, 0], [0, 0, 1, 0, 0]], np.float32),
       np.array([[0, 1, 1, 0, 1, 1, 0], [1, 1, 1, 1, 1, 1, 1], [1, 1, 1, 1, 1, 1, 1], [0, 1, 1, 1, 1, 1, 0], [0, 0, 1, 1, 1, 0, 0], [0, 0, 0, 1, 0, 0, 0]], np.float32)]
_rh = np.random.RandomState(31)
HEARTS = [dict(p=PAT[int(_rh.rand() < 0.4)], x=_rh.uniform(40, 100), y=_rh.uniform(46, 56), ph=_rh.rand() * 6.28, dur=_rh.uniform(2.4, 3.4), rise=_rh.uniform(14, 26), amp=_rh.uniform(2, 5),
               off=_rh.rand() * 4.0) for _ in range(12)]


def add_pattern(L, pat, y, x, a):
    h, w = pat.shape
    y0, x0 = int(math.floor(y)), int(math.floor(x))
    fy, fx = y - y0, x - x0
    for dy, dx, ww in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)):
        ya, xa = y0 + dy, x0 + dx
        if ya < 0 or xa < 0 or ya + h > R or xa + w > C:
            continue
        L[ya:ya + h, xa:xa + w] += pat * (a * ww)


def text_sprite(s, size=24, adv=15, hh=27):
    f = ImageFont.truetype(F_MONOB, size)
    im = Image.new('L', (adv * len(s), hh), 0)
    d = ImageDraw.Draw(im)
    for j, ch in enumerate(s):
        d.text((j * adv + adv / 2, hh - 6), ch, font=f, fill=255, anchor='ms')
    return np.asarray(im, np.float32) / 255


SPR = {}
SPEAKER_X = {'mia': {0: 215, 1: 285, 2: 230, 3: 250}, 'leo': {0: 505, 1: 435, 2: 500, 3: 460}}
BUBCOL = {'mia': np.array([1.0, 0.62, 0.80], np.float32), 'leo': np.array([0.72, 0.80, 1.0], np.float32)}


def bubbles(k, ts, idx, lum, rgb, main):
    for (who, a, b, txt) in TALK[k]:
        if not (a <= ts <= b + 0.3):
            continue
        if txt not in SPR:
            SPR[txt] = text_sprite(txt)
        n = len(txt)
        kk = min(n, int((ts - a) / 0.05) + 1)
        al = float(sst((ts - a) / 0.15)) * (1 - float(sst((ts - b) / 0.3)))
        wc = 3 * n + 4
        sx = SPEAKER_X[who][k]
        c0 = int(min(max(sx / CW - wc / 2, 2), C - wc - 3))
        r0 = 6
        r1 = r0 + 7
        col = BUBCOL[who] * al
        lum[r0:r1 + 1, c0:c0 + wc + 1] = 0.0
        idx[r0:r1 + 1, c0:c0 + wc + 1] = 0
        rgb[r0:r1 + 1, c0:c0 + wc + 1] = 0
        for c_ in range(c0, c0 + wc + 1):
            for r_ in (r0, r1):
                idx[r_, c_] = CHIDX['-']; lum[r_, c_] = 1.0; rgb[r_, c_] = col
        for r_ in range(r0 + 1, r1):
            for c_ in (c0, c0 + wc):
                idx[r_, c_] = CHIDX['|']; lum[r_, c_] = 1.0; rgb[r_, c_] = col
        for (r_, c_) in ((r0, c0), (r0, c0 + wc), (r1, c0), (r1, c0 + wc)):
            idx[r_, c_] = CHIDX['+']; rgb[r_, c_] = col
        tc = int(min(max(sx / CW, c0 + 3), c0 + wc - 3))
        for i in range(3):
            idx[r1 + 1 + i, tc - i + 0] = CHIDX['/'] if sx / CW < c0 + wc / 2 else CHIDX['|']
            lum[r1 + 1 + i, tc - i + 0] = 1.0
            rgb[r1 + 1 + i, tc - i + 0] = col
        y0, x0 = (r0 + 2) * CH, (c0 + 2) * CW
        sp = SPR[txt][:, :15 * kk]
        main[y0:y0 + 27, x0:x0 + 15 * kk] += sp[..., None] * (BUBCOL[who] * 1.1 * al)


# =============================================================== frame
# frame assembly
def cells_of(k, ts, t):
    img, st = scene_frame(k, ts, t)
    f = img.astype(np.float32) / 255.0
    hsv = cv2.cvtColor(f, cv2.COLOR_RGB2HSV)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.28, 0, 1)
    f = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB) ** 1.12
    Yl = 0.55 * f.max(axis=2) + 0.45 * (0.30 * f[..., 0] + 0.55 * f[..., 1] + 0.15 * f[..., 2])
    cY = cv2.resize(Yl, (C, R), interpolation=cv2.INTER_AREA)
    cRGB = cv2.resize(f, (C, R), interpolation=cv2.INTER_AREA)
    return cY, cRGB, st


def render(t):
    k = int(t // SCN_LEN) % 4
    ts = t - int(t // SCN_LEN) * SCN_LEN
    cY, cRGB, st = cells_of(k, ts, t)
    tr = 0.0
    # transition into the next scene: a rain wipe from the top
    nxt_t = (int(t // SCN_LEN) + 1) * SCN_LEN
    prv_t = int(t // SCN_LEN) * SCN_LEN
    if nxt_t - t < 0.35:
        k2 = (k + 1) % 4
        cY2, cRGB2, st2 = cells_of(k2, 0.0, t)
        u = 1 - (nxt_t - t) / 0.35
        head = (u * (R + 14)) * (0.85 + 0.30 * rnd[0][None, :])
        rows = np.arange(R)[:, None]
        showNew = rows < head
        cY = np.where(showNew, cY2, cY)
        cRGB = np.where(showNew[..., None], cRGB2, cRGB)
        tr = np.clip(1 - np.abs(rows - head) / 7.0, 0, 1) * (np.abs(rows - head) < 7)
    Lb = cv2.GaussianBlur(cY, (0, 0), 2.0)
    L = np.clip(np.maximum(cY + 0.45 * (cY - Lb), 0) ** 0.9 * 1.12, 0, 1.4)
    # hearts that float up when somebody blushes
    ex = np.zeros((R, C), np.float32)
    for h_ in HEARTS:
        u = ((t - h_['off']) % 5.0) / h_['dur']
        if 0 < u < 1 and ts > 3.3:
            al = float(sst(u / 0.15) * (1 - sst((u - 0.65) / 0.35)))
            add_pattern(ex, h_['p'], h_['y'] - h_['rise'] * u ** 0.85, h_['x'] + 4 * k + h_['amp'] * math.sin(h_['ph'] + u * 5), al)
    Lt = np.maximum(L, ex)
    idx = idx_density(np.clip(Lt, 0, 1.4), t)
    cRGBs = cv2.GaussianBlur(cRGB, (0, 0), 1.0)
    mx = np.maximum(cRGBs.max(axis=2, keepdims=True), 0.10)
    chroma = np.clip(cRGBs / mx, 0, 1) ** 1.4
    bright = np.clip(0.30 + 1.05 * Lt, 0, 1.25)[..., None]
    rgb = chroma * bright
    heart_col = np.array([1.0, 0.45, 0.68], np.float32)
    rgb = np.where((ex > L)[..., None], heart_col * np.clip(ex, 0, 1.1)[..., None], rgb)
    if np.any(tr):
        idx = np.where(tr > 0.05, idx_random(t, 18), idx)
        Lt = np.maximum(Lt, tr)
        rgb = np.where((tr > 0.05)[..., None], np.array([1.0, 0.7, 0.88], np.float32) * tr[..., None], rgb)
    lum = Lt.copy()
    main_bub = np.zeros((H, W, 3), np.float32)
    idx2, lum2, rgb2 = idx.copy(), lum.copy(), rgb.astype(np.float32).copy()
    bubbles(k, ts, idx2, lum2, rgb2, main_bub)
    main = glyph_layer(idx2, np.clip(rgb2, 0, 1.2).astype(np.float32)) + main_bub
    h2 = cv2.resize(main, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    h4 = cv2.resize(h2, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    bl = 0.14 * up(cv2.GaussianBlur(h2, (0, 0), 2.0)) + 0.20 * up(cv2.GaussianBlur(h2, (0, 0), 7.0)) + 0.26 * up(cv2.GaussianBlur(h4, (0, 0), 10.0))
    out = 1.0 - (1.0 - np.clip(main, 0, 1)) * (1.0 - np.clip(bl, 0, 0.9))
    out *= (0.97 + 0.03 * np.cos(np.arange(H) * 2 * math.pi / 3.0))[:, None, None].astype(np.float32)
    fade = float(sst(t / 0.25)) * (1 - float(sst((t - 19.8) / 0.2)))
    out *= max(fade, 0.0) if t < 0.25 else 1.0
    pil = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
    S = dict(hearts=int((ex > 0.3).sum() // 6), talk='-', mood='sweet')
    for (w_, a, b, txt) in TALK[k]:
        if a <= ts <= b:
            S['talk'] = w_
    S['mood'] = ['curious', 'cosy', 'giggly', 'sleepy'][k]
    S['scene'] = SCENE_NAMES[k]
    return np.asarray(pil), int((idx > 0).sum()), S


# =============================================================== bottom panel: same look as the heart video
BG = (8, 7, 10)
TOK = re.compile(r'(#.*$)|("[^"]*"|\'[^\']*\')|(\b\d+\.?\d*(?:e-?\d+)?\b)|\b(def|return|import|from|for|in|if|else|elif|while|and|or|not|as|lambda|class|with|None|True|False|break|continue)\b|(?<=def )(\w+)|(\b[A-Za-z_][A-Za-z_0-9]*(?=\())')
fnt_c = ImageFont.truetype(F_MONO, 15)
fnt_s = ImageFont.truetype(F_MONO, 13)
LH = 24
CODE = open(HERE, encoding='utf-8').read().split('\n')
PADL = 20
COL_TXT = (170, 140, 152)


def build_code_image():
    n = len(CODE) + 2 * PADL
    im = Image.new('RGB', (FW, n * LH), BG)
    d = ImageDraw.Draw(im)
    adv = d.textlength('M', font=fnt_c)
    for i, line in enumerate(CODE):
        y = (i + PADL) * LH + LH // 2
        d.text((58, y), str(i + 1), font=fnt_c, fill=(95, 80, 92), anchor='rm')
        pos = 0
        for m in TOK.finditer(line):
            if m.start() > pos:
                d.text((78 + pos * adv, y), line[pos:m.start()], font=fnt_c, fill=COL_TXT, anchor='lm')
            c = (98, 84, 96) if m.group(1) else (140, 190, 120) if m.group(2) else (235, 160, 110) if m.group(3) else (190, 140, 205) if m.group(4) else (232, 190, 130) if m.group(5) else (120, 170, 235)
            d.text((78 + m.start() * adv, y), m.group(0), font=fnt_c, fill=c, anchor='lm')
            pos = m.end()
        if pos < len(line):
            d.text((78 + pos * adv, y), line[pos:], font=fnt_c, fill=COL_TXT, anchor='lm')
    return np.asarray(im)


CODEIMG = None
SCENES = [(0.0, 'cafe'), (5.0, 'roof'), (10.0, 'kitchen'), (15.0, 'couch')]


def marks():
    m = {}
    for i, l in enumerate(CODE):
        mm = re.search(r'#\s*---\s*scene:\s*(\w+)', l)
        if mm:
            m[mm.group(1)] = i
    return m


def panel(t, frame, nrays, S):
    global CODEIMG
    if CODEIMG is None:
        CODEIMG = build_code_image()
    mk = marks()
    names = [n for _, n in SCENES]
    cur = max(i for i, (ts, _) in enumerate(SCENES) if t >= ts)
    t0 = SCENES[cur][0]
    t1 = SCENES[cur + 1][0] if cur + 1 < len(SCENES) else DUR
    a = mk.get(names[cur], 30)
    z = mk.get(names[cur + 1], a + 16) if cur + 1 < len(names) else min(a + 16, len(CODE) - 1)
    hi = a + (z - a - 1) * float(sst((t - t0) / (t1 - t0))) * 0.92
    hi_i = int(round(hi))
    CY0, HIY, PHT = 815, 994, FH - 815
    y0 = int(round((hi_i + PADL) * LH + LH / 2 - (HIY - CY0)))
    y0 = max(0, min(y0, CODEIMG.shape[0] - PHT))
    crop = CODEIMG[y0:y0 + PHT].copy()
    row_c = int(round((hi_i + PADL) * LH + LH / 2 - y0))
    r0, r1 = max(row_c - LH // 2, 0), row_c + LH // 2
    isbg = np.all(crop == np.array(BG, np.uint8), axis=-1)
    bar = np.zeros(PHT, bool)
    bar[r0:r1] = True
    crop[bar[:, None] & isbg] = (54, 18, 26)
    crop[r0:r1, 22:26] = (242, 108, 146)
    if int(t * 2) % 2 == 0 and 0 <= row_c < PHT:
        xe = int(min(78 + len(CODE[hi_i]) * 9.03, 704))
        crop[row_c - 8:row_c + 8, xe:xe + 8] = (242, 108, 146)
    fade = np.ones(PHT, np.float32)
    fade[:90] = np.linspace(0.18, 1, 90)
    fade[-70:] = np.linspace(1, 0.35, 70)
    crop = (np.array(BG, np.float32) + (crop.astype(np.float32) - np.array(BG, np.float32)) * fade[:, None, None]).astype(np.uint8)

    top = np.zeros((CY0 - H, FW, 3), np.uint8)
    im = Image.fromarray(top)
    d = ImageDraw.Draw(im)
    oy = H
    dim, val = (112, 100, 110), (205, 195, 205)

    def pairs(y, items):
        x = 42
        for lab, v in items:
            d.text((x, y - oy), lab, font=fnt_s, fill=dim, anchor='lm')
            x += d.textlength(lab + ' ', font=fnt_s)
            d.text((x, y - oy), v, font=fnt_s, fill=val, anchor='lm')
            x += d.textlength(v, font=fnt_s) + 3 * d.textlength(' ', font=fnt_s)

    d.text((42, 730 - oy), '@nam3surnam33 · 2026', font=fnt_s, fill=(128, 118, 126), anchor='lm')
    pairs(749, [('talking', S['talk']), ('mood', S['mood']), ('hearts', str(S['hearts']))])
    pairs(767, [('glyphs', format(nrays, ',')), ('scene', names[cur])])
    d.text((24, 798 - oy), '$', font=fnt_s, fill=dim, anchor='lm')
    d.text((40, 798 - oy), 'py two_of_us.py', font=fnt_s, fill=(215, 205, 212), anchor='lm')
    d.text((696, 798 - oy), 'running · 60 fps', font=fnt_s, fill=(128, 118, 126), anchor='rm')
    d.line((22, 808 - oy, 698, 808 - oy), fill=(30, 24, 30), width=1)
    return np.concatenate([np.asarray(im), crop], 0)


fnt_t = ImageFont.truetype(F_MONO, 13)


def frame_image(fi):
    t = fi / FPS
    art, nrays, S = render(t)
    pil = Image.fromarray(art)
    d = ImageDraw.Draw(pil)
    d.ellipse((593, 26, 601, 34), fill=(255, 96, 140))
    d.text((612, 30), 't %05.2fs' % t, font=fnt_t, fill=(225, 115, 150), anchor='lm')
    return np.concatenate([np.asarray(pil), panel(t, fi, nrays, S)], 0)


# --- scene: loop
def run_video(out, f0, f1):
    wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', str(FPS), '-i', '-',
                           '-an', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        wr.stdin.write(frame_image(fi).tobytes())
    wr.stdin.close()
    wr.wait()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?')
    ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--still', nargs='+', type=float)
    a = ap.parse_args()
    if a.still:
        os.makedirs('stills', exist_ok=True)
        for t in a.still:
            Image.fromarray(frame_image(int(round(t * FPS)))).save(f'stills/couple_{t:05.2f}.png')
    else:
        f0, f1 = a.range if a.range else (0, int(round(DUR * FPS)))
        run_video(a.out or 'two_of_us_ascii.mp4', f0, f1)
