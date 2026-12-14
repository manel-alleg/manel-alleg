import sys, subprocess
RMODE = sys.argv[1]; OUTP = sys.argv[2]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read(); exec(s[:s.index('SL = {')])
exec(open('rooms_slide.py').read().split("def slide_rooms")[0].split("exec(s[:s.index('SL = {')])")[1])  # txt_at
LBL = (205, 195, 175); E6 = FD + "enc600.ttf"

def room_slide(name, base, hb):
    f = navy_bg(); f = frame_lines(f)
    logo(f, 230, 260)
    caps_line(f, "OFFRE PROMOTIONNELLE", 26, 470, "gold"); rule(f, 200, 510)
    rgb, al = text_rgba(name, SCRIPT, 112, "gold", 0, 0.55); put(f, rgb, al, 650)
    y = 830 if hb else 1010
    txt_at(f, "HÉBERGEMENT", W / 2, y, 24, LBL, E6); y += 85
    txt_at(f, base, W / 2, y, 76, "gold", E6); y += 130
    if hb:
        rule(f, 160, y); y += 85
        txt_at(f, "HÉBERGEMENT + PETIT-DÉJEUNER + DÎNER", W / 2, y, 24, LBL, E6); y += 85
        for p, sub in hb:
            txt_at(f, p, W / 2, y, 76 if not sub else 66, "gold", E6); y += 70
            if sub: txt_at(f, sub, W / 2, y, 28, IVORY_); y += 75
            else: y += 40
    txt_at(f, "RÉSERVATIONS", W / 2, 1640, 22, LBL, E6)
    txt_at(f, "0770 39 94 60  ·  020 26 43 73", W / 2, 1705, 34, IVORY_, E6)
    return f

ROOMS = [("Chambre Single", "15 000 DA", []),
         ("Chambre Double", "18 000 DA", [("22 000 DA", None)]),
         ("Chambre Triple", "20 000 DA", [("27 500 DA", None)]),
         ("Suite Junior", "23 000 DA", [("27 000 DA", "2 personnes"), ("29 700 DA", "3 personnes")]),
         ("Suite Royale", "30 000 DA", [("35 000 DA", None)])]
SL = [room_slide(*r) for r in ROOMS]
LOGOF = np.zeros((H, W, 3), np.float32) + NAVY1; logo(LOGOF, 620, 900)
if RMODE == "preview":
    for k, f in enumerate(SL): Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(OUTP.replace('.png', f'_{k}.png'))
    sys.exit()
seq = [(LOGOF, 1.5)] + [(f, 2.7) for f in SL]   # 1.5 + 13.5 = 15 s
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
prev = None
for f, d in seq:
    n = int(round(d * 24))
    for i in range(n):
        k = min(1, i / 8); g = f if prev is None or k >= 1 else prev * (1 - k) + f * k
        enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
    prev = f
enc.stdin.close(); enc.wait(); print("done")
