#!/usr/bin/env python3
"""
ocean_drive_ascii.py  -  a neon sunset drive, drawn with text
================================================================
A retro-coastal sunset in the spirit of a 80s Florida road trip: a sports car on a causeway,
palm silhouettes whipping past, a striped sun going down over the water, flamingos, a glittering
sun path, neon coming on at dusk, a tiny minimap and an in-game clock. Everything is drawn
procedurally (perspective road and water, palm fronds, a flamingo rig, a car) into an RGB picture
and then converted into a grid of 144 x 78 coloured characters.

  0.0 -  2.6  tilt    the camera tilts down from the sky to the road, the car rolls in
  2.6 -  8.0  drive   golden hour: palms, flamingos, a glittering sun path
  8.0 - 13.0  sunset  the sun sinks, the sky turns pink and purple
 13.0 - 16.0  neon    lamps, windows and the underglow switch on
 16.0 - 20.0  title   the car races into the horizon and the title decodes

usage
  python ocean_drive_ascii.py out.mp4          # 720x1280, 60 fps, no sound
  python ocean_drive_ascii.py out.mp4 --range 0 400
  python ocean_drive_ascii.py --still 1 4 9 14 18
needs: python3, numpy, opencv-python, pillow, ffmpeg
"""
import numpy as np, cv2, math, sys, os, re, subprocess, argparse
from PIL import Image, ImageDraw, ImageFont

FPS, DUR = 60, 20.0
CW, CH, C, R = 10, 18, 72, 39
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


# =============================================================== basics
F_BIG = find_font('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf')
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VPX = 360.0
PXU = 62.0           # pixels per world unit at the car's row
ROW_CAR = 250.0      # pixel distance of the car's wheels below the horizon
ROAD_HW = 3.6        # half width of the road in world units
ZC = 7.0             # distance of the car from the camera in world units


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def lowernoise(h, w, gh, gw, seed):
    r = np.random.RandomState(seed).rand(gh, gw).astype(np.float32)
    return cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def text_cov(lines, size, base_y, gap):
    f = ImageFont.truetype(F_BIG, size)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    y = base_y
    for ln in lines:
        d.text((360, y), ln, font=f, fill=255, anchor='ms')
        y += gap
    a = np.asarray(im, np.float32) / 255
    return np.clip(cv2.resize(a, (C, R), interpolation=cv2.INTER_AREA) * 1.7, 0, 1)


# =============================================================== timeline
# --- scene: tilt
def params(t):
    p = {}
    p['yh'] = 640.0 - 340.0 * float(sst5((t - 0.15) / 2.3))
    p['tau'] = float(np.clip((t - 3.0) / 12.0, 0, 1))
    p['tau'] = p['tau'] * p['tau'] * (3 - 2 * p['tau'])
    p['sun_up'] = 92.0 - 170.0 * float(sst((t - 3.0) / 11.0))            # pixels above the horizon
    p['cur'] = 0.55 * math.sin(0.33 * t) * float(sst((t - 2.0) / 2.0)) * (1 - float(sst((t - 16.0) / 1.5)))
    p['car_ahead'] = 46.0 * float(sst5((t - 16.0) / 3.2))                 # the car pulls away at the end
    p['car_in'] = 1 - float(sst5((t - 1.4) / 1.6))                        # rolls in from below at the start
    p['lamps'] = float(sst((t - 12.0) / 2.5))
    p['clock'] = 372 + 149 * min(t / 15.0, 1.0)
    return p


_TG = np.arange(0, DUR + 0.01, 0.002)
_SPEED = 26.0 * (0.35 + 0.65 * sst((_TG - 1.2) / 1.2)) * (1 - 1.0 * sst((_TG - 15.8) / 1.7))
_DIST = np.cumsum(_SPEED) * 0.002


def dist_at(t):
    return float(np.interp(t, _TG, _DIST))


def speed_at(t):
    return float(np.interp(t, _TG, _SPEED))


def road_shift(y, yh, cur):
    d = np.maximum(y - yh, 0)
    return cur * (1 - np.minimum(d / (H - yh + 1e-3), 1.0)) ** 2 * 200.0


# =============================================================== sky, sun, stars, clouds
SKY_V = np.array([0.0, 0.16, 0.55, 1.0], np.float32)
STARS = (np.random.RandomState(8).rand(H, W) > 0.9985).astype(np.float32) * np.random.RandomState(9).rand(H, W).astype(np.float32)
STARS = cv2.GaussianBlur(STARS, (0, 0), 0.8) * 9.0
CLOUDS = np.clip(0.62 * lowernoise(256, 1024, 12, 8, 4) + 0.38 * lowernoise(256, 1024, 50, 30, 5), 0, 1)


def sky_stops(tau):
    return [lerp3((1.00, 0.72, 0.36), (1.00, 0.28, 0.52), tau), lerp3((1.00, 0.40, 0.42), (0.82, 0.12, 0.56), tau),
            lerp3((0.52, 0.16, 0.46), (0.24, 0.05, 0.40), tau), lerp3((0.12, 0.05, 0.28), (0.03, 0.02, 0.15), tau)]


def sky_rows(v, tau):
    st = sky_stops(tau)
    return np.stack([np.interp(v, SKY_V, [s[k] for s in st]) for k in range(3)], -1).astype(np.float32)


# --- scene: drive
def draw_sky(img, p, t):
    yh, tau = p['yh'], p['tau']
    ys = np.arange(H, dtype=np.float32)
    v = np.clip((yh - ys) / 300.0, 0, 1)
    rows = sky_rows(v, tau)
    img[:] = rows[:, None, :]
    # stars come out at dusk
    tw = 0.7 + 0.3 * np.sin(t * 3 + XX * 0.37)
    sv = np.clip((yh - YY) / 300.0, 0, 1)
    img += (STARS * tw * tau ** 1.5 * sst((sv - 0.35) / 0.3))[..., None] * np.array([0.9, 0.8, 1.0], np.float32)
    # clouds, lit from below by the sun
    u = ((XX * 0.9 + t * 7.0) % 1024).astype(np.float32)
    vv = np.clip((yh - YY) / 300.0 * 255 * 1.4, 0, 255).astype(np.float32)
    cl = cv2.remap(CLOUDS, u, vv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    dens = np.clip((cl - 0.56) * 2.6, 0, 1) * sst((sv + 0.02) / 0.1) * (1 - sst((sv - 0.55) / 0.35)) * 0.8
    hor = np.array(sky_stops(tau)[0], np.float32)
    ccol = hor[None, None, :] * (0.40 + 0.55 * (1 - sv))[..., None] + np.array([0.18, 0.04, 0.22], np.float32) * sv[..., None]
    img[:] = img * (1 - 0.72 * dens[..., None]) + ccol * dens[..., None] * 0.80
    # the sun
    sy = yh - p['sun_up']
    sx, Rs = 360.0, 98.0
    dx, dy = XX - sx, YY - sy
    dist = np.sqrt(dx * dx + dy * dy)
    glow = np.exp(-(dist / (Rs * 1.9)) ** 2) * 0.30 * (1 - 0.55 * sst((Rs * 1.05 - dist) / 12.0)) + np.exp(-dist / (Rs * 5.0)) * 0.14
    warm = np.array(lerp3((1.0, 0.78, 0.40), (1.0, 0.40, 0.55), tau), np.float32)
    img += glow[..., None] * warm[None, None, :] * (YY < yh + 2)[..., None]
    disc = sst((Rs - dist) / 2.5)
    rel = np.clip((dy / Rs + 1) * 0.5, 0, 1)
    scol = np.stack([np.ones_like(rel), 0.95 - 0.62 * rel ** 0.9, 0.72 - 0.20 * rel], -1)
    stripes_on = dy / Rs > 0.02
    per = 0.20 - 0.11 * np.clip(dy / Rs, 0, 1)
    band = (dy / Rs / np.maximum(per, 0.05) + t * 0.25) % 1.0
    gap = stripes_on & (band < 0.18 + 0.52 * np.clip(dy / Rs, 0, 1))
    disc = disc * (~gap) * (YY < yh + 1.5)
    img[:] = img * (1 - disc[..., None]) + scol * disc[..., None] * 1.25
    # anamorphic flare
    fl = np.exp(-(dy / 5.0) ** 2) * np.exp(-np.abs(dx) / 240.0) * 0.55 * (YY < yh + 2)
    img += fl[..., None] * np.array([1.0, 0.55, 0.85], np.float32)
    return sy


# =============================================================== skyline (static)
_rb = np.random.RandomState(21)
BUILD = []
for x0, x1 in ((0, 250), (520, 720)):
    x = x0
    while x < x1:
        w_ = int(_rb.randint(16, 40))
        h_ = int(_rb.randint(18, 78) * (1.0 if x0 == 0 else 0.8))
        BUILD.append((x, min(x + w_, x1), int(h_), int(_rb.randint(0, 3))))
        x += w_ + int(_rb.randint(0, 4))
WIN = []
for (bx0, bx1, bh, st) in BUILD:
    for wy in range(6, bh - 4, 7):
        for wx in range(bx0 + 3, bx1 - 3, 5):
            WIN.append((wx, wy, _rb.rand(), _rb.randint(0, 3)))
WIN_X = np.array([w[0] for w in WIN], np.int32)
WIN_Y = np.array([w[1] for w in WIN], np.int32)
WIN_R = np.array([w[2] for w in WIN], np.float32)
WIN_C = np.array([[(1.0, 0.45, 0.75), (1.0, 0.78, 0.45), (0.55, 0.80, 1.0)][w[3]] for w in WIN], np.float32)


def draw_skyline(img, p, t):
    yh, tau = int(p['yh']), p['tau']
    hz = np.array(sky_stops(tau)[0], np.float32)
    col = np.array([0.05, 0.02, 0.10], np.float32) * 0.6 + hz * 0.20
    for (bx0, bx1, bh, st) in BUILD:
        y0 = max(yh - bh, 0)
        if yh <= 0:
            continue
        img[y0:yh + 2, bx0:bx1] = col
        if st == 1:
            img[max(y0 - 10, 0):y0, bx0 + (bx1 - bx0) // 3:bx1 - (bx1 - bx0) // 3] = col
        if st == 2:
            img[max(y0 - 26, 0):y0, (bx0 + bx1) // 2:(bx0 + bx1) // 2 + 1] = col
    on = WIN_R < (tau * 0.85 + 0.03) * (0.85 + 0.15 * np.sin(t * 2 + WIN_X * 0.3))
    wy = yh - WIN_Y
    ok = on & (wy > 2) & (wy < H - 3)
    for dy in (0, 1, 2):
        for dx in (0, 1):
            img[wy[ok] + dy, WIN_X[ok] + dx] = WIN_C[ok] * (0.5 + 0.7 * tau)
    # rim light on the sun side of every tower
    return


# =============================================================== water, road, markings
# --- scene: sunset
def draw_water_road(img, p, t, sy):
    yh, tau, cur = p['yh'], p['tau'], p['cur']
    y0 = int(math.ceil(yh))
    if y0 >= H:
        return
    ys = np.arange(y0, H, dtype=np.float32)[:, None]
    xs = np.arange(W, dtype=np.float32)[None, :]
    d = np.maximum(ys - yh, 0.5)
    st = sky_stops(tau)
    # water mirrors the sky
    vr = np.clip(d / 300.0, 0, 1)
    wcol = sky_rows(vr[:, 0], tau) * np.array([0.78, 0.62, 0.90], np.float32)
    water = np.repeat(wcol[:, None, :], W, axis=1)
    rip = 0.5 + 0.5 * np.sin(2 * math.pi * (420.0 / d - t * 0.7))
    water *= (0.88 + 0.16 * rip)[..., None]
    # sun glitter path
    sun_vis = float(np.clip((p['sun_up'] + 40) / 120.0, 0, 1))
    gw = 14 + 0.55 * d
    path = np.exp(-((xs - 360.0) / gw) ** 2)
    spark = np.clip(np.sin(xs * 0.9 + 420.0 / d * 3.1 - t * 6) * np.sin(xs * 0.37 - 260.0 / d * 2.3 + t * 4.5) - 0.15, 0, 1) * 2.2
    warm = np.array(lerp3((1.0, 0.85, 0.5), (1.0, 0.45, 0.75), tau), np.float32)
    water += (path * (0.20 + 0.95 * spark) * sun_vis * np.exp(-d / 330.0))[..., None] * warm
    water += (np.exp(-d / 6.0) * 0.5)[..., None] * np.array(st[0], np.float32)[None, None, :]
    # the road
    q = d / ROW_CAR
    shift = road_shift(ys, yh, cur)
    xc = VPX + shift
    hw = ROAD_HW * PXU * q
    off = xs - xc
    inroad = np.abs(off) <= hw
    z = ZC / np.maximum(q, 0.02)
    dist = dist_at(t)
    refl = sky_rows(np.clip(d / 300.0, 0, 1)[:, 0], tau)[:, None, :] * 0.22
    asphalt = np.array([0.045, 0.028, 0.075], np.float32) + refl + (np.random.RandomState(3).rand(1, W, 1).astype(np.float32) * 0.0)
    road = np.broadcast_to(asphalt, (ys.shape[0], W, 3)).copy()
    srf = np.exp(-(off / (0.62 * hw + 8.0)) ** 2) * np.exp(-d / 420.0) * sun_vis * 0.95
    road += srf[..., None] * warm
    edge = (np.abs(np.abs(off) - 0.93 * hw) < (0.035 * hw + 0.7))
    road = np.where(edge[..., None], np.array([0.98, 0.78, 0.88], np.float32) * (0.75 - 0.35 * np.exp(-d / 40.0))[..., None], road)
    dash = ((z - dist) / 5.0) % 1.0 < 0.48
    center = (np.abs(off) < (0.028 * hw + 0.6)) & dash
    road = np.where(center[..., None], np.array([1.0, 0.86, 0.45], np.float32), road)
    # asphalt speckle that streams toward the camera
    sp = np.sin((z - dist) * 3.7 + off * 0.31) * np.sin(off * 0.113 + (z - dist) * 0.9)
    road *= (1.0 + 0.10 * sp * np.minimum(q, 1.0))[..., None]
    out = np.where(inroad[..., None], road, water)
    # haze at the horizon
    fog = np.exp(-d / 26.0)[..., None]
    out = out * (1 - 0.55 * fog) + np.array(st[0], np.float32)[None, None, :] * 0.55 * fog
    img[y0:H] = out
    return xc, hw


# =============================================================== palms, lamps, reflectors
def pal_color(z, p):
    st = sky_stops(p['tau'])
    hz = np.array(st[0], np.float32)
    haze = float(np.clip(z / 95.0, 0, 0.78))
    base = np.array([0.035, 0.012, 0.07], np.float32)
    return base * (1 - haze) + hz * 0.55 * haze


def blit(img, m, x0, y0, color, rim=None, rimc=None):
    h, w = m.shape
    X0, Y0 = max(x0, 0), max(y0, 0)
    X1, Y1 = min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0:
        return
    mm = m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32) / 255.0
    roi = img[Y0:Y1, X0:X1]
    col = np.asarray(color, np.float32)
    if col.ndim == 3:
        col = col[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    roi[:] = roi * (1 - mm[..., None]) + col * mm[..., None]
    if rim is not None:
        rr = rim[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32) / 255.0
        roi += rr[..., None] * np.asarray(rimc, np.float32)


def draw_palm(img, bx, by, s, color, rimc, lean, t, ph, sun_dir):
    Ht = 8.0 * s
    pad = 4.4 * s + abs(lean) * s * 1.6
    x0, x1 = int(bx - pad), int(bx + pad)
    y0, y1 = int(by - Ht - 3.6 * s), int(by + 3)
    if x1 < 0 or x0 >= W or y1 < 0 or y0 >= H or s < 1.2:
        return
    # clip the working canvas to the screen (plus a small margin) to keep big near palms cheap
    X0, X1, Y0, Y1 = max(x0, -8), min(x1, W + 8), max(y0, -8), min(y1, H + 8)
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
    ox, oy = -X0, -Y0
    P = lambda x, y: (int(round(x + ox)), int(round(y + oy)))
    pts = []
    for k in range(13):
        u = k / 12
        pts.append((bx + lean * s * (u ** 1.7) * 1.1, by - Ht * u))
    for k in range(12):
        w = max(1, int(s * (0.36 - 0.17 * k / 12)))
        cv2.line(m, P(*pts[k]), P(*pts[k + 1]), 255, w, cv2.LINE_8)
    cx, cy = pts[-1]
    nfr = 11
    for k in range(nfr):
        th = k * 2 * math.pi / nfr + 0.35 * math.sin(0.9 * t + ph + k * 1.3)
        Lf = s * (3.4 + 0.5 * math.sin(k * 2.1 + ph)) * (0.85 + 0.15 * math.cos(th))
        ex = math.cos(th)
        prev = (cx, cy)
        rib = []
        for j in range(1, 11):
            u = j / 10
            x = cx + ex * Lf * u
            y = cy - 0.50 * Lf * u * (0.55 + 0.45 * abs(ex)) + 0.72 * Lf * u * u * (0.35 + 0.65 * abs(ex)) + math.sin(th) * Lf * 0.10 * u
            rib.append((x, y, u))
            w = max(1, int(s * 0.12 * (1 - u * 0.7)))
            cv2.line(m, P(*prev), P(x, y), 255, w)
            prev = (x, y)
        for (x, y, u) in rib[1:]:
            ll = s * 0.62 * (1 - 0.55 * u)
            for sg in (-1, 1):
                a = math.atan2(0.72 * (1 - u), ex if abs(ex) > 0.05 else 0.05) + sg * 1.05
                cv2.line(m, P(x, y), P(x + math.cos(a) * ll * 0.8, y + abs(math.sin(a)) * ll + 0.1 * ll), 255, max(1, int(s * 0.045)))
    for sx_ in (-0.12, 0.10):
        cv2.circle(m, P(cx + sx_ * s, cy + 0.20 * s), max(1, int(0.12 * s)), 255, -1)
    k = max(2, int(s * 0.035))
    shifted = np.roll(m, -int(sun_dir) * k, axis=1)
    rim = cv2.subtract(m, shifted)
    blit(img, m, X0, Y0, color, rim, rimc)


def draw_lamp(img, bx, by, s, p):
    if s < 2:
        return
    top = (bx, by - 4.8 * s)
    cv2.line(img, (int(bx), int(by)), (int(top[0]), int(top[1])), (0.04, 0.02, 0.08), max(1, int(0.12 * s)))
    arm = (bx - np.sign(bx - 360) * 1.1 * s, top[1] - 0.15 * s)
    cv2.line(img, (int(top[0]), int(top[1])), (int(arm[0]), int(arm[1])), (0.04, 0.02, 0.08), max(1, int(0.08 * s)))
    on = p['lamps']
    if on > 0.02:
        r = max(2, int(0.20 * s))
        gl = np.zeros((int(r * 12) | 1, int(r * 12) | 1), np.float32)
        c = gl.shape[0] // 2
        cv2.circle(gl, (c, c), r, 1.0, -1)
        gl = cv2.GaussianBlur(gl, (0, 0), r * 2.4) * 3.0 + gl
        x0, y0 = int(arm[0]) - c, int(arm[1]) - c
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + gl.shape[1], W), min(y0 + gl.shape[0], H)
        if X1 > X0 and Y1 > Y0:
            img[Y0:Y1, X0:X1] += gl[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * np.array([1.0, 0.45, 0.78], np.float32) * on


def draw_roadside(img, p, t, xc_fn):
    yh, tau = p['yh'], p['tau']
    dist = dist_at(t)
    NPALM, GAP = 9, 9.0
    SPAN = NPALM * GAP
    items = []
    for side in (-1, 1):
        for i in range(NPALM):
            z = (i * GAP + (4.5 if side > 0 else 0.0) - dist) % SPAN + 2.2
            items.append((z, side, i, 'palm'))
    for i in range(5):
        z = (i * 18.0 + 6.0 - dist) % 90.0 + 2.2
        items.append((z, 1 if i % 2 else -1, i, 'lamp'))
    items.sort(key=lambda a: -a[0])
    sun_dir = 1
    for (z, side, i, kind) in items:
        d = ZC * ROW_CAR / z
        if p['yh'] + d > H + 400:
            continue
        pxu = PXU * d / ROW_CAR
        by = yh + d
        bx = VPX + road_shift(by, yh, p['cur']) + side * (ROAD_HW + (2.4 if kind == 'palm' else 0.8)) * pxu + (0.5 + 0.5 * math.sin(i * 7.1)) * (0.8 if kind == 'palm' else 0) * pxu * side
        sd = 1 if bx < VPX else -1
        if kind == 'palm':
            col = pal_color(z, p)
            warm = np.array(lerp3((1.0, 0.66, 0.28), (1.0, 0.30, 0.68), tau), np.float32) * (0.9 * float(np.clip(p['sun_up'] / 100.0 + 0.7, 0.35, 1.0)))
            draw_palm(img, bx, by, pxu, col, warm, -side * (0.35 + 0.35 * math.sin(i * 3.3)), t, i * 1.9 + side, sd)
        else:
            draw_lamp(img, bx, by, pxu, p)
    # reflectors on the road edge, streaming past
    for side in (-1, 1):
        for i in range(24):
            z = (i * 4.0 - dist) % 96.0 + 2.5
            d = ZC * ROW_CAR / z
            pxu = PXU * d / ROW_CAR
            by = yh + d
            if by > H:
                continue
            bx = VPX + road_shift(by, yh, p['cur']) + side * ROAD_HW * 1.05 * pxu
            r = max(1, int(0.07 * pxu))
            cv2.circle(img, (int(bx), int(by - 0.12 * pxu)), r, (1.0, 0.35, 0.55), -1)


# =============================================================== flamingos
def draw_flamingo(img, x, y, sc, ph, flip=1):
    m = np.zeros((int(120 * sc) + 8, int(190 * sc) + 8), np.uint8)
    ox, oy = int(95 * sc) + 4, int(60 * sc) + 4
    P = lambda a, b: (int(round(ox + flip * a * sc)), int(round(oy + b * sc)))
    fl = math.sin(ph)
    body = np.zeros_like(m)
    cv2.ellipse(body, P(0, 0), (int(26 * sc), int(10 * sc)), -8 * flip, 0, 360, 255, -1)
    neck = [(-22, -2), (-36, -4), (-46, -16), (-52, -30), (-60, -28)]
    for k in range(4):
        cv2.line(body, P(*neck[k]), P(*neck[k + 1]), 255, max(1, int(5.5 * sc)))
    cv2.circle(body, P(-60, -28), max(1, int(5.5 * sc)), 255, -1)
    cv2.line(body, P(24, 2), P(80, 8 + 5 * fl), 255, max(1, int(2.4 * sc)))
    cv2.line(body, P(22, 5), P(74, 15 + 5 * fl), 255, max(1, int(2.4 * sc)))
    wing = np.zeros_like(m)
    for (dxw, ddy, sg) in ((0, 0, 1),):
        a = math.radians(66 * fl)
        L = 58 * sc
        root = (4, -6)
        tip = (root[0] - 12 + 10 * math.cos(a), root[1] - 56 * math.sin(a) * 0.9)
        mid = (root[0] + 22, root[1] - 18 * math.sin(a))
        poly = np.array([P(root[0] - 14, root[1]), P(root[0] + 20, root[1] + 2), P(*mid), P(*tip)], np.int32)
        cv2.fillPoly(wing, [poly], 255)
        poly2 = np.array([P(root[0] - 10, root[1] + 2), P(root[0] + 14, root[1] + 4), P(root[0] + 4, root[1] + 36 * math.sin(a) * 0.0 + 22 + 26 * (-fl)), P(root[0] - 30, root[1] + 14 * (-fl) + 6)], np.int32)
        cv2.fillPoly(wing, [poly2], 255)
    beak = np.zeros_like(m)
    cv2.fillPoly(beak, [np.array([P(-64, -29), P(-74, -22), P(-63, -24)], np.int32)], 255)
    pink = np.array([1.0, 0.52, 0.72], np.float32)
    blit(img, body, int(x - ox), int(y - oy), pink)
    blit(img, wing, int(x - ox), int(y - oy), pink * 1.12)
    blit(img, beak, int(x - ox), int(y - oy), (0.15, 0.04, 0.12))


FLOCKS = [dict(t0=3.2, x0=860, y0=118, vx=-70, n=3, spread=(46, 22), sc=1.35), dict(t0=6.0, x0=-120, y0=170, vx=60, n=2, spread=(52, 18), sc=1.1),
          dict(t0=9.2, x0=880, y0=205, vx=-62, n=3, spread=(50, 20), sc=1.2)]


def draw_flocks(img, p, t):
    for fk in FLOCKS:
        if t < fk['t0']:
            continue
        for k in range(fk['n']):
            x = fk['x0'] + fk['vx'] * (t - fk['t0']) + k * fk['spread'][0] * (1 if fk['vx'] < 0 else -1) * 0.9
            y = fk['y0'] + k * fk['spread'][1] + 7 * math.sin(1.1 * t + k)
            y += p['yh'] - 300
            if -120 < x < W + 120 and y < p['yh'] - 20:
                draw_flamingo(img, x, y, fk['sc'] * (1 - 0.1 * k), 2 * math.pi * 1.7 * t + k * 0.9, -1 if fk['vx'] < 0 else 1)


# =============================================================== the car
def poly(m, pts, cx, cy, sc, val=255):
    a = np.array([[cx + x * sc, cy + y * sc] for x, y in pts], np.float32)
    cv2.fillPoly(m, [np.round(a).astype(np.int32)], val)


# --- scene: neon
def draw_car(img, p, t, cx, cy, sc, brake):
    if sc < 0.05:
        return
    tau = p['tau']
    pad = int(260 * sc)
    x0, y0 = int(cx - pad), int(cy - 200 * sc)
    wd, ht = 2 * pad, int(250 * sc)
    if wd < 4 or ht < 4:
        return
    glow = np.zeros((ht, wd), np.float32)
    ccx, ccy = pad, int(200 * sc)
    # underglow on the road
    ug = np.zeros_like(glow)
    cv2.ellipse(ug, (ccx, ccy), (int(150 * sc), int(17 * sc)), 0, 0, 360, 1.0, -1)
    ug = cv2.GaussianBlur(ug, (0, 0), max(1.0, 11 * sc))
    ugc = np.array(lerp3((0.9, 0.35, 0.6), (1.0, 0.15, 0.75), tau), np.float32)
    amt = 0.45 + 0.9 * p['lamps']
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + wd, W), min(y0 + ht, H)
    if X1 <= X0 or Y1 <= Y0:
        return
    img[Y0:Y1, X0:X1] += ug[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * ugc * amt * 1.2
    body = np.zeros((ht, wd), np.uint8)
    glass = np.zeros_like(body)
    tail = np.zeros_like(body)
    tires = np.zeros_like(body)
    rimm = np.zeros_like(body)
    bx, by = ccx, ccy
    poly(tires, [(-128, -58), (-92, -58), (-92, 0), (-128, 0)], bx, by, sc)
    poly(tires, [(92, -58), (128, -58), (128, 0), (92, 0)], bx, by, sc)
    poly(body, [(-122, -24), (-126, -58), (-118, -86), (-88, -98), (-60, -102), (60, -102), (88, -98), (118, -86), (126, -58), (122, -24), (100, -6), (-100, -6)], bx, by, sc)
    poly(body, [(-112, -86), (-72, -106), (72, -106), (112, -86)], bx, by, sc)
    poly(body, [(-70, -104), (-58, -142), (-44, -158), (44, -158), (58, -142), (70, -104)], bx, by, sc)
    poly(body, [(-106, -128), (106, -128), (106, -118), (-106, -118)], bx, by, sc)
    poly(body, [(-110, -132), (-102, -132), (-102, -104), (-110, -104)], bx, by, sc)
    poly(body, [(102, -132), (110, -132), (110, -104), (102, -104)], bx, by, sc)
    poly(glass, [(-54, -108), (-43, -150), (43, -150), (54, -108)], bx, by, sc)
    poly(tail, [(-112, -74), (-68, -80), (-68, -69), (-112, -62)], bx, by, sc)
    poly(tail, [(112, -74), (68, -80), (68, -69), (112, -62)], bx, by, sc)
    poly(tail, [(-68, -76), (68, -76), (68, -71), (-68, -71)], bx, by, sc)
    poly(tail, [(-30, -124), (30, -124), (30, -120), (-30, -120)], bx, by, sc)
    hz = np.array(sky_stops(tau)[0], np.float32)
    warm = np.array(lerp3((1.0, 0.66, 0.30), (1.0, 0.35, 0.75), tau), np.float32)
    blit(img, tires, x0, y0, (0.02, 0.01, 0.04))
    # body: dark metallic with a magenta bounce from the road
    yy_ = np.linspace(0, 1, ht, dtype=np.float32)[:, None, None]
    bcol = np.array([0.05, 0.02, 0.09], np.float32)[None, None, :] + np.array([0.30, 0.05, 0.26], np.float32) * (np.clip((yy_ - 0.55) / 0.45, 0, 1) ** 1.3) * (0.5 + 0.7 * tau)
    blit(img, body, x0, y0, bcol[:, :1, :] * np.ones((ht, wd, 3), np.float32))
    blit(img, glass, x0, y0, hz * 0.55 + np.array([0.10, 0.02, 0.14], np.float32))
    # sun rim on every upper edge
    edge = cv2.subtract(body, np.roll(body, int(2 * sc) + 1, axis=0))
    blit(img, np.zeros_like(body), x0, y0, (0, 0, 0), edge, warm * 0.95)
    # glass reflection streak
    st_ = np.zeros_like(body)
    cv2.line(st_, (bx - int(30 * sc), by - int(146 * sc)), (bx - int(8 * sc), by - int(110 * sc)), 255, max(1, int(5 * sc)))
    st_ = cv2.bitwise_and(st_, glass)
    blit(img, np.zeros_like(body), x0, y0, (0, 0, 0), st_, warm * 0.6)
    # tail lights with glow
    tl = tail.astype(np.float32) / 255
    tg = cv2.GaussianBlur(tl, (0, 0), max(1.0, 9 * sc))
    tcol = np.array([1.0, 0.10, 0.28], np.float32) * (1.0 + 0.9 * brake)
    roi_t = tl[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    roi_g = tg[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    img[Y0:Y1, X0:X1] += roi_t * tcol * 1.5 + roi_g * tcol * 1.1 * (1.0 + 0.6 * brake)
    # exhaust pops
    pop = max(math.exp(-((t - 5.35) / 0.05) ** 2), math.exp(-((t - 9.40) / 0.05) ** 2), math.exp(-((t - 12.55) / 0.05) ** 2))
    if pop > 0.05:
        for ex_ in (-34, 34):
            fx = np.zeros((ht, wd), np.uint8)
            cv2.fillPoly(fx, [np.round(np.array([[bx + (ex_ - 6) * sc, by - 14 * sc], [bx + (ex_ + 6) * sc, by - 14 * sc], [bx + ex_ * sc, by + (22 + 26 * pop) * sc]])).astype(np.int32)], 255)
            fg = cv2.GaussianBlur(fx.astype(np.float32) / 255, (0, 0), max(1.0, 5 * sc))
            img[Y0:Y1, X0:X1] += (fg[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * np.array([1.0, 0.65, 0.25], np.float32) * 1.4 * pop)
    # road reflection of the lights under the car
    refl = np.zeros((ht, wd), np.float32)
    cv2.rectangle(refl, (bx - int(112 * sc), by + int(2 * sc)), (bx + int(112 * sc), by + int(30 * sc)), 1.0, -1)
    refl = cv2.GaussianBlur(refl, (0, 0), max(1.0, 9 * sc)) * (0.5 + 0.5 * brake)
    img[Y0:Y1, X0:X1] += refl[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * np.array([1.0, 0.18, 0.40], np.float32) * 0.45


# =============================================================== minimap (the little GTA-style corner map)
def draw_minimap(img, p, t):
    cx, cy, r = 92, H - 96, 58
    m = np.zeros((H, W), np.uint8)
    cv2.circle(m, (cx, cy), r, 255, -1)
    layer = np.zeros((H, W, 3), np.float32)
    layer[:] = (0.04, 0.025, 0.08)
    dist = dist_at(t)
    ang = -p['cur'] * 0.5
    for k in range(-3, 4):
        yy_ = cy + (k * 36 + (dist * 4.0) % 36)
        cv2.line(layer, (cx - r, int(yy_)), (cx + r, int(yy_)), (0.30, 0.10, 0.22), 1)
    cv2.line(layer, (cx + int(math.sin(ang) * 0), cy - r), (cx + int(math.sin(ang) * 30), cy + r), (0.95, 0.55, 0.80), 5)
    cv2.line(layer, (cx - r, cy - 22), (cx + r, cy - 22), (0.30, 0.10, 0.22), 3)
    mm = (m.astype(np.float32) / 255)[..., None]
    img[:] = img * (1 - 0.9 * mm) + layer * 0.9 * mm
    ring = np.zeros((H, W), np.uint8)
    cv2.circle(ring, (cx, cy), r, 255, 2)
    img += (ring.astype(np.float32) / 255)[..., None] * np.array([1.0, 0.45, 0.72], np.float32)
    arrow = np.array([[cx, cy - 12], [cx - 8, cy + 9], [cx, cy + 4], [cx + 8, cy + 9]], np.int32)
    cv2.fillPoly(img, [arrow], (1.0, 0.92, 0.95))
    cv2.circle(img, (cx, cy - r - 8), 0, (1, 1, 1), -1)


# =============================================================== frame
def render(t, preview_fast=False):
    p = params(t)
    img = np.zeros((H, W, 3), np.float32)
    sy = draw_sky(img, p, t)
    draw_flocks(img, p, t)
    draw_skyline(img, p, t)
    draw_water_road(img, p, t, sy)
    draw_roadside(img, p, t, None)
    # car
    q = 1.0 / (1.0 + p['car_ahead'] / ZC * 1.0)
    row = ROW_CAR * q
    car_y = p['yh'] + row + 1900.0 * p['car_in'] * 0
    car_y += 520 * p['car_in']
    sway = 12 * math.sin(0.37 * t + 0.5) * q
    car_x = VPX + float(road_shift(p['yh'] + row, p['yh'], p['cur'])) + sway
    bob = 2.2 * math.sin(2 * math.pi * 1.3 * t) * q + 1.2 * math.sin(2 * math.pi * 3.1 * t) * q
    brake = max(math.exp(-((t - 12.4) / 0.35) ** 2), 0.0) * 0.9 + 0.5 * float(sst((t - 16.0) / 0.4)) * (1 - float(sst((t - 17.0) / 0.5)))
    draw_car(img, p, t, car_x, car_y + bob, q * 1.35, brake)
    draw_minimap(img, p, t)
    # camera shake
    sh = 0.9 * float(sst((t - 1.4) / 1.0)) * speed_at(t) / 26.0
    dx, dy = sh * math.sin(t * 37.0), sh * math.sin(t * 29.0 + 1.0)
    img = cv2.warpAffine(img, np.array([[1, 0, dx], [0, 1, dy]], np.float32), (W, H), borderMode=cv2.BORDER_REPLICATE)
    img = 1.0 - np.exp(-1.9 * np.clip(img, 0, 4.0))
    # ---- to characters
    Yl = 0.55 * img.max(axis=2) + 0.45 * (0.30 * img[..., 0] + 0.55 * img[..., 1] + 0.15 * img[..., 2])
    cY = cv2.resize(Yl, (C, R), interpolation=cv2.INTER_AREA)
    cRGB = cv2.resize(img, (C, R), interpolation=cv2.INTER_AREA)
    Lb = cv2.GaussianBlur(cY, (0, 0), 1.2 if preview_fast else 2.0)
    L = np.clip(np.maximum(cY + 0.55 * (cY - Lb), 0) ** 0.85 * 1.15, 0, 1.4)
    # title
    flash = 0.0
    lt = np.zeros((R, C), np.float32)
    scr = np.zeros((R, C), bool)
    cw_ = np.zeros((R, C), np.float32)
    if t > T_TITLE:
        tl = T_TITLE + 0.15 + 1.0 * (0.5 * np.arange(C)[None, :] / C + 0.5 * rnd)
        cl = COV_TITLE * float(sst((t - T_TITLE) / 0.3))
        locked = t >= tl
        fl = np.exp(-np.maximum(t - tl, 0) / 0.3) * locked
        lt = np.where(locked, np.clip(cl * (1.05 + 0.5 * fl), 0, 1.3), 0).astype(np.float32)
        scr = (cl > 0.2) & ~locked
        cw_ = np.clip(cl * 1.5, 0, 1)
        dimc = cv2.dilate(cl, np.ones((3, 5), np.uint8))
        L = L * (1 - 0.80 * np.clip(dimc * 1.6, 0, 1))
        cRGB = cRGB * (1 - 0.75 * np.clip(dimc * 1.6, 0, 1))[..., None]
    L = np.maximum(L, lt)
    idx = idx_density(np.clip(L, 0, 1.4), t)
    idx = np.where(scr, idx_random(t, 18), idx)
    L = np.where(scr, 0.95, L)
    cRGBs = cv2.GaussianBlur(cRGB, (0, 0), 0.8 if preview_fast else 1.2)
    mx = np.maximum(cRGBs.max(axis=2, keepdims=True), 0.10)
    chroma = np.clip(cRGBs / mx, 0, 1) ** 1.35
    bright = np.clip(0.30 + 1.05 * L, 0, 1.25)[..., None]
    rgb = chroma * bright
    gt = np.linspace(0, 1, R)[:, None]
    tcol = np.stack([np.ones((R, C)), 0.95 - 0.55 * np.clip((gt - 0.15) / 0.5, 0, 1) * np.ones((1, C)), 0.70 - 0.05 * np.clip((gt - 0.15) / 0.5, 0, 1) * np.ones((1, C))], -1).astype(np.float32)
    rgb = rgb * (1 - cw_[..., None]) + cw_[..., None] * tcol * np.clip(L, 0, 1.2)[..., None]
    main = glyph_layer(idx, np.clip(rgb, 0, 1.2).astype(np.float32))
    # subtitle typed under the title
    if t > T_TITLE + 1.3:
        k = min(len(SUB), int((t - T_TITLE - 1.3) / 0.06) + 1)
        y0, x0 = 40 * CH, (W - 12 * len(SUB)) // 2
        main[y0:y0 + 22, x0:x0 + 12 * k] += SUB_SPR[:, :12 * k, None] * np.array([1.0, 0.70, 0.82], np.float32)
    # bloom, scanlines, chromatic split
    h2 = cv2.resize(main, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    h4 = cv2.resize(h2, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    bl = 0.16 * up(cv2.GaussianBlur(h2, (0, 0), 1.5 if preview_fast else 2.0)) + 0.22 * up(cv2.GaussianBlur(h2, (0, 0), 4.0 if preview_fast else 7.0)) + 0.30 * up(cv2.GaussianBlur(h4, (0, 0), 6.0 if preview_fast else 10.0))
    out = 1.0 - (1.0 - np.clip(main, 0, 1)) * (1.0 - np.clip(bl, 0, 0.9))
    out *= (0.96 + 0.04 * np.cos(np.arange(H) * 2 * math.pi / 3.0))[:, None, None].astype(np.float32)
    vig = 1 - 0.35 * (((XX - 360) / 420) ** 2 + ((YY - 330) / 480) ** 2)
    out *= np.clip(vig, 0.5, 1)[..., None]
    fade = float(sst(t / 0.35)) * (1 - float(sst((t - 19.55) / 0.45)))
    out *= fade
    pil = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    # in-game clock and radio pop-up
    cm = int(p['clock'])
    d.text((20, 18), '%d:%02d PM' % (6 + (cm - 360) // 60, (cm - 360) % 60), font=fnt_hud, fill=(255, 150, 185))
    if 1.2 < t < 4.6:
        a = float(sst((t - 1.2) / 0.3)) * (1 - float(sst((t - 4.2) / 0.4)))
        l1, l2 = '~ NEON COAST FM  98.6', 'Aria Velvet - Sunset Drive'
        n1, n2 = min(len(l1), int((t - 1.3) / 0.035) + 1), min(len(l2), int((t - 1.9) / 0.035) + 1)
        d.text((20, 42), l1[:n1], font=fnt_hud, fill=tuple(int(c * a) for c in (255, 190, 210)))
        d.text((20, 58), l2[:max(n2, 0)], font=fnt_hud, fill=tuple(int(c * a) for c in (200, 120, 155)))
    S = dict(speed=speed_at(t) * 2.6, tau=p['tau'], clock=cm)
    return np.asarray(pil), int((idx > 0).sum()), S


fnt_hud = ImageFont.truetype(F_MONO, 13)
rnd = rnd  # shared per-cell randomness from the glyph helpers
COV_TITLE = text_cov(['OCEAN', 'DRIVE'], 132, 150, 140)
T_TITLE = 16.6
SUB = 'neon coast  .  summer 1986'
_si = Image.new('L', (12 * len(SUB), 22), 0)
_sd = ImageDraw.Draw(_si)
for _j, _ch in enumerate(SUB):
    _sd.text((_j * 12 + 6, 17), _ch, font=ImageFont.truetype(F_MONOB, 20), fill=255, anchor='ms')
SUB_SPR = np.asarray(_si, np.float32) / 255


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
SCENES = [(0.0, 'tilt'), (2.6, 'drive'), (8.0, 'sunset'), (13.0, 'neon'), (16.0, 'title')]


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
    pairs(749, [('speed', '%d mph' % S['speed']), ('sky', '%.2f' % S['tau']), ('radio', '98.6')])
    pairs(767, [('glyphs', format(nrays, ',')), ('scene', names[cur])])
    d.text((24, 798 - oy), '$', font=fnt_s, fill=dim, anchor='lm')
    d.text((40, 798 - oy), 'py ocean_drive.py', font=fnt_s, fill=(215, 205, 212), anchor='lm')
    d.text((696, 798 - oy), 'running · 60 fps', font=fnt_s, fill=(128, 118, 126), anchor='rm')
    d.line((22, 808 - oy, 698, 808 - oy), fill=(30, 24, 30), width=1)
    return np.concatenate([np.asarray(im), crop], 0)


fnt_t = ImageFont.truetype(F_MONO, 13)


def frame_image(fi, preview_fast=False):
    t = fi / FPS
    art, nrays, S = render(t, preview_fast=preview_fast)
    pil = Image.fromarray(art)
    d = ImageDraw.Draw(pil)
    d.ellipse((593, 26, 601, 34), fill=(255, 96, 140))
    d.text((612, 30), 't %05.2fs' % t, font=fnt_t, fill=(225, 115, 150), anchor='lm')
    return np.concatenate([np.asarray(pil), panel(t, fi, nrays, S)], 0)


# --- scene: title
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
            Image.fromarray(frame_image(int(round(t * FPS)))).save(f'stills/drive_{t:05.2f}.png')
    else:
        f0, f1 = a.range if a.range else (0, int(round(DUR * FPS)))
        run_video(a.out or 'ocean_drive_ascii.mp4', f0, f1)
