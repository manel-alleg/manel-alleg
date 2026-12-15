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
    else: d.text((w // 2, int(h * 0.68)), t, font=fnt, fill=255, anchor="ms")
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

# soft scrims + strong navy information band
NAVY = np.array([12, 9, 6], np.float32)   # warm black, no blue
yv = np.arange(H, dtype=np.float32)[:, None, None]
def band_alpha(top):
    return np.clip((yv - top) / 140, 0, 1) * 0.86
BTOP = band_alpha(1080); BTOP_S = band_alpha(1250)
TOPS = np.clip((300 - yv) / 300, 0, 1) ** 1.4 * 0.6
GL = np.zeros((H, W, 1), np.float32)

HOOK = [(40.15, 42.05), (23.80, 25.30), (9.28, 10.45)]
ROOMS = [("Chambre Single", 15000, [], [(13.03, 15.21), (15.24, 16.25)]),
         ("Chambre Double", 18000, [(22000, "")], [(16.95, 19.42), (4.02, 5.44)]),
         ("Chambre Triple", 20000, [(27500, "")], [(10.49, 12.99), (16.29, 16.91)]),
         ("Suite Junior", 23000, [(27000, "  · 2 pers."), (29700, "  · 3 pers.")], [(19.46, 21.71), (21.75, 22.84)]),
         ("Suite Royale", 30000, [(35000, "")], [(31.26, 33.01), (34.26, 38.14)])]
TR = 0.55   # gold light-curtain transition between rooms
SEGS = []; t = 0.0
def seg(clips, kind, data):
    global t
    d = sum(b - a for a, b in clips); SEGS.append(dict(t0=t, t1=t + d, clips=clips, kind=kind, data=data, E=[])); t += d
seg(HOOK, "hook", None)
for r in ROOMS: seg(r[3], "room", r)
FOOT_END = t; END = 4.8; TOTAL = FOOT_END + END

def cband(top, bot, op=0.7, fe=260):
    up = np.clip((yv - (top - fe)) / fe, 0, 1); dn = np.clip(((bot + fe) - yv) / fe, 0, 1)
    return (up * dn) ** 1.6 * op
OP = "OFFRE PROMOTIONNELLE"
FD_ = FD
for i, S in enumerate(SEGS):
    a, b = S["t0"], S["t1"]; ts = a + (TR if i else 0.3)
    e1 = b - 0.05
    if S["kind"] == "hook":
        S["band"] = cband(680, 1180)
        S["E"] = [Txt("Nos Chambres", "script", 140, 760, ts, e1), Txt("", "rule", 300, 860, ts + 0.3, e1),
                  Lbl(OP, 975, ts + 0.45, e1, 56, True, 4), Lbl("Un style pour chaque séjour", 1095, ts + 0.8, e1, 40)]
        continue
    name, base, hb, _ = S["data"]
    ARH = "إقامة"; ARD = "إقامة + فطور الصباح + عشاء"
    if not hb:
        S["band"] = cband(560, 1180)
        S["E"] = [Lbl(OP, 600, ts, e1, 52, True, 4), Txt(name, "script", 118, 725, ts + 0.15, e1),
                  Txt("", "rule", 280, 815, ts + 0.35, e1),
                  Lbl("HÉBERGEMENT", 885, ts + 0.45, e1, 34, False, 6), ArLbl(ARH, 940, ts + 0.55, e1, 40),
                  Price(base, "", 1080, ts + 0.6, e1, 170)]
    elif len(hb) == 1:
        S["band"] = cband(440, 1330)
        S["E"] = [Lbl(OP, 480, ts, e1, 52, True, 4), Txt(name, "script", 118, 600, ts + 0.15, e1),
                  Txt("", "rule", 280, 688, ts + 0.35, e1),
                  Lbl("HÉBERGEMENT", 755, ts + 0.45, e1, 34, False, 6), ArLbl(ARH, 808, ts + 0.55, e1, 40),
                  Price(base, "", 925, ts + 0.6, e1, 150),
                  Lbl("+ PETIT-DÉJEUNER + DÎNER", 1060, ts + 1.0, e1, 34, False, 6), ArLbl(ARD, 1113, ts + 1.1, e1, 40),
                  Price(hb[0][0], "", 1235, ts + 1.15, e1, 150)]
    else:
        S["band"] = cband(380, 1420)
        S["E"] = [Lbl(OP, 410, ts, e1, 52, True, 4), Txt(name, "script", 118, 530, ts + 0.15, e1),
                  Txt("", "rule", 280, 615, ts + 0.35, e1),
                  Lbl("HÉBERGEMENT", 680, ts + 0.45, e1, 34, False, 6), ArLbl(ARH, 733, ts + 0.55, e1, 40),
                  Price(base, "", 840, ts + 0.6, e1, 130),
                  Lbl("+ PETIT-DÉJEUNER + DÎNER", 960, ts + 1.0, e1, 34, False, 6), ArLbl(ARD, 1013, ts + 1.1, e1, 40),
                  Price(hb[0][0], "", 1120, ts + 1.15, e1, 120), MixLbl([("2 personnes", E4, 34), ("·", E4, 34), ("شخصان", AR, 36)], 1198, ts + 1.3, e1),
                  Price(hb[1][0], "", 1300, ts + 1.45, e1, 120), MixLbl([("3 personnes", E4, 34), ("·", E4, 34), ("ثلاثة أشخاص", AR, 36)], 1378, ts + 1.6, e1)]
ENDE = [Txt("Réservez votre séjour", "script", 118, 1180, FOOT_END + 1.1, TOTAL + 1), Txt("", "rule", 280, 1280, FOOT_END + 1.4, TOTAL + 1),
        Lbl("RÉSERVATIONS", 1370, FOOT_END + 1.6, TOTAL + 1, 34, True, 8),
        Lbl("0770 39 94 60", 1490, FOOT_END + 1.8, TOTAL + 1, 112, True, 4, E6),
        Lbl("hoteldarlalafatma.com", 1640, FOOT_END + 2.1, TOTAL + 1, 50)]
print("footage", round(FOOT_END, 2), "total", round(TOTAL, 2))

def comp(i, tt, text=True):
    S = SEGS[i]; u = tt - S["t0"]; acc = 0
    for a, b in S["clips"]:
        if u < acc + (b - a) or (a, b) == S["clips"][-1]:
            f = foot(min(a + u - acc, b - 1e-3)); break
        acc += b - a
    al = np.maximum(S["band"], TOPS)
    f = f * (1 - al) + NAVY * al
    if text:
        for e in S["E"]: e.draw(f, tt)
    return f

XX = np.arange(W, dtype=np.float32)[None, :, None]
def frame(tt):
    if tt >= FOOT_END:
        f = stage_bg(tt, 700)
        x = (tt - FOOT_END) / 0.6
        if x < 1: f = comp(len(SEGS) - 1, FOOT_END - 1e-3, False) * (1 - x) + f * x
        draw_logo(f, tt, FOOT_END + 0.3, LE_C, LE_A, 700)
        for e in ENDE: e.draw(f, tt)
        return f
    i = max(k for k, S in enumerate(SEGS) if S["t0"] <= tt)
    f = comp(i, tt)
    u = tt - SEGS[i]["t0"]
    if i > 0 and u < TR:
        prev = comp(i - 1, SEGS[i]["t0"] - 1e-3, False)
        p = eo(u / TR) * (W + 240) - 120                       # edge position, left -> right
        m = np.clip((p - XX) / 90 + 0.5, 0, 1)
        glow = np.exp(-((XX - p) / 55) ** 2)
        f = prev * (1 - m) + f * m
        f = f + glow * np.array([255, 205, 120], np.float32) * 0.85
    return f

if RMODE == "preview":
    ts = [2.4, 7.0, 10.6, 13.9, 17.3, 22.0, TOTAL - 0.8]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP)
    Image.fromarray(np.clip(frame(17.3), 0, 255).astype(np.uint8)).save(OUTP.replace('.jpg', '_jr.png'))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 6) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
