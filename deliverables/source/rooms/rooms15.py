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



BRN = np.array([84, 52, 24], np.float32); BRN2 = np.array([122, 86, 48], np.float32)
BEIGE = np.array([241, 232, 214], np.float32); IVC = np.array([250, 245, 236], np.float32)
yv = np.arange(H, dtype=np.float32)[:, None, None]; XX = np.arange(W, dtype=np.float32)[None, :, None]
PX0, PX1, PY0, RAD = 70, 1010, 60, 44
FOOTG = np.clip((yv - 1560) / 360, 0, 1) ** 1.3 * 0.62
WARM = np.array([30, 20, 10], np.float32)

def texc(t, path, size, color, track=0):
    rgb, a = tex(t, path, size, False, track)
    return np.broadcast_to(color, a.shape + (3,)).astype(np.float32), a
class C_(Lbl):
    def __init__(s, t, cy, t0, t1, size, path=E6, track=0, color=BRN):
        s.r = texc(t, path, size, color, track); s.cy, s.t0, s.t1 = cy, t0, t1
class MixC(Lbl):
    def __init__(s, pieces, cy, t0, t1, gap=16):
        ps = [texc(t, f, z, c, tr) for t, f, z, c, tr in pieces]; h = max(p[1].shape[0] for p in ps)
        wt = sum(p[1].shape[1] for p in ps) + gap * (len(ps) - 1)
        rgb = np.zeros((h, wt, 3), np.float32); a = np.zeros((h, wt), np.float32); x = 0
        for pr, pa in ps:
            ph, pw = pa.shape; y = (h - ph) // 2; rgb[y:y + ph, x:x + pw] = pr; a[y:y + ph, x:x + pw] = pa; x += pw + gap
        s.r = (rgb, a); s.cy, s.t0, s.t1 = cy, t0, t1
class ArC(Lbl):
    def __init__(s, t, cy, t0, t1, size=36, color=BRN2):
        words = [w.strip() for w in t.split("+")]; ps = []
        for j, w in enumerate(words):
            if j: ps.append(texc("+", E6, int(size * 0.7), color))
            ps.append(texc(w, AR, size, color))
        ps = ps[::-1]; gap = int(size * 0.3); h = max(p[1].shape[0] for p in ps)
        wt = sum(p[1].shape[1] for p in ps) + gap * (len(ps) - 1)
        rgb = np.zeros((h, wt, 3), np.float32); a = np.zeros((h, wt), np.float32); x = 0
        for pr, pa in ps:
            ph, pw = pa.shape; y = (h - ph) // 2; rgb[y:y + ph, x:x + pw] = pr; a[y:y + ph, x:x + pw] = pa; x += pw + gap
        s.r = (rgb, a); s.cy, s.t0, s.t1 = cy, t0, t1
class ScriptT(Lbl):   # brand script (Marck Script) in deep gold, wipe-in + light sweep
    def __init__(s, t, cy, t0, t1, size=150):
        a = render_alpha(t, SCRIPT, size, 0, 0.55)
        s.r = (deep_fill(a).astype(np.float32), a.astype(np.float32) / 255); s.cy, s.t0, s.t1 = cy, t0, t1
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        rgb, a = s.r; h, w = a.shape
        k = eo((t - s.t0) / 0.9); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        xx_ = np.linspace(0, 1, w)[None, :]
        m = np.clip(((k * 1.25 - 0.1) - xx_) / 0.1 + 0.5, 0, 1)
        g = ((t - s.t0 - 1.0) % 3.2) / 0.9
        if g < 1: rgb = rgb + np.exp(-((xx_ - (g * 1.4 - 0.2)) / 0.07) ** 2)[..., None] * 120 * a[..., None]
        blit(f, np.clip(rgb, 0, 255), a * m, W / 2, s.cy, o)
class PriceC:   # static price (no counter), fade + rise, small "/ nuit"
    def __init__(s, v, cy, t0, t1, size=120):
        p1 = texc(fmt(v), E6, size, BRN); p2 = texc("/ nuit", E4, int(size * 0.34), BRN2)
        h = p1[1].shape[0]; w = p1[1].shape[1] + p2[1].shape[1] + 12
        rgb = np.zeros((h, w, 3), np.float32); a = np.zeros((h, w), np.float32)
        rgb[:, :p1[1].shape[1]] = p1[0]; a[:, :p1[1].shape[1]] = p1[1]
        ph = p2[1].shape[0]; y = int(h * 0.6 - ph / 2); x = p1[1].shape[1] + 12
        rgb[y:y + ph, x:x + p2[1].shape[1]] = p2[0]; a[y:y + ph, x:x + p2[1].shape[1]] = p2[1]
        s.r = (rgb, a); s.cy, s.t0, s.t1 = cy, t0, t1
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.5); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        blit(f, *s.r, W / 2, s.cy + (1 - k) * 24, k * o)
def rrect_mask(w, h, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r - 1, h - 1), 255, -1); cv2.rectangle(m, (0, r), (w - 1, h - r - 1), 255, -1)
    for cx, cy in [(r, r), (w - r - 1, r), (r, h - r - 1), (w - r - 1, h - r - 1)]: cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m.astype(np.float32) / 255
class ChipC:    # small rounded brown label, ivory text
    def __init__(s, t, cy, t0, t1, size=44, minw=0):
        s.t_ = texc(t, E6, size, IVC, 2); s.cy, s.t0, s.t1 = cy, t0, t1
        h, w = s.t_[1].shape; s.bw = max(minw, w + 70); s.bh = int(size * 1.8)
        s.m = rrect_mask(s.bw, s.bh, s.bh // 2 - 4)
    def draw(s, f, t):
        if t < s.t0 or t > s.t1: return
        k = eo((t - s.t0) / 0.45); o = 1 - eo((t - (s.t1 - 0.3)) / 0.3)
        x0 = int(W / 2 - s.bw / 2); y0 = int(s.cy - s.bh / 2 + (1 - k) * 18)
        A = (s.m * k * o)[..., None]; reg = f[y0:y0 + s.bh, x0:x0 + s.bw]
        f[y0:y0 + s.bh, x0:x0 + s.bw] = reg * (1 - A) + BRN * A
        blit(f, *s.t_, W / 2, y0 + s.bh / 2 + 2, k * o)
_pc = {}
def panel(h):
    h = int(round(h / 4) * 4)
    if h not in _pc:
        w = PX1 - PX0; m = rrect_mask(w, h, RAD)
        sh = np.zeros((H, W), np.float32); y0 = PY0 + 14
        sh[y0:y0 + h, PX0:PX1] = np.maximum(sh[y0:y0 + h, PX0:PX1], m[:min(h, H - y0)])
        sh = cv2.GaussianBlur(sh, (0, 0), 22) * 0.38
        full = np.zeros((H, W), np.float32); full[PY0:PY0 + h, PX0:PX1] = m
        _pc[h] = (sh[..., None], full[..., None])
    return _pc[h]
lgA = gold_logo(150)[1]; LG = (deep_fill((lgA * 255).astype(np.uint8)).astype(np.float32), lgA)

HOOK = [(40.15, 40.95), (23.85, 24.60), (29.00, 29.80)]
ROOMS = [("CHAMBRE SINGLE", 15000, [], [(13.03, 16.25), (7.66, 8.42)]),
         ("CHAMBRE DOUBLE", 18000, [(22000, None)], [(16.95, 19.42), (4.02, 5.44), (6.36, 7.60)]),
         ("CHAMBRE TRIPLE", 20000, [(27500, None)], [(10.49, 12.99), (16.29, 16.91), (22.88, 23.75)]),
         ("SUITE JUNIOR", 23000, [(27000, "2 PERS."), (29700, "3 PERS.")], [(19.46, 21.71), (21.75, 22.84), (9.30, 10.40)]),
         ("SUITE ROYALE", 30000, [(35000, None)], [(31.26, 33.01), (33.06, 34.20), (34.26, 38.14)])]
OUTRO = [(38.20, 40.10), (41.00, 43.55)]
TR = 0.6
SEGS = []; t = 0.0
def seg(clips, kind, data):
    global t
    d = sum(b - a for a, b in clips); SEGS.append(dict(t0=t, t1=t + d, clips=clips, kind=kind, data=data, E=[])); t += d
seg(HOOK, "hook", None)
for r in ROOMS: seg(r[3], "room", r)
seg(OUTRO, "end", None)
TOTAL = t
WT = np.array([250, 246, 238], np.float32)
FT0 = SEGS[1]["t0"] + 0.4
GLOBAL = [C_("RÉSERVATIONS  ·  0770 39 94 60", 1795, FT0, TOTAL + 1, 30, E6, 4, WT),
          C_("HOTELDARLALAFATMA.COM", 1848, FT0 + 0.15, TOTAL + 1, 26, E4, 5, WT),
          ScriptT("Offre Spéciale", 330, 0.4, SEGS[-1]["t0"] - 0.02, 150)]
ARH = "إقامة"; ARD = "إقامة + فطور الصباح + عشاء"
for i, S in enumerate(SEGS):
    a, b = S["t0"], S["t1"]; ts = a + (0.8 if i == 0 else 0.45); e1 = b - 0.05
    if S["kind"] == "hook":
        S["E"] = [C_("NOS CHAMBRES", 470, ts, e1, 52, E6, 12), C_("à partir de", 575, ts + 0.15, e1, 40, E4, 2, BRN2),
                  PriceC(15000, 685, ts + 0.25, e1, 120), ChipC("PROMOTION", 830, ts + 0.45, e1, 40)]
        continue
    if S["kind"] == "end":
        S["E"] = [ScriptT("Réservez votre séjour", 330, a + 0.2, TOTAL + 1, 118), MixC([("احجزوا إقامتكم", AR, 48, BRN2, 0)], 470, a + 0.6, TOTAL + 1),
                  ChipC("0770 39 94 60", 610, a + 0.8, TOTAL + 1, 60), C_("HOTELDARLALAFATMA.COM", 745, a + 1.0, TOTAL + 1, 32, E6, 5)]
        continue
    name, base, hb, _ = S["data"]
    S["E"] = [C_(name, 470, ts, e1, 52, E6, 12), PriceC(base, 610, ts + 0.15, e1, 112 if hb else 128),
              MixC([("HÉBERGEMENT", E6, 28, BRN2, 5), ("·", E6, 28, BRN2, 0), (ARH, AR, 36, BRN2, 0)], 720, ts + 0.3, e1)]
    if hb:
        S["E"] += [C_("+ PETIT-DÉJEUNER + DÎNER", 805, ts + 0.5, e1, 28, E6, 5, BRN2), ArC(ARD, 853, ts + 0.6, e1, 36)]
        if len(hb) == 1: S["E"] += [ChipC(fmt(hb[0][0]), 950, ts + 0.8, e1, 50)]
        else:
            S["E"] += [ChipC(f"{fmt(hb[0][0])}  ·  {hb[0][1]}", 945, ts + 0.8, e1, 38, 640),
                       ChipC(f"{fmt(hb[1][0])}  ·  {hb[1][1]}", 1030, ts + 1.0, e1, 38, 640)]
PANEL_H = lambda S: (1050 if len(S["data"][2]) == 2 else 970 if S["data"][2] else 740) if S["kind"] == "room" else (850 if S["kind"] == "hook" else 760)

def footage(i, tt):
    S = SEGS[i]; u = tt - S["t0"]; acc = 0
    for a, b in S["clips"]:
        if u < acc + (b - a) or (a, b) == S["clips"][-1]: return foot(min(a + u - acc, b - 1e-3))
        acc += b - a
def frame(tt):
    i = max(k for k, S in enumerate(SEGS) if S["t0"] <= tt) if tt < TOTAL else len(SEGS) - 1
    f = footage(i, tt); u = tt - SEGS[i]["t0"]
    if i > 0 and u < TR:
        prev = footage(i - 1, SEGS[i]["t0"] - 1e-3)
        p = eo(u / TR) * (W + 240) - 120
        m = np.clip((p - XX) / 90 + 0.5, 0, 1); glow = np.exp(-((XX - p) / 55) ** 2)
        f = prev * (1 - m) + f * m + glow * np.array([255, 205, 120], np.float32) * 0.8
    f = f * (1 - FOOTG) + WARM * FOOTG
    ph = PANEL_H(SEGS[i])
    if i > 0 and u < TR: ph = PANEL_H(SEGS[i - 1]) + (ph - PANEL_H(SEGS[i - 1])) * eo(u / TR)
    drop = eo(tt / 0.6)
    if drop > 0.01:
        sh, pm = panel(ph); dy = int(-(1 - drop) * (ph + PY0))
        sh = np.roll(sh, dy, 0); pm = np.roll(pm, dy, 0)
        if dy: sh[dy:] = 0; pm[dy:] = 0
        f = f * (1 - sh)
        f = f * (1 - pm * 0.93) + BEIGE * pm * 0.93
    if drop > 0.95:
        blit(f, LG[0], LG[1], W / 2, 150, eo((tt - 0.35) / 0.5))
    for e in GLOBAL: e.draw(f, tt)
    for e in SEGS[i]["E"]: e.draw(f, tt)
    return f
print("total", round(TOTAL, 2))
if RMODE == "preview":
    ts = [1.9, 4.5, 9.5, 14.0, 18.5, 24.0, TOTAL - 0.8]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP)
    Image.fromarray(np.clip(frame(18.5), 0, 255).astype(np.uint8)).save(OUTP.replace('.jpg', '_jr.png'))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 4) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
