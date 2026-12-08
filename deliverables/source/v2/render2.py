import numpy as np, cv2, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = "/root/.claude/uploads/11c513f2-74af-5196-b0c8-044102499581/9702da6c-1796675784953504.mov"
LOGO = "/root/.claude/uploads/11c513f2-74af-5196-b0c8-044102499581/42279233-image.png"
FD = "/tmp/claude-0/s/245712416266/scratchpad/fonts/"
W, H, FPS = 1080, 1920, 24
INTRO = 3.0
VID = 43.875
END0 = INTRO + VID          # 46.875
TOTAL = 53.0
MODE = sys.argv[1]; OUT = sys.argv[2]

SCRIPT = FD + "marck.ttf"; CAPS = FD + "enc600.ttf"; BODY = FD + "enc400.ttf"
GOLD_HI = np.array([246, 216, 140], np.float32); GOLD_MID = np.array([196, 146, 52], np.float32); GOLD_LO = np.array([160, 115, 45], np.float32)
WHITE = (255, 255, 255)

def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def eout(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def eback(x):
    x = min(max(x, 0.0), 1.0); c = 1.5; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def ramp(t, a, b): return min(max((t - a) / (b - a), 0.0), 1.0)

# ------------------------------------------------------------ glyph rendering
SS = 3  # supersample
def render_alpha(txt, path, size, track=0, space_k=1.0):
    f = ImageFont.truetype(path, size * SS)
    parts = []
    x = 0; pad = int(size * SS * 0.6)
    asc, desc = f.getmetrics(); h = asc + desc + 2 * pad
    # measure
    xs = []
    for ch in txt:
        if ch == " ":
            xs.append(x); x += f.getlength(" ") * space_k + track * SS; continue
        xs.append(x); x += f.getlength(ch) + track * SS
    w = int(x - track * SS) + 2 * pad
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    if track == 0 and space_k == 1.0:
        d.text((pad, pad), txt, font=f, fill=255)
    else:
        # draw word chunks to keep script ligature/kerning inside words
        if track == 0:
            cx = pad
            for k, word in enumerate(txt.split(" ")):
                d.text((cx, pad), word, font=f, fill=255); cx += f.getlength(word) + f.getlength(" ") * space_k
        else:
            for ch, xx in zip(txt, xs):
                d.text((pad + xx, pad), ch, font=f, fill=255)
    a = np.array(im)
    ys, xs_ = np.where(a > 0)
    a = a[max(0, ys.min() - pad // 2): ys.max() + pad // 2, max(0, xs_.min() - pad // 2): xs_.max() + pad // 2]
    a = cv2.resize(a, (a.shape[1] // SS, a.shape[0] // SS), interpolation=cv2.INTER_AREA)
    return a

def gold_fill(a):
    h, w = a.shape
    y = np.linspace(0, 1, h)[:, None]
    # classic metallic: bright top, rich middle, warm lower highlight
    k = 0.5 + 0.5 * np.cos((y - 0.15) * 2 * np.pi * 0.9)
    rgb = GOLD_MID[None, None] + (GOLD_HI - GOLD_MID)[None, None] * np.clip(k, 0, 1)[..., None]
    rgb = rgb * (1 - 0.25 * (y[..., None] > 0.62) * ((y[..., None] - 0.62) / 0.38)) + 0 * GOLD_LO
    return np.broadcast_to(rgb, (h, w, 3)).astype(np.float32)

def with_shadow(rgb, a, pad=40, soft=0.62, tight=0.5):
    h, w = a.shape
    A = np.zeros((h + 2 * pad, w + 2 * pad), np.float32); A[pad:pad + h, pad:pad + w] = a / 255
    C = np.zeros((h + 2 * pad, w + 2 * pad, 3), np.float32); C[pad:pad + h, pad:pad + w] = rgb
    s1 = cv2.GaussianBlur(A, (0, 0), 6) * soft * 0.35
    s2 = cv2.GaussianBlur(np.roll(np.roll(A, 2, 0), 1, 1), (0, 0), 1.2) * tight * 0.75
    sh = np.clip(s1 + s2, 0, 1)
    out_a = A + sh * (1 - A)
    out_c = C * (A / np.maximum(out_a, 1e-4))[..., None]
    return out_c, out_a, A  # premult-free color, total alpha, glyph-only alpha

class Txt:
    """one centered line. style: 'script' (gold, wipe-write + light sweep) or 'caps' (white, letter stagger)"""
    def __init__(self, text, style, size, cy, t0, t1, delay=0.0, color=None):
        self.style = style; self.cy = cy; self.t0 = t0 + delay; self.t1 = t1
        if style == "script":
            a = render_alpha(text, SCRIPT, size, 0, 0.55)
            o = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
            o = cv2.GaussianBlur(o, (0, 0), 0.8)
            rgb = gold_fill(a)
            ga = a.astype(np.float32)[..., None] / 255
            rgb = rgb * ga + np.array([90, 60, 22], np.float32) * (1 - ga)
            self.c, self.a, self.g = with_shadow(rgb, np.maximum(a, o), pad=50, soft=0.85, tight=0.7)
            self.g = np.pad(a.astype(np.float32) / 255, 50)
            self.dur = min(1.1, 0.35 + 0.035 * len(text))
        elif style == "caps":
            path = BODY if color == "body" else CAPS
            f = ImageFont.truetype(path, size * SS)
            track = size * SS * (0.06 if color == "body" else 0.32)
            asc, desc = f.getmetrics(); pad = 10 * SS
            widths = [f.getlength(ch) for ch in text]
            total = sum(widths) + track * (len(text) - 1)
            im = Image.new("L", (int(total) + 2 * pad, asc + desc + 2 * pad), 0); d = ImageDraw.Draw(im)
            x = pad; spans = []
            for ch, w_ in zip(text, widths):
                d.text((x, pad + asc), ch, font=f, fill=255, anchor="ls")
                if ch != " ": spans.append((x / SS, (x + w_) / SS))
                x += w_ + track
            A = np.array(im)
            A = cv2.resize(A, (A.shape[1] // SS, A.shape[0] // SS), interpolation=cv2.INTER_AREA)
            rgb = np.full(A.shape + (3,), 255, np.float32)
            self.c, self.a, self.g = with_shadow(rgb, A, pad=30, soft=0.95, tight=0.85)
            self.spans = [(int(x0) + 30 - 2, int(x1) + 30 + 2) for x0, x1 in spans]
            self.n = len(self.spans); self.dur = 0.25 + 0.022 * self.n
        elif style == "rule":
            w = size
            a = np.zeros((14, w + 30), np.uint8); a[6:8, 15:15 + w] = 255
            cxr = (w + 30) // 2
            cv2.fillConvexPoly(a, np.array([[cxr, 1], [cxr + 6, 7], [cxr, 13], [cxr - 6, 7]]), 255)
            rgb = gold_fill(a)
            self.c, self.a, self.g = with_shadow(rgb, a, pad=20, soft=0.4, tight=0.3)
            self.dur = 0.7
        elif style == "button":
            label = render_alpha(text, CAPS, size)
            lh, lw = label.shape; bw, bh = lw + 120, lh + 64
            A = np.zeros((bh, bw), np.uint8)
            self.fill = (bw, bh)
            cv2.rectangle(A, (2, 2), (bw - 3, bh - 3), 255, 2, lineType=cv2.LINE_AA)
            cv2.rectangle(A, (8, 8), (bw - 9, bh - 9), 150, 1, lineType=cv2.LINE_AA)
            y0 = (bh - lh) // 2; x0 = (bw - lw) // 2
            A[y0:y0 + lh, x0:x0 + lw] = np.maximum(A[y0:y0 + lh, x0:x0 + lw], label)
            rgb = gold_fill(A)
            c_, a_, g_ = with_shadow(rgb, A, pad=30, soft=0.5, tight=0.4)
            box = np.zeros_like(a_); box[30 + 4:30 + bh - 4, 30 + 4:30 + bw - 4] = 0.62
            na = a_ + box * (1 - a_)
            self.c = c_ * (a_ / np.maximum(na, 1e-4))[..., None] + np.array([12, 9, 6], np.float32) * (box * (1 - a_) / np.maximum(na, 1e-4))[..., None]
            self.a = na; self.g = g_
            self.dur = 0.6

    def draw(self, f, t):
        if t < self.t0 or t > self.t1 + 0.01: return
        k_in = ramp(t, self.t0, self.t0 + self.dur)
        k_out = ramp(t, self.t1 - 0.32, self.t1)
        alpha_out = 1 - ease(k_out); dy_out = -16 * ease(k_out)
        c, a, g = self.c, self.a, self.g
        h, w = a.shape
        if self.style == "script":
            # handwriting wipe L->R with feathered edge + rise
            xx = np.linspace(0, 1, w)[None, :]
            p = eout(k_in) * 1.25 - 0.1
            m = np.clip((p - xx) / 0.1 + 0.5, 0, 1)
            a = a * m
            dy = (1 - eout(ramp(t, self.t0, self.t0 + 0.6))) * 22
            # light sweep after writing
            ls = ramp(t, self.t0 + self.dur + 0.05, self.t0 + self.dur + 0.75)
            if 0 < ls < 1:
                yy_, xx_ = np.mgrid[0:h, 0:w]
                pos = (xx_ + (h - yy_) * 0.6) / (w + h * 0.6)
                band = np.exp(-((pos - (ls * 1.3 - 0.15)) / 0.045) ** 2) * g
                c = c + band[..., None] * 200
            self._blit(f, c, a * alpha_out, int(W / 2 - w / 2), int(self.cy - h / 2 + dy + dy_out))
        elif self.style == "caps":
            # per-letter stagger (fade + rise), letters revealed over full block
            if k_in >= 1:
                self._blit(f, c, a * alpha_out, int(W / 2 - w / 2), int(self.cy - h / 2 + dy_out)); return
            for i, (x1, x2) in enumerate(self.spans):
                li = ramp(t, self.t0 + i * 0.022, self.t0 + i * 0.022 + 0.28)
                if li <= 0: continue
                x1 = max(0, x1 - 8); x2 = min(w, x2 + 8)
                dy = (1 - eout(li)) * 16
                self._blit(f, c[:, x1:x2], a[:, x1:x2] * ease(li) * alpha_out, int(W / 2 - w / 2) + x1, int(self.cy - h / 2 + dy + dy_out))
        elif self.style == "rule":
            k = eout(k_in); cw = max(2, int(w * k)); x0 = (w - cw) // 2
            self._blit(f, c[:, x0:x0 + cw], a[:, x0:x0 + cw] * alpha_out, int(W / 2 - cw / 2), int(self.cy - h / 2))
        elif self.style == "button":
            s = 0.9 + 0.1 * eback(k_in)
            al = ease(k_in) * alpha_out
            # periodic light sweep
            ls = ((t - self.t0 - 0.6) % 1.8) / 0.8
            if t > self.t0 + 0.6 and ls < 1:
                yy_, xx_ = np.mgrid[0:h, 0:w]
                pos = (xx_ + (h - yy_) * 0.6) / (w + h * 0.6)
                band = np.exp(-((pos - (ls * 1.3 - 0.15)) / 0.05) ** 2) * g
                c = c + band[..., None] * 200
            if abs(s - 1) > 0.003:
                nw, nh = int(w * s), int(h * s)
                c = cv2.resize(np.ascontiguousarray(c), (nw, nh)); a = cv2.resize(np.ascontiguousarray(a), (nw, nh)); h, w = nh, nw
            self._blit(f, c, a * al, int(W / 2 - w / 2), int(self.cy - h / 2))

    @staticmethod
    def _blit(f, c, a, x0, y0):
        h, w = a.shape
        x1, y1 = max(0, x0), max(0, y0); x2, y2 = min(W, x0 + w), min(H, y0 + h)
        if x2 <= x1 or y2 <= y1: return
        A = a[y1 - y0:y2 - y0, x1 - x0:x2 - x0][..., None]
        C = np.clip(c[y1 - y0:y2 - y0, x1 - x0:x2 - x0], 0, 255)
        f[y1:y2, x1:x2] = f[y1:y2, x1:x2] * (1 - A) + C * A

# ------------------------------------------------------------ copy (centred blocks)
def block(t0, t1, items, cy=960, gap=None):
    """items: list of (style, text, size). Stacked & vertically centred on cy."""
    heights = []
    objs = []
    for i, (st, tx, sz) in enumerate(items):
        o = Txt(tx, st, sz, 0, t0, t1, delay=0.16 * i, color=("body" if st == "body" else None) if st != "body" else "body") if st != "body" else Txt(tx, "caps", sz, 0, t0, t1, delay=0.16 * i, color="body")
        objs.append(o)
        heights.append({"script": int(sz * 1.02), "caps": int(sz * 1.9), "body": int(sz * 1.7), "rule": 46, "button": sz * 3 + 20}[st])
    total = sum(heights); y = cy - total / 2
    for o, hh in zip(objs, heights):
        o.cy = y + hh / 2; y += hh
    return objs

E = []
# 1 façade
E += block(3.55, 7.75, [("caps", "DAR LALA FATMA · ALGER", 30), ("script", "Une adresse", 128), ("script", "pas comme les autres", 104)], cy=1000)
# 2 welcome / stairs
E += block(8.15, 11.25, [("script", "Chaque jeudi soir,", 116), ("rule", "", 240), ("caps", "VOTRE SEMAINE CHANGE DE SAVEUR", 27)], cy=980)
# 3 chef
E += block(11.6, 14.25, [("caps", "LE CHEF EN SCÈNE", 30), ("script", "Le feu, le geste,", 108), ("script", "le goût", 116)], cy=1000)
# 4 pottery
E += block(14.5, 16.25, [("script", "Saveurs du terroir", 120)], cy=960)
# 5 buffet
E += block(16.55, 21.7, [("caps", "CHAQUE JEUDI", 32), ("script", "Un buffet", 132), ("script", "jamais le même", 116)], cy=980)
# 6 feeling
E += block(22.15, 28.25, [("script", "Ne réservez pas", 112), ("script", "un dîner…", 112), ("rule", "", 240), ("caps", "RÉSERVEZ UNE ÉMOTION", 32)], cy=980)
# 7 montage — on-beat words replacing each other
for (a, b, w_) in [(29.0, 30.45, "Goûtez."), (30.5, 31.95, "Partagez."), (32.0, 33.45, "Vivez.")]:
    E += block(a, b, [("script", w_, 150)], cy=960)
E += block(33.5, 35.65, [("caps", "LE JEUDI SOIR", 30), ("button", "RÉSERVEZ VOTRE TABLE", 34)], cy=960)
# 8 dining
E += block(35.95, 39.3, [("caps", "EN FAMILLE · ENTRE AMIS", 28), ("script", "Une ambiance", 124), ("script", "tant attendue", 116)], cy=980)
# 9 terrace
E += block(39.8, 43.15, [("script", "Et la soirée continue", 104), ("script", "sous les étoiles", 112)], cy=900)
E += block(43.5, 46.8, [("script", "Réservez votre jeudi", 112), ("rule", "", 240), ("caps", "LE BUFFET DU JEUDI SOIR", 30)], cy=900)
# 10 end card
END_ITEMS = block(47.9, 53.2, [("script", "Réservez votre jeudi", 116), ("rule", "", 280), ("caps", "LE BUFFET DU JEUDI SOIR", 31),
                               ("body", "Rue Mohamed Boudraa · Pins Maritimes", 27), ("body", "Mohammadia — Alger", 27)], cy=1230)
E += END_ITEMS
E += [Txt("RÉSERVER MA TABLE", "button", 32, 1560, 49.4, 53.2)]

# ------------------------------------------------------------ logo
def gold_logo(width):
    a = np.array(Image.open(LOGO).convert("RGBA"))[..., 3]
    ys, xs = np.where(a > 8); a = a[ys.min() - 6: ys.max() + 6, xs.min() - 6: xs.max() + 6]
    a = cv2.resize(a, (width, int(a.shape[0] * width / a.shape[1])), interpolation=cv2.INTER_AREA)
    rgb = gold_fill(a)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    rgb = rgb * (0.92 + 0.08 * np.cos(xx / a.shape[1] * 6.0))[..., None]
    return rgb, a.astype(np.float32) / 255
LG_C, LG_A = gold_logo(640)
LE_C, LE_A = gold_logo(420)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def stage_bg(t, cy):
    # deep black with warm gold light breathing behind the logo
    f = np.zeros((H, W, 3), np.float32) + np.array([8, 6, 5], np.float32)
    r2 = ((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - cy) / (H * 0.30)) ** 2
    f += np.exp(-r2)[..., None] * np.array([95, 66, 28], np.float32) * (0.75 + 0.25 * math.sin(t * 2.2))
    return f

def draw_logo(f, t, t0, C, A, cy, t1=None):
    k = ramp(t, t0, t0 + 1.3)
    if k <= 0: return
    h, w = A.shape
    # radial light-reveal from centre
    yy_, xx_ = np.mgrid[0:h, 0:w].astype(np.float32)
    rr = np.sqrt(((xx_ - w / 2) / (w / 2)) ** 2 + ((yy_ - h / 2) / (h / 2)) ** 2) / 1.45
    m = np.clip((eout(k) * 1.2 - rr) / 0.18, 0, 1)
    a = A * m
    c = C.copy()
    # glow behind
    glow = cv2.GaussianBlur(a, (0, 0), 18) * 0.55 * ease(k)
    # light sweep
    ls = ramp(t, t0 + 1.0, t0 + 1.9)
    if 0 < ls < 1:
        pos = (xx_ + (h - yy_) * 0.7) / (w + h * 0.7)
        band = np.exp(-((pos - (ls * 1.3 - 0.15)) / 0.05) ** 2) * A
        c = c + band[..., None] * 210
    s = 1.06 - 0.06 * eout(k)
    al = 1.0 if t1 is None else 1 - ease(ramp(t, t1 - 0.3, t1))
    if abs(s - 1) > 0.002:
        nw, nh = int(w * s), int(h * s)
        c = cv2.resize(c, (nw, nh)); a = cv2.resize(a, (nw, nh)); glow = cv2.resize(glow, (nw, nh)); h, w = nh, nw
    x0 = int(W / 2 - w / 2); y0 = int(cy - h / 2)
    reg = f[y0:y0 + h, x0:x0 + w]
    reg += glow[..., None] * np.array([230, 180, 90], np.float32) * al
    G = (a * al)[..., None]
    f[y0:y0 + h, x0:x0 + w] = reg * (1 - G) + np.clip(c, 0, 255) * G

INTRO_CAPS = Txt("LE BUFFET DU JEUDI SOIR", "caps", 28, 1330, 1.45, 2.82)

# ------------------------------------------------------------ video source (untouched, upscaled)
def reader():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "scale=1080:1920:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

nframes = int(round(TOTAL * FPS))
if MODE == "preview":
    want = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else [1.0, 2.3, 5.2, 9.6, 12.9, 18.6, 25.5, 29.8, 34.6, 37.6, 44.8, 50.8]
    sel = {int(round(t * FPS)) for t in want}; shots = []
else:
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
src = reader(); last = None
for fi in range(nframes):
    t = fi / FPS
    if t < INTRO:
        f = stage_bg(t, 880)
        draw_logo(f, t, 0.15, LG_C, LG_A, 880, t1=2.9)
        INTRO_CAPS.draw(f, t)
        f *= 1 - ease(ramp(t, 2.82, 3.0)) * 0 # hard cut on the beat
    elif t < END0:
        fr = next(src, None)
        if fr is not None: last = fr
        f = last.astype(np.float32)
    else:
        f = stage_bg(t, 760)
        draw_logo(f, t, END0 + 0.2, LE_C, LE_A, 760)
    if not (MODE == "preview" and fi not in sel):
        for e in E: e.draw(f, t)
        fade = ease(ramp(t, 0, 0.35)) * (1 - ease(ramp(t, TOTAL - 0.6, TOTAL)))
        fr8 = np.clip(f * fade, 0, 255).astype(np.uint8)
        if MODE == "preview":
            shots.append(cv2.resize(fr8, (360, 640), interpolation=cv2.INTER_AREA) if len(sys.argv) <= 3 else fr8[700:1250, 60:1020])
        else:
            enc.stdin.write(fr8.tobytes())
            if fi % 96 == 0: print(f"{t:.0f}s", file=sys.stderr, flush=True)
if MODE == "preview":
    if len(shots) == 12: Image.fromarray(np.vstack([np.hstack(shots[i:i + 6]) for i in (0, 6)])).save(OUT)
    else: Image.fromarray(np.hstack(shots)).save(OUT)
else:
    enc.stdin.close(); enc.wait()
print("done", file=sys.stderr)
