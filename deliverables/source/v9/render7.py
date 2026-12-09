import sys, numpy as np, cv2, subprocess, math, os
src6 = open('/tmp/claude-0/s/245712416266/scratchpad/build2/render6.py').read()
A = src6[:src6.index('E = []')]
B = src6[src6.index('# ------------------------------------------------------------ logo'):src6.index('# ---- clip list')]
exec(A); exec(B)          # fonts, text renderer, gold fill, gold logo helpers
from PIL import Image, ImageDraw, ImageFont

FPS = 24; W, H = 1080, 1920
TOTAL = 53.6
NAVY0 = np.array([14, 20, 36], np.float32); NAVY1 = np.array([5, 8, 17], np.float32)
IVORY_ = (246, 240, 228)
GOLDC = (222, 186, 112)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def navy_bg():
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.42) / (H * 0.6)) ** 2)
    k = np.clip(r, 0, 1)[..., None]
    f = NAVY0 * (1 - k) + NAVY1 * k
    return f

def frame_lines(f):
    """classic double gold rectangular frame with small diamonds"""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for inset, wdt, a in [(56, 2, 235), (70, 1, 170)]:
        d.rectangle([inset, inset, W - inset, H - inset], outline=GOLDC + (a,), width=wdt)
    for (cx, cy) in [(W // 2, 56), (W // 2, H - 56), (56, H // 2), (W - 56, H // 2)]:
        d.polygon([(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], fill=GOLDC + (255,))
    a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255
    return f * (1 - al) + a[..., :3] * al

def text_rgba(txt, path, size, color, track=0.0, space_k=1.0):
    al = render_alpha(txt, path, size, int(track), space_k)
    rgb = gold_fill(al) if color == "gold" else np.broadcast_to(np.array(color, np.float32), al.shape + (3,))
    return rgb, al.astype(np.float32) / 255

def put(f, rgb, al, cy, cx=W / 2):
    h, w = al.shape; x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    reg = f[y0:y0 + h, x0:x0 + w]; a = al[..., None]
    f[y0:y0 + h, x0:x0 + w] = reg * (1 - a) + rgb * a

def caps_line(f, txt, size, cy, color="gold", track=0.3):
    # letter-spaced caps (baseline-correct) via the Txt caps renderer
    t = Txt(txt, "caps", size, cy, 0, 1, color=("body" if color == "body" else None))
    c, a = t.c, t.a
    if color == "gold":
        g = gold_fill((a * 255).astype(np.uint8)); c = g
    put(f, c, a, cy)

def rule(f, w, cy):
    r = Txt("", "rule", w, cy, 0, 1); put(f, r.c, r.a, cy)

def logo(f, width, cy):
    C, Al = gold_logo(width); put(f, C, Al, cy)

ITEM = FD + "enc400.ttf"; ITEM_L = FD + "enc400.ttf"
def item(f, txt, cy, size=33):
    # baseline-anchored so every line sits on an even rhythm (no ink-height jitter)
    fnt = ImageFont.truetype(ITEM, size * SS)
    w = int(fnt.getlength(txt)) + 8 * SS; h = int(size * SS * 2.0)
    im = Image.new("L", (w, h), 0); ImageDraw.Draw(im).text((w // 2, int(h * 0.62)), txt, font=fnt, fill=255, anchor="ms")
    a = cv2.resize(np.array(im), (w // SS, h // SS), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    rgb = np.broadcast_to(np.array(IVORY_, np.float32), a.shape + (3,)); put(f, rgb, a, cy)

def heading(f, txt, cy):
    caps_line(f, txt, 30, cy, "gold")
    rule(f, 150, cy + 38)

def slide_menu1():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 270, 290)
    rgb, al = text_rgba("Le Buffet du Jeudi", SCRIPT, 92, "gold", 0, 0.55); put(f, rgb, al, 530)
    y = 690
    heading(f, "ENTRÉES CHAUDES", y); y += 110
    for s in ["Djari frik", "Chorba bida", "Soupe de légumes", "Variété de salés", "Bourek & beriwat"]:
        item(f, s, y, 35); y += 68
    y += 70
    heading(f, "SALADES", y); y += 110
    for s in ["Salade algérienne", "Salade niçoise", "Salade César", "Salade de crudités", "Caviar d’aubergine", "Carottes Vichy"]:
        item(f, s, y, 35); y += 68
    return f

def slide_menu2():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 220, 230)
    rgb, al = text_rgba("Nos Plats", SCRIPT, 104, "gold", 0, 0.55); put(f, rgb, al, 430)
    rule(f, 220, 515)
    y = 600
    for s in ["Poulet au four", "Couscous au blé complet", "Chekhchoukhat dfar", "Trida", "Masfouf",
              "Chtitha djadj", "Mderbel", "Le bœuf courses", "Tajine bounarine", "Dolma", "Kebab",
              "Tajine zitoun & roulade de poulet", "Méchoui", "Dorade à l’orientale", "Paella"]:
        item(f, s, y, 32); y += 72
    return f

def slide_menu3():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 270, 380)
    rgb, al = text_rgba("Desserts", SCRIPT, 108, "gold", 0, 0.55); put(f, rgb, al, 660)
    rule(f, 220, 750)
    y = 860
    for s in ["Balouza", "Khobz el bey", "Mhalbi"]:
        item(f, s, y, 36); y += 76
    y += 90
    heading(f, "POUR FINIR", y); y += 110
    rgb, al = text_rgba("Siniya atay", SCRIPT, 96, "gold", 0, 0.55); put(f, rgb, al, y); y += 100
    item(f, "et ses gâteaux orientaux", y, 34)
    return f

def slide_resa():
    f = navy_bg(); f = frame_lines(f)
    logo(f, 380, 430)
    rgb, al = text_rgba("Réservez votre table", SCRIPT, 100, "gold", 0, 0.55); put(f, rgb, al, 800)
    rule(f, 260, 885)
    caps_line(f, "BUFFET DU JEUDI", 32, 960, "gold", 0.3)
    caps_line(f, "RÉCEPTION", 26, 1130, "body")
    for k, num in enumerate(["0770 39 94 60", "020 26 43 73"]):
        rgb, al = text_rgba(num, FD + "enc600.ttf", 64, "gold", 6); put(f, rgb, al, 1230 + k * 110)
    rule(f, 200, 1450)
    rgb, al = text_rgba("Rue Mohamed Boudraa · Mohammadia, Alger", ITEM, 28, IVORY_); put(f, rgb, al, 1530)
    return f

def slide_logo():
    f = np.zeros((H, W, 3), np.float32) + NAVY1
    logo(f, 620, 900)
    return f

SL = {"logo": slide_logo(), "m1": slide_menu1(), "m2": slide_menu2(), "m3": slide_menu3(), "resa": slide_resa()}

# ---------------- timeline
ORIG = [(11.875, 13.25), (18.667, 19.54), (19.54, 22.29), (22.29, 24.54), (26.917, 30.917), (30.917, 32.66)]
T = []; t = 0.0
def add(kind, dur, *a):
    global t; T.append((t, t + dur, kind) + a); t += dur
add("slide", 2.5, "logo")
add("new", 11.866, 0.0)
add("slide", 6.5, "m1")
for s0, s1 in ORIG: add("orig", s1 - s0, s0)
add("slide", 7.5, "m2")
add("new", 1.2, 18.62)
add("slide", 4.5, "m3")
add("slide", TOTAL - t, "resa")

_p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
OF = np.frombuffer(_p.stdout, np.uint8).reshape(-1, 1280, 720, 3)
UPD = "/tmp/claude-0/s/245712416266/scratchpad/esr/up/"
UPI = np.array(sorted(int(x[:4]) for x in os.listdir(UPD) if x.endswith('.jpg')))
def new_frame(i):
    j = UPI[np.argmin(np.abs(UPI - i))]
    return cv2.cvtColor(cv2.imread(f"{UPD}{j:04d}.jpg"), cv2.COLOR_BGR2RGB).astype(np.float32)

def base(tt_):
    for (a, b, kind, *x) in T:
        if a <= tt_ < b:
            if kind == "slide": return SL[x[0]], (a, b, True)
            if kind == "orig":
                i = min(len(OF) - 1, int(round((x[0] + tt_ - a) * 24)))
                return cv2.resize(OF[i], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32), (a, b, False)
            return new_frame(int(round((x[0] + tt_ - a) * 29.917))), (a, b, False)
    return SL["resa"], (0, TOTAL, True)

MODE = sys.argv[1]; OUT = sys.argv[2]
if MODE == "preview":
    want = [1.5, 8, 17, 24, 30, 37, 42, 45, 50]
    shots = []
    for tt_ in want:
        f, _ = base(tt_); shots.append(cv2.resize(np.clip(f, 0, 255).astype(np.uint8), (360, 640), interpolation=cv2.INTER_AREA))
    Image.fromarray(np.hstack(shots)).save(OUT)
    for k in ["m1", "m2", "m3", "resa"]:
        Image.fromarray(np.clip(SL[k], 0, 255).astype(np.uint8)).save(OUT.replace('.jpg', f'_{k}.png'))
    sys.exit()

enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
n = int(round(TOTAL * FPS))
for fi in range(n):
    tt_ = fi / FPS
    f, (a, b, is_slide) = base(tt_)
    # gentle dissolves into / out of slides only (no other animation)
    if is_slide:
        k = min(1.0, (tt_ - a) / 0.4)
        if k < 1 and a > 0:
            prev, _ = base(a - 1e-3); f = prev * (1 - k) + f * k
    f = f * min(1.0, tt_ / 0.4) * min(1.0, (TOTAL - tt_) / 0.6)
    enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
