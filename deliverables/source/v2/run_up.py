import sys, subprocess, cv2, numpy as np, os, time
sys.path.insert(0, '/tmp/claude-0/s/245712416266/scratchpad/esr'); from esr import load, upscale
NV = "/root/.claude/uploads/11c513f2-74af-5196-b0c8-044102499581/87f176e6-Insta_Saver_hoteldarlalafatma_reel_DgOJf38AltQ_video_1.mp4"
FPSN = 29.917; FPS = 24
SEGS = [(0.0, 11.866, 12.625), (11.866, 18.618, 27.94), (19.82, 23.9, 34.69)]  # src0, src1, out0
p = subprocess.run(["ffmpeg", "-v", "quiet", "-i", NV, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
FR = np.frombuffer(p.stdout, np.uint8).reshape(-1, 1280, 720, 3); nf = len(FR); print('frames', nf, flush=True)
need = set()
for s0, s1, o0 in SEGS:
    n = int(round((s1 - s0) * FPS))
    for k in range(n):
        need.add(min(nf - 1, int(round((s0 + k / FPS) * FPSN))))
need = sorted(need); print('to upscale', len(need), flush=True)
m = load()
OUT = '/tmp/claude-0/s/245712416266/scratchpad/esr/up/'
t0 = time.time()
for j, i in enumerate(need):
    fn = f'{OUT}{i:04d}.jpg'
    if os.path.exists(fn): continue
    crop = FR[i][248:1280, 70:650]
    small = cv2.resize(crop, (435, 774), interpolation=cv2.INTER_AREA)
    sr = upscale(m, small)
    sr = cv2.resize(sr, (1080, 1920), interpolation=cv2.INTER_AREA)
    lz = cv2.resize(crop, (1080, 1920), interpolation=cv2.INTER_LANCZOS4)
    fin = cv2.addWeighted(sr, 0.75, lz, 0.25, 0)
    cv2.imwrite(fn, cv2.cvtColor(fin, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 96])
    if j % 20 == 0: print(f'{j}/{len(need)} {time.time()-t0:.0f}s', flush=True)
print('done', flush=True)
