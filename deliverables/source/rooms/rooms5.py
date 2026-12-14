import sys, subprocess
RMODE = sys.argv[1]; OUTP = sys.argv[2]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read(); exec(s[:s.index('SL = {')])
exec(open('rooms_slide.py').read().split("def slide_rooms")[0].split("exec(s[:s.index('SL = {')])")[1])  # txt_at
LBL = (214, 204, 184); E6 = FD + "enc600.ttf"; E4 = FD + "enc400.ttf"
SRCV = "/tmp/claude-0/s/245712416266/scratchpad/rooms/src.mp4"; SFPS = 2997 / 125
_p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRCV, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
RF = np.frombuffer(_p.stdout, np.uint8).reshape(-1, 1280, 720, 3)
def foot(st):
    i = min(len(RF) - 1, int(round(st * SFPS)))
    return cv2.resize(RF[i], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

# soft navy gradients for legibility (no text shadow)
yv = np.arange(H, dtype=np.float32)[:, None, None]
BOT = np.clip((yv - 1060) / 560, 0, 1) ** 1.3 * 0.86
TOP = np.clip((400 - yv) / 400, 0, 1) ** 1.4 * 0.68
def scrim(f, top=True):
    a = BOT + (TOP if top else 0)
    return f * (1 - a) + NAVY1 * a

def layer(draw):
    """render an overlay as (rgb, alpha) by drawing on black and on white"""
    f0 = np.zeros((H, W, 3), np.float32); f1 = np.full((H, W, 3), 255, np.float32)
    draw(f0); draw(f1)
    a = np.clip(1 - (f1 - f0).mean(2, keepdims=True) / 255, 0, 1)
    c = np.where(a > 1e-3, f0 / np.maximum(a, 1e-3), 0)
    return np.clip(c, 0, 255), a

def header(f):
    caps_line(f, "OFFRE PROMOTIONNELLE", 24, 150, "gold")
    for x0 in (130, 860):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(im).line([(x0, 150), (x0 + 90, 150)], fill=GOLDC + (220,), width=2)
        a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255; f[:] = f * (1 - al) + a[..., :3] * al

def room_text(name, base, hb):
    def d(f):
        header(f)
        rgb, al = text_rgba(name, SCRIPT, 108, "gold", 0, 0.55); put(f, rgb, al, 1420)
        rule(f, 200, 1500)
        if not hb:
            txt_at(f, base, W / 2, 1610, 60, "gold", E6)
            txt_at(f, "la nuit · hébergement", W / 2, 1680, 26, LBL, E4)
            return
        L, R = 300, 780
        txt_at(f, base, L, 1610, 54, "gold", E6)
        txt_at(f, "hébergement", L, 1675, 25, LBL, E4)
        if len(hb) == 1:
            txt_at(f, hb[0], R, 1610, 54, "gold", E6)
            txt_at(f, "petit-déjeuner + dîner", R, 1675, 25, LBL, E4)
        else:
            txt_at(f, hb[0] + "  2 pers.", R, 1595, 38, "gold", E6)
            txt_at(f, hb[1] + "  3 pers.", R, 1650, 38, "gold", E6)
            txt_at(f, "petit-déjeuner + dîner", R, 1705, 25, LBL, E4)
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(im).line([(W // 2, 1580), (W // 2, 1700)], fill=GOLDC + (170,), width=1)
        a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255; f[:] = f * (1 - al) + a[..., :3] * al
    return layer(d)

def intro_text():
    def d(f):
        logo(f, 300, 1300)
        rgb, al = text_rgba("Nos Chambres", SCRIPT, 112, "gold", 0, 0.55); put(f, rgb, al, 1560)
        rule(f, 220, 1645)
        caps_line(f, "OFFRE PROMOTIONNELLE", 26, 1720, "gold")
    return layer(d)

def tarifs():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 230, 250)
    rgb, al = text_rgba("Nos Tarifs", SCRIPT, 108, "gold", 0, 0.55); put(f, rgb, al, 470)
    caps_line(f, "OFFRE PROMOTIONNELLE", 24, 560, "gold"); rule(f, 220, 600)
    C = [250, 590, 860]
    txt_at(f, "CHAMBRE", C[0], 690, 20, LBL, E6); txt_at(f, "HÉBERGEMENT", C[1], 690, 20, LBL, E6)
    txt_at(f, "+ PETIT-DÉJ + DÎNER", C[2], 690, 20, LBL, E6)
    rows = [("Single", "15 000", ["—"]), ("Double", "18 000", ["22 000"]), ("Triple", "20 000", ["27 500"]),
            ("Suite Junior", "23 000", ["27 000  · 2 p.", "29 700  · 3 p."]), ("Suite Royale", "30 000", ["35 000"])]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    y = 740
    for name, b, h in rows:
        rh = 120 if len(h) == 1 else 170
        dr.line([(110, y), (W - 110, y)], fill=GOLDC + (120,), width=1)
        cy = y + rh / 2
        txt_at(f, name, C[0], cy, 34, IVORY_, E4)
        txt_at(f, b + " DA", C[1], cy, 36, "gold", E6)
        if len(h) == 1: txt_at(f, h[0] + (" DA" if h[0] != "—" else ""), C[2], cy, 36, "gold", E6)
        else:
            txt_at(f, h[0], C[2], cy - 30, 32, "gold", E6); txt_at(f, h[1], C[2], cy + 30, 32, "gold", E6)
        y += rh
    dr.line([(110, y), (W - 110, y)], fill=GOLDC + (120,), width=1)
    a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255; f = f * (1 - al) + a[..., :3] * al
    caps_line(f, "RÉSERVATIONS", 24, y + 120, "gold")
    txt_at(f, "0770 39 94 60   ·   020 26 43 73", W / 2, y + 200, 42, IVORY_, E6)
    txt_at(f, "Rue Mohamed Boudraa · Mohammadia, Alger", W / 2, y + 275, 26, LBL, E4)
    return f

ROOMS = [("Chambre Single", "15 000 DA", [], [(13.10, 15.10)]),
         ("Chambre Double", "18 000 DA", ["22 000 DA"], [(17.00, 19.00)]),
         ("Chambre Triple", "20 000 DA", ["27 500 DA"], [(11.40, 12.98), (16.28, 16.70)]),
         ("Suite Junior", "23 000 DA", ["27 000 DA", "29 700 DA"], [(19.50, 21.50)]),
         ("Suite Royale", "30 000 DA", ["35 000 DA"], [(31.30, 31.90), (36.20, 37.90)])]
SEG = [(intro_text(), [(40.20, 41.50)], False)] + [(room_text(n, b, h), cl, True) for n, b, h, cl in ROOMS]
TAR = tarifs()
TL = []; t = 0
for lay, cl, top in SEG:
    t0 = t
    for a, b in cl: TL.append((t, t + b - a, lay, a, t0, top)); t += b - a
TSTART = t; TOTAL = 15.0
print("rooms end", round(t, 2), "tarifs", round(TOTAL - t, 2))

def frame(tt):
    if tt >= TSTART:
        k = min(1, (tt - TSTART) / 0.35)
        return TAR if k >= 1 else frame(TSTART - 1e-3) * (1 - k) + TAR * k
    for a, b, (c, al), s0, segstart, top in TL:
        if a <= tt < b:
            f = scrim(foot(s0 + tt - a), top)
            k = min(1, (tt - segstart) / 0.35); k = k * k * (3 - 2 * k)
            dy = int(round((1 - k) * 14))
            if dy: c2 = np.roll(c, dy, 0); a2 = np.roll(al, dy, 0)
            else: c2, a2 = c, al
            a2 = a2 * k
            return f * (1 - a2) + c2 * a2

if RMODE == "preview":
    ts = [0.9, 2.6, 4.6, 6.6, 8.6, 10.6, 13.5]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP)
    for x, nm in [(4.6, 'dbl'), (8.6, 'jr'), (13.5, 'tar')]:
        Image.fromarray(np.clip(frame(x), 0, 255).astype(np.uint8)).save(OUTP.replace('.jpg', f'_{nm}.png'))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 8) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
