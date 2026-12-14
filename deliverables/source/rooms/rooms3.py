import sys, subprocess
RMODE = sys.argv[1]; OUTP = sys.argv[2]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read(); exec(s[:s.index('SL = {')])
exec(open('rooms_slide.py').read().split("def slide_rooms")[0].split("exec(s[:s.index('SL = {')])")[1])  # txt_at
LBL = (205, 195, 175); E6 = FD + "enc600.ttf"
SRCV = "/tmp/claude-0/s/245712416266/scratchpad/rooms/src.mp4"; SFPS = 2997 / 125
_p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRCV, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
RF = np.frombuffer(_p.stdout, np.uint8).reshape(-1, 1280, 720, 3)
VH = 1130                                   # footage window height
CH = int(round(720 * VH / W))               # source crop height (753)
def foot(st):
    i = min(len(RF) - 1, int(round(st * SFPS)))
    y0 = (1280 - CH) // 2
    return cv2.resize(RF[i][y0:y0 + CH], (W, VH), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

def panel_base():
    f = navy_bg()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.line([(0, VH), (W, VH)], fill=GOLDC + (255,), width=3)
    d.line([(0, VH + 12), (W, VH + 12)], fill=GOLDC + (150,), width=1)
    d.rectangle([56, VH + 40, W - 56, H - 56], outline=GOLDC + (200,), width=2)
    cx = W // 2; cy = VH + 6
    d.polygon([(cx, cy - 14), (cx + 14, cy), (cx, cy + 14), (cx - 14, cy)], fill=GOLDC + (255,))
    a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255
    return f * (1 - al) + a[..., :3] * al

def panel_room(name, base, hb):
    f = panel_base()
    caps_line(f, "OFFRE PROMOTIONNELLE", 22, VH + 105, "gold")
    rgb, al = text_rgba(name, SCRIPT, 96, "gold", 0, 0.55); put(f, rgb, al, VH + 215)
    rule(f, 200, VH + 300)
    L, R = 300, 780
    if not hb:
        txt_at(f, "HÉBERGEMENT", W / 2, VH + 380, 22, LBL, E6)
        txt_at(f, base, W / 2, VH + 470, 64, "gold", E6)
        txt_at(f, "0770 39 94 60  ·  020 26 43 73", W / 2, H - 112, 30, IVORY_, E6)
        return f
    txt_at(f, "HÉBERGEMENT", L, VH + 370, 20, LBL, E6)
    txt_at(f, "HÉB. + PETIT-DÉJ + DÎNER", R, VH + 370, 20, LBL, E6)
    txt_at(f, base, L, VH + 445, 54, IVORY_, E6)
    if len(hb) == 1:
        txt_at(f, hb[0], R, VH + 445, 54, "gold", E6)
    elif len(hb) == 2:
        txt_at(f, hb[0], R, VH + 432, 44, "gold", E6); txt_at(f, "2 personnes", R, VH + 478, 22, IVORY_)
        txt_at(f, hb[1], R, VH + 545, 44, "gold", E6); txt_at(f, "3 personnes", R, VH + 591, 22, IVORY_)
    else:
        txt_at(f, "—", R, VH + 445, 54, "gold", E6)
    txt_at(f, "0770 39 94 60  ·  020 26 43 73", W / 2, H - 112, 30, IVORY_, E6)
    return f

def panel_intro():
    f = panel_base()
    rgb, al = text_rgba("Nos Chambres", SCRIPT, 118, "gold", 0, 0.55); put(f, rgb, al, VH + 250)
    rule(f, 240, VH + 360)
    caps_line(f, "OFFRE PROMOTIONNELLE", 30, VH + 450, "gold")
    txt_at(f, "Un style pour chaque séjour", W / 2, VH + 560, 32, IVORY_)
    return f

def slide_out():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 380, 470)
    rgb, al = text_rgba("Réservez votre séjour", SCRIPT, 96, "gold", 0, 0.55); put(f, rgb, al, 840)
    rule(f, 260, 925)
    caps_line(f, "RÉCEPTION", 26, 1040, "body")
    for k, num in enumerate(["0770 39 94 60", "020 26 43 73"]):
        rgb, al = text_rgba(num, E6, 64, "gold", 6); put(f, rgb, al, 1140 + k * 110)
    rule(f, 200, 1360)
    txt_at(f, "Rue Mohamed Boudraa · Mohammadia, Alger", W / 2, 1440, 28, IVORY_)
    return f

ROOMS = [("Chambre Single", "15 000 DA", [], [(13.05, 16.05)]),
         ("Chambre Double", "18 000 DA", ["22 000 DA"], [(16.97, 19.40), (4.05, 4.65)]),
         ("Chambre Triple", "20 000 DA", ["27 500 DA"], [(10.50, 12.98), (16.30, 16.90)]),
         ("Suite Junior", "23 000 DA", ["27 000 DA", "29 700 DA"], [(19.48, 21.70), (21.76, 22.84)]),
         ("Suite Royale", "30 000 DA", ["35 000 DA"], [(28.60, 29.90), (31.30, 32.40), (36.10, 38.10)])]
SEG = []   # (dur, panel, clips)
SEG.append((panel_intro(), [(38.25, 40.10), (40.15, 41.30)]))
for n, b, hb, cl in ROOMS: SEG.append((panel_room(n, b, hb), cl))
OUTS = slide_out(); OUTD = 3.2
TL = []; t = 0
for pan, cl in SEG:
    t0 = t
    for a, b in cl: TL.append((t, t + b - a, pan, a, t0)); t += b - a
TOTAL = t + OUTD
print("total", round(TOTAL, 2))

def frame(tt):
    if tt >= TOTAL - OUTD:
        k = min(1, (tt - (TOTAL - OUTD)) / 0.35)
        return OUTS if k >= 1 else frame(TOTAL - OUTD - 1e-3) * (1 - k) + OUTS * k
    for a, b, pan, s0, segstart in TL:
        if a <= tt < b:
            f = pan.copy(); f[:VH] = foot(s0 + tt - a)
            k = min(1, (tt - segstart) / 0.3)          # soft fade-in of the panel text per room
            if k < 1: f[VH + 40:] = panel_base()[VH + 40:] * (1 - k) + f[VH + 40:] * k
            return f
    return OUTS

if RMODE == "preview":
    ts = [float(x) for x in sys.argv_ts.split(',')] if False else [1.0, 4.0, 7.0, 10.0, 13.5, 17.0, 21.0]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP)
    Image.fromarray(np.clip(frame(13.5), 0, 255).astype(np.uint8)).save(OUTP.replace('.jpg', '_full.png'))
    sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 8) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
