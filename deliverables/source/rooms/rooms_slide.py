import sys
OUTP = sys.argv[1]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read()
exec(s[:s.index('SL = {')])

def txt_at(f, t, cx, cy, size, color, font=ITEM):
    fnt = ImageFont.truetype(font, size * SS)
    w = int(fnt.getlength(t)) + 8 * SS; h = int(size * SS * 2.0)
    im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).text((w // 2, int(h * 0.62)), t, font=fnt, fill=255, anchor="ms")
    a = cv2.resize(np.array(im), (w // SS, h // SS), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    rgb = gold_fill((a * 255).astype(np.uint8)) if color == "gold" else np.broadcast_to(np.array(color, np.float32), a.shape + (3,))
    put(f, rgb, a, cy, cx)

def slide_rooms():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 190, 200)
    rgb, al = text_rgba("Nos Chambres", SCRIPT, 96, "gold", 0, 0.55); put(f, rgb, al, 385)
    caps_line(f, "OFFRE PROMOTIONNELLE", 26, 470, "gold")
    rule(f, 240, 510)
    L, R = 300, 780
    caps_line(f, " ", 10, 560)
    txt_at(f, "HÉBERGEMENT", L, 585, 21, (200, 190, 170), FD + "enc600.ttf")
    txt_at(f, "HÉB. + PETIT-DÉJ + DÎNER", R, 585, 21, (200, 190, 170), FD + "enc600.ttf")
    rooms = [("CHAMBRE SINGLE", "15 000 DA", ["—"]),
             ("CHAMBRE DOUBLE", "18 000 DA", ["22 000 DA"]),
             ("CHAMBRE TRIPLE", "20 000 DA", ["27 500 DA"]),
             ("SUITE JUNIOR", "23 000 DA", ["27 000 DA  · 2 pers.", "29 700 DA  · 3 pers."]),
             ("SUITE ROYALE", "30 000 DA", ["35 000 DA"])]
    y = 690
    for name, p1, p2 in rooms:
        caps_line(f, name, 30, y, "gold"); rule(f, 120, y + 36)
        py = y + 100
        txt_at(f, p1, L, py, 40, IVORY_, FD + "enc600.ttf")
        for k, p in enumerate(p2):
            txt_at(f, p, R, py + k * 56, 40 if len(p2) == 1 else 34, "gold", FD + "enc600.ttf")
        y += 210 + (len(p2) - 1) * 56
    return f

Image.fromarray(np.clip(slide_rooms(), 0, 255).astype(np.uint8)).save(OUTP)
