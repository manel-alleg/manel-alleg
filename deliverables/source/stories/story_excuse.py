import sys
OUTP = sys.argv[1]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read(); exec(s[:s.index('SL = {')])
exec(open('rooms_slide.py').read().split("def slide_rooms")[0].split("exec(s[:s.index('SL = {')])")[1])  # txt_at
LBL = (214, 204, 184); E6 = FD + "enc600.ttf"; E4 = FD + "enc400.ttf"
f = navy_bg(); f = frame_lines(f)
logo(f, 250, 300)
rgb, al = text_rgba("Toutes nos excuses", SCRIPT, 106, "gold", 0, 0.55); put(f, rgb, al, 610)
rule(f, 240, 695)
txt_at(f, "à toutes les personnes", W / 2, 780, 38, IVORY_, E4)
txt_at(f, "qui n’ont pas pu réserver.", W / 2, 836, 38, IVORY_, E4)
txt_at(f, "Merci pour votre confiance.", W / 2, 930, 34, LBL, E4)
caps_line(f, "CONSULTEZ NOS DISPONIBILITÉS", 28, 1090, "gold")
# small gold pointer towards the link sticker zone (straight lines only)
im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.line([(W // 2, 1135), (W // 2, 1175)], fill=GOLDC + (220,), width=2)
d.polygon([(W // 2 - 10, 1172), (W // 2 + 10, 1172), (W // 2, 1186)], fill=GOLDC + (255,))
a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255; f = f * (1 - al) + a[..., :3] * al
# zone 1200-1400 left empty for the Instagram link sticker
rule(f, 200, 1480)
caps_line(f, "RÉSERVATIONS", 22, 1550, "gold")
txt_at(f, "0770 39 94 60   ·   020 26 43 73", W / 2, 1620, 40, IVORY_, E6)
txt_at(f, "hoteldarlalafatma.com", W / 2, 1690, 28, LBL, E4)
Image.fromarray(np.clip(f, 0, 255).astype(np.uint8)).save(OUTP)
# guide copy with the sticker zone marked (for placement only, not for posting)
g = f.copy(); im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rectangle([300, 1225, 780, 1375], outline=(255, 255, 255, 200), width=3)
d.text((W // 2, 1300), "LIEN ICI", fill=(255, 255, 255, 220), anchor="mm", font=ImageFont.truetype(E6, 34))
a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255; g = g * (1 - al) + a[..., :3] * al
Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(OUTP.replace('.png', '_guide.png'))
