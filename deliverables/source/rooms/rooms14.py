import sys, subprocess
RMODE = sys.argv[1]; OUTP = sys.argv[2]; sys.argv = [sys.argv[0], "preview", OUTP]
src6 = open('render6.py').read()
exec(src6[:src6.index('E = []')])
exec(src6[src6.index('# ------------------------------------------------------------ logo'):src6.index('# ---- clip list')])

# gold caps for prices
_init = Txt.__init__
def _ninit(self, text, style, size, cy, t0, t1, delay=0.0, color=None):
    _init(self, text, style, size, cy, t0, t1, delay, None if color == "gold" else color)
    if style == "caps" and color == "gold":
        a8 = np.clip(self.a * 255, 0, 255).astype(np.uint8)
        self.c = np.where(self.a[..., None] > 0, gold_fill(a8), self.c).astype(np.float32)
Txt.__init__ = _ninit

def blk(t0, t1, items, cy):
    H_ = {"script": lambda s: int(s * 1.02), "caps": lambda s: int(s * 1.9), "gold": lambda s: int(s * 1.75),
          "body": lambda s: int(s * 1.6), "rule": lambda s: 46, "gap": lambda s: s}
    objs, hs = [], []
    for i, (st, tx, sz) in enumerate(items):
        hs.append(H_[st](sz))
        if st == "gap": objs.append(None); continue
        if st == "gold": o = Txt(tx, "caps", sz, 0, t0, t1, delay=0.14 * i, color="gold")
        elif st == "body": o = Txt(tx, "caps", sz, 0, t0, t1, delay=0.14 * i, color="body")
        else: o = Txt(tx, st, sz, 0, t0, t1, delay=0.14 * i)
        objs.append(o)
    y = cy - sum(hs) / 2
    for o, h_ in zip(objs, hs):
        if o is not None: o.cy = y + h_ / 2
        y += h_
    return [o for o in objs if o is not None]

SRCV = "/tmp/claude-0/s/245712416266/scratchpad/rooms/src.mp4"; SFPS = 2997 / 125
_p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRCV, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
RF = np.frombuffer(_p.stdout, np.uint8).reshape(-1, 1280, 720, 3)
def foot(st):
    i = min(len(RF) - 1, int(round(st * SFPS)))
    return cv2.resize(RF[i], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
NAVY1 = np.array([5, 8, 17], np.float32)
yv = np.arange(H, dtype=np.float32)[:, None, None]
BOT = np.clip((yv - 980) / 620, 0, 1) ** 1.25 * 0.84


E4 = FD + "enc400.ttf"; E6 = FD + "enc600.ttf"
IV = np.array([246, 240, 228], np.float32); LB = np.array([222, 212, 192], np.float32)
_cache = {}
def tex(t, path, size, gold=False, track=0):
    k = (t, path, size, gold, track)
    if k in _cache: return _cache[k]
    fnt = ImageFont.truetype(path, size * SS)
    if track:
        ws = [fnt.getlength(c) for c in t]; tw = sum(ws) + track * SS * (len(t) - 1)
    else: tw = fnt.getlength(t)
    w = int(tw) + 12 * SS; h = int(size * SS * 1.9)
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    if track:
        x = 6 * SS
        for c, cw in zip(t, ws): d.text((x, int(h * 0.68)), c, font=fnt, fill=255, anchor="ls"); x += cw + track * SS
    else: d.text((w // 2, int(h * 0.68)), t, font=fnt, fill=255, anchor="ms", features=(["lnum", "pnum"] if "cormorant" in path else None))
    a = cv2.resize(np.array(im), (w // SS, h // SS), interpolation=cv2.INTER_AREA)
    rgb = gold_fill(a) if gold else np.broadcast_to(IV, a.shape + (3,)).copy()
    _cache[k] = (rgb.astype(np.float32), a.astype(np.float32) / 255)
    return _cache[k]
def blit(f, rgb, a, cx, cy, op=1.0):
    h, w = a.shape; x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(W, x0 + w), min(H, y0 + h)
    if x2 <= x1 or y2 <= y1 or op <= 0: return
    A = a[y1 - y0:y2 - y0, x1 - x0:x2 - x0][..., None] * op
    f[y1:y2, x1:x2] = f[y1:y2, x1:x2] * (1 - A) + rgb[y1 - y0:y2 - y0, x1 - x0:x2 - x0] * A
def eo(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def fmt(v): s = f"{int(v):,}".replace(",", " "); return s + " DA"

class Lbl:   # fade + rise
    def __init__(s, t, cy, t0, t1, size=32, gold=False, track=0, path=None):
        s.r = tex(t, path or (E6 if track else E4), size, gold, track); s.cy, s.t0, s.t1 = cy, t0, t1
    def draw(s, f, t):
        k = eo((t - s.t0) / 0.45); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        if t < s.t0 or t > s.t1: return
        blit(f, *s.r, W / 2, s.cy + (1 - k) * 26, k * o)

AR = FD + "messiri600.ttf"
class ArLbl(Lbl):
    """Arabic label; '+' drawn with the latin font, words with Amiri, laid out right-to-left"""
    def __init__(s, t, cy, t0, t1, size=40):
        k = ("AR", t, size)
        if k not in _cache:
            words = [w.strip() for w in t.split("+")]
            pieces = []
            for j, w in enumerate(words):
                if j: pieces.append(tex("+", E6, int(size * 0.75)))
                pieces.append(tex(w, AR, size))
            pieces = pieces[::-1]                        # visual order left -> right
            gap = int(size * 0.25); h = max(p[1].shape[0] for p in pieces)
            wtot = sum(p[1].shape[1] for p in pieces) + gap * (len(pieces) - 1)
            rgb = np.zeros((h, wtot, 3), np.float32); a = np.zeros((h, wtot), np.float32); x = 0
            for pr, pa in pieces:
                ph, pw = pa.shape; y = (h - ph) // 2
                rgb[y:y + ph, x:x + pw] = pr; a[y:y + ph, x:x + pw] = pa; x += pw + gap
            _cache[k] = (rgb, a)
        s.r = _cache[k]; s.cy, s.t0, s.t1 = cy, t0, t1

class MixLbl(Lbl):
    """pieces given left -> right as (text, font, size)"""
    def __init__(s, pieces, cy, t0, t1, gap=14):
        k = ("MIX", tuple(pieces))
        if k not in _cache:
            ps = [tex(t, f, z) for t, f, z in pieces]; h = max(p[1].shape[0] for p in ps)
            wtot = sum(p[1].shape[1] for p in ps) + gap * (len(ps) - 1)
            rgb = np.zeros((h, wtot, 3), np.float32); a = np.zeros((h, wtot), np.float32); x = 0
            for pr, pa in ps:
                ph, pw = pa.shape; y = (h - ph) // 2
                rgb[y:y + ph, x:x + pw] = pr; a[y:y + ph, x:x + pw] = pa; x += pw + gap
            _cache[k] = (rgb, a)
        s.r = _cache[k]; s.cy, s.t0, s.t1 = cy, t0, t1

class Price:  # golden count-up + pop
    def __init__(s, v, suffix, cy, t0, t1, size=96):
        s.v, s.suf, s.cy, s.t0, s.t1, s.size = v, suffix, cy, t0, t1, size
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.8); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        val = round(s.v * k / 100) * 100 if k < 1 else s.v
        rgb, a = tex(fmt(val) + s.suf, E6, s.size, True)
        sc = 0.86 + 0.14 * eo((t - s.t0) / 0.5)
        if sc < 0.999:
            h, w = a.shape; nw, nh = int(w * sc), int(h * sc)
            rgb = cv2.resize(rgb, (nw, nh)); a = cv2.resize(a, (nw, nh))
        # light glint once the number lands
        g = (t - s.t0 - 0.85) / 0.6
        if 0 < g < 1:
            h, w = a.shape; xx_ = np.arange(w)[None, :] / w
            band = np.exp(-((xx_ - (g * 1.4 - 0.2)) / 0.06) ** 2)[..., None] * 170
            rgb = rgb + band * a[..., None]
        blit(f, np.clip(rgb, 0, 255), a, W / 2, s.cy, k * o)


SERIF = FD + "cormorant-600-normal.ttf"
WHITE = np.array([250, 246, 238], np.float32); BROWN = np.array([92, 58, 28], np.float32)
PANEL = np.array([112, 80, 44], np.float32)
yv = np.arange(H, dtype=np.float32)[:, None, None]; XX = np.arange(W, dtype=np.float32)[None, :, None]
PX0, PX1, PY1 = 70, 1010, 1000
FOOTG = np.clip((yv - 1560) / 360, 0, 1) ** 1.3 * 0.62          # soft warm gradient behind footer text
WARM = np.array([30, 20, 10], np.float32)

def texw(t, path, size, color=WHITE, track=0):
    rgb, a = tex(t, path, size, False, track)
    return np.broadcast_to(color, a.shape + (3,)).astype(np.float32), a

class W_(Lbl):   # white/colored label with fade-rise
    def __init__(s, t, cy, t0, t1, size, path=E6, track=0, color=WHITE):
        s.r = texw(t, path, size, color, track); s.cy, s.t0, s.t1 = cy, t0, t1
class Mix2(Lbl):
    def __init__(s, pieces, cy, t0, t1, gap=16):
        ps = [texw(t, f, z, c, tr) for t, f, z, c, tr in pieces]; h = max(p[1].shape[0] for p in ps)
        wt = sum(p[1].shape[1] for p in ps) + gap * (len(ps) - 1)
        rgb = np.zeros((h, wt, 3), np.float32); a = np.zeros((h, wt), np.float32); x = 0
        for pr, pa in ps:
            ph, pw = pa.shape; y = (h - ph) // 2; rgb[y:y + ph, x:x + pw] = pr; a[y:y + ph, x:x + pw] = pa; x += pw + gap
        s.r = (rgb, a); s.cy, s.t0, s.t1 = cy, t0, t1
class Title(Lbl):  # big gold serif with light sweep
    def __init__(s, t, cy, t0, t1, size=150):
        s.r = tex(t, SERIF, size, True); s.cy, s.t0, s.t1 = cy, t0, t1
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.6); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        rgb, a = s.r; g = ((t - s.t0 - 0.5) % 3.0) / 0.9
        if g < 1:
            h, w = a.shape; xx_ = np.arange(w)[None, :] / w
            rgb = rgb + np.exp(-((xx_ - (g * 1.4 - 0.2)) / 0.07) ** 2)[..., None] * 160 * a[..., None]
        sc = 1.12 - 0.12 * k
        h, w = a.shape; nw, nh = int(w * sc), int(h * sc)
        blit(f, np.clip(cv2.resize(rgb, (nw, nh)), 0, 255), cv2.resize(a, (nw, nh)), W / 2, s.cy, k * o)
class SPrice:  # big white serif price, count-up, small "/ nuit"
    def __init__(s, v, cy, t0, t1, size=150):
        s.v, s.cy, s.t0, s.t1, s.size = v, cy, t0, t1, size
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.8); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        val = round(s.v * k / 100) * 100 if k < 1 else s.v
        key = ("SP", val, s.size)
        if key not in _cache:
            p1 = texw(fmt(val), SERIF, s.size); p2 = texw("/ nuit", SERIF, int(s.size * 0.36))
            h = p1[1].shape[0]; w = p1[1].shape[1] + p2[1].shape[1] + 10
            rgb = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32)
            rgb[:, :p1[1].shape[1]] = p1[0]; a[:, :p1[1].shape[1]] = p1[1]
            ph = p2[1].shape[0]; y = int(h * 0.62 - ph / 2); x = p1[1].shape[1] + 10
            rgb[y:y + ph, x:x + p2[1].shape[1]] = p2[0]; a[y:y + ph, x:x + p2[1].shape[1]] = p2[1]
            _cache[key] = (rgb, a)
        rgb, a = _cache[key]
        blit(f, rgb, a, W / 2, s.cy + (1 - k) * 20, min(1, k * 1.5) * o)
class Chip:    # ivory rectangle label (square corners), grows from centre
    def __init__(s, t, cy, t0, t1, size=44, minw=0):
        s.t_ = texw(t, E6, size, BROWN, 2); s.cy, s.t0, s.t1 = cy, t0, t1
        h, w = s.t_[1].shape; s.bw = max(minw, w + 70); s.bh = int(size * 1.75)
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.45); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        bw = int(s.bw * k); x0 = int(W / 2 - bw / 2); y0 = int(s.cy - s.bh / 2)
        if bw > 2:
            reg = f[y0:y0 + s.bh, x0:x0 + bw]; f[y0:y0 + s.bh, x0:x0 + bw] = reg * (1 - 0.94 * o) + IV * 0.94 * o
        kt = eo((t - s.t0 - 0.25) / 0.35)
        blit(f, *s.t_, W / 2, s.cy + 2, kt * o)

HOOK = [(40.15, 40.95), (23.85, 24.60), (29.00, 29.80)]
ROOMS = [("CHAMBRE SINGLE", 15000, [], [(13.03, 15.21), (15.24, 16.25)]),
         ("CHAMBRE DOUBLE", 18000, [(22000, None)], [(16.95, 19.42), (4.02, 5.44)]),
         ("CHAMBRE TRIPLE", 20000, [(27500, None)], [(10.49, 12.99), (16.29, 16.91)]),
         ("SUITE JUNIOR", 23000, [(27000, "2 PERS."), (29700, "3 PERS.")], [(19.46, 21.71), (21.75, 22.84)]),
         ("SUITE ROYALE", 30000, [(35000, None)], [(31.26, 33.01), (34.26, 38.14)])]
OUTRO = [(38.20, 40.10), (41.00, 43.55)]
TR = 0.5
SEGS = []; t = 0.0
def seg(clips, kind, data):
    global t
    d = sum(b - a for a, b in clips); SEGS.append(dict(t0=t, t1=t + d, clips=clips, kind=kind, data=data, E=[])); t += d
seg(HOOK, "hook", None)
for r in ROOMS: seg(r[3], "room", r)
seg(OUTRO, "end", None)
TOTAL = t
LG = gold_logo(150)
GLOBAL = []   # persistent elements
# persistent footer (reservation) from the first room to the end
FT0 = SEGS[1]["t0"] + 0.4
GLOBAL += [W_("RÉSERVATIONS  ·  0770 39 94 60", 1795, FT0, TOTAL + 1, 30, E6, 4),
           W_("HOTELDARLALAFATMA.COM", 1848, FT0 + 0.15, TOTAL + 1, 26, E4, 5)]
TITLE_T0 = 0.35
GLOBAL += [Title("Offre Spéciale", 300, TITLE_T0, SEGS[-1]["t0"] - 0.02, 156)]
ARH = "إقامة"; ARD = "إقامة + فطور الصباح + عشاء"
for i, S in enumerate(SEGS):
    a, b = S["t0"], S["t1"]; ts = a + (0.75 if i == 0 else TR * 0.6); e1 = b - 0.04
    if S["kind"] == "hook":
        S["E"] = [W_("NOS CHAMBRES", 440, ts, e1, 56, E6, 14),
                  W_("à partir de", 560, ts + 0.15, e1, 56, SERIF), SPrice(15000, 690, ts + 0.2, e1, 150),
                  Chip("PROMOTION", 850, ts + 0.45, e1, 46)]
        continue
    if S["kind"] == "end":
        S["E"] = [Title("Réservez", 300, a + 0.2, TOTAL + 1, 160), W_("VOTRE SÉJOUR", 440, a + 0.4, TOTAL + 1, 56, E6, 14),
                  Mix2([("احجزوا إقامتكم", AR, 46, WHITE, 0)], 530, a + 0.55, TOTAL + 1),
                  Chip("0770 39 94 60", 680, a + 0.75, TOTAL + 1, 64), W_("HOTELDARLALAFATMA.COM", 810, a + 1.0, TOTAL + 1, 34, E6, 5)]
        continue
    name, base, hb, _ = S["data"]
    S["E"] = [W_(name, 440, ts, e1, 56, E6, 14), SPrice(base, 590, ts + 0.15, e1, 140 if hb else 160),
              Mix2([("HÉBERGEMENT", E6, 28, WHITE, 5), ("·", E6, 28, WHITE, 0), (ARH, AR, 36, WHITE, 0)], 705, ts + 0.35, e1)]
    if hb:
        S["E"] += [W_("+ PETIT-DÉJEUNER + DÎNER", 790, ts + 0.6, e1, 28, E6, 5), ArLbl(ARD, 838, ts + 0.7, e1, 36)]
        if len(hb) == 1: S["E"] += [Chip(fmt(hb[0][0]), 925, ts + 0.9, e1, 50)]
        else:
            S["E"] += [Chip(f"{fmt(hb[0][0])}  ·  {hb[0][1]}", 915, ts + 0.9, e1, 38, 620),
                       Chip(f"{fmt(hb[1][0])}  ·  {hb[1][1]}", 990, ts + 1.1, e1, 38, 620)]
    # Arabic chip text not needed: labels above carry the Arabic

PANEL_H = lambda S: (1070 if len(S["data"][2]) == 2 else 1010 if S["data"][2] else 790) if S["kind"] == "room" else (960 if S["kind"] == "hook" else 900)

def footage(i, tt):
    S = SEGS[i]; u = tt - S["t0"]; acc = 0
    for a, b in S["clips"]:
        if u < acc + (b - a) or (a, b) == S["clips"][-1]: return foot(min(a + u - acc, b - 1e-3))
        acc += b - a
def frame(tt):
    i = max(k for k, S in enumerate(SEGS) if S["t0"] <= tt) if tt < TOTAL else len(SEGS) - 1
    f = footage(i, tt); u = tt - SEGS[i]["t0"]
    if SEGS[i]["kind"] == "hook" and u > 0:   # quick hook cuts with a short flash
        pass
    if i > 0 and u < TR:
        prev = footage(i - 1, SEGS[i]["t0"] - 1e-3)
        p = eo(u / TR) * (W + 240) - 120
        m = np.clip((p - XX) / 90 + 0.5, 0, 1); glow = np.exp(-((XX - p) / 55) ** 2)
        f = prev * (1 - m) + f * m + glow * np.array([255, 205, 120], np.float32) * 0.85
    f = f * (1 - FOOTG) + WARM * FOOTG
    # translucent warm panel: slides down at the start, height eases between rooms
    ph = PANEL_H(SEGS[i]); 
    if i > 0 and u < TR: ph = PANEL_H(SEGS[i - 1]) + (ph - PANEL_H(SEGS[i - 1])) * eo(u / TR)
    drop = eo(tt / 0.55); bot = int(ph * drop)
    if bot > 0:
        f[:bot, PX0:PX1] = f[:bot, PX0:PX1] * (1 - 0.84) + PANEL * 0.84
        f[bot - 3:bot, PX0 + 30:PX1 - 30] = f[bot - 3:bot, PX0 + 30:PX1 - 30] * 0.3 + np.array([226, 190, 120], np.float32) * 0.7
    if drop > 0.9:
        blit(f, LG[0], LG[1], W / 2, 120, eo((tt - 0.3) / 0.5))
    for e in GLOBAL: e.draw(f, tt)
    for e in SEGS[i]["E"]: e.draw(f, tt)
    return f
print("total", round(TOTAL, 2))
if RMODE == "preview":
    ts = [1.6, 3.8, 6.9, 10.6, 14.0, 18.5, TOTAL - 0.8]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP)
    Image.fromarray(np.clip(frame(14.6), 0, 255).astype(np.uint8)).save(OUTP.replace('.jpg', '_jr.png'))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 4) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
