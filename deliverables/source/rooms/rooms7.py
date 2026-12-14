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

# --------------------------------------------------- continuous footage, traditional hook first
HOOK = [(40.15, 42.05), (23.80, 25.30), (9.28, 10.45)]                       # courtyard, zellige, lantern
ROOMS = [("Chambre Single", "15 000 DA", [], [(13.03, 15.21), (15.24, 16.25)]),
         ("Chambre Double", "18 000 DA", ["22 000 DA"], [(16.95, 19.42), (4.02, 5.44)]),
         ("Chambre Triple", "20 000 DA", ["27 500 DA"], [(10.49, 12.99), (16.29, 16.91)]),
         ("Suite Junior", "23 000 DA", ["27 000 DA · 2 PERS.", "29 700 DA · 3 PERS."], [(19.46, 21.71), (21.75, 22.84)]),
         ("Suite Royale", "30 000 DA", ["35 000 DA"], [(31.26, 33.01), (34.26, 38.14)])]
CL = []; t = 0.0; E = []
def add(cl):
    global t
    t0 = t
    for a, b in cl: CL.append((t, t + b - a, a)); t += b - a
    return t0, t
h0, h1 = add(HOOK)
E += blk(h0 + 0.35, h1 - 0.05, [("script", "Nos Chambres", 140), ("rule", "", 240), ("gold", "OFFRE PROMOTIONNELLE", 30)], 1540)
for name, base, hb, cl in ROOMS:
    r0, r1 = add(cl)
    items = [("gold", "OFFRE PROMOTIONNELLE", 22), ("gap", "", 12), ("script", name, 112), ("rule", "", 200), ("body", "Hébergement", 26), ("gold", base, 46)]
    if hb:
        items += [("gap", "", 14), ("body", "Hébergement + petit-déjeuner + dîner", 26)] + [("gold", p, 46 if len(hb) == 1 else 36) for p in hb]
    E += blk(r0 + 0.2, r1 - 0.02, items, 1490 if hb else 1560)
FOOT_END = t
END = 4.6; TOTAL = FOOT_END + END
E += blk(FOOT_END + 1.0, TOTAL + 1, [("script", "Réservez votre séjour", 104), ("rule", "", 240), ("body", "Réception", 26),
                                     ("gold", "0770 39 94 60", 54), ("gold", "020 26 43 73", 54), ("gap", "", 20),
                                     ("body", "Rue Mohamed Boudraa · Mohammadia, Alger", 24)], 1330)
print("footage", round(FOOT_END, 2), "total", round(TOTAL, 2))

def base_frame(tt):
    for k, (a, b, s0) in enumerate(CL):
        if a <= tt < b:
            f = foot(s0 + tt - a)
            x = (tt - a) / 0.25
            if k > 0 and x < 1:   # short dissolve: continuous flow, no hard cuts
                pa, pb, ps = CL[k - 1]; f = foot(ps + pb - pa - 1e-3) * (1 - x) + f * x
            return f * (1 - BOT) + NAVY1 * BOT
    return None

def frame(tt):
    f = base_frame(tt)
    if f is None:
        f = stage_bg(tt, 720)
        x = (tt - FOOT_END) / 0.5
        if x < 1:
            pa, pb, ps = CL[-1]; prev = foot(ps + pb - pa - 1e-3) * (1 - BOT) + NAVY1 * BOT
            f = prev * (1 - x) + f * x
        draw_logo(f, tt, FOOT_END + 0.25, LE_C, LE_A, 720)
    for e in E: e.draw(f, tt)
    return f

if RMODE == "preview":
    ts = [float(x) for x in sys.argv_ts] if False else [2.6, 5.9, 9.6, 13.3, 16.7, 21.5, TOTAL - 0.6]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 6) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
