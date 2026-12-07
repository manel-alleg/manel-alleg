import numpy as np, cv2, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = "/root/.claude/uploads/11c513f2-74af-5196-b0c8-044102499581/9702da6c-1796675784953504.mov"
LOGO = "/root/.claude/uploads/11c513f2-74af-5196-b0c8-044102499581/42279233-image.png"
FD = "/tmp/claude-0/s/245712416266/scratchpad/fonts/"
W, H, FPS = 1080, 1920, 24
TOTAL = 61.0
PREVIEW = len(sys.argv) > 1 and sys.argv[1] == 'preview'
OUT = sys.argv[2] if len(sys.argv) > 2 else "video.mp4"

# ---------------------------------------------------------------- source, graded by ffmpeg
GRADE = ("eq=contrast=1.07:saturation=1.10:gamma=0.98,"
         "colorbalance=rs=-0.03:bs=0.04:rm=0.03:bm=-0.02:rh=0.05:gh=0.01:bh=-0.06,"
         "curves=all='0/0.025 0.25/0.225 0.5/0.5 0.78/0.79 1/0.955',"
         "unsharp=5:5:0.45")
sw, sh = 720, 1280
p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", GRADE, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                   capture_output=True)
FR = np.frombuffer(p.stdout, np.uint8).reshape(-1, sh, sw, 3)
NF = len(FR)
print("frames", NF, file=sys.stderr)

def src_frame(ts):
    """frame-blended fetch at fractional source time"""
    x = ts * FPS
    a = int(np.clip(math.floor(x), 0, NF - 1)); b = min(a + 1, NF - 1); w = x - math.floor(x)
    if w < 0.08 or a == b: return FR[a]
    if w > 0.92: return FR[b]
    return cv2.addWeighted(FR[a], 1 - w, FR[b], w, 0)

def place_frame(img, zoom=1.0, dx=0.0, dy=0.0):
    s = W / sw * zoom
    M = np.float32([[s, 0, W / 2 - s * sw / 2 + dx], [0, s, H / 2 - s * sh / 2 + dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def eout(x): x = np.clip(x, 0, 1); return 1 - (1 - x) ** 3
def ramp(t, a, b): return float(np.clip((t - a) / (b - a), 0, 1)) if b > a else float(t >= a)

# ---------------------------------------------------------------- timeline
# (name, out_start, out_end, src_start, src_end, zoom0, zoom1, dx_drift)
SEG = [
    ("intro", 0.0, 3.6, None, None, 1, 1, 0),
    ("facade", 3.6, 8.6, 0.0, 5.0, 1.10, 1.02, 0),
    ("welcome", 8.6, 12.0, 5.0, 8.4, 1.04, 1.10, -10),
    ("slide1", 12.0, 15.2, 8.4, 9.3, 1.12, 1.08, 0),
    ("chef", 15.2, 18.95, 9.3, 11.4, 1.08, 1.02, 0),
    ("pottery", 18.95, 20.85, 11.4, 13.3, 1.04, 1.10, 0),
    ("buffet", 20.85, 33.05, 13.3, 25.5, 1.03, 1.09, 8),
    ("montage", 33.05, 40.25, 25.5, 32.7, 1.05, 1.05, 0),
    ("slide2", 40.25, 43.25, 32.7, 33.3, 1.12, 1.08, 0),
    ("dining", 43.25, 46.95, 33.3, 36.4, 1.06, 1.02, 0),
    ("terrace", 46.95, 54.4, 36.4, 43.85, 1.02, 1.10, 0),
    ("end", 54.4, 61.0, 43.0, 43.85, 1.16, 1.10, 0),
]

# ---------------------------------------------------------------- typography
def F(name, size): return ImageFont.truetype(FD + name, size)
GOLD = (214, 178, 108); GOLD_L = (240, 214, 155); IVORY = (247, 239, 226)

def text_img(txt, font, fill, track=0, shadow=True):
    # letter-spaced rendering at 2x for crisp AA
    sc = 2
    f2 = ImageFont.truetype(font.path, font.size * sc)
    widths = [f2.getlength(c) for c in txt]
    tw = int(sum(widths) + track * sc * (len(txt) - 1)) + 20 * sc
    asc, desc = f2.getmetrics(); th = asc + desc + 20 * sc
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 10 * sc
    for c, w in zip(txt, widths):
        d.text((x, 10 * sc), c, font=f2, fill=fill + (255,)); x += w + track * sc
    im = im.resize((tw // sc, th // sc), Image.LANCZOS)
    if shadow:
        a = np.array(im)[..., 3]
        sh_ = Image.fromarray(a).filter(ImageFilter.GaussianBlur(7))
        base = Image.new("RGBA", im.size, (0, 0, 0, 0))
        base.putalpha(sh_.point(lambda v: int(v * 0.55)))
        im = Image.alpha_composite(base, im)
    return np.array(im)

def rule_img(w, col=GOLD):
    im = Image.new("RGBA", (w + 40, 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([(20, 12), (w + 20, 12)], fill=col + (230,), width=2)
    cx = (w + 40) // 2
    d.polygon([(cx, 4), (cx + 8, 12), (cx, 20), (cx - 8, 12)], fill=col + (255,))
    return np.array(im)

class El:
    def __init__(self, img, cy, t0, t1, delay=0.0, kind="rise", cx=None):
        self.img = img; self.cy = cy; self.t0 = t0 + delay; self.t1 = t1; self.kind = kind
        self.cx = W // 2 if cx is None else cx

def lower_third(t0, t1, kicker=None, head=None, ital=None, cy=1430, size=96):
    els = []; y = cy
    if kicker:
        els.append(El(text_img(kicker, F("montserrat-500-normal.ttf", 27), GOLD_L, track=9), y, t0, t1, 0.0, "track")); y += 62
    if head:
        els.append(El(text_img(head, F("cormorant-500-normal.ttf", size), IVORY, track=1), y + 18, t0, t1, 0.18)); y += int(size * 1.0)
    if ital:
        els.append(El(text_img(ital, F("cormorant-500-italic.ttf", int(size * 0.92)), GOLD_L, track=1), y + 18, t0, t1, 0.36)); y += int(size * 1.0)
    els.append(El(rule_img(220), y + 30, t0, t1, 0.55, "line"))
    return els

# ---------------------------------------------------------------- arch frame (Moorish arabesque)
def arch_img(w=820, h=1240, col=GOLD):
    sc = 2; im = Image.new("RGBA", (w * sc, h * sc), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def arch(inset, width, star=False):
        L, R = inset, w * sc - inset; B = h * sc - inset; top = inset + 70 * sc
        cx = (L + R) / 2; rx = (R - L) / 2; e = 0.28 * rx; Rr = rx + e
        ta = math.acos(-e / Rr); spring = top + Rr * math.sin(ta)
        left = [(cx + e + Rr * math.cos(th), spring - Rr * math.sin(th)) for th in np.linspace(math.pi + 0.10, ta, 120)]
        right = [(2 * cx - x, y) for (x, y) in reversed(left)]
        path = [(left[0][0], B)] + left + right[1:] + [(right[-1][0], B)]
        d.line(path, fill=col + (235,), width=width * sc, joint="curve")
        return cx, top
    cx, top = arch(14 * sc, 2)
    arch(34 * sc, 1)
    cy = top - 34 * sc
    for k in range(8):
        a = k * math.pi / 4; rr = (20 if k % 2 == 0 else 11) * sc
        d.line([(cx, cy), (cx + rr * math.cos(a), cy + rr * math.sin(a))], fill=col + (230,), width=2 * sc)
    d.ellipse([cx - 5 * sc, cy - 5 * sc, cx + 5 * sc, cy + 5 * sc], fill=col + (255,))
    d.line([(cx, cy + 22 * sc), (cx, top - 2 * sc)], fill=col + (200,), width=1 * sc)
    im = im.resize((w, h), Image.LANCZOS)
    return np.array(im)

ARCH = arch_img()

# ---------------------------------------------------------------- gold logo from white-alpha logo
def gold_logo(size):
    lg = Image.open(LOGO).convert("RGBA")
    a = np.array(lg)[..., 3]
    ys, xs = np.where(a > 8); a = a[ys.min() - 4: ys.max() + 4, xs.min() - 4: xs.max() + 4]
    h0, w0 = a.shape; s = size / w0
    a = cv2.resize(a, (size, int(h0 * s)), interpolation=cv2.INTER_AREA)
    hh, ww = a.shape
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    g = (yy / hh * 0.8 + xx / ww * 0.2)
    band = 0.5 + 0.5 * np.cos(g * 2 * np.pi * 1.6)
    c0 = np.array([150, 108, 45], np.float32); c1 = np.array([246, 222, 160], np.float32)
    rgb = c0 + (c1 - c0) * band[..., None] ** 1.3
    rgb += np.random.default_rng(1).normal(0, 6, rgb.shape)
    out = np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)
    return out
LOGO_BIG = gold_logo(620)
LOGO_END = gold_logo(470)

# ---------------------------------------------------------------- overlays schedule
ELS = []
# intro
ELS.append(El(LOGO_BIG, 900, 0.5, 3.55, 0, "logo"))
ELS.append(El(text_img("ALGER", F("montserrat-300-normal.ttf", 26), GOLD_L, track=16), 1330, 1.7, 3.5, 0, "track"))
# facade
ELS += lower_third(4.5, 8.4, "DAR LALA FATMA", "Une maison", "arabesque")
# welcome
ELS += lower_third(9.0, 11.85, None, "Entrez.", "Le temps ralentit.")
# slide 1 (inside arch)
ELS.append(El(ARCH, 960, 12.1, 15.05, 0, "arch"))
ELS.append(El(text_img("CHAQUE JEUDI SOIR", F("montserrat-500-normal.ttf", 30), GOLD_L, track=10), 760, 12.4, 15.0, 0, "track"))
ELS.append(El(rule_img(160), 820, 12.5, 15.0, 0.2, "line"))
ELS.append(El(text_img("Le Buffet", F("cormorant-600-normal.ttf", 150), IVORY, track=2), 960, 12.5, 15.0, 0.35))
ELS.append(El(text_img("du milieu de semaine", F("cormorant-500-italic.ttf", 78), GOLD_L), 1085, 12.5, 15.0, 0.6))
# chef
ELS += lower_third(15.6, 18.8, "LE CHEF", "Le feu,", "le geste, le goût.")
# buffet
ELS += lower_third(21.3, 25.6, "CHAQUE SEMAINE", "Un buffet", "jamais le même.")
ELS += lower_third(26.6, 31.4, "SAVEURS DU TERROIR", "La générosité", "se partage.")
# montage — rhythmic words on beat
BEAT = 0.75
for k, wd in enumerate(["Goûtez.", "Savourez.", "Revenez."]):
    tb = 34.1 + k * 2 * BEAT
    ELS.append(El(text_img(wd, F("cormorant-500-italic.ttf", 118 if k < 2 else 128), IVORY if k < 2 else GOLD_L), 1340 + k * 120, tb, 39.3, 0))
# slide 2
ELS.append(El(ARCH, 960, 40.35, 43.1, 0, "arch"))
ELS.append(El(text_img("LE JEUDI", F("montserrat-500-normal.ttf", 30), GOLD_L, track=12), 760, 40.6, 43.05, 0, "track"))
ELS.append(El(rule_img(160), 820, 40.7, 43.05, 0.2, "line"))
ELS.append(El(text_img("Changez", F("cormorant-600-normal.ttf", 132), IVORY, track=2), 950, 40.7, 43.05, 0.3))
ELS.append(El(text_img("d'ambiance.", F("cormorant-500-italic.ttf", 112), GOLD_L), 1070, 40.7, 43.05, 0.55))
# dining
ELS += lower_third(43.7, 46.8, "L'ART DE RECEVOIR", "Une table,", "des retrouvailles.")
# terrace
ELS += lower_third(47.6, 53.9, "LA TERRASSE", "Sous le ciel", "d'Alger.", cy=1400)
# end card
ELS.append(El(ARCH, 960, 54.6, 61.0, 0, "arch"))
ELS.append(El(LOGO_END, 760, 54.9, 61.0, 0, "logo"))
ELS.append(El(text_img("LE BUFFET DU JEUDI SOIR", F("montserrat-500-normal.ttf", 31), GOLD_L, track=9), 1080, 55.8, 61.0, 0, "track"))
ELS.append(El(rule_img(260), 1140, 56.0, 61.0, 0.1, "line"))
ELS.append(El(text_img("Une adresse pas comme les autres", F("cormorant-500-italic.ttf", 58), IVORY), 1210, 56.2, 61.0, 0))
ELS.append(El(text_img("Rue Mohamed Boudraa · Pins Maritimes", F("montserrat-300-normal.ttf", 28), IVORY, track=2), 1345, 56.9, 61.0, 0))
ELS.append(El(text_img("Mohammadia — Alger", F("montserrat-300-normal.ttf", 28), IVORY, track=2), 1392, 57.1, 61.0, 0))
ELS.append(El(text_img("RÉSERVEZ VOTRE TABLE", F("montserrat-500-normal.ttf", 30), GOLD, track=10), 1490, 57.8, 61.0, 0, "track"))

# ---------------------------------------------------------------- compositing helpers
def blend(dst, img, x0, y0, alpha=1.0):
    h, w = img.shape[:2]
    x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(W, x0 + w), min(H, y0 + h)
    if x2 <= x1 or y2 <= y1 or alpha <= 0.003: return
    sub = img[y1 - y0:y2 - y0, x1 - x0:x2 - x0]
    a = sub[..., 3:4].astype(np.float32) / 255 * alpha
    reg = dst[y1:y2, x1:x2]
    dst[y1:y2, x1:x2] = reg * (1 - a) + sub[..., :3] * a

def draw_el(dst, e, t):
    if t < e.t0 - 0.01 or t > e.t1 + 0.6: return
    ain = ramp(t, e.t0, e.t0 + (0.9 if e.kind in ("logo", "arch") else 0.65))
    aout = 1 - ramp(t, e.t1 - 0.45, e.t1)
    a = eout(ain) * ease(aout)
    if a <= 0: return
    img = e.img; h, w = img.shape[:2]
    dy = (1 - eout(ain)) * 34 - (1 - ease(aout)) * 14
    if e.kind == "rise":
        blur = (1 - eout(ain)) * 9
        if blur > 0.6:
            img = cv2.GaussianBlur(img, (0, 0), blur)
    elif e.kind == "track":
        # letter-spacing breathing: horizontal stretch from 1.12 -> 1.0
        s = 1 + 0.12 * (1 - eout(ain)) + 0.025 * ramp(t, e.t0, e.t1)
        img = cv2.resize(img, (int(w * s), h), interpolation=cv2.INTER_AREA); dy *= 0.4
    elif e.kind == "line":
        k = eout(ramp(t, e.t0, e.t0 + 0.9)); cw = max(2, int(w * k))
        x0 = (w - cw) // 2; img = img[:, x0:x0 + cw]; dy = 0
    elif e.kind == "logo":
        s = 0.94 + 0.06 * eout(ramp(t, e.t0, e.t0 + 2.2)) + 0.02 * ramp(t, e.t0 + 2.2, e.t1)
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        blur = (1 - eout(ain)) * 14
        if blur > 0.6: img = cv2.GaussianBlur(img, (0, 0), blur)
        # glint sweep
        gt = ramp(t, e.t0 + 1.0, e.t0 + 2.4)
        if 0 < gt < 1:
            img = img.copy(); hh, ww = img.shape[:2]
            yy, xx = np.mgrid[0:hh, 0:ww]
            pos = (xx + yy * 0.5) / (ww + hh * 0.5)
            band = np.exp(-((pos - (gt * 1.4 - 0.2)) / 0.05) ** 2)[..., None]
            img[..., :3] = np.clip(img[..., :3] + band * 140, 0, 255).astype(np.uint8)
        dy = 0
    elif e.kind == "arch":
        s = 0.97 + 0.03 * eout(ain)
        img = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA); dy = 0
    h, w = img.shape[:2]
    blend(dst, img, int(e.cx - w / 2), int(e.cy - h / 2 + dy), a)

# vignette, grain, gradient
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2)
VIG = (1 - 0.42 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
GRAD = np.clip((yy - H * 0.50) / (H * 0.36), 0, 1)[..., None] ** 1.2 * 0.74
GRAD = GRAD.astype(np.float32)
rng = np.random.default_rng(3)
GRAIN = [cv2.GaussianBlur(rng.normal(0, 7.5, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.6) for _ in range(6)]
GRAIN = [cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] for g in GRAIN]

# particles (gold bokeh dust)
NP = 70
P = dict(x=rng.uniform(0, W, NP), y=rng.uniform(0, H, NP), vy=rng.uniform(-30, -8, NP), vx=rng.uniform(-6, 6, NP),
         r=rng.uniform(2, 9, NP), ph=rng.uniform(0, 6.28, NP), b=rng.uniform(0.35, 1, NP))
def sprite(rad):
    s = int(rad * 4) | 1; c = s // 2
    yy_, xx_ = np.mgrid[0:s, 0:s]
    return np.exp(-(((xx_ - c) ** 2 + (yy_ - c) ** 2) / (2 * (rad * 0.7) ** 2))).astype(np.float32)
SPR = {k: sprite(k) for k in range(2, 10)}
def particles(dst, t, amt):
    if amt <= 0: return
    col = np.array([255, 205, 130], np.float32)
    for i in range(NP):
        x = (P['x'][i] + P['vx'][i] * t) % W; y = (P['y'][i] + P['vy'][i] * t) % H
        fl = 0.55 + 0.45 * math.sin(P['ph'][i] + t * 1.7)
        rr = int(P['r'][i]); sp = SPR[max(2, min(9, rr))]
        s = sp.shape[0]; x0 = int(x) - s // 2; y0 = int(y) - s // 2
        if x0 < 0 or y0 < 0 or x0 + s > W or y0 + s > H: continue
        dst[y0:y0 + s, x0:x0 + s] += sp[..., None] * col * (0.55 * fl * P['b'][i] * amt)

def leak(dst, t, t0, dur=1.1, side=1):
    k = ramp(t, t0, t0 + dur)
    if k <= 0 or k >= 1: return
    a = math.sin(math.pi * k) * 0.55
    cx = W * (0.5 + side * (0.9 - 1.4 * k)); cy = H * 0.35
    g = np.exp(-(((xx - cx) / (W * 0.55)) ** 2 + ((yy - cy) / (H * 0.45)) ** 2))[..., None]
    dst += g * np.array([255, 150, 60], np.float32) * a
LEAKS = [(3.3, 1), (11.6, -1), (14.9, 1), (20.6, -1), (39.9, 1), (42.9, -1), (46.7, 1), (54.1, -1)]

def seg_at(t):
    for s in SEG:
        if s[1] <= t < s[2]: return s
    return SEG[-1]

def base_frame(t):
    name, o0, o1, s0, s1, z0, z1, dx = seg_at(t)
    k = (t - o0) / (o1 - o0)
    if name == "intro":
        f = np.zeros((H, W, 3), np.float32)
        f[:] = np.array([16, 10, 7], np.float32)
        glow = np.exp(-(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - 880) / (H * 0.3)) ** 2))[..., None]
        f += glow * np.array([70, 42, 18], np.float32) * (0.4 + 0.6 * ease(ramp(t, 0, 1.5)))
        # cross-dissolve into façade
        x = ramp(t, 3.0, 3.6)
        if x > 0:
            nx = place_frame(src_frame(0.0), 1.10, 0, 0).astype(np.float32)
            f = f * (1 - x) + nx * x
        return f, 0.0
    ts = s0 + (s1 - s0) * k
    zoom = z0 + (z1 - z0) * ease(k)
    img = place_frame(src_frame(ts), zoom, dx * k, 0).astype(np.float32)
    blur = 0.0; dark = 0.0
    if name in ("slide1", "slide2"):
        # rack focus: heavy blur, pull focus in last 0.5s
        blur = 22 * (1 - ease(ramp(t, o1 - 0.55, o1))) * ease(ramp(t, o0, o0 + 0.5)) + 0.0
        dark = 0.55 * (1 - ease(ramp(t, o1 - 0.55, o1))) * ease(ramp(t, o0, o0 + 0.45))
    if name == "end":
        blur = 18 * ease(ramp(t, o0, o0 + 1.0)); dark = 0.62 * ease(ramp(t, o0, o0 + 1.0))
    if name == "terrace":
        img = np.clip(255 * (img / 255) ** 0.78 * 1.12, 0, 255)
    if blur > 0.5:
        sm = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        sm = cv2.GaussianBlur(sm, (0, 0), blur / 4)
        img = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)
    if dark > 0: img *= (1 - dark)
    # gentle highlight bloom
    return img, 0.0

def text_active(t):
    for e in ELS:
        if e.kind in ("rise", "track") and e.t0 - 0.3 <= t <= e.t1 + 0.4 and e.cy > 1200: return True
    return False

# ---------------------------------------------------------------- render loop
nframes = int(TOTAL * FPS)
times = [i / FPS for i in range(nframes)]
if PREVIEW:
    times = [1.8, 5.5, 10.5, 13.6, 17.0, 23.5, 29.0, 36.6, 41.8, 45.0, 50.5, 58.6]
    outs = []
else:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-x264-params", "aq-mode=3", OUT], stdin=subprocess.PIPE)
gamt = 0.0
for fi, t in enumerate(times):
    f, _ = base_frame(t)
    # legibility gradient for lower thirds (smoothed)
    target = 1.0 if text_active(t) else 0.0
    gamt = target if PREVIEW else gamt + (target - gamt) * 0.12
    if gamt > 0.01: f *= (1 - GRAD * gamt)
    # bloom
    hl = np.clip(f - 200, 0, None)
    sm = cv2.GaussianBlur(cv2.resize(hl, (W // 8, H // 8)), (0, 0), 6)
    f += cv2.resize(sm, (W, H)) * 0.35
    for (t0, sd) in LEAKS: leak(f, t, t0, 1.1, sd)
    pamt = 1.0 if t < 3.8 else (0.8 if (12.0 <= t < 15.3 or 40.2 <= t < 43.3) else (1.0 if t >= 54.4 else 0.0))
    particles(f, t, pamt)
    for e in ELS: draw_el(f, e, t)
    f *= VIG
    f += GRAIN[fi % 6]
    fade = ease(ramp(t, 0, 0.5)) * (1 - ease(ramp(t, 60.2, 61.0)))
    f *= fade
    fr = np.clip(f, 0, 255).astype(np.uint8)
    if PREVIEW: outs.append(cv2.resize(fr, (360, 640), interpolation=cv2.INTER_AREA))
    else:
        enc.stdin.write(fr.tobytes())
        if fi % 48 == 0: print(f"{t:.1f}s", file=sys.stderr, flush=True)
if PREVIEW:
    rows = [np.hstack(outs[i:i + 6]) for i in range(0, 12, 6)]
    Image.fromarray(np.vstack(rows)).save(OUT)
else:
    enc.stdin.close(); enc.wait()
print("done", file=sys.stderr)
