import sys, subprocess
RMODE = sys.argv[1]; OUTP = sys.argv[2]; sys.argv = [sys.argv[0], "preview", OUTP]
s = open('render8.py').read(); exec(s[:s.index('SL = {')])
exec(open('rooms_slide.py').read().split("def slide_rooms")[0].split("exec(s[:s.index('SL = {')])")[1])  # txt_at
r2 = open('rooms2.py').read(); exec(r2[r2.index('LBL ='):r2.index('ROOMS =')])                    # room_slide
r3 = open('rooms3.py').read(); exec(r3[r3.index('def slide_out'):r3.index('ROOMS =')])            # slide_out
SRCV = "/tmp/claude-0/s/245712416266/scratchpad/rooms/src.mp4"; SFPS = 2997 / 125
_p = subprocess.run(["ffmpeg", "-v", "error", "-i", SRCV, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
RF = np.frombuffer(_p.stdout, np.uint8).reshape(-1, 1280, 720, 3)
def foot(st):
    i = min(len(RF) - 1, int(round(st * SFPS)))
    return cv2.resize(RF[i], (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)

# one complete, uncut shot per room (shot boundaries from scene detection)
ROOMS = [("Chambre Single", "15 000 DA", [], (13.06, 15.18)),
         ("Chambre Double", "18 000 DA", [("22 000 DA", None)], (16.98, 19.40)),
         ("Chambre Triple", "20 000 DA", [("27 500 DA", None)], (10.52, 12.97)),
         ("Suite Junior", "23 000 DA", [("27 000 DA", "2 personnes"), ("29 700 DA", "3 personnes")], (19.48, 21.69)),
         ("Suite Royale", "30 000 DA", [("35 000 DA", None)], (34.28, 38.12))]
SLD = 2.5
LOGOF = np.zeros((H, W, 3), np.float32) + NAVY1; logo(LOGOF, 620, 900)
TL = [(1.6, "img", LOGOF)]
for n, b, hb, (a, e) in ROOMS:
    TL.append((e - a, "foot", a)); TL.append((SLD, "img", room_slide(n, b, hb)))
TL.append((3.0, "img", slide_out()))
starts = []; t = 0
for d, *_ in TL: starts.append(t); t += d
TOTAL = t; print("total", round(TOTAL, 2))
def raw(k, tt):
    d, kind, x = TL[k]
    return x if kind == "img" else foot(x + min(tt - starts[k], d - 1e-3))
def frame(tt):
    k = max(i for i in range(len(TL)) if starts[i] <= tt) if tt < TOTAL else len(TL) - 1
    f = raw(k, tt); x = (tt - starts[k]) / 0.3
    if k > 0 and x < 1:   # 0.3 s dissolve between every block
        f = raw(k - 1, starts[k] - 1e-3) * (1 - x) + f * x
    return f
if RMODE == "preview":
    ts = [starts[i] + 1.0 for i in range(len(TL))]
    shots = [cv2.resize(np.clip(frame(x), 0, 255).astype(np.uint8), (270, 480), interpolation=cv2.INTER_AREA) for x in ts]
    Image.fromarray(np.hstack(shots)).save(OUTP); sys.exit()
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", OUTP], stdin=subprocess.PIPE)
for fi in range(int(round(TOTAL * 24))):
    tt = fi / 24
    g = frame(tt) * min(1, (fi + 1) / 8) * min(1, (TOTAL - tt) / 0.5)
    enc.stdin.write(np.clip(g, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close(); enc.wait(); print("done")
